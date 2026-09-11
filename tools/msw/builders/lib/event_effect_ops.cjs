"use strict";

// Canonical event/trap effect operation schema.
// Source of truth mirrored from:
//   RootDesk/MyDesk/Exploration/Catalog/DungeonContentRepositoryParseLogic.mlua (ValidateCanonicalOperations)
//   RootDesk/MyDesk/Exploration/Domain/DungeonEventLogic.mlua (SupportApplyCanonical*Op)
// Keep this table and those two files in sync; audit_canonical_dungeon_content.cjs enforces the op names.

// Column-backed scalar parameters usable from EventEffectData.csv.
// Any op parameter not listed here must be authored via extraJson.
const PARAM_COLUMNS = ["resourceId", "value", "valueMax", "rate", "count", "grade", "status", "theme", "nodeType", "poolId", "cause"];

const OPS = {
  MOBILITY_FLAT: { params: { value: "integer", count: "integer" }, required: ["value", "count"], note: "Add mobility; count positive = dungeon ticks, zero = current run" },
  SUPPLY_FLAT: { params: { value: "number" }, required: ["value"], note: "보급품 증감(음수 허용). maxSupply로 상한 클램프" },
  RESOURCE_FLAT: { params: { resourceId: "string", value: "number" }, required: ["resourceId", "value"], note: "자원 정액 지급(음수=회수)" },
  RESOURCE_RANGE: { params: { resourceId: "string", value: "number", valueMax: "number" }, required: ["resourceId", "value", "valueMax"], note: "value~valueMax 범위 난수 지급. JSON에서는 value:[min,max]" },
  RESOURCE_FLAT_CHANCE: { params: { resourceId: "string", value: "number", rate: "rate" }, required: ["resourceId", "value", "rate"], note: "rate 확률로 정액 지급" },
  RESOURCE_RATE_LOSS: { params: { resourceId: "string", rate: "rate", value: "number", valueMax: "number" }, required: ["resourceId", "rate"], note: "보유량의 rate 비율 손실. value=min, valueMax=max 클램프" },
  PARTY_HEAL_MAX_HP_RATE: { params: { value: "rate" }, required: ["value"], note: "최대 HP 대비 비율 회복" },
  PARTY_MAX_HP_DAMAGE_RATE: { params: { value: "rate" }, required: ["value"], note: "최대 HP 대비 비율 피해(탐험대 전체)" },
  TARGET_MAX_HP_DAMAGE_RATE: { params: { value: "rate" }, required: ["value"], note: "PARTY_MAX_HP_DAMAGE_RATE와 동일 처리" },
  DROP_SKILL_STONE: { params: { grade: "string", rate: "rate" }, required: ["grade", "rate"], note: "스킬석 보류 보상 +1. grade=COMMON|RARE|EPIC|LEGENDARY|ULTIMATE" },
  ROLL_EQUIPMENT_DROP: { params: { count: "integer" }, required: ["count"], note: "장비 굴림 횟수 추가(최소 1)" },
  ROLL_EQUIPMENT_DROP_KEEP_HIGHEST: { params: { count: "integer" }, required: ["count"], note: "count회 굴려 최상위 1개 유지. JSON 키는 rolls" },
  ROLL_INJURY: { params: { cause: "string" }, required: ["cause"], note: "부상 판정 예약. 최초 원인만 기록" },
  CONSUME_ACTION: { params: { value: "integer" }, required: ["value"], note: "행동 게이지 소모(단위=MANUAL_EVENT_ACTION_GAUGE_UNIT)" },
  RUN_MODIFIER: { params: { value: "rate" }, required: ["value"], note: "탐험 피해·회복 증가율. JSON은 damage_done_rate/healing_done_rate 중 최대값 사용" },
  NEXT_COMBAT_START_STATUS: { params: { status: "string" }, required: ["status"], note: "다음 전투 시작 상태. MANA_SEAL|WEAKEN은 전용 플래그" },
  NEXT_ELITE_DROP_RATE: { params: { value: "rate" }, required: ["value"], note: "다음 정예 드롭률 가산" },
  REVEAL_NODES: { params: { count: "integer" }, required: ["count"], note: "주변 노드 공개. count=radius" },
  REVEAL_MAP_FIELDS: { params: {}, required: [], note: "맵 전체 및 간선 공개" },
  REVEAL_NEXT_NODE_TYPE: { params: { nodeType: "string" }, required: ["nodeType"], note: "노드 타입 공개. 현재 ELITE만 반응" },
  REMOVE_ALL_TRACES: { params: {}, required: [], note: "해당 소대의 모든 흔적 제거" },
  START_MONSTER_ENCOUNTER: { params: { poolId: "string" }, required: ["poolId"], note: "일반 전투 발생. poolId는 MonsterEncounterPoolData FK" },
  START_ELITE_ENCOUNTER: { params: {}, required: [], note: "정예 전투 발생" },
  ENVIRONMENT_DAMAGE_IMMUNITY: { params: { theme: "string", count: "integer" }, required: ["theme", "count"], note: "환경 피해 면역. count=action_count" },
  IGNORE_THEME_MOBILITY_PENALTY: { params: { theme: "string", count: "integer" }, required: ["theme", "count"], note: "이동 패널티 무시. count=move_count" },
  MOVE_ALONG_SELECTED_PATH: { params: { count: "integer" }, required: ["count"], note: "무료 이동 크레딧. count=edge_count" },
  IGNORE_POST_COMBAT_SUPPLY_COST: { params: { theme: "string", count: "integer" }, required: ["theme", "count"], note: "전투 후 보급 소모 면제 횟수" },
  GRANT_FARM_PROFILE_RATE: { params: { value: "number" }, required: ["value"], note: "파밍 배율(배수). JSON은 stage와 value" },
  TRIGGER_EARTHQUAKE: { params: {}, required: [], note: "던전 지진 발생" },
  GRANT_TREASURE_KEY: { params: {}, required: [], note: "보물상자 열쇠 1개 지급. 런 1회용이며 상자 개방 시 소모" },
  EMPOWER_BOSS: { params: { resourceId: "string", value: "number" }, required: ["resourceId", "value"], note: "일반 보스를 강화 보스로 전환하고 지정 재료 지급 및 알림 발행" },
  WEIGHTED_REWARD: { params: {}, required: [], note: "가중 추첨. 하위 효과는 EventEffectData의 parentSeq로 연결" },
};

const PHASES = ["COST", "SUCCESS", "FAILURE", "MAJOR_FAILURE"];

const PHASE_TO_COLUMN = {
  COST: "costJson",
  SUCCESS: "successJson",
  FAILURE: "failureJson",
  MAJOR_FAILURE: "majorFailureJson",
};

function isKnownOp(op) {
  return Object.prototype.hasOwnProperty.call(OPS, op);
}

function opNames() {
  return Object.keys(OPS).sort();
}

module.exports = { OPS, PHASES, PHASE_TO_COLUMN, PARAM_COLUMNS, isKnownOp, opNames };
