# UI·Maker 후속 검증 인계 — 2026-10-03

최신 재검토 기준 HEAD는 `7f4dc6265649182d5e2567f8f63116ce2b3743da`이다. 이전 검토 기준 `27af53795df3ccee6511335512bd764d00d516b1` 뒤의 5개 커밋은 작성자를 이 검토의 성과로 귀속하지 않는다. 항목별 미커밋 여부는 해당 항목 작성 시점의 기록이며 통합 전 현재 diff를 다시 확인한다. 본 문서는 코드 정적 검토 결과이며 Maker 빌드·플레이·로그·화면 조작은 실행하지 않았다.

**Champions 정책 후속:** 대기열에만 있는 참가자와 이미 생성된 `PREP` 경기는 구분한다. `PREP` 생성 후 60초 수락 마감이 고정 단계 종료를 넘으면, 다음 시즌 요청에서 단계 전환·보상 확정·`EXPIRED` 처리가 자동 편성보다 먼저 실행되어 미완료 경기가 남을 수 있다. 현 GDD의 1분 자동 편성은 고정 단계 종료와 수락 경기 마감의 우선순위를 정하지 않았다. 종료 전 완주할 수 없는 경기의 생성을 차단할지, 수락된 경기 정산까지 단계를 보존할지 정책 결정을 기다린다. 이는 확정 구현 오류로 집계하지 않으며 순서 한 줄만 바꾸는 수정을 권하지 않는다. 제품 코드 변경 0건, 런타임 **NOT_RUN**.

## 1. 운영자 작업 ID와 응답 누락

- **대상:** `Operator/UI/OperatorAssetActionUILogic.mlua`의 `PrepareActionId`·`RecordResult`, `OperatorPlayerManagementUILogic.mlua`의 `RequestCommit`·`OnCommit`, `OperatorWorkspaceUILogic.mlua` 결과 처리, `Operator/Application/OperatorOperationLogic.mlua`의 `Commit`. 관련 fixture `tools/msw/tests/storage/operator_operation_inbox_regression.py`는 현재 HEAD에 포함됐다.
- **확인:** 같은 종류·대상에서 성공한 뒤에도 `CurrentActionId`가 남아 새 회수 작업이 기존 ID를 재사용할 수 있다. `CommitRequestId`는 일치하는 응답 전까지 남아 응답 누락 시 관문을 막는다. 일부 결과 처리자는 자체 요청 ID가 없으면 전역 `CurrentActionId`로 대체한다. 서버의 HEAD BIND 패치는 영속 바인딩과 미리보기 ID를 확인하지만 클라이언트의 결과 소유권을 해결하지 않는다. 보상 우편·복구의 전체 경로는 아직 검증되지 않았다.
- **후속 재현·완료:** 회수 A 성공 후 B를 준비하고 A 응답을 늦게 보내며, 미응답 commit 중 화면 이동도 시험한다. B는 새 ID를 가져야 하고 A 결과가 B 화면을 바꾸지 않아야 한다. 불확실 결과에 새 ID로 변경 작업을 자동 재제출하지 않는다(`Docs/Operations/LiveOps_Console.md`). 읽기 전용 상태 조회·복구를 정하고 세 작업의 응답·영수증을 개별 Maker 검사로 확인한다.

## 2. 유료 던전 이벤트 선택·복구

- **대상:** `RootDesk/MyDesk/Data/Catalogs/EventChoiceData.csv`, `Exploration/Auto/Domain/AutoExplorationSimulationLogic.mlua`의 `EVENT_PRESENTATION`, `Exploration/Domain/ManualExplorationActivityDomainLogic.mlua`의 `ResolveEventActivity`, `Exploration/Presentation/ManualExplorationRequestViewPolicyLogic.mlua`, 수동 이벤트 UI.
- **확인:** 원본 CSV의 `costJson` 네 행은 정찰병 보급품 `+10`, 상인 하급 광석 `+10`·`+12`, 행운의 샘 하급 광석 `+5`다. GDD 14는 음수=소비를 규정한다. `DungeonEventLogic`은 이 값을 잔액에 더하므로 현재 양수 비용은 차감이 아니라 **지급**이다. 부호만 단독 수정하면 상인의 두 선택 모두 광석을 요구하고 건너뛰기 선택이 없어 잔액 부족 시 진행이 막힌다. 자동 탐험의 `AUTO` 첫 선택 실패는 `EVENT_FAILED`로 정산까지 전파될 수 있다. 수동 실패 응답은 화면만 다시 그려 비활성 버튼을 즉시 복구하지 않는다. Maker 동작은 미검증이다.
- **후속 재현·완료:** 현재 네 선택의 자원·보급품 증가를 확인한다. 원본 네 비용을 음수로 고치고 파생 데이터셋을 재생성하는 작업은 거절 선택 또는 자동 대안, 수동 UI 복구와 **함께** 수행한다. 수정 뒤 광석 10 미만의 상인과 다른 유료 이벤트에서 수동·자동 진행, 거절·재시도·재진입, 정상 정산과 실제 화면 비용을 검증한다. 이 인계에서는 제품·데이터를 수정하지 않는다.

## 3. 응답이 없는 설정 저장

- **대상:** `RootDesk/MyDesk/Settings/ClientAudioSettingsPersistenceLogic.mlua`, `ClientDisplaySettingsPersistenceLogic.mlua`의 `ScheduleSave`·`RetryLatestSave`·결과 처리, 공유 `GameRequestBridgeSupportLogic.mlua`·`PlayerSaveCoordinatorComponent.mlua`의 요청 수락.
- **확인:** 두 설정 클라이언트는 대응 실패 응답 뒤에만 재시도하며 `PendingSaveRequestId`의 제한 시간이 없다. 응답이 누락되면 추가 로컬 편집 전까지 최신 값의 재시도가 멈춘다. 바쁜 계정 요청은 브리지 콜백이 결과를 보내기 전 거절될 수 있다. 응답이 없어도 서버 저장은 끝났을 수 있으므로 중복 변경을 피하려면 재조회 또는 멱등 요청 계약이 필요하다.
- **후속 재현·완료:** 계정 작업이 큐를 오래 점유할 때 오디오·모션 감소 설정을 바꾸고 응답을 누락시킨다. 추가 편집 없이 재접속해 영속 값과 화면 선택을 비교한다. 제한된 응답 대기와 안전한 재조회·상관관계를 구현한 뒤 성공·명시 실패·응답 누락·재접속을 Maker에서 확인한다.

## 4. Maker 확인이 남은 코드 변경

- **대상:** 현재 HEAD의 `RootDesk/MyDesk/Exploration/Domain/SharedBossEncounterDomainLogic.mlua`의 공유 보스 참가 일련번호·격파 영수증 식별자/형식 변경과 `tools/msw/tests/exploration/shared_boss_defeat_receipt_regression.py`; 현재 HEAD의 `RootDesk/MyDesk/Operator/Application/OperatorOperationLogic.mlua`의 BIND 재생·미리보기 검사 순서 변경과 `tools/msw/tests/storage/operator_operation_inbox_regression.py`.
- **확인:** 정적 코드 검토만 했다. 두 Python 호스트 fixture는 **NOT_RUN**이며 PASS를 주장하지 않는다. Maker 등록·전투·저장 순서·UI 응답·재생도 미검증이다. 해당 검토 코드와 두 fixture는 현재 HEAD에 포함됐다. `OperatorOperationLogic.mlua`의 현재 미커밋 변경은 별도 계정 초기화 WIP이므로 기존 BIND 검토와 구분한다.
- **후속 재현·완료:** 공유 보스 격파·재시도·재참가·두 번째 전투 일련번호에서 참가당 격파 효과 1회를 확인한다. 운영자 회수는 미리보기 만료와 지연 응답 사이 같은 작업 ID의 재시도 및 같은 대상의 새 작업을 검사한다. 통합 후 Maker 빌드·플레이·로그로 영수증과 BIND 일치를 확인하고 테스트 HEAD·증거를 기록한다.

## 5. 퇴장 대기와 늦은 저장 응답

- **대상:** `RootDesk/MyDesk/Player/Application/PlayerBootstrapLogic.mlua`의 `OnUserLeave`, `Shared/Persistence/PlayerSaveCoordinatorComponent.mlua`의 `FlushOnLeave`·`RunSerializedSave`·`WriteAtomicKeysAndWait`·`WriteDirtyAndWait`, `PlayerDBManagerComponent.mlua`의 `LoadAndBootstrap`·`BlockUnsafeSaves`.
- **확인:** 퇴장 시 기존 coordinator에 `Closing`을 설정하고 진행 중인 작업·쓰기를 최대 30초 기다린다. 만료되면 추가 저장 없이 실패를 반환한다. 퇴장 전 시작된 네이티브 쓰기의 늦은 ACK와 account layout 상태는 기존 coordinator 인스턴스에 속한다. 원자 저장의 불확실 응답은 해당 접속의 추가 저장을 차단한다. MSW가 기존 쓰기 완료 전 새 엔티티 로드를 허용하는지, 퇴장 핸들러 반환 후 네이티브 응답이 가능한지는 코드로 알 수 없다. 자체 세션 lease를 추가할 근거는 아니다.
- **후속 재현·완료:** Maker에서 저장 응답을 퇴장 대기 기한 뒤로 지연하고 퇴장·동일 계정 재접속 뒤 옛 응답을 성공/불확실 실패로 각각 전달한다. 새 계정 데이터, 옛·새 엔티티 ID, 영수증, 영속 잔액과 실제 `UserLeaveEvent`·네이티브 응답 순서를 기록한다. Stage3 활성 출정의 보상 0·입장비 미환불·재시뮬레이션 없음이 기대값이다. 플랫폼 중첩이 실제 계약을 깨면 해당 게임 쓰기·영수증 경로를 먼저 특정한다.

## 6. 재접속 시 완료 정산 초안

- **대상:** `RootDesk/MyDesk/Player/Application/PlayerBootstrapLogic.mlua`의 `RecoverEphemeralExplorationOnLogin`, `Exploration/Application/ExplorationSettlementServiceLogic.mlua`의 `ClaimManual`·`ClaimAuto`, `Exploration/State/PlayerRunStateComponent.mlua`의 `PrepareRunClaim`, 공유 `PlayerDBManagerComponent.mlua`의 로그인 훅·준비 상태.
- **확인:** 로그인 훅은 계정 복원 후 `RequestReady` 전에 실행된다. 수동 초안은 헤더 키로 읽어 run ID·소유자를 확인하고 자동 초안은 job ID와 run·스냅샷·시뮬레이션 필드를 검사한다. 초안 기반 정산은 헤더, 자원·인벤토리, 캐릭터 성장, 기록·fact를 한 UOW로 저장한 **뒤** 초안을 삭제한다. 저장 실패는 계정 컴포넌트를 롤백하고 불확실 원자 응답은 접속도 차단한다. 다음 로드의 영속 헤더는 초안을 가리키거나 완료를 기록하므로 코드상 추가 지급 경로는 확인되지 않았다. 실제 네이티브 부분·지연 응답과 반복 재접속은 Maker 미검증이다.
- **후속 재현·완료:** 수동·자동 완료 초안 각각에서 네이티브 수락 전 저장 중단, 수락 후 불확실 응답, 완전 ACK를 주고 두 번씩 재접속한다. 헤더·초안 키·보상·경험치·기록·정산 ID를 비교한다. `INVENTORY_FULL`과 스킬 선택 대기의 초안 보존도 확인한다. 보상은 영속적으로 한 번만 남아야 하며 실패 로드는 요청 준비 상태를 표시하지 않고 계정 ACK 전에는 초안을 삭제하지 않아야 한다. 테스트 HEAD와 실제 Maker 증거를 기록한다.

## 7. 차원 침식 뒤 지연된 자동 이벤트 선택

- **대상:** 탐험의 차원 침식에 따른 `pendingActivity`·지연 node choice 정리, `AUTO` 이벤트 표시와 늦은 선택 요청의 UI 경로.
- **확인:** 코드 정적 검토에서 대기 활동·현재 위치 재검사는 제단 비용 차감보다 먼저 수행된다. 수동 실패는 작업 복사본을 버리고 버전을 유지하며 live auto는 같은 단계의 이벤트를 처리한다. 다만 침식 처리에서 `pendingActivity`를 제거해도 `liveNodePresentation`은 남을 수 있고, `AUTO_LOAD`가 이를 반환하면 UI reset의 sequence 0 이후 이전 사건 표시가 최대 5초 재등장할 수 있다. 이는 코드상 표시 문제이며 보상 중복 경로는 확인되지 않았다. 실제 화면은 Maker 미검증이다.
- **후속 재현·완료:** 차원 침식이 `pendingActivity` 또는 지연 node choice를 없앤 직후 옛 `AUTO` 이벤트 화면에서 늦은 선택을 전송한다. Maker에서 거절 코드, 비용·보상 무변화, 이전 사건의 재표시 여부와 지속 시간, 최신 노드·선택지 표시 및 재시도 가능 상태를 확인한다. 로그만으로 화면 가시성을 주장하지 말고 실제 화면 경로를 검사한다.

- **침식 포트 후속 재현·완료:** `AutoExplorationPathfindingLogic:GetKnownEscapeNodes`는 알려진 포트 ID를 삭제하는 대신 `ExplorationRunQueryLogic:GetNodeForRun`으로 현재 노드 종류를 다시 확인한다. 침식된 포트는 `MONSTER`로 해석되어 자동 탈출·휴식 후보에서 제외되며, 침식되지 않은 포트와 열린 중앙 관문은 유지된다. 집중 fixture `tools/msw/tests/exploration/eroded_port_escape_candidates_regression.py`는 정적·호스트 검증 대상으로 **NOT_RUN**이다. Maker에서는 포트를 발견한 자동 소대와 NPC 소대가 해당 포트 침식 후에도 이전 포트로 탈출·휴식하지 않는지, 유효한 다른 포트와 중앙 관문으로는 이동 가능한지 확인한다. 침식 전후 `knownPortNodes`·`portsUsed`·현재 해석 노드 종류·후보 목록·선택 경로·정산을 기록한다. 실제 Maker 결과는 아직 없다.

## 8. AUTO→MANUAL 전환 실패의 소유권

- **대상:** 자동 출정에서 수동 출정으로 인계하는 원자 커밋, 자동·수동 RAM runtime, 장비 예약, 전환 화면.
- **확인:** 코드상 인계 커밋이 성공한 뒤 RAM 소유권을 이전한다. 커밋 실패·연결 해제 시 화면 상태와 RAM 예약이 실제로 일치하는지는 Maker 미검증이다.
- **후속 재현·완료:** 전환 원자 커밋을 실패 또는 불확실 결과로 만들고 연결을 끊은 뒤 같은 계정으로 돌아온다. 이전 자동 출정·장비 예약이 유지되는지, 수동 runtime이 중복 생성되지 않는지, 새 접속이 Stage3의 보상 0·입장비 미환불·재시뮬레이션 없음 계약에 맞는 상태를 보이는지 확인한다. 성공한 전환에서는 수동 runtime·장비 예약으로 한 번만 이전되고 자동 화면이 남지 않아야 한다. 실제 Maker 화면·저장 응답·테스트 HEAD를 기록한다.

## 9. 최초 계정 로드의 카탈로그 준비 실패

- **대상:** `Shared/Common/ProjectReadinessLogic.mlua`의 `EnsureReady`, `Shared/Persistence/PersistenceRuntimePolicyCatalogLogic.mlua`의 `EnsureLoaded`·`GetInteger`, `PlayerDBManagerComponent.mlua`의 `OnBeginPlay`·`LoadAndBootstrap`·`FailLoad`.
- **확인:** 최초 로드는 DB manager의 `OnBeginPlay`에서 시작한다. `EnsureReady`는 저장소 접근 전에 재시도 정책 카탈로그부터 검사한다. 준비 실패는 `CATALOG_NOT_READY`로 처리되지만 `FailLoad`가 재시도 횟수·지연을 같은 미준비 카탈로그에서 읽는다. `GetInteger`는 다시 `EnsureLoaded`가 실패하면 0을 반환하므로 이 경우 타이머 없이 terminal load failure로 끝나며 `RequestReady=false`가 유지된다. 해당 컴포넌트의 `LoadAndBootstrap` 호출자는 `OnBeginPlay`와 이미 예약된 재시도 타이머뿐이다. 기존 컴포넌트를 다시 확보하는 `EnsurePlayerFoundation`은 명시적 재로드를 호출하지 않는다. 새 접속은 새 엔티티의 로드를 시작한다. 실제 MSW 초기화 순서나 `_DataService:GetTable`의 일시적 미준비 여부는 확인되지 않았다. 정책 CSV가 실제로 잘못된 경우에는 fail closed가 맞으며 임의 fallback 값을 도입할 근거가 없다.
- **후속 재현·완료:** Maker에서 `PersistenceRuntimePolicyData`가 처음에는 미준비이고 나중에 준비되는 조건이 실제 발생 가능한지, Logic `OnBeginPlay`·Player Entity 생성 순서를 기록한다. 발생하면 저장 접근 전 타이머 유무, `RequestReady`, 재접속 후 회복을 확인하고 정책 무효와 일시 미준비를 구분한다. `tools/msw/tests/storage/bootstrap_load_retry_regression.py`는 정책 getter를 fixture 값으로 대체하므로 이 의존성 자체를 검증하지 않는다. Python fixture는 **NOT_RUN**이다.

## 10. 계정 요청 큐의 무응답 거절

- **대상:** 공유 `GameRequestBridgeSupportLogic.mlua`의 `RunRequestWithLoadId`·`AdmitRequest`, `PlayerSaveCoordinatorComponent.mlua`의 `RunAccountOperation`, `GameRequestBridgeExplorationLogic.mlua`의 `RequestStartRun`.
- **확인:** 브리지는 요청률 거절과 큐 한도(`REQUEST_QUEUE_MAX=16`) 초과에서 호출 자체를 응답 없이 버린다. 수락한 일반 RPC도 앞선 계정 작업이 30초를 넘기면 coordinator의 `ACCOUNT_BUSY` 결과를 받지만, 브리지는 일반 요청에 오류 응답을 보내지 않는다. `RequestStartRun`의 `SendTrackedResult`는 실행되지 않은 콜백 안에만 있다. 따라서 살아 있는 같은 접속에서 출정 요청 결과가 누락될 수 있다. `RequestLoad`의 busy 응답만 별도 처리된다. 공유 모듈은 이번 범위에서 읽기 전용이다.
- **후속 재현·완료:** 독립된 계정 작업으로 30초 이상 coordinator를 점유하거나 한도 내 요청률로 대기 큐를 채운 뒤 출정 요청을 보낸다. 서버 작업 ID·응답 개수·클라이언트 대기 상태를 비교한다. 변경 작업의 불확실 결과를 새 ID로 자동 재제출하지 않으면서 각 거절에 정확한 요청 ID의 실패 응답 또는 안전한 상태 조회가 도달해야 한다. 서버·UI 소유자와 응답 계약을 함께 조정하고 Maker 화면에서 대기 해제를 확인한다.

## 11. 리그 탐험 결과의 보스 처치 사실

- **대상:** `Exploration/Domain/DungeonResultReportLogic.mlua`의 `report.summary.bossDefeated`, 자동 결과의 `winner`, `League/LeagueProjectionSupportLogic.mlua`의 수동·자동 리그 점수 투영. 집중 호스트 fixture는 `tools/msw/tests/exploration/dungeon_result_report_boss_fact_regression.py`이며 **NOT_RUN**이다.
- **확인:** 새 보고서는 생성 시점의 서버 `run.environment.bossDefeated == true`를 boolean으로 고정한다. 정상 공유 메인 보스 처치가 이 필드를 설정하며, `bossHealth.defeated`는 같은 사실의 클라이언트 투영이다. 이 값은 실행 전체의 메인 보스 처치 사실이지 개인의 기여율·보상 자격을 뜻하지 않는다. 구 보고서에 필드가 없으면 소비자가 `false`로 취급해야 하며 완료된 보고서를 다시 만들지 않는다. 긴급 탈출 보고서의 기존 `outcomeCode`는 `SUCCESS`이므로 출구 코드와 함께 판정해야 한다.
- **후속 재현·완료:** Maker에서 보스 미처치 정상 포트, 공유 메인 보스 실제 처치 후 정상 출구, 히든 보스만 처치 후 정상 출구, 긴급 탈출을 각각 정산한다. 수동·자동의 저장된 보고서와 리그 기본점수·보스 보너스를 비교한다. 보스 미처치 포트와 긴급 탈출에 보스 보너스가 없어야 하며, 구 보고서는 누락 필드를 참으로 추정하지 않아야 한다. 공유 보스의 개인 기여 자격을 리그 보너스 조건에 넣을지는 기획 계약으로 별도 결정하고 실제 화면·저장 영수증·테스트 HEAD를 기록한다.

## 12. 활동 대기 중 공유 보스 충돌과 강제 퇴각

- **대상:** `Exploration/Domain/ManualExplorationPartyDomainLogic.mlua`의 `AfterPartyRelocated`, `ManualExplorationHiddenBossDomainLogic.mlua`의 충돌 처리, `SharedBossClockSupportLogic.mlua`의 외부 보스 이동, `ExplorationCombatDefeatDomainLogic.mlua`의 패배 퇴각. 집중 호스트 fixture `tools/msw/tests/exploration/forced_activity_relocation_regression.py`는 같은 노드·토큰·늦은 응답을 검사하지만 보스 충돌 통합 경로는 재현하지 않으며 **NOT_RUN**이다.
- **확인:** 수동 미니게임·이벤트 입력 대기만으로는 일반 시뮬레이션이 더 진행되지 않는다. 다른 소대의 공유 보스전이 활성화되면 서버 `OnUpdate`의 권위 시계가 외부 숨은 보스를 움직일 수 있다. 숨은 보스가 대기 활동을 가진 소대의 노드로 이동할 때 충돌 진입은 `pendingActivity`를 검사하지 않는다. 그 소대가 패배해 실제로 다른 노드로 밀려나면 `AfterPartyRelocated`가 기존 노드 활동을 취소하고 소대 ID·활동 토큰이 맞는 점유를 해제한다. 침식이 먼저 활동을 취소하는 경우도 있으므로 재현에서는 노드의 침식 상태를 확인해야 한다. 이 결론은 정적 호출 경로이며 Maker 실행 결과가 아니다.
- **후속 재현·완료:** 서로 다른 소대의 공유 보스전을 활성화한 상태에서 플레이어가 침식되지 않은 자원 노드의 미니게임 입력을 기다리게 하고, 외부 숨은 보스가 그 노드로 이동해 충돌하도록 한다. 패배 후 퇴각 가능한 다른 노드가 있는 경우와 퇴각이 막혀 같은 노드에 남는 경우를 각각 관측한다. 이동한 경우 옛 `pendingActivity`가 `NONE`이고 해당 소대·토큰의 `activeClaim`만 해제되며 다른 소대의 점유, 이미 획득한 보상, 미사용 상자 열쇠가 보존되어야 한다. 이전 미니게임·이벤트 결과를 늦게 보내도 보상이 추가되지 않아야 한다. 같은 노드에 남으면 활동·점유가 유지되어야 한다. 실제 노드, 토큰, 점유, 보상, 반환 코드와 저장된 Run을 기록하고 Maker 화면·로그로 확인한다.

## 13. 즉시 정찰의 슬롯별 응답 결합

- **대상:** `RootDesk/MyDesk/Facility/UI/FacilityManagementUILogic.mlua`의 `HandleScoutSlotInstant`·`ApplyFacilityCharacterMetaEnvelope`, `Shared/Networking/GameRequestBridgeCharacterLogic.mlua`의 `RequestCharacterMetaInstantScout`, `Character/Application/CharacterMetaApplicationLogic.mlua`의 `BuildResponse`, `Character/CharacterMetaLogic.mlua`의 `DispatchResult`·`ReceiveMetaResult`. UI 코드는 읽기만 했다.
- **확인:** 슬롯 A와 B를 연속 클릭하면 `PendingInstantScoutJobId` 하나가 B의 job ID로 덮인다. 요청마다 새 `clientActionId`를 보내지만 `InstantScout` 성공·실패 응답에는 요청 ID와 job ID가 모두 없고 결과 처리자도 이를 비교하지 않는다. A의 성공 응답이 먼저 오면 B의 작업을 로컬 `Snapshot.lifecycle.jobs`에서 지우고 보류 ID를 비운다. 뒤따른 B 실패 응답도 그 ID를 복원하지 않아, 서버에서 계속 실행 중인 B 슬롯이 다음 조회 전까지 비어 보일 수 있다. 응답 역전·화면 전환에서 실제 표시 결과는 Maker 미검증이다.
- **후속 재현·완료:** 서로 다른 A/B 슬롯에서 즉시 정찰을 연속 요청하고 응답 순서를 뒤집으며, B 실패와 화면 전환도 각각 시험한다. 서버 응답에 요청 ID·job ID의 상관관계를 보존하고 해당 응답만 해당 슬롯에 반영해야 한다. 오래된 응답은 무시하거나 권위 서버 작업 목록으로 다시 동기화한다. 서버의 A/B 작업·티켓 사용량과 화면의 슬롯·영입 공개 상태가 일치하는지 Maker에서 확인한다.

## 14. 수동 리그 완료 후 냉복구의 증거와 점수

- **대상:** `LeagueApplicationSupportLogic:SettleMatch`·`PreserveClaimedRunBeforeDispatch`, `LeagueApplicationLogic:GetEntryOptions`, `PlayerBootstrapLogic:RecoverEphemeralExplorationOnLogin`, `manual_claim_recovery_regression.py`, `review2_league_match_integrity.py`.
- **현재 상태:** 미완결 `RecoverClaimedRunSummary`와 RunHistory 증거 기반 냉복구 분기·신규 로그인 호출은 철회됐다. 현재 HEAD의 정상 같은 접속 claim 결산·명시적 몰수·상자 선검사는 유지한다. 미커밋 제품 diff는 `SettleMatch`의 `run.rewardMode == "STANDARD"` 검사 1행뿐이며, 두 fixture는 정상 run에 STANDARD를 명시하고 PRACTICE claim의 리그 결산 거절을 확인한다. 영구 증거 누락을 위한 신규 복구 정책이나 UI/RPC는 채택하지 않았다. 이 상태는 정적 독립 확인이며 Python fixture·Maker는 **NOT_RUN**이다.
- **후속 재현·완료:** 정규 수동 리그 claim 직후 League 저장만 실패한 같은 접속 재시도, 연결 종료 후 Stage3 보상 0·입장비 미환불·재시뮬레이션 없음, 명시적 몰수, PRACTICE 위조 claim 거절을 각각 검증한다. 냉복구를 다시 설계할 경우 RunHistory 보존 한도 밖의 증거 누락에서도 영구 pending·무근거 몰수가 발생하지 않을 해소 정책과 정확한 영수증·점수 계약을 먼저 정한다. 현재 코드에 없는 복구를 완료된 기능으로 표시하지 않는다.

## 15. 수동 공유 보스 LIVE 리플레이의 후속 cue 전달

- **대상:** `PlayerRunStateSupportLogic:SupportHandleManualCombatReplay`, `ExplorationBattleReplayPersistenceLogic:PrepareEphemeral`·`Load`, `PlayerRunStateComponent:OnUpdate`, `SharedBossEncounterDomainLogic:AdvanceActiveCombats`, `GameRequestBridgeExplorationLogic:RequestGetManualRunDetail`, `PlayerClientSnapshotProjectorLogic:BuildManualRunDetailJson`, `CombatReplayDirectorLogic:OnReplayTick`·`AppendReplayCues`, `ExpeditionCombatSessionOrchestratorLogic:HandleReplayPresentationEvent`, `PlacementCombatPresenterLogic:FinishOutro` 및 수동 지도 ACK 경로. UI는 읽기만 했다.
- **확인:** `BOSS_SESSION_WAITING`에서 `streamMode=LIVE`와 당시 `runtime.cues`의 복사본을 한 번 만든다. `PrepareEphemeral`은 그 사본을 RAM의 `ephemeralBattleReplays`에 놓고 `Load`는 같은 사본의 복사본만 반환한다. 서버 `OnUpdate`→`AdvanceAuthority`→`AdvanceActiveCombats`는 이후 전투 상태·cue를 진행시키지만 저장된 replay를 갱신하거나 클라이언트로 cue를 보내지 않는다. 수동 poll은 대기 요청의 `RequestLoadCached`만 수행하며, 상세 조회도 위의 정지된 replay를 반환한다. 클라이언트 `REPLAY` 이벤트의 `CHUNK`/`APPEND_CUES` 소비자와 `AppendReplayCues`는 있지만 현재 생산·전송 포트가 없다. 초기 사본에 END cue가 없는 일반 교전에서는 재생 타이머가 `WAITING_FOR_CHUNK`에서 멈추며 `PlacementCombatPresenterLogic`의 END→outro 완료 콜백이 실행되지 않는다. 따라서 수동 지도에서 `ACK_BATTLE_REPLAY`를 보낼 경로도 대기할 수 있다. 서버가 전투를 끝냈다는 로그만으로 화면 완료를 증명할 수 없다. Maker·호스트 런타임은 **NOT_RUN**이다.
- **후속 재현·완료:** 일반·히든·차원 공유 보스의 첫 교전을 열어 초기 replay의 `combatId`·cue 마지막 sequence·`terminal=false`를 기록하고, 서버 시계가 전투를 끝낼 때까지 후속 cue/END 전달과 화면 완료·ACK·다음 명령 수락을 확인한다. 서버 권위 runtime에서 새 cue를 식별해 같은 전투 ID·연속 sequence·종료 표식으로 전달하거나 안전한 재조회 계약을 마련하고, 중복·지연·전투 교체·퇴장·재접속에서는 옛 cue를 적용하지 않는다. Stage3 접속 종료의 보상 0·입장비 미환불·재시뮬레이션 없음 계약을 유지한다. Maker에서는 실제 Navigate 화면과 로그·저장 결과를 함께 기록한다.

## 16. 꽃 채집 후 IDLE 공유 보스 강화의 전투 일치

- **대상:** `DungeonEventLogic`의 `EMPOWER_BOSS`, `ManualExplorationBossDomainLogic:CanEmpowerMainBoss`·`EmpowerMainBoss`, `SharedBossEncounterDomainLogic`의 `encounter`·runtime 보스 투영. 현재 HEAD의 꽃 3제품 파일은 clean이며 이 인계에서 제품을 수정하지 않았다.
- **확인:** 꽃 채집은 `bossSession.status == ENGAGED`만 거절하고 `IDLE`에서는 `environment.bossTier`와 보스 HP/최대 HP를 강화 배율로 갱신한다. 기존 공유 `encounter`가 이미 준비된 IDLE 상태라면 그 안의 보스 규격과 `runtime.units`의 실제 전투 수치가 이 환경 변경과 일치하는지 별도 검증이 필요하다. 첫 교전 전이라는 이유만으로 강화를 금지하는 해결은 채집 계약을 바꾸므로 적용하지 않는다. 정상 공유 보스의 JSON 복사 참조 분리 위험은 꽃 강화 여부와 무관하므로 아래 17절로 분리한다. Maker는 **NOT_RUN**이다.
- **후속 재현·완료:** 공유 보스를 IDLE로 둔 채 꽃을 채집하고 처음 교전·재합류·처치까지 실제 보스 HP·공격/마법 능력치·보상 tier를 확인한다. 구현을 보강할 때는 `runtime.units`의 실제 보스 unit 재결합, 원본 spec 기준 스탯 재계산, 남은 HP 비율과 보상 rank 동기화를 한 계약으로 다룬다. RNG·상태효과·쿨다운·기여도·참가자 정보는 보존하고 재시도 우회 없이 같은 operation을 멱등 처리한다. Maker에서 채집 전후 서버 환경·runtime·화면 수치, 처치 보상, 저장·재접속 경계를 기록해 일치를 확인한다.

## 17. 정상 공유 보스의 runtime 보스 참조 분리

- **대상:** `SharedBossEncounterDomainLogic:EnsureRuntime`·`BindRuntime`·`GetBossUnit`·`AdvanceActiveCombats`·`ProjectHp`·`FinalizeDefeat`, `PlayerRunStateSupportLogic:SupportBuildManualCommandResult`, `PlayerRunStateComponent:ApplyManualCommand`·`ReplaceEphemeralRuntimeData`·`OnUpdate`. 현재 제품은 읽기만 했다.
- **확인:** 정상 첫 `TryJoin`→`EnsureRuntime`은 `encounter.bossUnit`을 `runtime.units`의 실제 보스 unit에 결합한다. 그러나 명령 결과 `EncodeData`와 `ApplyManualCommand`의 JSON 디코드·`CopyJsonSafe` 게시를 거치면 같은 unit을 가리키던 두 필드가 별도 객체로 복원된다. `GetBossUnit`은 기존 `encounter.bossUnit`이 있으면 먼저 반환하므로 이를 실제 `runtime.units`로 재결합하지 않는다. 서버 `OnUpdate`→`AdvanceActiveCombats`는 실제 unit의 전투 HP를 바꾸지만 `ProjectHp`, 격파 조건, `FinalizeDefeat`는 캐시된 보스 객체를 읽는다. 실제 보스 HP가 0이 되고 runtime이 terminal이어도 공유 encounter가 `ENGAGED`·미정산으로 남을 위험이 있다. `RestoreCheckpoint`에는 재결합 호출이 있지만 정상 제품 경로 호출은 확인되지 않고 집중 테스트에서만 호출한다. 이는 꽃 강화와 독립된 정적 경로 판정이며 Maker 재현 결과가 아니다.
- **후속 재현·완료:** 보통 공유 보스 첫 교전에서 명령 게시 전후 `encounter.bossUnit`과 `runtime.units`의 보스 ID·객체/HP 관계를 확인하고, 실제 보스 HP 0→runtime terminal→encounter DEFEATED→참가자당 보상·영수증 한 번까지 추적한다. 게시·조회 경계에서 실제 runtime unit에 안전하게 재결합하되 RNG·상태효과·쿨다운·기여도·참가자·중도 합류 상태를 보존한다. 실패·재시도에서도 보상 중복이나 영구 ENGAGED가 없어야 한다. 실제 Maker 화면·서버 로그·정산 기록으로 완료를 확인한다.

## 18. 이적시장 생성 캐릭터 성장·슬롯 원칙 확정과 희귀도 답변 대기

- **대상:** `TransferMarketLogic:BuildMarketNpcSkillSlots`, `MarketNpcArchetypeData.csv`, `SkillLoadoutPolicyLogic:FindFirstEligibleEmptySlot`, `CharacterDomainLogic:SanitizeTransferCharacter`, 스킬 정규화·전투 투영 경로. 제품·데이터는 수정하지 않았다.
- **확인:** 시장 NPC 생성은 후보 스킬을 `slot1`부터 `slot5`까지 순서대로 넣는다. 활성 archetype 3종 모두 스킬 수 2~4개를 요구하지만, 현재 LEGENDARY 획득 후보 27개는 모두 ACTIVE이며 `slot2`는 PASSIVE 전용이다. 양도 정리는 스킬 슬롯을 보존하고, 정규화는 잠긴 슬롯의 재배치만 처리하여 잠금 해제된 `slot2`의 종류 위반을 복구하지 않는다. 그 결과 생성 스킬 중 일부는 전투 투영에서 숨거나 잘못된 ACTIVE로 투영될 수 있다. `FindFirstEligibleEmptySlot`만 적용하면 초기 promotion에서 합법 ACTIVE 슬롯이 하나뿐인 NPC가 생겨 최소 2개 스킬 계약을 채우지 못하고 NPC 생성이 막힌다. 이 판단은 정적 코드·데이터 대조이며 Maker·Python은 **NOT_RUN**이다.
- **확정된 성장·슬롯 원칙:** 이적시장에 생성되는 캐릭터는 사용자가 해당 레벨까지 직접 육성해 판매한 캐릭터에 준한다. 일반 생성 캐릭터처럼 처음에는 차수에 맞는 고유 스킬과 일반 스킬을 보유하고, 높은 차수라면 그때까지 거친 차수별 고유 스킬들도 누적 보유한다. 해당 레벨에서 열린 스킬 슬롯은 정상 레벨업 과정에서 얻을 수 있는 서로 다른 랜덤 몬스터 스킬로 채운다. 스킬 종류·등급은 실제 레벨·승급 도달 경로의 획득 가능 범위에 맞춘다. 현재 스탯도 레벨에 맞게 성장한 값이어야 하며, 대략 40레벨 이전에 현재 스탯으로 잠재력을 모두 채울 수 있는 성장 속도를 기준으로 한다. 이는 이적시장 **신규 생성 매물**의 정책이며 일반 플레이어 성장 체계 변경이나 기존 매물 소급 변경을 뜻하지 않는다.
- **진행 상태:** 기본·차수별 고유 스킬 누적, 열린 슬롯, 40레벨 전 현재 스탯 성장 원칙은 사용자 확정이다. 희귀도는 승급 1·레벨 11의 일반 스킬 제안 확률 20%, 제안 시 전설급 7%인 현행 표와 “Lv11 전설 제외” 예시가 충돌하여 07:13 사용자에게 질문했고 답변 대기다. 따라서 희귀도와 전체 생성 정책을 확정으로 표시하지 않는다. 현행 스탯 공식은 Lv30 현재 스탯 84~90, 인수 후 정상 성장으로 Lv37까지 잠재력 95를 채우는 수준이므로 유지 판정이다. 최저 생성 레벨을 11/21로 바꾸자는 제안은 미채택이다. 시장 제품 변경은 0건이며 호스트 테스트·Maker 검증은 **NOT_RUN**이다.
- **후속 재현·완료:** 활성 archetype 3종과 promotion 0~2 및 서로 다른 레벨의 캐릭터를 생성해 차수별 고유 스킬 누적 보유, 기본 일반 스킬, 열린 슬롯의 서로 다른 몬스터 스킬, 실제 레벨업 획득 범위와 슬롯 해금 상태, 레벨에 맞는 현재 스탯·잠재력 관계를 검사한다. 생성→시장 등록→구매→양도 정리→정규화→전투 투영에서 보유·장착·표시·스탯이 확정 정책과 일치해야 한다. 구현 후 집중 호스트 fixture와 Maker 화면·로그를 각각 별도로 검증한다.

## 19. 기존 던전 테마 fixture의 아키텍처 목록 차단

- **대상:** `tools/msw/tests/dungeon_theme_regression.py`, `tools/msw/tests/test_catalog.json`, `tools/msw/tests/run_architecture_review.cjs` 159~187행. HEAD `7f4dc6265649182d5e2567f8f63116ce2b3743da`와 현재 작업본 모두에서 파일은 `tests/` 최상위의 추적 파일이고 카탈로그 행이 없다. 기존 `Docs/Operations/Reviews/2026-10-02/Operations_Admin_Worklist_Audit.md`도 같은 잔여 차단을 기록한다.
- **실제 관찰:** `node tools/msw/tests/run_architecture_review.cjs --list`는 Python이나 Maker를 실행하기 전에 `Unclassified test; update test_catalog.json and README.md: tools/msw/tests/dungeon_theme_regression.py`로 종료됐다. 실행기는 먼저 카탈로그 행의 기능 폴더 경로를 강제하고, 이어 `tests/` 전체를 재귀 탐색하여 미등록 파일을 거부한 뒤에야 목록을 출력한다. 최상위 파일을 현재 경로 그대로 카탈로그에 추가하면 그룹 폴더 검사를 통과할 수 없으므로 정식 등록 예외가 없다. 이 원인은 이번 카탈로그 두 항목 등록 이전부터 존재했다.
- **필요한 최소 변경·보류:** 별도 승인된 정리 회차에서 fixture를 해당 기능 폴더로 옮기고 `ROOT = Path(__file__).resolve().parents[3]`의 상대 깊이를 조정한 다음 카탈로그 분류와 README 경로를 함께 갱신해야 한다. 이번에는 파일 이동·복사·실행기 규칙 변경을 하지 않았다. 이 첫 오류를 없앤 뒤에도 다른 미등록 테스트가 있는지 목록 게이트를 다시 확인해야 하며, 현재 전체 목록 또는 릴리스 검증 PASS를 주장하지 않는다.

## 20. 정산 초안의 오프라인 백업 참조 범위

- **정적 확인:** `PersistenceRecoveryLogic:CollectReferences`는 계정 루트의 checkpoint·replay 참조를 복사하지만 `settlementDraftStorageKey`는 따라가지 않는다. 로그인 변환에 쓰기 batch가 생겨 새 원본 백업이 만들어지는 시점에 완료 정산 헤더가 있으면, 그 백업 manifest만으로는 별도 저장 초안을 복원할 수 없다. 이 조건의 실제 백업·복원은 재현하지 않았다.
- **현재 재접속과 구분:** 백업 생성은 원본 초안 키를 삭제·변경하지 않는다. `RecoverEphemeralExplorationOnLogin`은 기존 키로 수동·자동 초안을 읽고, 정산의 계정 원자 저장이 성공한 뒤에만 초안을 삭제한다. 게임 코드상 초안 키의 명시적 TTL은 확인되지 않았다. 따라서 이 백업 범위 누락만으로 정상 재접속 데이터 유실을 주장하지 않는다.
- **복원 정책·잔여 검증:** `Docs/Operations/Live_Release_Hardening.md`의 복원 절차는 보조 데이터를 먼저 확보하고 snapshot 이후 결제·시장·우편·정산 변화를 대조한 뒤 격리 검증을 요구한다. 원본 초안이 이미 삭제됐을 때 백업만으로 해당 초안을 재구성할 수 있는지는 별도 오프라인 복원 검증이 필요하다. 6절의 terminal draft 냉접속·중복 지급 Maker 미검증과는 구분한다. Shared persistence는 이번 세션의 보고 전용 범위여서 제품 수정은 하지 않았다.

## 비공개 출시 화면 오류 후속 확인

### Maker 재검증 완료 (2026-10-03 21:54 이후)

- Refresh 후 빌드 Error 0 / Warning 72. 시작·검증 구간 normal Error 0이며, `STARTUP_SMOKE_WARN` 성능 경고 1건(최대 4,711ms, 시뮬레이션·replay 비교 성공)은 별도 잔여다.
- 클라이언트 공개 데이터 8개 모두 조회 성공: CombatSpatialRuleData 54행, ItemUseData 93행, LeagueEmblemData 22행, MutationDifficultyOptionData 20행, MutationRotationData 20행, MutationRuleData 9행, SkillGradeEconomyData 5행, SkillSlotUnlockData 5행. 마크 활성 13개, 돌연변이·상속 카탈로그 로딩 성공. 실제 시작 헤더의 마크 RUID가 비어 있지 않고 `introPending=false`다.
- 검증용 SPAWN 입력을 Navigate START_MANUAL_REPLAY로 진입해 BASE/NODE 전환 완료 후 `preparing=true party=3 monster=1 bound=true start=true selector=false forest=true`를 확인했다. 서버 전투·보상에 연결되지 않은 표현 검증이며 물리 클릭 검증은 아니다.
- 서버 직접 보호막 누락 복구/만료 검증 성공. 격리된 비공격 유닛을 `SharedBossEncounterDomainLogic.AdvanceActiveCombats → HeadlessCombatLogic.AdvanceBattleTo → TickShields`로 진행해 `SHIELD_SHARED_PASS tick=20 restored=true expiryCount=1` 확인. 수정된 재사용 fixture는 `tools/msw/fixtures/shared_boss_shield_runtime_checks.lua`다. 이전 종합 시나리오 초기화 probe는 완료 로그가 없어 성공 근거에서 제외했다.
- 위 결과는 Maker 검증이다. UseService 메타데이터 수정으로 게시 클라이언트의 데이터 누락이 해소되는지는 재게시 후 출시 로그로 확인해야 한다. 검증 완료 뒤 Play가 종료되어 편집 상태다.

- 출시 원본 `consolelogs_261003214138328.txt`(488,111바이트, 1,128항목)를 확인했다. 21:45:20 CLIENT 오류는 `MUTATION_PUBLIC_MISSING`, `MUTATION_CATALOG_INVALID server=false`, `EMBLEM_CATALOG_INVALID code=LEAGUE_EMBLEM_DATASET_MISSING`, `SKILL_INHERITANCE_INVALID` 4건이다. 21:43:45~21:44:06 SERVER에는 `PERSONAL_MAIL_STATE_STALE` 경고 5건이 있다. 이 파일에는 shieldStacks 오류가 없다. 앞선 `consolelogs_261003214132945.txt`에도 같은 시작 오류 4건이 있다.
- 공개 카탈로그 8개의 `serveronly=false`와 상위 `UseService=1` 불일치를 정상 공개 엔트리·공식 템플릿의 `UseService=0`으로 맞췄다. content/codex 생성기도 수정하고 데이터 회귀 9건 PASS(210 CSV 검사)를 확인했다. 최초 누락의 배포 원인 확정과 수정 효과는 재게시 후 공개 데이터 조회 로그로 검증해야 한다. Maker가 종료되어 이번 메타데이터 수정의 Refresh/Play는 미완료다.
- 개인 우편 경고는 stale 조회 결과를 반영하지 않는 보호 분기에서 발생했다. 이 로그만으로 저장소 실패의 하위 원인은 확정할 수 없으며 우편 데이터나 보호 분기는 변경하지 않았다.

- 안내인 자동 팝업은 `DungeonDialogUILogic.QueueFirstLoginIntro`에서 제거했다. 기존 `introPending=true`도 자동 대기·튜토리얼 차단을 만들지 않는다. Maker 재반영 후 빌드 오류 0, 클라이언트 로그 `INTRO_DISABLED_CHECK pending=false gate=false attempted=true`를 확인했다.
- 시작 오류 상세 로그는 대기하되 전투·마크 분석은 사용자 지시에 따라 재개했다. 별도 튜토리얼 전투 화면은 없으며 공용 보드의 기본 배경·옛 UnitSelector가 초기화 중단 시 남는 경로를 확인했다. UnitSelector는 작성 상태부터 숨긴다.
- 헤더는 서버 DTO의 `emblemRuid`를 우선 적용하고 빈 조회값으로 기존 이미지를 지우지 않는다. 공개 배치 규칙은 서버 검증 뒤 `DeploymentRulesJson`으로 동기화하며, 보드 그래픽 준비 후 입력을 연결한다. 실패 전에 PlacementBoardBound를 세우던 문제를 수정했다. 무기 규칙·저장 데이터는 추가 동기화하지 않는다.
- Maker: 동기화 JSON 207바이트와 캐시 초기화 후 좌표 복구를 확인했다. 검증용 SPAWN 입력을 `Navigate(START_MANUAL_REPLAY)`로 전달해 BASE/NODE 완료 뒤 `preparing=true party=3 monsters=1 bound=true selector=false start=true forest=true`, `header=true`를 확인했다. 실제 탐험 출발·서버 전투 실행·정산을 수행한 검증은 아니다. 호스트 회귀 4건과 빌드 오류 0을 확인했다. 출시판의 카탈로그 실패 최초 원인은 상세 로그로 별도 확정해야 한다.
- 별도 Maker 로그인에서는 기존 WIP의 `ACCOUNT_RESET_INBOX_INVALID`도 관찰했다(같은 날 수정: 마지막 작업을 뺀 inbox는 `CopyJsonSafe`가 빈 `operationIds`를 지워 필드가 없을 뿐이므로 빈 inbox로 처리한다. 수정 뒤 Maker `LOAD_OK` 확인). 저장소는 변경하지 않았고 전체 로그인·튜토리얼 완주 검증은 완료하지 못했다.

## 21. 계정 초기화의 공유 백업·복구 정적 검토

### 공유 보스 shieldStacks nil 정지 수정 (2026-10-03)

- 사용자 21:24:15~16 로그의 `PlayerRunStateComponent.OnUpdate → AdvanceAuthority → AdvanceActiveCombats → TickShields` 오류를 조사했다. 메모리 상태 복사에 사용한 `CopyJsonSafe`가 빈 `shieldStacks`를 제거하는 문제를 실제 작성 메서드 회귀로 재현했다.
- 수동 메모리 준비·작업 복사·교체와 live auto 준비·실패 복구·인계 초안은 `CopyValue`로 빈 컬렉션을 보존한다. 저장 헤더/전송의 JSON 정제는 유지한다. `TickShields`는 기존 누락 목록을 복구하고 남은 보호막의 수치·만료 틱을 유지한다.
- 회귀: 수정 전 새 테스트 2건 실패(빈 목록 유실, nil 길이 조회), 수정 후 공유 보스 8건 및 ephemeral 탐험 22건 PASS. Maker 빌드 오류 0. Play가 반복 종료되어 최종 서버 틱 실행 PASS는 확보하지 못했다.
- 재개 입력: `tools/msw/fixtures/shared_boss_shield_runtime_checks.lua`를 Maker `server_main`에서 실행하고 normal 로그의 `SHIELD_VERIFY_PASS tick=20 next=21` 및 오류 유무를 확인한다. 격리된 전투 입력이며 계정·저장소를 수정하지 않는다. 최초 공유 보스 probe의 `COMBAT_THEME_MISSING`은 불완전한 검증 입력에서 나온 것으로 이번 제품 결함의 증거에 포함하지 않는다.

- **사용자 확정 정책:** 운영자는 삭제 버튼을 한 번 누른다. 서버는 선택된 초기화 영역의 삭제 대상을 읽어 수집기 백업 ACK를 확인한 뒤 계정과 공유 데이터를 정리한다. 재조회·백업·저장 실패는 미완료 상태로 남겨 영수증에 따라 재시도한다. 최종 공유 조회 이후 다른 생산자가 쓴 신규 행은 저장소 간 단일 트랜잭션으로 묶이지 않으며, 완료 판정은 저장소별 최종 조회 시점을 기준으로 한다.
- **현재 상태:** 2026-10-03 제품 변경분의 읽기 전용 정적 교차검토 완료. 제품 `OperatorAccountResetLogic.mlua` SHA-256 `A814A1AC2C8790AA60189FFCD2E61956423237D88EEC12289E13E820AC4B9787`, 집중 fixture `operator_account_reset_regression.py` SHA-256 `AD27C8AEB00CF7845069634BBF2E75AA4B2DA4E019CCF40237097BBC6339256D`, 운영 계약 `LiveOps_Console.md` SHA-256 `72E668619B8EBC09920CD346309569CC6AF1F839A99A88ABEB2F93DCA8D89648` 기준이다. 제품은 아직 미추적 WIP이다. 이 판정은 배포·런타임·전체 안전성 PASS가 아니다.
- **정적 확인:** 선택 MARKET/MAIL 읽기 실패는 백업을 중단하고 정상 시장 부재만 별도 처리한다. 시장 우편을 백업에 포함한다. 공유 데이터 삭제는 최신 대상 행의 추가 백업 ACK 뒤 CAS로 수행하고 충돌 시 다시 읽고 백업한다. 계정 저장 전에 공유 정리 식별자와 백업 ID를 작업에 저장하며 RESET 영수증에도 복구 정보를 둔다. 영수증 재개는 이 정보를 검증한다. 결과 감사 뒤 공유 저장소를 새로 읽어 잔여 대상이나 읽기 실패가 있으면 `SHARED_CLEANUP_PENDING`으로 남긴다. 기능 플래그가 꺼져도 확정된 영수증의 정리를 재개하며, inbox·작업 읽기 실패는 로그인 준비를 차단한다.
- **inbox 실패 복구:** 작업 본문 저장 뒤 inbox 연결 실패 시 동일 `clientActionId` 재요청은 바인딩된 기존 작업 ID·작성자·계획 대상을 확인하고 `LinkInbox`를 재시도한다. 새 작업을 만들지 않는다. 집중 fixture는 첫 연결 실패, 같은 액션 재시도, 기존 ID가 inbox에 들어간 뒤 대상 로그인에서 발견되는 흐름을 단언한다.
- **미실행·잔여 경계:** Python 호스트 fixture, Maker, 실제 계정 초기화·수집기 전송·공유 삭제는 **NOT_RUN**이다. 최종 공유 조회와 작업 완료 기록 사이의 새 행은 분산 원자성 범위 밖이며, 이는 최종 조회 당시 이미 존재하던 삭제 대상의 누락과 구분한다. 게시 전에는 허용된 환경에서 런타임 경로와 장애 주입 결과를 별도로 확인해야 한다.

### 계정 초기화 준비 단계의 수동 재시도·UI 동작 후속 확인 (2026-10-03)

- **현재 구현의 정적 경로:** `OperatorAccountResetPreparationLogic:Start`는 접속 중 대상의 `RunAccountOperation` 안에서 미저장 변경을 확정하고 수집기 백업 ACK와 작업의 `preDisconnectBackup` 저장을 확인한 뒤 연결 종료를 요청한다. 백업 실패는 `BACKUP_FAILED`로 보류한다. 다음 로그인 훅은 `BACKUP_FAILED`를 자동 재실행하지 않는다. 운영자 명시적 재요청의 `ResumeOffline`은 같은 작업을 CAS로 `BACKUP_PENDING`에 재설정하며, 취소된 작업을 재활성화하지 않는다. 계정 초기화의 실제 적용은 별도의 최신 원본 백업과 영수증 검사를 거친다. 이 설명은 제품의 정적 읽기 결과이며 런타임 성공 판정이 아니다.
- **UI 명칭과 실제 동작:** 운영자 화면의 `StatusButton`은 `status` 문구를 표시하지만 `RequestStatus → RequestResumeOperatorOperation → OperatorOperationLogic:Resume → OperatorAccountResetLogic:Status → OperatorAccountResetPreparationLogic:Start`를 호출한다. 따라서 “상태 확인”을 누르면 `BACKUP_FAILED` 작업의 백업 재시도와 후속 연결 종료가 시작될 수 있다. 읽기 전용 조회로 이해할 수 있는 버튼 명칭·안내와 실제 변경 동작이 일치하지 않는다. UI·표현 수정은 다른 AI 소유이므로 이 세션에서 수정하지 않았다.
- **정책·검증 상태:** 자동 재시도에서 운영자 수동 재시도로 바뀐 정책에 대한 사용자의 새로운 명시적 승인은 확인되지 않았다. 외부 운영 문서의 현행 서술이나 다른 세션의 Maker 관찰을 승인 또는 이 세션의 실행 증거로 간주하지 않는다. 실제 초기화·수집기 전송·공유 삭제·Maker 검증은 이 세션에서 **NOT_RUN**이며, 수동 재시도와 취소 경합의 제품 동작은 별도 승인·검증이 필요하다.

### 권한 철회 경계의 미해결 정적 발견 (2026-10-03)

- **검토 기준:** 외부 WIP인 `OperatorAccountResetLogic.mlua` SHA-256 `8B56565ECF87F5DE47E97D2C5CDCCFCABF8684FC3E7F07A5C125F07029622B44`, `OperatorAccountResetPreparationLogic.mlua` SHA-256 `4505162FEFFB6C4DAFEB44A17A4713D1CAA7E7C44BF17BA07748C34B234E877C`를 읽기 전용으로 검토했다. 아래 두 경계는 해당 해시에서 **미해결**이며 앞의 과거 검토 이력과 구분한다.
- **새 초기화 직전 권한:** 준비 초기에 `RequireStoredActor`로 운영자 권한을 확인하지만, 백업 ACK와 운영자 안내 대기 후에는 작업 상태·백업 ID만 재확인하고 `Execute`를 호출한다. 대기 중 권한이 철회되어도 성공 조건이 충족되면 새 계정 초기화와 RESET 영수증 커밋까지 진행할 수 있다. 최종 실행 직전 권한 재검증이 필요하다.
- **확정 영수증 복구:** 계정 UOW와 RESET 영수증이 커밋된 뒤 작업 상태가 완료로 넘어가기 전에 중단되고 운영자 권한이 철회되면, 다음 로그인은 `Execute`의 확정 영수증 조회 전에 `RequireStoredActor`에서 거절되어 작업을 `BACKUP_FAILED`로 둔다. 이후 확정된 공유 정리 `Finish`에 도달하지 못하고 로그인 준비가 차단될 수 있다. 새 초기화의 승인과 이미 확정된 영수증의 일관성 복구를 구분해야 한다. 이 경로의 실제 권한 철회 경합·초기화·전송·삭제·Maker 검증은 **NOT_RUN**이다.
