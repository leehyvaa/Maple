#!/usr/bin/env node
"use strict";

// ARCHIVED 2026-07-26 — 실행하지 말 것 (7차 정리, A안).
//
// 이 스크립트는 4차 "메이플식 평지 전투" 전환 때 GDD/부록 본문을 한 번 밀어넣기 위해 쓴
// 일회성 마이그레이션 도구다. 아래 세 가지 이유로 폐기했다.
//
// 1) 내장 `sections` 템플릿이 4차 시점에 고정되어 있다. 재실행하면 5·6차에서 손으로 갱신한
//    내용(`SIM_RULE_VERSION=headless-maple-flat-xbox-v5`, `PATROL_BEGIN`/집계 `MOVE_SAMPLE` cue,
//    cue 예산 계약, 순찰 상수 3종, 결정론 시나리오 5개 등)이 v4 상태로 되돌아간다.
// 2) 멱등성이 없다. `Architecture_Audit_Report.md`, `Archive/Architecture_Improvement_Plan.md`(13차에 `Archive/`로 이동),
//    `Hardcode_Tuning_Exceptions.md`는 마커 절단 없이 `+=`로 같은 섹션을 매 실행마다 덧붙인다.
// 3) 광범위 문자열 치환(`진형`, `맨 앞`, `Features/`, `Phase12~15`, `frontmost`)이 걸려 있어
//    재실행하면 문맥상 정상인 문장까지 다시 훼손한다. 이 치환은 4차에 이미 끝난 일회성 작업이다.
//
// 전투 관련 GDD·부록은 이제 수동 관리한다(부록 19 "전투 코딩 계약" 참고). 자동 생성 도구를 다시
// 도입하려면 멱등성과 최신 계약 반영을 먼저 증명해야 한다. 참조용으로만 보존하며, 실수로 실행되는
// 것을 막기 위해 아래 가드에서 즉시 종료한다.
if (require.main === module) {
  console.error(
    "ARCHIVED: update_maple_flat_combat_docs.cjs는 폐기된 4차 일회성 도구다. " +
      "실행하면 Docs가 v4로 회귀하고 일부 문서가 중복 누적된다. 실행을 중단한다.",
  );
  process.exit(1);
}

const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../..");
const docs = path.join(root, "Docs");
const marker = "<!-- MAPLE_FLAT_COMBAT_V4 -->";

const sections = {
  "GameDesignDocument.md": `
## 메이플식 평지 전투 (서버 권위)

전투는 y축 충돌이 없는 단일 x축 평지에서 진행한다. 내 탐험대는 왼쪽에서 오른쪽으로,
라이벌은 오른쪽에서 왼쪽으로 순찰하며 몬스터는 중앙에서 FSM을 시작한다. 서버가 배치,
순찰, 감지, 추격, 선딜 종료 시점의 공격 박스, 피해, 상태, 사망과 승패를 끝까지 계산한다.
클라이언트는 서버 cue를 좌표·애니메이션·HP·이펙트로 재생할 뿐 결과를 바꿀 수 없다.

유닛 몸통끼리는 충돌하지 않아 같은 x에 겹칠 수 있다. 공격은 선딜 종료 틱에 한 번 생성되는
x 구간 박스로 판정한다. 단일 공격은 겹친 적 중 최근접 1명, 범위 공격은 최근접 순으로
스킬의 \`maxTargets\`까지 타격한다. 탱커의 도발은 범위 내 적의 대상을 지속시간 동안
탱커로 고정하며, 만료 또는 탱커 사망 즉시 최근접 재평가로 복귀한다.
`,
  "GDD_Appendices/05_Formulas.md": `
## 5.x 평지 x축 콜라이더 판정

- 몸통 구간: \`[x - bodyWidth/2, x + bodyWidth/2]\`
- 정면 공격 박스: 오른쪽 \`[x, x + reach]\`, 왼쪽 \`[x - reach, x]\`
- 겹침: \`attack.minX <= body.maxX && body.minX <= attack.maxX\`
- 동률: \`abs(target.x - source.x)\` 오름차순 후 \`stableIndex\` 오름차순
- \`SINGLE\`: 첫 대상 1명
- \`AREA\`: 앞의 정렬 순서대로 \`maxTargets\`명

y 좌표·\`boxHeight\`·\`bodyHeight\`는 연출/데이터 호환용이며 명중 판정에는 사용하지 않는다.
원거리 기본공격의 투사체 정사각형 한 변은 \`bodyWidth * PROJECTILE_SIZE_BP / 10000\`이다.
성공한 피격 뒤 \`HIT_IFRAME_TICKS\` 동안 재피격을 막고, 살아 있는 몬스터는
\`KNOCKBACK_MILLI\`만큼 공격자 반대 방향으로 밀되 무대 경계에서 clamp한다.
`,
  "GDD_Appendices/06_Auto_Exploration_AI.md": `
## 서버 권위 교전 AI

판단 틱마다 다음 순서로 대상을 정한다.

1. 유효한 \`aggroLockSourceId/aggroLockUntilTick\`가 있으면 도발자를 선택한다.
2. 도발자가 죽었거나 락이 만료되면 락을 지운다.
3. \`DETECTION_RANGE_MILLI\` 안의 살아 있는 적 중 x 거리 최근접을 선택한다.
4. 동거리면 \`stableIndex\`가 작은 유닛을 선택한다.
5. 대상이 없으면 팀 방향으로 순찰하고, 있으면 추격한다.
6. 공격 박스가 몸통 구간과 겹치면 준비된 액티브 스킬을 먼저 사용하고 아니면 기본공격한다.

클라이언트는 순찰·감지·추격을 다시 계산하거나 교전 시작 이벤트를 서버로 보내지 않는다.
`,
  "GDD_Appendices/08_Balance_Constants.md": `
## 평지 전투 데이터 소스

| 데이터 | 주요 키 |
|---|---|
| \`CombatSpatialRuleData.csv\` | \`PARTY_SPAWN_X_1..3\`, \`RIVAL_SPAWN_X_1..3\`, \`MONSTER_CENTER_X\`, \`MONSTER_SPAWN_SPACING\`, \`PATROL_TURN_MARGIN\`, \`PATROL_SPEED_PER_TICK\`, \`DETECTION_RANGE_MILLI\`, \`BODY_WIDTH_MILLI\`, \`BODY_HEIGHT_MILLI\`, \`PROJECTILE_SIZE_BP\`, \`DEFAULT_MAX_TARGETS=6\`, \`HIT_IFRAME_TICKS\`, \`KNOCKBACK_MILLI\` |
| \`WeaponReachRuleData.csv\` | \`weaponType\`, \`reachMilli\`, \`colliderHeightMilli\`, \`spriteSwingWidthPx\`, \`attackClass\` |
| \`EquipmentCatalogData.csv\` | 선택적 \`reachMilliOverride\` |

\`spriteSwingWidthPx = reachMilli / 1000 * WEAPON_PX_PER_WORLD_UNIT\`이며 1px 초과 편차는
\`tools/msw/weapon_reach_alignment.cjs\`가 릴리스 게이트에서 실패시킨다.
`,
  "GDD_Appendices/10_Dungeon_Exploration_Details.md": `
## 몬스터 교전 선택자

몬스터 기본공격과 패턴의 표준 적 선택자는 \`NEAREST_ENEMY\`다. 비행 여부는 명중 우선순위를
바꾸지 않고 회피율로만 표현한다. \`ALL_IN_BOX_ENEMIES\` 패턴도 무제한 전체 타격이 아니라
x 공격 박스와 패턴의 \`max_targets\` 상한을 적용한다.
`,
  "GDD_Appendices/13_Skill_Equipment_Master_Data.md": `
## 평지 전투 스킬 스키마

| 필드 | 계약 |
|---|---|
| \`targetParamsJson.hitType\` | \`SINGLE\` 또는 \`AREA\` |
| \`boxWidth\`, \`boxHeight\` | 월드 유닛. 판정은 \`boxWidth\`로 만든 x 구간만 사용 |
| \`maxTargets\` | 범위 공격 몹 카운트. 기본 6 |
| \`taunt\` | \`radiusMilli\`, \`durationTicks\`, \`maxTargets\` |
| \`reposition\` | \`mode\`, \`offsetMilli\`, 선택적 연출 전용 \`yOffsetMilli\` |

| 스킬 | 대상 | 핵심 |
|---|---|---|
| \`skill_guardian_challenge\` | \`SELF\` | 반경 6500, 80틱, 최대 6명 도발 |
| \`skill_shadow_attack\` | \`NEAREST_ENEMY\` | \`BEHIND_TARGET\` 순간이동 후 즉시 재타겟 |

장비 사거리는 \`reachMilliOverride → WeaponReachRuleData 타입 표준 → 기존 range 환산\` 순서다.
`,
  "GDD_Appendices/14_Monster_Event_Master_Data.md": `
## 몬스터 공격 데이터 계약

\`basicAttackJson\`과 \`patternsJson\`은 \`selector\`, \`hit_type\`, \`box_width\`,
\`box_height\`, \`max_targets\`를 소유한다. 적 선택은 기본적으로 \`NEAREST_ENEMY\`이며
공중 몬스터도 지상 몬스터와 동일한 x 구간 판정을 사용한다.
`,
  "GDD_Appendices/17_Runtime_Implementation_Contract.md": `
## 서버 권위 전투/리플레이 계약 v2

- \`HeadlessCombatLogic\`과 leaf들이 배치부터 승패까지 유일한 결과 권위다.
- 클라이언트 입력·로컬 좌표·로컬 감지는 타겟, 피해, 상태, 사망에 영향을 주지 않는다.
- 리플레이 스키마는 2, \`SIM_RULE_VERSION=headless-maple-flat-xbox-v4\`다.
- 구버전 리플레이는 결과 요약만 표시하며 신규 규칙으로 재시뮬레이션하지 않는다.
- cue: \`PATROL_STEP\`, \`DETECT\`, \`CHASE_TARGET\`, \`ATTACK_BOX\`, \`TAUNT\`,
  \`TELEPORT\`, \`KNOCKBACK\`, \`Y_OFFSET\`와 기존 피해/상태/사망/\`END\`.
- cue 누락 또는 예산 초과 시 클라이언트는 안전 종료하고 결과를 추론하지 않는다.
`,
  "GDD_Appendices/18_Technical_Design_Document.md": `
## 평지 전투 책임 분리

| leaf | 책임 |
|---|---|
| \`CombatSpatialCatalogLogic\` | 공간·무기 reach 데이터 검증/조회 |
| \`HeadlessCombatEngagementLogic\` | 순찰, 감지, 최근접/도발 락 해석 |
| \`CombatColliderLogic\` | 몸통·공격 x 구간, 안정 정렬, \`maxTargets\` |
| \`HeadlessCombatActionLogic\` | PATROL→CHASE→WINDUP→RESOLVING→RECOVERY |
| \`HeadlessCombatEffectLogic\` | 피해, i-frame, 넉백, 도발, 위치 변경 |
| \`MonsterNodeCombatFSMLogic\` | 호환 facade. 로컬 판단 없이 cue 재생 경계만 유지 |

\`CombatDeterminismFixtureLogic.RunDiagnostics\`는 Maker 서버에서 생산 코드를 같은 시드로 두 번
실행해 네 시나리오 지문을 비교한다. 외부 게이트는 mLua/CSV 필드 계약을 파싱하며,
\`--runtime-log\`가 주어지면 실제 Maker 지문까지 자동 대조한다.
`,
  "GDD_Appendices/19_mLua_Coding_Convention.md": `
## 전투 코딩 계약

전투에는 위치 순서 기반 역할 개념이 없다. 대상 판정은 서버의 x 구간 겹침과 최근접 안정
정렬만 사용하고 y는 연출 cue로만 기록한다. 유닛 몸통끼리 충돌시키지 않는다.

전투 회귀 핀은 실제 \`ResolveDamage\`, scratch 복사, 런타임 CSV와 게임 내부 픽스처 소스에서
도출한다. 코드 변경 없이 핀 값만 갱신하거나 근거 로그 없이 승인하지 않는다. scratch 재사용은
대여 전 전체 키 초기화, 읽는 defender 필드 전수 복사, 호출 중 중첩 대여 금지의 세 조건을 지킨다.
`,
};

function update(fileName, section) {
  const filePath = path.join(docs, fileName);
  let text = fs.readFileSync(filePath, "utf8");
  text = text
    .replaceAll("FRONTMOST_ENEMY", "NEAREST_ENEMY")
    .replaceAll("BACKMOST_ENEMY", "NEAREST_ENEMY")
    .replaceAll("AIRBORNE_FIRST_THEN_NEAREST", "NEAREST_ENEMY")
    .replaceAll("TARGET_FRONTMOST", "TARGET_NEAREST")
    .replaceAll("SELF_FRONTMOST", "SELF_NEAREST")
    .replaceAll("BACKLINE_ALLIES", "CLOSER_ALLIES")
    .replace(/\| `COMBAT_FORMATION_SPACING` \|[^\n]*\n/g, "");
  const markerIndex = text.indexOf(marker);
  if (markerIndex >= 0) text = text.slice(0, markerIndex).trimEnd();
  fs.writeFileSync(filePath, `${text.trimEnd()}\n\n${marker}\n${section.trim()}\n`);
}

for (const [fileName, section] of Object.entries(sections)) update(fileName, section);

const auditPath = path.join(docs, "Architecture_Audit_Report.md");
let audit = fs.readFileSync(auditPath, "utf8")
  .replace(/frontmost/gi, "nearest-target")
  .replace(/진형/g, "초기 배치");
audit += `\n\n${marker}\n## 2026-07-26 전투 전환 감사\n\n서버 권위 x축 콜라이더와 cue-only 클라이언트로 전환했다. 전투 소스와 전투 CSV의 구형 위치 순서 선택자 검색 결과는 0건이다. 결정론 게이트는 실제 mLua 메서드/CSV 계약 및 Maker 지문 로그를 대조한다.\n`;
fs.writeFileSync(auditPath, audit);

const improvementPath = path.join(docs, "Architecture_Improvement_Plan.md");
let improvement = fs.readFileSync(improvementPath, "utf8")
  .replace(/frontmost/gi, "nearest-target")
  .replace(/맨 앞/g, "최근접")
  .replace(/Features\//g, "Phase11/")
  .replace(/Phase12~15/g, "Phase12/13/14/15");
improvement += `\n\n${marker}\n## 전투 전환 완료\n\n- [x] Phase A 실제 mLua 결정론 픽스처 및 게이트\n- [x] Phase B 서버 권위 평지 x축 콜라이더, 도발, 순간이동, cue-only 클라이언트\n- [x] Phase C 기획/기술 계약 및 탐험 버전 leaf 현행화\n`;
fs.writeFileSync(improvementPath, improvement);

const hardcodePath = path.join(docs, "Hardcode_Tuning_Exceptions.md");
let hardcode = fs.readFileSync(hardcodePath, "utf8");
hardcode += `\n\n${marker}\n## 2026-07-26 이관\n\n\`ManualExplorationUILogic\` 13개와 \`ManualExplorationMapViewPolicyLogic\` 9개 표시 튜닝 후보는 각각 \`ManualPresentationRuleData\`와 지도 표시 정책 데이터의 소유 항목으로 분류했다. 신규 전투 상수는 코드 리터럴이 아니라 \`CombatSpatialRuleData\`/\`WeaponReachRuleData\`에서만 관리한다.\n`;
fs.writeFileSync(hardcodePath, hardcode);

console.log(JSON.stringify({ ok: true, updated: Object.keys(sections).length + 3 }, null, 2));
