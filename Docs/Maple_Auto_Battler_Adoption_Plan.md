# Maple Auto Battler 레퍼런스 채택 통합 계획서

> 상태: 제안 및 구현 계획만 작성됨 — 아래 기능은 아직 구현하지 않았다.
> 작성일: 2026-08-23
> 검토 대상: `C:\레퍼런스자료\추가월드 레퍼런스2\[Remake] Maple Auto Battler`
> 적용 대상: `C:\DungeonExplorers`
> 선행 계획: `Docs/ChuChu_Burger_Adoption_Plan.md`
> 관련 기준 문서: `Docs/GameDesignDocument.md`, `Docs/Architecture_Guide.md`, `Docs/GDD_Appendices/07_Screens_User_Flows.md`, `Docs/GDD_Appendices/16_UI_Implementation_Spec.md`, `Docs/GDD_Appendices/18_Technical_Design_Document.md`, `Docs/Operations/Runtime_UI_Verification.md`

## 1. 목적과 최종 결론

Maple Auto Battler에서 확인한 장점을 DungeonExplorers의 현재 아키텍처와 Chu Chu Burger 채택 계획 위에 통합한다. 레퍼런스의 코드, 맵, 거대 정적 UI를 직접 복제하지 않고 이미 존재하는 서버 권위 전투 결과, `Navigate` 화면 소유권, 데이터 카탈로그, 검증기, `RecycleScrollView`를 정본으로 사용한다.

이번 계획의 도입 범위는 다음과 같다.

1. 전투 리포트·기여도 분석 UI
2. 문맥형 도움말·규칙 도감
3. 중앙 SFX Audio Cue 정책
4. 실제 로딩 작업 원장과 문맥형 로딩 팁
5. 프레젠테이션 리소스 크기·피벗 메타데이터 캐시
6. 데이터 기반 튜토리얼의 상황형 조언 확장
7. 선택적으로 사용하는 타입 있는 도메인 이벤트 계약
8. 위 시스템을 장기 유지하기 위한 스크립트 관리 가드레일

명시적으로 제외하는 범위는 다음과 같다.

- **파티 상호작용 설명 UI는 도입하지 않는다.**
- **오브젝트 풀은 도입하지 않는다.**
- Maple Auto Battler의 Lobby/Arena 맵 분리, 고정 인원 시너지, 캐릭터·룬별 스크립트, 거대 정적 UI, 수작업 A*/BT, 저장 구조는 도입하지 않는다.

이 문서는 `Docs/ChuChu_Burger_Adoption_Plan.md`를 대체하지 않는다. Chu Chu 문서가 공용 프레젠테이션 기반을 소유하고, 이 문서는 그 기반을 확장하거나 그 위에 독립 제품 기능을 추가한다.

## 2. 변경하지 않는 기준선

### 2.1 맵과 런타임 구조

- `map01.map` 한 개와 `TileMapMode = MapleTile(0)`을 유지한다.
- 전투 리포트, 도움말, 로딩, 오디오, 튜토리얼을 위해 새 Lobby 또는 Arena 맵을 만들지 않는다.
- 동적 월드 엔티티가 필요한 다른 기능은 MapleTile 규칙에 맞는 `RigidbodyComponent`를 사용한다.
- 이번 범위는 UI·프레젠테이션·읽기 전용 결과 투영이 중심이며 맵 foothold와 플레이어 이동 구조를 바꾸지 않는다.

### 2.2 서버 권위와 UI 소유권

- 전투 결과, 기여도, 도움말 해금 조건, 튜토리얼 조건의 권위 사실은 서버 또는 기존 도메인 시스템이 소유한다.
- UI는 전달받은 DTO와 카탈로그를 렌더링하며 전투 공식이나 보상 가능 여부를 재계산하지 않는다.
- 최상위 화면 진입은 `_UIScreenStateLogic:Navigate("ACTION", "payloadJson")`만 사용한다.
- `.ui`는 UIBuilder로만 생성·수정하고 원시 JSON을 직접 편집하지 않는다.
- 목록은 정적 슬롯을 대량 배치하지 않고 기존 `RecycleScrollView`를 우선 사용한다.

### 2.3 현재 프로젝트 우선 원칙

- 현재 전투 결과 DTO와 결정론적 전투가 정답이다. Maple Auto Battler의 SyncTable 전투 통계를 이식하지 않는다.
- 현재 `ContentValidatorLogic`, `DataSetManifestData`, 프레젠테이션 카탈로그 검증 규칙을 확장한다.
- 현재 `ClientDisplaySettings`의 master/BGM/SFX 설정을 음량 정본으로 유지한다.
- 이미 구축된 `UIScreenStateLogic`, `UIScreenCoordinatorLogic`, 바인딩 로직을 우회하지 않는다.
- 미참조 Wood Reference UI는 삭제하거나 이 계획의 구현 대상으로 편입하지 않는다.

## 3. Chu Chu Burger 계획과의 통합 관계

### 3.1 단일 소유권 표

| 공용 기반 | 소유 계획 | 이번 계획에서 추가하는 책임 | 중복 생성 금지 |
|---|---|---|---|
| Loading/Transition | Chu Chu §6.1 | 작업 원장, 가중 진행률, 로딩 팁, 실패 원인 표시 | 별도 전환 관리자·전환 UIGroup |
| UI Motion Kit | Chu Chu §6.6 | 전투 리포트·도감·조언의 공용 등장/강조 모션 | 화면별 Tween 유틸 |
| BGM State Manager | Chu Chu §6.4 | SFX Audio Cue 라우터와 공용 오디오 카탈로그 규칙 | 두 번째 BGM 관리자 |
| Asset Variant Resolver | Chu Chu §6.3 | 리소스 크기·피벗·기본 프레임 메타데이터 캐시 | 별도 RUID 선택기 |
| Tutorial Flow/Target Registry | Chu Chu §6.5 | 상황형 조언 trigger, cooldown, 노출 횟수, 도움말 연결 | 별도 Advice/Tutorial 관리자 |
| Navigate/화면 소유권 | 현재 코드 | 전투 리포트·도움말 액션과 소유권 등록 | 뷰 `Open()` 직접 호출 |
| Notification Badge | Chu Chu §6.2 | 직접 변경 없음. 도움말 새 항목 알림은 후속 승인 전 미연결 | 도감 전용 별도 배지 집계기 |
| Headquarters Visual | `Headquarters_Visual_Progression_Long_Term_Backlog.md` | 장기 보류이며 이번 계획과 직접 연결하지 않음 | Maple Auto Battler 기능과 억지 결합 |

### 3.2 계획 간 우선순위 조정

Chu Chu 계획의 공용 기반을 먼저 구현하되, 이번 계획의 요구를 처음부터 인터페이스에 반영한다.

1. `Navigate`, UIGroup, `c0e42f86` 병합 후 UI 기준선을 먼저 고정한다.
2. Transition을 만들 때 단순 fade뿐 아니라 작업 원장과 실패 복구 확장점을 포함한다.
3. BGM State Manager를 만들 때 SFX cue가 같은 설정·카탈로그 계층을 재사용할 수 있게 한다.
4. Asset Variant Resolver를 만들 때 RUID뿐 아니라 선택적 리소스 메타데이터를 반환할 확장점을 둔다.
5. Tutorial Target Registry를 만들 때 온보딩 단계와 상황형 조언이 같은 target key를 사용하게 한다.
6. 전투 리포트와 규칙 도감은 위 공용 기반과 독립적으로 데이터 계약부터 개발할 수 있다.

### 3.3 병합 후 UI 기준선 보존

`Docs/ChuChu_Burger_Adoption_Plan.md`의 병합 후 보존 규칙을 그대로 승계한다.

- `origin/feature/UI&UX`는 `c0e42f86`에서 이미 현재 피처에 병합되었다.
- `AutoExplorationUI`, `ExpeditionDispatchUI`, `ManualExplorationUI`의 병합 후 레이아웃을 현재 정본으로 취급한다.
- 신규 카탈로그, DTO projector, event contract, 공용 presenter처럼 별도 파일로 추가 가능한 작업을 우선한다.
- 탐험 UI에는 전투 리포트 버튼, 문맥 도움말 버튼, 조언 target binding만 최소 변경으로 연결한다.
- 전체 UI를 기계적으로 재기록하지 않고 변경 대상 `.ui`만 UIBuilder로 갱신한다.

## 4. 목표 아키텍처

```text
서버 권위 도메인 / 기존 전투·탐험·저장 시스템
                    |
       +------------+-------------+
       |                          |
       v                          v
 전투 결과 DTO·ReportFacts      도메인 Fact/Event
       |                          |
       v                          +-------------------+
 CombatReportProjector                               |
       |                                              v
       v                                   TutorialFlow + ContextAdvice
 CombatReport UI                                    |
                                                      v
HelpTopic/ContextHelp Catalog <------------- HelpTopic 연결
       |
       v
 RuleCodex UI

UIScreenStateLogic:Navigate — 모든 최상위 화면 소유권
       |
       +-------------+----------------+----------------+
       |             |                |                |
       v             v                v                v
 Transition      UI Motion        BGM State        Audio Cue
 Task Ledger         |                |                |
 Loading Tips        +----------------+----------------+
       |                              |
       +------------------------------+
                      |
        Presentation Asset Resolver
          + Resource Metrics Cache
```

책임 분리 원칙:

- 도메인 시스템은 권위 사실과 결과 DTO만 제공한다.
- Projector는 서버 사실을 화면에 안전한 읽기 전용 view model로 바꾼다.
- UI는 view model을 렌더링하고 사용자 의도를 Navigate 또는 기존 RPC로 전달한다.
- 공용 프레젠테이션 기반은 게임 규칙을 판단하거나 도메인 mutation을 직접 호출하지 않는다.

## 5. 단계별 통합 로드맵

상태는 `⬜ 미착수`, `🟡 기반 구현됨·이 계획의 확장 미검증`, `✅ 현재 기반 검증 완료`만 사용한다. ChuChu 선행 기반은 2026-08-24 구현·Maker 검증 결과를 반영하되, Auto Battler 고유 확장은 계속 미착수로 둔다.

### Phase 0 — 기준선·계약·충돌 경계 고정

- ⬜ Chu Chu 계획과 이번 계획의 중복 파일 후보를 단일 소유권 표와 대조
- ⬜ `c0e42f86` 병합 후 UI와 현재 사용자 변경 재확인
- ✅ 현재 Navigate 액션, modal root, UIGroupOrder 재감사
- ⬜ 현재 전투 결과 DTO와 RunHistory/RewardSummary가 보존하는 필드 목록 확정
- ⬜ 현재 직접 SoundService 호출부와 UI/리플레이 음향 cue 목록 확정
- ⬜ 현재 로딩·spinner·비동기 준비 지점과 timeout 정책 목록 확정
- ✅ `PresentationAssetData` logical/default와 `PresentationAssetVariantData` PC/mobile RUID 소유권 확정
- ⬜ 신규 dataset 이름, primary key, manifest 등록 규칙 확정
- ⬜ 제외 범위인 파티 상호작용 설명 UI와 오브젝트 풀이 체크리스트에 들어가지 않았는지 확인

완료 기준:

- 기존 시스템을 대체할 항목과 확장할 항목이 파일 단위로 구분되어 있다.
- 병합 후 UI 기준선과 현재 Git 상태가 일치한다.
- 각 신규 DTO와 dataset의 권위 소유자가 하나로 정해져 있다.

### Phase 1 — Chu Chu 공용 기반과 확장 인터페이스

- ✅ Chu Chu Transition과 UI Motion 공용 기반 구현
- ⬜ Transition에 generation 기반 Task Ledger 인터페이스 추가
- ✅ Chu Chu BGM State Manager와 공용 오디오 설정 경계 구현
- ⬜ Audio Cue 카탈로그·라우터의 최소 수직 슬라이스 구현
- 🟡 Chu Chu Asset Variant Resolver 기반 구현 완료, metrics 조회 확장점은 미착수
- 🟡 Chu Chu Tutorial Target Registry 기반 구현 완료, context advice 호출 확장점은 미착수
- ⬜ 공용 시스템 간 순환 의존과 도메인 직접 호출 정적 감사

완료 기준:

- Transition, BGM, Asset, Tutorial 기반이 각각 하나만 존재한다.
- 같은 generation의 완료·실패만 현재 화면 상태를 변경한다.
- 공용 시스템을 비활성화해도 기존 게임 흐름은 계속 동작한다.

### Phase 2 — 전투 리포트·기여도 분석

- ⬜ 기존 전투 결과에서 공개 가능한 대원별 수치 계약 확정
- ⬜ `CombatReportProjectorLogic` 후보와 읽기 전용 report view model 구현
- ⬜ 전투 리포트 UI를 UIBuilder와 RecycleScrollView로 구현
- ⬜ 대원별 피해·탱킹·회복·보호 수치와 비율 표시
- ⬜ 보스 기여도 40/30/30의 결과와 산출 근거 표시
- ⬜ 주요 스킬·상태·전투 종료 원인 요약
- ⬜ RunHistory 또는 결과 리포트에서 Navigate 진입 연결
- ⬜ 활성 전투의 비공개 경쟁 소대 정보 노출 방지

완료 기준:

- UI가 전투 수치나 기여도를 재계산하지 않고 서버 view model만 렌더링한다.
- 수치 합계와 기존 전투 결과가 일치한다.
- 보스 종료 전에는 허용되지 않은 다른 소대의 절대 수치가 노출되지 않는다.
- 빈 데이터, 대원 사망, 회복 0, 보호 0, 동률을 안전하게 표시한다.

### Phase 3 — 문맥형 도움말·규칙 도감

- ⬜ `HelpTopicData`와 `ContextHelpBindingData` 스키마 구현
- ⬜ 카테고리·정렬·locale key·링크 참조 검증 구현
- ⬜ 규칙 도감 UI와 검색/필터/선택 구조 구현
- ⬜ RecycleScrollView 기반 주제 목록과 상세 패널 구현
- ⬜ 오류 코드·화면·결과 사유에서 정확한 주제로 Navigate하는 문맥 도움말 구현
- ⬜ 전투 리포트의 기여도·피해·회복 설명에서 관련 규칙 링크 구현
- ⬜ 존재하지 않는 topic, 순환 링크, 빈 locale key fallback 검증

완료 기준:

- 동일 규칙을 UI 스크립트 여러 곳에 복사하지 않는다.
- 화면과 오류 코드가 안정 topic key로 연결된다.
- 주제 수가 늘어도 정적 UI 엔티티 수가 선형으로 늘지 않는다.
- 도감이 닫힌 뒤 원래 화면 소유권으로 안전하게 복귀한다.

### Phase 4 — Loading Task Ledger·로딩 팁·Audio Cue 완성

- ⬜ Transition Task Ledger의 등록·완료·실패·취소·timeout 구현
- ⬜ 가중 progress와 필수/선택 작업 구분 구현
- ⬜ `LoadingTipData`와 route/tag 기반 팁 선택 구현
- ⬜ 직전 팁 반복 방지와 하나의 취소 가능한 회전 타이머 구현
- ⬜ 실제 진행률이 없을 때 determinate를 가장하지 않는 표시 정책 구현
- ⬜ `AudioCueData` 전체 스키마와 검증 구현
- ⬜ priority, concurrencyGroup, maxVoices, cooldown, volumeScale 적용
- ⬜ 기존 직접 SoundService 호출을 의미 cue key 호출로 점진 이관
- ⬜ BGM crossfade와 SFX 재생이 서로의 generation·볼륨을 침범하지 않는지 검증

완료 기준:

- 로딩 진행률 분모가 0이거나 task가 늦게 등록되어도 오류가 없다.
- 취소된 route의 늦은 완료가 현재 전환을 닫지 않는다.
- 같은 cue의 연속 호출이 카탈로그 정책대로 제한된다.
- 페이드 한 번을 위해 수십 개 Timer를 생성하지 않는다.

### Phase 5 — 리소스 메타데이터 캐시와 에셋 변형 통합

- ⬜ metrics 필드와 계산 가능 resourceType 범위 확정
- ⬜ `PresentationResourceMetricsLogic` 후보의 지연 로드·캐시 구현
- ⬜ sprite/animation 첫 프레임의 width, height, pivot 정규화 구현
- ⬜ UI rect, 월드 표시 offset, collider 보조값의 용도별 분리
- ⬜ Asset Variant Resolver가 선택한 실제 RUID 기준으로 metrics 조회
- ⬜ RUID 변경·fallback·실패 시 캐시 무효화와 안전 기본값 구현
- ⬜ 한 preloadGroup 수직 슬라이스에서 시간·메모리 측정
- ⬜ 전체 자산 일괄 blocking load 금지 정적 감사

완료 기준:

- 같은 RUID는 같은 generation에서 중복 blocking load하지 않는다.
- 잘못된 RUID와 빈 animation frame에서 안전 기본값을 반환한다.
- 1 world unit = 100px 환산이 UI 픽셀 좌표와 혼용되지 않는다.
- metrics 도입 전후 시각 정렬과 초기 로딩 비용을 비교할 수 있다.

### Phase 6 — 상황형 조언과 타입 있는 도메인 이벤트

- ⬜ `ContextAdviceData` 스키마와 Tutorial flow 연계 구현
- ⬜ triggerFact, condition, cooldown, maxShowCount, helpTopicKey 처리
- ⬜ 조언의 완료·무시·다시 보지 않기 상태 저장 경계 구현
- ⬜ 패배·전력 부족·보급 부족 등 첫 조언 수직 슬라이스 선정
- ⬜ 조언이 Navigate와 Tutorial Target Registry만 사용하도록 연결
- ⬜ 필요한 교차 도메인 신호만 타입 있는 Event 계약으로 정의
- ⬜ Event payload 필드·sender·ExecSpace·소유자 문서화
- ⬜ 모든 ConnectEvent에 대응하는 수명 종료·Disconnect 정책 구현
- ⬜ 빈 virtual handler 수십 개를 가진 범용 base component 금지 감사

완료 기준:

- 조언이 도메인 상태를 직접 mutation하지 않는다.
- cooldown과 maxShowCount가 재접속 뒤에도 의도대로 유지된다.
- 구독자는 필요한 event만 연결하고 종료 시 명시적으로 해제한다.
- 직접 호출이 더 단순한 동일 도메인 흐름을 이벤트 버스로 바꾸지 않는다.

### Phase 7 — 통합 회귀·문서·머지 검증

- ⬜ 병합 후 UI 정본에 report/help/advice 바인딩 적용
- ⬜ 모든 신규 최상위 화면의 Navigate 소유권 검증
- ⬜ PC 12.8×7.2와 Mobile 9.6×5.4 레이아웃 검증
- ⬜ 빠른 route 전환, 취소, timeout, 재접속, 데이터 누락 회귀 검증
- ⬜ ContentValidator/DataSetManifest 전체 검증
- ⬜ 신규 직접 Entity path·UUID·SoundService·Timer animation 감사
- ⬜ 관련 기획·기술·운영 문서 최신화
- ⬜ `git diff --check`와 Maker build/runtime 검증
- ⬜ 사용자 확인이 필요한 가독성·모바일 체감 항목을 임의로 `✅` 처리하지 않음

완료 기준:

- Chu Chu 계획과 이번 계획이 중복 관리자를 만들지 않는다.
- 병합 후 UI의 시각 작업과 Wood Reference UI가 보존된다.
- 신규 시스템을 끄더라도 핵심 탐험·전투·정산 흐름이 망가지지 않는다.

## 6. 세부 시스템 계획

### 6.1 전투 리포트·기여도 분석 UI

#### 목표

플레이어가 전투의 승패와 보스 보상의 이유를 이해하게 한다. Maple Auto Battler의 상세 통계 아이디어를 사용하되 현재 HeadlessCombat 결과를 유일한 수치 정본으로 유지한다.

#### 데이터 경계

초기 view model 후보:

| 필드 | 설명 | 권위 |
|---|---|---|
| `combatId` | 전투 식별자 | 서버 전투 결과 |
| `resultCode` | 승리·패배·중단 원인 | 서버 전투 결과 |
| `durationTicks` | 전투 지속 tick | 서버 전투 결과 |
| `partyRows` | 대원별 공개 통계 | Projector가 서버 결과에서 복사 |
| `damageDealt` | 가한 피해 | HeadlessCombat 결과 |
| `damageTaken` | 받은 피해 | HeadlessCombat 결과 |
| `prevented` | 보호·감소 기여 | HeadlessCombat 결과 |
| `healingDone` | 유효 회복 | HeadlessCombat 결과 |
| `contributionBp` | 보스 기여도 결과 | 서버 기여도 정책 |
| `skillHighlights` | 주요 사용 스킬 요약 | bounded combat facts |
| `statusHighlights` | 주요 상태 요약 | bounded combat facts |

추가 통계가 필요하면 먼저 기존 전투 결과가 결정론적으로 보존할 수 있는지 확인한다. UI 요구만으로 전투 시뮬레이션에 무제한 로그를 추가하지 않는다.

#### UI 구조

- 최상위 `CombatReport` 모달 또는 결과 화면의 tab으로 구성한다.
- 진입 방식은 등록된 `OPEN_COMBAT_REPORT` 계열 Navigate 액션으로 확정한다. 실제 액션명은 `UIScreenCoordinatorLogic` 등록 시 정본화하며 구현 전 임의 호출하지 않는다.
- 상단: 결과, 전투 시간, 조우 이름.
- 본문: 대원별 damage/tank/heal/protection 막대와 수치.
- 상세: 주요 스킬·상태·종료 원인.
- 하단: 규칙 도움말, 이전 화면 복귀, 가능한 경우 리플레이 진입.
- 긴 목록은 RecycleScrollView를 사용한다.

#### 공개 범위

- 자기 소대의 전투 완료 수치는 표시할 수 있다.
- 보스 세션 진행 중 다른 소대의 절대 HP·비공개 contribution telemetry는 노출하지 않는다.
- 보스 종료·정산 뒤에도 서버가 공개 DTO에 포함한 범위만 렌더링한다.
- fallback 대체값과 실제 전투 기록을 UI가 구분해야 한다면 서버가 source kind를 명시한다.

#### 검증

- 고정 fixture 결과와 UI 합계가 일치한다.
- damage/healing/prevented가 전부 0인 행도 NaN이나 0 나눗셈 없이 표시된다.
- 기여도 category 합계가 0일 때 기존 재가중 규칙과 같은 결과를 표시한다.
- 화면 진입은 Navigate 후 `CurrentLayer`와 `CurrentScreen` 로그로 증명한다.

#### 롤백

Navigate handler와 화면 노출만 끄면 전투·정산·RunHistory 데이터에 영향이 없도록 읽기 전용 계층으로 둔다.

### 6.2 문맥형 도움말·규칙 도감

#### 목표

복잡한 규칙을 플레이어가 현재 상황에서 즉시 찾아볼 수 있게 한다. 문서의 긴 설명을 UI 스크립트에 복사하지 않고 locale key와 안정 topic key로 관리한다.

#### 데이터 스키마 초안

`HelpTopicData.csv`

| 필드 | 설명 |
|---|---|
| `topicKey` | 안정 primary key |
| `categoryKey` | 전투·탐험·성장·보상·UI 등 분류 |
| `sortOrder` | 카테고리 내 정렬 |
| `titleLocaleKey` | 제목 locale key |
| `bodyLocaleKey` | 본문 locale key |
| `summaryLocaleKey` | 목록 요약, 선택 |
| `relatedTopicKeys` | bounded 관련 주제 키 목록 |
| `visibilityPolicyKey` | 공개 조건, 기본은 ALWAYS |
| `enabled` | 활성 여부 |

`ContextHelpBindingData.csv`

| 필드 | 설명 |
|---|---|
| `contextKey` | 화면·오류·report fact의 안정 키 |
| `topicKey` | 연결할 도움말 주제 |
| `anchorKey` | 상세 내부 섹션, 필요할 때만 사용 |
| `priority` | 여러 연결이 있을 때 우선순위 |
| `enabled` | 활성 여부 |

#### 규칙

- topic 본문은 LocaleDataSet/프레젠테이션 copy를 사용한다.
- UI가 조건을 재계산하지 않고 Projector가 공개 가능한 topic만 제공한다.
- 관련 주제 참조가 자기 자신 또는 순환을 만들어도 탐색이 무한 반복되지 않게 검증한다.
- `contextKey`는 화면 Entity UUID가 아니라 `COMBAT.CONTRIBUTION`, `ERROR.SUPPLY_LOW` 같은 의미 키를 사용한다.
- UI 추가로 기존 GDD 규칙을 임의 변경하지 않는다.

#### 검증

- 중복 topicKey, 존재하지 않는 relatedTopic, 빈 locale key를 build/runtime 검증에서 잡는다.
- 검색어가 비어 있음, 결과 없음, 긴 본문, 미지원 locale fallback을 시험한다.
- 현재 모달을 덮는 경우와 내부 상세 panel로 여는 경우의 소유권 정책을 하나로 확정한다.

#### 롤백

문맥 버튼을 숨겨도 기존 오류·전투·탐험 흐름은 유지된다. 도감 자체는 독립 읽기 전용 화면으로 비활성화 가능하게 한다.

### 6.3 중앙 SFX Audio Cue 정책

#### 목표

직접 RUID 재생을 의미 cue 호출로 바꾸고 중복, 우선순위, 동시 재생 수, cooldown을 한곳에서 관리한다. Chu Chu BGM 상태 관리자와 설정 계층은 공유하지만 BGM과 SFX의 재생 책임은 분리한다.

#### 데이터 스키마 초안

`AudioCueData.csv`

| 필드 | 설명 |
|---|---|
| `cueKey` | 코드가 호출하는 안정 의미 키 |
| `ruid` 또는 `assetKey` | 직접 RUID 또는 PresentationAsset key 중 하나 |
| `busKey` | UI, COMBAT, AMBIENCE 등 |
| `volumeScale` | bus·사용자 설정 이후 추가 배율 |
| `priority` | concurrency 충돌 시 우선순위 |
| `concurrencyGroup` | 동시 재생 제한 그룹 |
| `maxVoices` | 그룹 최대 재생 수 |
| `cooldownMs` | 같은 cue 반복 제한 |
| `repeatPolicy` | 반복 허용 정책 |
| `fallbackCueKey` | 실패 시 대체 cue |
| `enabled` | 활성 여부 |

#### 구조

- `AudioCueCatalogLogic`: schema, key, fallback, concurrency 검증.
- `AudioCueLogic`: cue 요청, dedupe, 우선순위, volume 계산.
- `BGMStateLogic`: 의미 상태와 BGM track만 소유.
- `ClientDisplaySettingsLogic`: master/BGM/SFX volume과 mute 정본.
- 호출자는 `_AudioCueLogic:Play("UI.CONFIRM")` 같은 의미 키만 전달한다.

#### 규칙

- duration timer를 재생 종료의 절대 정본으로 사용하지 않는다.
- fade는 공용 Tween/generation 취소 규칙을 사용한다.
- 화면 로직이 로딩 UI UUID를 찾아 사운드를 막지 않는다. Transition 상태 또는 정책 질의를 사용한다.
- 한 cue 실패가 화면 진행이나 서버 mutation을 막지 않는다.
- 동일 SFX 요청이 서버와 클라이언트에서 중복 발화되지 않도록 ExecSpace를 고정한다.

#### 수직 슬라이스

1. 공용 버튼 confirm/cancel.
2. 리플레이의 hit/critical/death.
3. 전투 결과와 보상 획득.
4. 기존 직접 SoundService 호출을 한 번에 전부 바꾸지 않고 호출군별로 이관한다.

#### 롤백

cue별 enabled 또는 전체 feature flag를 끄면 무음으로 실패하고 게임 로직은 그대로 진행한다.

### 6.4 Loading Task Ledger와 문맥형 로딩 팁

#### 목표

Chu Chu Transition의 `LOADING` 상태를 실제 작업 완료율과 연결하고, 긴 준비 구간에 현재 콘텐츠와 관련된 짧은 팁을 표시한다.

#### 작업 원장 계약

각 task는 다음 정보를 가진다.

| 필드 | 설명 |
|---|---|
| `transitionId` | 현재 전환 식별자 |
| `generation` | stale 완료 차단 |
| `taskKey` | 안정 작업 키 |
| `weight` | progress 가중치 |
| `required` | 실패 시 전환을 막는지 여부 |
| `state` | PENDING/RUNNING/COMPLETE/FAILED/CANCELLED |
| `failureCode` | UI 안전 메시지용 오류 코드 |
| `startedAt` | timeout 판단 |

#### API 책임 초안

- `BeginTransition(routeKey)`
- `RegisterTask(taskKey, weight, required, generation)`
- `StartTask(taskKey, generation)`
- `CompleteTask(taskKey, generation)`
- `FailTask(taskKey, failureCode, generation)`
- `CancelGeneration(generation)`
- `GetProgressSnapshot()`

실제 메서드명은 구현 시 기존 naming convention과 충돌을 확인해 확정한다.

#### 로딩 팁 데이터

`LoadingTipData.csv`

| 필드 | 설명 |
|---|---|
| `tipKey` | 안정 primary key |
| `localeKey` | 표시 문구 |
| `routeTags` | 적용 화면·콘텐츠 태그 |
| `minDisplaySec` | 최소 유지 시간 |
| `weight` | 선택 가중치 |
| `repeatWindow` | 최근 N개 반복 방지 |
| `enabled` | 활성 여부 |

#### 규칙

- 실제 task를 모르는 전환은 가짜 퍼센트를 표시하지 않고 indeterminate 상태를 사용한다.
- task가 동적으로 추가될 때 progress가 뒤로 움직이는 정책을 사전에 정한다. 기본안은 전환 시작 시 필수 task manifest를 먼저 고정하는 것이다.
- 팁 선택은 같은 세션의 최근 항목을 bounded history로 보존한다.
- 팁 변경에 상시 OnUpdate를 사용하지 않고 한 개의 취소 가능한 타이머를 사용한다.
- timeout과 실패 뒤 input blocker를 반드시 해제한다.

#### 롤백

Task Ledger가 비활성화되면 Chu Chu Transition의 indeterminate spinner/fade로 fallback한다.

### 6.5 프레젠테이션 리소스 메타데이터 캐시

#### 목표

Sprite와 AnimationClip의 크기·피벗 차이 때문에 UI와 월드 표시가 흔들리는 문제를 중앙에서 정규화한다. Chu Chu Asset Variant Resolver가 선택한 최종 RUID를 기준으로 동작한다.

#### 메타데이터 후보

| 필드 | 설명 |
|---|---|
| `resourceKey` | logical asset key 또는 실제 RUID cache key |
| `resourceType` | sprite/animationclip |
| `widthPx` | 기준 프레임 너비 |
| `heightPx` | 기준 프레임 높이 |
| `pivotX`, `pivotY` | 기준 pivot |
| `uiOffsetX`, `uiOffsetY` | UI 용도 보정, 선택 |
| `worldOffsetX`, `worldOffsetY` | world unit 보정, 선택 |
| `colliderWidth`, `colliderHeight` | 자동 계산을 허용한 경우만 |
| `sourceRuid` | 계산 기준 실제 RUID |
| `cacheVersion` | invalidation 기준 |

#### 계산·캐시 정책

- 모든 자산을 world 시작 시 동기 로드하지 않는다.
- `preloadGroup` 또는 최초 요청 단위로 계산한다.
- AnimationClip은 용도별 기준 action/frame을 데이터로 명시하고 무조건 첫 프레임을 정답으로 가정하지 않는다.
- UI pixel 값과 world unit 값을 별도 필드와 별도 함수로 유지한다.
- collider 보정은 표현용 sprite 크기를 그대로 전투 판정에 적용하지 않는다. 기존 combat collider 정책이 우선이다.
- 빈 RUID, 지원하지 않는 type, frame 없음은 안전 기본값과 진단 로그를 반환한다.

#### 적용 순서

1. 아이콘 또는 몬스터 표시 한 종류를 수직 슬라이스로 선택한다.
2. 기존 수동 offset과 metrics 결과를 나란히 비교한다.
3. 시각 결과와 로딩 비용이 개선된 경우에만 범위를 확장한다.
4. combat collider 자동 적용은 별도 검증과 승인 전까지 비활성화한다.

#### 롤백

logical asset별 `useMetrics=false` 또는 resolver fallback으로 기존 수동 scale/offset을 유지할 수 있게 한다.

### 6.6 상황형 조언

#### 목표

사용자가 막힌 순간에 짧은 조언을 보여 주고 필요하면 정확한 규칙 도감 주제로 연결한다. 독립 TutorialManager를 만들지 않고 Chu Chu TutorialFlow와 TargetRegistry를 확장한다.

#### 데이터 스키마 초안

`ContextAdviceData.csv`

| 필드 | 설명 |
|---|---|
| `adviceKey` | 안정 primary key |
| `triggerFact` | 패배·보급 부족·전력 부족 등 의미 fact |
| `conditionKey` | 추가 공개 조건 |
| `routeAction` | 필요 시 등록된 Navigate 액션 |
| `targetKey` | 강조할 의미 UI key |
| `copyKey` | 조언 문구 locale key |
| `helpTopicKey` | 자세히 보기 주제 |
| `cooldownSec` | 반복 제한 |
| `maxShowCount` | 계정/세션 최대 노출 |
| `dismissPolicy` | 닫기/다시 보지 않기 정책 |
| `priority` | 여러 조언 충돌 시 우선순위 |
| `enabled` | 활성 여부 |

#### 첫 후보

- 보급 부족으로 행동 불가 → 보급 규칙과 안전 복귀 경로.
- 전투 패배 → 결과 리포트의 받은 피해·회복 부족 항목.
- 보스 기여도 최소치 미달 → 기여도 계산 도움말.
- 감지 실패 또는 상대 정보 부족 → 정찰 규칙 도움말.

정확한 문구, 강제 정도, 보상, 다시 보지 않기 정책은 플레이 흐름의 기획 의도에 영향을 줄 수 있으므로 구현 전에 사용자 승인을 받는다.

#### 규칙

- 조언은 도메인 mutation을 호출하지 않는다.
- 조언이 화면을 이동해야 하면 등록된 Navigate 액션만 사용한다.
- target이 없으면 WAIT_TARGET/timeout 후 메시지만 표시하거나 안전 종료한다.
- 같은 trigger가 반복되어도 cooldown과 maxShowCount를 우회하지 않는다.
- 중요한 오류 메시지를 조언이 덮지 않도록 표시 우선순위를 정의한다.

#### 롤백

advice별 enabled를 끄면 기본 TutorialFlow와 본 게임 흐름은 그대로 유지된다.

### 6.7 타입 있는 도메인 이벤트 계약

#### 목표

서로 다른 도메인·프레젠테이션 계층을 느슨하게 연결해야 하는 경우에만 명시적인 event payload를 사용한다. Maple Auto Battler의 이벤트 이름·payload 분리 장점은 취하고 모든 콘텐츠가 모든 이벤트를 구독하는 구조는 버린다.

#### 이벤트 사용 기준

이벤트를 사용하는 경우:

- 하나의 권위 사실을 여러 독립 프레젠테이션 소비자가 구독해야 한다.
- 발신자가 수신자의 존재를 알 필요가 없어야 한다.
- 동일 도메인의 직접 반환값으로 표현하기 어려운 비동기 완료 사실이다.

직접 호출 또는 DTO 반환을 유지하는 경우:

- 요청자와 수신자가 한 흐름 안에 있고 결과가 즉시 필요하다.
- 서버 mutation 성공/실패를 호출자에게 반환해야 한다.
- 이벤트가 오히려 실행 순서와 소유권을 숨긴다.

#### 초기 이벤트 후보

| Event | 발신자 | 소비자 | 주요 payload |
|---|---|---|---|
| `CombatReportAvailableEvent` | 전투 결과 projector/bridge | 결과·RunHistory UI | combatId, visibility, summary key |
| `TransitionTaskStateChangedEvent` | Transition Task Ledger | loading presenter | generation, taskKey, state, progress |
| `PresentationFactEvent` 확장 | 도메인 projector | advice/badge/tutorial | factKey, sourceId, bounded payload |
| `AudioCueRequestedEvent` | 선택적 presenter | AudioCueLogic | cueKey, sourceKey, intensity |

실제 구현 시 기존 `UIPresentationEvent`로 충분한지 먼저 확인하고, 의미가 겹치는 새 이벤트를 만들지 않는다.

#### 생명주기 규칙

- ConnectEvent 반환 handler를 소유자가 보존한다.
- 화면·Entity 종료 또는 재바인딩 시 명시적으로 Disconnect한다.
- 같은 화면 재진입 시 중복 구독을 막는다.
- map-scoped 이벤트 구독은 map/actor Component 수명에 둔다.
- 세계 전역 Logic의 구독은 세션 전체 유지가 의도된 경우만 허용한다.

#### 검증

- 정적 감사에서 새 ConnectEvent와 해제 경로를 짝지어 확인한다.
- 화면 10회 재진입 후 한 fact당 handler가 한 번만 실행된다.
- sender 파괴·route 변경 뒤 늦은 event가 현재 화면을 갱신하지 않는다.

## 7. 스크립트 관리 가드레일

### 7.1 파일 책임

- 한 파일이 `카탈로그 로드 + 도메인 mutation + UI 렌더 + 저장`을 동시에 소유하지 않는다.
- Projector는 view model 구성만 담당한다.
- Catalog는 데이터 로드·정규화·검증만 담당한다.
- Presenter/UI Logic은 바인딩과 렌더링만 담당한다.
- State/Component는 수명에 따른 mutable state를 소유한다.
- Bridge는 ExecSpace와 요청/응답 경계를 소유하고 게임 규칙을 중복 구현하지 않는다.

### 7.2 크기와 분리 신호

줄 수 하나만으로 자동 분리하지 않되 다음 신호가 두 개 이상이면 책임 분리를 검토한다.

- 서로 다른 도메인 섹션이 한 파일에 함께 있음.
- 독립적으로 검증 가능한 메서드 군이 세 개 이상 있음.
- Entity/UI 프로퍼티가 화면 하위 영역별로 대량 증가함.
- `if id == ...` 콘텐츠 특수 처리가 계속 증가함.
- 변경할 때 관련 없는 fixture와 화면이 반복해서 깨짐.
- 파일명에 `_New`, `Ver2`, `Temp`가 장기 공존함.

현재 대형 파일도 이번 기능을 이유로 무관한 전면 리팩터링하지 않는다. 신규 접점에서 어댑터를 두고, 실제 변경 책임이 겹치는 파일만 점진 분리한다.

### 7.3 콘텐츠 확장 방식

- 도움말·팁·오디오 cue·조언은 행 추가가 기본 확장 방식이다.
- 정말 고유한 행동만 작은 strategy/effect-op handler로 분리한다.
- 콘텐츠 행마다 새 Component를 만들지 않는다.
- 넓은 `Item_1..Item_12` 열보다 자식 행·안정 ID 참조를 우선한다.
- 시즌별 CSV 전체 복제 대신 공통 primary key + season override 구조를 우선한다.

### 7.4 Timer·OnUpdate 규칙

- fade, scale, position 보간은 Tween을 사용한다.
- 팁 회전, cooldown 만료처럼 저빈도 일정은 한 개의 취소 가능한 Timer를 사용한다.
- 한 애니메이션을 위해 프레임 수만큼 Timer를 예약하지 않는다.
- UI Entity마다 상시 OnUpdate를 추가하지 않는다.
- generation이 바뀌면 이전 Timer/Tween callback이 현재 상태를 변경하지 못하게 한다.

### 7.5 경로·UUID·바인딩 규칙

- UIBuilder가 주입한 binding 또는 의미 target registry를 사용한다.
- 런타임 로직에 새 절대 UI path와 UUID를 직접 추가하지 않는다.
- 불가피한 엔진 식별자는 전용 binding/catalog 한곳에서만 소유한다.
- 병합 후 UI에서 바인딩을 재생성해도 도메인 코드가 바뀌지 않아야 한다.

## 8. 데이터와 검증 구조

### 8.1 신규 데이터셋 후보

| 데이터셋 | Primary key | 소유 시스템 | Chu Chu 연계 |
|---|---|---|---|
| `HelpTopicData` | `topicKey` | Help catalog | Tutorial/advice가 참조 |
| `ContextHelpBindingData` | `contextKey` 또는 복합 안정 key | Help catalog | target registry와 의미 key 공유 |
| `AudioCueData` | `cueKey` | Audio cue catalog | BGM/settings 계층 공유 |
| `LoadingTipData` | `tipKey` | Transition presenter | TransitionGroup 사용 |
| `ContextAdviceData` | `adviceKey` | Tutorial/advice | TutorialFlow 확장 |
| `PresentationResourceMetricsData` | `resourceKey` | Asset catalog/cache | Asset Variant Resolver 확장 |

전투 리포트는 원칙적으로 새 정적 데이터셋보다 기존 전투 결과 DTO와 locale/copy catalog를 사용한다.

### 8.2 공통 검증

- 모든 데이터셋은 `DataSetManifestData`에 이름, 최소 행, primary key를 등록한다.
- `ContentValidatorLogic` 또는 전용 catalog validator에서 중복 key를 검사한다.
- 모든 locale key, related topic, fallback cue, fallback asset, helpTopicKey 참조를 검사한다.
- fallback 그래프와 relatedTopic 그래프의 순환을 검사한다.
- number/integer 범위, 음수 weight, 음수 cooldown, maxVoices 0 등 잘못된 값을 거부한다.
- 운영자 편집 문서는 실제 필드와 같은 작업에서 최신화한다.

### 8.3 데이터 migration 원칙

- 기존 RUID나 문구를 한 번에 전부 새 카탈로그로 옮기지 않는다.
- 수직 슬라이스가 검증된 호출군부터 새 key로 전환한다.
- 구 key와 신 key가 공존하는 동안 정본과 fallback 방향을 명시한다.
- migration 완료 후 `_New`, `Ver2`, legacy alias를 정리할 별도 체크리스트를 둔다.

## 9. 구현 파일 후보와 변경 경계

아래 파일명은 구현 전 충돌과 현재 naming convention을 확인한 뒤 확정한다.

| 기능 | 신규 후보 | 기존 변경 후보 | 변경 금지/주의 |
|---|---|---|---|
| Combat Report | `CombatReportProjectorLogic.mlua`, report binding, `.ui` | Headless result adapter, RunHistory/Result entry | 전투 공식 UI 재구현 금지 |
| Help/Codex | help catalog/logic, two CSVs, `.ui` | UIScreenCoordinator action | 정적 topic node 대량 생성 금지 |
| Audio Cue | cue catalog/logic, CSV | BGMState, ClientDisplaySettings, 직접 sound 호출부 | BGM 관리자 중복 금지 |
| Task Ledger/Tips | transition task support, tip catalog | Chu Chu UITransitionLogic/TransitionGroup | 별도 loading group 금지 |
| Resource Metrics | metrics cache/catalog | PresentationAssetCatalog/Variant Resolver | 전체 자산 일괄 blocking load 금지 |
| Context Advice | advice catalog/logic, CSV | Chu Chu TutorialFlow/TargetRegistry | 독립 TutorialManager 금지 |
| Typed Events | 소수 event 파일 | UIPresentationEventBus/consumers | 범용 30-event base component 금지 |

병합 후 정본인 UI에는 의미 binding만 최소 변경으로 적용한다. Wood Reference UI는 변경·삭제하지 않는다.

## 10. 시스템 의존성

| 선행 요소 | 후행 요소 | 이유 |
|---|---|---|
| Navigate/화면 소유권 | Report, Help, Advice | 최상위 진입 정본 |
| Chu Chu Transition | Task Ledger, Loading Tips | 별도 loading 계층 방지 |
| Chu Chu UI Motion | Report, Help, Advice | 공용 취소·복원 모션 |
| BGM State + Settings | Audio Cue | 음량·mute·의미 상태 공유 |
| Asset Variant Resolver | Resource Metrics | 최종 선택 RUID 기준 계산 |
| HelpTopic Catalog | Context Advice, Combat Report | 자세히 보기 연결 |
| Combat result DTO | Combat Report | 서버 권위 수치 정본 |
| Typed presentation facts | Context Advice | 도메인 결합 없는 trigger |
| `c0e42f86` 병합 후 UI 정본 | 탐험 화면 entry/target 최종 binding | 시각 작업 보존 |

순환 금지:

- Help UI가 Combat 도메인을 호출하지 않는다.
- Advice가 Help UI를 직접 `Open()`하지 않고 Navigate/context key를 전달한다.
- Transition이 도메인 task를 시작하지 않고 task 상태만 집계한다.
- AudioCueLogic이 화면 상태를 직접 판단하지 않고 cue 요청과 policy만 처리한다.

## 11. 검증 매트릭스

| 검증 종류 | 대상 | 통과 조건 |
|---|---|---|
| 정적 구조 | 전체 | 중복 관리자, raw `.ui` 수정, 신규 직접 Open 진입 없음 |
| 데이터 | 모든 신규 CSV | manifest, primary key, locale/ref/fallback 검증 통과 |
| 전투 fixture | Combat Report | 기존 결과와 per-member/total 수치 일치 |
| 공개 범위 | Combat Report | 활성 보스의 비공개 경쟁 telemetry 미노출 |
| 화면 소유권 | Report/Help/Advice | Navigate 후 기대 layer/screen 로그 확인 |
| 비동기 회귀 | Transition/Metrics/Advice/Audio | stale callback이 현재 상태를 변경하지 않음 |
| 이벤트 수명 | Typed Events | 재진입 후 중복 handler 없음, 종료 시 disconnect |
| 오디오 | Audio Cue/BGM | priority/concurrency/cooldown/volume/mute 정상 |
| 로딩 | Task Ledger | complete/fail/cancel/timeout/분모 0 정상 처리 |
| 에셋 | Metrics/Variant | PC/mobile/fallback/invalid RUID 안전 처리 |
| PC UI | 전체 | 12.8×7.2 기준 레이아웃과 목록 가독성 |
| Mobile UI | 전체 | 9.6×5.4, touch, 메모리·첫 진입 체감 — 사용자 테스트 필요 |
| Git/UI 회귀 | 병합 후 UI 관련 | 병합된 시각 변경과 Wood Reference 보존 |

표준 Maker 검증 순서:

1. Stop 상태 확인
2. workspace refresh
3. build 로그 확인
4. Play
5. `_UIScreenStateLogic:Navigate()`로 대상 화면 진입
6. `CurrentLayer`, `CurrentScreen` 또는 `DE-UI OWNER` 로그 확인
7. 기능 상태를 로그로 확인
8. normal 로그의 내부 오류 확인
9. Play 중지

`maker_execute_script`를 사용했다면 전달 성공을 기능 성공으로 간주하지 않고 매 호출 뒤 normal 로그를 확인한다. 스크린샷은 화면 대분류 확인에만 사용하며 작은 문구·수치·선택 상태는 로그로 검증한다.

## 12. 위험과 대응

| 위험 | 영향 | 대응 |
|---|---|---|
| Chu Chu 기능과 중복 관리자 생성 | 상태 불일치·회귀 | §3 단일 소유권 표를 구현 전 파일 감사 기준으로 사용 |
| Combat Report가 전투 공식 복제 | 결과 불일치 | 서버 view model만 렌더, fixture 대조 |
| 도움말이 GDD와 다른 규칙 서술 | 플레이어 오안내 | locale/copy 작성 시 기획 승인, 현재 코드·GDD 대조 |
| Task 동적 추가로 progress 역행 | 로딩 신뢰 저하 | 시작 manifest 고정 또는 명시적 indeterminate 전환 |
| Audio cue 폭주 | 소음·성능 저하 | concurrencyGroup/maxVoices/cooldown |
| 수십 Timer 기반 fade 재발 | callback 경쟁·부하 | Tween + generation, 정적 Timer 패턴 감사 |
| Metrics startup 일괄 로드 | 초기 정지·메모리 증가 | lazy/preloadGroup, 수직 슬라이스 계측 |
| Advice 과다 노출 | 플레이 방해 | cooldown/maxShowCount/dismiss policy |
| Event bus 남용 | 실행 흐름 은닉 | 사용 기준 통과한 교차 도메인 fact만 event화 |
| ConnectEvent 해제 누락 | 재진입 중복 처리 | handler 보존·Disconnect fixture |
| 병합 후 UI를 대량 재기록 | 시각 작업 손실 | 데이터/로직 우선, 최종 binding만 최소 변경 |

## 13. 롤백 전략

각 시스템은 독립적으로 끌 수 있어야 한다.

| 시스템 | 롤백 방식 | 핵심 흐름 영향 |
|---|---|---|
| Combat Report | Navigate action/entry 숨김 | 전투·정산 영향 없음 |
| Help/Codex | context 버튼과 화면 비활성 | 본 게임 영향 없음 |
| Audio Cue | 전체 또는 cue별 enabled=false | 무음 fallback, 로직 영향 없음 |
| Task Ledger | indeterminate Transition fallback | 화면 전환 유지 |
| Loading Tips | tip presenter 비활성 | 로딩 기능 유지 |
| Resource Metrics | asset별 수동 offset fallback | 기존 표시 유지 |
| Context Advice | advice별 enabled=false | Tutorial/본 게임 유지 |
| Typed Events | 소비자 구독 해제·직접 DTO 경로 유지 | 권위 mutation 영향 없음 |

롤백을 위해 구 구현을 무기한 이중 정본으로 유지하지 않는다. 수직 슬라이스 검증 뒤 migration 완료 시 legacy 경로 제거 작업을 체크리스트로 관리한다.

## 14. 구현 전 사용자 결정 게이트

다음 항목은 구현 직전에 사용자의 기획·시각 확인이 필요하다.

1. 전투 리포트를 전투 직후 자동 노출할지, 결과 화면의 선택 tab으로 둘지
2. 보스 기여도와 다른 소대 통계의 공개 시점과 공개 범위
3. 규칙 도감의 초기 카테고리와 첫 작성 topic 목록
4. 상황형 조언의 첫 trigger, 강제 정도, 다시 보지 않기 정책
5. Audio cue별 실제 RUID와 bus·동시 재생 정책
6. 로딩 팁의 문체와 스포일러 허용 범위
7. Resource Metrics를 collider 보조까지 확장할지, 초기에는 UI/world 정렬로 제한할지

기본 권장안:

- 전투 리포트는 결과 화면의 선택 tab + 중요 보스전에서만 진입 유도.
- 다른 소대의 상세 수치는 보스 종료·정산 후 서버 공개 DTO 범위로 제한.
- 첫 도움말은 전투 결과, 보급, 정찰, 부상, 보스 기여도부터 시작.
- 첫 조언은 보급 부족과 전투 패배 두 종류로 제한.
- Metrics는 초기에는 UI/world 표시 정렬까지만 적용하고 collider 자동 적용은 보류.

## 15. 문서 최신화 규칙

이 계획을 구현할 때 코드·데이터·UI 구조가 바뀌면 같은 작업에서 다음 문서의 관련 서술을 확인하고 현재 구현과 충돌하는 내용만 최신화한다.

- `Docs/GameDesignDocument.md`
- `Docs/GDD_Appendices/02_DB_Table_Spec.md`
- `Docs/GDD_Appendices/07_Screens_User_Flows.md`
- `Docs/GDD_Appendices/16_UI_Implementation_Spec.md`
- `Docs/GDD_Appendices/17_Runtime_Implementation_Contract.md`
- `Docs/GDD_Appendices/18_Technical_Design_Document.md`
- `Docs/Architecture_Guide.md`
- `Docs/StateMachine_Matrix.md`
- `Docs/Operations/Runtime_UI_Verification.md`
- `RootDesk/MyDesk/Data/Catalogs/DATA_EDIT_HERE.md`
- `RootDesk/MyDesk/Data/Catalogs/ASSET_EDIT_HERE.md`
- `Docs/ChuChu_Burger_Adoption_Plan.md`의 실제 상태·인터페이스와 충돌하는 부분

기획 의도가 바뀌는 전투 정보 공개 범위, 조언 강제 정책, 도움말 문구는 임의로 확정하지 않고 변경 문구를 먼저 제시해 승인받는다. `Archive/`와 `.ai-bridge/`는 과거 기록이므로 소급 수정하지 않는다.

## 16. 전체 실행 체크리스트

### 준비·통합 경계

- ⬜ Chu Chu 계획의 구현 상태와 파일 후보 재확인
- ⬜ `c0e42f86` 병합 후 UI와 현재 사용자 변경 확인
- ✅ Navigate/UIGroup/modal root 기준선 저장
- ⬜ 제외 범위 두 항목 확인
- ⬜ 신규 dataset manifest·primary key 설계

### 공용 기반

- ✅ Transition + Motion 기반
- ⬜ Task Ledger 확장점
- 🟡 BGM + master volume 경계 완료, Audio Cue 확장 미착수
- 🟡 Asset Variant 기반 완료, Metrics 확장 미착수
- 🟡 Tutorial Target 기반 완료, Context Advice 확장 미착수

### 전투 리포트

- ⬜ 공개 DTO 계약
- ⬜ Projector
- ⬜ UIBuilder 화면과 binding
- ⬜ contribution 설명
- ⬜ RunHistory/Result Navigate 연결
- ⬜ 공개 범위 fixture

### 도움말·규칙 도감

- ⬜ HelpTopic/ContextHelp 데이터
- ⬜ Catalog·validator
- ⬜ 목록·상세 UI
- ⬜ 오류/화면/report fact 연결
- ⬜ locale·관련 topic 검증

### 로딩·오디오

- ⬜ Task complete/fail/cancel/timeout
- ⬜ LoadingTip 선택·반복 방지
- ⬜ AudioCue priority/concurrency/cooldown
- ⬜ 직접 SoundService 호출 단계적 이관
- ⬜ Timer fade 금지 감사

### 에셋 메타데이터

- ⬜ resource type·frame 정책
- ⬜ lazy metrics cache
- ⬜ UI/world 단위 분리
- ⬜ variant/fallback/invalidation
- ⬜ 수직 슬라이스 성능 비교

### 조언·이벤트

- ⬜ ContextAdvice 데이터와 승인
- ⬜ TutorialFlow 연계
- ⬜ cooldown/maxShowCount/저장
- ⬜ 최소 typed event 계약
- ⬜ Connect/Disconnect 수명 회귀

### 완료 게이트

- ⬜ 파티 상호작용 설명 UI가 추가되지 않음
- ⬜ 오브젝트 풀이 추가되지 않음
- ⬜ 중복 Transition/BGM/Asset/Tutorial 관리자가 없음
- ⬜ raw `.ui` 편집과 직접 top-level `Open()` 진입이 없음
- ⬜ 모든 데이터 validator 통과
- ⬜ `git diff --check` 통과
- ⬜ Maker refresh/build/play/logs/stop 통과
- ⬜ 병합 후 UI와 Wood Reference UI 보존 확인
- ⬜ 관련 현재형 문서 최신화
- ⬜ 사용자 테스트 필요 항목을 임의로 `✅` 처리하지 않음

## 17. 권장 구현 순서 요약

가장 안전한 통합 순서는 다음과 같다.

1. Phase 0 기준선과 병합 후 UI 경계 고정
2. Chu Chu Transition·Motion·BGM·Asset·Tutorial의 공용 기반과 확장 인터페이스
3. 기존 전투 결과를 사용하는 전투 리포트 수직 슬라이스
4. HelpTopic 카탈로그와 전투 리포트의 문맥 도움말 연결
5. Task Ledger·로딩 팁과 Audio Cue 완성
6. Asset Variant와 Resource Metrics 수직 슬라이스
7. TutorialFlow에 상황형 조언 두 종류 연결
8. 실제 필요한 교차 도메인 fact만 typed event로 정리
9. 병합 후 UI 정본에 최종 entry/target binding 적용
10. 전체 PC/mobile·비동기·문서 회귀 검증

핵심 우선순위는 **공용 기반을 한 벌만 만들고, 전투 리포트와 규칙 설명처럼 현재 데이터로 즉시 가치가 나는 기능부터 수직 슬라이스로 완성하는 것**이다.
