from pydantic import BaseModel, Field

from op_tcg_evaluator.deck import Deck
from op_tcg_evaluator.models import EvaluationResult
from op_tcg_evaluator.simulate import SimulationReport


class DeckState(BaseModel):
    """Everything one run knows. Later phases (simulation, refinement) add their fields here."""

    leader_id: str
    # The latest candidate: read from a file, or Claude's latest reply. None when that reply
    # didn't fit the Deck schema.
    deck: Deck | None = None
    # Claude's generation attempts so far; 0 means the deck came from a file.
    attempts: int = 0
    # Problems with the leader or the latest deck. Empty after a check means it's legal.
    errors: list[str] = Field(default_factory=list)
    skip_evaluation: bool = False
    simulation: SimulationReport | None = None
    # Why simulation was skipped or failed. It doesn't stop the run: Claude evaluates the
    # deck without win rates.
    simulation_error: str | None = None
    evaluation: EvaluationResult | None = None
