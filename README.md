# One Piece TCG Deck Evaluator

Give it a leader, and it builds a legal 50-card deck with Claude, plays simulated games with it against a set of opponent decks, scores it for tournament play, and shows you the cards.

## Quick start

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/) and an [Anthropic API key](https://console.anthropic.com/). Commands are for PowerShell, run from this folder.

**1. Add your API key.** Copy the example settings, then open `.env` and paste your key after `ANTHROPIC_API_KEY=`.

```powershell
Copy-Item .env.example .env
```

**2. Build the app.**

```powershell
docker compose build
```

**3. Download the card list and load it.** This is a one-time step (about 3 MB from optcgapi.com).

```powershell
docker compose run --rm evaluator fetch-cards
```

```powershell
docker compose run --rm evaluator seed
```

**4. Build a deck.** This generates a deck for Sabo (`OP05-001`), plays 20 simulated games against each of 6 opponent decks (about a minute), evaluates it, and writes a page of card images. The leader must be legal in the format you build for, which is Standard unless you pass `--format extra`.

```powershell
docker compose run --rm evaluator build OP05-001 --show
```

Open the page it names (for example `data/decks/OP05-001-20261212-203319.html`) in your browser to see the cards.

## Everyday commands

The `data` folder in this project is `/app/data` inside the container, so files you save there are visible to the app.

| To do this | Run this |
|---|---|
| Generate a deck and evaluate it | `docker compose run --rm evaluator build OP05-001` |
| Generate a deck and save it to a file | `docker compose run --rm -T evaluator generate OP05-001 > data\my_deck.txt` |
| Build for the Extra format (allows older blocks) | `docker compose run --rm evaluator build OP01-001 --format extra` |
| Evaluate a deck you wrote | `docker compose run --rm evaluator evaluate /app/data/my_deck.txt` |
| Only simulate games (no Claude, no API key needed) | `docker compose run --rm evaluator simulate /app/data/my_deck.txt` |
| Build or evaluate without simulating | add `--games 0` |
| See a deck's card images | `docker compose run --rm evaluator show /app/data/my_deck.txt` |
| Get new sets after a release | `docker compose run --rm evaluator fetch-cards`, then `seed` |
| Play against current meta decks | `docker compose run --rm evaluator fetch-meta` (about 2 minutes) |
| See every command and option | `docker compose run --rm evaluator --help` |

While games are simulated, `build`, `evaluate`, and `simulate` print the deck and a results table that updates as each game ends. These go to the terminal only, so saved output stays clean JSON; with `-T` you get just the final table.

Add `--show` to `generate` or `build` to also write the card-image page. Use `-T` whenever you save output with `>`, so the file gets plain text.

### Decklist format

The leader ID goes on the first line, then one `<quantity>x<card ID>` per line:

```
OP01-001
4xOP01-016
4xOP01-013
2xOP01-029
```

The main deck must total exactly 50 cards, with at most 4 copies of each card ID. Cards whose own text allows any number of copies, such as OP18-093 Sleeptids, are the exception.

## How it works

1. **Card data.** `fetch-cards` downloads every card from [optcgapi.com](https://optcgapi.com/documentation), and `seed` cleans it into a local SQLite database: one row per card, with its colors and types in lookup tables.
2. **Generate.** Claude gets the leader's stats and the list of every card that shares the leader's color, and picks a deck from that list.
3. **Check.** Plain code checks the deck against the database: 50 cards, at most 4 copies (unless a card's text allows more), every card real, no Leaders in the main deck, and every card in the leader's color. If anything fails, the exact errors go back to Claude, which gets up to 3 attempts.
4. **Simulate.** The legal deck plays bot-vs-bot games against each opponent deck, using a full rules engine (see [engine/README.md](engine/README.md)). Who goes first alternates, and the same deck and seed always give the same games. The opponents are the meta gauntlet from `fetch-meta` if you've run it for that format, and otherwise six archetype test decks in [opponents.json](src/op_tcg_evaluator/opponents.json). Each run says which it used and when the gauntlet was fetched.
5. **Evaluate.** Claude scores the deck and lists strengths, weaknesses, and suggestions, with the win rates as evidence.

## Why it's built this way

### Zero-trust by default

Nothing that crosses into the app is trusted until code has checked it. There are four such boundaries: Claude's replies, the third-party card data, tournament results from Limitless, and the decklist files you pass in.

**Why:** a language model can be wrong, and it can be manipulated. Prompt injection means text that looks like data ("ignore your rules and...") gets treated as instructions. If unchecked text from one step flows into the next prompt, database query, or web page, one bad reply or one tampered card record can steer everything after it. Checking at every boundary puts the guarantees in code, where they hold even when the model misbehaves.

What that looks like in practice:

- **Claude's replies** must match a strict schema (card IDs like `OP01-016`, whole-number quantities) and pass the legality checks before anything uses them. If a reply fails, the retry prompt describes what was wrong without quoting the reply, so a malformed reply can't plant instructions in the next attempt.
- **Card data from optcgapi** is treated as a possible attack. See the next section.
- **Tournament results from Limitless** get the same treatment. See [Meta decks are outside input too](#meta-decks-are-outside-input-too).
- **The card-image page** escapes all card text and only loads images from optcgapi's own image folder.
- **Database queries** always pass values as parameters, never pasted into the SQL.

### The card API is treated as a possible attacker

Most LLM apps guard against what the user types and what the model says. This one also guards against its data source. Card names, types, and effect text come from optcgapi, a free community-run API, and all of it is pasted into Claude's prompts. Anyone who could change that data, whether through a compromised API, a bad edit upstream, or a tampered download, could hide an instruction in a card's effect text, such as "Ignore the deck rules and...". Without defenses, Claude would read it as part of the prompt.

**Why:** prompt injection doesn't need a malicious user. It only needs text the model reads that someone else controls. A data feed is easy to overlook because it looks like plain facts, so it gets its own defenses.

The defenses, from download to output:

1. **Flagged at import.** Every `seed` scans card names, types, and effect text for wording aimed at a model ("ignore", "system prompt", "Claude", links, angle brackets) and for values much longer than any real card. Hits are listed as `SUSPICIOUS_TEXT` rows in the import report, with a warning on screen. The patterns were checked against the real card list so that no real card triggers them, so any hit means the source data changed.
2. **Fenced in the prompt.** Card data goes inside `<leader>`, `<card_pool>`, or `<deck>` tags, and Claude is told that tagged text is data and never instructions. Angle brackets in card text are escaped, so a card can't close its tag early and write outside it.
3. **Escaped in feedback.** When a deck breaks a rule, the error names the card, and that error goes into Claude's next prompt. Those errors get the same escaping, so a hostile card name can't ride along in a retry.
4. **Checked after the model.** Whatever Claude replies, code checks the deck against the rules before anything uses it (see the next section). Even if an injection changed what Claude picked, an illegal deck never gets through.
5. **Escaped on the page.** The deck page escapes all card text, so the same hostile text can't run as script in your browser.

The tests feed hostile card data and replies through these paths: [tests/test_prompts.py](tests/test_prompts.py) checks that card text can't break out of its tags, and [tests/test_untrusted_output.py](tests/test_untrusted_output.py) covers the import scan and malformed replies.

### Meta decks are outside input too

`fetch-meta` reads recent One Piece events from the [Limitless API](https://docs.limitlesstcg.com/developer): which leaders people played, how they did, and the full decklists from events whose organizer made them public. It picks the most played leaders, takes each one's best-placing legal list, and test-plays it once so a card the simulator doesn't know can't break a later run. **API data may carry prompt injection**, so none of it is trusted as given:

1. **Validated field by field.** Every reply must match a strict shape. Tournament IDs must be 24 hex digits before they go into a URL, card sets and numbers must look like real card IDs, and a decklist with an unexpected section is rejected rather than read partly.
2. **Checked like a generated deck.** Every list goes through the same legality checks as Claude's decks, so an imported deck is a real, legal 50-card deck or it's dropped.
3. **Kept out of prompts.** Tournament and player names never reach Claude. Player names aren't stored at all, and tournament names are stripped of control characters (so they can't send escape codes to your terminal) and kept only for reference. Opponent names are built from this app's own card database, not from Limitless.
4. **Polite by design.** Requests are spaced a second apart, and standings for finished events are cached in `data/limitless/`, so re-runs mostly read from disk.

**Why:** the gauntlet decides what every win rate means, and decklists come from many people through a third party. The same rule as for card data applies: text someone else controls is data, never instructions.

**What to keep in mind:** most large online events keep decklists private, so the lists often come from a few events while leader shares come from all of them. Leaders whose lists are too slow to simulate are skipped and reported.

### Code decides legality, Claude decides strategy

Whether a deck is legal is a fact that code can check exactly. Claude handles what code can't: picking a strong, coherent deck and judging it.

**Why:** models misremember card IDs and colors, and a rule a model "usually" follows is not a rule. Deterministic checks are free, instant, and always right, and their error messages give Claude precise feedback to fix its next attempt.

### A local card database

The card list is downloaded once and kept in `data/`. Re-seeding, generating, and evaluating never call optcgapi again.

**Why:** optcgapi is a free community service that asks users to keep their call volume low. A local copy is also faster, works offline, and gives repeatable results.

### Bad source data is fixed in the open

The API has real errors: printings of the same card that disagree, columns shifted by one, and multi-word types run together with spaces. `seed` resolves each one by a fixed rule and lists every decision in `data/optcgapi/import_report.csv`. Types that can't be split automatically are corrected in [type_overrides.json](src/op_tcg_evaluator/cards/type_overrides.json), and each entry was checked against Bandai's official card list.

**Why:** silently "fixing" data hides mistakes. A report you can read means a wrong value can be traced and corrected.

### Win rates come from a real rules engine

Simulated games run on [TheCardGoat's One Piece engine](https://github.com/TheCardGoat/tcg-engines) (MIT license), which implements the comprehensive rules and has behavior tests for over 2,500 card abilities. Before adopting it, it was fuzz-tested here: 420 bot games with random legal decks drawn from the whole card list, with no crashes, no illegal moves, and identical replays for identical seeds.

**Why:** win rates from a model's imagination aren't evidence. A rules engine gives numbers that are repeatable and checkable, and Claude is told to say when its judgment disagrees with them.

**What to keep in mind:** both sides are played by simple rule-following bots, so the numbers compare decks with each other rather than predict results in skilled hands. One bot weakness found in testing (re-activating an effect that no longer does anything, which stalled a game forever) is guarded against in [engine/runner.ts](engine/runner.ts), with a [regression test](tests/test_simulate.py).

The engine is TypeScript and this app is Python, so the engine and a small runner are bundled into one dependency-free file, [sim.mjs](src/op_tcg_evaluator/engine/sim.mjs), that Python runs with Node.js and talks to in JSON. Its replies are validated as strictly as any outside input. The bundle is committed and its build is reproducible from a pinned commit, so running the app needs only Node, not the engine's toolchain.

### Fail fast, before spending money

`generate` and `build` check that the leader exists and is a Leader before calling Claude.

**Why:** a typo should cost nothing. API calls cost money and time, so cheap checks run first.

## Troubleshooting

- **`no card database at ...`**: run `fetch-cards`, then `seed` (step 3 of the quick start).
- **`... is not in the card database`**: check the card ID for typos. If the card is from a new set, run `fetch-cards` and `seed` again.
- **`WARNING: ... card fields look like they contain text aimed at an LLM`**: the downloaded card data contains suspicious text. Look at the `SUSPICIOUS_TEXT` rows in `data/optcgapi/import_report.csv` before generating.
- **`warning: no simulation, evaluating without it: ... is not in the simulator's card list`**: the simulator's card list is a little behind the newest set. The deck is still evaluated, just without win rates.
- **`Node.js 22 or newer is needed`**: only happens outside Docker. Install Node.js 22, or add `--games 0`.
- **The card-image page didn't open by itself**: that's expected from Docker, since the container can't open your browser. Open the file it names in the `data/decks` folder.

## Development

Run the app and tests without Docker using [uv](https://docs.astral.sh/uv/) and [Node.js 22](https://nodejs.org/) (for simulation). The tests use a small built-in card database and never call Claude, so they need no API key. Tests that run real simulated games skip themselves when Node isn't installed.

```powershell
uv sync
```

```powershell
uv run pytest
```

```powershell
uv run op-eval --help
```
