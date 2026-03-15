from pydantic import BaseModel
from typing import Optional
from enum import Enum


class DebateFormat(str, Enum):
    OXFORD = "oxford"
    PANEL = "panel"
    LINCOLN_DOUGLAS = "lincoln_douglas"


class DebateRound(str, Enum):
    OPENING = "opening"
    REBUTTAL_1 = "rebuttal_1"
    REBUTTAL_2 = "rebuttal_2"
    CLOSING = "closing"


class Position(str, Enum):
    FOR = "for"
    AGAINST = "against"


class DebaterPersona(BaseModel):
    name: str
    position: Position
    style: str  # e.g. "aggressive", "methodical", "emotional", "data-driven"
    background: str  # brief background that shapes their arguments


class DebateConfig(BaseModel):
    topic: str
    format: DebateFormat = DebateFormat.OXFORD
    debater_for: DebaterPersona = DebaterPersona(
        name="Alex",
        position=Position.FOR,
        style="data-driven and methodical",
        background="policy analyst with 10 years of research experience"
    )
    debater_against: DebaterPersona = DebaterPersona(
        name="Jordan",
        position=Position.AGAINST,
        style="passionate and socratic",
        background="philosopher and ethicist who questions conventional wisdom"
    )


class Argument(BaseModel):
    debater: str
    position: Position
    round: DebateRound
    content: str
    word_count: int = 0


class JudgeScore(BaseModel):
    debater_for_score: float  # 0-10
    debater_against_score: float  # 0-10
    winner: str
    reasoning: str
    key_moments: list[str]
    strengths_for: list[str]
    strengths_against: list[str]


class DebateSession(BaseModel):
    id: str
    topic: str
    config: DebateConfig
    arguments: list[Argument] = []
    judge_score: Optional[JudgeScore] = None
    status: str = "pending"  # pending | in_progress | judging | complete
