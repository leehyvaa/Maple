# Architecture & Dependency Audit — 2026-07-12

## 결과

- 사용자 mLua 스크립트: 74개
- 정적 직접 의존 간선: 93개
- 강결합 순환 집합(SCC): 0개
- 금지된 `M1MVPUILogic → M2ManualDungeonUILogic` 형제 참조: 0개
- 금지된 `M2GrowthLogic ↔ M2LifecycleLogic` 순환: 0개

## 계층 방향

1. UI 입력/표시 façade
2. UI state coordinator 또는 Application use-case
3. 도메인 Logic/Component
4. Master repository / persistence registry
5. MSW DataSet/DataStorage API

하위 계층은 UI façade를 참조하지 않는다. 화면 간 전환은 `M2UIScreenStateLogic`과 `M2UIScreenCoordinatorLogic`이 위에서 조정하며, 형제 화면은 서로 상태를 읽지 않는다.

## 분리된 책임

| 기존 집중점 | 분리 결과 |
|---|---|
| Growth/Lifecycle 공통 캐릭터 규칙 | `M2CharacterDomainLogic` |
| Headless combat 내부 golden 입력 | `M2CombatGoldenFixtureLogic` |
| Bridge 내부 엔드게임 use-case | `M2EndgameApplicationLogic` |
| DBManager의 8개 구체 Component 지식 | `M2PersistenceDomainRegistryLogic` |
| DBManager의 dirty/generation/flush | `PlayerSaveCoordinatorComponent` |
| Navigation의 run-history 상태/렌더링 | `M2RunHistoryPresenterLogic` |

`GameRequestBridgeComponent`와 `M1MVPUILogic`은 메서드 수가 많지만 각각 41개 RPC transport surface와 단일 M1 view surface를 제공하는 façade다. 비즈니스 규칙, 공유 저장소 처리, persistence generation, report projection, replay 시간 진행은 이미 하위 서비스로 내려갔다. 따라서 줄 수만 줄이기 위한 화면/transport 클래스의 임의 분할은 하지 않고, 변경 이유가 다른 책임만 분리했다.

## 저장 정책

- Periodic: dirty key만 `BatchSetAsync`
- UserLeave: dirty key만 `BatchSetAndWait`
- 중요 전이/복구 경계: 8-key `TransactSetAndWait`
- callback은 호출별 generation snapshot이 현재 generation과 같을 때만 clean 처리
- `PlayerDBManagerComponent`는 load/bootstrap, `PlayerSaveCoordinatorComponent`는 save lifecycle을 소유

## 검증

- Maker build Error: 0
- Maker runtime Error/Warning: 0
- `M2-PERSISTENCE DOMAIN_PROBE OK dirtyKeys=1 generation=1`
- `M2-DATA MASTER_READY rules=24`
- `M2-PH10 CONTENT_OK`
- `M2-PH5 GOLDEN_OK`, `M2-PH5 BUDGET_OK`
- `M2-PH9 GROWTH_OK`, `M2-PH9 LIFECYCLE_OK`
- `M2-PH3 LOAD_OK keys=8`, `M1-PH1 HOME_READY`
- replay 종료: `M1-PRESENTATION REPLAY_VISUAL_COMPLETE winner=PARTY tick=139`
