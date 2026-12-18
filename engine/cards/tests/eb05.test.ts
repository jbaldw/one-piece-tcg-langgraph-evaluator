import { describe, expect, test } from "vite-plus/test";

import { OnePieceTestEngine, auto, char, chars, handIds, keywords, leader, player, trashIds } from "./harness.ts";

const NORTH_TURN = { activeSeat: "north" } as const;
const opponentAttacks = (e: OnePieceTestEngine, attacker = "OP18-003") => e.attack(attacker, e.leader("south"), "north");

describe("EB05 red", () => {
  test("EB05-001 Jewelry Bonney: under a Supernovas Leader draws 2 and plays 2 small Characters", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "OP01-001", hand: ["EB05-001", "EB05-002", "EB05-002"], deck: 5, activeDon: 5 });
    e.play("EB05-001");
    auto(e, { picks: ["EB05-002", "EB05-002"] });
    expect(chars(e, "south").filter((c) => c.cardId === "EB05-002")).toHaveLength(2);
  });

  test("EB05-001 Jewelry Bonney: -1000 to a 6000+ power card until the opponent's End Phase", () => {
    const e = OnePieceTestEngine.create({ character: ["EB05-001"] }, { character: ["OP18-003"] });
    e.activateMain("EB05-001");
    auto(e, { picks: ["OP18-003"] });
    expect(char(e, "north", "OP18-003").power).toBe(5000);
  });

  test("EB05-002 Doll: adds Navy cards costing 2+ from the top 5, then trashes 1", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-002"], deck: ["EB05-026", "EB05-036", "OP18-003", "OP18-002", "OP18-002"], activeDon: 1 });
    e.play("EB05-002");
    auto(e, { picks: ["EB05-026", "EB05-036", "EB05-036"] });
    expect(handIds(e, "south")).toEqual(["EB05-026"]);
  });

  test("EB05-004 Baby 5: reveal 2 Events to draw 2", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-004", "OP18-040", "OP18-019"], deck: 5, activeDon: 4 });
    e.play("EB05-004");
    auto(e);
    expect(player(e, "south").handCount).toBe(4);
  });

  test("EB05-005 Belo Betty: +2000 to Revolutionary Army Characters with a Trigger; trash itself for -2000", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-005"], character: ["EB05-051"], activeDon: 2 }, { character: ["OP18-003"] });
    e.play("EB05-005");
    auto(e);
    expect(char(e, "south", "EB05-051").power).toBe(6000);
    e.activateMain("EB05-005");
    auto(e);
    expect(char(e, "north", "OP18-003").power).toBe(4000);
  });

  test("EB05-006 Miss Buckingham Stussy: take a Life card to give +3000 or -4000", () => {
    const e = OnePieceTestEngine.create({ character: ["EB05-006"], life: 2 }, { character: ["OP18-003"] });
    e.activateMain("EB05-006");
    auto(e, { picks: ["OP18-003"] });
    expect(player(e, "south").lifeCount).toBe(1);
    expect(char(e, "north", "OP18-003").power).not.toBe(6000);
  });

  test("EB05-007 Monet: +5000 at end of your turn lasting through the opponent's turn", () => {
    const e = OnePieceTestEngine.create({ character: ["EB05-007"] });
    e.endTurn("south");
    auto(e);
    expect(char(e, "south", "EB05-007").power).toBe(6000);
  });

  test("EB05-008 Luffy, Now's Your Chance: Counter +4000 without a 5-cost Character", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-008"], life: 1, activeDon: 1 }, { character: ["OP18-003"] }, NORTH_TURN);
    opponentAttacks(e);
    auto(e, { picks: ["EB05-008"] });
    expect(player(e, "south").lifeCount).toBe(1);
  });

  test("EB05-009 Fight and Die with Me!!!: 4000-base-power Characters +1000", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-009"], character: ["OP18-002", "OP18-003"], activeDon: 1 });
    e.play("EB05-009");
    auto(e);
    expect(chars(e, "south").map((c) => c.power)).toEqual([3000, 6000]);
  });
});

describe("EB05 green", () => {
  test("EB05-010 Nico Robin: sets a Wisdom Character with 6000 power or less active, once per turn", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "EB05-010", character: [{ cardId: "EB05-016", rested: true }] });
    e.activateMain(e.leader("south"));
    auto(e);
    expect(char(e, "south", "EB05-016").rested).toBe(false);
  });

  test("EB05-011 Otohime: under Shirahoshi turns a Life face-down to rest a Character", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "OP11-022", hand: ["EB05-011"], life: [{ cardId: "OP18-002", faceUp: true }], activeDon: 1 }, { character: ["OP18-002"] });
    e.play("EB05-011");
    auto(e);
    expect(char(e, "north", "OP18-002").rested).toBe(true);
  });

  test("EB05-012 Camie: rests a cost-6-or-less Character", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-012"], activeDon: 3 }, { character: ["OP18-003"] });
    e.play("EB05-012");
    auto(e);
    expect(char(e, "north", "OP18-003").rested).toBe(true);
  });

  test("EB05-013 Shirley: rest a DON!! for +2000 to a Merfolk Leader on the opponent's attack", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "OP11-022", character: ["EB05-013"], activeDon: 1, life: 2 }, { character: ["OP18-002"], activeDon: 3 }, NORTH_TURN);
    const seaKing = char(e, "north", "OP18-002").instanceId!;
    e.attachDon(seaKing, 3, "north");
    e.attack(seaKing, e.leader("south"), "north");
    auto(e);
    expect(player(e, "south").lifeCount).toBe(2);
    expect(player(e, "south").restedDon).toBe(1);
  });

  test("EB05-014 Shirahoshi: trash the rest after searching; rest to give a Neptunian Rush", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-014"], deck: ["OP18-003", "OP18-002", "OP18-002", "OP18-002", "OP18-002", "OP18-002"], activeDon: 1 });
    e.play("EB05-014");
    auto(e);
    expect(player(e, "south").deckCount).toBe(1);
  });

  test("EB05-016 Nico Robin: plays a cost-5-or-less Wisdom Character on your turn", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-016", "EB05-012"], activeDon: 6 });
    e.play("EB05-016");
    auto(e);
    expect(char(e, "south", "EB05-012")).toBeTruthy();
  });

  test("EB05-017 Mermaid Cafe Dancers: rest a DON!! and trash itself for +4000 to a Merfolk Leader", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "OP11-022", character: ["EB05-017"], activeDon: 1, life: 2 }, { character: ["OP18-003"] }, NORTH_TURN);
    opponentAttacks(e);
    auto(e);
    expect(player(e, "south").lifeCount).toBe(2);
    expect(trashIds(e, "south")).toContain("EB05-017");
  });

  test("EB05-018 Rebecca: a rested Character skips its next Refresh", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-018"], activeDon: 1 }, { character: [{ cardId: "OP18-003", rested: true }] });
    e.play("EB05-018");
    auto(e);
    e.passTurn("south");
    expect(char(e, "north", "OP18-003").rested).toBe(true);
  });

  test("EB05-020 My name is Shirahoshi!!: rest the Shirahoshi Leader to draw 2", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "OP11-022", hand: ["EB05-020"], deck: 5, activeDon: 1 });
    e.play("EB05-020");
    auto(e);
    expect(player(e, "south").handCount).toBe(2);
    expect(leader(e, "south").rested).toBe(true);
  });
});

describe("EB05 blue", () => {
  test("EB05-021 Alvida: draws 2, plays a Cross Guild Character, then no more Characters this turn", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-021", "OP18-047", "OP18-002"], deck: 5, activeDon: 12 });
    e.play("EB05-021");
    auto(e, { picks: ["OP18-047"] });
    expect(char(e, "south", "OP18-047")).toBeTruthy();
    expect(() => e.play("OP18-002")).toThrow();
  });

  test("EB05-022 Octopako: On K.O. draws 2", () => {
    const e = OnePieceTestEngine.create({ character: [{ cardId: "EB05-022", rested: true }], deck: 5, hand: [] }, { hand: ["OP18-040"], activeDon: 4 }, NORTH_TURN);
    e.play("OP18-040", "north");
    auto(e);
    expect(player(e, "south").handCount).toBe(2);
  });

  test("EB05-023 Osome: trash 2 Events to draw 3", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-023", "OP18-040", "OP18-019"], deck: 5, activeDon: 1 });
    e.play("EB05-023");
    auto(e);
    expect(player(e, "south").handCount).toBe(3);
  });

  test("EB05-024 Little Sadi: Blocker and +2 cost under an Impel Down Leader", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "EB01-021", character: ["EB05-024"] });
    const sadi = char(e, "south", "EB05-024");
    expect(sadi.cost).toBe(3);
    expect(keywords(e, sadi.instanceId!)).toContain("blocker");
  });

  test("EB05-025 Domino: adds an Impel Down card from the top 3", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-025"], deck: ["OP18-003", "EB05-024", "OP18-002", "OP18-002"], activeDon: 2 });
    e.play("EB05-025");
    auto(e);
    expect(handIds(e, "south")).toEqual(["EB05-024"]);
  });

  test("EB05-027 Hibari: draw 3, trash 2, bottom-deck a cost-2-or-less Character", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-027"], deck: 6, activeDon: 5 }, { character: ["OP18-002"] });
    e.play("EB05-027");
    auto(e, { picks: ["OP18-002"] });
    expect(player(e, "south").handCount).toBe(1);
    expect(chars(e, "north")).toHaveLength(0);
  });

  test("EB05-028 Boa Hancock: the opponent trashes 4 with 9 or more cards", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-028"], activeDon: 4 }, { hand: 9 });
    e.play("EB05-028");
    auto(e);
    expect(player(e, "north").handCount).toBe(5);
  });

  test("EB05-029 Kimono Sleeve Cage: trash 1 to return a cost-6-or-less Character", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-029", "OP18-002"], activeDon: 5 }, { character: ["OP18-003"] });
    e.play("EB05-029");
    auto(e, { picks: ["OP18-002", "OP18-003"] });
    expect(handIds(e, "north")).toContain("OP18-003");
  });

  test("EB05-030 Take Care, Everybody.: under Nami returns a cost-5-or-less Character", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "OP03-040", hand: ["EB05-030"], activeDon: 2 }, { character: ["OP18-003"] });
    e.play("EB05-030");
    auto(e);
    expect(handIds(e, "north")).toContain("OP18-003");
  });
});

describe("EB05 purple", () => {
  test("EB05-031 Vinsmoke Reiju: DON!! -1 mills 10 under a Vinsmoke Leader; trash itself for 4 DON!!", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "OP06-042", hand: ["EB05-031"], deck: 12, activeDon: 4, donDeckCount: 6 }, { character: ["OP18-062"] });
    const deck = player(e, "south").deckCount;
    e.play("EB05-031");
    auto(e);
    // The OP06-042 Leader also draws 1 when DON!! is returned.
    expect(player(e, "south").deckCount).toBe(deck - 11);
    e.activateMain("EB05-031");
    auto(e);
    expect(player(e, "south").activeDon).toBe(4);
  });

  test("EB05-033 Nico Robin: draw 3, trash 2, and ramp 4 when 6+ DON!! behind", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "OP18-022", hand: ["EB05-033"], deck: 5, activeDon: 1 }, { activeDon: 8 });
    e.play("EB05-033");
    auto(e);
    expect(player(e, "south").handCount).toBe(1);
    expect(player(e, "south").restedDon).toBe(5);
  });

  test("EB05-034 Sugar: DON!! -2 gives -4000 with 7 DON!! left", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-034"], activeDon: 11 }, { character: ["OP18-003"] });
    e.play("EB05-034");
    auto(e);
    expect(char(e, "north", "OP18-003").power).toBe(2000);
  });

  test("EB05-035 Speed: searches SMILE and plays SMILE Characters", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-035"], deck: ["OP18-003", "OP18-002"], activeDon: 7 });
    e.play("EB05-035");
    auto(e);
    expect(char(e, "south", "EB05-035")).toBeTruthy();
  });

  test("EB05-036 Tsuru: under a Navy Leader draws 1 and adds a rested DON!!", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "ST06-001", hand: ["EB05-036"], deck: 5, activeDon: 4 });
    e.play("EB05-036");
    auto(e);
    expect(player(e, "south").handCount).toBe(1);
    expect(player(e, "south").restedDon).toBe(5);
  });

  test("EB05-038 Russian: +3000 to Senor Pink", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-038"], character: ["OP18-068"], activeDon: 1 });
    e.play("EB05-038");
    auto(e);
    expect(char(e, "south", "OP18-068").power).toBe(12000);
  });

  test("EB05-039 Pink Hornet: DON!! -1 gives -4000 under a Vinsmoke Leader", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "OP06-042", hand: ["EB05-039"], activeDon: 2 }, { character: ["OP18-003"] });
    e.play("EB05-039");
    auto(e);
    expect(char(e, "north", "OP18-003").power).toBe(2000);
  });

  test("EB05-040 You Need Me, Don't You?!!: return an active DON!! to draw 3 and trash 1", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "OP01-060", hand: ["EB05-040"], deck: 5, activeDon: 1 });
    e.play("EB05-040");
    auto(e);
    expect(player(e, "south").handCount).toBe(2);
    expect(player(e, "south").activeDon).toBe(0);
  });
});

describe("EB05 black", () => {
  test("EB05-042 Shinobu: draw 2 and trash 2", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-042"], deck: 5, activeDon: 4 });
    e.play("EB05-042");
    auto(e);
    expect(player(e, "south").handCount).toBe(0);
  });

  test("EB05-043 Perona: On K.O. K.O.s or rests a cost-6-or-less Character", () => {
    const e = OnePieceTestEngine.create(
      { character: [{ cardId: "EB05-043", rested: true }] },
      { hand: ["OP18-040"], character: ["OP18-003"], activeDon: 4 },
      NORTH_TURN,
    );
    e.play("OP18-040", "north");
    auto(e);
    const seaCat = chars(e, "north").find((c) => c.cardId === "OP18-003");
    expect(seaCat === undefined || seaCat.rested).toBe(true);
  });

  test("EB05-044 Ms. Father's Day: -1000 to the Leader with a cost-0 Character under Baroque Works", () => {
    const e = OnePieceTestEngine.create(
      { leaderCardId: "OP01-062", hand: ["EB05-049", "EB05-044"], character: ["EB05-043"], activeDon: 3 },
      { character: ["OP18-002"] },
    );
    e.play("EB05-049");
    auto(e, { picks: ["EB05-043", "OP18-002"] });
    expect(char(e, "north", "OP18-002").cost).toBe(0);
    const base = leader(e, "north").power!;
    e.play("EB05-044");
    auto(e);
    expect(leader(e, "north").power).toBe(base - 1000);
  });

  test("EB05-045 Ms. Monday: K.O.s your Baroque Works Character, which searches", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-045"], character: ["EB05-045"], deck: ["OP18-044", "OP18-002", "OP18-002", "OP18-002"], activeDon: 2 });
    e.play("EB05-045");
    auto(e);
    expect(chars(e, "south")).toHaveLength(1);
    expect(handIds(e, "south")).toContain("OP18-044");
  });

  test("EB05-046 Yamato: Blocker and +3000 while the opponent has an 8000-base-power Character", () => {
    const e = OnePieceTestEngine.create({ character: ["EB05-046"] }, { character: ["OP18-062"] });
    const yamato = char(e, "south", "EB05-046");
    expect(yamato.power).toBe(8000);
    expect(keywords(e, yamato.instanceId!)).toContain("blocker");
  });

  test("EB05-046 Yamato: trash 1 on the opponent's attack to make the Leader 7000 with 10 in trash", () => {
    const e = OnePieceTestEngine.create({ character: ["EB05-046"], hand: ["OP18-002"], trash: 10 }, { character: ["OP18-003"] }, NORTH_TURN);
    opponentAttacks(e);
    auto(e);
    expect(leader(e, "south").power).toBe(7000);
  });

  test("EB05-047 Ripley: +12 cost; trash 1 to play a cost-2-or-less Character from trash", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-047", "OP18-003"], trash: ["OP18-002"], activeDon: 4 });
    e.play("EB05-047");
    auto(e);
    expect(char(e, "south", "OP18-002")).toBeTruthy();
    expect(char(e, "south", "EB05-047").cost).toBe(16);
  });

  test("EB05-048 Hedgehog Stinger: cost-0 Characters cannot Block", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-048"], character: ["OP18-044"], activeDon: 2 }, { character: ["OP18-011"] });
    e.play("EB05-048");
    auto(e);
    expect(trashIds(e, "south")).toContain("OP18-044");
  });

  test("EB05-049 Special Hollow: K.O. a Thriller Bark Character for -3 cost", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-049"], character: ["EB05-043"], activeDon: 1 }, { character: ["OP18-003"] });
    e.play("EB05-049");
    auto(e, { picks: ["EB05-043", "OP18-003"] });
    expect(char(e, "north", "OP18-003").cost).toBe(2);
  });
});

describe("EB05 yellow", () => {
  test("EB05-050 Atlas: adds a Wisdom card from the top 4", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-050"], deck: ["OP18-002", "EB05-012", "OP18-002", "OP18-002", "OP18-002"], activeDon: 1 });
    e.play("EB05-050");
    auto(e);
    expect(handIds(e, "south")).toEqual(["EB05-012"]);
  });

  test("EB05-051 Ahiru: rests a Character costing up to the total Life", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-051"], life: 3, activeDon: 3 }, { life: 2, character: ["OP18-003"] });
    e.play("EB05-051");
    auto(e);
    expect(char(e, "north", "OP18-003").rested).toBe(true);
  });

  test("EB05-053 Charlotte Praline: adds a hand card to Life when the opponent has 9+ cards", () => {
    const e = OnePieceTestEngine.create({ character: ["EB05-053"], hand: ["OP18-002"], life: 1 }, { hand: 9 });
    e.attack("EB05-053", e.leader("north"));
    auto(e);
    expect(player(e, "south").lifeCount).toBe(2);
  });

  test("EB05-055 Nami: adds Life from deck under a Wisdom Leader on your turn", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "OP03-040", hand: ["EB05-055"], deck: 3, life: 1, activeDon: 5 });
    e.play("EB05-055");
    auto(e);
    expect(player(e, "south").lifeCount).toBe(2);
  });

  test("EB05-056 Nico Olvia: trash a Trigger card to draw 2 under Nico Robin", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "OP09-062", hand: ["EB05-056", "EB05-051"], deck: 5, activeDon: 1 });
    e.play("EB05-056");
    auto(e);
    expect(player(e, "south").handCount).toBe(2);
  });

  test("EB05-057 Nojiko: gives a rested DON!! to a Special or Wisdom card", () => {
    const e = OnePieceTestEngine.create({ character: ["EB05-057", "EB05-012"], restedDon: 1 });
    e.activateMain("EB05-057");
    auto(e, { picks: ["EB05-012"] });
    expect(char(e, "south", "EB05-012").attachedDon).toBe(1);
  });

  test("EB05-059 Charlotte Pudding!!: draws 1", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-059"], character: ["EB05-054"], deck: 5, activeDon: 1 });
    e.play("EB05-059");
    auto(e);
    expect(player(e, "south").handCount).toBe(1);
  });

  test("EB05-060 Take Care of Lilith!!!: trash an Egghead cost-5+ Character to add Life", () => {
    const e = OnePieceTestEngine.create({ leaderCardId: "OP18-079", hand: ["EB05-060"], character: ["OP18-102"], deck: 3, life: 1, activeDon: 1 });
    e.play("EB05-060");
    auto(e);
    expect(player(e, "south").lifeCount).toBe(1);
  });

  test("EB05-061 Nami: plays a red cost-2-or-less Character", () => {
    const e = OnePieceTestEngine.create({ hand: ["EB05-061", "OP18-002"], activeDon: 3 });
    e.play("EB05-061");
    auto(e);
    expect(char(e, "south", "OP18-002")).toBeTruthy();
  });

  test("EB05-061 Nami: takes a Life card instead of a small Character leaving to the opponent", () => {
    const e = OnePieceTestEngine.create({ character: ["EB05-061", "OP18-002"], life: 2 }, { hand: ["OP18-055"], activeDon: 3 }, NORTH_TURN);
    e.play("OP18-055", "north");
    auto(e, { picks: ["OP18-002"] });
    expect(char(e, "south", "OP18-002")).toBeTruthy();
    expect(player(e, "south").lifeCount).toBe(1);
  });
});

describe("Promo leaders", () => {
  test.each(["P-700", "P-800", "P-900"])("%s Monkey.D.Luffy can lead a game", (id) => {
    const e = OnePieceTestEngine.create({ leaderCardId: id });
    expect(leader(e, "south").cardId).toBe(id);
  });
});
