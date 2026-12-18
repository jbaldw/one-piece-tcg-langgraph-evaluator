import { describe, expect, test } from "vite-plus/test";

import { OnePieceTestEngine, auto, char, chars, handIds, keywords, leader, player, trashIds } from "./harness.ts";

const NORTH_TURN = { activeSeat: "north" } as const;
const SPANDAM = "OP18-079";

describe("OP18 black", () => {
  test("OP18-079 Spandam: rest 2 DON!!, itself, and trash a CP card to add Life", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: SPANDAM, hand: ["OP18-110"], deck: 5, life: 2, activeDon: 2 });
    e.activateMain(e.leader("south"));
    auto(e);
    expect(player(e, "south").lifeCount).toBe(3);
    expect(leader(e, "south").rested).toBe(true);
  });

  test("OP18-080 Van Augur: On K.O. draws 1", () => {
    const e = OnePieceTestEngine.create(
      { character: [{ cardId: "OP18-080", rested: true }], deck: 5, hand: [] },
      { hand: ["OP18-040"], activeDon: 4 },
      NORTH_TURN,
    );
    e.play("OP18-040", "north");
    auto(e);
    expect(player(e, "south").handCount).toBe(1);
  });

  test("OP18-081 Oars: Double Attack and Blocker with a Gecko Moria Character", () => {
    const e = OnePieceTestEngine.create({ character: ["OP18-081", "OP06-086"] });
    expect(keywords(e, char(e, "south", "OP18-081").instanceId!).sort()).toEqual(["blocker", "doubleAttack"]);
  });

  test("OP18-082 Catarina Devon: base power copies the opponent's Leader when attacking", () => {
    const e = OnePieceTestEngine.create({ character: ["OP18-082"] });
    e.attack("OP18-082", e.leader("north"));
    auto(e);
    expect(char(e, "south", "OP18-082").power).toBe(leader(e, "north").power);
  });

  test("OP18-083 Saint Killingham: plays Sleeptids from trash on your turn", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-083"], trash: ["OP18-093"], activeDon: 5 });
    e.play("OP18-083");
    auto(e);
    expect(char(e, "south", "OP18-093")).toBeTruthy();
  });

  test("OP18-083 Saint Killingham: trash 2 to replay itself on K.O.", () => {
    const e = OnePieceTestEngine.create(
      { character: [{ cardId: "OP18-083", rested: true }], hand: ["OP18-003", "OP18-003"] },
      { hand: ["OP18-040"], activeDon: 4 },
      NORTH_TURN,
    );
    e.play("OP18-040", "north");
    auto(e);
    expect(char(e, "south", "OP18-083")).toBeTruthy();
    expect(player(e, "south").handCount).toBe(0);
  });

  test("OP18-084 Saint Gunko: searches Holy Knights of God; rest 4 DON!! to play one from trash", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-084"], deck: ["OP18-003", "OP18-119", "OP18-002", "OP18-002", "OP18-002", "OP18-002"], trash: ["OP18-088"], activeDon: 5 });
    e.play("OP18-084");
    auto(e);
    expect(handIds(e, "south")).toContain("OP18-119");
    e.activateMain("OP18-084");
    auto(e);
    expect(char(e, "south", "OP18-088")).toBeTruthy();
  });

  test("OP18-085 Cerberus: return itself to grant Saint Shamrock Rush, Banish, or Unblockable", () => {
    const e = OnePieceTestEngine.create({ character: ["OP18-085", { cardId: "OP18-119", playedOnTurn: 3 }] });
    e.activateMain("OP18-085");
    auto(e);
    expect(handIds(e, "south")).toContain("OP18-085");
    expect(keywords(e, char(e, "south", "OP18-119").instanceId!)).toHaveLength(1);
    expect(["rush", "banish", "unblockable"]).toContain(keywords(e, char(e, "south", "OP18-119").instanceId!)[0]);
  });

  test("OP18-086 Goldberg: +12 cost; On K.O. K.O.s a cost-4-or-less Character", () => {
    const e = OnePieceTestEngine.create(
      { character: [{ cardId: "OP18-086", rested: true }] },
      { hand: ["OP18-040"], character: ["OP18-002"], activeDon: 4 },
      NORTH_TURN,
    );
    expect(char(e, "south", "OP18-086").cost).toBe(15);
    e.play("OP18-040", "north");
    auto(e);
    expect(chars(e, "north")).toHaveLength(1);
  });

  test("OP18-087 Stansen: +2000 when all your Characters cost 12 or more", () => {
    const only = OnePieceTestEngine.create({ character: ["OP18-087", "OP18-086"] });
    expect(char(only, "south", "OP18-087").power).toBe(6000);
    const mixed = OnePieceTestEngine.create({ character: ["OP18-087", "OP18-002"] });
    expect(char(mixed, "south", "OP18-087").power).toBe(4000);
  });

  test("OP18-088 Saint Sommers: with 6 DON!! K.O.s a base-cost-4-or-less Character", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-088"], activeDon: 6 }, { character: ["OP18-002"] });
    e.play("OP18-088");
    auto(e);
    expect(chars(e, "north")).toHaveLength(0);
  });

  test("OP18-089 Dorry: trash 1 to make the opponent trash 1", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-089", "OP18-003"], activeDon: 4 }, { hand: ["OP18-002"] });
    e.play("OP18-089");
    auto(e);
    expect(trashIds(e, "north")).toContain("OP18-002");
  });

  test("OP18-091 Brogy: trash 1 when attacking to add a cost-2-or-less Character from trash", () => {
    const e = OnePieceTestEngine.create({ character: ["OP18-091"], hand: ["OP18-003"], trash: ["OP18-002"] });
    e.attack("OP18-091", e.leader("north"));
    auto(e);
    expect(handIds(e, "south")).toContain("OP18-002");
  });

  test("OP18-092 Roronoa Zoro: +3000 with a cost-12 Character; Rush with 10 cards in trash", () => {
    const e = OnePieceTestEngine.create({ character: ["OP18-092"], trash: 10 }, { character: ["OP18-086"] });
    const zoro = char(e, "south", "OP18-092");
    expect(zoro.power).toBe(5000);
    expect(keywords(e, zoro.instanceId!)).toContain("rush");
  });

  test("OP18-093 Sleeptids: Blocker", () => {
    const e = OnePieceTestEngine.create({ character: ["OP18-093"] });
    expect(keywords(e, char(e, "south", "OP18-093").instanceId!)).toContain("blocker");
  });

  test("OP18-094 Hee Hee Hee!!: adds an Elbaph card from the top 5", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-094"], deck: ["OP18-003", "OP18-092"], activeDon: 1 });
    e.play("OP18-094");
    auto(e);
    expect(handIds(e, "south")).toEqual(["OP18-092"]);
  });

  test("OP18-095 I'm Late, I'm Very Late!!: adds Sleeptids under a Celestial Dragons Leader", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "OP18-060", hand: ["OP18-095"], deck: ["OP18-003", "OP18-093"], activeDon: 1 });
    e.play("OP18-095");
    auto(e);
    expect(handIds(e, "south")).toEqual(["OP18-093"]);
  });

  test("OP18-096 I'll Make the Call: rest 3 DON!! to play a Holy Knights of God Character from trash", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-096"], trash: ["OP18-088"], activeDon: 4 });
    e.play("OP18-096");
    auto(e);
    expect(char(e, "south", "OP18-088")).toBeTruthy();
  });

  test("OP18-097 Abyss Pentagram: draw 1 and mill 2; Holy Knights of God cost 1 less", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "OP18-060", hand: ["OP18-097", "OP18-088"], deck: 5, activeDon: 6 });
    e.play("OP18-097");
    auto(e);
    expect(player(e, "south").deckCount).toBe(2);
    e.play("OP18-088");
    auto(e);
    expect(player(e, "south").activeDon).toBe(0);
  });
});

describe("OP18 yellow", () => {
  test("OP18-098 Onigumo: Unblockable", () => {
    const e = OnePieceTestEngine.create({ character: ["OP18-098"] });
    expect(keywords(e, char(e, "south", "OP18-098").instanceId!)).toContain("unblockable");
  });

  test("OP18-099 Kaku: adds a CP card from hand to Life face-up", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-099", "OP18-110"], life: 1, activeDon: 7 });
    e.play("OP18-099");
    auto(e, { options: ["top"] });
    expect(player(e, "south").lifeCount).toBe(2);
  });

  test("OP18-100 Kalifa: draws 1 then adds a CP card to Life", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-100", "OP18-110"], deck: 3, life: 1, activeDon: 6 });
    e.play("OP18-100");
    auto(e, { options: ["top"] });
    expect(player(e, "south").lifeCount).toBe(2);
    expect(player(e, "south").handCount).toBe(1);
  });

  test("OP18-103 Jabra: On K.O. adds Life from deck and trashes an opposing Life card", () => {
    const e = OnePieceTestEngine.create(
      { character: [{ cardId: "OP18-103", rested: true }], deck: 3, life: 1 },
      { hand: ["OP18-040"], life: 3, activeDon: 4 },
      NORTH_TURN,
    );
    e.play("OP18-040", "north");
    auto(e);
    expect(player(e, "south").lifeCount).toBe(2);
    expect(player(e, "north").lifeCount).toBe(2);
  });

  test("OP18-104/106/111/112 vanilla keywords", () => {
    const e = OnePieceTestEngine.create({ character: ["OP18-104", "OP18-106", "OP18-111", "OP18-112"] });
    expect(chars(e, "south").map((c) => keywords(e, c.instanceId!))).toEqual([
      ["banish"],
      ["doubleAttack"],
      ["rush"],
      ["blocker"],
    ]);
  });

  test("OP18-108 Funkfreed: trash a CP card to draw 2; rest to give Spandam +1000", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: SPANDAM, hand: ["OP18-108", "OP18-110"], deck: 5, activeDon: 1 });
    e.play("OP18-108");
    auto(e);
    expect(player(e, "south").handCount).toBe(2);
    expect(char(e, "south", "OP18-108")).toBeTruthy();
  });

  test("OP18-110 Blueno: adds a CP card other than Blueno from the top 4", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-110"], deck: ["OP18-110", "OP18-109"], activeDon: 1 });
    e.play("OP18-110");
    auto(e);
    expect(handIds(e, "south")).toEqual(["OP18-109"]);
  });

  test("OP18-113 Rob Lucci: On Play trashes an opposing Life card", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-113"], activeDon: 8 }, { life: 3 });
    e.play("OP18-113");
    auto(e);
    expect(player(e, "north").lifeCount).toBe(2);
  });

  test("OP18-114 Wanze: rearranges Life", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-114"], life: 3, activeDon: 3 });
    e.play("OP18-114");
    auto(e);
    expect(player(e, "south").lifeCount).toBe(3);
  });

  test("OP18-115 Ten Finger Pistol: K.O.s a cost-5-or-less Character", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-115"], activeDon: 4 }, { character: ["OP18-003"] });
    e.play("OP18-115");
    auto(e);
    expect(chars(e, "north")).toHaveLength(0);
  });

  test("OP18-116 Iron Body Empty Tree: trash 1 for +3000 during battle", () => {
    const e = OnePieceTestEngine.create(
      { hand: ["OP18-116", "OP18-002"], life: 2 },
      { character: ["OP18-003"] },
      NORTH_TURN,
    );
    e.attack("OP18-003", e.leader("south"), "north");
    auto(e, { picks: ["OP18-116"] });
    expect(player(e, "south").lifeCount).toBe(2);
  });

  test("OP18-117 Buster Call: trash all Life to wipe Characters and play Vice Admirals", () => {
    const e = OnePieceTestEngine.create(
      { leaderCardId: SPANDAM, hand: ["OP18-117"], character: ["OP18-110"], life: 2, deck: ["OP18-098", "OP18-104", "OP18-106"], activeDon: 10 },
      { character: ["OP18-003"] },
    );
    e.play("OP18-117");
    auto(e);
    expect(player(e, "south").lifeCount).toBe(0);
    expect(chars(e, "north")).toHaveLength(0);
    expect(chars(e, "south").map((c) => c.cardId).sort()).toEqual(["OP18-098", "OP18-104", "OP18-106"]);
  });

  test("OP18-118 Monkey.D.Luffy: sets 3 DON!! active", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-118"], activeDon: 9, restedDon: 1 }, { character: ["OP18-003"] });
    e.play("OP18-118");
    auto(e);
    expect(player(e, "south").activeDon).toBe(3);
  });

  test("OP18-119 Saint Shamrock: when played this turn, plays a Holy Knights of God Character from trash", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-119"], trash: ["OP18-088"], activeDon: 8 });
    e.play("OP18-119");
    auto(e);
    e.activateMain("OP18-119");
    auto(e);
    expect(char(e, "south", "OP18-088")).toBeTruthy();
  });
});
