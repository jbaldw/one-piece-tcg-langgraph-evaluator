import { describe, expect, test } from "vite-plus/test";

import { OnePieceTestEngine, auto, char, chars, handIds, keywords, leader, player, trashIds } from "./harness.ts";

const NORTH_TURN = { activeSeat: "north" } as const;

describe("OP18 red", () => {
  test("OP18-001 Karoo: Animal+Alabasta Characters gain Rush and +1000", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "OP18-001", character: ["OP18-003", "OP18-002"] });
    const seaCat = char(e, "south", "OP18-003");
    expect(seaCat.power).toBe(7000);
    expect(keywords(e, seaCat.instanceId!)).toContain("rush");
    expect(char(e, "south", "OP18-002").power).toBe(2000);
  });

  test("OP18-001 Karoo: draws 1 when an Alabasta Character is K.O.'d, once per turn", () => {
    const e = OnePieceTestEngine.create(
      {
        leaderCardId: "OP18-001",
        character: [{ cardId: "OP18-002", rested: true }, { cardId: "OP18-002", rested: true }],
        deck: 10,
      },
      { hand: ["OP18-040", "OP18-040"], activeDon: 10 },
      NORTH_TURN,
    );
    const hand = () => player(e, "south").handCount;
    const start = hand();
    e.play("OP18-040", "north");
    auto(e, { picks: ["OP18-002"] });
    expect(hand()).toBe(start + 1);
    e.play("OP18-040", "north");
    auto(e, { picks: ["OP18-002"] });
    expect(hand()).toBe(start + 1);
    expect(chars(e, "south")).toHaveLength(0);
  });

  test("OP18-002 Igaram: trash an Alabasta card to draw 2", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-002", "OP18-003"], deck: 5, activeDon: 1 });
    e.play("OP18-002");
    auto(e, { picks: ["OP18-003"] });
    expect(trashIds(e, "south")).toContain("OP18-003");
    expect(player(e, "south").handCount).toBe(2);
  });

  test("OP18-004 Karoo: gains Rush, Banish, and Unblockable by power", () => {
    const e = OnePieceTestEngine.create({
      character: [{ cardId: "OP18-004", attachedDon: 0 }, { cardId: "OP18-004", attachedDon: 3 }],
    });
    const [plain, charged] = chars(e, "south");
    expect(keywords(e, plain.instanceId!)).toEqual([]);
    expect(keywords(e, charged.instanceId!).sort()).toEqual(["banish", "rush", "unblockable"]);
  });

  test("OP18-005 Kung Fu Jugon: +1000 per Kung Fu Jugon on your turn only", () => {
    const e = OnePieceTestEngine.create({ character: ["OP18-005", "OP18-005"] });
    expect(chars(e, "south").map((c) => c.power)).toEqual([2000, 2000]);
    const opp = OnePieceTestEngine.create({ character: ["OP18-005", "OP18-005"] }, {}, NORTH_TURN);
    expect(chars(opp, "south").map((c) => c.power)).toEqual([0, 0]);
  });

  test("OP18-006 Koza: Rush and +1000 with Nefeltari Vivi", () => {
    const e = OnePieceTestEngine.create({ character: ["OP18-006", "OP18-011"] });
    const koza = char(e, "south", "OP18-006");
    expect(koza.power).toBe(5000);
    expect(keywords(e, koza.instanceId!)).toContain("rush");
    expect(char(OnePieceTestEngine.create({ character: ["OP18-006"] }), "south", "OP18-006").power).toBe(4000);
  });

  test("OP18-007 Smoker: Banish and +1000 under a Navy Leader", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "ST06-001", character: ["OP18-007"] });
    const smoker = char(e, "south", "OP18-007");
    expect(smoker.power).toBe(6000);
    expect(keywords(e, smoker.instanceId!)).toContain("banish");
  });

  test("OP18-008 Chaka: Rush under Alabasta Leader; trash a 5000-or-less Character to draw 2 and gain Banish", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "OP18-001", hand: ["OP18-008", "OP18-002"], deck: 5, activeDon: 5 });
    e.play("OP18-008");
    auto(e, { picks: ["OP18-002"] });
    const chaka = char(e, "south", "OP18-008");
    expect(keywords(e, chaka.instanceId!)).toEqual(expect.arrayContaining(["rush", "banish"]));
    expect(player(e, "south").handCount).toBe(2);
  });

  test("OP18-009 Super Spot-Billed Duck Troops: trash itself to play Karoo with 9 DON!!", () => {
    const e = OnePieceTestEngine.create({ character: ["OP18-009"], hand: ["OP18-004"], activeDon: 9 });
    e.activateMain("OP18-009");
    auto(e, { picks: ["OP18-004"] });
    expect(char(e, "south", "OP18-004")).toBeTruthy();
    expect(trashIds(e, "south")).toContain("OP18-009");
  });

  test("OP18-010 Tony Tony.Chopper: On K.O. returns a 4000-power-or-less Character from trash", () => {
    const e = OnePieceTestEngine.create(
      { character: [{ cardId: "OP18-010", rested: true }], trash: ["OP18-002", "OP18-003"] },
      { hand: ["OP18-040"], activeDon: 4 },
      NORTH_TURN,
    );
    e.play("OP18-040", "north");
    auto(e, { picks: ["OP18-010", "OP18-002"] });
    expect(handIds(e, "south")).toContain("OP18-002");
  });

  test("OP18-011 Nefeltari Vivi: Animal+Alabasta +1000; Blocker and +6000 on opponent's turn", () => {
    const mine = OnePieceTestEngine.create({ character: ["OP18-011", "OP18-003"] });
    expect(char(mine, "south", "OP18-003").power).toBe(7000);
    expect(char(mine, "south", "OP18-011").power).toBe(0);
    const theirs = OnePieceTestEngine.create({ character: ["OP18-011"] }, {}, NORTH_TURN);
    const vivi = char(theirs, "south", "OP18-011");
    expect(vivi.power).toBe(6000);
    expect(keywords(theirs, vivi.instanceId!)).toContain("blocker");
  });

  test("OP18-012 Pincers: When Attacking gives an Animal+Alabasta Character +1000", () => {
    const e = OnePieceTestEngine.create({ character: ["OP18-012", "OP18-003"] });
    e.attack("OP18-012", e.leader("north"));
    auto(e, { picks: ["OP18-003"] });
    expect(char(e, "south", "OP18-003").power).toBe(7000);
  });

  test("OP18-013 Pell: draw 2 and trash an opponent's 3000-base-power-or-less Character", () => {
    const e = OnePieceTestEngine.create(
      { leaderCardId: "OP18-001", hand: ["OP18-013", "OP18-002"], deck: 5, activeDon: 5 },
      { character: ["OP18-002"] },
    );
    e.play("OP18-013");
    auto(e, { picks: ["OP18-002", "OP18-002"] });
    expect(chars(e, "north")).toHaveLength(0);
    expect(trashIds(e, "north")).toContain("OP18-002");
    expect(keywords(e, char(e, "south", "OP18-013").instanceId!)).toContain("rush");
  });

  test("OP18-014 Portgas.D.Ace: When Attacking grants Rush to an Alabasta Character", () => {
    const e = OnePieceTestEngine.create({ character: ["OP18-014", { cardId: "OP18-003", playedOnTurn: 3 }] });
    e.attack("OP18-014", e.leader("north"));
    auto(e, { picks: ["OP18-003"] });
    expect(keywords(e, char(e, "south", "OP18-003").instanceId!)).toContain("rush");
  });

  test("OP18-015 Eyelashes: trash itself on the opponent's attack for -3000", () => {
    const e = OnePieceTestEngine.create(
      { leaderCardId: "OP18-001", character: ["OP18-015"] },
      { character: ["OP18-003"] },
      NORTH_TURN,
    );
    e.attack("OP18-003", e.leader("south"), "north");
    auto(e, { picks: ["OP18-003"] });
    expect(trashIds(e, "south")).toContain("OP18-015");
    expect(trashIds(e, "north").length + chars(e, "north").length).toBe(1);
    const attacker = chars(e, "north")[0];
    if (attacker) expect(attacker.power).toBe(3000);
  });

  test("OP18-016 Monkey.D.Luffy: Banish; On K.O. plays an Alabasta Character from hand", () => {
    const e = OnePieceTestEngine.create(
      { character: [{ cardId: "OP18-016", rested: true }], hand: ["OP18-003"] },
      { hand: ["OP18-040"], activeDon: 4 },
      NORTH_TURN,
    );
    expect(keywords(e, char(e, "south", "OP18-016").instanceId!)).toContain("banish");
    e.play("OP18-040", "north");
    auto(e, { picks: ["OP18-016", "OP18-003"] });
    expect(char(e, "south", "OP18-003")).toBeTruthy();
  });

  test("OP18-017 Roronoa Zoro: gives the Leader -2000 instead of an Alabasta Character leaving", () => {
    const e = OnePieceTestEngine.create(
      { character: ["OP18-017", "OP18-002"] },
      { hand: ["OP18-055"], activeDon: 3 },
      NORTH_TURN,
    );
    const before = leader(e, "south").power!;
    e.play("OP18-055", "north");
    auto(e, { picks: ["OP18-002"] });
    expect(char(e, "south", "OP18-002")).toBeTruthy();
    expect(leader(e, "south").power).toBe(before - 2000);
  });

  test("OP18-018 Let's Go, Karoo!!: all Alabasta Characters +1000", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-018"], character: ["OP18-002", "OP18-003"], activeDon: 1 });
    e.play("OP18-018");
    auto(e);
    expect(chars(e, "south").map((c) => c.power)).toEqual([3000, 7000]);
  });

  test("OP18-019 Quack!!!: -3000 only without a 7000-base-power Character", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-019"], activeDon: 1 }, { character: ["OP18-003"] });
    e.play("OP18-019");
    auto(e, { picks: ["OP18-003"] });
    expect(char(e, "north", "OP18-003").power).toBe(3000);
  });

  test("OP18-020 Stop Fighting!!!: adds all Life to hand and gives -5000 under Vivi", () => {
    const e = OnePieceTestEngine.create(
      { leaderCardId: "EB03-001", hand: ["OP18-020"], life: 2, activeDon: 1 },
      { character: ["OP18-003", "OP18-002"] },
      NORTH_TURN,
    );
    e.attack("OP18-003", e.leader("south"), "north");
    auto(e, { picks: ["OP18-020"] });
    expect(player(e, "south").lifeCount).toBeLessThanOrEqual(1);
    expect(leader(e, "north").power).toBeLessThan(5000);
  });
});
