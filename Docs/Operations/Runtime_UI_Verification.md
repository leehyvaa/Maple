# 런타임 UI 검증 — 원리와 실측 근거 (DungeonExplorers 전용)

## 던전 내부 최적화 4건 — Maker 검증 (2026-10-13)

map01의 한 Play 회차에서 새 스냅샷·리플레이 sequence 인덱스·상태창 갱신 분리·지도 투영을 검증했다. 빌드 Error/Warning=0(Info 1,363), 관련 호스트 회귀 166개와 구조 계약 검사를 통과했다. 분리 Run의 배치 정지, 던전 10틱→일반/히든 보스 각각 200단계, 객체 참조를 보존하는 복원과 지도 공개 범위를 확인했다.

UI는 `START_MANUAL_REPLAY`의 `TRANSITION_DONE layer=BASE screen=NODE`를 확인한 뒤 검사했다. 17:55:29 `OPT_CLIENT_BATCH`는 INSPECTION 20개의 최종 공격력 56·pending=false·인덱스 재사용·중복 추가 0·충돌 직후 MP 갱신을 기록했다. 17:55:30 정지 1초 동안 tick=591/쿨타임 0.975 유지, 2배속 재개 뒤 tick=606/0.625와 효과·툴팁 만료를 native 필드로 확인했다. 스크린샷 판독은 하지 않았다. 17:56:45 인덱스·미처리 갱신 해제와 원래 UI 상태 복원, HOME 전환 완료를 확인하고 서버 fixture를 해제한 뒤 편집 모드로 종료했다.

최초 UI probe는 시작 cue 시각 때문에 재생이 이미 종료된 상태에서 assert 1건이 실패했다. 입력에 1틱 cue를 추가해 같은 Play에서 재검사했으며, 17:54:57 이후 정리·Stop까지 runtime Error/Warning=0이다. 이전 시작 smoke 시간 경고와 구형 외형 fixture 경고는 별도 기록했다. 변경된 저장 스키마·키·영수증·DB 경로는 없다. [구체 변경·할당 수·검증 한계와 원본 위치](Maker_Runtime_Performance.md#141-네-항목-적용검증-2026-10-13)에 정리했다.

## 챔피언십·원정대리그 플레이오프·이적시장 — 세션 최종 Maker 검증 (2026-10-09)

2026-10-08 코드 검토 수정분을 map01(`bdadf19a-cc27-4a45-99c6-7a439c858a1b`)에서 Refresh 후 Play로 검증했다. `STARTUP_CONTENT_OK datasets=203`과 실제 `Navigate`의 전환 완료·화면 소유권을 확인했다. 최종 빌드 Error 0 / Warning 0이며, 02:40:08~02:42:43 재검사 구간의 normal Error 0이다. Warning 2건은 이적시장 응답 유실을 주입해 발생시킨 `REQUEST_TIMEOUT recovery=read-only`다. 시작 단계의 기존 `STARTUP_SMOKE_WARN`은 별도 성능 지표이며 FPS 검증으로 해석하지 않는다.

- 챔피언십: 실제 `GetSeason` RPC와 경계 시점 재조회 완료를 확인했다. 현재 네이티브 버튼에 분리된 표시 DTO를 적용해 대기 중 재참가·제출 완료 후 재제출·응답 대기 중 중복 요청을 차단했다. 저장된 등록 명단의 예비 대원 VC4와 부상 대원 VC1의 교체가 확인됐고, 관찰 타이머·원래 표시 상태를 복구했다. `SESSION_CHAMPIONS_UI_PASS`, `SESSION_CHAMPIONS_BOUNDARY_PASS`, `SESSION_CHAMPIONS_READBACK_PASS`가 근거다.
- 이적시장: 실제 조회 RPC가 매물 5개를 반환했다. 비정상 숫자·상한 초과 입력, 재선택으로 처리 중 입찰을 다시 여는 경로를 차단했다. 가짜 대기 요청의 응답 유실 후 실제 조회로 복구하고 매물 ID·입력값·상세 스크롤을 유지했다. 자기 매물·상한 도달 차단과 번역된 정책 문구도 확인했다. `SESSION_MARKET_CONTROLS_PASS`, `SESSION_MARKET_RECOVERY_PASS`가 근거다.
- 서버 분리 사본: 실제 시장 도메인으로 자기 매물 거절·동일 입찰자 차액·상위 입찰 환불·마감 거절·낙찰 권리를 확인하고 원본 Maker 시장 상태 불변을 검사했다. 플레이오프 구형 정산의 저장 승점 6은 보존하면서 공개 승점은 0으로 투영했고, 구형 문자열 커서·잘못된 커서·완료 전이를 확인했다. 챔피언십 공개 DTO의 서버 시각과 동결 명단 9명도 확인했다. `SESSION_SERVER_PASS ... storageWrites=0`의 범위다.
- 플레이오프 화면: `OPEN_LEAGUE_MATCH_SETTLEMENT`로 진입해 두 행과 요약의 정규 승점을 숨기고 정규리그 분기에서는 다시 표시함을 확인했다. `OPEN_LEAGUE_STANDINGS_TRANSITION` 이후 점수 100·50, 진행 1/2, 순위 이동 애니메이션 DONE, 다음 버튼 활성화를 확인했다. 표시용 정산 사본이며 실제 정산 ACK나 승급 보상을 실행하지 않았다.

초기 검증 스크립트의 네이티브 스크롤 설정 직후 비교와 `FinalizeListing` 인자 오류를 보정했다. 합성 챔피언십 DTO를 검사하는 동안 자동 조회가 이를 덮어쓰는 간섭은 관찰 타이머를 잠시 멈추고 원복해 분리했다. 초기 실패는 원본 로그에 남겼고, 보정된 검사들을 다시 실행한 위 최종 구간과 구분한다. 게임 런타임 코드는 추가 수정하지 않았다. 임시 표시·요청 상태를 정리하고 `SESSION_FINAL_COMPLETE home=true`와 홈 전환 완료 후 Stop했다.

원본 로그·실행 스크립트: 시스템 임시 폴더 `C:/Users/k05n1/AppData/Local/Temp/de-session-final-lVUvAG/`의 `final-normal.json`, `final-build.json`, `boot-normal.json`, `pre-clean-normal.json`, `initial-normal.json` 및 Lua 파일. 운영 DB 초기화·계정 재화/대원 변경·실제 경기 제출 명령은 실행하지 않았다. 출시 환경 다중 계정 경합, 실제 저장 후 재접속, 모바일 체감 성능은 이번 Maker 검증에 포함하지 않는다.

## 빌드 경고 102건 정리 — 직접 검증 완료 (2026-10-09)

44개 런타임 파일의 LWA-1111 74건, LWA-1122 17건, LWA-1110 10건, LWA-1106 1건을 수정했다. 문자열 치환·검색·`next`·저장 트랜잭션의 추가 반환값을 명시적으로 받고, 다중 캡처와 옵션 풀의 두 반환값은 순서대로 보관한 뒤 꺼낸다. `void` 콜백의 불필요한 `return`을 제거하고, 플랫폼 판별을 `ApplicationService`로 교체하며 서버의 공용 에셋 조회는 `IsClient()`로 보호했다. 창고 탭 글꼴은 `FontStyleType.Bold`를 사용한다. 저장 스키마·키·ID·오류 코드 판정·트랜잭션 호출 인자는 변경하지 않았다.

Maker Refresh 후 새 빌드 로그(01:14:13)와 Play 중 재확인에서 **Error 0 / Warning 0**이었다. 같은 Play에서 `WARN102_SERVER_PASS checks=55 options=37 dbWrites=0`, `WARN102_CLIENT_CATALOG_PASS skillSounds=717 variants=238 platform=PC`, `WARN102_WAREHOUSE_PASS boldTabs=6 transitions=2`, `WARN102_MANAGEMENT_PASS visibleCards=12 members=12`를 확인했다. 화면은 `Navigate`로 진입하고 전환 완료·소유권을 확인한 뒤 검사했다. 홈 복귀 완료 후 Stop, map01/EDIT 및 normal Error 0을 확인했다. 모바일 분기는 호스트 대역 검사이며 실제 모바일 기기 검증은 아니다.

호스트 선택 검사 최초 실행은 231건과 subtest 36건이 통과했고 4건이 실패했다. 수정 전 44개 소스를 메모리에서 읽도록 바꿔 같은 4건의 동일 실패를 재현했다. 기존 테스트의 아카이브 ID 길이 기대값을 정확한 전체 ID 비교로 고치고, 운영 목록의 요약 저장소 대역과 은퇴 결과 처리 의존성·완료 스냅샷을 현재 계약에 맞췄다. 실패 4건을 포함한 관련 33건과 subtest 8건이 재검사에서 통과했다. 신규 `build_warning_behavior_regression.py`는 문자열 escape·구형 리그 편성·플랫폼 분기·17개 void 콜백 전달을 검증한다. 운영 DB 초기화나 검증용 쓰기는 하지 않았다.

기존 Maker 전용 `STARTUP_SMOKE_WARN`은 별도 성능 항목으로 남는다. 이번 실행은 `samples=2 replayChecks=0 ok=true worstRunMs=6150.0`이며 빌드 경고에 포함되지 않는다. 원본 Maker 로그·수정 전 소스·차이는 시스템 임시 폴더 `C:/Users/k05n1/AppData/Local/Temp/de-build-warnings-oAAGFW/`에 보관했다.

## 창고·정비 카드 숨김과 순차 공개 — 담당 세션 직접 검증 완료 (2026-10-09)

사용자의 추가 요청에 따라 카드 표시 담당 세션이 Maker에서 직접 재검증했다. 범위는 창고 분류 전환의 즉시 숨김·아이콘 교체·순차 공개와 정비 대원 카드의 이름·초상화 준비·순차 공개다. 다른 세션의 정렬 계산 최적화나 은퇴·교관 업무 흐름의 완료 판정으로 확대하지 않는다. 게임 런타임 소스는 추가 수정하지 않았다.

`Navigate(OPEN_MANAGEMENT/OPEN_WAREHOUSE/OPEN_PRODUCT_HOME)`의 전환 완료와 `MODAL/MANAGEMENT` 또는 `MODAL/PRODUCT_HOME` 소유권을 먼저 확인하고, 이후 실제 ButtonClickEvent 핸들러를 실행했다. MotionContent의 실제 EntityEnabledInHierarchyChangedEvent에서 현재 바인딩 순번과 아이콘·수량·레벨 또는 대원 이름·초상화 Costume 적용 상태를 검사했다. 화면 캡처나 렌더 완료 문구만으로 가시성을 판정하지 않았다.

최종 실행은 창고 6분류, 무기↔방어구 24회 연속 전환, 대원↔교관 탭 12왕복, 대원 필터 3종·정렬 버튼 4회, 대원 선택 시 재등장 방지, HOME 경유 정비/창고 재진입을 포함했다. 무기 13개·방어구 13개·장신구 3개·소모품 4개·재료 4개·스킬석 0개, 대원 12명의 실제 클라이언트 목록을 사용했다. 스킬석은 빈 목록 경로이며 보유 데이터 추가는 하지 않았다. 별도 2회 분류 클릭에서 선택 정리 콜백 진입 전에 양쪽 카드 풀의 내용물이 모두 꺼졌다는 `CLICK_BOUNDARY hidden=true`도 확인했다.

00:30:09 `CARD_FINAL_1009_R3 FINAL cases=68 events=217 boundaries=2 failures=0`을 확인했다. 68단계에는 공개가 끝나기 전에 취소하는 연속 전환 단계도 포함한다. 완료된 비어 있지 않은 목록은 1번부터 순서대로 공개됐고, 217번의 실제 활성화에서 현재 카드 내용이 일치했다. 00:31:09 관찰용 이벤트·타이머·GridView/컨텍스트 콜백을 해제·원복한 `CLEANUP cases=68 events=217 failures=0`을 확인했다. HOME 복귀 후 Stop을 실행하고 map01/EDIT를 확인했다.

최초 셀 생성에서는 네이티브가 OnRefresh의 순번 배정 전에 12개 자식을 활성화했다. 이때 모든 `UNBOUND_EVENT`는 `covered=true`(목록 루트 GroupAlpha=0)였고, 실제 카드 공개는 이후 현재 바인딩의 1~12번 순서였다. 이를 단순히 잘못된 노출로 세던 초기 관찰기를 보완하고 새 Play에서 다시 검사했다. 초기 창고 관찰기의 버튼 소유 위치 가정과 새 셀 이벤트 연결 누락도 함께 수정했다. 초기 probe 오류는 게임 런타임 오류와 구분하여 별도 원본 로그에 보관했다.

최종 실행 전체 normal Error 0, build Error 0·기존 Warning 102. normal에는 `STARTUP_SMOKE_WARN samples=2 replayChecks=0 ok=true worstRunMs=5489.0` 1건이 남는다. FPS·픽셀 영상·모바일 체감 성능을 측정한 결과는 아니다. 원본은 시스템 임시 폴더 `de-card-reveal-final-cwDrZ6`의 `final-normal.json`, `final-build.json`, `summary.json`에 보관했다. 초기 탐색 로그는 `initial-probe-and-r2-normal.json`, 실행 스크립트는 같은 임시 폴더에 있다.

새 셀을 순번 배정 전에 활성화시키는 호스트 회귀 `maintenance_gallery_reveal_regression.py::test_native_new_cells_enabled_before_binding_remain_covered`를 추가해 목록 가림 유지→Stage 비활성화→1번부터 공개를 확인했다(1건 통과). UI 구현 문서에도 이 네이티브 초기화 경계를 반영했다. 유저 데이터·DB 스키마 변경이나 재화·대원·장비 변경 명령은 없다.

## 은퇴·교관 연결 — Maker 분리 사본 검증 완료 (2026-10-09)

은퇴 시작→같은 작업 수령→생성된 교관을 선택한 정비 복귀, 배정·해제의 응답 전 중복 방지/실패 시 선택 창 유지, 성향 후보 표시를 이 세션에서 직접 검증했다. 구형 미배정 교관 읽기 수정은 `16b62fb5`, 프론트 수정은 이후 통합 커밋에 포함되어 있으며 다른 세션의 조회 최적화와 MotionContent 저장 순서를 보존했다. 은퇴 기능 점검 차단은 유지한다.

최종 Maker 실행은 01:50:22 `STARTUP_CONTENT_OK` 이후 등록 Navigate 경로의 전환 완료·데이터 준비를 확인하고 진행했다. 01:52:18 `RETIREMENT_INSTRUCTOR_SERVER`로 구형 누락 필드의 배정·성향 확정·중복·해제를, 01:52:21 `RETIREMENT_DETACHED_START_CLAIM`으로 실제 도메인의 은퇴 시작·수령·교관 생성·중복 재지급 방지를 확인했다. 로스터에서 복사한 분리 사본이며 원본 PayloadJson 불변을 검사했다.

01:53:47 `RETIREMENT_INSTRUCTOR_CLIENT`는 교관 카드 1장·초상화·성향 후보 전환과 실제 배정 버튼의 대기/재확인을 확인했다. 캐릭터 필터 3종과 교관 전체1/미배정1/배정중0에서 빈 목록 배경의 alpha=0을 확인했다. 01:56:25 `RETIREMENT_RESUME_FAILURE_PASS`는 보존된 작업/스킬, 같은 요청의 재확인, 합성 SAVE_FAILED 응답 뒤 화면 유지 및 취소→정비 복귀를 확인했다. 02:00:00 교관 생성 완료 응답의 이벤트 전달 뒤 `OPEN_MANAGEMENT` 전환과 INSTRUCTOR 데이터 준비를 확인했고, 02:01:28 `RETIREMENT_RETURN_FOCUS_PASS`는 새 스냅샷의 교관 자동 선택을 확인했다. 02:03:53 `RETIREMENT_PICKER_PASS`는 MEMBER_DETAIL의 실제 교관 버튼으로 연 선택 창에서 배정·해제 대기 상태 및 확인된 성공 응답 후에만 닫히는 처리를 확인했다. 화면 검사에는 분리된 표시 DTO와 합성 응답을 사용했고 mutation RPC를 보내지 않았다.

회귀 본문 72건(사용자 흐름17·요청 소유권12·은퇴 저장/재시도15·창고28)을 직접 실행해 통과했다. 정식 실행기의 전역 선행 검사는 다른 작업의 미분류 `build_warning_behavior_regression.py` 때문에 차단되어 실행기 전체 통과로 보고하지 않는다. 초기 native fixture의 1초 타임아웃과 성향 선택값 복원 누락을 보완한 뒤 위 최종 실행을 새로 수행했다. 최종 build Error0/Warning0, normal Error0이며 기존 시작 smoke 시간 경고1(`worstRunMs=5509`)은 FPS 측정이 아니다. 임시 선택·스냅샷·요청을 복원하고 HOME 복귀 후 Stop/EDIT를 확인했다.

재사용 검사는 `tools/msw/fixtures/retirement_instructor_native_server.lua`, `retirement_instructor_native_client.lua`, 단계별 `retirement_navigation_native_client.lua`에 있다. 원본 로그는 시스템 임시 폴더 `de-retirement-final-xRI2lv`의 `final-normal.json`/`final-build.json`에 보관했다. 실제 계정의 은퇴·배정 저장·재접속 및 출시 차단 해제는 수행하지 않았다. 저장 호환성·실패 복원은 구형 형식의 사본과 호스트 저장 포트로 검증한 범위다.

## 교관 조회 최적화·정비 카드 저장 순서 — 최종 검증 (2026-10-08)

`MaintenanceInstructorLayoutLogic.BuildEntries`의 등급 순위를 호출 안에서 재사용하고, 배정 대상 칸마다 `HasInstructorAssignedTo`로 정렬 없는 현재 배정 존재 검사를 수행한다. 임시 원본/후보 비교에서 250명 입력의 등급 조회 4218→250회, 6칸 Render의 전체 선택 목록 생성 7→1회·정렬 8→2회를 확인했다. 본 소스 적용 후 교관 회귀 5건(48조합·버튼 상태·칸 사이 배정 변경 포함), 장비 3건·정비 15건, 카드 작성 순서/기하 6건이 통과했다. 서버 요청·DataStorage·저장 형식·연출값은 바꾸지 않았다. 이 횟수는 FPS나 시간 개선율이 아니다.

첫 Maker 사이클의 build Error 0·기존 Warning 102와 16:39:01 `INSTRUCTOR_LOOKUP_WORK_READY`, 정상 STARTUP 완료를 확인했다. 16:39:28/59 네이티브 원본/ItemEntity는 모두 `5f950d61-b6a4-4c52-a7a1-ca36770956d7`였지만 그 아래 `MotionContent`가 두 개였다. `d21db2cf-512f-413a-aedc-b226521c1e6b`는 sprite/button=false·자식 6개, 작성 UUID `7d9a42ea-8754-4651-b7bb-00010529b22d`는 sprite/button=true·자식 0개였다. 파일에는 중복 경로가 없으나 Avatar/Band가 배열 index 593/595, 부모가 779로 뒤에 기록돼 있었다. 기존 `GetChildByName`이 빈 쪽을 먼저 반환하는 것이 nil 접근의 직접 원인이다.

Stop/EDIT에서 프로젝트 UIBuilder의 `orderParentsBeforeChildren`과 이관 작성기 호출을 추가하고, 현재 UI는 해당 하위 트리의 저장 순서만 보정했다. 엄격한 UI lint는 Error 없이 기존 Warning 125건이며, 엔티티 780개 전체를 ID별 비교해 UUID·컴포넌트·좌표 등 레코드 값 변경 0을 확인했다. 공통 스타일 정책을 다시 적용한 임시 출력은 9개 레코드가 달라져 폐기했으며, 실제 파일에는 기본 UIBuilder의 검증·write로 저장 순서만 반영했다.

초기 후속 계산 probe는 완료 로그 없이 중단했으므로 성공 근거로 사용하지 않는다. 다른 세션의 실행과 겹친 Refresh도 성공 근거에서 제외했다. 은퇴·교관 소스 병합 뒤 교관 조회 회귀의 새 요청/성향 표시 포트를 보충하고 관련 호스트 29건을 다시 통과했다. 별도 성향 버튼 2개가 추가된 UI 782개에서도 MotionContent UUID·필수 컴포넌트·하위 30개 레코드의 부모 우선 저장 순서는 보존됐다.

17:10 은퇴·교관 담당 실행의 `RenderCard` band nil 12건을 인계받았다. 17:22:27/28 직접 검사에서는 원본 Template과 ItemEntity가 동일하고 MotionContent가 작성 UUID의 1개로 정리됐지만 직접 자식은 0개였다. 편집 계층의 `list_entities`에도 자식이 없었고, 저장 파일에는 30개 하위 레코드가 있었다. 전체 UI 파일의 해당 UUID 중복은 0이었다. 일반 Refresh는 이 불일치를 복구하지 못했다. 사용자가 직접 **Reimport All**을 실행한 뒤 추가 게임 소스 수정 없이 편집 계층의 자식들이 복구됐다. 부분 가져오기 후 파일과 Maker 계층이 다르면 렌더 nil guard로 내용을 생략하지 말고 원본/ItemEntity/풀을 비교하고 전체 재가져오기 후 확인한다.

최종 Maker 실행에서 17:32:05 `SAFE_OPT4_ORIGINAL_PASS motionCount=1 children=6 sprite=true button=true canvas=true idsPreserved=true`, 정비 Navigate의 `MODAL/MANAGEMENT` 전환·DATA_READY·카드 12장 채움 완료를 확인했다. 17:33:17 `SAFE_OPT4_POOL_PASS visible=12`로 모든 표시 카드의 단일 MotionContent·직접 자식 6개·필수 컴포넌트·이름/레벨/선택·초상화 준비·스크롤 복구를 확인했다. HOME→정비 재진입도 17:35:03 `SAFE_OPT4_REENTRY_PASS visible=12`로 같은 검사를 통과했다. 분리 테이블의 배정 존재 검사·메타데이터 제외·같은 테이블의 배정 변경 반영도 17:33:17 양성 로그로 확인했다.

실제 교관은 0명으로 갤러리/선택 목록 계산은 빈 입력에서 일치했고, 실제 버튼 핸들러와 동일한 SelectTab 경로로 17:35:36 `SAFE_OPT4_INSTRUCTOR_EMPTY_PASS`(빈 안내·배정/해제 비활성·후보 칸 숨김)를 확인했다. 비어 있지 않은 교관 정렬은 호스트 48조합으로 검증했으며 네이티브 성향/배정/은퇴 사용자 흐름 검증은 은퇴·교관 담당 범위다. HOME 복귀 후 최종 build Error 0·기존 Warning 102, normal Error 0이며 `STARTUP_SMOKE_WARN ok=true worstRunMs=5902` 1건이 남았다. FPS·실제 지연 개선율 또는 모바일 픽셀 영상 검증은 아니다. Stop 후 map01/EDIT를 확인하고 은퇴·교관 담당에게 직접 인계했다. 원본 로그는 시스템 임시 폴더 `de-gallery-native-repair-x_tn05dd`의 `final-normal.json`·`final-build.json`에 보관한다.

## 창고 재정렬·무기 등급 계산 축소 (2026-10-08)

`WarehousePresentationLogic.BrowseRows`는 현재 필터 결과를 기존 비교 함수(등급/레벨·동률 순번)로 검사하고 이미 정렬되어 있으면 `table.sort`를 생략한다. 무기 장비는 분류·정렬에 쓰이지 않는 `LevelGrade`를 호출하지 않는다. 호출 간 캐시·서버 요청·DB 호출·저장 형식·연출 시간 변경은 없다. 정렬된 무기 250개 회귀에서 추가 정렬 1회→0회, 등급 계산 250회→0회를 확인했다. 6분류 468가지 조합, 같은 입력의 변경, 중복 행 참조의 기존 동률 순서·수량·ID 보존을 포함해 관련 호스트 회귀 84건이 통과했다. FPS 개선율은 측정하지 않았다.

Maker 15:57:08 `OPEN_WAREHOUSE`의 `MODAL/MANAGEMENT` 완료, 15:57:10 카드 13장 채움 완료 뒤 검사했다. 15:57:50 `SAFE_OPT3_BROWSE_PARITY cases=68 rows=WEAPON:13,ARMOR:13,ACCESSORY:3,CONSUMABLE:4,MATERIAL:4,SKILL_STONE:0 identitiesAndQuantities=true preferencesRestored=true`로 실제 클라이언트 스냅샷에서 기존 함수와 행 순서를 비교했다. 빈 스킬석 분류의 비어 있지 않은 입력은 호스트 회귀에서 검증했다. 실제 Sort 버튼과 같은 `ToggleBrowseSort` 경로의 내림차순(15:58:43)·오름차순 복구(15:59:30), 선택 ID 보존·본부 복귀를 확인했다. 창고 검사 구간(15:57:08 이후) normal Error 0, 최종 build Error 0·기존 Warning 102이며 Play를 종료했다.

정비 갤러리의 별도 미해결 사항: 15:52:16 첫 초기화에서 `CancelMemberReveal`이 아직 없는 `MotionContent.CanvasGroupComponent`를 읽어 실패했다. 숨긴 카드·템플릿에 컴포넌트를 확보하는 최소 보완과 재현 회귀 1건을 추가했고 정비 회귀 14건·15:55:21 이후 정상 부팅을 확인했다. 이후 15:56:22 `OPEN_MANAGEMENT`에서는 `SetCardSelection`의 `MotionContent.SpriteGUIRendererComponent` 누락이 드러나 정비 화면 검증은 통과하지 못했다. 같은 파일에 다른 세션의 편집이 들어오는 것을 확인하여 사용자의 요청으로 카드 등장 순서 담당·정비 배경 담당 세션에 오류와 변경 범위를 직접 전달했다. 정비 코드/UI 템플릿의 담당 확인과 일치 상태에서 재검증이 필요하며, 창고 성공 결과를 정비 전체의 완료 근거로 사용하지 않는다.

## 추가 안전 최적화: 착용자 조회·화면 경로 조회 (2026-10-08)

최종 변경은 `ExpeditionMaintenanceRosterPolicyLogic.BuildEquipmentGrid`의 호출 내 착용자 인덱스/이름 재사용과 `UIScreenRegistryLogic.ResolveModalRootPath`의 직접 조회 두 가지다. 장비 250개 회귀 입력의 착용 목록 탐색은 500회에서 1회로 줄었고, 장착·해제·개명·언어 변경·중복 착용자 첫 매칭·누락 아이템·입력 불변을 확인했다. 화면 등록 변경과 종료는 즉시 반영하고 `GetModalRootMap`의 외부 사본 격리는 유지한다. 클라이언트 조회 계산만 변경했으며 DB 호출·저장 형식·서버 요청·연출 시간·UI 배치는 추가/변경하지 않았다.

최종 코드의 호스트 회귀 81건(장비 조회 3·전환 18·화면 작업량 6·모달 4·즉시 전환 2·진입/로딩 23·창고 25) 통과. Maker 15:40:02 `SAFE_OPT2_FINAL_REGISTRY_PASS roots=38 detached=true`, 정비 Navigate 완료와 카드 12장 채움 완료를 확인했다. 15:40:42 `SAFE_OPT2_FINAL_EQUIPMENT_PASS items=29 categories=3 orderAndOwnerParity=true`로 실제 스냅샷의 3분류 행 순서·착용자명·E 표시를 기존 조회 메서드와 비교했다. `OPEN_WAREHOUSE` 완료와 카드 13장 채움 완료 뒤 15:41:10 `SAFE_OPT2_WAREHOUSE_FINAL_PASS count=13 tab=EQUIPMENT visible=true`, 본부 복귀 완료를 확인하고 Play를 종료했다. 최종 실행 구간 normal Error 0, build Error 0·Warning 102이며 FPS 개선율을 측정한 결과는 아니다. 아키텍처 가이드·UI 구현 계약도 갱신했다.

일반 전환의 초기 레이아웃을 2회에서 1회로 줄이는 후보는 제외했다. 시험 재진입에서 탭 2개는 같았으나 CloseButton의 월드 좌표가 달랐고 원인을 확정하지 못했다. `UITransitionLogic`은 작업 시작 원문과 동일하게 복원했으며 최종 Maker의 `SAFE_OPT2_LAYOUT_RESTORED passes=2`로 기존 호출 횟수를 확인했다. 재검토에는 동일 뷰포트·입력 조건의 원본 대비 좌표·연출 검증이 필요하다. 후보 시험 중 15:34:13 운영 진단 HTTP의 `SUPPORT_IDENTITY` 오류도 별도 기록하며, 최종 UI 검사 성공 근거로 사용하지 않는다.

## 창고 첫 페이지 스크롤 복구 — Maker 검증 완료 (2026-10-09)

초기 2026-10-08 검사에서 분리된 표시 DTO 160개가 `alpha=0 scroll=false position=0 first=91 last=160`으로 멈췄다. 네이티브 셀은 뒤 페이지로 이동했지만 정규화 위치는 0이므로 위치값만으로 복구를 판단하면 안 된다. 실제 첫 셀 인덱스가 1보다 클 때 `SetScrollPositionByItemIndex(0)`을 요청하고, 숨긴 동안 스크롤 잠금을 레이아웃 계산이 덮어쓰지 않게 보완했다. 당시 회귀는 수정 전 실패, 수정 후 창고25·화면 진입23건 통과였으며 최종 소스는 이후 통합 커밋에 포함됐다.

이 세션의 최종 Maker 검사에서 장비·소모품 각각 160개 표시 DTO의 첫 바인딩91을 재현하고 1번 셀 복구·alpha1·UseScroll=true를 확인했다(02:06:05/02:07:06 `REVIEW_SCROLL_RECOVERED`). 이후 정상 스크롤로 다시91번에 도달했고, 빈 목록도 공개·스크롤 가능 상태를 유지했다. 장비13개·소모품4개의 원래 DTO 복원 후 02:08:16 `REVIEW_SCROLL_FIX_PASS lists=2 recovery=true normalScroll=true empty=true restored=true`를 확인했다. 현행 창고 회귀28건도 통과했다. 재사용 검사는 `tools/msw/fixtures/maintenance_scroll_recovery_native_client.lua`이며 계정 인벤토리 변경이나 저장 명령을 사용하지 않는다.

## 화면 전환 중복 작업 축소 (2026-10-08)

`SlicedButtonPresentationLogic.NormalizeVisible`의 별칭·중첩 트리 중복 보정, `ManualExplorationMapPresenterLogic`의 전체 노드·간선 비활성화/재작성, `PlacementCombatPresenterLogic.Find`의 동일 경로 재조회를 줄였다. 클라이언트 메모리만 사용하며 서버 요청·DataStorage 호출·저장 형식·기존 정비/창고 연출 시간·순서는 변경하지 않았다. 관련 호스트 회귀 74건(신규 5·버튼 11·보스 노드 9·던전 스킨 2·전환 18·전투 배치 4·창고 25) 통과, Maker 최종 build Error 0·기존 Warning 99다.

다른 작업과의 Maker 동시 사용을 중단한 뒤 15:18:21 `Navigate(OPEN_MANAGEMENT)`의 `MODAL/MANAGEMENT` 완료와 대원 카드 12장 채움 완료를 확인했다. 15:18:52 `TRANSITION_NORMALIZE_PASS tab=CHARACTER beforeVisits=963 afterVisits=429 geometrySamples=24`. `OPEN_WAREHOUSE` 완료·장비 13장 채움 완료 뒤 15:19:26 `tab=EQUIPMENT beforeVisits=504 afterVisits=276 geometrySamples=24`. 이전 순회 대상 수는 같은 네이티브 트리에 기존 순회 규칙을 적용해 계산했고 이후 수는 실제 수정 메서드의 방문 수다. 각 표본 버튼의 `GetWorldCorners` 불변을 확인했으며 이 수치를 FPS나 지연 시간 개선율로 해석하지 않는다.

15:19:32 실제 노드·간선 템플릿의 임시 복제본과 격리된 표시 DTO에서 `OPT_MAP_NATIVE_PASS nodes=2 edges=1 unchangedNodeWrites=0 unchangedEdgeWrites=0 changedNodeWrites=1 fogCleared=true inputReconciled=true` 및 `OPT_MAP_RESTORED ok=true`를 확인했다. 임시 엔티티·스킨 키를 제거하고 기존 풀·표시 캐시를 복원했다. 15:20:43 같은 전투 칸의 100회 조회에서 캐시의 엔티티 동일성을 확인했다. 15:21:33 준비·15:21:59 재생을 각각 `Navigate(START_MANUAL_REPLAY)`로 열어 `BASE/NODE` 전환 완료와 `PREPARED_SCENE_REUSED`를 확인했고, 15:22:15 `OPT_COMBAT_NATIVE_PASS boardReused=true themeRetained=true cachedHandleValid=true actors=2 clockStarted=true`가 나왔다. 본부 복귀 후 Play를 종료했다.

초기 동시 실행 로그는 성공 근거에서 제외했다. 최초 보정 진단은 제거된 비렌더 루트까지 방문 수가 같아야 한다고 가정해 실패했고 유효 대상 수·실제 좌표 보존으로 판정을 수정했다. 최초 합성 전투는 첫 행동이 END여서 인트로가 종료 틱으로 건너뛰었고 늦은 소유권 검사가 실패했다. 실제 이동 큐를 넣어 위 최종 전투 검사를 통과했으며 최종 전투 검사 구간(15:21:33 이후) normal Error 0이다. 실제 계정의 던전 명령·저장·보상 왕복과 출시 모바일 FPS·픽셀 영상 비교는 이번 검증 범위가 아니다.

## 창고 빠른 탭 전환의 카드 선노출 방지 (2026-10-08)

**후속 재현 정정:** 아래 알파 샘플 검사만으로 실제 증상이 해결됐다고 판정할 수 없었다. 사용자가 동일 현상을 재현했다. `SelectCategory`는 선택 정리를 먼저 실행했고, 순차 채움의 `FillJob`은 아이콘 교체 전에 모션을 취소하면서 알파를 복원했다. 현재는 클릭 진입의 `BeginCategoryChange`가 양쪽 풀의 `MotionContent.Enable=false`를 먼저 적용한다. 선택 정리 중 들어온 이전 셀 갱신은 표시하지 않으며, 더 최신 클릭이 있으면 이전 클릭의 후속 처리를 중단한다. 창고 전용 `StageHidden`은 카드가 비활성인 상태로 아이콘을 채우고 다음 프레임 이후 자신의 순서가 왔을 때만 활성화한다. 긴 프레임에도 한 번에 한 카드만 공개하며, 취소된 채움은 비활성을 유지한다. 아래 24회 알파 검사 기록은 이 후속 수정의 검증 근거로 재사용하지 않는다.

후속 검증: 선택 정리 진입과 실제 아이콘 채움 콜백 안에서 카드가 켜져 있던 두 경계를 수정 전 회귀로 재현했다. 최종 관련 회귀 143개가 통과했다. 첫 Maker 검사는 실행 중 Play가 끝나 완료되지 않아 제외했다. 재시작 후 15:12:02 `Navigate(OPEN_WAREHOUSE)`의 MANAGEMENT 완료를 확인하고 실제 분류 버튼의 `ButtonClickEvent`를 24회 보냈다. `clearBrowseSelection` 진입의 양쪽 풀 비활성 검사와 각 카드의 `EntityEnabledInHierarchyChangedEvent`를 관측했다. 15:12:18 `WAREHOUSE_HARD_HIDE_PASS clicks=24 clearChecks=24 nativeEnableEvents=115 orderedStarts=24 samples=419 finalVisible=13 wrongIcons=0 earlyEnabled=0`을 확인했다. 켜진 각 카드의 인덱스가 해당 창에서 1부터 연속이고, 활성화 순간 Icon.ImageRUID가 현재 탭 DTO의 iconRuid와 일치했다. 임시 이벤트와 콜백은 검사 완료 시 해제·복원했다. 픽셀 영상을 판독한 결과는 아니다.

`ExpeditionMaintenanceGridPresenterLogic`은 첫 셀만 Stage된 시점에 목록을 공개하던 처리를 없앴다. 목록 루트를 먼저 숨기고 캐시에서 빠진 셀까지 네이티브 풀 전체의 이전 모션을 취소한다. 새 `TotalCount`·`Refresh` 설정 완료, 첫 페이지 전체 Stage, 다음 프레임의 같은 셀 매핑을 확인한 뒤 공개하여 1번부터 펼친다. 템플릿 준비 중 갱신 전 0개를 준비 완료로 확정하지 않는다. 새 등장 창의 재진입은 처음으로 스크롤하며 일반 수량·선택 갱신은 유지한다. 상시 0.001초 임시 진단 타이머는 제거했다.

부분 셀 인계 중 선공개·캐시 밖 풀의 이전 타이머·구성 전 0개 준비 완료를 호스트 회귀에서 수정 전 실패로 확인했다. 최종 관련 회귀 42개 통과. 기존 테스트 대역의 네이티브 Children·지연 재바인딩 타이머 누락도 보완해 재검사했다. 14:53:04 `Navigate(OPEN_WAREHOUSE)`의 `MODAL/MANAGEMENT` 완료 뒤 실제 버튼과 같은 `SelectCategory` 경로로 무기·장비를 24회 교대했다. 14:53:29 `WAREHOUSE_STRESS_PASS switches=24 samples=311 leaks=0 hiddenChecks=24 firstCardStarts=11 finalCount=13`을 확인했고, 시작된 각 창의 `WAREHOUSE_REVEAL` 순번은 1부터 연속이었다. 빠른 전환으로 취소된 창은 카드를 공개하지 않았다. 14:54:00 소모품 첫 진입은 `GROWTH_ITEM_GRID_READY total=4` 뒤 `WAREHOUSE_PAGE_READY ... staged=4`와 1·2·3·4 등장, 채움 완료를 확인했다.

HOME 복귀 완료 뒤 `OPEN_WAREHOUSE` 재진입도 첫 페이지 준비·채움 완료와 `WAREHOUSE_REENTRY_PASS first=1 count=13 category=WEAPON`으로 확인했다. Maker 빌드 Error 0(기존 Warning 99), 이 최종 실행의 normal Error 0이다. 네이티브 셀의 알파·매핑·모션 시작 및 순서 로그 검증이며 픽셀 영상 판독은 수행하지 않았다. 이번 수정은 클라이언트 표시 순서만 바꾸며 저장 형식·저장 처리·운영 DB를 변경하지 않았다. 중간 소스·진단 스크립트는 시스템 임시 폴더에 보관한다.

## 메인화면 리그 등급 배지 (2026-10-06)

브론즈·실버·골드·플래티넘·다이아의 투명 PNG 5종을 image_gen으로 생성하고 D3vBO 그룹에 등록했다. HomeBlueSoftVolumeAssets.json의 icon-league-*가 등록 RUID·원본 경로·필터 설정을 소유한다. 메인 리그 제목 왼쪽 TierBadge의 56×56 자식 중 hasSeason=true의 tierId에 맞는 하나만 표시하며, 미확인/빈 상태에서는 이전 배지를 숨긴다. 제목 Padding.left=84와 기존 순위표 열·행을 유지한다. UIBuilder 반복 적용 동일 결과 및 다른 하위 트리 보존을 검사했다. 공용 저장 정책이 자동 갱신한 설정 슬라이더 3개의 색상은 공식 UIBuilder로 이전 값에 복원했다.

14:36:04 Navigate(OPEN_PRODUCT_HOME)의 MODAL/PRODUCT_HOME 전환 완료와 HOME_PANEL_RENDERED tier=BRONZE rows=12 rank=12를 확인했다. 14:37:56 LEAGUE_TIER_BADGES_NATIVE_PASS loaded=5 activeTier=BRONZE currentVisible=true oneAtATime=true aligned=true input=false unknownCleared=true emptyCleared=true maxSummaryWidth=1041.9499511719 availableWidth=1131.8709716797 restored=true. 실제 리소스 로드·화면 계층·공개 렌더 메서드의 합성 등급 전환 검사이며 계정의 리그 승급을 실행하거나 출시 모바일 픽셀을 검증한 것은 아니다. 최초 검사에서 가로 배율이 적용되는 배지 컨테이너와 정사각형 이미지의 모서리가 같다고 가정한 assertion은 실패했다. 최종 검사는 네이티브 월드 중심과 중앙 앵커를 확인하며 모든 일시 변경을 원상복구했다. Maker build Error 0, 최종 검사 실행 이후 새로운 normal Error 0이다.

기존 home_league_ui_regression의 2건은 통과로 집계하지 않았다. 현재 ResizeTree의 공용 SlicedButtonPresentationLogic 호출이 테스트 대역에 없고, 기존 영문 objectives.points 값에 따옴표가 포함되어 기대와 달랐다. 배지 변경에서 이 미수정 포트·로케일을 고치지 않았으며 네이티브 배지 검사 및 UIBuilder 범위 검사와 구분한다.



## 발자국 밀도와 반투명 받침 (2026-10-06)

간선 바로 옆 ±20 UI 단위에서 공개 노드 경계를 뺀 빈 구간을 계산하고, 더 많은 표식을 넣을 수 있는 쪽을 보폭 30·최대 32개로 채운다. 발자국은 20×28, 받침은 기존 9-slice RUID의 24×32 남색·알파 0.78이며 모든 발자국 뒤의 BackdropLayer에서 입력 없이 렌더링한다. 받침의 회전 경계를 충돌 검사에 포함하고 카메라 이동·만료 숨김·세션 해제를 함께 처리한다. 앞선 32~128 단위의 옆 띠 탐색은 현재 구현에서 대체됐다.

14:23:24 OPEN_MANUAL의 MODAL/MANUAL_DUNGEON 전환 완료 뒤 실제 RenderFootprints와 네이티브 템플릿을 합성 공개 DTO 5가지(짧은 가로·한쪽을 막은 가로·세로·양방향 대각선)에 적용했다. 14:24:01 로그: FOOTPRINT_DENSE_OVERLAY_NATIVE_PASS cases=5 markers=18 offset=20 pitch=30 backingAlpha=0.78 backingBehind=true worldAligned=true nodesClear=true expiryHidden=true cameraAligned=true restored=true. 임시 표식·받침·이벤트를 정리하고 기존 표시 상태와 카메라를 복원했다. Maker build Error 0, 해당 검사 normal Error 0이었다. 실제 계정의 던전 이동·감각 판정·출시 모바일 픽셀 검증과는 구분한다. 호스트 관련 회귀 53건 중 밀도 증가로 낡은 표식 개수를 기대한 2건을 정정·재검사하여 통과했다. 기존 수명·권한·기록 복원 검사도 유지했다. 받침 패치는 UIBuilder에서 다른 하위 트리 불변·반복 적용 동일 결과·받침 뒤 순서를 확인했고 git diff --check가 통과했다.


## 발자국 간선 옆 배치와 짧은 구간 표시 (2026-10-05)

`ExplorationJournalPresenterLogic`의 중심선 배치·짧은 간선 전부 생략·주변 공개 노드 위치/크기 변경의 캐시 미갱신을 실제 메서드 회귀 3건으로 수정 전 재현했다. 현재 발자국은 간선에서 최소 32 UI 단위 떨어진 평행 띠에 놓으며 노드에 막히면 반대쪽과 48~128 단위의 인접 띠를 검사한다. 짧은 구간은 옆쪽 중간 위치를 사용한다. 역방향도 같은 구간의 같은 쪽을 사용하며 회전만 이동 방향을 따른다. 전체 공개 노드의 좌표·실제 RectSize/UIScale을 캐시 서명에 포함한다. 감지 권한·수명·비공개 경로는 바꾸지 않는다.

관련 회귀 53건을 실행하고 중심선 기대값·지도 크기 테스트 포트를 정정한 항목을 재검사해 통과했다. 23:37:47 `OPEN_MANUAL`의 `MODAL/MANUAL_DUNGEON` 전환 완료 뒤 실제 템플릿과 `RenderFootprints`에 합성 공개 DTO를 전달했다. 23:39:24 `FOOTPRINT_SIDE_LANE_NATIVE_PASS cases=5 markers=11 minimumOffset=32 shortVisible=true reverseStable=true nodesClear=true hierarchyVisible=true cacheInvalidated=true cameraAligned=true restored=true`를 확인했다. 표식 이벤트·복제본을 정리하고 기존 캐시와 카메라를 복원했다. Maker build Error 0, 해당 검사 실행 Error 0이었다. 실제 탐험 이동·상대 소대 감지·물리 hover·픽셀 영상 검증과는 구분한다.

## 미커밋 변경 검토와 보상 셀 재사용 회귀 (2026-10-05)

확정한 결함 2건을 수정했다. `RewardSummaryUILogic.UpdateRewardCell`은 가상화 셀 재사용 시 이전 인덱스·리소스 매핑을 소유권 확인 후 해제하며, 기존 항목을 떠난 셀의 툴팁도 숨긴다. `HideTooltip`은 지연 숨김 콜백을 무효화한다. `build_maker_system_overlay_ui.cjs`는 Git에서 제외되는 SourceAssets의 manifest 대신 `Docs/Assets/MakerSystemOverlayAssets.json`을 읽는다. SourceAssets가 없는 별도 임시 작업공간에서 실제 UIBuilder 생성 회귀를 통과했다. 그룹 D3vBO와 기존 RUID는 유지한다.

선별한 호스트 회귀 307건을 실행했다. 최초 실패 4건은 보스 아웃트로 1.4초·속도 상한 1.5, 획득 중단 스킬의 드롭 0, Lua 테이블 키 순서에 독립적인 비교로 테스트 기대를 정정하고 재검사했다. 검토 중 추가된 정예 진입 피해 배율은 최신 테스트로 재검사했다. 결과는 전체 작업공간을 고정한 단일 실행이 아니라 최초 변경과 후속 변경의 검사 합계다. UIBuilder 비교·검증 및 lint는 변경 UI 49개에서 오류가 없었고, 데이터 생성기 동기화와 등록 데이터셋 202개의 행 수 계약도 통과했다.

직접 호출한 Maker 검사와 이후 normal 로그에서 다음 실행 증거를 확인했다. 보상 검사는 실제 템플릿 복제 및 원상복구를 사용하며 화면 전체의 실제 hover/click 검증과는 구분한다.

- 20:58:33 client: `REVIEW_REWARD_GRID_NATIVE_PASS oldIndexReleased=true oldResourceReleased=true oldTooltipHidden=true emptyCellReleased=true restored=true`.
- 21:02:34 server_main: `ROSTER79_RUNTIME_PASS ordinary=50 normalBosses=20 tierBosses=9 poolRows=100 bossLoadouts=20 monsterUltimates=9 previews=189 uniqueCapstones=10`.
- 21:14:49 server_main: `REVIEW_ENTRY_DAMAGE_NATIVE_PASS doneBp=5000 takenBp=15000 fullStatsMatchNextNormal=true flatDamage=75 periodicSnapshot=true`.

Maker build 로그의 Error는 0이었다. UI 49개의 전체 실제 조작, 출시 모바일 표시, 변경된 몬스터로 90일 성장 목표를 다시 측정한 결과는 이 검증 범위에 포함하지 않는다. 중간 로그·비교본·파일별 목록은 시스템 임시 폴더에 보관하며 이번 검토로 커밋하거나 스테이징하지 않았다. 재검사는 보상 재사용·빌더 생성 회귀와 테스트 카탈로그를 사용한다.


## Maker 전용 시스템 UI 모형 (2026-10-05)

`MakerSystemOverlayUI`의 친구·더보기 장식 이미지를 D3vBO 그룹에 등록했다. Maker Refresh/Play의 build Error 0. `OPEN_PRODUCT_HOME` 전환 완료 뒤 18:07:09 `MAKER_SYSTEM_OVERLAY_NATIVE_PASS ... size=(160,80) pos=(0,-30) order=50 total=50 assetLoaded=true input=false`를 확인했다. `OPEN_MANAGEMENT`의 MODAL/MANAGEMENT 전환 완료 뒤 18:08:40 `MAKER_SYSTEM_OVERLAY_ROUTE_PASS ... enabled=true topmost=true input=false`를 확인했다. 원본 PNG 확인과 네이티브 에셋 로드·계층·배치·입력 설정 검사이며 출시 화면과의 픽셀 단위 비교나 여러 기기 해상도 실측은 아니다.

작성된 초기화·표시 순서 메서드의 호스트 검사 `GlobalOverlayOrderRegression`은 출시 숨김, Maker 최상단, 화면 상태·기존 팝업 입력 보존을 통과했다. 전체 loading_resolution 검사에는 기존 토스트 포맷 helper 추출 실패와 safe-content fixture 실패가 있었다. 토스트 포맷은 이 순서 검사의 기존 네이티브 포트를 helper 확장 전에 설치해 관련 검사를 재통과했으며, 별도 safe-content 실패는 이번 변경 범위에서 해결하지 않았다. 첫 네이티브 probe의 `EnableInHierarchy` 오타에 따른 assertion 실패는 성공 근거에서 제외했다. 실제 Entity 속성은 `EnabledInHierarchy`다.

## 최근 커밋 리뷰: 공유 보스 지연 청크의 승리 예약 (2026-10-05)

리뷰 범위는 `e55e3d32` 이후 정리한 7개 커밋과 후속 UI 수정이 병합된 `6d07e817`이다. `HandleReplayPresentationEvent`는 청크의 전투 ID 검증 전에 승리 요약을 예약했고, `ReceiveSharedBossReplay`도 Run·보스 ID만 확인해 이전 전투 청크를 이벤트 버스에 전달했다. 수신 단계에 전투 ID 검사를 추가하고 `AppendReplayCues`의 수용 결과가 참일 때만 승리 요약을 예약한다. 호스트 검사 두 경로에서 수정 전 실패를 재현했으며, 현재 전투 청크의 정상 수용도 함께 검사한다.

Maker07:41:09 `REVIEW_BOSS_CHUNK_ID_PASS oldVictoryDropped=true oldRpcDropped=true currentAccepted=true`를 확인했다. 검사는 분리된 LIVE 상태와 실제 이벤트·수신·청크 처리 메서드를 사용하고 원래 리플레이·승리 예약 상태를 복원했다. 화면을 열거나 계정 전투·보상을 변경하지 않은 수신 경계 검사이며, 출시 서버의 지연 패킷 재현은 아니다.

전투·탐험 선택 검사63건과 재화·시간가속기·성장 선택 검사51건(추가 subtest22건)이 통과했다. 네 검사 실패는 최근 추가된 흔적 만료 호출과 보스 승리 예약 조회가 고립된 픽스처에 연결되지 않은 원인이었으며, 픽스처 연결을 보완하고 관련4건 및 새 보스 팬파레 소유권1건을 재검사했다. Maker 빌드 Error0과 `git diff --check` 통과를 확인했다.

UI 검사 실패의 세 원인(정비 필터와 카드 그리드 간격8px, MutationDifficultyEditUI의88px 닫기 버튼과72px 헤더, SkillMasteryUI ExpBarBg의 기존 RUID)은 Git 기준 버전과 현재 버전을 UIBuilder로 읽어 관련 치수·에셋이 동일함을 확인했다. 최근 커밋이 만든 회귀로 분류하지 않았으며 이 검사의 실패를 통과로 보고하지 않는다.

## 출시 클라이언트 발자국 렌더의 숫자 노드 오류 (2026-10-05)

사용자 export `consolelogs_261005071702989.txt`에서07:17:19·33·35·38의 `GetAuthoredNodePosition ... attempt to index a number value (local 'node')`를 확인했다. 첫 오류 직전에는 N27 이동·상호 소대 조우·RETREAT·서버 성공 응답이 있었다. `BuildClientGraphProjection`의 `nodeLayout={schemaVersion=1,...}`는 정상 공개 형식인데 `FootprintPositions`가 모든 키를 충돌 노드로 순회해 숫자 버전에 좌표 접근을 시도했다. 발자국 후보 충돌 검사는 `schemaVersion`과 테이블이 아닌 항목을 제외하며, 저장/공개 버전 필드는 보존한다.

실제 공개 그래프 생산자→JSON 왕복→실제 좌표 조회→발자국 위치/표식 렌더 경로로 수정 전 동일 오류를 재현했고, 공통 픽스처에도 버전 필드를 넣은 발자국 계약23건이 통과했다. Maker07:23:12 `JOURNAL_LAYOUT_METADATA_PASS schemaVersion=1 positions=4 coordinatesPreserved=true crossingNodeExcluded=true`와 빌드 오류0을 확인했다. 네이티브 검사는 분리된 공개 형식 그래프와 빈 표식 캐시를 사용했고 원래 캐시를 복원했다. 출시 서버의 실제 소대 조우 왕복 재현이나 새 비공개 버전 배포는 수행하지 않았다.

## 정예 등장 방어·마법저항 50% 약화 (2026-10-05)

> 아래는 이전 규칙의 검증 기록입니다. 현행은 다음 등급 NORMAL 스펙에 최종 주는 피해 ×0.5·받는 피해 ×1.5를 적용하며 방어율을 절반으로 낮추지 않습니다. 현행 검증은 아래 몬스터 연전 밸런스 항목을 따릅니다.

정예 생성 경로의 기존 공격력50% 약화에 `DUNGEON_ELITE_ENTRY_DEFENSE_BP=5000`을 추가했다. 실제 피해 계산에 쓰이는 물리 방어율·마법 저항률과 구형 방어/저항 메타데이터를 절반으로 낮추며, 0은 유지하고 정수 내림한다. 역할이 ELITE인 적에게만 한 번 적용하며 침략 정예도 같은 경로를 사용한다. 런타임 규칙의 필수 키·bp 범위 및 manifest140행을 함께 갱신했다.

호스트 회귀2건은 정예·일반 부하·일반/보스 역할·침략 정예의 적용 경계, 공격력 약화 유지, 소수 bp 내림·0 방어 유지 및 HP·속도·상태이상 저항 보존을 검사했다. Maker 서버에서 실제 `BuildDungeonCombatEncounter`와 정의 DB를 사용해05:36:12 정예의 물리2400→1200bp·마법1200→600bp,05:36:13 일반의200/1000bp 유지,05:36:34 침략 정예의1200/1000→600/500bp를 확인했다. `ELITE_DEFENSE_NATIVE_PASS checked=7 defenseBp=5000`이 완료됐고 빌드 오류0을 확인했다. 이는 분리된 조우 생성 검사이며 실계정의 전투 승률 측정은 아니다.

## 공유 보스 배치 진입과 owned 누락 복구 (2026-10-04)

### 보스 승리 후 잘못된 패배·부상 안내 (2026-10-05)

사용자 플레이의 05:03:17 `DE-OUTRO BEGIN winner=PARTY boss=true` 직후 05:03:18 `DE-LOSS INJURY_NOTICE`를 확인했다. `StageCommand`가 승패 없는 보스 미리보기·LIVE 로스터를 패배로 예약하고, 최종 승리에도 `ArmReturn`이 이를 해제한 것이 원인이다. 배치 미리보기와 미확정 유한 결과는 제외하며, LIVE는 최종 END를 소비한 `BeginOutro`→`ResolveReplayOutcome`에서만 확정한다. 승리는 예약을 폐기하고 실제 패배만 맵 복귀에서 최신 부상 투영을 읽는다. 확정된 일반/라이벌 패배와 서명된 손실 요약은 유지한다.

수정 전 배치 미리보기의 잘못된 패배 예약을 회귀로 재현했다. 기존 마감·손실 검사에 미리보기 제외, 미확정 종료 제외, 실제 승리 outro 후 알림 없음, LIVE 패배의 이전 부상 배제·새 투영 반영·중복 방지, 확정된 유한 패배 보존을 추가했다. Maker에서 05:11:06 `BOSS_NOTICE_PENDING_PASS unresolved=true ready=false`와 05:11:07 `TRANSITION_DONE action=START_MANUAL_REPLAY layer=BASE screen=NODE`를 확인했다. 네이티브 LIVE 재생에 END/PARTY를 추가한 뒤 05:12:15 `DE-LOSS OUTCOME_DISCARDED winner=PARTY`·보스 승리 outro, 05:12:54 `BOSS_NOTICE_VICTORY_PASS pending=false notice=false`를 확인했다. 이 검증은 분리된 보스 DTO와 임시 presenter context를 사용하며 실제 계정 전투·부상 계산이나 보상 지급을 변경하지 않았다. 실계정의 보스 격파 전체 재현은 별도로 확인하지 않았다.

수동 플레이어의 보스 노드 진입은 `pendingSharedBoss`·`preparedCombat`을 만들고 실제 참가를 `START_COMBAT`까지 미룬다. 첫 입장과 난입 미리보기는 분리된 Run에서 구성하며 현재 보스 HP·기존 참가자의 위치·HP를 표시한다. 실제 합류는 최신 슬롯 여유와 최종 세 칸을 검증하며 기존 전투 HP·RNG를 초기화하지 않는다. 오른쪽·아래쪽 참가 슬롯도 내 세 대원의 배치 입력을 사용하며, 공유 보스 배치는 일반 전투의 적 진영 절반 제한 대신 보스 칸을 제외한다.

`ApplyManualCommand`의 임시 Run 발행은 JSON 전송본을 다시 읽지 않고 RAM 초안을 복사한다. JSON에서 빠질 수 있는 빈 owned/events/chargeRoots는 구형 상태 조회에서도 복구하며 기존 효과·쿨타임·누적값을 보존한다. 복사로 분리된 evolution·bossUnit 별칭도 실제 상태/유닛에 다시 연결한다. 새 전투 큐는 플레이어의 LIVE 재생 준비 확인 이후에만 전달하고 Run·보스·전투 ID를 대조한다.

Maker의 21:51:28 `TRANSITION_DONE action=START_MANUAL_REPLAY layer=BASE screen=NODE` 뒤 21:51:48 `BOSS_NATIVE_UI_PASS ... preparing=true actors=10 localActors=3 uniqueEntities=true startEnabled=true timer=0`을 확인했다. 이 검사는 합성 스폰 DTO로 실제 배치 UI 풀·버튼·타이머를 확인한 것이다. 서버의 21:55:09 `BOSS_NATIVE_OWNED_PASS restored=true tickOwned=true effectsRetained=true`는 누락된 컨테이너를 복구하고 실제 TickOwned를 실행한 근거다. 호스트 회귀는 첫 입장·난입의 권위 불변, 오른쪽 최종 배치, 보스 칸 거절, 중복 참가 방지, 준비 전 큐 보류·커서 진행·최종 END, JSON 역복사 방지와 수신 ID 필터를 검사한다. Maker build Error 0을 확인했다.

후속 조사에서 실계정의 22:25:02 `REPLAY_BEGIN ... rule=nil` → `DE-OUTRO BEGIN winner=nil` → `LEGACY_RESULT_ONLY`를 확인했다. `BuildRosterReplay`에 `simRuleVersion`이 빠져 현재 보스전도 결과 전용 분기로 들어갔다. 런타임·체크포인트·로스터에 규칙 버전을 유지하고 초기 기본값을 현재 v13으로 지정했다. 배치 미리보기는 LIVE가 아니며, 난입 재생 커서는 현재 공유 틱에서 시작한다.

22:53:59 서버의 실제 `BuildRosterReplay`가 만든 분리된 검사 DTO(v13, SPAWN 4개)를 `Navigate`로 전달했다. 22:55:18 배치 진입 및 22:55:43 LIVE 진입의 `TRANSITION_DONE action=START_MANUAL_REPLAY layer=BASE screen=NODE` 뒤 `WAITING_FOR_CHUNK`를 확인했다. 실제 `ReceiveSharedBossReplay` RPC로 DAMAGE를 보낸 뒤 22:57:15 `BOSS_CURRENT_LIVE_PASS ... active=true cues=5 bossHp=590 waiting=true`를 확인했다(초기 HP 600). 22:57:17 서버 END 수신 뒤에만 `DE-OUTRO BEGIN winner=MONSTER boss=true`가 시작됐다. 이는 현재 로스터 생산→화면 재생→네이티브 RPC 수신→종료 큐 처리 검증이며 실계정의 보스 AI 전체 전투 재현은 아니다.

23:00:45 네이티브 정책 검사에서 `BOSS_NATIVE_VISIBILITY_PASS remote=false walking=false arrived=true legacyActionsHidden=true`를 확인했다. 지도 초상화는 보스 노드·직접 인접 노드에서만 공개하고, 이동 중에는 출발 노드를 관측 기준으로 유지한다. 처치한 보스 초상화는 숨기며 수동 공략·틱 버튼을 제거했다. 호스트 회귀는 실제 공유 보스 사망·시간 상한의 패배 처리에서 두 연결 후퇴와 보스 잔여 HP 보존, 이동 완료 전 비공개, 현재 규칙의 재생 진입과 난입 틱 900을 검사한다. 후속 범위 50건 통과 및 Maker build Error 0을 확인했다.

실계정의 보스 입장→배치 확정→서버 전투 종료→후퇴 전체 경로는 검증하지 못했다. 초기 시도에서는 같은 Maker를 사용하는 다른 작업이 Play를 종료하거나 NODE 이후 화면 소유권을 바꿨다. 분리된 전체 전투 초기화 probe도 완료 로그가 없어 통과로 간주하지 않는다. 초기 시작 버튼 probe는 실 Run이 없는 합성 UI에서 방어 조건에 막혔으며 실제 명령 성공으로 보고하지 않는다. 기존 combat_intro 회귀의 OnboardingPresentationGateLogic 미연결 1건은 이번 수정의 통과 검사에 포함하지 않는다.

## 탐험 발자국 복제 이름 오류 (2026-10-04)

사용자 로그의 `Footprint_EDGE_N27:N28_1`·`Footprint_EDGE_N28:N29_1`·`Footprint_EDGE_N14:N29_1`은 경로 키를 그대로 Entity.Clone 이름에 넣어 LEA-3021이 발생한 경로다. 내부 경로 키와 툴팁·캐시 결속은 유지하고, 엔티티 이름만 `MarkerSerial`로 발급한 `Footprint_<순번>`으로 바꿨다. 순번은 ResetSession 이후에도 증가한다.

안전한 복제 이름만 허용하는 테스트 더블을 추가하여 수정 전 `Footprint_EDGE_N1:N2_1` 실패를 재현했다. 보고된 간선 세 개·역방향·구분 문자가 다른 키의 이름 충돌 방지, 같은 키 재사용·좌표/회전 갱신·원래 키의 hover 결속·ResetSession 후 새 이름을 검사한다. 이동 회귀의 EMPTY 노드 픽스처에는 현재 공용 보스 판정 포트도 명시했다.

Maker Refresh의 build Error 0과 20:41:37의 `JOURNAL_SAFE_CLONE_PASS keys=4 unique=true reuse=true native=true cleanup=true`를 확인했다. 기존 UI 템플릿을 바인딩한 뒤 콜론이 있는 경로 키 네 개로 실제 네이티브 표식을 생성·재사용하고 검사 표식만 해제했다. 이 결과는 Clone·이름·이벤트 정리 검증이며 실계정의 전체 노드 이동·전투 왕복 재현이나 화면 육안 검증으로 확대하지 않는다.

## 시간가속기 통합·상점 가격 (2026-10-04)

승급·스카우트 즉시완료권을 시간가속기로 통합했다. 저장 ID는 `promotion_speed_ticket`·`promotion_speed_ticket_free`를 유지하며 구 스카우트 권을 출처별로 1:1 합산한다. 구 우편·상품 지급 ID도 같은 공용 잔액으로 연결하고, 지급 전의 이름·아이콘 조회도 공용 품목을 사용한다. 두 사용처 모두 1개를 소모하며 승급은 남은 시간과 무관하게 READY가 된다. 아이콘은 기존 승급권 RUID다. 현행 가격은 시간가속기 결정 2/토큰 2,000, 토큰 스카우트권 1,000, 외형 변경권 결정 10/토큰 5,000, 정원 확장 결정 5다.

작성 메서드 기반 승급·마이그레이션·구 지급/표시 호환 13건, 스카우트 완료 6건·확인 팝업 4건·정책 및 구매 9건·추가 수령 정책 7건·작업 영수증 결속 4건이 통과했다(중복 실행 제외 43건). UIBuilder에서 ScoutInstantChip/ThemeIcon의 기존 승급권 RUID를 확인했고 lint Error는 0이다. Maker 최종 build Error 0을 확인했다. 20:16:31의 `TIME_ACCELERATOR_SERVER_PASS merged=11 idempotent=true originPreserved=true prices=6 cashGrant=1 tokenGrant=1 detached=true`는 분리된 서버 데이터로 합산 재실행·출처 보존·6개 가격·각 구매 1개 지급을 확인한 결과이며 실제 계정 구매를 실행한 검증은 아니다. 계정 로드의 `TIME_ACCELERATOR_MERGED amount=5`도 확인했다.

Navigate(OPEN_SCOUT)의 TRANSITION_DONE은 확인했으나 후속 검사 전에 화면 소유권이 바뀌거나 Play가 종료돼 UI 실화면 검증은 완료하지 못했다. 초기 분리 구매 검사에서 정책 차단 코드에 잘못 전달한 OK는 빈 문자열로 정정한 후 위 성공 로그를 확보했다. 전체 로케일 감사·재생성 --check는 다른 로케일 파일의 기존 정렬·영문 빈 값·경로 문제로 통과하지 않았으며 변경한 품목/키에 해당하는 감사 오류는 0이다. 이 결과를 전체 출시 감사나 실계정 소비·보상 검증으로 확대하지 않는다.

## 배치 준비 → 전투 시작의 배경 유지 (2026-10-04)

같은 NODE 화면에 대한 ForceBase/SetScreen 재진입이 공통 Backdrop을 다시 켜고, BeginWithCompletion의 Stop/ApplyCombat이 던전 배경을 복원·재적용하던 경로를 제거했다. 준비 세션의 보드와 테마는 유지하며 이전 재생 작업·타이머만 정리한다. 실제 화면 이탈·다른 세션·다른 테마는 기존 해제와 초기화를 유지한다.

작성 메서드 기반 시작·인트로·세션 해제 회귀 8건과 테마 유지·보스 조명 교체·기본 렌더러 복원 회귀 4건이 통과했다. 전체 기존 파일 실행에서는 별도 튜토리얼 게이트 포트와 던전 선택 BackgroundClip 변경을 반영하지 않은 테스트 픽스처 실패가 있어 전체 통과로 보고하지 않는다.

Maker Refresh 후 build Error 0을 확인했다. 합성 준비 preview와 replay를 실제 Navigate(START_MANUAL_REPLAY) 경로로 전달하고 BASE/NODE의 TRANSITION_DONE을 확인했다. 19:37:21의 `CHK-PREPARED-HANDOFF-STABLE DONE samples=120 failures=0 enableChanges=0 active=true preparing=false layer=BASE screen=NODE`는 전환 전후 NodeScreen·PlacementBoardRoot의 활성 상태, 공통 Backdrop 비활성, 동일 배경 ImageRUID를 확인한 결과다. `PREPARED_SCENE_REUSED`와 `COMBAT_RETAINED`도 확인했고 해당 구간 실행 Error는 0이었다. 실제 계정의 START_COMBAT·전투 계산·보상 지급을 실행한 검증이나 육안 프레임 녹화는 아니다. 첫 합성 replay는 인트로 이후 첫 cue가 END라 즉시 종료돼 표본 구간에 지도 복귀가 포함되었으며, 유지 판정에는 CELL_MOVE 뒤 늦은 END를 둔 후속 실행만 사용했다.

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

2026-10-06 리그 승급 후 UI 확대 보고의 공통 경로 점검: 전환 유지 트리는 9분할 복원을 건너뛰지만 본문 재배치는 실행되어 보정 폭을 원본으로 재채택할 수 있었다. authored Lua 회귀에서 유지 화면의 첫 재배치에 버튼 폭이 294.39에서 370.36으로 변하는 실패를 확인했다. `UILargeScreenLayoutLogic`의 창/본문 준비와 `UISafeContentLayoutLogic`의 geometry 재측정 모두 유지 트리를 제외하고, 동일 루트 재진입은 유지 소유권 해제 후 최종 배치한다. 중첩 9분할은 자식부터 복원한다. 관련 회귀 27개가 통과했다(3개 테스트 모듈의 26개 전체 실행 및 이후 추가된 창/헤더 소유권 테스트 1개). 공식 UIBuilder로 읽은 실제 12개 본문 프로필 각각에 대해 유지 10회·복원 후 재진입 10회 동안 RectSize·UIScale·anchoredPosition·FontSize 불변을 확인했다. Maker Refresh 후 빌드 1339건 중 Error 0·Warning 81이었다. 현재 작업은 코드 검증 범위이며 Play/Navigate 및 비공개 출시의 실제 승급 후 화면은 검증하지 않았다.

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

`CLOSE_OVERLAY` · `OPEN_AUTO` · `OPEN_AUTO_CLAIM` · `OPEN_AUTO_REPLAY` · `OPEN_CHAMPIONS` · `OPEN_CHARACTER_META` · `OPEN_COMBAT_REPORT` · `OPEN_DIALOG` · `OPEN_DUNGEON_EXPEDITION` · `OPEN_EXPEDITION_PROFILE` · `OPEN_LEAGUE_ENTRY`(2026-10-23부터 본부 + 대전 팝업) · `OPEN_LEAGUE_MATCH_SETTLEMENT` · `OPEN_LEAGUE_STANDINGS_TRANSITION` · `OPEN_LEVEL_UP_SUMMARY` · `OPEN_LIFECYCLE` · `OPEN_LIVEOPS` · `OPEN_MAGIC_ENGRAVING` · `OPEN_MAILBOX` · `OPEN_MANAGEMENT` · `OPEN_MANA_REFINERY`(2026-10-26 마나 정제소) · `OPEN_MEMBER_DETAIL` · `OPEN_APPEARANCE` · `OPEN_MANAGEMENT_FOR_DISPATCH` · `OPEN_MANUAL` · `OPEN_MINIGAME_TEST` · `OPEN_OBJECTIVES` · `OPEN_OPERATIONS_ADMIN` · `OPEN_OPERATOR_COMMAND` · `OPEN_PRODUCT_HOME` · `OPEN_RETIREMENT` · `OPEN_REWARD_SUMMARY` · `OPEN_RULE_CODEX` · `OPEN_SCOUT` · `OPEN_SETTINGS` · `OPEN_SHOP` · `OPEN_SKILL_CHOICE` · `OPEN_TRANSFER_MARKET` · `OPEN_WORKSHOP` · `RESUME_AUTO_REPLAY` · `RESUME_MANUAL` · `RETURN_DUNGEON_EXPEDITION` · `RETURN_MAGIC_ENGRAVING_PARENT` · `RETURN_SKILL_PARENT` · `SHOW_AUTO_SETTLEMENT` · `SHOW_BASE` · `SHOW_EXPEDITION_LEVEL_UP` · `SHOW_MANUAL_SETTLEMENT` · `START_AUTO_BATTLE_REPLAY` · `START_LEAGUE_DUEL_REPLAY` · `START_MANUAL_REPLAY` · `START_MINIGAME_TEST` · `START_TOWER_REPLAY`

미등록 액션은 `DE-UI ROUTE_UNKNOWN` 경고만 남기고 조용히 무시된다.

문의 화면은 `OPEN_SUPPORT` → `MODAL/SUPPORT`, 운영 문의함은 `OPEN_SUPPORT_INBOX` → `MODAL/SUPPORT_INBOX`다. 완료 로그 후 `SupportInquiryUILogic.Wire`가 연결한 `Act("NOTICE"/"ATTACH"/"SUBMIT"/"ROW1"/"INSPECT")`를 사용한다. `INSPECT`는 `OPEN_OPERATIONS_ADMIN`으로 전환하고 서버 권한 확인 후 해당 문의 발신 계정의 읽기 전용 조회를 시작한다.

제작소는 `OPEN_WORKSHOP` → `MODAL/WORKSHOP`이다(2026-10-22). 완료 로그 뒤 `[VRF] WORKSHOP_RENDER operation=GetWorkshop gear=15`(2026-10-24 힐링 포션 3종 추가 전에는 12)로 서버 투영 수신을 확인한다. 화면 내부 조작은 `WorkshopUILogic.OnBeginPlay`가 버튼에 그대로 연결한 `Select(gearId)`·`Step(±1)`·`Craft()`를 직접 호출해도 된다. 2026-10-22 Maker에서 `tg_heal_potion_1`×2 제작 `CRAFT_OK owned=2`(광석 100→60, 메소 20000→16000), 같은 clientActionId 재요청 `CRAFT_REPLAY`(재차감·재지급 없음), 재시작 후 보유 2 유지를 확인했다.
마나 정제소는 `OPEN_MANA_REFINERY` → `MODAL/MANA_REFINERY`이다(2026-10-26). 완료 로그 뒤 `[VRF] REFINERY_RENDER operation=GetManaRefinery level=<n> slots=<n> meso=<판매 금액>`으로 서버 투영 수신을 확인한다. 화면 내부 조작은 `ManaRefineryUILogic.OnBeginPlay`가 버튼에 그대로 연결한 `OpenPicker(slot)`(빈 칸 +)·`PickResonator(id)`(카드)·`Equip()`·`Unequip(slot)`·`Sell()`·`Upgrade()`를 직접 불러도 된다. 근거 로그는 서버 `DE-REFINERY EQUIP|UNEQUIP ... banked=<n>|SELL low=.. mid=.. high=.. meso=..|UPGRADE level=<n>|REPLAY`와 `DE-PH3 ATOMIC_SAVE_OK reason=MANA_REFINERY_*`다. 생산 시간 확인은 Maker 테스트 계정에서만 서버 컨텍스트로 lifecycle 칸의 `sinceMs`를 과거로 옮겨 본다(운영 데이터 금지). 2026-10-26 Maker 실측: 하급 공명기 장착→3.5시간 경과 판매 `low=3 meso=300`(메소 53,322→53,622, 다음 마나석까지 남은 진행 유지), 상급 2시간 뒤 해제 `banked=2`→판매 20,000, 같은 clientActionId 두 번째 판매 `REPLAY`(메소 한 번만 증가), 업그레이드 Lv1→2(메소 30,000·하급 광석 100 차감, 2번 칸 열림), 오류 0건. ESC(`_UIScreenDismissLogic:Back()`, ESC 키 핸들러가 그대로 부름)는 공명기 선택창이 열려 있으면 `DISMISS source=ESC size=S owner=.../Window/Picker`로 선택창만 닫고, 다음 ESC가 `size=M owner=.../Window`로 화면을 닫아 `OPEN_PRODUCT_HOME`으로 돌아간다(해제 카탈로그 `patch_ui_dismiss_policy.cjs`). 플레이 직후 `DE-PH1 HOME_READY` 전에 진입하면 시작 흐름의 지연 본부 복귀(`deferredHomeReturn=true`)가 화면을 덮으므로 HOME_READY 뒤에 진입한다.
전술장비 사용(2026-10-22)은 화면 진입 뒤 핸들러를 직접 부른다. 출발 칸은 `TacticalLoadoutUILogic:OpenPicker(i)`·`Choose(kind, tier)`(OnBeginPlay가 칸·선택 버튼에 그대로 연결), 가방 맵 장비는 `TacticalBagUILogic:OpenDetail(i)` → `UseSelected()`, 전투 카드는 `TacticalHandUILogic:Use(i)`(카드 `ButtonClickEvent`가 그대로 호출)다. 근거 로그: `[VRF] DE-TACTICAL LOADOUT_PICK`·`DE-TACTICAL LOADOUT_CHARGED`(서버 차감), `[VRF] DE-TACTICAL MAP_USE`, `[VRF] DE-TACTICAL COMBAT_USE ... detail=healed:<명>:<합>|retreat`, `[VRF] DE-TACTICAL CARD_RESULT ok=true`, 연막은 `DE-LIVE-COMBAT COMPLETE ... winner=RETREAT`와 `RETREAT_STEP`/`RETREAT_MOVES`. 손패는 라이브 스트림이 `CombatStarted`가 된 뒤에만 켜지므로, 준비 화면이면 `_PlacementCombatPresenterLogic:StartPreparedBattle()`(시작 버튼 핸들러) 뒤에 사용한다. 2026-10-22 Maker 실측: 로드아웃 3칸 차감·투영, 정찰 하급 사용(턴 미소모), 라이브 몬스터전 힐 하급 tick 57 회복 2명, 연막 하급 RETREAT 후 직전 노드 이동·노드 점유 해제, 오류 0건. 같은 날 상급 연막(`tg_smoke_bomb_3`)도 실측: 제작 `CRAFT_OK`, 출발 `LOADOUT_CHARGED`, 라이브 몬스터전 tick 57 `winner=RETREAT`·`CLAIM_RELEASED reason=TACTICAL_RETREAT`, `RETREAT_MOVES granted=2`와 `TACTICAL_RETREAT_MOVES` 안내, 이동 N16→N19(남은 1회)→N18 `RETREAT_DONE`. 공유 보스 연막·자동 탐험 자동 사용·함정 발동은 Maker에서 아직 재현하지 않았다(리그 출전 화면 칸은 2026-10-23 제거)(테스트 계정은 자동 탐험 `AUTO_CLEAR_REQUIRED`, 리그 `LEAGUE_LEVEL_LOCKED`; 호스트 회귀 `tactical_gear_regression.py`).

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

치료 즉시완료 S 팝업(`FacilityDialog/CostConfirmPanel`, 2026-10-11)은 진행 슬롯의 [즉시완료] 버튼 핸들러가 부르는 `_FacilityClinicUILogic:SlotAction(n)`으로 연다(열기만으로는 메소를 쓰지 않는다. 차감은 [예]=`Confirm`뿐). 실제 진행 작업 없이 화면만 볼 때는 `OPEN_LIFECYCLE` 전환 완료 뒤 별도 실행에서 `DialogMode="INSTANT"`로 두고 `ShowDialog()`·`RenderDialog()`를 불러 패널 전환을 만든 다음 `RenderInstantQuote(true, 가격, 보유)`로 가짜 견적을 칠한다. 0.5초 시계 갱신(`Render`→`RenderDialog`)이 실제 스냅샷으로 다시 칠하므로, 화면을 유지하려면 칠한 직후 `Busy=true`로 두어 갱신을 멈추고 확인 뒤 `CloseDialog()`로 닫는다(Busy 해제 포함). 이 경로에서는 [예]를 누르지 않는다. 증거는 normal 로그의 `DE-CLINIC INSTANT_CONFIRM job=… known=… price=… gold=… short=… canConfirm=…`다.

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
- 전체 초기화 직후 이전 미리보기 응답은 `APPEARANCE_PREVIEW_DROPPED`로 무시됐으며 저장된 헤어 인덱스·실제 CostumeManagerComponent RUID가 일치했다.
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

## 정비 갤러리 프로필·음악 재배정 검증 (2026-10-04)

`patch_maintenance_gallery_profile.cjs`는 좌측 카드의 아바타·잠재력 별을 1.3배로 확대하고 이름 글자를 28로 키운다. 처음에는 자식 초상화만 옮겨 부모의 120 높이 마스크가 하체를 잘랐다. 최종 배치는 부모 마스크를 139로 확장하고 위 경계를 유지하며 초상화 전체를 이름 띠 위에 둔다. UIBuilder 재적용 경로에도 같은 패치를 연결했다.

Maker에서 Navigate(OPEN_MANAGEMENT)의 MODAL/MANAGEMENT 전환 완료 뒤 `MAINTMASK_FINAL_DONE checked=8 pass=true owner=MODAL/MANAGEMENT`를 확인했다. 8개 가상화 카드의 실제 GetWorldCorners로 초상화 사각형의 마스크 내부 포함과 이름 띠 위 배치를 검사했으며, 같은 검증 구간의 실행 오류는 0이다. 앞선 검사 스크립트에는 Name 자식을 중복 조회한 오류가 한 번 있었고, 경로를 바로잡은 재실행 결과만 최종 근거로 사용했다. 이는 픽셀 단위 육안 판독이나 물리 클릭 증거가 아니다.

우측 퀵 패널은 `name=신중한 케라`, 생성 이름 `대담한 Hael`, 개명 상태 `Hael`, 성격·외모 버튼 숨김, 숫자 스탯 숨김, 육각형 스트립 36개를 로그로 확인했다. 좌측 8개 카드 이름은 접두사 없이 표시됐고 글자 28·아바타/별 배율 약 1.3·별 y −93을 확인했다. 레벨 앵커는 좌측 상단 (0,1)이다. 이름 표시는 기존 nameSource=CUSTOM을 재사용하며 검증에서 실제 이름 변경 거래를 실행하지 않았다.

음악은 HOME=MAPLE_HOME(기존 관리 곡 `8d329b0f7c38425ea3865dd805facea9`), APPEARANCE=APPEARANCE_CHUCHU_LOBBY(이전 홈 곡 `6b68d1ba391643fab60cd5f726cad64c`)이다. Navigate(OPEN_APPEARANCE) 완료 후 해당 상태·RUID, Navigate(OPEN_MANAGEMENT) 완료 후 HOME 복귀 로그를 확인했다. 실제 가청 청취를 완료했다는 의미는 아니다.

관련 호스트 회귀 6건(음악 경로 1, 이름 표시 1, 신규 음악/카탈로그 2, 레이더/마스크 2)과 UIBuilder lint의 오류 없는 쓰기를 확인했다. 최종 Maker 빌드 오류 0·경고 74다. 전체 game_audio_integration_regression의 별도 7개 실패는 BGMStateLogic·UIPresentationFeatureCatalogLogic·BGMTrackData를 변경 전 HEAD 내용으로 읽는 대조에서도 동일하게 재현됐으며, 이번 음악 재배정의 통과 근거와 구분한다.


### 후속 갤러리 크기·상세 진입 보정

카드 이름은 28에서 23.8로 15% 축소했고 레벨은 좌측 상단 앵커·피벗 (0,1), 위치 (10,-6)으로 옮겼다. 우측 초상화·별·이름·레이더·상세 보기 버튼은 모두 직전 배치보다 20px 위로 이동했다. 상세 보기 버튼의 직렬화 Scale/UIScale은 0.4를 유지한다. 안전 영역 가로 확장 전 표시는 370×68, 입력 영역 높이는 88이며 가로 확장 후에도 버튼/패널 폭 비율은 370/430이다.

Maker Navigate(OPEN_MANAGEMENT)의 완료 로그 뒤 `GALLERYFINAL2_BUTTON`은 panel=543.8919, visual=468×68, ratio=0.8604651, scale=0.4, enabled=true를 확인했다. Avatar y=253, AbilityRating y=106, Name y=40, Radar y=-150, Detail y=-359와 카드 글자 약 23.8·레벨 위치 (10,-6)·입력 높이 88을 로그로 확인했다. `GALLERYFINAL3_CARD_STAYS ... screen=MANAGEMENT`는 같은 카드에 ButtonClickEvent를 두 번 전달한 뒤의 결과다. 우측 Detail의 ButtonClickEvent만 전달한 뒤 `TRANSITION_DONE action=OPEN_MEMBER_DETAIL layer=MODAL screen=MEMBER_DETAIL immediate=true`와 `GALLERYFINAL3_END ... mode=DETAIL tab=OVERVIEW`를 확인했다. 두 검증 구간의 실행 오류는 0이다. 콜백 및 상태 검증이며 물리 마우스 입력이나 픽셀 육안 판독 증거는 아니다.

첫 안내의 OPEN_MAGE_DETAIL은 `MANAGEMENT.DETAIL:char-mage`를 사용해 마법사 선택 후 우측 상세 보기 버튼으로 강조와 바인딩을 옮긴다. 한국어·영어 안내도 같은 경로로 바꿨다. 실제 신규 계정의 전체 안내를 플레이한 검증은 아니며, 해당 선택·대상 전환·상세 진입은 작성된 메서드의 호스트 회귀로 검증했다. 갤러리 기하 회귀 3건과 온보딩 순서·진입 회귀 6건 통과, 최종 Maker 빌드 오류 0·기존 경고 74를 확인했다.


### 정비·창고의 미선택 진입 (2026-10-04)

등록된 OPEN_MANAGEMENT/OPEN_WAREHOUSE 진입, MANAGEMENT 내부 탭·창고 분류 변경 및 ManagementAdapter의 방문 복귀는 대원/장비/성장 아이템 선택과 상세 DTO를 비운다. BuildDynamicSelections와 SelectEquipmentCategory는 첫 항목·장착 장비를 자동 선택하지 않는다. SelectedGrowthSlotIndex=0은 미선택이며 같은 탭의 데이터 갱신은 직접 선택했던 아이템 ID만 유지하고 그 아이템이 사라지면 비운다. 명시 대원을 전달하는 MEMBER_DETAIL/외모 편집의 대상은 유지한다.

Maker Navigate의 MODAL/MANAGEMENT 완료 뒤 BROWSE_EMPTY_GALLERY는 id=빈 값·quick=false·members=8·loading=false, 카드 ButtonClickEvent 뒤 BROWSE_EMPTY_PICKED는 선택 ID·quick=true였다. 교관/캐릭터 버튼 왕복과 홈/정비 재진입은 각각 BROWSE_EMPTY_TAB_RETURN/BROWSE_EMPTY_REENTER에서 id=빈 값·quick=false였다. 우측 Detail 버튼으로 MEMBER_DETAIL 진입 후 실제 Back 콜백의 RESTORE_L_HISTORY와 HISTORY_RESTORED location=MANAGEMENT 완료를 확인했고 BROWSE_HISTORY_RETURN은 id=빈 값·quick=false·loading=false였다.

창고는 BROWSE_WAREHOUSE_ENTRY에서 item=빈 값·panel=false, 실제 SelectItem 콜백 뒤 panel=true였다. WEAPON→ARMOR→WEAPON은 CATEGORY_RETURN item=빈 값·panel=false였다. CONSUMABLE 진입은 count=2·selected=0·panel=false였고 SelectGrowthSlot(1) 뒤 selected=1·panel=true, MATERIAL→CONSUMABLE 복귀는 selected=0·panel=false였다. 홈에서 창고 재진입한 REENTER도 item=빈 값·selectedGrowth=0·panel=false·storagePanel=false였으며 세 Maker 검증 구간의 실행 오류는 0, 최종 빌드 오류 0·기존 경고 74다. 버튼 이벤트/등록 콜백·엔진 상태 확인이며 물리 마우스 클릭 검증은 아니다.

owned_item_catalog_visibility_regression.py의 MaintenanceBrowseSelection 신규 4건은 미선택 유지·직접 선택 보존·탭 이동·장비 분류·아이템 재정렬/제거·구형 방문 선택 무시를 검사하여 통과했다. 전체 파일의 기존 3건은 테스트 대역의 _SlicedButtonPresentationLogic/HandleChildSkillMutationResult/_InventoryOperationCatalogLogic 누락으로 실패하며, 변경한 7개 유지보수 소스를 HEAD로 읽는 대조에서도 같은 3건이 재현됐다. 신규 선택 회귀와 Maker 결과를 전체 파일 통과로 확대하지 않는다.


### 흰색 상세 바탕 유지·카드 아바타 추가 이동

미선택 진입의 의도는 바탕 숨김이 아닌 내용 비움이다. `SetQuickContentVisible`은 정비 Quick 루트와 흰색 배경을 유지하고 이름·레벨·별·그래프·상세 버튼만 선택 여부로 표시한다. 초상화는 미선택 때 숨기기만 하고, 켜는 것은 `RenderQuickPanel`의 `ApplyVisible`이 외형 적용을 마친 뒤에만 한다(먼저 켜면 기본 맨몸 아바타가 약 0.5초 보였다, 2026-10-17). Quick 전체를 순차 채움/등장 대상으로 올리지 않는다. 창고 CurrentPanel과 GrowthItemTooltip도 루트/배경을 유지하며 이름·아이콘·능력치·각인·설명·작업 버튼만 숨긴다. 텍스트와 배경을 공유하는 GrowthItemTooltip에서는 TextGUIRendererComponent만 선택 여부로 켜고 SpriteGUIRendererComponent는 유지한다.

왼쪽 카드의 Portrait 위치는 y 1.5→-4.5로 6px(확대 높이 130의 약 5%) 내렸다. 부모 마스크는 그대로 유지하며 초상화 중심은 카드 기준 y 34, 발 기준선은 이름 띠 상단 y -31이다. 빌더의 재적용 경로도 같은 위치를 보존한다. 기하 회귀 3건과 미선택/흰색 바탕 회귀 5건이 통과했고 UIBuilder lint 오류 0을 확인했다.

Maker OPEN_MANAGEMENT 완료 뒤 FRAME_GALLERY2_EMPTY는 frame=true·sprite=true, name/avatar/radar/detail=false·선택 ID 빈 값이었다. 카드 이벤트 뒤에도 frame=true를 유지하면서 name/radar=true였고 Portrait y=-4.5·scale 약 1.3을 확인했다. OPEN_WAREHOUSE 완료 뒤 FRAME_WAREHOUSE2_EMPTY는 frame/sprite=true, title/icon/stats/engraving/dismantle=false였고 아이템 선택 뒤 frame=true·title/icon=true였다. 별도 FRAME_STORAGE3는 소유권 MANAGEMENT·GROWTH_ITEMS에서 frame/sprite=true, name/icon/desc/action=false를 확인하고 아이템 선택 뒤 frame=true·name/desc=true 및 DONE을 기록했다. 정비·소모품 최종 검증 구간 실행 오류 0, 빌드 오류 0·기존 경고 74다. 첫 검사 스크립트는 Quick에 없는 CanvasGroupComponent를 조회해 중단됐으며 nil을 확인한 재실행만 성공 근거로 사용했다. 실제 마우스 클릭과 픽셀 육안 판독 증거는 아니다.


### 2026-10-04 스카우트 확인창·임무 배경 입력 검증

`Navigate("OPEN_SCOUT", "")`의 16:18:23 `TRANSITION_DONE layer=MODAL screen=SCOUT` 이후 `SCOUT_FINAL_OWNER=SCOUT`을 확인했다. 16:18:27 실제 시작 버튼의 ButtonClickEvent 콜백은 `SCOUT_CONFIRM`과 `스카우트를 보내시겠습니까? / 스카우트권 / 1장이 소모됩니다.`를 표시하고, 아니오 콜백 뒤 `pending=false`였다. 빈 슬롯은 `icon=false`, 안내 문구 한 줄, y −12였다. 16:12:30 시작 확인창의 ScoutPanel=true·기존 Panel=false와 상단 권 아이콘 일치를 확인했다.

16:13:24 격리한 클라이언트 작업 `SCOUT_UI_VERIFY`로 탐색 UI를 검사했다. 대원 아이콘=true·시작 버튼=false·즉시완료 버튼=true, x=0, `대원을 탐색중입니다.` 다음 줄 남은 시간이었다. 실제 즉시완료 버튼 콜백이 `대원 탐색을 즉시 완료하시겠습니까? / 즉시완료권 / 1장이 소모됩니다.`와 상단 즉시완료권 아이콘을 표시했다. 취소 뒤 원본 snapshot과 슬롯을 복구했고 PendingInstantScoutJobId는 빈 값이었다. DataRef 객체의 직접 동등 비교는 RUID 일치 판정에 쓰지 않았다. 16:14:08 ImageRUID.DataId를 읽어 빨간 안전 버튼 `580795061026453ab8799b90fd1acbb4`를 확인했다. 시작 질문·권 이름·소모 문구의 네이티브 텍스트 필요 너비/높이는 각 Rect보다 작았다. 계정의 예/권 소비·서버 저장은 실행하지 않았고, 기존 요청 연결과 확인 시점 재검사는 호스트 회귀 4건으로 검증했다. 기존 지역 정책 countdown 회귀도 1건 통과했다.

임무 창은 15:46:47 `Navigate("OPEN_OBJECTIVES", "")` 완료 후 `OBJECTIVE_BG_STATE owner=OBJECTIVES windowButton=false catchesInput=true`를 확인했다. 탭·닫기 버튼은 유지했고 AchievementTab→ACHIEVEMENT·QuestTab→QUEST 콜백 로그가 남았다. 배경 자체에는 버튼 색상 전환이 없다. UIBuilder 정적 검사에서 슬롯 버튼 너비 300/터치 높이 88·기존 시설 Panel UUID 보존·ScoutPanel 무버튼 배경·임무 Window RaycastTarget=true를 확인했다.

Maker 빌드 오류 0건(경고 74건). 이번 스카우트 키 8개는 공식 로케일 라우팅의 LocaleEconomyData에 등록했으며 해당 키·본부/경제 카탈로그의 번역 검사 실패는 없다. 전체 로케일 감사에는 다른 화면의 기존 정렬·미번역 등 87개 실패가 남아 전체 통과로 보고하지 않는다. 확인 스크립트의 초기 화면 소유권 불일치 관찰과 잘못된 GetPreferredWidth/Height 무인자 호출 결과는 근거에서 제외했다.


### 2026-10-04 소모품 출처 접두사 제거·제한 사용자 상세 수량

무료/유료 ID 쌍은 스카우트권·스카우트 즉시완료권·승급 즉시완료권·전승 보조제·혼돈 주문서·정제석 6종이다. `_free` GrowthItemCatalogData의 이름/설명은 기본 ID 행과 동일한 키를 쓰고, 기존 RuleCodexEntryData ITEM 6행은 그 두 필드만 투영했다. 일반 상점/지갑/상품 지급/Entitlement/호환 free_name 문구도 접두사 없이 표시한다. ResourceLedgerData·드롭 CSV 해시·PaidRandomConsumablePolicyLogic 해시와 가격·실제 grantItemId·지급량·기타 경제 필드가 작업 전과 동일함을 호스트로 확인했다. 기준 자료는 시스템 임시 폴더의 `codex-neutral-consumable-before-20261004.json`이며 영구 근거로 강제 추가하지 않았다.

17:25:09~10 Maker의 실제 GrowthItemCatalogLogic 이름/설명 조회에서 6종의 기본/무료 이름·기능 설명이 동일했고, RewardAcquireCardPresenterLogic.BuildCards의 6개 무료 ID 이름에도 접두사가 없었다. CountsText는 정상 정책에서 `보유 5개 / 보유 9개`, 확정된 제한 상태에서 `무료 3 · 유료 2 / 무료 5 · 유료 4`였다. SelectCost의 합성 입력 결과 free=3·paid=1로 무료 우선 계획을 확인했으며 실제 권을 차감하지 않았다.

초기 실제 화면 probe는 HoverArea가 없어 LEA-2007을 냈다. UIBuilder로 기존 툴팁 부품 8개를 복구하고 프로젝트 빌더 정책에서 누락 시 자동 복구하도록 했다. 이어 발견된 권 툴팁의 `차원결정` 잘못된 명칭은 BuildTicketText의 `ui.random.tooltip_paid/free` 2개 전용 키로 수정했다. 이 두 실패 관찰은 완료 근거에서 제외한다.

최종 로그는 `ITEM_DISPLAY_FINAL_BEGIN`(17:32:50)과 Navigate OPEN_SCOUT의 TRANSITION_DONE layer=MODAL screen=SCOUT, `ITEM_DISPLAY_FINAL_OWNER=SCOUT`(17:32:53) 이후를 사용한다. 정상 상태(paidAllowed=true)는 두 칩의 hover=false·tooltip=false, API true에 대응하는 READY+paidAllowed=false 합성 상태는 hover=true·tooltip=true와 `유료 2개\n무료 3개` / `유료 4개\n무료 5개`였다. 17:32:54 6종의 중립 이름 equal=true·상태 복구 restored=true를 확인했다. 최종 구간 Error는 없고 Maker 빌드 오류 0건·경고 74건이다. 물리 마우스 이벤트·실제 API 호출 국가 판정·계정 권 소비·저장 검증으로 확대하여 주장하지 않는다.

관련 기존 정책 UI 호스트 회귀 7건 통과 후, 명칭 수정이 닿는 hover/tap/갱신/해제 사례를 추가 재실행해 1건 통과했다. 빌더 메모리 검사에서 부품 제거 후 복구·기존 칩 UUID 유지·숨김 기본값·재적용의 동일성을 확인했다. 전체 도감 생성기는 다른 LocaleOperationsData/LocaleAdventureData의 기존 정렬·EN 누락으로 실행 전 차단되었으므로 전체 생성/도감 검사를 통과했다고 보고하지 않는다. 이번 경제 이름·설명·KO source·키 등록 감사 실패는 0건이고 전체 로케일 감사의 다른 87개 실패는 별도 작업으로 남는다.


### 2026-10-04 던전 테마 BGM 음원 공유

BGMTrackData의 THEME_FOREST/SNOW/LAVA/RUINS/CANYON 5행은 협곡 음원 `7586bf26fa90474fa04bf5d4204c30ce`·시작 0초를 사용한다. 5개의 stateKey·trackId와 테마 선택 코드는 유지했고, 유적의 이전 시작 10초만 새 음원에 맞춰 0초로 바꿨다. 테마 외 행·음량·가중치·활성화 여부를 보존했다.

Maker 18:33:53 `THEME_MUSIC_BEGIN ready=true states=20`과 5개 `THEME_MUSIC_SLOT`에서 서로 다른 MAPLE_THEME_* ID·동일 RUID·start=0을 확인했다. 18:33:54 THEME_FOREST 재생 선택 로그 이후 18:33:56 5개 `THEME_MUSIC_SELECTED`의 CurrentState가 각 테마로 바뀌며 CurrentRuid·PlaybackStartSeconds는 동일했고 기존 HOME을 복구했다. UI 화면을 직접 열거나 실제 던전 진행·가청 청취를 검증했다고 주장하지 않는다. 관련 호스트 3개 사례(시작 위치/반복의 향후 개별 설정 지원, 잘못된 시작 위치 거절·5행 보존, 로딩 종료 후 5테마 선택) 통과·Maker 빌드 오류 0건이다. 초기 로딩 사례의 호스트가 전역 화면/로딩 필드만 바꾸고 명시적인 BGM 포트를 보내지 않아 실패했으며, 현재 Coordinator/Loading 생산자와 같은 ApplyNavigation/SetLoadingMode 입력을 연결한 뒤 재실행했다.


### 2026-10-04 초기 로딩 95% 부근 막대의 중간값 제거

SetProgress가 FillAmount=ratio를 쓴 다음 ImageRUID/카탈로그 조회를 거쳐 `(100+1972*ratio)/2172`를 다시 쓰고 있었다. ratio=0.95의 보정 전 값은 실제 본체에서 `(2172*0.95-100)/1972=0.9956389`에 해당한다. 렌더러 속성 setter와 조회 사이의 상태를 관찰하는 회귀가 수정 전 `renderer saw 2 fills for one update`로 실패했고, 지역 변수에서 계산한 뒤 최종 값을 한 번만 쓰게 변경한 후 통과했다. 화면에서 발생한 0.5초의 실제 중간 프레임까지 포착했다고 주장하지 않는다.

관련 호스트 4건 통과: 한 갱신의 보정 전 값 비노출·95/99/100 및 다른 그림, 낮은 후속 값의 진행률 되돌림 금지, 마지막 레이아웃 준비 전 99% 유지, 그림 여백/퍼센트/진행률 일치. Maker 빌드 오류 0건·경고 74건. 실제 Play의 STARTUP 로그는 19:02:35 FINISH_START 약 97.02%→REVEAL/암전으로 완료했다. 부착 시점에는 첫 로딩이 끝나 연속 tail sampler의 samples=0 결과는 성공 근거로 쓰지 않았다. 초기 Play 전환 중 unavailable 실행은 미실행으로 구분했다.

19:04:16 네이티브 바에 95/99/100을 순서대로 전달한 격리 검사에서 FillAmount는 0.90856355/0.94488031/0.95395947, 본체 진행률은 0.95000002/0.99000001/0.99999998, 텍스트는 95%/99%/100%였다. anchoredPosition.x=0·RectSize.x=1824는 세 값에서 동일했다. 이 검사는 초기 로딩이 끝난 뒤 숨은 부품의 수치 검사이며 시각적 프레임 재현으로 확대하지 않는다. 원래 진행률·FillAmount·텍스트·바 활성 상태를 복구했다.


### 2026-10-04 버튼 호버 효과음 비활성화

AudioCueData의 `UI_HOVER`(짧은 UI 클릭음, RUID `1fa0de3717d94d6392bf15890ef5f2e7`) 한 행의 enabled만 false로 변경했다. 같은 cue를 쓰는 pointer enter/휠 요청은 기존 AudioCueLogic.enabled 게이트에서 재생하지 않으며 이벤트 상태 추적·툴팁·클릭/드래그/확정 소리는 유지한다. 다른 cue 행·필드는 동일하다.

기존 동적 버튼 연결/중복 방지/구독 해제 호스트 회귀 1건 통과. 별도 실제 authored UIAudioFeedbackLogic.BindTree의 합성 엔티티 hover 콜백을 실행해 소리 0회·UI_HOVER 직접 요청 false·UI_CLICK_PRIMARY 1회·해제 후 구독 없음도 확인했다. 실제 청취나 물리 마우스 검증으로 확대하지 않는다.

Maker Refresh의 Build Console에는 이번 CSV 수정과 별개인 MonsterSkillCatalogLogic.PreviewNumber의 nested string.gsub 타입 오류(LEA-1103, string/integer) 2건이 나타나 추가 런타임 검증을 중단했다. 해당 별도 카탈로그 작업은 변경하지 않았고 Maker를 edit 상태로 돌려 놓았다. 이번 작업에서 빌드 오류 0건을 주장하지 않는다.


### 2026-10-04 테마별 전투 바닥 교체

전투 대기·전투의 COMBAT_BACKDROP를 숲 A_claude/02_forest.png(cd4c79afc9174f04bd8c54215ce5ccc6), 협곡 A_claude/01_canyon.png(f6cc23f540b04d9c94944b942805f784), 용암 사용자 지정 B_codex/02_forest.png(6b9700273e284db8ae6896caf2490288)로 등록했다. 모두 D3vBO 그룹 저장소에 원본 PNG를 업로드했다. 노드 탐험 MAP_BACKDROP는 보존하며 전용 전투 행이 없는 테마는 기존 배경을 쓴다.

작성 메서드 기반 회귀 4건(전 등급·테마 별칭·대기/전투 공유, 준비 장면 유지, 보스 조명, 종료 복원)이 통과했다. 전체 테마 회귀의 기존 던전 선택 취소 픽스처 실패는 이전 BackgroundClip 변경과 불일치하며 전체 통과로 보고하지 않는다. 최신 Maker Refresh는 Stop 직후 Play가 다시 켜져 unavailable을 반복 반환했다. 이전 공용 숲 단계의 COMBAT_APPLIED 로그는 최종 테마별 변경의 실행 증거로 사용하지 않는다. 후속 아래 명령 응답 경로 검증에서 최신 Refresh와 숲 준비→재생 배경 유지, 협곡·용암 준비 화면의 엔진 ImageRUID 확인을 완료했다.


### 2026-10-04 명령 응답 경로의 준비 보드 유지

직접 Navigate 검증에 앞선 실제 SupportPresentCommandResult의 REPLAY 응답 분기가 ReleaseCombatPresentation을 호출해 준비 보드·NODE·테마를 해제하던 경로를 수정했다. 지도 활동 정리는 유지하며 새 준비/재생의 보드 초기화는 기존 재생 시작부가 판단한다. 정산 등 실제 이탈의 해제도 유지한다. 작성 메서드 회귀의 신규 명령 응답 검사는 수정 전 prepared screen teardown으로 실패했고 수정 후 기존 시작·인트로·세션 검사를 포함해 9건 통과했다.

Maker Refresh 빌드 오류 0. START_MANUAL_REPLAY 준비 진입의 BASE/NODE 전환 완료 뒤, 원래 설치된 지도 context를 복사하고 요청 phase/bridge 포트만 격리해 합성 START_COMBAT 응답을 실제 SupportPresentCommandResult로 전달했다. 20:50:41 REPLAY_STAGE_HANDOFF·PREPARED_SCENE_REUSED·COMBAT_RETAINED·TRANSITION_DONE·INTRO_COMPLETE에 이어 20:50:43 COMMAND_CHECK samples=120 failures=0 art=cd4c79afc9174f04bd8c54215ce5ccc6 active=true preparing=false layer=BASE screen=NODE를 확인했다. 엔진 활성/가시성 계층, 배경 RUID, 조상 CanvasGroup 알파를 전환 전후로 검사했고 원래 context는 즉시 복원했다. 해당 최종 구간 실행 오류 0이며 실제 계정 START_COMBAT 요청·저장·보상 지급이나 픽셀 녹화 검증은 아니다.

첫 검사에서 NodeScreen에 없는 CanvasGroup을 직접 읽은 오류와, 합성 replay의 빈 drops 배열 재인코딩 오류는 성공 근거에서 제외했다. 검사 타이머는 Play 종료로 정리했고, CanvasGroup이 존재하는 조상만 검사하며 빈 drops 필드를 생략한 재실행만 최종 증거로 사용했다.

20:52:08 협곡 준비 Navigate 완료 후 20:52:34 CANYON_ART layer=BASE screen=NODE art=f6cc23f540b04d9c94944b942805f784 visible=true, 20:52:35 용암 준비 Navigate 완료 후 20:52:57 LAVA_ART layer=BASE screen=NODE art=6b9700273e284db8ae6896caf2490288 visible=true를 확인했다. 세 테마 카탈로그의 실제 반영 확인이며 협곡·용암의 실전 전투·육안 이미지 품질 검증은 아니다. 최종 빌드 Error 0, 20:50:40 이후 최종 검증 구간 실행 Error 0이다.

### 2026-10-04 던전 지도 대원 체력 연출

좌측 카드의 Sliced 체력바에 기존 UIFilledProgressBar 회복/피해 잔상을 연결하고, 표시용 currentHp/maxHp 차이를 전투의 DamageNumberPresenterLogic 글꼴·상승·축소·페이드로 표시한다. 최초 기준값·최대 체력 변경은 숫자를 만들지 않으며 반복 snapshot과 세션 종료를 정리한다. 관련 호스트 회귀 7건(지도 회복/피해/연속 변경·종료, 실제 서버→클라이언트 표시 DTO, 기존 전투 회복, 공용 게이지 복구)이 통과했다. Maker 최신 빌드 Error 0.

21:58:32 OPEN_MANUAL의 MODAL/MANUAL_DUNGEON 전환 완료 뒤, 읽기 응답 context만 일시 격리하고 합성 체력 DTO를 실제 PresentManual 포트에 전달했다. 21:59:13~14의 MAP_HP_NATIVE 로그에서 최초 50% 폭 77, 초록 +22(RGBA 0.35/1/0.6), 빨간 -32(1/0.35/0.28), 피해 잔상 폭 110.88→94.54→61.60, 중복 표시의 숫자 추가 없음, ClearMapHpPresentation 뒤 숫자 없음·애니메이션 비활성화를 확인했다. context는 DONE restored=true로 복원됐고 이 검사 구간 실행 Error 0이다. 회복의 첫 네이티브 관찰은 이미 최종 폭 110.88이므로 중간 프레임 확인으로 주장하지 않으며 회복 곡선은 호스트 회귀로 확인했다. 실제 야영/이벤트 계정 명령·저장·픽셀 영상 검증은 아니다. 이후 회복 중간값 추가 실행은 Maker가 편집 모드여서 unavailable로 미실행됐으며 성공 근거에서 제외한다.

### 2026-10-04 조우 잠금 경고와 발자국 방향·밀도·문구

유휴 잠금 복구가 SQUAD 조우와 LiveAuto JobId의 정상 입력 잠금을 오인하지 않도록 제외했다. 노드 배지는 최근 공개 구간 방향으로 회전하고 핏방울은 역회전으로 똑바로 유지한다. 긴 간선 띠의 12개 제한을 제거했으며 회색 띠는 내 최근 이동 방향을 우선한다. 툴팁 첫 문장은 내 흔적/상대 선명·흐릿·시기 미상을 간결하게 구분한다. 미감지 경로는 추가 공개하지 않는다.

호스트 journal 회귀 40건과 live trace age 2건의 최종 사례별 검사가 통과했다. 최초 전체 실행의 기존 대역 누락(Publish/ObserveManual) 6건 및 후속 실행의 BloodDrop UITransform 대역 누락 1건은 대역 보완 후 실패한 사례를 재실행해 통과했다. 다른 게임 구현을 바꿔 우회하지 않았다. Maker Refresh 및 Play 후 Build Error 0.

22:40:44 OPEN_MANUAL 전환 완료 뒤 격리된 실제 SupportPoll에서 22:43:10 ENCOUNTER_LOCK polls=5 recovered=0, 조우 해제 후 STALE_LOCK recovered=1을 확인했다. 이후 Maker 종료로 첫 발자국 검사는 중단됐으며 성공 근거에서 제외한다. 다시 22:46:43 MODAL/MANUAL_DUNGEON 전환 완료 후 공개 그래프·흔적 합성 DTO를 실제 RenderFootprints에 전달했다. 22:47:48 RED nodeRotation=-225 edgeRotation=-45 steps=28 bloodRotation=225, GREY rotation=-45 color=RGBA(0.650,0.650,0.650,1.000) traces=3 및 네 종류의 한국어 문장을 확인했다. SECOND_DONE ok=true restored=true error=nil 뒤 표식 세션을 정리했다. 해당 구간 실행 Error 0이며 실제 계정 조우 명령·저장·물리 hover·픽셀 영상 검증은 아니다. 메이커는 편집 모드로 종료했다.


### 2026-10-05 발자국 공용 틱·무방향 간선 표시·연결 구간 삭제

createdTick/expiresTick과 ageTicks로 공용 elapsedTicks를 사용한다. 기본 30틱, 최저 20틱(테마 전), 기존 행동·고갈·테마·스킬 단위는 10틱으로 환산하며 0~20틱은 RECENT, 21틱부터 OLD다. 매 AdvanceDungeonTick에서 원본과 intel을 정리하고 RAM 경계 실패 시 참조까지 복원한다. 발견한 무방향 segment 끝점은 정렬해 전달하며 실제 from/to는 등급으로 제한한다. REMOVE_TRACE는 현재 노드에 연결된 자기 구간의 양 끝 원본만 지운다. UI는 24×40, 보폭 기준 64, 간선 옆 오프셋 0, 최대 12개를 사용하며 반복 구간의 중복 노드 발자국 이미지를 숨긴다.

호스트 최종 사례별 회귀 49건(journal 40, live tick age 2, 신규 tick/표시/삭제/호환/롤백/설명 7)과 저장 코덱 19항목이 통과했다. 최초 48건 실행은 신규 presence 입력에 hiderSense가 빠져 방향 등급이 된 1건만 실패했고 입력 보완 후 해당 실제 메서드 재검사가 통과했다. 스킬 설명의 서버 전용 GetInteger를 클라이언트에서 읽어 0틱이 된 실행을 발견해 public ExpeditionPresentationRuleData 환산으로 수정했다. 이후 public/server 환산 일치 및 -10/-20틱 설명 회귀를 추가했다. 최신 Maker Refresh/Play 후 Build Error 0.

05:56:13 서버 합성 run의 TRACE_TICK_NATIVE 로그에서 move=30/combat=50/farm=40/exhaustedForest=50, PRESENCE canonical=N1:N2/directionKnown=false, birth=100/expiry=130/recentThrough=120/oldAt=121/turn=999/historyPreserved=true, LOCAL_CLEANUP incidentRemoved/distantPreserved/rivalPreserved 및 SERVER_DONE을 확인했다. 실제 계정 명령·저장 없이 작성 도메인을 실행한 검사다.

05:57:38 OPEN_MANUAL의 MODAL/MANUAL_DUNGEON 전환 완료 뒤 실제 RenderFootprints에 합성 DTO를 전달했다. 05:59:30 UI_UNKNOWN count=4/width=24/rotation=-63.43495/first=(48,24)/stride=53.66563/nodeFootprint=false와 방향 미상 한국어 문구, UI_AGE의 21틱 전, UI_CAP=12, CLIENT_DONE ok=true/restored=true/error=nil을 확인했다. 클라이언트 스킬 설명도 UI_SCALE=10 및 SKILL_FIXED=-10틱으로 확인했다. 이 최종 구간 실행 Error 0. 픽셀 영상·물리 hover·실전 이동을 확인했다고 확대하지 않는다. 원래 요청 context와 표시 세션을 복원·정리했고 Maker는 Stop으로 편집 모드에 돌렸다.

### 발자국 노드 겹침 방지 검증 (2026-10-05)

호스트 탐험일지 회귀 40건과 틱·발자국 기하 회귀 9건을 통과했다. Maker Refresh 후 Build Error 0. 실제 네이티브 NodePrefab(92×88)과 Vector2를 사용하는 FootprintPositions를 가로·세로·사분면 대각선·장거리·짧은 간선·중간 노드 9개 조건으로 실행했으며 FOOTPRINT_EDGE_ONLY NATIVE_DONE cases=9 markers=24 nodeSize=92x88 overlap=0 shortAndCrossing=omitted, RESTORED ok=true error=nil 로그를 확인했다. 장거리 12개 제한과 노드 여백을 확인한 기하 검증이며 실제 화면/포인터 검증과 구분한다. OPEN_MANUAL 화면 전환 시도는 외부 Play 종료로 완료 로그를 확인하지 못했고 화면 검증 결과로 인정하지 않았다.

### 지도 미니 아바타 좌우 방향 검증 (2026-10-05)

SupportAnimatePartyMarker의 실제 이동 시작·타이머 완료 경로와 네이티브 PartyMarker/Avatar의 AvatarGUIRendererComponent.FlipX를 임시 프레젠테이션 컨텍스트로 검사했다. 오른쪽 이동은 Walk 호출 전에 true, 왼쪽 자동 관전 이동은 false, 수직 이동은 직전 좌우 상태 유지, 타이머 종료 후 Stand에도 방향 유지. MARKER_FACING_NATIVE DONE walkCalls=4 arrivalPreservesRight=true와 RESTORED ok=true error=nil 로그를 확인하고 타이머·컨텍스트·반전값을 복원했다. 화면 진입/픽셀 검증은 아니며 계정·던전 명령을 실행하지 않았다. 관련 보스/노드 회귀 7건 통과, Maker Build Error 0.

### 탐험 선택 화면 종료 시 등급 버튼 글꼴 변경 방지 (2026-10-05)

실제 Navigate(OPEN_DUNGEON_EXPEDITION) 전환 완료 후, 버튼 핸들러와 같은 Back 경로를 실행했다. 수정 전에는 이전 화면이 아직 활성인 BACK_RETURN에서 5개 등급 버튼의 FontSize 49.63636→28, UIScale 0.56410→1, 내부 높이 156→88 변경을 확인했다. 계산상 표시 글자 크기는 28로 같지만 네이티브 텍스트와 사각형 보정 재설정이 화면 종료 중 수행됐으며 픽셀 축소 자체는 영상으로 계측하지 않았다. 수정 후 RESTORE_L_HISTORY→PRODUCT_HOME 전환에서 DISPATCH_FONT_VERIFY BACK_DONE buttons=5 visibleSamples=24 ... fontChanges=0 height=156 ... screen=PRODUCT_HOME를 확인했다. 재진입 전환 완료 후에도 5개 버튼 모두 내부 높이 156·계산 표시 글자 크기 28을 유지했고 REENTRY_DONE을 확인했다. IsTransitionRetained는 outgoing 화면의 9분할 보정 상태를 보존하며 완료·취소 후 일반 복원을 허용한다. 9분할 회귀 8건, 본부 배치 회귀 4건 통과; Maker Build Error 0. 본부 배치 fixture에는 기존 Cancel API의 비활성 동작 테스트 포트를 추가했고 실제 눌림 취소는 9분할 회귀에서 별도로 검사한다. 계정/저장 명령은 실행하지 않았다.

### PC 전체 화면 / 모바일 안전 영역 배치 분리 (2026-10-05)

UIViewportLayoutLogic.GetSafeSize는 PC의 물리 화면 모서리를 공통 UI 기준으로 변환한 전체 영역을 반환하고 모바일에서만 UIGroup 안전 영역을 사용한다. FitHome 및 공통 L 화면·본문·로딩 하단도 이 기준을 사용한다. 회귀 37건은 케이스별로 통과했다(전체 실행 36건 통과; 기존 SCOUT을 M 복원으로 기대하던 낡은 fixture를 현재 L 클리닉 계약에 맞춘 뒤 해당 1건 재실행 통과). 추가 입력은 1280×720/1920×1080/3840×2160 물리 해상도에서 PC 전체 UI 1920×1080·본부 배율 1, 모바일 안전 영역 1860×1040 및 배율 1040/1080, 플랫폼별 FixedMetrics 보존을 검사한다. Maker 네이티브 검사 로그는 PC_FULL_VIEWPORT NATIVE physical=1920x1080 canvas=(1920,1080) full=(1920,1080), HOME scale=1.0 expected=1, FROZEN ... ok=true, RESTORED ok=true error=nil이다. 실제 비공개 출시·모바일 기기 화면 검증은 아니며 해당 축소 증상의 해소를 출시 환경에서 확정한 것으로 주장하지 않는다. Build Error 0, 계정/저장 명령 없이 측정 상태를 복원했다.


## 기본 공격 공속 동작 검증 (2026-10-06)

후속 코드 리뷰·표시 제한: 몸 동작만 게임 시간 최소 0.5초 간격 및 평타 배율 최대 2배로 제한한다. 시전 이펙트를 몸 시작까지 기다리던 경로, 재시전 시 이전 효과 덮어쓰기, 서버/클라이언트의 0.75초 발동 제한과 동시 8개 풀 제한을 제거했다. 같은 스킬·대상·종류의 같은 틱 중복 신호만 제거하며 클립 종료/8초 복구 뒤 효과 공간을 재사용한다. 호스트 회귀 27개 케이스는 케이스별로 통과했다(몸/투사체 12, 발동/독립 효과 8, 효과 수명 7). 1초에 10회 공격 입력으로 몸 시작 2회·투사체 생성 10회·피해/숫자 표시 포트 호출 10회·최종 HP 90을 확인했다. 바쁜 몸 동작 중 실제 SKILL 요청 10개의 독립 효과/impact 시작과 동시 10개 공간 보존도 확인했다. 누락된 스킬 visual은 impact를 기다리게 하지 않으며 새 몸 동작은 정지/피격 정지 후에 시작한다. 이번 후속 변경은 사용자의 코드 검증 한정 지시에 따라 Maker Refresh·빌드·플레이를 실행하지 않았다. 아래 네이티브 측정은 이전 무제한 배율 구현의 근거이며 새 초당 2회 정책의 런타임 증거로 해석하지 않는다.

서버 간격 산식·무기 기본 간격·고유 가속·공속 증가·둔화·틱 반올림, 대기 공격의 배율 보존, 종료/사망 배율 해제, 피격 정지/watchdog 및 투사체·독립 효과 수명 회귀를 케이스별로 확인했다. 효과 수명 fixture는 이동 전 facade의 제거된 메서드 대신 현재 Effects presenter와 설치 컨텍스트를 사용하도록 정정했다. Maker 빌드 Error 0 이후 합성 v13 replay를 Navigate(START_MANUAL_REPLAY)로 열고 BASE/NODE 전환 완료를 확인했다. 네이티브 ActionStateChangedEvent를 관찰한 `CHK-ATTACK-CADENCE NATIVE_DURATION normal=0.824 fast=0.427`과 `NATIVE_DONE faster=true`는 공속 2배의 실제 한 번 동작이 빨리 종료됨을 증명한다. GUI PlayRate만 바꾼 초기 시도는 같은 0.809초로 실패하여 공속을 네이티브 이벤트에 전달하도록 수정했다. 전투 2배속도 GUI 값만으로는 해당 커스텀 동작에 반영되지 않아 마지막 코드 보완에서 시작 시 전투 배속을 이벤트에 함께 전달했다. 그 보완은 호스트 회귀로 검사했으며 사용자의 코드 검증 한정 요청 이후 추가 Maker 조작은 하지 않았다. 재생 중 배속 전환·일시정지/피격 정지의 네이티브 반영은 아직 확정하지 않았다. 실계정 전투/보상 경로의 전체 검증은 아니다.

## 몬스터 연전·상대 보스 강도 검증 (2026-10-05)

현재 정예는 다음 등급 NORMAL과 동일한 완전 스펙에 주는 피해 ×0.5·받는 피해 ×1.5를 적용합니다. Maker21:08:28 MONSTER_BALANCE_NATIVE_PASS는 최종 피해97/49/146을,22:07:15 MONSTER_BALANCE_PUBLISHED_NATIVE_PASS는 20던전의 정예40개체·다음 일반 프로필30회 일치·피해129/65/194를 확인했습니다. 최종 CSV 반영 뒤의 데이터 일치는 아래 최종 보고서의 implementation_verification에 기록합니다.

기존 생산 mLua 시뮬레이터의 별도 시드에서 일반960개 연전 시나리오의 3연승87.4%·4연승6.6%, 일반 보스 대 6일반+1약화정예의 던전별 평균 승률98.5%·최저91.7%를 확인했습니다. 최상급 설원 보스는 최종 검증에서 낮은 승률이 발견돼 추가 보정 후 새48시드95.8%로 재검증했으며 해당 히든·차원 비교도 함께 재측정했습니다. 히든·차원은 각각 1.5배·2배 일반 보스와 제한 시간 후 남은 HP 비율 차이를 비교합니다. 제한 시간의 PvE 승패를 상대 강도 승률로 사용하지 않습니다.

호스트 회귀44개 메서드가 통과했고 일반 종류별 스펙 반영 뒤 영향 검사14개를 다시 통과했습니다. Maker 빌드1338로그/Error0, master→CSV 재생성 드리프트0을 확인했습니다. 대표 소대·분리된 몬스터 전투 검사이며 실계정 전체 탐험·공유 보스 난입 승률은 측정하지 않았습니다. 결과·표본·범위는 [현행 몬스터 밸런스](../../SimulationReports/monster-balance-current/README.md)를 따릅니다.


## 운영자 전체 품목 우편·에너지 회수 (2026-10-06)

Maker Refresh 뒤 build Error 0을 확인했다. `Navigate("OPEN_OPERATIONS_ADMIN", "")`의 전환 완료와 운영 권한 응답 뒤 계정 행 → 개인 우편 버튼의 실제 ButtonClickEvent 경로를 사용했다. 최종 `OPS_FINAL_GRID_PASS total=386 cells=70 columns=14 width=1450.0 tabWidth=186.0 owner=OPERATIONS_ADMIN`으로 전체 카탈로그와 가상 셀 수를 확인했다. 장비 분류 82개와 스킬석 189개, 에너지 검색 한 개를 확인했고 스킬석의 바탕·삽입 아이콘도 네이티브 렌더러 값으로 확인했다.

아이콘 클릭 → 수량 23 입력 → 검토 버튼의 실제 이벤트와 RPC로 `PreviewOperatorCompensation ok=true` 및 `OPS_FINAL_REVIEW_PASS page=COMPENSATION_REVIEW approved=true energy23=true titleLocalized=true`를 확인했다. 이어 수량을 24로 바꾸자 `OPS_FINAL_APPROVAL_INVALIDATION_PASS page=COMPENSATION_EDIT approvalEmpty=true requestEmpty=true quantity=24`가 나왔다. 이 확인은 검토만 수행했고 실제 우편 발송·계정 회수는 하지 않았다. 최종 화면 검증 구간 normal Error 0이며 본부 복귀 후 Play를 종료했다.

호스트 회귀는 품목·정수/상한·위조 ID·동적 스킬석·명시적 JSON 목록 직렬화, 재활용 셀의 선택·검색·승인 무효화, 검토 후 수량 변경 시 첨부 고정, 에너지 수령 저장 실패/재시도·중복 수령, 에너지 회수/복원 영수증·오버플로 거절을 통과했다. 기존 권한 경계·보상 계약·워크스페이스 및 응답 상관관계 검사도 수행했다. 네이티브 서버의 순수 첨부 생성에서 메소37·에너지23·장비3의 정확한 수량을 확인했다. 실제 저장은 격리된 호스트 포트로 검증했으며, 이 기록을 네이티브 DataStorage 실지급 성공으로 해석하지 않는다.

## 로컬 수정·Claude 전투 밸런스 통합 검증 (2026-10-06)

Claude 원격 커밋 12개와 로컬 수정 6개 커밋을 병합했다. 유일한 텍스트 충돌인 MonsterSkillData.csv는 189개 ID·행 순서를 유지하고 원격의 기존 18열 전체와 로컬 미리보기 표시 3열을 함께 보존했다. 재생성 검사에서 189개 정의의 드리프트가 없고 master/manifest.json의 5개 변경 원본 해시를 실제 파일로 갱신해 검사했다.

호스트 검사 통과: 장비 비율 10건, 리그 로스터 14건, 몬스터 스킬 30건, 라이벌 변이·공개 소대 HP ID·두 외부 사용자 매칭 3건. 무기 30개 도달성·정적 계약 검사도 통과했으며 새로운 전투 승률 측정으로 해석하지 않는다. RivalLoadoutFixtureLogic의 변이 입력은 고정 6330 기준으로 분리하고 공개 후보는 현행 SIMILAR/HIGH 목표를 사용하여 던전 권장 전투력·밴드 변경에 대응했다. 게임의 매칭 허용 범위나 스펙은 이 테스트 수정에서 바꾸지 않았다.

Maker Refresh 후 build Error 0·Warning 85. 최종 Play의 17:40:22 이후 normal Error 0과 17:40:33 `DE-RIVAL FIXTURE_PASS checks=62 users=2 storageWrites=0`을 확인했다. 네 등급 생성 전투력 2740/4580/6170/7740, 수동·자동 공개 소대 및 최고 등급 리그 고정 팀 검증이 완료됐다. 시작 탐험 smoke는 두 시드와 재실행에서 ok=true·replayMatch=true였으며 worstRunMs=6301에 따른 성능 경고는 남는다. 실계정 우편 발송·회수·공유 저장은 이번 통합 검증 범위에 포함하지 않았다.

## 던전 미리보기·몬스터 드롭 팝업 정렬 (2026-10-06)

공식 UIBuilder로 기존 263개 엔티티·UUID를 유지해 미리보기와 드롭 팝업만 수정했다. 공통 프로젝트 빌더가 자동으로 바꾼 대원 분석 막대 14개는 원본 컴포넌트로 복원했다. Maker build Error 0 후 `OPEN_DUNGEON_EXPEDITION`의 MODAL/DUNGEON_EXPEDITION 전환 완료를 확인하고 실제 던전 선택·보스 버튼의 ButtonClickEvent를 전달했다. `DISPATCH_ALIGN_PREVIEW bossNameHidden=true bossNameEmpty=true monsterY=16.0`, `DISPATCH_ALIGN_POPUP enabled=true title=마노 titleX=0.0 titleAlign=Center labelsX=28.0/28.0 skillsLeft=-232.0`을 확인했다. 네이티브 GetWorldCorners로 두 섹션 제목과 첫 스킬 칸의 왼쪽 경계가 모두702.80395507812인 `DISPATCH_ALIGN_EDGES ... aligned=true`도 확인했다. 이번 실행 구간 normal Error 0이며 저장·탐험 출발 명령은 사용하지 않았다.

기존 dispatch_preview_hover_regression.py의 팝업/카드 경계·포인터 이동·가격 검사 3건은 통과했다. 전체 5건 중 숙련도 설명 수치·스킬석 안내 문구 검사 2건은 실패하여 전체 회귀 통과로 보고하지 않는다. 두 실패는 이번 변경 전의 설명·번역 입력을 사용한 검사에서 발생했고, 해당 설명/번역·전투 수치는 이번 배치 작업에서 수정하지 않았다.

dispatch_choice_touch.test.cjs도 던전 이름 컴포넌트의 직렬화 순서 비교에서 실패했다. 시스템 임시 폴더에 HEAD UI를 보관하고 세 관련 빌더를 HEAD 원문으로 실행해 동일 실패를 재현했다. 이 레거시 검사의 실패를 이번 정렬 변경의 런타임 성공과 구분한다. 재작성 시 제목은308px로 중앙 정렬하고88px 닫기 영역과16px 간격을 확보한다.

후속 위치 고정: ShowMonsterDrops의 커서 좌표 계산·anchoredPosition 덮어쓰기를 제거했다. Maker Refresh/build Error 0 후 OPEN_DUNGEON_EXPEDITION의 전환·조회 완료를 확인하고 던전 선택, 보스→일반 몬스터 전환, 닫기→보스 재열기의 실제 ButtonClickEvent를 전달했다. 최종 실행의 `FIXED_DROP_CHECK stage=BOSS/NORMAL/REOPEN x=0.0 y=0.0`과 `FIXED_DROP_PASS checks=3`, 실행 구간 normal Error 0을 확인했다. 제목은 각각 마노/슬라임/마노이며 팝업 위치는 모두 UI 원본 중앙에 유지됐다.

## 상점 월드코인 가격 아이콘 (2026-10-06)

사용자 제공 W 코인 모양을 바탕으로 투명 PNG를 생성해 그룹 D3vBO의 리소스 저장소에 등록했다(RUID0335f12a189a45e49da9e71130beac06). PresentationAssetData의 UI.CURRENCY.WORLD_COIN을 CurrencyIconRuid에서 조회한다. 기존 32×32 가격 아이콘 영역을 재사용하고 월드코인 명칭과 숫자를 함께 표시한다. 관련 shop_currency_icon_regression.py 2건 PASS, Maker Refresh/build Error0.

OPEN_SHOP의 MODAL/SHOP 전환 완료 뒤 실제 CHARGE 탭 버튼과 상품1 버튼의 ButtonClickEvent를 전달했다. `WORLD_COIN_RESOURCE_PASS`로 그룹 Sprite의 실제 로드를 확인했고 `WORLD_COIN_CARDS_PASS count=6`은 6개 카드의 아이콘 RUID·문구를 확인했다. 가격은 월드코인100/400/1600/3600/5200/10000, 글자 크기24, 가격칸 폭301.6, 패딩을 포함한 필요 폭181.53~217.29여서 모두 칸 안에 들어간다. `DE-SHOP CONFIRM_RENDER ... currency=world_coin ... priceIcon=true price=월드코인 100`으로 확인창도 같은 아이콘을 쓰는 것을 확인했다. 결제 확정은 실행하지 않았다.

검증 스크립트에서 DataRef 자체를 tostring으로 비교한 초기 검사는 실패했고 DataId 비교로 고쳐 6개를 통과했다. 이후 별도 확인창 검사 시점에는 팝업이 닫혀 있어 WORLD_COIN_CONFIRM_NOT_OPEN이 기록됐다. 따라서 전체 로그 오류0이라고 보고하지 않으며, 확인창 표시는 위 실제 CONFIRM_RENDER 로그에 한정한다.

## 상점 상품 카드 상단 여백 (2026-10-06)

공식 UIBuilder로 6개 카드의 아이콘 테두리·이름·설명·보너스 배지를16 UI 픽셀 아래로 옮겼다. 설명칸은56px 높이로 두어 가격칸과 겹치지 않게 했다. 변경 엔티티36개·그 밖의 변경0개이며 기존 UUID를 모두 보존했다. Maker Refresh/build Error0 후 OPEN_SHOP의 MODAL/SHOP 전환과 상품 채움 완료 로그를 확인했다.

네이티브 GetWorldCorners에서 `SHOP_INSET_NATIVE frameGap=22.289367675781 nameGap=19.812744140625 priceGap=1.23828125 descHeight=56.0 twoLines=53.529998779297`을 확인했다. 이는 화면 좌표의 카드 상단과 아이콘·이름 여백, 설명 하단과 가격칸 간격이며 UI 원본의 로컬16px 이동과 구분한다. 6개 카드에서 양의 여백·설명/가격칸 비겹침·두 줄 높이가 모두 통과한 `SHOP_INSET_PASS cards=6`과 해당 실행 구간 normal Error0을 확인했다. 결제·가격·수량 데이터 변경은 없었다.

## 발자국 중심선·상대 도망 알림·채광 전경 (2026-10-06)

image_gen으로 속이 채워진 발자국을 생성해 D3vBO 그룹에 등록했다(RUID e4aa3b7736c741fc851b058cc88248e2). 간선 중심선과 테마 노드 육각형 분리축을 사용한다. 호스트는 전체 카탈로그 간선의 두 표식·최소 절반 배율과 살아 있는 여러 통과 구간을 검사했다. Maker23:05:58~23:06:00 FOOT_FINAL_NATIVE는 가로160에서2개/배율1, 짧은 대각선104×-60에서2개/배율0.6, 대각선240×120에서6개/배율1을 확인했고 DONE ok=true/restored=true였다. 별도 SOLID_FOOTPRINT_ASSET_NATIVE loaded=true로 새 스프라이트 로드를 확인했다. 83간선 전체를 Maker에서 실행한 초기 probe는 완료 증거가 없어 집계하지 않았으며, 임시 토큰과 참조를 복원하고 대표3간선으로 재검사했다.

MINIGAME_TEST_RUN의 Navigate 전환 완료 뒤 기존 StartGatheringPresentation에 분리된 활동·공개 외형 DTO를 전달했다. MINING_NATIVE_PASS backgroundBehind=true ores=3 actors=3 work=MINING, 각 대원의 전경 계층 활성·광석 옆 x=-360/50/480·발 높이-310과 native ActionStateChangedEvent의 반복 swingO1/swingT1을 확인했다. 프레임 이벤트 카운트0은 GUI 아바타의 실제 프레임 진행 성공 근거로 사용하지 않는다. 화면 픽셀이나 출시 전체 탐험을 검증한 것은 아니다. 프리로드 완료 후 현재 활동의 걷기/작업 모션 복원과 접근/도착 방향은 호스트 회귀로 검사했다.

23:00:32 server_main의 분리된3노드 Run에서 실제 ResolveEncounterChoice→후퇴→알림 플래그를 실행해 RETREAT_NATIVE_RESULT stop=NONE escaped=true enemyNode=C를 확인했다. 초기 probe2회는 environment.closedEdges 누락으로 실패했고 fixture를 보완했다. 22:59:50 실제 알림 presenter의 RETREAT_POPUP_NATIVE visible=true message=적이 도망갔다!를 확인했다. 알림은 응답에만 넣고 후속 활동을 보존하며 막힌 후퇴·상대 비활성·자기 후퇴는 호스트 회귀에서 제외했다. 명령 응답→로케일 검증은 실제 메서드 회귀이며 실계정 이동·저장 왕복을 실행했다고 해석하지 않는다.

최종 방향 보완 뒤23:09:10 MINING_FACING_NATIVE_PASS actors=3 approachRight=true workTowardOre=true restored=true를 확인했다. 실제 ApplyGatheringFrame의 접근·도착 좌표와 AvatarGUIRenderer.FlipX를 검사하고 원래 값을 복원했다. 관련 호스트 검사는66개 사례를 실행·재검사하여 통과했다(탐험 기록41, 발자국15, 활동 장면7, 도망 알림3). 초기 보폭 비교의 부동소수점 오차와 새 sibling API 테스트 포트를 보완한 실패 항목은 재검사했다. 마지막 Maker Refresh의 build Error0·git diff --check 통과, 편집 모드 종료를 확인했다.

공용 조사 상자·조우 잔상 검증(2026-10-06): `OPEN_MINIGAME_TEST` → Apply/Start 버튼 이벤트 → `START_MINIGAME_TEST`의 전환 완료를 확인한 격리 화면에서 실제 `StartGatheringPresentation`을 호출했다. 23:24:45~23:24:50 `CHEST_SCENE_NATIVE_PASS`가 FOREST/SNOW/LAVA/CANYON/RUINS 모두에 대해 공식 상자 Sprite 로딩, 상자 Artwork의 EnabledInHierarchy, 상대 3명 숨김, 아군 3명 활성, 이전 조우 타이머 취소를 확인했다. 일부러 등록한 이전 상대 재표시 타이머가 실행되지 않았고 HOME 복귀 완료를 확인했다. 계정 명령·결과 제출은 하지 않았다. 화면의 픽셀 모양은 로그로 판정하지 않았다. 로컬 `manual_activity_landscape_entry_regression.py` 8개 통과(봉인 상자·보물상자·광맥 및 늦은 상대 외형 로딩 포함), Maker build Error 0, 상자 패치 재실행 시 UUID·배치 동일.

운영 공지 게시 코드 검토(2026-10-06): 원본 코드의 실패 주입 회귀에서 첫 쓰기 크레딧 거절 이후 초기화 선출이 막히는 경우, ACK 유실을 재조회하지 못하는 경우, 저장 ACK 뒤 Reload 실패/예외를 전체 실패로 보고하는 경우, stale 빈 읽기로 최초 쓰기를 시작하는 경우를 재현했다. 공지 저장 회귀 13개와 기존 storage_credit_exhaustion의 liveops 6개 통과, 기존 운영 폼 22개는 수정 전 정상 경로 검토에서 통과했다. Maker build Error 0. 23:42:41 NOTICE_NATIVE_GUARDS_PASS는 컴파일된 실제 초기화 API의 다른 저장 범위 차단과 schemaVersion 공지 ID 거절을 저장 없이 확인했고, 23:42:52 NOTICE_NATIVE_COPY_PASS는 저장 완료·목록 갱신 지연 문구의 실제 번역을 확인했다. OPEN_OPERATIONS_ADMIN은 23:41:52 ROUTE_BLOCKED flag=OPERATOR_ADMIN_ENABLED로 PRODUCT_HOME에 남았으므로 화면 게시 동작은 검증하지 못했다. 설정·운영 명부·공지 내용·라이브 저장소는 변경하지 않았다. 제보의 라이브 결과 코드는 미확인이다. 과거 불명확한 최초 저장 실패의 선출 값은 자동 해제하지 않으며, 라이브 원인 확정에는 해당 오류 코드와 저장 기록 확인이 필요하다.

후속 확인: stale 빈 읽기로 현재 공지 목록을 덮지 않는 실제 Refresh 메서드 회귀 1개도 통과하여 변경 후 관련 검증은 공지 14개+기존 liveops 초기화/크레딧 6개다. 최종 Maker 재가져오기 뒤 23:46:00 NOTICE_NATIVE_REFRESH_CHECK ready=true error= revision=2 및 NOTICE_NATIVE_FINAL_GUARD_PASS를 확인했다. 실제 서버의 읽기 전용 공지 카탈로그 Reload와 범위 차단이 실행됐고 저장·공지 발송은 하지 않았다. 최종 build Error 0.


## ?? ?? ?? ?? ?? ? ?? ?? (2026-10-08)

???? Maker ?? ?? ??? ?? ? ????? Maker ???Refresh????Play? ???? ???. ?? ??/??? ???? ? ?? MotionContent? ???? ?? ? ? ??? ?? ??????. ? ??? ??? ??? ???? ?? ???? ??? ? ?? ???? ???????? ????, ?? ??? 1??? ???? ????. RequireOrder? ?? ?? ????? ?? ?? ???? ???? ?? ??? ???? ???. ?? ??? ?? ??? ? ??? ????, ?? ?? ? ??? ?? OnUpdate?? ?? ????.

????? ?? mlua? ??? ?? ?? ?? 15?, UI ???? ?? 17?, ????? overlay??? ?????/???? ?? 156?, ?? ????? ?? ?? 7?? ????(? 195?). ??? ??/??, ? ?? ??, ?? ???, ? ???? ?? OnClear, ? ???, ?? ??, ?? ?? ??, ?? CanvasGroup ??? ????. UIBuilder ?? ?? 0??, ?? ? ???? ??? ?? ? 748? ???? ?? ??? ?? 30?? UUID?Transform? ????. ?? ?? ???? 1?? ????. ???DB ???? ???? ??? ?? ?? ???? ?? ?? 1?? ????.

?? ??? ui_structure_review.test.cjs? ?? ? ?? ?? 1?? ?? 7?/?? 8?? ????. ?? ?? ? ???? ?? 8??? WarehouseBrowse/Filter/GridView? ???? ?? ?? ?? ???? ??? ?? ??? ???. ? ?? ?? ??? ?? ?? ??? ???? ???. ?? ????? ??? ??? ?? ?? maintenance-gallery-fix-E9mN0i? ????.

??? ??? Maker ??? ???? ??? ???? ???. ?? ??? Navigate(OPEN_MANAGEMENT) ?? ?? ? ?? ??????? ??? ???? ????, MAINT_GALLERY_PAGE_READY? MAINT_GALLERY_REVEAL ?? ? ?? MotionContent/??? ??? ?? ????. ?? ??? ???? ?? ???? ???? ???.


## 외형·프리셋 및 자동탐험 세션 Maker 검증 (2026-10-09)

그룹 D3vBO / world ce68c2b7c6484eaa9b7651ffbf40fccb / map01(bdadf19a-cc27-4a45-99c6-7a439c858a1b)을 확인하고 Refresh → build → Play로 검증했다. 마지막 build Error 0·Warning 0. 전체 릴리스 감사의 별도 구조·데이터 실패를 해소했다는 의미는 아니다.

추가 수정 2건: CharacterAppearanceSelectionSupportLogic.RequestAppearancePreview는 cold 카탈로그/화면 갱신이 끝난 후 실제 요청 전송 직전에 제한 시간을 시작한다. 갱신 중 방문/선택이 취소됐으면 요청을 보내지 않는다. ManualExplorationEncounterScenePresenterLogic.SupportTickSquadApproach는 루트 Enable뿐 아니라 MANUAL_DUNGEON 화면 소유권을 검사하여 도움말 뒤에 남은 지도에서도 접근 시간을 멈춘다. 관련 호스트 회귀 55건(외형 비동기 43, 자동 표시·중단 복구 12) 통과.

외형은 Navigate(OPEN_MANAGEMENT → OPEN_APPEARANCE)의 완료 후 실제 후보 카드·현재/변경 후·프리셋·확인창 버튼 이벤트를 사용했다. 02:59:54 PRESET_SAVE slot=3 code=OK와 PRESET_RESULT ok=true, 03:00:14 PRESET_LOAD slot=3 tokenSpent=0을 확인했다. Maker 테스트 계정의 비어 있던 3번 슬롯에 미리보기를 저장했으며 기존 슬롯을 덮어쓰지 않았다. Play 종료/재시작 후 03:15:02 PRESET_RELOAD_NATIVE_PASS revision=1로 유지됨을 확인했다. 유료 변경은 구매 확인창 표시와 취소까지만 검증했으며 결제·변경권 차감은 실행하지 않았다. 수정 후 실제 카드 클릭은 03:16:06 REQUEST/RESOLVED → 03:16:07 APPLIED → 03:16:09 PREVIEW_FINAL_READY value=true로 완료했다.

자동탐험은 계정 진행에 등록하지 않은 서버 메모리 Run에서 실제 Advance 94단계와 기록/발자국 fixture 19건을 실행했다. 특정 이벤트 검증은 이 분리된 Run의 노드를 지정하여 실제 이벤트 resolver와 전투 엔진을 호출한 시나리오이며, 계정의 자연 진행 전체를 완주했다는 의미는 아니다. 서버 Response로 생성한 공개 DTO를 Navigate(RESUME_MANUAL)로 진입한 공용 지도에 전달하고, 테스트 컨텍스트의 transport만 차단했다. 03:09:51 EVENT hp=100 selected=✓ 추적 → 03:09:53 EVENT hp=90 shown=true → START_MANUAL_REPLAY의 BASE/NODE 전환 → 03:10:10 RESUME_MANUAL 완료와 hp=30을 확인했다. 해당 전투의 공용 재생·지도 복귀가 실행됐다. 분리된 Run의 진행은 DB write 0이며 운영 계정·DB를 변조하거나 초기화하지 않았다.

수정 후 03:16:59 APPROACH_HELP_PAUSE_PASS rootEnabled=true elapsed=0.172, 03:17:02 APPROACH_HELP_RESUME_PASS choicesVisible=true manualInput=false를 확인했다. 화면 소유권 전환 완료 뒤의 관찰이며 스크린샷 판독이 아니다. 전리품 진입 timeout을 클라이언트 보류 상태에 주입해 03:17:37 REWARD_TIMEOUT_NATIVE_PASS owner=MANUAL_DUNGEON exit=true stepPaused=true를 확인했다. 실제 네트워크 장애를 발생시켰다는 의미는 아니다.

첫 검증에서 잘못된 실행 컨텍스트·고정 던전 입력 누락·빈 대원 ID를 사용한 probe assertion 실패가 있었고, 입력을 수정하여 다시 확인했다. 전체 실행 오류 0으로 보고하지 않는다. 마지막 정상 대상 진입인 03:15:53 이후 검증·정리 구간 normal Error 0이다. 03:18:18 클라이언트 컨텍스트/타이머/화면 상태와 서버 fixture를 해제하고 HOME 복귀 후 Stop했다. Maker 편집 모드로 종료했다. 저장 호출·키·주기 변경은 없으며 운영 크레딧 실측은 이번 범위가 아니다.

## 발자국·공유 보스·던전 공통 시계 Maker 검증 (2026-10-13)

사용자의 Maker 검증 지시 후 D3vBO / world ce68c2b7c6484eaa9b7651ffbf40fccb / map01을 확인하고 Refresh → build → Play로 실행했다. 최종 build는 Info 1359건, Error 0·Warning 0이다. UI는 Navigate 완료·소유권 로그를 확인한 뒤 실제 프레젠터와 ButtonClickEvent를 사용했다. 스크린샷의 픽셀 모양이나 다른 사용자 계정의 동시 접속을 검증한 결과는 아니다.

발견·수정: RequestRateLimitData에서 RequestSharedBossPlaybackSpeed와 기존 RequestQueryTransferMarketPage의 sortOrder가 모두 174여서 실제 정책 카탈로그가 로드되지 않았다. 시작 검증이 PERSISTENCE_RUNTIME_POLICY_INVALID로 계정 로드를 차단한 상태였으며, 배속 행만 175로 고쳤다. 기존 RPC ID·제한값·170행 EXACT manifest는 유지했다. 수정 후 실제 카탈로그 로드, STARTUP_CONTENT_OK(203개 표·40499행), 계정 준비 완료를 확인했다. 중복 순번을 실제 로더로 검출하는 회귀를 추가했으며 배속 회귀 17건과 시작 manifest 회귀 11건이 통과했다.

| 검증 대상 | Maker에서 확인한 결과 |
|---|---|
| 발자국 감지·방향 | 기존 기록 fixture 19건과 감각 차이 -6/-5/2/3/7/8/12/13의 실제 도착 감지 경계를 실행했다. 감지 성공부터 이동 방향을 공개하고 경과 시간·상태 정보는 기존 감각 기준을 유지했다. |
| 발자국 이미지 | RESUME_MANUAL 완료 뒤 실제 이미지의 8방향 회전·계층 활성·RUID 로드·방향 문구 부재·표식 정리를 확인했다. 16:03:19 SESSION_FOOTPRINT_NATIVE_PASS, 16:17:53 SESSION_TRACE_SENSE_PASS. |
| 참가·난입·NPC 토벌 | 일반/히든/차원 × 플레이어 선참가/후참가/NPC끼리의 9개 분리 Run에서 실제 전투 생성 → 중도 참가 → 토벌·정산을 완료했다. 중도 참가 전후 기존 HP·RNG·전투 시각 보존, NPC 전투의 플레이어 기여도 부재, 중복 정산 무변경을 확인했다(15:59:07~16). |
| 배치·지도 입력 대기 | 플레이어 배치에서는 공유 전투와 던전 틱이 정지하고 교전 보스의 이동 잠금이 유지됐다. 실제 PlayerRunStateComponent.OnUpdate에 큰 delta를 주어도 지도 입력 대기 중 두 전투가 진행되지 않았다. |
| 행동력 충전·두 보스전 | 실제 PrepareActionGauge/WAIT의 10틱 충전에 일반·히든 전투가 각각 200단계 진행하고 입력 대기에서 멈췄다. 한 단계는 50ms이므로 각각 전투 시간 10초다. |
| 배속·프레임 경계 | 실제 컴포넌트에 0.5×20초, 1×10초, 2×5초를 전달해 모두 던전 10틱·두 전투 각각 200단계를 확인했다. 소수 시간 이월, 저장 업무 대기 후 재개, 전멸 후 잔여 배치 중단, 붕괴 경계의 우선 종료도 통과했다. |
| 실제 LIVE RPC·시간 | 16:16:02 SESSION_LIVE_WALLCLOCK_PASS: 현실 5.084초에 전투 10초, MAIN/HIDDEN 각각 200단계, 던전 10틱. 이후 실제 Speed5 버튼 이벤트 → 서버 speed=0.5/sequence=3 → 클라이언트 pending ACK 해제를 확인했다. |
| 원격 대원 표시 재사용 | START_MANUAL_REPLAY 완료 뒤 아군 3명과 원격 6명을 표시하고 원격 배우 9회 교체·중복 SPAWN·늦은 사망 정리를 실행했다. 아군·남은 상대와 엔티티/HP 표시를 공유하지 않고 새 배우가 숨지 않았다. 16:19:51 SESSION_ACTOR_POOL_NATIVE_PASS. |
| 예외 원복 | 두 전투 중 하나에 잘못된 units 값을 주입해 실제 CLOCK_BATCH_ROLLBACK을 발생시켰다. 전체 그래프·전투 바인딩 복구 후 두 전투가 각각 1단계 재개됨을 16:00:36에 확인했다. |

오류 기록의 해석: 초기 긴 probe는 Maker 직접 실행 지연 및 10초 콜백 제한으로 중단됐고, 타이머별 사례 분할 후 재검사했다. 빈 Lua 테이블의 JSON 변환과 JSON 키 순서 비교로 생긴 probe 실패는 JSON-safe 복사 및 구조 비교로 고쳐 재확인했다. 의도적인 서버 정지 상태에서 첫 LIVE 시도는 실제 복구 경로로 돌아갔으며, 정상 서버 프레임을 켠 후 위 배속 결과를 얻었다. 최종 Play 원본의 Error 3건은 의도한 CLOCK_BATCH_ROLLBACK 2건과 재검사 전 JSON 순서 assertion 1건이다. 따라서 전체 실행 오류 0이라고 보고하지 않는다. 16:15:34 이후 LIVE·버튼·표시 재사용·정리 구간은 normal Error 0이다. 구형 appearance fixture의 schema 경고와 시작 smoke 시간 경고를 성능 통과 근거로 사용하지 않는다.

저장 범위: 처음 OPEN_MANUAL 진입은 Maker 테스트 계정의 정상 수동 탐험 시작·주기 저장을 발생시켰고, 해당 Play 중단 때 기존 종료 경로가 실행됐다. 전체 세션의 계정 쓰기 0을 주장하지 않는다. 이후 분리 Run 검사와 임시 EPHEMERAL 프레임 검사는 payload·캐시·저장 세대·예약 참조를 복원했으며, 그 구간의 계정 쓰기 0/원복을 로그로 확인했다. LIVE fixture도 16:16:40 payload/generation 원복을 확인했다. 운영 DB 초기화·직접 변조는 없고 저장 스키마·키·영수증 변경도 없다. 출시 데이터 사본의 전체 재접속/마이그레이션 시험이나 실제 네트워크 장애 시험을 수행한 것은 아니다.

16:21:03~04 클라이언트 재생·임시 상태, 서버 fixture·타이머를 해제하고 dirty=false를 확인했다. HOME 복귀 후 Stop, map01 편집 모드로 종료했다. 원본 로그·일회성 probe는 프로젝트 밖 C:/Users/k05n1/AppData/Local/Temp/de-session-maker-qt1izv46/에 보관한다.

## 채광 중앙 광물·순환 캐릭터 UI (2026-10-11)

사용자 승인 엔진 26.10.0.0에서 기획을 먼저 갱신하고 구현했다. 중앙 광물, 북동→남동→남서→북서 순환 아바타, 곡괭이 타격과 상단 추적 원호, 중앙 하단 진행도·타격 횟수·내려치기/SPACE를 적용했다. MiningPanel 밖의 기존 UI 엔티티 변경은 0개이며 색 판정·진행도·점수 공식은 유지한다. 정적 광물과 곡괭이는 편집용 선·다각형을 PixelGUIRenderer 자식으로 그린다. 색 띠는 판정 각도와 같은 직선 끝단을 사용한다. 부모 면을 그리는 Pixels는 자식 밝은 면보다 뒤에 두고, 하단 배경은 공용 진행 막대보다 뒤에 배치한다.

공용 `SupportClearPresentationTimers`에서 Timing.Cancel을 먼저 호출하여, 화면을 닫을 때 공유 타이머만 없어지고 캐릭터·컨트롤 배치가 남던 문제도 수정했다. 채광 진행 중의 재도전·메뉴 복귀·자물쇠 진입을 검사했다.

최종 Maker Refresh→빌드→Play에서 빌드 Error 0 / Warning 0, normal Error 0. 화면 진입은 Navigate(OPEN_MINIGAME_TEST→START_MINIGAME_TEST), 종료는 Navigate(OPEN_MINIGAME_TEST→OPEN_PRODUCT_HOME)를 사용하고 전환 완료·현재 화면·idle을 확인했다. `MINING_NATIVE_PASS quadrants=NE,SE,SW,NW,NE swings=4 gaugeAbove=true progress=112 pixels=true inputLock=true`, 실제 keyboard_input(Space)의 `zone=GREEN timeout=false hits=5 progress=217`, `MINING_EXIT_PASS timer=0 restored=true scoreX=-385`, `LOCK_AFTER_MINING_PASS layoutRestored=true miningActor=false kind=LOCKPICK`가 근거다. 네이티브 통합 검사는 클라이언트 타이머 콜백에서 준비·피드백·이동의 시계만 앞당겼으며, 실제 body의 swingO1 이벤트 4회, 도형 픽셀, UI 좌표, 중복 입력 차단을 검사했다. SPACE는 Maker 입력 도구로 별도 확인했다. 홈 복귀 완료 후 Stop했다.

호스트 회귀 25개 통과(타이밍·연출·해제 18, 위험 미니게임 1/내부 단언 28개, 서버 공개 DTO 6). UIBuilder strict lint 통과(기존 경고 164), git diff --check 통과. 초기 도형 렌더 미표시와 검증 스크립트의 직접 실행 중단·조기 상태 단언 실패를 수정·분리한 뒤 위 최종 검사 구간을 다시 실행했다. 실제 탐험의 보상 저장은 실행하지 않았고 모바일 실기기 검증은 포함하지 않는다.

최종 원본 로그와 검사 스크립트: `C:/Users/djthe/AppData/Local/Temp/mining-orbit-tN8ZLM/`의 `final-normal.json`, `final-build.json`, `native-scheduled.json`, `exit-lock-check.json`, `lock-check.json`.

### 바늘·곡괭이 동시 왕복 보완 (2026-10-11)

입력 대기 중 곡괭이가 고정되던 동작을 수정했다. Timing.Sample에서 바늘과 곡괭이를 갱신하고, Presenter.Frame은 같은 round.angle로 곡괭이를 회전시킨다. 네 대각 위치 모두 바늘과 회전 변화량이 같으며, 타격은 누른 순간의 각도에서 이어진다. 게이지는 움직이는 곡괭이 위를 계속 따라간다.

26.10.0.0 Maker Refresh→빌드→Play에서 `MINING_NEEDLE_SYNC_PASS quadrants=4 samples=20 sameFrame=true bounce=true strikeContinuous=true`를 확인했다. 실제 반복 타이머의 연속 관측도 `MINING_LIVE_SYNC_PASS samples=16 changed=15 reversed=true`로 통과했다. 전자는 검증 콜백에서 시간 차이를 주입해 네 방향을 검사했고, 후자는 정상 타이머가 진행되는 동안 네이티브 UI 각도를 관측했다. 실제 keyboard_input(Space)는 `zone=RED timeout=false hits=1 progress=28` 한 번으로 판정됐다. Navigate 메뉴 복귀 후 `MINING_EXIT_PASS timer=0 restored=true scoreX=-385.0`, 자물쇠 재진입 후 `LOCK_AFTER_MINING_PASS`를 확인하고 홈 복귀·Stop했다.

호스트 타이밍 회귀 20개 통과, 최종 빌드 Error 0 / Warning 0 및 normal Error 0. 원본 근거는 같은 임시 폴더의 `needle-sync.json`, `needle-sync-normal.json`, `needle-sync-build.json`이다. 기획 상세·UI 명세·아키텍처·상태표도 동기화 규칙에 맞춰 갱신했다.

### 광물 파괴 이미지 4단계 적용 (2026-10-12)

사용자가 현재 엔진 26.10.0.0 유지를 승인했다. 생성한 투명 PNG 4개를 sprite로 등록하고 기존 도형 광물·균열을 `OreArt/Stage1`~`Stage4`로 교체했다. 원본·RUID는 `output/imagegen/ore-break-stages-20261012/manifest.json`, 재생성 경로는 `patch_mining_orbit_ui.cjs` → `patch_mining_ore_sprites.cjs`다. 진행도 0%는 온전함, 0% 초과~50% 미만은 잔금, 50% 이상~100% 미만은 큰 균열, 100%는 부서짐이며 항상 한 장만 활성화한다. 파란 판정은 즉시 마지막 단계로 넘어가고 0.3초 타격 피드백 후 종료한다. 시작·재시도·취소 시 첫 이미지와 기본 크기를 복원한다.

Maker Refresh→빌드→Play 후 Navigate(`OPEN_MINIGAME_TEST`→`START_MINIGAME_TEST`)로 실제 연습 화면에 진입했다. 12:34:04 `ORE_RESOURCES_PASS loaded=4 size=1254x1254`로 실제 리소스 로딩을 확인했다. 12:35:21~23의 네이티브 타이머 검사는 준비·이동 시계를 앞당기고 초록 구간 각도를 지정한 뒤 입력 핸들러와 같은 `Press()`를 호출했다. 진행도 0→105→210→315→420에서 단계 1→2→3→3→4, 각 RUID 일치, 활성 이미지의 `EnabledInHierarchy`, 중복 입력 차단, 부서진 이미지의 피드백 유지, 완료·재시도 초기화를 검사했다. 최종 근거는 `ORE_NATIVE_PASS stages=1,2,3,3,4 exclusive=true rubbleFeedback=true completed=true retry=1`이다. 이는 네이티브 리소스·표시 상태 검사이며 스크린샷 판독이나 실제 탐험 보상 저장 검사는 아니다.

호스트 타이밍 회귀 21개 통과. UIBuilder strict lint, 광물 영역 밖 변경 0개, 광물 패치 재적용 동일성, `git diff --check`를 확인했다. 최종 빌드 Error 0 / Warning 0, normal Error 0. normal Warning 10개는 운영 전송 설정 미지정과 시작 smoke 지연 경고였으며 광물 관련 경고는 없었다. Stop으로 편집 모드에 복귀했다. 선별 원본 로그·빌드 집계·검증 스크립트는 `C:/Users/djthe/AppData/Local/Temp/mining-ore-AW0u8F/verification.json`에 보관했다. 상세 기획·UI 명세·아키텍처·상태표·자산 편집 안내도 현재 구현과 맞췄다.

### develop 우선 병합 검증 (2026-10-12)

`origin/develop`의 `585b07d38`을 `feature/Monster`의 `c1fab19de`에 병합했다. 충돌은 `ManualExplorationUI.ui`와 `LocaleAdventureData.csv`였다. UIBuilder로 세 버전의 엔티티를 비교하니 develop의 변경 35개와 Monster의 변경 391개는 실제 경로가 겹치지 않았다. develop UI를 기준으로 Monster의 미니게임 빌더를 적용하고 기존 저장본의 게이지 스프라이트 설정 4개를 복원했다. develop의 UI 변경·삭제를 모두 보존했고 미니게임 밖 추가 변경은 0개다. 최종 엔티티는 931개이며 새로 생성된 미니게임 자식 UUID를 하드코딩한 mLua 참조는 없었다.

번역 충돌의 기존 `ui.manual.117`·`.118`은 develop 값을 유지했다. 색 구간 방식의 채광 안내·버튼은 Monster 이력에서 복원한 별도 키 `ui.minigame.mining_instruction`·`ui.minigame.mining_action`으로 연결했다. 개발 브랜치에서만 변경된 파일 중 이 키 연결 때문에 수정한 ActivityPresenter를 제외한 423개 파일은 develop 그대로다. 공용 CSV 4개의 develop 변경 셀·행 추가·삭제, 번역 JSON의 develop 변경값도 보존 검사에 통과했다. 데이터 편집 안내를 새 키에 맞춰 갱신했으며 기획 의도 변경은 없다.

호스트 회귀 72개 통과: 타이밍 21, 위험 미니게임 1(내부 단언 28), 채집·함정 소비 6, 자동 탐험 표현 26, 미니게임 투영 6, 파티 JSON 투영 4, 기능 개방 8. UIBuilder strict lint 및 `git diff --check` 통과. Maker 26.10.0.0 Refresh→빌드→Play에서 빌드 Error 0 / Warning 0, normal Error 0을 확인했다. 12:55:15 `STARTUP_CONTENT_OK datasets=203 rows=40515`, 12:56:53 `MERGE_BINDINGS_PASS oreSprites=4 localeKeys=2 developAccessGate=preserved`가 기동·광물 RUID 바인딩·한국어 문구의 근거다.

develop의 `ShowcaseMenuUILogic.CanAccess`는 Maker Play와 서버의 `OPERATOR_ADMIN_ENABLED`를 요구한다. 현재 계정에서는 Navigate(`OPEN_MINIGAME_TEST`)가 정책에 따라 차단되어 현재 화면이 PRODUCT_HOME으로 유지됐으므로 이번 병합에서 타격·단계 전환의 네이티브 시연을 통과했다고 보고하지 않는다. 권한 검사는 변경하지 않았다. 운영 전송 설정 미지정·시작 smoke 지연 경고는 있었고, 편집 모드로 Stop하여 대기하던 검증 타이머도 종료했다. 선별 로그·보존 검사 스크립트는 `C:/Users/djthe/AppData/Local/Temp/monster-develop-merge-vh4d57/`에 보관했다.


### Maker 시연 메뉴 복구 (2026-10-12)

develop 병합으로 들어온 시연 접근 조건이 운영자 권한이 없는 Maker 계정의 본부 버튼과 모든 시연 경로를 숨기고 있었다. ShowcaseMenuUILogic.CanAccess는 Maker Play·비배포 환경만 검사하고, HeadquartersLifecycleSupportLogic의 ShowcaseMenuButton에서는 OPERATOR_ADMIN_ENABLED 의존성을 제거했다. 운영 관리 버튼·운영 명령과 서버 권한 검사는 유지한다. UI 투어 카탈로그는 현재 UI에서 재생성했으며 43개 그룹·192개 페이지다.

Maker map01, CoreVersion 26.10.0.0에서 Refresh 후 build Error 0·Warning 0. 실제 본부/시연 메뉴의 ButtonClickEvent가 호출하는 Navigate 경로로 스킬·사운드·배경·미니게임·UI 둘러보기 진입, 대상 루트 EnabledInHierarchy/VisibleInHierarchy, 이전 메뉴의 숨김과 본부 복귀를 확인했다. 운영 권한은 false였고 운영 버튼은 숨김을 유지했다. UI 투어 전체 192개 페이지 순환은 호스트 회귀로 검사했으며, 네이티브에서는 진입 페이지와 시연 메뉴 복귀를 확인했다.

- 13:07:19 `[VRF] DEMO_HOME_PASS entryVisible=true operator=false`
- 13:07:25 `[VRF] DEMO_RESTORE_PASS demos=5 homeReturn=true`
- 13:06:26 `[VRF] DEMO_MINING_PASS stages=1,2,3,3,4 progress=420 feedback=true retry=1`
- 13:06:28 `[VRF] DEMO_RUNTIME_PASS mining=true lock=true cleanup=true home=true`
- 13:07:54 `[VRF] DEMO_ART_CONNECTION_PASS actors=true workspace=D:\NexonMaple\Maple`

초기 스킬 시연 진입 때 로컬 아트 저장 도구가 꺼져 있어 13:06:00에 GET /v1/presets ClientRetryExceeded가 1회 발생했다. 현재 체크아웃의 preset-service.cjs를 시작한 뒤 같은 Play에서 다섯 메뉴를 다시 검증했고, 13:07:19~13:07:54 최종 구간의 runtime Error는 0이다. 실제 아트 저장 위치와 캐릭터·표적 생성도 확인했다. 보정값 저장 요청은 보내지 않았다. 운영 전송 설정 미지정 경고는 별도로 남아 있다.

호스트 검사 31개 통과: ui_tour.test.cjs 6개, ui_tour_runtime_regression.py 17개, launch_feature_gate_regression.py 8개. 배포·비Maker 차단과 버튼 이벤트 해제는 호스트에서 검사했으며 실제 출시 실행은 하지 않았다. Maker는 Stop하여 편집 모드로 반환했다.

## develop 통합 병합 코드 검증 (2026-10-14)

feature/live2(aeae8bdc)와 origin/develop(f621278f)의 변경을 통합했다. ManualExplorationUI는 기존 지도·탈출·시간 표시 41개 변경과 미니게임 717개 변경의 대상이 겹치지 않아 UIBuilder로 결합했다. 결과는 1,288개 엔티티이며 기존 엔티티 참조를 유지하고, 새 미니게임 엔티티의 내부 참조를 함께 연결했다. UI 구조 검사 오류 0, 양쪽 원본에 없던 경고 0이다. LocaleAdventureData의 각성석 안내·미니게임 번역은 키별로 모두 보존했고, 서로 다른 Maker 검증 기록도 유지했다.

공유 화면 종료 회귀에 실제 지도 정리 로직을 연결하고, 몬스터 이미지 회귀의 네이티브 Pivot·FlipX·LocalPosition 입력과 새 크기 상한을 반영했다. 프레임·좌우 반전 후 몸체 기준점과 비균일 외형 보정 검사를 포함한다. 공용 아이템 상세창 등 병합된 UI를 반영해 둘러보기 카탈로그를 44개 그룹·200개 방문 상태로 재생성하고 새 제목 7개의 번역을 등록했다. 이 기록은 호스트 코드·구조 검증이며 Maker·게시 실행 결과가 아니다. 운영 DB 접근이나 별도 저장 스키마 변경은 없으며, 운영 데이터 사본의 재접속 검증은 수행하지 않았다.

검증 결과: Python 회귀 153개와 Node 회귀 11개 통과(재실행 중복 제외), 843개 스크립트의 self 호출 검사 통과, git diff --check 통과. 번역 카탈로그의 기존 키 보존·키 중복 및 CSV 열 구조를 확인했다. Maker 검증은 사용자 별도 지시 전까지 수행하지 않는다.


## 스킬 장착·마법각인 표시 검토 (2026-10-15)

라이브 운영 제한에 따라 서버 변경·저장 형식·재화·재료 차감·확률·기존 ID는 수정하지 않았다. 스킬 장착/교체·숙련도 환급과 각인 정제/전승의 요청 소유권·버전·중복 처리·원복 경계를 검토했다. 확인된 제품 결함은 각인 상세가 내부 BP 값을 그대로 표시하는 한 곳이다. MagicEngravingPresenterLogic.FormatSocketLine의 상세도 기존 FormatOptionValue를 재사용하도록 고쳤으며 원본 옵션 값은 보존한다. 그 외 검토 범위의 추가 기능 결함이나 필수 구조 변경은 확인하지 못했다.

관련 호스트 검사 49건(스킬 UI 8, 정제 8, 전승 3, 다섯째 슬롯 10, 숙련도 후속 11, 전승 확인 2, 소모품 출처 4, 신규 표시 3)이 통과했다. 스킬 UI의 기존 실패는 ‘고유스킬’ 기대 문자열을 현행 ‘고유 스킬’로 수정한 뒤 해당 사례를 재검사했다. 정제/전승 검사에는 기존 저장 형식의 합성 입력·저장 실패 원복·재시도·재로드가 포함되며 실제 운영 DB 검증으로 확대하지 않는다.

Maker Refresh 이후 build Info 1,377 / Error 0 / Warning 0. 06:10:40 Navigate(OPEN_MAGIC_ENGRAVING)의 MODAL/MAGIC_ENGRAVING 전환 완료 및 GetEngravingData 성공 뒤 표시용 클라이언트 사본에 비교 후보를 넣고 기존 Refresh→SyncPendingChaosChoice 경로를 실행했다. 06:11:36 ENGRAVING_UNIT_PASS에서 물리 피해 감소 +5.0%와 마법 피해 감소 +7.5%의 제목·상세 일치, 화면 계층 활성, 원본 재고 보존을 확인했다. 사본과 팝업 상태는 즉시 원래 Snapshot으로 복원했으며 변경 RPC는 0회다. 화면 내용은 스크린샷이 아닌 실제 Text 필드와 로그로 판정했다.

임시 재현 입력·수정 전 소스·Maker 로그·최종 지문은 C:/Users/k05n1/AppData/Local/Temp/de-skill-engraving-review-2Ic4BP/에 보관했다. 지속 회귀는 engraving_socket_presentation_regression.py와 기존 테스트 목록에 등록했다. 구조 가이드의 표시 단위 계약을 함께 갱신했다. 운영 계정의 실제 차감·저장·재접속은 실행하지 않았다.
