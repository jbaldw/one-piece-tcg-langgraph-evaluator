import type { CharacterCard } from "@tcg/op-types";
import { op18Iceburg061I18n } from "./op18-061-iceburg.i18n.ts";

export const op18Iceburg061: CharacterCard = {
  id: "OP18-061",
  canonicalId: "OP18-061",
  slug: "iceburg/op18-061",
  name: "Iceburg",
  printings: [
    {
      id: "OP18-061",
      artId: "OP18-061",
      setCode: "OP18",
      collectorNumber: "061",
      rarity: "SR",
      imageUrl: "https://optcgapi.com/media/static/Card_Images/OP18-061_pjcKTl9.jpg",
    },
    {
      id: "OP18-061_p1",
      artId: "OP18-061_p1",
      setCode: "OP18",
      collectorNumber: "061",
      rarity: "SR",
      imageUrl: "https://optcgapi.com/media/static/Card_Images/OP18-061_p1_Lox2rJd.jpg",
      label: "Iceburg (Alternate Art)",
    },
  ],
  cardType: "character",
  color: ["purple"],
  rarity: "SR",
  setId: "OP18",
  counter: 1000,
  power: 0,
  cost: 2,
  traits: ["Water Seven", "Galley-La Company"],
  attribute: "wisdom",
  effect:
    "[On Play] Look at 5 cards from the top of your deck; reveal up to a total of 2 Stage cards or {Water Seven} type cards and add them to your hand. Then, place the rest at the bottom of your deck in any order.",
  effects: {
    "effects": [
      {
        "trigger": "onPlay",
        "actions": [
          {
            "action": "search",
            "lookCount": 5,
            "source": {
              "player": "self",
              "zone": "deck"
            },
            "revealCount": {
              "amount": 2,
              "upTo": true
            },
            "revealDestination": "hand",
            "remainderPosition": "bottom",
            "revealFilters": [
              {
                "filter": "anyOf",
                "filters": [
                  {
                    "filter": "cardCategory",
                    "value": "stage"
                  },
                  {
                    "filter": "trait",
                    "value": "Water Seven",
                    "match": "exact"
                  }
                ]
              }
            ]
          }
        ]
      }
    ]
  },
  i18n: op18Iceburg061I18n,
};
