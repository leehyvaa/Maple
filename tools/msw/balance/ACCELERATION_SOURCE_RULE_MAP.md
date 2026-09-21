# 가속 경로의 원본 규칙·전이 경계

기준 입력은 `runs/baseline_inputs`, snapshot ID
`327805e6ac4bfc6880ee0a4663e366b085dc5ce623b43d19102b654eba7aae62`이다.
아래 mLua 경로는 그 스냅샷의 `RootDesk/MyDesk/` 아래 상대 경로다.
이 문서는 운영 제품을 변경하지 않으며 현재 제품 최신본과 스냅샷을 혼동하지 않는다.

## 전투 전후 단일 소유권

`Exploration/Auto/Domain/AutoExplorationCombatLogic.mlua:ResolveAutoMonsterBattle`
98–185행은 실제 적 종류, seed, 변이, 영속 보스 HP, 대원별 연속 HP와 기습 조건을 구성한다.
137–140행의 encounter 생성에도 같은 battleSeed를 사용한다. 임의 고정 적에 다른 seed만 넣은
민감도 실험을 자연 적 출현 분포라고 표시하지 않는다.

185행의 `HeadlessCombatLogic:RunBattle`만 provider가 대체한다. 그 뒤 원본 186–238행이
대원 HP, 처치 사실, 현재 실행의 드롭, 테마 효과, 보스/노드 결과, 운반 보상을 순서대로 적용한다.
bank에는 이미 지급된 계정의 PendingJobs·Resources·영수증을 저장해 이식하지 않는다.
표본 반환값은 즉시 분리 복사하며 원본 후속 처리의 drop presentation 변경이 bank에 역으로 들어가지 않는다.

`Exploration/Auto/Domain/AutoExplorationEncounterLogic.mlua:194`의 상대 소대 전투도 같은
`RunBattle` 진입점을 사용한다. `Exploration/State/PlayerRunStateSupportLogic.mlua:710`에는
수동 전투 진입점이 있지만 가속 계정 루프가 수동 조작을 지원한다는 뜻은 아니다.
같은 파일 664행의 `InitializeBattleState`는 준비 화면 상태이며 실제 전투를 1회 계산한 것으로 집계하지 않는다.
공유 보스 세션 등 별도 전투 규칙은 전체 `RunBattle` 적중 수로 지원/검증됐다고 간주하지 않는다.

## 정확 캐시와 원본 난수·싱글턴

`Combat/HeadlessCombatLogic.mlua:45–92,160–182`는 전투별 상태를 초기화하고 원본 틱 루프를 실행한다.
전투 RNG는 seed로 만드는 상태이며 `Combat/Domain/HeadlessCombatResultLogic.mlua:123–135`에서
갱신한다. `BattleInstallation`은 별도로 외부 `math.random`/`math.randomseed` 호출도 관측한다.
외부 소비가 있는 결과는 현재 정확 캐시 재사용 대상이 아니다.

입력 snapshot, encounter와 source fingerprint 전체를 키에 포함한다. 정확 키는 seed도 포함하고,
분포 셀은 개별 seed만 제외한다. XP·표시명·ID를 임의 제거하거나 HP를 평균/구간으로 바꾸지 않는다.
이 보수적 초기 키는 재사용률을 낮출 수 있으며, 부분 동등 클래스의 인증은 후속 작업이다.

반환 결과만 복사하지 않는다. `battle_oracle.py`의 `SINGLETON_STATE_SCHEMA_V1`이 열거하는 원본
HeadlessCombat·Action·Result·DamageResolution·PlacementGrid·RuntimeCatalog·SpatialCatalog·
DefinitionRepository 상태를 수집하고 복원한다. v2 저장 형식은 정적 카탈로그/격자의 내용 해시를
보관하고 원본 loader로 재구성한 값과 대조하여 중복 테이블 저장을 줄인다. 누락·타입 오류·복원 불가·관측하지 않은 외부 난수
소비가 있으면 결과를 주입하지 않는다. `budgetOk=true` 같은 성공 상수로 보충하지 않는다.

## 실제 설치 지점

원본 호스트의 `_prepare_account_components`는 컴포넌트 연결 중 전투 logic을 다시 로드한다.
따라서 앞선 `_restore_authored_scheduler` 직후에만 wrapper를 설치하면 나중에 사라진다.
가속 어댑터는 계정 컴포넌트 원본 준비가 끝난 뒤 설치하며 종료 시 scoped patch를 복원한다.

## 탐험·시간·정산

기존 `runtime_adapter.py:execute_expedition`은 실제 dispatch, live, ClaimAuto, ACK를 실행하고
13개 계정 도메인의 완전한 corpus를 검사한다. 출전 비용, 운반 손실, 장비 인스턴스 생성,
성장·일일·리그 전이를 전투 bank가 대신 처리하지 않는다.

`Exploration/Application/LiveAutoExplorationApplicationLogic.mlua:Advance` 556–580행은
원본 `SimulateFrozenSnapshotStep`, 진행 감시, 운반 보상 정리와 완료 경계를 포함한다.
별도 메모리 드라이버는 이 경계를 우선 재사용해야 한다. 단순 batch simulation 호출만으로
live와 같은 접속 마감/ACK/시각을 보장했다고 주장하지 않는다.

같은 파일 `Execute` 584–703행의 중복 action, 버전, pending battle, nextStepUtcMs, ACK,
CLAIMABLE 전이는 보존 대상이다. `Shared/Storage/ExplorationCheckpointStorageLogic.mlua:SaveEncoded`
25행은 저장용 GUID를 소비하므로 저장 경량화가 그 뒤 아이템 ID/난수에 주는 영향을 별도로 대조한다.

`fast_expedition.py:balanceLightRebase`는 매 접속 window에 현재 PendingJobs를 다시 읽고
이전 window가 확정한 AUTO job의 identity/version/checkpoint와 대조한다. 독립 SCOUT/
치료/승급의 READY 갱신은 최신 aggregate에 남긴다. 최초 window의 `balanceLightData`를
재사용하여 원본의 `GET_LIFECYCLE` 결과를 덮는 방식은 허용하지 않는다.

## 치료 확정과 응답 projection의 분리

`Facility/Application/FacilityJobApplicationLogic.mlua:307–340`의 `StartLifecycleJob`은
338–339행에서 `FinalizeUnitOfWork`를 실행한 뒤 340행에서 `SnapshotResult`를 호출한다.
같은 파일 22–26행의 응답 구성은 DB manager의 원본 `BuildClientSnapshotJson`에 의존한다.
따라서 응답 구성 실패를 저장 전 실패로 해석하거나 같은 치료를 자동 재실행하면 안 된다.

분석 호스트의 `domain_actions.py`는 이 경계에 도달하기 전에 기존 prototype에서 누락된
`BuildClientSnapshotJson`, `BuildExpeditionHeader`와 PlayerCore의 원본 getter를 선택 설치한다.
원본 치료 규칙, 이미 생성된 instance, 저장된 작업, 실패 계정의 unknown 상태를 대체하지 않는다.
자연 입력에서 일반 대기 치료 비용은 0이었으며 `instantGoldCost`는 별도 즉시 완료 견적이다.
새 회귀는 만료 1ms 전 거부, 정확한 만료 시각의 READY 확정, 수령 및 중복 방지를 원본과 대조한다.
7일 공개 원장에 READY delta가 없다는 사실은 별도로 남기며, 수령 성공에서 그 delta를 만들어내지 않는다.

## 보물상자 원본 의존성

`RuntimeAdapter._live_dependency_patch`는 원본 scheduler restore 이후 missing global만 확인해
`TreasureChestUnlockSupportLogic`과 `TreasureChestRewardCatalogLogic`을 frozen source loader로 연결한다.
전자는 `ResolveMiniGame → ParseUnlockArgument → TreasureChestDomainLogic.ResolveUnlock` 경로이고,
후자는 같은 도메인의 `GetReward` 요청에서 원본 `TreasureChestRewardData`를 검증·조회한다.
지원 클래스만 연결하면 실제 보상 지급 때 카탈로그 누락이 남으므로 두 진입을 각각 검증한다.
원본 데이터 오류를 기본 보상으로 대체하지 않으며 기존 global/table도 덮어쓰지 않는다.
직접 원본 메서드 회귀의 synthetic 입력은 자연 30일의 보물상자 처리 증거와 구분한다.

## 원문 변환 캐시와 실행 상태의 분리

`source_recipe_cache.py`는 고정 `tools/msw/mlua_test_harness.py`의 정확한 두 regex 경계만
대상으로 한다. 메서드 목록과 복합 대입 변환 후 문자열은 원본 loader와 완전히 같은 값이어야 한다.
검증된 source SHA와 실제 nested assignment code object가 일치하지 않으면 원본으로 계산한다.
새 파일 원문도 계속 읽으므로 같은 메서드 이름의 변경 내용을 오래된 캐시로 대체하지 않는다.

실제 source loader가 수행하는 Lua 객체/`_T` 생성, property/method `lua.eval`, `_reload`,
선택된 메서드 필터링은 그대로 둔다. 카탈로그·컴포넌트·전투·계정·RNG·GUID 상태를 캐시하지 않는다.
`runtime.source_recipe_cache=false`는 최적화 전 경로를 대조하기 위한 명시적 해제이다.

## 결과와 계정 장부

`fidelity.model_completed`는 근사 전투에 조건부인 원본 정산 완료를 별도 타입 계약으로 인수한다.
EXACT의 원본 완료 조건은 유지한다. `account_simulator`가 HYBRID/BULK_FAST에서만
이 별도 계약을 사용한다. 후속 원본 성장 성공이 앞선 근사를 EXACT_SOURCE로 바꾸지 않는다.

에너지·비용·승급/치료·계승은 기존 어댑터와 정책 루프를 그대로 사용한다. 원장은 원본 행동의
관측 순변화이며 `NET_PER_ACTION_OBSERVATION_NOT_GROSS_TRANSFER` 구분을 유지한다.
저널/보충 예산·지원 모형 부족·호스트 오류는 정상 CENSORED와 다르게 남긴다.

## 현재 변경 의존성 및 대량 실행

bank는 source snapshot 전체에 종속된다. 입장 비용만 바꾼 overlay라도 현재 구현에서는
관련 없음이 증명된 부분 무효화가 없으므로 이전 bank를 강제로 재사용하지 않는다.
워커 수와 실제 완료 순서 대신 root seed·replica·domain·논리 전투 사건 좌표로 분석 추출을 구분한다.
수집 bank와 읽기 전용 frozen bank를 분리한다.

대량 출력은 계정별 COMMITTED marker와 파일 해시를 사용한다. 완료 계정은 한 번만 집계하며,
중간 미확정 계정은 원래 seed부터 다시 계산한다. native Lua 객체의 중간 체크포인트 복원은 구현하지 않았다.
