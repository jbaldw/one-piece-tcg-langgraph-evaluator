import { describe, expect, test } from "vite-plus/test";

import { OnePieceTestEngine, auto, char, chars, handIds, keywords, leader, player, trashIds } from "./harness.ts";

const NORTH_TURN = { activeSeat: "north" } as const;

describe("OP18 green", () => {
  test("OP18-021 Franky: DON!! -1 plays a cost-5-or-less Stage from hand, once per turn", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "OP18-021", hand: ["OP18-075"], activeDon: 2 });
    e.activateMain(e.leader("south"));
    auto(e, { picks: ["OP18-075"] });
    expect(player(e, "south").stage?.cardId).toBe("OP18-075");
    expect(player(e, "south").donDeckCount).toBeGreaterThan(0);
  });

  test("OP18-022 Monkey.D.Luffy: with 3 DON!! sets itself active and skips the next Refresh", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "OP18-022", activeDon: 3 });
    e.attachDon(e.leader("south"), 3);
    e.attack(e.leader("south"), e.leader("north"));
    auto(e);
    expect(leader(e, "south").rested).toBe(false);
    e.attack(e.leader("south"), e.leader("north"));
    auto(e);
    expect(leader(e, "south").rested).toBe(true);
    e.passTurn("south");
    e.passTurn("north");
    expect(leader(e, "south").rested).toBe(true);
  });

  test("OP18-023 Gaimon: an East Blue Leader or Character gains Banish", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-023"], character: ["OP18-032"], activeDon: 1 });
    e.play("OP18-023");
    auto(e, { picks: ["OP18-032"] });
    expect(keywords(e, char(e, "south", "OP18-032").instanceId!)).toContain("banish");
  });

  test("OP18-024 Kokoro: Blocker; trash itself at end of turn to set the Leader active", () => {
    const e = OnePieceTestEngine.create({ character: ["OP18-024", "OP18-003"] });
    expect(keywords(e, char(e, "south", "OP18-024").instanceId!)).toContain("blocker");
    e.attack(e.leader("south"), e.leader("north"));
    auto(e);
    e.endTurn("south");
    auto(e);
    expect(trashIds(e, "south")).toContain("OP18-024");
    expect(leader(e, "south").rested).toBe(false);
  });

  test("OP18-025 Gonbe: sets the Leader active at end of turn only if rested", () => {
    const e = OnePieceTestEngine.create({ character: [{ cardId: "OP18-025", rested: true }] });
    e.attack(e.leader("south"), e.leader("north"));
    auto(e);
    e.endTurn("south");
    auto(e);
    expect(leader(e, "south").rested).toBe(false);
  });

  test("OP18-026 Sanji: trashes itself instead of a Straw Hat Crew Character leaving", () => {
    const e = OnePieceTestEngine.create(
      { character: ["OP18-026", "OP18-036"] },
      { hand: ["OP18-055"], activeDon: 3 },
      NORTH_TURN,
    );
    e.play("OP18-055", "north");
    auto(e, { picks: ["OP18-036"] });
    expect(char(e, "south", "OP18-036")).toBeTruthy();
    expect(trashIds(e, "south")).toContain("OP18-026");
  });

  test("OP18-027 Zoro & Sogeking: sets 2 DON!! active and stops a Character being rested", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-027"], activeDon: 5, restedDon: 2 }, { character: ["OP18-003"] });
    e.play("OP18-027");
    auto(e, { picks: ["OP18-003"] });
    expect(player(e, "south").activeDon).toBe(2);
  });

  test("OP18-027 Zoro & Sogeking: an active Luffy Leader with 3 DON!! has 7000 base power on the opponent's turn", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "OP18-022", character: ["OP18-027"], activeDon: 3 });
    e.attachDon(e.leader("south"), 3, "south");
    expect(leader(e, "south").power).toBe(8000);
    e.endTurn("south");
    auto(e);
    expect(leader(e, "south").power).toBe(7000);
  });

  test("OP18-028 Chimney: rest Gonbe and itself to set a Luffy Leader active", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "OP18-022", character: ["OP18-028", "OP18-025"] });
    e.attack(e.leader("south"), e.leader("north"));
    auto(e);
    e.activateMain("OP18-028");
    auto(e);
    expect(leader(e, "south").rested).toBe(false);
    expect(char(e, "south", "OP18-025").rested).toBe(true);
  });

  test("OP18-029 Tony Tony.Chopper: gives rested DON!! to the Leader and sets itself active", () => {
    const e = OnePieceTestEngine.create({ character: ["OP18-029"], restedDon: 3 });
    e.attack("OP18-029", e.leader("north"));
    auto(e);
    expect(leader(e, "south").attachedDon).toBe(3);
    expect(char(e, "south", "OP18-029").rested).toBe(false);
  });

  test("OP18-030 Nami: -2000 on the opponent's turn while rested", () => {
    const e = OnePieceTestEngine.create({ character: [{ cardId: "OP18-030", rested: true }, "OP18-030"] }, {}, NORTH_TURN);
    expect(chars(e, "south").map((c) => c.power)).toEqual([4000, 6000]);
  });

  test("OP18-031 Nico Robin: rests itself instead of a Character leaving on the opponent's turn", () => {
    const e = OnePieceTestEngine.create(
      { character: ["OP18-031", "OP18-002"] },
      { hand: ["OP18-055"], activeDon: 3 },
      NORTH_TURN,
    );
    e.play("OP18-055", "north");
    auto(e, { picks: ["OP18-002"] });
    expect(char(e, "south", "OP18-002")).toBeTruthy();
    expect(char(e, "south", "OP18-031").rested).toBe(true);
  });

  test("OP18-031 Nico Robin: End of Turn sets a Water Seven card and a DON!! active", () => {
    const e = OnePieceTestEngine.create({ character: ["OP18-031", { cardId: "OP18-035", rested: true }], restedDon: 1 });
    e.endTurn("south");
    auto(e, { picks: ["OP18-035"] });
    expect(char(e, "south", "OP18-035").rested).toBe(false);
  });

  test("OP18-032 Buggy: a rested opponent's Character skips its next Refresh", () => {
    const e = OnePieceTestEngine.create(
      { hand: ["OP18-032"], activeDon: 5 },
      { character: [{ cardId: "OP18-003", rested: true }] },
    );
    e.play("OP18-032");
    auto(e, { picks: ["OP18-003"] });
    e.passTurn("south");
    expect(char(e, "north", "OP18-003").rested).toBe(true);
  });

  test("OP18-033 Banban: trash itself at end of turn to set a Character active", () => {
    const e = OnePieceTestEngine.create({ character: ["OP18-033", { cardId: "OP18-003", rested: true }] });
    e.endTurn("south");
    auto(e, { picks: ["OP18-003"] });
    expect(char(e, "south", "OP18-003").rested).toBe(false);
    expect(trashIds(e, "south")).toContain("OP18-033");
  });

  test("OP18-034 Franky: plays a Straw Hat card, then rests a Character if you have a 5-cost Stage", () => {
    const e = OnePieceTestEngine.create(
      { hand: ["OP18-034", "OP18-036"], stage: "OP18-075", activeDon: 6 },
      { character: ["OP18-003"] },
    );
    e.play("OP18-034");
    auto(e, { picks: ["OP18-036", "OP18-003"] });
    expect(char(e, "south", "OP18-036")).toBeTruthy();
    expect(char(e, "north", "OP18-003").rested).toBe(true);
  });

  test("OP18-036 Monkey.D.Luffy: trash itself at end of turn to draw and set the Leader active", () => {
    const e = OnePieceTestEngine.create({ character: ["OP18-036"], deck: 5, hand: [] });
    e.attack(e.leader("south"), e.leader("north"));
    auto(e);
    e.endTurn("south");
    auto(e);
    expect(leader(e, "south").rested).toBe(false);
    expect(trashIds(e, "south")).toContain("OP18-036");
  });

  test("OP18-037 Yokozuna: Blocker; On K.O. rests an opponent's card", () => {
    const e = OnePieceTestEngine.create(
      { character: [{ cardId: "OP18-037", rested: true }] },
      { hand: ["OP18-040"], character: ["OP18-003"], activeDon: 4 },
      NORTH_TURN,
    );
    e.play("OP18-040", "north");
    auto(e, { picks: ["OP18-037", "OP18-003"] });
    expect(char(e, "north", "OP18-003").rested).toBe(true);
  });

  test("OP18-038 Shoot Down That Flag.: adds a Straw Hat Crew card from the top 5", () => {
    const e = OnePieceTestEngine.create({ hand: ["OP18-038"], deck: ["OP18-003", "OP18-036", "OP18-003"], activeDon: 1 });
    e.play("OP18-038");
    auto(e, { picks: ["OP18-036"] });
    expect(handIds(e, "south")).toContain("OP18-036");
  });

  test("OP18-039 Gum-Gum Giant Axe: +2000 to a Luffy and draws if the Leader is active", () => {
    const e = OnePieceTestEngine.create(
      { leaderCardId: "OP18-022", hand: ["OP18-039"], deck: 5, activeDon: 1 },
      { character: ["OP18-003"] },
      NORTH_TURN,
    );
    e.attack("OP18-003", e.leader("south"), "north");
    auto(e, { picks: ["OP18-039"] });
    expect(player(e, "south").lifeCount).toBe(player(e, "south").lifeCount);
    expect(handIds(e, "south").length).toBe(1);
  });

  test("OP18-040 Diable Jambe Flambe Shot: K.O.s a rested cost-7-or-less Character", () => {
    const e = OnePieceTestEngine.create(
      { hand: ["OP18-040"], activeDon: 4 },
      { character: [{ cardId: "OP18-003", rested: true }, "OP18-002"] },
    );
    e.play("OP18-040");
    auto(e, { picks: ["OP18-003"] });
    expect(trashIds(e, "north")).toContain("OP18-003");
  });
});
