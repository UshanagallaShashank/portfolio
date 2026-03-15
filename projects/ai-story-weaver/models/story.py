from pydantic import BaseModel
from typing import Optional
from enum import Enum


class Genre(str, Enum):
    FANTASY = "fantasy"
    SCIFI = "scifi"
    MYSTERY = "mystery"
    HORROR = "horror"
    ADVENTURE = "adventure"
    THRILLER = "thriller"


class Tone(str, Enum):
    DARK = "dark"
    HOPEFUL = "hopeful"
    HUMOROUS = "humorous"
    TENSE = "tense"
    WHIMSICAL = "whimsical"


class Character(BaseModel):
    name: str
    role: str
    personality: str
    memories: list[str] = []  # Accumulated across chapters
    relationship_to_player: str = "neutral"


class Choice(BaseModel):
    id: str
    text: str
    consequence_hint: str  # Brief hint shown to player
    hidden_consequence: str  # Full consequence stored, revealed in next chapter


class Chapter(BaseModel):
    number: int
    title: str
    narrative: str
    choices: list[Choice]
    chosen_id: Optional[str] = None
    world_state_snapshot: dict = {}


class StoryWorld(BaseModel):
    setting: str
    atmosphere: str
    key_locations: list[str] = []
    active_threats: list[str] = []
    resolved_events: list[str] = []
    player_reputation: str = "unknown"
    special_items: list[str] = []


class StoryState(BaseModel):
    id: str
    title: str
    genre: Genre
    tone: Tone
    premise: str
    protagonist_name: str
    characters: list[Character] = []
    chapters: list[Chapter] = []
    world: StoryWorld
    current_chapter: int = 0
    is_complete: bool = False
