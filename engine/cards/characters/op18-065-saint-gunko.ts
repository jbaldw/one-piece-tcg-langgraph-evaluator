import type { CharacterCard } from "@tcg/op-types";
import { op18SaintGunko065I18n } from "./op18-065-saint-gunko.i18n.ts";

export const op18SaintGunko065: CharacterCard = {
  id: "OP18-065",
  canonicalId: "OP18-065",
  slug: "saint-gunko/op18-065",
  name: "Saint Gunko",
  printings: [
    {
      id: "OP18-065",
      artId: "OP18-065",
      setCode: "OP18",
      collectorNumber: "065",
      rarity: "SR",
      imageUrl: "https://optcgapi.com/media/static/Card_Images/OP18-065_Eg6rMPl.jpg",
      label: "Saint Gunko (065)",
    },
    {
      id: "OP18-065_p1",
      artId: "OP18-065",
      setCode: "OP18",
      collectorNumber: "065",
      rarity: "SR",
      imageUrl: "https://optcgapi.com/media/static/Card_Images/OP18-065_RdaA7Mq.jpg",
      label: "Saint Gunko (065) (Holy Knights of God Super-Alt Art)",
    },
    {
      id: "OP18-065_p2",
      artId: "OP18-065_p1",
      setCode: "OP18",
      collectorNumber: "065",
      rarity: "SR",
      imageUrl: "https://optcgapi.com/media/static/Card_Images/OP18-065_p1_j45CKXw.jpg",
      label: "Saint Gunko (065) (Alternate Art)",
    },
  ],
  cardType: "character",
  color: ["purple"],
  rarity: "SR",
  setId: "OP18",
  attribute: "?",
  cost: 10,
  power: 11000,
  traits: ["Celestial Dragons", "Holy Knights of God"],
  effect:
    "[Blocker]\n[On Play] DON!! −1: Play up to 1 {Celestial Dragons} type Character card with 6000 power or less from your trash.",
  effects: {
    "keywords": [
      "blocker"
    ],
    "effects": [
      {
        "trigger": "onPlay",
        "costs": [
          {
            "cost": "returnDon",
            "amount": 1
          }
        ],
        "actions": [
          {
            "action": "play",
            "source": {
              "player": "self",
              "zone": "trash"
            },
            "count": {
              "amount": 1,
              "upTo": true
            },
            "filters": [
              {
                "filter": "cardCategory",
                "value": "character"
              },
              {
                "filter": "trait",
                "value": "Celestial Dragons",
                "match": "exact"
              },
              {
                "filter": "power",
                "comparison": "lte",
                "value": 6000
              }
            ]
          }
        ],
        "optional": true
      }
    ]
  },
  i18n: op18SaintGunko065I18n,
};
