import type { EventCard } from "@tcg/op-types";
import { op18BusterCall117I18n } from "./op18-117-buster-call.i18n.ts";

export const op18BusterCall117: EventCard = {
  id: "OP18-117",
  canonicalId: "OP18-117",
  slug: "buster-call/op18-117",
  name: "Buster Call",
  printings: [
    {
      id: "OP18-117",
      artId: "OP18-117",
      setCode: "OP18",
      collectorNumber: "117",
      rarity: "R",
      imageUrl: "https://optcgapi.com/media/static/Card_Images/OP18-117_6TdLSgx.jpg",
    },
  ],
  cardType: "event",
  color: ["yellow"],
  rarity: "R",
  setId: "OP18",
  cost: 10,
  traits: ["Navy", "CP9"],
  effect:
    "[Main] You may trash all of your Life cards: If your Leader is [Spandam], trash all Characters and play up to a total of 5 {Vice Admiral} type Character cards with different card names from your deck or trash. Then, shuffle your deck.",
  effects: {
    "effects": [
      {
        "trigger": "main",
        "actions": [
          {
            "action": "optional",
            "actions": [
              {
                "action": "removeFromLife",
                "player": "self",
                "count": {
                  "amount": "all"
                },
                "destination": "trash"
              },
              {
                "action": "sequence",
                "condition": {
                  "condition": "leaderName",
                  "name": "Spandam"
                },
                "actions": [
                  {
                    "action": "trashFromField",
                    "target": {
                      "player": "both",
                      "zones": [
                        "character"
                      ],
                      "count": {
                        "amount": "all"
                      }
                    }
                  },
                  {
                    "action": "play",
                    "source": {
                      "player": "self",
                      "zone": [
                        "deck",
                        "trash"
                      ]
                    },
                    "count": {
                      "amount": 5,
                      "upTo": true
                    },
                    "filters": [
                      {
                        "filter": "cardCategory",
                        "value": "character"
                      },
                      {
                        "filter": "trait",
                        "value": "Vice Admiral",
                        "match": "exact"
                      }
                    ],
                    "differentNames": true
                  },
                  {
                    "action": "shuffleDeck",
                    "player": "self"
                  }
                ]
              }
            ]
          }
        ]
      }
    ]
  },
  i18n: op18BusterCall117I18n,
};
