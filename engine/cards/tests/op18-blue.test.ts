import { describe, expect, test } from "vite-plus/test";

import { OnePieceTestEngine, auto, char, chars, handIds, keywords, leader, player, trashIds } from "./harness.ts";

const NORTH_TURN = { activeSeat: "north" } as const;

describe("OP18 blue", () => {
  test("OP18-041 Ms. All Sunday: a 3000+ Baroque Works Character K.O.'d draws 1 and the opponent discards 1", () => {
    const e = OnePieceTestEngine.create(
      { leaderCardId: "OP18-041", character: [{ cardId: "OP18-044", rested: true }, { cardId: "OP18-044", rested: true }], deck: 5, hand: [] },
      { hand: ["OP18-003", "OP18-040", "OP18-040"], activeDon: 8 },
      NORTH_TURN,
    );
    e.play("OP18-040", "north");
    auto(e);
    expect(player(e, "south").handCount).toBe(1);
    expect(player(e, "north").handCount).toBe(1);
    e.play("OP18-040", "north");
    auto(e);
    expect(player(e, "south").handCount).toBe(2);
  });

  test("OP18-042 Hack: gives a rested DON!! to a Dressrosa card; On K.O. draws", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "OP04-039", character: ["OP18-042"], restedDon: 1 });
    e.activateMain("OP18-042");
    auto(e);
    expect(leader(e, "south").attachedDon + char(e, "south", "OP18-042").attachedDon).toBe(1);
  });

  test("OP18-044 Mr.Beans & Miss.Katherina: DON!! x1 +1000; draw 1 and trash 1", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-044", "OP18-003"], deck: 5, activeDon: 4 });
    e.play("OP18-044");
    auto(e, { picks: ["OP18-003"] });
    expect(trashIds(e, "south")).toContain("OP18-003");
    e.attachDon(char(e, "south", "OP18-044").instanceId!, 1);
    expect(char(e, "south", "OP18-044").power).toBe(6000);
  });

  test("OP18-045 Mr.Prince: +1000 per 5 Events in trash and counts as Sanji", () => {
    const e = OnePieceTestEngine.create({ character: ["OP18-045"], trash: Array(10).fill("OP18-040") });
    expect(char(e, "south", "OP18-045").power).toBe(6000);
    const lookup = OnePieceTestEngine.create({ character: ["OP18-045", "OP18-026"] });
    expect(chars(lookup, "south")).toHaveLength(2);
  });

  test("OP18-046 Mr.0 & Ms. All Sunday: draws 2 and gives up to 2 rested DON!! to each", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-046"], character: ["OP18-044"], deck: 5, activeDon: 9, restedDon: 4 });
    e.play("OP18-046");
    auto(e);
    expect(player(e, "south").handCount).toBe(2);
    const attached = leader(e, "south").attachedDon + chars(e, "south").reduce((n, c) => n + c.attachedDon, 0);
    expect(attached).toBeGreaterThanOrEqual(4);
  });

  test("OP18-046 Mr.0 & Ms. All Sunday: a Baroque Works Leader's base power becomes 7000 on the opponent's attack", () => {
    const e = OnePieceTestEngine.create(
      { leaderCardId: "OP18-041", character: ["OP18-046"], hand: ["OP18-003"] },
      { character: ["OP18-003"] },
      NORTH_TURN,
    );
    e.attack("OP18-003", e.leader("south"), "north");
    auto(e, { picks: ["OP18-003"] });
    expect(leader(e, "south").power).toBe(7000);
  });

  test("OP18-047 Mr.1(Daz.Bonez): a Baroque Works Leader gains Unblockable", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "OP18-041", hand: ["OP18-047"], activeDon: 2 });
    e.play("OP18-047");
    auto(e);
    expect(keywords(e, e.leader("south"))).toContain("unblockable");
  });

  test("OP18-048 Mr.1 & Miss Doublefinger: Rush; plays a Baroque Works cost-5-or-less Character", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-048", "OP18-044"], activeDon: 6 });
    e.play("OP18-048");
    auto(e, { picks: ["OP18-044"] });
    expect(char(e, "south", "OP18-044")).toBeTruthy();
    expect(keywords(e, char(e, "south", "OP18-048").instanceId!)).toContain("rush");
  });

  test("OP18-049 Mr.2.Bon.Kurei(Bentham): searches Baroque Works and gives a rested DON!!", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-049"], deck: ["OP18-003", "OP18-044"], activeDon: 5, restedDon: 1 });
    e.play("OP18-049");
    auto(e, { picks: ["OP18-044"] });
    expect(handIds(e, "south")).toContain("OP18-044");
  });

  test("OP18-050 Mr.3 & Miss.Goldenweek: a cost-7-or-less Character cannot attack", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "OP18-041", hand: ["OP18-050"], activeDon: 5 }, { character: ["OP18-003"] });
    e.play("OP18-050");
    auto(e, { picks: ["OP18-003"] });
    e.endTurn("south");
    auto(e);
    const seaCat = char(e, "north", "OP18-003").instanceId!;
    expect(() => e.declareAttack(seaCat, e.leader("south"), "north")).toThrow();
  });

  test("OP18-051 Mr.4 & Miss.MerryChristmas: rest 5 DON!! to bottom-deck two Characters", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-051"], activeDon: 7 }, { character: ["OP18-003", "OP18-002"] });
    e.play("OP18-051");
    auto(e, { picks: ["OP18-003", "OP18-002"] });
    expect(chars(e, "north")).toHaveLength(0);
  });

  test("OP18-052 Mr.5 & Miss.Valentine: plays a Baroque Works cost-3-or-less Character", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-052", "OP18-044"], activeDon: 5 });
    e.play("OP18-052");
    auto(e, { picks: ["OP18-044"] });
    expect(char(e, "south", "OP18-044")).toBeTruthy();
  });

  test("OP18-053 Mr.7 & Miss.Father'sDay: rearranges the top 3", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-053"], deck: 5, activeDon: 2 });
    e.play("OP18-053");
    auto(e);
    expect(player(e, "south").deckCount).toBe(5);
  });

  test("OP18-054 Mr.8 & Ms. Monday: trashes a card from hand instead of a Baroque Works Character leaving", () => {
    const e = OnePieceTestEngine.create(
      { character: ["OP18-054", "OP18-044"], hand: ["OP18-003"] },
      { hand: ["OP18-055"], activeDon: 3 },
      NORTH_TURN,
    );
    e.play("OP18-055", "north");
    auto(e, { picks: ["OP18-054"] });
    expect(char(e, "south", "OP18-054")).toBeTruthy();
    expect(trashIds(e, "south")).toContain("OP18-003");
  });

  test("OP18-055 Mr.9 & Ms. Wednesday: returns a cost-2-or-less Character", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-055"], activeDon: 3 }, { character: ["OP18-002"] });
    e.play("OP18-055");
    auto(e);
    expect(handIds(e, "north")).toContain("OP18-002");
  });

  test("OP18-056 Mr.13 & Ms.Friday: bottom-deck another Baroque Works Character to make the opponent discard", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-056"], character: ["OP18-044"], activeDon: 2 }, { hand: ["OP18-003"] });
    e.play("OP18-056");
    auto(e);
    expect(chars(e, "south").map((c) => c.cardId)).toEqual(["OP18-056"]);
    expect(trashIds(e, "north")).toContain("OP18-003");
  });

  test("OP18-057 Atomic Dicer: rest 3 DON!! to return a cost-5-or-less Character", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-057"], activeDon: 4 }, { character: ["OP18-003"] });
    e.play("OP18-057");
    auto(e);
    expect(handIds(e, "north")).toContain("OP18-003");
  });

  test("OP18-058 This Kingdom is Doomed: return your Character to bottom-deck a cost-4-or-less Character", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-058"], character: ["OP18-002"], activeDon: 3 }, { character: ["OP18-044"] });
    e.play("OP18-058");
    auto(e, { picks: ["OP18-002", "OP18-044"] });
    expect(handIds(e, "south")).toContain("OP18-002");
    expect(chars(e, "north")).toHaveLength(0);
  });

  test("OP18-059 I Pray For Your Success.: rest 1 DON!! and trash a Baroque Works card to draw 2", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-059", "OP18-044"], deck: 5, activeDon: 1 });
    e.play("OP18-059");
    auto(e);
    expect(player(e, "south").handCount).toBe(2);
    expect(trashIds(e, "south")).toContain("OP18-044");
  });
});
