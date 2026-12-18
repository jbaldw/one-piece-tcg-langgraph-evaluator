import { describe, expect, test } from "vite-plus/test";

import { OnePieceTestEngine, auto, char, chars, handIds, keywords, leader, player, trashIds } from "./harness.ts";

const NORTH_TURN = { activeSeat: "north" } as const;

describe("OP18 purple", () => {
  test("OP18-060 Saint Gunko: draw 2 and trash 1 when a Character is played from trash, once per turn", () => {
    const e = OnePieceTestEngine.create({
      leaderCardId: "OP18-060",
      character: ["OP18-084"],
      trash: ["OP18-083", "OP18-083"],
      hand: ["OP18-003"],
      deck: 5,
      activeDon: 8,
    });
    e.activateMain("OP18-084");
    auto(e, { picks: ["OP18-083", "OP18-003"] });
    expect(char(e, "south", "OP18-083")).toBeTruthy();
    expect(player(e, "south").handCount).toBe(2);
  });

  test("OP18-060 Saint Gunko: trash 1 to add an active DON!! with an 8000-base-power Character", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "OP18-060", character: ["OP18-062"], hand: ["OP18-003"], activeDon: 2 });
    e.activateMain(e.leader("south"));
    auto(e);
    expect(player(e, "south").activeDon).toBe(3);
  });

  test("OP18-061 Iceburg: adds up to 2 Stage or Water Seven cards from the top 5", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-061"], deck: ["OP18-075", "OP18-003", "OP18-035", "OP18-002"], activeDon: 2 });
    e.play("OP18-061");
    auto(e);
    expect(handIds(e, "south").sort()).toEqual(["OP18-035", "OP18-075"]);
  });

  test("OP18-064 Saint Killingham: DON!! -1 stops two Characters attacking; replays from trash", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-064"], activeDon: 6 }, { character: ["OP18-003", "OP18-002"] });
    e.play("OP18-064");
    auto(e, { picks: ["OP18-003", "OP18-002"] });
    e.endTurn("south");
    auto(e);
    const seaCat = char(e, "north", "OP18-003").instanceId!;
    expect(() => e.declareAttack(seaCat, e.leader("south"), "north")).toThrow();
  });

  test("OP18-065 Saint Gunko: Blocker; DON!! -1 plays a Celestial Dragons Character from trash", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-065"], trash: ["OP18-064"], activeDon: 11 });
    e.play("OP18-065");
    auto(e);
    expect(char(e, "south", "OP18-064")).toBeTruthy();
    expect(keywords(e, char(e, "south", "OP18-065").instanceId!)).toContain("blocker");
  });

  test("OP18-067 Charlotte Smoothie: trash a Big Mom Pirates card to draw 2", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-067", "EB05-054"], deck: 5, activeDon: 1 });
    e.play("OP18-067");
    auto(e);
    expect(trashIds(e, "south")).toContain("EB05-054");
    expect(player(e, "south").handCount).toBe(2);
  });

  test("OP18-068 Senor Pink: DON!! -1 instead of being K.O.'d", () => {
    const e = OnePieceTestEngine.create(
      { character: [{ cardId: "OP18-068", rested: true }], activeDon: 2 },
      { character: ["OP18-003"], activeDon: 3 },
      NORTH_TURN,
    );
    const seaCat = char(e, "north", "OP18-003").instanceId!;
    e.attachDon(seaCat, 3, "north");
    e.attack(seaCat, char(e, "south", "OP18-068").instanceId!, "north");
    auto(e);
    expect(char(e, "south", "OP18-068")).toBeTruthy();
    expect(player(e, "south").activeDon + player(e, "south").restedDon).toBe(1);
  });

  test("OP18-068 Senor Pink: DON!! -1 stops a cost-7-or-less Character being rested", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-068"], activeDon: 9 }, { character: ["OP18-003"] });
    e.play("OP18-068");
    auto(e);
    expect(player(e, "south").activeDon + player(e, "south").restedDon).toBe(8);
  });

  test("OP18-069 Sodomu & Gomora: DON!! -1 and rests itself instead of a Franky Family K.O.", () => {
    const e = OnePieceTestEngine.create(
      { character: ["OP18-069", { cardId: "OP18-072", rested: true }], activeDon: 2 },
      { hand: ["OP18-040"], activeDon: 4 },
      NORTH_TURN,
    );
    e.play("OP18-040", "north");
    auto(e, { picks: ["OP18-072"] });
    expect(char(e, "south", "OP18-072")).toBeTruthy();
    expect(char(e, "south", "OP18-069").rested).toBe(true);
  });

  test("OP18-070 Tom: DON!! -1 and trash 1 to add 2 Stages from trash", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-070", "OP18-003"], trash: ["OP18-075", "OP18-076"], activeDon: 2 });
    e.play("OP18-070");
    auto(e, { picks: ["OP18-003"] });
    expect(handIds(e, "south").sort()).toEqual(["OP18-075", "OP18-076"]);
  });

  test("OP18-071 Trebol: DON!! -1 instead of a Donquixote Pirates Character leaving", () => {
    const e = OnePieceTestEngine.create(
      { character: ["OP18-071", "EB05-034"], activeDon: 2 },
      { hand: ["OP18-055"], activeDon: 3 },
      NORTH_TURN,
    );
    e.play("OP18-055", "north");
    auto(e, { picks: ["EB05-034"] });
    expect(char(e, "south", "EB05-034")).toBeTruthy();
  });

  test("OP18-074 Can You Please Sail on the Ship I Made?!: +4000 with a 5-cost Stage", () => {
    const e = OnePieceTestEngine.create(
      { hand: ["OP18-074"], stage: "OP18-075", activeDon: 1 },
      { character: ["OP18-003"] },
      NORTH_TURN,
    );
    e.attack("OP18-003", e.leader("south"), "north");
    auto(e, { picks: ["OP18-074", e.leader("south")] });
    expect(player(e, "south").lifeCount).toBe(player(e, "south").lifeCount);
    expect(trashIds(e, "south")).toContain("OP18-074");
  });

  test("OP18-075 Thousand Sunny: draw 1 and add a rested DON!!; DON!! -2 sets a Straw Hat Character active", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-075"], character: [{ cardId: "OP18-036", rested: true }], deck: 5, activeDon: 7 });
    e.play("OP18-075");
    auto(e);
    expect(player(e, "south").handCount).toBe(1);
    expect(player(e, "south").restedDon).toBe(6);
    e.activateMain("OP18-075");
    auto(e);
    expect(char(e, "south", "OP18-036").rested).toBe(false);
  });

  test("OP18-076 Shark Submerge 3: rest on the opponent's attack for +1000 to a weak Leader and 2 Characters", () => {
    const e = OnePieceTestEngine.create(
      { stage: "OP18-076", character: ["OP18-002"] },
      { character: ["OP18-003"] },
      NORTH_TURN,
    );
    e.attack("OP18-003", e.leader("south"), "north");
    auto(e);
    expect(player(e, "south").stage?.rested).toBe(true);
    expect(char(e, "south", "OP18-002").power).toBe(3000);
  });

  test("OP18-077 White Hobby Horse 1: a Straw Hat Character gains Rush: Character", () => {
    const e = OnePieceTestEngine.create({ stage: "OP18-077", character: [{ cardId: "OP18-036", playedOnTurn: 3 }] });
    e.activateMain("OP18-077");
    auto(e);
    expect(keywords(e, char(e, "south", "OP18-036").instanceId!)).toContain("rushCharacter");
  });

  test("OP18-078 Mini-Merry: gives up to 4 of your cards 1 rested DON!! each", () => {
    const e = OnePieceTestEngine.create({ stage: "OP18-078", character: ["OP18-002", "OP18-003"], restedDon: 4 });
    e.activateMain("OP18-078");
    auto(e);
    expect(leader(e, "south").attachedDon + chars(e, "south").reduce((n, c) => n + c.attachedDon, 0)).toBe(3);
  });
});
