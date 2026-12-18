import { describe, expect, test } from "vite-plus/test";

import { OnePieceTestEngine, auto, char, chars, counter, handIds, keywords, player, trashIds } from "./harness.ts";

/** North's Sea Cat (6000) attacks South's Leader. */
function attackSouthLeader(south: Record<string, unknown>, options: Parameters<typeof auto>[1] = {}) {
  const e = OnePieceTestEngine.create(
    { life: 3, deck: 5, hand: [], ...south },
    { character: ["OP18-003"], life: 3 },
    { activeSeat: "north" },
  );
  e.attack("OP18-003", e.leader("south"), "north");
  auto(e, options);
  return e;
}

describe("card-mechanics.patch #1: hasKeyword negate (EB05-010)", () => {
  function koRestedSouthCharacter(cardId: string) {
    const e = OnePieceTestEngine.create(
      { leaderCardId: "EB05-010", character: [{ cardId, rested: true }], life: 2, deck: 5 },
      { character: ["OP18-003"] },
      { activeSeat: "north" },
    );
    e.attack("OP18-003", char(e, "south", cardId).instanceId!, "north");
    auto(e);
    return e;
  }

  test("a K.O.'d Wisdom Character without [Blocker] adds Life", () => {
    const e = koRestedSouthCharacter("OP18-003");
    expect(trashIds(e, "south")).toContain("OP18-003");
    expect(player(e, "south").lifeCount).toBe(3);
  });

  test("a K.O.'d Wisdom Character with [Blocker] does not", () => {
    const e = koRestedSouthCharacter("OP18-024");
    expect(trashIds(e, "south")).toContain("OP18-024");
    expect(player(e, "south").lifeCount).toBe(2);
  });
});

describe("card-mechanics.patch #2: Stage Counters (OP18-021)", () => {
  test("Stage cards in hand have a +3000 Counter under Franky", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "OP18-021", hand: ["OP18-075"] });
    const stage = e.getView("south").players.south.hand[0]!;
    expect(counter(e, stage.instanceId!)).toBe(3000);
  });

  test("Franky can counter with a Stage card", () => {
    const e = attackSouthLeader({ leaderCardId: "OP18-021", hand: ["OP18-075"] }, { picks: ["OP18-075"] });
    expect(trashIds(e, "south")).toContain("OP18-075");
    expect(player(e, "south").lifeCount).toBe(3);
  });

  test("Stage cards still have no Counter under other Leaders", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-075"] });
    const stage = e.getView("south").players.south.hand[0]!;
    expect(counter(e, stage.instanceId!)).toBe(0);
  });
});

describe("card-mechanics.patch #3: K.O. a Stage as a cost (OP18-063/066/072)", () => {
  test("OP18-063 Kiwi & Mozu K.O.s a Stage to add a rested DON!!", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-063"], stage: "OP18-075", activeDon: 3 });
    e.play("OP18-063");
    auto(e);
    expect(trashIds(e, "south")).toContain("OP18-075");
    expect(player(e, "south").restedDon).toBe(4);
  });

  test("OP18-063 cannot pay with a Character", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-063"], character: ["OP18-002"], activeDon: 3 });
    e.play("OP18-063");
    auto(e);
    expect(char(e, "south", "OP18-002")).toBeTruthy();
    expect(player(e, "south").restedDon).toBe(3);
  });

  test("OP18-066 Zambai K.O.s a Stage to gain [Rush]", () => {
    const e = OnePieceTestEngine.create({ character: ["OP18-066"], stage: "OP18-075" });
    e.activateMain(char(e, "south", "OP18-066").instanceId!);
    auto(e);
    expect(trashIds(e, "south")).toContain("OP18-075");
    expect(keywords(e, char(e, "south", "OP18-066").instanceId!)).toContain("rush");
  });

  test("OP18-072 The Franky Family K.O.s a Stage to give -3000 the turn it was played", () => {
    const e = OnePieceTestEngine.create(
      { hand: ["OP18-072"], stage: "OP18-075", activeDon: 5 },
      { character: ["OP18-003"] },
    );
    e.play("OP18-072");
    auto(e);
    e.activateMain(char(e, "south", "OP18-072").instanceId!);
    auto(e, { picks: ["OP18-003"] });
    expect(trashIds(e, "south")).toContain("OP18-075");
    expect(char(e, "north", "OP18-003").power).toBe(3000);
  });
});

describe("card-mechanics.patch #4: take-damage replacement (EB05-052)", () => {
  test("Gloriosa is trashed instead of taking battle damage", () => {
    const e = attackSouthLeader({ character: ["EB05-052"] }, { optional: "yes" });
    expect(trashIds(e, "south")).toContain("EB05-052");
    expect(player(e, "south").lifeCount).toBe(3);
    expect(player(e, "south").handCount).toBe(0);
  });

  test("declining Gloriosa takes the damage", () => {
    const e = attackSouthLeader({ character: ["EB05-052"] }, { optional: "no" });
    expect(char(e, "south", "EB05-052")).toBeTruthy();
    expect(player(e, "south").lifeCount).toBe(2);
  });

  test("Gloriosa prevents lethal damage at 0 Life", () => {
    const e = attackSouthLeader({ character: ["EB05-052"], life: 0 }, { optional: "yes" });
    expect(e.getState().status).not.toBe("finished");
    expect(trashIds(e, "south")).toContain("EB05-052");
  });

  test("Gloriosa does not replace damage to the opponent", () => {
    const e = OnePieceTestEngine.create({ character: ["OP18-003", "EB05-052"], life: 3 }, { life: 3, deck: 5 });
    e.attack("OP18-003", e.leader("north"));
    auto(e, { optional: "yes" });
    expect(player(e, "north").lifeCount).toBe(2);
    expect(char(e, "south", "EB05-052")).toBeTruthy();
  });
});

describe("card-mechanics.patch #5: activate a revealed card's Trigger (OP18-105)", () => {
  test("Spandam reveals Nero and runs Nero's [Trigger]", () => {
    const e = OnePieceTestEngine.create(
      { leaderCardId: "OP18-079", life: ["OP18-105"], hand: ["OP18-107"], deck: 5 },
      { character: ["OP18-003", { cardId: "OP18-002", rested: true }], life: 3 },
      { activeSeat: "north" },
    );
    e.attack("OP18-003", e.leader("south"), "north");
    auto(e, { options: ["activate"] });
    expect(handIds(e, "south")).toContain("OP18-107");
    expect(chars(e, "north")).toHaveLength(1);
  });
});
