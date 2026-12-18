import type { LeaderCard } from "@tcg/op-types";
import { pMonkeyDLuffyReleaseEventLeader700I18n } from "./p-700-monkey-d-luffy-release-event-leader.i18n.ts";

export const pMonkeyDLuffyReleaseEventLeader700: LeaderCard = {
  id: "P-700",
  canonicalId: "P-700",
  slug: "monkey-d-luffy-release-event-leader/p-700",
  name: "Monkey.D.Luffy",
  printings: [
    {
      id: "P-700",
      artId: "P-700",
      setCode: "P",
      collectorNumber: "700",
      rarity: "P",
      imageUrl: "",
    },
  ],
  cardType: "leader",
  color: ["blue","green","purple","red","black","yellow"],
  rarity: "P",
  setId: "P",
  power: 5000,
  life: 5,
  traits: ["Straw Hat Crew"],
  attribute: "strike",
  effect:
    "This Leader can only be used in designated events according to the rules.This Leader is treated as a card with all card names, types, and attributes according to the rules.",
  designatedEventsOnly: true,
  rulesIdentity: {"allNames": true, "allTraits": true, "allAttributes": true},
  i18n: pMonkeyDLuffyReleaseEventLeader700I18n,
};
