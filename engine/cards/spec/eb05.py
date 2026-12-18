from helpers import *

FM_OR_MERFOLK_LEADER = T("self", "leader", up=False, f=[any_of(tr("Fish-Man"), tr("Merfolk"))])
HAS_TRIGGER = {"filter": "hasTrigger", "value": True}
WISDOM = attr("wisdom")
TRIGGER_PLAY_IF_LOW_LIFE = eff("trigger", [{"action": "playThisCard", "condition": c_life("lte", 2)}], costs=[k_trash(1)])
k_reveal = lambda n, f: {"cost": "revealFromHand", "amount": n, "filters": f}
k_ko_own = lambda f: {"cost": "koCharacter", "amount": 1, "filters": f}
UNIVERSAL_LEADER = {"designatedEventsOnly": True, "rulesIdentity": {"allNames": True, "allTraits": True, "allAttributes": True}}

CARDS = {
    "EB05-001": card(effects=[
        eff("onPlay", [draw(2), play("hand", [CHAR, pw("lte", 2000)], n=2)], conditions=[c_ltrait("Supernovas")]),
        eff("activateMain", [power(OPP_LC([pw("gte", 6000)]), -1000, "untilEndOfOpponentNextEndPhase")], opt=True),
    ]),
    "EB05-002": card(effects=[eff("onPlay", [search(5, 2, [tr("Navy"), cost("gte", 2)]), discard(1)])]),
    "EB05-003": card(),
    "EB05-004": card(effects=[
        eff("onPlay", [draw(2)], costs=[k_reveal(2, [EVENT])]),
        eff("onKo", [play("hand", [CHAR, pw("lte", 6000)], playState="rested")]),
    ]),
    "EB05-005": card(effects=[
        eff("onPlay", [power(T("self", "character", 3, f=[tr("Revolutionary Army"), HAS_TRIGGER]), 2000)]),
        eff("activateMain", [power(OPP_C(), -2000)], costs=[K_TRASH_SELF]),
    ]),
    "EB05-006": card(effects=[eff("activateMain", [choice([power(ANY_C(), 3000)], [power(ANY_C(), -4000)])],
                                  costs=[{"cost": "addLifeToHand", "amount": 1, "position": "top"}], opt=True)]),
    "EB05-007": card(effects=[
        eff("onPlay", [draw(1)], costs=[k_reveal(3, [any_of(EVENT, tr("Punk Hazard"))])]),
        eff("endOfYourTurn", [power(SELF, 5000, "untilEndOfOpponentNextEndPhase")]),
    ]),
    "EB05-008": card(effects=[
        eff("main", [power(OPP_C([st("rested")]), -7000)], costs=[
            {"cost": "giveDon", "amount": 1, "recipientZones": ["leader"]}, k_reveal(2, [EVENT, color("red")])]),
        eff("counter", [power(MY_LC(), 4000, "thisBattle")], conditions=[c_not("character", [cost("gte", 5)])]),
    ]),
    "EB05-009": card(effects=[
        eff("main", [power(ALL_MY_C([bpw("lte", 4000)]), 1000, "untilEndOfOpponentNextEndPhase")]),
        eff("counter", [power(LEADER, 3000, "thisBattle")]),
    ]),
    # "without [Blocker]" needs the engine patch that adds `negate` to the hasKeyword filter.
    "EB05-010": card(effects=[
        eff("whenCharacterKod", [life_from_deck()], opt=True, eventFilter={
            "player": "self", "filters": [WISDOM, {"filter": "hasKeyword", "value": "blocker", "negate": True}]}),
        eff("activateMain", [active(T("self", "character", f=[WISDOM, pw("lte", 6000)]))], opt=True),
    ]),
    "EB05-011": card(effects=[eff("onPlay", [rest(OPP_C([cost("lte", 5)]))], conditions=[c_lname("Shirahoshi")],
                                  costs=[{"cost": "turnLifeFaceUp", "count": 1, "faceUp": False}])]),
    "EB05-012": card(effects=[eff("onPlay", [rest(OPP_C([cost("lte", 6)]))])]),
    "EB05-013": card(effects=[eff("onOpponentAttack", [power(FM_OR_MERFOLK_LEADER, 2000, "thisBattle")], costs=[k_rest_don(1)], opt=True)]),
    "EB05-014": card(effects=[
        eff("onPlay", [search(5, 2, [any_of(nm("Megalo"), tr("Neptunian"))], rem="trash")]),
        eff("activateMain", [kw(T("self", "character", f=[tr("Neptunian"), pw("lte", 6000)]), "rush")], costs=[K_REST]),
    ]),
    "EB05-015": card(),
    "EB05-016": card(effects=[
        eff("onPlay", [play("hand", [CHAR, cost("lte", 5), WISDOM])], conditions=[c_turn("your")]),
        eff("trigger", [rest(OPP_C([cost("lte", 6)]))]),
    ]),
    "EB05-017": card(effects=[eff("onOpponentAttack", [power(FM_OR_MERFOLK_LEADER, 4000, "thisBattle")],
                                  costs=[k_rest_don(1), K_TRASH_SELF])]),
    "EB05-018": card(effects=[eff("onPlay", [freeze(OPP_C([st("rested"), cost("lte", 6)]))])]),
    "EB05-019": card(effects=[
        eff("counter", [power(MY_LC([tr("Land of Wano")]), 4000, "thisBattle")], costs=[{"cost": "restCards", "amount": 1}]),
        eff("trigger", [play("hand", [CHAR, tr("Land of Wano"), pw("lte", 6000)])], conditions=[c_life("lte", 3, "opponent")]),
    ]),
    "EB05-020": card(effects=[eff("main", [draw(2)], costs=[{"cost": "restCards", "amount": 1,
                                                             "filters": [cat("leader"), nm("Shirahoshi")]}])]),
    "EB05-021": card(effects=[
        eff("onPlay", [draw(2), play("hand", [CHAR, tr("Cross Guild"), cost("lte", 8)]),
                       {"action": "playRestriction", "restriction": "cannotPlay", "filters": [CHAR], "duration": "thisTurn"}]),
        eff("whenAttacking", [negate(OPP_C())]),
    ]),
    "EB05-022": card(effects=[eff("onKo", [draw(2)])]),
    "EB05-023": card(effects=[eff("onPlay", [draw(3)], costs=[k_trash(2, [EVENT])])]),
    "EB05-024": card(permanent=[perm([kw(SELF, "blocker", "permanent"),
                                      {"action": "modifyCost", "target": SELF, "value": 2, "duration": "permanent"}],
                                     [c_ltrait("Impel Down")])]),
    "EB05-025": card(effects=[eff("onPlay", [search(3, 1, [tr("Impel Down")])]), TRIGGER_ON_PLAY]),
    "EB05-026": card(),
    "EB05-027": card(effects=[eff("onPlay", [draw(3), discard(2), to_bottom(ANY_C([cost("lte", 2)]))])]),
    "EB05-028": card(effects=[eff("onPlay", [discard(4, "opponent")], conditions=[c_hand("gte", 9, "opponent")])]),
    # Negating a Character that is then returned to hand changes nothing the simulator tracks, so only the return is modelled.
    "EB05-029": card(effects=[
        eff("main", [to_hand(OPP_C([cost("lte", 6)]))], costs=[k_trash(1)]),
        eff("trigger", [draw(2), discard(1)]),
    ]),
    "EB05-030": card(effects=[
        eff("main", [to_hand(ANY_C([cost("lte", 5)]))], conditions=[c_lname("Nami")]),
        eff("counter", [draw(1), power(MY_LC(), 1000)]),
    ]),
    "EB05-031": card(effects=[
        eff("onPlay", [{"action": "trashFromDeck", "player": "self", "amount": 10, "condition": c_ltrait("The Vinsmoke Family")}],
            costs=[k_don(1)]),
        eff("activateMain", [add_don(4, "active", cond=c_has("character", [bpw("gte", 8000)], "opponent"))], costs=[K_TRASH_SELF]),
    ]),
    "EB05-032": card(),
    "EB05-033": card(effects=[eff("onPlay", [draw(3), discard(2), add_don(4)], conditions=[
        c_ltrait("Straw Hat Crew"), {"condition": "donFieldComparison", "selfComparison": "lt", "difference": 6}])]),
    "EB05-034": card(effects=[eff("onPlay", [power(OPP_C(), -4000, cond=c_donfield("gte", 7))], costs=[k_don(2)])]),
    "EB05-035": card(effects=[eff("onPlay", [search(5, 2, [tr("SMILE")]), play("hand", [CHAR, tr("SMILE"), pw("lte", 5000)], n=2)],
                                  costs=[k_don(1)])]),
    "EB05-036": card(effects=[eff("onPlay", [draw(1), add_don(1)], conditions=[c_ltrait("Navy")])]),
    "EB05-037": card(effects=[eff("onPlay", [search(3, 1, [tr("Animal Kingdom Pirates")])])]),
    "EB05-038": card(effects=[eff("onPlay", [power(T("self", ["leader", "character"], f=[nm("Senor Pink")]), 3000)])]),
    "EB05-039": card(effects=[
        eff("main", [power(OPP_C(), -4000, cond=c_ltrait("The Vinsmoke Family"))], costs=[k_don(1)]),
        eff("counter", [power(LEADER, 4000, "thisBattle")], costs=[k_don(1)]),
    ]),
    "EB05-040": card(effects=[
        eff("main", [draw(3, cond=c_ltrait("Donquixote Pirates")), discard(1, cond=c_ltrait("Donquixote Pirates"))],
            costs=[{"cost": "returnDon", "amount": 1, "donState": "active"}]),
        eff("counter", [power(LEADER, 2000, "thisBattle")]),
    ]),
    "EB05-041": card(),
    "EB05-042": card(effects=[eff("onPlay", [draw(2), discard(2)])]),
    "EB05-043": card(effects=[eff("onKo", [choice([ko(OPP_C([cost("lte", 6)]))], [rest(OPP_C([cost("lte", 6)]))])])]),
    "EB05-044": card(effects=[eff("onPlay", [power(OPP_LEADER, -1000)], conditions=[
        c_ltrait("Baroque Works", "includes"), c_has("character", [cost("eq", 0)], "opponent")])]),
    "EB05-045": card(effects=[
        eff("onPlay", [ko(T("self", "character", f=[tri("Baroque Works")]))]),
        eff("onKo", [search(3, 1, [tri("Baroque Works")], rem="trash")]),
    ]),
    "EB05-046": card(
        permanent=[perm([kw(SELF, "blocker", "permanent"), power(SELF, 3000, "permanent")],
                        [c_has("character", [bpw("gte", 8000)], "opponent")])],
        effects=[eff("onOpponentAttack", [{"action": "setBasePower", "target": LEADER, "value": 7000, "duration": "thisTurn"}],
                     costs=[k_trash(1)], postCostConditions=[c_count("trash", "gte", 10)])],
    ),
    "EB05-047": card(permanent=[perm([{"action": "modifyCost", "target": SELF, "value": 12, "duration": "permanent"}])],
                     effects=[eff("onPlay", [play("trash", [CHAR, cost("lte", 2)])], costs=[k_trash(1)])]),
    "EB05-048": card(effects=[
        eff("main", [{"action": "cannotActivate", "target": T("opponent", "character", "all", f=[cost("eq", 0)]),
                      "keyword": "blocker", "duration": "thisTurn"}],
            costs=[k_rest_don(1), k_ko_own([tri("Baroque Works")])]),
        eff("counter", [power(LEADER, 3000, "thisBattle")]),
    ]),
    "EB05-049": card(effects=[
        eff("main", [{"action": "modifyCost", "target": OPP_C(), "value": -3, "duration": "thisTurn"}],
            costs=[k_ko_own([tr("Thriller Bark Pirates")])]),
        eff("counter", [power(MY_LC(), 4000, "thisBattle")], costs=[k_ko_own([tr("Thriller Bark Pirates")])]),
    ]),
    "EB05-050": card(effects=[eff("onPlay", [search(4, 1, [WISDOM])]), TRIGGER_ON_PLAY]),
    "EB05-051": card(effects=[
        eff("onPlay", [rest(OPP_C([{"filter": "dynamicCost", "comparison": "lte", "source": "totalLifeCount"}]))]),
        TRIGGER_PLAY_SELF,
    ]),
    # Replaces battle damage only; damage from effects still removes Life (engine/patches/card-mechanics.patch).
    "EB05-052": card(effects=[eff("trigger", [draw(2), discard(1)])],
                     replacement=[{**repl("takeDamage", trash_field(SELF)), "eventFilter": {"player": "self"}}]),
    "EB05-053": card(effects=[
        eff("whenAttacking", [{"action": "addToLife", "target": T("self", "hand"), "position": "top"}],
            conditions=[c_hand("gte", 9, "opponent")], opt=True),
        TRIGGER_PLAY_IF_LOW_LIFE,
    ]),
    "EB05-054": card(effects=[eff("trigger", [play("hand", [CHAR, tr("Big Mom Pirates"), pw("eq", 4000)], n=2)])]),
    "EB05-055": card(effects=[
        eff("onPlay", [life_from_deck()], conditions=[c_turn("your"), {"condition": "leaderAttribute", "attribute": "wisdom"}]),
        TRIGGER_PLAY_IF_LOW_LIFE,
    ]),
    "EB05-056": card(effects=[eff("onPlay", [draw(2, cond=c_lname("Nico Robin"))], costs=[k_trash(1, [HAS_TRIGGER])]), TRIGGER_PLAY_SELF]),
    "EB05-057": card(effects=[
        eff("activateMain", [give_rested_don(T("self", ["leader", "character"], up=False, f=[any_of(attr("special"), WISDOM)]))], opt=True),
        eff("trigger", [play("hand", [CHAR, pw("lte", 6000), HAS_TRIGGER])], conditions=[c_life("lte", 2)]),
    ]),
    "EB05-058": card(),
    "EB05-059": card(effects=[
        eff("main", [draw(1), {"action": "cannotBeKod", "target": ALL_MY_C([bpw("eq", 4000), tr("Big Mom Pirates")]),
                               "duration": "untilEndOfOpponentNextEndPhase", "restriction": "inBattle"}]),
        eff("trigger", [draw(1), play("hand", [CHAR, pw("eq", 4000), HAS_TRIGGER])]),
    ]),
    "EB05-060": card(effects=[
        eff("main", [life_from_deck()], costs=[{"cost": "trashCharacter", "amount": 1, "filters": [tr("Egghead"), cost("gte", 5)]}]),
        eff("counter", [power(MY_LC(), 4000, "thisBattle")], costs=[{"cost": "turnLifeFaceUp", "count": 1}]),
    ]),
    "EB05-061": card(
        replacement=[
            {**repl("removeFromField", {"action": "removeFromLife", "player": "self", "count": {"amount": 1}, "destination": "hand",
                                         "position": "top"},
                    target=T("self", "character", up=False, f=[bpw("lte", 6000)]), source=source, opt=True),
             "oncePerTurnKey": "eb05-061-nami"}
            for source in ("opponentEffect", "battle")
        ],
        effects=[eff("onPlay", [play("hand", [CHAR, color("red"), cost("lte", 2)])])],
    ),
    "P-700": card(**UNIVERSAL_LEADER),
    "P-800": card(**UNIVERSAL_LEADER),
    "P-900": card(**UNIVERSAL_LEADER),
}
