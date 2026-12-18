# Game simulator

Simulated games run on the One Piece engine from [TheCardGoat/tcg-engines](https://github.com/TheCardGoat/tcg-engines) (MIT license, copied to [LICENSE-tcg-engines.txt](../src/op_tcg_evaluator/engine/LICENSE-tcg-engines.txt)), pinned to commit `6de59de1c203827edc1bc6faa1bc6184cd126a5f` (2026-10-09).

| File | What it is |
|---|---|
| [runner.ts](runner.ts) | Our entry point: reads a request on stdin, plays the games, writes win/loss counts to stdout |
| [build.Dockerfile](build.Dockerfile) | Fetches the engine at the pinned commit and bundles it with the runner |
| [sim.mjs](../src/op_tcg_evaluator/engine/sim.mjs) | The built bundle (committed). One file, no dependencies, needs Node.js 22 |
| [simulate.py](../src/op_tcg_evaluator/simulate.py) | The Python side: runs the bundle and validates its replies |
| [cards/](cards/) | Card definitions the pinned engine is missing: OP18, EB05, and promos P-700, P-800, and P-900 (183 cards) |
| [patches/card-mechanics.patch](patches/card-mechanics.patch) | Five engine changes those cards need, applied at build time |

## Added cards

The pinned engine's catalog stops before OP18 and EB05, so decks using those cards would fail with "unknown card". [cards/](cards/) holds our own definitions in the engine's format, and the build copies them into the engine and registers each one.

- **Stats, names, and types** come from Bandai's official card list, saved in [official-text.json](cards/official-text.json). The promo Luffys aren't on that list; their stats come from optcgapi.
- **Effects** are written by hand in [cards/spec/](cards/spec/) (`op18.py` and `eb05.py`, built from the helpers in `helpers.py`), following how the engine's own cards express the same wording. To change one, edit the spec and run `python -I engine/cards/spec/apply.py`, which rewrites the card files.
- **Tests** in [cards/tests/](cards/tests/) play each card in a real game state and check the result. They run inside the engine's dev setup, not in this repo's pytest suite.

Known approximations:

- OP18-020 and OP18-117 treat "add all your Life to hand" and "trash all your Life" costs as an optional first step.
- EB05-029 returns the Character to hand without first negating its effects, which changes nothing the simulator tracks.
- EB05-052 Gloriosa replaces battle damage only. Damage from effects still removes Life.

Known slow cards: cards whose power depends on other Characters' costs, such as "if there is a Character with a cost of 12 or more", make each power lookup 15 to 20 times slower. This happens in the engine's own OP17 cards too, not only ours. A deck full of them (OP18-087 Stansen, OP18-092 Roronoa Zoro, the OP17 Elbaph cards) can exceed the 30-second-per-game limit in `simulate.py`, and the run then fails with "timed out".

## Engine patch

[card-mechanics.patch](patches/card-mechanics.patch) adds what the pinned engine can't express. Its header lists the five changes:

1. A "without [Keyword]" target filter (EB05-010).
2. Counter values on Stage cards in hand, used in the counter step and by the bot (OP18-021).
3. "K.O. 1 of your Stages" as a cost (OP18-063, OP18-066, and OP18-072).
4. An "if you would take damage" replacement (EB05-052).
5. Activating the [Trigger] of a card revealed from hand (OP18-105).

Every change is generic: it applies to any card using that wording, and none is keyed to a card ID. With the patch applied, the engine's own suite passes except for its three catalog-coverage checks (they expect every card to have a test in the engine's own format) and two tests that also time out on the unpatched engine.

## Protocol

Python starts one `node sim.mjs` process per opponent deck, so games use every CPU core.

Request:

```json
{
  "deck": {"leader_id": "OP01-031", "cards": [{"card_id": "OP01-036", "quantity": 2}]},
  "opponents": [{"name": "red-aggro", "leader_id": "OP01-001", "cards": []}],
  "games_per_opponent": 20,
  "seed": 1,
  "max_commands": 1500,
  "bot": "heuristic"
}
```

Reply: JSON lines on stdout. One `{"type": "game"}` line arrives as each game ends (opponent, game number, `win`/`loss`/`stopped`, whether our deck went first, and turns), which drives the live results table. A final `{"type": "result"}` line carries the engine commit and bot, and per opponent the wins, losses, unfinished games (with reasons), results going first, and average turns. An unknown card ID comes back in that line's `errors` before any game is played. Python validates every line as it arrives and stops at the first one that doesn't fit.

Our deck always sits in the same seat, and who goes first alternates each game. Game `n` against opponent `i` uses seed `seed + i * 100000 + n`, so the same request always plays the same games.

## Rebuilding

Only needed after changing `runner.ts`, the added cards, or the patch, or when upgrading the engine. Run from the repo root (PowerShell or Git Bash):

```powershell
docker build -f engine/build.Dockerfile --output type=local,dest=src/op_tcg_evaluator/engine engine
```

Then run the tests, which play real games with the new bundle.

To upgrade the engine, change `ENGINE_COMMIT` in `build.Dockerfile` and in this file, rebuild, and rerun the tests. If the build fails at `git apply`, the patch needs updating for the new engine code. If the new engine already includes OP18 or EB05, the build keeps the engine's existing index entries but still copies our files over the engine's own, so delete our versions of those cards first. The engine's own monorepo needs three setup fixes to build outside its full checkout; the build file applies them and says why.
