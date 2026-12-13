from op_tcg_evaluator.cards.connection import get_connection, init_db
from op_tcg_evaluator.cards.normalize import (
    TypeOverrides,
    build_type_vocab,
    canonicalize,
    clean_name,
    normalize_keywords,
    parse_colors,
    split_types,
)
from op_tcg_evaluator.cards.seed import load_cards


def _row(card_id, image_id=None, set_id=None, **overrides):
    row = {
        "card_set_id": card_id,
        "card_image_id": image_id or card_id,
        "set_id": set_id or card_id.split("-")[0][:-2] + "-" + card_id.split("-")[0][-2:],
        "card_name": "Roronoa Zoro (001)",
        "card_type": "Character",
        "card_color": "Red",
        "card_cost": "3",
        "card_power": "5000",
        "counter_amount": 1000,
        "life": None,
        "attribute": "Slash",
        "sub_types": "Straw Hat Crew",
        "card_text": "",
        "rarity": "C",
        "market_price": 0.1,
    }
    row.update(overrides)
    return row


def test_clean_name_strips_variant_tags_only():
    assert clean_name("Roronoa Zoro (001) (Parallel)") == "Roronoa Zoro"
    assert clean_name("Brook (Reprint)") == "Brook"
    assert clean_name("Mr.3 (Galdino)") == "Mr.3 (Galdino)"


def test_clean_name_strips_event_tags_and_listing_suffixes():
    assert clean_name('Eustass"Captain"Kid (Offline Regional 2024 Vol. 2) [Winner]') == (
        'Eustass"Captain"Kid'
    )
    assert clean_name("Bepo (One Piece Film Red)") == "Bepo"
    assert clean_name("Nami (055) (Kentaro Yabuki) (Gold Stamped)") == "Nami"
    assert clean_name("Jinbe - EB04-015") == "Jinbe"
    assert clean_name("Jewelry Bonney -PRB02-004") == "Jewelry Bonney"
    assert clean_name("Buggy - OP09-051 (SP) (Gold)") == "Buggy"
    assert clean_name("Jack (Parallel) - Two Legends (OP08)") == "Jack"
    assert clean_name("Uta - P-011 (Premium Card Collection -Uta-)") == "Uta"
    assert clean_name("Zephyr (Navy)") == "Zephyr (Navy)"
    assert clean_name("Mr.2.Bon.Kurei (Bentham)") == "Mr.2.Bon.Kurei (Bentham)"


def test_normalize_keywords_uses_official_spelling():
    assert (
        normalize_keywords("[Activate:Main] [Once Per Turn]") == "[Activate: Main] [Once Per Turn]"
    )
    assert (
        normalize_keywords("[DON!!x1] [DON!! X2] [DON!!×1]") == "[DON!! x1] [DON!! x2] [DON!! x1]"
    )
    assert normalize_keywords("[End of your Turn] [On play] [On K.O]") == (
        "[End of Your Turn] [On Play] [On K.O.]"
    )
    assert normalize_keywords("gains [Rush Character]") == "gains [Rush: Character]"
    assert normalize_keywords("[On your Opponent's Attack]") == "[On Your Opponent's Attack]"


def test_normalize_keywords_leaves_names_and_types_alone():
    text = "other than [Monkey.D.Luffy] or a [FILM] type card"
    assert normalize_keywords(text) == text


def test_keyword_variants_are_not_conflicts():
    rows = [
        _row("OP01-001", card_text="[Activate:Main] Draw 1 card."),
        _row("OP01-001", image_id="OP01-001_p1", card_text="[Activate: Main] Draw 1 card."),
    ]
    cards, report = canonicalize(rows, TypeOverrides())
    assert cards[0].card_text == "[Activate: Main] Draw 1 card."
    assert not [c for c in report.conflicts if c.field == "card_text"]


def test_parse_colors_handles_multicolor_and_junk():
    assert parse_colors("Purple Blue") == ("Blue", "Purple")
    assert parse_colors("NULL") is None
    assert parse_colors("Character") is not None and not isinstance(
        parse_colors("Character"), tuple
    )


def test_question_mark_is_a_real_attribute_and_type():
    cards, _ = canonicalize([_row("OP13-079", card_type="Leader", attribute="?", sub_types="?")])
    assert cards[0].attribute == "?"
    assert cards[0].types == ["?"]


def test_base_printing_wins_over_majority():
    rows = [
        _row("OP01-016", counter_amount=1000),
        _row("OP01-016", image_id="OP01-016_p1", counter_amount=2000),
        _row("OP01-016", set_id="PRB-01", counter_amount=2000),
    ]
    cards, report = canonicalize(rows)
    assert cards[0].counter == 1000
    assert [(c.field, c.chosen) for c in report.conflicts] == [("counter", "1000")]


def test_invalid_base_value_falls_back_to_other_printings():
    rows = [
        _row("OP04-095", card_color="Character", card_cost="Former Roger Pirates"),
        _row("OP04-095", image_id="OP04-095_p1", card_color="Black", card_cost="4"),
    ]
    cards, _ = canonicalize(rows)
    assert cards[0].colors == ("Black",)
    assert cards[0].cost == 4


def test_shifted_base_printing_loses_every_field():
    # Mirrors OP08-001 in the real data: the base row's columns are shifted by one.
    rows = [
        _row("OP08-001", card_type="Leader", card_power="4", life="1", sub_types="5000"),
        _row(
            "OP08-001",
            image_id="OP08-001_p1",
            card_type="Leader",
            card_power="5000",
            life="4",
            sub_types="Animal Straw Hat Crew",
        ),
    ]
    cards, _ = canonicalize(rows)
    assert (cards[0].power, cards[0].life) == (5000, 4)
    assert cards[0].types_raw == "Animal Straw Hat Crew"


def test_card_without_valid_color_is_skipped():
    cards, report = canonicalize([_row("OP01-002", card_color="NULL")])
    assert cards == []
    assert report.skipped == [("OP01-002", "no valid colors")]


def test_type_vocab_splits_space_separated_types():
    sub_types = [
        "Celestial Dragons",
        "Celestial Dragons Five Elders",
        "Donquixote Pirates/The Seven Warlords of the Sea",
        "Donquixote Pirates The Seven Warlords of the Sea",
    ]
    vocab, guessed = build_type_vocab(sub_types, ["Your {Straw Hat Crew} type Characters"])
    assert split_types("Celestial Dragons Five Elders", vocab) == [
        "Celestial Dragons",
        "Five Elders",
    ]
    assert split_types("Donquixote Pirates The Seven Warlords of the Sea", vocab) == [
        "Donquixote Pirates",
        "The Seven Warlords of the Sea",
    ]
    assert guessed == {"Celestial Dragons", "Five Elders"}


def test_shipped_overrides_fix_verified_splits():
    rows = [
        _row("OP10-050", sub_types="Giant Dressrosa New Giant Pirates"),
        _row("OP03-100", sub_types="Big Mom Pirates Homies"),
        _row("OP01-005", sub_types="Film"),
    ]
    cards, report = canonicalize(rows)
    assert [sorted(c.types) for c in cards] == [
        ["FILM"],
        ["Big Mom Pirates", "Homies"],
        ["Dressrosa", "Giant", "New Giant Pirates"],
    ]
    assert "Film" not in report.guessed_types


def test_aliases_apply_inside_inferred_splits():
    overrides = TypeOverrides(aliases={"New Giant Pirate Crew": "New Giant Pirates"})
    vocab, _ = build_type_vocab(["Giant/Dressrosa"], [], overrides)
    assert split_types("Giant New Giant Pirate Crew Dressrosa", vocab, overrides) == [
        "Giant",
        "New Giant Pirates",
        "Dressrosa",
    ]


def test_type_vocab_keeps_one_word_prefixes_attached():
    vocab, guessed = build_type_vocab(["Navy", "Former Navy"], [])
    assert split_types("Former Navy", vocab) == ["Former Navy"]
    assert "Former" not in guessed


def test_load_cards_populates_lookup_tables(tmp_path):
    db = tmp_path / "test.db"
    init_db(db)
    rows = {
        "set": [
            _row(
                "OP01-001",
                card_type="Leader",
                card_color="Red Green",
                life="5",
                card_cost=None,
                counter_amount=None,
            ),
            _row(
                "OP01-001",
                image_id="OP01-001_p1",
                card_type="Leader",
                card_color="Red Green",
                life="5",
                card_cost=None,
                counter_amount=None,
            ),
        ],
        "starter": [_row("ST01-002", card_color="Green", sub_types="Straw Hat Crew")],
    }
    with get_connection(db) as conn:
        load_cards(conn, rows)
        load_cards(conn, rows)  # reseeding must replace, not duplicate
        assert conn.execute("SELECT COUNT(*) FROM card_printings").fetchone()[0] == 3
        leader = conn.execute("SELECT * FROM cards WHERE id = 'OP01-001'").fetchone()
        assert (leader["color"], leader["life"], leader["name"]) == ("Red/Green", 5, "Roronoa Zoro")
        # Cards sharing at least one color with the leader.
        playable = conn.execute(
            """
            SELECT DISTINCT cc.card_id FROM card_colors cc
            JOIN card_colors lc ON lc.color = cc.color AND lc.card_id = 'OP01-001'
            WHERE cc.card_id != 'OP01-001'
            """
        ).fetchall()
        assert [r[0] for r in playable] == ["ST01-002"]
        types = conn.execute("SELECT type FROM card_types WHERE card_id = 'ST01-002'").fetchall()
        assert [r[0] for r in types] == ["Straw Hat Crew"]


ERRATA = "This card has been officially errata'd."
DISCLAIMER = (
    "DISCLAIMER: This card is a reprint of the pre-existing card in the OP09 set. The main "
    'difference between this card and the original print is the inclusion of "EN".'
)


def test_errata_marked_printing_wins_over_base_printing():
    rows = [
        _row("OP01-006", card_text="[On Play] Give -3000 power."),
        _row(
            "OP01-006",
            image_id="OP01-006_r1",
            set_id="PRB-01",
            card_text=f"[On Play] Give -2000 power.  {ERRATA}",
        ),
    ]
    cards, _ = canonicalize(rows, TypeOverrides())
    assert cards[0].card_text == "[On Play] Give -2000 power."
    assert cards[0].has_errata


def test_reprint_disclaimer_is_not_a_conflict():
    rows = [
        _row("OP09-088", card_text="Draw 2 cards."),
        _row(
            "OP09-088",
            image_id="OP09-088_r1",
            set_id="ST-27",
            card_text=f"Draw 2 cards.{DISCLAIMER}",
        ),
    ]
    rows.append(
        _row(
            "OP09-088",
            image_id="OP09-088_r2",
            set_id="PRB-02",
            card_text="Draw 2 cards. Disclaimer: This card was reprinted from the original set.",
        )
    )
    cards, report = canonicalize(rows, TypeOverrides())
    assert cards[0].card_text == "Draw 2 cards."
    assert not cards[0].has_errata
    assert not [c for c in report.conflicts if c.field == "card_text"]


def test_init_db_adds_has_errata_to_an_existing_database(tmp_path):
    db = tmp_path / "old.db"
    with get_connection(db) as conn:
        conn.execute(
            "CREATE TABLE cards (id TEXT PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL,"
            " color TEXT NOT NULL, cost INTEGER, power INTEGER, counter INTEGER, set_code TEXT,"
            " life INTEGER, attribute TEXT, card_text TEXT, types_raw TEXT)"
        )
    init_db(db)
    with get_connection(db) as conn:
        load_cards(conn, {"set": [_row("OP01-006", card_text=f"Draw 1 card. {ERRATA}")]})
        row = conn.execute("SELECT card_text, has_errata FROM cards").fetchone()
    assert (row["card_text"], row["has_errata"]) == ("Draw 1 card.", 1)


def test_promo_rows_only_supply_promo_cards(tmp_path):
    db = tmp_path / "test.db"
    init_db(db)
    rows = {
        "set": [_row("OP01-016", card_text="Base text.")],
        "promo": [
            _row(
                "OP01-016",
                set_id="OP01",
                card_name="Nami (Pirates Party Vol. 4)",
                card_text="Promo text.",
            ),
            _row("P-024", set_id="P", card_name="Bepo (One Piece Film Red)"),
        ],
    }
    with get_connection(db) as conn:
        load_cards(conn, rows)
        cards = {r["id"]: r for r in conn.execute("SELECT id, name, card_text FROM cards")}
        printings = conn.execute("SELECT COUNT(*) FROM card_printings").fetchone()[0]
    assert cards["OP01-016"]["card_text"] == "Base text."
    assert cards["P-024"]["name"] == "Bepo"
    assert printings == 3


def test_promo_base_row_only_counts_toward_the_majority(tmp_path):
    db = tmp_path / "test.db"
    init_db(db)
    printed = "[On K.O.] Place up to 1 Character with a cost of 3 or less."
    rows = {
        "starter": [_row("P-030", image_id="P-030_r1", set_id="ST-17", card_text=printed)],
        "promo": [
            _row("P-030", set_id="P", counter_amount="0", card_text=printed.replace("3", "4")),
            _row("P-030", image_id="P-030_pr1", set_id="P", card_text=printed),
        ],
    }
    with get_connection(db) as conn:
        load_cards(conn, rows)
        card = conn.execute("SELECT card_text, counter FROM cards").fetchone()
    assert (card["card_text"], card["counter"]) == (printed, 1000)


def test_named_type_references_in_text_confirm_types():
    vocab, guessed = build_type_vocab(
        ["Baroque Works", "Galley-La Company"],
        ['Add 1 "Baroque Works" type card.', "Your [Galley-La Company] type Characters."],
    )
    assert {"Baroque Works", "Galley-La Company"} <= vocab
    assert not guessed


def test_confirmed_types_are_not_reported_as_guesses():
    overrides = TypeOverrides(confirmed={"Accino Family": "EB02-004"})
    _, guessed = build_type_vocab(["Accino Family"], [], overrides)
    assert not guessed


def test_card_override_replaces_a_shared_wrong_string():
    raw = "The Sun Pirates Merfolk Fish-Man Island"
    overrides = TypeOverrides(
        confirmed={"The Sun Pirates": "", "Merfolk": "", "Fish-Man Island": ""},
        cards={"OP11-031": ["Fish-Man", "Fish-Man Island", "The Sun Pirates"]},
    )
    rows = [_row("OP11-024", sub_types=raw), _row("OP11-031", sub_types=raw)]
    cards, _ = canonicalize(rows, overrides)
    types = {c.id: set(c.types) for c in cards}
    assert types["OP11-024"] == {"The Sun Pirates", "Merfolk", "Fish-Man Island"}
    assert types["OP11-031"] == {"Fish-Man", "Fish-Man Island", "The Sun Pirates"}


def test_shipped_overrides_load_and_fix_checked_cards():
    overrides = TypeOverrides.load()
    assert overrides.cards["OP17-099"] == ["The Four Emperors", "Big Mom Pirates"]
    vocab, _ = build_type_vocab([], [], overrides)
    assert split_types("Barto Club Pirates Film Supernovas", vocab, overrides) == [
        "FILM",
        "Supernovas",
        "Barto Club",
    ]


def test_seed_stores_official_blocks(tmp_path):
    db = tmp_path / "test.db"
    init_db(db)
    rows = {"set": [_row("OP05-001"), _row("P-700", set_id="P")]}
    with get_connection(db) as conn:
        load_cards(conn, rows)
        blocks = dict(conn.execute("SELECT id, block FROM cards"))
    assert blocks == {"OP05-001": "2", "P-700": None}
