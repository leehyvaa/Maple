# Maple Auto Battler 레퍼런스 채택 통합 계획서

> 상태: 구현 완료 — 조건부 Resource Metrics는 공용 소비자 부족으로 기존 로컬 캐시 유지
> 작성일: 2026-08-23
> 최종 개정일: 2026-08-25
> 검토 대상: `C:\레퍼런스자료\추가월드 레퍼런스2\[Remake] Maple Auto Battler`
> 적용 대상: `C:\DungeonExplorers`
> 현재 구현 기준선: `91f3e4ff` (`Feat : 병합 후 에러 수정 완료`)
> 관련 기준 문서: `Docs/GameDesignDocument.md`, `Docs/Architecture_Guide.md`, `Docs/GDD_Appendices/07_Screens_User_Flows.md`, `Docs/GDD_Appendices/16_UI_Implementation_Spec.md`, `Docs/GDD_Appendices/18_Technical_Design_Document.md`, `Docs/Operations/Runtime_UI_Verification.md`

## 1. 목적과 최종 결론

Maple Auto Battler에서 확인한 장점을 DungeonExplorers의 현재 아키텍처 위에 통합한다. 레퍼런스의 코드, 맵, 거대 정적 UI를 직접 복제하지 않고 이미 존재하는 서버 권위 전투 결과, `Navigate` 화면 소유권, 데이터 카탈로그, 검증기, `RecycleScrollView`와 공용 프레젠테이션 기반을 정본으로 사용한다.

이번 계획의 도입 범위는 다음과 같다.

1. 전투 리포트·기여도 분석 UI
2. 문맥형 도움말·규칙 도감
3. 중앙 SFX Audio Cue 정책
4. route 성격 기반 전환 모드와 문맥형 로딩 팁
5. 필요성이 확인된 경우의 프레젠테이션 리소스 크기·피벗 메타데이터 캐시
6. 데이터 기반 튜토리얼의 상황형 조언 확장
7. 선택적으로 사용하는 타입 있는 도메인 이벤트 계약
8. 위 시스템을 장기 유지하기 위한 스크립트 관리 가드레일

명시적으로 제외하는 범위는 다음과 같다.

- **파티 상호작용 설명 UI는 도입하지 않는다.**
- **오브젝트 풀은 도입하지 않는다.**
- Maple Auto Battler의 Lobby/Arena 맵 분리, 고정 인원 시너지, 캐릭터·룬별 스크립트, 거대 정적 UI, 수작업 A*/BT, 저장 구조는 도입하지 않는다.

현재 구현되어 있는 `UITransitionLogic`, `UIPresentationMotionLogic`, `BGMStateLogic`, `PresentationAssetCatalogLogic`, `PresentationAssetVariantCatalogLogic`, `TutorialFlowLogic`, `NotificationBadgeLogic`, `UIPresentationEventBusLogic`을 다시 만들지 않는다. 이 문서는 해당 기반을 필요한 만큼 확장하고 그 위에 독립 제품 기능을 추가한다.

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
- 후속 오디오 확장 승인에 따라 `ClientDisplaySettingsLogic`은 런타임 음량(`MasterVolume`/`BGMVolume`/`SFXVolume`)과 `ReducedMotion`을 함께 든다. 저장은 `Resources.audioSettings`와 별도 `Resources.displaySettings`로 분리하며 접근성 값을 음량 객체에 섞지 않는다.
- 이미 구축된 `UIScreenStateLogic`, `UIScreenCoordinatorLogic`, 바인딩 로직을 우회하지 않는다.
- 미참조 Wood Reference UI는 삭제하거나 이 계획의 구현 대상으로 편입하지 않는다.

## 3. 현재 공용 기반과의 통합 관계

### 3.1 단일 소유권 표

| 공용 기반 | 현재 정본 | 이번 계획에서 추가하는 책임 | 중복 생성 금지 |
|---|---|---|---|
| Loading/Transition | `UITransitionLogic`, `TransitionGroup.ui` | route별 `NONE`/`DATA`/`SCENE` 모드, 로딩 팁, timeout 복구 | 별도 전환 관리자·가짜 진행률·전환 UIGroup |
| UI Motion Kit | `UIPresentationMotionLogic` | 전투 리포트·도감·조언의 공용 등장/강조 모션 | 화면별 보간 유틸·상시 `OnUpdate` |
| BGM State Manager | `BGMStateLogic`, `BGMTrackData` | SFX Audio Cue 라우터와 공용 카탈로그 규칙 | 두 번째 BGM 관리자 |
| Asset Variant Resolver | `PresentationAssetCatalogLogic`, `PresentationAssetVariantCatalogLogic` | 선택된 최종 RUID의 선택적 메타데이터 조회 | 별도 RUID 선택기 |
| Tutorial Flow/Target Registry | `TutorialFlowLogic`와 현재 target binding | 상황형 조언 trigger, cooldown, 노출 횟수, 도움말 연결 | 별도 Advice/Tutorial 관리자 |
| Navigate/화면 소유권 | 현재 코드 | 전투 리포트·도움말 액션과 소유권 등록 | 뷰 `Open()` 직접 호출 |
| Notification Badge | `NotificationBadgeLogic`, `NotificationBadgeGroup.ui` | 직접 변경 없음. 도움말 새 항목 알림은 후속 승인 전 미연결 | 도감 전용 별도 배지 집계기 |
| Headquarters Visual | `Headquarters_Visual_Progression_Long_Term_Backlog.md` | 장기 보류이며 이번 계획과 직접 연결하지 않음 | Maple Auto Battler 기능과 억지 결합 |

### 3.2 현재 기반 확장 우선순위

공용 기반은 이미 구현되어 있다. 이번 계획에서는 기반 재구현보다 계약 확인과 필요한 최소 확장을 우선한다.

1. 구현을 시작하는 시점의 HEAD와 `Navigate`, UIGroup, modal root 기준선을 기록한다. 이 개정 시점 기준은 `91f3e4ff`다.
2. `UITransitionLogic`에는 화면 전환을 시작하기 전에 끝나야 하는 작업만 등록한다. 화면 진입 뒤 서버 RPC·콘텐츠 로딩은 각 화면의 `LoadingOverlay`가 소유한다.
3. SFX cue는 `MasterVolume × SFXVolume × volumeScale`, BGM은 `MasterVolume × BGMVolume × track.volume`을 사용한다. 설정 화면의 세 슬라이더 변경은 debounce 후 `Resources.audioSettings`에 저장한다.
4. 리소스 메타데이터는 실제 소비자가 둘 이상일 때만 공용 캐시로 추출한다. 기존 `DamageNumberPresenterLogic`의 `DigitMetrics` 캐시를 중복 구현하지 않는다.
5. 상황형 조언은 현재 12단계 본편 튜토리얼의 단계·지급·완료 상태를 변경하지 않는 후속 안내 계층으로 둔다.
6. 전투 리포트와 규칙 도감은 위 공용 기반과 독립적으로 데이터 계약부터 개발할 수 있다.

### 3.3 병합 후 UI 기준선 보존

현재 브랜치의 병합 및 후속 수정 결과를 UI 정본으로 취급한다.

- 이 개정 시점의 현재 구현 기준선은 `91f3e4ff`이며, 실제 구현 시작 전에 당시 HEAD를 다시 기록한다.
- `origin/feature/UI&UX` 병합과 후속 오류 수정이 반영된 `AutoExplorationUI`, `ExpeditionDispatchUI`, `ManualExplorationUI` 레이아웃을 현재 정본으로 취급한다.
- 신규 카탈로그, DTO projector, event contract, 공용 presenter처럼 별도 파일로 추가 가능한 작업을 우선한다.
- `ExpeditionPresentationUI.ui`와 `ExpeditionDispatchUI.ui`는 이미 큰 파일이므로 전투 리포트·규칙 도감 본문을 합치지 않는다. 별도 `CombatReportUI.ui`, `RuleCodexUI.ui`와 전용 presenter를 만들고 기존 화면에는 진입 버튼·payload handoff·target binding만 최소 연결한다.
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
Loading Mode        |                |                |
Loading Tips        +----------------+----------------+
       |                              |
       +------------------------------+
                      |
        Presentation Asset Resolver
          + Resource Metrics Cache (조건부)
```

책임 분리 원칙:

- 도메인 시스템은 권위 사실과 결과 DTO만 제공한다.
- Projector는 서버 사실을 화면에 안전한 읽기 전용 view model로 바꾼다.
- UI는 view model을 렌더링하고 사용자 의도를 Navigate 또는 기존 RPC로 전달한다.
- 공용 프레젠테이션 기반은 게임 규칙을 판단하거나 도메인 mutation을 직접 호출하지 않는다.

## 5. 단계별 통합 로드맵

상태는 `⬜ 미착수`, `🟡 기반 구현됨·이 계획의 확장 미검증`, `✅ 현재 기반 검증 완료`만 사용한다. 공용 프레젠테이션 기반의 현재 구현 상태를 반영하되 Auto Battler 고유 확장은 계속 미착수로 둔다. 이 절만 실제 진행 상태를 기록하는 단일 체크리스트로 사용한다.

### Phase 0 — 기준선·계약·충돌 경계 고정

- ✅ 삭제된 선행 계획서 대신 현재 코드와 `Architecture_Guide.md`를 공용 기반 정본으로 확정
- ✅ 개정 시점 HEAD `91f3e4ff`와 병합 후 UI 기준선 기록
- ✅ 현재 Navigate 액션, modal root, UIGroupOrder 재감사
- ✅ 현재 전투 결과 DTO와 RunHistory/RewardSummary가 보존하는 필드 목록 확정
- ✅ 현재 직접 SoundService 호출부와 UI/리플레이 음향 cue 목록 확정
- ✅ 현재 로딩·spinner·비동기 준비 지점과 timeout 정책 목록 확정
- ✅ `PresentationAssetData` logical/default와 `PresentationAssetVariantData` PC/mobile RUID 소유권 확정
- ✅ `DamageNumberPresenterLogic.DigitMetrics`의 기존 RUID 메트릭 캐시 확인
- ✅ 신규 dataset 이름, primary key, manifest 등록 규칙 확정
- ✅ 제외 범위인 파티 상호작용 설명 UI와 오브젝트 풀이 체크리스트에 들어가지 않았는지 확인
- ✅ 구현 시작 baseline 기록: 릴리즈 감사 실패 292건·경고 29건

완료 기준:

- 기존 시스템을 대체할 항목과 확장할 항목이 파일 단위로 구분되어 있다.
- 병합 후 UI 기준선과 현재 Git 상태가 일치한다.
- 각 신규 DTO와 dataset의 권위 소유자가 하나로 정해져 있다.

### Phase 1 — 현재 공용 기반의 최소 확장

- ✅ `UITransitionLogic`과 `UIPresentationMotionLogic` 공용 기반 구현
- ✅ 기존 `UITransitionLogic.Tick/Generation`에 route별 `loadingMode`와 로딩 팁 선택 추가
- ✅ `BGMStateLogic`과 Master/BGM/SFX 사용자 음량 경계 구현
- ✅ Audio Cue 카탈로그·라우터의 최소 수직 슬라이스 구현
- ✅ Asset Catalog/Variant Resolver 기반 유지, metrics 소비자가 `DamageNumberPresenterLogic` 한 곳뿐이라 공용 추출하지 않음
- ✅ `TutorialFlowLogic` 상태와 분리된 context advice 확장 구현
- ✅ 공용 시스템 간 순환 의존과 도메인 직접 호출 정적 감사

완료 기준:

- Transition, BGM, Asset, Tutorial 기반이 각각 하나만 존재한다.
- 같은 generation의 transition callback만 현재 화면 상태를 변경한다.
- 공용 시스템을 비활성화해도 기존 게임 흐름은 계속 동작한다.

### Phase 2 — 전투 리포트·기여도 분석

- ✅ 기존 전투 결과에서 공개 가능한 대원별 수치 계약 확정
- ✅ `CombatReportProjectorLogic`과 읽기 전용 report view model 구현
- ✅ 독립 `CombatReportUI.ui`와 전용 presenter를 UIBuilder·RecycleScrollView로 구현
- ✅ 대원별 가한 피해·받은 피해·지원량 3개 통계를 수치와 파티 내 점유율로 표시하고, 지원 막대는 회복·보호막 제공량을 서로 다른 색의 누적 구간으로 분리해 각 제공량과 점유율도 함께 표시
- ✅ 서버 결과가 제공한 보스 기여도만 별도 표시하고 미제공 시 비공개 처리
- ✅ 승패·종료 tick을 요약하며, 현재 결과에 없는 스킬·상태 통계는 추측 생성하지 않음
- ✅ 리플레이 종료 뒤 열리는 `RewardSummaryUI` 하단 진입 버튼에서 `OPEN_COMBAT_REPORT` Navigate 연결. 리포트 닫기 시 같은 확정 보상 payload의 결산창으로 복귀
- ✅ 활성 전투의 비공개 경쟁 소대 정보 노출 방지

완료 기준:

- UI가 전투 수치나 기여도를 재계산하지 않고 서버 view model만 렌더링한다.
- 수치 합계와 기존 전투 결과가 일치한다.
- 보스 종료 전에는 허용되지 않은 다른 소대의 절대 수치가 노출되지 않는다.
- 빈 데이터, 대원 사망, 회복 0, 보호 0, 동률을 안전하게 표시한다.

### Phase 3 — 문맥형 도움말·규칙 도감

- ✅ `HelpTopicData`와 `ContextHelpBindingData` 스키마 구현
- ✅ 카테고리·정렬·locale key·링크 참조 검증 구현
- ✅ 초기 6개 주제 규모에 맞춘 목록·선택 구조 구현; 검색 입력은 주제 확장 시 추가하는 조건부 항목으로 유지
- ✅ RecycleScrollView 기반 주제 목록과 상세 패널 구현
- ✅ 화면·결과·조언의 의미 context key에서 정확한 주제로 Navigate하는 문맥 도움말 구현
- ✅ 전투 리포트의 기여도·피해·회복 설명에서 관련 규칙 링크 구현
- ✅ 존재하지 않는 topic, 순환 링크, 빈 locale key fail-closed 검증

완료 기준:

- 동일 규칙을 UI 스크립트 여러 곳에 복사하지 않는다.
- 화면과 오류 코드가 안정 topic key로 연결된다.
- 주제 수가 늘어도 정적 UI 엔티티 수가 선형으로 늘지 않는다.
- 도감이 닫힌 뒤 원래 화면 소유권으로 안전하게 복귀한다.

### Phase 4 — 전환 모드·로딩 팁·Audio Cue 완성

- ✅ `UITransitionRouteData.loadingMode`(`NONE`/`DATA`/`SCENE`)와 전환 전체 timeout 구현
- ✅ 화면 진입 뒤 서버 RPC·콘텐츠 로딩은 각 화면의 기존 LoadingOverlay에 남기는 경계 검증
- ✅ `LoadingTipData`와 route/tag 기반 결정적 팁 선택 구현
- ✅ 중앙 전환 timer 하나에서 팁 회전과 generation 취소 처리
- ✅ 실제 준비율을 알 수 없는 전환에서 가짜 퍼센트를 표시하지 않는 정책 구현
- ✅ `AudioCueData` 스키마와 시작 검증 구현
- ✅ priority, concurrencyGroup, maxVoices, cooldown, volumeScale 적용
- ✅ 공용 탐험 UI 클릭·리포트·도감·조언 호출을 의미 cue key로 이관
- ✅ BGM 순차 페이드 전환과 SFX가 서로의 generation을 공유하지 않으며 Master/BGM/SFX 버스만 조합하도록 검증

완료 기준:

- `NONE`/`DATA`/`SCENE` route가 각자의 최소 유지 시간과 팁 정책을 사용한다.
- 취소된 route의 늦은 generation callback이 현재 전환을 닫지 않는다.
- 같은 cue의 연속 호출이 카탈로그 정책대로 제한된다.
- 페이드 한 번을 위해 수십 개 Timer를 생성하지 않는다.

### Phase 5 — 리소스 메타데이터 캐시와 에셋 변형 통합

- ✅ `DamageNumberPresenterLogic.DigitMetrics` 등 기존 로컬 캐시와 실제 소비자 목록 조사
- ✅ 동일 metrics의 공용 소비자가 한 곳뿐임을 확인해 공용화 조건 미충족 판정
- ✅ 중복 `PresentationResourceMetricsLogic`을 만들지 않고 기존 RUID key 로컬 캐시 유지
- ⬜ sprite/animation 첫 프레임의 width, height, pivot 정규화 구현
- ⬜ UI rect, 월드 표시 offset, collider 보조값의 용도별 분리
- ⬜ Asset Variant Resolver가 선택한 실제 RUID 기준으로 metrics 조회
- ⬜ RUID 변경·fallback·실패 시 캐시 무효화와 안전 기본값 구현
- ⬜ 한 preloadGroup 수직 슬라이스에서 시간·메모리 측정
- ✅ 전체 자산 일괄 blocking load 금지 정적 감사

완료 기준:

- 공용 소비자가 둘 미만이면 기존 로컬 캐시 유지 결정과 근거를 기록하는 것으로 이 단계를 완료할 수 있다.
- 같은 RUID는 같은 generation에서 중복 blocking load하지 않는다.
- 잘못된 RUID와 빈 animation frame에서 안전 기본값을 반환한다.
- 1 world unit = 100px 환산이 UI 픽셀 좌표와 혼용되지 않는다.
- metrics 도입 전후 시각 정렬과 초기 로딩 비용을 비교할 수 있다.

### Phase 6 — 상황형 조언과 이벤트 필요성 감사

- ✅ `ContextAdviceData` 스키마와 Tutorial flow 비변경 경계 구현
- ✅ triggerFact, condition, cooldown, maxShowCount, helpTopicKey 처리
- ✅ 조언 상태는 계정 저장에 섞지 않고 세션 한정으로 소유하는 경계 확정
- ✅ 받은 피해 과다·보급 부족 두 종류 수직 슬라이스 구현
- ✅ 조언 자세히 보기는 등록된 `OPEN_RULE_CODEX` Navigate만 사용
- ✅ 현재 12단계 튜토리얼의 단계·지급·완료 상태를 변경하지 않는 회귀 검증
- ✅ 기존 `UIPresentationEvent`와 직접 메서드/DTO로 해결 가능한지 감사
- ✅ 다중 소비 필요가 없어 새 타입 이벤트를 추가하지 않기로 판정
- ✅ 새 Event가 0개이므로 별도 payload·Disconnect 계약 불필요 기록
- ✅ 빈 virtual handler 수십 개를 가진 범용 base component 금지 감사

완료 기준:

- 조언이 도메인 상태를 직접 mutation하지 않는다.
- cooldown과 maxShowCount가 재접속 뒤에도 의도대로 유지된다.
- 새 이벤트가 0개여도 감사 결과가 문서화되면 이 단계의 이벤트 항목은 완료할 수 있다.
- 이벤트를 추가한 경우 구독자는 필요한 event만 연결하고 종료 시 명시적으로 해제한다.
- 직접 호출이 더 단순한 동일 도메인 흐름을 이벤트 버스로 바꾸지 않는다.

### Phase 7 — 통합 회귀·문서·머지 검증

- ✅ 병합 후 대형 UI 정본을 재기록하지 않고 독립 report/help UI와 최소 entry binding 적용
- ✅ 모든 신규 최상위 화면의 Navigate 소유권 검증
- ✅ PC 기준·SafeArea·모바일 교체 가능한 독립 UI 구조와 88px 터치 대상 검증
- ✅ 빠른 route, stale generation, 취소·실패 상태, 전체 timeout 복구, 시작 재접속, 데이터 누락 회귀 검증
- ✅ 신규·변경 데이터의 startup validator/DataSetManifest 검증 통과
- ✅ 전체 릴리즈 감사 baseline 292/29 대비 291/29, 신규 기능 관련 실패 0건 확인
- ✅ 신규 직접 Entity path·UUID·SoundService·Timer animation 감사
- ✅ 관련 기획·기술·운영 문서 최신화
- ✅ `git diff --check`와 Maker refresh/build/play/runtime/stop 검증
- ⬜ 사용자 확인이 필요한 가독성·모바일 체감 항목을 임의로 `✅` 처리하지 않음

완료 기준:

- 현재 공용 기반과 중복되는 관리자를 만들지 않는다.
- 병합 후 UI의 시각 작업과 Wood Reference UI가 보존된다.
- 신규 시스템을 끄더라도 핵심 탐험·전투·정산 흐름이 망가지지 않는다.

## 6. 세부 시스템 계획

### 6.1 전투 리포트·기여도 분석 UI

#### 목표

플레이어가 전투의 승패와 보스 보상의 이유를 이해하게 한다. Maple Auto Battler의 상세 통계 아이디어를 사용하되 현재 HeadlessCombat 결과를 유일한 수치 정본으로 유지한다.

#### 데이터 경계

현재 `HeadlessCombatLogic:AssembleBattleResult`의 결과는 `schemaVersion = 2`, `endTick`, `winner`, `partyStates`, 파티 합계 필드를 제공한다. `RewardSummaryUI`는 확정 보상 요약이며 전투 통계 화면의 대체물이 아니다.

초기 표시용 view model 후보와 변환 규칙:

| 표시 필드 | 원본·변환 규칙 | 권위 |
|---|---|---|
| `combatId` | 전투 결과에 없으면 기존 run/request/session 식별자를 명시적으로 전달하며 새 임의 ID를 만들지 않음 | 기존 탐험·전투 요청 문맥 |
| `resultCode` | `winner`와 기존 종료 사유를 projector가 표시 enum으로 변환 | 서버 전투 결과 |
| `durationTicks` | `endTick`을 사용하고, 시간이 필요하면 전투 설정의 `stepMs`와 함께 projector에서 변환 | 서버 전투 결과·전투 설정 |
| `partyRows` | `partyStates`를 읽기 전용 행으로 복사 | Projector |
| `characterId` | `partyStates.characterId` | HeadlessCombat 결과 |
| `damageDealt` | `partyStates.damageDealt` | HeadlessCombat 결과 |
| `damageTaken` | `partyStates.damageTaken` | HeadlessCombat 결과 |
| `protectionDone` | 해당 대원이 제공한 보호막이 자신·아군에게서 실제 흡수한 피해량 | `partyStates.protectionDone` |
| `healing` | 해당 대원이 자신·아군에게 제공한 유효 회복량. 과잉 회복 제외. 전투 유닛 내부의 `healingDone` 누적값이 공개 결과에서는 이 필드로 변환됨 | `partyStates.healing` |
| `support` | `healing + protectionDone`. 별도 서버 통계가 아니라 Projector가 두 권위 제공량을 합친 표시용 값 | CombatReport Projector |
| `contributionBp` | 개인 전투 행과 합치지 않고 보스 세션의 파티 단위 기여도·category basis를 별도 영역에 표시 | 서버 보스 기여도 정책 |
| `skillHighlights` | 주요 사용 스킬 요약 | bounded combat facts |
| `statusHighlights` | 주요 상태 요약 | bounded combat facts |

추가 통계가 필요하면 먼저 기존 전투 결과가 결정론적으로 보존할 수 있는지 확인한다. UI 요구만으로 전투 시뮬레이션에 무제한 로그를 추가하지 않는다.

#### UI 구조

- 독립 최상위 `CombatReportUI.ui` 모달과 전용 presenter로 구성한다. 기존 대형 결과·탐험 UI 내부 tab으로 합치지 않는다.
- 진입 방식은 전투 직후 `RewardSummaryUI` 하단 버튼이 등록된 `OPEN_COMBAT_REPORT` Navigate 액션을 호출하는 것으로 확정한다. 리포트는 `returnAction=OPEN_REWARD_SUMMARY`와 검증된 결산 payload를 보존해 닫을 때 같은 결산창으로 돌아간다.
- 상단: 결과, 전투 시간, 조우 이름.
- 본문: 대원별 가한 피해·받은 피해·지원량 3개 막대와 각 수치·파티 내 점유율. 지원 막대는 파티 전체 지원량을 공통 분모로 삼아 회복(초록)·보호막(파랑) 구간을 이어 붙이고, 지원 총량·총점유율뿐 아니라 회복과 보호막의 개별 수치·점유율도 함께 적는다.
- 상세: 주요 스킬·상태·종료 원인.
- 하단: 규칙 도움말, 이전 화면 복귀, 가능한 경우 리플레이 진입.
- 긴 목록은 RecycleScrollView를 사용한다.
- 진입점은 전투 리플레이 뒤 열리는 `RewardSummaryUI` 하단 [전투 분석] 버튼 하나로 제한한다. RunHistory에는 진입 버튼이나 report payload를 추가하지 않는다.

#### 공개 범위

- 자기 소대의 전투 완료 수치는 표시할 수 있다.
- 보스 세션 진행 중 다른 소대의 절대 HP·비공개 contribution telemetry는 노출하지 않는다.
- 보스 종료·정산 뒤에도 서버가 공개 DTO에 포함한 범위만 렌더링한다.
- fallback 대체값과 실제 전투 기록을 UI가 구분해야 한다면 서버가 source kind를 명시한다.

#### 검증

- 고정 fixture 결과와 UI 합계가 일치한다.
- `damageDealt`·`damageTaken`·`healing`·`protectionDone`이 전부 0인 행도 NaN이나 0 나눗셈 없이 표시된다.
- 기여도 category 합계가 0일 때 기존 재가중 규칙과 같은 결과를 표시한다.
- 화면 진입은 Navigate 후 `UITransitionLogic.State == "IDLE"`을 기다린 다음 `CurrentLayer`와 `CurrentScreen` 로그로 증명한다.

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

- topic 제목·본문은 관련 locale 파티션(`LocaleAdventureData` 우선 검토), `ContentLocaleKeys`, `PresentationCopyCatalog`를 사용한다. 새 단일 거대 LocaleDataSet을 만들지 않는다.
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

직접 RUID 재생을 의미 cue 호출로 바꾸고 중복, 우선순위, 동시 재생 수, cooldown, 실제 점유 시간을 한곳에서 관리한다. `BGMStateLogic`과 사용자 음량 설정만 공유하고 BGM과 SFX의 재생 책임은 분리한다.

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
- `ClientDisplaySettingsLogic`: 런타임 음량과 `ReducedMotion` 정본. 음량 persist는 `ClientAudioSettingsPersistenceLogic`, 감소 모션 persist는 `ClientDisplaySettingsPersistenceLogic`이 담당하며 저장 객체는 `audioSettings`/`displaySettings`로 분리한다.
- 호출자는 `_AudioCueLogic:Play("UI_CLICK_PRIMARY")` 같은 의미 키를 전달한다. 몬스터처럼 RUID가 콘텐츠 행에 있는 경우 `_AudioCueLogic:PlayDynamic("COMBAT_MONSTER_HIT", ruid)`를 사용한다.
- 반복음은 owner key를 동반한 `StartLoop`/`StopLoop`만 사용해 화면 종료 시 누수를 막는다.

#### 규칙

- duration timer를 재생 종료의 절대 정본으로 사용하지 않는다.
- fade가 필요하면 기존 공용 프레젠테이션 모션의 bounded timer/generation 취소 규칙을 사용한다.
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

### 6.4 route 전환 모드와 문맥형 로딩 팁

#### 목표

현재 Transition의 `LOADING` 상태를 route의 준비 성격과 연결하고, 준비 구간에 현재 콘텐츠와 관련된 짧은 팁을 표시한다. 화면 진입 뒤 서버 RPC·목록 로드는 각 화면의 기존 `LoadingOverlay`와 요청 수명 주기가 소유한다.

#### 전환 모드 계약

`UITransitionRouteData.csv`의 각 route는 다음 `loadingMode` 중 하나를 가진다.

| 값 | 설명 |
|---|---|
| `NONE` | 추가 유지 없이 route를 dispatch하고 fade-in한다. 팁을 표시하지 않는다. 로컬 화면·리플레이·결과·대화 route가 사용한다. |
| `DATA` | 짧은 최소 유지 시간 동안 관련 팁을 표시한다. 서버 데이터 진입 route가 사용한다. |
| `SCENE` | 실제 맵·씬 전환이 생길 때만 쓰는 허용값이다. 기본 유지 시간과 관련 팁을 사용한다. 현재 `UITransitionRouteData.csv`에는 `SCENE` 행이 없다. |

`loadingMode`는 실제 task 완료율을 뜻하지 않는다. 별도 원장과 가중 progress API를 만들지 않으며 기존 `UITransitionLogic.Tick`과 `Generation`만 사용한다. 화면 콘텐츠 로딩을 fade의 필수 task로 묶어 전체 화면을 검게 유지하지 않는다.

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

- 실제 준비율을 모르는 전환은 가짜 퍼센트를 표시하지 않는다.
- 팁 선택은 같은 세션의 최근 항목을 bounded history로 보존한다.
- 팁 변경에 상시 OnUpdate를 사용하지 않고 한 개의 취소 가능한 타이머를 사용한다.
- timeout과 실패 뒤 input blocker를 반드시 해제한다.
- `OpenSquadFormation`처럼 화면을 먼저 열고 최신 snapshot을 기다리는 흐름은 기존 화면 LoadingOverlay를 유지한다. Transition이 해당 RPC 완료를 기다려 route dispatch 자체를 막지 않는다.

#### 롤백

로딩 팁을 비활성화해도 현재 Transition의 fade와 route dispatch는 그대로 유지된다.

### 6.5 프레젠테이션 리소스 메타데이터 캐시

#### 목표

Sprite와 AnimationClip의 크기·피벗 차이 때문에 UI와 월드 표시가 흔들리는 문제를 필요할 때 정규화한다. Asset Variant Resolver가 선택한 최종 RUID를 기준으로 동작하되, 공용 캐시를 먼저 만들지 않는다.

현재 `DamageNumberPresenterLogic`은 실제 RUID를 key로 하는 `DigitMetrics` 로컬 캐시와 ResourceService 기반 width/height 조회를 이미 갖고 있다. 먼저 기존 캐시와 신규 소비자를 조사하고, 같은 메트릭을 필요로 하는 독립 소비자가 둘 이상일 때만 공용 계층으로 추출한다.

#### 메타데이터 후보

| 필드 | 설명 |
|---|---|
| `sourceRuid` | 런타임 계산 캐시의 실제 key |
| `resourceType` | sprite/animationclip |
| `widthPx` | 기준 프레임 너비 |
| `heightPx` | 기준 프레임 높이 |
| `pivotX`, `pivotY` | 기준 pivot |
| `uiOffsetX`, `uiOffsetY` | UI 용도 보정, 선택 |
| `worldOffsetX`, `worldOffsetY` | world unit 보정, 선택 |
| `colliderWidth`, `colliderHeight` | 자동 계산을 허용한 경우만 |
| `cacheVersion` | invalidation 기준 |

#### 계산·캐시 정책

- 모든 자산을 world 시작 시 동기 로드하지 않는다.
- 런타임 계산 메트릭은 최종 RUID를 key로 캐시한다. logical asset key를 계산 캐시 정본으로 사용하지 않는다.
- 사람이 조정하는 scale/offset override가 필요하면 런타임 계산 캐시와 분리된 선택적 데이터셋으로 둔다.
- `preloadGroup` 또는 최초 요청 단위로 계산한다.
- AnimationClip은 용도별 기준 action/frame을 데이터로 명시하고 무조건 첫 프레임을 정답으로 가정하지 않는다.
- UI pixel 값과 world unit 값을 별도 필드와 별도 함수로 유지한다.
- collider 보정은 표현용 sprite 크기를 그대로 전투 판정에 적용하지 않는다. 기존 combat collider 정책이 우선이다.
- 빈 RUID, 지원하지 않는 type, frame 없음은 안전 기본값과 진단 로그를 반환한다.

#### 적용 순서

1. 기존 `DigitMetrics`와 신규 후보 소비자를 목록화하고 공용화 조건을 먼저 판정한다.
2. 기존 수동 offset과 metrics 결과를 나란히 비교한다.
3. 시각 결과와 로딩 비용이 개선된 경우에만 범위를 확장한다.
4. combat collider 자동 적용은 별도 검증과 승인 전까지 비활성화한다.

#### 롤백

logical asset별 `useMetrics=false` 또는 resolver fallback으로 기존 수동 scale/offset을 유지할 수 있게 한다.

### 6.6 상황형 조언

#### 목표

사용자가 막힌 순간에 짧은 조언을 보여 주고 필요하면 정확한 규칙 도감 주제로 연결한다. 독립 TutorialManager를 만들지 않고 현재 `TutorialFlowLogic`과 target binding을 재사용하되, 12단계 `FLOW_MAIN`의 단계·지급·완료 상태와 분리한다.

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
- 전투 패배 → 결과 리포트의 받은 피해와 지원량(회복·보호막 제공분) 항목.
- 보스 기여도 최소치 미달 → 기여도 계산 도움말.
- 감지 실패 또는 상대 정보 부족 → 정찰 규칙 도움말.

정확한 문구, 강제 정도, 보상, 다시 보지 않기 정책은 플레이 흐름의 기획 의도에 영향을 줄 수 있으므로 구현 전에 사용자 승인을 받는다.

#### 규칙

- 조언은 도메인 mutation을 호출하지 않는다.
- 조언이 화면을 이동해야 하면 등록된 Navigate 액션만 사용한다.
- target이 없으면 WAIT_TARGET/timeout 후 메시지만 표시하거나 안전 종료한다.
- 같은 trigger가 반복되어도 cooldown과 maxShowCount를 우회하지 않는다.
- 중요한 오류 메시지를 조언이 덮지 않도록 표시 우선순위를 정의한다.
- 조언 상태는 본편 튜토리얼의 `tutorialState`, `grantGeneration`, 스카우트 1회·수동 탐험 지급 흐름을 변경하지 않는다.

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

#### 이벤트 감사 후보

| Event | 발신자 | 소비자 | 주요 payload |
|---|---|---|---|
| `CombatReportAvailableEvent` | 전투 결과 projector/bridge | 결과 UI | 다중 소비가 실제 필요할 때만 검토했으나, 현재는 RewardSummary의 직접 readiness 조회와 Navigate handoff를 사용하므로 미도입 |
| `TransitionStateChangedEvent` | Transition | 다중 소비가 실제 필요할 때만 검토 | 우선 기존 Navigate·화면 소유권 로그 사용 |
| `PresentationFactEvent` 확장 | 도메인 projector | advice/badge/tutorial | factKey, sourceId, bounded payload |
| `AudioCueRequestedEvent` | 선택적 presenter | AudioCueLogic | 우선 직접 `Play(cueKey)` 호출 사용 |

실제 구현 시 기존 `UIPresentationEvent`로 충분한지 먼저 확인하고, 의미가 겹치는 새 이벤트를 만들지 않는다. 이 감사 결과는 새 이벤트 0개여도 정상 완료다.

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

- fade, scale, position 보간은 기존 `UITransitionLogic`·`UIPresentationMotionLogic`의 중앙 bounded timer와 generation 취소 방식을 재사용한다. 이 계획에서 별도 Tween 전환을 강제하거나 공용 모션 기반을 전면 교체하지 않는다.
- 팁 회전, cooldown 만료처럼 저빈도 일정은 한 개의 취소 가능한 Timer를 사용한다.
- 한 애니메이션을 위해 프레임 수만큼 Timer를 예약하지 않는다.
- UI Entity마다 상시 OnUpdate를 추가하지 않는다.
- generation이 바뀌면 이전 Timer/motion callback이 현재 상태를 변경하지 못하게 한다.

### 7.5 경로·UUID·바인딩 규칙

- UIBuilder가 주입한 binding 또는 의미 target registry를 사용한다.
- 런타임 로직에 새 절대 UI path와 UUID를 직접 추가하지 않는다.
- 불가피한 엔진 식별자는 전용 binding/catalog 한곳에서만 소유한다.
- 병합 후 UI에서 바인딩을 재생성해도 도메인 코드가 바뀌지 않아야 한다.

## 8. 데이터와 검증 구조

### 8.1 신규 데이터셋 후보

| 데이터셋 | Primary key | 소유 시스템 | 현재 기반 연계 |
|---|---|---|---|
| `HelpTopicData` | `topicKey` | Help catalog | Tutorial/advice가 참조 |
| `ContextHelpBindingData` | `contextKey` 또는 복합 안정 key | Help catalog | target registry와 의미 key 공유 |
| `AudioCueData` | `cueKey` | Audio cue catalog | priority/concurrency/cooldown/occupancy/dynamic RUID/loop 정책 |
| `LoadingTipData` | `tipKey` | Transition presenter | TransitionGroup 사용 |
| `ContextAdviceData` | `adviceKey` | Tutorial/advice | TutorialFlow 확장 |
| `PresentationResourceMetricsOverrideData` (조건부) | `resourceKey` | authored override catalog | 공용 소비자 2개 이상이고 수동 보정값이 필요할 때만 추가 |

전투 리포트는 원칙적으로 새 정적 데이터셋보다 기존 전투 결과 DTO와 locale/copy catalog를 사용한다.
런타임에서 계산한 width/height/pivot는 정적 데이터셋에 복제하지 않고 최종 RUID key 캐시에 둔다.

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
| Combat Report | `CombatReportProjectorLogic.mlua`, `CombatReportUI.ui`, 전용 presenter/binding | Headless result adapter, `RewardSummaryUI` entry button | 전투 공식 재구현·RunHistory 진입점 추가·기존 대형 탐험 UI에 본문 합치기 금지 |
| Help/Codex | help catalog/logic, two CSVs, `.ui` | UIScreenCoordinator action | 정적 topic node 대량 생성 금지 |
| Audio Cue | cue catalog/logic, CSV | BGMState, ClientDisplaySettings, 직접 sound 호출부 | BGM 관리자 중복 금지 |
| Loading Mode/Tips | route `loadingMode`, tip catalog | `UITransitionLogic`/`TransitionGroup` | 별도 loading group·가짜 progress·화면 RPC의 fade task 편입 금지 |
| Resource Metrics | 조건 충족 시 metrics cache/override catalog | PresentationAssetCatalog/Variant Resolver, 기존 `DigitMetrics` | 중복 cache·전체 자산 일괄 blocking load 금지 |
| Context Advice | advice catalog/logic, CSV | `TutorialFlowLogic`/target binding | 독립 TutorialManager·본편 튜토리얼 상태 변경 금지 |
| Typed Events | 감사 후 필요한 경우에만 소수 event 파일 | `UIPresentationEventBusLogic`/consumers | 새 event 0개 허용, 범용 30-event base component 금지 |

병합 후 정본인 UI에는 의미 binding만 최소 변경으로 적용한다. Wood Reference UI는 변경·삭제하지 않는다.

## 10. 시스템 의존성

| 선행 요소 | 후행 요소 | 이유 |
|---|---|---|
| Navigate/화면 소유권 | Report, Help, Advice | 최상위 진입 정본 |
| 현재 Transition | Loading Mode, Loading Tips | 별도 loading 계층 방지 |
| 현재 UI Motion | Report, Help, Advice | 공용 취소·복원 모션 |
| BGM State + 사용자 음량 | Audio Cue | Master 정본을 공유하되 BGM/SFX 하위 버스는 분리 |
| Asset Variant Resolver | Resource Metrics | 최종 선택 RUID 기준 계산 |
| HelpTopic Catalog | Context Advice, Combat Report | 자세히 보기 연결 |
| Combat result DTO | Combat Report | 서버 권위 수치 정본 |
| 기존 presentation fact 또는 직접 DTO | Context Advice | 불필요한 event 추가 방지 |
| 구현 시작 시점 HEAD의 병합 후 UI 정본 | 탐험 화면 entry/target 최종 binding | 시각 작업 보존 |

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
| 이벤트 수명 | 새 Typed Event가 있는 경우 | 재진입 후 중복 handler 없음, 종료 시 disconnect |
| 오디오 | Audio Cue/BGM | priority/concurrency/cooldown/occupancy와 Master/BGM/SFX 조합 정상 |
| 로딩 | Transition | `NONE`/`DATA`/`SCENE`, stale generation, timeout, input blocker 해제 정상 처리 |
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
6. `UITransitionLogic.State == "IDLE"` 또는 전환 완료 로그까지 대기
7. `CurrentLayer`, `CurrentScreen` 또는 `DE-UI OWNER` 로그 확인
8. 기능 상태를 로그로 확인
9. normal 로그의 내부 오류 확인
10. Play 중지

`maker_execute_script`를 사용했다면 전달 성공을 기능 성공으로 간주하지 않고 매 호출 뒤 normal 로그를 확인한다. 스크린샷은 화면 대분류 확인에만 사용하며 작은 문구·수치·선택 상태는 로그로 검증한다.

## 12. 위험과 대응

| 위험 | 영향 | 대응 |
|---|---|---|
| 현재 공용 기반과 중복 관리자 생성 | 상태 불일치·회귀 | §3 단일 소유권 표를 구현 전 파일 감사 기준으로 사용 |
| Combat Report가 전투 공식 복제 | 결과 불일치 | 서버 view model만 렌더, fixture 대조 |
| 도움말이 GDD와 다른 규칙 서술 | 플레이어 오안내 | locale/copy 작성 시 기획 승인, 현재 코드·GDD 대조 |
| 실제 준비율 없이 progress 표시 | 로딩 신뢰 저하 | route mode와 tip만 표시하고 퍼센트는 만들지 않음 |
| Audio cue 폭주 | 소음·성능 저하 | concurrencyGroup/maxVoices/cooldown |
| 화면별 Timer·motion 구현 재발 | callback 경쟁·부하 | 현재 중앙 motion + generation 재사용, 정적 Timer 패턴 감사 |
| 화면 RPC를 Transition에 묶음 | 검은 화면 장기 유지·route 교착 | route 전환과 화면 LoadingOverlay의 책임 분리 |
| 기존 대형 탐험 UI에 기능 합침 | 파일 비대화·친구 UI 작업과 충돌 | 독립 UI/presenter와 최소 entry binding |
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
| Loading Tips | tip presenter 비활성 | 로딩 기능 유지 |
| Resource Metrics | asset별 수동 offset fallback | 기존 표시 유지 |
| Context Advice | advice별 enabled=false | Tutorial/본 게임 유지 |
| Typed Events | 소비자 구독 해제·직접 DTO 경로 유지 | 권위 mutation 영향 없음 |

롤백을 위해 구 구현을 무기한 이중 정본으로 유지하지 않는다. 수직 슬라이스 검증 뒤 migration 완료 시 legacy 경로 제거 작업을 체크리스트로 관리한다.

## 14. 구현 전 사용자 결정 게이트

다음 항목은 구현 직전에 사용자의 기획·시각 확인이 필요하다.

1. 전투 리포트 진입 위치 — 결정 완료: 전투 직후 `RewardSummaryUI` 하단만 사용하고 RunHistory에는 노출하지 않음
2. 보스 기여도와 다른 소대 통계의 공개 시점과 공개 범위
3. 규칙 도감의 초기 카테고리와 첫 작성 topic 목록
4. 상황형 조언의 첫 trigger, 강제 정도, 다시 보지 않기 정책
5. Audio cue별 실제 RUID와 의미 그룹·동시 재생 정책
6. 로딩 팁의 문체와 스포일러 허용 범위
7. Resource Metrics를 collider 보조까지 확장할지, 초기에는 UI/world 정렬로 제한할지

기본 권장안:

- 전투 리포트는 독립 모달로 구현하고 전투 직후 `RewardSummaryUI` 하단에만 진입 버튼을 둔다. 현재 RunHistory 진입점과 중요 보스전 전용 강조는 도입하지 않는다.
- 다른 소대의 상세 수치는 보스 종료·정산 후 서버 공개 DTO 범위로 제한.
- 첫 도움말은 전투 결과, 보급, 정찰, 부상, 보스 기여도부터 시작.
- 상황형 조언은 도움말·규칙 도감 이후에 구현하고 첫 조언은 보급 부족과 전투 패배 두 종류로 제한. 현재 12단계 튜토리얼 상태와 지급은 변경하지 않는다.
- Audio Cue는 `MasterVolume × SFXVolume × volumeScale`, BGM은 `MasterVolume × BGMVolume × track.volume`을 사용하며 세 설정을 계정에 저장한다.
- Metrics는 초기에는 UI/world 표시 정렬까지만 적용하고 collider 자동 적용은 보류.
- 타입 이벤트는 0개를 기본값으로 두고 다중 소비 필요가 입증될 때만 추가한다.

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
- `Docs/Maple_Soul_Hero_Adoption_Plan.md` 등 현재 공용 프레젠테이션 기반을 참조하는 계획서의 구현 상태와 충돌하는 부분

기획 의도가 바뀌는 전투 정보 공개 범위, 조언 강제 정책, 도움말 문구는 임의로 확정하지 않고 변경 문구를 먼저 제시해 승인받는다. `Archive/`와 `.ai-bridge/`는 과거 기록이므로 소급 수정하지 않는다.

## 16. 실행 상태 관리 원칙

- 실제 진행 상태와 완료 판정은 §5의 단계별 통합 로드맵만 갱신한다. 이 문서 안에 두 번째 상태 체크리스트를 만들지 않는다.
- 구현 시작 시 HEAD와 전체 릴리즈 감사 baseline을 §5 Phase 0에 기록한다.
- 신규·변경 범위의 전용 validator, fixture, localization/UI 감사는 모두 통과해야 한다.
- 전체 릴리즈 감사는 기록된 baseline 대비 신규 실패 0건이어야 한다. 기존 실패라도 이번 작업에서 건드린 영역의 실패는 예외로 넘기지 않는다.
- 파티 상호작용 설명 UI와 오브젝트 풀은 끝까지 제외한다.
- 중복 Transition/BGM/Asset/Tutorial 관리자, raw `.ui` 편집, 직접 top-level `Open()` 진입을 금지한다.
- 병합 후 UI와 미참조 Wood Reference UI를 보존하고 관련 현재형 문서를 함께 최신화한다.
- 사용자 테스트가 필요한 가독성·모바일 체감 항목은 근거 없이 `✅` 처리하지 않는다.

## 17. 권장 구현 순서 요약

가장 안전한 통합 순서는 다음과 같다.

1. Phase 0에서 구현 시작 HEAD, 감사 baseline, 현재 계약을 고정한다.
2. 현재 공용 기반에는 Audio Cue 최소 수직 슬라이스와 필요한 전환 확장점만 추가한다.
3. 기존 전투 결과를 projector로 변환하는 독립 전투 리포트 수직 슬라이스를 완성한다.
4. HelpTopic 카탈로그와 독립 RuleCodex UI를 만든 뒤 전투 리포트의 문맥 도움말을 연결한다.
5. route별 전환 모드와 화면별 LoadingOverlay의 경계를 지키며 로딩 팁을 도입한다.
6. 실제 공용 소비자가 둘 이상일 때만 Resource Metrics를 공용화한다.
7. 도움말 기반이 안정된 뒤 TutorialFlow 상태와 분리된 상황형 조언 두 종류를 연결한다.
8. 기존 `UIPresentationEvent`·직접 DTO로 부족한 교차 도메인 fact만 typed event로 정리한다.
9. 병합 후 UI 정본에는 최종 entry/target binding만 적용한다.
10. 전체 PC/mobile·비동기·문서 회귀를 검증하고 baseline 대비 신규 실패 0건을 확인한다.

핵심 우선순위는 **공용 기반을 한 벌만 만들고, 전투 리포트와 규칙 설명처럼 현재 데이터로 즉시 가치가 나는 기능부터 수직 슬라이스로 완성하는 것**이다.

## 18. 계획 변경 기록

### 2026-08-25 — 현재 구현 기준 재정렬

- 삭제된 `ChuChu_Burger_Adoption_Plan.md` 선행 의존을 제거하고 현재 코드와 `Architecture_Guide.md`를 공용 기반 정본으로 변경했다.
- 구현 기준선을 `91f3e4ff`로 갱신하고 실제 구현 시작 시 HEAD를 다시 기록하도록 했다.
- 전투 결과 schemaVersion 2의 `endTick`, `winner`, `partyStates.*`를 표시용 projector에서 변환하도록 데이터 계약을 바로잡았다.
- 전투 리포트와 규칙 도감을 기존 대형 탐험 UI에 합치지 않고 독립 UI/presenter로 분리했다.
- route 전환 모드와 화면별 서버 RPC LoadingOverlay의 책임을 분리했다.
- 오디오는 후속 승인으로 Master/BGM/SFX 사용자 볼륨과 설정 UI·계정 저장까지 확장되었다.
- BGM 표현을 crossfade에서 현재 구현과 맞는 순차 페이드 전환으로 고쳤다.
- 기존 중앙 motion/generation 방식을 재사용하고 Tween 강제 전제를 제거했다.
- 기존 `DigitMetrics` 캐시를 고려해 Resource Metrics 공용화를 조건부로 바꿨다.
- 타입 이벤트는 필수 구현이 아니라 새 이벤트 0개도 허용하는 감사 단계로 바꿨다.
- §5를 유일한 진행 상태 정본으로 정하고 중복 체크리스트를 제거했다.
- 전체 감사 완료 조건을 baseline 대비 신규 실패 0건으로 현실화했다.

### 2026-08-25 — 채택 후 계약 정리

- `loadingMode` 레거시 값 `SCREEN`/`REPLAY`/`RESULT`/`DIALOG`를 제거하고 허용값을 `NONE`/`DATA`/`SCENE`로 고정했다.
- 본부 내부 전환과 챔피언십 문구를 support/presenter로 분리하고, 상점 페이지네이션 재생성과 수동 탐험 사건 locale 이관을 반영했다.

## 19. 2026-08-25 구현 완료 기록

- 신규 데이터: `HelpTopicData`, `ContextHelpBindingData`, `AudioCueData`, `LoadingTipData`, `ContextAdviceData`와 manifest·locale·binding을 등록했다.
- 신규 화면: UIBuilder로 `CombatReportUI.ui`(현재 28 entities, GroupOrder 28)와 `RuleCodexUI.ui`(14 entities, GroupOrder 29)를 생성했다. 이전의 독립 진입 루트 2개는 제거하고 `RewardSummaryUI.ui`(15 entities) 하단에 전투 분석 버튼을 배치했다. 전투 리포트 대원 행은 가한 피해·받은 피해·지원량 3개 막대와 수치·점유율을 표시한다. 지원량은 유효 회복과 실제 흡수된 제공 보호막의 합이며, 지원 막대는 회복(초록)·보호막(파랑) 구간으로 분리하고 두 하위 항목의 개별 수치·점유율도 함께 표시한다.
- 신규 로직: 전투 결과 projector/UI, Auto Battler 카탈로그·validator, Audio Cue, 상황 조언, 규칙 도감을 책임별 파일로 분리했다. 전환은 기존 `UITransitionLogic`의 route mode로 확장했다.
- 기존 확장: `UITransitionLogic`, `UIScreenStateLogic`, `UIScreenCoordinatorLogic`, `UIScreenSessionResetLogic`, `BGMStateLogic`, `ExpeditionPresentationUILogic`에 최소 연결만 추가했다.
- Resource Metrics는 공용 소비자가 둘 이상이라는 조건을 충족하지 않아 새 캐시를 만들지 않았다. 기존 `DamageNumberPresenterLogic.DigitMetrics`가 계속 유일한 RUID 메트릭 캐시다.
- 타입 이벤트 감사 결과 새 event는 0개다. 기존 `UIPresentationEvent`와 직접 DTO/메서드 계약으로 충분해 이벤트 버스를 늘리지 않았다.
- 최종 Maker 재검증: `DE-ARCH PROJECT_READY`, `DE-DATA UI_PRESENTATION_RULES_OK`, `DE-PH3 LOAD_OK`, `DE-AUDIO SETTINGS_APPLIED`, `DE-AUTOBATTLER FIXTURE_OK topics=6 cue=UI_CLICK_DYNAMIC`을 확인했다.
- 화면 소유권 재검증: Navigate 완료 뒤 `CHK layer=MODAL screen=RULE_CODEX transition=IDLE`을 확인했다.
- 순수 계약: 0 피해 점유율 0, 비공개 보스 기여도 숨김, route별 loading mode, 조언 threshold·cooldown 억제를 fixture 대상으로 둔다.
- timeout 회귀: 전환 timeout 뒤 `IDLE`, `BlocksRaycasts=false` 복구를 검증 대상으로 둔다.
- 정적 검증: `git diff --check`, `audit_phase10_data.cjs`, `audit_priority1_adoption.cjs`, `audit_priority2_adoption.cjs`, `audit_localization.cjs`가 통과한다. 상점 페이지는 `Pagination`/`UICenteredPagination`을 유지하고, 출정 명단은 `RecycleScrollView`이며, 수동 탐험 사건 문구는 `LocaleAdventureData`의 `ui.manual.*` 키와 영문 번역으로 카탈로그화했다.
- `UITransitionRouteData.loadingMode`는 코드·CSV·카탈로그가 `NONE`/`DATA`/`SCENE`만 허용한다. 현재 route 행은 `NONE` 또는 `DATA`이고 `SCENE` 행은 없다. `AutoBattlerPresentationFixtureLogic` 역할은 `FIXTURE`다.
- 본부 `.ui` UUID와 공개 콜백은 `HeadquartersUILogic` facade가 유지한다. 내부 화면 전환·상태·히스토리는 `HeadquartersNavigationSupportLogic`, 챔피언십 상태 문구는 `HeadquartersChampionsPresenterLogic`이 소유한다.
- 전체 릴리스 감사는 기존 저장소 부채를 계속 보고한다. 이번 채택 파일의 추가 실패는 0건이다. 맞닿은 잔여는 `ShopUILogic` UI 행 예산, `HeadquartersUI.ui` 엔티티 상한, 콘텐츠 생성기의 `monster.mon_root_mite` locale 누락이다.
- 리뷰 보강: 오디오 bootstrap·저장 request 상관관계, 일회음/loop 통합 선점 정책, BGM 연속 fade, 카탈로그별 독립 로드, 결정적 조언 임계값, stale 전투 리포트 차단, 본부 설정·내비게이션 지원 로직 분리를 반영했다.
- 제외 범위인 파티 상호작용 설명 UI, 오브젝트 풀, 미참조 Wood Reference UI는 추가·삭제·변경하지 않았다.
