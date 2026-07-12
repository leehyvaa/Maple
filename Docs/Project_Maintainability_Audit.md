# Project Maintainability Audit

## Audit snapshot

| 항목 | 결과 |
|---|---:|
| 사용자 mLua 스크립트 | 77 |
| 2,000줄 이상 클래스 | 0 |
| 1,000줄 이상 클래스 | 1 |
| 사용자 스크립트 순환 참조 | 0 |
| 직접 DataStorage 접근 파일 | 3 |
| mLua 하드코딩 RUID | 0 |

DataStorage 접근은 다음 저장 인프라에만 존재합니다.

- `PlayerDBManagerComponent.mlua`
- `PlayerSaveCoordinatorComponent.mlua`
- `M2SharedEndgameStorageLogic.mlua`

## Large-class decisions

### M1MVPUILogic — 1,208 lines, 62 methods, 90 properties

판정: 감시 대상이지만 이번에는 물리 분리하지 않음.

이미 밖으로 분리된 책임:

- 서버 전투 판정: `M2HeadlessCombatLogic`
- 리플레이 시간축과 cue 순서: `M1VisualReplayDirectorLogic`
- 에셋 조회: `M2PresentationAssetCatalogLogic`
- 상위 화면 전환: `M2UIScreenCoordinatorLogic`, `M2UIScreenStateLogic`
- 서버 요청과 저장: `GameRequestBridgeComponent`

남은 책임은 대부분 `M1GameUI.ui`의 UUID-bound View, Avatar 연출, HP bar, projectile, transient timer입니다. 이를 현재 두 Logic으로 나누면 동일한 UI Entity와 타이머를 복수 소유하게 됩니다. 분리는 다음 조건이 충족될 때 수행합니다.

1. 전투 View를 별도 `.ui` root 또는 독립된 하위 UIGroup으로 이동할 수 있음
2. 전투 View의 UUID 바인딩을 새 Presenter로 한 번에 이전할 수 있음
3. 기존 M1 View는 화면 전환만 남기고 전투 Entity를 전혀 만지지 않음
4. 반복 Run 회귀 테스트를 Maker에서 수행할 수 있음

새 기능은 이 클래스에 추가하지 않고 먼저 별도 Presenter/Policy로 추출합니다.

### GameRequestBridgeComponent — 638 lines, 46 methods

판정: 크지만 의도적인 RPC Facade.

MSW의 `senderUserId`와 Player Entity 소유권 검증 때문에 RPC endpoint는 Player Component에 모여야 합니다. 각 endpoint는 인증 → Application Service 1회 호출 → 응답 변환만 수행해야 합니다. 도메인 규칙이나 DataStorage 호출을 다시 넣으면 즉시 분리 대상입니다.

### PlayerDBManagerComponent — 468 lines, 25 methods

판정: Load/Migration Facade로 유지.

도메인별 dirty generation과 비동기 저장은 `PlayerSaveCoordinatorComponent`, 구체 도메인 매핑은 `M2PersistenceDomainRegistryLogic`으로 이미 분리되어 있습니다.

### M2NavigationUILogic — 449 lines, 35 methods

판정: 다음 UI 확장 전에 Endgame command/polling Presenter를 분리할 후보.

현재 2,000줄 기준에는 미달하고 동작 중인 UUID 연결이 많으므로 이번 감사에서는 변경하지 않습니다. Alliance 또는 Season UI 기능을 추가하기 전에 `UI/M2EndgameUIControllerLogic.mlua`로 버튼 연결·응답 polling·본문 렌더링을 함께 이전해야 합니다. 메서드 몇 개만 옮겨 UI 소유권을 이중화하는 방식은 금지합니다.

### M2LifecycleLogic — 403 lines, 26 methods

판정: 도메인 서비스로 유지.

Master repository와 Character domain에만 의존하며 UI·RPC·DataStorage를 참조하지 않습니다.

## Project dependency direction

`UI → RPC Gateway → Application Service → Domain → Repository/Persistence`

- UI는 Player Domain Component를 직접 호출하지 않습니다.
- Domain은 UI와 Gateway를 알지 못합니다.
- Application Service가 여러 aggregate와 dirty domain을 조정합니다.
- Persistence registry만 저장 대상 Component 목록을 압니다.
- Static map root는 사용자별 Run 상태를 소유하지 않습니다.

## Folder migration policy

현재 기존 스크립트 74개가 `RootDesk/MyDesk/` 최상위에 있습니다. 이를 한 번에 이동하면 Maker가 관리하는 `.codeblock` 등록과 기존 dirty worktree를 동시에 건드리게 됩니다.

따라서 다음 정책을 사용합니다.

1. 기존 파일은 해당 기능을 실제로 수정할 때만 typed folder로 이동합니다.
2. 이동은 Maker edit mode에서 수행하고 Refresh가 새 `.codeblock` pair를 생성하는지 확인합니다.
3. 이전 경로의 generated artifact가 정리됐는지 확인하기 전에는 같은 script name을 복제하지 않습니다.
4. 새 파일은 처음부터 `Application/`, `Assets/`, `UI/`, `Domain/`, `Persistence/`, `Combat/`, `Testing/`에 둡니다.

현재 새 Application Service와 Asset Catalog는 이 정책에 따라 typed folder에 배치되어 있습니다.

## Regression gates

구조 변경을 완료로 판단하려면 다음을 모두 통과해야 합니다.

- dependency SCC = 0
- Build Error = 0
- Runtime Error/Warning = 0
- Player ownership/load logs 정상
- Asset catalog server/client load 정상
- UI coordinator/state owner 정상
- 변경된 use case의 positive log 확인
