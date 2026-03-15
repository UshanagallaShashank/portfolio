import anthropic
import json
import re
from models.debate import Argument, JudgeScore, Position


def build_judge_prompt(topic: str, arguments: list[Argument], for_name: str, against_name: str) -> str:
    debate_transcript = ""
    for arg in arguments:
        debater_name = for_name if arg.position == Position.FOR else against_name
        side = "FOR" if arg.position == Position.FOR else "AGAINST"
        debate_transcript += f"\n\n[{debater_name} ({side}) - {arg.round.upper()}]\n{arg.content}"

    return f"""You are an expert debate judge evaluating the motion: "{topic}"

You must be fair, analytical, and base your judgment purely on argument quality — not on your personal views.

--- FULL DEBATE TRANSCRIPT ---
{debate_transcript}

--- YOUR JUDGMENT TASK ---
Evaluate both debaters on these criteria:
1. Argument strength & logical consistency
2. Use of evidence and examples
3. Rebuttal effectiveness
4. Persuasiveness and rhetoric
5. Handling of counterarguments

Respond ONLY with valid JSON in this exact format:
{{
  "debater_for_score": <float 0-10>,
  "debater_against_score": <float 0-10>,
  "winner": "<name of winner>",
  "reasoning": "<2-3 sentence explanation of why this debater won>",
  "key_moments": ["<moment 1>", "<moment 2>", "<moment 3>"],
  "strengths_for": ["<strength 1>", "<strength 2>"],
  "strengths_against": ["<strength 1>", "<strength 2>"]
}}"""


def get_judge_verdict(
    client: anthropic.Anthropic,
    topic: str,
    arguments: list[Argument],
    for_name: str,
    against_name: str,
) -> JudgeScore:
    prompt = build_judge_prompt(topic, arguments, for_name, against_name)

    message = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=600,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = message.content[0].text.strip()

    # Extract JSON even if surrounded by markdown fences
    json_match = re.search(r"\{[\s\S]+\}", raw)
    if not json_match:
        raise ValueError(f"Judge returned invalid JSON: {raw}")

    data = json.loads(json_match.group())
    return JudgeScore(**data)
