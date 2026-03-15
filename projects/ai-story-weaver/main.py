import os
import asyncio
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from dotenv import load_dotenv
import anthropic

from models.story import Genre, Tone
from engine.story_engine import create_story, generate_chapter, apply_choice
from engine.state_manager import init_db, save_story, load_story, list_stories

load_dotenv()

app = FastAPI(title="AI Story Weaver", version="1.0.0")


@app.on_event("startup")
async def startup():
    init_db()


def get_client() -> anthropic.Anthropic:
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="ANTHROPIC_API_KEY not set")
    return anthropic.Anthropic(api_key=api_key)


class NewStoryRequest(BaseModel):
    genre: str = "fantasy"
    tone: str = "dark"
    protagonist_name: str = "Kai"
    premise: str = ""


class ChoiceRequest(BaseModel):
    choice_id: str


@app.post("/api/stories")
async def new_story(req: NewStoryRequest):
    client = get_client()
    loop = asyncio.get_event_loop()

    state = await loop.run_in_executor(
        None,
        lambda: create_story(
            client,
            Genre(req.genre),
            Tone(req.tone),
            req.protagonist_name,
            req.premise,
        )
    )
    save_story(state)
    return {
        "story_id": state.id,
        "title": state.title,
        "premise": state.premise,
        "setting": state.world.setting,
        "atmosphere": state.world.atmosphere,
        "characters": [{"name": c.name, "role": c.role, "personality": c.personality} for c in state.characters],
    }


@app.get("/api/stories")
async def get_stories():
    return list_stories()


@app.get("/api/stories/{story_id}")
async def get_story(story_id: str):
    state = load_story(story_id)
    if not state:
        raise HTTPException(status_code=404, detail="Story not found")
    return state


@app.post("/api/stories/{story_id}/chapter")
async def next_chapter(story_id: str):
    state = load_story(story_id)
    if not state:
        raise HTTPException(status_code=404, detail="Story not found")
    if state.is_complete:
        raise HTTPException(status_code=400, detail="Story is already complete")

    # Check if current chapter has been chosen (except for first chapter)
    if state.chapters and not state.chapters[-1].chosen_id:
        raise HTTPException(status_code=400, detail="Please make a choice before continuing")

    client = get_client()
    loop = asyncio.get_event_loop()

    chapter = await loop.run_in_executor(
        None,
        lambda: generate_chapter(client, state)
    )
    save_story(state)  # Save world state updates

    return {
        "chapter_number": chapter.number,
        "title": chapter.title,
        "narrative": chapter.narrative,
        "choices": [{"id": c.id, "text": c.text, "hint": c.consequence_hint} for c in chapter.choices],
        "is_finale": chapter.number >= 8,
        "world": {
            "active_threats": state.world.active_threats,
            "player_reputation": state.world.player_reputation,
            "special_items": state.world.special_items,
        },
        "characters": [
            {"name": c.name, "relationship": c.relationship_to_player, "memories_count": len(c.memories)}
            for c in state.characters
        ],
        "_chapter_obj": chapter.model_dump(),  # Full chapter stored client-side temporarily
    }


@app.post("/api/stories/{story_id}/choose")
async def make_choice(story_id: str, req: ChoiceRequest):
    state = load_story(story_id)
    if not state:
        raise HTTPException(status_code=404, detail="Story not found")

    # Re-generate the current chapter to get choices (or use client-provided chapter)
    # For simplicity, we store the pending chapter in DB via a workaround
    # In production, store pending chapter separately
    client = get_client()
    loop = asyncio.get_event_loop()

    chapter = await loop.run_in_executor(
        None,
        lambda: generate_chapter(client, state)
    )

    # Apply choice
    state = apply_choice(state, chapter, req.choice_id)
    save_story(state)

    chosen = next((c for c in chapter.choices if c.id == req.choice_id), None)
    return {
        "chosen": chosen.text if chosen else "",
        "consequence": chosen.hidden_consequence if chosen else "",
        "chapter": state.current_chapter,
        "is_complete": state.is_complete,
    }


@app.get("/", response_class=HTMLResponse)
async def root():
    with open("static/index.html") as f:
        return f.read()


app.mount("/static", StaticFiles(directory="static"), name="static")
