# DungeonExplorers 통합 보스 전투 — 구현 코드리뷰 및 상세 수정 계획

- 작성일: 2026-09-24
- 검토 대상: `Docs/plan/DungeonExplorers_Unified_Boss_Combat_Plan_20260923.md`
- 검토 저장소: `C:\DungeonExplorers` (검토 도구 경로 `/dungeonexplorers`)
- 관찰한 브랜치: `feature/post-ui4-followup`
- 관찰한 HEAD: `6f8fdda703a78335c1a134074f1ea9cb2ef11cb4`
- 주요 구현 커밋: `9cc16751` — 다중 탐험대 공유 보스전 시스템 및 전투·스킬 무결성 보정
- 검토 기준: HEAD뿐 아니라 **검토 당시 커밋되지 않은 작업 트리 변경까지 포함한 현재 코드**.
- 문서 성격: **수정 지시서**. 이 검토에서는 제품 코드·기존 테스트·CSV·UI 자산을 수정하지 않았다. Git 커밋도 하지 않았다.
- 근거 표기: 아래 `파일:줄`은 검토 당시 위치다. 구현 에이전트는 함수명으로 다시 찾아야 하며, 줄 번호에 맞추어 오래된 코드를 덮어쓰면 안 된다.

## 0. 결론과 작업 범위

**현재 구현을 원본 계획서대로 완료되었다고 승인하면 안 된다.** 공유 보스 상태, 슬롯, 정책 함수, 서버 시계, 일부 리플레이 보조 함수는 존재한다. 그러나 실제 저장·명령·NPC 행동·보상·화면 연결에서 중요한 누락과 오류가 확인됐다. 특히 공유 런타임의 자기참조는 실제 저장 경로와 양립하지 않는다.

확인된 문제를 **9개 수정 과제**로 묶었다. 과제 안에는 같은 책임 경계에서 함께 고쳐야 하는 하위 결함이 포함된다. 이것을 “문제 없는 전체 프로젝트를 다시 설계하라”는 지시로 해석하지 않는다. 일반 몬스터전·탐험대전·기존 DB 최적화·콘텐츠 밸런스는 보존하고, 통합 보스 계약을 지키는 데 필요한 경계만 수정한다.

### 0.1 확인한 긍정적인 부분 — 다시 만들지 말 것

1. 새 Run에 `SHARED_INCREMENTAL_V1`을 두고, 보스 인스턴스별 상태 및 최대 3슬롯을 관리하려는 기본 구조는 있다. 슬롯 재사용·혼잡 재요청·정책 수준 중립 판정·파티별 피격 간격을 확인하는 테스트도 있다.
2. `SharedBossCombatPolicyLogic`에 파티 관계, 공격 대상 파티, 기여도와 피격 간격을 모으려는 방향은 원본 계획에 맞는다. 기존 전투 엔진을 재사용하는 방향도 유지한다.
3. 수동 탐험의 서버 구동 진입점은 **존재한다**. `PlayerRunStateComponent.OnUpdate:670–690`에서 서버 프레임 시간으로 `AdvanceAuthority`를 호출한다. “서버 타이머가 전혀 없다”는 진단은 틀리다. 문제는 이 진입점이 사용하는 상태·저장·후속 처리의 완성도다.
4. 기존 `shared_boss_incremental_regression.py`는 검토 실행에서 **27개 모두 통과**했다. 다만 이것은 아래 실제 연결 경로의 정상 동작을 보증하지 않는다.

### 0.2 우선순위

| ID | 우선순위 | 수정 과제 | 직접적인 영향 |
|---|---|---|---|
| R01 | P0 | 공유 런타임의 순환참조와 저장·복구 경계 | 보스 참여 후 복사/저장 실패, 정상 재개 불가 |
| R02 | P1 | 실제 보스 카탈로그 대신 임시 전투 사양 사용 | 보스 스킬·공격/방어 사양·일반 보스 식별자 소실 |
| R03 | P1 | 대원 HP·전멸 처리 및 다음 전투 라운드 | 피해/패배 상태가 탐험 상태에 반영되지 않음, 재도전 즉시 종료 |
| R04 | P1 | 중앙 시계의 NPC 행동 처리와 종료 시점 | NPC가 행동 없이 게이지만 소모, 전투 종료 이후 시간 과금 |
| R05 | P1 | 실제 보스 화면 진입 및 라이브 전투 이벤트 연결 | 공유 전투가 시작돼도 계획한 동시 전투 화면으로 이어지지 않음 |
| R06 | P1 | 일반·히든 보스의 기존 재화 풀 복원 | 기존 보스 재화 보상 누락 |
| R07 | P1 | 보스 드롭 출처를 실제 가방 아이템으로 변환 | 히든 BASE/HIDDEN·차원침략자 스킬석 드롭이 실제 지급되지 않음 |
| R08 | P1 | 보스 처치 정산의 원자성과 오류 전파 | 실패 시 일부 보상 잔류 및 재시도 중복 가능 |
| R09 | P2 | 지원 스킬 조건식의 타 탐험대 참조 | 다른 탐험대의 낮은 HP 때문에 내 스킬 분기가 바뀜 |

P0부터 해결하되, R01을 고쳤다고 나머지 기능이 정상이라고 판단하면 안 된다. 지금은 저장 실패에 가려져 있던 후속 결함이 R01 수정 후 드러날 수 있다.

---

## 1. 검토·검증 증거와 한계

### 1.1 실제 실행한 기존 회귀

저장소 루트에서 다음 명령을 실행했다.

```powershell
python -B tools/msw/tests/exploration/shared_boss_incremental_regression.py -v
```

검토 주 실행 결과: **27 tests / 56.293초 / OK / Python exit 0**.

이 파일은 Lua 5.4 호스트 하네스로 실제 authored mLua 메서드 본문을 실행한다. MSW Maker 타입 검사·게시 서버·실계정 저장·실제 화면 검증이 아니다. 테스트 중에는 빈 `snapshots`, 최소 런타임, 가짜 전투 진행기, 가짜 NPC 행동 함수 등을 사용한다. 이런 대체 자체가 잘못은 아니지만, 대체된 경계의 통합 결함은 탐지할 수 없다.

특히 다음을 완료 증거로 오해하면 안 된다.

- 체크포인트 테스트의 메모리 복사/재주입 성공 ≠ 실제 JSON 직렬화 및 복원 성공.
- 가짜 `SupportAdvanceNpcPartyStep` 호출 횟수 성공 ≠ 실제 명령의 게이지 소비 및 행동 성공.
- `AppendReplayCues` 직접 호출 성공 ≠ 서버→클라이언트 전송 및 실제 화면 진입 성공.
- `skillBooksOnly` 출처 표식이 배열에 추가됨 ≠ 아이템이 `MaterializeCombatRewards`를 지나 가방에 들어감.
- 원본 계획에 열거된 수용 조건 ≠ 해당 조건의 검증 완료. 원본의 체크리스트 수를 실행된 테스트 수로 보고하지 않는다.

### 1.2 제한 재현에서 관찰한 결과

기존 제품/테스트 파일은 고치지 않고 OS 임시 경로에서 좁은 재현을 실행했다. 전투 피해 시점·네이티브 포트 등은 명시적으로 대체했으며, 문제의 시계/명령/생명주기/복사 메서드는 실제 본문을 사용했다.

| 재현 | 실제 관찰 | 정상 기대 |
|---|---|---|
| 7번째 50ms 스텝에서 마지막 보스 사망, `AdvanceAuthority(run,1000)` | `combatTick=7`, `elapsedTicks=1`, `subTickMs=0` | `elapsedTicks=0`, `subTickMs=350`; 종료 후 650ms를 탐험 시간으로 더하지 않음 |
| 준비 게이지 100인 NPC를 직접 행동 처리 | 행동 1회, `turn=1`, 게이지 0 | 대조군 정상 |
| 같은 NPC를 `ResolveExternalRoutes`로 처리 | 행동 0회, `turn=0`, 게이지 0, `externalActionCount=1`, `stopReason=SIMULATION_ERROR` | 행동 1회와 정확히 1회 소비, 실패라면 오류 전파 및 원복 |
| 공유 전투에서 파티 유닛 전멸 후 `SweepDeadParties` | 파티 `ACTIVE`, 노드 `B1` 유지, 기존 `hpBp=7300` 유지, 부상 `NONE`, `lastCombatDefeat` 없음 | 실제 피해 반영 후 기존 보스 패배 처리 및 안전한 이탈/재참여 제한 |
| `currentTick=limitTick=2400`인 라운드 종료 후 재참여 | 참여 성공·`combatSerial=2`이나 첫 진행에서 다시 `IDLE`, 활성 슬롯 0 | 새 라운드에 정상적인 120초 한도; HP와 누적 기여도는 보존 |
| 실제 순환 객체를 `CopyJsonSafe`/`CopyValue`로 복사 | Lua stack overflow | 순환 없는 저장 DTO 생성 및 손실 없는 복구 |
| 내 파티 전원 정상 HP, 중립 파티만 저체력 | `ALLY_BELOW_65` 판정이 false→true로 바뀜 | 중립 파티 추가 전후 내 스킬 분기가 동일 |
| 차원 보스 정산의 기존 실패 주입 지점에서 실패 후 재시도 | 실패 후 결정 1·XP 100이 남고, 재시도 후 결정 2 | 실패 후 변화 0; 재시도 성공 후 결정 총 1 |

마지막 행은 제품에 있는 `sharedBossFailSettlement` **실패 주입 분기**를 사용한 원자성 검증이다. 실제 게시 환경에서 그 플래그가 평상시에 켜진다거나 동일 장애가 발생했다고 주장하는 증거는 아니다. 별도로 실제 반환값 경로에서 `MaterializeBossRewards` 실패가 무시되는 것도 코드로 확인했다.

주 검토 임시 증거 파일:

```text
%TEMP%\de-boss-review-20260924-prime-tests.txt
%TEMP%\de-boss-review-20260924-prime-probe.py
%TEMP%\de-boss-review-20260924-prime-lifecycle-v2.py
```

임시 파일은 재현 보조 자료일 뿐 영구 계약이 아니다. 다음 에이전트는 아래 테스트 요구를 정식 회귀 테스트로 옮겨야 한다. 생명주기 재현 첫 시도는 큐 출력 포트의 fixture 의존성이 빠져 중단됐고, 해당 포트를 명시한 v2에서 위 결과를 확인했다. 첫 시도의 fixture 오류를 제품 결함으로 세지 않는다.

### 1.3 이번에 하지 않은 것

MSW Maker 실행, 실제 플레이 화면 관찰, 게시 환경 저장/재접속, 실제 크레딧 계측, 전체 프로젝트 회귀 실행은 하지 않았다. 아래에서 실제 호출 경로 누락과 호스트 재현으로 확정한 내용과, 수정 후 반드시 수행해야 할 Maker 수용 검증을 구분한다.

---

## 2. R01 — 순환참조를 제거하고 실제 저장·복구 경계를 연결한다

### 2.1 코드 근거와 실패 경로

- `RootDesk/MyDesk/Exploration/Domain/SharedBossEncounterDomainLogic.mlua:188–203` — `BindRuntime`이 각 유닛에 `contributionLedger`와 `bossThreatUnit` 객체를 직접 넣는다. 보스 유닛에도 `unit.bossThreatUnit = encounter.bossUnit`을 넣으므로 **보스가 자기 자신을 참조**한다.
- 같은 파일 `946–975` — `BuildCheckpoint`/`RestoreCheckpoint` 보조 함수는 있으나, `RootDesk/MyDesk`의 제품 호출자 검색에서 정의 외 실제 저장 경계 연결을 찾지 못했다.
- `RootDesk/MyDesk/Exploration/Domain/ManualExplorationCommandDomainLogic.mlua:325–335` — 일반 명령은 Run을 `_AsyncSnapshotLogic:CopyValue`로 복사한다.
- `RootDesk/MyDesk/Exploration/State/PlayerRunStateComponent.mlua:135–148` — `MANUAL_COMMAND` 저장 시 `CopyJsonSafe`를 호출한다.
- `RootDesk/MyDesk/Shared/Common/MasterDataValueLogic.mlua:4–12,16–57` — 두 복사 함수는 자식 테이블을 재귀 복사하며 순환을 처리하지 않는다.
- `RootDesk/MyDesk/Exploration/State/PlayerRunStateComponent.mlua:670–705` — `OnUpdate`가 `GetData()` 결과를 직접 진행시킨 뒤 정수 틱 변화가 있으면 `ReplaceData`에서 JSONEncode한다. 이 경계도 공유 런타임의 특별한 직렬화/재결합을 사용하지 않는다.

`참여 → BindRuntime → 명령 복사 또는 EncodeData/JSONEncode`가 문제의 실제 연결이다. 복사 함수가 스택 오버플로를 내는 것만 바꾸는 것으로는 충분하지 않다. JSON은 메모리 객체의 동일성도 보존하지 않으므로, 보스 유닛과 원장 참조를 복구하지 않으면 저장 후 서로 다른 복사본을 수정하게 된다.

### 2.2 수정 지시

1. **공유 보스의 영속 상태를 비순환 DTO로 명확히 정의한다.** 보스 실체는 `runtime.units` 안의 한 유닛으로 보관하고, 별도 상태에는 `bossUnitId` 등 식별자만 둔다. 기여도 원장도 encounter당 하나만 영속화한다. 유닛→보스 객체, 유닛→공유 원장 객체, 함수/네이티브 핸들을 저장 DTO에 넣지 않는다.
2. `bossInstanceId`, `combatId` 또는 round serial, 참가/재참가 식별자, 슬롯, 유닛별 HP·MP·행동·상태, 투사체·지연 효과, RNG 상태/소비 위치, 다음 스텝, 시간 잔여분, 기여도 원장, 보상 영수증, 이벤트 순서를 포함한다. “순환 부분을 전부 버리기”로 해결하지 않는다.
3. 실제 전투 중 객체 참조가 필요하다면 **명시적인 전투 실행 컨텍스트**에서만 재결합한다. 저장/복사 가능한 Run 상태와 실행 중 참조 그래프를 분리한다. 새 컨텍스트 인자나 식별자 조회가 필요한 호출자는 한 번에 갱신한다. 영속 상태를 반환한 직후에는 다시 순환 그래프가 섞여 있지 않아야 한다.
4. `BuildCheckpoint`는 입력 객체를 잠시 수정해서 참조를 지웠다가 되돌리는 구현 대신, 입력을 변경하지 않는 순수 투영으로 만든다. 복사 도중 예외가 나면 원본 유닛의 참조가 사라지는 방식도 금지한다.
5. `RestoreCheckpoint`에서 schema/rule version, 보스 식별자, 유닛 중복, 참조 유효성, 슬롯/참가자 일치, RNG/틱 범위를 검증한다. 유효하지 않은 새 모드 상태는 명시적 복구 오류로 종료한다. 최소 보스/빈 상태로 대체하거나 legacy 전투로 넘기지 않는다.
6. 다음 **실제 경계**에 동일한 직렬화/복원 계약을 연결한다.
   - 수동 명령 전후의 working copy와 `EncodeData`.
   - `PlayerRunStateComponent.OnUpdate`의 진행·상태 공개.
   - 현재 체크아웃에서 실제 사용 중인 live-auto journal/checkpoint codec.
   - live-auto→manual 인계 및 저장 상태 hydrate.
7. `OnUpdate`가 읽기 캐시를 부분 변경하고, 다른 명령이 이전 `PayloadJson`에서 working copy를 만드는 상태를 없앤다. 현재 전투 상태와 명령 복사의 원본이 일치하도록 aggregate가 최신 작업 상태를 소유해야 한다. **0.35초 진행/처치처럼 정수 틱이 바뀌지 않는 변경도 다음 명령에서 사라지면 안 된다.** 상태 공개, 오류 처리, 명령 복사의 경계를 같은 owner에 둔다.
8. DB 저장과 메모리 상태 공개를 구분한다. 전투 50ms마다 DataStorage 쓰기, 새 세션 잠금/lease, 고빈도 전체 계정 저장을 추가하지 않는다. 기존 UoW/저널/체크포인트의 승인된 내구성 경계를 재사용한다. 현재 진행 중인 DB 크레딧 최적화 코드를 과거 버전으로 되돌리지 않는다.

### 2.3 금지하는 우회

`pcall` 후 빈 Run 저장, global copier에서 순환 자식 무조건 누락, 보스 전투 저장 자체 비활성화, 항상 처음부터 재전투, 재접속 시 보스 HP 복구/보상 재계산, 매 프레임 저장, 새 계정/session lease 도입은 허용하지 않는다.

### 2.4 필수 회귀

- **S01**: 실제 공유 보스 참여 상태를 실제 저장 변환→JSONEncode→JSONDecode→복원 경계로 통과시킨다. `BuildCheckpoint`만 직접 호출하는 것으로 대체하지 않는다.
- **S02**: 7.35초 시점의 HP·MP·시전·투사체·지속 효과·RNG가 저장 전후 동일하고, 이후 결과가 미중단 진행과 동일하다.
- **S03**: 복원 후 보스 피해·어그로·기여도 변경이 모두 같은 보스/같은 원장에 반영된다. 복사본 원장을 갱신하는 상태가 없어야 한다.
- **S04**: 0.35초 진행 후 가방 명령/다른 정상 명령을 처리해도 HP·RNG·subTickMs가 되돌아가지 않는다.
- **S05**: 잘못된 새 모드 체크포인트는 명시적 오류, legacy Run은 기존 호환 경로. 양쪽 모두 중복 보상 없음.
- **S06**: 첫 참여 저장 실패·진행 저장 실패의 원복을 검증한다. 전투 스텝 수와 DB write 수가 비례해 증가하지 않는지도 저장 포트 카운터로 검사한다.

---

## 3. R02 — 공유 전투에 실제 보스 사양과 스킬을 사용한다

### 3.1 코드 근거

- `SharedBossEncounterDomainLogic.EnsureRuntime:205–243`은 몬스터를 `id`, `monsterId`, `boss`, `maxHp`, `hp`, **`attack=10`** 정도만 가진 테이블로 만든다.
- `TryJoinFromLegacy:510–542`의 MAIN 분기 `517–521`에는 실제 `monsterId` 설정이 없다. `EnsureEncounter:50–65`에서 `bossInstanceId`가 대체값이 된다.
- 기존 정상 경로 `PlayerRunStateSupportLogic.SupportBuildManualCombatEncounter:843–929`와 `AutoExplorationCombatLogic:158–224`는 `BuildDungeonCombatEncounter`, 보스 tier, 난도/변이/영구 HP 적용을 거친다.
- `HeadlessCombatUnitTargetLogic.ResolveMonsterBookLoadout:202–231`은 `spec.bookSkillId`로 몬스터 스킬 북을 읽는다. 현재 임시 사양에는 이 필드가 없다.

따라서 공유 보스에는 실제 카탈로그 스킬·기본 공격 사양·방어/저항/마법 등 필요한 사양이 전달되지 않는다. MAIN은 실제 몬스터 식별자까지 잃는다. 이는 밸런스 선호 차이가 아니라 입력 데이터가 다른 전투다.

### 3.2 수정 지시

1. 기존 수동/자동 전투에서 사용하는 **정식 encounter 생성 경로를 공유 전투의 최초 생성에도 사용**한다. 도메인 코드가 UI/PlayerRunStateComponent를 호출하게 만들지 말고, 공통으로 필요한 기존 builder 경계를 재사용하거나 최소 추출한다.
2. 입력에는 Run에 고정된 던전·등급·테마·변이 난도·보스 종류·실제 monsterId·강화 tier·침식 여부를 넣는다. 카탈로그의 전투 사양을 일부 수치로 다시 조립하지 않는다.
3. `bossInstanceId`는 Run의 보스 실체 식별자, `monsterId`는 콘텐츠 식별자로 분리한다. 동일 문자열을 편의상 혼용하지 않는다.
4. `bookSkillId`, basic attack/attack type, 공격·마법·방어·저항, HP, 공격 범위/시전 사양 및 실제 유닛 builder가 사용하는 스킬 필드를 빠짐없이 전달한다. 이미 있는 스킬 선택 정책은 변경하지 않는다.
5. 최초 생성 시에만 정식 보스 사양을 만들고, 난입은 기존 보스 유닛에 파티만 추가한다. 두 번째/세 번째 참가 때 보스 재생성·HP 리셋·tier 배율 재적용·RNG 재초기화가 일어나면 안 된다.
6. 저장된 보스 HP는 정식 maxHP와 일관되게 적용한다. 기존 값을 다른 축척으로 반복 환산하지 않는다.
7. 초기화 실패/유효하지 않은 사양에서 `MinimalRuntime`으로 성공 처리하는 생산 경로를 제거한다. 오류를 반환하고 참여/게이지/자원 변경을 원복한다. 최소 테스트 객체가 필요하면 테스트 fixture로만 둔다.

### 3.3 필수 회귀

- **B01**: MAIN 일반/강화, HIDDEN, DIMENSIONAL 각각에서 실제 생성한 보스 스펙을 정식 카탈로그 출력과 비교한다. 임시 `attack=10` 확인만으로 끝내지 않는다.
- **B02**: 서로 다른 실제 보스 정의 2개 이상에서 서로 다른 authored 몬스터 스킬이 실제 실행/큐로 나타난다.
- **B03**: 같은 보스에 3파티가 순차 참여해도 보스 객체 1개, 보스 사양 생성 1회, RNG 연속, HP 연속.
- **B04**: 초기화 실패 시 참여 전과 영속 상태가 같고, 최소 런타임/일반 개인 전투로 넘어가지 않는다.

---

## 4. R03 — 대원 상태, 전멸, 라운드 재도전을 기존 탐험 규칙에 연결한다

### 4.1 코드 근거 및 재현

- `EnsureRuntime:211` 및 `AppendPartyUnits:266–314`은 `party.snapshots`를 직접 사용한다. 현재 HP를 담는 기존 `ExplorationPartyHpDomainLogic.BuildCombatSnapshots` 경로를 사용하지 않는다.
- `SharedBossEncounterDomainLogic.SweepDeadParties:926–944`은 전멸 시 `DetachParty(...,"DEFEATED",false)`만 호출한다.
- `DetachParty:544–583`와 `EndRound:585–626`에는 기존 파티 HP 결과 반영 및 정상 패배 전이가 연결되어 있지 않다.
- `EndRound`는 `runtime.currentTick`/`limitTick`을 다음 라운드에 맞게 새로 설정하지 않는다. `TryJoin`에서 serial은 증가하지만 기존 runtime을 재사용한다. 실제 제한 재현에서 2400틱 종료 후 재참여가 다음 진행 즉시 다시 종료됐다.
- 기존 재사용 지점: `ExplorationPartyHpDomainLogic.BuildCombatSnapshots:346–364`, `ApplyBattleResult:423 이후`; `ExplorationCombatDefeatDomainLogic.ApplyPlayerRegularCombatDefeat`/`ApplyRegularCombatDefeat`; 기존 보스 패배 호출은 `ManualExplorationBossDomainLogic:651–665`.

### 4.2 참여 시 상태

1. 참여 파티의 현재 `memberHpBp`, HP 효과, 부상 및 기존 전투 스냅샷 정책을 이용해 전투 입력을 만든다. `party.snapshots`를 새 전투의 건강한 초기 상태로 간주하지 않는다.
2. 전투 식별자와 캐릭터 식별자를 분리한다. 전투 `unitId`를 재참여에 맞춰 유일하게 바꾸더라도, 결과를 어느 대원의 `memberHpBp`에 반영할지 알 수 있도록 canonical character/member mapping을 유지한다.
3. 먼저 필요한 입력/유닛을 검증하고, 성공한 경우에만 슬롯·파티 상태·유닛 목록을 커밋한다. 실패 후 반쯤 등록된 참가자나 슬롯이 남지 않아야 한다.
4. 난입 유닛은 실제 현재 전투 틱으로 생성한다. 보스와 기존 참가자의 상태/행동/HP/RNG는 그대로 둔다.

### 4.3 전멸/정상 종료 시 상태

1. 유닛 제거 전에 해당 participation의 실제 HP·MP 및 필요한 결과를 추출한다. 기존 HP 도메인에 맞는 결과 형식으로 적용한다.
2. 전멸은 기존 보스 패배 정책에 위임한다. 플레이어와 NPC에 맞는 기존 패배 함수, 부상·30% 회복 규칙·밀려남·패배 영수증·재참여 제한을 사용한다. 새 패배 공식을 만들지 않는다.
3. 전투에서 밀려났지만 던전에 남아 있는 경우와 던전에서 완전히 나간 경우를 분리한다. 전자는 누적 기여도를 유지하고, 후자는 보상 자격을 박탈한다.
4. 탈락 파티의 진행 중 공격/투사체/지연 효과를 정리한다. 그 파티가 제거된 뒤 공격하거나 같은 시뮬레이션 루프에서 무상 재참가하면 안 된다.
5. 다른 참가자가 남으면 같은 보스 전투가 계속된다. 한 파티의 탈락을 전체 보스전 종료로 전송하지 않는다.
6. 전투를 이긴 생존 파티의 실제 피해도 탐험 HP에 반영한다. “패배 때만 HP 처리”하지 않는다.

### 4.4 라운드 수명

- 보스 인스턴스 수명에 속하는 것: 보스 잔여 HP, 유효한 누적 기여도, 인스턴스 식별자, 이미 확정한 보상 영수증.
- 라운드 수명에 속하는 것: 전투 serial/ID, 참가 roster, 현재 시전/타깃, 해당 라운드의 시간 한도, 유령 효과를 만들 수 있는 투사체/지연 작업, 위협 계산 초기화.

마지막 참가자가 떠나거나 120초 제한으로 라운드가 종료되면 위 둘을 분리해 처리한다. **누적 전투 틱과 RNG는 보존하고, 새 라운드 시작 시 절대 종료 틱을 새로 설정하는 방식으로 수정한다.** 예를 들어 누적 `currentTick=2400`에서 새 라운드를 열면 `roundStartTick=2400`, `roundEndTick=4800`이 된다. 실제 스텝 길이·120초 한도는 기존 정식 상수를 사용하고 숫자 2400을 여러 파일에 복제하지 않는다.

`AdvanceBattleToBody`가 `state.maxTicks`로 진행 상한을 제한하므로 encounter의 `limitTick`만 늘리지 말고, **runtime의 실제 진행 상한과 다음 처리 틱까지 같은 절대 종료 기준**으로 맞춘다. `nextTickToProcess=currentTick+1`에서 정상 진행되게 하고 `terminal/winner/endTick` 같은 라운드 종료 표식은 새 라운드 계약에 맞게 정리한다. 새 roundStart/End와 serial을 체크포인트에도 기록한다.

늦은 난입은 **현재 라운드**의 한도를 연장하지 않는다. 같은 라운드 난입이나 저장 복구에서 seed를 다시 뽑지 않고, 다음 라운드도 이전 RNG 상태에서 이어간다. 이전 `currentTick=2400, limitTick=2400`을 그대로 새 라운드에 넣거나, 시간 제한을 없애서 회피하지 않는다.

### 4.5 필수 회귀

- **L01**: 현재 HP 73% 대원의 참여 시 실제 전투 HP가 73% 기준이며, 부상/지속 효과 정책이 보존된다.
- **L02**: 한 파티 전멸 후 실제 HP 반영·기존 패배 영수증·부상/회복/밀려남이 1회 발생한다. 다른 두 파티는 계속 싸운다.
- **L03**: 보스 승리 후 참가 파티의 HP가 전투 결과와 같다.
- **L04**: 전멸→던전 내 재도전은 원장 유지, 던전 완전 이탈은 자격 박탈. 같은 루프 자동 재참가 금지.
- **L05**: 120초 한도 종료→재도전에서 누적 틱/RNG를 유지한 정상 새 라운드가 시작된다. runtime 진행 상한과 roundEndTick이 일치하며, 첫 스텝에 다시 끝나지 않는다. 새 라운드 중 저장/복구도 같은 결과다.
- **L06**: 110초에 난입한 파티 때문에 종료가 230초로 미뤄지지 않는다.
- **L07**: 마지막 참가자 이탈 후 보스 HP 유지, 떠난 파티의 투사체/지속 효과 피해 없음, 이동 게이지는 다음 정상 틱부터 재개.

---

## 5. R04 — 중앙 시계와 외부 NPC 행동의 실제 연결을 고친다

### 5.1 확인된 결함 A: 게이지 선차감 후 실제 명령에서 다시 준비

실제 경로:

```text
SharedBossClockSupportLogic.ResolveExternalRoutes:61–68
  actionGauge -= ready
  → ManualExplorationSimulationDomainLogic.SupportAdvanceNpcPartyStep
  → ManualExplorationCommandDomainLogic.ApplyCommand
  → SupportApplyCommandCore:365–379
  → PrepareActionGauge:520–558
```

이미 ready=100이던 NPC를 시계가 0으로 만든다. 명령 본문은 다시 게이지가 찰 때까지 준비하려 한다. 그러나 `run.clock.drive=true`에서는 `AdvanceDungeonTick:470–472`가 외부 진행을 deferred 처리하므로 게이지가 차지 않는다. 실제 재현은 행동 0회·게이지 0·SIMULATION_ERROR였다. `ResolveExternalRoutes`는 이 실패 반환값도 무시한다.

### 5.2 확인된 결함 B: 마지막 전투 종료 후에도 요청 시간을 모두 소비

`AdvanceAuthority:88–133`은 시작 시 활성 전투를 확인하지만, while 루프의 매 진행 후 마지막 전투가 끝났는지 확인해 중단하지 않는다. 350ms 처치에 1000ms를 넣으면 남은 650ms까지 정수 던전 틱과 외부 행동에 사용한다.

### 5.3 수정 지시 — 행동

1. 실제 NPC 명령의 게이지 소비 책임은 기존 명령 경계 한 곳에 둔다. **`ResolveExternalRoutes`의 실 NPC 분기 선차감을 제거**한다. fixture 전용 route와 제품 NPC 경로의 규칙을 섞지 않는다.
2. 준비된 후보를 기존 actor selection 규칙과 동일하게 수집/정렬한다. gauge 내림차순→mobility 내림차순→stable partyId 순서를 지킨다. `partyOrder` 순회가 곧 행동 우선순위라는 가정을 없앤다.
3. `IsGaugeFrozen`, 진행 중 활동/전투/선택, 이미 보스에 참여한 상태를 공통 후보 필터에 적용한다. 다른 활동을 덮어쓰거나 플레이어 명령을 AI가 대신 생성하지 않는다.
4. 중앙 시계 안에서 ready가 아닌 명령은 **시간을 빨리 감는 PrepareActionGauge 루프에 들어가지 않게 한다.** 서버 시계 소유 모드에서는 비변경 대기/명시적 not-ready 결과를 반환하고, 기존 입력 구동 모드의 빠른 진행은 그대로 둔다.
5. `SupportAdvanceNpcPartyStep`, 환경 갱신, 침략자 진행, 보스 정산의 오류를 받으면 호출자까지 전파한다. `externalActionCount`를 먼저 증가시켜 실패한 행동을 성공처럼 기록하지 않는다.
6. 한 번의 중앙 틱에서 이미 ready인 행동들을 처리할 때, 성공한 행동 수와 게이지 소비가 정확히 일치하도록 한다. 실행 예산을 두면 미처리 큐를 보존한다. 외부 NPC 처리에서 별도의 동기 완주 루프를 재귀 호출해 같은 Run 시계를 중첩 진행하지 않는다.
7. 배치 auto, live auto, 수동 OnUpdate는 동일한 중앙 advancement 계약을 사용하게 한다. 자동 진입 테스트는 `ResolveSharedAutoBoss`를 직접 부르는 것이 아니라 **실제 노드 진입→BOSS_SESSION_WAITING→다음 auto step** 경로를 통과해야 한다. 지금 helper가 존재한다는 이유만으로 이 경로가 연결됐다고 판단하지 않는다.

### 5.4 수정 지시 — 시간

1. 각 50ms 스텝에서 예정된 폐쇄→전투 효과/피해→사망/처치 확정→정수 경계→외부 행동 순서를 유지한다.
2. 모든 보스가 같은 Run wall-time 증분을 공유한다. 두 보스가 20초 싸워도 던전 시간은 20틱이다.
3. **그 스텝에서 마지막 활성 전투가 끝나면 정확한 종료 subTick까지 반영하고 루프를 멈춘다.** 이후 비활성 구간을 다음 전투의 debt로 남겨 자동 소모하지 않는다. 다만 활성 전투에 대한 실행 예산 부족으로 생긴 debt는 버리지 않는다.
4. 정수 경계 전에 처치한 경우와 경계 바로 위에서 폐쇄가 먼저 성립하는 경우를 분리한다. 종료 시각보다 뒤의 외부 AI 행동을 끼워 넣지 않는다.
5. 진행 반환값에 실제 소비 시간/활성 여부/실패를 표현해 OnUpdate·자동 caller가 결과를 일관되게 처리하게 한다. 실패한 스텝은 HP·RNG·시간·외부 행동을 반쯤 커밋하지 않는다.
6. 프레임 delta의 소수 밀리초도 누적해 장시간 FPS 차이로 시간이 체계적으로 누락되지 않도록 한다. 이는 중앙 시계 계약을 완성하기 위한 검증 항목이며, 이번 검토의 별도 재현 결함 수에는 포함하지 않는다.

### 5.5 필수 회귀

- **T01**: 실제 NPC step+실제 명령 본문으로 게이지100→행동1회→게이지0. 가짜 NPC 함수의 호출 횟수로 대체 금지.
- **T02**: 실패한 명령의 게이지·turn·노드·자원·trace가 비변경이고 오류가 반환된다.
- **T03**: ready 순서가 partyOrder와 다를 때에도 gauge/mobility/id 순서로 입장 슬롯이 정해진다.
- **T04**: frozen/pending인 NPC 및 플레이어를 잘못 자동 처리하지 않는다.
- **T05**: 350ms 마지막 보스 사망 +1000ms 요청 → 던전0틱/sub350ms, 종료 후 외부 행동0.
- **T06**: 20.35초 종료 →20틱/sub350ms. 20초의 두 보스 병행→20틱.
- **T07**: 큰 delta를 나눈 실행과 한 번에 실행한 결과가 동일하고, 활성 상태 catch-up debt는 보존된다.
- **T08**: 폐쇄와 막타가 같은 정수 경계면 원본 계약대로 폐쇄 우선.
- **T09**: 실제 auto 노드 입장과 수동 인계 중 combatId·RNG·시계가 중복 진행되지 않는다.

---

## 6. R05 — 실제 라이브 보스 화면과 서버 이벤트를 연결한다

### 6.1 코드 근거

- `ManualExplorationNodeDomainLogic:123–168,321–335`: 새 모드의 세 보스 종류 모두 참여 후 `pendingNodeBattle=nil`, `BOSS_SESSION_WAITING`을 반환한다.
- `PlayerRunStateSupportLogic:118–120`은 waiting을 기존 `AdvanceUntilStop`로 보내며, `SupportHandleManualCombatReplay:664–665`는 REPLAY/RIVAL_REPLAY가 아니면 replay 없이 반환한다.
- `PlayerRunStateComponent.OnUpdate:670–690`은 전투를 진행하고 상태를 갱신하지만 live chunk를 보내는 호출은 없다.
- `CombatReplayDirectorLogic.AppendReplayCues:188–207`는 정의되어 있지만 `RootDesk/MyDesk` 제품 검색에서 호출자가 없다.
- `ExpeditionCombatSessionOrchestratorLogic:40–63,118–175`에는 기존 replay 시작/완료 경로만 있다.

따라서 “클라이언트 보조 함수를 추가했다”와 “사용자가 실제 공유 전투를 보게 된다” 사이의 연결이 빠져 있다. 저장 실패를 고쳐도 이 문제는 자동으로 해결되지 않는다.

### 6.2 서버→화면 계약

다음은 **새로 완성해야 하는 논리 계약**이며, 현재 이미 존재하는 API 이름이라는 뜻이 아니다.

```text
BossLiveSnapshot
  runId, bossInstanceId, combatId/roundSerial, streamSchemaVersion
  serverCombatTick, state, bossHp/maxHp, targetPartyId
  participants[slotId, partyId/publicId, participationId, ownParty flag]
  units[unitId, member mapping, hp/mp, cell, presentation data]
  snapshotSequence, terminal

BossLiveDelta
  runId, bossInstanceId, combatId/roundSerial
  firstSequence, lastSequence, serverCombatTick
  participant changes, authoritative cues, hp/contribution/target projection
  terminal, committed outcome/receipt identity when applicable
```

1. 새 모드 입장 성공 시 최초 snapshot과 라이브 전투 화면 진입 결과를 만든다. 기존 개인 전투용 PREPARING→START_COMBAT→RunBattle을 우회해 한 번만 즉시 참여시킨다. 기존 모드와 일반전은 유지한다.
2. `PlayerRunStateSupportLogic`/application/projector에서 새 보스 전투 결과를 표현하고, 네트워크 bridge의 실제 응답·이벤트 경로로 클라이언트에 전달한다. 수동 `AdvanceUntilStop`가 새 보스전을 동기 완주하려 하지 않게 중앙 시계 계약과 맞춘다.
3. OnUpdate/auto advancement가 성공적으로 공개한 상태에서 새 cue만 추출해 전송한다. 기본 묶음 간격은 원본 계획의 250ms를 기준으로 하되 처치/탈락/종료의 중요한 상태는 누락하지 않는다. 전송 주기는 전투 시간의 권한이 아니다.
4. 이를 DB write나 고빈도 전체 계정 load RPC로 구현하지 않는다. 필요한 것은 현재 Run의 메모리 상태 delta와 제한된 재동기화다.
5. 클라이언트에서 최초 시작만 `StartReplay`로 처리하고, 같은 combatId의 다음 메시지는 `AppendReplayCues`로 실제 연결한다. 매 chunk마다 intro/Start를 다시 실행하지 않는다.
6. `AppendReplayCues`는 combatId 검사·연속 sequence 검사·중복 제거·gap 감지를 수행한다. 지금처럼 번호가 있으면 seen만 체크하고 무조건 뒤에 붙이는 것으로 끝내지 않는다. 다른 보스/옛 라운드 이벤트는 섞지 않는다.
7. gap/재접속/화면 복귀는 최신 snapshot으로 복원한다. 오래된 큐를 재생해 보상·승패를 다시 계산하지 않는다.
8. 마지막 chunk가 아직 안 온 상태는 WAITING_FOR_CHUNK다. 참가자 한 파티 탈락은 해당 파티 제거/사용자 화면 전환일 뿐, 다른 참가자의 전투에 전체 END를 만들지 않는다. 최종 END는 해당 combatId에서 한 번이다.
9. 플레이어가 다른 화면에 있어도 서버 전투는 계속된다. 클라이언트 배속·일시정지·스킵·ACK는 서버 진행량에 영향을 주지 않는다.

### 6.3 난입 큐와 화면 유닛

- `EnsureRuntime`의 기존 runtime 분기는 `AppendPartyUnits(encounter,party,encounter.runtime)`을 호출한다. `AppendPartyUnits:308–310`은 `runtimeOverride==nil`일 때만 SPAWN을 내보내므로, 이 매개변수 의미를 정리해 **정상 난입에서 새 유닛 SPAWN이 빠지지 않게** 한다.
- 3슬롯×3대원+보스 1개를 실제 표시하고, actor/HP/MP/이름의 매핑 키를 `participationId/unitId`로 분리한다. 오른쪽/하단 파티가 첫 파티의 HP 라벨을 재사용하지 않게 검사한다.
- 슬롯 재사용 때 누적 spawn count로 존재하지 않는 avatar 번호를 찾지 않게 한다. 떠난 participation의 연결·effect·actor를 정리하고 새 participation을 빈 슬롯에 붙인다.
- `PlacementCombatPresenterLogic.Spawn:711–737`의 임시 anchor와 `Render:400–413`의 cell 좌표가 별도로 경쟁하지 않게 한다. 판정 cell→표시 좌표를 하나의 변환으로 통일한다.
- UI 자산이 부족하면 해당 UI builder로 생성/확장한다. 원시 UI JSON 직접 수정이나 억지 컴포넌트 생성은 금지한다.
- 매 전투 전체 cue 수 1024 한도 때문에 중요한 피해/사망/종료가 빠지지 않게 delta 보관·전송·압축의 경계를 명확히 한다. 단순 무제한 누적 또는 오래된 critical cue 삭제로 해결하지 않는다.

### 6.4 필수 회귀와 Maker 수용

- **V01**: 실제 수동 보스 노드 입장 응답을 클라이언트가 받아 공유 전투 화면을 여는 경로를 테스트한다. replay 객체 직접 주입만으로 PASS 금지.
- **V02**: 전투 중 2·3번째 파티 난입, 10개 유닛 표시, 기존 유닛 위치/HP/RNG 유지, 새 SPAWN의 틱/식별자 정확.
- **V03**: 중복 chunk, 순서 뒤바뀜, sequence gap, 옛 combatId 메시지에서 중복 actor/잘못된 종료 없음.
- **V04**: 빈 구간은 기다리고 실제 END만 종료. 마지막 전투 결과와 서버 보상 영수증 일치.
- **V05**: 슬롯 비우기→재사용, 플레이어가 오른쪽/하단인 경우, 개인 탈락 후 타 파티 전투 지속.
- **V06**: 가방·다른 화면·일반전 리플레이 중에도 외부 보스 시간이 진행되고, 복귀 시 최신 상태 동기화.
- **V07**: 실제 Maker 일반 Navigate 경로에서 MAIN/HIDDEN/DIMENSIONAL 각각 검증. 모델/GUI/네이티브 오류 로그와 전투 상태를 함께 확인한다. Host PASS와 별도로 보고한다.

---

## 7. R06 — 일반·히든 보스의 기존 재화 보상을 복구한다

### 7.1 코드 근거

- `SharedBossEncounterDomainLogic.FinalizeDefeat:774–901`은 차원결정, XP, drop source, 공통 장비 materializer 등을 처리하지만 MAIN/HIDDEN의 기존 재화 bundle을 분배하지 않는다.
- 기존 MAIN 재화 풀은 `ManualExplorationBossDomainLogic.SupportDistributeSharedBossItemPool:682–710`에서 `BuildSharedBossResourceBundle` 및 최대 나머지법으로 나눈다.
- 기존 HIDDEN 재화는 같은 파일 `239–244`에서 `BuildHiddenBossResourceBundle` 및 `AddRecoveredResources`로 지급한다.
- 새 모드 위임 경로는 기존 처리 전에 빠져나가므로, legacy 처리를 그대로 남겨두는 것만으로 새 모드 보상이 생기지 않는다.

### 7.2 수정 지시

1. 기존 bundle builder를 재사용하되 기존 legacy 정산 전체를 다시 호출하지 않는다. 한 처치에서 두 정산기를 실행하면 이중 지급 위험이 있다.
2. MAIN은 기존 마나석 종류별 전역 수량을 만든 뒤 강화 배율을 **한 번** 적용하고, 적격 파티들에게 최대 나머지법으로 배분한다.
3. HIDDEN은 기존 hidden 자원 bundle의 입력과 종류·수량을 유지한다. 원본 계획에서 공유 풀로 정한 항목은 전역 풀을 먼저 만들고 나누며, 모든 파티에 기존 독식 수량을 각각 주지 않는다.
4. DIMENSIONAL은 차원결정 **전체 합계 1개**와 허용된 전리품/XP만 처리한다. MAIN 마나석 풀이나 일반 장비 보상을 잘못 붙이지 않는다.
5. 기존 MAIN/HIDDEN 정산이 설정하던 `resourceScore`, 희귀 자원 집계 및 HIDDEN의 `hiddenBossReward`·장비/스킬석 보너스도 현재 원본 정책과 대조해 누락 없이 처리한다. 점수용 집계와 실제 가방/자원 지급을 구분하며, 이미 반영된 값을 중복 더하지 않는다. 보너스는 기존 최고값/Run 1회 정책을 유지한다.
6. `settlementReceipt`에 bundle 원본, tier 배율, 적격자와 배분 결과를 기록한다. 가방/자원 반영은 R08의 같은 원자적 커밋에 포함한다.
7. 자격 판정은 표시용 basis point 반올림 전 기여도다. 9.999%를 10.00% 표시 때문에 자격자로 만들지 않는다. 부적격·던전 이탈자를 제외한 뒤 분배 가중치를 정규화한다.
8. 기존 `lastBossTier`/`bossContributionBp`는 필요 시 표시 호환값으로만 유지한다. 보스별 영수증을 지우고 마지막 한 값을 모든 보상의 원천으로 삼지 않는다.

### 7.3 필수 회귀

- **G01**: MAIN 일반/강화 및 HIDDEN 솔로 보상의 종류·전역 총량과 점수/보너스 집계가 기존 계약과 동일하다.
- **G02**: MAIN/HIDDEN 3파티 분배 합계가 각 전역 풀과 정확히 같음. 동률 순서도 결정적.
- **G03**: 10% 미만·던전 이탈자 제외, 전투에서만 밀려난 던전 잔류자는 원본 자격 규칙 유지.
- **G04**: MAIN/HIDDEN/DIMENSIONAL을 같은 Run에서 순서를 바꿔 잡아도 각각의 보상 영수증이 보존됨.
- **G05**: 차원결정 총합은 항상 1, MAIN만 중앙 게이트를 열고 침식의 별도 상태는 보존.

---

## 8. R07 — 출처 표식을 실제 authored 드롭으로 만들어 가방에 넣는다

### 8.1 코드 근거

- `SharedBossEncounterDomainLogic.RecordSharedDropSources:750–772`의 HIDDEN+BASE 및 DIMENSIONAL BASE/skillBooksOnly 출처 구분은 유지할 부분이다.
- `ClaimSharedDropItems:483–508`은 실제 item 정의 대신 `{monsterId,dropContext,skillBooksOnly,battleKey,quantity=1,chanceBp}` 같은 출처용 테이블을 배분한다. 실제 드롭 entry 순회·아이템 종류/템플릿·수량 roll이 없다.
- `ManualProgressionCargoSupportLogic.AppendAuthoredMonsterDropsForBattle:424–450`은 첫 출처의 첫 entry 확률만 보고 위 테이블을 items에 넣으며, 가방 반영 전에 claimed 표식을 쓴다.
- 같은 파일 `MaterializeCombatRewards:486–500`은 `item.kind`가 EQUIPMENT/SKILL_STONE/MATERIAL 등의 실제 타입인 것만 받는다. 위 테이블은 kind가 없어 여기서 제외된다.
- 기존 정상 authored loop `454–480`에는 각 entry의 등급 제한·확률·수량·templateId·kind·skillId·dropKey 생성이 있다.

### 8.2 수정할 처리 순서

```text
처치에 고정된 boss/context 목록
 → context별 모든 authored entry 열거
 → 등급·skillBooksOnly 필터
 → 적격 파티별 기존 개인 확률 계산
 → 기여도 가중 평균으로 전역 확률 하나 계산
 → boss/context/entry별 결정적 roll 한 번
 → authored 수량 roll 한 번
 → 적격 파티별 정수 배분
 → 실제 Inventory/Cargo item DTO 생성
 → 가방 반영 + claim 영수증을 같은 커밋으로 확정
```

1. `dropSources[1]`과 `entries[1]`만 보는 코드를 없앤다. HIDDEN의 HIDDEN/BASE 양쪽, 각 context의 모든 유효 entry를 처리한다.
2. `minGradeOrder`, 실제 `chanceBp`, `minQuantity/maxQuantity`, item kind/template, 스킬석 식별자, 기존 변이·희귀도·보스 tier 보정 규칙을 기존 builder/정책으로 적용한다. CSV를 바꿔 테스트를 통과시키지 않는다.
3. 각 적격 파티의 솔로 유효 확률을 구한 뒤, 적격 기여도로 정규화한 가중 평균을 사용한다. 여러 파티가 참여했다고 확률을 합산하거나 각 파티에서 같은 전역 drop을 다시 roll하지 않는다.
4. 난수 키는 Run/보스 인스턴스/context/entry를 안정적으로 구분한다. 전투 RNG의 진행을 보상 조회가 소비하게 하지 말고 기존 결정적 보상 roll 정책을 사용한다. 저장/재호출 시 roll 결과를 다시 뽑지 않는다.
5. 생성한 item은 기존 가방 materializer가 받는 실제 형식이어야 한다. 최소 `kind`, `templateId`, `quantity`, 유일한 `dropKey`, 스킬석인 경우 기존 `skillId` 등을 포함한다. 출처 표식은 이 아이템의 부가 정보이지 아이템 자체가 아니다.
6. DIMENSIONAL의 `skillBooksOnly`는 현재 authored 데이터의 스킬석 종류 필터로 적용한다. 설명상의 “스킬북”과 현재 저장 타입을 임의로 새 타입으로 나누지 않는다.
7. 실제 아이템이 성공적으로 반영되기 **전에** `sharedBossDropClaimed`를 확정하지 않는다. 가방 공간 부족·materializer 오류는 기존 가방/overflow 정책을 따르고 R08의 원복 범위에 포함한다.
8. 공통 보스 장비의 Run당 1회 키와 보스별 authored 고유 드롭의 키를 분리한다. 공통 장비를 이미 받았다는 이유로 다음 히든/차원 보스의 별도 드롭·XP를 막지 않는다.
9. pity/최종 정산은 확정된 실제 영수증을 읽게 한다. 이 검토에서 모든 pity 경로의 별도 결함을 확정한 것은 아니지만, 드롭 경로 변경의 필수 회귀 범위다.

### 8.3 필수 회귀

- **D01**: 확률 100%인 실제 정의를 가진 hidden BASE와 HIDDEN entry가 모두 실제 `carriedItems`/가방 결과에 존재한다.
- **D02**: 0% entry는 안 나오고, 뒤쪽 entry만 유효한 경우 그 entry가 처리된다. 첫 entry만 검사하는 회귀 방지.
- **D03**: minGradeOrder와 min/maxQuantity가 유지되고, 실제 item DTO가 `MaterializeCombatRewards` 필터를 통과한다.
- **D04**: DIMENSIONAL에서 실제 스킬석이 들어오고, 허용되지 않은 일반 아이템은 들어오지 않는다.
- **D05**: 1파티와 같은 조건의 3파티에서 전역 roll은 1회이며, solo와 가중 평균 계약이 맞는다. 서로 다른 확률을 가진 파티 조합도 검사한다.
- **D06**: 동일 처치/가방 재조회/재접속/최종 정산 반복에서 아이템·pity·결정이 늘지 않는다.
- **D07**: 가방 반영 실패 후 claimed 표식이 남지 않고 재시도로 정상 1회 수령한다.

---

## 9. R08 — 처치 정산 전체를 한 번에 확정하고 오류를 전파한다

### 9.1 코드 근거와 해석

`FinalizeDefeat:794–855`는 보스/environment, 차원결정, 파티 자격, XP, 장비 등을 바꾼 뒤 실패 분기와 영수증 생성을 처리한다. `852–855`에서 `MaterializeBossRewards` 반환값을 사용하지 않는다. `860–886`의 실패 원복은 일부 필드만 되돌린다. `AdvanceActiveCombats:903–924`도 하위 진행/정산 결과를 호출자에게 제대로 전달하지 않는다.

실패 주입 재현에서는 결정과 XP가 실패 후 남았고 재시도 때 결정이 추가됐다. 이 결과로 게시 장애 빈도를 추정하지 않는다. 확인된 것은 **지금의 원복 구현으로는 실패 전 상태를 보장할 수 없으며, 실제 materializer 오류도 성공 경로에 섞일 수 있다**는 점이다.

### 9.2 수정 지시

1. `FinalizeDefeat`는 실제 보스 HP=0과 유효한 처치 원인을 먼저 검사한다. 단순 호출만으로 살아 있는 보스를 HP0으로 만들고 보상을 확정하지 않는다. 테스트도 정상 처치 상태를 준비해야 한다.
2. `bossInstanceId + 처치 식별자`로 이미 확정된 영수증을 확인한다. 이미 확정됐으면 저장된 결과를 반환하고 아무 것도 추가 지급하지 않는다.
3. **계산/검증 단계와 공개 단계**를 나눈다. R06 자원, R07 아이템, XP, 공통 장비, 기여도, 보스/게이트 상태, 슬롯 해제 및 파티 HP 처리를 detached draft에서 수행한다.
4. 모든 하위 결과의 `ok/code`를 검사한다. 실패 시 draft를 버리고 원본에는 아무 변화도 남기지 않는다. 기존 UoW rollback과 호환되어야 한다.
5. 영수증과 보상 적용 결과를 같은 aggregate 커밋에 넣는다. 이후에만 클라이언트의 종료/보상 메시지를 공개한다. “보상은 반영했지만 receipt는 아직 없는” 공개 상태를 만들지 않는다.
6. 현재 테스트용 실패 분기를 유지한다면 실제 커밋 직전에만 실패를 주입하게 하고, 부분 필드 수동 원복으로 통과시키지 않는다. 실제 materializer 실패·저장 실패도 같은 계약을 통과해야 한다.
7. `AdvanceActiveCombats`→`AdvanceAuthority`→OnUpdate/auto caller로 실패를 명시적으로 전파한다. 오류를 처치 성공, TIMEOUT 승패, 또는 정상 대기로 숨기지 않는다.
8. 실패 시 시간/RNG/피해까지 재시도 기준을 일관되게 둔다. 동일 처치 이벤트를 다시 처리할 때 이미 적용한 결정·아이템·XP가 중복되지 않고, 이전 스텝 상태가 반쯤 남지 않아야 한다.
9. 별도 분산 트랜잭션/계정 lease를 신설하지 않는다. 이 기능의 참가자는 한 Run 안의 파티 스냅샷이므로 현재 aggregate 및 기존 저장 UoW 안에서 해결한다.

### 9.3 필수 회귀

- **A01**: 결정 적용 직전/직후, XP 직후, 장비 materializer 실패, 가방 실패, 최종 저장 실패를 각각 주입한다. 실패 전후 정규화한 **전체 영속 상태**가 같아야 한다.
- **A02**: 실패 후 성공 재시도에서 결정 총1, XP 한 번, 아이템 한 번, applied key/receipt 한 번. 세 번째 동일 요청은 변화0.
- **A03**: `bossRewardEligible`, `lastBossTier`, `bossEngaged`, recoveredResources, XP 원장, 가방, 공통 장비 key, 슬롯, 게이트/보스 flag까지 검사한다. `bossContributionBp`만 비교하지 않는다.
- **A04**: 저장 복구 후 같은 처치 이벤트 재전달에도 동일 영수증을 반환한다.
- **A05**: HP>0 정산 요청은 비변경 오류. 하위 오류가 clock/application까지 전달되고 성공 END/보상창을 보내지 않는다.

---

## 10. R09 — 지원 스킬의 조건식도 같은 탐험대만 본다

### 10.1 코드 근거

- `HeadlessCombatUnitTargetLogic.HasAllyBelow:552–560`은 alive와 team만 검사한다.
- `HeadlessCombatEffectLogic.ApplyProjectileKindEffects:442–450`의 `ALLY_BELOW_65`가 전체 PARTY 팀으로 이 함수를 호출한다.
- authored `CombatEffectData.csv`의 `mage_support`는 해당 조건에 따라 치유/보호막 또는 피해 분기를 고른다. 공유 전투의 모든 탐험대는 같은 PARTY team을 사용하지만 서로 아군이 아니다.

대상 선택이 나중에 같은 파티로 제한돼도, **어떤 스킬 효과를 쓸지 결정하는 조건식**이 중립 파티를 보므로 여전히 오류다. 내 파티가 모두 건강한데 다른 파티가 저체력이라는 이유로 내 마법사가 보스 공격 대신 지원 분기를 선택할 수 있다.

### 10.2 수정 지시

1. 조건 판정에 `source` 또는 `sourcePartyId`를 전달하고, shared mode에서는 `SharedBossCombatPolicyLogic.IsAlly`와 같은 관계 판정을 적용한다.
2. 기존 non-shared 모드에는 기존 team 기반 동작을 유지한다. 단지 모든 보스전의 PARTY를 다른 team 문자열로 바꾸어 문제를 우회하지 않는다.
3. `HasAllyBelow`의 실제 호출자를 모두 찾아 새 인자를 전달한다. 필요하면 source-aware helper를 별도로 만들되 두 함수의 책임을 명확히 한다.
4. true 분기의 대상 선택/치유/보호막도 같은 관계 규칙인지 해당 경로 안에서 확인한다. 이 수정을 이유로 무관한 전투 시스템 전체 리팩터링을 하지 않는다.

### 10.3 필수 회귀

- **C01**: 내 파티 전원100%, 중립 파티10% → 내 파티 단독일 때와 같은 피해 분기.
- **C02**: 내 파티 대원만10% → 정상 치유/보호막 분기, 수혜자는 내 파티만.
- **C03**: 중립 파티 추가/삭제가 내 조건식 결과를 바꾸지 않음.
- **C04**: 일반 몬스터전/기존 탐험대전의 조건식과 스킬 동작 유지.

---

## 11. 구현 순서와 파일 소유권

### 11.1 권장 순서

1. **재현 테스트부터 추가**: R01 복사/직렬화, R04 실제 NPC 명령, R03 전멸/다음 라운드, R07 실제 가방 지급을 우선 red로 만든다. 현재 기대값을 낮춰 green으로 만드는 방식은 금지한다.
2. **R01 저장 가능한 상태/컨텍스트 계약 확정**: 보스 runtime·원장·참가자·영수증의 정식 상태 구조를 먼저 정한다.
3. **R02 정식 보스 입력 + R03 생명주기**: 첫 전투와 난입/탈락/재도전을 완성한다.
4. **R04 중앙 시계/실제 행동**: 위 상태로 실제 명령/NPC/환경이 진행되게 한다. R09 관계 조건 수정은 이 단계와 독립적으로 검증할 수 있다.
5. **R06·R07 보상 계획 생성 → R08 원자적 확정**: 계산기를 완성한 뒤 실제 저장 실패까지 정산 계약을 연결한다.
6. **R05 네트워크·표시**: 서버 상태 구조를 기준으로 snapshot/delta와 화면을 연결한다. 저장 문제를 숨기는 가짜 전투 화면부터 만들지 않는다.
7. **실제 시작→처치→가방→저장→재개 통합 회귀**, 이후 Maker 사용자 경로 검증.

### 11.2 여러 에이전트로 나누는 경우

`SharedBossEncounterDomainLogic.mlua`는 R01/R02/R03/R06/R07/R08이 공유한다. 여러 에이전트가 같은 파일을 동시에 고치면 안 된다. **한 통합 담당자가 이 파일을 소유**하고, 다른 에이전트는 테스트나 별도 UI/정책 파일을 담당하게 한다. schema/함수 결과 계약을 먼저 동결하고 변경 사항을 통합 담당자에게 전달한다.

현재 작업 트리에는 DB/아키텍처/운영 UI 관련 다른 변경이 있었다. 특히 `ManualExplorationApplicationLogic`, `LiveAutoExplorationApplicationLogic`, `ManualProgressionCargoSupportLogic`, network bridge, checkpoint/storage 코드의 미커밋 변경을 존중한다. `git checkout --`, reset, clean, 전체 파일의 예전 버전 덮어쓰기를 사용하지 않는다.

### 11.3 하지 않을 일

- 제품 전체 재설계, unrelated OOP/style 지적, CSV 보스 약화/보상 증량으로 결함 은폐.
- 라이브 공유 보스를 다른 실계정 간 매칭 서비스로 확장.
- 계정 잠금·session lease·TTL·재시도 브로커 신설.
- 매50ms/매chunk 내구성 저장, 고빈도 전체 계정 조회.
- 실제 엔진 실패를 MinimalRuntime/개인전/가짜 승패로 대체.
- 무단 Git commit/push/게시, 기존 증거·다른 작업 덮어쓰기.

---

## 12. 테스트 작성 위치·실행·완료 판정

### 12.1 새 테스트 구성 제안

아래 파일명은 **작성 제안이며 현재 존재/통과했다고 주장하는 목록이 아니다.** 기존 테스트 구조에 맞춰 같은 범위를 기존 파일에 추가해도 된다. 함수명과 케이스 ID는 결과 보고에서 추적 가능해야 한다.

```text
 tools/msw/tests/exploration/shared_boss_runtime_persistence_regression.py  S01–S06
 tools/msw/tests/exploration/shared_boss_catalog_lifecycle_regression.py    B01–B04, L01–L07
 tools/msw/tests/exploration/shared_boss_clock_integration_regression.py    T01–T09
 tools/msw/tests/exploration/shared_boss_reward_integration_regression.py   G01–G05, D01–D07, A01–A05
 tools/msw/tests/exploration/shared_boss_live_replay_regression.py          V01–V06
 tools/msw/tests/exploration/shared_boss_party_condition_regression.py      C01–C04
```

중요한 테스트 경계는 다음과 같다.

| 대상 | 실제 본문으로 사용해야 하는 경계 | 대체 가능한 경계 |
|---|---|---|
| 저장 | Run 복사/저장 변환/복원 및 실제 shared runtime | 네이티브 DataStorage 응답 |
| NPC | ResolveExternalRoutes, NPC step, ApplyCommand, PrepareActionGauge | 고정된 AI 선택 입력, 외부 네이티브 포트 |
| 보스 입력 | 정식 카탈로그 encounter builder, 유닛/스킬 생성 | 테스트용 data source. 결과 사양을 임시 boss로 대체 금지 |
| 드롭 | entry 처리→실제 item DTO→MaterializeCombatRewards→가방 | 결정적 RNG 값, 네이티브 저장 성공/실패 |
| 정산 | 전체 draft→commit/rollback→재호출 | 오류 주입 포트 |
| 화면 연결 | 입장 응답→bridge/projector→live replay 경로 | 네이티브 GUI 객체는 host 한계 내에서 대체, Maker 검증 별도 |

### 12.2 실행 기준

먼저 현재 기존 파일을 그대로 실행해 출발점을 기록한다.

```powershell
python -B tools/msw/tests/exploration/shared_boss_incremental_regression.py -v
```

새 파일 작성 후 각각 직접 실행한다. 예:

```powershell
python -B tools/msw/tests/exploration/shared_boss_runtime_persistence_regression.py -v
python -B tools/msw/tests/exploration/shared_boss_clock_integration_regression.py -v
python -B tools/msw/tests/exploration/shared_boss_reward_integration_regression.py -v
```

공유 엔진/저장/UI 변경의 영향에 따라 기존 `hidden_boss_collision_regression.py`, 전투 피해/피드백, 연속 HP·패배, live-auto checkpoint 및 checkpoint decode failure 회귀도 수행한다. 기존 파일명을 현재 체크아웃에서 확인한 뒤 정확한 명령을 보고한다. 이번 검토에서 이 전체 목록을 실행했다고 보고하지 않는다.

### 12.3 완료 승인 조건

다음 모두가 필요하다.

1. R01–R09 각각에 수정 위치와 대응 테스트 결과가 있다. 미완료를 완료로 뭉뚱그리지 않는다.
2. 실제 보스 3종의 입력 사양·참여·현재 HP·패배·다음 라운드·기여도·보상이 연결된다.
3. 실제 JSON round-trip 및 재개가 중단 없는 실행과 같고, 중복 처치/재조회/정산으로 보상이 늘지 않는다.
4. 중앙 시계가 실제 NPC 행동을 처리하고, 350ms/20.35초 종료 및 다중 보스 시간을 정확히 계산한다.
5. 사용자가 정상 입장 경로로 3파티 공유 전투 화면을 보고, 난입/탈락/재접속이 유지된다.
6. 일반전/기존 탐험대전/legacy Run 호환이 유지된다.
7. 저장 포트 계측과 가능한 환경 검증에서 불필요한 write 증가가 없다. 크레딧 절감 비율은 측정 없이 주장하지 않는다.
8. Maker 검증이 불가능했다면 **Host 검증 완료 / Maker 미검증**으로 분리해 보고한다. 이 경우 사용자 경로까지 검증 완료라는 최종 승인을 내리지 않는다.

### 12.4 다음 에이전트의 최종 보고 형식

```text
기준 HEAD 및 시작 작업 트리
R01–R09: 수정 / 검증 / 미완료 / 변경 불필요(근거)
수정한 파일·핵심 함수
정확한 테스트 명령·실행 수·PASS/FAIL·첫 실패/재시도 구분
실제 entry→battle→reward→save→resume 연결 검증 결과
Maker 검증 여부와 실제 관찰
저장 호출 수/크레딧 검증 여부
미해결 사항과 이유
Git commit/push/게시 및 다른 작업 변경 여부
```

---

## 부록 A. 다른 에이전트에게 전달할 실행 지시

아래 내용을 이 문서와 함께 전달한다.

> `DungeonExplorers_Unified_Boss_Combat_Review_Repair_Plan_20260924.md`의 R01–R09를 구현하라. 원본 계획 `Docs/plan/DungeonExplorers_Unified_Boss_Combat_Plan_20260923.md`와 현재 AGENTS.md를 먼저 읽고, 현재 HEAD·작업 트리를 확인하라. 이 리뷰의 줄 번호는 2026-09-24 작업 트리 기준이므로 함수명과 실제 호출자를 재확인하라.
>
> 저장 순환참조(R01)부터 고치고, 정식 카탈로그 보스·현재 대원 HP·정상 패배/라운드·실제 NPC 시계·재화/아이템·정산 원자성·실시간 화면을 실제 호출 경로로 연결하라. R09의 조건식 중립 파티 참조도 수정하라. 기존 27개 helper 회귀 PASS만으로 완료 처리하지 말고, 이 문서의 S/B/L/T/V/G/D/A/C 검증을 정식 회귀에 추가하라.
>
> 제품/테스트 수정은 이 계획을 구현하는 범위에서 수행하되, 다른 에이전트의 DB 크레딧 최적화·아키텍처 작업을 되돌리거나 덮어쓰지 마라. 일반전/탐험대전/legacy Run은 유지하고, CSV 밸런스 변경·MinimalRuntime 우회·개인전 대체·새 계정 lease·매50ms DB 저장은 금지한다. Git commit/push/게시는 하지 마라.
>
> 구현과 host 검증을 끝낸 뒤 실제 Maker 정상 진입 경로 검증을 수행하라. 환경상 수행하지 못한 검증은 정확히 남기고, 전체 완료라고 보고하지 마라. 최종 보고는 본 문서 §12.4 형식을 따른다.


## 부록 B. 핵심 파일 전체 경로

본문에서 함수명/파일명으로 축약한 주요 대상은 다음과 같다. 문서의 줄 번호보다 현재 함수 본문·호출자가 우선이다.

```text
RootDesk/MyDesk/Exploration/Domain/SharedBossEncounterDomainLogic.mlua
RootDesk/MyDesk/Exploration/Domain/SharedBossClockSupportLogic.mlua
RootDesk/MyDesk/Exploration/Domain/ManualExplorationBossDomainLogic.mlua
RootDesk/MyDesk/Exploration/Domain/ManualExplorationNodeDomainLogic.mlua
RootDesk/MyDesk/Exploration/Domain/ManualExplorationRunDomainLogic.mlua
RootDesk/MyDesk/Exploration/Domain/ManualExplorationCommandDomainLogic.mlua
RootDesk/MyDesk/Exploration/Domain/ManualExplorationSimulationDomainLogic.mlua
RootDesk/MyDesk/Exploration/Domain/ManualProgressionCargoSupportLogic.mlua
RootDesk/MyDesk/Exploration/Domain/ExplorationPartyHpDomainLogic.mlua
RootDesk/MyDesk/Exploration/Domain/ExplorationCombatDefeatDomainLogic.mlua
RootDesk/MyDesk/Exploration/State/PlayerRunStateComponent.mlua
RootDesk/MyDesk/Exploration/State/PlayerRunStateSupportLogic.mlua
RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationCombatLogic.mlua
RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationSimulationLogic.mlua
RootDesk/MyDesk/Exploration/Application/ManualExplorationApplicationLogic.mlua
RootDesk/MyDesk/Exploration/Application/LiveAutoExplorationApplicationLogic.mlua
RootDesk/MyDesk/Combat/HeadlessCombatLogic.mlua
RootDesk/MyDesk/Combat/Domain/SharedBossCombatPolicyLogic.mlua
RootDesk/MyDesk/Combat/Domain/HeadlessCombatUnitTargetLogic.mlua
RootDesk/MyDesk/Combat/Domain/HeadlessCombatEffectLogic.mlua
RootDesk/MyDesk/Combat/Catalog/DungeonCombatCatalogLogic.mlua
RootDesk/MyDesk/Data/Catalogs/CombatEffectData.csv
RootDesk/MyDesk/Data/Catalogs/CombatSkillData.csv
RootDesk/MyDesk/Replay/CombatReplayDirectorLogic.mlua
RootDesk/MyDesk/Replay/PlacementCombatPresenterLogic.mlua
RootDesk/MyDesk/Expedition/Presentation/ExpeditionCombatSessionOrchestratorLogic.mlua
RootDesk/MyDesk/Shared/Common/MasterDataValueLogic.mlua
RootDesk/MyDesk/Shared/Storage/AsyncSnapshotLogic.mlua
RootDesk/MyDesk/Shared/Storage/ExplorationJournalStorageLogic.mlua
RootDesk/MyDesk/Shared/Storage/LiveExplorationCheckpointStorageLogic.mlua
```

이 목록은 수정 허용을 무제한으로 넓히는 목록이 아니다. 특히 공통 copier·저장 정책·CSV는 보스 결함의 원인을 확인하는 근거 경로이며, 필요 없는 전역 변경은 금지한다. 실제 수정 파일은 각 R 과제에 필요한 최소 범위로 한정한다.
