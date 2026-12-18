import type { CharacterCard } from "@tcg/op-types";
import { op18Franky034I18n } from "./op18-034-franky.i18n.ts";

export const op18Franky034: CharacterCard = {
  id: "OP18-034",
  canonicalId: "OP18-034",
  slug: "franky/op18-034",
  name: "Franky",
  printings: [
    {
      id: "OP18-034",
      artId: "OP18-034",
      setCode: "OP18",
      collectorNumber: "034",
      rarity: "SR",
      imageUrl: "https://optcgapi.com/media/static/Card_Images/OP18-034_7BWXf4N.jpg",
      label: "Franky (034)",
    },
    {
      id: "OP18-034_p1",
      artId: "OP18-034_p1",
      setCode: "OP18",
      collectorNumber: "034",
      rarity: "SR",
      imageUrl: "https://optcgapi.com/media/static/Card_Images/OP18-034_p1_D3WNGdu.jpg",
      label: "Franky (034) (Alternate Art)",
    },
  ],
  cardType: "character",
  color: ["green"],
  rarity: "SR",
  setId: "OP18",
  cost: 6,
  power: 7000,
  traits: ["Water Seven", "The Franky Family", "Straw Hat Crew"],
  attribute: "strike",
  effect:
    "[On Play] Play up to 1 {The Franky Family} or {Straw Hat Crew} type card with a cost of 5 or less from your hand. Then, if you have a Stage with a cost of 5 or more, rest up to 1 of your opponent's Characters with a cost of 6 or less.",
  effects: {
    "effects": [
      {
        "trigger": "onPlay",
        "actions": [
          {
            "action": "play",
            "source": {
              "player": "self",
              "zone": "hand"
            },
            "count": {
              "amount": 1,
              "upTo": true
            },
            "filters": [
              {
                "filter": "anyOf",
                "filters": [
                  {
                    "filter": "trait",
                    "value": "The Franky Family",
                    "match": "exact"
                  },
                  {
                    "filter": "trait",
                    "value": "Straw Hat Crew",
                    "match": "exact"
                  }
                ]
              },
              {
                "filter": "anyOf",
                "filters": [
                  {
                    "filter": "cardCategory",
                    "value": "character"
                  },
                  {
                    "filter": "cardCategory",
                    "value": "stage"
                  }
                ]
              },
              {
                "filter": "cost",
                "comparison": "lte",
                "value": 5
              }
            ]
          },
          {
            "action": "rest",
            "target": {
              "player": "opponent",
              "zones": [
                "character"
              ],
              "count": {
                "amount": 1,
                "upTo": true
              },
              "filters": [
                {
                  "filter": "cost",
                  "comparison": "lte",
                  "value": 6
                }
              ]
            },
            "condition": {
              "condition": "hasCard",
              "player": "self",
              "zone": "stage",
              "filters": [
                {
                  "filter": "cost",
                  "comparison": "gte",
                  "value": 5
                }
              ]
            }
          }
        ]
      }
    ]
  },
  i18n: op18Franky034I18n,
};
