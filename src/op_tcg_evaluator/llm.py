"""The only module that calls Claude."""

from langchain_anthropic import ChatAnthropic
from pydantic import ValidationError

from op_tcg_evaluator.config import get_settings
from op_tcg_evaluator.deck import Deck, validation_messages
from op_tcg_evaluator.models import EvaluationResult


def get_chat_model() -> ChatAnthropic:
    settings = get_settings()
    return ChatAnthropic(
        model=settings.anthropic_model,
        api_key=settings.anthropic_api_key,
    )


def ask_for_deck(prompt: str) -> tuple[Deck | None, list[str]]:
    """Claude's deck, or None and the reasons its reply didn't fit the Deck schema."""
    # include_raw=True returns schema failures as data instead of raising, so they can be
    # fed back to Claude on the next attempt.
    model = get_chat_model().with_structured_output(Deck, method="json_schema", include_raw=True)
    result = model.invoke(prompt)
    if result["parsing_error"] is not None:
        return None, describe_parsing_error(result["parsing_error"])
    return result["parsed"], []


def ask_for_evaluation(prompt: str) -> EvaluationResult:
    model = get_chat_model().with_structured_output(EvaluationResult, method="json_schema")
    return model.invoke(prompt)


def describe_parsing_error(error: BaseException) -> list[str]:
    """Say what was wrong with a reply without quoting it.

    These errors go into the next prompt. LangChain's parser messages embed the raw reply
    ("Invalid json output: <reply>", "Failed to parse Deck from completion <json>"), and
    unchecked model output must never re-enter a prompt. Pydantic's field locations and
    messages come from the schema, not the input, so only those are passed on.
    """
    cause = error.__cause__
    if isinstance(cause, ValidationError):
        return [f"response did not match the schema: {e}" for e in validation_messages(cause)]
    return ["response was not a JSON object matching the Deck schema"]
