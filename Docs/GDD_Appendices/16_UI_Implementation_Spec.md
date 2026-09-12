# 부록 16. 제품 UI 흐름과 구현 계약

> 기술 구현 최우선 계약: [부록 18](18_Technical_Design_Document.md)
> 이 문서는 현재 사용자 흐름과 UI 표현 기준을 정의한다. 시각 품질 완료 여부는 실제 스크린샷과 입력 테스트로 판정한다.

## 1. UI 기술 경계

- `.ui`는 UIBuilder로만 생성·수정한다.
- UI를 만지는 method는 ClientOnly다.
- UI는 DataStorage를 직접 읽지 않고 Local Player의 Bridge를 호출한다.
- 서버는 UI Entity를 참조하지 않는다.
- `UIPresentationEventBusLogic`은 마지막 `REQUEST_RESULT`의 action·JSON 문자열이 같은 동안 바깥 봉투를 한 번 해석해 재사용한다. 구독자는 중첩 필드까지 분리된 복사본을 받고 `clientActionId`·`requestContext` 검증을 계속 수행한다. 통합 스냅샷의 내부 `payloadJson`도 Bridge가 해석·병합한 결과 한 건을 문자열과 함께 보관한다. 같은 문자열을 읽는 구독자에게는 독립된 깊은 복사본을 제공해 반복 JSON 해석을 피한다. 새로운 스냅샷이 오면 교체하며 기존 요청 소유권·캐시 유효기간은 유지한다. 두 캐시는 클라이언트 `OnEndPlay`에서 해제한다.
- 기준 해상도는 1920×1080 중앙 원점이며 모바일 터치 대상은 최소 88×88 px이다.
- handler와 timer는 저장하고 **`OnEndPlay`에서만** 해제한다. 화면 라우팅마다 호출되는 세션 리셋
  (`ResetSession`)은 일시 상태(선택·필터·스크롤·타이머)만 초기화하고 `ButtonClickEvent` 구독은
  건드리지 않는다 — 섞으면 라우팅 1회로 버튼이 조용히 무반응이 된다
  ([아키텍처 가이드](../Architecture_Guide.md) §9.3).
- 팝업 닫기 버튼은 창 크기에 맞추고 제목·본문보다 위에 렌더링한다.
- 배경과 같은 색의 글자, 잘린 문장, 겹치는 닫기 버튼을 허용하지 않는다.

## 2. 최초 화면: 원정대 운영실

게임 진입 후 별도 타이틀 메뉴 대신 원정대 운영실을 연다. 메인 버튼은 한 기능을 한 이름으로 표시한다.

| 버튼 | 이동 |
|---|---|
| 정비하기 | 원정대 관리 |
| 탐험하기 | 정규 소대 1개 현황 |
| 이적시장 | 캐릭터 매물과 입찰 |
| 우편함 | 받은 알림 |
| 상점 | 차원 결정 충전·차원 결정 상점·원정 보급 상품과 보유 편의 아이템 |
| 연맹 | 연맹 화면 |
| 시즌 | 시즌 화면 |
| 시설 관리 | 스카우트·치료·승급·은퇴·방출 |
| 원정 기록 | 최근 정산 기록 |

`대원 / 성장·장비`처럼 기능 설명을 여러 줄로 나열하지 않는다. 개발용 저장 상태, 수동 snapshot 게시, 글로벌 시즌 초기화 같은 제어는 일반 사용자 메뉴에 노출하지 않는다.

운영실 `.ui` UUID와 공개 버튼 콜백은 `HeadquartersUILogic` facade가 유지한다. 내부 화면 전환·상태·히스토리는 `HeadquartersNavigationSupportLogic`, 언어·오디오·감소 모션 설정은 `HeadquartersSettingsSupportLogic`, 버튼 수명은 `HeadquartersLifecycleSupportLogic`, 챔피언십 상태 문구는 `HeadquartersChampionsPresenterLogic`, HOME 리그 순위표는 `HeadquartersLeaguePresenterLogic`이 소유한다. 감소 모션은 `Resources.displaySettings`에 저장하고 `audioSettings`에 섞지 않는다.

2026-09-06 HOME 배치는 `Docs/plan/UIUX_Layout_Draft_v2_example.html`의 07 본부를 기준으로 기존 남색 패널·시설 버튼 디자인을 유지한다. 1920×1080 기준 리그 패널(264,176 / 1000×664)과 시설 패널(1288,176 / 392×768)을 상단으로 올린다. HOME에는 뒤로가기·닫기 버튼을 표시하지 않고 우측 상단에 이벤트·우편·설정 아이콘(각 88×88)을 왼쪽부터 순서대로 둔다. 오른쪽 시설 버튼은 176×88의 2열이며, 시설 버튼 아래에는 안내·운영을 유지하고, 이벤트는 헤더로, 목표(임무/업적)는 하단으로 옮긴다. 현재 하단은 정비하기·탐험하기·이적시장·상점·스카우트·임무 버튼 6개다. 임무는 이전 우편함의 234×120 타일 모양을 유지하며 기존 임무/업적 화면을 연다. 상단 헤더에는 메소·에너지·차원결정의 아이콘과 독립된 수량 텍스트(`ResourceHudText`/`EnergyHudText`/`DimensionCrystalHudText`)를 둔다. 기존 엔티티 UUID와 콜백은 유지하며 차원결정 아이콘과 독립 수량 텍스트를 추가한다. 레거시 본부 빌더를 다시 실행한 경우 `node tools/msw/builders/patch_headquarters_layout_v2.cjs`로 이 배치를 재적용한다.

2026-09-07 L등급 화면 크기 적용: `Docs/plan/UIUX_Layout_Draft_v2_example.html`의 L 행 중 우편함을 M등급으로 조정한 13개 UI(HeadquartersUI, ExpeditionMaintenanceUI, ExpeditionDispatchUI, ManualExplorationUI, ShopUI, TransferMarketUI, LeagueEntryUI, LeagueMatchSettlementUI, LeagueStandingsTransitionUI, FacilityManagementUI, QuestAchievementUI, LiveOpsEventBoardUI, ExpeditionPresentationUI)에 배경 표시 크기 2048×1152를 적용한다. 기존 Window 로컬 RectSize·자식 좌표·버튼·텍스트·UUID·계층은 보존하고, Window를 중앙으로 정렬한 뒤 UIScale과 직렬화 Scale을 동일하게 (1920/기존 폭, 1080/기존 높이, 1)로 내부 표시 영역을 1920×1080에 맞춘다. 배경 SpriteGUIRendererComponent.LocalScale은 양축 16/15로 설정한다. 가로·세로 확대율은 각각 계산하므로 기존 창 종횡비가 16:9가 아니면 내부 요소도 축별로 확대된다. HeadquartersUI는 기존 1920×1080 배치를 그대로 유지한다. MailboxUI·QuestAchievementUI·LiveOpsEventBoardUI의 ScreenRoot/Dim/SafeArea는 여백 0의 전체 Stretch로 교정했다. ExpeditionPresentationUI는 MainWindow와 SquadScreen/Window에 같은 규칙을 적용하며 Backdrop/Forest/SceneBackdrop 배경도 확장한다. 계획서의 버튼 재편·탭 이동·색상 변경은 적용하지 않았다. 위 HOME 배치 및 다른 화면의 수치는 로컬 디자인 좌표이며, 기존 빌더로 UI를 재생성할 경우 이 확대 배율과 중앙 정렬도 보존·재적용해야 한다.

M등급 예외: 이벤트(`LiveOpsEventBoardUI`)·설정(`HeadquartersUI/SettingsRoot`)·임무(`QuestAchievementUI`)·우편함(`MailboxUI`)과 스카우트(`FacilityManagementUI`의 `SCOUT` 모드)는 중앙 1720×900으로 표시하며 배경 LocalScale은 1이다. 기존 내부 계층·좌표를 보존하고 창 UIScale로 비례 조정한다. 우편함 ScreenRoot/Dim/SafeArea의 전체 Stretch는 유지한다. 시설 UI의 `SetOpenMode`는 SCOUT 진입 시 M 크기를 적용하고 ALL 전환 시 L 내부 1920×1080·배경 2048×1152로 복원하므로 전체 시설 관리는 L을 유지한다.

화면 전환 효과: L·M·S 크기와 무관하게 일반 화면 교체는 `UITransitionLogic`의 `PREPARING → CROSS_FADING`으로 처리한다. 기존 화면을 유지한 채 새 화면을 준비하고, `FADE_IN` 프리셋의 시간 동안 같은 진행률로 이전 알파 1→0·새 알파 0→1을 동시에 적용한다. 전환 중 두 루트의 입력을 잠그며, 완료·취소 시 현재 화면과 유지할 본부 배경은 원래 알파·입력 상태로 복원하고, 퇴장한 루트는 알파 0을 유지한 채 끈다. 퇴장 루트의 원래 알파는 보관하여 다음 동시 페이드 진입의 목표값으로 사용한다. 전환 도중 다른 요청이 들어오면 현재 화면의 실제 알파를 이어받아 퇴장시키며 1로 되돌리지 않는다. 진행 중인 동일 action·payload 요청은 무시한다. 전환 시작 로그에 세대·시작 알파를 남기고, 퇴장 중 외부 알파 증가를 감지하면 FADE_ALPHA_REBOUND 경고를 남긴다. 등록된 화면의 ScreenRoot에는 CanvasGroup이 있어야 한다. 유지되는 본부 underlay와 동일 루트 재진입은 중복 페이드하지 않는다. 본부가 이미 뒤에 보이는 M 창의 `OPEN_PRODUCT_HOME` 닫기는 예외적으로 퇴장 페이드를 먼저 실행한다. 페이드 동안 기존 창을 활성 상태로 유지하고 입력을 잠그며, 알파 0에 도달한 뒤에만 `RouteImmediate`의 세션 정리·본부 요청 세션 재생성·소유권 복귀를 실행한다. `ResetSession`이 루트를 직접 꺼도 닫는 도중 다시 켜지지 않으며, 빠른 닫기·중복 닫기와 감소 모션에도 같은 순서를 적용한다. 전체 일러스트 로딩은 최초 실행과 선택을 모두 마친 탐험 출발에서만 표시한다. `UITransitionRouteData`의 기존 preset/loadingMode 값은 일반 화면에 준비 화면을 다시 켜는 설정이 아니다. 공용 소형 알림은 기존 큐 간격 동안 페이드아웃하고 다음 알림을 페이드인한다.

현재 HOME 상단은 `숫자 레벨과 경험치 링 → 탐험대 마크 → 탐험대 이름 → 대각선 세 줄 설정 버튼` 순서다. `원정대 운영실` 제목을 이 위치에 표시하지 않는다. 링은 현재 레벨 XP 비율을 표시하고, 설정 버튼은 기존 이름·마크 편집으로 연결한다. 아래 2026-09-06 배치 수치와 2026-09-07 확대 기록은 기반 배치의 이력이며, 상단 헤더와 `QuestAchievementUI`의 현재 예외를 재생성 시 함께 적용해야 한다.

M 창 중첩: 임무(QuestAchievementUI)는 중앙 1720×900, 배경 LocalScale 1이다. 본부에서 OPEN_SCOUT·OPEN_MAILBOX·OPEN_OBJECTIVES·OPEN_LIVEOPS·OPEN_SETTINGS 진입 시 본부를 배경으로 유지하고 CanvasGroup.Interactable만 잠근다. 활성 루트는 2개이고 입력 소유자는 M 창 하나다. 닫기·다른 L 화면 전환 시 보존 상태와 입력 잠금을 해제한다. GroupOrder는 Maker에서 정규화될 수 있으므로 진입 시 _UILogic의 실제 sibling 순서를 확인해 M 창 그룹을 본부 바로 앞으로 올린다. 임무·스카우트·우편함·이벤트·설정 모두 동일하게 적용하며, 닫으면 본부 입력을 복구한다. 설정은 HeadquartersUI/SettingsRoot를 ScreenRoot의 형제 루트로 분리하여 본부 입력 잠금의 영향을 받지 않는다. SETTINGS와 LIVEOPS 창도 M(1720×900, 배경 LocalScale 1) 규격이다. OPEN_SETTINGS는 기존 언어·오디오·감소 모션 설정 소유자를 재사용하며, 언어 변경 후에도 팝업을 유지한다. 설정 아이콘은 테두리 없는 생성 톱니바퀴로 교체했다. 헤더 아이콘의 SpriteGUIRenderer.LocalScale은 설정 0.8×0.8(20% 축소), 이벤트 느낌표 깃발 1개·오른쪽 위 큰 반짝임 별 아이콘 0.95×0.95(5% 축소)이며 위치와 88×88 UITransform은 유지한다. 이벤트 아이콘 RUID는 `a60138c66b5542d2a39025077a3df340`, 원본은 `SourceAssets/Home_Navigation_20260912/event_single_flag_gap.png`다. 작은 화면 가독성을 위해 느낌표 막대와 점을 넓히고 밝은 단색으로 단순화했다. 막대 아래쪽을 줄여 점과의 간격을 넓혔으며 점의 크기와 위치는 유지한다. 내비게이션 아이콘 빌더 재실행 후에도 이 RUID와 표시 배율을 재적용한다. 재생성 후 patch_home_popups.cjs를 적용한다.


### 2.1 HOME 리그 순위표 패널

HOME 메인 패널에는 장식용 대원 휴게 광장을 두지 않는다. 그 자리는 탐험대 리그 순위표가 차지한다.

- 구성: `LeaguePanel`(등급·라운드·내 순위 요약) + `HeaderText`(열 제목, `ui.league.060`) + `Row1`~`Row12` + `Row1Emblem`~`Row12Emblem` + `LeagueStartButton`(`리그 진행하기`) + `LeagueRechargeButton`(진행권 충전); 프로필 편집은 상단 이름 오른쪽 편집 버튼으로만 진입한다.
- 컬럼 순서는 **순위 · 마크 · 탐험대 · 경기 · 승점 · 탐험 성과**다. 탐험 성과를 맨 뒤에 남기는 이유는 동점 tiebreaker 근거를 순위표에서 바로 읽히게 하려는 것이다.
- **12행은 행당 엠블럼 스프라이트 1개 + 텍스트 엔티티 1개**로 렌더하고, 텍스트 안에서 순위·팀명·경기·승점·누적 성과를 공백 패딩으로 열 정렬한다(`MeasureWidth`/`PadRight`, 전각 글리프는 2열로 계산). 행별로 컬럼마다 엔티티를 쪼개면 `budgets.uiEntityMax`를 넘긴다.
- 마크 컬럼은 글리프가 아니라 실제 스프라이트다. 그래서 행 텍스트는 그 자리에 공백 구간만 남기고(`HeadquartersLeaguePresenterLogic.MarkPadWidth`) 스프라이트가 그 위에 앉는다(`patch_headquarters_layout_v2.cjs`의 x=84, 32×32 배치). **두 값은 한 간격의 양쪽 절반이므로 같이 움직여야 하며, 한쪽만 바꾸면 컬럼이 어긋난다.**
- 행은 46px 간격·26pt 글자로 배치하고, 마크 공백은 `MarkPadWidth=8`로 확보한다. 내 탐험대 행은 기존 강조 버튼 스프라이트와 어두운 글자로 구분한다.
- 행이 비면 텍스트를 비우는 것으로 끝내지 않고 그 행의 엠블럼 엔티티도 `Enable=false`로 끈다. 그러지 않으면 지난 시즌 문장이 빈 줄 옆에 남는다.
- 플레이어 행의 이름·마크는 시즌 데이터에 복사하지 않고 계정 프로필에서 live로 읽는다. 그래서 개명하면 과거 라운드 행까지 즉시 새 이름으로 보인다.
- `R.paper`(Base_Info_01)는 어두운 남색 플레이트다. 본문은 `C.cream`(#FFF7E8), 컬럼 라벨은 `C.gold`(#F7C94B)를 쓴다. 이 플레이트에 `C.ink`를 얹으면 읽을 수 없다.
- 이 엠블럼 12개를 넣기 위해 `uiEntityMax`를 173 → 190으로 올렸다(측정 185 + 여유 5, 소유자 결정). **다음에 이 화면에 엔티티가 더 필요하면 재상향이 아니라 12행을 프리팹 템플릿 1개 + 런타임 `Clone`으로 전환한다.** 근거와 참조 구현은 `Docs/Architecture_Audit_Report.md`의 2026-08-31 항목에 있다.
- `리그 진행하기`는 `_UIScreenStateLogic:Navigate("OPEN_LEAGUE_ENTRY", "")`만 요청한다. 뷰의 `Open()`을 직접 부르지 않는다.
- 새 경기를 열 진행권이 없고, 이어할 pending match도 없고, 미확인 경기 정산도 없으면 `리그 진행하기`를 비활성화하고 충전 버튼을 안내한다. 미확인 정산(`settlement.available`)이나 이미 열린 경기(`pendingMatchOpen`)가 있으면 진행권이 0이어도 버튼을 켜 둔다. HOME은 정산을 자동으로 띄우지 않으므로, 그 버튼이 리그 화면으로 들어가는 유일한 명시 진입점이다. 충전 실패 코드(보유 상한·일일 한도·잔액 부족)는 그대로 문구로 바꿔 표시하고 낙관적 갱신하지 않는다.

### 2.2 리그 출전 편성 화면 (`LeagueEntryUI`)

- 왼쪽: 일반 탐험 대원 선택과 같은 **4열 갈색 초상화 카드**를 `MemberScroll`의 `RecycleScrollView`로 재사용한다. 각 셀은 탐험 공용 `UI.SELECTION.ACTIVE/INACTIVE` RUID를 사용해 선택 시 노란 테두리를 표시하며, 기존 `Cand1` 페이지와 `Slot1`~`Slot3` 선택 슬롯은 사용하지 않는다. 정확히 3명을 고를 때까지 시작 버튼은 비활성이며, 출전 불가 대원도 클릭하면 상세는 열리되 선택은 차단한다.
- 가운데: 마지막으로 누른 대원의 아바타·이름/레벨·출전 상태·부상·승급·잠재력·어빌·스탯·장비를 탐험 편성과 같은 `SelectedDetailPanel`에 표시한다. `EquipmentChangeButton`은 기존 `OPEN_MANAGEMENT_FOR_DISPATCH` 액션에 `returnRoute=LEAGUE`를 실어 장비 화면을 열고, `RETURN_DUNGEON_EXPEDITION`의 리그 분기에서 기존 3인 선택을 보존한 채 서버 상세를 다시 받는다.
- 오른쪽: 상대 팀 로스터 열람(팀 이동). 시즌 생성 시 고정된 팀명·순위·승점·전투력과 대원 3명의 이름·역할·사거리·레벨·전투력을 보여 준다.
- 하단: 배정 예정 던전 등급과 테마 후보를 안내한다. 실제 테마는 서버가 확정하므로 클라이언트가 미리 고르지 않는다.
- 하단 버튼 줄은 `StartButton`(`이 편성으로 출전`) + `AutoProgressButton`(자동진행 체크박스) + `ClearButton`(선택 초기화)이다. 체크박스는 별도 팝업이 아니라 출전 버튼 바로 옆의 인라인 토글이며, 표식은 `LeagueEntryUILogic:RenderAutoProgress`가 `[V] `/`[  ] ` 접두와 `ui.league.036`을 합쳐 그린다. **화면을 열 때마다 미체크(수동)로 초기화한다** — 토글을 무시한 플레이어가 직접 조작하는 쪽으로 떨어지게 하는 기본값이다.
- **자동진행 여부는 진행 스택을 고른다.** 미체크는 수동 노드 탐험(`OPEN_MANUAL`), 체크는 일반 탐험과 같은 자동 파견 화면(`OPEN_AUTO`)으로 보낸다. 선택은 `RequestStartLeagueMatch(rosterJson, autoProgress, clientActionId)`로 넘어가 pending match의 `progressMode`(`MANUAL`/`AUTO`)로 저장되며, 정산도 그 모드에서만 일어난다(수동은 `ClaimResult`, 자동은 `ClaimAutoExploration`). 이미 열린 매치를 재진입할 때는 저장된 모드를 그대로 따른다 — 진행권을 이미 쓴 뒤에 모드를 갈아타지 못한다.
- 새 매치 시작 시 진행권 1장이 소모된다. `MANUAL`은 다른 ActiveRun이 있으면 진행권 소모 전에 `LEAGUE_RUN_IN_PROGRESS`로 차단하고, 통과하면 같은 `RequestStartLeagueMatch`의 **후속 2단계**에서 run을 시작한다. 같은 pending match와 일치하는 `ACTIVE`·`ACTIVE_WAITING_INPUT`·`FINISHED_UNCLAIMED` run이 남아 있으면 진행권이나 run을 다시 만들지 않고 기존 수동 탐험 또는 정산 화면으로 이어간다. pending의 소대·던전·대원·시작 action이 현재 run과 다르면 자동 복구하거나 취소하지 않고 `LEAGUE_MATCH_ALREADY_OPEN`으로 차단한다. 새 run 응답은 `StartRun` 결과의 `payloadJson.run`을 디코드해 전달하며, run payload가 없으면 `AbortMatch`로 진행권을 환불하고 `LEAGUE_RUN_PAYLOAD_MISSING`을 표시한다. `AUTO`는 자동 파견 화면이 에너지와 잡을 직접 소유하므로 리그가 run을 미리 만들지 않고, 재진입 시 같은 던전을 다시 건네 파견을 다시 시도하게 한다. 그 밖의 서버 실패도 화면을 닫지 않고 실패 코드를 표시한다.

### 2.2.1 메인 메뉴 계정 헤더

`ExpeditionHeader`는 HOME에서만 표시한다. 왼쪽부터 78px 레벨 링(62px 안쪽 원과 숫자), 52px 마크, 탐험대 이름, 42px 정사각형 대각선 세 줄 설정 아이콘을 배치한다. 설정의 현재 입력 영역은 56×80px이다(UIBuilder로 저장된 UI 확인). 시각 아이콘 크기와 입력 영역은 별개이며, 이 수치가 모바일 최소 터치 영역 기준을 충족한다는 뜻은 아니다. 링은 `SpriteGUIRendererComponent`의 Filled / Radial360 / FillOrigin=2 / FillClockWise=true이며 `FillAmount = xp / requiredXp`로 표시한다. HOME의 기존 `HeaderText` 제목은 숨긴다. 다른 본부 섹션은 기존 제목을 사용한다.

`patch_expedition_header.cjs`가 UIBuilder로 배치와 런타임 UUID 바인딩을 생성한다. 본부 생성기와 v2 배치 패치의 마지막 단계에서도 실행해 재생성 시 헤더를 유지한다. 캐릭터 성장 큐 종료 후 `SHOW_EXPEDITION_LEVEL_UP` 액션이 공용 NoticePopup에 `원정대 레벨이 올랐습니다!`와 도달 레벨을 표시한다. 확인한 뒤 원래 복귀 액션을 실행하고, 확인 레벨은 서버에 저장한다.

### 2.3 탐험대 이름·마크 화면 (`ExpeditionProfileUI`)

계정의 탐험대 이름과 마크를 정하는 화면이다. 첫 플레이 지정과 이후 변경이 **같은 화면·같은 서버 경로**를 쓴다.

- 구성: `Window/Title` + `Notice`(최초 미설정 프로필에서만 표시) + `NameLabel`·`NameInput`·`NameHint`(2~12자) + `EmblemLabel` + `EmblemGrid/Slot1`~`Slot22` + `StatusText` + `ConfirmButton` + `CloseButton` + `RenameCost`(아이콘·아이템명·보유/필요 수량·소모 설명) = 40엔티티. 창은 1000×880이며 밝은 본문 배경에는 짙은 글자, 남색 제목·버튼에는 밝은 글자를 쓴다.
- 마크 슬롯은 카탈로그의 **활성** 문장 전체를 보여 준다(현재 13종). 미보유(이벤트 지급 전용) 문장도 흐리게 노출해 목표로 보이게 하고, 누르면 무반응이 아니라 미보유 문구를 띄운다. 선택 강조는 알파 3단(선택 1.0 / 보유 0.45 / 미보유 0.2)이다.
- 슬롯 엔티티는 **22개를 저작**하고 남는 슬롯은 런타임에 `Enable=false`가 된다. 활성 문장 수가 아니라 CSV 행 수에 맞춘 것이며(`build_expedition_profile_ui.cjs`의 `SLOT_COUNT`), 현재 비활성 9종은 저장 FK와 검토 기록을 보존하고 이후 새 활성 마크를 추가할 때 화면을 다시 빌드하지 않아도 되게 남겨 둔 여유다. `EMB_JUSTICEEVENT`는 6개 프레임 모두 파란 공지 막대가 포함되어 프레임 교체로 복구할 수 없다. 행이 22개를 넘어가면 `SLOT_COUNT`를 함께 올린다.
- 저장된 `emblemId`가 비활성 행을 가리키게 되면 화면과 순위표는 폴백 문장으로 그린다(`IsKnownEmblemId`가 false → `ResolveDisplay`/`GetEmblemRuid` 폴백). 빈 칸이나 오류로 남지 않는다.
- 최초 설정은 무료이며 이후 트림한 이름이 기존 이름과 달라질 때 `Resources.wallet.expedition_rename_ticket` 1개를 소비한다. 마크만 변경하거나 같은 이름을 확정하면 무료다. 프로필 응답 전에는 두 안내를 모두 숨기고 확정을 막는다. 설정된 계정에는 최초 안내 대신 `RenameCost`를 표시한다. 변경권 부족은 `RESOURCE_LOW_expedition_rename_ticket`을 현지화해 안내한다.
- 이름은 서버가 트림·길이(2~12자)·문자·금칙어를 재검증하고, 마크는 보유 여부를 재검증한다. 실패 코드는 `EXPEDITION_NAME_LENGTH_INVALID` / `EXPEDITION_NAME_CHARACTER_INVALID` / `EXPEDITION_NAME_RESERVED` / `EXPEDITION_EMBLEM_LOCKED` / `EXPEDITION_EMBLEM_UNKNOWN`이며, UI는 내부 enum을 그대로 노출하지 않고 대응 로케일 문구를 표시한다.
- `Confirm`은 `Submitting` 논리 가드와 `ConfirmButton.Enable=false`를 함께 써 중복 요청을 막는다. Get/Set 응답은 Bridge가 원 `clientActionId`를 되돌려 주며, 화면은 현재 `PendingRequestId`와 정확히 일치하는 응답만 적용하고 늦게 도착한 응답은 `DE-PROFILE RESPONSE_IGNORED`로 버린다.
- 진입은 `_UIScreenStateLogic:Navigate("OPEN_EXPEDITION_PROFILE", "")`만 쓴다. 두 진입점이 이 한 경로로 모인다.
  - **첫 플레이 게이트**: HOME 리그 스냅샷의 `profile.configured`가 `false`면 `HeadquartersLeaguePresenterLogic:PromptProfileIfUnset`이 이 화면으로 보낸다. **클라이언트 세션당 1회만 발동한다** — 닫기가 `OPEN_PRODUCT_HOME`으로 돌아가고 HOME 진입이 리그를 다시 조회하므로, 래치(`ProfilePrompted`)가 없으면 미설정 계정이 이 화면을 영구히 반복하고 플레이어가 거절할 수 없다.
  - **상시 진입점**: 상단 이름 오른쪽 `ExpeditionHeader/ProfileButton`에서 `OPEN_EXPEDITION_PROFILE` Navigate로 진입한다. HOME 시설 영역의 중복 버튼과 바인딩은 제거했다.
- 미설정 상태로 닫는 것을 허용한다. 이름이 비면 순위표는 로컬라이즈된 생성 팀명으로 폴백하므로 빈 이름이 화면에 노출되지 않는다.

### 2.4 리그 매치 결산 화면 (`LeagueMatchSettlementUI`)

탐험대 리그 경기(수동 또는 자동)가 종료되고 정산이 완료되었을 때 실행되는 **1단계 결산 모달**이다.

- 진입: `LeagueSettlementFlowLogic`이 `settlement` DTO를 `{ settlement = ... }` JSON으로 감싸 `_UIScreenStateLogic:Navigate("OPEN_LEAGUE_MATCH_SETTLEMENT", payloadJson)` 호출.
- 바인딩 구조: `ScreenRoot/Window/TierRoundText`, `Window/MatchPanel/Row01`~`Row06`(조우 6팀 순위·마크·팀명·성과 점수), `Window/PlayerSummary/PlacementCard`(순위·승점), `PlayerSummary/BreakdownPanel`(탈출·자원·토큰·상대 처치·보스·합계), `Window/NextButton`([다음]).
- 데이터 바인딩: 라우터가 `LeagueMatchSettlementUILogic:Open(string payloadJson)`을 호출하고, 뷰가 JSON의 `settlement`를 디코드하여 렌더링합니다.
- 조작 및 화면 전이: [다음] 버튼 클릭 시 `LeagueSettlementFlowLogic:OnStage1NextClicked()`를 호출하여 2단계 순위 변동 화면(`LeagueStandingsTransitionUI`)으로 전이합니다.
- 정규 리그가 아닌 플레이오프 또는 단일 경기 모드일 경우 순위 변동 화면을 건너뛰고 즉시 ACK 및 복귀를 수행할 수 있습니다.

### 2.5 리그 12팀 순위 변동 연출 화면 (`LeagueStandingsTransitionUI`)

매치 결산 후 현재 라운드의 결과가 12팀 전체 리그 순위표에 반영되는 과정을 시각화하는 **2단계 애니메이션 연출 모달**이다.

- 진입: `_UIScreenStateLogic:Navigate("OPEN_LEAGUE_STANDINGS_TRANSITION", payloadJson)` (`payloadJson`은 `{ settlement = ... }` JSON; 뷰 진입 시그니처는 `LeagueStandingsTransitionUILogic:Open(string payloadJson)`).
- 바인딩 구조: `ScreenRoot/Window/TierSeasonText`, `Window/StandingsPanel`(12팀 순위 행), `Window/StatusText`, `Window/ActionButton`([확인]/[건너뛰기]).
- 연출 및 애니메이션 (`LeagueStandingsTransitionAnimatorLogic`):
  - 이전 라운드 순위표 상태에서 시작하여, 각 팀의 순위 변동 롤/슬라이드 모션을 단계적으로 재생합니다.
  - 연출 도중 `ActionButton`([건너뛰기])을 누르면 애니메이션을 즉시 완료 상태(최종 순위표)로 건너뜁니다.
  - 연출이 완료되면 버튼이 [확인]으로 전환됩니다.
- ACK 대기·복구: 5초 타임아웃이면 확인 버튼을 다시 활성화하고 요청 ID를 유지해 늦은 성공 응답을 받습니다. 재시도는 새 요청 ID를 사용하며 이전 시도의 응답은 무시합니다. 실패 응답은 재진입 연출 없이 확인 버튼을 복구하고, 완료·새 flow·세션 종료 시 타이머와 추적 상태를 정리합니다.
- 서버 ACK 및 화면 복귀:
  - [확인] 클릭 시 즉시 버튼을 비활성화하여 중복 클릭을 방지하고, `LeagueSettlementFlowLogic:OnStage2ConfirmClicked()` → `RequestSettlementAck()` → `GameRequestBridgeLeagueLogic:RequestAcknowledgeLeagueSettlement` 순서로 서버에 전송합니다.
  - 서버 ACK 성공 시 두 결산 모달(`LeagueStandingsTransitionUI`, `LeagueMatchSettlementUI`)을 닫고, `LeagueSettlementFlowLogic`에 지정된 `returnAction`으로 화면 소유권을 복구합니다 (리그 명시 진입 시 `OPEN_LEAGUE_ENTRY`, 자동탐험 완료 시 `OPEN_PRODUCT_HOME`, 후속 레벨업 성장 큐 대기 시 성장 큐 진행 후 복귀).

## 3. 공통 화면 상태

```text
CLOSED → LOADING → CONTENT
                 ├→ EMPTY
                 └→ ERROR

CONTENT → SUBMITTING → CONTENT 또는 ERROR
```

- LOADING과 SUBMITTING 중 같은 mutation 버튼을 비활성화한다.
- 재화, 소유권, 탐험 진행과 보상을 optimistic update하지 않는다.
- stale version은 최신 snapshot과 가능한 행동을 다시 받아 렌더링한다.
- timeout 뒤 새 action ID로 mutation을 자동 반복하지 않는다.
- 내부 용어인 CAS, payload, 서버 권위, 저장 key는 사용자 문구에 노출하지 않는다.

## 4. 탐험 진입 흐름

```text
탐험하기
→ 진행 중인 탐험 없음: 던전 선택 + 자동탐험 체크 → 출전 대원 선택
  → 체크 해제: 수동 출전 / 체크: 자동 AI 설정 후 출전
→ 진행 중인 탐험 있음: 소대 현황 → 이어하기 또는 원정 종료
```

### 4.1 소대 현황

- 현재 정규 소대 1개의 진행 중 탐험을 표시한다.
- 각 소대 행의 좌측에는 실제 대원 avatar 3명과 이름, 중앙에는 상태·편성 인원·합산 CP, 우측에는 고정 위치의 `관리` 버튼을 배치한다.
- 소대 행 전체를 누르면 선택·이어하기·결과 확인 중 현재 상태에 맞는 주 행동을 수행하고, `관리`는 대원 편성만 연다.
- 대기, 수동 진행, 자동 진행, 완료·수령 가능 상태와 남은 시간을 표시한다.
- 진행 중인 소대를 누르면 해당 탐험을 이어간다.
- 정규 소대는 1개만 표시한다. 수동 탐험 중인 소대 행은 기존 [캐릭터 편성] 위치에 [원정 종료]를 표시한다. 탐험 화면의 원정 포기와 동일한 확인 안내 및 서버 `ABANDON_RUN`을 사용하며, 보상 0%·소모 에너지 미반환 정책을 따른다. 종료 후 `ClaimResult`와 출정 snapshot 재조회로 슬롯을 해제한다. 이미 `FINISHED_UNCLAIMED`인 판은 포기 명령 없이 기존 정산 결과를 수령한다. 던전 내 비상 탈출(`EMERGENCY_ESCAPE`)과는 별도 기능이다.
- 각 소대의 `관리`에서 전신 대원 편성 화면을 연다. 변경 불가 상태에서는 버튼 위치를 유지하고 입력만 비활성화한다.
- 다른 소대 탐험에 참가 중인 대원은 `탐험 중`으로 표시한다.
- 자동 탐험 결과 수령과 취소도 이 흐름에서 접근한다.
- 별도 `자동 탐험 현황` 메인 메뉴는 두지 않는다.
- 소대 현황 화면은 배경 스크린샷이나 합성 UI 이미지를 사용하지 않고 `.ui`의 panel, text, button, avatar 엔티티로 구성한다.

새 탐험은 던전 선택 → 대원 선택의 두 단계다. 던전 선택 하단 선택완료 왼쪽의 자동탐험 체크박스는 기본 해제(수동)이며, 체크하면 대원 저장 후 자동탐험 AI 설정을 거친다. 기존 MODE 화면은 제거한다. 서버에 진행 중이거나 미정산인 수동 탐험·자동 작업이 있으면 기존 SQUADS 화면을 복귀 화면으로 사용한다. 수동 탐험은 이어하기 또는 기존 원정 종료 확인 경로를 사용하고 자동 작업은 진행·결과 화면으로 복귀한다.

### 4.2 던전 선택

- 상단 단계 번호 표시(`ProgressRail`)와 연결선은 표시하지 않는다.
- 하급·중급·상급·최상급 등급과 테마 던전을 선택한다.
- 각 등급의 테마 던전 5개를 세로 5줄로 한 페이지에 모두 표시한다. 페이지가 하나일 때는 등급 버튼에 페이지 번호를 표시하지 않는다.
- 추천 전투력, 규모, 예상 시간과 환경 설명을 함께 보여 준다.
- 선택된 등급·던전은 색과 marker로 명확히 구분한다.
- 등급과 던전은 각각 단일 선택 그룹이다. 실제 `SelectedGrade` 및 `SelectedDungeon.dungeonId`와 일치하는 버튼만 선택 강조색을 사용하고, 나머지 버튼은 모두 같은 중립 배경 RUID·배경색·글자색을 사용한다.
- hover·pressed·포커스 표현은 일시적인 입력 피드백이며 저장된 선택 강조를 대신하지 않는다. 목록의 첫 항목에 별도 배경 리소스나 정적 색상을 적용하지 않는다.
- 등급을 변경하면 기존 던전 선택과 던전 강조를 함께 해제한다.
- 하급 던전 배경은 `DUN_LOW_FOREST → d025b2a8ae064e9a83f73164028782fa`, `DUN_LOW_LAVA → cb353b44520f4d10ad45062c3e7adfe5`, `DUN_LOW_RUINS → e0420936cb154b19a683c6092b063e93`, `DUN_LOW_SNOW → d56b34dafcd94816a6ac3c81744f482a`, `DUN_LOW_UNDERWATER → 87276a2477df470f89fd0488d9ce27c0`로 매핑한다.
- `DUN_LOW_UNDERWATER`는 저장·FK 호환 ID이며 현재 표시는 `바람의 협곡`, 테마는 `CANYON`이다. 위 배경은 던전 선택 패널용이며 최초 실행·탐험 진입 일러스트(`LoadingScreenData`)와 별도다. 실제 조회는 `PresentationAssetData`의 `SELECT_BACKGROUND` 행을 따른다.
- 이 자산은 `sprite` 타입이며 `ExpeditionDispatchUI/ScreenRoot/Window/Content` 엔티티의 `SpriteGUIRendererComponent.ImageRUID`로 적용한다.
- 다른 등급 선택, 취소로 1번 소대 화면 복귀, 또는 탐험 선택 화면 종료 시 `Content.ImageRUID`는 항상 `c26a3cc43a2347979a54ad4d35292271`로 복원한다. 런타임 `DataRef` 문자열을 다시 읽어 복원값으로 쓰지 않는다.
- 던전 카드를 누르면 상세와 현재 소대 전투력을 먼저 갱신하며, 하단 `선택완료`를 눌러야 출전 대원 선택으로 이동한다.

### 4.3 출전 대원 선택

- 보유 대원 후보는 정적 슬롯을 늘리지 않고 `RecycleScrollView`로 재사용한다. 상세 패널과 상단 1·2·3번 선택 슬롯은 유지한다.
- 대원 선택·해제 시 기존 셀과 아바타를 유지하고 선택 표시·상세·출전 슬롯만 갱신한다. 목록 진입과 서버 대원 데이터 갱신 때만 셀 목록을 재구성한다.
- 대원 목록 화면이 켜질 때마다 `CASCADE_ITEM` 순차 등장 효과를 재생한다. 뒤로 이동 후 재진입도 포함하며 선택·해제와 화면 내 데이터 갱신에서는 재생하지 않는다. 카드 크기는 유지하고 각 카드 높이의 1/4 아래에서 제자리로 떠오르며 OUT_QUAD 페이드인한다. 카드별 이동 시간은 0.32초, 페이드인은 0.2초, 등장 간격은 0.035초이며 마지막 카드의 시작 지연은 최대 0.25초다. 공용 `Cascade`의 `riseHeightRatio` 옵션을 사용한다. 다른 단계로 나갈 때는 페이드아웃 없이 즉시 숨기고 진행 중 모션을 취소한다.
- 선택 슬롯은 대원 이름과 활성 marker를 즉시 갱신하고, 정확히 3명을 골랐을 때만 `선택완료`를 활성화한다.
- 서버 저장이 성공하면 자동탐험 체크 해제 상태는 수동 탐험으로 바로 출전하고, 체크 상태는 기존 자동탐험 AI 설정 화면으로 이동한다.

### 4.4 자동 탐험 설정

- `AutoExplorationUILogic.Open`은 이전 작업 표시를 초기화하고 서버 `GetAuto` 조회가 완료될 때까지 파견 버튼을 비활성화한다. 현재 소대의 `NONE` 응답에서만 새 파견을 허용하며, `CLAIMABLE`은 기존 탐험의 결과 받기를 표시한다. 첫 파견의 즉시 시뮬레이션 실패나 `AUTO_JOB_ACTIVE` 응답 뒤에도 상태를 다시 조회해 남은 작업으로 복구한다.
- 밝은 패널의 설명·전략 요약·결과 본문은 짙은 남색으로 표시하고, 어두운 버튼과 제목은 흰색 글자에 어두운 외곽선을 적용한다.
- `수동 탐험`: 행동 정지점마다 직접 선택한다.
- `자동 탐험`: 지침과 예상 진행 정보를 확인하고 파견한다. 현실 시간의 완료 대기를 하지 않으며, 출발 요청 흐름에서 서버 계산·정산 후 리플레이로 이동한다.
- 자동 탐험 설정은 `주 목표`, `행동 성향`, `토큰 사용`을 서로 다른 카드 영역으로 묶고, 선택한 소대·던전·전략 요약을 파견 버튼 위에서 즉시 갱신한다.
- 미수령 `CLAIMABLE` 작업 복구 화면에서는 새로고침보다 `결과 확인`을 강조하며, 취소 행동은 별도 위험 색으로 분리한다. `CLAIMABLE`은 미정산 작업 상태이며 모든 계산·보상 지급이 이미 끝났다는 뜻은 아니다.
- 리플레이의 속도 제어와 `다음 행동`·`재생 완료`는 서로 다른 행에 배치한다.
- 전략 버튼은 현재 선택한 전략 하나만 짙은 선택 이미지로 강조한다. 보물 탐색·보물 사냥꾼은 같은 보물 버튼에서 전환하며 어느 쪽이든 그 버튼을 강조한다. 사냥·회피·협력 버튼은 공개 라이벌 소대를 대상으로 하는 설정이며, 선택 가능한 라이벌이 없으면 `대상 없음`을 표시하고 비활성화한다.
- 자동 탐험 노드맵 재생 중에는 상단 초상화 오른쪽에 주황색 `AUTO`와 그 위의 순환 화살표 아이콘을 표시한다. `ScreenRoot/Window/AutoProgress`를 상단 중앙 기준 (-335, -24)에 배치한다. 글자는 고정하고 아이콘만 시계 방향으로 3초에 한 바퀴 회전한다. 수동 탐험·전투 화면·탐험 종료·화면 이탈 시 숨기고 회전각을 초기화한다. `ManualExplorationUILogic.OnUpdate`가 현재 `AUTO_REPLAY` 화면 소유권과 탐험 세션·별도로 바인딩한 지도 가시성으로 표시 여부를 결정한다.

## 5. 편성 UI

### 5.1 진입과 화면 구조

- `탐험하기 → 1/4 소대 현황 → 관리`에서 대상 소대 ID를 전달해 편성 화면을 연다.
- `관리`는 `_UIScreenStateLogic:Navigate("OPEN_SQUAD_FORMATION", payload)`만 요청한다. `UIScreenCoordinatorLogic`이 탐험 모달을 정리하고 `SQUAD` 기본 화면을 먼저 활성화한 뒤 `ExpeditionPresentationUILogic:OpenSquadFormation(payload)`을 한 번만 호출한다.
- `OpenSquadFormation`은 `LOADING`을 먼저 표시하고 이전 `SnapshotJson`으로 편성을 초기화하지 않는다. 최신 roster snapshot을 받은 성공 처리에서 후보·선택 슬롯·avatar를 한 번만 초기화하고 렌더링한다.
- 편성 presenter는 navigation event를 별도로 중복 처리하지 않는다. 따라서 event subscriber 순서와 관계없이 항상 `/ui/ExpeditionPresentationUI/SafeArea/SquadScreen`의 5열×2행 편성 UI가 열린다.
- 제목과 선택 요약에는 대상 소대와 `선택 n/3`을 표시한다.
- 중앙에는 전신 avatar가 이름판 무대 위에 서는 5열×2행, 10명 단위 보유 대원 페이지를 배치하고, 하단에는 항상 보이는 1·2·3번 선택 소대 슬롯, 우측에는 마지막으로 누른 대원의 상세를 배치한다. 현재 PC/가로 화면 구현을 기준으로 하며 모바일 전용 접이식 상세는 후속 범위다.
- 화면 세로 구조는 `보유 대원·상세 → 선택 소대 → 상태 문구 → 고정 액션 바` 순서를 유지한다. 후보와 상세 영역의 높이를 줄여 선택 소대 아래에 최소 88px 높이의 버튼 영역을 확보한다.
- `Window/ActionBar`에는 좌측 `뒤로`, 우측 `편성 완료`를 표시한다. 두 버튼은 액션 바의 실제 자식 엔티티여야 하며 로딩·빈 상태·3명 선택 상태에서도 화면 안에 계속 보여야 한다.
- `SquadScreen` 루트 형제 버튼에 표시 순서만 높이는 구조는 사용하지 않는다. 액션 영역과 버튼을 같은 `Window` 계층에 두어 배경 renderer에 가려질 가능성을 구조적으로 제거한다.
- `편성 완료`는 정확히 3명을 선택하고 편성 변경이 가능한 경우에만 활성화하며, `뒤로`는 제출 중이 아닐 때 소대 현황으로 돌아간다.
- 우측 상세 패널은 전신 avatar 아래에 이름, CP, 상태, 능력치를 순서대로 배치하고 각 텍스트 영역이 avatar와 겹치지 않게 한다.
- 대원 전신 avatar, 이름, 역할, 핵심 능력치와 현재 상태를 서로 다른 UI 엔티티로 표시한다.
- 하단 세 슬롯은 1·2·3 번호와 점유 문구, 후보 이름판은 `선택됨` 상태 문구와 강조 표면으로 선택 관계를 구분한다.
- 기존 편성이 있으면 화면을 열 때 해당 대원을 선택 슬롯과 목록에 사전 선택한다.
- 완성된 배경 스크린샷이나 합성 UI 이미지를 사용하지 않고 `.ui`의 panel, text, button, avatar 엔티티로 배치한다.

### 5.2 보유 대원 수별 상태

| 보유 대원 | 화면 상태 | 행동 계약 |
|---|---|---|
| 0명 | 세 빈 슬롯과 보유 대원 영역에 실루엣, `보유 대원이 없습니다` 표시 | `스카우트로 이동` 활성, 저장 비활성 |
| 1~2명 | 실제 대원 카드와 남은 빈 슬롯, `소대 편성에는 3명이 필요합니다` 표시 | 선택·해제 가능, 스카우트 경로 제공, 저장 비활성 |
| 3명 이상 | 이름순 실제 대원 무대, 상세, 선택 상태 문구, 10명 단위 페이지 | 정확히 3명일 때 저장 활성 |

정상 신규 계정은 시작 대원 3명을 자동 지급하지만, 0명 상태도 이전 데이터·방출·복구 상황에서 안전하게 표시한다. 빈 상태의 획득 CTA는 캐릭터 생성이 아니라 `시설 관리 → 스카우트`로 이동한다.

### 5.3 선택·잠금·저장 계약

- 후보를 누르면 첫 번째 빈 슬롯에 배치하고, 선택된 후보나 하단 선택 소대 슬롯을 다시 누르면 해제한다.
- 이미 3명을 선택한 뒤 네 번째 후보를 누르면 자동 교체하지 않고 먼저 한 명을 해제하라는 안내를 표시한다.
- 같은 대원을 한 소대에 중복 배치하지 않는다.
- 다른 소대 탐험, 시설 작업, 중상 등 편성 불가 대원은 상태 badge와 이유를 함께 표시하고 선택을 막는다.
- 선택·잠금·빈 상태는 색만으로 표현하지 않고 번호, 아이콘, 문구를 함께 사용한다.
- `SUBMITTING` 동안 선택과 저장 입력을 잠가 중복 요청을 막는다.
- 클라이언트에서 편성을 optimistic update하지 않는다. 서버 저장 성공 뒤 소대 현황으로 돌아가 최신 avatar·이름·CP를 다시 렌더링한다.
- stale version 또는 잠금 충돌은 최신 후보 상태와 가능한 행동을 다시 받아 표시한다.
- 카드·슬롯·버튼의 터치 영역은 최소 88×88 px이며 이름과 상태 문구는 배경 대비를 확보한다.

## 6. 수동 노드맵

- 지도는 화면의 중심과 대부분의 면적을 사용해 크게 표시한다.
- 보급품·기동력·폐쇄·탈출 포트 상태는 화면 상단의 한 줄 chip 체계로 표시한다.
- 간선은 노드보다 뒤에 렌더링한다.
- 노드 글자는 충분한 대비와 외곽선으로 선명하게 표시한다.
- 현재 위치는 전용 색과 축소 대원 marker로 표시한다.
- 확인한 노드는 몬스터·자원·휴식·사건 아이콘을 유지한다.
- 이동 가능한 간선의 초록 표시만으로 연결 관계를 대신하지 않는다.
- 대원 marker가 간선을 따라 이동한 뒤 도착 연출을 시작한다.
- 다른 사용자 snapshot 소대와 생성 소대를 서로 다른 색으로 표시한다.

노드 도착 뒤 처리:

| 노드 | UI 흐름 |
|---|---|
| 몬스터·엘리트 | 전투 장면 → 확정 replay → 지도 |
| 자원 | 자원 맵 → 대원 이동·채집 모션 → 미니게임 → 지도 |
| 사건 | 사건 팝업·연출·로그·선택 → 지도 |
| 항구 | 회복·보급 선택 → 지도 |
| 다른 소대 조우 | 양측 일자 걸어오기 연출 → 정지 후 조우 팝업(전투개시·협력·후퇴) 노출 |

- **커맨드 패널(우측 액션 패널) 구조**:
  - 최상단: 탐험 상태(`StatusText`) 및 경쟁 소대 요약(`RivalSummaryText`).
  - 상단 액션: `[탈출 포트 사용]` (파란색, 포트 개방 시) / `[비상 탈출]` (빨간색, 포트 소진 시 전환) — 휴식/포트 노드가 아닐 때는 숨김.
  - 중간 액션: 좌측 Action 1 `[정비하기]`/`[사냥하기]`/`[채광하기]`/`[조사하기]` 등 노드 1차 행동 버튼 (기능 없는 시작/출발 노드 등에서는 숨김) / 우측 Action 2 `[야영하기]` (모든 노드 공통 대기).
  - 쿨타임 표시: Action 1/2 버튼 하단에 독립된 검은색 텍스트(`color: "#111111"`, 19pt bold)로 `"남은 시간 50"` 형식 카운트다운 표시 ('틱' 단어 미사용, 버튼 라벨 줄바꿈 간섭 방지).
  - 최하단: `[가방]` 버튼 (`InventoryButton`).
  - 상태·긴급 탈출·노드 행동 영역은 배경 그룹과 간격으로 구분하고 주요 터치 버튼은 최소 높이 88px를 사용한다.
- **원정 포기 버튼 및 확인 팝업**:
  - 맵 패널 좌측 하단(`ScreenRoot/Window/MapPanel/AbandonButton`, `anchor: "bottom-left"`)에 상시 노출.
  - 클릭 시 3줄 확인 팝업(`AbandonConfirmRoot`) 노출: "원정을 포기하시겠습니까? / 원정에서 얻은 자원과 경험치를 모두 잃고, / 원정에 소모된 에너지는 돌려받을 수 없습니다." (예/아니오).
  - 포기 확정 시 획득 자원·경험치 0% 처리 및 에너지 미반환.
- **사건 프롬프트 2지선다 동적 레이아웃**: 테마 채집 등 `isBinaryPrompt` 이벤트 진입 시 `ActionBtn`([예/채집])과 `PassButton`([아니오/지나친다]) 2지선다 버튼 레이아웃으로 동적 전환되며, 단일 확인 이벤트에서는 `PassButton`이 숨겨지고 `ActionBtn`이 중앙에 배치된다.
- **조우 연출 및 안내**: 다른 탐험대 조우 시 내 소대는 좌측에서, 상대 소대는 우측에서 일자로 걸어와 마주보고 정지한 뒤 선택지 팝업을 표시한다. 조우 팝업 노출 시 라이벌 소대원의 외형 RUID(`memberAppearances`)를 백그라운드 1차 프리워밍한다.
- **던전 폐쇄 및 탈출 포트 시계**: 폐쇄 및 포트 개방은 턴이 아닌 던전 틱(`남은 틱`)으로 표시한다. 폐쇄 160틱 전에 1회 탈출 권장 경고 팝업을 출력하고, 80틱 전 불안정화 상태를 HUD에 표시한다.

- **전투 피해·회복 표시**: 현재 보드는 `PlacementCombatPresenterLogic.ApplyCue`가 `DAMAGE`·`STATUS_TICK`·`HEAL`의 확정 HP를 반영하고 피해는 빨간 `-수치`, 회복은 초록 `+수치`를 유닛별 전투 문구에 표시한다. 과거 Soul Hero 숫자 스프라이트를 자릿수별로 조립하는 연출은 이전 횡스크롤 presenter에 보존되어 있지만 현재 보드 경로는 호출하지 않는다. 이를 현재 보드의 숫자 스킨·동시 다중 숫자 구현으로 설명하지 않는다.
- **몬스터 드롭 아이콘**: 보드 전투의 사망 위치에서 실제 드롭 판정에 대응하는 기존 아이콘을 띄운다. 공통 `UIFloatingIconFxLogic.PlayDrop`으로 0.85초·최대 105 UI px 포물선과 3~4회 회전을 적용하고 착지 시 회전 0도로 멈춘다. 이동 루트는 회전하지 않고 중앙·오프셋 0인 Visual 자식만 자체 회전한다. 그림은 PreserveSprite=None으로 원본 스프라이트 피벗 보존을 끄고, 원본 종횡비를 유지한 최대 32 UI px 사각형 중앙에 출력한다. 여러 종류는 동일한 사망 위치에서 부채꼴로 출발하며, 바깥쪽 궤적은 낮추고 착지 간격은 32 UI px 아이콘 기준 중심 간 34 UI px(빈 간격 2 UI px)로 좌우 분산하며 전투 화면 종료 시 함께 제거한다. 사망 전에 해당 리플레이에 필요한 아이콘만 비동기 preload하고, 건너뛰기에서는 연출을 생략한다.

## 7. 미니게임

| 상황 | 미니게임 |
|---|---|
| 광맥 채굴 | 게이지를 목표 최대 구간에 맞춰 입력 |
| 유적·상자 | 자물쇠 열기 |
| 감각 판정에 실패한 함정 | 쇠창살 피하기 또는 화살 피하기 |

- 쇠창살 피하기와 화살 피하기는 마우스·터치 drag를 모두 지원한다.
- 함정은 별도 지도 노드가 아니라 자원 채집 이동 중 발생한다.
- 입력 중 팝업이 touch를 가로채거나 drag 시작 좌표를 잃지 않게 한다.

## 8. 전투 화면

- 현재 전장은 7행 × 8열의 56칸 보드다. 원본 육각·배경 스프라이트, 아군 아바타와 몬스터, HP 바·수치, 아군 MP 바, 전투 문구·드롭을 표시한다.
- 수동 몬스터·보스 조우(`REPLAY`)는 `START_MANUAL_REPLAY`의 준비 미리보기에서 대원 3명을 왼쪽 28칸에 배치하고 `전투 시작`을 누른다. 요청 중·전투 중 사용자 재배치는 잠그며 서버의 양 팀 이동은 계속 재생한다.
- 이미 계산된 자동 탐험·기록 리플레이는 배치 입력을 다시 요구하지 않는다. 이전 버전 기록은 기존 결과만 표시한다.
- 현행 시작 경로는 `BeginWithCompletion → ContinueStartupAfterReady`다. 과거의 전체 아바타 2차 프리로드·1.8초 타임아웃·인트로 워크인 게이트는 비활성 횡스크롤 초기화 블록이며 현재 시작 조건이 아니다. 개별 아바타의 비동기 표시·세대 검사는 유지한다.
- 이전 횡스크롤의 속도·리플레이 종료 조작은 보드에서 숨긴다. END 완료 콜백이 기존 결과·지도 복귀 흐름을 이어가며 로컬 화면 종료가 서버 결과·정산을 되돌리지는 않는다.
- MP 최대치 발동은 현재 파워스트라이크 연출 시험이다. 추가 피해 효과·전용 사거리·침묵 조건·실패 환급·배치 제한 시간은 미구현이다. 세부 계약은 [부록 17의 MP 시험 발동](17_Runtime_Implementation_Contract.md#mp-시험-발동-계약)과 [부록 10 §6.9](10_Dungeon_Exploration_Details.md#69-현재-2d-표시와-후속-플랫폼-확장)를 따른다. 라이벌 전투(`RIVAL_REPLAY`)는 몬스터 배치 준비 없이 계산·재생한다.

## 9. 정비·시장·우편·상점

- 대원 기록(`CharacterDetailUI`)은 `현역 / 은퇴` 목록을 사용한다. 현역은 **활동 기록**, 은퇴 대원·교관은 **공적 기록**이며 탐험·승리·보스 승리·몬스터 처치·자원 채취 횟수와 최고 레벨·승급을 같은 형식으로 표시한다. 은퇴 목록은 읽기 전용이고 이름 변경·외형 변경은 현역에만 제공한다. 현역 활동 기록에는 `충성도 N / 100점`을 표시한다. 교관에게는 충성도가 존재하지 않으며 은퇴기록에도 충성도를 저장·표시하지 않는다. 대화 버튼·대사·쿨다운·충성도 레벨·효과는 없으며, 원정 완료 정산마다 +1점만 지급한다.
- 정비 화면(`ExpeditionMaintenanceUI`)은 캐릭터, 교관, 장비, 창고(세부: 소모품·재료·스킬석 3종), 성장방침, 편성을 탭으로 나눈다.
  - **교관 탭**: 캐릭터 탭 바로 오른쪽에 배치한다. 기존 왼쪽 `RecycleScrollView`를 교관 목록으로 재사용하고, 오른쪽 상세 영역에는 등급·성향·원본 대원·전승 스킬/레벨·현재 배정 대원을 표시한다. 선택한 교관은 현재 선택 대원에게 배정하거나 기존 배정을 해제할 수 있다.
  - **창고 탭**: 소모품(각성석/각인서/치료제 등), 재료(던전 승급 재료 등), 스킬석을 세부 카테고리 버튼으로 전환하여 인벤토리 아이템을 직관적으로 관리한다.
    창고 진입·분류 변경 시 보이는 아이템을 인덱스 순서로 Cascade 재생한다(0.32초 이동, 0.2초 페이드인, 0.035초 간격, 시작 지연 최대 0.25초, 카드 높이 1/4 아래에서 상승). 분류·탭 이동과 닫기는 페이드아웃 없이 즉시 기존 카드를 숨기고 모션을 취소한다. GridView가 배치하는 셀 루트 아래 MotionContent에 프레임·수량·아이콘을 묶어 상승 좌표가 그리드 배치에 덮이지 않도록 한다. 아이템 선택·수량 갱신·스크롤은 등장 효과를 반복하지 않으며, 동일 인덱스 셀의 레이아웃 갱신은 진행 중 효과를 취소하지 않는다. 실제 재활용 셀과 세션 종료에서는 모션을 취소·복원하고, 이전 분류의 지연 콜백은 세대 번호로 무효화한다.
  - **장비 목록 배치**: 600px 폭의 목록 안에 136×136px 카드 4열을 배치한다. 가로 간격은 6px, 좌우 내부 여백은 각각 12px이며 12px 스크롤바 폭까지 포함해 패널 안에 들어간다. 카드 안 장비 아이콘은 96×96px이다.
  - **장비 카드 등장**: 장비 탭 진입·정비 재진입·무기/방어구/장신구 분류 변경 시 보이는 카드를 인덱스 순서로 상승·페이드인한다(이동 0.32초, 페이드인 0.2초, 카드 간격 0.035초, 시작 지연 최대 0.25초, 높이 1/4 아래에서 시작). `EquipmentGridSlot1/MotionContent`에 프레임·아이콘·소유자·장착 표시를 묶고 셀 루트는 클릭과 그리드 배치를 담당한다. 분류 전환은 기존 카드를 즉시 숨기고 새 셀 갱신 및 시작 자세 설정 후 표시한다. 장비 선택·스크롤은 등장 효과를 반복하지 않으며, 탭 이탈·재활용·세션 종료 시 이전 모션과 지연 콜백을 취소한다.
  - **장비 탭 마법각인 진입 및 3소켓 정보 표시**: 장비 상세 영역(`EquipmentDetailPanel`)에 3개 각인 소켓(`EngravingSocket1~3`) 행을 배치하여 소켓 번호, 부여 옵션명, 9분위 티어 배지(T1~T9), 최종 수치, 매칭 PowerScore를 명확하게 노출한다. 장비를 선택하면 하단 `마법각인` 바로가기 버튼이 활성화되며, 누르면 전용 `MagicEngravingUI` 화면으로 즉시 전환된다. 또한 창고 탭에서 주문서/정제석 `사용하기`를 누를 경우에도 마법각인 화면이 열리며 해당 주문서/정제석이 대기 선택된다.
  - **마법각인 전용 화면 (`MagicEngravingUI`)**:
    - **좌측 장비 선택 패널 (648px)**: 4열 가로 배치 + 세로 스크롤 `GridViewComponent` (120x120px 타일)로 보유 장비 전수를 탐색할 수 있으며, 선택 전환 시 전체 그리드 재로딩 없는 부드러운 인플레이스 하이라이트를 지원한다.
    - **우측 상세 및 소켓 영역 (704px)**: 선택된 장비의 아이콘, 부위, 레벨, 전투력, 주 전투 스탯(물리/마법 공격력, 피해감소, 치명타율 등) 및 세부 속성 스탯을 표시하며, 하단에 3개의 세로 소켓 행을 제공한다.
    - **소켓 인터랙션 & 모드 진입**:
      - 1회 클릭: 해당 소켓 선택 및 하이라이트 전환
      - 더블 클릭 (0.35초 이내) 또는 `옵션 변경` 버튼: 해당 소켓 대상 효과변경 모드 진입
      - `수치 재설정` 버튼: 점유된 소켓에 한해 정제석 수치 재설정 모드 진입
    - **혼돈 주문서 선택 팝업**: 이전 옵션 카드와 신규 옵션 카드를 나란히 노출하여 [기존 옵션 유지(`KEEP_PREVIOUS`)]와 [새 옵션 적용(`APPLY_CANDIDATE`)] 중 유저가 직접 선택할 수 있다.
    - **정제석 수치 하락 방지 체크박스**: 수치 재설정 패널에서 체크박스 선택 시 10,000 메소를 소비하여 이전 수치보다 낮은 수치가 나오지 않도록 보호한다.
  - **승급 팝업**: 레벨 10 미달 상태에서도 승급 팝업을 열어 필요 레벨(Lv 10) 및 던전 승급 재료/메소 요구량과 보유량을 확인할 수 있으며, 조건 미달 시 확정 버튼이 비활성화된다.
  - **숙련도 팝업 진입 버튼**: 스킬 박스 블록 안에 `+` 버튼(`SkillBoxContainer/MasteryOpenButton`)을 두고, 누르면 별도 루트 UI `SkillMasteryUI`가 열린다. 정비 탭이 이미 들고 있는 클라이언트 스냅샷과 스킬 항목을 그대로 넘기므로 진입 시 서버 조회가 없다.
- 숙련도 팝업(`SkillMasteryUI`)은 보유 스킬의 슬롯 숙련도를 올리는 화면이다. 숙련도 팝업의 시작·세션 초기화·부모 화면 이탈은 애니메이션을 취소하고 루트를 즉시 숨겨 초기화 순서에 의존하지 않는다. 정비 화면에서 열린 팝업을 닫을 때만 페이드아웃한다. 상단에 안내 문구와 보유 숙련의 돌 수, 하단에 교체 시 숙련도가 사라지고 투입 경험치의 절반이 돌로 환급된다는 고지를 둔다.
  - 슬롯 1~5를 행으로 나열한다. 각 행은 스킬명 · 현재 레벨 · 가로 경험치 바 · `현재/필요` 수치 · `-` / 사용 개수 / `+` 로 구성한다. 고유 스킬과 잠긴 슬롯 행은 숨긴다. 올릴 수 있는 스킬이 없으면 빈 상태 문구를 띄운다.
  - `+`/`-`는 **미리보기 전용**이다. 누른 만큼의 돌을 서버 규칙과 같은 계산으로 반영해 바를 채우고, 레벨업 분량을 넘기면 레벨 숫자가 바뀌고 바가 초기화된 뒤 남은 경험치만큼 다시 찬다. 최대 레벨에 닿으면 레벨 칸이 `최대`로 바뀌고 경험치 칸은 비며 그 행의 `+`가 더 이상 늘지 않는다. 배분 합계가 보유량을 넘지 못한다.
  - `확인`은 돌을 쓴 행만 모아 **한 요청**으로 보낸다(행별 개별 요청은 서로의 `dataVersion` 증가와 경쟁한다). 서버가 잔량과 진행을 다시 계산하므로 조작된 미리보기로 레벨을 벌 수 없다. 닫기·확인 후에는 미리보기를 폐기한다.
  - 이 팝업은 정비 탭의 하위 팝업이라 `UIScreenStateLogic`의 배타적 modal 루트 맵에 없다. 따라서 `UIPresentationEvent`의 `SCREEN_STATE`/`CHANGED`를 구독해 현재 화면이 `MANAGEMENT`가 아니게 되면 스스로 닫는다.
- 스킬 습득 창(`SkillChoiceUI`)은 가이드 문구, 후보 버튼, 5개 슬롯 카드, 파편화 버튼, 상태 텍스트 간의 겹침이 없는 정돈된 레이아웃을 제공한다.
  - 액티브 겸용 슬롯(1, 3번), 패시브 전용 슬롯(2, 4번), 궁극 슬롯(5번)의 버튼 색상 및 라벨을 분리한다.
  - 슬롯 선택 단계 가이드 문구에는 선택한 스킬을 넣을 수 있는 슬롯 번호(`장착 가능 슬롯: 1, 3`)를 표시한다. 이 목록은 `snapshot.skillRules.slotUnlocks`의 `activeAllowed` · `topAllowed`에서 계산하며 슬롯 번호를 코드에 상수로 두지 않는다.
  - 이미 스킬이 장착된 슬롯 클릭 시 교체 확인 모달(`"[기존 스킬명]스킬을 [새 스킬명](으)로 교체하시겠습니까?"`)을 띄워 오조작을 방지한다.
  - 패시브 전용 슬롯에 액티브 스킬 장착 시도 시 모달 알림(`"이 슬롯에는 패시브 스킬만 장착할 수 있습니다."`)으로 안내한다(서버 코드 `ACTIVE_SLOT_RESTRICTED`).
  - 5번 이외 슬롯에 궁극 스킬 장착 시도 시 모달 알림(`"궁극 스킬은 궁극 전용 슬롯에만 장착할 수 있습니다."`)으로 안내한다(서버 코드 `TOP_SLOT_RESTRICTED`).
- 성장방침 탭은 공격·생존·탐사·채집·균형 프리셋을 각각 독립 버튼으로 한눈에 보여 주고, 프리셋 영역 아래에는 `커스텀` 단일 진입 버튼을 둔다.
- 커스텀 설정은 `주력 스탯 1개 선택 → 선택한 주력을 제외한 보조 스탯 2개 선택 → 완료`의 단계형 흐름으로 진행한다. 현재 단계와 `보조 선택 수 0/2~2/2`를 표시하고, 정확한 선택이 끝나기 전에는 완료할 수 없다.
- 커스텀 선택 중에도 두 번째 스탯의 주력 2.0·보조 1.5·기타 1.0 가중 확률표를 즉시 갱신하며, 서버 성공 응답을 받은 뒤에만 현재 성장방침 표시를 바꾼다.
- 미확정 레벨업의 `성장 결과 확인` 동작은 성장방침 선택 버튼과 분리해, 정책 변경과 레벨업 확정이 같은 버튼에서 발생하지 않게 한다.
- 편성 탭은 탐험하기에서 빠르게 고르는 3인 프리셋 1·2·3만 저장한다. 레이드와 챔피언십 사전 편성은 두지 않는다.
- 시설 화면은 스카우트, 치료, 승급, 은퇴와 방출의 차이를 확인 단계에서 설명한다.
- 이적시장은 명단, 캐릭터 상세, 남은 시간, 최소 입찰가와 입찰 입력을 제공한다.
- 우편함은 GENERAL/MARKET 탭, 제목·발신자·본문·읽음 상태를 제공하고 목록은 `RecycleScrollView`로 재사용한다.
- 상점은 차원 결정 충전·차원 결정 상점·원정 보급 탭, 페이지당 상품 슬롯 6개, `PaginationEntity`의 `UICenteredPagination`, 상품 설명·가격·지급 내용, 현재 차원 결정·원정 토큰과 구매 결과를 제공한다. 페이지 표시는 현재 페이지 숫자 한 칸이며 좌우 이동은 그 양옆의 `‹`/`›`가 담당한다. 페이지 수만큼 번호 칸이 늘어나는 스트립은 쓰지 않는다(품목이 늘면 하단 바가 무너진다). 가격·수량은 서버 응답만 표시하고 Client 입력으로 보내지 않는다.
- `서버 권위 입찰`, `시스템 에스크로` 같은 개발 용어 대신 사용자가 이해할 수 있는 문장을 쓴다.

## 10. 공용 알림 팝업 큐 (Notice Popup Queue)

공통 `PopupGroup`은 단일 활성 슬롯 덮어쓰기가 아닌 **FIFO 큐(Queue)** 방식으로 런타임 제어된다.

- **대기 큐 상한**: 최대 10개(Cap) 대기열을 유지하며, 팝업이 표시 중일 때 수신된 알림은 큐 뒤에 순차 적재된다.
- **중복 억제 (Dedup)**: `dedupKey`가 지정된 semantic 알림(폐쇄, 붕괴, 지진 등)은 동일 인스턴스 중복을 방지하며, 일반 알림은 0.25초 윈도우 내 버스트 중복을 억제한다.
- **전환 연출 (UX Polish)**: [확인] 또는 [취소] 클릭 시 입력을 잠그고 0.08초 알파 페이드 갭을 거쳐 다음 팝업으로 부드럽게 전환된다.
- **세션 리셋 정책**: 화면 이탈 시 일반 알림은 `DROP` 처리되나, 타임아웃 강제 퇴각(`MANUAL_DUNGEON_TIMEOUT`)처럼 직전 발생한 원인 알림은 `KEEP_ONCE`로 정산 화면 전환 1회를 통과해 정상 노출된다.

## 11. 시각·입력 검증

### 11.1 전투 리포트와 규칙 도감

- `CombatReportUI.ui`는 독립 모달 파일이며 해당 파일 canvas `GroupOrder`는 28이다. 전투 직후 `RewardSummaryUI.ui` 하단에 [전투 분석]과 [확인]을 나란히 배치하고, 전투 report가 없는 비전투 보상에서는 분석 버튼을 숨긴 채 [확인]을 중앙 정렬한다. 분석 버튼은 검증된 결산 payload를 return payload로 싣고 `_UIScreenStateLogic:Navigate("OPEN_COMBAT_REPORT", payload)`만 호출한다.
- 대원 행은 `RecycleScrollView`로 재사용하며 가한 피해·받은 피해·지원량 3개 통계를 실제 수치와 파티 내 점유율로 표시한다. 행 왼쪽은 맵 노드 파티 HUD와 같은 얼굴 크롭이다. `ItemTemplate/PortraitMask`(Mask) 안에 더 큰 `Avatar`를 두고 `PreserveAvatar=None`으로 얼굴을 자르며, 크롭 치수는 `PartyStatusHudPresentationRuleData.csv`의 마스크·아바타 값을 행 폭(88px)에 맞춰 축소해 `tools/msw/builders/build_combat_report_member_row.cjs`가 저작한다. 런타임은 `CombatReportUILogic:ApplyMemberPortrait()`가 전투 결과 `appearance`를 입히고 `PlayRate=0`을 유지한다. 초상화 아래 작은 `displayName`만 두고 대원 현재 체력 노드는 두지 않는다. 지원량은 유효 회복과 실제 흡수된 제공 보호막의 합이며, 520px 누적 막대에서 회복은 초록·보호막은 파랑 구간으로 분리한다. 두 구간의 비율은 파티 전체 지원량을 같은 분모로 사용하므로 합이 해당 대원의 지원 점유율이 된다. 행 텍스트에는 지원 총량·총점유율과 회복·보호막 각각의 수치만 표시하고 하위 점유율은 숨긴다. 보스 기여도는 서버 결과의 공개 필드가 있을 때만 표시한다.
- `RuleCodexUI.ui`는 해당 파일 canvas `GroupOrder` 29의 독립 모달이며 `HelpTopicData`의 5개 주제를 `RecycleScrollView` 목록과 상세 패널로 표시한다. 상시 진입 버튼은 전투 리포트가 아니라 `ManualExplorationUI` 상단 갈색 헤더 오른쪽에 [도움말]로 두고 `EXPLORATION_ADVICE`를 연다. 닫을 때 `RESUME_MANUAL`로 보존된 탐험 화면 소유권에 복귀하며, 전투 리포트의 상황 조언에서 연 경우에만 `OPEN_COMBAT_REPORT`로 돌아간다. 던전 노드 그래프는 authored `nodeLayout` 좌표를 별도 축소하지 않는다. `MapPanel/GraphClip`의 사각 마스크가 그래프 자식을 패널 경계에서 잘라 내고, `ApplyMapCamera()`가 현재 소대를 프레임 중앙에 둔 채 그래프 레이어를 반대 방향으로 이동한다.
- 리포트·도감의 외부 진입은 뷰 `Open()`을 직접 호출하지 않는다. 리포트 닫기는 `OPEN_REWARD_SUMMARY` Navigate로 같은 결산창을 복원하며, 둘 다 SafeArea와 88px 이상 주요 터치 대상을 유지한다.
- `COMBAT_REPORT`·`RULE_CODEX`·`DIALOG`·`REWARD_SUMMARY`는 `UIScreenFocusPolicyData`의 `OWNER_DIM`만 적용한다. 미등록 화면은 `OpenExclusive()` 기본값이며 숨긴 이전 owner를 다시 켜지 않는다. 네 화면의 `ScreenRoot/Dim`은 authored `.ui`에 `CanvasGroupComponent`(`GroupAlpha=1`)를 갖고, dim은 `UIMotionLogic:Spotlight()`이 `SPOTLIGHT_DIM_IN`으로 정책 alpha까지 페이드해 스냅으로 켜지지 않는다.
- 전체 도감은 5개 주제를 재활용 목록으로 표시하며 선택한 주제만 강조한다. 화면만으로 알 수 있는 조작 설명은 주제로 만들지 않는다. 화면에 드러나지 않는 계산·손실·선택 규칙만 남기며 같은 사실을 여러 주제로 반복하지 않는다.

스카우트·자동 탐험 2개 화면만 창 상단의 [도움말]을 둔다. 각각 기본 무기 지급 기준과 보물 탐색/보물 사냥꾼 전환 규칙을 1~2문장으로 안내한다. 본부·출정 준비·정비·캐릭터 상세·상점·우편함에는 별도 도움말 버튼을 두지 않는다. `ContextHelpPanel`은 소유 창의 자식이며 `Navigate`로 화면을 교체하지 않는다. 닫기 버튼 또는 카드 바깥을 누르면 안내만 닫혀 던전·대원·탭 선택이 유지된다. 화면 전환 시작 시 안내를 닫고 공유 루트의 도움말 버튼은 현재 화면에만 활성화한다. 제목과 본문은 밝은 카드 위의 짙은 글씨이며 한·영 locale을 사용한다. `node tools/msw/builders/patch_context_help_ui.cjs`로 기존 UI 빌더 실행 뒤 재적용할 수 있다.

### 11.2 대화·전투력 토스트·화면 흔들림

- 공식 대화는 `_UIScreenStateLogic:Navigate("OPEN_DIALOG", dialogId)`만 사용한다. 기본은 기존 단일 초상화 경로다. 선택형 2인 모듈은 `DialogParticipantData`의 같은 `dialogId` LEFT·RIGHT 행을 모두 활성화할 때만 켜지고 `DialogScriptData.speakerSlot`이 현재 화자를 지정한다. 한쪽만 활성인 데이터는 거부한다. 현재 `INTRO` 두 행은 비활성이다. `speakerSlot` 열은 기존 `nextScriptId`/`choiceJson`/`enabled` 뒤에 둔다.
- UTF-8 타자 출력·즉시 완성·스페이스·엔터·Next는 유지하고, 패널 hit area도 같은 `Next()`다. 선택지 표시 중에는 패널 클릭을 막는다.
- 장비·스킬·편성·성장처럼 서버가 전투력을 바꾼 성공 mutation만 `PowerChangeFeedbackLogic`이 같은 `clientActionId`의 before/after snapshot으로 비차단 토스트를 띄운다. 연속 캡처는 pending generation을 교체하고 마지막 성공만 표시한다. mutation 실패·버전 충돌·Bridge 없음·fresh Load 실패·snapshot 디코드 실패는 Pending을 지운다. 편성은 소대 `memberIds` 합산이다. 클라이언트가 전투력을 재계산하지 않으며 Notice FIFO를 막지 않는다.
- 카메라 흔들림은 `ScreenShakeData`의 `HIT_CRITICAL`·`HIT_BOSS`만 전투 리플레이 피격에 연결한다. 보스 충격이 치명타보다 우선한다. 같은 키 쿨다운과 활성 흔들림의 낮은 우선순위는 거부한다. 일반 hit와 `UI_ERROR_LIGHT`는 전면 연결하지 않는다. 감소 모션이 켜지면 흔들림과 overshoot 모션을 끈다.
- `SCREEN_ENTER` 등록 화면 root와 `POP_IN` 대상은 자체 `CanvasGroup`을 가진다. 모달 화면은 root를 활성화하기 전에 alpha 0과 scale 1.06을 선적용하고, reveal 단계에서 정상 alpha·scale로 복원해 완성 UI가 먼저 보였다가 사라지는 프레임을 금지한다. `PRESS` 모션은 선택한 버튼만 opt-in이며 scale만 바꾸고 parent CanvasGroup alpha를 걷지 않는다. 대화 초상화 역할 모션은 `UIPresentationWidgetMotionLogic`이 실행한다. 실행 중 대상이 사라지면 Restore 없이 타이머와 원본 상태를 버린다.

### 11.3 범용 UI 모션 모듈

- `CommonBackgroundUI/Background`는 본부 `HeadquartersUI/ScreenRoot/Window`와 같은 패널 이미지(`0f4b90db8a87477e9c7a962b045f90eb`)와 흰색 tint를 사용하는 상시 배경이다. 독립 UIGroup의 GroupOrder는 0, DefaultShow는 true이며, 화면 root의 숨김·페이드 대상에 포함하지 않는다. 전체 Stretch에 좌우 64·상하 36px 여유를 두어 패널 테두리를 화면 밖으로 밀고 밝은 내부 면으로 채운다. CanvasGroup의 Interactable·BlocksRaycasts와 Sprite의 RaycastTarget은 모두 false다. 기존 메뉴 페이드와 로딩 오버레이는 그대로 동작한다.

- 화면 간 동시 페이드는 `UITransitionLogic`이 두 루트의 알파를 같은 시계로 구동한다. 그 외 위 세 preset 밖의 UI 모션은 `UIMotionLogic` 하나만 부른다. 새 화면에 모션을 붙이는 최소 작업은 **`.ui` 엔티티에 `UIMotionComponent` 하나를 붙이는 것**이고, 코드에서 부를 때도 `Play(entity, presetId)` 한 줄이다. 감각을 이 화면만 다르게 하려면 `PlayTuned(entity, presetId, overrides)`로 그 호출의 수치만 덮어쓴다.
- 재생 수치(채널·시간·delay·easing·scale·alpha·offset·stagger·입력 차단·복원·SFX cue)는 전부 `UIMotionPresetData.csv`가 소유한다. 코드에는 재생 상수를 두지 않으므로 연출 조절은 CSV 편집만으로 끝난다. 다만 `presetId`는 코드가 이름으로 참조하는 안정 식별자이므로 교체하지 않고 행을 추가한다. 화이트리스트 밖 채널·easing, 범위 밖 수치, 중복 `presetId`는 카탈로그 전체 publish를 거부한다.
- 저작된 연출 계약: 적당한 크기 UI 닫기는 `QUICK_DISMISS`(매우 빠른 알파 소멸), 큰 패널 진입은 `PANEL_SETTLE` 후 내부 슬롯 `CASCADE_ITEM` 순차(`Reveal()`), 좌우 사이드 패널과 모바일 버튼 확장은 `GROW_FROM_ANCHOR`(누른 버튼 위치에서 커짐), 화면 가운데 얇은 알림 줄은 `BANNER_IN`/`BANNER_OUT`, 전투 스킬 카드는 `SKILL_CARD_IN`/`SKILL_CARD_OUT`(위로 흐려지며 사라짐), 보상은 `SPOTLIGHT_DIM_IN` + `REWARD_POP` + 폭죽 오버레이 + `UI_REWARD_FANFARE` cue다. 숫자 결산은 `CountUp()`이 굴린다. 배너·스킬 카드·폭죽은 `MotionOverlayGroup`(order 34)이 담고 `ToastGroup`을 재사용하지 않는다.
- 감소 모션(`reducedMotion`)이 켜지면 타이머를 만들지 않고 종료 상태로 즉시 정착한다. 틱 간격은 `UIPresentationRuleData`의 `UI_MOTION_TICK_SECONDS`가 소유한다.

공통 오버레이 계층 순서는 `MotionOverlayGroup` 34, `TransitionGroup` 40, `TutorialGroup` 45,
`PopupGroup` 50, `ToastGroup` 60이다. `TransitionGroup`은 `UIType`으로 저작하고 `TransitionRoot`와 `Backdrop`에 각각 1920×1080
전체 화면 rect를 명시한다. 패널 중심을 채우는 불투명 `Sliced + FillCenter` Backdrop을 사용해 기존 모달 화면까지 검게 덮는다. 배지는 `HeadquartersUI`의 해당 버튼 아래 `NotificationBadge` 자식으로 두어 버튼의 Enable·CanvasGroup 페이드·렌더 순서를 그대로 상속한다. 전환 중 알림 응답이 도착해도 숨겨진 부모 밖에 점만 표시되지 않는다. 기존 `NotificationBadgeGroup`은 자식 없는 비활성 루트다. 전환 계층은 페이드·스타일 스윕과 입력 차단만,
튜토리얼 계층은 dim/highlight/message만 소유하며 Popup/Toast보다 앞서지 않는다. 네 조각 dimmer의 alpha는 0.32로 두어 일반 화면을 약간만 어둡게 하고, 건너뛰기 버튼은 `MessagePanel`의 오른쪽 아래에 16px inset으로 고정한다. 버튼은 패널의 자식이므로 런타임에 메시지 위치가 바뀌어도 모서리를 함께 따라간다. 이 자식 버튼이 입력을 받도록 `MessagePanel.CanvasGroup`은 `Interactable=true`, `BlocksRaycasts=true`를 유지하되 패널 배경 Sprite는 `RaycastTarget=false`로 둔다.

`FLOW_MAIN`은 스카우트 1회부터 수동 탐험 진입까지 10단계다. 화면 전환은 등록된 navigation action, 스카우트·출정의 비동기 처리는 도메인 성공 신호로만 완료한다. navigation 완료 직후에는 다음 단계의 화면 소유권과 semantic target을 0.2초마다 다시 확인한다. 따라서 스카우트 결과에서 본부로 복귀할 때처럼 화면 root나 스카우트 슬롯·던전 목록이 늦게 준비되어도 현재 단계를 넘기지 않은 채 안내가 즉시 이어진다. 마지막 `CONFIRM_MEMBERS`의 선택 완료가 편성 저장 후 `OPEN_MANUAL`로 이어지면 튜토리얼을 완료한다. 별도의 수동 시작 버튼은 없다. 과거 저장 단계 `SELECT_SQUAD`는 `SELECT_DUNGEON`, `START_MANUAL`은 `CONFIRM_MEMBERS`로 재개한다. 대상과 모든 부모의 활성·가시성을 확인하고 전환 중에는 안내를 숨긴다. 대상 world corner를 0.1초마다 다시 읽어 강조 영역을 갱신하며 메시지를 화면 안쪽 여유 공간에 배치한다. 10초 대상 대기는 진단 기준이며 자동 건너뛰기 조건이 아니다.

본부 HUD의 generic tutorial `Load`가 최신 단계 저장과 경쟁하면 같은 `grantGeneration`의 낮은 단계나 terminal 상태를 되돌리는 snapshot을 적용하지 않고 `DE-TUTORIAL LOAD_STALE_IGNORED`를 남긴다. Maker에서 전체 흐름만 다시 시험할 때는 운영 관리의 운영자 콘솔에서 `tutorialreset`을 실행한다. 이 명령은 출시 환경에서 차단되며 캐릭터·재화·다른 진행을 지우지 않고 `tutorialState`와 지급 세대만 초기화하므로, 반복 실행 시 영입 대원과 1+1 이용권은 누적된다.

알림 표시는 숫자 카운트 없이 14×14 크기의 무광 주황색(`#F28C28`) 원을 사용한다. 각 버튼 자식의 `PolygonGUIRendererComponent`가 48개 꼭짓점으로 원을 그리며, 반사광·그라데이션·그림자는 사용하지 않는다. 기존 `UI.NOTIFICATION_DOT` 이미지 대신 UIBuilder 스크립트 `patch_notification_badges.cjs`가 크기와 색을 관리하고 버튼 오른쪽 위 8px 안쪽에 배치한다.
표시 대상은 관리·탐험·우편함·시즌·목표 5개이며, 시장 결과 우편은 우편함 점에 합산한다.

1. UIBuilder validate와 write를 통과한다.
2. Maker refresh 뒤 build error를 확인한다.
3. 최초 운영실부터 모든 메뉴를 실제 입력으로 왕복한다.
4. 3소대 현황, 편성 저장, 던전·방식 선택을 스크린샷으로 확인한다.
5. 노드 간선, 현재 위치, 발견 아이콘과 대원 이동을 확인한다.
6. 미니게임 drag와 전투 복귀 버튼을 실제 입력으로 확인한다.
7. runtime 오류와 겹침·잘림·저대비 문구를 수정한 뒤 반복한다.
8. 마지막에는 Maker를 Edit mode로 종료한다.


본부 배경 복귀: 스카우트·우편함·임무·이벤트·설정 닫기는 OPEN_PRODUCT_HOME에서 RestoreProductHomeUnderlay를 우선 호출한다. 본부 루트의 Enable·투명도·배율을 건드리지 않고 전면 창만 숨긴 뒤 본부 입력을 복구한다. State가 입력 소유권을 복원한 뒤 Coordinator가 HeadquartersUILogic.Open("HOME")으로 새 조회 방문을 시작한다. 전면 창의 숨김은 FADE_OUT 완료 후 전환 모듈이 소유한다.


스카우트 조회 성능: RequestGetLifecycle의 scoutOnly 요청은 기존 인증·작업 완료 갱신 경로를 유지하고 BuildScoutJson으로 lifecycle·facilityRules·스카우트 티켓 2종만 반환한다. 전체 로스터·인벤토리·정적 콘텐츠를 조회 응답에 포함하지 않는다. UI는 scoutOnly 응답에서 슬롯만 갱신하며, ALL 전환은 전체 조회를 다시 요청하고 뒤늦은 scoutOnly 응답을 무시한다. 보상 수령 등 변경 응답은 기존 전체 스냅샷 계약을 유지한다.

### 화면 진입 데이터·외형 로딩 범위

- 본부 재화 HUD는 GetResourceHud로 gold·energy·wallet과 원정대 헤더 DTO인 expedition을 조회한다.
- 마법 각인은 GetEngravingData로 골드·장비/재료 인벤토리·각인에 필요한 skillRules를 조회하며 이전 전체 스냅샷의 유효성에 의존하지 않는다. 각 방문은 별도 요청 세션을 가지며 operation/actionId가 일치하는 응답을 한 번만 소비한다. 화면을 닫거나 다른 화면으로 이동하면 세션·선택 목록·그리드 이벤트·하위 팝업을 정리해 이전 방문의 응답이 현재 화면을 갱신하지 못하게 한다.
- 시설 관리 조회는 시설/작업·지갑·선택용 대원의 기본 정보만 반환한다. 전투 스탯 계산·장비 목록·외형 조합은 수행하지 않는다. 스카우트는 기존 scoutOnly 응답을 유지한다.
- 탐험 첫 진입은 GetDispatchData(DISPATCH_OVERVIEW)로 던전·소대·진행 상태와 현재 소대 대원만 준비한다. 본부 HOME 진입 0.35초 뒤 해당 개요를 미리 조회하며, RequestCachedDispatch가 개요/대원 범위별 응답을 요청 시작부터 5초 이내에 재사용한다. 같은 범위의 진행 중 요청은 공유하고 응답은 각 방문의 요청 ID로 전달한다. 도메인 세대 변경·명시적 무효화·세션 종료 시 캐시를 폐기하며 적중으로 유효 시간을 연장하지 않는다. 던전 선택 완료 후 DISPATCH_MEMBERS에서 전체 후보·장비 정보를 받는다. 각 응답은 현재 요청 ID와 개요/대원 범위가 모두 일치해야 한다.
- HOME은 이미 받은 스냅샷에서 정비의 선택 대원·ID순 첫 4명·현재 소대 3명의 외형을 중복 제거해 최대 8명까지 미리 준비한다. 탐험 기본 배경도 한 번 사전 로딩하며 던전별 배경·보이지 않는 탭·목록 전체는 이 단계에서 준비하지 않는다. HOME을 먼저 떠나면 예약 작업을 취소한다.
- 정비와 캐릭터 상세는 데이터 렌더를 전체 외형 사전 로딩으로 막지 않는다. 선택 미리보기는 개별 로더를 사용하며, 정비·탐험 상세는 실제 적용 외형이 같으면 재적용·추가 settle 대기를 생략한다. 정비는 같은 스냅샷·선택의 로스터와 캐릭터 화면을 재사용하고, 변경된 응답이나 언어 변경 때 갱신한다.
- 탐험 대원·리그 후보·소대 편성은 표시 중인 카드와 선택 미리보기만 ApplyVisible로 외형을 적용한다. 목록 밖 카드와 다음 페이지는 표시 시점에 준비하며, 이미 적용된 동일 외형은 화면 재진입 후에도 재사용한다. 서로 겹친 프리로드는 RUID별 진행 중 요청을 공유한다. 화면 이탈 시 오래된 콜백의 UI 갱신은 막되 완료된 리소스 캐시는 유지하고, 월드 세션 종료 때 해제한다.
- 우편함은 선택한 우편 분류, 이적시장은 조회 목록, 상점은 상품·구매 조건, 목표·이벤트·원정대 프로필은 각 기능의 기존 전용 조회를 사용한다. 전투 리플레이의 출전 인원 사전 로딩은 전투 시작에 필요한 데이터이므로 유지한다.

### 참고용 UI 하이라키 분류

`ui/` 아래에는 별도 `Reference.directory` 폴더 항목을 두지 않는다. 이전 빈 폴더 메타데이터는 Maker의 Mislocated Entries에 표시되어 제거했다. 참고 UI는 `ui/ReferenceUI.ui` 하나에 보관하며 하이라키에서는 `/ui/ReferenceUI` 아래 6개 컨테이너로 분류한다. WoodReference 5종과 미사용 기본 HUD의 기존 엔티티 516개를 보존하고, 중첩 UIGroup은 제거하여 최상위 ReferenceUI만 UIGroup을 가진다. 중복 슬롯 이름에는 번호를 붙여 각 슬롯과 자식이 보존되도록 했다.

- `DefaultGroup`
- `WoodReferenceButtonGroup`
- `WoodReferenceDefaultGroup`
- `WoodReferenceHUDGroup`
- `WoodReferencePopupGroup`
- `WoodReferenceToastGroup`

ReferenceUI는 DefaultShow=false이고 각 분류 컨테이너도 기본 비활성이다. Maker 편집 모드에서 원하는 컨테이너를 활성화하여 확인한다. 플레이 시작 시 HideLegacyControls가 ReferenceUI 전체를 숨긴다. 병합 과정에서 엔티티 UUID를 새로 발급하고 내부 참조를 재연결했으며, LocalizedUIBindingData의 참고 UI 번역 경로 46개도 `/ui/ReferenceUI/...`로 갱신했다.

### 차원결정 아이콘 (2026-09-08)

- 원본 `SourceAssets/UI/Shop/DimensionCrystal/dimension-crystal-worldshop.png`에서 주변 효과를 제거한 투명 PNG `dimension-crystal-icon.png`를 사용한다.
- `GrowthItemCatalogData.csv`의 `dimension_crystal` 행이 공용 아이콘 RUID `7bdd5d3d559c4817b9b4815083adb034`를 소유한다. 본부 상단과 상점 충전 확인 아이콘이 이 행을 참조한다.
- 본부 상단은 차원결정 명칭 없이 38×38 아이콘과 보유량을 표시하며 각 재화의 수량 칸은 독립적으로 배치한다.

- MCP 업로드로 발급했던 RUID는 Maker에서 `CannotLoad`를 반환하여 사용하지 않는다. Maker의 `Import From → Import Image`로 가져온 RUID `7bdd5d3d559c4817b9b4815083adb034`로 카탈로그와 본부 미리보기를 함께 교체했다.

- 최종 검증: `.sprite` 항목 저장·분류 후 두 RUID의 타입이 `Sprite`로 확인됐다. `OPEN_PRODUCT_HOME` 진입 완료 후 본부 렌더러 RUID, 보유량 1000, 아이콘·수량의 동일 중심 y=-50을 로그로 확인했다. 메인 화면에서 두 아이콘의 렌더링도 확인했다.

### 본부 재화 아이콘 정렬 및 에너지 이미지 (2026-09-08)

- 차원결정 아이콘의 UITransform 피벗을 `(0.5, 0.5)`로 명시해 보유량과 동일한 세로 중심 `y=-50`에 맞춘다.
- 에너지 아이콘은 금빛 결정 번개 형태의 투명 PNG로 교체한다. 원본은 `SourceAssets/UI/Common/Currency/energy-icon.png`, Maker Import Image RUID는 `46964fa55d514bc0a76cec36bacfa6f7`이며 본부에서 38×38로 비율을 유지해 표시한다.


정비 화면의 장비/창고 가상 셀·선택 표시·버튼 연결·예약 모션은 `ExpeditionMaintenanceGridPresenterLogic`이 소유한다. 화면은 DTO와 선택 콜백으로 연결하고 `ResetSession()`에서 그리드 수명을 끝낸다. 모달 경로와 세션 정리 콜백은 `UIScreenRegistryLogic`의 같은 항목에 등록하며 화면 진입은 계속 `Navigate` 경로만 사용한다.

월정액 결산은 하단 기본 메소 확정 뒤 작은 `x1.5` 표시와 0.85초 추가 카운트업을 재생하고 기존 상단 메소 HUD 비행 연출을 이어간다. 월정액 구매는 상점 CASH 탭에서 월드코인으로 처리하며 미등록 상품은 판매 준비 중으로 표시한다.

### QuestAchievementUI 팝업 예외 (2026-09-10)
기존 L형 전체 화면 확대 규칙에서 `QuestAchievementUI`를 제외한다. 내부 디자인 좌표는 1480×800을 유지하되, 현재 표시 크기는 M등급 1720×900, 중심 (0, 0)이다. `build_objectives_ui.cjs`가 재생성 후 `patchMissionWindow()`로 M 크기를 적용한다. 본부에서 열면 본부를 뒤에 유지하고 임무 창만 입력을 받는다. 상단 일일임무/업적 탭, 왼쪽 304×550 요약, 오른쪽 1080×550 재활용 스크롤 목록, 하단 상태/모두 받기로 구성한다. 업적 행 아래 540px 게이지는 현재값/목표값 비율로 채우고 텍스트 수치도 함께 표시한다. 기존 `Detail/ProgressBar`와 분리 상세 패널은 사용하지 않는다. 보상 버튼을 누르면 공용 안내 팝업으로 미리보기한다.

### 수동 탐험 하단 기록과 흔적 표시

`ManualExplorationUI/ScreenRoot/Window/Journal`은 지도 아래 1320×190 영역에 `탐험 기록 - 던전명` 제목과 최신순이 아래인 탐험 기록을 제공합니다. 138px 뷰포트에서 행 높이 26px·간격 1px로 약 5행을 표시하며, 기록 안의 줄바꿈은 구분점으로 이어 한 행에 표시합니다. 지도 상단의 기존 `ThemeBadge`는 숨깁니다. 식량·기동력 chip은 우측 범례 아래, 폐쇄 틱 chip은 노드·턴 표시 위 중앙, `Window/AbandonButton`은 우측 최상단에 배치합니다. `GridViewComponent`로 보이는 행만 재사용하며 위쪽 기록을 읽을 때 새 이벤트가 와도 스크롤 위치를 유지합니다. `최신 기록` 버튼으로 아래로 복귀할 수 있습니다. `ExplorationJournalPresenterLogic`은 공개된 `explorationJournal`과 `knownFootprints`만 소비합니다. 발자국은 별도 `FootprintLayer`에서 지도 카메라와 함께 이동하며, 알려진 노드 배지·방향을 파악한 간선의 반복 발자국·hover 툴팁·최초 0.85초 반짝임을 표시합니다. 발견 팝업은 띄우지 않습니다.

### 발자국의 과거 체력·부상 정보

흔적 생성 시 `ExplorationJournalDomainLogic.CaptureCondition`이 `condition.health`(HEALTHY/WORN/EXHAUSTED/UNKNOWN)와 `condition.injuryEvidence`를 저장합니다. 기존 HP 집계의 대원별 HP 비율 평균으로 70% 초과/30% 초과/이하를 분류합니다. `DIRECTION_AGE_AND_INJURY`에서만 `knownFootprints`와 탐험 기록에 대략적인 과거 상태를 공개합니다. 전력·정확한 HP·대원 정보는 공개하지 않습니다. 부상 징후는 노드 표식의 `BloodDrop`과 툴팁에 표시하며 간선에는 표시하지 않습니다. 생성 당시 정보가 없는 기존 흔적은 상태 미상입니다. 문구는 `ui.manual.journal.health.*`와 `ui.manual.journal.injury`를 사용합니다.

정비 화면의 기본 패널은 `SupportOpen`에서 즉시 활성화합니다. 실제 조회는 다음 `OnUpdate`에서 시작하며, 동기 캐시 응답도 `maintenancePendingPayload`에 보관했다가 `UITransitionStatusLogic.IsIdle` 이후 `ApplyLoadedSnapshot`으로 디코드·목록·상세를 반영합니다. 진입 중 탭 선택에 따른 동적 Render는 보류하며, 화면 reset/종료는 미발행 조회와 보류 응답을 함께 폐기합니다. 데이터 준비 총시간이 없어지는 것은 아니며 `SHELL_READY`와 `DATA_READY`로 표시 순서를 구분합니다.

`PartyStatusHudUILogic.PresentManual`은 실행 중 `_UILogic.GetSiblingIndex/SetSiblingIndex`로 HUD를 `ManualExplorationUI` 바로 앞에 배치합니다. `GroupOrder` 속성 변경만으로 실제 형제 순서가 바뀐다고 가정하지 않습니다. 파일에 저장된 순서와 Maker 실행 순서가 달라도 좌상단 대원 초상화 세 개가 지도 뒤에 놓이지 않게 합니다. 다른 화면으로 나갈 때의 HUD 소유권 해제는 기존 reset 경로를 따릅니다.

### 공통 닫기 버튼 (2026-09-12)

이벤트·우편함·설정·정비·탐험 선택·이적시장·상점·스카우트·연맹·챔피언십·원정기록·시설관리·안내·운영의 주 닫기 버튼은 QuestAchievementUI의 네모 프레임(50426b5b1ee44bc5a1c10355b0e9ad03)과 X(07096261a9944312b01dee501fed7599)를 사용한다. 기준은 버튼 88×88, 내부 X 42×42이며, 임무 창 부모 배율(1720/1480, 900/800)을 포함한 실제 표시 크기를 동일하게 유지하도록 각 부모 배율을 보정한다. 우측 상단 기준 중심 오프셋도 임무의 (-74,-56)에 같은 보정을 적용한다. 기존 엔티티 UUID와 닫기 핸들러를 유지하며 텍스트 렌더러는 비활성화해 번역 갱신 시 닫기 문구가 겹치지 않게 한다. 설정 BackButton은 하단에서 우측 상단으로 이동한다. FacilityManagementUILogic.SetOpenMode는 스카우트/시설관리 크기 전환 시 닫기 배율·오프셋을 다시 보정한다. 재생성 시에도 이 규격을 재적용해야 한다.

### 이적시장 가독성 및 탐험대 프로필 M 팝업 (2026-09-12)

TransferMarketUI의 기존 검은 HeaderBar는 본부와 동일한 파란 재화 헤더로 교체한다. Title·BalanceText는 밝게, 하단 StatusText는 어두운 남색으로 표시한다. ExpeditionProfileUI는 중앙 1720×900 M 창으로 표시하며 ScreenRoot/Dim은 MailboxUI와 동일한 어두운 배경 및 입력 차단을 사용한다. 본부에서 EXPEDITION_PROFILE 진입 시 본부를 유지하고 입력은 프로필 창이 소유한다. 기존 이름·마크 선택 및 변경권 로직은 유지하며 닫기는 우측 상단 공통 X 버튼이다.

### 재화 헤더 통일 (2026-09-12)

상점·이적시장 상단 바는 본부 HeaderBg의 1920×102, 색상(0.176,0.247,0.337)을 재사용한다. 부모 창 배율을 보정하여 메소 아이콘/수치는 top-center (-245,-50)/(-218,-50), 차원결정은 (215,-50)/(242,-50)에 맞춘다. 상점 원정대 토큰은 본부 에너지 자리 (-45,-50)/(-18,-50)를 사용한다. 신규 토큰 RUID는 cdb33c8958134b088627c56ba0731bbd, 파일은 SourceAssets/Home_Navigation_20260912/expedition_token.png다. ShopUILogic은 BalanceText에 토큰 수치, DimensionCrystalHudText에 결정 수치를 분리 표시한다. 스카우트는 기존 1720×900 M 팝업을 유지하며 별도의 전체 폭 재화 헤더를 추가하지 않는다. 본부 ObjectivesButton 글자색은 옆 ShopButton과 동일하다.


### 최종 정산 후 화면 복귀 (2026-09-12)

최종 보상 팝업 확인 후에는 성장 큐가 비어 있어도 OPEN_DUNGEON_EXPEDITION으로 이동하여 REWARD_SUMMARY 모달 소유권을 해제한다. 성장 선택이 있으면 기존 큐를 진행한 뒤 복귀한다. 팝업 없이 표시하는 결과 화면은 기존 동작을 유지한다. RewardSummaryUILogic은 walletRewards의 schemaVersion 메타데이터를 보상 행에서 제외하며, RewardSummaryUI/ScreenRoot/Window의 CanvasGroupComponent가 REWARD_POP 투명도를 담당한다.


### 탐험 중 즉시 보상 팝업 (2026-09-12)

이벤트·채광 등 IMMEDIATE_REWARD 보상창은 1720×900 M 창으로 표시한다. 탐험 화면은 뒤에 유지하되 입력을 차단한다. OPEN_REWARD_SUMMARY(최종 정산 제외)와 보상창에서 RESUME_MANUAL로 복귀할 때는 페이드·확대 연출 없이 즉시 전환하고 Dim도 즉시 적용한다. FINAL_SETTLEMENT의 크기와 정산 연출은 유지한다.


### 시작 시 UI 초기화 (2026-09-12)

HeadquartersUIViewBindingLogic의 설정 항목 8개는 SettingsRoot의 현재 UUID를 사용한다. HeadquartersUILogic은 EnsureInitialized에서 한 번만 바인딩한다. NotificationBadgeLogic은 성공한 Load 응답 이후 PlayerDataReady를 설정하고 최초 배지 요약을 요청하여 로딩 전 홈 진입 요청을 방지한다.
