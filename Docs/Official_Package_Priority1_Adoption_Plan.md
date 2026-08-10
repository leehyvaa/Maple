# MSW 공식 패키지 1순위 도입·대체 상세 계획서

> 문서 상태: 실행 전 계획(초안 확정본)  
> 작성일: 2026-08-10  
> 대상 프로젝트: DungeonExplorers  
> 선행 분석: `Docs/패키지 추가할 계획.txt`  
> 범위: 1순위 공식 패키지 5종의 도입, 기존 구조 대체, 공식 샘플 UI 적극 재사용

## AI 작업자용 재개 지침

- 이 문서를 이어서 구현할 때는 먼저 `msw-general`, `msw-ui-system`, `msw-planning`을 로드한다.
- 체크리스트 상태를 바꾸기 전 `msw-planning/references/build-management.md`를 다시 전부 읽는다.
- 스크립트 작업에는 `msw-scripting`, 표준 시스템 도입에는 `msw-packages`를 함께 로드한다.
- `.ui`, `.model`, `.map`은 해당 빌더로만 수정한다. 원시 JSON을 직접 편집하지 않는다.
- 화면 진입 검증은 뷰 로직의 `Open()` 직접 호출이 아니라 `_UIScreenStateLogic:Navigate(...)`로 수행한다.
- 구현 완료 판정은 Maker의 Refresh → Build log → Play → Normal log → Stop 순서로 검증한 뒤에만 내린다.
- 이 문서는 설계와 실행 순서를 확정하는 문서다. 아직 아래 체크박스는 구현 완료를 뜻하지 않는다.

---

## 1. 문서 목적

이 계획의 목적은 MSW 공식 패키지를 단순히 프로젝트에 추가하는 것이 아니다. 다음 세 가지를 동시에 달성하는 것이 목표다.

1. 공식 패키지가 이미 해결한 범용 UI·자료구조 문제를 프로젝트 자체 구현에서 제거한다.
2. 공식 `SimpleFantasy` 샘플이 제공하는 화면 구성, 시각 자원, 슬롯·카드·패널 문법을 적극 활용해 현재 UI의 시각 완성도를 끌어올린다.
3. 공식 샘플을 사용하더라도 DungeonExplorers의 기존 아키텍처, 내비게이션, 로컬라이징, 저장 경계는 그대로 보존한다.

따라서 본 계획은 다음 원칙을 따른다.

- 공식 패키지의 **범용 코어는 채택**한다.
- 공식 패키지의 **샘플 화면은 시각·구조 원본으로 적극 활용**한다.
- 샘플의 테스트 로직, 직접 경로 조회, 직접 화면 Enable, 중복 Util은 가져오지 않는다.
- 기존 도메인 로직을 패키지 UI에 종속시키지 않는다.
- 완성된 화면을 한 번에 갈아엎지 않고, 어댑터와 병행 경로로 검증한 후 기존 구현을 제거한다.

## 2. 대상 1순위 목록과 최종 판정

| 우선순위 | 공식 패키지 | 판정 | 프로젝트에서 맡길 책임 |
|---:|---|---|---|
| 1 | RecycleScrollView | 즉시 도입 | 대량 캐릭터·메일 목록의 가상화, 정적 반복 셀 제거 |
| 1 | MapleStoryToast | 즉시 도입 | 비모달 알림 표시, 크기·페이드·장식 처리 |
| 1 | UIComponent | 선별 도입 | Dropdown, Pagination, Spinner, Selector, Progress, Slider, Toggle |
| 1 | SimpleFantasy UI Resource | 시각 표준으로 도입 | 패널·버튼·슬롯·카드·HUD·상점·우편·결과 화면의 공식 시각 문법 |
| 1 | Collections / PriorityQueue | 최소 범위 도입 | 자동 탐험 경로 탐색의 최소 후보 선택 자료구조 |

### 2.1 이번 도입에서 하지 않는 일

- UIComponent 45개 스크립트와 93개 모델을 전량 복사하지 않는다.
- Collections 전체를 프로젝트 공용 자료구조 계층으로 만들지 않는다.
- 공식 Shop, Inventory, PlayerData 같은 샘플을 근거로 현재 도메인·저장 구조를 교체하지 않는다.
- SimpleFantasy의 대형 샘플 모델을 완성 화면으로 통째로 삽입하지 않는다.
- 패키지의 `Util.mlua`, 관리자 도구, 테스트 컴포넌트, 샘플 버튼 로직을 중복 도입하지 않는다.
- 기존 `NoticePopupLogic`을 Toast로 바꾸지 않는다. 확인이 필요한 모달과 순간 알림은 역할이 다르다.
- 맵, 전투, 탐험 규칙, 저장 포맷은 이번 범위에 포함하지 않는다.

### 2.2 패키지 원본과 프로젝트 반입 경계

공식 원본은 아래 경로를 읽기 전용 기준점으로 사용한다.

| 패키지 | 공식 원본 경로 |
|---|---|
| RecycleScrollView | `C:/레퍼런스자료/패키지/recyclescrollview-package/` |
| MapleStoryToast | `C:/레퍼런스자료/패키지/maplestory-toast-package/` |
| UIComponent | `C:/레퍼런스자료/패키지/ui-component-package/` |
| SimpleFantasy | `C:/레퍼런스자료/패키지/ui-resource-simplefantasy-package/` |
| Collections | `C:/레퍼런스자료/패키지/collections-package/` |

원본 폴더 안의 파일은 수정하지 않는다. 채택한 `.mlua`는 `RootDesk/MyDesk/` 아래, 새 `.model`은 `RootDesk/MyDesk/Models/` 아래에 배치하고 Maker Refresh로 등록한다. `.ui`는 기존 `ui/` 화면을 UIBuilder로 재생성한다. 반입 시에는 원본 상대 경로, 원본 파일명, 원본 해시, 프로젝트 대상 경로, 수정 여부를 manifest에 기록해 이후 공식 패키지 업데이트와 비교할 수 있게 한다.

이 문서는 기존 GDD를 대체하지 않는 UI·인프라 하위 실행 계획이다. 실제 구현이 완료되기 전에는 `Archive/As-built.md`의 완료 상태를 변경하지 않는다.

---

## 3. 현재 상태와 구조적 문제

## 3.1 아키텍처 현황

현재 프로젝트의 핵심 의존 방향은 다음과 같다.

```text
UI / Bridge
    ↓
Application
    ↓
Domain / Policy / Catalog
    ↓
PersistenceUnitOfWork / Aggregate
    ↓
Storage Port
    ↓
DataStorage
```

공식 패키지는 이 구조의 바깥쪽에만 배치한다.

```text
도메인 결과 / Presentation DTO
            ↓
프로젝트 UI 어댑터·뷰 로직
            ↓
공식 UI 패키지 코어 및 SimpleFantasy 자원
```

PriorityQueue만 예외적으로 순수 자료구조이므로 자동 탐험 Domain 내부 구현 세부사항으로 들어간다. Queue 객체 자체는 RPC, Sync, DataStorage, 프레젠테이션 DTO 경계를 통과하지 않는다.

## 3.2 UI 기준선

UIBuilder로 확인한 주요 화면의 현재 엔티티 수는 다음과 같다.

| 화면 | 현재 엔티티 수 | 주요 문제 |
|---|---:|---|
| ExpeditionDispatchUI | 260 | MemberButton 30개가 정적으로 반복됨 |
| ExpeditionMaintenanceUI | 173 | RosterButton 30개가 정적으로 반복됨 |
| HeadquartersUI | 155 | 스타일 혼재, 언어 선택 버튼 8개 정적 구성, 로컬 Toast 보유 |
| ManualExplorationUI | 134 | 기능은 갖췄으나 공식 HUD 문법과 시각 통일 필요 |
| PartyStatusHudUI | 109 | 고정 파티 슬롯은 타당하나 시각 통일 필요 |
| ExpeditionPresentationUI | 99 | 공식 Result/StageResult 샘플 활용 여지가 큼 |
| ShopUI | 53 | ProductCard 6개 정적, 페이지 전환 UI 자체 구현 |
| CharacterDetailUI | 39 | 공식 CharacterInfo와 직접 대응 |
| MailboxUI | 25 | MailButton 8개 정적, 공식 PostBox와 직접 대응 |
| SeasonPassUI | 26 | 공식 SpecialPass와 직접 대응 |
| SkillChoiceUI | 25 | 공식 SkillSelect와 직접 대응 |
| ToastGroup | 2 | 표현 자체는 작지만 기능이 화면별로 분산됨 |

추가 기준선:

- 전체 `.mlua`: 약 290개, 약 91,488줄.
- `.ui`: 23개.
- 현재 릴리스 감사에서 대형 UI 클래스와 UI 엔티티 수 관련 실패가 존재한다.
- `WoodReferencePopupGroup.ui`는 435개 엔티티다. 참고 템플릿이지, 최종 화면에 통째로 복사할 대상이 아니다.
- 장비·성장 재료 일부는 이미 GridView와 단일 슬롯 템플릿을 사용한다. 이 부분은 RecycleScrollView로 억지 교체하지 않는다.

## 3.3 현재 UI 제작 방식의 핵심 문제

1. 같은 종류의 캐릭터 셀이 화면마다 별도로 30개씩 생성되어 있다.
2. 화면별 기능 추가 과정에서 원본 builder와 후속 migration이 누적되어 단일 생성 원본이 불명확하다.
3. Wood 계열, Blue window 계열, 독자 패널이 혼재하여 한 게임처럼 보이는 시각 문법이 약하다.
4. 범용 컨트롤의 상태 처리까지 화면 로직이 직접 담당해 뷰 클래스가 비대해진다.
5. 기능은 동작해도 카드 간격, 제목 계층, 닫기 버튼, 선택 상태, 희귀도 프레임 같은 완성도 요소가 화면마다 다르다.

---

## 4. 확정 설계 원칙

## 4.1 하나의 시각 체계만 사용한다

최종 시각 체계는 다음 두 출처를 결합하되 역할을 명확히 나눈다.

| 역할 | 기준 |
|---|---|
| 화면 정보 구조, 간격, 탭·팝업·HUD 배치 | `msw-ui-system`의 `style-3-wood` 구조 문법 |
| 실제 패널·버튼·슬롯·카드·아이콘 시각 자원 | 공식 `SimpleFantasy` 패키지 |
| 런타임 화면 소유권과 전환 | 기존 `_UIScreenStateLogic` 및 `_UIScreenCoordinatorLogic` |
| 문구와 다국어 | 기존 PresentationCopyCatalog / Locale 경계 |
| 도메인 데이터 | 기존 Application·Domain·DTO |

`style-3-wood`를 선택한 이유는 DungeonExplorers가 전투 액션 UI보다 메뉴·성장·관리·목록 화면이 많은 판타지 경영형 게임이기 때문이다. 다만 Wood 템플릿의 435개짜리 PopupGroup을 복사하지 않고, 구조 규칙만 사용한다.

### 금지 규칙

- 하나의 화면에서 SimpleFantasy 버튼, 기존 Blue 버튼, Wood 버튼을 혼합하지 않는다.
- 공식 샘플의 `Open()` 또는 `Entity.Enable = true`를 화면 진입 수단으로 사용하지 않는다.
- 단순히 예뻐 보인다는 이유로 패키지 샘플 전체를 중첩 삽입하지 않는다.
- 패키지 샘플의 한국어 고정 문구를 런타임 문구로 남기지 않는다.

## 4.2 샘플은 세 단계로 재사용한다

공식 샘플은 다음 우선순위로 활용한다.

1. **RUID 재사용**: 공식 버튼·패널·슬롯·희귀도 프레임을 그대로 사용한다.
2. **서브트리 구조 재사용**: 카드, 캐릭터 정보, 아이템 슬롯, 페이지, 메시지 상세 같은 일부 구조를 UIBuilder 노드로 재구성한다.
3. **화면 골격 재사용**: HUD_Lobby, Shop, PostBox 등의 정보 배치와 계층을 현재 화면의 기능에 맞춰 차용한다.

샘플 모델의 UUID, 테스트 스크립트, 샘플 데이터, 직접 이벤트 연결은 재사용 대상이 아니다.

## 4.3 공식 패키지를 어댑터 뒤에 둔다

```text
기존 UI 이벤트 버스
    ├─ ToastPresenterAdapter ── MapleStoryToast
    ├─ RecycleListAdapter ───── RecycleScrollView
    └─ StandardControlAdapter ─ UIComponent
```

이 구조의 목적은 패키지를 숨기는 것이 아니라 다음을 보장하는 것이다.

- 화면 로직이 패키지의 내부 EntityPath에 직접 의존하지 않는다.
- 공식 패키지를 업데이트해도 도메인 호출부는 바뀌지 않는다.
- 기존 화면과 신규 화면을 한동안 병행해 A/B 검증할 수 있다.
- 로컬라이징, 내비게이션, 화면 소유권 규칙을 한 곳에서 강제한다.

## 4.4 빌더를 단일 생성 원본으로 만든다

현재 `tools/msw/builders/`의 화면 builder와 `tools/msw/migrations/ui_redesign_*.cjs`, `ui_layout_correction.cjs`, `polish_ui_*.cjs`가 누적되어 있다. 새 패키지 도입 전 다음 원칙을 확정한다.

- 각 `.ui`에는 최종 상태를 재생성할 수 있는 canonical builder가 정확히 하나 있어야 한다.
- 기존 migration에서 아직 필요한 변경은 canonical builder로 흡수한다.
- 흡수 완료 후 migration은 기록용으로 남기되 새 UI 생성 과정에서는 실행하지 않는다.
- 새 공식 샘플 기반 디자인을 migration 위에 한 겹 더 덧씌우지 않는다.
- 테마 RUID와 치수는 각 builder에 복사하지 않고 공통 theme module에서 읽는다.

제안 경로:

```text
tools/msw/builders/lib/dungeon_explorers_theme.cjs
tools/msw/builders/lib/simplefantasy_catalog.cjs
tools/msw/builders/lib/ui_archetypes.cjs
```

실제 파일명은 구현 시작 시 기존 도구 구조와 충돌 여부를 확인한 뒤 확정한다.

---

## 5. 공식 SimpleFantasy 활용 설계

## 5.1 패키지 자산 분류

SimpleFantasy는 다음 11개 Core 모델을 제공한다.

| Core 모델 | 활용 계획 |
|---|---|
| Core_Base | 공통 화면 기반, 최소 루트 규칙 참고 |
| Core_BG | 모달·전체 화면 배경 |
| Core_Button | 기본·확인·닫기·뒤로·메뉴·선택 상태 버튼 |
| Core_Card | 캐릭터·상품·보상 카드 |
| Core_ETC | 보조 장식과 기타 공통 자원 |
| Core_Icon | 통화·기능·상태 아이콘 |
| Core_Panel | 제목·설명·입력·스크롤 패널 |
| Core_Slider | 슬라이더 트랙·핸들 |
| Core_Slot | 아이템·장비·캐릭터 슬롯, 희귀도·잠금·선택·수량 상태 |
| Core_Tint | Dim, 상태 Tint, 선택 강조 |
| Core_Unit | 반복 가능한 정보 단위 |

특히 Core_Button은 104개 노드, Core_Slot은 78개 노드이므로 완성 모델을 넣는 대신 필요한 RUID 역할을 카탈로그화한다.

## 5.2 화면별 공식 샘플 대응표

| 현재 화면 | 공식 샘플 | 적극 활용할 부분 | 유지할 프로젝트 고유 부분 |
|---|---|---|---|
| HeadquartersUI | HUD_Lobby, Core_Button, Core_Panel | 상단 계정·통화 바, 주요 메뉴 계층, 배지, 공통 버튼 | 현재 자원 DTO, 화면 액션, 로컬라이징 |
| ExpeditionDispatchUI | AdventureEntrance, ChallengeSelect, CharacterInfo, Core_Card, Core_Slot | 던전 선택 카드, 출정 정보, 캐릭터 셀, 선택 상태 | 출정 정책·검증·Application 호출 |
| ExpeditionMaintenanceUI | Inventory, CharacterInfo, GearItemInfo, SkillDetail, ScrollItemUse, PotentialReset/Select | 캐릭터 헤더, 장비 슬롯, 상세 패널, 성장 아이템 구성 | 장비·성장·부상·승급 도메인 |
| CharacterDetailUI | CharacterInfo | 일러스트·직업·이름·능력치 정보 계층 | 실제 캐릭터 DTO·스탯 계산 |
| ShopUI | Shop, ShopPurchase | 상품 카드, 통화 헤더, 구매 확인 패널, 탭 | 상품 카탈로그·구매 정책·결제 결과 |
| MailboxUI | PostBox | 메시지 리스트, 일괄 수령, 상세 패널, 페이지 | 시장 우편 DTO·수령 Application 호출 |
| SeasonPassUI | SpecialPass | 보상 트랙, 탭, 조건·수령 상태 | 시즌 정책·보상 판정 |
| SkillChoiceUI | SkillSelect, SkillDetail | 스킬 카드, 상세 설명, 선택 강조 | 선택 가능성·스킬 적용 규칙 |
| RewardSummaryUI | Result, StageResult | 등급·보상·경험치 요약 구조 | 실제 정산 DTO와 내비게이션 |
| ExpeditionPresentationUI | StageResult, Result | 전환 계층, 보상 카드, 캐릭터 성장 표시 | 수동·자동 탐험 결과 흐름 |
| PartyStatusHudUI | HUD_Adventure | 체력·상태·버프 배치, 캐릭터 상태 프레임 | 고정 파티 슬롯과 전투 이벤트 |
| ManualExplorationUI | HUD_Adventure | 상단/하단 HUD 문법, 진행·상태 표현 | 조작, 화물 GridView, 탐험 로직 |
| AutoExplorationUI | AdventureEntrance, Result | 진행 카드, 완료 결과 요약 | 자동 탐험 상태와 경로 결과 |
| Settings 영역 | GameOption | 옵션 패널, 섹션, 토글·슬라이더 배치 | 저장 키·설정 적용 로직 |
| 향후 대화 UI | Dialog | Portrait, 본문, 다음, 선택지 구조 | 대화 데이터와 진행 상태 |
| 향후 업적 UI | Achievement | 탭, GridView, 진행률, 보상 | 업적 조건·보상 도메인 |

## 5.3 화면 공통 디자인 토큰

공통 theme module은 최소한 다음 역할을 이름으로 제공한다.

```text
Panel.Screen
Panel.Modal
Panel.Section
Panel.Tooltip
Button.Primary
Button.Secondary
Button.Danger
Button.Close
Button.Back
Button.Tab.Default
Button.Tab.Selected
Slot.Item.Default
Slot.Item.Selected
Slot.Item.Locked
Slot.Character.Default
Slot.Character.Selected
Slot.Rarity.Common~Legendary
Progress.HP
Progress.EXP
Progress.Season
State.Disabled
State.Checked
State.NotificationBadge
Overlay.Dim
Toast.Background
```

각 토큰은 최소한 다음 정보를 가진다.

- ImageRUID.
- ImageType과 필요한 FillCenter/Border 설정.
- 기준 색상과 비활성 Tint.
- 기본 크기와 최소 터치 영역.
- 텍스트 색·Outline·정렬.
- Normal/Pressed/Selected/Disabled 상태 매핑.

Builder는 실제 RUID 문자열을 직접 쓰지 않고 이 토큰을 사용한다. 이 원칙을 지키면 SimpleFantasy 리소스가 업데이트되거나 일부 역할을 교체할 때 한 파일만 수정하면 된다.

## 5.4 SimpleFantasy 가져오기 방식

### 채택 방식

- 공식 패키지 모델은 구조와 RUID의 정본으로 보존한다.
- 프로젝트에서 필요한 모델만 허용 목록으로 관리한다.
- 새 프로젝트 모델이 필요하면 `RootDesk/MyDesk/Models/` 아래에 ModelBuilder로 생성한다.
- 완성 화면은 기존 `ui/*.ui`를 UIBuilder로 재생성한다.
- 공식 샘플 모델의 서브트리를 옮길 때는 새 UUID를 발급하고 기존 스크립트 UUID 바인딩을 다시 주입한다.

### 금지 방식

- 201개 노드인 HUD_Lobby 전체를 HeadquartersUI 내부에 그대로 중첩하지 않는다.
- 149개 노드인 Shop 전체를 기존 ShopUI와 나란히 남기지 않는다.
- 샘플에 들어 있는 Avatar, 가짜 통화, 가짜 아이템 데이터를 런타임 데이터로 사용하지 않는다.
- 패키지의 CoreVersion `26.3`을 현재 프로젝트와 호환된다고 가정하지 않는다. Maker Refresh와 Build로 확인한다.

---

## 6. RecycleScrollView 상세 도입 계획

## 6.1 도입 대상과 비대상

### 1차 대상

| 화면 | 현재 | 목표 |
|---|---|---|
| ExpeditionDispatchUI | MemberButton 30개 정적 작성 | 셀 템플릿 1개 + 보이는 셀/여유 셀만 풀링 |
| ExpeditionMaintenanceUI | RosterButton 30개 정적 작성 | 공통 캐릭터 셀 템플릿 1개 + 풀링 |
| MailboxUI | MailButton 8개 정적 작성 | 메시지 셀 템플릿 1개 + Recycle 또는 GridView 중 실측 선택 |

### 조건부 대상

- 캐릭터 수가 계속 증가하는 TransferMarket 목록.
- 탐험 보고서·이력 목록.
- 장기간 누적되는 우편·로그·전적.

### 비대상

- PartyStatusHud의 고정 파티 슬롯.
- 장비 GridView와 성장 재료 GridView처럼 이미 단일 셀 템플릿을 재활용하는 영역.
- Shop의 첫 6개 고정 추천 상품. 상품 수와 페이지 정책이 확정되기 전에는 Pagination만 표준화한다.

## 6.2 공식 코어 사용 범위

도입 허용 목록:

```text
ChildAlignmentType.mlua
RecycleScrollView.mlua
ScrollAlignmentType.mlua
ScrollBar.mlua
ScrollingType.mlua
ScrollItem.mlua
ScrollLogic.mlua
Model_RecycleScrollView.model
Model_UIScrollViewBar.model
```

도입 제외:

```text
RecycleViewTest.mlua
```

`Model_RecycleScrollView.model`에 붙은 `script.RecycleViewTest`는 반드시 제거하고 프로젝트 어댑터로 교체한다.

## 6.3 패키지 API 활용 방식

사용할 주요 API:

| API | 사용 목적 |
|---|---|
| `SetItem` | SimpleFantasy 기반 셀 템플릿 지정 |
| `SetTotalCount` | 캐릭터·메일 데이터 개수 반영 |
| `onUpdateCell` | 풀에서 재사용된 셀을 DTO에 다시 바인딩 |
| `Refresh` | 필터·정렬·보유 상태 변경 후 갱신 |
| `ScrollToIndex` | 선택 캐릭터 복귀, 필터 후 선택 유지 |
| `Clear` | 화면 세션 종료 시 바인딩과 풀 정리 |
| `SetViewportRectSize` | 화면·해상도별 뷰포트 보정 |

## 6.4 프로젝트 어댑터 설계

제안 구조:

```text
CharacterListPresentationDTO[]
          ↓
RecycleCharacterListAdapter
          ↓ onUpdateCell(index, cell)
CharacterListCellPresenter
          ↓
SimpleFantasy Character Slot subtree
```

셀은 다음 상태를 매번 완전히 다시 설정한다.

- CharacterId.
- 이름·레벨·직업.
- Avatar/Portrait.
- 승급 별.
- 부상·파견·은퇴·선택 가능 상태.
- 선택 표시.
- 잠금·비활성 Tint.
- 클릭 핸들러가 참조하는 현재 CharacterId.

### 필수 불변조건

- 선택 상태는 셀 인덱스가 아니라 CharacterId로 보관한다.
- 재활용 셀에 이전 캐릭터의 Avatar costume, 배지, 별, 핸들러가 남지 않아야 한다.
- 셀이 재바인딩될 때 핸들러를 중복 등록하지 않는다.
- 리스트 정렬 후 같은 CharacterId가 있으면 선택을 유지한다.
- 선택 캐릭터가 제거되면 명시적인 fallback 규칙을 적용한다.
- 빈 셀 또는 범위를 벗어난 index가 전달되어도 오류를 내지 않는다.

## 6.5 ExpeditionDispatchUI 전환

현재 30개의 MemberButton은 각각 Avatar, NameLevelText, PromotionStar 3개, StateBadge를 가진다. 이를 다음 구조로 바꾼다.

```text
MemberListPanel
└─ RecycleScrollView
   ├─ Viewport + Mask
   ├─ Content
   ├─ CharacterCellTemplate
   │  ├─ SimpleFantasy Character Slot/Card
   │  ├─ Avatar
   │  ├─ NameLevel
   │  ├─ PromotionStars
   │  └─ StateBadge
   └─ ScrollBar
```

전환 절차:

- 현재 30개 셀을 생성하는 builder/migration 코드를 먼저 찾고 canonical builder로 합친다.
- 기존 MemberButton 바인딩에서 사용하는 데이터 필드와 클릭 경로를 목록화한다.
- SimpleFantasy `CharacterInfo`, `Core_Card`, `Core_Slot` 중 작은 셀에 필요한 서브트리만 구성한다.
- 임시 병행 플래그로 기존 목록과 Recycle 목록이 같은 DTO를 받도록 한다.
- 선택·필터·파티 배치 결과를 두 목록에서 비교한다.
- 병행 검증을 통과한 뒤 정적 MemberButton01~30과 관련 UUID 바인딩을 제거한다.

목표 지표:

- 정적 캐릭터 셀: 30개 → 템플릿 1개.
- 실제 생성 셀: 뷰포트 표시 수 + overscan으로 제한.
- 전체 UI 엔티티: 260 → 110~140을 1차 목표 범위로 삼되 최종값은 UIBuilder 스냅샷으로 확정.
- 목록 관련 UUID 수와 화면 로직의 셀별 속성 수를 대폭 축소.

## 6.6 ExpeditionMaintenanceUI 전환

- RosterButton01~30을 같은 캐릭터 리스트 인프라로 전환한다.
- Dispatch와 셀 골격을 공유하되 화면별 표시 차이는 variant로 처리한다.
- Maintenance variant는 장비 가능, 성장 가능, 부상, 파견 중 상태를 우선 표시한다.
- 오른쪽 상세 패널은 공식 `CharacterInfo`, `Inventory`, `GearItemInfo` 구조로 재편한다.
- 기존 EquipmentGrid와 GrowthItemGrid는 유지하고 SimpleFantasy Core_Slot으로 스킨만 교체한다.

목표 지표:

- 정적 Roster 셀: 30개 → 템플릿 1개.
- 전체 UI 엔티티: 173 → 120~145를 1차 목표 범위로 삼는다.
- Dispatch와 Maintenance 사이 캐릭터 셀의 공통 builder archetype 비율 80% 이상.

## 6.7 RecycleScrollView 검증 항목

- 마우스 휠, 드래그, 터치 스크롤.
- 첫 항목·마지막 항목·빈 목록·1개 목록·30개 이상 목록.
- 빠른 스크롤 시 Avatar와 텍스트가 뒤섞이지 않음.
- 필터와 정렬 이후 선택 유지.
- 화면을 닫고 다시 열었을 때 이벤트가 중복되지 않음.
- `OnMapLeave`의 `Clear`가 화면 상태와 충돌하지 않음.
- PC 12.8×7.2, Mobile 9.6×5.4 기준에서 뷰포트와 터치 영역 확인.
- UIBuilder 엔티티 수와 스크립트 UUID 바인딩 검사.

---

## 7. MapleStoryToast 상세 도입 계획

## 7.1 역할 경계

MapleStoryToast는 다음 알림에 사용한다.

- 구매·수령·저장 성공.
- 조건 부족, 재화 부족처럼 사용자가 즉시 이해할 수 있는 짧은 실패.
- 새 우편·보상·상태 갱신.
- 시스템성 정보 메시지.

다음에는 사용하지 않는다.

- 사용자의 확인·취소가 필요한 행동.
- 파괴적 행동 확인.
- 긴 설명이나 선택지가 있는 오류.
- 전투 결과와 보상 요약처럼 화면 자체가 필요한 정보.

이들은 기존 `NoticePopupLogic` 또는 전용 결과 화면을 유지한다.

## 7.2 도입 허용 목록

```text
MaplestoryToast.mlua
Model_MaplestoryToast.model
```

도입 제외:

```text
PressToNotify.mlua
Util.mlua
```

공식 Toast 모델은 Left, Middle, InformText, Right, Portrait로 구성되며, 자동 크기 조정·페이드·타이머·장식 기능을 가진다. 이 구조와 RUID를 적극 사용한다.

## 7.3 어댑터 설계

```text
UI / Application 결과
       ↓
UIPresentationEventBusLogic:Publish(...)
       ↓
ToastPresenterLogic
       ↓
MapleStoryToast:Show(...)
```

Toast 이벤트 DTO 제안:

```text
messageKey
args
severity       = INFO | SUCCESS | WARNING | ERROR
duration
dedupeKey
decorationRole
portraitRUID
replacePolicy  = QUEUE | REPLACE_SAME | DROP_DUPLICATE
```

공식 `Show(informSentence, informArgs, informColor, duration, decorationRUIDs, useFading)` 호출은 어댑터 한 곳에서만 수행한다.

## 7.4 로컬라이징 정책

- 이벤트 발행자는 완성 문장 대신 `messageKey`와 `args`를 전달한다.
- ToastPresenter가 기존 PresentationCopyCatalog를 사용해 현재 Locale 문장을 만든다.
- 공식 패키지의 `##` 치환 기능은 최종 표시 보조로만 사용한다.
- 새로운 한국어 원문을 `.mlua`에 직접 추가하지 않는다.
- 수량, 캐릭터명, 아이템명, 재화명은 안전하게 문자열로 변환하고 누락 args를 로그로 확인한다.

## 7.5 큐와 중복 정책

패키지가 단일 활성 Toast를 표시하는 전제에서 프로젝트 어댑터가 큐를 관리한다.

권장 규칙:

- 같은 `dedupeKey`의 진행성 메시지는 `ChangeArgs`로 갱신한다.
- 동일 성공 메시지가 짧은 시간에 반복되면 하나로 합치고 수량을 갱신한다.
- ERROR/WARNING은 INFO보다 먼저 표시한다.
- 최대 대기 수를 제한하고 오래된 INFO부터 버린다.
- 화면 전환 중에도 유지해야 하는 전역 알림과 화면 세션에 종속된 알림을 구분한다.
- 사용자가 수동으로 닫을 필요가 없는 메시지만 Toast에 넣는다.

## 7.6 기존 구현 대체 범위

- `HeadquartersUILogic`의 로컬 `ShowToast`와 타이머를 어댑터 호출로 교체한다.
- `ToastGroup.ui`의 역할을 공식 모델 기반 글로벌 Toast host로 대체하거나, 기존 루트를 host로 재사용한다.
- 화면별로 흩어진 순간 알림을 검색해 동일 이벤트 경로로 통합한다.
- 기존 NoticePopup, 보상 화면, 로딩 Overlay는 제거하지 않는다.

## 7.7 시각 적용

- 공식 Toast 모델의 3분할 배경과 Portrait 구조를 유지한다.
- 배경과 장식은 SimpleFantasy 톤에 맞는 공식 RUID를 우선한다.
- INFO/SUCCESS/WARNING/ERROR는 색상만 바꾸지 말고 아이콘 역할도 함께 달리한다.
- 화면 상단 안전 영역과 모바일 노치를 침범하지 않는다.
- 여러 모달 위에서도 보이되 버튼 입력을 막지 않도록 CanvasGroup과 터치 수신을 확인한다.

## 7.8 검증 항목

- 짧은 문장, 긴 문장, args 0~3개.
- Portrait 있음/없음, 장식 있음/없음.
- Fade 사용/미사용, duration 경계값.
- 같은 dedupeKey 연속 갱신.
- 모달 전환과 화면 전환 중 표시 위치.
- 큐 폭주 시 최대 대기 수와 우선순위.
- HQ의 기존 메시지와 새 메시지의 의미·로컬라이징 동등성.

---

## 8. UIComponent 선별 도입 계획

## 8.1 허용 목록

| 컴포넌트 | 1차 적용 화면 | 도입 이유 |
|---|---|---|
| UIDropdown | Headquarters 설정의 언어 선택 | 8개 정적 옵션 버튼 제거, 선택·열림 상태 표준화 |
| UICenteredPagination | Shop, Mailbox, 이력 화면 | 이전/다음·현재 페이지·총 페이지 처리 표준화 |
| UILoadingSpinner | DataStorage·시장·우편·상점 비동기 대기 | 로딩 중 중복 클릭 방지와 일관된 피드백 |
| UIHorizontalSelector | 던전 난이도·등급·정책 선택 | 좌우 선택형 입력의 상태 처리 표준화 |
| UIFilledProgressBar | HP, EXP, 시즌 패스, 탐험 진행 | 값·Tween·텍스트 표시 일관화 |
| UISlider | 음량 등 연속형 옵션 | native Slider 연결과 시각 표준화 |
| UICompoundButton/Group | 설정 Toggle·Radio | 선택 그룹과 상태 전환 표준화 |

### 보류 목록

| 컴포넌트 | 판정 | 이유 |
|---|---|---|
| UINumberPadInput | 보류 | 28노드 모달이며 현재 수량 입력 흐름에 비해 무거움 |
| 나머지 UIComponent | 필요 시 재평가 | 전량 도입은 의존성과 유지 범위를 불필요하게 키움 |

## 8.2 공통 도입 절차

각 컴포넌트는 다음 절차를 통과해야 한다.

1. 대상 모델과 스크립트의 의존 closure를 계산한다.
2. 같은 이름의 기존 스크립트·Util·이벤트가 있는지 확인한다.
3. 공식 샘플 모델 구조를 ModelBuilder로 확인한다.
4. SimpleFantasy 토큰으로 공식 컨트롤 모델을 다시 스킨한다.
5. 컨트롤 이벤트를 기존 뷰 로직 메서드 또는 프레젠테이션 이벤트 버스에 연결한다.
6. 컨트롤 내부에서 Application/Domain을 직접 호출하지 못하게 한다.
7. 현재 자체 구현과 병행 검증 후 기존 코드를 제거한다.

## 8.3 컴포넌트별 적용 세부안

### UIDropdown

- Headquarters의 8개 언어 버튼을 Dropdown Item 템플릿 하나로 바꾼다.
- 데이터 목록은 Locale 코드와 표시 이름 DTO에서 생성한다.
- 선택 index는 Locale 코드로 다시 검증해 저장 순서 변화에 안전하게 한다.
- Dropdown 열림이 기존 모달 소유권을 침범하지 않는지 확인한다.
- SimpleFantasy `GameOption`의 옵션 행과 버튼 구조를 사용한다.

### UICenteredPagination

- 공식 모델의 Prev, Next, ScrollLayout, Default/Selected Item 구조를 사용한다.
- Shop은 ProductCard 6개를 즉시 Recycle하지 않고 페이지 단위 데이터만 표준화한다.
- Mailbox는 데이터량과 모바일 체감에 따라 Pagination+GridView 또는 Recycle 중 하나를 선택한다.
- 페이지 이벤트는 0/1 기반 인덱스 차이를 어댑터에서 통일한다.

### UILoadingSpinner

- 시장 조회, 우편 수령, 상점 구매, 저장 대기 중 표시한다.
- 표시 중 해당 요청을 재전송하는 버튼을 비활성화한다.
- 모든 실패 경로에서 Spinner가 반드시 종료되도록 request token을 둔다.
- 화면을 떠난 뒤 늦은 응답이 Spinner를 다시 켜지 못하게 세션 ID를 확인한다.

### UIHorizontalSelector

- 던전 난이도, 파견 등급, 성장 정책처럼 작은 유한 목록에만 사용한다.
- 리스트 값 자체가 아니라 안정적인 enum/key를 선택 결과로 전달한다.
- 처음/마지막에서 순환할지 정지할지는 화면별로 명시한다.

### UIFilledProgressBar

- 공식 BackValue, Value, Text 구조를 SimpleFantasy Progress 스타일로 스킨한다.
- 0 나누기, 음수, 최대값 초과를 어댑터에서 clamp한다.
- HP는 급격한 감소, EXP는 누적, 시즌은 단계 진행 등 Tween 정책을 역할별로 분리한다.

### UISlider와 UICompoundButton

- Slider는 음량처럼 연속형 설정에만 사용한다.
- Toggle/Radio는 화면 설정에 사용하고, 구매·파견 같은 도메인 명령 버튼에는 사용하지 않는다.
- 저장 전 preview와 저장 후 확정 상태를 구분한다.

## 8.4 시각 재스킨 원칙

UIComponent의 기능 코어와 상태 전이는 유지하되 모델의 시각은 SimpleFantasy로 맞춘다.

- Pagination 선택 점/버튼 → Core_Button 선택 상태.
- Dropdown 패널/항목 → Core_Panel + Core_Button.
- Spinner 회전 이미지 → SimpleFantasy Icon 중 가독성 높은 단색 자원.
- ProgressBar → SimpleFantasy Core_Slider/Panel 계열.
- Toggle → Core_Button의 Checked/Selected 상태.
- Disabled 상태는 단순 투명도만 낮추지 않고 입력 차단과 설명 피드백을 함께 둔다.

---

## 9. 화면별 리디자인 실행안

## 9.1 공통 화면 골격

관리형 모달은 다음 골격으로 통일한다.

```text
ScreenRoot
├─ Dim / Backdrop
└─ WindowPanel
   ├─ Header
   │  ├─ Title
   │  ├─ Currency / ContextInfo (필요 시)
   │  └─ CloseButton
   ├─ TabBar (필요 시)
   ├─ Content
   │  ├─ List / Grid / MainCard
   │  └─ DetailPanel
   └─ Footer
      ├─ SecondaryAction
      └─ PrimaryAction
```

규칙:

- 제목, 닫기, 주요 행동의 위치를 화면마다 바꾸지 않는다.
- 탭은 선택 상태가 색뿐 아니라 형태·프레임으로도 구분되어야 한다.
- 목록 선택과 최종 행동 버튼 사이에 상세 확인 영역을 둔다.
- 상태 설명은 색상 하나에만 의존하지 않는다.
- 긴 텍스트는 overflow 정책과 최소 글자 크기를 명시한다.

## 9.2 Batch A — 공통 토대, Headquarters, 설정, Toast

### 목표

게임에 들어오자마자 보이는 화면과 전역 컴포넌트를 먼저 고쳐 이후 화면의 기준으로 삼는다.

### 작업

- HUD_Lobby의 상단 계정·통화·메뉴 계층을 Headquarters에 적용한다.
- 현재 기능 버튼을 SimpleFantasy Core_Button 역할로 매핑한다.
- 설정 패널은 GameOption 골격과 UIDropdown/Toggle/Slider를 사용한다.
- 언어 옵션 8개 정적 버튼을 UIDropdown으로 바꾼다.
- MapleStoryToast를 글로벌 host에 연결하고 HQ 로컬 Toast를 제거한다.
- 공통 Primary/Secondary/Close/Tab archetype을 확정한다.
- 다른 화면 builder가 사용할 theme module과 helper를 이 단계에서 확정한다.

### 완료 기준

- Headquarters에서 기존 모든 화면 액션이 동일하게 작동한다.
- 화면 진입은 모두 기존 Navigate 액션을 사용한다.
- 동일 화면에서 다른 테마 버튼이 섞이지 않는다.
- 언어 선택이 Dropdown으로 동작하고 저장·재진입 후 유지된다.
- Toast 성공·실패·중복 메시지 시나리오가 통과한다.

## 9.3 Batch B — Dispatch, Maintenance, CharacterDetail

### 목표

가장 큰 반복 UI를 제거하고 캐릭터 관리 화면을 한 시각 체계로 통일한다.

### 작업

- RecycleScrollView 캐릭터 목록 공통 인프라를 만든다.
- Dispatch의 30개 MemberButton을 제거한다.
- Maintenance의 30개 RosterButton을 제거한다.
- `CharacterInfo` 기반 공통 캐릭터 헤더/상세 archetype을 만든다.
- Maintenance 장비·성장 슬롯은 Core_Slot으로 재스킨한다.
- Dispatch 던전/난이도 선택은 AdventureEntrance·ChallengeSelect 구조를 사용한다.
- 스킬 설명은 SkillDetail 구조를 사용한다.

### 완료 기준

- 0, 1, 30, 30개 초과 캐릭터에서 목록이 정상 동작한다.
- 선택, 파티 배치, 장비, 성장, 승급 결과가 기존과 동등하다.
- 화면 간 같은 캐릭터 상태가 같은 배지·색·프레임으로 표시된다.
- Dispatch/Maintenance 엔티티 수가 목표 범위에 들어오거나 초과 사유가 문서화된다.

## 9.4 Batch C — Shop, Mailbox, SeasonPass, SkillChoice

### 목표

목록·탭·페이지·수령 상태를 공식 샘플과 표준 컨트롤로 통일한다.

### 작업

- Shop/ShopPurchase 구조로 상품 카드와 구매 확인을 재설계한다.
- Pagination을 공식 UIComponent로 교체한다.
- PostBox 구조로 메일 리스트·상세·수령 버튼을 재배치한다.
- 메일 수가 늘어날 경우 RecycleScrollView를 적용한다.
- SpecialPass 구조로 시즌 보상 트랙과 수령 상태를 재설계한다.
- SkillSelect/SkillDetail 구조로 스킬 선택과 상세를 재설계한다.
- 요청 대기에는 LoadingSpinner, 결과에는 Toast 또는 모달을 역할에 맞춰 사용한다.

### 완료 기준

- 구매·수령 중 중복 요청이 발생하지 않는다.
- 페이지와 선택이 데이터 갱신 후 유효한 범위로 보정된다.
- 수령 가능/완료/잠금 상태가 색 외의 표시로 구분된다.
- 가짜 샘플 가격·상품·보상이 남지 않는다.

## 9.5 Batch D — 탐험 HUD와 결과

### 목표

실제 플레이 중 HUD와 결과 화면도 관리 화면과 같은 게임의 일부로 보이게 한다.

### 작업

- HUD_Adventure를 기준으로 PartyStatusHud와 ManualExplorationHUD를 재스킨한다.
- 고정 파티 슬롯은 유지하되 Character Slot 시각을 공통화한다.
- 진행률은 UIFilledProgressBar로 통일한다.
- ExpeditionPresentation/RewardSummary는 Result/StageResult 골격을 사용한다.
- 보상 카드와 경험치·레벨업 표시를 Core_Card/Core_Slot으로 통일한다.
- 자동 탐험 완료 화면도 같은 Result archetype을 사용한다.

### 완료 기준

- 전투/탐험 입력과 UI 터치 영역이 충돌하지 않는다.
- HP·상태·버프가 모바일에서도 판독 가능하다.
- 수동·자동 결과가 같은 보상 시각 언어를 사용한다.
- 결과에서 다음 화면으로 이동하는 Navigate 흐름이 기존과 동등하다.

---

## 10. Collections / PriorityQueue 상세 도입 계획

## 10.1 도입 범위

Collections 패키지에서 다음만 도입한다.

```text
PriorityQueue.mlua
CollectionFactoryLogic의 PriorityQueue 생성에 필요한 최소 부분
PriorityQueue 관련 테스트/샘플의 프로젝트 테스트 포팅
```

Stack, Queue, Set, LinkedList는 현재 구조에서 명백한 대체 대상이 확인될 때까지 가져오지 않는다.

## 10.2 기존 대체 지점

`RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationPathfindingLogic.mlua`의 경로 탐색은 매 단계마다 모든 거리 항목을 훑어 최솟값을 선택한다. 이를 PriorityQueue 기반 frontier로 바꾼다.

현재 개념:

```text
미방문 후보 전체 스캔 → 최솟값 선택 → 이웃 완화 → 반복
```

목표:

```text
PriorityQueue.Enqueue → 최소 우선순위 Dequeue → stale entry 무시 → 이웃 완화
```

## 10.3 결정론 보존

단순 비용만 priority로 사용하면 동일 비용 경로의 선택 순서가 달라질 수 있다. 프로젝트의 기존 first-hop, trace, 경로 선택 결과를 보존하기 위해 다음 중 하나를 채택한다.

1. 기존 tie-break key를 수치 priority에 안전하게 합성한다.
2. Queue value에 cost와 tie-break tuple을 넣고 비교 확장점을 최소 수정한다.
3. 공식 Queue가 숫자 priority만 지원해 완전한 동률 정책을 표현하지 못하면 안정적인 보조 sequence를 사용한다.

어떤 방식이든 다음 결과가 기존과 일치해야 한다.

- 도착 가능 여부.
- 선택 경로.
- 첫 이동 노드.
- `cost10`.
- ETA.
- 보급 소모.
- edge 수.
- 동률 시 결정론적 선택.

## 10.4 안전한 전환 방식

- 먼저 기존 탐색기를 `Legacy` 함수로 보존한다.
- 새 PriorityQueue 탐색기를 별도 함수로 구현한다.
- 개발 검증에서는 동일 입력을 두 구현에 넣어 결과를 비교하는 shadow mode를 둔다.
- 모든 공식 던전 그래프, seed, 막힌 경로, 동일 비용 경로를 golden case로 만든다.
- 차이가 있으면 성능이 좋아도 교체하지 않는다.
- 동등성 확인 후 신규 구현을 기본으로 전환한다.
- 한 릴리스 동안 fallback을 유지한 뒤 legacy를 제거한다.

## 10.5 성능·안전 검증

- 노드 수가 작은 현재 데이터에서 결과 동등성 우선.
- 확대된 synthetic graph에서 전체 스캔 횟수 감소 확인.
- 중복 enqueue로 생긴 stale entry 처리 확인.
- 빈 Queue에서 Dequeue/Peek를 호출하지 않음.
- Queue 객체를 Sync, RPC, DataStorage에 넣지 않음.
- 숫자 priority 범위와 정밀도 확인.

---

## 11. 제안 파일 배치

아래는 구현 시 사용할 제안 구조다. 실제 생성 전 기존 이름 충돌과 package namespace를 다시 확인한다.

```text
RootDesk/MyDesk/
├─ Shared/
│  └─ UI/
│     ├─ Official/
│     │  ├─ RecycleScrollView/
│     │  ├─ MapleStoryToast/
│     │  └─ UIComponent/
│     ├─ Adapter/
│     │  ├─ RecycleCharacterListAdapter.mlua
│     │  ├─ ToastPresenterLogic.mlua
│     │  └─ StandardControlAdapter.mlua
│     └─ Presentation/
│        └─ CharacterListCellPresenter.mlua
├─ Exploration/
│  └─ Auto/Domain/
│     └─ AutoExplorationPathfindingLogic.mlua
└─ Models/
   └─ UI/
      └─ Official/
         ├─ RecycleScrollView/
         ├─ MapleStoryToast/
         └─ SimpleFantasy/

tools/msw/builders/
├─ lib/
│  ├─ dungeon_explorers_theme.cjs
│  ├─ simplefantasy_catalog.cjs
│  └─ ui_archetypes.cjs
└─ build_*.cjs

ui/
└─ 기존 화면 이름 유지, UIBuilder로 재생성
```

### 네임스페이스 규칙

- 공식 소스 이름을 불필요하게 변경하지 않아 업데이트 diff를 읽기 쉽게 한다.
- 프로젝트 어댑터에는 `DE` 또는 명확한 프로젝트 역할 이름을 사용한다.
- 공식 파일과 프로젝트 수정 파일을 같은 폴더에 섞지 않는다.
- 공식 코어를 수정해야 한다면 원본 보존과 수정 사유를 문서화하고, 가능하면 subclass/adapter로 해결한다.

---

## 12. 단계별 실행 체크리스트

## Phase 0 — 기준선 고정과 도입 경계 설정

- [ ] 작업 시작 시 현재 git 상태와 사용자 변경을 확인한다.
- [ ] 5개 패키지의 원본 경로, 버전, 파일 해시 또는 스냅샷 정보를 기록한다.
- [ ] 패키지별 allowlist/denylist를 확정한다.
- [ ] 기존 이름과 충돌하는 `Util`, 이벤트, 모델, Logic을 검색한다.
- [ ] 현재 23개 UI의 UIBuilder 엔티티 수를 기준선 파일로 남긴다.
- [ ] 현재 주요 화면의 Navigate 액션과 화면 소유권을 표로 만든다.
- [ ] 모든 UI builder와 후속 migration의 변경 관계를 조사한다.
- [ ] 각 UI의 canonical builder를 하나로 확정한다.
- [ ] 활성 migration의 필요한 변경을 canonical builder에 흡수한다.
- [ ] `audit_release.cjs` 현재 실패 목록을 보존하고 이번 작업과 관련된 항목을 분류한다.
- [ ] 구현 전 Maker Refresh/Build 기준 Error 수를 기록한다.

완료 게이트:

- 공식 원본과 프로젝트 수정본의 경계가 명확하다.
- 어떤 builder를 실행해야 최종 UI가 재생성되는지 화면마다 한 줄로 답할 수 있다.
- 사용자 기존 변경을 덮어쓰지 않는 작업 기준점이 있다.

## Phase 1 — SimpleFantasy 디자인 시스템

- [ ] SimpleFantasy Core 11종과 적용 대상 Sample의 구조/RUID 카탈로그를 생성한다.
- [ ] Core_Button, Core_Panel, Core_Slot의 역할별 RUID를 theme token으로 정의한다.
- [ ] 글꼴 크기, 색, Outline, 간격, 모서리, 터치 최소 크기를 정의한다.
- [ ] Primary/Secondary/Danger/Close/Back/Tab 버튼 archetype을 만든다.
- [ ] Screen/Modal/Section/Tooltip 패널 archetype을 만든다.
- [ ] Item/Character/Reward 슬롯 archetype을 만든다.
- [ ] 공통 Empty/Loading/Error 상태를 정의한다.
- [ ] `style-3-wood` 구조와 SimpleFantasy 스킨의 결합 샘플을 한 화면에 적용한다.
- [ ] PC와 Mobile에서 텍스트·터치·안전 영역을 확인한다.
- [ ] 테마 혼합 금지 lint 또는 builder 검사 방식을 추가한다.

완료 게이트:

- 신규 화면 builder가 RUID 문자열을 직접 복사하지 않고 토큰을 사용할 수 있다.
- 버튼, 패널, 슬롯, 탭의 기본/선택/비활성 상태가 한 곳에 정의돼 있다.
- 기준 화면 하나가 공식 패키지 품질의 시각 일관성을 보여준다.

## Phase 2 — RecycleScrollView와 캐릭터 목록

- [ ] 공식 코어 7개 스크립트와 2개 모델의 최소 의존성을 가져온다.
- [ ] 샘플 `RecycleViewTest` 컴포넌트를 제거한 생산용 모델을 만든다.
- [ ] SimpleFantasy 기반 CharacterCell archetype을 만든다.
- [ ] 캐릭터 셀 bind/reset/unbind 규약을 구현한다.
- [ ] Dispatch에서 기존 30셀과 신규 Recycle 목록을 병행 연결한다.
- [ ] DTO·선택·정렬·필터 결과 동등성을 로그로 비교한다.
- [ ] Dispatch 신규 목록을 기본으로 전환한다.
- [ ] 검증 후 정적 MemberButton01~30과 바인딩을 제거한다.
- [ ] Maintenance에 같은 인프라와 화면 variant를 적용한다.
- [ ] 검증 후 정적 RosterButton01~30과 바인딩을 제거한다.
- [ ] Mailbox에 Recycle 적용이 유리한지 GridView와 실측 비교한다.
- [ ] UI 엔티티 수와 화면 클래스 크기 변화를 기록한다.

완료 게이트:

- 캐릭터 0/1/30/30+에서 모든 동작이 정상이다.
- 빠른 스크롤·재정렬·재진입 시 상태 누수가 없다.
- Dispatch와 Maintenance의 반복 정적 셀이 제거됐다.

## Phase 3 — MapleStoryToast

- [ ] 공식 Logic과 모델만 가져오고 샘플·Util은 제외한다.
- [ ] 글로벌 Toast host 위치와 SortingLayer/OrderInLayer를 확정한다.
- [ ] Toast 이벤트 DTO와 Presenter 어댑터를 구현한다.
- [ ] Locale key + args 해석을 기존 카탈로그에 연결한다.
- [ ] severity별 SimpleFantasy 아이콘·색·배경을 정의한다.
- [ ] queue, dedupe, replace, max backlog 정책을 구현한다.
- [ ] Headquarters 로컬 Toast를 어댑터로 교체한다.
- [ ] 프로젝트의 다른 순간 알림을 검색해 단계적으로 통합한다.
- [ ] NoticePopup과 Toast의 역할 경계를 테스트로 고정한다.
- [ ] 화면 전환·모달·모바일 안전 영역에서 검증한다.

완료 게이트:

- 순간 알림 경로가 하나로 통합된다.
- raw 한국어 문구와 화면별 타이머 중복이 새로 생기지 않는다.
- 모달 위·화면 전환 중에도 알림이 입력과 화면 소유권을 깨지 않는다.

## Phase 4 — UIComponent 선별 도입

- [ ] UIDropdown 의존 closure를 가져오고 언어 선택에 적용한다.
- [ ] UICenteredPagination을 Shop에 적용한다.
- [ ] Mailbox 페이지 정책에 Pagination 또는 Recycle을 확정한다.
- [ ] UILoadingSpinner를 비동기 요청 공통 상태에 연결한다.
- [ ] UIFilledProgressBar를 역할별 스타일과 clamp 정책으로 래핑한다.
- [ ] UIHorizontalSelector 적용 후보를 하나 선정해 검증한다.
- [ ] UISlider와 UICompoundButton을 GameOption 구조에 적용한다.
- [ ] 모든 공식 컨트롤 모델을 SimpleFantasy 토큰으로 재스킨한다.
- [ ] 공식 컨트롤이 Domain/Application을 직접 호출하지 않는지 검사한다.
- [ ] UINumberPadInput은 실제 필요성이 입증될 때까지 도입하지 않는다.

완료 게이트:

- 자체 구현 Dropdown/Pagination/Spinner의 중복 상태 처리 코드가 제거된다.
- 화면에서 컨트롤 시각과 상호작용이 일관된다.
- 허용 목록 외 UIComponent가 유입되지 않는다.

## Phase 5 — 화면 리디자인 Batch A~D

- [ ] Batch A: Headquarters, Settings, Toast를 완료한다.
- [ ] Batch B: Dispatch, Maintenance, CharacterDetail을 완료한다.
- [ ] Batch C: Shop, Mailbox, SeasonPass, SkillChoice를 완료한다.
- [ ] Batch D: PartyStatusHud, Manual/Auto Exploration, Result를 완료한다.
- [ ] 각 화면에서 공식 샘플과 최종 구조의 대응표를 갱신한다.
- [ ] 각 화면의 기존 UUID 바인딩과 새 바인딩을 비교한다.
- [ ] 각 화면의 Navigate 액션과 뒤로가기 흐름을 검증한다.
- [ ] 각 화면 PC/Mobile 시각 QA를 수행한다.
- [ ] 기존 테마 자원과 사용되지 않는 UI 노드를 검증 후 정리한다.

완료 게이트:

- 핵심 사용자 여정이 하나의 SimpleFantasy 시각 언어를 사용한다.
- 모든 화면이 canonical builder에서 재생성 가능하다.
- 기능 동등성과 내비게이션 소유권이 유지된다.

## Phase 6 — PriorityQueue 경로 탐색 교체

- [ ] 공식 PriorityQueue의 동작과 숫자 priority 제약을 단위 검증한다.
- [ ] 기존 경로 탐색 결과를 golden dataset으로 저장한다.
- [ ] 기존 탐색기를 Legacy 함수로 분리한다.
- [ ] PriorityQueue 기반 탐색기를 병행 구현한다.
- [ ] 동일 입력 A/B shadow 비교 로그를 추가한다.
- [ ] tie-break, first hop, cost10, ETA, supply, edge 결과를 비교한다.
- [ ] 모든 알려진 던전 그래프와 seed에서 동등성을 확인한다.
- [ ] 확대 synthetic graph에서 후보 탐색 비용 감소를 확인한다.
- [ ] 신규 구현을 기본으로 전환하고 한 릴리스 fallback을 유지한다.
- [ ] 안정화 후 Legacy 구현을 제거한다.

완료 게이트:

- 결과 결정론과 게임 밸런스가 완전히 유지된다.
- Queue가 순수 Domain 구현 세부사항으로만 존재한다.

## Phase 7 — 정리와 릴리스 검증

- [ ] 제거 예정 정적 셀·legacy toast·자체 컨트롤이 더 이상 참조되지 않는지 확인한다.
- [ ] 중복 Util, 샘플 테스트 스크립트, 가짜 샘플 데이터를 검사한다.
- [ ] 모든 `.ui`를 canonical builder로 재생성해 diff를 확인한다.
- [ ] UI UUID 바인딩과 스크립트 참조 무결성을 검사한다.
- [ ] `audit_release.cjs`를 실행하고 기준선 대비 회귀를 분류한다.
- [ ] Maker Refresh를 수행한다.
- [ ] Maker build 로그의 Error 델타를 확인한다.
- [ ] Maker Play 후 표준 Navigate 경로로 핵심 화면을 연다.
- [ ] 각 진입에서 `CurrentLayer`와 `CurrentScreen` 소유권 로그를 확인한다.
- [ ] `execute_script` 사용 뒤 Normal log에서 내부 오류를 확인한다.
- [ ] PC/Mobile 핵심 사용자 여정을 검증한다.
- [ ] Maker Stop으로 세션을 종료한다.
- [ ] As-built와 관련 운영 문서를 실제 구현 결과로 갱신한다.

완료 게이트:

- 빌드 Error 증가가 없다.
- 런타임 오류가 없다.
- 모든 핵심 화면 진입이 Navigate 소유권을 증명한다.
- UI 품질, 기능, 성능, 결정론 기준을 모두 충족한다.

---

## 13. 검증 매트릭스

## 13.1 정적 검증

| 검증 | 방법 | 실패 시 조치 |
|---|---|---|
| UI 엔티티 수 | UIBuilder read 결과 비교 | 반복 노드·불필요 샘플 subtree 축소 |
| UUID 바인딩 | builder injectBindings 및 참조 검사 | canonical builder에서 재주입 |
| 패키지 allowlist | 실제 복사 파일과 목록 비교 | 허용 외 파일 제거 전 참조 확인 |
| Raw 문구 | `.mlua`의 신규 고정 문구 감사 | Locale key로 이동 |
| 테마 혼합 | RUID role/catalog 검사 | SimpleFantasy 토큰으로 교체 |
| 의존 방향 | architecture audit | UI→Application 경계로 복구 |
| Builder 단일성 | UI별 생성 명령과 migration 조사 | canonical builder로 흡수 |
| 경로 결정론 | golden result 비교 | 신규 Queue 기본 전환 금지 |

## 13.2 Maker 빌드 검증

표준 순서:

```text
maker_refresh_workspace
→ maker_logs(kind="build")
→ maker_play
→ maker_logs(kind="normal")
→ maker_stop
```

- Refresh 성공만으로 빌드 성공을 주장하지 않는다.
- `execute_script`의 `ok=true`는 내부 실행 성공이 아니다. 반드시 normal log를 확인한다.
- CoreVersion 차이, 모델 등록, script reference 오류는 Maker 결과로 판정한다.

## 13.3 화면 진입 검증

모든 화면은 실제 버튼과 같은 Navigate 경로로 연다.

```lua
_UIScreenStateLogic:Navigate("OPEN_MANAGEMENT", "")
log("CHK layer=" .. tostring(_UIScreenStateLogic.CurrentLayer)
 .. " screen=" .. tostring(_UIScreenStateLogic.CurrentScreen))
```

- 기대 `CurrentLayer`와 `CurrentScreen`이 아니면 이후 화면 관찰은 무효다.
- 패키지 샘플의 직접 `Open()`이나 `Enable=true`는 사용하지 않는다.
- 화면 내부 탭 메서드 직접 호출은 실제 버튼 핸들러와 동일한 경로임을 와이어링 코드로 확인한 경우에만 허용한다.

## 13.4 시각 검증

스크린샷은 화면 전체가 바뀌었는지, 겹침·잘림이 큰 범주에서 발생했는지 확인하는 데만 사용한다. 작은 글자, 아이템명, 선택 상태는 로그나 UI 상태값으로 확인한다.

사람 검토 항목:

- 첫인상에서 같은 게임의 화면으로 보이는가.
- 가장 중요한 행동이 1초 안에 식별되는가.
- 선택/비활성/잠금/수령 완료가 색맹 환경에서도 구분되는가.
- PC와 Mobile에서 글자가 작거나 버튼이 촘촘하지 않은가.
- 스크롤 감도, overscan, 셀 높이가 자연스러운가.
- 공식 샘플의 장점은 남고 샘플 데이터·샘플 느낌은 제거됐는가.

## 13.5 핵심 사용자 여정 회귀

최소 다음 여정을 전부 검증한다.

1. Headquarters → 캐릭터 관리 → 장비/성장 → 복귀.
2. Headquarters → 출정 준비 → 캐릭터 선택 → 출정.
3. 탐험 HUD → 결과 → 보상 요약 → 복귀.
4. Shop → 페이지 변경 → 구매 → Toast/확인 → 재화 갱신.
5. Mailbox → 메시지 선택 → 수령 → 목록/상세 갱신.
6. SeasonPass → 보상 상태 확인 → 수령.
7. Settings → Locale/음량 변경 → 저장 → 재진입.
8. 자동 탐험 경로 계산 → 기존 결과와 신규 PriorityQueue 결과 비교.

---

## 14. 정량 목표

| 지표 | 기준선 | 목표 |
|---|---:|---:|
| Dispatch 정적 캐릭터 셀 | 30 | 1 템플릿 + 제한된 풀 |
| Maintenance 정적 캐릭터 셀 | 30 | 1 템플릿 + 제한된 풀 |
| HQ 언어 옵션 정적 버튼 | 8 | Dropdown item 템플릿 1 |
| Mail 정적 버튼 | 8 | Recycle/Grid item 템플릿 1 |
| Dispatch 전체 엔티티 | 260 | 110~140 1차 목표 |
| Maintenance 전체 엔티티 | 173 | 120~145 1차 목표 |
| 신규 raw 한국어 문구 | 해당 없음 | 0 |
| 화면 직접 Open 진입 | 금지 대상 | 0 |
| 패키지 샘플 테스트 로직 도입 | 해당 없음 | 0 |
| UI당 canonical builder | 불명확/누적 | 정확히 1 |
| PriorityQueue 결과 불일치 | 해당 없음 | 0 |
| Build Error 델타 | 구현 전 측정 | +0 |

엔티티 수 목표는 품질을 희생하는 절대 상한이 아니다. 공식 샘플의 유용한 상태 표현을 살리면서 반복 정적 셀과 중복 배경을 제거했는지 판단하기 위한 범위다. 범위를 초과하면 원인을 기록하고 구조적으로 타당한지 검토한다.

---

## 15. 주요 위험과 대응

| 위험 | 영향 | 대응 |
|---|---|---|
| 패키지 CoreVersion 26.3과 프로젝트 버전 차이 | 등록·직렬화·컴포넌트 오류 | ModelBuilder로 재생성하고 Maker Build 실측 |
| 샘플 UUID/ModelId 중복 | 잘못된 바인딩·등록 실패 | 프로젝트 신규 UUID/ModelId 발급 |
| 샘플 전체 복사로 엔티티 폭증 | 로딩·유지보수·감사 실패 | RUID/서브트리/골격 3단계 재사용 |
| 기존 builder와 migration 재충돌 | 재생성 시 구 디자인 복귀 | canonical builder 선행 정리 |
| 공식 샘플 직접 Enable/Open | 화면이 뒤에 가려지거나 세션 오염 | Navigate·OpenExclusive 경로 유지 |
| Recycle 셀의 상태 누수 | 잘못된 캐릭터·선택·Avatar 표시 | bind/reset/unbind 규약과 빠른 스크롤 테스트 |
| Scroll과 터치 입력 충돌 | 선택 오작동 | drag threshold·touch receive·click cancel 검증 |
| Toast 폭주 | 중요한 알림 누락·화면 방해 | priority, dedupe, backlog 제한 |
| 공식 Util 중복 | 기존 유틸과 이름 충돌 | denylist로 차단, 어댑터에 필요한 최소 기능 작성 |
| Locale 우회 | 한국어 고정·다국어 회귀 | key+args DTO 강제 |
| UIComponent 전량 도입 | 불필요한 45 스크립트/93 모델 유지 | allowlist와 dependency closure |
| PriorityQueue tie 순서 변화 | 게임 결과·밸런스 변화 | golden A/B shadow 비교 |
| 스크린샷 과해석 | 허위 완료 판정 | 상태·텍스트는 로그로 검증 |

---

## 16. 롤백 전략

## 16.1 UI 패키지

- 새 화면은 기존 DTO를 그대로 받게 해 구/신 뷰를 병행 가능하게 한다.
- 화면별 전환 플래그 또는 builder branch는 검증 기간에만 유지한다.
- 신규 화면이 기능 동등성을 통과하기 전 기존 노드와 로직을 삭제하지 않는다.
- 롤백은 도메인이나 저장 포맷을 되돌리는 방식이 아니라 뷰 선택을 기존 경로로 돌리는 방식이어야 한다.

## 16.2 Toast

- 기존 이벤트 발행자는 어댑터만 호출하므로 공식 Toast host 문제가 생기면 fallback presenter로 전환한다.
- 기존 NoticePopup은 제거하지 않으므로 중요한 모달 알림은 영향받지 않는다.

## 16.3 PriorityQueue

- Legacy 탐색기를 최소 한 릴리스 유지한다.
- shadow mismatch가 하나라도 발생하면 자동으로 기존 결과를 사용하고 mismatch 입력을 기록한다.
- 저장 데이터나 외부 DTO가 바뀌지 않으므로 롤백 범위는 탐색 구현 선택에 한정된다.

---

## 17. 완료 정의

이 계획은 패키지 파일을 복사했을 때 완료되는 것이 아니다. 다음 조건을 모두 만족해야 한다.

### 구조

- 공식 패키지가 프로젝트의 UI/Domain 경계를 침범하지 않는다.
- 허용 목록 외 샘플·Util·테스트 코드가 없다.
- 각 UI에 canonical builder가 하나뿐이다.
- Recycle 셀과 공식 컨트롤이 프로젝트 어댑터 뒤에 있다.

### UI 품질

- 핵심 화면이 SimpleFantasy 기반의 하나의 시각 언어를 사용한다.
- 공식 HUD, CharacterInfo, Inventory, Shop, PostBox, SpecialPass, Result 샘플의 장점이 실제 화면에 반영된다.
- 대형 샘플을 통째로 복사해 엔티티 수가 다시 폭증하지 않는다.
- PC와 Mobile에서 정보 계층, 글자, 터치 영역, 스크롤이 실사용 가능한 수준이다.

### 기능

- 기존 Navigate와 화면 소유권이 유지된다.
- 캐릭터 선택, 출정, 정비, 구매, 우편, 시즌 보상, 결과 흐름이 기존과 동등하다.
- Toast와 모달의 역할이 명확하다.
- PriorityQueue 교체 후 경로 결과가 완전히 동일하다.

### 검증

- Builder·정적 감사가 통과하거나 기존 실패와 신규 실패가 명확히 분리된다.
- Maker Build Error 델타가 +0이다.
- Maker Play에서 핵심 화면의 소유권과 런타임 오류 부재가 로그로 입증된다.
- 시각 결과는 사용자 검토를 통과한다.

---

## 18. 권장 실제 실행 순서

최종 권장 순서는 다음과 같다.

```text
0. 기준선·builder 정리
   ↓
1. SimpleFantasy theme token + 공통 archetype
   ↓
2. Headquarters/Settings/Toast로 시각 기준 확정
   ↓
3. RecycleScrollView + Dispatch/Maintenance 대형 목록 개선
   ↓
4. UIComponent Dropdown/Pagination/Spinner 등 선별 적용
   ↓
5. Shop/Mail/Season/Skill 화면 확장
   ↓
6. 탐험 HUD/Result까지 시각 통일
   ↓
7. PriorityQueue 독립 교체와 golden 검증
   ↓
8. legacy 제거·릴리스 감사·Maker 검증
```

이 순서에서 SimpleFantasy를 먼저 두는 이유는 모든 후속 컴포넌트와 셀이 동일한 시각 토큰을 사용해야 재작업이 발생하지 않기 때문이다. RecycleScrollView는 그 다음에 적용해 가장 큰 구조 문제를 해결한다. PriorityQueue는 UI와 독립적이므로 UI 개선 흐름을 방해하지 않도록 별도 후반 단계에서 검증한다.

## 19. 첫 구현 세션의 정확한 범위

첫 구현 세션은 전체 화면을 수정하지 않는다. 아래만 수행하는 것이 적절하다.

- Phase 0의 기준선과 canonical builder 조사 완료.
- SimpleFantasy Core_Button/Core_Panel/Core_Slot의 RUID catalog 작성.
- 공통 theme token과 버튼·패널·슬롯 archetype의 최소 버전 작성.
- Headquarters의 작은 설정 패널 하나 또는 별도 reference UI에 시각 기준 적용.
- Maker Refresh/Build/Play로 공식 자원 등록과 CoreVersion 호환 검증.
- 결과를 확인한 뒤 Batch A 전체로 확장.

첫 세션에서 바로 Dispatch 260개 엔티티를 갈아엎지 않는 이유는, 시각 토큰과 builder 단일성 검증 없이 대형 화면부터 변경하면 공식 샘플을 사용하고도 다시 화면별 독자 스타일이 생길 수 있기 때문이다.
