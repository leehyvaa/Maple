# 전투 시스템 교체 상세 계약

## 0. 기준과 문서 역할

| 항목 | 내용 |
|---|---|
| 현재 기준 | 2026-09-11, `feature/ui`의 `59fdece9` |
| 병합 부모 | UI `df0e6d48`, develop `15732ffc` |
| 규칙 버전 | `placement-hex-56-weapons-v5`, 리플레이 스키마 2 |
| 최초 제안 | 2026-08-31 Auto Battler 방식 검토. 외부 저장소 분석은 부록 A에 보존 |
| 현행 범위 | 전투 엔진·배치 UI·무기·몬스터 변경과 4대 속성·협곡 테마 통합 |

이 문서는 현재 구현을 설명한다. 최초 제안의 UI·밸런스 동결, 1차원 좌표 호환만 적용한다는 가정, 격자·MP·공개 진입점 미확정 목록은 후속 구현으로 대체됐다. 아직 구현되지 않은 제안은 §7로 분리했다. [요약](Combat_System_Replacement_Summary.md)과 [GDD](GameDesignDocument.md), [런타임 계약](GDD_Appendices/17_Runtime_Implementation_Contract.md)을 함께 유지한다.

## 1. 결과 권위와 실행 경계

- `HeadlessCombatLogic:RunBattle(combatantSnapshots, encounter, seed)` 공개 진입점은 유지한다. `InitializeBattleState → EmitBattleSpawnCues → RunBattleTickLoop → AssembleBattleResult`로 실행한다.
- 서버가 HP·명중·피해·사망·승패를 확정한다. 클라이언트 보드 좌표, 애니메이션 종료, 로컬 이펙트는 결과를 계산하지 않는다.
- 수동 탐험은 조우 후 준비 상태에서 `START_COMBAT`을 받는다. 이미 확정된 자동 탐험·기록 리플레이는 준비 화면을 다시 요구하지 않는다.
- 리플레이에는 `simRuleVersion`, seed 기반 결정론 결과, `cues`, `endTick`, `winner`, 예산 진단을 보존한다. 오래된 리플레이를 현재 규칙으로 재계산해 저장된 결과를 바꾸지 않는다.

## 2. 보드·배치·이동

### 2.1 좌표와 점유

`PlacementCombatGridLogic`의 셀 ID 1~56이 정본이다. 7행 × 8열의 홀수 행 오프셋 육각 보드이며 내부 거리 계산에는 `gridQ`, `gridR`을 쓴다. 셀 간 거리와 이웃 목록을 재사용하고, 이웃은 셀 ID 순서로 순회한다. `positionMilli`는 기존 소비자 호환 필드이며 1차원 거리가 현재 전장 판정을 대신하지 않는다.

시작 시 아군은 각 행 왼쪽 4열, 적은 오른쪽 4열을 사용한다. 출전 대원 3명의 기본 셀은 19·27·35, 적의 기본 셀은 22·30·38이며 추가 슬롯은 격자 로직의 기본 목록을 따른다. 전투가 시작하면 양쪽 모두 전체 56칸에서 움직일 수 있다.

### 2.2 수동 준비

1. 등록된 Navigate 경로가 `PreparePlacement`를 호출해 SPAWN 미리보기를 표시한다. 재생 시계는 시작하지 않는다.
2. 대원을 고른 뒤 왼쪽 빈칸을 선택한다. 빈칸·현재 칸·다른 아군 점유를 강조색과 문구로 구분한다.
3. `StartPreparedBattle`이 세 칸의 배열을 `START_COMBAT`으로 보낸다. 요청 중에는 중복 시작과 재배치를 막는다.
4. 서버가 소유자·버전·정확히 3개인 연속 배열·정수 셀·아군 영역·중복을 검증한 뒤 계산한다.
5. 성공하면 확정 리플레이를 시작한다. 실패 복구 시 화면은 현재 요청 상태에 따라 준비 입력을 다시 허용한다. 화면 종료는 서버 명령 취소와 동일하지 않다.

### 2.3 이동과 공격 범위

아군과 몬스터 모두 같은 육각 거리·점유 규칙을 사용한다. 목표가 사거리 밖이면 BFS로 비점유 칸을 찾아 한 칸 접근하고 `CELL_MOVE(fromCell, cell)`를 발행한다. 사거리 안이면 접근하지 않는다. 막힌 목표에는 다른 적으로 접근 가능한 경로도 순서대로 확인하며, 갈 칸이 없으면 현재 칸을 유지한다. 이동 간격은 기본 `AI_DECISION_INTERVAL_MS=500`이며 감속 상태가 늘릴 수 있다. 기존 횡스크롤 후퇴/kiting 경로는 활성화하지 않는다.

아군 사거리는 `1 + equipmentBonuses.rangeBonusCells`이며 무기 장착 라이벌도 조우 변환에서 보존한다. 일반 몬스터는 별도 칸 수가 없으면 1칸이다. 출시 검은 2칸, 스태프는 3칸 또는 상급 4칸이다. 이 규칙은 일반 공격의 이동·대상·타격 경로에 적용한다. 모든 구형 효과에 무기 사거리가 자동 적용된다는 뜻은 아니다. `HeadlessCombatEffectLogic:ApplyEffect`의 적 대상 효과에는 별도의 인접 칸 검사가 남아 있고, 위치 변경 효과는 배치 전투에서 실행하지 않는다.

## 3. 틱·행동·MP

### 3.1 실제 루프

시간 단위는 `STEP_MS=50`(20Hz), 기본 의사결정 주기는 500ms다. 매 프레임 엔진 물리로 전투를 계산하지 않으며, `FindNextRelevantBattleTick`이 다음 필요한 틱으로 건너뛴다.

1. 상태 틱 → 보호막 만료 → 예약 투사체 착탄(`AdvanceTick`).
2. 사망을 반영한 승패 판정(`EvaluateWinner`).
3. 행동할 시점이면 안정된 유닛 순서로 `StepUnits`, 이후 사망 표시.
4. 다음 관련 틱을 선택하고 반복. 종료 시 END cue와 결과 조립.

이 구현을 “모든 유닛의 피해를 먼저 모아 정렬한 뒤 동시 적용”하는 시스템으로 설명하지 않는다. 유닛별 행동 처리는 기절 → 진행 중 선딜 → 회복 → 쿨다운 → 이동 상태 → 새 결정 순서로 분기한다. 회복·쿨다운 동안에도 허용된 접근 이동은 진행할 수 있다.

### 3.2 일반 스킬과 MP 시험 경로

기존 일반 스킬은 쿨다운·조건·대상 규칙과 기본 공격 fallback을 사용한다. `MANA_SEAL`은 일반 스킬 선택에서 기본 공격으로 돌아가게 한다.

별도 `PlacementCombatManaLogic`은 아군만 `mp=0`, `maxMp=5`로 초기화한다. 실제 적 피해 이벤트마다 가해자 +1, 생존 피격자 +0.5이며 지속 피해도 포함한다. 빗나감·0 피해·보호막 전량 흡수는 충전하지 않는다. 몬스터 기본 최대 MP는 0이다.

행동 가능한 새 결정 시 MP가 가득 찼으면 일반 공격보다 먼저 전량 소모하고 발동 횟수를 올려 `MANA_SKILL(skillId=mana_test, targetId, castCount)`를 발행한다. 현재 `ExecuteSkill`은 **cue·로그만 만들고 추가 피해를 주지 않는다**. 전용 침묵·스킬 사거리·실패 환급 검사는 이 시험 경로에 구현되지 않았다. 따라서 부록 A의 `SkillCheck`와 동등하다고 판정하지 않는다.

## 4. 프레젠테이션과 cue

- `ExpeditionPresentationUI`는 56칸 보드, Auto Battler 원본 육각·배경 스프라이트, 배치 강조와 시작 버튼을 사용한다. 기존 횡스크롤 화면·속도 조작은 숨긴다.
- `PlacementCombatPresenterLogic`은 `SPAWN`의 `cell`, `rangeCells`, HP·MP·외형을 표시하고 양 팀 `CELL_MOVE`를 보간한다. HP 바와 수치, 아군 MP 바를 표시하며 MP 숫자는 표시하지 않는다.
- 기본 공격 동작은 장착 avataritem에 맞게 MSW가 결정한다. `WINDUP`과 같은 공격의 `ATTACK`이 모션을 중복 시작하지 않도록 한다. MP cue는 `SkillVisualData.skill_power_strike` 동작과 대상 부착 이펙트를 재생한다.
- 형제 레이어 순서는 육각 칸 → 아군·적 배우 → 드롭 → HP·전투 문구다. 드롭 템플릿은 조회 가능하도록 활성 상태·알파 0이며 복제본만 표시한다.
- 완료 리플레이는 `BeginWithCompletion`으로 시작한다. 종료·화면 이탈에서 세대·타이머·이동·스킬 이펙트·드롭·완료 콜백을 정리한다.
- `MAX_CUES=1024`, 예약 256이다. `STATE`·`ATTACK_BOX`·`IFRAME_BLOCK`·`MISS`는 기본 꺼진 진단 cue다. 상태·보호막 표시 cue는 기본 전송하되 예산 포화 시 연출 강등할 수 있다. `CELL_MOVE`·`MP`·`MANA_SKILL`·피해·사망·종료 같은 나머지 cue는 예약 영역을 사용한다. 권위 cue까지 넘치면 오류와 드롭 진단을 남긴다.

UI 크기·자산·보간 세부값은 [부록 10 §6.9](GDD_Appendices/10_Dungeon_Exploration_Details.md#69-현재-2d-표시와-후속-플랫폼-확장), 에셋 편집은 [ASSET_EDIT_HERE](../RootDesk/MyDesk/Data/Catalogs/ASSET_EDIT_HERE.md)를 따른다.

## 5. 무기·몬스터와 테마 통합

| 데이터 | 현재 역할 |
|---|---|
| `WeaponSourceData` / `WeaponSourceVisualData` | 원본 무기 자료 478종. 자료 수집과 실제 드롭 등록은 별개 |
| `EquipmentCatalogData` | 전체 장비 72종. 출시 검·스태프 20종의 레벨·공격 간격·피해 타입·사거리·드롭 정책 |
| `MonsterFullData` / `MonsterVisualData` | 몬스터 94종의 능력치·행동과 표시. 정의 생성 입력은 `master/monsters.json` |
| `DungeonMonsterPoolData` | 105행 편성 후보. 입력 `master/dungeon_monster_pools.json`, 일반 후보 최소 2종 |
| `MonsterDropData` | 726행의 드롭 규칙. 몬스터 ID만으로 행을 중복 제거하지 않음 |
| `ExplorationElementRuleData` / `ExplorationThemeRuleData` | 4대 속성, 테마 약점·회피 보정·호환 별칭 |

테마별 약점은 FOREST→WIND, LAVA→ICE, SNOW→FIRE, CANYON→EARTH이며 RUINS와 차원 보스는 무속성이다. 몬스터 속성 저항·면역 대신 단일 약점을 사용하고, 협곡 회피 +500bp를 유지한다. 플레이어 개별 속성 저항은 상한 90%, 모든 속성 동시 저항 장비 옵션은 제외한다.

`CANYON`이 현행 테마이며 `UNDERWATER`와 기존 `DUN_*_UNDERWATER`는 저장·참조 호환이다. 옛 이름을 이유로 ID를 바꾸거나 해저 환경·상성을 복원하지 않는다. 무기·몬스터의 나머지 콘텐츠는 develop 쪽 변경을 반영했다. 세부 밸런스는 [부록 13](GDD_Appendices/13_Skill_Equipment_Master_Data.md)·[부록 14](GDD_Appendices/14_Monster_Event_Master_Data.md)가 소유한다.

## 6. 승패·정산·검증

일반 전투 상한은 1,800틱(90초), BOSS는 2,400틱(120초)이며 시간 초과 승자는 `TIMEOUT_WINNER=MONSTER`다. `EvaluateWinner`는 아군 전멸을 먼저 확인하므로 양쪽이 함께 전멸한 경우도 MONSTER다. 전투 결과와 탐험 보상 정산은 기존 서버 경계를 유지한다.

검증은 실제 mLua 메서드를 실행하는 호스트 회귀와 Maker 네이티브 실행을 구분한다. 규칙·입력·기대 결과·로그 source pin을 임의로 맞추지 않고, 실제 전투 실행 후에만 새 증거를 기록한다. 현재 버전에서 시행한 결과는 [2026-09-11 병합 검증](Operations/Develop_UI_Merge_Verification_20260911.md)이 정본이다.

병합 검증에서는 빌드 Error 0 / Warning 15, 전투 6시나리오 × 2회, 출시 무기 20종·테마 조우 100건 및 보드 드롭 정리를 확인했다. 합성 리플레이 UI 시험을 실제 계정의 에너지 소비·탐험 시작·최종 정산 전체 시험으로 확대하지 않는다. 전체 릴리스 감사는 실패 532건·경고 118건으로 아직 통과하지 않았다. 이 문서 갱신은 새 Maker 실행 기록이 아니다.

## 7. 남은 설계·검증 범위

- MP 스킬의 실제 효과·콘텐츠별 최대 MP·전용 사거리·행동 방해 조건·실패 환급 정책.
- 배치 제한 시간. 현재는 시작 버튼을 기다리며 제한 시간은 구현되지 않았다.
- 원본 Auto Battler의 시너지·직업별 스킬 전체 이식은 완료로 취급하지 않는다.
- 모바일 실제 조작, 장시간·다중 사용자, 실제 계정의 탐험 출발부터 정산까지 통합 검증은 각 실행 증거로 별도 확인한다.

위 항목은 미구현·후속 의도이며 이번 문서 작업에서 규칙을 새로 결정하거나 게임 코드를 수정하지 않는다.

## 부록 A. 최초 제안의 참고 저장소 분석 (2026-08-31 이력)

아래는 최초 문서에 기록된 외부 저장소 분석을 보존한 것이다. 이번 문서 갱신에서 외부 소스를 재검증하지 않았으며, 아래 트리·조건·타이머를 현재 DungeonExplorers의 구현 계약으로 사용하지 않는다. 현재 계약은 위 본문이 소유한다.

### A.1 전장

- `Arena.map`과 `Lobby.map`은 `TileMapMode=1`, 즉 RectTile 기반이다.
- 전투 타일은 `Zone`, `type`, `horizontalNum`, `verticalNum`을 가진다.
- 경로 계산은 타일 좌표를 노드 좌표로 변환하고 여섯 이웃 방향을 탐색한다.
- 유닛은 현재 타일과 다음 타일을 관리하며, 점유된 칸을 고려해 경로를 선택한다.

근거:

- [`TileComponent_New.mlua`](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler/RootDesk/MyDesk/InGame/TileComponent_New.mlua)
- [`BTLogic_New.mlua`](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler/RootDesk/MyDesk/InGame/System/BTLogic_New.mlua)

### A.2 유닛 행동 트리

`UnitAIWanderComponent`는 런타임에 다음 트리를 만든다.

```text
Sequence(root)
├─ Selector(Target)
│  └─ TargetCheck
└─ Selector(Behavior)
   ├─ SkillCheck
   ├─ MoveCheck
   └─ AttackCheck
```

따라서 한 판단 주기 안에서 대상이 먼저 확보되어야 하며, 행동은 스킬, 이동, 일반 공격 순서로 평가된다.

근거: [`UnitAIWanderComponent.mlua`](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler/RootDesk/MyDesk/InGame/Unit/01_UnitComponent/UnitAIWanderComponent.mlua)

### A.3 대상 선택

- 대상 확인 기본 주기는 소스상 0.5초다.
- 기존 대상이 죽었거나 공격 불가·무적 상태이거나 유효 타일을 잃으면 대상을 해제한다.
- 기본 규칙은 가장 가까운 공격 가능 적 선택이다.
- 특수 시너지에 따른 HP·마법 저항력 기반 대상 규칙도 존재하지만 이번 범위에서는 도입하지 않는다.

근거: [`TargetCheck.mlua`](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler/RootDesk/MyDesk/InGame/Unit/BT/TargetCheck.mlua)

### A.4 스킬, 이동, 일반 공격

- `SkillCheck`: 유효 대상, 최대 MP 초과가 아닌 최대 MP 도달, 최대 MP가 0이 아님, 기절·침묵이 아님, 스킬 사거리 이내일 때 스킬을 실행한다.
- `MoveCheck`: MP가 가득 찬 경우 스킬 사거리, 그 외에는 일반 공격 사거리를 기준으로 이동 필요 여부를 판단한다. 경로가 있으면 다음 한 칸을 선택한다.
- `AttackCheck`: 대상이 일반 공격 사거리 안에 있고 기절·무장 해제가 아니면 공격한다. 조건을 만족하면 MP도 얻는다.

근거:

- [`SkillCheck.mlua`](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler/RootDesk/MyDesk/InGame/Unit/BT/SkillCheck.mlua)
- [`MoveCheck.mlua`](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler/RootDesk/MyDesk/InGame/Unit/BT/MoveCheck.mlua)
- [`AttackCheck.mlua`](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler/RootDesk/MyDesk/InGame/Unit/BT/AttackCheck.mlua)

### A.5 투사체와 종료

- 참고 투사체는 목표를 추적하며 0.01초 반복 타이머로 이동한다.
- 목표가 사라지거나 죽거나 전투가 끝나면 투사체를 종료한다.
- 목표와의 거리가 0.5 이하가 되면 공격 컴포넌트에 피해 처리를 위임한다.
- 10초가 지나면 강제로 종료한다.
- `GameManager`는 Setting, Battle, Clean 등의 단계를 진행하며, 한쪽 유닛 수가 0이 되면 결과를 정한다.

근거:

- [`AProjectileInfo.mlua`](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler/RootDesk/MyDesk/InGame/Unit/00_ProjectileComponent/AProjectileInfo.mlua)
- [`GameManager.mlua`](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler/RootDesk/MyDesk/InGame/Managers/GameManager.mlua)

## 부록 B. 참고 출처 기록

최초 분석 대상은 [MSW-Git/MSWRemake의 고정 커밋 `373805e11`](https://github.com/MSW-Git/MSWRemake/tree/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler)이다. 당시 문서의 [라이선스 참조](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/LICENSE)도 보존한다. 원본 코드·에셋의 사용 범위나 라이선스를 이번 문서 동기화로 새 검증했다고 주장하지 않는다. 원본 제안 전문과 이후 수정 이력은 이 파일의 Git 기록에 남아 있다.
