# 부록 15. 던전 맵 데이터 규격과 샘플

> 관련 본문: 고정 맵, 노드 유형, 시작 위치, 보스·휴식·파밍 슬롯
> 스키마 버전: 1.0.0

이 문서는 던전 고정 맵의 canonical JSON 계약, 의미 검증 규칙, 하급 숲 샘플 맵을 정의합니다.

---
## 1. 던전 맵 JSON 정식 규격

### 1.1 저장 원칙

- `dungeon_maps.layout_json`에는 맵 메타데이터, 좌표계, 시작 후보, 전체 노드/edge 요약을 저장합니다.
- `dungeon_nodes.position_json`, `links_json`, `base_payload_json`에는 각 노드별 분해 데이터를 저장합니다.
- 서버는 배포 시 조립된 canonical JSON을 검증하고 DB 행으로 분해합니다.
- `schema_version`이 다르면 자동 마이그레이션 없이 로딩을 거부합니다.

### 1.2 JSON Schema Draft 2020-12

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "urn:dungeon-explorers:schema:dungeon-map:1.0.0",
  "title": "DungeonMap",
  "type": "object",
  "additionalProperties": false,
  "required": [
    "schema_version",
    "id",
    "dungeon_id",
    "name",
    "grade",
    "theme",
    "size",
    "timeout_turn",
    "rest_port_open_turn",
    "start_assignment",
    "nodes",
    "edges",
    "spawn_rules"
  ],
  "properties": {
    "schema_version": {
      "const": "1.0.0"
    },
    "id": {
      "type": "string",
      "pattern": "^map_[a-z0-9_]+$"
    },
    "dungeon_id": {
      "type": "string",
      "pattern": "^dungeon_[a-z0-9_]+$"
    },
    "name": {
      "type": "string",
      "minLength": 1
    },
    "grade": {
      "enum": [
        "low",
        "mid",
        "high",
        "top"
      ]
    },
    "theme": {
      "type": "string",
      "minLength": 1
    },
    "size": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "width",
        "height",
        "coordinate_system"
      ],
      "properties": {
        "width": {
          "type": "integer",
          "minimum": 1
        },
        "height": {
          "type": "integer",
          "minimum": 1
        },
        "coordinate_system": {
          "enum": [
            "top_left_pixels",
            "normalized_0_1"
          ]
        }
      }
    },
    "timeout_turn": {
      "type": "integer",
      "minimum": 20
    },
    "rest_port_open_turn": {
      "type": "integer",
      "minimum": 0
    },
    "start_assignment": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "party_count",
        "strategy",
        "candidate_node_ids"
      ],
      "properties": {
        "party_count": {
          "const": 8
        },
        "strategy": {
          "enum": [
            "seeded_shuffle"
          ]
        },
        "candidate_node_ids": {
          "type": "array",
          "minItems": 8,
          "maxItems": 8,
          "uniqueItems": true,
          "items": {
            "type": "string"
          }
        }
      }
    },
    "nodes": {
      "type": "array",
      "minItems": 1,
      "items": {
        "$ref": "#/$defs/node"
      }
    },
    "edges": {
      "type": "array",
      "items": {
        "$ref": "#/$defs/edge"
      }
    },
    "spawn_rules": {
      "type": "object",
      "additionalProperties": true
    }
  },
  "$defs": {
    "node": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "id",
        "type",
        "position",
        "zone",
        "terrain",
        "tags",
        "slots",
        "rest_port",
        "boss",
        "base_payload"
      ],
      "properties": {
        "id": {
          "type": "string",
          "pattern": "^N[0-9]{2}$"
        },
        "type": {
          "enum": [
            "start",
            "monster",
            "farming_trap",
            "rest",
            "event",
            "boss"
          ]
        },
        "position": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "x",
            "y"
          ],
          "properties": {
            "x": {
              "type": "number"
            },
            "y": {
              "type": "number"
            }
          }
        },
        "zone": {
          "enum": [
            "outer",
            "middle",
            "inner",
            "center"
          ]
        },
        "terrain": {
          "enum": [
            "safe",
            "normal",
            "rough",
            "forest",
            "swamp",
            "mountain",
            "underwater",
            "glacier",
            "desert"
          ]
        },
        "tags": {
          "type": "array",
          "uniqueItems": true,
          "items": {
            "type": "string"
          }
        },
        "slots": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "monster",
            "resource",
            "trap",
            "event"
          ],
          "properties": {
            "monster": {
              "type": "array",
              "items": {
                "$ref": "#/$defs/monsterSlot"
              }
            },
            "resource": {
              "type": "array",
              "items": {
                "$ref": "#/$defs/resourceSlot"
              }
            },
            "trap": {
              "type": "array",
              "items": {
                "$ref": "#/$defs/trapSlot"
              }
            },
            "event": {
              "type": "array",
              "items": {
                "$ref": "#/$defs/eventSlot"
              }
            }
          }
        },
        "rest_port": {
          "oneOf": [
            {
              "type": "null"
            },
            {
              "$ref": "#/$defs/restPort"
            }
          ]
        },
        "boss": {
          "oneOf": [
            {
              "type": "null"
            },
            {
              "$ref": "#/$defs/bossSlot"
            }
          ]
        },
        "base_payload": {
          "type": "object"
        }
      }
    },
    "edge": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "id",
        "from",
        "to",
        "bidirectional",
        "terrain",
        "supply_cost_override",
        "blocked_by_default",
        "tags"
      ],
      "properties": {
        "id": {
          "type": "string",
          "pattern": "^E[0-9]{2}$"
        },
        "from": {
          "type": "string"
        },
        "to": {
          "type": "string"
        },
        "bidirectional": {
          "type": "boolean"
        },
        "terrain": {
          "type": "string"
        },
        "supply_cost_override": {
          "type": [
            "integer",
            "null"
          ],
          "minimum": 1
        },
        "blocked_by_default": {
          "type": "boolean"
        },
        "tags": {
          "type": "array",
          "items": {
            "type": "string"
          }
        }
      }
    },
    "monsterSlot": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "slot_id",
        "pool_id",
        "spawn_chance",
        "respawn_turn"
      ],
      "properties": {
        "slot_id": {
          "type": "string"
        },
        "pool_id": {
          "type": "string"
        },
        "spawn_chance": {
          "type": "number",
          "minimum": 0,
          "maximum": 1
        },
        "respawn_turn": {
          "type": "integer",
          "minimum": 0
        }
      }
    },
    "resourceSlot": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "slot_id",
        "reward_profile_id",
        "depletion_multipliers"
      ],
      "properties": {
        "slot_id": {
          "type": "string"
        },
        "reward_profile_id": {
          "type": "string"
        },
        "depletion_multipliers": {
          "type": "array",
          "minItems": 3,
          "maxItems": 3,
          "items": {
            "type": "number",
            "minimum": 0,
            "maximum": 1
          }
        }
      }
    },
    "trapSlot": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "slot_id",
        "pool_id",
        "difficulty",
        "trigger_once_per_party"
      ],
      "properties": {
        "slot_id": {
          "type": "string"
        },
        "pool_id": {
          "type": "string"
        },
        "difficulty": {
          "enum": [
            "easy",
            "normal",
            "hard",
            "special"
          ]
        },
        "trigger_once_per_party": {
          "type": "boolean"
        }
      }
    },
    "eventSlot": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "slot_id",
        "event_pool_id",
        "consume_on_resolve"
      ],
      "properties": {
        "slot_id": {
          "type": "string"
        },
        "event_pool_id": {
          "type": "string"
        },
        "consume_on_resolve": {
          "type": "boolean"
        }
      }
    },
    "restPort": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "port_id",
        "open_turn",
        "uses",
        "hp_recovery_rate",
        "supply_gain"
      ],
      "properties": {
        "port_id": {
          "type": "string"
        },
        "open_turn": {
          "type": "integer",
          "minimum": 0
        },
        "uses": {
          "const": 1
        },
        "hp_recovery_rate": {
          "type": "number",
          "minimum": 0,
          "maximum": 1
        },
        "supply_gain": {
          "type": "integer",
          "minimum": 0
        }
      }
    },
    "bossSlot": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "boss_id",
        "max_parties",
        "combat_ticks",
        "gate_after_kill"
      ],
      "properties": {
        "boss_id": {
          "type": "string"
        },
        "max_parties": {
          "type": "integer",
          "minimum": 1
        },
        "combat_ticks": {
          "type": "integer",
          "minimum": 1
        },
        "gate_after_kill": {
          "type": "boolean"
        }
      }
    }
  }
}
```


### 1.3 추가 의미 검증 규칙

JSON Schema 외에 로더가 반드시 검사합니다.

1. 모든 node/edge/slot ID는 맵 안에서 유일해야 합니다.
2. 모든 edge의 `from`, `to`는 존재하는 node ID여야 합니다.
3. 시작 후보 8개는 모두 `type=start`, `zone=outer`여야 합니다.
4. 전체 그래프는 양방향 이동 기준으로 연결되어야 합니다.
5. `rest` 노드만 `rest_port`를 가질 수 있고, 모든 rest 노드는 포트를 가져야 합니다.
6. `boss` 노드만 `boss` 객체를 가질 수 있습니다.
7. `monster` 노드는 monster slot 1개 이상, `farming_trap`은 resource 1개 이상과 trap 1개 이상, `event`는 event 1개 이상을 가져야 합니다.
8. 보스까지 각 시작점의 최단 거리는 3~6 edge 범위여야 합니다.
9. 서로 다른 두 휴식 노드의 최단 거리는 4 edge 이상이어야 합니다.
10. 샘플 맵 기준 보스 이외 일반 노드에서 3팀 이상 동시 진입 가능성이 있어도 기존 혼잡 규칙으로 처리합니다.

### 1.4 하급 숲 던전 샘플 맵

```json
{
  "schema_version": "1.0.0",
  "id": "map_forest_low_01",
  "dungeon_id": "dungeon_forest_low_01",
  "name": "잿빛 숲 외곽",
  "grade": "low",
  "theme": "forest",
  "size": {
    "width": 1600,
    "height": 1000,
    "coordinate_system": "top_left_pixels"
  },
  "timeout_turn": 60,
  "rest_port_open_turn": 10,
  "start_assignment": {
    "party_count": 8,
    "strategy": "seeded_shuffle",
    "candidate_node_ids": [
      "N01",
      "N02",
      "N03",
      "N04",
      "N05",
      "N06",
      "N07",
      "N08"
    ]
  },
  "nodes": [
    {
      "id": "N01",
      "type": "start",
      "position": {
        "x": 800,
        "y": 70
      },
      "zone": "outer",
      "terrain": "safe",
      "tags": [
        "start_candidate"
      ],
      "slots": {
        "monster": [],
        "resource": [],
        "trap": [],
        "event": []
      },
      "rest_port": null,
      "boss": null,
      "base_payload": {
        "display_name": "외곽 진입로 1",
        "initially_visible": true
      }
    },
    {
      "id": "N02",
      "type": "start",
      "position": {
        "x": 1260,
        "y": 170
      },
      "zone": "outer",
      "terrain": "safe",
      "tags": [
        "start_candidate"
      ],
      "slots": {
        "monster": [],
        "resource": [],
        "trap": [],
        "event": []
      },
      "rest_port": null,
      "boss": null,
      "base_payload": {
        "display_name": "외곽 진입로 2",
        "initially_visible": true
      }
    },
    {
      "id": "N03",
      "type": "start",
      "position": {
        "x": 1510,
        "y": 500
      },
      "zone": "outer",
      "terrain": "safe",
      "tags": [
        "start_candidate"
      ],
      "slots": {
        "monster": [],
        "resource": [],
        "trap": [],
        "event": []
      },
      "rest_port": null,
      "boss": null,
      "base_payload": {
        "display_name": "외곽 진입로 3",
        "initially_visible": true
      }
    },
    {
      "id": "N04",
      "type": "start",
      "position": {
        "x": 1260,
        "y": 830
      },
      "zone": "outer",
      "terrain": "safe",
      "tags": [
        "start_candidate"
      ],
      "slots": {
        "monster": [],
        "resource": [],
        "trap": [],
        "event": []
      },
      "rest_port": null,
      "boss": null,
      "base_payload": {
        "display_name": "외곽 진입로 4",
        "initially_visible": true
      }
    },
    {
      "id": "N05",
      "type": "start",
      "position": {
        "x": 800,
        "y": 930
      },
      "zone": "outer",
      "terrain": "safe",
      "tags": [
        "start_candidate"
      ],
      "slots": {
        "monster": [],
        "resource": [],
        "trap": [],
        "event": []
      },
      "rest_port": null,
      "boss": null,
      "base_payload": {
        "display_name": "외곽 진입로 5",
        "initially_visible": true
      }
    },
    {
      "id": "N06",
      "type": "start",
      "position": {
        "x": 340,
        "y": 830
      },
      "zone": "outer",
      "terrain": "safe",
      "tags": [
        "start_candidate"
      ],
      "slots": {
        "monster": [],
        "resource": [],
        "trap": [],
        "event": []
      },
      "rest_port": null,
      "boss": null,
      "base_payload": {
        "display_name": "외곽 진입로 6",
        "initially_visible": true
      }
    },
    {
      "id": "N07",
      "type": "start",
      "position": {
        "x": 90,
        "y": 500
      },
      "zone": "outer",
      "terrain": "safe",
      "tags": [
        "start_candidate"
      ],
      "slots": {
        "monster": [],
        "resource": [],
        "trap": [],
        "event": []
      },
      "rest_port": null,
      "boss": null,
      "base_payload": {
        "display_name": "외곽 진입로 7",
        "initially_visible": true
      }
    },
    {
      "id": "N08",
      "type": "start",
      "position": {
        "x": 340,
        "y": 170
      },
      "zone": "outer",
      "terrain": "safe",
      "tags": [
        "start_candidate"
      ],
      "slots": {
        "monster": [],
        "resource": [],
        "trap": [],
        "event": []
      },
      "rest_port": null,
      "boss": null,
      "base_payload": {
        "display_name": "외곽 진입로 8",
        "initially_visible": true
      }
    },
    {
      "id": "N09",
      "type": "monster",
      "position": {
        "x": 800,
        "y": 210
      },
      "zone": "middle",
      "terrain": "forest",
      "tags": [
        "north_route"
      ],
      "slots": {
        "monster": [
          {
            "slot_id": "N09_M1",
            "pool_id": "pool_forest_low_normal_a",
            "spawn_chance": 1.0,
            "respawn_turn": 10
          }
        ],
        "resource": [],
        "trap": [],
        "event": []
      },
      "rest_port": null,
      "boss": null,
      "base_payload": {
        "display_name": "N09",
        "difficulty": "normal"
      }
    },
    {
      "id": "N10",
      "type": "farming_trap",
      "position": {
        "x": 1120,
        "y": 290
      },
      "zone": "middle",
      "terrain": "forest",
      "tags": [
        "resource"
      ],
      "slots": {
        "monster": [],
        "resource": [
          {
            "slot_id": "N10_R1",
            "reward_profile_id": "farm_low_forest",
            "depletion_multipliers": [
              1.0,
              0.4,
              0.15
            ]
          }
        ],
        "trap": [
          {
            "slot_id": "N10_T1",
            "pool_id": "trap_forest_low",
            "difficulty": "normal",
            "trigger_once_per_party": true
          }
        ],
        "event": []
      },
      "rest_port": null,
      "boss": null,
      "base_payload": {
        "display_name": "N10",
        "minigame": "mining",
        "manual_reward_multiplier_max": 1.25
      }
    },
    {
      "id": "N11",
      "type": "rest",
      "position": {
        "x": 1320,
        "y": 500
      },
      "zone": "middle",
      "terrain": "safe",
      "tags": [
        "rest_east"
      ],
      "slots": {
        "monster": [],
        "resource": [],
        "trap": [],
        "event": []
      },
      "rest_port": {
        "port_id": "PORT_N11",
        "open_turn": 10,
        "uses": 1,
        "hp_recovery_rate": 0.3,
        "supply_gain": 40
      },
      "boss": null,
      "base_payload": {
        "display_name": "N11",
        "supply_recovery_per_party_once": true
      }
    },
    {
      "id": "N12",
      "type": "monster",
      "position": {
        "x": 1120,
        "y": 710
      },
      "zone": "middle",
      "terrain": "forest",
      "tags": [
        "south_east_route"
      ],
      "slots": {
        "monster": [
          {
            "slot_id": "N12_M1",
            "pool_id": "pool_forest_low_normal_b",
            "spawn_chance": 1.0,
            "respawn_turn": 10
          }
        ],
        "resource": [],
        "trap": [],
        "event": []
      },
      "rest_port": null,
      "boss": null,
      "base_payload": {
        "display_name": "N12",
        "difficulty": "normal"
      }
    },
    {
      "id": "N13",
      "type": "event",
      "position": {
        "x": 800,
        "y": 790
      },
      "zone": "middle",
      "terrain": "forest",
      "tags": [
        "event_south"
      ],
      "slots": {
        "monster": [],
        "resource": [],
        "trap": [],
        "event": [
          {
            "slot_id": "N13_EV1",
            "event_pool_id": "event_pool_forest_low",
            "consume_on_resolve": true
          }
        ]
      },
      "rest_port": null,
      "boss": null,
      "base_payload": {
        "display_name": "N13"
      }
    },
    {
      "id": "N14",
      "type": "farming_trap",
      "position": {
        "x": 480,
        "y": 710
      },
      "zone": "middle",
      "terrain": "swamp",
      "tags": [
        "resource"
      ],
      "slots": {
        "monster": [],
        "resource": [
          {
            "slot_id": "N14_R1",
            "reward_profile_id": "farm_low_forest",
            "depletion_multipliers": [
              1.0,
              0.4,
              0.15
            ]
          }
        ],
        "trap": [
          {
            "slot_id": "N14_T1",
            "pool_id": "trap_forest_low",
            "difficulty": "normal",
            "trigger_once_per_party": true
          }
        ],
        "event": []
      },
      "rest_port": null,
      "boss": null,
      "base_payload": {
        "display_name": "N14",
        "minigame": "mining",
        "manual_reward_multiplier_max": 1.25
      }
    },
    {
      "id": "N15",
      "type": "rest",
      "position": {
        "x": 280,
        "y": 500
      },
      "zone": "middle",
      "terrain": "safe",
      "tags": [
        "rest_west"
      ],
      "slots": {
        "monster": [],
        "resource": [],
        "trap": [],
        "event": []
      },
      "rest_port": {
        "port_id": "PORT_N15",
        "open_turn": 10,
        "uses": 1,
        "hp_recovery_rate": 0.3,
        "supply_gain": 40
      },
      "boss": null,
      "base_payload": {
        "display_name": "N15",
        "supply_recovery_per_party_once": true
      }
    },
    {
      "id": "N16",
      "type": "monster",
      "position": {
        "x": 480,
        "y": 290
      },
      "zone": "middle",
      "terrain": "forest",
      "tags": [
        "north_west_route"
      ],
      "slots": {
        "monster": [
          {
            "slot_id": "N16_M1",
            "pool_id": "pool_forest_low_normal_a",
            "spawn_chance": 1.0,
            "respawn_turn": 10
          }
        ],
        "resource": [],
        "trap": [],
        "event": []
      },
      "rest_port": null,
      "boss": null,
      "base_payload": {
        "display_name": "N16",
        "difficulty": "normal"
      }
    },
    {
      "id": "N17",
      "type": "monster",
      "position": {
        "x": 800,
        "y": 350
      },
      "zone": "inner",
      "terrain": "rough",
      "tags": [
        "elite_possible"
      ],
      "slots": {
        "monster": [
          {
            "slot_id": "N17_M1",
            "pool_id": "pool_forest_low_inner",
            "spawn_chance": 1.0,
            "respawn_turn": 10
          }
        ],
        "resource": [],
        "trap": [],
        "event": []
      },
      "rest_port": null,
      "boss": null,
      "base_payload": {
        "display_name": "N17",
        "difficulty": "hard"
      }
    },
    {
      "id": "N18",
      "type": "farming_trap",
      "position": {
        "x": 980,
        "y": 500
      },
      "zone": "inner",
      "terrain": "forest",
      "tags": [
        "rich_resource"
      ],
      "slots": {
        "monster": [],
        "resource": [
          {
            "slot_id": "N18_R1",
            "reward_profile_id": "farm_low_forest_rich",
            "depletion_multipliers": [
              1.0,
              0.45,
              0.2
            ]
          }
        ],
        "trap": [
          {
            "slot_id": "N18_T1",
            "pool_id": "trap_forest_low",
            "difficulty": "hard",
            "trigger_once_per_party": true
          }
        ],
        "event": []
      },
      "rest_port": null,
      "boss": null,
      "base_payload": {
        "display_name": "N18",
        "minigame": "mining",
        "manual_reward_multiplier_max": 1.25
      }
    },
    {
      "id": "N19",
      "type": "monster",
      "position": {
        "x": 800,
        "y": 650
      },
      "zone": "inner",
      "terrain": "rough",
      "tags": [
        "hard_group"
      ],
      "slots": {
        "monster": [
          {
            "slot_id": "N19_M1",
            "pool_id": "pool_forest_low_normal_b",
            "spawn_chance": 1.0,
            "respawn_turn": 10
          }
        ],
        "resource": [],
        "trap": [],
        "event": []
      },
      "rest_port": null,
      "boss": null,
      "base_payload": {
        "display_name": "N19",
        "difficulty": "hard"
      }
    },
    {
      "id": "N20",
      "type": "event",
      "position": {
        "x": 620,
        "y": 500
      },
      "zone": "inner",
      "terrain": "forest",
      "tags": [
        "event_inner"
      ],
      "slots": {
        "monster": [],
        "resource": [],
        "trap": [],
        "event": [
          {
            "slot_id": "N20_EV1",
            "event_pool_id": "event_pool_forest_low",
            "consume_on_resolve": true
          }
        ]
      },
      "rest_port": null,
      "boss": null,
      "base_payload": {
        "display_name": "N20"
      }
    },
    {
      "id": "N21",
      "type": "boss",
      "position": {
        "x": 800,
        "y": 500
      },
      "zone": "center",
      "terrain": "forest",
      "tags": [
        "boss_center"
      ],
      "slots": {
        "monster": [],
        "resource": [],
        "trap": [],
        "event": []
      },
      "rest_port": null,
      "boss": {
        "boss_id": "boss_ancient_treant",
        "max_parties": 3,
        "combat_ticks": 10,
        "gate_after_kill": true
      },
      "base_payload": {
        "display_name": "N21",
        "recommended_combat_power": 2200
      }
    }
  ],
  "edges": [
    {
      "id": "E01",
      "from": "N01",
      "to": "N09",
      "bidirectional": true,
      "terrain": "safe",
      "supply_cost_override": 8,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E02",
      "from": "N01",
      "to": "N16",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E03",
      "from": "N02",
      "to": "N09",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E04",
      "from": "N02",
      "to": "N10",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E05",
      "from": "N03",
      "to": "N10",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E06",
      "from": "N03",
      "to": "N11",
      "bidirectional": true,
      "terrain": "safe",
      "supply_cost_override": 8,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E07",
      "from": "N04",
      "to": "N11",
      "bidirectional": true,
      "terrain": "safe",
      "supply_cost_override": 8,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E08",
      "from": "N04",
      "to": "N12",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E09",
      "from": "N05",
      "to": "N12",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E10",
      "from": "N05",
      "to": "N13",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E11",
      "from": "N06",
      "to": "N13",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E12",
      "from": "N06",
      "to": "N14",
      "bidirectional": true,
      "terrain": "rough",
      "supply_cost_override": 12,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E13",
      "from": "N07",
      "to": "N14",
      "bidirectional": true,
      "terrain": "rough",
      "supply_cost_override": 12,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E14",
      "from": "N07",
      "to": "N15",
      "bidirectional": true,
      "terrain": "safe",
      "supply_cost_override": 8,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E15",
      "from": "N08",
      "to": "N15",
      "bidirectional": true,
      "terrain": "safe",
      "supply_cost_override": 8,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E16",
      "from": "N08",
      "to": "N16",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E17",
      "from": "N09",
      "to": "N10",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E18",
      "from": "N10",
      "to": "N11",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E19",
      "from": "N11",
      "to": "N12",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E20",
      "from": "N12",
      "to": "N13",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E21",
      "from": "N13",
      "to": "N14",
      "bidirectional": true,
      "terrain": "rough",
      "supply_cost_override": 12,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E22",
      "from": "N14",
      "to": "N15",
      "bidirectional": true,
      "terrain": "rough",
      "supply_cost_override": 12,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E23",
      "from": "N15",
      "to": "N16",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E24",
      "from": "N16",
      "to": "N09",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E25",
      "from": "N09",
      "to": "N17",
      "bidirectional": true,
      "terrain": "rough",
      "supply_cost_override": 12,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E26",
      "from": "N10",
      "to": "N17",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E27",
      "from": "N10",
      "to": "N18",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E28",
      "from": "N11",
      "to": "N18",
      "bidirectional": true,
      "terrain": "safe",
      "supply_cost_override": 8,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E29",
      "from": "N12",
      "to": "N18",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E30",
      "from": "N12",
      "to": "N19",
      "bidirectional": true,
      "terrain": "rough",
      "supply_cost_override": 12,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E31",
      "from": "N13",
      "to": "N19",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E32",
      "from": "N14",
      "to": "N19",
      "bidirectional": true,
      "terrain": "rough",
      "supply_cost_override": 12,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E33",
      "from": "N14",
      "to": "N20",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E34",
      "from": "N15",
      "to": "N20",
      "bidirectional": true,
      "terrain": "safe",
      "supply_cost_override": 8,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E35",
      "from": "N16",
      "to": "N20",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E36",
      "from": "N16",
      "to": "N17",
      "bidirectional": true,
      "terrain": "rough",
      "supply_cost_override": 12,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E37",
      "from": "N17",
      "to": "N18",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E38",
      "from": "N18",
      "to": "N19",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E39",
      "from": "N19",
      "to": "N20",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E40",
      "from": "N20",
      "to": "N17",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E41",
      "from": "N17",
      "to": "N21",
      "bidirectional": true,
      "terrain": "rough",
      "supply_cost_override": 12,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E42",
      "from": "N18",
      "to": "N21",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E43",
      "from": "N19",
      "to": "N21",
      "bidirectional": true,
      "terrain": "rough",
      "supply_cost_override": 12,
      "blocked_by_default": false,
      "tags": []
    },
    {
      "id": "E44",
      "from": "N20",
      "to": "N21",
      "bidirectional": true,
      "terrain": "normal",
      "supply_cost_override": null,
      "blocked_by_default": false,
      "tags": []
    }
  ],
  "spawn_rules": {
    "monster_pools": {
      "pool_forest_low_normal_a": [
        {
          "encounter_id": "enc_root_swarm",
          "weight": 40,
          "members": [
            {
              "monster_id": "mon_root_mite",
              "count_min": 3,
              "count_max": 4
            }
          ]
        },
        {
          "encounter_id": "enc_moss_pack",
          "weight": 35,
          "members": [
            {
              "monster_id": "mon_moss_wolf",
              "count_min": 2,
              "count_max": 3
            }
          ]
        },
        {
          "encounter_id": "enc_thorn_patrol",
          "weight": 25,
          "members": [
            {
              "monster_id": "mon_thorn_archer",
              "count_min": 1,
              "count_max": 2
            },
            {
              "monster_id": "mon_root_mite",
              "count_min": 1,
              "count_max": 2
            }
          ]
        }
      ],
      "pool_forest_low_normal_b": [
        {
          "encounter_id": "enc_spore_pack",
          "weight": 35,
          "members": [
            {
              "monster_id": "mon_spore_shaman",
              "count_min": 1,
              "count_max": 1
            },
            {
              "monster_id": "mon_root_mite",
              "count_min": 2,
              "count_max": 3
            }
          ]
        },
        {
          "encounter_id": "enc_wolf_archer",
          "weight": 35,
          "members": [
            {
              "monster_id": "mon_moss_wolf",
              "count_min": 1,
              "count_max": 2
            },
            {
              "monster_id": "mon_thorn_archer",
              "count_min": 1,
              "count_max": 1
            }
          ]
        },
        {
          "encounter_id": "enc_dense_swarm",
          "weight": 30,
          "members": [
            {
              "monster_id": "mon_root_mite",
              "count_min": 4,
              "count_max": 4
            }
          ]
        }
      ],
      "pool_forest_low_inner": [
        {
          "encounter_id": "enc_briar_elite",
          "weight": 25,
          "members": [
            {
              "monster_id": "mon_briar_stalker",
              "count_min": 1,
              "count_max": 1
            }
          ]
        },
        {
          "encounter_id": "enc_alpha_pack",
          "weight": 40,
          "members": [
            {
              "monster_id": "mon_moss_wolf",
              "count_min": 3,
              "count_max": 3
            },
            {
              "monster_id": "mon_thorn_archer",
              "count_min": 1,
              "count_max": 1
            }
          ]
        },
        {
          "encounter_id": "enc_spore_coven",
          "weight": 35,
          "members": [
            {
              "monster_id": "mon_spore_shaman",
              "count_min": 2,
              "count_max": 2
            },
            {
              "monster_id": "mon_root_mite",
              "count_min": 1,
              "count_max": 2
            }
          ]
        }
      ]
    },
    "resource_profiles": {
      "farm_low_forest": {
        "grade": "low",
        "stage1": {
          "low_ore": [
            8,
            12
          ],
          "high_ore": [
            0,
            2
          ],
          "rare_resource_chance": 0.05
        }
      },
      "farm_low_forest_rich": {
        "grade": "low",
        "stage1": {
          "low_ore": [
            10,
            14
          ],
          "high_ore": [
            1,
            3
          ],
          "rare_resource_chance": 0.08
        }
      }
    },
    "trap_pool": "trap_forest_low",
    "event_pool": "event_pool_forest_low"
  }
}
```


### 1.5 DB 분해 예시

- `dungeon_maps.layout_json`: `size`, `timeout_turn`, `rest_port_open_turn`, `start_assignment`, 노드 ID/타입/좌표/zone/terrain, edge 전체
- `dungeon_nodes.position_json`: `{"x": 800, "y": 210}`
- `dungeon_nodes.links_json`: 해당 노드가 포함된 edge 목록의 `to`, `terrain`, `supply_cost_override`
- `dungeon_nodes.base_payload_json`: `slots`, `rest_port`, `boss`, `base_payload`
- 맵 로딩 시 DB 행을 다시 조립한 결과가 canonical JSON과 동일한지 해시를 비교합니다.

---
