from helpers import *

AA = [tr("Animal"), tr("Alabasta")]
BW = tri("Baroque Works")
CP = tri("CP")
WS = tr("Water Seven")
HK = tr("Holy Knights of God")
CHAR_LE5K = [CHAR, pw("lte", 5000)]
LUFFY_LEADER = [nm("Monkey.D.Luffy")]
STAGE_DRAW = eff("onPlay", [draw(1), add_don(1)])
CP_TRIGGER_DRAW_BOTTOM8 = eff("trigger", [draw(1), to_bottom(ANY_C([cost("lte", 8)]))], conditions=[c_ltrait("CP", "includes")])
KO_OR_REST6 = lambda: choice([ko(OPP_C([cost("lte", 6)]))], [rest(OPP_C([cost("lte", 6)]))])
TRASH_STAGE_TO_HAND = to_hand(T("self", "trash", 2, f=[STAGE]))
PLAY_HK6_FROM_TRASH = play("trash", [CHAR, HK, cost("lte", 6)])
# "K.O. 1 of your Stages with a cost of 5 or less" (engine patch: koCharacter costs read Stages too).
K_KO_STAGE5 = {"cost": "koCharacter", "amount": 1, "filters": [STAGE, cost("lte", 5)]}

CARDS = {
    "OP18-001": card(
        permanent=[perm([kw(ALL_MY_C(AA), "rush", "permanent"), power(ALL_MY_C(AA), 1000, "permanent")])],
        effects=[eff("whenCharacterKod", [draw(1)], eventFilter={"player": "self", "filters": [tr("Alabasta")]}, opt=True)],
    ),
    "OP18-002": card(effects=[eff("onPlay", [draw(2)], costs=[k_trash(1, [tr("Alabasta")])])]),
    "OP18-003": card(),
    "OP18-004": card(permanent=[
        perm([kw(SELF, "rush", "permanent")], [c_power("gte", 5000)]),
        perm([kw(SELF, "banish", "permanent")], [c_power("gte", 6000)]),
        perm([kw(SELF, "unblockable", "permanent")], [c_power("gte", 7000)]),
    ]),
    "OP18-005": card(permanent=[perm([power(SELF, 1000, "permanent", valuePerCardGroup={
        "size": 1, "target": T("self", "character", "all", f=[nm("Kung Fu Jugon")])})], [c_turn("your")])]),
    "OP18-006": card(permanent=[perm([kw(SELF, "rush", "permanent"), power(SELF, 1000, "permanent")],
                                     [c_has("field", [nm("Nefeltari Vivi")])])]),
    "OP18-007": card(permanent=[perm([kw(SELF, "banish", "permanent"), power(SELF, 1000, "permanent")], [c_ltrait("Navy")])]),
    "OP18-008": card(
        permanent=[perm([kw(SELF, "rush", "permanent")], [c_ltrait("Alabasta")])],
        effects=[eff("onPlay", [draw(2), kw(SELF, "banish")], costs=[k_trash(1, CHAR_LE5K)])],
    ),
    "OP18-009": card(keywords=["rush"], effects=[eff("activateMain", [play("hand", [nm("Karoo"), CHAR], cond=c_donfield("gte", 9))],
                                                     costs=[K_TRASH_SELF])]),
    "OP18-010": card(effects=[eff("onKo", [to_hand(T("self", "trash", f=[CHAR, pw("lte", 4000)]))])]),
    "OP18-011": card(permanent=[
        perm([power(ALL_MY_C(AA), 1000, "permanent")]),
        perm([kw(SELF, "blocker", "permanent"), power(SELF, 6000, "permanent")], [c_turn("opponent")]),
    ]),
    "OP18-012": card(effects=[eff("whenAttacking", [power(T("self", "character", f=AA), 1000)])]),
    "OP18-013": card(
        permanent=[perm([kw(SELF, "rush", "permanent")], [c_ltrait("Alabasta")])],
        effects=[eff("onPlay", [draw(2), trash_field(OPP_C([bpw("lte", 3000)]))], costs=[k_trash(1, CHAR_LE5K)])],
    ),
    "OP18-014": card(effects=[eff("whenAttacking", [kw(T("self", "character", f=[tr("Alabasta")]), "rush")])]),
    "OP18-015": card(effects=[eff("onOpponentAttack", [power(OPP_LC(), -3000, cond=c_ltrait("Alabasta"))], costs=[K_TRASH_SELF])]),
    "OP18-016": card(keywords=["banish"], effects=[eff("onKo", [play("hand", [CHAR, tr("Alabasta"), pw("lte", 6000)])])]),
    "OP18-017": card(
        replacement=[repl("removeFromField", power(LEADER, -2000), target=T("self", "character", up=False, f=[tr("Alabasta")]),
                          source="opponentEffect", opt=True)],
        effects=[eff("whenAttacking", [kw(T("self", "character", f=[tr("Alabasta")]), "rush")])],
    ),
    "OP18-018": card(effects=[
        eff("main", [power(ALL_MY_C([tr("Alabasta")]), 1000)]),
        eff("trigger", [power(MY_LC(), 2000)]),
    ]),
    "OP18-019": card(effects=[
        eff("main", [power(OPP_C(), -3000, cond=c_not("character", [bpw("gte", 7000)]))]),
        eff("counter", [power(LEADER, 3000, "thisBattle")]),
    ]),
    # The printed cost "add all of your Life cards to your hand" is modelled as an optional first step.
    "OP18-020": card(effects=[eff("counter", [{"action": "optional", "actions": [
        {"action": "removeFromLife", "player": "self", "count": {"amount": "all"}, "destination": "hand"},
        power(OPP_LEADER, -5000, cond=c_lname("Nefeltari Vivi")),
        power(T("opponent", "character", "all"), -5000, cond=c_lname("Nefeltari Vivi")),
    ]}])]),
    # +3000 Counter on Stages in hand needs the engine patch that lets Stage cards counter.
    "OP18-021": card(
        permanent=[perm([{"action": "modifyCounter", "target": T("self", "hand", "all", f=[STAGE]), "value": 3000}])],
        effects=[eff("activateMain", [play("hand", [STAGE, cost("lte", 5)])], costs=[k_don(1)], opt=True)],
    ),
    "OP18-022": card(effects=[eff("whenAttacking", [{"action": "optional", "actions": [
        active(SELF_LEADER), freeze(SELF_LEADER, refreshPlayer="self")]}], conditions=[c_don(3)], opt=True)]),
    "OP18-023": card(effects=[eff("onPlay", [kw(MY_LC([tr("East Blue")]), "banish")])]),
    "OP18-024": card(keywords=["blocker"], effects=[eff("endOfYourTurn", [active(LEADER)], costs=[K_TRASH_SELF])]),
    "OP18-025": card(effects=[eff("endOfYourTurn", [active(LEADER)], conditions=[c_state("rested")])]),
    "OP18-026": card(replacement=[repl("removeFromField", {"action": "trashThisCard"},
                                       target=T("self", "character", up=False, f=[tr("Straw Hat Crew")]), source="opponentEffect")]),
    "OP18-027": card(
        permanent=[perm([{"action": "setBasePower", "target": T("self", "leader", up=False, f=[
            nm("Monkey.D.Luffy"), st("active"), {"filter": "attachedDon", "comparison": "gte", "value": 3}]),
            "value": 7000, "duration": "permanent"}], [c_turn("opponent")])],
        effects=[eff("onPlay", [active(T("self", "costArea", 2)), no_rest(OPP_C([cost("lte", 6)]))])],
    ),
    "OP18-028": card(effects=[eff("activateMain", [active(T("self", "leader", up=False, f=LUFFY_LEADER))],
                                  costs=[{"cost": "restCards", "amount": 1, "filters": [nm("Gonbe"), CHAR]}, K_REST])]),
    "OP18-029": card(keywords=["rush"], effects=[eff("whenAttacking", [
        give_rested_don(LEADER, 3), active(SELF), freeze(SELF, refreshPlayer="self")], opt=True)]),
    "OP18-030": card(permanent=[perm([power(SELF, -2000, "permanent")], [c_turn("opponent"), c_state("rested")])]),
    "OP18-031": card(
        replacement=[repl("removeFromField", rest(SELF), target=T("self", "character", up=False), source="opponentEffect",
                          conditions=[c_turn("opponent")])],
        effects=[eff("endOfYourTurn", [active(T("self", ["leader", "character", "stage"], f=[WS])), active(T("self", "costArea"))])],
    ),
    "OP18-032": card(effects=[
        eff("onPlay", [freeze(OPP_C([st("rested"), pw("lte", 8000)]))]),
        eff("onKo", [freeze(OPP_C([st("rested"), pw("lte", 8000)]))]),
    ]),
    "OP18-033": card(keywords=["blocker"], effects=[eff("endOfYourTurn", [active(T("self", "character"))], costs=[K_TRASH_SELF])]),
    "OP18-034": card(effects=[eff("onPlay", [
        play("hand", [any_of(tr("The Franky Family"), tr("Straw Hat Crew")), any_of(CHAR, STAGE), cost("lte", 5)]),
        rest(OPP_C([cost("lte", 6)]), cond=c_has("stage", [cost("gte", 5)])),
    ])]),
    "OP18-035": card(),
    "OP18-036": card(effects=[eff("endOfYourTurn", [draw(1), active(LEADER)], costs=[K_TRASH_SELF])]),
    "OP18-037": card(keywords=["blocker"], effects=[eff("onKo", [rest(T("opponent", ["leader", "character", "stage", "costArea"]))])]),
    "OP18-038": card(effects=[
        eff("main", [search(5, 1, [any_of(nm("Sogeking"), tr("Straw Hat Crew"))])]),
        eff("trigger", [draw(1)]),
    ]),
    "OP18-039": card(effects=[eff("counter", [
        power(T("self", ["leader", "character"], f=[nm("Monkey.D.Luffy")]), 2000, "thisBattle"),
        draw(1, cond=c_has("leader", [st("active")])),
    ])]),
    "OP18-040": card(effects=[
        eff("main", [ko(OPP_C([st("rested"), cost("lte", 7)]))]),
        eff("trigger", [rest(OPP_C([cost("lte", 7)]))]),
    ]),
    "OP18-041": card(effects=[eff("whenCharacterKod", [draw(1), discard(1, "opponent")],
                                  eventFilter={"player": "self", "filters": [BW, bpw("gte", 3000)]})]),
    "OP18-042": card(effects=[
        eff("onKo", [draw(1)]),
        eff("activateMain", [give_rested_don(T("self", ["leader", "character"], up=False, f=[tr("Dressrosa")]))], opt=True),
    ]),
    "OP18-043": card(),
    "OP18-044": card(permanent=[don_x1_power()], effects=[eff("onPlay", [draw(1), discard(1)])]),
    "OP18-045": card(
        alternateNames=["Sanji"],
        permanent=[perm([power(SELF, 1000, "permanent", valuePerCardGroup={"size": 5, "target": T("self", "trash", "all", f=[EVENT])})])],
    ),
    "OP18-046": card(effects=[
        eff("onPlay", [draw(2), give_rested_don(T("self", ["leader", "character"], "all"), 2, distribution="each")]),
        eff("onOpponentAttack", [{"action": "setBasePower", "target": T("self", "leader", up=False, f=[BW]), "value": 7000,
                                  "duration": "thisTurn"}], costs=[k_trash(1)]),
    ]),
    "OP18-047": card(effects=[eff("onPlay", [kw(T("self", "leader", up=False, f=[any_of(tr("Cross Guild"), BW)]), "unblockable")])]),
    "OP18-048": card(keywords=["rush"], effects=[eff("onPlay", [play("hand", [CHAR, BW, cost("lte", 5)])])]),
    "OP18-049": card(effects=[eff("onPlay", [search(5, 1, [BW]), give_rested_don(T("self", ["leader", "character"], up=False))])]),
    "OP18-050": card(keywords=["blocker"], effects=[eff("onPlay", [no_attack(OPP_C([cost("lte", 7)]))],
                                                        conditions=[c_ltrait("Baroque Works", "includes")])]),
    "OP18-051": card(permanent=[don_x1_power()], effects=[eff("onPlay", [{
        "action": "returnToDeck", "position": "bottom", "target": T("any", "character", 2),
        "targetGroups": [ANY_C([cost("lte", 6)]), ANY_C([cost("lte", 5)])]}], costs=[k_rest_don(5)])]),
    "OP18-052": card(permanent=[don_x1_power()], effects=[eff("onPlay", [play("hand", [CHAR, BW, cost("lte", 3)])])]),
    "OP18-053": card(permanent=[don_x1_power()], effects=[eff("onPlay", [
        {"action": "rearrangeDeck", "player": "self", "count": 3, "position": "topOrBottom"}])]),
    "OP18-054": card(permanent=[don_x1_power()], replacement=[repl(
        "removeFromField", discard(1), target=T("self", "character", up=False, f=[BW]), source="opponentEffect",
        conditions=[c_turn("opponent")], opt=True)]),
    "OP18-055": card(permanent=[don_x1_power()], effects=[eff("onPlay", [to_hand(OPP_C([cost("lte", 2)]))])]),
    "OP18-056": card(permanent=[don_x1_power()], effects=[eff("onPlay", [discard(1, "opponent")], costs=[
        {"cost": "returnCharacterToDeck", "amount": 1, "position": "bottom", "player": "self",
         "filters": [BW, {"filter": "excludeSelf"}]}])]),
    "OP18-057": card(effects=[
        eff("main", [to_hand(ANY_C([cost("lte", 5)]))], costs=[k_rest_don(3)]),
        eff("counter", [power(LEADER, 3000, "thisBattle")]),
    ]),
    "OP18-058": card(effects=[
        eff("main", [to_bottom(ANY_C([cost("lte", 4)]))], costs=[{"cost": "returnCharacter", "amount": 1}]),
        TRIGGER_MAIN,
    ]),
    "OP18-059": card(effects=[
        eff("main", [draw(2)], costs=[k_rest_don(1), k_trash(1, [BW])]),
        eff("counter", [power(MY_LC(), 3000, "thisBattle")], costs=[k_trash(1)]),
    ]),
    "OP18-060": card(effects=[
        eff("whenYouPlayCharacter", [draw(2), discard(1)], conditions=[{"condition": "triggerEventFromZone", "zone": "trash"}], opt=True),
        eff("activateMain", [add_don(1, "active", cond=c_has("character", [bpw("gte", 8000)]))], costs=[k_trash(1)], opt=True),
    ]),
    "OP18-061": card(effects=[eff("onPlay", [search(5, 2, [any_of(STAGE, WS)])])]),
    "OP18-062": card(),
    "OP18-063": card(effects=[eff("onPlay", [add_don(1)], costs=[K_KO_STAGE5])]),
    "OP18-064": card(effects=[
        eff("onPlay", [no_attack(OPP_C([bpw("lte", 7000)])), no_attack(OPP_C([bpw("lte", 5000)]))],
            costs=[k_don(1)], conditions=[c_turn("your")]),
        eff("onKo", [play_self_from_trash()], costs=[k_don(1)]),
    ]),
    "OP18-065": card(keywords=["blocker"], effects=[eff("onPlay", [play("trash", [CHAR, tr("Celestial Dragons"), pw("lte", 6000)])],
                                                        costs=[k_don(1)])]),
    "OP18-066": card(effects=[eff("activateMain", [kw(SELF, "rush")], costs=[K_KO_STAGE5])]),
    "OP18-067": card(effects=[eff("onPlay", [draw(2)], costs=[k_trash(1, [tr("Big Mom Pirates")])])]),
    "OP18-068": card(
        replacement=[repl("ko", {"action": "returnDon", "player": "self", "amount": 1}, target_self=True, opt=True)],
        effects=[eff("onPlay", [no_rest(OPP_C([cost("lte", 7)]))], costs=[k_don(1)])],
    ),
    "OP18-069": card(replacement=[repl("ko", {"action": "sequence", "actions": [
        {"action": "returnDon", "player": "self", "amount": 1}, rest(SELF)]},
        target=T("self", "character", up=False, f=[tr("The Franky Family")]))]),
    "OP18-070": card(effects=[eff("onPlay", [TRASH_STAGE_TO_HAND], costs=[k_don(1), k_trash(1)])]),
    "OP18-071": card(
        replacement=[repl("removeFromField", {"action": "returnDon", "player": "self", "amount": 1},
                          target=T("self", "character", up=False, f=[tr("Donquixote Pirates")]), source="opponentEffect", opt=True)],
        permanent=[perm([kw(SELF, "blocker", "permanent"), power(SELF, 2000, "permanent")], [c_turn("opponent"), c_lname("Sugar")])],
    ),
    "OP18-072": card(keywords=["blocker"], effects=[eff("activateMain", [power(OPP_C(), -3000, cond=C_PLAYED)],
                                                        costs=[K_KO_STAGE5], opt=True)]),
    "OP18-073": card(),
    "OP18-074": card(effects=[
        eff("counter", [power(MY_LC(), 4000, "thisBattle", cond=c_has("stage", [cost("gte", 5)]))]),
        eff("trigger", [TRASH_STAGE_TO_HAND], costs=[k_don(1)]),
    ]),
    "OP18-075": card(effects=[STAGE_DRAW, eff("activateMain", [active(T("self", "character", f=[tr("Straw Hat Crew"), pw("lte", 7000)]))],
                                               costs=[k_don(2), K_REST])]),
    "OP18-076": card(effects=[STAGE_DRAW, eff("onOpponentAttack", [
        power(T("self", "leader", up=False, f=[pw("lte", 5000)]), 1000),
        power(T("self", "character", 2), 1000),
    ], costs=[K_REST])]),
    "OP18-077": card(effects=[STAGE_DRAW, eff("activateMain", [kw(T("self", "character", f=[tr("Straw Hat Crew")]), "rushCharacter")],
                                               costs=[K_REST])]),
    "OP18-078": card(effects=[STAGE_DRAW, eff("activateMain", [give_rested_don(T("self", ["leader", "character"], 4), 1,
                                                                              distribution="each")], costs=[K_REST])]),
    "OP18-079": card(effects=[eff("activateMain", [life_from_deck()], costs=[k_rest_don(2), K_REST, k_trash(1, [CP])])]),
    "OP18-080": card(effects=[
        eff("whenCardsTrashedFromHandByEffect", [draw(1)], conditions=[c_turn("your"), c_count("character", "lte", 1, [nm("Van Augur")])],
            eventFilter={"player": "self", "causedBy": "self", "sourceFilters": [cat("leader"), nm("Marshall.D.Teach")],
                         "minimumAmount": 1}, opt=True),
        eff("onKo", [draw(1)]),
    ]),
    "OP18-081": card(
        permanent=[perm([kw(SELF, "doubleAttack", "permanent"), kw(SELF, "blocker", "permanent")],
                        [c_has("character", [nm("Gecko Moria")])])],
        effects=[eff("trigger", [play("trash", [CHAR, tr("Thriller Bark Pirates"), cost("lte", 4)], playState="rested")])],
    ),
    "OP18-082": card(effects=[
        eff("whenAttacking", [{"action": "setBasePowerFrom", "target": SELF, "source": OPP_LEADER, "duration": "thisTurn"}]),
        eff("onKo", [play_self_from_trash(c_ltrait("Blackbeard Pirates"), rested=True)], costs=[k_trash(1)]),
    ]),
    "OP18-083": card(effects=[
        eff("onPlay", [play("trash", [nm("Sleeptids"), CHAR])], conditions=[c_turn("your")]),
        eff("onKo", [play_self_from_trash()], costs=[k_trash(2)]),
    ]),
    "OP18-084": card(effects=[
        eff("onPlay", [search(4, 1, [HK], rem="trash")]),
        eff("activateMain", [PLAY_HK6_FROM_TRASH], costs=[k_rest_don(4)]),
    ]),
    "OP18-085": card(effects=[eff("activateMain", [choice(*[[kw(T("self", "character", f=[nm("Saint Shamrock")]), k)]
                                                            for k in ("rush", "banish", "unblockable")])], costs=[K_SELF_TO_HAND])]),
    "OP18-086": card(permanent=[perm([{"action": "modifyCost", "target": SELF, "value": 12, "duration": "permanent"}])],
                     effects=[eff("onKo", [ko(OPP_C([cost("lte", 4)]))])]),
    "OP18-087": card(permanent=[
        perm([{"action": "modifyCost", "target": SELF, "value": 12}]),
        perm([power(SELF, 2000, "permanent")], [c_not("character", [cost("lt", 12)])]),
    ]),
    "OP18-088": card(effects=[
        eff("onPlay", [ko(OPP_C([bcost("lte", 4)]))], conditions=[c_turn("your"), c_donfield("gte", 6)]),
        eff("onKo", [play_self_from_trash()], costs=[k_trash(2)]),
    ]),
    "OP18-089": card(permanent=[perm([{"action": "modifyCost", "target": SELF, "value": 12, "duration": "permanent"}])],
                     effects=[eff("onPlay", [discard(1, "opponent")], costs=[k_trash(1)])]),
    "OP18-090": card(),
    "OP18-091": card(permanent=[perm([{"action": "modifyCost", "target": SELF, "value": 12, "duration": "permanent"}])],
                     effects=[eff("whenAttacking", [to_hand(T("self", "trash", f=[CHAR, cost("lte", 2)]))], costs=[k_trash(1)])]),
    "OP18-092": card(permanent=[
        perm([power(SELF, 3000, "permanent")], [{"condition": "existsOnField", "zone": "character", "filters": [cost("gte", 12)]}]),
        perm([kw(SELF, "rush", "permanent")], [c_count("trash", "gte", 10)]),
    ]),
    "OP18-093": card(keywords=["blocker"], deckBuildingRules=[{"rule": "unlimitedCopies"}]),
    "OP18-094": card(effects=[eff("main", [search(5, 1, [tr("Elbaph")])]), eff("trigger", [draw(1)])]),
    "OP18-095": card(effects=[eff("main", [search(5, 1, [any_of(nm("Sleeptids"), HK)])], conditions=[c_ltrait("Celestial Dragons")]),
                              TRIGGER_MAIN]),
    "OP18-096": card(effects=[
        eff("main", [PLAY_HK6_FROM_TRASH], costs=[k_rest_don(3)]),
        eff("counter", [power(MY_LC(), 4000, "thisBattle")], conditions=[c_count("trash", "gte", 10)]),
    ]),
    "OP18-097": card(
        permanent=[perm([{"action": "modifyCost", "paymentOnly": True, "value": -1, "target": T(
            "self", "hand", "all", f=[CHAR, any_of(HK, tr("Five Elders")), cost("gte", 2)])}], [c_ltrait("Celestial Dragons")])],
        effects=[eff("onPlay", [draw(1), {"action": "trashFromDeck", "player": "self", "amount": 2}])],
    ),
    "OP18-098": card(keywords=["unblockable"]),
    "OP18-099": card(effects=[eff("onPlay", [life_from_hand_faceup([CP])]), CP_TRIGGER_DRAW_BOTTOM8]),
    "OP18-100": card(effects=[
        eff("onPlay", [draw(1), life_from_hand_faceup([CP])]),
        eff("trigger", [draw(1), rest(OPP_LC())], conditions=[c_ltrait("CP", "includes")]),
    ]),
    "OP18-101": card(effects=[
        eff("onKo", [life_from_hand_faceup([CP])]),
        eff("trigger", [KO_OR_REST6()], conditions=[c_ltrait("CP", "includes")]),
    ]),
    "OP18-102": card(),
    "OP18-103": card(effects=[eff("onKo", [life_from_deck(), trash_opp_life()]), CP_TRIGGER_DRAW_BOTTOM8]),
    "OP18-104": card(keywords=["banish"]),
    "OP18-105": card(effects=[eff("trigger", [{"action": "revealFromHand", "player": "self", "amount": 1, "upTo": True,
                                                "filters": [CP, xn("Spandam")],
                                                "thenActions": [{"action": "activateEffect", "effectTrigger": "trigger",
                                                                 "previousActionTargets": True}]}],
                                  conditions=[c_ltrait("CP", "includes")])]),
    "OP18-106": card(keywords=["doubleAttack"]),
    "OP18-107": card(keywords=["blocker"], effects=[eff("trigger", [to_bottom(ANY_C([cost("lte", 5)]))],
                                                        conditions=[c_ltrait("CP", "includes")])]),
    "OP18-108": card(effects=[
        eff("onPlay", [draw(2)], costs=[k_trash(1, [CP])]),
        eff("activateMain", [power(T("self", ["leader", "character"], f=[nm("Spandam")]), 1000)], costs=[K_REST]),
    ]),
    "OP18-109": card(keywords=["blocker"], effects=[eff("trigger", [KO_OR_REST6()], conditions=[c_ltrait("CP", "includes")])]),
    "OP18-110": card(effects=[
        eff("onPlay", [search(4, 1, [CP, xn("Blueno")])]),
        eff("trigger", [draw(1), ko(OPP_C([cost("lte", 2)]))]),
    ]),
    "OP18-111": card(keywords=["rush"]),
    "OP18-112": card(keywords=["blocker"]),
    "OP18-113": card(effects=[eff("onPlay", [trash_opp_life()]), eff("onKo", [trash_opp_life()]), CP_TRIGGER_DRAW_BOTTOM8]),
    "OP18-114": card(effects=[
        eff("onPlay", [{"action": "rearrangeLife", "player": "self"}]),
        eff("trigger", [to_bottom(ANY_C([cost("lte", 5)]))], conditions=[c_ltrait("CP", "includes")]),
    ]),
    "OP18-115": card(effects=[
        eff("main", [ko(OPP_C([cost("lte", 5)]))]),
        eff("trigger", [draw(1), to_bottom(ANY_C([cost("lte", 7)]))], conditions=[c_ltrait("CP", "includes")]),
    ]),
    "OP18-116": card(effects=[
        eff("counter", [power(MY_LC(), 3000, "thisBattle")], costs=[k_trash(1)]),
        eff("trigger", [rest(OPP_C())], conditions=[c_ltrait("CP", "includes")]),
    ]),
    # The printed cost "trash all of your Life cards" is modelled as an optional first step.
    "OP18-117": card(effects=[eff("main", [{"action": "optional", "actions": [
        {"action": "removeFromLife", "player": "self", "count": {"amount": "all"}, "destination": "trash"},
        {"action": "sequence", "condition": c_lname("Spandam"), "actions": [
            trash_field(T("both", "character", "all")),
            play(["deck", "trash"], [CHAR, tr("Vice Admiral")], n=5, differentNames=True),
            {"action": "shuffleDeck", "player": "self"},
        ]},
    ]}])]),
    "OP18-118": card(effects=[
        eff("onPlay", [active(T("self", "costArea", 3)), no_rest(OPP_C())]),
        eff("endOfYourTurn", [active(T("self", ["leader", "character", "stage"], f=[WS]))]),
    ]),
    "OP18-119": card(effects=[
        eff("onKo", [play_self_from_trash()], costs=[k_trash(1)]),
        eff("activateMain", [PLAY_HK6_FROM_TRASH], conditions=[C_PLAYED], opt=True),
    ]),
}
