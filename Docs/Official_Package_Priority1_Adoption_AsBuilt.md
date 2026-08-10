# MSW 공식 패키지 1순위 도입 결과서

> 기준 계획: `Docs/Official_Package_Priority1_Adoption_Plan.md`
> 최종 갱신: 2026-08-10
> 범위: RecycleScrollView, MapleStoryToast, UIComponent, SimpleFantasy UI Resource, Collections/PriorityQueue

## 1. 결론

1순위 공식 패키지 5종의 도입과 검토 후 보완을 완료했다. 패키지는 기존 Domain/Application/DataStorage 경계를 침범하지 않고 `Shared/UIShell`, `Shared/Common`, 화면별 Presenter/Binding 경계에 배치했다.

최종 구조는 다음 원칙을 만족한다.

- 공식 패키지 원본 archive 5개의 SHA-256을 manifest와 대조한다.
- production UI와 공식 샘플 reference UI를 명시적으로 분리한다.
- 화면 UUID를 기존 UI Logic에 대량 주입하지 않고 전용 ViewBinding Logic에서 관리한다.
- canonical UI 빌드는 기존 경로의 UUID 변경과 reference UI 수정을 실패로 처리한다.
- Collections는 임의 Struct 생성자가 아니라 공식 `CollectionFactoryLogic:GetPriorityQueue()` 계약으로 생성한다.
- PriorityQueue shadow 비교는 비용뿐 아니라 전체 경로까지 비교하며 불일치 시 legacy 결과를 반환한다.

## 2. 패키지별 최종 반영

| 패키지 | 최종 반영 | 대표 적용처 |
|---|---|---|
| RecycleScrollView | 공식 코어 7개 스크립트와 정적 host 호환 패치 | Dispatch, Maintenance, Mailbox 목록 |
| MapleStoryToast | 공식 표시 Logic과 프로젝트 Presenter | 전역 `ToastGroup`, queue/dedupe/severity 처리 |
| UIComponent | 사용 컨트롤과 StyleLogic/StyleStruct 의존성 폐쇄 | 설정 컨트롤, Shop Pagination, Party HP Progress |
| SimpleFantasy | Core RUID 카탈로그와 화면별 공식 샘플 프로필 | production UI의 패널·카드·슬롯·버튼·HUD·결과 화면 |
| Collections | 공식 PriorityQueue annotation/factory/metatable 부분 도입 | 자동 탐험 Dijkstra와 legacy shadow 검증 |

정확한 포함·제외 목록, 공식 archive 경로, 해시, 로컬 호환 패치는 `tools/msw/package_adoption_manifest.json`이 정본이다.

## 3. Collections/PriorityQueue 구조

- `PriorityQueue.mlua`는 공식 패키지와 같은 annotation 표면만 제공한다.
- 실제 인스턴스는 `CollectionFactoryLogic:GetPriorityQueue()`와 `InitPriorityQueue()`가 만든다.
- 최소 힙의 안정 순서는 `priority → tieKey → insertion sequence`이다.
- 자동 탐험은 새 결과와 legacy 결과의 distance, first hop, ETA, supply, edge count, 전체 route를 비교한다.
- 불일치하면 `DE-PQ MISMATCH ... fallback=LEGACY`를 남기고 반드시 legacy 결과를 반환한다.
- 비교와 route 복원은 `AutoExplorationPriorityQueueShadowLogic`으로 분리해 Pathfinding Domain의 크기 예산을 지킨다.

## 4. UI 구조와 샘플 활용

canonical 명령은 다음 하나다.

```text
node tools/msw/builders/build_priority1_ui_suite.cjs
```

이 빌드는 tracked UI와 멱등 builder를 source of truth로 사용한다. 빈 상태에서 전체 UI를 생성하는 방식은 아니다. `canonical_ui_registry.json`의 `productionUi`만 최종 테마 대상으로 처리하며 다음 reference UI는 수정하지 않는다.

- `DefaultGroup.ui`
- `WoodReferenceButtonGroup.ui`
- `WoodReferenceDefaultGroup.ui`
- `WoodReferenceHUDGroup.ui`
- `WoodReferencePopupGroup.ui`
- `WoodReferenceToastGroup.ui`

SimpleFantasy는 단순 전역 색상 스킨이 아니라 화면별 공식 샘플 프로필을 사용한다. 예를 들어 CharacterInfo는 캐릭터 카드, Shop/PostBox는 상점 카드, Result/StageResult는 보상 슬롯, HUD_Adventure는 탐험 HUD 역할에 매핑된다. 샘플 UUID·샘플 데이터·화면 전체 복제는 사용하지 않는다.

canonical 빌드의 재발 방지 장치는 다음과 같다.

- 기존에 존재한 동일 EntityPath의 UUID가 바뀌면 실패한다.
- reference-only UI의 파일 해시가 바뀌면 실패한다.
- Mailbox 기본 빌더는 이미 존재하는 recycle `ItemTemplate`을 보존한다.
- 최종 단계에서 7개 전용 ViewBinding Logic을 다시 생성한다.

## 5. ViewBinding 계층

기존 7개 UI Logic에 있던 278개 EntityPath 복구 대입은 다음 전용 adapter로 이동했다.

- `AutoExplorationUIViewBindingLogic`
- `ExpeditionDispatchUIViewBindingLogic`
- `ExpeditionPresentationUIViewBindingLogic`
- `HeadquartersUIViewBindingLogic`
- `ManualExplorationUIViewBindingLogic`
- `RewardSummaryUIViewBindingLogic`
- `ShopUIViewBindingLogic`

각 UI Logic의 `OnBeginPlay()`에는 `_...UIViewBindingLogic:Bind(self)` 호출만 남는다. 생성기는 `tools/msw/generate_priority1_view_bindings.cjs`이며 이전 marker 기반 복구 스크립트는 제거했다.

## 6. 검토에서 발견된 세부 결함 보완

- Dispatch의 runtime 이름을 builder와 동일한 `Star1..Star5`로 통일하고 승급 상한을 5로 수정했다.
- Toast에 빈 decoration RUID를 넘기면 정적 UI host가 가진 SimpleFantasy 장식을 유지하도록 바꿨다. `MiddleDeco` 배경은 더 이상 숨겨지지 않는다.
- UIComponent의 CheckBox/RadioButton/Switch/Toggle이 참조하는 StyleLogic, Style component, StyleStruct 9개를 포함했다.
- 공식 StyleLogic의 제외 대상 `Util` 의존성은 동일 의미의 nil/빈 문자열 검사로 제거했다.
- Maker가 사용자 StyleStruct 파라미터 선언을 `LEA 4002`로 거부하므로 네 `SetStyleStruct` 경계만 `any`로 호환 처리했다. 내부 StyleStruct 데이터는 유지된다.
- reference UI는 UI QA와 production entity budget 계산에서도 제외한다.

## 7. 자동 감사

```text
node tools/msw/audit_priority1_adoption.cjs
```

최종 결과:

- `ok=true`
- package count 5
- 공식 archive SHA-256 5개 검증 완료
- Dispatch 57, Maintenance 139, Mailbox 16, Shop 54, Headquarters 158, Party HUD 109, Toast 7 entities
- 누락·금지 파일·공식 factory 계약·전체 route fallback·별 이름·Toast 장식·스타일 의존성·reference 경계·ViewBinding 구조 실패 0

전체 `audit_release.cjs`에는 이번 패키지 도입과 무관한 기존 프로젝트 실패가 남아 있다. 다만 이번 보완으로 발생했던 PriorityQueue/StyleLogic method budget, COMPONENT→UISHELL 역할 위반, reference UI 최대 entity 오염, 새 Logic codeblock pairing 문제는 manifest의 정확한 공식 예외 또는 Maker refresh로 정리했다.

## 8. Maker 검증

최종 검증 순서:

```text
maker_refresh_workspace
maker_logs(kind="build")
maker_play
maker_execute_script
maker_logs(kind="normal")
maker_stop
```

최종 실측 결과:

- Build log: 432건, `Error 0`
- Runtime log: 3107건, `Error 0`
- ViewBinding: 7개 adapter, 총 278 bindings 적용 로그 확인
- PriorityQueue: `order=A>B`, `route=S>A>B`, `empty=true`
- `OPEN_MANAGEMENT`: `layer=MODAL screen=MANAGEMENT`
- `OPEN_SHOP`: `layer=MODAL screen=SHOP`
- `OPEN_MAILBOX`: `layer=MODAL screen=MAILBOX`
- `OPEN_DUNGEON_EXPEDITION`: `layer=MODAL screen=DUNGEON_EXPEDITION`
- UI component: `recycler=true`, `star1=true`, `star5=true`, `compound=true`
- Toast: `visible=true`, `middleDeco=true`

모든 화면 진입은 뷰의 `Open()` 직접 호출이 아니라 `_UIScreenStateLogic:Navigate(...)` 경로로 검증했다.

## 9. 운영 규칙

1. production UI 변경은 개별 builder와 `refactor_priority1_ui.cjs`에 반영한다.
2. 최종 상태는 반드시 canonical 명령으로 재생성한다.
3. 이어서 Priority-1 감사를 실행한다.
4. Maker refresh 후 build error 0과 실제 Navigate 소유권을 확인한다.
5. 공식 패키지 업데이트 시 archive 해시, allowlist, dependency closure, local patches를 manifest에서 먼저 비교한다.
6. reference-only UI를 production finalizer나 production 예산에 다시 포함하지 않는다.
7. UI UUID 경로 복구 코드를 화면 Logic 본문에 직접 생성하지 않는다.

## 10. 2026-08-10 레거시 정리 및 최종 검증

이번 정리는 1순위 패키지 전환 뒤에도 남아 있던 이중 구조를 제거하고, 공식 패키지 기반 경로만 운영 경로로 남기는 데 초점을 맞췄다.

- Dispatch, Maintenance, Mailbox의 고정 셀 배열과 숨김 fallback 셀을 제거했다. 각 목록은 `RecycleScrollView`의 단일 `ItemTemplate`과 실제 셀 바인딩 연결만 유지한다.
- Maintenance의 `Guardian/Scout/Mage` 순환 버튼·아바타와 관련 DTO·인덱스 전환 메서드를 제거했다. 실데이터 roster와 단일 `CharacterAvatar`가 유일한 표시 경로다.
- Shop의 미사용 이전/다음 페이지 메서드와 Headquarters의 미사용 언어 드롭다운 토글 메서드를 제거했다.
- 공식 SimpleFantasy `.model`의 `ContentProto.Json.Children`를 직접 파싱해 화면별 구조 특징과 SHA-256 증거를 감사한다. 파일명만 참고하는 방식은 사용하지 않는다.
- 빈 RUID로 남아 있던 비기능 장식 9개를 UIBuilder 경로로 제거하고, 제목·닫기·핵심 터치 영역·본문 글자 크기를 일관되게 정규화했다.
- 패키지에서 받은 미사용 UIComponent 15종은 향후 사용 가능성을 위해 의도적으로 보존했다. 감사 스크립트와 manifest도 이 파일들의 존재를 계속 요구한다.
- PriorityQueue는 공식 그래프 3종, 결정적 closure/risk seed 9종, 256노드 합성 그래프를 포함한 8,470개 비교 사례에서 legacy 구현과 거리·첫 노드·전체 경로가 일치했다. 안전 fallback은 한 릴리스 동안 유지한다.

최종 검증 결과:

- `build_priority1_ui_suite.cjs`: 17개 canonical builder 성공, UUID identity/reference boundary guard 통과
- `audit_priority1_adoption.cjs`: 실패 0
- `audit_ui_qa.cjs`: 실패 0, 경고 0
- Maker refresh/build: Error 0, Warning 0
- Maker runtime: 화면 소유권 `MODAL/MANAGEMENT`, `MODAL/MAILBOX`, `MODAL/SHOP` 확인
- RecycleScrollView: 0/1/30/31개 경계값과 끝↔처음 빠른 재바인딩 성공
- 런타임 레거시 노드: Maintenance 0, Dispatch 0, Mailbox 0; 각 canonical `ItemTemplate` 존재
- PriorityQueue 런타임 smoke: `A>B`, route `S>A>B`, empty `true`
