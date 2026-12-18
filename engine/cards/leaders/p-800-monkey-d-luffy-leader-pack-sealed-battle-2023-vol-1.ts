import type { LeaderCard } from "@tcg/op-types";
import { pMonkeyDLuffyLeaderPackSealedBattle2023Vol1800I18n } from "./p-800-monkey-d-luffy-leader-pack-sealed-battle-2023-vol-1.i18n.ts";

export const pMonkeyDLuffyLeaderPackSealedBattle2023Vol1800: LeaderCard = {
  id: "P-800",
  canonicalId: "P-800",
  slug: "monkey-d-luffy-leader-pack-sealed-battle-2023-vol-1/p-800",
  name: "Monkey.D.Luffy",
  printings: [
    {
      id: "P-800",
      artId: "P-800",
      setCode: "P",
      collectorNumber: "800",
      rarity: "L",
      imageUrl: "https://optcgapi.com/media/static/Card_Images/Monkey.D.Luffy_Leader_Pack_Sealed_Battle_2023_Vol._1_img.jpg",
    },
    {
      id: "P-800_p1",
      artId: "P-800_pr1",
      setCode: "P",
      collectorNumber: "800",
      rarity: "L",
      imageUrl: "https://optcgapi.com/media/static/Card_Images/Monkey.D.Luffy_Leader_Pack_-_Live_Action_Sealed_Battle_2023_Vol._1_img.jpg",
      label: "Monkey.D.Luffy (Leader Pack - Live Action) (Sealed Battle 2023 Vol. 1)",
    },
  ],
  cardType: "leader",
  color: ["blue","green","purple","red","black","yellow"],
  rarity: "L",
  setId: "P",
  power: 5000,
  life: 4,
  traits: ["Straw Hat Crew"],
  attribute: "strike",
  effect:
    "This Leader can only be used in designated events according to the rules.This Leader is treated as a card with all card names, types, and attributes according to the rules.",
  designatedEventsOnly: true,
  rulesIdentity: {"allNames": true, "allTraits": true, "allAttributes": true},
  i18n: pMonkeyDLuffyLeaderPackSealedBattle2023Vol1800I18n,
};
