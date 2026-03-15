import os
import uuid
import asyncio
import json
from typing import AsyncGenerator

import anthropic
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel
from dotenv import load_dotenv

from models.debate import (
    DebateConfig, DebateSession, Argument, DebateRound, Position
)
from agents.debater import get_debater_response, stream_debater_response
from agents.judge import get_judge_verdict

load_dotenv()

app = FastAPI(title="AI Debate Arena", version="1.0.0")

# In-memory session store (use Redis/DB for production)
sessions: dict[str, DebateSession] = {}

ROUND_ORDER = [
    DebateRound.OPENING,
    DebateRound.OPENING,       # FOR opens, then AGAINST opens
    DebateRound.REBUTTAL_1,
    DebateRound.REBUTTAL_1,
    DebateRound.REBUTTAL_2,
    DebateRound.REBUTTAL_2,
    DebateRound.CLOSING,
    DebateRound.CLOSING,
]

# Alternating: FOR, AGAINST, FOR, AGAINST...
ROUND_POSITIONS = [
    Position.FOR, Position.AGAINST,
    Position.FOR, Position.AGAINST,
    Position.FOR, Position.AGAINST,
    Position.FOR, Position.AGAINST,
]


def get_client() -> anthropic.Anthropic:
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="ANTHROPIC_API_KEY not set")
    return anthropic.Anthropic(api_key=api_key)


class StartDebateRequest(BaseModel):
    topic: str
    format: str = "oxford"
    for_name: str = "Alex"
    for_style: str = "data-driven and methodical"
    for_background: str = "policy analyst with 10 years of experience"
    against_name: str = "Jordan"
    against_style: str = "passionate and socratic"
    against_background: str = "philosopher who questions conventional wisdom"


@app.post("/api/debate/start")
async def start_debate(req: StartDebateRequest):
    from models.debate import DebaterPersona, DebateFormat

    config = DebateConfig(
        topic=req.topic,
        format=DebateFormat(req.format),
        debater_for=DebaterPersona(
            name=req.for_name,
            position=Position.FOR,
            style=req.for_style,
            background=req.for_background,
        ),
        debater_against=DebaterPersona(
            name=req.against_name,
            position=Position.AGAINST,
            style=req.against_style,
            background=req.against_background,
        ),
    )

    session_id = str(uuid.uuid4())
    session = DebateSession(id=session_id, topic=req.topic, config=config)
    sessions[session_id] = session
    return {"session_id": session_id, "topic": req.topic}


@app.get("/api/debate/{session_id}/run")
async def run_debate(session_id: str):
    """SSE endpoint that streams the entire debate."""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")

    session = sessions[session_id]
    client = get_client()

    async def event_stream() -> AsyncGenerator[str, None]:
        session.status = "in_progress"
        config = session.config

        def sse(event: str, data: dict) -> str:
            return f"event: {event}\ndata: {json.dumps(data)}\n\n"

        # Run 8 turns of debate (2 per round type, alternating FOR/AGAINST)
        for turn_idx, (round_type, position) in enumerate(zip(ROUND_ORDER, ROUND_POSITIONS)):
            persona = config.debater_for if position == Position.FOR else config.debater_against
            debater_name = persona.name
            position_label = "FOR" if position == Position.FOR else "AGAINST"

            yield sse("turn_start", {
                "turn": turn_idx + 1,
                "debater": debater_name,
                "position": position_label,
                "round": round_type.value,
            })

            # Stream the argument text
            full_text = ""
            loop = asyncio.get_event_loop()

            def generate_chunks():
                return list(stream_debater_response(
                    client, session.topic, persona, round_type, session.arguments
                ))

            chunks = await loop.run_in_executor(None, generate_chunks)
            for chunk in chunks:
                full_text += chunk
                yield sse("text_chunk", {"debater": debater_name, "chunk": chunk})
                await asyncio.sleep(0.01)

            # Store the completed argument
            arg = Argument(
                debater=debater_name,
                position=position,
                round=round_type,
                content=full_text,
                word_count=len(full_text.split()),
            )
            session.arguments.append(arg)
            yield sse("turn_end", {"debater": debater_name, "word_count": arg.word_count})

        # Judge
        session.status = "judging"
        yield sse("judging_start", {"message": "The judge is deliberating..."})

        loop = asyncio.get_event_loop()
        verdict = await loop.run_in_executor(
            None,
            lambda: get_judge_verdict(
                client,
                session.topic,
                session.arguments,
                config.debater_for.name,
                config.debater_against.name,
            )
        )
        session.judge_score = verdict
        session.status = "complete"

        yield sse("verdict", {
            "winner": verdict.winner,
            "for_score": verdict.debater_for_score,
            "against_score": verdict.debater_against_score,
            "reasoning": verdict.reasoning,
            "key_moments": verdict.key_moments,
            "strengths_for": verdict.strengths_for,
            "strengths_against": verdict.strengths_against,
            "for_name": config.debater_for.name,
            "against_name": config.debater_against.name,
        })

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        }
    )


@app.get("/api/debate/{session_id}")
async def get_session(session_id: str):
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    return sessions[session_id]


@app.get("/", response_class=HTMLResponse)
async def root():
    with open("static/index.html") as f:
        return f.read()


app.mount("/static", StaticFiles(directory="static"), name="static")
