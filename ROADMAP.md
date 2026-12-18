# Roadmap

**Goal:** make generated decks as strong as possible by testing them in a deterministic game engine against real meta decks, and using those results to refine the decklist.

The principle carries over from today's code: Claude proposes, code decides. Claude picks cards and suggests changes. A seeded, reproducible simulation decides whether a change actually made the deck better.

Claude calls multiply as refinement adds rounds, so every new Claude call must keep token cost to the minimum that still does the job: send only the context a call needs, cache what repeats, and prefer code over Claude for anything deterministic.

## Done

- [x] Local card database imported from optcgapi, with an import report and verified subtype overrides
- [x] Generation with the leader's legal card pool, including full effect text
- [x] Deterministic legality checks: 50 cards, at most 4 copies, real cards, no Leaders in the main deck, leader color
- [x] Evaluation with full card details for every deck card
- [x] Zero-trust handling of Claude's output, third-party card data, and decklist files
- [x] HTML deck page with the score, deck stats, analysis, and card images
- [x] Simulated games before evaluation, on TheCardGoat's One Piece engine (see [engine/README.md](engine/README.md)), with the results passed to Claude's evaluation
- [x] Live results table while games run, streamed one game at a time
- [x] OP18, EB05, and promo cards the pinned engine was missing, plus an engine patch for the mechanics they need

## Phase 0: Close known gaps

Small items found while building the current version. Most are worth doing before the engine, since the engine will trust this data.

- [x] **Format legality.** The official ban and restricted list and block rotation, for Standard and Extra formats.
- [x] **DON!! deck.** Handled by the engine, which models the DON!! deck, cost area, and attached DON!!.
- [x] **Errata text.** Errata'd text is preferred where a later printing marks it.
- [x] **Remaining subtypes.** Inferred subtypes are verified against the official card list.
- [x] **Promo cards.** Promo-only cards are imported, with event tags stripped from names.
- [x] **Keyword spelling.** Keywords are normalized at import.
- [ ] **Prompt cost.** The generator's card pool is about 28k tokens (one color) to 57k (two colors) per attempt. Try prompt caching for the pool, since it's identical across retries.
- [ ] **Token budget.** Measure tokens per call for generation and evaluation, and log them per run, so every later change to a prompt can be checked against cost as well as deck quality.

## Phase 1: Meta deck gauntlet

The decks every generated deck is tested against. `fetch-meta` builds them from recent tournament results; without it, the stand-in is six one-color archetype decks copied from the engine's own test decks ([opponents.json](src/op_tcg_evaluator/opponents.json)).

- [x] Investigate [gumgum.gg](https://gumgum.gg) as the primary source. Result (2026-12-18): no public API, robots.txt disallows `/api/`, and its [terms](https://gumgum.gg/terms-of-service) prohibit scrapers, bots, and systematically compiling its data without written permission (contact@gumgum.gg). Automated use needs their permission first.
- [x] Compare other meta deck sites. Result (2026-12-18):
  - **Limitless Play API** ([docs](https://docs.limitlesstcg.com/developer)): official, documented, no key needed for tournament data (rate limited). Covers online One Piece events (game `OP`, Standard and Extra) with each player's leader, placing, and record, plus every match pairing. It returned no card lists for One Piece events. API keys are only given to public-facing projects.
  - **Limitless One Piece data site** ([onepiece.limitlesstcg.com](https://onepiece.limitlesstcg.com/tournaments)): full top-cut decklists for Regionals and Treasure Cups. No API, but robots.txt allows everything and no terms restricting automated use were found. Its newest listed event is July 2026 (OP16), so coverage may lag.
  - **onepiece.gg**: weekly meta reports, but robots.txt blocks AI crawlers by name (including Anthropic's) and there's no public API. Treat as off-limits.
- [x] Decide the source: Limitless (2026-12-18).
- [x] Check play.limitlesstcg.com (2026-12-18). It has current OP18 events (18 between Nov 16 and Dec 16), and its [terms](https://play.limitlesstcg.com/tos) don't restrict automated access. Organizers choose whether decklists are public: only 3 of those 18 events were, giving 105 lists. For public events the API's standings include the full decklist as structured data (leader, characters, events, and stages, each with set, number, and count), so no HTML parsing is needed. Private events still give each player's leader, record, and pairings.
- [x] Fix copy limits: cards whose text allows any number of copies (OP01-075, OP08-072, OP16-042, and OP18-093 Sleeptids) are exempt from the 4-copy limit.
- [x] `fetch-meta` command using only the Limitless API: leader share and records from all recent events (16+ players), decklists from public events. Requests are spaced a second apart and settled standings are cached in `data/limitless/`.
- [x] Store meta decks in the DB (`meta_decks` and `meta_leaders`), with leader, list, event, date, placement, and record. Player names aren't stored.
- [x] Validate every imported meta deck through the same legality checks as generated decks.
- [x] Choose a gauntlet: the top N leaders by share (6 by default), each with its best-placing legal list, test-played once so the simulator can run it. `build`, `evaluate`, and `simulate` use it and print its fetch date.
- [x] Refresh by rerunning `fetch-meta`, which replaces the stored meta for that format.
- [ ] Real matchup results from pairings (leader vs leader win rates), to measure bot strength against real play.
- [ ] More public lists. The first fetch (2026-12-18) found 78 lists, all from one event, because most large events keep lists private. Smaller events (under 16 players) with public lists are skipped today.
- [ ] Leaders whose lists are too slow to simulate are skipped (OP09-042 Buggy timed out in the first fetch). See the slow-cards item in Phase 4.

## Phase 2: Deterministic game engine, core rules

Covered by adopting [TheCardGoat's One Piece engine](https://github.com/TheCardGoat/tcg-engines) instead of building one. It implements the comprehensive rules, and fuzz testing here (420 bot games) found no crashes, no illegal moves, and identical replays for identical seeds.

- [x] Game state: life cards, hand, deck, trash, Character area (5-card limit), Stage, DON!! deck, cost area, and attached DON!!.
- [x] Turn structure: refresh, draw (no draw for the first player on turn 1), DON!! phase, main phase, and battle.
- [x] Battle: attacking with rested cards, power comparison, attached DON!! (+1000 each on your turn), block step, counter step (counter values from hand), damage, and life cards going to hand.
- [x] Win conditions: leader damaged at 0 life, or a player can't draw.
- [x] A seeded random-number generator as the only source of randomness. Game `n` against opponent `i` uses seed `seed + i * 100000 + n`.
- [x] Rules tests: the engine's own suite.
- [ ] Game log output, so any simulated game can be replayed and read step by step.
- [ ] Keep the pinned engine current: new sets need either an engine upgrade or our own card definitions in [engine/cards/](engine/cards/).

## Phase 3: Card effects

Mostly covered by the engine, which has behavior tests for over 2,500 card abilities. Cards it lacks are written in [engine/cards/](engine/cards/), and a deck with any card the engine doesn't know is evaluated without simulation.

- [x] **Static keywords:** [Blocker], [Rush], [Double Attack], [Banish], and [Unblockable].
- [x] **Common effect patterns:** draw, K.O., give power, rest, add DON!!, and [Trigger], with timing like [On Play], [When Attacking], and [Counter].
- [x] **Scripted cards:** the engine's card catalog, plus 183 OP18, EB05, and promo cards written here.
- [x] Leader effects.
- [ ] **Coverage report:** list the known approximations (see [engine/README.md](engine/README.md)) for any deck that uses those cards, so results that depend on them are flagged.

## Phase 4: Player AI and simulation harness

- [x] A baseline AI that is fully deterministic: the engine's heuristic bot plays both sides.
- [x] Mirror both sides: who goes first alternates each game, and wins going first are reported.
- [ ] Report win rate with a confidence interval. Today's default is 20 games per opponent, which is too few to separate close decks. For example, 1,000 games gives roughly ±3 percentage points at 95% confidence.
- [ ] Per-matchup stats beyond win rate. Average game length is reported; damage taken by turn and cards that were never played are not.
- [x] Parallel runs: one process per opponent.
- [ ] A result cache keyed by (deck, opponent, seed, engine version), so unchanged matchups aren't re-simulated.
- [ ] A stronger bot, as close to professional play as possible, so results measure raw deck strength rather than how forgiving a deck is to simple play. Includes a way to measure bot strength (for example, against the heuristic bot and against known matchup results from the meta).
- [ ] Speed up or work around slow cards (cost-dependent power checks) that can hit the 30-second-per-game limit.

## Phase 5: Refinement loop

Use simulation results to improve the deck, with Claude proposing and the engine judging.

- [ ] Give Claude the deck, its matchup table, and per-card stats. Ask for a small number of specific swaps, chosen only from the legal card pool.
- [ ] Validate every proposed swap with the existing legality checks before any simulation runs.
- [ ] Keep a swap only if the gauntlet win rate improves by more than the confidence interval. Otherwise discard it and record why.
- [ ] Stop after a fixed budget of iterations or simulated games, or when several rounds in a row bring no improvement.
- [ ] Record every iteration (deck, swaps, win rates, seeds) so any refined deck can be reproduced and traced back.
- [ ] Compare against a non-LLM baseline (random or greedy swaps) to check that Claude's suggestions beat blind search.

## Phase 6: Reporting

- [ ] Deck page: matchup table against the gauntlet, the refinement history, and engine coverage. Simulation results reach Claude's evaluation today but not the page.
- [ ] Separate Claude's opinions from simulated results on the page, so it's always clear which is which.
- [ ] `refine` CLI command: generate a deck (or load one), refine it, and write the page.

## Decisions

1. **Engine location:** decided. A separate engine (TheCardGoat's, in TypeScript), bundled as one file and run with Node.js from Python.
2. **Effect representation:** decided. The engine's own card format; our added cards are generated from Python specs.
3. **Rules fidelity:** decided. The engine follows the comprehensive rules; known gaps in our added cards are listed in [engine/README.md](engine/README.md).
4. **Meta deck source:** decided. The Limitless Play API, for leaders, placings, pairings, and decklists from public events. gumgum.gg was preferred but its terms forbid automated use. How often to refresh is still open.
5. **AI strength:** decided. Aim for as close to professional play as possible, to simulate raw deck strength. The engine's heuristic bot is the baseline to beat. How to build it (search, learned, or Claude-guided) is still open and is a project of its own.
6. **Token cost:** decided. Minimize tokens per Claude call while keeping results effective (see the principle at the top).
7. **Compute budget:** open. Games per matchup (20 by default today), and how long a full refinement run may take.

## Risks

- **Effect coverage:** cards the engine approximates can skew results for decks that rely on them. The coverage report exists to keep this visible.
- **AI bias:** win rates measure the deck and the AI together. Both sides use the same AI, but some decks need careful play that a simple AI won't make. The stronger bot targets this, but a strong bot costs more compute per game, which competes with games per matchup.
- **Meta drift:** a gauntlet goes stale after each set release and ban list update. Results should always show the gauntlet's date.
- **Engine drift:** the engine is pinned to one commit, so new sets need our own card definitions or an engine upgrade, and each upgrade may need the patch reworked.
- **Overfitting:** refining against a fixed gauntlet can produce a deck that beats those exact lists and little else. Hold some meta decks out of refinement and test the final deck against them.
