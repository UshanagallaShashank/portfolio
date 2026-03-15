import json
import re
import uuid
import anthropic
from models.story import (
    StoryState, StoryWorld, Character, Chapter, Choice, Genre, Tone
)


GENRE_STARTERS = {
    Genre.FANTASY: "a world of ancient magic, hidden kingdoms, and creatures from legend",
    Genre.SCIFI: "a distant future where humanity has spread across the stars",
    Genre.MYSTERY: "a city where secrets run deep and nothing is what it seems",
    Genre.HORROR: "a place where the boundary between the living and dead grows thin",
    Genre.ADVENTURE: "uncharted lands full of danger, treasure, and discovery",
    Genre.THRILLER: "a high-stakes world of power, betrayal, and survival",
}


def _extract_json(text: str) -> dict:
    match = re.search(r"\{[\s\S]+\}", text)
    if not match:
        raise ValueError(f"No JSON found in response: {text[:200]}")
    return json.loads(match.group())


def create_story(
    client: anthropic.Anthropic,
    genre: Genre,
    tone: Tone,
    protagonist_name: str,
    custom_premise: str = "",
) -> StoryState:
    genre_context = GENRE_STARTERS[genre]

    prompt = f"""You are a master storyteller creating an interactive narrative engine.

Create a story in {genre.value} genre with a {tone.value} tone, set in {genre_context}.
The protagonist is named {protagonist_name}.
{f"Custom premise: {custom_premise}" if custom_premise else ""}

Generate story metadata as JSON:
{{
  "title": "<compelling story title>",
  "premise": "<2-3 sentence hook that sets up the conflict>",
  "setting": "<where the story takes place>",
  "atmosphere": "<mood and sensory details of the world>",
  "key_locations": ["<location 1>", "<location 2>", "<location 3>"],
  "active_threats": ["<threat 1>", "<threat 2>"],
  "characters": [
    {{
      "name": "<NPC name>",
      "role": "<their role in the story>",
      "personality": "<personality traits, 1-2 sentences>",
      "relationship_to_player": "<initial relationship to {protagonist_name}>"
    }}
  ]
}}

Create 2-3 compelling NPCs. Make the premise immediately gripping."""

    msg = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=800,
        messages=[{"role": "user", "content": prompt}]
    )
    data = _extract_json(msg.content[0].text)

    world = StoryWorld(
        setting=data["setting"],
        atmosphere=data["atmosphere"],
        key_locations=data.get("key_locations", []),
        active_threats=data.get("active_threats", []),
    )
    characters = [Character(**c) for c in data.get("characters", [])]

    state = StoryState(
        id=str(uuid.uuid4()),
        title=data["title"],
        genre=genre,
        tone=tone,
        premise=data["premise"],
        protagonist_name=protagonist_name,
        characters=characters,
        world=world,
    )
    return state


def generate_chapter(client: anthropic.Anthropic, state: StoryState) -> Chapter:
    chapter_num = state.current_chapter + 1
    is_finale = chapter_num >= 8

    # Build context from previous chapters
    history = ""
    if state.chapters:
        history = "\n\n--- STORY SO FAR ---"
        for ch in state.chapters[-3:]:  # Last 3 chapters for context
            history += f"\n\nChapter {ch.number}: {ch.title}\n{ch.narrative[:400]}..."
            if ch.chosen_id:
                chosen = next((c for c in ch.choices if c.id == ch.chosen_id), None)
                if chosen:
                    history += f"\n[Player chose: {chosen.text}]\n[Consequence: {chosen.hidden_consequence}]"

    # Summarize character memories
    char_states = ""
    for char in state.characters:
        if char.memories:
            char_states += f"\n- {char.name} ({char.role}): {'; '.join(char.memories[-2:])}"

    world_state = f"""
Setting: {state.world.setting}
Active threats: {', '.join(state.world.active_threats) if state.world.active_threats else 'none'}
Player reputation: {state.world.player_reputation}
Special items: {', '.join(state.world.special_items) if state.world.special_items else 'none'}
Resolved events: {', '.join(state.world.resolved_events[-3:]) if state.world.resolved_events else 'none'}
"""

    finale_instruction = """
This is the FINAL CHAPTER. Build to a climactic conclusion that:
- Resolves the main conflict (but consequences vary based on player choices)
- Gives {protagonist} a meaningful ending shaped by their decisions
- Offers 2 endings that reflect the moral weight of their journey
""" if is_finale else ""

    prompt = f"""You are the narrative engine for an interactive {state.genre.value} story with a {state.tone.value} tone.

Story: "{state.title}"
Premise: {state.premise}
Protagonist: {state.protagonist_name}
{history}

WORLD STATE:{world_state}
CHARACTER STATES:{char_states if char_states else ' No changes yet.'}

{finale_instruction}

Generate Chapter {chapter_num} as JSON:
{{
  "title": "<chapter title>",
  "narrative": "<400-550 word narrative in second person ('You...'). Vivid, immersive, advances the plot meaningfully. End at a decision point.>",
  "choices": [
    {{
      "id": "a",
      "text": "<Player choice A — 10-15 words>",
      "consequence_hint": "<1 sentence vague hint of what might happen>",
      "hidden_consequence": "<Full consequence that shapes the next chapter, 1-2 sentences>"
    }},
    {{
      "id": "b",
      "text": "<Player choice B — 10-15 words>",
      "consequence_hint": "<1 sentence vague hint>",
      "hidden_consequence": "<Full consequence, 1-2 sentences>"
    }},
    {{
      "id": "c",
      "text": "<Player choice C — 10-15 words (wildcard/unexpected option)>",
      "consequence_hint": "<1 sentence vague hint>",
      "hidden_consequence": "<Full consequence, 1-2 sentences>"
    }}
  ],
  "world_updates": {{
    "new_threats": ["<threat if any>"],
    "resolved_events": ["<what got resolved>"],
    "player_reputation": "<how reputation changed, or same>",
    "new_items": ["<item gained if any>"]
  }},
  "character_memories": [
    {{"name": "<character name>", "memory": "<what they now know/feel about player>"}}
  ]
}}"""

    msg = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=1200,
        messages=[{"role": "user", "content": prompt}]
    )
    data = _extract_json(msg.content[0].text)

    choices = [Choice(**c) for c in data["choices"]]
    chapter = Chapter(
        number=chapter_num,
        title=data["title"],
        narrative=data["narrative"],
        choices=choices,
        world_state_snapshot=data.get("world_updates", {}),
    )

    # Apply world updates to state
    updates = data.get("world_updates", {})
    if updates.get("new_threats"):
        state.world.active_threats.extend(updates["new_threats"])
    if updates.get("resolved_events"):
        state.world.resolved_events.extend(updates["resolved_events"])
        # Remove resolved threats
        for event in updates["resolved_events"]:
            state.world.active_threats = [t for t in state.world.active_threats if event.lower() not in t.lower()]
    if updates.get("player_reputation"):
        state.world.player_reputation = updates["player_reputation"]
    if updates.get("new_items"):
        state.world.special_items.extend(updates["new_items"])

    # Update character memories
    for cm in data.get("character_memories", []):
        for char in state.characters:
            if char.name.lower() == cm["name"].lower():
                char.memories.append(cm["memory"])

    return chapter


def apply_choice(state: StoryState, chapter: Chapter, choice_id: str) -> StoryState:
    chapter.chosen_id = choice_id
    state.chapters.append(chapter)
    state.current_chapter += 1

    if state.current_chapter >= 8:
        state.is_complete = True

    return state
