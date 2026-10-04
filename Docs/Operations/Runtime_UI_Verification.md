# 런타임 UI 검증 — 원리와 실측 근거 (DungeonExplorers 전용)

## 스카우트 무료권·지역 정책 (2026-10-03)

`scout_regional_policy_regression.py` 9건과 `scout_regional_claim_regression.py`의 신규 4건은 실제 작성 메서드로 무료 우선·차원결정 출처 무관 유료 지급·토큰 무료 지급·TRUE/nil/예외 차단·늦은 콜백·중복·환불·저장 실패 복구·자연 수령·가속 차단·시간 갱신 버튼 상태를 검증한다. 기존 시작 비용 5건과 완료 시각 4건도 통과했다. 호스트 PolicyService 응답은 명시적인 대역이다.

Maker에서 `SCOUT_POLICY_SERVER_PASS price=1 crystalOrigins=3 freeTokenGrant=true restrictedGuards=true duplicate=true playerUnchanged=true`, `SCOUT_POLICY_LATEST_GUARD_PASS closed=true retryMs=30000`를 확인했다. 서버 픽스처는 분리된 작업용 복사본과 임시 정책 캐시로 판정하며 실제 계정 잔액·저장을 변경하지 않는다. 네이티브 Maker 조회는 `UNAVAILABLE allowed=false`였다. 이 결과를 게시 환경 TRUE/FALSE 조회 검증으로 해석하지 않는다.

`Navigate(OPEN_SCOUT)`의 MODAL/SCOUT 전환 완료 뒤 `scout_regional_policy_client.lua`가 무료 시작·유료 대체 차단·취소 환불 버튼·가속 차단·미확인 차단·엔진 계산 안내문 높이를 확인했다. 최초 재실행에서 시간 갱신이 환불 문구를 덮어쓰는 문제를 발견해 `SupportRefreshScoutCountdowns`도 같은 슬롯 렌더러로 통일했다. 갱신 호출을 포함한 재검증은 `SCOUT_POLICY_UI_PASS ... messageFits=true`였다. 실제 계정 동작을 실행한 것이 아니라 원복되는 화면 데이터 시험이며 물리 클릭 검증은 아니다.

상점도 Navigate(OPEN_SHOP)의 MODAL/SHOP 확인 후 실제 버튼 콜백인 SetCategory/OpenPurchaseConfirm을 사용해 `SCOUT_POLICY_SHOP_UI_PASS blocked=true price=1 visible=true`와 미확인 정책 안내를 확인했다. 구매 확정은 호출하지 않았다. 빌드 오류0·기존 경고72다. 전역 출시 감사는 작업 범위 밖의 운영 연결 역할/로케일 및 기존 구조·UI/전투 검사 때문에 전체 통과로 보고하지 않는다. 월드 전체 설문 YES는 다른 유료 확률 경로와 게시 환경 API 확인이 남아 있다.

## 계정 초기화 입력·버튼 표시 수정 (2026-10-03)

`ResetPage`를 상단 분류 메뉴 아래로 배치하고 대상·사유 입력과 하단 코드 재입력·작업 버튼을 분리했다. 초기화 예약·진행 상태 확인·실행 전 취소는 엔티티를 숨기지 않고 ButtonComponent만 비활성화하며, 조회 전 위험 안내는 먼저 서버 영향을 확인하라는 문구다. 선택 표시는 전용 9분할 스킨을 보존한다.

Maker에서 계정 로딩 전 첫 운영 진입은 권한 스냅샷 미도착으로 거절됐고, 정상 스냅샷 도착 후 Navigate(OPEN_OPERATIONS_ADMIN)의 OPERATIONS_ADMIN 전환 완료를 확인했다. 실제 내부 버튼 콜백으로 TOOLS → OPS_ACCOUNT_RESET에 진입한 뒤 `EnabledInHierarchy`·`VisibleInHierarchy`·GetWorldCorners로 입력·버튼 22개의 표시, 본문 포함, 상호 및 메뉴 겹침 없음을 확인했다(`RESET_UI_VERIFIED controls=22 failures=0`). 전체 선택은 all=true·skinStable=true, 빈 대상 검증은 emptyTarget=true·requestEmpty=true였다. 검토/작업 ID를 임시로 넣은 클라이언트 표시 시험에서 세 버튼 활성화와 위험 확인 선택을 검사한 뒤 원상복구했다(`commitVisible=true commitEnabled=false noCommit=true`). 이 임시 표시 시험은 서버 검토·예약 성공 증거가 아니다. 빌드 오류 0·경고 72, 실행 오류 0이며 실제 초기화와 물리 마우스 클릭은 수행하지 않았다.

## 일반 탐험의 빈 진입값 처리 (2026-10-02)

OpenWithPurpose의 payloadJson or {} 기본값 처리는 Lua의 빈 문자열에서 작동하지 않아 정상 탐험 진입도 RESULT_PAYLOAD_INVALID context=ALLIANCE_WAR를 기록했다. nil/빈 문자열은 디코딩을 건너뛰고 목적·연맹 ID를 비운다. 비어 있지 않은 JSON 검증과 실제 연맹전 목적은 유지한다. 일반 Open도 이전 연맹 ID를 지운다. 수정 전 회귀에서 빈 값의 잘못된 디코딩을 재현했고 수정 후 탐험 진입 회귀 4건이 통과했다. Maker에서 실제 Navigate(OPEN_DUNGEON_EXPEDITION, 빈 문자열)→홈 복귀를 2회 실행해 VERIFY_DISPATCH_EMPTY_DONE passes=2와 전환 완료를 확인했다. 해당 실행 오류 0, 빌드 오류 0·경고 72건이다. 공통 앵커 검증 fixture도 이제 빈 문자열의 정상 경로를 사용한다.

## MSW 네이티브 로컬라이제이션

현재 Default LocaleDataSet은 8개·4,917키다. `LocalizedUIBindingData` 1,340행 중 STATIC 961행은 컴포넌트에 직접 연결한 Text/PlaceHolder 키이고, DYNAMIC 379행만 실행 초기 문구를 설정한다. 미니게임 테스트 버튼의 빈 문구에는 기존 `ui.minigame.test.title`을 연결했다. ko/en 번역은 유지했고 zh-cn·zh-tw·ja·es 열은 비워 두었다. LanguageOptionData는 6행 중 ko/en만 enabled=true다. 정적 키에는 IsLocalizationKey와 AllowAutomaticTranslation을 함께 적용한다. 이름·계정 코드·입력값은 키·자동번역 대상에서 제외한다. 입력 안내는 별도의 PlaceHolder 키다. Source는 한국어 원문이며 WorldConfig.SourceLanguage=ko다.

### 본부 아이콘·설정·미니게임 문구 복구 (2026-10-02)

#### 다른 화면의 공통 앵커 점검

전체 작성 스크립트의 글자 폭/높이 측정 15곳과 런타임 앵커 변경 경로를 점검했다. 치료소 닫기 버튼은 `AlignmentOption=Center`인데 실제 `AnchorsMin/Max=(0,1)`로 남아 중앙 기준 좌표가 좌측 상단에 더해지고 있었다. 실제 앵커를 Center로 설정한 뒤 의도한 좌표를 다시 대입하면 정상 기준으로 돌아오는 것을 Maker에서 재현했다. 헤더·닫기·창·로딩·Dim·HUD 복원·둘러보기 복제 행의 동일 패턴 15곳을 보완했다.

`shared_ui_anchor_layout_client.lua`는 Navigate로 주요 화면 경로를 17회 방문하고 실제 앵커·피벗·좌표·누적 UIScale로 논리적 안전 영역을 계산한다. 최종 `UI_ANCHOR_DONE routes=17 checked=16 outside=0`, 실행 오류 0을 확인했다. 본부 6개 버튼도 `HOME_SPACING_DONE ... overlap=false`를 재확인했다. 앞선 정비 상세 OVERVIEW/GROWTH/RECORD 반복 검사에서는 12개 아이콘 버튼의 음수 간격이 없었다. 초기 조사에서는 카드 등장 애니메이션과 9분할의 내부 수치 변화, GetWorldCorners와 현재 변환 값의 차이를 영구 배치 오류로 단정하지 않았다. 네이티브 벡터 JSON 직렬화는 검증 스크립트 오류였다. 빈 탐험 payload는 처음에는 검사 입력만 바꾸었으나 정상 진입 경로에서도 발생하는 코드 결함으로 확인되어 아래와 같이 수정했다.

호스트 회귀는 배치 11건·9분할 6건·화면 전환 9건·둘러보기 17건, 총 43건 통과했다. 둘러보기 테스트는 기존 지역화 대역에 없던 FormatLegacy 때문에 초기 실행이 실패하여 실제 PresentationCopyCatalogLogic과 기존 네이티브 포맷 대역으로 연결을 최신화했다. Maker 빌드 오류 0·경고 72건이다. 이 점검은 모든 전투·정산 상태나 모든 기기 해상도의 시각 검증을 의미하지 않는다.

후속 겹침 수정: 위 복구의 최초 검사는 아이콘이 버튼 안에 들어가는지만 확인하여 글자 겹침을 놓쳤다. 이후 엔진 실측에서 정비 -19.26px·탐험 -9.72px 등 음수 간격을 재현했다. `cc81e25b`(9월 29일)의 원래 간격 계산을 유지하면서 중복 Freeze와 확정 후 재개된 글자 측정의 늦은 좌표 쓰기를 차단했다. 임시 추적 로그에서 확정 뒤 이전 글꼴 폭과 확대된 패딩이 섞여 쓰이던 경로를 확인했고 추적 로그는 제거했다.

`home_navigation_spacing_client.lua`는 번역된 문구의 엔진 폭과 최종 아이콘 크기·배율로 간격을 검증한다. Maker에서 일반 5개는 23.84~23.85 UI px, 정비는 13.85 UI px로 기존 24/14 기준을 만족했고 `HOME_SPACING_DONE controls=6 ... overlap=false`를 확인했다. 정비/상점 왕복 8회·41회 배치 샘플 뒤에도 간격 검사를 다시 통과했다. 최초 확정 로그는 1회, LayoutOwnershipRegression 9건 통과, 검사 구간 실행 오류 0·빌드 오류 0·경고 72건이다.

수정 전 Maker에서 임무 버튼의 `Text=ui.p2.home.objectives` 폭은 616.15, 실제 `GetLocalizedText()` 문구 폭은 143.44였다. 아이콘 배치가 전자를 사용하던 문제를 수정했다. 설정·상태 문구는 공통 배치가 Center 앵커로 확정한 뒤에도 화면 진입 코드가 예전 우상단용 (-280,-51)·(-120,-48)을 덮어쓰고 있었다. `LayoutChrome`의 좌표 쓰기를 제거하고 공통 헤더 배치를 유지한다. 미니게임 테스트의 빈 Text에는 기존 정적 번역 키를 복원했다.

`OPEN_PRODUCT_HOME` 전환 완료 뒤 엔진 월드 사각형으로 하단 6개 아이콘의 버튼 내부 포함과 설정/우편함의 상단 정렬을 확인했다. 미니게임 문구는 `미니게임 테스트`, 계산 높이 26.77·버튼 높이 93.77로 표시 영역 안에 있었다. `home_layout_freeze_client.lua`는 설정·상태·미니게임을 포함한 9개 컨트롤을 검사하며 정비/상점 왕복 8회 뒤 `HOMEFREEZE_DONE reason=PASS routes=8 samples=39`를 기록했다. 작성 메서드 기반 LayoutOwnershipRegression 8건 및 지역화 재생성 --check 통과, 검사 구간 실행 오류 0·빌드 오류 0·경고 72건이다. 화면 텍스트를 스크린샷에서 판독한 검증이 아니다.

최초 키 이관 검증에서는 Maker에서 Navigate로 SETTINGS·MANAGEMENT·SOUND_SHOWCASE·SKILL_SHOWCASE·SHOP·MAILBOX의 TRANSITION_DONE을 확인했다. 상점 PACKAGE/CASH/SUPPLY/CHARGE는 실제 버튼 와이어링이 호출하는 SetCategory로 전환했다. 이후 `native_localization_client.lua`는 `VERIFY_NATIVE checked=994 missing=0 overwritten=0 unresolved=0`을 기록했다. GetLocalizedText/GetLocalizedPlaceHolder를 사용한 검사이며, 화면 육안·외국어 줄바꿈 배치 검증을 의미하지 않는다. 네이티브 포맷에서 Attack 12.5%, 사과를, 영어 Translator의 one sound / 2 sounds를 확인했다. 해당 최종 실행 오류 0, 빌드 오류 0·경고 73이다.

최초 키 이관 직후 UIBuilder로 43개 UI의 5,564개 엔티티를 변경 전과 비교해 UUID·좌표·크기·앵커·글꼴이 보존됨을 확인했다. 이후 Maker 저장에는 stretch offset·부동소수 정규화 차이가 포함되므로 현재 파일 전체가 HEAD와 바이트 단위로 같다는 의미는 아니다. 로컬라이제이션 감사와 재생성 --check가 통과했다. 문구·포맷·사운드 언어 갱신·정산 회귀는 실제 작성 메서드를 사용한다. 전체 출시 감사는 별도의 클래스 역할 등록·구조 제한·UI QA·전투 sourcePin/검증 로그 문제로 통과하지 않았다. 전투 pin은 변경 전 HEAD에서도 기록된 pin과 달랐으며, 새 런타임 지문 검증 전에는 기록을 갱신하지 않는다.

상점 호스트 회귀의 분리된 StarterWeapon 선택·재시도 검사는 통과했다. 일반 Shop 요청 소유권 6개는 기존 ProductIconRuid의 선언/종료 들여쓰기 때문에 호스트 작성 메서드 추출에서 실패하므로 통과 수에 포함하지 않는다. Maker의 상점 진입·네 카테고리와 starter 구매 전/후 문구 조회는 정상 실행했다.

게시 전 릴리즈 설정의 ko/en 등록 및 MSW 메뉴 → 월드 언어의 미지원 언어 자동번역 선택을 확인해야 한다. Maker의 번역 조회 성공은 게시 자동번역 서비스나 릴리즈 설정의 확인을 대신하지 않는다.

### 로컬라이제이션 코드 리뷰 후속 검증 (2026-10-02)

언어 변경 시 갱신되지 않던 동적 초기 문구는 마지막 적용값을 기록하고, 현재 값이 같은 경우에만 새 언어로 갱신한다. 플레이어 입력과 이름은 별도로 제외한다. PlayerNameText1 등 Text/숫자 접미사가 붙은 이름 필드는 DYNAMIC·자동번역 제외로 수정했다. 로딩·마법각인 재생성의 Source 내부 식별자 복원과 추가 번역 유실을 막고, UI 재생성은 임시 UIBuilder 검증 뒤 UI·연결 표·manifest를 같은 게시 트랜잭션으로 적용한다.

호스트 검사 30개(Node 11, 네이티브 지역화 메서드 4, 사운드 7, 정산 8)가 통과했다. 준비 언어의 빈 셀 허용과 enabled=true 전환 시 거절, 기존 번역 보존·원문 변경 시 거절, UI 재생성 실패의 원본 보존을 검사했다. 마법각인 생성기는 현재 상품 가격·설명·worldProductId·행 순서도 유지하며, 정제석의 옛 등급 상승 설명을 다시 쓰지 않는다. 로컬라이제이션·phase10 데이터 감사, 연결·로딩·마법각인 재생성 --check도 통과했다.

최종 Maker Refresh/Play의 build Error 0·Warning 72와 PROJECT_READY를 확인했다. Navigate OPEN_SETTINGS의 TRANSITION_DONE 후 fixture는 VERIFY_NATIVE checked=960 missing=0 overwritten=0 unresolved=0을 기록했고 Attack 12.5%·사과를·영어 단복수도 확인했다. 초기 동적 적용은 applied=379 missing=0이다. REVIEW_LANGUAGE는 ko/en enabled=true, zh-cn/zh-tw/ja/es enabled=false를 기록했다. 실제 동적 라벨을 편집한 뒤 RefreshUntouchedDefaults를 실행하여 REVIEW_SAFE_DEFAULT_REFRESH preserved=true pending=4 enabled=2를 확인했다. CSV 원문 폴백은 한 번만 정규화하고 SmartFormat 결과의 따옴표·이스케이프를 그대로 보존하도록 수정한 뒤, 후속 세션의 동일 960개 키 검사와 REVIEW_QUOTED_ARGUMENTS preserved=true를 확인했다. 이 검증 구간의 normal Error는 0이다. gsub의 두 반환값을 명시적으로 받도록 경고를 정리한 최종 빌드는 Error 0·Warning 72이며, 후속 Play의 PROJECT_READY·379개 초기값 적용·960개 키 검사·따옴표 보존 검사도 오류 없이 통과했다. 추가 네 언어의 번역 조회·표시 품질과 게시 릴리즈 언어 등록은 검증 대상이 아니다.

## 2026-10-02 develop ?? ??

?? 42?(???? 20??? 7?CSV 7?UI 6?Python 2)? ????. ??????? ???UI_ERROR? develop? ???? ?? ?? ???? D3vBO? ????. ?? ??? ???? ?? ??? ??? ? ?? ??? ???? ????. ?? ? 10?? equipmentLevel ??? ?? GetRegisteredView ??? ????. ?? ??? UIInteractionFeedbackLogic? ?? ???? ?? ??? ?? ? Unwire??.

?? ?? ?? 27?? ????? ??? ??? ?? ?? ????? ????????? ??? ??? ??? ??? ?? ?? ? ?????. ?? ??? ?? ??? ?????? ??? ?? ???? ?? ??? ???? ??? ???? ???. ?? ?? ??? 0??. UIBuilder 6? ??? ?? 0(?? ??), 765? ???? self ?? ??? ???/?? ??? ??? ??? ????. ??? 4692???? ?? 82??? ??? 645???.

?? Maker Refresh/Play?? build Error 0?Warning 78, normal Error 0? ????. ?? PROJECT_READY? OPEN_PRODUCT_HOME, Navigate? ?? OPEN_MANAGEMENT?OPEN_SOUND_SHOWCASE?OPEN_SKILL_SHOWCASE? TRANSITION_DONE? ????. ??? MODAL/MANAGEMENT ? MANAGEMENT_GALLERY cards=13 ?? ?? ? ????. MERGE_FINAL ??? ??? c57b8ebe33d749499aedb23be21e4d51, ?? ? level=1, ?? RGBA(0.970,0.950,0.900,1.000), ?? ??? ca53dba648f34eef83cafed98c40e71c, UI_ERROR 81122a7025f84ffbb31b3989476ba080? ????. ??? ?? ?? 920???? ?? ?? 201?? ???? Play? ????. ?? ?? ????? ?? ????? ?? ?? ??? ??? ??? ???.

?? ???? ??? ???? ?? ??? ??? ????? ??? audioRuid ? ??? ?? ?? ? ????. ? ?? 0 ??? ? ? ?? ??? ?? ????. ?? ?? ??? ?? ? ??? ??? ?? ?? de-merge-resolve-u5yh77_3? ????? ????? ??? ?? ??? ???? ???.

## UI 둘러보기 검증 상태

### UI 둘러보기 코드 리뷰 수정 상태

현재 목록은 35개 그룹·143개 상태다. 최근 UI 변경으로 낡은 카탈로그를 재생성했고, 교관·빈 대원 목록에 일반 대원 콘텐츠가 함께 표시되는 문제와 스카우트 뒤에 치료소가 남는 문제를 수정했다. 스카우트 영입 연출도 ScoutFocusPanel을 배경으로 사용한다. 상태를 돌아오면 authored 활성 상태부터 다시 복원한다. 누락됐던 UI_TOUR BGM 경로는 HOME으로 등록했다. 기존 축척 보존·예시 내용·동적 스크립트 제거·목록 중첩 방지·단일 자식 화면 포함·중간 컨테이너 표시·실패 재시도 처리도 유지한다.

추가 리뷰에서 본부 리그의 열 템플릿을 독립 격자로 배치해 겹치는 문제와, 원본의 현재 자식 활성 상태가 예시 셀에 남는 문제를 재현·수정했다. 리그 표는 원본 열 좌표·피벗과 54픽셀 행 간격을 사용하는 6개 예시 행으로 구성한다. 정적 자식은 예시 복제 전에 authored Enable로 복원하고 복제 루트는 구성 완료까지 비활성으로 유지한다.

UIBuilder 검사 6개와 작성 메서드 실행 회귀 17개가 통과했다. 회귀는 143개 순회·원본 보존·예시 내용·입력과 스크립트 제거·실패 재시도·대표 하위 창·패널 배타성·리그 열 배치·원본 사용 이력에 따른 자식 숨김·분할 검사의 재개/완료를 검사한다. Maker에서 OPEN_UI_TOUR의 TRANSITION_DONE과 MODAL/UI_TOUR modalCount=1을 확인했고 실행 UIScale은 x/y=0.77999997138977이다. TOUR_VERIFY_SAMPLE populated=true·TOUR_VERIFY_LEAGUE columns=true와 교관/빈 목록·스카우트의 isolated=true를 확인했다.

실제 엔진의 143개 상태는 두 세션으로 나누어 검사했다. 첫 세션은 2026-10-01 17:42~17:47에 1~132번을 검사하여 TOUR_VERIFY_BATCH visited=132 total=143 failures=0을 남긴 뒤 Play가 종료됐다. 새 세션에서는 등록된 진입 완료와 133번 이동을 확인한 후 133~143번의 11개 상태를 같은 검사 본문으로 확인하여 17:53:42에 TOUR_VERIFY_WINDOW_DONE visited=11 failures=0 nextPrevious=true readonly=true를 확보했다. 마지막 상태→처음, 처음→이전→다음도 확인했다. 두 구간의 실행 오류는 0이다. 한 세션에서 143개를 연속 완주한 결과나 모든 화면의 육안·텍스트 배치 정확성을 검증한 결과로 확대하지 않는다.

검증 중 함께 반영된 로케일 참조 생성 방식도 유지했다. 최신성 검사는 생성된 locale 참조 형식과 비교하고 작성 메서드 회귀는 실제 한국어 문구를 포트에 제공한다. 카탈로그만 재생성한 뒤 6+17개 검사를 다시 통과했다. 최신 로케일 통합 후 Maker의 등록된 진입 경로에서 리그 열 위치·54픽셀 행 간격·한국어 예시 이름과 대원 예시 이름의 활성 상태를 재검사하여 18:06:53에 TOUR_LOCALE_INTEGRATION_DONE checks=2 failures=0 sampleVisible=true localizedText=탐험가 루나를 확인했다. 이 후속 검사는 두 화면이며 최신 로케일 버전의 143개 재순회 결과로 확대하지 않는다. 같은 세션의 별도 전투 fault 주입 로그는 UI 검사 결과에 포함하지 않는다.

최신 Maker 빌드 오류는 0·경고는 72이다. 이전 리뷰에서 전체 빌드를 막던 정산 위임 함수 RecordClaimEvidence/RevertAutoJobToClaimable의 void 반환을 제거한 변경은 유지하며, 이번 리뷰에서 추가로 수정하지 않았다.

진입은 메인 운영 버튼 → 운영 제목바의 UI 둘러보기다. 등록된 OPEN_UI_TOUR 전환 완료와 MODAL/UI_TOUR 소유권을 확인한 뒤 tools/msw/fixtures/ui_tour_client.lua를 client에 반복 실행한다. 한 호출은 최대 4개 상태를 검사한다. TOUR_VERIFY_BATCH의 visited가 늘어난 것을 확인한 뒤 다음 호출을 보내며, 미완료 실행을 새 호출로 덮어쓰지 않는다. 세션 종료·새 진입은 진행 상태를 새로 시작하고 외부 화면 이동은 TOUR_VERIFY_INTERRUPTED로 거부한다. TOUR_VERIFY_DONE visited=143 failures=0은 한 세션 전체 순회 완료 기준이다. TOUR_PAGE만으로 시각적 정확성을 판정하지 않는다.

## 첫 실행 본부 하단 버튼 확대 (2026-10-03)

증상: 비공개 출시 첫 실행에서만 본부 하단 버튼(탐험하기·창고 등)이 넓게 겹쳐 그려지고, 다른 화면을 다녀오면 정상이었다.
원인: 고정 전 뷰포트 prewarm(`PrepareViewport`)이 `RestoreAll` 없이 `UISafeContentLayoutLogic.Layout`을 다시 돌렸다. `ResizeTree`는 9분할 보정으로 바뀐 `RectSize`(383×156, scale 0.769)를 새 원본 폭으로 받아들였고, 버튼 표시 폭이 294에서 370으로 커졌다. 화면 전환 경로는 `RestoreAll` 뒤에 배치해 정상으로 돌아왔다. 최초 로딩이 TIMEOUT으로 끝나면 `FreezeSessionLayout`이 실행되지 않아 이 재배치가 세션 내내 열려 있었다.
수정: `Layout`은 보정된 버튼이 있으면 복원 → 배치 → 재보정 순으로 처리한다. `FreezeRoot`로 확정된 컨트롤은 `ResizeTree`가 건너뛴다. `IllustratedLoadingLogic.Cancel`(STARTUP, SESSION_END 제외)은 `FreezeSessionLayout(true)`로 배치를 확정한다.
검증: Maker에서 로컬 저장 로드 실패로 STARTUP이 TIMEOUT으로 끝나는 경로를 확인했다. `HOME_BUTTON_LAYOUT_FROZEN`·`SESSION_LAYOUT_FROZEN` 로그가 찍혔고 버튼 5개의 표시 크기는 294×120이었다. 고정 후 prewarm을 강제로 반복해도 294×120이 유지됐다(수정 전 같은 조작은 370). 정상 로딩(계정 로드 복구 후)에서도 `SESSION_LAYOUT_FROZEN`이 `DE-LOADING REVEAL mode=STARTUP` 전에 실행되고 `END reason=DONE`, 본부(MODAL/PRODUCT_HOME) 버튼 5개가 표시 294×120·간격 304로 고르게 배치됨을 확인했다. 고정 전 경로는 `home_dock_layout_regression.py`로 확인했다. 수정을 빼면 같은 370이 재현된다. 비16:9 창과 모바일 실기기는 확인하지 못했다.

## 본부 복귀 시 버튼 크기 진동 제거 (2026-10-01)

이전 9분할 보정의 복원/재적용과 화면 geometry polling이 본부 재배치와 반복 결합하는 경로를 차단했다. 최초 STARTUP 로딩 공개 직전에 FreezeSessionLayout이 화면·Safe Area 수치와 profile.fixedFactor를 저장하고, 숨겨진 본부 버튼의 배율·글꼴·패딩·아이콘을 FreezeRoot로 확정한다. LayoutFrozen 이후 viewport/geometry polling, 본부 FitHome·본문 배치·PrepareHomeChrome·CenterHomeNavigation과 본부의 9분할 복원/재보정을 생략한다. 본부 사각 버튼의 BestFit/SizeFit도 끈다. 9분할과 기존 서버 조회·화면 소유권 전환은 유지한다.

Maker에서 SESSION_LAYOUT_FROZEN과 HOME_BUTTON_LAYOUT_FROZEN이 STARTUP REVEAL 전에 실행되는 로그를 확인했다. home_layout_freeze_client.lua를 client로 실행하여 실제 OPEN_MANAGEMENT·OPEN_SHOP·OPEN_PRODUCT_HOME 전환 완료를 확인하고 HOMEFREEZE_DONE reason=PASS routes=8 samples=35를 얻었다. 본부 버튼 6개의 RectSize·UIScale·anchoredPosition·FontSize·BestFit와 ThemeIcon의 크기·배율·위치 및 버튼/아이콘 GetWorldCorners를 전환 도중에도 비교했다. 해당 최종 실행 오류는 0, 빌드 오류는 0(기존 경고 71)이다. 첫 수치 전용 검사도 PASS routes=8 samples=38이었다. 픽셀 육안 확인이나 실제 마우스 클릭 시험을 뜻하지 않는다.

관련 authored Lua 회귀 23개가 통과했다. 숨겨진 본부에서의 확정, 복원/보정 및 메인 복귀 100회 동안의 수치 불변, 확정 후 해상도·Safe Area 변경 무시, 공개 전 준비 순서·중복 확정 방지와 기존 로딩 이미지·취소/시간 초과 경계를 확인했다. 새로운 세션은 OnBeginPlay에서 확정 상태를 초기화한다. 아래 이전 9분할 기록의 실행 컨텍스트 제한은 이번 본부 복귀 검증에는 적용되지 않는다.

## 짧은 버튼의 9분할 유지 보정 (2026-10-01)

사각 Blue Soft 버튼 4종은 Sliced를 유지한다. D3vBO 리소스 메타데이터에서 원본 높이 154~156px·사방 border 40px·Bilinear를 확인했다. SlicedButtonPresentationLogic은 짧은 버튼의 내부 높이를 최소 156으로 확보하고 역배율·글꼴 크기·패딩·직접 자식 위치/크기를 보정한다. 테마/배치 변경 전 복원하고 배치 완료 후 가시 트리에 적용하며, 점진/즉시 카드 채움은 내부 버튼까지 복원·보정한다. 기존 아이템 등급 띠와 상세 패널의 표시 높이·하단 여백은 유지한다. SDF 윤곽·그림자 강도는 배율로 변경하지 않는다.

관련 authored Lua 회귀 7건, 버튼 스킨/역할·UI 재생성·등급/상세 구조 Node 검사 6건, 9분할 정책의 반복 저장·좌표/글꼴/자식/Scale 검사에 통과했다. Maker Refresh 후 build 로그 오류 0·경고 72를 확인했다. 여러 Play 요청 뒤에도 maker_get_context_keys는 Not in play mode였고 normal 로그는 0건이었다. 따라서 변경 후 실제 Navigate 경로, 엔진 클릭 범위 및 회색선의 육안 소실은 아직 검증하지 못했다. 실행 컨텍스트가 복구되면 OPEN_OPERATOR_COMMAND·OPEN_WAREHOUSE·OPEN_SHOP 완료와 SLICED_BUTTON_LAYOUT을 확인하고 엔진 WorldCorners 및 글꼴/자식 표시 크기를 비교해야 한다. 이전 아래의 buttonWholeImage=true 기록은 당시 Simple 적용 검증이며 현재 버튼 정책의 증거로 사용하지 않는다.

## 아이템 그리드 전용 등급 하단 띠 검증

최신 1픽셀 내림·중간 투명도 보정은 기본 모드에서도 검증했다. OPEN_WAREHOUSE·OPEN_SHOP 완료와 목록 채움 완료 뒤 `ITEMFRAME_SURFACE screen=WAREHOUSE visible=35 ... bottomInset=5 fainterMiddle=true sameFadeEnd=true`, 소모품 visible=8, 상세 `aligned=true y=-75.0 height=760.0 buttonWholeImage=true bottomPadding=16`, `ITEMFRAME_DONE reason=PASS checks=6 nativeOnly=false`를 확인했다. 아래 진한 구간·맨 위 완전 투명 행은 유지하고 17픽셀 띠의 중간 10번째 행 알파가 0.55 미만인지 실제 PixelGUIRenderer로 검사했다. 기본 모드 검증의 실행 오류는 0, 빌드 오류는 0(기존 경고 71)이다. 실제 사용·구매는 실행하지 않았다. 관련 Python 5개·UIBuilder 3개도 통과했다. 아래의 데이터 로드 오류와 nativeOnly 기록은 이전 보정 당시의 한계이며, 최신 창고·상점 표시 경로는 기본 모드로 다시 확인했다.

최신 미세 조정은 하단 여백을 6→5 UI 픽셀로 내려 위치를 1 UI 픽셀 내리고, 완전 투명의 끝 지점을 유지한 채 smoothstep 잔여 투명도를 제곱하여 중간 부분을 더 흐릿하게 한다. 이전 보정에서 아래 두 모서리에 반지름 6 UI 픽셀과 1픽셀 가장자리 투명도 보정을 적용한다. 소모품·재료·스킬석 상세는 왼쪽 StorageGridPanel의 세로 중심·높이를 따르며 현재 -75·760이다. 사용 버튼의 현재 정책은 위의 Sliced 유지·내부 높이 보정이며 패널 하단 16 UI 픽셀 여백을 유지한다.

둥근 모서리·상세 패널 보정 당시 Maker 검증은 `item_grade_frame_client.lua`의 `nativeOnly=true` 모드에서 진행했다. 등록된 OPEN_WAREHOUSE·OPEN_SHOP 완료 뒤 native 복제 가방 셀에 5등급·빈 셀·크기 변경을 적용하고 `ITEMFRAME_SURFACE screen=NATIVE_BAG ... roundedBottom=true lifted=true fadeUp=true lightenUp=true`, `ITEMFRAME_DETAIL_LAYOUT aligned=true y=-75.0 height=760.0 buttonWholeImage=true bottomPadding=16`, `ITEMFRAME_DONE reason=PASS checks=4 nativeOnly=true`를 확인했다. 실제 사용·구매·게임 상태 변경은 실행하지 않았다. 상세에는 표시용 DTO를 사용했으므로 실제 계정 아이템 로드와 구매 확인창을 검증한 결과가 아니다. 이 UI 검사 시작 뒤 새 실행 오류는 없고 빌드 오류는 0(기존 경고 71)이다. 별도 시작 과정에서는 고유스킬 카탈로그 검증 오류와 row 타입 오류·RPC_APPLICATION_EXCEPTION 때문에 계정 로드가 실패했다. 전체 정상 플레이는 이 오류를 해결한 뒤 기본 모드로 다시 확인해야 한다. 화면의 육안 픽셀 검사도 수행하지 않았다.

최신 관련 검사 10개(등급 렌더러 5·대원 없는 창고 상세 실제 presenter 1·UIBuilder 구조/공개 장비 레벨/상세 패널 3·시각 재생성 1)가 통과했다. 확장 owned_item_catalog_visibility_regression 전체 실행에서는 변경 범위 밖의 늦은 숙련 사용 응답 테스트가 새 HandleChildSkillMutationResult 포트 누락으로 실패했으며, 이를 관련 UI 통과 결과에 포함하지 않는다.

현재 등급 하단 띠는 창고·장비 선택·탐험 가방·마법 각인 장비/주문서 선택·우편 아이템 첨부의 4개 UI, 14개 그리드 원본 셀에만 구성한다. 상점 전체·상세·툴팁·장착 슬롯·보상 행·드래그·전투 드롭·구매 확인·이름 변경권 단일 표시는 제외한다. 셀 좌우에 2 UI 픽셀·아래쪽에 5 UI 픽셀 여백을 두고 높이의 약 15.33%를 정수 픽셀로 반올림한 수평 하단 띠를 슬롯 자체 PixelGUIRenderer로 그린다. 아래 ⅓은 등급색·알파 0.96, 위 ⅔는 smoothstep 잔여 투명도를 제곱한 감소와 최대 70% 밝게 보정하며 맨 위 행은 투명하다. 아래 두 모서리는 반지름 6 UI 픽셀과 1픽셀 투명도 보정으로 다듬으며, 위·좌우 테두리와 과거 다각형 윤곽은 사용하지 않는다. 2026-09-15 커밋 62b675e6의 그라데이션을 현재 사각형 셀에 적용했다. 캔버스는 UI 픽셀당 한 픽셀이고 축별 최대 크기는 256픽셀이며 같은 등급·크기는 다시 그리지 않는다. 원본 아이콘은 틴트하지 않고 테두리는 입력을 받지 않는다. 이전 LineGUIRenderer와 단일 아이콘 GradeSlot은 삭제했다.

수정 전 선 렌더러의 좌표·두께 로그는 실제 픽셀 가시성의 증거가 아니었다. 중첩 폴리곤 시도에서는 비활성 원본의 도형 자식이 런타임과 Maker 저장 결과에서 누락되는 것을 확인해, 자식이 필요 없는 직접 픽셀 렌더러로 교체했다. 잘못된 중간 클라이언트 픽스처 실행 오류는 캡처한 뒤 수정했고 최종 결과로 보고하지 않는다.

이전 직각 하단 그라데이션 버전 검증에서는 `tools/msw/fixtures/item_grade_frame_client.lua`를 client에서 실행했다. 등록된 OPEN_WAREHOUSE·OPEN_SHOP 전환 완료 및 해당 PROGRESSIVE_FILL_DONE을 확인한 뒤 `ITEMFRAME_SURFACE screen=WAREHOUSE visible=35 gridOnly=true bottomOnly=true rectangular=true fadeUp=true lightenUp=true`, `ITEMFRAME_BAG nativeRenderer=true palette=5 emptyCleared=true iconIndependent=true slotResize=true`, `ITEMFRAME_DETAILS gridOnly=true equipmentExcluded=true growthExcluded=true`, `ITEMFRAME_SHOP borderAbsent=true cards=6 entireShopExcluded=true`, `ITEMFRAME_CONFIRM borderAbsent=true purchaseSubmitted=false`, `ITEMFRAME_DONE reason=PASS checks=5`를 확인했다. 실제 PixelGUIRenderer.GetPixel로 하단 색상·위로 감소하는 투명도·밝기 증가·수평 행의 일정한 투명도를 검사하고, RectSize와 anchoredPosition으로 셀 하단에만 띠가 놓이는지 확인했다. 가방은 native 복제 셀을 검사 후 제거했으며 공개 장비 레벨 72종도 클라이언트에서 확인했다. 탐험 시작·아이템 사용·구매를 실행하지 않았다. 해당 실행 로그 오류와 Maker 빌드 오류는 0이었으며 기존 빌드 경고는 71개였다. 화면의 육안 픽셀 검사를 수행한 결과와 구분한다.

관련 Python 회귀 37개와 UIBuilder 구조·공개 장비 레벨 검사 2개가 통과했다. 직각 사각형 버전 변경 뒤 영향받는 등급·가방·우편 21개와 UIBuilder 2개를 재실행해 통과했고 시각 복구 재생성 검사도 통과했다. 최종 하단 그라데이션 변경 후 실제 등급 렌더러 5개 회귀·UIBuilder 2개·시각 복구 재생성 검사를 다시 통과했다. Maker 종료 후 UIBuilder로 원본 템플릿의 하단 띠 위치·높이를 다시 저장하고 구조 검사를 수행한다. 전체 시각 데이터 생성기의 기존 로케일 키 정렬 오류는 이 작업의 검증 통과로 포함하지 않는다.

> **이 문서는 `AGENTS.md`의 "PROJECT RULE — 런타임 UI 검증은 Navigate 경로로만" 절에서
> 분리된 원리·근거 부분이다.**
> `AGENTS.md`에는 **결론·액션명 목록·검증 규칙(R1~R5)·기본 스니펫이 그대로 남아 있다.**
> 현재 `Navigate`는 `UITransitionLogic`의 비동기 페이드를 거치므로, 화면 소유권 판정 시에는
> 아래 §0.1의 완료 대기 규칙까지 적용한다. 이 문서는 다음 경우에 읽는다:
>
> - `Navigate`를 썼는데도 화면이 기대대로 안 바뀔 때
> - `OpenExclusive` / `Route()` 내부 동작을 알아야 할 때
> - 화면 가림 현상의 범인을 지목해야 할 때
>
> 분리 사유: `AGENTS.md`가 Claude Code의 메모리 파일 40,000자 제한을 초과했다(44,519자).

---

## 2026-10-01 검은 화면·UI 전체 미표시 복구

### 증상과 확인된 범위

Maker의 Play (Preview)에 검은 배경과 기본 캐릭터만 보이고 로딩·본부 UI가 모두 표시되지 않았다.
`PROJECT_READY`, `COORDINATOR_READY`, `TRANSITION_DONE action=OPEN_PRODUCT_HOME` 및
`DE-LOADING END mode=STARTUP reason=DONE`은 정상적으로 기록됐다.
클라이언트의 `/ui`, `HeadquartersUI/ScreenRoot/Window`, `CommonBackgroundUI/Background`는
활성·가시 상태였고 관련 CanvasGroup의 alpha=1, UITransform의 크기·배율도 정상이었다.
**이 조건과 런타임 오류 0만으로 실제 화면 표시를 판정하면 안 된다.**

Maker 프로세스의 `Player.log`에는 아래 엔진 메시지가 반복됐다.

```text
Coroutine couldn't be started because the the game object 'MODCanvas(Clone)' is inactive!
MOD.Studio.EasyStudioMain:OnEditSceneAfterMapLoadedImpl(Boolean)
```

Play 재시작, Refresh, Reimport All, 월드 목록으로 나갔다가 다시 열기는 복구에 충분하지 않았다.
**MapleStory Worlds 앱 프로세스를 완전히 종료하고 재실행한 뒤 같은 로컬 프로젝트를 열자
로딩·본부·던전 선택 UI가 다시 표시됐다.** 프로젝트의 UI 표시 설정이나 게임 로직을 바꿔서
복구한 것은 아니다. 앱 세션에 남은 캔버스 상태 문제로 판단하지만, 그 상태를 최초로 만든
정확한 엔진 내부 원인·트리거는 확인하지 못했다. 영구 해결을 보장하는 코드 수정으로 기록하지 않는다.

`GameOption.json`의 `IsShowSceneViewPlayUI=false`는 복구 전후 그대로였다.
따라서 이 값이나 최근 BGM 변경을 이번 장애 원인으로 단정하지 않는다.
음악 재생 컴포넌트를 잠시 제외한 시험에서도 증상은 유지됐고, 원래 음악 구성은 복원했다.

### 재발 시 복구 순서

1. 현재 diff와 미저장 작업을 보존한다. UI 파일을 다시 생성하거나 전체 저장·초기화부터 하지 않는다.
2. Maker MCP로 build/normal 로그를 확인한다. 시작 준비 실패·런타임 오류가 있으면 해당 오류를 먼저 해결한다.
3. 등록된 `Navigate` 경로의 `TRANSITION_DONE`·`OWNER_INVARIANT_OK`, 시작 로딩 종료,
   실제 루트의 활성·가시·alpha·크기를 확인한다. 일부 UI가 다른 화면에 가려지는 문제는 기존 §0~§2를 따른다.
4. 상태는 정상인데 전체 UI가 보이지 않으면 Play (Preview)의 실제 화면과
   `%USERPROFILE%/AppData/LocalLow/nexon/MapleStory Worlds/Player.log`를 대조한다.
   `MODCanvas` 비활성 메시지는 진단 단서이며, 단독으로 원인을 확정하지 않는다.
5. 같은 증상이 유지되면 Play를 중지하고 미저장 작업을 보존한 뒤 **앱을 완전히 종료·재실행**한다.
   월드 재진입·Reimport All과 앱 프로세스 재시작을 구분한다. 같은 LocalWorkspace 경로를 사용한다.
6. MCP Play → 시작 로딩 완료 → 본부 → `OPEN_DUNGEON_EXPEDITION` → `OPEN_PRODUCT_HOME`을 확인한다.
   완료·소유권 로그와 실제 화면 표시를 함께 확인하고 build/normal 오류를 다시 읽는다.
   앱 재시작으로도 실패하면 복구 완료로 보고하지 말고 그 결과를 보존해 추가 진단한다.

### 예방·보고 규칙

- 전체 UI 미표시를 `DefaultShow`, `GroupType`, 카메라, 소리 문제로 추측해 일괄 수정하지 않는다.
- UI를 강제로 켜는 영구 우회 코드를 넣거나 DataStorage·캐시를 초기화하지 않는다.
- `maker_save`는 메모리의 UI를 다시 직렬화해 관계없는 파일의 숫자 표기·GroupOrder까지 바꿀 수 있다.
  진단용으로 무조건 호출하지 말고, 발생한 자동 변경은 작업 시작 diff와 비교해 분리한다.
- 오디오처럼 UI를 직접 수정하지 않은 작업도 시작 로딩·본부의 실제 표시를 확인한다.
  로그 검사만 끝난 경우에는 "화면 확인 완료"라고 보고하지 않는다.
- 이번 복구는 게임 규칙·화면 설계 변경이 아니므로 GDD·상태 머신의 기능 서술에는 영향이 없다.

검증 기록: 앱 재시작 뒤 로딩·본부·던전 선택의 실제 표시와 본부 복귀를 확인했다.
추가 Stop → Play에서도 본부 UI, `OWNER_INVARIANT_OK ... modalCount=1`,
`TRANSITION_DONE action=OPEN_PRODUCT_HOME`, `END mode=STARTUP reason=DONE`을 확인했다.
Maker build는 Error 0·Warning 52, 마지막 새 Play의 normal은 Error 0·Warning 1이었다.
새 앱 프로세스의 `Player.log`에서는 `MODCanvas` 메시지가 0건이었다.

## 0. 등록된 액션명 전체 (`UIScreenCoordinatorLogic.mlua`·`UIScreenRouteLogic.mlua`)

이 목록은 **스냅샷이다.** 권위는 코드에 있으므로, 불일치가 의심되면
`SupportRegisterScreenActionHandlers` / `SupportRegisterReplayActionHandlers` 및 위임받은 `UIScreenRouteLogic.Register`를 직접 읽는다.

`CLOSE_OVERLAY` · `OPEN_AUTO` · `OPEN_AUTO_CLAIM` · `OPEN_AUTO_REPLAY` · `OPEN_CHAMPIONS` · `OPEN_CHARACTER_META` · `OPEN_COMBAT_REPORT` · `OPEN_DIALOG` · `OPEN_DUNGEON_EXPEDITION` · `OPEN_EXPEDITION_PROFILE` · `OPEN_LEAGUE_ENTRY` · `OPEN_LEAGUE_MATCH_SETTLEMENT` · `OPEN_LEAGUE_STANDINGS_TRANSITION` · `OPEN_LEVEL_UP_SUMMARY` · `OPEN_LIFECYCLE` · `OPEN_LIVEOPS` · `OPEN_MAGIC_ENGRAVING` · `OPEN_MAILBOX` · `OPEN_MANAGEMENT` · `OPEN_MEMBER_DETAIL` · `OPEN_APPEARANCE` · `OPEN_MANAGEMENT_FOR_DISPATCH` · `OPEN_MANUAL` · `OPEN_MINIGAME_TEST` · `OPEN_OBJECTIVES` · `OPEN_OPERATIONS_ADMIN` · `OPEN_OPERATOR_COMMAND` · `OPEN_PRODUCT_HOME` · `OPEN_RETIREMENT` · `OPEN_REWARD_SUMMARY` · `OPEN_RULE_CODEX` · `OPEN_SCOUT` · `OPEN_SETTINGS` · `OPEN_SHOP` · `OPEN_SKILL_CHOICE` · `OPEN_TRANSFER_MARKET` · `RESUME_AUTO_REPLAY` · `RESUME_MANUAL` · `RETURN_DUNGEON_EXPEDITION` · `RETURN_MAGIC_ENGRAVING_PARENT` · `RETURN_SKILL_PARENT` · `SHOW_AUTO_SETTLEMENT` · `SHOW_BASE` · `SHOW_EXPEDITION_LEVEL_UP` · `SHOW_MANUAL_SETTLEMENT` · `START_AUTO_BATTLE_REPLAY` · `START_MANUAL_REPLAY` · `START_MINIGAME_TEST`

미등록 액션은 `DE-UI ROUTE_UNKNOWN` 경고만 남기고 조용히 무시된다.

문의 화면은 `OPEN_SUPPORT` → `MODAL/SUPPORT`, 운영 문의함은 `OPEN_SUPPORT_INBOX` → `MODAL/SUPPORT_INBOX`다. 완료 로그 후 `SupportInquiryUILogic.Wire`가 연결한 `Act("NOTICE"/"ATTACH"/"SUBMIT"/"ROW1"/"INSPECT")`를 사용한다. `INSPECT`는 `OPEN_OPERATIONS_ADMIN`으로 전환하고 서버 권한 확인 후 해당 문의 발신 계정의 읽기 전용 조회를 시작한다.

L 뒤로가기는 `UIScreenDismissLogic:Back()` 또는 실제 뒤로가기 버튼의 이벤트를 통해 요청한다. `UIScreenHistoryLogic`이 직전 방문을 선택하고 등록된 `RESTORE_L_HISTORY` 액션을 호출한다. 이 액션을 대기 중인 방문 없이 직접 호출하면 아무 화면도 열지 않는다. 검증은 `TRANSITION_DONE action=RESTORE_L_HISTORY`와 후속 `DE-UI HISTORY_RESTORED location=... depth=...`를 모두 확인한 뒤 선택 상태를 읽는다. 로딩 중에는 화면 소유권이 먼저 바뀌고 선택 복원이 나중에 끝날 수 있다.

### 0.1 비동기 전환 완료 뒤 소유권을 판정한다

현재 등록된 일반 Navigate 액션은 크기와 관계없이
`PREPARING → CROSS_FADING → IDLE` 순차 교체(`CROSS_FADE_BEGIN ... simultaneous=false duration=<초> gated=<bool>`)를 비동기로 거친다. 전환 중에는 이전 시각 루트가 추가로 활성화될 수 있으며 입력은 잠긴다. 완료 뒤 기존 활성 루트 개수 불변식으로 복귀한다. `gated=true`이면 새 화면의 읽기를 기다리는 `DE-UI FADE_GATE_HOLD`가 먼저 나오고, 준비 로그(예: `DISPATCH_RETURN_READY_BEFORE_FADE waited=<초>`) 또는 상한 초과 `FADE_GATE_CAPPED` 뒤에 교체가 진행된다. 정비·창고·상점은 보류하지 않는다(`gated=false`). 카드는 전환 완료 뒤 순차로 채워지므로, 카드 내용을 확인하려면 `TRANSITION_DONE` 다음의 `DE-UI PROGRESSIVE_FILL_DONE owner=<SHOP|MANAGEMENT_GALLERY|WAREHOUSE_EQUIPMENT|WAREHOUSE_STORAGE>`까지 기다린다. 정비 진입은 캐시 미리보기가 있으면 `DE-MAINT CACHED_PREVIEW ... deferred=true`가 route 중에 먼저 나오고, 정비의 Load 조회(`DE-OPT CLIENT_SNAPSHOT_CACHE_HIT|MISS`)는 `TRANSITION_DONE` 뒤에 나온다. 따라서
`Navigate()` 직후 같은 실행문에서 `CurrentLayer`/`CurrentScreen`을 찍으면 이전 화면을
관찰할 수 있다. 이는 진입 실패의 증거가 아니다.

표준 판정 순서는 다음과 같다.

1. `_UIScreenStateLogic:Navigate("<ACTION>", "<payloadJson>")`을 호출한다.
2. normal 로그에서 `DE-UI TRANSITION_DONE action=<ACTION> layer=<LAYER> screen=<SCREEN>`을 기다린다.
3. 필요하면 별도 실행으로 `_UITransitionStatusLogic:IsIdle()`을 확인한 뒤 `CHK layer=... screen=...`을 남긴다.

`OPEN_EXPEDITION_PROFILE`의 기대 소유권은 `MODAL/EXPEDITION_PROFILE`이며, 진입 증거는
`DE-UI TRANSITION_DONE action=OPEN_EXPEDITION_PROFILE layer=MODAL screen=EXPEDITION_PROFILE`
뒤에 오는 `DE-PROFILE UI_RENDERED options=13 ...`다. 화면 안에서 마크를 고르는 조작은
`SelectSlot(index)` 직접 호출이 버튼 클릭과 동등하다 — `WireSlot`이 그 메서드를 그대로 감싸
연결하기 때문이며, 이 근거를 확인하지 않은 다른 메서드는 직접 호출하지 않는다.

마법각인 진입 액션은 `OPEN_MAGIC_ENGRAVING`, 복귀는 `RETURN_MAGIC_ENGRAVING_PARENT`다. 진입 payload는 선택적으로 `parentScreen`, `selectedItemId`, `selectedCharacterId`, `itemId`를 받는다. 기대 소유권은 `MODAL/MAGIC_ENGRAVING`이며, 전환 완료 뒤 요청 세션의 대기가 끝나고 Snapshot이 채워졌는지 별도로 확인한다.

현재 추가된 읽기 전용 모달 액션은 `OPEN_COMBAT_REPORT`(기대 `MODAL/COMBAT_REPORT`)와 `OPEN_RULE_CODEX`(기대 `MODAL/RULE_CODEX`)다. 전투 리포트는 먼저 `CombatReportProjectorLogic:Capture()`에 유효한 서버 결과가 있어야 열리며, 도감 payload는 `topicKey` 또는 `contextKey`와 선택적 `returnAction`을 JSON으로 전달한다. 수동 탐험 맵의 [도움말]은 2026-10-02부터 도감이 아니라 화면 소유권을 바꾸지 않는 도움말 오버레이(`_HelpOverlayLogic:Toggle()`, 버튼 핸들러와 동일)를 연다. 오버레이·첫 진입 카드는 Navigate 액션이 아니므로 `DE-HELP OVERLAY_OPEN`·`DE-INTRO OPEN` 로그로 확인한다. 두 화면도 `Open()` 직접 호출은 가시성 검증으로 인정하지 않는다.
4. 같은 normal 로그에서 `TRANSITION_ROUTE_FAILED`, `TRANSITION_RECOVER`, runtime error가 없는지 함께 확인한다.

`DE-UI TRANSITION_DONE`은 전환 종료와 화면 소유권을 한 로그에서 증명하므로 현재의 기본
증거다. 타이머 시간을 임의로 가정해 즉시 판정하지 않는다.

`OPEN_CHARACTER_SKILLS`는 등록된 자식 팝업 액션이다. `UITransitionLogic.Request`는 전환 상태가 `IDLE`일 때 이를 즉시 전달하고 부모 화면 소유권을 유지하므로 이 액션 자체의 `TRANSITION_DONE`은 출력하지 않는다. 먼저 `OPEN_MANAGEMENT` 또는 대원 상세의 전환 완료·소유권을 확인한 뒤 `Navigate("OPEN_CHARACTER_SKILLS", JSONEncode({characterId=id}))`로 진입한다. 후속 `SKILL_LOADOUT_OPEN ... parent=...`과 별도 실행에서 `SkillLoadoutUILogic.IsOpen`, `Character`, `Candidates`를 확인한다. 부모 소유권이 바뀌거나 스냅샷 로드가 끝나지 않았다면 보유 목록 검증으로 인정하지 않는다. 팝업 `OpenRoute()`를 직접 호출하는 것은 표준 경로가 아니다.

최초 실행·확정 탐험 출발은 `IllustratedLoadingLogic`이 별도 오버레이를 소유한다. 이 경우 `TRANSITION_DONE`뿐 아니라 `DE-LOADING REVEAL`과 `END reason=DONE`도 확인한다. 수동/자동 출발의 `visibleSeconds`는 4 이상이어야 한다. `ASSETS ready=true`와 콘텐츠 완료를 함께 확인하며, `UITransitionStatusLogic:IsIdle()`은 일러스트 대기도 포함한다.

### 0.2 활성 모달 개수 불변식을 함께 확인한다

`UIScreenStateLogic`은 `GetModalRootMap()`의 중복 제거된 실제 엔티티 상태를 세어 다음
로그를 남긴다.

- 기본 화면: `DE-UI OWNER_INVARIANT_OK layer=BASE ... modalCount=0`
- 독립 모달: `DE-UI OWNER_INVARIANT_OK layer=MODAL ... modalCount=1`
- 본부 위 화면(본부에서 연 스카우트·우편함·임무·이벤트·설정·원정대 프로필·정비하기·대원 상세·외형·창고·상점): 입력이 막힌 본부가 아래에 남으므로 `modalCount=2`

고정 문자열이 아니라 `CountEnabledModalRoots()`의 실측값이다. 기대값과 다르면
`DE-UI OWNER_INVARIANT_FAIL`이, 등록 경로를 찾지 못하면 `DE-UI ROOT_MISSING`이 출력된다.
따라서 전환 시험은 `TRANSITION_DONE`뿐 아니라 `OWNER_INVARIANT_OK`도 긍정 증거로 남기고,
두 경고가 없는지 함께 확인한다.

## 1. 왜 `Open()` 직접 호출이 화면을 안 바꾸나

실제 버튼 핸들러는 `Open()`을 부르지 않는다. `Navigate`를 부른다
(`HeadquartersLifecycleSupportLogic.mlua:75`, 본부 컨텍스트 경유). 본부 루트는 미리 끄지 않고
전환이 퇴장시킨다:

```lua
_UIScreenStateLogic:Navigate("OPEN_MANAGEMENT", "")
```

이게 이벤트 버스 → `UIScreenCoordinatorLogic:Route()`를 타고 **두 줄**을 실행한다
(`UIScreenCoordinatorLogic.mlua:30`):

```lua
_UIScreenStateLogic:OpenExclusive("MANAGEMENT")   -- 화면 소유권 이전
_ExpeditionMaintenanceUILogic:Open()              -- 뷰 내용 구성
```

`Open()`만 부르면 아랫줄만 실행된다. `OpenExclusive`가 하는 일이 빠진다:

- **`HideModalRoots()`** — `UIScreenStateLogic:GetModalRootMap()`에 등록된 다른 모달 루트를 전부 끄기 ← **이게 결정적**
- `HideLegacyControls()`
- `HomeScreen` / `NodeScreen` / `ResultScreen` 끄기
- `Backdrop` 끄기
- `CurrentLayer = "MODAL"` / `CurrentScreen` 갱신 + `PublishStateChanged()`

즉 `Open()`은 `ScreenRoot.Enable = true`를 실제로 실행해 **대상 UI를 켜기는 하지만**,
직전 화면의 모달 루트가 그대로 켜진 채 위를 덮는다. 로그만 보고 "열렸다"고
판정하면 반드시 이 함정에 빠진다.

기본 화면으로 강제 복귀하는 `ForceBase(screen)`도 같은 소유권 정리 규칙을 따릅니다.
현재 구현은 `ShowBase(screen)` 전에 `HideModalRoots()`와 `HideLegacyControls()`를 호출하므로,
직전 모달이 전투·노드 등 기본 화면 위에 남아 가리는 상태를 허용하지 않습니다.

## 2. 실측 데이터 (2026-08-02, 동일 세션 통제 비교)

상태: 메인(`HeadquartersUI`) 표시 중 → 정비 UI 진입 시도.

| 측정값 | `Open()` 직접 | `Navigate` |
|---|---|---|
| `CurrentScreen` | `PRODUCT_HOME` (안 바뀜) | **`MANAGEMENT`** |
| `HeadquartersUI/ScreenRoot` | **`true` — 안 꺼짐** | `false` |
| `ExpeditionMaintenanceUI/ScreenRoot` | `true` | `true` |
| `Backdrop` | `false` | `false` |
| 실제 화면 | 메인만 보임 | **정비 UI 보임** |
| `DE-MAINT SUPPORT_RENDER` 등 렌더 로그 | **정상 출력** | 정상 출력 |

두 시험의 차이는 `OpenExclusive()` 호출 여부 하나뿐이다.

**주의 — 범인은 `Backdrop`이 아니다.** 두 경우 모두 `backdrop=false`였다.
실제로 가린 것은 `HideModalRoots()`가 끄는 **직전 모달 루트**다. 코드만 읽고
`Backdrop` 주석("draws above independent modal UI groups")을 범인으로 단정했다가
실측에서 틀린 사례가 있다. 렌더 로그는 두 경우 모두 정상이므로 **렌더 로그는
화면 가시성의 증거가 될 수 없다.**

또한 `Route()`는 `ResetConflictingUiSession()`으로 이전 화면 세션을 정리한다.
`Open()` 직접 호출은 이것도 건너뛰므로 **이전 화면 세션이 살아남아** 뒤이은 검증이
오염된다.

## 3. 배경 — 이 규칙이 생긴 사건

2026-08-02 세션. 에이전트가 `Open()`을 직접 호출해 "정비 UI를 열고 장비탭을
확인했다"고 보고했으나, 사용자 모니터와 에이전트 스크린샷 **양쪽 모두 메인 화면만**
보였다. 로그는 진짜였고 화면 묘사는 창작이었다.

이 사건이 `AGENTS.md`에 남아 있는 검증 규칙 R1~R5의 근거다. 특히:

- **R1** (`execute_script`의 ok는 성공이 아니다) — 로그를 봐야 안다
- **R2** (화면 소유권을 로그로 증명) — `CurrentLayer` / `CurrentScreen` 확인
- **R3** (스크린샷으로 화면 내용을 판정하지 않는다) — 축소되어 판독 불가
- **R5** (서술 무결성) — 확인 못 한 것은 "확인하지 못했다"고 쓴다

## 2026-09-29 UI 축소·로케일 삭제 커밋 추가 점검

대상은 `eb6e3b34`(엔티티 축소)와 `05ccfcf8`(로케일 정리)이며 각각 부모 커밋 및 당시 작업본을 비교했다. 전자는 7개 `.ui`에서 엔티티 1,100개를 삭제했다. 반복 셀의 템플릿 전환도 포함되므로 삭제 수를 결함 수로 해석하지 않는다. 기존 엔티티의 위치·크기·displayOrder 변경은 없었으며, 삭제·템플릿 전환과 런타임 배치가 주요 점검 대상이다. 앞서 복구한 본부 리그·임무 아이콘·임무 문구 13개는 아래 추가 발견에서 제외한다. 표는 복구 전 발견이며 후속 복구 상태는 아래에 구분한다.

| 추가 발견 | 근거 / 현재 상태 |
|---|---|
| 화살 회피의 플레이어·공격 예고가 보이지 않음 | `patch_manual_exploration_entity_budget.cjs`가 Player 자식 7개와 Telegraph1..6의 Lane/Warning을 삭제했다. Maker의 `OPEN_MINIGAME_TEST` → ARROW_DODGE 선택·미리보기 → `START_MINIGAME_TEST` 완료 후 Player는 자식 0·spriteAlpha=0, Telegraph1은 자식 0·렌더러 없음으로 확인했다. |
| 쇠창살 드래그 커서가 보이지 않음 | DragCursor/Halo·Core 삭제. 같은 런타임에서 DragCursor는 자식 0·spriteAlpha=0이다. 쇠창살 게임을 실제 조작한 결과와는 구분한다. |
| 미니게임 안내·표현 손실 | InputHint 엔티티가 없어 Controller의 SetLabel이 무시된다(Maker exists=false). 활성 안내·범례·단계 제목도 삭제됐고 화살촉/깃·채광 결정 그림도 빠졌다. 채광은 Rock과 Crack1..4가 남아 있으므로 광석 전체가 없다고 표현하지 않는다. |
| 상점 등급 띠 축소 | `patch_shop_entity_budget.cjs`가 7개 GradeFrame의 Shade2..12를 삭제했다. 상품 카드 Shade1은 약 1.39 UI 단위 높이의 첫 조각뿐이다. `ItemGradePresentationLogic.ApplyStripe`는 여전히 12개 띠의 색·투명도를 갱신하며 빠진 띠를 재생성하지 않는다. |
| 본부 내비게이션 아이콘 추가 삭제 | AdminButton·MiniGameTestButton·SkillShowcaseButton·LeagueStartButton의 ThemeIcon이 현재도 없다. 같은 축소 빌더가 다시 삭제한다. |
| 동적 로케일 55개 추가 누락 | `ui.manual.journal.*` 36개, `ui.minigame.test.*` 16개, `ui.runhistory.001..003` 3개. 각 Copy 메서드는 접두사와 인자를 결합한다. Maker에서 화살 설명·민첩 라벨·성공 기준 미리보기와 journal.title/trace.recent·runhistory.001이 키 자체로 반환됨을 확인했다. 한국어·영어 모두 원본 행 복구 대상이다. |

구분한 변경: 탐험 출발 몬스터 아이콘은 부모 renderer에 직접 그리는 대체 경로가 있다. 출발 대원 분석의 6개 막대는 삭제되고 행 안의 수치 텍스트로 바뀌어 시각적 정보량이 줄었다. 운영 행의 임시 -72/76 배치는 `PlaceGrid`가 82/70 또는 180/70으로 다시 배치한다. 전투 셀·HP·배우는 런타임 풀과 표시 순서 보정이 있고, 스킬 선택 레이더는 Polygon/Line 렌더러로 대체되어 있어 삭제만으로 소실로 판정하지 않았다. 이들 모든 콘텐츠·해상도 조합을 실행 검증한 것은 아니다.

### 후속 복구 적용 및 검증

사용자의 전체 복구 요청으로 삭제된 시각 요소 373개를 UIBuilder로 복원했다(미니게임 265, 상점 77, 본부 13, 출발 능력치 18). 기존 UUID·후속 기능 수정은 보존하고 누락 경로만 재생성했다. 미니게임·상점 축소 빌더는 시각 요소를 삭제하지 않으며, 본부 아이콘·장식과 출발 능력치 Value/Bar도 보존한다. `RenderSquadPower`는 독립 수치와 6개 막대 비율을 다시 갱신한다. 번역 55개는 삭제 전 KO/EN 원문으로 복원했고, 복구한 미니게임 안내 16개에는 `ui.minigame.visual.*`를 연결했다.

- `ui_visual_recovery.test.cjs`: 네 빌더 재적용·미니게임 재생성·배경/전경 순서·12단 등급 띠·아이콘·능력치 자식·번역 71개 PASS.
- `dispatch_stat_bar_regression.py`: 실제 RenderSquadPower의 실전 능력치 합계·수치·막대 비율·빈 편성 초기화 PASS. 본부 리그 회귀 2개도 PASS.
- Maker: 빌드 오류 0(경고 48). 등록된 Navigate → 실제 테스트 메뉴 SelectKind/RequestPreview → START_MINIGAME_TEST 경로에서 화살 회피·쇠창살·채광의 `RECOVERY_GAME ... failures=0`, 자물쇠의 `RECOVERY LOCK tip=true legend=true text=정밀 성공`을 확인했다. 화살/쇠창살 배경보다 플레이어/커서가 앞에 있고, 공통 입력 안내도 활성화되어 한국어로 표시됐다. 게임을 끝까지 조작해 점수·보상을 검증한 것은 아니다.
- 미완료 실행 검증: 상점 상품·확인창 등급 띠와 출발 편성의 실제 화면은 Play가 반복 종료되어 종합 완료 로그를 확보하지 못했다. 로컬 구조·렌더 메서드 검사와 실제 Maker 화면 확인을 구분한다. 다른 Maker 작업과 겹치지 않을 때 `tools/msw/fixtures/ui_visual_recovery_client.lua`를 client에 실행하고 `maker_logs(kind="normal")`에서 `RECOVERY_ALL_DONE failures=0` 및 화면 소유권·오류를 확인한다. 이 픽스처는 구매·편성 확정·탐험 출발을 하지 않는다.

일회성 비교 결과·수정 전 UI 스냅샷·조사 스크립트는 시스템 임시 폴더에 두었다. 재사용할 회귀 테스트와 Maker 입력만 `tools/msw/tests/` 및 `tools/msw/fixtures/`에 보관한다.

## 치료소·미니게임 진입과 종료 확인 (2026-09-14)

| 목적 | Navigate 액션 | 완료 후 소유권 |
|---|---|---|
| 치료소 | OPEN_LIFECYCLE | MODAL/LIFECYCLE (기존 화면 키 유지, OpenMode=ALL) |
| 스카우트 | OPEN_SCOUT | MODAL/SCOUT (OpenMode=SCOUT) |
| 미니게임 설정 | OPEN_MINIGAME_TEST | MODAL/MINIGAME_TEST (Maker 전용) |
| 미니게임 실행 | START_MINIGAME_TEST | MODAL/MINIGAME_TEST_RUN (유효 미리보기 필요) |

치료소의 슬롯 선택·업그레이드·취소 팝업은 FacilityManagementUI 내부 FacilityDialog이며 별도 Navigate 액션이 없다. FacilityClinicUILogic.Bind가 연결한 SlotAction·OpenUpgrade·CancelSlot·Confirm 경로를 확인한 뒤 내부 조작을 수행한다. X·바깥·ESC로 이 팝업을 닫아도 치료소 또는 스카우트 소유권은 유지된다. 소유권 로그와 실제 대원·작업·재료 상태를 각각 확인한다.

### 탐험 기록 버튼 검증

`OPEN_DUNGEON_EXPEDITION` 전환 완료 후 `ExpeditionDispatchUI/ScreenRoot/Window/HistoryButton`의 ButtonClickEvent를 전달한다. `OPEN_RUN_HISTORY` 전환 완료 및 `CurrentScreen=PRODUCT_HOME`, `CurrentProductSection=REPORT`를 확인하고 GetRunHistory 응답 후 내용 상태를 확인한다. 메인 HOME에는 기존 HistoryButton 엔티티가 없다.

- OPEN_WAREHOUSE: MANAGEMENT 소유권으로 통합 창고(EQUIPMENT/GROWTH_ITEMS)를 연다. WarehousePresentationLogic.SelectCategory는 6개 분류 버튼과 동일한 내부 조작 경로다. OPEN_MANAGEMENT는 CHARACTER로 복귀한다.


### 정비 상세 경로 (2026-09-15)

`Navigate("OPEN_MEMBER_DETAIL", JSONEncode({characterId=id, tab="OVERVIEW"}))`는 `MODAL/MEMBER_DETAIL`, `Navigate("OPEN_APPEARANCE", id)`는 `MODAL/APPEARANCE` 완료 로그를 기다린다. 기존 `OPEN_CHARACTER_META`의 완료 화면도 이제 `MEMBER_DETAIL`(기록 탭)이다. 갤러리 `SelectTab("INSTRUCTOR")`, 상세 `SelectDetailTab`, 외모 부위 버튼은 등록된 실제 콜백을 확인한 뒤 사용한다. 외모 저장·교관 배정·장비 분해의 서버 명령은 레이아웃 확인만을 위해 실행하지 않는다.

#### 2026-09-15 입력·목록·복귀 회귀 검증

**검증 범위 정정**: 아래 최초 검증의 ButtonClickEvent 전달은 콜백 검증이며 물리 클릭·입력 가림 해결의 증거가 아니다. `FINAL_TAB_*`도 콜백이 끝난 상태만 관찰했으므로 중간 프레임의 구 패널 노출·검은 깜빡임을 배제하지 못했다.

**후속 계층 수정 검증**:

- `OPEN_MANAGEMENT` 완료 전 `DE-MAINT STAGED detail=false legacyRail=false gallery=true`가 남는다. `EntityEnabledInHierarchyChangedEvent`를 연결한 뒤 진입·캐릭터/교관 왕복을 관찰했으며 구 CharacterRail·InstructorTab이 활성화되는 이벤트는 없었다.
- 상세 GROWTH/RECORD/OVERVIEW를 두 차례 순환했다. 모든 `VERIFY_DETAIL`에서 `dimOrderStable=true gallery=true appearanceRoot=false`였고, 전환 중 Gallery/DetailDim을 끄는 활성화 이벤트도 없었다.
- 외모의 구 Left/Center/Right는 비활성, 새 AvatarPreview의 부모는 AppearanceLayout이며 활성 상태였다. 10개 부위 버튼의 활성·Button.Enable·RaycastTarget을 확인했고, 활성 AppearanceLayout 하위의 비버튼 스프라이트 중 입력을 차단하는 것은 `VERIFY_DECORATIVE_BLOCKERS=0`이었다.
- 외모 → 상세 → 갤러리는 `RESTORE_L_HISTORY` 완료와 `HISTORY_RESTORED`로 확인했다. 뒤로가기 버튼 순서 보정 후 새 실행에서도 `FINAL_APPEARANCE backAbove=true oldLeft=false oldCenter=false oldRight=false`, FACE 페이지 응답과 완료 로그를 확인했다.
- Maker 빌드 오류 0(경고 16), 후속 실행 로그 오류 0. 스크린샷은 화면 전체 구성과 가림 확인에 사용했다. 실제 마우스 클릭의 입력 전달은 Maker 도구 제약으로 검증하지 못했으며 콜백·컴포넌트 상태 확인과 구분한다.

- 부위 버튼 `Part0..9` → `SelectCategory`, 카드 `Cards/Card1..12` → `SelectOption`, 좌우 버튼 → `ChangePage` 연결을 확인하고 ButtonClickEvent로 검증했다. 10개 부위 모두 활성 버튼과 일치하는 서버 페이지 응답을 확인했다.
- `FINAL_PAGE_UNCHANGED true`: 페이지 이동은 선택 외모를 변경하지 않았다. 얼굴 카드 선택은 요청/서버 계산/미리보기 적용 모두 인덱스 14로 일치했다.
- 전체 초기화 직후 이전 미리보기 응답은 `APPEARANCE_PREVIEW_DROPPED`로 무시됐으며 저장된 헤어 인덱스·실제 CostumeManager RUID가 일치했다.
- 갤러리 → 외모 변경 → 취소는 MANAGEMENT로, 상세 RECORD → 외모 변경 → 취소는 MEMBER_DETAIL/RECORD로, 이후 뒤로가기는 MANAGEMENT로 복원됐다. `TRANSITION_DONE`과 `HISTORY_RESTORED`를 함께 확인했다.
- 캐릭터/교관 버튼 왕복 시 `FINAL_TAB_I legacy=false`, `FINAL_TAB_C legacy=false portraits=12`를 두 차례 확인했다. 갱신할 필요 없는 GridView Refresh와 아바타 재적용을 제거했다.
- 최종 Maker 빌드 오류 0, 기존 경고 16; 초기화한 실행 로그의 오류 0. 외모 카드 화면·갤러리 스크린샷을 확인했다. 변경권 사용·구매·교관 배정의 저장 거래는 실행하지 않았다.
- 코드 리뷰에서 클릭 가림, 가상화 셀 재사용, 복귀 상태, 요청 소유권·정수 경계·페이지 상한·늦은 응답·캐시 무효화·초기화 취소를 점검했다. `audit_security_hardening.cjs`의 신규 페이지 RPC 항목은 해결됐지만 기존 `Exploration/Testing/MiniGameTestUILogic.Calculate`의 RPC 정책 및 전체 RPC 수 불일치 때문에 전역 검사는 실패 상태다.

### 외형 변경의 추가 복구·방문 기록 검증

완료가 확인된 외형 거래의 Snapshot 재조회는 다른 방문에서 복원한 초안을 보존한다. 현재 모습 비교 중에는 저장 외형만 갱신하며, 변경 후로 돌아오면 편집 초안을 다시 확인할 수 있다. 날개 방문 기록은 `wingCosmeticId`로 새 보유 목록의 위치를 찾고 미보유 ID는 `NONE`으로 복원한다. 기존 ID 없는 방문 기록은 과거 인덱스 호환을 유지한다.

관련 로컬 회귀 59개가 통과했다. Maker에서는 등록된 Navigate와 버튼 콜백으로 `APFIX_HISTORY_WING stableId=true currentComparison=true`, `APFIX_DONE reason=PASS` 및 해당 실행 로그 오류 0을 확인했다. 별도 Maker 전용 `RivalLoadoutFixtureLogic` 자동 진단이 반복적으로 10초 제한에 걸려 외형 확인 시에만 자동 예약을 건너뛰었고, 검증 직후 임시 코드를 제거·Refresh했다. 원복 후 빌드 오류 0, 경고 55였다. 실제 Maker 구매·변경권 차감이나 라이벌 진단의 정상 완료를 검증한 결과는 아니다. 거래 복구와 목록 순서 변경·날개 소유 제거는 작성된 메서드를 실행하는 로컬 회귀로 확인했다.

추가 프리셋 경계 검증에서는 로컬 회귀 62개가 통과했다. 최신 슬롯 응답에서 소스 revision·존재·사용 가능 상태가 무효해지면 이전 미리보기와 로딩을 취소하고 구매·적용을 차단한다. 소스 슬롯 덮어쓰기 응답 시간 초과도 이전 미리보기를 확정에 사용하지 못하게 한다. 정상 슬롯 저장·변경 없는 소스·소스 없는 일반 편집은 유지하며 시간 초과 뒤 서버 재검증으로 복구한다. Maker에서 저장 충돌 응답을 클라이언트 이벤트로 주입하여 `APFIX_PRESET_CONFLICT guarded=true noPaidRequest=true` 및 미리보기 복구 후 `APFIX_DONE reason=PASS`, 해당 최종 실행 로그 오류 0·변경권 수량 유지·빌드 오류 0(경고 54)을 확인했다. 실제 구매나 서버 프리셋 저장 거래를 실행한 검증은 아니다. 이 추가 실행에서는 개발용 진단 소스를 임시 변경하지 않았다.

### 레거시 독립 소대 편성 제거 검증 (2026-09-29)

- `SquadScreen` 하위 78개 엔티티와 전용 presenter·진입 함수·액션·방문 기록 등록을 제거했다. 현재 편성은 `OPEN_DUNGEON_EXPEDITION`의 대원 선택 단계를 사용한다.
- Maker에서 `rootAbsent=true`, `actionAbsent=true`, `directOpenAbsent=true`, `retiredPresenterAbsent=true`를 확인했다. 옛 액션은 `ROUTE_UNKNOWN`, `SHOW_BASE`에 옛 화면 키를 넘기는 우회 호출은 `BASE_SCREEN_UNKNOWN`으로 거부됐으며 `MODAL/PRODUCT_HOME`, `homeEnabled=true`, `modalCount=1`이 유지됐다.
- 현행 탐험 화면은 `TRANSITION_DONE action=OPEN_DUNGEON_EXPEDITION layer=MODAL screen=DUNGEON_EXPEDITION` 및 `ENTRY step=DUNGEON`으로 확인했다. 회귀 테스트 `dispatch_entry_boundary_regression.py` 3건 통과, Maker 빌드 오류 0·경고 48, 해당 최종 실행 로그 오류 0.
- 전체 `audit_ui_motion_input.cjs`는 별도 `PartyStatusHudUI`의 입력 차단 8건 때문에 실패 상태다. 삭제 대상 UI의 검사 실패는 없다.

### 정비·던전 선택 배치 보정 검증

OPEN_MANAGEMENT 완료 후 탭 TouchArea와 필터의 월드 좌표 간격은 12.2505로 양수였다. OPEN_DUNGEON_EXPEDITION 완료 후 안내문과 첫 행 간격은 45.5719로 양수, 일반 행은 이름과 지형·권장 전투력만 표시했다. MUTATION 선택에서 비개방 1·2·5번은 Button.Enable=false, 비개방 요일만 표시, 이름 빈 문자열·요약 비활성, SelectDungeon 호출 뒤 선택 불변이었다. 회색 표면 RUID는 d3c485285afd4d8b9b2c0cbbfd8bd88c였다. 개방 DUN_MUT_SNOW 선택 후 난이도 편집은 active=true·inside=true, 설명과의 간격 8.8204였다. 설명의 엔진 계산 높이 98.13이 확보한 108 안에 들어가 fits=true를 확인했다. 최종 Maker 빌드 오류 0(경고 48), 해당 새 실행 로그 오류 0. 물리 마우스 입력과 스크린샷 육안 검사는 수행하지 않았다. dispatch_closed_day_regression.py는 비개방/개방/일반 행 재사용·클릭 거부·초기 nil 목록을 검증한다.
