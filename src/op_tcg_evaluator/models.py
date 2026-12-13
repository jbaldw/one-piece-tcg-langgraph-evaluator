from enum import StrEnum

from pydantic import BaseModel, Field

CARD_ID_PATTERN = r"^[A-Z0-9]+-\d{3}$"


class CardCategory(StrEnum):
    LEADER = "Leader"
    CHARACTER = "Character"
    EVENT = "Event"
    STAGE = "Stage"


class Card(BaseModel):
    id: str = Field(pattern=CARD_ID_PATTERN, examples=["OP01-001"])
    name: str
    category: CardCategory
    color: str
    cost: int | None = Field(default=None, ge=0)
    power: int | None = Field(default=None, ge=0)
    counter: int | None = Field(default=None, ge=0)
    set_code: str | None = None
    life: int | None = Field(default=None, ge=0)
    attribute: str | None = None
    card_text: str | None = None
    types: list[str] = Field(default_factory=list)
    has_errata: bool = False
    block: str | None = None

    @property
    def colors(self) -> list[str]:
        # Multicolor cards are stored as "Red/Green"; see cards/normalize.py.
        return self.color.split("/")


class EvaluationResult(BaseModel):
    score: int = Field(ge=0, le=100, description="Overall competitive rating, 0-100.")
    strengths: list[str]
    weaknesses: list[str]
    suggestions: list[str]
