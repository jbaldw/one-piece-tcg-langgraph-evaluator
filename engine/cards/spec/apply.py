"""Write the hand-written effects in op18.py and eb05.py into the card files, and refresh text from the official list.

Run from anywhere: python -I engine/cards/spec/apply.py
"""
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eb05  # noqa: E402
import op18  # noqa: E402

CARD_LEVEL = ("alternateNames", "designatedEventsOnly", "rulesIdentity")
ROOT = HERE.parent
official = json.loads((ROOT / "official-text.json").read_text(encoding="utf-8"))
specs = {**op18.CARDS, **eb05.CARDS}

files = {}
for f in ROOT.glob("*/*.ts"):
    if f.name.endswith(".i18n.ts") or f.parent.name in ("spec", "tests"):
        continue
    files[re.search(r'^  id: "([^"]+)"', f.read_text(encoding="utf-8"), re.M).group(1)] = f

missing = sorted(set(files) - set(specs)) + sorted(set(specs) - set(files))
if missing:
    sys.exit(f"spec and card files disagree: {missing}")


def drop_field(src, key):
    """Remove a top-level `  key: ...,` field, including multi-line values."""
    m = re.search(rf"^  {key}:", src, re.M)
    if not m:
        return src
    nxt = re.compile(r"^  [A-Za-z0-9_]+:", re.M).search(src, m.end())
    return src[: m.start()] + src[nxt.start():]


def ts_string(s):
    return json.dumps(s, ensure_ascii=False)


for cid, f in sorted(files.items()):
    spec = dict(specs[cid])
    extras = {k: spec.pop(k) for k in CARD_LEVEL if k in spec}
    src = f.read_text(encoding="utf-8")
    for key in ("effects", "trigger", *CARD_LEVEL):
        src = drop_field(src, key)
    o = official.get(cid)
    if o:
        src = drop_field(src, "effect")
        trig = o["trigger"]
        if trig:
            trig = re.sub(r"^\[Trigger\]\s*", "", trig)
    insert = ""
    if o:
        insert += f"  effect:\n    {ts_string(o['effect'] if o['effect'] != '-' else '')},\n"
        if trig:
            insert += f"  trigger: {ts_string(trig)},\n"
    for k, v in extras.items():
        insert += f"  {k}: {json.dumps(v, ensure_ascii=False)},\n"
    if spec:
        insert += f"  effects: {json.dumps(spec, ensure_ascii=False, indent=2).replace(chr(10), chr(10) + '  ')},\n"
    src = src.replace("  i18n:", insert + "  i18n:", 1)
    f.write_text(src, encoding="utf-8", newline="\n")
print(f"wrote {len(files)} cards")
