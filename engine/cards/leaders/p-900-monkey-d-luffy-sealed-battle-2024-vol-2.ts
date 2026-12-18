import type { LeaderCard } from "@tcg/op-types";
import { pMonkeyDLuffySealedBattle2024Vol2900I18n } from "./p-900-monkey-d-luffy-sealed-battle-2024-vol-2.i18n.ts";

export const pMonkeyDLuffySealedBattle2024Vol2900: LeaderCard = {
  id: "P-900",
  canonicalId: "P-900",
  slug: "monkey-d-luffy-sealed-battle-2024-vol-2/p-900",
  name: "Monkey.D.Luffy",
  printings: [
    {
      id: "P-900",
      artId: "P-900",
      setCode: "P",
      collectorNumber: "900",
      rarity: "L",
      imageUrl: "https://optcgapi.com/media/static/Card_Images/Monkey.D.Luffy_Sealed_Battle_2024_Vol._2_img.jpg",
    },
  ],
  cardType: "leader",
  color: ["blue","green","purple","red","black","yellow"],
  rarity: "L",
  setId: "P",
  power: 5000,
  life: 5,
  traits: ["Straw Hat Crew"],
  attribute: "strike",
  effect:
    "This Leader can only be used in designated events according to the rules.This Leader is treated as a card with all card names, types, and attributes according to the rules.",
  designatedEventsOnly: true,
  rulesIdentity: {"allNames": true, "allTraits": true, "allAttributes": true},
  i18n: pMonkeyDLuffySealedBattle2024Vol2900I18n,
};
