import type { CharacterCard } from "@tcg/op-types";
import { eb05Domino025I18n } from "./eb05-025-domino.i18n.ts";

export const eb05Domino025: CharacterCard = {
  id: "EB05-025",
  canonicalId: "EB05-025",
  slug: "domino/eb05-025",
  name: "Domino",
  printings: [
    {
      id: "EB05-025",
      artId: "EB05-025",
      setCode: "EB05",
      collectorNumber: "025",
      rarity: "C",
      imageUrl: "https://optcgapi.com/media/static/Card_Images/EB05-025_JK6zJcF.jpg",
    },
  ],
  cardType: "character",
  color: ["blue"],
  rarity: "C",
  setId: "EB05",
  cost: 2,
  power: 3000,
  counter: 1000,
  traits: ["Impel Down"],
  attribute: "wisdom",
  effect:
    "[On Play] Look at 3 cards from the top of your deck; reveal up to 1 {Impel Down} type card and add it to your hand. Then, place the rest at the bottom of your deck in any order.",
  trigger: "Activate this card's [On Play] effect.",
  effects: {
    "effects": [
      {
        "trigger": "onPlay",
        "actions": [
          {
            "action": "search",
            "lookCount": 3,
            "source": {
              "player": "self",
              "zone": "deck"
            },
            "revealCount": {
              "amount": 1,
              "upTo": true
            },
            "revealDestination": "hand",
            "remainderPosition": "bottom",
            "revealFilters": [
              {
                "filter": "trait",
                "value": "Impel Down",
                "match": "exact"
              }
            ]
          }
        ]
      },
      {
        "trigger": "trigger",
        "actions": [
          {
            "action": "activateEffect",
            "effectTrigger": "onPlay"
          }
        ]
      }
    ]
  },
  i18n: eb05Domino025I18n,
};
