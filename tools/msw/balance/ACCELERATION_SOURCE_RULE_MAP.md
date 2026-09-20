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
