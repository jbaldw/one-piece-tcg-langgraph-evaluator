// Shared helpers for the OP18/EB05/promo overlay tests.
import { OnePieceTestEngine } from "../../../src/index.ts";
import { getCardCounter, getKeywords } from "../../../src/shared.ts";

export type Seat = "south" | "north";
export { OnePieceTestEngine };

export const player = (e: OnePieceTestEngine, seat: Seat) => e.getView(seat).players[seat];
export const chars = (e: OnePieceTestEngine, seat: Seat) =>
  e.getView("south").players[seat].characters.filter((c): c is NonNullable<typeof c> => Boolean(c));
export const char = (e: OnePieceTestEngine, seat: Seat, id: string) => {
  const found = chars(e, seat).find((c) => c.cardId === id || c.instanceId === id);
  if (!found) throw new Error(`${id} is not on ${seat}'s field`);
  return found;
};
export const leader = (e: OnePieceTestEngine, seat: Seat) => e.getView("south").players[seat].leader;
export const keywords = (e: OnePieceTestEngine, instanceId: string) => [...getKeywords(e.getState(), instanceId)];
export const counter = (e: OnePieceTestEngine, instanceId: string) => getCardCounter(e.getState(), instanceId);
export const trashIds = (e: OnePieceTestEngine, seat: Seat) => e.getView("south").players[seat].trash.map((c) => c.cardId);
export const handIds = (e: OnePieceTestEngine, seat: Seat) => e.getView(seat).players[seat].hand.map((c) => c.cardId);

/** Describe pending choice prompts, for debugging failing tests. */
export function pending(e: OnePieceTestEngine) {
  return e
    .getState()
    .promptQueue.filter((p) => p.kind === "choice" && p.status === "pending")
    .map((p) => `${p.seat}:${p.resolutionContext?.intent}`);
}

/**
 * Resolve every pending prompt for both seats. Optional prompts are answered with `optional`;
 * selections take ids/cardIds from `picks` (in order, consumed once each), else the first legal
 * candidates up to the minimum; option prompts take `options` in order, else the first option.
 */
export function auto(
  e: OnePieceTestEngine,
  { picks = [], options = [], optional = "yes" }: { picks?: string[]; options?: string[]; optional?: "yes" | "no" } = {},
) {
  const queue = [...picks];
  const opts = [...options];
  for (let guard = 0; guard < 40; guard += 1) {
    const prompt = e
      .getState()
      .promptQueue.find((p) => p.kind === "choice" && p.status === "pending" && p.seat !== "judge");
    if (!prompt) return;
    const seat = prompt.seat as Seat;
    const intent = prompt.resolutionContext?.intent;
    const decision = e.getView(seat).decisions.find((d) => d.id === prompt.id);
    if (!decision) throw new Error(`prompt ${intent} not projected`);
    if (intent === "effectOptional") {
      e.exec({ type: "resolvePrompt", seat, promptId: prompt.id, optionId: optional });
      continue;
    }
    const step = decision.steps[0] as (typeof decision.steps)[number] & {
      candidates?: Array<{ ref: { id: string }; legal: boolean }>;
      min?: number;
      max?: number;
    };
    if (step?.kind === "orderItems" && step.candidates) {
      e.exec({ type: "resolvePrompt", seat, promptId: prompt.id, selectedIds: step.candidates.map((c) => c.ref.id) });
      continue;
    }
    if ((step?.kind === "selectEntity" || step?.kind === "payCost") && step.candidates) {
      const legal = step.candidates.filter((c) => c.legal);
      const chosen: string[] = [];
      while (queue.length && chosen.length < (step.max ?? Infinity)) {
        const want = queue[0];
        const hit = legal.find(
          (c) => !chosen.includes(c.ref.id) && (c.ref.id === want || e.getState().cards[c.ref.id]?.cardId === want),
        );
        if (!hit) break;
        chosen.push(hit.ref.id);
        queue.shift();
      }
      // Effects take as many targets as allowed ("up to" read greedily); battle steps only what was asked for.
      const fill = intent?.startsWith("battle") ? (step.min ?? 0) : step.max;
      for (const c of legal) if (chosen.length < fill && !chosen.includes(c.ref.id)) chosen.push(c.ref.id);
      e.exec({ type: "resolvePrompt", seat, promptId: prompt.id, selectedIds: chosen });
      continue;
    }
    const isYesNo = prompt.options.some((o) => o.id === "yes") && prompt.options.some((o) => o.id === "no");
    const numeric = prompt.options.filter((o) => /^\d+$/.test(o.id)).sort((a, b) => Number(b.id) - Number(a.id));
    const optionId = opts.shift() ?? (isYesNo ? optional : (numeric[0] ?? prompt.options[0])?.id);
    e.exec({ type: "resolvePrompt", seat, promptId: prompt.id, optionId });
  }
  throw new Error(`prompts did not settle: ${pending(e).join(", ")}`);
}
