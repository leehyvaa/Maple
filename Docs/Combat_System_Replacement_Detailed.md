# 전투 시스템 교체 상세 설계서

## 0. 문서 정보

| 항목 | 내용 |
|---|---|
| 문서 상태 | 구현 전 교체 설계안 |
| 작성일 | 2026-08-31 |
| 목표 | 현재 전투 규칙을 `[Remake] Maple Auto Battler`의 전투 방식으로 교체 |
| 기준 저장소 | [MSW-Git/MSWRemake — `[Remake] Maple Auto Battler`](https://github.com/MSW-Git/MSWRemake/tree/main/%5BRemake%5D%20Maple%20Auto%20Battler) |
| 분석 기준 커밋 | [`373805e11fbb3485230f2ffccf8e25d2160cbe2f`](https://github.com/MSW-Git/MSWRemake/tree/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler) |
| 변경 대상 | 전투 판단, 전장 좌표 모델, 이동·공격·스킬 실행 순서, 전투 종료 판정 |
| 동결 대상 | 기존 UI, 기존 밸런스 수치·수식·콘텐츠 데이터 |
| 미확정 표기 | 자료 또는 프로젝트에서 확인되지 않은 내용은 `[확인 필요]` |

이 문서는 구현 완료 보고서가 아니다. 현재 코드와 기준 저장소를 비교해 교체 범위, 구현 순서, 검증 기준을 고정하는 문서다. 이 문서 작성으로 전투 코드·UI·밸런스 데이터는 변경되지 않는다.

## 1. 결론

전투의 목표 동작은 다음과 같이 정의한다.

1. 전투 시작 시 양 팀 유닛을 논리 격자에 배치한다.
2. 각 생존 유닛은 서버에서 `대상 확인 → 스킬 → 이동 → 일반 공격` 순서로 판단한다.
3. 기본 대상은 가장 가까운 공격 가능 적이다.
4. 스킬은 MP가 가득 찼고, 행동 방해 상태가 아니며, 대상이 스킬 사거리 안에 있을 때 일반 공격보다 우선한다.
5. 대상이 현재 행동 사거리 밖이면 점유된 칸을 피하는 경로를 계산하고 다음 칸으로 이동한다.
6. 대상이 일반 공격 사거리 안에 있고 스킬을 사용하지 못하면 일반 공격한다.
7. 사망·무적·공격 불가 유닛은 대상 후보에서 제외한다.
8. 한 팀의 생존 유닛 수가 0이 되면 전투를 종료한다. 제한 시간·무승부 처리 방식은 `[확인 필요]`다.

다만 기준 저장소의 소스 코드를 그대로 이식하지는 않는다. 현재 프로젝트의 서버 권위 헤드리스 전투, 결정론적 고정 스텝, 제한된 cue 로그, 기존 리플레이·결과 계약을 유지하면서 위 행동 규칙을 재현한다. 이 접근은 UI를 바꾸지 않고 전투만 교체하기 위한 기본안이다.

## 2. 교체 범위

### 2.1 포함

- 1차원 평지 전투 좌표를 전투 전용 논리 격자 좌표로 교체
- 유닛별 전투 판단 순서를 Maple Auto Battler 방식으로 교체
- 가장 가까운 적을 기본으로 하는 대상 재선정
- 사거리와 격자 점유를 고려한 경로 탐색 및 한 칸 이동
- MP 충전, MP 최대 시 스킬 우선 사용
- 일반 공격·스킬·이동 중 행동 잠금과 다음 행동 가능 시점
- 기절·침묵·속박·무장 해제 등 현재 상태 효과를 새 판단 순서에 연결
- 투사체의 비행·목표 유효성·명중·수명 종료를 논리 전투 안에서 처리
- 사망 유닛 제거, 승패 및 전투 종료 판정
- 기존 전투 결과·cue·리플레이 계약에 대한 호환 어댑터
- 동일 입력과 동일 seed에 대한 결정론 검증

### 2.2 제외

- `ui/*.ui` 구조, UI UUID, 버튼, 팝업, HUD, 전투 리포트 레이아웃 변경
- 현재 리플레이 배우·피해 숫자·HP 표시·카메라·SFX 연출의 재디자인
- 참고 저장소의 상점, 배치 UI, 시너지, 룬, 아이템, 랭크, 업적, 코치, 경제 시스템 도입
- 참고 저장소의 캐릭터별 공격·스킬 컴포넌트와 수치 데이터 복사
- 현재 공격력·방어력·치명타·회복·보호막·쿨다운 수식 변경
- 현재 몬스터·스킬·조우·효과·보상 데이터의 밸런스 조정
- 현재 `map01`의 `TileMapMode` 변경

### 2.3 “밸런스 유지”의 의미

이번 교체에서 밸런스 유지란 다음 데이터와 수식을 그대로 사용한다는 뜻이다.

- `CombatFormulaData.csv`
- `CombatSkillData.csv`
- `CombatEncounterData.csv`
- `CombatEffectData.csv`
- 전투원 snapshot의 기존 능력치
- 현재 피해·치명타·회복·보호막·상태 효과 계산식

격자와 대상 선택 순서가 달라지면 같은 수치를 사용해도 승률·전투 시간·피해 분포가 달라질 수 있다. 이 결과 차이를 허용할 범위는 `[확인 필요]`다. 참고 저장소의 수치를 가져와 결과를 맞추는 작업은 이번 범위가 아니다.

## 3. 기준 저장소에서 확인한 전투 방식

### 3.1 전장

- `Arena.map`과 `Lobby.map`은 `TileMapMode=1`, 즉 RectTile 기반이다.
- 전투 타일은 `Zone`, `type`, `horizontalNum`, `verticalNum`을 가진다.
- 경로 계산은 타일 좌표를 노드 좌표로 변환하고 여섯 이웃 방향을 탐색한다.
- 유닛은 현재 타일과 다음 타일을 관리하며, 점유된 칸을 고려해 경로를 선택한다.

근거:

- [`TileComponent_New.mlua`](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler/RootDesk/MyDesk/InGame/TileComponent_New.mlua)
- [`BTLogic_New.mlua`](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler/RootDesk/MyDesk/InGame/System/BTLogic_New.mlua)

### 3.2 유닛 행동 트리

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

### 3.3 대상 선택

- 대상 확인 기본 주기는 소스상 0.5초다.
- 기존 대상이 죽었거나 공격 불가·무적 상태이거나 유효 타일을 잃으면 대상을 해제한다.
- 기본 규칙은 가장 가까운 공격 가능 적 선택이다.
- 특수 시너지에 따른 HP·마법 저항력 기반 대상 규칙도 존재하지만 이번 범위에서는 도입하지 않는다.

근거: [`TargetCheck.mlua`](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler/RootDesk/MyDesk/InGame/Unit/BT/TargetCheck.mlua)

### 3.4 스킬, 이동, 일반 공격

- `SkillCheck`: 유효 대상, 최대 MP 초과가 아닌 최대 MP 도달, 최대 MP가 0이 아님, 기절·침묵이 아님, 스킬 사거리 이내일 때 스킬을 실행한다.
- `MoveCheck`: MP가 가득 찬 경우 스킬 사거리, 그 외에는 일반 공격 사거리를 기준으로 이동 필요 여부를 판단한다. 경로가 있으면 다음 한 칸을 선택한다.
- `AttackCheck`: 대상이 일반 공격 사거리 안에 있고 기절·무장 해제가 아니면 공격한다. 조건을 만족하면 MP도 얻는다.

근거:

- [`SkillCheck.mlua`](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler/RootDesk/MyDesk/InGame/Unit/BT/SkillCheck.mlua)
- [`MoveCheck.mlua`](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler/RootDesk/MyDesk/InGame/Unit/BT/MoveCheck.mlua)
- [`AttackCheck.mlua`](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler/RootDesk/MyDesk/InGame/Unit/BT/AttackCheck.mlua)

### 3.5 투사체와 종료

- 참고 투사체는 목표를 추적하며 0.01초 반복 타이머로 이동한다.
- 목표가 사라지거나 죽거나 전투가 끝나면 투사체를 종료한다.
- 목표와의 거리가 0.5 이하가 되면 공격 컴포넌트에 피해 처리를 위임한다.
- 10초가 지나면 강제로 종료한다.
- `GameManager`는 Setting, Battle, Clean 등의 단계를 진행하며, 한쪽 유닛 수가 0이 되면 결과를 정한다.

근거:

- [`AProjectileInfo.mlua`](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler/RootDesk/MyDesk/InGame/Unit/00_ProjectileComponent/AProjectileInfo.mlua)
- [`GameManager.mlua`](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler/RootDesk/MyDesk/InGame/Managers/GameManager.mlua)

## 4. 현재 프로젝트 전투 기준선

### 4.1 확인된 현재 구조

- `map/map01.map`은 `TileMapMode=0`, 즉 MapleTile이다.
- 전투 권위는 `HeadlessCombatLogic`의 ServerOnly 헤드리스 시뮬레이션에 있다.
- 시뮬레이션은 `CombatRuntimeRuleData.csv`의 `STEP_MS=50`을 사용한다.
- AI 판단 간격은 `AI_DECISION_INTERVAL_MS=500`이다.
- 전장은 `CombatSpatialRuleData.csv`의 `-12000..12000` milli 범위를 쓰는 1차원 평지다.
- 현재 규칙 버전은 `headless-maple-flat-nopatrol-v9`다.
- 전투 결과는 제한된 cue 목록과 최종 전투원 상태를 반환하며, 클라이언트 리플레이는 이 결과만 표현한다.
- 현재 행동 FSM은 기절, 시전 준비, 해결, 후딜, 재사용 대기, 이동, 다음 판단을 처리한다.

관련 파일:

- `RootDesk/MyDesk/Combat/HeadlessCombatLogic.mlua`
- `RootDesk/MyDesk/Combat/Domain/HeadlessCombatActionLogic.mlua`
- `RootDesk/MyDesk/Combat/Domain/HeadlessCombatUnitTargetLogic.mlua`
- `RootDesk/MyDesk/Combat/Domain/CombatColliderLogic.mlua`
- `RootDesk/MyDesk/Combat/Domain/HeadlessCombatEffectLogic.mlua`
- `RootDesk/MyDesk/Combat/Domain/HeadlessCombatResultLogic.mlua`
- `RootDesk/MyDesk/Combat/Fixture/CombatDeterminismFixtureLogic.mlua`
- `RootDesk/MyDesk/Replay/`

### 4.2 차이 분석

| 구분 | 현재 프로젝트 | 기준 저장소 | 교체 목표 |
|---|---|---|---|
| 전장 | 1차원 milli 좌표 | RectTile 기반 논리 육각 격자 | 서버 내부 논리 격자 |
| 본체 맵 | MapleTile | RectTile | `map01` 유지 |
| 실행 방식 | 고정 스텝 헤드리스 | 런타임 Entity·BT·타이머 | 고정 스텝 헤드리스 안에 BT 규칙 이식 |
| 기본 판단 | 현재 FSM의 스킬·사거리·접근·후퇴 | Target → Skill → Move → Attack | 기준 저장소의 판단 우선순위 채택 |
| 대상 | 현재 target rule 카탈로그 | 기본 최근접, 일부 특수 규칙 | 최근접 기본, 기존 명시 규칙만 보존 |
| 이동 | x축 접근·후퇴 | 점유 칸 회피 경로 탐색 | 격자 한 칸 이동, 후퇴 정책은 `[확인 필요]` |
| 피해 | 현재 수식·효과 시스템 | 참조 전용 StatusChange/컴포넌트 | 현재 피해·효과 시스템 유지 |
| 표현 | cue 기반 Screen UI 리플레이 | 월드 Entity·전용 UI | 현재 UI 및 cue 소비 계약 유지 |

## 5. 목표 아키텍처

### 5.1 원칙

1. 전투 결과의 권위는 계속 서버에 둔다.
2. 현재 호출자는 전투 실행 API와 결과 envelope의 변경을 최소화한다.
3. 참조 저장소의 행동 의미를 이식하고, 참조의 프레임 타이머·클라이언트 이동 코드는 복사하지 않는다.
4. 피해·회복·보호막·상태 효과는 현재 프로젝트 계산 모듈을 단일 진실 원천으로 유지한다.
5. UI는 전투 상태를 계산하지 않고 기존처럼 서버 cue를 재생한다.
6. 모든 타이브레이크에는 안정 정렬 키와 seed 기반 RNG를 사용한다.

### 5.2 권장 구조

```text
기존 전투 호출자
  → HeadlessCombatLogic.RunBattle(...)
    → 전투 스냅샷 검증 및 논리 격자 배치
    → 고정 스텝 스케줄러
      → 대상 확인
      → 행동 Selector: 스킬 → 이동 → 일반 공격
      → 투사체·효과·사망 처리
      → 승패 확인
    → 기존 결과/cue 호환 어댑터
  → 기존 리플레이 및 전투 리포트 UI
```

`HeadlessCombatLogic.RunBattle` 공개 표면을 유지할지, 별도 구현으로 교체한 뒤 facade만 남길지는 `[확인 필요]`다. UI 무변경과 호출자 회귀 최소화를 위해 공개 표면 유지가 권장된다.

### 5.3 전장 좌표 모델

전투 상태의 각 유닛은 최소한 다음 논리 상태를 가져야 한다.

| 필드 | 용도 | 상태 |
|---|---|---|
| `cellHorizontal` | 기준 저장소의 가로 타일 번호에 대응 | 제안 |
| `cellVertical` | 기준 저장소의 세로 타일 번호에 대응 | 제안 |
| `cellNodeX` | 거리·인접 계산용 변환 좌표 | 제안 |
| `team` | 아군·적군 판정 | 기존 유지 |
| `alive` | 대상·승패 필터 | 기존 유지 |
| `targetId` | 현재 대상 | 기존 필드에 매핑 |
| `actionState` | IDLE, SKILL, MOVE, ATTACK, DEAD 등 | 기존 state에 매핑 |
| `nextDecisionTick` | 다음 대상·행동 평가 시점 | 기존 유지 |
| `nextActionTick` | 행동 잠금 해제 시점 | 기존 유지 |
| `mp`, `maxMp` | 스킬 우선 판단 | 정확한 기존 snapshot 매핑 `[확인 필요]` |
| `attackRangeCells` | 일반 공격 사거리 | 기존 사거리의 칸 변환식 `[확인 필요]` |
| `skillRangeCells` | 스킬 사거리 | 기존 사거리의 칸 변환식 `[확인 필요]` |

현재 `positionMilli`를 완전히 제거할지, UI 호환 투영값으로 결과에만 유지할지는 `[확인 필요]`다. 권장안은 서버 판단에는 격자 좌표를 사용하고, 기존 리플레이에는 격자 좌표에서 계산한 `worldX` 호환값을 제공하는 것이다. 전투 리플레이의 실제 2차원 격자 시각화는 UI 후속 범위다.

### 5.4 유닛 판단 계약

각 판단 시점의 순서는 고정한다.

#### A. 대상 확인

1. 현재 대상이 존재하고 생존했는지 확인한다.
2. 공격 불가·무적·전투 이탈 상태인지 확인한다.
3. 유효하지 않으면 공격 가능한 적 목록을 다시 만든다.
4. 기본 대상은 격자 거리 최소 유닛이다.
5. 동률이면 안정 ID 순 또는 seed 기반 규칙을 사용한다. 어느 방식을 쓸지는 `[확인 필요]`다.

#### B. 스킬 확인

다음을 모두 만족하면 스킬을 사용한다.

- `maxMp > 0`
- `mp >= maxMp`
- 유효한 대상 존재
- 대상이 스킬 사거리 안에 있음
- 기절 상태가 아님
- 침묵 상태가 아님
- 현재 행동 잠금이 끝남

스킬 사용 시 MP 소비 방식은 현재 `CombatSkillData`와 효과 로직을 따른다. 참조 저장소의 MP·상태 ID·스킬별 하드코딩은 가져오지 않는다.

#### C. 이동 확인

다음 행동의 사거리를 기준으로 이동 여부를 정한다.

- MP가 가득 차고 스킬 사용 가능 후보이면 스킬 사거리 사용
- 그 외에는 일반 공격 사거리 사용
- 사거리 밖이면 대상까지의 경로 탐색
- 다른 생존 유닛이 점유·예약한 칸은 통과 대상에서 제외
- 한 행동에서 다음 한 칸만 예약하고 이동
- 경로가 없으면 대상을 재선정하거나 대기한다. 우선 규칙은 `[확인 필요]`다.

현재 전투의 원거리 후퇴/kiting은 참조 저장소의 기본 `Skill → Move → Attack` 흐름과 동일하지 않다. 후퇴를 제거할지 특수 스킬·특성으로만 남길지는 `[확인 필요]`다. 기준 저장소 방식에 엄격히 맞추려면 기본 후퇴는 제거한다.

#### D. 일반 공격 확인

다음을 모두 만족하면 일반 공격한다.

- 유효한 대상 존재
- 일반 공격 사거리 안에 있음
- 기절 상태가 아님
- 무장 해제 상태가 아님
- 현재 행동 잠금이 끝남

공격 성공 시 MP를 얼마나 얻는지는 현재 밸런스 데이터의 값으로 결정한다. 현재 데이터에 대응 값이 없다면 `[확인 필요]`다. 참조 저장소의 기본 `10`을 자동 채택하지 않는다.

### 5.5 행동 상태

서버 상태는 기존 고정 스텝 모델에 맞춰 다음 의미를 갖는다.

| 상태 | 의미 |
|---|---|
| `IDLE` | 다음 판단 대기 |
| `TARGETING` | 대상 유효성 및 재선정; 별도 지속 상태가 아닌 판단 단계로 구현 가능 |
| `MOVING` | 예약한 다음 격자 칸으로 이동 중 |
| `WINDUP` | 일반 공격 또는 스킬의 명중 전 준비 |
| `RESOLVING` | 피해·회복·보호막·상태 효과를 서버에서 해결 |
| `RECOVERY` | 행동 후딜 및 다음 행동 잠금 |
| `STUNNED` | 이동·공격·스킬 금지 |
| `DEAD` | 대상 후보·격자 점유·행동 대상에서 제거 |

참고 저장소의 `running`, 각 BT 노드의 `Use`, `ActionTimer`를 그대로 보존할 필요는 없다. 같은 판단 순서와 행동 잠금 결과가 나오도록 기존 tick 상태로 표현한다.

### 5.6 투사체

- 투사체 생성·이동·명중·피해는 서버 권위로 유지한다.
- 현재 헤드리스 projectile 상태와 cue를 우선 재사용한다.
- 투사체는 발사자, 목표, 속도, 현재 논리 위치, 최대 수명, 명중 효과를 가진다.
- 목표가 죽거나 무효가 되면 제거한다.
- 목표 칸 또는 명중 거리 조건에 도달하면 현재 `HeadlessCombatEffectLogic`으로 피해를 해결한다.
- 참고 저장소의 0.01초 타이머를 복사하지 않고 50ms 고정 스텝 안에서 진행한다.
- 참고 저장소의 10초 수명을 사용할지는 `[확인 필요]`이며, 현재 projectile 제한·속도·수명 데이터가 우선한다.

### 5.7 전투 단계와 종료

이번 범위에서 필요한 최소 단계는 다음과 같다.

```text
PREPARE → BATTLE → RESULT
```

- `PREPARE`: snapshot 검증, 팀 분리, 격자 배치, 점유 테이블 작성
- `BATTLE`: 유닛 판단, 이동, 공격, 효과, 투사체, 사망, 승패 확인
- `RESULT`: 기존 result schema, partyStates, cues, coverage, winner 작성

참고 저장소의 Setting·Battle·Clean을 그대로 노출하지 않는다. 상점·배치·라운드 UI가 이번 범위에 없기 때문이다. 제한 시간 종료 시 승패, 동시 전멸, 무승부, 연장전 규칙은 `[확인 필요]`다.

## 6. 기존 시스템 재사용·교체 경계

| 현재 영역 | 처리 | 이유 |
|---|---|---|
| `HeadlessCombatLogic` 공개 실행/결과 표면 | 유지 권장, 내부 교체 | 호출자·UI 영향 최소화 |
| `HeadlessCombatActionLogic` | 핵심 교체 | 새 판단 우선순위와 격자 이동 필요 |
| `HeadlessCombatEngagementLogic` | 교체 또는 축소 | 1차원 평지 교전 규칙 제거 필요 |
| `HeadlessCombatUnitTargetLogic` | 격자 거리 기준으로 수정 | 최근접 대상 규칙 적용 |
| `CombatColliderLogic` | 격자 사거리·영역 판정으로 수정 | 1차원 interval 전제 제거 |
| `HeadlessCombatDamageResolutionLogic` | 유지 | 기존 밸런스 수식 보존 |
| `HeadlessCombatEffectLogic` | 유지, 호출 경계만 연결 | 효과·상태·보호막 규칙 보존 |
| `HeadlessCombatResultLogic` | 유지·확장 | 기존 bounded cue/result 계약 보존 |
| `CombatDeterminismFixtureLogic` | 시나리오 교체·확장 | 새 전투 방식의 결정론 검증 |
| `Replay/` | 변경하지 않음 | UI 동결 |
| `ui/*.ui` | 변경하지 않음 | 사용자 제약 |

정확한 수정 파일 목록과 새 모듈 이름은 구현 전 의존성 재확인 후 결정한다. 새 격자·경로 모듈의 파일명은 `[확인 필요]`다.

## 7. 데이터 마이그레이션 규칙

### 7.1 그대로 유지

- 기존 전투원 스냅샷의 ID, 팀, HP, 공격·방어·치명타·속도·스킬 참조
- 기존 스킬·효과·수식·조우 데이터 값
- 결과 schema와 리포트가 소비하는 통계 필드
- cue 수 제한, 최대 유닛·투사체 제한, seed 기록

### 7.2 추가 또는 재해석 필요

- 팀별 시작 셀 목록 `[확인 필요]`
- 격자 폭·높이·사용 가능 셀 목록 `[확인 필요]`
- 기존 milli 사거리를 셀 사거리로 바꾸는 규칙 `[확인 필요]`
- 기존 이동 속도를 한 칸 이동 tick으로 바꾸는 규칙 `[확인 필요]`
- 막힌 경로의 재탐색 간격 `[확인 필요]`
- 이동 중 동시 예약 충돌의 우선순위 `[확인 필요]`
- 2차원 논리 좌표를 기존 리플레이 x축으로 투영하는 규칙 `[확인 필요]`

새 공간 규칙은 기존 밸런스 CSV 값을 덮어쓰지 않고 별도 전투 공간 카탈로그로 분리하는 것이 권장된다. 파일명과 행 구조는 `[확인 필요]`다.

## 8. 구현 단계

### 단계 1. 기준선 고정

- 현재 대표 전투 fixture의 입력, seed, 결과 fingerprint, cue 수를 보존한다.
- 현재 UI가 소비하는 결과·cue 필드를 목록화한다.
- 밸런스 CSV의 변경 전 해시 또는 diff 기준을 저장한다.
- 이 단계에서는 전투 결과가 현재와 같아야 한다.

### 단계 2. 논리 격자와 경로 탐색 도입

- 전투 snapshot을 팀별 시작 셀에 배치한다.
- 여섯 이웃, 거리, 점유, 예약, 경로 탐색을 순수 서버 로직으로 구현한다.
- 이동은 한 번에 한 칸만 확정한다.
- 단위 테스트에서 막힘, 우회, 동률, 도달 불가를 검증한다.

### 단계 3. 행동 우선순위 교체

- 대상 확인을 먼저 실행한다.
- Behavior Selector를 `Skill → Move → Attack` 순으로 구현한다.
- 기절·침묵·속박·무장 해제와 action lock을 현재 상태 효과에 연결한다.
- MP가 가득 찬 유닛이 스킬 사거리 밖이면 스킬 사거리까지 이동하는지 검증한다.

### 단계 4. 기존 피해·효과 연결

- 일반 공격과 스킬 명중은 현재 피해 해결 모듈을 호출한다.
- 투사체와 관통·범위 효과는 새 좌표 모델에서 대상을 수집하되 현재 효과 계산을 사용한다.
- 사망 시 격자 점유, 대상, 투사체 대상 참조를 정리한다.

### 단계 5. 결과·리플레이 호환

- 기존 cue type을 가능한 한 유지한다.
- 격자 이동을 기존 `MOVE_TO` 또는 호환 cue로 투영한다.
- 기존 UI가 요구하는 위치 값은 호환 어댑터에서 만든다.
- `Replay/`와 `ui/*.ui`는 수정하지 않고 동일 입력 계약으로 재생되는지 확인한다.

### 단계 6. 전환과 회귀 검증

- 개발용 전환 플래그의 필요 여부는 `[확인 필요]`다.
- 새 전투를 기본 경로로 바꾼다.
- 결정론, cue budget, 최대 tick, 최대 projectile, 결과 schema를 검증한다.
- 이전 전투 코드는 새 경로가 승인된 뒤에만 제거한다.

## 9. 검증 계획

### 9.1 정적 검증

- `.mlua` 진단 오류 0
- `.codeblock` 직접 수정 0
- `ui/*.ui` diff 0
- `RootDesk/MyDesk/UI*/` 및 `RootDesk/MyDesk/Replay/` diff 0
- 밸런스 CSV 값 diff 0
- `map/map01.map`의 `TileMapMode=0` 유지

### 9.2 전투 행동 검증

| ID | 시나리오 | 통과 조건 |
|---|---|---|
| AB-01 | 양 팀 1명, 근접 | 최근접 대상을 고르고 사거리까지 격자 이동 후 일반 공격 |
| AB-02 | 양 팀 다수, 목표 사망 | 사망 목표를 즉시 제외하고 다음 공격 가능 적을 선택 |
| AB-03 | MP 미충전 | 스킬을 건너뛰고 이동 또는 일반 공격 |
| AB-04 | MP 최대, 스킬 사거리 내 | 일반 공격보다 스킬 우선 |
| AB-05 | MP 최대, 스킬 사거리 밖 | 일반 공격 사거리가 아니라 스킬 사거리까지 이동 |
| AB-06 | 경로 차단 | 점유 칸을 통과하지 않고 우회; 불가 시 안전하게 재선정 또는 대기 |
| AB-07 | 기절 | 대상 확인 외 이동·공격·스킬 실행 없음 |
| AB-08 | 침묵 | 스킬은 금지되고 이동·일반 공격은 현재 규칙에 따라 진행 |
| AB-09 | 속박 | 이동 금지; 사거리 안 행동 허용 여부는 현재 상태 효과 계약 사용 |
| AB-10 | 무장 해제 | 일반 공격 금지; 스킬 허용 여부는 현재 상태 효과 계약 사용 |
| AB-11 | 원거리 투사체 | 유효 목표를 추적하고 한 번만 명중; 목표 무효 시 종료 |
| AB-12 | 한 팀 전멸 | 즉시 승패 확정, 이후 공격·피해 cue 없음 |
| AB-13 | 동일 입력·seed 2회 | winner, endTick, 최종 상태, cue fingerprint 동일 |
| AB-14 | cue 한도 근접 | 한도 초과 없이 결과 무결성 유지 또는 명시적 실패 |
| AB-15 | 기존 UI 재생 | UI 수정 없이 전투 시작부터 결과 화면까지 기존 경로 정상 진행 |

### 9.3 Maker 검증 순서

구현 작업에서는 다음 순서를 따른다.

1. Maker `stop`
2. 로그 정리
3. `refresh`
4. build log 오류 0 확인
5. `play`
6. 위 시나리오 실행
7. 정상 runtime log에서 대상, 행동 선택, 이동 셀, 피해, 사망, 결과의 긍정 증거 확인
8. `stop`

빌드 오류가 없다는 사실만으로 완료 처리하지 않는다. 시나리오별 행동이 실행됐음을 로그로 확인해야 한다.

## 10. 완료 기준

다음 조건을 모두 만족할 때 “GitHub의 전투 방식대로 전투가 진행된다”고 판정한다.

- [ ] 전투원이 논리 격자에 배치되고 한 셀씩 이동한다.
- [ ] 점유된 셀을 피하는 경로 탐색이 작동한다.
- [ ] 각 유닛의 판단 순서가 `대상 확인 → 스킬 → 이동 → 일반 공격`이다.
- [ ] 기본 대상이 가장 가까운 공격 가능 적이다.
- [ ] MP 최대와 스킬 사거리를 만족하면 스킬이 일반 공격보다 먼저 실행된다.
- [ ] 사거리 밖이면 다음 셀로 이동하고, 사거리 안이면 해당 행동을 실행한다.
- [ ] 상태 효과가 대상·이동·스킬·일반 공격 가능 여부에 반영된다.
- [ ] 투사체가 목표 유효성, 이동, 명중, 수명 규칙을 지킨다.
- [ ] 사망 유닛은 대상·점유·행동에서 제거된다.
- [ ] 한 팀 전멸 시 전투가 종료되고 기존 결과 계약으로 승패가 반환된다.
- [ ] 동일 입력과 동일 seed의 결과가 결정론적으로 동일하다.
- [ ] 기존 UI가 수정되지 않았고 기존 전투 리플레이·리포트 경로가 동작한다.
- [ ] 기존 밸런스 수치·수식·콘텐츠 데이터가 변경되지 않았다.
- [ ] Maker build/runtime log에서 오류가 없고 위 행동의 긍정 로그 증거가 있다.

참고 저장소의 UI, 상점, 룬, 시너지, 캐릭터 데이터, 업적, 랭크 흐름까지 같아지는 것은 완료 조건이 아니다.

## 11. 미확정 사항

구현 전에 다음 항목을 결정해야 한다.

1. `[확인 필요]` 논리 격자의 폭·높이·사용 가능 셀과 팀별 시작 배치
2. `[확인 필요]` 현재 milli 사거리와 이동 속도를 격자 사거리·이동 tick으로 변환하는 규칙
3. `[확인 필요]` 2차원 논리 전장을 기존 1차원 Screen UI 리플레이에 투영하는 방식
4. `[확인 필요]` 현재 원거리 후퇴/kiting을 제거할지, 특정 특성으로 유지할지
5. `[확인 필요]` 경로가 없는 대상의 재선정·대기 우선순위
6. `[확인 필요]` 동일 셀 예약 충돌 시 안정 ID와 seed 중 어떤 우선순위를 사용할지
7. `[확인 필요]` 공격 1회당 MP 획득량의 현재 데이터 원천
8. `[확인 필요]` 스킬 MP 소비 시점과 실패 시 환급 규칙의 현재 데이터 원천
9. `[확인 필요]` 제한 시간, 동시 전멸, 무승부, 연장전 규칙
10. `[확인 필요]` 기존 승률·전투 시간 대비 허용 회귀 범위
11. `[확인 필요]` 기존 공개 `RunBattle` facade 유지 여부와 전환 플래그 필요 여부

## 12. 위험과 대응

| 위험 | 영향 | 대응 |
|---|---|---|
| MapleTile 현재 맵과 RectTile 참조 아레나 불일치 | 원본 Entity 이동을 그대로 이식할 수 없음 | 서버 내부 논리 격자 사용; 별도 RectTile 전장 도입은 후속 승인 없이는 하지 않음 |
| 공간 규칙 변경으로 체감 밸런스 변화 | 수치 동결에도 승률 변동 | 데이터는 동결하고 결과 차이를 계측; 허용 범위 `[확인 필요]` |
| 기존 UI가 y좌표를 표현하지 못함 | 실제 격자 배치와 리플레이 화면 차이 | 호환 x 투영; 2차원 표현은 UI 후속 범위 |
| 참조 코드의 짧은 반복 타이머 복사 | 비결정성·타이머 누수 가능 | 현재 50ms 서버 고정 스텝으로 재작성 |
| 참조 전용 상태·시너지 ID 유입 | 현재 데이터 계약 훼손 | 의미만 매핑하고 참조 ID·수치 복사 금지 |
| cue 증가 | 한도 초과·리플레이 누락 | 기존 bounded cue 정책과 압축 이동 cue 유지 |
| 큰 폭의 일괄 교체 | 원인 추적·롤백 어려움 | 격자, 판단, 피해 연결, 호환, 전환을 단계별로 진행 |

## 13. 롤백 기준

다음 중 하나라도 발생하면 새 전투를 기본 경로로 전환하지 않는다.

- 결정론 fixture 불일치가 원인 설명 없이 발생
- 기존 결과 schema 또는 UI 소비 필드가 깨짐
- 밸런스 CSV 값이 의도 없이 변경됨
- cue 또는 projectile 한도가 반복적으로 초과됨
- 사망 후 공격, 중복 피해, 영구 점유 셀, 무한 경로 재탐색 발생
- Maker build/runtime 오류가 남음
- 완료 기준 AB-01~AB-15 중 필수 시나리오 실패

전환 플래그를 도입한다면 실패 시 기존 전투로 즉시 되돌릴 수 있어야 한다. 플래그의 저장 위치와 수명은 `[확인 필요]`다.

## 14. 문서 반영 계획

이 문서는 교체 제안이므로 현재 구현을 설명하는 아래 문서를 아직 수정하지 않는다.

- `Docs/GameDesignDocument.md`
- `Docs/GDD_Appendices/05_Formulas.md`
- `Docs/GDD_Appendices/06_Auto_Exploration_AI.md`
- `Docs/GDD_Appendices/08_Balance_Constants.md`
- `Docs/GDD_Appendices/17_Runtime_Implementation_Contract.md`
- `Docs/GDD_Appendices/18_Technical_Design_Document.md`
- `Docs/Architecture_Guide.md`
- `Docs/StateMachine_Matrix.md`

구현과 검증이 끝나면 위 문서에서 1차원 평지 전투, `headless-maple-flat-nopatrol-v9`, 현재 행동 우선순위를 설명하는 부분만 실제 코드에 맞게 갱신한다. 기획 의도 자체를 바꾸는 문구는 승인 후 반영한다.

## 15. 출처 및 사용 조건

- 기준 코드: [MSW-Git/MSWRemake](https://github.com/MSW-Git/MSWRemake)
- 분석 대상: [`[Remake] Maple Auto Battler`](https://github.com/MSW-Git/MSWRemake/tree/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler)
- 라이선스: [MIT License](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/LICENSE)

참고 코드를 실질적으로 복사·수정해 포함하는 경우 MIT 라이선스의 저작권 고지와 허가 문구를 함께 보존해야 한다. 이 문서의 권장안은 행동 규칙을 현재 아키텍처에 재구현하는 방식이지만, 실제 구현 단계에서 복사 범위를 다시 확인한다.
