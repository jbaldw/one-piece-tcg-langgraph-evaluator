"""Small builders for the engine's declarative card effects (see packages/types/src/effect)."""


def T(player, zones, n=1, up=True, f=None, **kw):
    t = {"player": player, "zones": zones if isinstance(zones, list) else [zones], "count": {"amount": n}}
    if up and n != "all":
        t["count"]["upTo"] = True
    if f:
        t["filters"] = f
    t.update(kw)
    return t


SELF = {"player": "self", "zones": ["character"], "count": {"amount": 1}, "self": True}
SELF_LEADER = {"player": "self", "zones": ["leader"], "count": {"amount": 1}, "self": True}
SELF_STAGE = {"player": "self", "zones": ["stage"], "count": {"amount": 1}, "self": True}
LEADER = {"player": "self", "zones": ["leader"], "count": {"amount": 1}}
OPP_LEADER = {"player": "opponent", "zones": ["leader"], "count": {"amount": 1}}
MY_LC = lambda f=None: T("self", ["leader", "character"], f=f)
OPP_C = lambda f=None, n=1: T("opponent", "character", n, f=f)
OPP_LC = lambda f=None: T("opponent", ["leader", "character"], f=f)
ANY_C = lambda f=None: T("any", "character", f=f)
ALL_MY_C = lambda f=None: T("self", "character", "all", f=f)


def tr(v, m="exact"):
    return {"filter": "trait", "value": v, "match": m}


def tri(v):
    return tr(v, "includes")


def _cmp(name):
    return lambda op, v: {"filter": name, "comparison": op, "value": v}


cost, bcost, pw, bpw = _cmp("cost"), _cmp("baseCost"), _cmp("power"), _cmp("basePower")
nm = lambda v: {"filter": "name", "value": v}
xn = lambda v: {"filter": "excludeName", "value": v}
cat = lambda v: {"filter": "cardCategory", "value": v}
st = lambda v: {"filter": "state", "value": v}
color = lambda v: {"filter": "color", "value": v}
attr = lambda v: {"filter": "attribute", "value": v}
any_of = lambda *fs: {"filter": "anyOf", "filters": list(fs)}
groups = lambda *gs: {"filter": "anyOf", "groups": [list(g) for g in gs]}
CHAR = cat("character")
STAGE = cat("stage")
EVENT = cat("event")

# conditions
c_turn = lambda v: {"condition": "turn", "value": v}
c_ltrait = lambda v, m="exact": {"condition": "leaderTrait", "trait": v, "match": m}
c_lname = lambda v: {"condition": "leaderName", "name": v}
c_don = lambda n: {"condition": "donAttached", "amount": n}
c_has = lambda zone, f, player="self": {"condition": "hasCard", "player": player, "zone": zone, "filters": f}
c_not = lambda zone, f, player="self": {"condition": "notHasCard", "player": player, "zone": zone, "filters": f}
c_count = lambda zone, op, v, f=None, player="self": {
    "condition": "zoneCount", "player": player, "zone": zone, "comparison": op, "value": v, **({"filters": f} if f else {})}
c_donfield = lambda op, v, player="self": {"condition": "donFieldCount", "player": player, "comparison": op, "value": v}
c_life = lambda op, v, player="self": {"condition": "lifeCount", "player": player, "comparison": op, "value": v}
c_hand = lambda op, v, player="self": {"condition": "handCount", "player": player, "comparison": op, "value": v}
c_state = lambda v: {"condition": "cardState", "target": "this", "property": "state", "comparison": "eq", "value": v}
c_power = lambda op, v: {"condition": "cardState", "target": "this", "property": "power", "comparison": op, "value": v}
c_and = lambda *cs: {"condition": "compound", "operator": "and", "conditions": list(cs)}
c_or = lambda *cs: {"condition": "compound", "operator": "or", "conditions": list(cs)}
C_PLAYED = {"condition": "playedThisTurn"}

# costs
k_trash = lambda n=1, f=None: {"cost": "trashFromHand", "amount": n, **({"filters": f} if f else {})}
k_don = lambda n=1: {"cost": "returnDon", "amount": n}
k_rest_don = lambda n=1: {"cost": "restDon", "amount": n}
K_REST = {"cost": "restThisCard"}
K_TRASH_SELF = {"cost": "trashThisCard"}
K_SELF_TO_HAND = {"cost": "returnThisToHand"}


def _c(a, cond):
    if cond:
        a["condition"] = cond
    return a


# actions
def power(t, v, dur="thisTurn", cond=None, **kw):
    return _c({"action": "modifyPower", "target": t, "value": v, "duration": dur, **kw}, cond)


def kw(t, k, dur="thisTurn", cond=None):
    return _c({"action": "grantKeyword", "target": t, "keyword": k, "duration": dur}, cond)


def draw(n, cond=None, player="self"):
    return _c({"action": "draw", "player": player, "amount": n}, cond)


def discard(n=1, player="self", cond=None):
    return _c({"action": "trashFromHand", "player": player, "amount": n}, cond)


def play(zone, f=None, n=1, up=True, cond=None, **kw_):
    a = {"action": "play", "source": {"player": "self", "zone": zone}, "count": {"amount": n, **({"upTo": True} if up else {})}}
    if f:
        a["filters"] = f
    a.update(kw_)
    return _c(a, cond)


def play_self_from_trash(cond=None, rested=False):
    a = {"action": "play", "source": {"player": "self", "zone": "trash"}, "count": {"amount": 1}, "self": True}
    if rested:
        a["playState"] = "rested"
    return _c(a, cond)


def act(name, t, cond=None, **kw_):
    return _c({"action": name, "target": t, **kw_}, cond)


ko = lambda t, cond=None: act("ko", t, cond)
rest = lambda t, cond=None: act("rest", t, cond)
active = lambda t, cond=None: act("setActive", t, cond)
to_hand = lambda t, cond=None: act("returnToHand", t, cond)
to_bottom = lambda t, cond=None: act("returnToDeck", t, cond, position="bottom")
trash_field = lambda t, cond=None: act("trashFromField", t, cond)
freeze = lambda t, cond=None, **k: act("freeze", t, cond, **k)
no_rest = lambda t, dur="untilEndOfOpponentNextEndPhase", cond=None: act("cannotBeRested", t, cond, duration=dur)
no_attack = lambda t, dur="untilEndOfOpponentNextEndPhase", cond=None: act("cannotAttack", t, cond, duration=dur)
negate = lambda t, dur="thisTurn", cond=None: act("negateEffects", t, cond, duration=dur)


def search(look, n, f=None, rem="bottom", dest="hand", cond=None):
    a = {"action": "search", "lookCount": look, "source": {"player": "self", "zone": "deck"},
         "revealCount": {"amount": n, "upTo": True}, "revealDestination": dest, "remainderPosition": rem}
    if f:
        a["revealFilters"] = f
    return _c(a, cond)


def add_don(n=1, state="rested", cond=None):
    return _c({"action": "addDon", "count": {"amount": n, "upTo": True}, "state": state}, cond)


def give_rested_don(t, n=1, cond=None, **k):
    return _c({"action": "giveDon", "target": t, "count": {"amount": n, "upTo": True}, "donState": "rested", **k}, cond)


def life_from_deck(cond=None):
    return _c({"action": "addToLife", "target": T("self", "deck"), "position": "top"}, cond)


def life_from_hand_faceup(f, cond=None):
    return _c({"action": "addToLife", "target": T("self", "hand", f=f), "position": "choice", "faceUp": True}, cond)


def trash_opp_life(cond=None):
    return _c({"action": "removeFromLife", "player": "opponent", "count": {"amount": 1, "upTo": True},
               "destination": "trash", "position": "top"}, cond)


def choice(*options, cond=None):
    return _c({"action": "choice", "options": [list(o) for o in options]}, cond)


def don_x1_power(v=1000):
    return {"conditions": [c_don(1)], "actions": [power(SELF, v, "permanent")]}


# effect blocks
def eff(trigger, actions, costs=None, conditions=None, optional=None, opt=False, **kw_):
    b = {"trigger": trigger}
    if conditions:
        b["conditions"] = conditions
    if costs:
        b["costs"] = costs
    b["actions"] = actions
    if optional or (optional is None and costs):
        b["optional"] = True
    if opt:
        b["oncePerTurn"] = True
    b.update(kw_)
    return b


def perm(actions, conditions=None):
    p = {}
    if conditions:
        p["conditions"] = conditions
    p["actions"] = actions
    return p


def card(keywords=None, effects=None, permanent=None, replacement=None, **extra):
    out = {}
    if keywords:
        out["keywords"] = keywords
    if effects:
        out["effects"] = effects
    if permanent:
        out["permanentEffects"] = permanent
    if replacement:
        out["replacementEffects"] = replacement
    out.update(extra)
    return out


def repl(event, action, target=None, source=None, conditions=None, opt=False, target_self=False):
    r = {"replacedEvent": event}
    if target:
        r["target"] = target
    if source:
        r["source"] = source
    if target_self:
        r["eventFilter"] = {"targetSelf": True}
    if conditions:
        r["conditions"] = conditions
    r["replacementAction"] = action
    if opt:
        r["oncePerTurn"] = True
    return r


TRIGGER_ON_PLAY = eff("trigger", [{"action": "activateEffect", "effectTrigger": "onPlay"}])
TRIGGER_MAIN = eff("trigger", [{"action": "activateEffect", "effectTrigger": "main"}])
TRIGGER_PLAY_SELF = eff("trigger", [{"action": "playThisCard"}])
