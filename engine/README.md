# Game simulator

Simulated games run on the One Piece engine from [TheCardGoat/tcg-engines](https://github.com/TheCardGoat/tcg-engines) (MIT license, copied to [LICENSE-tcg-engines.txt](../src/op_tcg_evaluator/engine/LICENSE-tcg-engines.txt)), pinned to commit `6de59de1c203827edc1bc6faa1bc6184cd126a5f` (2026-10-09).

| File | What it is |
|---|---|
| [runner.ts](runner.ts) | Our entry point: reads a request on stdin, plays the games, writes win/loss counts to stdout |
| [build.Dockerfile](build.Dockerfile) | Fetches the engine at the pinned commit and bundles it with the runner |
| [sim.mjs](../src/op_tcg_evaluator/engine/sim.mjs) | The built bundle (committed). One file, no dependencies, needs Node.js 22 |
| [simulate.py](../src/op_tcg_evaluator/simulate.py) | The Python side: runs the bundle and validates its replies |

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

Only needed after changing `runner.ts` or upgrading the engine. Run from the repo root (PowerShell or Git Bash):

```powershell
docker build -f engine/build.Dockerfile --output type=local,dest=src/op_tcg_evaluator/engine engine
```

Then run the tests, which play real games with the new bundle.

To upgrade the engine, change `ENGINE_COMMIT` in `build.Dockerfile` and in this file, rebuild, and rerun the tests. The engine's own monorepo needs three setup fixes to build outside its full checkout; the build file applies them and says why.
