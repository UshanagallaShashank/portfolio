import anthropic
from models.debate import DebaterPersona, Position, DebateRound, Argument


ROUND_INSTRUCTIONS = {
    DebateRound.OPENING: (
        "This is your OPENING STATEMENT. Present your core thesis and 3 key arguments. "
        "Be compelling and set the tone for the entire debate. 150-200 words."
    ),
    DebateRound.REBUTTAL_1: (
        "This is your FIRST REBUTTAL. Directly attack the weakest points in your opponent's opening. "
        "Use logic, evidence, or expose flaws in their reasoning. 120-160 words."
    ),
    DebateRound.REBUTTAL_2: (
        "This is your SECOND REBUTTAL. Defend your position against their rebuttal AND counter-attack. "
        "Acknowledge any valid points but show why your position still holds. 120-160 words."
    ),
    DebateRound.CLOSING: (
        "This is your CLOSING STATEMENT. Summarize why you won this debate. "
        "Reference specific exchanges, highlight the strongest moments, and make a final compelling case. 100-130 words."
    ),
}


def build_debate_prompt(
    topic: str,
    persona: DebaterPersona,
    current_round: DebateRound,
    prior_arguments: list[Argument],
) -> str:
    position_str = "FOR" if persona.position == Position.FOR else "AGAINST"
    opponent_position = Position.AGAINST if persona.position == Position.FOR else Position.FOR

    history = ""
    if prior_arguments:
        history = "\n\n--- DEBATE HISTORY ---\n"
        for arg in prior_arguments:
            side = "YOU" if arg.position == persona.position else "OPPONENT"
            history += f"\n[{side} - {arg.round.upper()}]\n{arg.content}\n"

    return f"""You are {persona.name}, a {persona.background}.
You are debating {position_str} the motion: "{topic}"

Your debating style is {persona.style}. Stay in character throughout.
{history}

--- YOUR TURN ---
{ROUND_INSTRUCTIONS[current_round]}

Speak directly in first person. Do NOT use headers or bullet points — this is spoken debate.
Do NOT acknowledge being an AI. You are {persona.name}, a human debater."""


def get_debater_response(
    client: anthropic.Anthropic,
    topic: str,
    persona: DebaterPersona,
    current_round: DebateRound,
    prior_arguments: list[Argument],
) -> str:
    prompt = build_debate_prompt(topic, persona, current_round, prior_arguments)

    message = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=400,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text.strip()


def stream_debater_response(
    client: anthropic.Anthropic,
    topic: str,
    persona: DebaterPersona,
    current_round: DebateRound,
    prior_arguments: list[Argument],
):
    """Generator that yields text chunks for SSE streaming."""
    prompt = build_debate_prompt(topic, persona, current_round, prior_arguments)

    with client.messages.stream(
        model="claude-opus-4-6",
        max_tokens=400,
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        for text in stream.text_stream:
            yield text
