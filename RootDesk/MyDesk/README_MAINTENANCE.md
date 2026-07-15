# DungeonExplorers mLua maintenance entry point

새 스크립트를 `RootDesk/MyDesk/` 최상위에 추가하지 않습니다. 기존 최상위 스크립트는 Maker가 생성한 `.codeblock` 등록을 안전하게 보존하기 위해 점진적으로만 이전합니다.

## 새 파일 배치

| 폴더 | 책임 | 의존 가능 방향 |
|---|---|---|
| `Application/` | 하나의 사용자 요청을 도메인·저장 단위로 조정 | Domain, Persistence |
| `Assets/` | RUID와 프레젠테이션 에셋 카탈로그 | DataSet, MSW resource APIs |
| `UI/` | 화면별 ClientOnly Controller·Presenter | Application RPC Gateway, UI state |
| `Domain/` | 순수 게임 규칙, 계산, 상태 전이 | Repository/DataSet만 허용 |
| `Persistence/` | DataStorage, Unit of Work, Mapper | Domain payload 계약 |
| `Combat/` | Headless 전투, formula, replay command 생성 | Domain, master repository |
| `Testing/` | Probe, golden fixture, release audit | 검증 대상 모듈 |

`Scripts/`, `Common/`, `Misc/`, `Temp/`, `New/` 같은 포괄 폴더는 만들지 않습니다.

## 현재 주요 진입점

| 작업 | 먼저 볼 파일 |
|---|---|
| 클라이언트→서버 요청 | `GameRequestBridgeComponent.mlua` |
| 자동 탐험·생애주기 use case | `Application/FacilityJobApplicationLogic.mlua` |
| 성장·스킬 선택 use case | `Application/GrowthApplicationLogic.mlua` |
| Alliance·Season use case | `EndgameApplicationLogic.mlua` |
| 개인 저장 | `PlayerDBManagerComponent.mlua`, `PlayerSaveCoordinatorComponent.mlua` |
| 저장 도메인 매핑 | `PersistenceDomainRegistryLogic.mlua` |
| 정적 데이터 | `MasterDataRepositoryLogic.mlua`, `Data/Catalogs/*.csv` |
| 에셋 교체 | `Data/Catalogs/PresentationAssetData.csv`, `Assets/PresentationAssetCatalogLogic.mlua` |
| 화면 전환 | `UIScreenCoordinatorLogic.mlua`, `UIScreenStateLogic.mlua` |
| 전투 리플레이 View | `ExpeditionPresentationUILogic.mlua` |
| 리플레이 시간축 | `CombatReplayDirectorLogic.mlua` |
| 서버 전투 | `HeadlessCombatLogic.mlua` |

## 파일 크기 기준

- 400줄 초과: 책임 목록을 다시 작성하고 둘 이상의 변경 이유가 있는지 확인합니다.
- 800줄 초과: 새 기능을 직접 추가하지 않고 Application Service, Repository, Presenter, Policy 중 하나로 먼저 추출합니다.
- 1,200줄 초과: 분리 검토 기록을 `Docs/Project_Maintainability_Audit.md`에 남깁니다.
- 2,000줄 이상: 원칙적으로 분리합니다. 단, MSW UUID 바인딩이나 엔진 생명주기 때문에 분리 비용이 더 큰 경우 근거와 대체 완화책을 문서화합니다.

줄 수만으로 분리하지 않습니다. 다음 중 하나가 참일 때 경계를 나눕니다.

1. 서로 다른 실행 공간(ServerOnly/ClientOnly)을 한 클래스가 동시에 조정한다.
2. UI, 도메인 규칙, 저장 구현 중 둘 이상을 직접 소유한다.
3. 변경 이유가 서로 다른 메서드 집합이 독립된 상태를 가진다.
4. 하위 모듈이 상위 UI·Gateway를 역참조한다.
5. 동일 도메인 변경이 매번 여러 무관한 파일을 함께 수정하게 만든다.

## 변경 후 필수 확인

1. 사용자 스크립트 의존 순환 0개
2. `_DataStorageService` 접근이 Persistence 계층에만 존재
3. UI Controller가 Domain Component를 직접 호출하지 않음
4. 새 RUID가 mLua에 하드코딩되지 않음
5. Maker Refresh 후 Build Error 0
6. Play Test에서 변경 모듈의 positive log와 Runtime Error/Warning 0

세부 감사 결과는 `Docs/Project_Maintainability_Audit.md`를 참고합니다.
