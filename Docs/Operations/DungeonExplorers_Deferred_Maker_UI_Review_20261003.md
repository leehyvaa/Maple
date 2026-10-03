# UI·Maker 후속 검증 인계 — 2026-10-03

기준 HEAD는 `27af53795df3ccee6511335512bd764d00d516b1`이다. 아래의 미커밋 변경은 통합 전 다시 확인한다. 본 문서는 코드 정적 검토 결과이며 Maker 빌드·플레이·로그·화면 조작은 실행하지 않았다.

## 1. 운영자 작업 ID와 응답 누락

- **대상:** `Operator/UI/OperatorAssetActionUILogic.mlua`의 `PrepareActionId`·`RecordResult`, `OperatorPlayerManagementUILogic.mlua`의 `RequestCommit`·`OnCommit`, `OperatorWorkspaceUILogic.mlua` 결과 처리, `Operator/Application/OperatorOperationLogic.mlua`의 `Commit`. 관련 미커밋 테스트는 `tools/msw/tests/storage/operator_operation_inbox_regression.py`다.
- **확인:** 같은 종류·대상에서 성공한 뒤에도 `CurrentActionId`가 남아 새 회수 작업이 기존 ID를 재사용할 수 있다. `CommitRequestId`는 일치하는 응답 전까지 남아 응답 누락 시 관문을 막는다. 일부 결과 처리자는 자체 요청 ID가 없으면 전역 `CurrentActionId`로 대체한다. 서버의 미커밋 BIND 패치는 영속 바인딩과 미리보기 ID를 확인하지만 클라이언트의 결과 소유권을 해결하지 않는다. 보상 우편·복구의 전체 경로는 아직 검증되지 않았다.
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

- **대상:** 미커밋 `RootDesk/MyDesk/Exploration/Domain/SharedBossEncounterDomainLogic.mlua`의 공유 보스 참가 일련번호·격파 영수증 식별자/형식 변경과 `tools/msw/tests/exploration/shared_boss_defeat_receipt_regression.py`; 미커밋 `RootDesk/MyDesk/Operator/Application/OperatorOperationLogic.mlua`의 BIND 재생·미리보기 검사 순서 변경과 `tools/msw/tests/storage/operator_operation_inbox_regression.py`.
- **확인:** 정적 코드 검토만 했다. 두 Python 호스트 fixture는 **NOT_RUN**이며 PASS를 주장하지 않는다. Maker 등록·전투·저장 순서·UI 응답·재생도 미검증이다. 미커밋 파일이므로 통합 시 실제 diff를 재확인한다.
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
