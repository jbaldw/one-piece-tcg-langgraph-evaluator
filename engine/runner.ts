// Entry point bundled into src/op_tcg_evaluator/engine/sim.mjs (see engine/README.md).
// Reads one simulation request as JSON on stdin. Writes JSON lines to stdout: one
// {"type": "game"} line as each game ends, then one {"type": "result"} line with the totals.
// The build copies this file into the engine package, so imports are relative to it.
import { hasCard } from "@tcg/op-cards";
import { runBotMatch } from "./src/automation/bot-harness.ts";
import {
  greedyStrategy,
  toBotAgent,
  type OnePieceBotAgent,
} from "./src/automation/bot-strategies.ts";
import { heuristicAgent } from "./src/automation/heuristic-strategy.ts";
import type { MatchConfig, MatchSeat } from "./src/types.ts";
import { ENGINE_COMMIT } from "./engine-version.ts";

// Some [Activate: Main] effects have no cost and no Once Per Turn limit, but stop doing
// anything after the first use (OP10-030 Smoker). Bots keep picking them, so a game can
// stall. A few activations per card per turn covers every real use we've seen.
const MAX_ACTIVATIONS_PER_TURN = 3;

interface DeckEntry {
  card_id: string;
  quantity: number;
}

interface DeckSpec {
  leader_id: string;
  cards: DeckEntry[];
}

interface Request {
  deck: DeckSpec;
  opponents: (DeckSpec & { name: string })[];
  games_per_opponent: number;
  seed: number;
  max_commands: number;
  bot: "heuristic" | "greedy";
}

interface OpponentResult {
  opponent: string;
  games: number;
  wins: number;
  losses: number;
  // Games that ended without a winner (command cap, repeated state, engine error).
  stopped: number;
  stop_reasons: Record<string, number>;
  games_going_first: number;
  wins_going_first: number;
  average_turns: number;
}

function withRepeatLimit(agent: OnePieceBotAgent): OnePieceBotAgent {
  const counts = new Map<string, number>();
  return {
    ...agent,
    id: `${agent.id}+repeat-limit`,
    choose(state, seat, legal, context) {
      let options = legal;
      for (;;) {
        const command = agent.choose(state, seat, options, context);
        if (command?.type !== "activateEffect") return command;
        const key = `${state.turnNumber}:${seat}:${command.sourceInstanceId}`;
        const used = counts.get(key) ?? 0;
        if (used < MAX_ACTIVATIONS_PER_TURN) {
          counts.set(key, used + 1);
          return command;
        }
        const remaining = options.filter(
          (d) => !(d.type === "activateEffect" && d.sourceId === command.sourceInstanceId),
        );
        // Returning null makes the harness end the turn.
        if (remaining.length === options.length) return null;
        options = remaining;
      }
    },
  };
}

function freshAgent(bot: Request["bot"]): OnePieceBotAgent {
  // A new agent per game so activation counts never carry over.
  return withRepeatLimit(bot === "greedy" ? toBotAgent(greedyStrategy) : heuristicAgent);
}

function mainDeck(deck: DeckSpec): string[] {
  return deck.cards.flatMap((entry) => Array<string>(entry.quantity).fill(entry.card_id));
}

function unknownCards(request: Request): string[] {
  const ids = [request.deck, ...request.opponents].flatMap((d) => [
    d.leader_id,
    ...d.cards.map((c) => c.card_id),
  ]);
  return [...new Set(ids)].filter((id) => !hasCard(id));
}

function emit(line: object): void {
  process.stdout.write(`${JSON.stringify(line)}
`);
}

// Games run synchronously, so stdout only flushes (on Windows pipes) when the event loop
// gets a turn. Yielding after each game lets the caller see results as they happen.
function yieldToEventLoop(): Promise<void> {
  return new Promise((resolve) => setImmediate(resolve));
}

async function playOpponent(request: Request, index: number): Promise<OpponentResult> {
  const opponent = request.opponents[index];
  const result: OpponentResult = {
    opponent: opponent.name,
    games: request.games_per_opponent,
    wins: 0,
    losses: 0,
    stopped: 0,
    stop_reasons: {},
    games_going_first: 0,
    wins_going_first: 0,
    average_turns: 0,
  };
  let totalTurns = 0;
  for (let game = 0; game < request.games_per_opponent; game++) {
    // Our deck is always south; who goes first alternates so neither side gets the edge.
    const firstPlayer: MatchSeat = game % 2 === 0 ? "south" : "north";
    const seed = request.seed + index * 100_000 + game;
    const config = {
      firstPlayer,
      seed,
      shuffleDecks: true,
      openingHandSize: 5,
      skipFirstTurnDraw: true,
      maxCharacterSlots: 5,
      players: {
        south: { leaderCardId: request.deck.leader_id, mainDeck: mainDeck(request.deck), playerName: "Deck" },
        north: { leaderCardId: opponent.leader_id, mainDeck: mainDeck(opponent), playerName: opponent.name },
      },
    } as MatchConfig;
    if (firstPlayer === "south") result.games_going_first++;
    let outcome: "win" | "loss" | "stopped" = "stopped";
    let turns = 0;
    let reason = "";
    try {
      const match = runBotMatch(
        config,
        { south: freshAgent(request.bot), north: freshAgent(request.bot) },
        { maxCommands: request.max_commands, seed },
      );
      turns = match.finalState.turnNumber;
      if (match.termination === "rules-win" && match.winner !== null) {
        outcome = match.winner === "south" ? "win" : "loss";
      } else {
        reason = match.termination;
      }
    } catch (error) {
      reason = `engine-error: ${String((error as Error)?.message ?? error).slice(0, 200)}`;
    }
    totalTurns += turns;
    if (outcome === "win") {
      result.wins++;
      if (firstPlayer === "south") result.wins_going_first++;
    } else if (outcome === "loss") {
      result.losses++;
    } else {
      result.stopped++;
      result.stop_reasons[reason] = (result.stop_reasons[reason] ?? 0) + 1;
    }
    emit({
      type: "game",
      opponent: opponent.name,
      game: game + 1,
      outcome,
      went_first: firstPlayer === "south",
      turns,
    });
    await yieldToEventLoop();
  }
  result.average_turns = Math.round((totalTurns / Math.max(result.games, 1)) * 10) / 10;
  return result;
}

async function readStdin(): Promise<string> {
  const chunks: Buffer[] = [];
  for await (const chunk of process.stdin) chunks.push(chunk as Buffer);
  return Buffer.concat(chunks).toString("utf8");
}

async function main(): Promise<void> {
  const request = JSON.parse(await readStdin()) as Request;
  const engine = { commit: ENGINE_COMMIT, bot: request.bot };
  const unknown = unknownCards(request);
  if (unknown.length > 0) {
    const errors = unknown.map((id) => `${id} is not in the simulator's card list`);
    emit({ type: "result", engine, results: [], errors });
    return;
  }
  const results: OpponentResult[] = [];
  for (let index = 0; index < request.opponents.length; index++) {
    results.push(await playOpponent(request, index));
  }
  emit({ type: "result", engine, results, errors: [] });
}

main().catch((error) => {
  process.stderr.write(`${(error as Error)?.stack ?? error}\n`);
  process.exit(1);
});
