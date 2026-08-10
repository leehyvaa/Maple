# MSW 공식 패키지 1순위 도입 결과서

> 구현 기준: `Docs/Official_Package_Priority1_Adoption_Plan.md`  
> 완료일: 2026-08-10  
> 범위: RecycleScrollView, MapleStoryToast, UIComponent 선별 도입, SimpleFantasy UI Resource, Collections/PriorityQueue

## 1. 결론

계획서의 1순위 패키지 5종을 프로젝트 경계에 맞게 도입했다. UI 패키지는 `Shared/UIShell`, 순수 자료구조는 `Shared/Common`에 배치했으며 Domain/Application/DataStorage 경계는 변경하지 않았다. 모든 생산 UI는 공통 SimpleFantasy 토큰을 사용하는 정본 빌드 경로로 통합했다.

공식 샘플의 테스트용 Logic, Util, 샘플 데이터와 화면 전체 복제는 포함하지 않았다. 공식 코어와 필요한 의존성만 허용 목록으로 가져왔고, 기존 `_UIScreenStateLogic`/`_UIScreenCoordinatorLogic`의 `Navigate` 소유권 모델을 유지했다.

## 2. 도입 내역

| 패키지 | 프로젝트 반영 | 주요 적용처 |
|---|---|---|
| RecycleScrollView | 코어 7개 스크립트와 의존 구조 | Dispatch 캐릭터 목록, Maintenance 로스터, Mailbox 목록 |
| MapleStoryToast | 공식 표시 Logic + 프로젝트 Presenter | 전역 `ToastGroup`, locale/severity/queue/dedupe/backlog 처리 |
| UIComponent | 의존성 폐쇄를 포함한 선별 23개 타입 | 설정 Dropdown/Selector/Slider/Toggle/Spinner, Shop Pagination, Party HP Progress |
| SimpleFantasy | RUID 카탈로그·테마 토큰·archetype | 23개 UI의 패널·버튼·카드·슬롯·HUD·Toast 시각 언어 |
| Collections | PriorityQueue 한정 | 자동 탐험 Dijkstra 기본 경로와 legacy shadow 비교 |

공식 원본 아카이브 식별값은 `tools/msw/package_adoption_manifest.json`에 기록했다.

- RecycleScrollView: `4633...A82`
- MapleStoryToast: `3C60...983`
- UIComponent: `4B8F...6AA`
- SimpleFantasy: `A95A...C939`
- Collections: `7C20...09F2`

공식 Collections의 PriorityQueue 본문은 배포본에서 실행 가능한 구현이 없는 stub이어서, 공개 API와 안정적인 최소 힙 동작을 보존하는 프로젝트 구현을 사용했다. 동일 priority에서는 `tieKey`, 그 다음 삽입 순서로 결정성을 보장한다.

## 3. 구조 변경

### 3.1 공통 패키지 계층

- `RootDesk/MyDesk/Shared/UIShell/`: RecycleScrollView, Toast, UIComponent 코어
- `RootDesk/MyDesk/Shared/Common/PriorityQueue.mlua`: 순수 min-heap 자료구조
- `tools/msw/package_adoption_manifest.json`: 출처·해시·허용 목록·로컬 수정 경계
- `tools/msw/class_roles.csv`: 새 클래스 32개의 역할 등록

### 3.2 정본 UI 빌드

정본 명령은 다음 하나다.

```text
node tools/msw/builders/build_priority1_ui_suite.cjs
```

이 명령은 화면별 기존 UI를 `UIBuilder.read()`로 열어 엔티티 ID를 보존하고, 화면 구조를 갱신한 뒤 SimpleFantasy 최종 테마와 공식 컴포넌트를 적용한다. 마지막으로 현재 UI 경로를 기준으로 7개 핵심 Logic의 278개 UUID 바인딩 복구 코드를 재생성한다.

관련 파일:

- `tools/msw/builders/lib/dungeon_explorers_theme.cjs`
- `tools/msw/builders/lib/simplefantasy_catalog.cjs`
- `tools/msw/builders/lib/ui_archetypes.cjs`
- `tools/msw/builders/refactor_priority1_ui.cjs`
- `tools/msw/recover_priority1_ui_bindings.cjs`
- `tools/msw/builders/canonical_ui_registry.json`

바인딩 복구는 정본 빌더가 Maker 밖에서 실행된 뒤 기존 `@Logic` 직렬화 값이 이전 UUID를 유지하는 경우에도, `OnBeginPlay`에서 정본 EntityPath로 현재 컴포넌트를 다시 연결한다. 화면 진입은 계속 `Navigate`만 사용한다.

## 4. 화면별 결과

| 화면 | 적용 결과 | 최종 엔티티 수 |
|---|---|---:|
| ExpeditionDispatchUI | 정적 MemberButton 30개 제거, 단일 ItemTemplate + RecycleScrollView | 57 |
| ExpeditionMaintenanceUI | 정적 로스터를 단일 ItemTemplate + RecycleScrollView로 대체 | 145 |
| MailboxUI | 정적 메일 버튼을 재활용 목록으로 대체 | 16 |
| HeadquartersUI | 공식 Dropdown, HorizontalSelector, Slider, CompoundButton, Spinner와 Settings 화면 | 158 |
| ShopUI | 공식 UICenteredPagination | 54 |
| PartyStatusHudUI | 6개 HPBar를 공식 UIFilledProgressBar로 교체 | 109 |
| ToastGroup | 공식 MapleStoryToast 전역 host | 7 |

그 밖의 CharacterDetail, Facility, SeasonPass, SkillChoice, TransferMarket, Manual/Auto Exploration, Result/Presentation 및 공통 그룹에도 같은 SimpleFantasy 토큰을 적용했다. 공식 샘플 화면 전체를 복사하지 않고 패널 계층, 카드/슬롯 간격, 버튼 상태, HUD/결과 화면의 시각 문법을 기존 기능 구조에 이식했다.

## 5. 런타임 동작

### RecycleScrollView

- Presenter가 DTO 목록을 보유하고 `onUpdateCell`에서 재사용 셀을 완전히 다시 바인딩한다.
- Dispatch/Maintenance/Mailbox 모두 단일 물리 템플릿과 제한된 활성 셀만 사용한다.
- 기존 정적 버튼 참조는 생산 경로에서 제거했으며 Maintenance의 일부 이름은 호환 목적으로 비활성 엔티티만 유지한다.

### Toast

- `ToastPresenterLogic`이 locale key/args, severity, 중복 키, 최대 backlog 8, 교체와 순차 표시를 담당한다.
- 중요한 확인/결정 모달은 기존 Popup을 유지하고, 짧은 피드백만 Toast로 통합했다.

### UIComponent

- 공식 컨트롤은 표시와 입력 상태만 소유한다.
- 설정값과 구매/탐험 같은 결정은 기존 Application/Domain API를 통해 처리한다.
- HP 값은 기존 0~10000 basis point 계약을 유지하고 Progress의 MaxValue도 10000으로 맞췄다.

### PriorityQueue

- 새 PriorityQueue Dijkstra가 기본 실행 경로다.
- legacy 탐색을 shadow로 함께 실행해 path, first hop, cost10, ETA, supply, edge 수를 비교한다.
- 불일치 시 `DE-PQ MISMATCH`를 기록하고 legacy 결과를 안전한 fallback으로 사용할 수 있다.

## 6. 자동 검사

```text
node tools/msw/audit_priority1_adoption.cjs
```

결과: `ok=true`, 패키지 5종 등록, 핵심 UI 구조와 엔티티 수 모두 통과했다. 이 검사는 `audit_release.cjs`의 정식 gate 목록에도 연결했다.

전체 release audit은 322 `.mlua` / 322 `.codeblock` 쌍을 확인한다. 현재 전체 gate에는 이번 패키지 작업과 무관한 기존 실패 115건이 남아 있으나, `PRIORITY1_ADOPTION_AUDIT_FAILED`와 미연결 gate 실패는 0건이다. 공식 패키지의 긴 원본 메서드 3개는 출처와 정확한 메서드 이름을 manifest에 기록한 제한적 예외로만 처리했다.

## 7. Maker 실측

최종 정본 빌드 재실행 후 다음 순서를 수행했다.

```text
maker_refresh_workspace
maker_logs(kind="build")
maker_play
maker_execute_script + maker_logs(kind="normal")
maker_stop
```

확인 결과:

- Build log: 440건, `Error 0`
- `OPEN_PRODUCT_HOME`: `layer=MODAL screen=PRODUCT_HOME`
- `OPEN_MANAGEMENT`: `layer=MODAL screen=MANAGEMENT`, runtime error 0
- `OPEN_SHOP`: `layer=MODAL screen=SHOP`, runtime error 0
- `OPEN_MAILBOX`: `layer=MODAL screen=MAILBOX`, runtime error 0
- `OPEN_DUNGEON_EXPEDITION`: `layer=MODAL screen=DUNGEON_EXPEDITION`, runtime error 0
- 공식 설정 컨트롤: Dropdown/Selector/Slider/Spinner 모두 runtime component 존재
- 통합 스모크: `recycle=true`, `pagination=true`, `progress=true`, `fill=0.375`, `pq=A>B`, `toast=true`
- 바인딩 복구: 7개 Logic, 278개 binding 적용 로그 확인

PC 1920×1080 Maker 화면에서 Headquarters Settings와 Management 화면의 대분류 레이아웃을 확인했다. 작은 텍스트와 선택 상태는 스크린샷으로 판정하지 않고 런타임 로그로 확인했다. Mobile은 UIBuilder anchor/reserved-zone lint를 통과 경계로 사용했으며, 실제 기기별 폰트/터치 감각은 출시 전 기기 QA 항목으로 유지한다.

## 8. 운영 규칙

1. UI 변경 후 개별 migration을 누적하지 말고 화면별 base builder와 `refactor_priority1_ui.cjs`에 흡수한다.
2. 최종 상태는 반드시 `build_priority1_ui_suite.cjs`로 재생성한다.
3. 이어서 `audit_priority1_adoption.cjs`를 실행한다.
4. Maker Refresh 후 Build Error 0과 실제 `Navigate` 소유권을 확인한다.
5. 공식 패키지를 업데이트할 때는 manifest의 해시와 allowlist를 먼저 비교하고, 샘플/Util을 자동으로 추가하지 않는다.
6. `tools/msw/recover_priority1_ui_bindings.cjs`가 생성한 marker 블록은 수동 편집하지 않는다.

## 9. 롤백 경계

- UI 패키지는 기존 DTO/Application 호출을 바꾸지 않았으므로 화면별 builder에서 공식 컴포넌트 subtree를 제거하고 기존 presenter branch를 되살릴 수 있다.
- Toast는 기존 중요 모달을 제거하지 않았으므로 `ToastPresenterLogic` 호출만 차단해도 결정 흐름은 보존된다.
- PriorityQueue는 legacy 구현을 유지하므로 shadow 불일치 시 즉시 legacy 결과로 복귀할 수 있다.

