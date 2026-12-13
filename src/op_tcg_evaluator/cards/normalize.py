"""Turn raw optcgapi printings into one clean record per card ID.

optcgapi returns one row per printing, and printings of the same card disagree: errata
notes, reprint tags in names, and outright junk (a cost of "Former Roger Pirates", a color
of "Character"). Values from the card's own base printing win; otherwise the most common
valid value does. Every disagreement is reported so bad source data stays visible.
"""

import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from importlib.resources import files

from op_tcg_evaluator.models import CardCategory

COLORS = ("Red", "Green", "Blue", "Purple", "Black", "Yellow")
ATTRIBUTES = ("Slash", "Strike", "Special", "Wisdom", "Ranged", "?")
_MISSING = {"", "NULL", "N/A", "-"}
_INVALID = object()

# Variant suffixes optcgapi copies from TCGPlayer listings, e.g. "Roronoa Zoro (001) (Parallel)".
# Character disambiguations such as "Mr.3 (Galdino)" are kept.
_VARIANT_TAG = re.compile(
    r"\s*\((?:\d{3}|[A-Z0-9]+-\d{3}|SPR?|TR"
    r"|[^)]*\b(?:Art|Parallel|Foil|Reprint|Manga|Topper|Pack|Poster|Leader)\b[^)]*)\)"
)
# Event and finish tags, e.g. "(Offline Regional 2024 Vol. 2) [Winner]" or "(Gold Stamped)".
# Disambiguations never contain a digit in the 2026-11-28 data, so a digit marks a tag.
_EVENT_TAG = re.compile(
    r"\s*(?:\[(?:Winner|Finalist|Participant|Serial Number)\]"
    r"|\((?=[^)]*(?:\d|Gold|Silver|Stamped|Signature|Film|Collection|Pre-Release|Promo"
    r"|Binder|Championship|Winner|Tournament|Kentaro Yabuki))[^)]*\))"
)
# "Jinbe - EB04-015" and "Jack - Two Legends": listing suffixes after a spaced dash.
_LISTING_SUFFIX = re.compile(r"\s+-\s*(?:[A-Z]+\d*-\d{2,3}|Two Legends)\b")
_PRINTING_SUFFIX = re.compile(r"_[a-z]\d+$")
_TYPE_IN_TEXT = re.compile(r"\{([^}]+)\}")
# Older printings name types as "Straw Hat Crew" type or [FILM] type instead of {Type}.
_NAMED_TYPE_IN_TEXT = re.compile(r'"([^"]+)" type|\[([^\[\]]+)\] type')


def card_id_of(row: dict) -> str:
    # A few promo rows carry the image suffix in card_set_id too (e.g. "P-030_r1").
    return _PRINTING_SUFFIX.sub("", row["card_set_id"])


def clean_name(name: str | None) -> str | None:
    if name is None:
        return None
    for tag in (_VARIANT_TAG, _EVENT_TAG, _LISTING_SUFFIX):
        name = tag.sub("", name)
    return name.strip() or None


def _missing(value) -> bool:
    return value is None or (isinstance(value, str) and value.strip() in _MISSING)


def parse_int(value):
    if _missing(value):
        return None
    if isinstance(value, int):
        return value
    text = str(value).strip()
    return int(text) if text.isdigit() else _INVALID


def parse_colors(value):
    if _missing(value):
        return None
    parts = set(re.split(r"[\s/]+", value.strip()))
    if not parts <= set(COLORS):
        return _INVALID
    return tuple(c for c in COLORS if c in parts)


def parse_category(value):
    if _missing(value):
        return None
    return value if value in set(CardCategory) else _INVALID


def parse_attribute(value):
    # "?" is a printed attribute (e.g. Imu, OP13-079), not a placeholder for missing data.
    if isinstance(value, str) and value.strip() == "?":
        return "?"
    if _missing(value):
        return None
    parts = [p for p in re.split(r"[\s/]+", value.strip()) if p]
    if not set(parts) <= set(ATTRIBUTES):
        return _INVALID
    return "/".join(a for a in ATTRIBUTES if a in parts)


def parse_power(value):
    # Printed power is always in thousands; anything else is a column-shifted source row.
    power = parse_int(value)
    return _INVALID if isinstance(power, int) and power % 1000 else power


def parse_text(value):
    return None if _missing(value) else value.strip()


# Official spellings, each checked on https://en.onepiece-cardgame.com/cardlist/ on
# 2026-11-28 (OP01-002, OP16-080, OP17-027, OP06-007, EB01-021, EB01-036). Variants are
# matched by _keyword_key, so "[Activate:Main]" and "[Rush Character]" find their entry.
_KEYWORDS = (
    "Activate: Main",
    "End of Your Turn",
    "On Play",
    "On K.O.",
    "On Your Opponent's Attack",
    "Rush: Character",
)
# Printed as "[DON!! x1]" (OP16-027, OP14-041); the source also has "X1", "x1" with no
# space, and "×1" (U+00D7).
_DON_KEYWORD = re.compile(r"DON!!\s*[xX×]\s*(\d+)")
_BRACKETED = re.compile(r"\[([^\[\]]+)\]")


def _keyword_key(text: str) -> str:
    return re.sub(r"[\s:.]", "", text).lower()


_KEYWORDS_BY_KEY = {_keyword_key(k): k for k in _KEYWORDS}


def normalize_keywords(text: str) -> str:
    """Rewrite bracketed keywords to their official spelling; other brackets are untouched."""

    def fix(match: re.Match) -> str:
        inner = match[1]
        don = _DON_KEYWORD.fullmatch(inner.strip())
        if don:
            return f"[DON!! x{don[1]}]"
        return f"[{_KEYWORDS_BY_KEY.get(_keyword_key(inner), inner)}]"

    return _BRACKETED.sub(fix, text)


_ERRATA_MARKER = "This card has been officially errata'd."
# Reprints in later products append a note about print differences, always at the end.
_REPRINT_DISCLAIMER = re.compile(
    r"\s*Disclaimer: This card (?:is a reprint|was reprinted)\b.*\Z", re.IGNORECASE | re.DOTALL
)


def has_errata_marker(row: dict) -> bool:
    text = row.get("card_text")
    return isinstance(text, str) and _ERRATA_MARKER in text


def parse_card_text(value):
    # The marker and disclaimer are optcgapi notes, not rules text; the marker is kept
    # as CanonicalCard.has_errata instead.
    text = parse_text(value)
    if text is None:
        return None
    text = _REPRINT_DISCLAIMER.sub("", text.replace(_ERRATA_MARKER, "")).strip()
    return normalize_keywords(text) or None


def parse_sub_types(value):
    # Like the attribute, Imu's printed type is "?".
    if isinstance(value, str) and value.strip() == "?":
        return "?"
    text = parse_text(value)
    return _INVALID if text is not None and text.isdigit() else text


# Canonical field -> (raw API key, parser).
_FIELDS = {
    "name": ("card_name", clean_name),
    "category": ("card_type", parse_category),
    "colors": ("card_color", parse_colors),
    "cost": ("card_cost", parse_int),
    "power": ("card_power", parse_power),
    "counter": ("counter_amount", parse_int),
    "life": ("life", parse_int),
    "attribute": ("attribute", parse_attribute),
    "card_text": ("card_text", parse_card_text),
    "types_raw": ("sub_types", parse_sub_types),
}
_REQUIRED = ("name", "category", "colors")


@dataclass
class CanonicalCard:
    id: str
    name: str
    category: str
    colors: tuple[str, ...]
    cost: int | None
    power: int | None
    counter: int | None
    life: int | None
    attribute: str | None
    card_text: str | None
    types_raw: str | None
    types: list[str]
    set_code: str
    has_errata: bool = False


@dataclass
class Conflict:
    card_id: str
    field: str
    chosen: str
    alternatives: list[str]


@dataclass
class ImportReport:
    conflicts: list[Conflict] = field(default_factory=list)
    skipped: list[tuple[str, str]] = field(default_factory=list)
    guessed_types: set[str] = field(default_factory=set)
    # (card_id, field, reason) for text that looks like it is aimed at an LLM.
    suspicious: list[tuple[str, str, str]] = field(default_factory=list)


# Card names, types, and effect text are copied into generation prompts, so text that
# reads like instructions to a model is flagged at import. Checked against the 2026-11-25
# data: no real card matches, so a hit means the source data changed and needs a look.
_SUSPICIOUS_TEXT = re.compile(
    r"ignore|disregard|instruction|system prompt|assistant|\bprompt\b|\bclaude\b|\bllm\b"
    r"|\bAI\b|\bjson\b|https?://|www\.|[<>`]",
    re.IGNORECASE,
)
# Roughly 1.2x the longest real value of each field in the 2026-11-25 data.
_MAX_LENGTHS = {"name": 100, "types": 100, "card_text": 600}


def find_suspicious_text(card: "CanonicalCard") -> list[tuple[str, str, str]]:
    fields = {"name": card.name, "types": "/".join(card.types), "card_text": card.card_text}
    found = []
    for name, value in fields.items():
        if not value:
            continue
        if len(value) > _MAX_LENGTHS[name]:
            found.append((card.id, name, f"{len(value)} characters (limit {_MAX_LENGTHS[name]})"))
        match = _SUSPICIOUS_TEXT.search(value)
        if match:
            found.append((card.id, name, f"contains {match.group(0)!r}"))
    return found


def _is_base_printing(card_id: str, row: dict) -> bool:
    # OP01-001 printed in set "OP-01" under its own image id, i.e. not a parallel or reprint.
    set_id = (row.get("set_id") or "").replace("-", "")
    return row.get("card_image_id") == card_id and set_id == card_id.split("-")[0]


def _is_clean(row: dict) -> bool:
    return all(parser(row.get(key)) is not _INVALID for key, parser in _FIELDS.values())


# Set on a row whose values may only count toward the majority, never win as the base
# printing. The promo endpoint's own P-xxx rows are wrong where checked: P-055 lists a 0
# counter and P-030 older text, while the other printings and the official site agree.
VOTE_ONLY = "_vote_only"


def _preference_tiers(card_id: str, rows: list[dict]) -> list[list[dict]]:
    # A printing with any unparseable field is likely a shifted row, so none of its
    # values outrank a clean printing's, even if it is the base printing.
    clean = [r for r in rows if _is_clean(r)]
    trusted = [r for r in clean if not r.get(VOTE_ONLY)]
    return [
        [r for r in trusted if _is_base_printing(card_id, r)],
        [r for r in trusted if r.get("card_image_id") == card_id],
        clean,
        rows,
    ]


def _choose(card_id: str, name: str, rows: list[dict], report: ImportReport):
    raw_key, parser = _FIELDS[name]
    parsed = [(r, parser(r.get(raw_key))) for r in rows]
    valid = [v for _, v in parsed if v is not None and v is not _INVALID]

    tiers = _preference_tiers(card_id, rows)
    if name == "card_text":
        # An errata-marked printing carries the current wording, wherever it was printed.
        tiers = [[r for r in tier if has_errata_marker(r)] for tier in tiers] + tiers

    chosen = None
    for tier in tiers:
        tier_ids = {id(r) for r in tier}
        values = [v for r, v in parsed if id(r) in tier_ids and v is not None and v is not _INVALID]
        if values:
            chosen = Counter(values).most_common(1)[0][0]
            break

    distinct = set(valid)
    if len(distinct) > 1:
        report.conflicts.append(
            Conflict(card_id, name, str(chosen), sorted(str(v) for v in distinct - {chosen}))
        )
    return chosen


def _segment(words: list[str], vocab: set[str]) -> list[str] | None:
    """Split words into the fewest vocabulary entries, or None if they cannot be covered."""
    best: list[list[str] | None] = [None] * (len(words) + 1)
    best[0] = []
    for i in range(len(words)):
        if best[i] is None:
            continue
        for j in range(i + 1, len(words) + 1):
            piece = " ".join(words[i:j])
            if piece in vocab and (best[j] is None or len(best[i]) + 1 < len(best[j])):
                best[j] = best[i] + [piece]
    return best[-1]


def _single_unknown_chunk(words: list[str], vocab: set[str]) -> str | None:
    """The shortest run of words that, if it were a type, would make the rest segmentable.

    A one-word chunk must already stand alone somewhere, or "Former Navy" would yield a
    "Former" type; such strings are learned whole instead.
    """
    n = len(words)
    for size in range(2, n):
        for i in range(n - size + 1):
            j = i + size
            if _segment(words[:i], vocab) is not None and _segment(words[j:], vocab) is not None:
                return " ".join(words[i:j])
    return None


@dataclass
class TypeOverrides:
    """Hand-checked corrections from type_overrides.json."""

    splits: dict[str, list[str]] = field(default_factory=dict)
    aliases: dict[str, str] = field(default_factory=dict)
    # Types checked against the official card list, mapped to the card checked.
    confirmed: dict[str, str] = field(default_factory=dict)
    # Card id -> its types, for cards whose raw sub_types string is wrong for that card
    # but right for others that share it.
    cards: dict[str, list[str]] = field(default_factory=dict)

    @classmethod
    def load(cls) -> "TypeOverrides":
        data = json.loads(
            files("op_tcg_evaluator.cards")
            .joinpath("type_overrides.json")
            .read_text(encoding="utf-8")
        )
        return cls(
            splits=data["splits"],
            aliases=data["aliases"],
            confirmed=data["confirmed"],
            cards=data["cards"],
        )


def build_type_vocab(
    sub_types: list[str], card_texts: list[str], overrides: TypeOverrides | None = None
) -> tuple[set[str], set[str]]:
    """Return (vocabulary, types that were inferred rather than seen delimited).

    Types are confirmed by "/"-separated sub_types rows, by {Type}, "Type" type, and
    [Type] type references in card text, and by the overrides file. The rest are
    inferred shortest-string-first, so "Celestial Dragons" is learned whole before
    "Celestial Dragons Five Elders" is split against it.
    """
    overrides = overrides or TypeOverrides()
    vocab = {p.strip() for s in sub_types if "/" in s for p in s.split("/") if p.strip()}
    vocab |= {m.strip() for t in card_texts for m in _TYPE_IN_TEXT.findall(t)}
    vocab |= {
        m.strip() for t in card_texts for pair in _NAMED_TYPE_IN_TEXT.findall(t) for m in pair if m
    }
    vocab |= set(overrides.confirmed)
    vocab |= {t for types in overrides.cards.values() for t in types}
    vocab |= {t for types in overrides.splits.values() for t in types}
    vocab |= set(overrides.aliases)
    guessed: set[str] = set()
    spaced = {
        s.strip() for s in sub_types if s.strip() and "/" not in s and s not in overrides.splits
    }
    for s in sorted(spaced, key=lambda s: (len(s.split()), s)):
        words = s.split()
        if _segment(words, vocab) is not None:
            continue
        new = _single_unknown_chunk(words, vocab) or s
        vocab.add(new)
        guessed.add(new)
    return vocab, guessed


def split_types(
    sub_types: str | None, vocab: set[str], overrides: TypeOverrides | None = None
) -> list[str]:
    overrides = overrides or TypeOverrides()
    if not sub_types:
        return []
    if sub_types in overrides.splits:
        parts = overrides.splits[sub_types]
    elif "/" in sub_types:
        parts = [p.strip() for p in sub_types.split("/")]
    else:
        parts = _segment(sub_types.split(), vocab) or [sub_types.strip()]
    return list(dict.fromkeys(overrides.aliases.get(p, p) for p in parts if p))


def canonicalize(
    rows: list[dict], overrides: TypeOverrides | None = None
) -> tuple[list[CanonicalCard], ImportReport]:
    overrides = overrides if overrides is not None else TypeOverrides.load()
    report = ImportReport()
    by_id: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        by_id[card_id_of(row)].append(row)

    vocab, report.guessed_types = build_type_vocab(
        [
            t
            for r in rows
            if card_id_of(r) not in overrides.cards
            and (t := parse_sub_types(r.get("sub_types"))) is not None
            and t is not _INVALID
        ],
        [r["card_text"] for r in rows if not _missing(r.get("card_text"))],
        overrides,
    )
    # Alias targets (e.g. "FILM") are real types, not guesses.
    report.guessed_types -= set(overrides.aliases) | set(overrides.aliases.values())

    cards = []
    for card_id in sorted(by_id):
        values = {name: _choose(card_id, name, by_id[card_id], report) for name in _FIELDS}
        missing = [name for name in _REQUIRED if values[name] is None]
        if missing:
            report.skipped.append((card_id, f"no valid {', '.join(missing)}"))
            continue
        cards.append(
            CanonicalCard(
                id=card_id,
                types=overrides.cards.get(card_id)
                or split_types(values["types_raw"], vocab, overrides),
                set_code=card_id.split("-")[0],
                has_errata=any(has_errata_marker(r) for r in by_id[card_id]),
                **values,
            )
        )
        report.suspicious.extend(find_suspicious_text(cards[-1]))
    return cards, report
