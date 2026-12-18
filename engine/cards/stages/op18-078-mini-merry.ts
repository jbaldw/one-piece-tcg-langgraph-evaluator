import type { StageCard } from "@tcg/op-types";
import { op18MiniMerry078I18n } from "./op18-078-mini-merry.i18n.ts";

export const op18MiniMerry078: StageCard = {
  id: "OP18-078",
  canonicalId: "OP18-078",
  slug: "mini-merry/op18-078",
  name: "Mini-Merry",
  printings: [
    {
      id: "OP18-078",
      artId: "OP18-078",
      setCode: "OP18",
      collectorNumber: "078",
      rarity: "UC",
      imageUrl: "https://optcgapi.com/media/static/Card_Images/OP18-078_XnsWySm.jpg",
    },
  ],
  cardType: "stage",
  color: ["purple"],
  rarity: "UC",
  setId: "OP18",
  cost: 5,
  traits: ["Straw Hat Crew"],
  effect:
    "[On Play] Draw 1 card, then add up to 1 DON!! card as rested from your DON!! deck.\n[Activate: Main] You may rest this Stage: Give up to a total of 4 of your Leader or Characters 1 rested DON!! Card each.",
  effects: {
    "effects": [
      {
        "trigger": "onPlay",
        "actions": [
          {
            "action": "draw",
            "player": "self",
            "amount": 1
          },
          {
            "action": "addDon",
            "count": {
              "amount": 1,
              "upTo": true
            },
            "state": "rested"
          }
        ]
      },
      {
        "trigger": "activateMain",
        "costs": [
          {
            "cost": "restThisCard"
          }
        ],
        "actions": [
          {
            "action": "giveDon",
            "target": {
              "player": "self",
              "zones": [
                "leader",
                "character"
              ],
              "count": {
                "amount": 4,
                "upTo": true
              }
            },
            "count": {
              "amount": 1,
              "upTo": true
            },
            "donState": "rested",
            "distribution": "each"
          }
        ],
        "optional": true
      }
    ]
  },
  i18n: op18MiniMerry078I18n,
};
