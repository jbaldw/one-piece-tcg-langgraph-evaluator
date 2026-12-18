import { describe, expect, test } from "vite-plus/test";

import { OnePieceTestEngine, auto, char, chars, handIds, player } from "./harness.ts";

/** South's top Life card is revealed by a North attack and its [Trigger] activated. */
function revealTrigger(card: string, south: Record<string, unknown> = {}, north: Record<string, unknown> = {}) {
  const e = OnePieceTestEngine.create(
    { life: [card], deck: 5, hand: [], activeDon: 2, ...south },
    { character: ["OP18-003", { cardId: "OP18-002", rested: true }], life: 3, ...north },
    { activeSeat: "north" },
  );
  e.attack("OP18-003", e.leader("south"), "north");
  auto(e, { options: ["activate"] });
  return e;
}

const triggerLog = (e: OnePieceTestEngine) =>
  e.getView("south").logs.some((l: { message?: string }) => /\[Trigger\]|Trigger/.test(l.message ?? ""));

describe("Life Triggers", () => {
  test.each([
    ["OP18-038", {}],
    ["OP18-094", {}],
    ["EB05-029", {}],
  ])("%s draws", (card) => {
    const e = revealTrigger(card);
    expect(player(e, "south").handCount).toBeGreaterThanOrEqual(1);
    expect(triggerLog(e)).toBe(true);
  });

  test("OP18-040 rests a cost-7-or-less Character", () => {
    const e = revealTrigger("OP18-040");
    expect(char(e, "north", "OP18-002").rested).toBe(true);
  });

  test("OP18-110 Blueno draws and K.O.s a cost-2-or-less Character", () => {
    const e = revealTrigger("OP18-110");
    expect(chars(e, "north").map((c) => c.cardId)).toEqual(["OP18-003"]);
  });

  test("OP18-115 Ten Finger Pistol bottom-decks a cost-7-or-less Character under a CP Leader", () => {
    const e = revealTrigger("OP18-115", { leaderCardId: "OP18-079" });
    expect(chars(e, "north")).toHaveLength(1);
  });

  test("OP18-107 Nero bottom-decks a cost-5-or-less Character under a CP Leader", () => {
    const e = revealTrigger("OP18-107", { leaderCardId: "OP18-079" });
    expect(chars(e, "north")).toHaveLength(1);
  });

  test("OP18-107 Nero does nothing without a CP Leader", () => {
    const e = revealTrigger("OP18-107");
    expect(chars(e, "north")).toHaveLength(2);
  });

  test("OP18-113 Rob Lucci draws and bottom-decks under a CP Leader", () => {
    const e = revealTrigger("OP18-113", { leaderCardId: "OP18-079" });
    expect(chars(e, "north")).toHaveLength(1);
  });

  test("OP18-105 Spandam reveals a CP card from hand and activates its Trigger", () => {
    const e = revealTrigger("OP18-105", { leaderCardId: "OP18-079", hand: ["OP18-107"] });
    expect(handIds(e, "south")).toContain("OP18-107");
    expect(chars(e, "north")).toHaveLength(1);
  });

  test("EB05-051 Ahiru plays itself", () => {
    const e = revealTrigger("EB05-051");
    expect(char(e, "south", "EB05-051")).toBeTruthy();
  });

  test("EB05-053 Charlotte Praline: trash 1 to play itself at 2 or less Life", () => {
    const e = revealTrigger("EB05-053", { hand: ["OP18-002"] });
    expect(char(e, "south", "EB05-053")).toBeTruthy();
  });

  test("EB05-025 Domino activates its On Play search", () => {
    const e = revealTrigger("EB05-025", { deck: ["EB05-024", "OP18-002", "OP18-002", "OP18-002"] });
    expect(handIds(e, "south")).toContain("EB05-024");
  });

  test("EB05-054 Charlotte Brulee plays up to 2 Big Mom Pirates 4000-power Characters", () => {
    const e = revealTrigger("EB05-054", { hand: ["EB05-054"] });
    expect(char(e, "south", "EB05-054")).toBeTruthy();
  });

  test("OP18-058 activates its [Main] effect", () => {
    const e = revealTrigger("OP18-058", { character: ["OP18-002"] }, { character: ["OP18-003", { cardId: "OP18-002", rested: true }] });
    expect(handIds(e, "south")).toContain("OP18-002");
  });
});
