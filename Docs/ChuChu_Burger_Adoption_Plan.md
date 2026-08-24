# Chu Chu Burger 레퍼런스 채택 세부 계획서

> 상태: 2026-08-24 재검토 결정을 반영한 구현 계획 — 아래 기능은 아직 구현하지 않았다.
> 최초 작성일: 2026-08-23 / 최근 개정일: 2026-08-24
> 검토 대상: `C:\레퍼런스자료\추가월드 레퍼런스2\[Remake] Chu Chu Burger the 1st Branch`
> 적용 대상: `C:\DungeonExplorers`
> 관련 기준 문서: `Docs/GameDesignDocument.md`, `Docs/Architecture_Guide.md`, `Docs/GDD_Appendices/16_UI_Implementation_Spec.md`, `Docs/Operations/Runtime_UI_Verification.md`

## 1. 목적과 최종 결론

Chu Chu Burger 프로젝트의 구조를 그대로 이식하지 않고, DungeonExplorers에 실제로 이득이 있는 아이디어만 현재 아키텍처에 맞게 재설계한다.

핵심 결론은 다음과 같다.

1. 현재는 `map01.map` 한 개를 유지한다. Chu Chu Burger의 `Lobby_Stage_1`~`Lobby_Stage_9`처럼 진행도마다 맵을 복제하지 않는다.
2. UI 진입과 화면 소유권은 기존 `UIScreenStateLogic:Navigate()` 체계를 단일 진입점으로 유지한다.
3. Chu Chu Burger의 대형 `UIGroupManager`와 화면별 `Enable`/`DefaultShow` 제어는 도입하지 않는다.
4. 현행 도입 범위는 전역 로딩/전환, 알림 배지, 플랫폼별 프레젠테이션 에셋, BGM 상태 관리, 데이터 기반 튜토리얼, 공용 UI 모션의 6개다.
5. 전역 화면 전환은 일부 화면의 수직 슬라이스에서 끝내지 않고, 등록된 모든 최상위 `Navigate` 경로에 적용한다.
6. PC와 모바일의 에셋 슬롯은 처음부터 분리하되, 초기에는 양쪽에 같은 RUID를 지정한다. 이후 모바일에서 문제가 확인된 logical key만 모바일 RUID를 교체한다.
7. MSW 제공 음원을 충분히 활용할 수 있도록 BGM을 최소 상태로 제한하지 않는다. 의미 상태별 복수 트랙과 확장 가능한 선택 정책을 둔다.
8. 본부 시각 성장은 현재 실행 범위에서 제외하고 `Docs/Headquarters_Visual_Progression_Long_Term_Backlog.md`로 분리한다.
9. `origin/feature/UI&UX` 변경은 `c0e42f86`에서 현재 피처에 이미 병합되었다. 병합 결과를 현행 UI 정본으로 보존한다.
10. 미참조 Wood Reference UI는 이 계획에서도 삭제 대상으로 잡지 않는다.

## 2. 조사 기준선

### 2.1 규모 비교

| 항목 | Chu Chu Burger | DungeonExplorers | 판단 |
|---|---:|---:|---|
| 사용자 mLua | 약 604개 / 107,417줄 | 약 401개 / 119,037줄 | 현재 프로젝트도 이미 대형이므로 복제보다 결합도 절감이 중요 |
| CSV | 138개 | 169개 | 현재 `Data/` 중심 데이터 구조를 유지 |
| 사용자 모델 | 305개 | 현재 사용자 모델이 거의 없음 | 이 계획에서는 사용자 모델 양산을 도입하지 않음 |
| UI 파일 | 57개 | 29개 | 파일 수보다 화면 소유권과 런타임 상태 관리가 우선 |
| UI 엔티티 | 7,643개 | 1,716개, Wood 제외 1,281개 | 레퍼런스의 거대 정적 하이라키는 도입하지 않음 |
| 맵 | 12개 | `map01.map` 1개 | 현재는 단일 맵 유지 |
| `GetEntityByPath` | 288회 | 52회 | 절대 경로 의존을 더 늘리지 않음 |
| UUID 리터럴 | 1,172개 | 973개 | 의미 기반 바인딩과 카탈로그를 우선 |

### 2.2 레퍼런스에서 확인한 장점

- 로딩 화면과 페이드 화면의 역할이 분리되어 있다.
- 메뉴별 알림 상태를 한곳에서 모아 보여 주는 Red Dot 개념이 있다.
- PC/모바일 리소스를 다르게 로드하고 미리 불러오는 개념이 있다.
- 화면 상태에 따라 BGM을 교체하는 전역 서비스가 있다.
- 튜토리얼에 마스크, 강조, 강제 클릭, 자동 진행 개념이 있다.
- 로비 성장에 따라 시각 요소가 단계적으로 변화한다. 이 아이디어는 가치가 있지만 현재 제작 여건과 기존 자유 장식 체계의 중복 때문에 별도 장기 백로그로만 보존한다.
- 버튼과 패널에 재사용 가능한 Tween 효과가 다양하다.

### 2.3 그대로 가져오지 않을 구조

- 971줄, Entity 프로퍼티 50개, 메서드 37개의 `UIGroupManager`
- 화면마다 전용 메서드를 만들고 전체 그룹의 `Enable` 또는 `DefaultShow`를 전환하는 방식
- 최상위 화면을 뷰의 `Open()`으로 직접 여는 방식
- 진행 단계마다 거의 같은 로비 맵을 복제하는 방식
- 관리자 로직에 절대 UI 경로와 UUID를 대량 하드코딩하는 방식
- 수백 개 슬롯을 항상 생성해 둔 거대 정적 하이라키
- RUID 배열을 스크립트에 직접 하드코딩하는 방식
- 도메인 동작을 직접 호출하는 `FadeService`와 `TutorialManager`
- 현재 프로젝트에 이미 더 발전된 `RecycleScrollView`를 레퍼런스 버전으로 교체하는 작업
- 현재의 `LocalizedUIBinding` 및 프레젠테이션 카탈로그를 레퍼런스 지역화 관리자로 교체하는 작업
- 상점, 우편, 업적, 랭킹, 컬렉션, 재화 등 이미 존재하거나 공식 패키지로 해결 가능한 표준 시스템의 복제

## 3. 적용 원칙

### 3.1 맵과 월드 구조

- 대상 맵은 `map01.map`, `TileMapMode = MapleTile(0)`을 유지한다.
- 동적 월드 엔티티가 필요하면 MapleTile 규칙에 맞는 `RigidbodyComponent`를 사용한다.
- 이 계획의 여섯 시스템을 위해 새 맵을 만들거나 현재 맵의 지형·foothold·이동 경로를 바꾸지 않는다.
- 본부 시각 성장의 월드 엔티티·모델·앵커 규칙은 이 문서에서 구현하지 않고 별도 장기 백로그 문서가 소유한다.

### 3.2 UI 소유권과 하이라키

- 최상위 화면 진입은 `_UIScreenStateLogic:Navigate("ACTION", "payload")`만 사용한다.
- `UIScreenStateLogic:GetModalRootMap()`을 모달 루트의 정본으로 유지한다.
- `DefaultGroup`에는 `DefaultType`만 두고 사용자 그룹은 `UIType`으로 둔다.
- 각 사용자 그룹의 authored `GroupOrder`는 유일하게 유지한다.
- `PopupGroup`과 `ToastGroup`의 기존 우선순위를 보존하고, 새 전환 그룹은 콘텐츠/모달보다 위이면서 팝업/토스트 정책을 침범하지 않는 빈 순서를 감사 후 배정한다.
- `.ui`는 UIBuilder로만 생성·수정한다. 원시 JSON을 직접 고치지 않는다.
- 화면 로직은 절대 경로 대신 의미 키 또는 빌더가 주입한 바인딩을 사용한다.

### 3.3 상태와 데이터

- 서버 권위 데이터는 서버가 소유하고 UI에는 읽기 전용 DTO/프로젝션을 전달한다.
- 프레젠테이션 선택, 애니메이션 시간, 에셋 변형, 알림 키는 CSV/카탈로그를 정본으로 둔다.
- UI는 비즈니스 규칙을 판단하지 않고 전달받은 상태를 렌더링한다.
- 모든 비동기 화면 작업은 generation token, 취소, timeout, 중복 호출 방지를 가진다.

### 3.4 병합 완료 기준선과 충돌 회피

친구의 `origin/feature/UI&UX` 브랜치는 `c0e42f86`에서 현재 피처에 병합되었다. 다음 범위의 현재 모습은 병합 후 정본으로 취급한다.

- `AutoExplorationUI`
- `ExpeditionDispatchUI`
- `ManualExplorationUI`

구현 규칙:

1. 위 세 `.ui`와 직접 연결된 뷰 로직을 수정하기 전에 병합 커밋 이후 변경을 다시 확인한다.
2. 공용 카탈로그·상태 관리자·resolver는 별도 소유 파일에 두고 화면에는 얇은 binding만 추가한다.
3. 튜토리얼 target과 배지 노드는 의미 기반 key와 UIBuilder 주입 binding으로 연결한다.
4. 전체 UIBuilder를 다시 실행하더라도 관련 없는 `.ui`의 기계적 재기록은 피한다.
5. `git diff`로 기존 시각 작업과 현재 사용자 변경이 보존됐는지 확인한다.
6. 런타임 UI는 반드시 Navigate 경로로 검증한다.

## 4. 목표 아키텍처 개요

```text
서버 권위 상태 / 기존 도메인 시스템
              |
              v
      DTO · 프레젠테이션 이벤트
              |
              +-------+--------+
              |                |
              v                v
      NotificationBadge   TutorialFlow
              |                |
              +--------+-------+
                       v
          UIScreenStateLogic
          Navigate 단일 진입
                 |
      +----------+-----------+
      |          |           |
 Transition   UI Motion   BGM State
      |          |           |
      +----------+-----------+
                 |
      Presentation Asset Resolver
          PC / Mobile 변형 선택
```

의존성의 핵심은 `Navigate + 의미 기반 바인딩`이다. 이 기반이 확정되어야 배지와 튜토리얼이 개별 화면의 UUID에 강하게 묶이지 않는다.

## 5. 단계별 로드맵

상태 표기는 `⬜ 미착수`, `🟡 구현됨·미검증`, `✅ 검증 완료`만 사용한다. 현재 구현을 작성했으며 Maker 검증 전 항목은 `🟡`로 표시한다.

### Phase 0 — 병합 후 기준선과 적용 목록 고정

- ⬜ `c0e42f86` 병합 후 UI 변경 파일과 현재 사용자 변경 재확인
- ✅ 현 UIGroup 종류, authored GroupOrder, 모달 루트 목록 재감사
- ✅ 현재 등록된 모든 Navigate 액션과 화면 소유권 표를 기준선으로 저장
- ⬜ PC/모바일의 UI 로딩 시간, 메모리, 큰 에셋 사용량 기준선 측정
- ✅ Wood Reference UI 유지 여부를 보호 규칙으로 기록

완료 기준:

- 병합 후 정본과 현재 Git diff가 구분되어 기록된다.
- 새 UI 그룹을 넣을 수 있는 order가 기존 그룹과 충돌하지 않는다.
- 성능 개선 전후를 비교할 최소 측정값이 있다.

### Phase 1 — 공용 프레젠테이션 기반

- ✅ 전역 Loading/Transition UI
- ✅ 공용 UI Motion Kit
- ✅ BGM State Manager

완료 기준:

- 화면 전환이 Navigate를 통해서만 시작된다.
- 등록된 모든 최상위 Navigate 액션이 명시적인 transition preset을 가진다.
- 전환 중 입력 차단, 취소, timeout 복구가 동작한다.
- 반복 열기/닫기에도 transform과 alpha가 누적 변형되지 않는다.
- 같은 BGM 상태의 중복 재생이 발생하지 않는다.

### Phase 2 — 플레이어 인지성과 기기별 최적화

- ✅ Notification Badge 집계 시스템
- ✅ PC/Mobile Presentation Asset Variant 시스템

완료 기준:

- 하위 알림 변화가 상위 메뉴에 정확히 집계된다.
- 0건 배지는 숨고 같은 이벤트를 반복해도 count가 중복되지 않는다.
- PC와 모바일에서 동일 logical key가 각 대상 RUID로 해석된다.
- 초기 데이터에서는 모든 logical key의 `pcRuid`와 `mobileRuid`가 동일하며, 모바일 전용 교체가 데이터 한 칸 변경으로 가능하다.
- preload 실패 또는 누락 시 안전한 fallback이 적용된다.

### Phase 3 — 데이터 기반 온보딩

- ✅ 튜토리얼 데이터 스키마와 상태 머신
- ✅ 의미 기반 UI target registry
- ✅ 첫 온보딩 플로우 작성
- 🟡 완료/건너뛰기/재접속 복원

완료 기준:

- 모든 화면 전환은 Navigate 액션을 사용한다.
- target UI가 늦게 만들어져도 재시도 후 표시되거나 안전하게 종료된다.
- 완료한 단계가 재접속 후 다시 강제 실행되지 않는다.
- 정확한 튜토리얼 문구와 단계 순서는 GDD 의도 확인 후 확정한다.

## 6. 세부 시스템 계획

### 6.1 전역 Loading/Transition UI

#### 목표

개별 화면이 각자 로딩 오버레이를 관리하는 현재 상태를 보완해, 등록된 모든 최상위 화면 전환과 긴 데이터 준비 구간에 공통 입력 차단·페이드·복구 정책을 제공한다. 일부 대표 화면만 적용하는 수직 슬라이스로 종료하지 않고 전체 Navigate 액션을 완료 범위로 둔다.

#### 제안 구조

- `ui/TransitionGroup.ui`: 전환 전용 사용자 UI 그룹
- `RootDesk/MyDesk/Shared/UIShell/UITransitionLogic.mlua`: 전환 상태와 세대 관리
- 기존 `UIScreenStateLogic`: Navigate 직전/완료/실패 시 전환 서비스 호출
- `UIPresentationRuleCatalogLogic`: fade 시간, 최소 노출 시간, timeout 등 프레젠테이션 값 제공

파일명은 구현 전 현재 폴더 규칙과 충돌을 확인한 뒤 확정한다.

#### 상태 모델

```text
IDLE
  -> FADING_OUT
  -> BLOCKED
  -> LOADING
  -> FADING_IN
  -> IDLE

어느 단계든 취소/timeout/route 변경
  -> RECOVERING
  -> IDLE
```

#### 작업 순서

1. 기존 화면별 `LoadingSpinner`와 `LoadingOverlay`의 역할을 분류한다.
2. `UIScreenCoordinatorLogic`에 등록된 Navigate 액션 전부를 목록화하고 `fromScreen`, `toScreen`, `presetKey`, `loadingMode`, `allowSkip` 정책표를 만든다.
3. 화면 내부 데이터 로딩 표시는 유지하고, 화면 소유권이 바뀌는 최상위 전환만 공용 계층이 소유하도록 경계를 정한다.
4. UIBuilder로 전환 그룹, 입력 차단 패널, 배경, 진행 표시를 생성한다.
5. 같은 generation의 완료만 현재 전환을 닫도록 한다.
6. route가 바뀌면 이전 전환의 콜백과 Tween을 취소한다.
7. timeout 시 입력 차단을 반드시 해제하고 오류 토스트 또는 안전 화면으로 복귀한다.
8. 대표 화면에서 수직 슬라이스를 검증한 뒤 등록된 모든 최상위 Navigate 액션에 일괄 연결한다.
9. 신규 Navigate 액션은 transition preset이 없으면 검증에서 실패하도록 누락 감사를 추가한다.

#### 전체 적용 범위와 예외

- 본부, 관리, 편성, 수동 탐험, 자동 탐험, 전투 리플레이, 정산, 상점, 우편함, 시즌, 연맹 등 화면 소유권이 바뀌는 모든 최상위 Navigate 경로에 적용한다.
- 같은 화면 안의 탭 전환, 슬롯 선택, 드롭다운, 토스트, 알림 팝업은 전체 화면 전환이 아니므로 대상에서 제외한다.
- 전투 재개나 안전 복귀처럼 즉시성이 중요한 경로도 시스템을 우회하지 않고 `INSTANT` 또는 짧은 preset을 명시적으로 사용한다.
- 실제 맵 이동이 추가되는 미래에는 같은 맵 UI용 `TransitionGroup`과 MSW 맵 전환 연출의 책임을 분리한다.

#### 금지 사항

- 전환 로직이 탐험 시작, 보상 정산 같은 도메인 메서드를 직접 호출하지 않는다.
- 화면별 로직이 전환 그룹의 Entity `Enable`을 직접 바꾸지 않는다.
- 전환을 이유로 Popup/Toast의 표시 정책을 바꾸지 않는다.

#### 검증

- `Navigate()` 호출 직후 소유권 로그의 layer와 screen이 기대값인지 확인한다.
- 전환 도중 중복 Navigate, 로드 실패, timeout, 빠른 뒤로 가기를 각각 실행한다.
- 전환이 끝난 뒤 input blocker가 남지 않았는지 로그로 확인한다.
- Maker `execute_script`를 썼다면 매 호출 후 normal 로그를 확인한다.

#### 롤백

Navigate 훅을 비활성화하면 기존 화면 진입으로 즉시 돌아가도록 feature flag 또는 카탈로그 활성 플래그를 둔다.

### 6.2 Notification Badge / Red Dot 집계 시스템

#### 목표

우편, 시즌 보상, 퀘스트 보상, 시장 활동, 시설 완료, 자동 탐험 완료를 하나의 규칙으로 집계하고, 메뉴와 세부 화면이 같은 상태를 표시하도록 한다.

#### 초기 키 후보

| 키 | 의미 | 상위 키 후보 |
|---|---|---|
| `MAIL_UNCLAIMED` | 미수령 우편 | `MENU_SOCIAL` 또는 `MENU_SYSTEM` |
| `SEASON_REWARD` | 수령 가능한 시즌 보상 | `MENU_SEASON` |
| `QUEST_REWARD` | 완료 후 미수령 퀘스트 | `MENU_QUEST` |
| `MARKET_ACTIVITY` | 확인하지 않은 시장 결과 | `MENU_MANAGEMENT` |
| `FACILITY_READY` | 생산/시설 완료 | `MENU_MANAGEMENT` |
| `AUTO_EXPLORATION_DONE` | 자동 탐험 정산 가능 | `MENU_EXPLORATION` |

정확한 상위 메뉴 키는 `c0e42f86` 병합 후 현재 정보 구조와 실제 미확인 상태의 소유 도메인을 보고 확정한다.

#### 제안 구조

- `NotificationBadgeData.csv`: `badgeKey`, `parentKey`, `displayMode`, `maxDisplayCount`, `priority`
- `NotificationBadgeCatalogLogic`: 스키마 검증과 부모 그래프 구성
- `NotificationBadgeLogic`: source별 count, dedupe, 상위 집계
- UI badge binding: 의미 키를 받아 dot/count만 렌더링
- 각 도메인 projector: 서버 권위 사실을 badge source 이벤트로 변환

#### 규칙

- `sourceId + badgeKey`를 중복 제거 단위로 사용한다.
- 부모 count는 자식의 합계 또는 활성 자식 수 중 하나로 카탈로그가 결정한다.
- source가 해소되면 같은 sourceId로 명시적으로 clear한다.
- UI가 닫혀 있어도 집계 상태는 유지한다.
- UI 노드는 숫자와 가시성만 렌더링하고 보상 가능 여부를 계산하지 않는다.

#### 검증

- leaf 1건 추가 시 모든 부모가 한 번만 갱신된다.
- 같은 source 이벤트를 두 번 보내도 count가 증가하지 않는다.
- count 0이면 dot와 text가 모두 숨는다.
- 화면을 닫고 다시 열어도 상태가 유지된다.
- 한 source를 clear해도 다른 source의 알림은 유지된다.

#### 롤백

개별 badge binding을 제거해도 도메인 시스템의 상태에는 영향이 없도록 읽기 전용 프레젠테이션 계층으로 둔다.

### 6.3 PC/Mobile Presentation Asset Variant

#### 목표

같은 논리 에셋 키에 대해 PC와 모바일 슬롯을 항상 분리해 두고 플랫폼별 이미지·효과 리소스를 즉시 교체할 수 있게 한다. 초기에는 두 슬롯에 같은 RUID를 지정해 별도 모바일 미술 제작을 요구하지 않으며, 실제 모바일에서 문제를 확인한 에셋만 선택적으로 교체한다.

#### 데이터 스키마 초안

`PresentationAssetVariantData.csv`

| 필드 | 설명 |
|---|---|
| `logicalAssetKey` | 코드와 UI가 참조하는 안정적인 의미 키 |
| `assetType` | sprite, animation, sound 등 |
| `pcRuid` | PC용 RUID |
| `mobileRuid` | 모바일용 RUID. 초기에는 `pcRuid`와 같은 값을 명시하고, 문제가 확인된 키만 교체 |
| `preloadGroup` | 함께 미리 불러올 화면/기능 그룹 |
| `fallbackKey` | 현재 키 실패 시 대체 logical key |
| `enabled` | 적용 여부 |

#### 제안 구조

- `PresentationAssetCatalogLogic` 또는 전용 resolver가 플랫폼과 logical key로 실제 RUID를 반환한다.
- 화면은 RUID를 직접 고르지 않는다.
- 신규 logical key 등록 시 PC/mobile 두 칸을 모두 필수로 검증한다. 초기 동일 값은 정상 상태이며 미구현으로 보지 않는다.
- preload는 개별 Entity가 아니라 화면/기능 그룹 단위 batch로 실행한다.
- 결과는 성공, 일부 성공, 실패를 구분하고 `PreloadResultStatus`를 기록한다.
- 이전 generation의 완료 콜백은 현재 화면을 변경하지 못한다.

#### 도입 순서

1. 기존 `PresentationAssetData`의 logical key와 소비 화면을 감사한다.
2. variant 스키마와 resolver를 먼저 전체 공용 계약으로 만든다.
3. 모든 등록 키에 동일한 PC/mobile RUID를 초기값으로 채운다.
4. 한 화면에서 플랫폼 분기와 fallback을 수직 검증한 뒤 공용 소비 경로를 resolver로 통일한다.
5. 실제 모바일 기기에서 비율, 가독성, 메모리, 첫 프레임 지연 문제가 확인된 키만 `mobileRuid`를 교체한다.

#### 캐시 정책

- 전역 캐시를 공격적으로 모두 비우지 않는다.
- 어떤 preloadGroup이 어떤 리소스를 요청했는지 추적한다.
- 화면 종료 시 명시적으로 소유한 그룹 캐시만 해제 후보로 둔다.
- 맵 전환 시 엔진이 관리하는 unload 정책을 침범하지 않는다.

#### 검증

- PC와 모바일 분기에서 기대 RUID가 선택됐음을 로그로 확인한다.
- 초기 상태에서 두 플랫폼이 같은 RUID를 선택하더라도 서로 다른 슬롯과 분기 경로를 통과했는지 로그로 확인한다.
- mobileRuid 누락, 잘못된 RUID, PC와 다른 모바일 RUID, preload 일부 실패를 각각 시험한다.
- 동일 화면 첫 진입과 재진입의 로딩 시간과 메모리 변화를 비교한다.
- 사용자 체감 품질 검증은 실제 모바일 기기 테스트가 필요하다.

#### 롤백

모든 `mobileRuid`를 대응 `pcRuid`와 같은 값으로 되돌리면 플랫폼 분리 구조는 유지하면서 시각 에셋만 공통 상태로 복귀할 수 있게 한다.

### 6.4 BGM State Manager

#### 목표

화면이나 게임 흐름의 의미 상태에 따라 BGM을 일관되게 선택하고, 같은 곡의 중복 재생과 화면 로직별 직접 재생을 없앤다. MSW가 제공하는 다수의 음원을 활용할 수 있도록 최소 상태나 상태별 단일 곡으로 제한하지 않고, 의미 상태마다 복수 트랙과 선택 정책을 데이터로 확장한다.

#### 1차 의미 상태 후보

- `BASE`
- `MANAGEMENT`
- `EXPEDITION_PREP`
- `MANUAL_EXPLORATION`
- `AUTO_EXPLORATION`
- `COMBAT_NORMAL`
- `COMBAT_ELITE`
- `COMBAT_BOSS`
- `RESULT_SUCCESS`
- `RESULT_FAILURE`
- `SHOP`
- `SOCIAL_ALLIANCE`
- `SEASON_CHAMPIONS`
- `DIALOGUE_EVENT`
- `TITLE`은 실제 타이틀 흐름이 확정될 때 추가

상태 수는 위 목록으로 고정하지 않는다. 새 콘텐츠가 기존 상태와 분위기·전환 규칙을 공유하지 않을 때 데이터 행을 추가하되, 단순히 화면 이름이 다르다는 이유만으로 상태를 늘리지는 않는다.

#### 데이터와 구조

- `BGMTrackData.csv`: `stateKey`, `trackKey`, `trackRuid`, `weight`, `volumeScale`, `fadeIn`, `fadeOut`, `loop`, `minReplayGap`, `fallbackState`, `enabled`
- `BGMStateLogic`: 현재 상태, 현재 트랙, 이전 상태, 전환 generation 관리
- 기존 `ClientDisplaySettings`: master/BGM volume 및 mute의 정본
- Navigate 또는 명시적 프레젠테이션 이벤트가 상태 변경을 요청
- 한 상태에 여러 MSW 제공 음원을 등록하고 가중치·최근 재생 기록·재생 간격으로 반복감을 줄인다.

#### 규칙

- 동일 trackRuid면 Stop/Play를 다시 하지 않는다.
- 상태 전환은 crossfade하고 취소 시 원래 볼륨을 복원한다.
- 팝업 하나를 열었다고 BGM 상태를 바꾸지 않는다. 화면 layer가 아니라 의미 상태가 결정한다.
- 같은 의미 상태 안에서는 현재 곡을 불필요하게 다시 뽑지 않고, 트랙 종료·명시적 장면 변화·재선택 정책에 따라서만 다음 곡을 고른다.
- 직전에 재생한 곡과 `minReplayGap` 안의 곡은 가능한 후보가 남아 있는 동안 다시 선택하지 않는다.
- 선택 가능한 곡이 하나뿐이면 가중치·최근 재생 제한보다 안전한 재생을 우선한다.
- RUID 누락이나 재생 실패는 무음으로 안전하게 실패하고 화면 진행을 막지 않는다.
- 도메인 로직은 `PlayBGM(ruid)`가 아니라 `SetState("COMBAT")`처럼 의미 상태만 전달한다.

#### 검증

- 각 의미 상태 전환의 선택 트랙을 로그로 확인한다.
- 한 상태에 복수 트랙을 등록했을 때 가중치 후보, 최근 재생 제외, fallback이 결정적으로 검증되는 fixture를 둔다.
- 같은 상태 반복 요청에서 재생 인스턴스가 늘지 않는다.
- 설정 화면에서 볼륨과 mute를 바꾸면 현재 트랙에 즉시 반영된다.
- 빠른 상태 전환에서 이전 crossfade 콜백이 새 트랙을 끄지 않는다.

#### 롤백

상태 관리자를 비활성화하고 기존 SFX/설정 코드는 그대로 유지할 수 있도록 BGM만 독립 계층으로 추가한다.

### 6.5 데이터 기반 Tutorial / Onboarding

#### 목표

하드코딩된 거대 if/elseif 흐름 없이, 화면 경로·강조 대상·진행 조건을 데이터로 정의하는 재개 가능한 튜토리얼을 만든다.

#### 상태 모델

```text
IDLE
 -> WAIT_ROUTE
 -> WAIT_TARGET
 -> SHOWING
 -> WAIT_INPUT
 -> COMPLETED

어느 단계든 조건에 따라 SKIPPED 또는 FAILED
route generation 변경 시 현재 target 대기 취소
```

#### 데이터 스키마 초안

`TutorialStepData.csv`

| 필드 | 설명 |
|---|---|
| `flowId` | 튜토리얼 묶음 |
| `stepId` | 단계의 안정 키 |
| `order` | 흐름 내 순서 |
| `routeAction` | 등록된 Navigate 액션 |
| `targetKey` | `SHOP.CONFIRM_BUTTON` 같은 의미 기반 UI 키 |
| `presentationType` | mask, highlight, message, forced_click 등 |
| `advanceCondition` | 클릭, 상태 변화, 자동 진행 등 |
| `timeoutSec` | target 준비 제한 시간 |
| `skippable` | 건너뛰기 허용 여부 |
| `copyKey` | 지역화/프레젠테이션 문구 키 |

#### 제안 구성요소

- `TutorialFlowLogic`: 흐름과 현재 단계 관리
- `TutorialConditionEvaluator`: 도메인 상태 조건 평가
- `TutorialTargetRegistry`: 의미 targetKey → 현재 화면 Entity 해석
- `TutorialMaskPresenterLogic`: 마스크·강조·입력 유도만 담당
- 저장 어댑터: 완료 flow/step을 기존 저장 구조에 기록

#### 첫 플로우 후보

```text
본부 확인
 -> 관리 화면 진입
 -> 분대 편성
 -> 던전 선택
 -> 수동 또는 자동 탐험 시작
```

이 순서는 기술 초안이다. 실제 강제 정도, 건너뛰기 정책, 보상, 문구는 게임 기획 의도를 바꾸므로 구현 전 사용자의 GDD 승인 항목으로 둔다.

#### 병합 후 binding 주의

- `ManualExplorationUI`, `AutoExplorationUI`, `ExpeditionDispatchUI`의 실제 targetKey는 `c0e42f86` 병합 후 현재 UI를 기준으로 지정한다.
- UUID를 튜토리얼 데이터에 직접 저장하지 않고 target registry와 UIBuilder binding이 해석한다.
- 개별 화면의 `Open()`을 튜토리얼이 직접 부르지 않는다.

#### 검증

- 등록된 Navigate 액션만 사용되는지 정적 검색한다.
- route 소유권 로그를 확인한 뒤에만 target 노출을 판단한다.
- target이 즉시 없음, 늦게 생성됨, 영구 없음 세 경우를 시험한다.
- 중간 종료 후 재접속 시 마지막 안전 체크포인트부터 재개되는지 확인한다.
- 사용자가 skip한 flow가 다시 강제 실행되지 않는지 확인한다.

#### 롤백

flow별 `enabled` 플래그로 전체 또는 특정 튜토리얼을 비활성화하고 본 게임 흐름은 계속 진행되게 한다.

### 6.6 Reusable UI Motion / Microinteraction Kit

#### 목표

레퍼런스의 다양한 Tween 아이디어를 소수의 공용 프리셋으로 정리해 버튼과 화면 전환에 일관된 반응성을 제공한다.

#### 1차 프리셋

- `PRESS_SCALE`: 눌림 축소 후 원상 복원
- `FADE_SLIDE`: 패널 열기/닫기
- `POP`: 보상, 배지, 강조 요소 등장
- `ATTENTION_PULSE`: 제한된 횟수의 주의 환기

#### 제안 구조

- `UITransitionPresenterLogic` 또는 동등한 공용 presenter
- `UIPresentationRuleCatalogLogic`에 duration, curve, distance, scale 저장
- 호출자는 preset key와 대상만 전달
- 대상별 original transform/alpha를 시작 시 캡처하고 종료·취소 시 복원

#### 규칙

- 한 대상에 새 모션이 시작되면 이전 generation을 취소한다.
- 비활성화·파괴된 Entity 콜백은 안전하게 무시한다.
- 각 Entity에 상시 `OnUpdate` 컴포넌트를 대량 추가하지 않는다.
- reduced-motion 설정이 켜지면 duration을 0 또는 최소값으로 줄인다.
- 병합 후 현재 시각 결과를 기준으로 프리셋을 적용하며, 관련 없는 레이아웃을 함께 재생성하지 않는다.

#### 검증

- 빠른 연속 클릭 후 scale/position/alpha가 원래 값으로 돌아온다.
- 열기 도중 닫기, 닫기 도중 열기를 시험한다.
- Entity 비활성화와 파괴 시 오류가 없는지 로그를 확인한다.
- 모바일 터치에서 과도한 지연이나 입력 중복이 없는지 사용자 테스트한다.

#### 롤백

프리셋 duration을 0으로 설정하면 레이아웃이나 화면 기능을 바꾸지 않고 모션만 끌 수 있게 한다.

## 7. 시스템 간 의존성

| 선행 요소 | 후행 요소 | 이유 |
|---|---|---|
| Navigate/화면 소유권 정본 | Transition, BGM, Tutorial | 화면 상태를 중복 판단하지 않기 위해 필요 |
| 의미 기반 target/binding | Badge, Tutorial | 절대 경로와 UUID 결합도를 줄임 |
| UI Motion Kit | Transition, Tutorial | 공통 취소·복원 규칙을 재사용 |
| Asset Variant Resolver | 모든 프레젠테이션 에셋 소비자 | PC/mobile 슬롯을 분리하고 선택적 교체를 가능하게 함 |
| `c0e42f86` 병합 후 UI 정본 | 탐험 화면 badge/tutorial 최종 바인딩 | 기존 시각 결과를 보존 |
| GDD 의도 승인 | Tutorial | 플레이 흐름과 강제 정도를 임의로 바꾸지 않기 위해 필요 |

## 8. 구현 파일 후보와 변경 경계

아래는 확정 파일명이 아니라 구현 전 충돌 검사를 위한 후보다.

| 기능 | 신규 후보 | 기존 변경 후보 | 변경 제한 |
|---|---|---|---|
| Transition | `UITransitionLogic.mlua`, `TransitionGroup.ui`, route policy data | `UIScreenStateLogic`의 공용 전환 훅, 모든 등록 Navigate 액션 | 화면 내부 로딩·탭·토스트를 전체 전환으로 오인하지 않음 |
| Badge | badge catalog/logic, CSV, `NotificationBadgeGroup.ui` | 각 도메인의 DTO projector와 UIBuilder target binding | 본부 버튼 자식 추가 없이 병합 후 레이아웃 보존 |
| Asset Variant | variant CSV, resolver | 기존 `PresentationAssetData`와 프레젠테이션 카탈로그 | 초기 PC/mobile RUID 동일, 문제 키만 선택 교체 |
| BGM | `BGMStateLogic.mlua`, 복수 트랙 CSV | Navigate/전투/정산 프레젠테이션 이벤트, 음량 설정 | 화면 로직의 직접 RUID 재생 금지 |
| Tutorial | flow/target/mask 로직, step CSV | `UIScreenStateLogic` 액션 사용 | 현재 UI 정본에 의미 target만 연결 |
| UI Motion | 공용 presenter와 프리셋 | 선택된 화면의 호출부 | 관련 없는 레이아웃 기계적 재기록 금지 |

## 9. 검증 매트릭스

| 검증 종류 | 적용 대상 | 통과 조건 |
|---|---|---|
| 정적 감사 | 전체 | 신규 직접 `Open()` 진입, raw `.ui` 수정, 중복 GroupOrder가 없음 |
| 빌드 로그 | mLua/UI 구현 | Maker refresh 후 build 오류가 없음 |
| 화면 진입 | 모든 최상위 UI | Navigate 후 기대 `CurrentLayer`/`CurrentScreen` 로그 확인 |
| normal 로그 | runtime | execute_script 내부 오류, nil 호출, stale callback이 없음 |
| 비동기 회귀 | Transition/Asset/Tutorial/Motion | 중복 요청, 취소, timeout, 늦은 콜백이 현재 상태를 망가뜨리지 않음 |
| 데이터 검증 | Badge/Asset/BGM/Tutorial | 중복 키, 빈 필수 값, 순환 부모, 잘못된 fallback을 시작 시 탐지 |
| PC 검증 | 전체 | 12.8×7.2 기준에서 UI 소유권과 레이아웃 정상 |
| Mobile 검증 | 전체 | 9.6×5.4 기준, touch와 에셋 변형 정상 — 사용자 테스트 필요 |
| 저장 검증 | Tutorial | 재접속 후 완료 단계 복원 |
| Git/머지 검증 | 병합 후 UI 관련 | `c0e42f86` 이후 레이아웃 변경이 보존되고 기계적 diff가 최소화됨 |

표준 런타임 검증 순서:

1. Maker workspace refresh
2. build 로그 확인
3. Play 시작
4. `_UIScreenStateLogic:Navigate()`로 대상 화면 진입
5. `CurrentLayer`, `CurrentScreen` 소유권 로그 확인
6. 기능별 상태를 로그로 확인
7. normal 로그의 오류 확인
8. Play 중지

스크린샷은 화면이 통째로 바뀌었는지 보는 보조 증거로만 사용하고, 작은 문구·좌표·선택 상태 판정은 로그로 확인한다.

## 10. 위험과 대응

| 위험 | 영향 | 대응 |
|---|---|---|
| 전역 관리자가 다시 비대해짐 | 결합도와 회귀 증가 | 기능별 Logic 분리, UIScreenState는 route 소유권만 담당 |
| UUID/경로 결합 증가 | UI 재생성·머지 때 파손 | 의미 기반 key와 builder binding 사용 |
| 병합 후 UI를 대량 재기록 | 기존 시각 작업 손실 | 공용 기반 우선, 의미 binding만 최소 변경 |
| 전환 입력 차단이 남음 | 게임 조작 불가 | timeout, finally 성격의 복구, generation 로그 |
| 일부 Navigate 액션의 전환 누락 | 화면마다 체감 품질이 달라짐 | 등록 액션과 transition policy의 전수 대조를 완료 게이트로 사용 |
| preload가 오히려 메모리 증가 | 모바일 성능 악화 | 수직 슬라이스 계측 후 확대, 그룹별 소유권 추적 |
| 튜토리얼 target 미준비 | 진행 불가 | WAIT_TARGET 재시도, timeout, skip/안전 종료 |
| BGM 빠른 전환 경쟁 | 곡이 끊기거나 중복 재생 | generation, 같은 트랙 dedupe, crossfade 취소 |
| BGM 후보가 과도하게 늘어남 | 분위기 불일치·검수 비용 증가 | 의미 상태별 승인된 후보와 최근 재생 정책을 카탈로그로 관리 |
| PC/mobile 값을 처음부터 다르게 제작 | 불필요한 미술·QA 비용 증가 | 초기 두 슬롯은 같은 RUID, 실제 문제 키만 교체 |
| 계획이 GDD 의도를 선행 | 게임 흐름이 임의 변경 | Tutorial은 승인 게이트 후 구현 |

## 11. 구현 전 사용자 결정이 필요한 항목

다음은 기술 결정이 아니라 기획 또는 에셋 결정이므로 구현 직전에 확인한다.

1. 튜토리얼 첫 플로우의 정확한 단계, 강제 클릭 범위, 건너뛰기 허용 시점, 완료 보상
2. BGM 상태별 실제 MSW 음원 RUID, 후보 곡, 가중치와 전환 분위기
3. 모바일 전용 에셋을 교체할 기준: 비율·가독성·파일 크기·메모리·첫 프레임 지연 중 어떤 문제를 우선할지
4. 알림 상위 메뉴 분류와 숫자 표시/단순 점 표시 정책

## 12. 문서 최신화 규칙

이 계획을 구현할 때 실제 코드와 데이터 구조가 바뀌면 같은 작업에서 다음 문서의 관련 서술을 확인한다.

- `Docs/GameDesignDocument.md`
- `Docs/GDD_Appendices/07_Screens_User_Flows.md`
- `Docs/GDD_Appendices/16_UI_Implementation_Spec.md`
- `Docs/GDD_Appendices/17_Runtime_Implementation_Contract.md`
- `Docs/GDD_Appendices/18_Technical_Design_Document.md`
- `Docs/Architecture_Guide.md`
- `Docs/StateMachine_Matrix.md`
- `Docs/Operations/Runtime_UI_Verification.md`
- 관련 데이터 폴더의 `DATA_EDIT_HERE.md`, `ASSET_EDIT_HERE.md`

현재 코드가 정답이며, 구현된 사실과 충돌하는 문서만 고친다. 튜토리얼처럼 기획 의도가 바뀌는 문구는 먼저 사용자에게 제안하고 승인 후 반영한다. 본부 시각 성장은 이 계획의 구현 범위가 아니며 별도 장기 백로그 문서를 따른다. `Archive/`와 `.ai-bridge/`는 과거 기록이므로 소급 수정하지 않는다.

## 13. 전체 실행 체크리스트

### 준비

- ⬜ `c0e42f86` 병합 후 UI와 현재 사용자 변경 구분
- ✅ 현재 UIGroup, GroupOrder, modal root 감사
- ✅ 모든 Navigate 액션과 transition preset 전수 목록 확정
- ⬜ PC/mobile 성능 기준선 측정
- ✅ Wood Reference UI 보호 확인

### 기반

- ✅ Transition 설계·데이터·UI 구현
- ✅ 등록된 모든 최상위 Navigate 액션에 transition preset 적용
- ✅ UI Motion 프리셋 구현
- ✅ 확장 가능한 BGM 상태·복수 트랙 카탈로그 구현
- ✅ Phase 1 통합 런타임 검증

### 인지성과 최적화

- ✅ Badge 키/부모 그래프 확정
- ✅ source projector와 UI binding 구현
- ✅ Asset Variant 데이터와 resolver 구현
- ✅ 전 logical key의 PC/mobile 슬롯을 같은 초기 RUID로 채움
- ⬜ 모바일 문제 키 하나를 다른 RUID로 바꾸는 교체 경로 검증
- ✅ 한 화면 preload 수직 슬라이스 및 계측
- ⬜ Phase 2 PC/mobile 검증

### 온보딩

- ✅ 튜토리얼 기획 승인
- ✅ Step 데이터, state machine, target registry 구현
- 🟡 저장·재개·skip 구현
- ⬜ 전체 Navigate 경로 및 사용자 플로우 검증

### 완료 게이트

- ✅ `git diff --check` 통과
- ✅ Maker refresh/build/play/logs/stop 검증 통과
- ✅ 모든 최상위 화면이 Navigate로 진입함을 확인
- ✅ 병합 후 UI와 현재 사용자 변경 보존 확인
- ✅ 관련 현재형 문서 최신화
- ✅ 사용자 테스트가 필요한 항목을 임의로 `✅` 처리하지 않음

## 14. 우선순위 요약

당장 구현한다면 순서는 다음이 가장 안전하다.

1. Phase 0의 병합 후 UI·UIGroup·성능 기준선 고정
2. 모든 최상위 Navigate 경로의 전역 Loading/Transition
3. UI Motion Kit
4. 확장 가능한 BGM State Manager와 복수 MSW 트랙 카탈로그
5. PC/Mobile 슬롯 분리와 동일 초기 RUID를 사용하는 Asset Variant Resolver
6. Notification Badge
7. 기획 승인 후 Tutorial

본부 시각 성장은 위 순서에 포함하지 않는다. 장기적으로 다시 검토할 때는 `Docs/Headquarters_Visual_Progression_Long_Term_Backlog.md`의 도입 게이트를 먼저 통과해야 한다.

이 순서는 전체 화면 전환과 오디오·에셋 교체 기반을 공용 계층으로 먼저 완성하고, 화면별 binding과 기획 의존 기능을 뒤로 미룬다.
