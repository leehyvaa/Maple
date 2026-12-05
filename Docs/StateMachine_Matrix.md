# State Machine Matrix

## 은퇴·교관 — 저장 검증 경계

미지원 개별 작업·교관·성향 후보 버전 또는 손상된 레코드는 `로드 → 검증 실패 → 명령/저장 차단`으로 종료하고 원본을 보존한다. 구형 무표기/0/1 레코드는 기존 이관·재시도 흐름을 유지한다. 은퇴 확정은 기존 교관 생성·시설 포인트·공적 기록·소대/장비 연결 정리를 같은 저장 경계에서 수행하며, 확정된 CLAIMED 작업의 재요청은 추가 지급을 하지 않는다. 새 공적 기록은 별도 쪽 보관함에 같은 트랜잭션으로 쓰며, 보관함을 읽지 못하면 `READY → (거절 RETIRED_ARCHIVE_UNAVAILABLE) → READY`로 아무것도 바꾸지 않는다. 현재 은퇴 버튼은 기능 점검 미완료로 차단된 상태를 유지한다.

은퇴 화면은 `전승 스킬 선택 → StartRetirement 저장 확인 → 해당 작업 ClaimLifecycleJob → 교관 생성 확인 → MANAGEMENT/INSTRUCTOR 최신 조회·새 교관 선택`으로 이어진다. 시작 성공만으로 진료소로 이동하지 않는다. 미수령 은퇴 작업은 재진입 시 해당 작업의 수령을 이어가며 새 은퇴를 시작하지 않는다. 응답 지연·해석 실패는 원래 요청 ID·대상·선택을 보존하고 2초 비차단/10초 표시 해제 뒤 확정 증거를 자동 조회한다. 시작이 확정된 경우에만 동일 대원·스킬·retirementStartOperationId의 기존 작업을 찾아 파생 ID `retire-claim-<시작 ID>`로 수령 1회를 연계한다. 변경 재전송은 없고 취소는 정비하기로 돌아간다. 숨긴 화면은 늦은 확인으로 다시 열지 않는다.

교관 방출(2026-10-15)은 `확인 팝업 → RequestReleaseLifecycleInstructor → 교관·배정·대원 instructorId 삭제(한 저장) → 응답에서 교관 부재 확인 → 선택 초기화`로 끝난다. 같은 요청 ID 재전송은 영수증으로 무변경 성공이고, 없는 교관은 `INSTRUCTOR_NOT_FOUND`로 아무것도 바꾸지 않는다. 새 은퇴 시작은 `보유 교관 + RUNNING/READY 은퇴 ≥ 20`이면 `INSTRUCTOR_CAPACITY_FULL`로 거절하고, 이미 시작한 은퇴의 수령·재시도는 막지 않는다. 수령·취소가 끝난 작업은 그 저장에서 최근 20건만 남기며 진행 중·미수령·기록 이관 전 은퇴 작업은 정리 대상이 아니다. 교관 배정·해제·해임·성향 확정은 화면 방문을 넘어 원요청 하나를 보존한다. 2초에는 선택 팝업을 닫고 10초에는 표시 대기를 끝내며, 교관 카드 열람은 허용하고 미확정 교관 쓰기만 보호한다. 원요청 metadata 또는 endpoint·storage reason이 맞는 저장 확정 뒤 필요한 최신 조회를 수행한다(자동 읽기 합계 최대 2회, 정상 성향 후 기존 Load 1회는 유지). 결과 불명은 새 변경 요청으로 해결하지 않는다. 이미 확정된 업무의 화면 조회 예산만 소진되면 표시 잠금을 끝내고 기존 값과 확인 실패 안내를 유지한다. 이전 방문·다른 교관 응답은 현재 선택과 화면을 덮어쓰지 않는다. 확정 결과의 표시 예외는 선택 창과 원요청 종료를 막지 않으며, 해독 실패는 원요청 일치 확인과 기존 유한 최신 조회로 처리한다. 네 가지 변경의 제출 후 전송 예외에서도 원 ID를 보존하고 OFF 상태의2/10초 해제를 유지한다.

## 챔피언십 — 1인 인스턴스 간 공유

달력은 매월 1일 한국시간 05:00 시작·12일 진행이다. 현재 프론트 진입은 기능 점검 미완료로 차단한다. 미지원 시즌·경기·편성 버전은 `로드 → 오류 반환·저장 차단`으로 종료하며 원본을 보존한다. 경기 ID 충돌·생성 규칙 오류는 `대기열 유지 → 실패 반환`으로 끝내 CAS를 진행하지 않는다. 준비 중 고정 로스터가 없으면 해당 경기만 만료하며 다른 경기를 보존한다. 공유 보스의 `DEFEATED + settlementReceipt`에서만 참가자 처치 사실을 점수·버프로 투영하며, 영수증 없는 중간 상태와 타 참가자 처치 사실을 사용하지 않는다.

각 참가자의 요청은 공용 시즌의 `대기열 → 6인 매치 PREP → 편성 제출 대기 → 아카이브 저장 → 다음 PREP / RESOLVED` 상태를 CAS로 확정한다. 로컬 화면의 상태는 경기 권위가 아니다. 제출 충돌은 최신 시즌에서 재검사하며 이전 라운드 요청을 다음 라운드 제출로 적용하지 않는다.

최초 manifest는 `부재 → 시즌 문서 초기화 작성자 결정 → 단일 Set → CAS 갱신 가능` 순서다. 다른 작성자는 확정 문서를 다시 읽고, 초기화 응답이 불확실하면 Set 재시도 없이 대기/오류를 반환한다. 저장 성공 알림은 `화면 재조회 필요 → 요청 ID 소유 조회 → 최신 DTO 반영`만 유발한다. 알림이 없어도 대기·경기 화면은 15초마다 재확인하며, 같은 참가자가 리플레이·다른 화면으로 이동하면 자동 조회를 멈춘다. 서로 다른 월드 인스턴스의 실제 실행 확인은 게시 테스트에서 수행한다.

조회 장애는 초기화 작성자 결정 전에 반환한다. `ChampionsRequestRecoveryLogic`은 원 명령 ID를 보존하고 2초에 비차단 상태, 10초에 표시 대기 종료로 전환한다. 등록·큐·편성은 클라이언트에서 재전송하지 않으며 원 요청 metadata 1회와 공유 명령 확정 뒤 pure `RequestObserveSeason` 1회만 사용한다. 기존 `GetSeason`은 시즌 진행·보상 처리를 포함하므로 장애 재조회로 쓰지 않는다. 일반 조회 장애의 자동 pure 재조회는 최대 2회이며 기존 주기 갱신도 이 예산을 초기화하지 않는다. 확정 응답의 표시만 실패한 경우에도 비차단 상태로 정리하고 같은 예산을 이어 쓴다. 빠른 성공 응답으로 확정됐으면 metadata를 다시 조회하지 않고, metadata1회+확정 조회1회를 이미 썼으면 표시 실패가 추가 조회를 만들지 않는다. 해독/버튼 렌더/투영 소비 예외는 원 명령을 재전송하거나 완료를 취소하지 않는다. 최신 표시를 확인하지 못하면 종전 DTO를 보존하고 의존 명령만 막는다. 늦은 성공은 같은 방문에만 표시하고 리플레이를 자동 재개방하지 않는다. 서버는 동결한 조각·manifest CAS·라운드 archive를 기존 업무 큐에서 확인하고 정확한 원 ID/RPC의 `CHAMPIONS_SEASON` 증거를 발행한다. 개인 계정 쓰기 확인으로 대체하지 않는다. 정상 공유 ACK 후 투영·전송 예외는 원 RPC/ID의 CHAMPIONS_SHARED_CONFIRMED 증거로 표시 조회만 재개하며 별도 개인 보상을 재실행하거나 완료로 안내하지 않는다. manifest 제출 전 원 명령이 확정 거절되면 실패 metadata로 종결한다. 최초 생성 ticket 귀속 불명과 영수증으로 판정하지 못한 peer 변경은 해당 업무 제한을 유지하며 자동 성공으로 만들지 않는다.

## 문의 UI

진단 메모리는 기록/캡처/30초 정리 → 2시간 만료 제거·500묶음 우선순위 제한 → 보유 로그 전체 첨부 캡처·분할 업로드 → 전송 후 동일 캡처 재확인 → 접속 종료 시 제거 순서다. 클라이언트 참고 기록과 서버 지급/거래 기록은 서로 다른 출처다. 계정 조회의 선택적 구매 ID는 `GAME_GRANT_RECORDED / NOT_FOUND / READ_FAILED / READ_OR_DECODE_FAILED / INVALID_RECEIPT`로 구분하고 조회 중 권한 철회 시 전체 결과를 차단한다.

`OPEN_SUPPORT`는 `MODAL/SUPPORT`, `OPEN_SUPPORT_INBOX`는 `MODAL/SUPPORT_INBOX`를 소유하며 하나의 `SupportInquiryUI`에서 작성/운영 패널을 전환한다. 제출은 작성 → 안내 동의 → 게임 기록 자동 첨부 → 전송 → 접수 완료 또는 원 제출의 제한된 상태 확인으로 진행한다. 응답 유실 시 번호·원문·발생 시점·최초 첨부 수집 시각을 유지한다. 제출 요청 상태는 문의함 조회와 분리한다. 전송을 시작할 때 문의 번호·본문과 MSW 네이티브 사용자/프로필 소유권을 고정하며, 화면을 닫아도 같은 계정의 분할 전송은 계속된다. 응답이 불명확해도 문의·조각의 원 ID와 동결 원문을 보존하며 다시 제출하지 않는다. 2초에는 비차단 안내로 전환하고 10초에는 표시 대기를 끝낸다. 동일 native 사용자/프로필의 원 제출·조각 상태만 자동으로 최대 2회 조회하며, 정확한 조각 ACK는 다음 미전송 조각만 이어간다. 저장 결과 불명의 전체 문의는 서버에 남긴 정제 원문 witness와 기존 저장본의 모든 조각·크기·체크섬을 대조한 경우에만 확정한다. 부재·불일치·조회 실패는 성공이나 미제출로 추정하지 않으며 창을 닫고 플레이를 계속할 수 있다. 확정된 간격·일일 한도 거절은 입력을 유지한 채 전송 잠금을 해제한다. 확인된 사용자/프로필 변경 또는 월드 종료 때 개인 전송 상태를 정리한다. 숨겨진 화면의 성공은 현재 화면을 바꾸지 않고 같은 계정의 안전한 `PRODUCT_HOME`에서 완료 카드를 표시한다. 원래 작성 방문에서 2초 이전에 확정된 경우에만 `OPEN_PRODUCT_HOME` 완료 뒤 공통 완료 카드를 표시한다. 완료 팝업은 동결된 제출 분류를 사용해 한 번 추가한다. 조각 업로드 ACK, 실패, 응답 미확인은 완료 팝업을 띄우지 않으며 원본을 유지한다. 화면 종료는 문의함 조회 소유권·조회 내용·커서를 폐기하되 같은 네이티브 계정의 제출 소유권·동결 본문·분할 전송은 유지한다. 문의 루트의 CanvasGroup을 공통 전환기가 관리하며, 닫기 한 번으로 홈 전환과 문의 루트 비활성화를 함께 완료한다. 운영 문의의 계정 조회 전환은 `OPEN_OPERATIONS_ADMIN`에서 서버 권한 확인 후 `ACCOUNT` 조회를 시작한다.

`OPEN_WORKSHOP`은 `MODAL/WORKSHOP`을 소유한다(2026-10-22). 열기 → 로딩(`RequestGetWorkshop`) → 목록 표시 → 장비 선택·수량 조절 → [제작하기] 대기(`PendingId`, `WORKSHOP_REQUEST_TIMEOUT_SECONDS` 초과 시 대기 해제, 응답 없는 제작을 같은 장비·수량으로 다시 누르면 같은 clientActionId를 재사용해 서버가 재생 처리) → 결과 반영으로 진행한다. 응답은 대기 중인 clientActionId와 같을 때만 반영한다. 닫기·ESC·바깥 영역은 `OPEN_PRODUCT_HOME`이며 세션 재설정(`ResetSession`)은 선택·대기 상태만 비우고 서버 보유량을 바꾸지 않는다.

`OPEN_MANA_REFINERY`는 `MODAL/MANA_REFINERY`를 소유한다(2026-10-26, 본부 HOME의 옛 이적시장 버튼). 열기 → 로딩(`RequestGetManaRefinery`) → 칸·벨트 표시 → (열린 빈 칸 + → 공명기 선택 팝업 → [장착하기]) / [해제] / [마나석 판매하기] / [업그레이드] 대기(`PendingId`, `WORKSHOP_REQUEST_TIMEOUT_SECONDS` 초과 시 대기 해제) → 결과 반영으로 진행한다. 응답은 대기 중인 clientActionId와 같을 때만 반영한다. 화면이 열려 있는 동안 칸 타이머는 마지막 투영부터 1초마다 줄고, 다음 마나석 시각이 지나면 5초에 한 번까지 다시 조회한다(생산 판정은 서버). 닫기·ESC는 `OPEN_PRODUCT_HOME`, `ResetSession`은 대기 상태와 선택 팝업만 닫는다. BGM은 본부 곡을 유지한다.
전투 결과에 `RETREAT`(연막탄, 2026-10-22)가 추가됐다. 패배·부상·약탈·보상 없이 현재 HP를 커밋하고 노드 기능 점유만 푼다(쿨타임 없음). 하급은 직전 노드로 즉시 이동, 중급·상급(또는 직전 노드가 가득 참)은 `party.tacticalRetreat.remainingMoves` 1·2를 주며, 남은 동안 런은 `ACTIVE_WAITING_INPUT`이지만 `MOVE_PARTY`·가방 명령·`ABANDON_RUN`만 허용한다(그 외 `TACTICAL_RETREAT_PENDING`). 후퇴 이동은 게이지를 쓰지 않고 중간 노드 기능을 발동하지 않으며, 인접 노드가 모두 가득 차면 남은 이동권이 사라진다. 공유 보스 연막은 `DetachParty(..., "TACTICAL_RETREAT")` 후 같은 후퇴 규칙을 따른다. 전술장비 칸은 `READY → USED` 한 방향이며 런 종료 시 소멸한다.

문의는 계정당 30초 간격, 한국 시간 자정 기준 하루 10건으로 제한한다. 성공 접수 수와 마지막 접수 시각은 문의 저장소의 계정별 할당량 키에 문의·첨부와 원자 저장하며 재접속에도 유지한다. 중복 재확인은 횟수를 늘리지 않는다. 간격/일일 한도 거절은 원문을 유지하고 입력·동의·발송 잠금을 해제하며 각각 `ui.support.rate_limited`/`ui.support.daily_limited`를 표시한다. 응답 유실은 동일 문의 번호와 동결 원문을 유지한다.

## 탐험 결산 시각

`FINISHED_UNCLAIMED/CLAIMABLE → 결산 envelope 생성`에서 `settlementAtUtcMs`를 한 번 정한다. 저장된 중간 결산의 재개는 시각·cargo를 재사용하고, 완료 후 결과 재조회/ACK는 새 결산을 만들지 않는다. 자동의 사용자 선택 대기는 `job.settlement`를 함께 저장하고 완료 시 `job.result.settlement`로 옮긴다. 날짜·기간 실적은 이 시각으로 기록하고 출발·결과창 확인 시각으로 대체하지 않는다.

## Global UI Transition

일반 화면의 현행 상태는 아래 [UI Transition](#ui-transition)의 `IDLE → PREPARING → CROSS_FADING → IDLE`다. 최초 실행·확정 탐험 진입만 [Illustrated Loading](#illustrated-loading)을 함께 사용한다. 예전 검은 전환 오버레이의 `FADING_OUT → LOADING → FADING_IN`을 모든 화면의 기본 경로로 적용하지 않는다.

## Main Tutorial Flow

| Current state | Trigger | Guard | Side effect | Next state |
|---|---|---|---|---|
| `READY` | Snapshot contains incomplete `FLOW_MAIN` | `rewardGranted != true` | Acknowledge the onboarding start once for the current `grantGeneration` (no items; starting meso comes from account creation), persist. A failed acknowledgement (e.g. `FEATURE_DISABLED` while the server has not read its operational switches yet) retries after `UIPresentationRuleData.TUTORIAL_GRANT_RETRY_SECONDS` | `STEP_ENTER_EXPEDITION` |
| `STEP_ENTER_EXPEDITION` | Expedition entry navigation is observed | Expected action matches; DUNGEON_SELECT card closed | Persist next step | `STEP_SELECT_DUNGEON` |
| `STEP_SELECT_DUNGEON` | Selecting `DUN_NLOW_FOREST` emits `DISPATCH_DUNGEON_SELECTED:DUN_NLOW_FOREST` | Target `DISPATCH.DUNGEON:DUN_NLOW_FOREST` is the listed button of that dungeon (LOWER grade tab; the first merged dungeon since 2026-10-24) | Persist next step | `STEP_CONFIRM_DUNGEON` |
| `STEP_CONFIRM_DUNGEON` | Dungeon confirmation emits `DISPATCH_DUNGEON_CONFIRMED` | Dispatch screen is in dungeon phase | Persist next step | `STEP_SELECT_MEMBERS` |
| `STEP_SELECT_MEMBERS` | Required member count emits `DISPATCH_MEMBERS_READY` | Members are valid and selectable | Persist next step | `STEP_CONFIRM_MEMBERS` |
| `STEP_CONFIRM_MEMBERS` | `OPEN_MANUAL` navigation is observed | Manual mode route succeeds; the server rigs this guided run so one PORT rest node lies within `ExplorationNumericRuleData.TUTORIAL_REST_MAX_START_HOPS` (2) of the start | Persist next step | `STEP_MOVE_NODE` |
| `STEP_MOVE_NODE` | The map renders the party on a new node of the same run (`MANUAL_PARTY_MOVED`) | Message-only step (`MESSAGE:MANUAL.NODE_ACTIONS`, union of `CommandPanel/Action1Button` and `Action2Button`; 2026-10-10, was `MANUAL.JOURNAL`): the panel hangs from the action row's top edge over the camp (node-function until 2026-10-11) and tactics buttons and the food bar so the map nodes stay clickable (2026-10-11, previously above the row), no dimmer and no forced click; since 2026-10-11 every node the party can move to now gets a gold frame resolved from the rendered map (`ManualExplorationMapPresenterLogic.MoveTargetNodes` → `TutorialFlowLogic.FrameMoveTargets`), and the step waits (target retry) while none is drawn | Persist next step | `STEP_FINISH_FIRST_RUN` |
| `STEP_FINISH_FIRST_RUN` | `SHOW_MANUAL_SETTLEMENT` navigation, or the client is back on `PRODUCT_HOME` | Hidden waiting step (`targetKey=NONE`): never dims the screen | Persist next step | `STEP_OPEN_OBJECTIVES` |
| `STEP_OPEN_OBJECTIVES` | `OPEN_OBJECTIVES` navigation is observed | Objectives button visible | Persist next step | `STEP_OPEN_ACHIEVEMENTS` |
| `STEP_OPEN_ACHIEVEMENTS` | Achievement tab clicked | Target handler generation matches | Persist next step | `STEP_CLAIM_FIRST_EXPEDITION` |
| `STEP_CLAIM_FIRST_EXPEDITION` | Claim success emits `OBJECTIVE_CLAIMED:ACH_FIRST_NORMAL_ESCAPE` | Claim row visible; an already `CLAIMED` row (Claim All) advances immediately; the message panel is placed above the whole achievement row so its name stays readable | Persist next step | `STEP_CLOSE_OBJECTIVES` |
| `STEP_CLOSE_OBJECTIVES` | `OPEN_PRODUCT_HOME` navigation is observed | Expected action matches | Persist next step | `STEP_OPEN_MANAGEMENT` |
| `STEP_OPEN_MANAGEMENT` | `OPEN_MANAGEMENT` navigation is observed | Expected action matches | Persist next step | `STEP_OPEN_MAGE_DETAIL` |
| `STEP_OPEN_MAGE_DETAIL` | `OPEN_MEMBER_DETAIL` navigation is observed | First gallery member (`MANAGEMENT.DETAIL:FIRST`) selected, then right quick-panel Detail button pressed | Persist next step | `STEP_OPEN_SKILL_LOADOUT` |
| `STEP_OPEN_SKILL_LOADOUT` | `OPEN_CHARACTER_SKILLS` navigation is observed | Skill loadout button visible | Persist next step | `STEP_SELECT_SKILL_SLOT` |
| `STEP_SELECT_SKILL_SLOT` | Slot 1 clicked | Loadout loaded and no request in flight | Persist next step | `STEP_SELECT_SKILL_STONE` |
| `STEP_SELECT_SKILL_STONE` | `작열탄` stone row clicked | Stone exists in candidates (the popup turns to its page). When the selected slot lists no such stone (e.g. a TUTORIAL-only operator reset after it was already learned), `IsStoneLessonMissing` skips this step and `STEP_EQUIP_SKILL_STONE` together (2026-10-10) | Persist next step | `STEP_EQUIP_SKILL_STONE` (or `STEP_SKILL_SYNERGY` when skipped) |
| `STEP_EQUIP_SKILL_STONE` | `UseSkillStone` success emits `SKILL_STONE_EQUIPPED` | Apply pressed twice (confirm) | Persist next step | `STEP_SKILL_SYNERGY` |
| `STEP_SKILL_SYNERGY` | Its confirm button (`TutorialRoot/MessagePanel/ConfirmButton`) is pressed | `targetKey=CONFIRM` / `completionMode=CONFIRM` (2026-10-11): on `MEMBER_DETAIL` or `PRODUCT_HOME`, once the transition is idle and no loadout request is in flight, a centered message over a full dimmer replaces the skip button with a confirm button. Signals and other navigation never pass it | Persist next step, close the loadout popup if open, then `Navigate("OPEN_SCOUT")`. Saves at the retired `RETURN_HOME_AFTER_EQUIP` / `VISIT_SCOUT` resume here | `STEP_SEND_FIRST_SCOUT` |
| `STEP_SEND_FIRST_SCOUT` | Scout start emits `SCOUT_STARTED` | Runs after the SCOUT first-entry help film closes; target `SCOUT.SLOT_1_ACTION` (resolves to the Yes button of `FacilityDialog/ScoutPanel/Confirm` while the one-ticket confirmation is open). `TutorialFlowLogic.IsScoutLessonDone` skips the step when slot 1 already holds a job (running, or finished and awaiting its claim) or the start button is disabled (no ticket) | Persist next step | `STEP_FINISH_FIRST_SCOUT` |
| `STEP_FINISH_FIRST_SCOUT` | Instant completion emits `SCOUT_RECRUITED` | Target `SCOUT.SLOT_1_INSTANT` (resolves to the confirmation Yes button while it is open). `IsScoutLessonDone` skips the step when slot 1 is not scouting or the instant button is disabled (no Time Accelerator). The accelerator for this step is the free `promotion_speed_ticket_free` from the first-run achievement (`ACH_FIRST_NORMAL_ESCAPE`, added 2026-10-10 and not retroactive); accounts that claimed it earlier, or a TUTORIAL-only reset that keeps the achievement claimed, skip the step unless they hold another accelerator | Persist next step | `STEP_EXPLAIN_RECRUIT` |
| `STEP_EXPLAIN_RECRUIT` | Reading the `SCOUT:RECRUIT_INFO` help film emits `HELP_READ:SCOUT:RECRUIT_INFO` | `targetKey=FILM:SCOUT:RECRUIT_INFO` (2026-10-11): the tutorial panel stays hidden; once the recruit contract (`RecruitRevealUILogic.Active.phase=SETTLED`) is on screen, `HelpOverlayLogic.OpenHelp` explains potential, unique skills and the five general slots. `HelpOverlayLogic.Close` publishes `HELP_READ:<key>` only for TAP/ACTION; a film closed unread reopens. With no reveal open or queued (reconnect after the recruit) the step passes | Persist completed state; the closing message (`ui.p2.common.tutorial.complete`) waits until the recruit reveal has closed and the screen underneath is clear, then dims around that screen's "?" with a confirm panel once (session-only `CompletionNoticePending`, 2026-10-11; previously a shared notice over the contract) | `COMPLETED` |
| Any active step | First-entry help film open/pending (including a raised dungeon node film), help film open, loading illustration or transition visible | `OnboardingPresentationGateLogic` / `FeatureIntroCardLogic.IsBlockingTutorial` | Hide overlay without mutating progress | Same step |
| Any active step | Skip button | Flow allows skip | Persist skipped state and hide overlay | `SKIPPED` |
| Any active step | Target or screen not ready | Required screen ownership or semantic target cannot be resolved yet | Hide overlay without mutating progress; after navigation advancement retry screen ownership and target resolution every 0.2 seconds | Same step |
| Any active step | Target wait reaches 10 seconds | Target is still unavailable | Log `TARGET_WAITING`; keep waiting without marking completed or skipped | Same step |
| Any active step | Layout changes or a transition starts | Target and ancestors must be enabled and visible | Track world corners every 0.1 seconds; hide during transitions; place the message within screen bounds | Same step |
| Any active step | Generic `Load` response arrives after a newer local tutorial advance | Same `grantGeneration` and incoming step order is lower than the current step, or a non-terminal snapshot would replace a terminal state | Log `DE-TUTORIAL LOAD_STALE_IGNORED` and keep current presentation/progress; the in-flight newer save remains authoritative | Same step |
| Any tutorial state | Operator account reset with the TUTORIAL scope (the Maker-only `tutorialreset` command was retired on 2026-10-10) | Operator-approved reset of the account | Increment `grantGeneration`, reset `Resources.tutorialState` (including `seenCards`, so first-entry cards show again); the first-expedition receipt reopens only when PROGRESS, CURRENCY and INVENTORY are reset too; the next login snapshot applies it | `STEP_ENTER_EXPEDITION` |
| Any league state | Maker-only `leagueticket [count]` | Non-published runtime and valid player owner | Grant `count` (default 10) league tickets to `PlayerLeagueComponent`, reset recharge count, commit atomic save, notify client | Same state with recharged balance |

The three characters created by account bootstrap remain intact. Since 2026-10-10 the tutorial ends by having the player send one scout from slot 1 and instant-complete it, using tickets the player already holds (the first-expedition achievement now includes one `promotion_speed_ticket_free`); it still pays no starter items/tickets, and each scout step is skipped when its button is disabled. The account reset TUTORIAL scope resets tutorialState/seenCards and increments grantGeneration without deleting characters or other progression; the first-expedition achievement reopens only when PROGRESS, CURRENCY and INVENTORY are reset in the same operation. TARGET_CLICK completion consumes one current flow/step/grantGeneration record; replacement clicks, Advance, Skip, reset and End/Begin invalidate the previous reservation through ClearAdvance. Reservation0 completes through the same path. Developer command `leagueticket` (aliases: `leagueticketrecharge`, `ticketrecharge`, `league.ticket`) grants 10 passes by default for QA testing without deducting dimension crystals.

수동 탐험 상태 거절 복구(2026-10-21): `COMMAND:*` → 상태/포트 거절 → `LOADING:STATE_RECOVERY`(상세 조회 1회). 미니게임 완료·전투 재생 확인·보스 준비 거절은 각 전용 복구 상태가 먼저 받는다. 성공하면 권위에 따라 `IDLE`·대기 전투/활동·기존 정산·본부로 분기한다. 실패/손상 응답/조회 시간 초과는 `RECOVERY_REQUIRED` → 확인(상세 재조회) 또는 취소(본부, 서버 기록 보존)다. 기존 `Load → DETAIL:* → 시간 초과 → Load` 반복은 종료하며, 늦은 응답은 요청 ID가 일치하지 않아 무시한다. 소대의 확정 종료와 상위 ACTIVE_WAITING_INPUT이 어긋난 서버 상태는 다음 정상 소유 요청에서 기존 종료 결과를 한 번 `FINISHED_UNCLAIMED`로 전환한다.

## 탐험 발자국 관측·표시

| 현재 상태 | 사건 | 처리 | 결과 |
|---|---|---|---|
| 노드 A | 실제 A → B 이동 성공 | 공통 위치 변경에서 A의 출발 흔적과 B의 도착 흔적을 항상 생성; A의 잔류 파티·B 도착 파티가 각각 감각 해석 | 노드 B 및 발견된 관측 |
| 노드 A | 이동 차단 또는 A → A | 통과 흔적 추가 없음 | 기존 상태 |
| 흔적 미관측/관측 | 새 흔적 발견 또는 해석 등급 상승 | 감지 성공부터 실제 통과 방향 공개, 시기·상태는 기존 등급 유지. 관측별 ID 보존·발급 후 노드의 공개 관측을 묶은 로그 1건 저장 | 최신 관측과 과거 기록 |
| 관측된 흔적 | 별도 전체 제거 이벤트 / 공용 틱 만료 (흔적 지우며 이동한 구간은 처음부터 기록 없음, 2026-10-25) | 원본 수명에 따른 자연 소멸과 파생 흔적 정보 동기화 유지. 독립 근접 감지와 과거 로그 보존 | 남은 관측만 표시 |
| 지도 표시 | 관측 목록 갱신 | 추가 감각 조건 없이 실제 이동 방향으로 회전한 같은 방향 간선 띠 하나를 간선 중심선에 기본 보폭 30으로 표시하고 반투명 받침을 뒤에 배치. 발자국 33×33·받침 24×32 고정, 짧은 구간은 한 개부터 배치하며 방향별 최대 32개. 노드 경계를 뺀 빈 구간을 채우며 공간이 없거나 공개 간선이 없는 흔적은 그림을 생략하고 기록 보존. 기록·툴팁에는 시기·상태 설명만 표시하고 방향은 이미지로 전달. 빈 목록도 기존 표식과 받침을 함께 숨김 | 현재 표식 |
| 툴팁 표시 | 포인터 이탈 | 0.18초 뒤 숨김 예약, 그 전에 툴팁 진입하면 취소·내부 스크롤 허용 | 표시 유지 또는 숨김 |

## AI 흔적 전술

| 현재 상태 | 조건 | 행동 | 다음 판단 |
|---|---|---|---|
| 파티 사냥/균형 | 최근 방향 흔적(균형은 소모·부상 확인 시) | 관측 목적지로 한 칸 이동 | 새 관측으로 재평가 |
| 매복 준비 | 현재 노드 자세 없음 | `AMBUSH` | 실제 자세 적용 확인 |
| 매복 자세 | 자세 적용됨 | 없음(2026-10-24 대기 폐지, 2026-10-25 `WAIT` 명령 폐지) | 단서 처리 완료, 다음 행동으로 이동 |
| 대기 중 | 조우·위험·흔적 만료 | 기존 조우/생존/주 전략 | 동일 흔적 반복 준비 금지 |
| 몬스터 사냥/보물 계열 | 최근 소모·부상 미확인 흔적·공격적 파밍 아님 | 관측 방향에서 한 번 이탈 | 본래 목표 재평가 |

실시간·일괄 자동과 수동 탐험의 라이벌이 같은 정책·명령 경로를 사용한다. 매복은 기습 확정이 아니며 일방 감지가 성립해야 한다. 선택 필드 `autoStrategyState.traceTactics`만 보충하고 기존 저장 상태를 유지한다.

## Manual Immediate Reward Summary

| Current state | Trigger | Guard | Side effect | Next state |
|---|---|---|---|---|
| Manual command pending | Server domain resolves combat victory or final mining | Source is `MONSTER`, `RIVAL`, or `MINING` | Build positive before/after delta candidate only | Commit pending |
| Commit pending | UnitOfWork commit succeeds | Result mutated, run identity valid, exact `clientActionId` retained | Promote immutable v2 itemized summary and return it once | Client handoff pending |
| Commit pending | Save fails, request duplicates, or no mutation occurs | Any commit condition is false | Discard candidate; expose no summary | Manual flow fallback |
| Client handoff pending | Owned response arrives | `sourceActionId` equals the exact owned request ID and contract validates | Replace stale handoff with one summary | Replay or popup transition |
| Client handoff pending | Response is stale, malformed, or source mismatches replay | Validation fails | Clear handoff and log diagnostic | Manual flow fallback |
| Manual combat replay | Exit button or automatic post-combat timer fires | Transition has not already been claimed | Atomically claim transition and consume handoff once | Reward summary or manual map |
| Final mining presentation | Command presentation completes | Valid mining summary is staged | Consume handoff and open modal directly | Reward summary |
| Reward summary | Confirm button is pressed | Confirm is not already in progress | Disable button, close modal, preserve exploration session | Manual map or settlement |
| Any manual session state | Session reset, new run, end play, or invalid popup payload | Always | Clear pending summary and modal state | Safe fallback |
| Any screen | Unknown navigation action | No registered handler | Log warning without resetting the current owner | Current state |

The v2 row vocabulary is ordered as item rows `low_mana_stone`, `mid_mana_stone`, `high_mana_stone`, `low_ore`, `high_ore`, `rare_resource`, followed by auxiliary `SUPPLY`. Finalized rows are unique, positive, strictly ordered, and limited to eight. Command-owned mining candidates survive the command-to-advance merge only when the advance result has no candidate; dual candidates fail with `REWARD_SUMMARY_CANDIDATE_COLLISION`.

Recovered resources use the shared validation and normalization boundary during active-run migration and gameplay mutations. The resource gate prepares all parties before publishing conversions, derives missing legacy ore and rare-resource balances with the shared reward policy and frozen run grade before V2 defaults, preserves legacy fields and receipts, and reports missing V2 defaults as a change. Corrupt maps, unsupported versions, or missing required rules do not publish partial conversions. Existing settlement cargo is immutable. New cargo uses `settlement-v9-emergency-bag`, applies retained basis points and the winning party's non-stacking personality gold bonus, converts recovered mana stones to meso, then applies the frozen monthly meso multiplier to that combined base amount.

장비 공간 부족은 정산 실패 확정이 아니라 `BLOCKED_INVENTORY` 일시 정지다. 사용자가 관리 화면에서 장비를 판매한 뒤 같은 정산을 다시 요청하면 immutable cargo와 기존 settlement ID를 유지한 채 `GRANT_INVENTORY`부터 재개하며, 이미 적용된 단계는 idempotency 영수증으로 중복 지급하지 않는다.

## Exploration Entry Flow (R1)

| 현재 상태 | 입력 / 트리거 | 조건 / 가드 | 처리 / 부수효과 | 다음 상태 |
|---|---|---|---|---|
| PRODUCT_HOME | '탐험하기' 버튼 클릭 | 슬롯에 남은 세션 탐험 없음 (`activeRun == nil` and `job == nil`) | `DISPATCH_OVERVIEW` 확인 후 `OPEN_DUNGEON_EXPEDITION` 라우팅 | DISPATCH (던전 선택) |
| PRODUCT_HOME | '탐험하기' 버튼 클릭 | 슬롯에 남은 세션 탐험 존재 | 자동 정리(대기 replay ACK / 완료 claim / 수동 `ABANDON_RUN` / 자동 ACK·CANCEL), 접속 종료 폐기 판이면 미확인 `DISCONNECT_ABANDON` 안내 → `ACK_CLOSURE` 저장 성공 후 던전 선택 이동(종료 건당 1회, 재접속 유지; 실패 시 재시도) | DISPATCH (던전 선택) |

## Skill Loadout Flow

| 현재 상태 | 입력 / 트리거 | 조건 / 가드 | 처리 / 부수효과 | 다음 상태 |
|---|---|---|---|---|
| MANAGEMENT / MEMBER_DETAIL | '스킬 관리' 버튼 클릭 (`OPEN_CHARACTER_SKILLS`) | 캐릭터 ID 유효 | 부모 화면 유지, `SkillLoadoutUI` 팝업 표시, 슬롯 1~5 및 고유 스킬, 보유 스킬석 투영 | SKILL_LOADOUT_POPUP |
| NODE (전투 배치 준비) | 출전 대원 짧은 탭 (`OPEN_CHARACTER_SKILLS`) | 배치 준비 중, 전투 미시작 | 전투 시작 차단, 대원 스킬 및 슬롯 조회 팝업 표시 (전투 준비 중에는 확인 전용) | SKILL_LOADOUT_POPUP |
| SKILL_LOADOUT_POPUP | 일반 슬롯 및 스킬석 선택 후 [적용] 클릭 | 본부 정비 중, 슬롯 규칙 만족 | 재고·캐릭터 예상 버전을 포함한 `RequestUseSkillStone` 요청, 스킬석 1개 소모, 교체 확인의 예상 돌 개수 표시, 슬롯 스킬 교체·숙련의 돌 환급과 실제 지급량 표시 | SKILL_LOADOUT_POPUP |
| SKILL_LOADOUT_POPUP | 고유 슬롯에서 해금 스킬 선택 후 [적용] 클릭 | 본부 정비(정비 갤러리·대원 상세), 출전·시설 작업 잠금 아님, 5번 슬롯의 실제 차수와 중복 아님(구형 전승 ID·전수 차수 포함) | `RequestEquipUniqueSkill` 요청, `ValidateDedicatedSelection`으로 같은 정책 재검사, 비용 없이 장착 단계 갱신, 스킬석 미소모 | SKILL_LOADOUT_POPUP |
| SKILL_LOADOUT_POPUP | 5번 슬롯에서 보유 고유스킬 선택 후 확정 | 4차 승급, 본부 정비, 출전·시설 작업 잠금 아님, 동일 스킬 중복 아님 | `RequestEquipFifthSlotUniqueSkill` 요청, 무료 장착, 실제 교체만 숙련도 1·경험치 0으로 초기화, 예상/실제 숙련의 돌 개수 표시 및 원자 저장; 같은 스킬은 숙련도 유지·환급 없음 | SKILL_LOADOUT_POPUP |
| SKILL_LOADOUT_POPUP | 닫기 / ESC / 부모 화면 이탈 | 항상 | 팝업 닫기 및 핸들러 해제, 부모 화면 복귀 | 부모 화면 (MANAGEMENT / NODE) |

스킬 선택·거절·은퇴 요청은 `원요청 소유권 + 표시 제한시간 → 대기 화면 갱신 → 실제 전송 → 동일 요청 응답/확정 증거` 순서다. 첫 렌더 전에 제한시간을 등록하므로 전송 전 렌더 예외도 2초 비차단·10초 표시 해제로 끝난다. 전송된 요청은 닫기·새 방문에도 최초 ID와 동결한 인자를 보존하고 변경을 재전송하지 않는다. 자동 확인은 메모리 metadata 조회와 확정 후 필요한 snapshot을 합쳐 최대 2회다. 확정 알림이 먼저 도착하면 아직 전송하지 않은 metadata 조회만 취소하고 확정 후 조회로 교체하며, 이미 쓴 조회 예산을 환급하지 않는다.

숙련의 돌 사용 요청의 잘못된 배분 행은 `요청 크기 검사 통과 → fingerprint 입력 거절(MASTERY_SPEND_INVALID) → 무차감 실패 응답`으로 종료한다. 이 입력 때문에 계정이 저장 차단 상태로 전환하지 않는다. 정상 사용·완료 요청 재전송은 기존 원자 저장·영수증 경로를 따른다.

숙련의 돌 완료 요청은 `인증된 업무 실행 → 완료 영수증·동결 인자 확인 → 무차감 성공 또는 REQUEST_CONFLICT`로 끝난다. 완료 뒤 대원의 탐험 잠금·은퇴·제거는 기존 성공을 실패로 바꾸지 않는다. 영수증이 없으면 기존 대원 상태·버전·배분 검증과 원자 저장을 거친다.

스킬북의 비표준 슬롯 키는 `요청 크기 검사 → SlotIndex 형식/안전 정수 검사 → SKILL_SLOT_INVALID`로 종료하며 스킬북·슬롯·숙련도를 변경하지 않는다. 표준 키는 이후 기존 슬롯 해금·종류·등급·중복·개수 제한을 검사한다. 숙련도 소비도 PlanStoneSpend에서 정식 슬롯 키·안전 정수·최대 슬롯 범위를 확인하고 잘못된 키는 MASTERY_SPEND_INVALID로 무소비 종료한다. 과거 완료 영수증의 동일 요청은 이 검사 전에 무변경 성공으로 처리한다.

전승 고유스킬 선택은 `후보 확인 → 해금 확인 → 실제 차수 종류/액티브 개수 검사 → 중복 확인 → 교체·숙련도 환급` 순서다. 혼합 고유스킬을 패시브 전용 슬롯에 요청하면 `ACTIVE_SLOT_RESTRICTED`, 전체 액티브 상한을 넘기면 `ACTIVE_SKILL_LIMIT`로 끝나며 미결 선택·슬롯·숙련도·환급을 변경하지 않는다. 구형 계통 ID의 장착 수 계산은 저장된 `inheritedLevel`을 사용한다. 교관 후보 제외·보조제 자격·슬롯 중복·숙련도 유지 여부도 실제 차수로 비교한다. 같은 ID의 다른 차수는 교체·환급하고 같은 차수의 구형/정확한 ID는 숙련도를 보존한다. 5번 슬롯의 보유 고유스킬 재선택도 이 기준을 적용하며 같은 실제 차수에서는 변경·환급 저장을 실행하지 않는다. 후보명·기존 슬롯명·교체 확인명도 각각의 실제 차수를 사용한다. 스킬석 사용 후 ValidateLoadout 진단은 정상 INHERITED 고유스킬을 인식하고 차수 중복·슬롯 해금·종류 제한을 검사한다.

## Promotion Claim Growth Flow

2026-10-21: 성격은 생성 시 고정된다. 승급 성격 비교 팝업과 선택 상태를 제거했다.

| 현재 상태 | 입력 / 트리거 | 조건 / 가드 | 처리 / 부수효과 | 다음 상태 |
|---|---|---|---|---|
| MEMBER_DETAIL·MANAGEMENT (승급 [완료]) | 승급 수령 성공 응답 수신 | 수령 요청 ID 일치, 같은 화면·같은 방문, 대기 레벨업 있음, 성장 큐 비활성 | 레벨업 결과(`SKILL_CHOICE`)를 진행한 뒤 수령한 화면(정비 갤러리 또는 대원 상세 OVERVIEW)을 다시 연다 | 원래 화면 |
| MEMBER_DETAIL·MANAGEMENT (승급 [완료]) | 승급 수령 성공 응답 수신 | 위 조건 중 하나라도 불일치 | 화면 갱신만 한다. 레벨업 제안은 저장된 채 이후 레벨업 흐름에서 진행 | 현재 화면 |
| 구버전 저장의 승급 후보 PENDING | 업데이트 후 로그인 | 새 로그인 저장 전 | 기존 성격 유지. 남은 후보를 RESOLVED/appliedCandidate=false로 저장한 뒤 요청 허용 | 선택 종결 |

## Maker Skill Showcase

| 현재 상태 | 입력 | 처리 | 다음 상태 |
|---|---|---|---|
| PRODUCT_HOME | 시연하기 (`OPEN_SHOWCASE_MENU`) | Maker Play·비배포 검사 (운영 권한과 독립) | SHOWCASE_MENU |
| SHOWCASE_MENU | 스킬 시연 (`OPEN_SKILL_SHOWCASE`) | Maker Play 검사, 4×3 육각형 판의 시전자·표적 배치 준비, 기본 몬스터 스킬 189종 필터 | SKILL_SHOWCASE |
| SKILL_SHOWCASE | 필터·검색·스킬 선택 | 이전 재생 정리, 로컬 원본 카탈로그 조회 및 사용 대기 | SKILL_SHOWCASE |
| SKILL_SHOWCASE | 시전자·표적 배치 또는 배치 초기화 | 반복·재생 정리, 진영별 배치 칸 갱신 | SKILL_SHOWCASE |
| SKILL_SHOWCASE | 스킬 사용·클립 선택 | 현재 배치에서 공용 모션·이펙트 재생 | SKILL_SHOWCASE |
| SKILL_SHOWCASE | 반복/자동 순회 | 5초 간격 현재 스킬/다음 스킬 재생 | SKILL_SHOWCASE |
| SKILL_SHOWCASE | 정지 | 반복·순회 해제, 모션·이펙트 구독 정리 | SKILL_SHOWCASE |
| SKILL_SHOWCASE | 본부로 돌아가기 또는 화면 이탈 | ResetSession으로 임시 연출 정리, 서버 명령 없음 | PRODUCT_HOME 또는 요청 화면 |

## Maker Background Showcase

| 현재 상태 | 입력 | 처리 | 다음 상태 |
|---|---|---|---|
| SHOWCASE_MENU | 배경 시연 (`OPEN_BACKGROUND_SHOWCASE`) | Maker Play·비배포 검사, 숲·광맥 기본값으로 독립 미리보기 표시 | BACKGROUND_SHOWCASE |
| BACKGROUND_SHOWCASE | 배경 5종 또는 광맥·이벤트 선택 | 공용 배경·발판 구성 적용, 광맥 3개 또는 이벤트 예시 표시 | BACKGROUND_SHOWCASE |
| BACKGROUND_SHOWCASE | 홈 또는 화면 이탈 | ResetSession으로 미리보기 숨김, 저장·보상 명령 없음 | PRODUCT_HOME 또는 요청 화면 |
| 배포 플레이 | OPEN_BACKGROUND_SHOWCASE | 진입 거부, 홈 버튼 숨김 | 현재 화면 유지 |

## Maker UI Tour

| 현재 상태 | 입력 | 처리 | 다음 상태 |
|---|---|---|---|
| SHOWCASE_MENU | UI 둘러보기 | Maker·운영 권한 검사, 원본 UI의 표시용 복제와 예시 구성 | UI_TOUR |
| UI_TOUR | 이전·다음 | 화면 상태 순환; 양 끝 순환, 실제 게임 명령 없음 | UI_TOUR |
| UI_TOUR | 미리보기 구성 실패 | 부분 복제·그룹 캐시 정리, 실패 안내 표시; 다음 방문에서 재시도 | UI_TOUR |
| UI_TOUR | 운영으로 | 복제 루트 제거 후 등록된 운영 진입 경로로 복귀 | OPERATIONS_ADMIN |
| UI_TOUR | 화면 이탈·Maker 종료 | ResetSession/OnEndPlay로 복제·이벤트 정리 | 요청 화면 또는 종료 |
| 배포 플레이 | OPEN_UI_TOUR | 진입 거부, 제목바 버튼 숨김 | 현재 화면 유지 |

## Maker Mini-game Test

| 현재 상태 | 입력 | 처리 | 다음 상태 |
|---|---|---|---|
| HOME | 미니게임 테스트 | Maker 전용 4종 선택과 스탯 입력 표시 | MINIGAME_TEST |
| MINIGAME_TEST | 설정 적용 | 서버가 중립 파티로 실제 요구 스탯·성공 점수·감각 보정 계산 | 미리보기 준비 |
| 미리보기 준비 | 종류·스탯·등급·테마 변경 | 미리보기와 대기 응답 무효화; 시작 비활성 | MINIGAME_TEST |
| 미리보기 준비 | 테스트 시작 | 기존 미니게임 연출을 테스트 activity로 실행 | MINIGAME_TEST_RUN |
| MINIGAME_TEST_RUN | 조작 완료 | 로컬 성공/실패·점수 표시; 서버 제출 없음 | 결과 유지 |
| 실행 또는 결과 | 같은 설정으로 재도전 | 이전 타이머 정리 후 새 activity token 생성 | MINIGAME_TEST_RUN |
| 실행 또는 결과 | 선택 버튼·ESC | 테스트 타이머·세션 정리와 UI 복원 | MINIGAME_TEST |
| MINIGAME_TEST | X·바깥 클릭·ESC | 늦은 응답 무효화 | PRODUCT_HOME |

## Manual Exploration Mini-games

| Current state | Trigger | Guard | Side effect | Next state |
|---|---|---|---|---|
| Timing inactive | Open `MINING` or `LOCKPICK` | Active activity token and matching mini-game kind | Reset prior timer, progress 0/420 and hit count 0; mining places one actor NE of the central ore and centers the footer | `READY` |
| `READY` | 0.65 seconds elapse | Same activity token, screen session, and mini-game kind | Enable button/SPACE and start the round clock | `ACTIVE` |
| `ACTIVE` | Timer tick for `MINING` | Same activity and screen owner | Sample the updated angle into the needle; it slides along the fixed straight bar under the ore (x = value / span × track width, 2026-10-15). The miner holds the native `swingT1` windup frame 0 with the equipped 곡괭이 (FEEDBACK plays one `swingT1` at 2.7x, MOVING plays `walk2`); the bar does not follow the four actor directions | `ACTIVE` |
| `ACTIVE` | Button pressed / SPACE key-down, or mining round timeout | Same sequence still owns input and mini-game popup is enabled in hierarchy | Freeze input; add blue/green/yellow/red progress 420/105/60/28 once (lock judges only green/red since 2026-10-15), update hit count and feedback; mining swings the pickaxe and selects one ore sprite (0% intact, >0–<50% light cracks, 50–<100% deep cracks, 100% rubble) | `FEEDBACK` |
| `FEEDBACK` | 0.3 seconds elapse | Progress below 420 and kind `MINING` | Walk clockwise NE → SE → SW → NW → NE; keep input locked and hide the gauge during relocation | `MOVING` |
| `MOVING` | 0.48 seconds elapse | Same activity and screen owner | Arrive at the next diagonal, randomize the color band, resume button/SPACE input and sample the needle to show the upright, horizontally mirrored gauge in that same frame | `ACTIVE` |
| `ACTIVE` | Lock needle sweeps `LOCK_IDLE_TURNS` (2) full turns without input (2026-10-16) | Kind `LOCKPICK`, fewer than `LOCK_IDLE_FAIL_STRIKES` (3) consecutive idle strikes | Count one idle strike, add `LOCK_IDLE_PROGRESS_PERCENT` (1%, rounded up) progress, reset the sweep, show `ui.minigame.lock_idle` and play `UI_NOTICE_BANNER`; no hit is counted. A real press resets the strike count | `ACTIVE` (or `FEEDBACK` if the gauge filled) |
| `ACTIVE` | The idle strike reaches `LOCK_IDLE_FAIL_STRIKES` (3) in a row | Kind `LOCKPICK` | Mark the round failed, disable input, show `ui.minigame.lock_failed` and play `LOCK_FAIL` (2026-10-16); `Finish` reports -1 and the controller submits `FAIL`, which leaves the key and chest untouched for a retry | `FEEDBACK` (failed) |
| `FEEDBACK` | 0.3 seconds elapse | Progress below 420 and kind `LOCKPICK` | Randomize the next color band ahead of the needle and resume input | `ACTIVE` |
| `FEEDBACK` | 0.3 seconds elapse | Progress 420 (at most 15 hits), or a failed lock (score 0) | Stage one bounded hit-count score, clear timer, and restore mining's shared UI layout | Result presentation |
| Spike `MEMORIZE` | Reveal time elapses | Same screen session and `SPIKE_PATH` owner | Hide the six-cell route and require input on the start cell | Spike `READY` |
| Spike `READY` | Drag crosses the next safe segment | Captured touch, valid continuous segment | Advance progress; a rejected segment stops at the last valid point until the pointer returns | Spike `READY` or result presentation |
| Spike `READY` | Captured drag is released | The attempt started on the start cell | Stage the existing partial score; a completed route stages the score maximum | Result presentation |
| Arrow active | 1/60-second timer tick during the 6-second round | Same screen session and `ARROW_DODGE` owner | Poll arrow keys/WASD, move within the bamboo clearing, advance six straight shots from four edges with arrow-tip relative swept collision, update remaining time and provisional score | Arrow active |
| Arrow active | Valid collision outside protection | Protection time elapsed | Deduct 20 points, respawn that arrow behind a 0.7-second warning, protect for 0.65 seconds | Arrow active |
| Arrow active | 6 seconds elapse | Same owner | Stage score maximum minus accumulated hit penalties | Result presentation |
| Result presentation | Result-specific submit delay elapses | `ActivityTimerId` still owns this callback, session remains active, and activity token matches | Send one bounded `MINIGAME_COMPLETE` command; a stale replaced callback clears only itself | Command pending |
| Any active mini-game | Screen/activity owner changes | Timing token or hazard state identity, kind, or session guard fails | Clear the owned timer and reject stale callbacks | Inactive |

## Scout Recruit Claim

| Current state | Trigger | Guard | Side effect | Next state |
|---|---|---|---|---|
| 수령 가능한 `SCOUT` 작업 | `ClaimLifecycleJob` | 대원 합류·장비 지급 조건 충족, 인벤토리 두 칸 확보 | 기본 힘 ≥ 지능이면 Lv1 검, 지능 > 힘이면 Lv1 스태프와 공통 Lv1 방어구를 함께 지급·자동 장착. `Characters`·`Inventory`·`PendingJobs`를 같은 UnitOfWork로 저장 | 합류 완료 |
| 수령 가능한 `SCOUT` 작업 | 결과 수령 | 인벤토리 공간 부족 또는 무기 생성 실패 | 합류 확정과 작업 상태 변경을 보류 | 수령 가능한 상태 유지, 조건 해결 후 재시도 |
| 수령 완료 작업 | 같은 결과 재수령 | 이미 처리된 작업 | 영입·무기·방어구 지급 반복 안 함. 장비 지급 이력은 기존 `recruit-weapon:<characterId>` 키로 보존 | 완료 유지 |

## UI Entry Preparation

| Current state | Trigger | Guard | Side effect | Next state |
|---|---|---|---|---|
| HOME | 진입 후 0.35초 | 현재 소유권이 PRODUCT_HOME이며 HOME 섹션 | 탐험 개요·기본 배경·외형 사전 준비 (진행 이어하기 카드·`진행중` 배지 없음) | HOME 유지 |
| HOME | '탐험하기' 클릭 | 슬롯에 남은 세션 탐험 존재 | 자동 정리 후 던전 선택으로 이동; 별도 SQUADS 화면 없음 | 던전 선택 |
| 개요/대원 조회 | 화면 진입 또는 단계 전환 | 같은 scope·domain stamp·요청 시작 후 5초 미만 | 캐시 응답을 현재 요청 ID로 전달 | 해당 화면의 데이터 준비 완료 |
| 같은 범위 조회 중 | 새 방문 요청 | 같은 캐시 세대·5초 미만 | 진행 중 조회에 합류; 각 ID로 결과 전달 | 응답 대기 |
| 캐시 보유 | 도메인 변경·명시적 무효화·월드 종료 | 항상 | 캐시 폐기; 이전 세대 응답의 재저장 차단 | 다음 요청에서 재조회 |
| 외형 적용 완료 | 재진입·동일 대원 선택 | 실제 CostumeManagerComponent 외형 일치 | 외형 재적용·추가 settle 대기 생략 | 표시 준비 완료 |
| HOME 준비 예약 | 화면 이탈 | 준비 타이머 대기 중 | 타이머 취소; 다른 화면을 열지 않음 | 취소 |
| 정비 닫힘 | OPEN_MANAGEMENT | 등록된 화면 | 기본 패널 활성화·Load ID 기록 | 기본 패널 표시 / 조회 예약 |
| 정비 조회 예약 | 다음 프레임 | 화면 활성 | 캐시 또는 서버 조회 시작 | 데이터 대기 |
| 정비 데이터 대기 | 소유한 Load 응답 | 요청 ID 일치 | payload 보류; 전환 완료 뒤 목록·상세 반영 | 정비 준비 완료 |
| 정비 조회/반영 대기 | reset·종료 | 항상 | 예약 조회·보류 payload 폐기 | 취소 |

## Auto Dispatch Entry

자동 파견 화면은 서버 `GetAuto` 조회 중 새 파견을 비활성화한다. 현재 소대가 `NONE`이면 새 파견을 허용하고, live 작업은 RUNNING/CLAIMABLE 모두 저장된 공용 노드맵으로 복귀한다. 기존 비-live CLAIMABLE은 결과 받기를 표시한다. 파견 실패나 `AUTO_JOB_ACTIVE` 응답 뒤에도 상태를 다시 조회해 기존 작업으로 복귀한다. UI 표시 변경만으로 서버 작업을 삭제하거나 새 작업으로 덮어쓰지 않는다.

## Hidden Boss Altar

제단은 소환 예약 시점부터 던전 종료까지 소모된 상태입니다. 다른 소대를 포함해 다시 올라가도 선택창·알림을 열지 않으며, 제단 사용 버튼도 표시하지 않습니다. 몬스터를 처치해도 재소환할 수 없습니다.

| Current state | Trigger | Guard | Side effect | Next state |
|---|---|---|---|---|
| `SEALED` | 제단에서 꽃 또는 결정 선택 | 제단 위치, 꽃 1개 또는 결정 5개, 미소환 | 제물 소모, 전역 포효 알림, `summonDueTick=elapsedTicks+15` 저장 | `SUMMONING` |
| `SUMMONING` | 던전 전역 틱 진행 | 예정 틱 도달 | 같은 제단에서 몬스터 활성화, 섬광, 남아 있는 소대와 기존 조우 처리 | `AWAKENED` |
| `AWAKENED` | 행동 게이지 충전 완료 (100) | 비전투 상태, 잔여 HP > 0 | 인접 활성 원정대 감지 시 100% 추격 이동, 부재 시 무작위 순찰 이동 (`graph.hiddenBossNodeId` 갱신) | `AWAKENED` |
| `AWAKENED` | 보스가 원정대 노드로 이동하거나, 원정대가 보스 노드로 진입 | 구형 Run은 다른 소대가 교전 중이면 거절. 신규 `SHARED_INCREMENTAL_V1`은 빈 슬롯을 확인하고 기존 노드 전투·조우는 덮어쓰지 않음 | 수동 플레이어는 `pendingSharedBoss`·`preparedCombat`으로 배치 대기하며 아직 참가하지 않는다. 자동/NPC는 `TryJoin`으로 합류한다. 구형 Run은 `pendingNodeBattle`을 만든다. 드롭은 `HIDDEN`과 `BASE`를 함께 남긴다 | 수동 플레이어 `PREPARING`, 자동/NPC `ENGAGED` |
| `PREPARING` | `START_COMBAT` | 최종 세 칸·보스 생존·현재 슬롯 여유 검증, 이동형 보스 활성 및 현재 노드 일치 | 현재 스냅샷으로 참가하고 확정 배치를 적용하며 같은 Run의 `lastPlacementByCharacterId`에 기억한다. 다음 준비의 분리 미리보기에 자동 복원한다. 보스 및 기존 탐험대 HP·위치·RNG는 유지하며 현재 시점의 LIVE 재생을 시작한다 | `ENGAGED` |
| `PREPARING` | 서버 프레임·탐험 틱·보스 이동 | 플레이어의 미확정 배치 또는 배치용 pending 기록 존재 | 해당 Run의 전투·RNG·이동·게이지·환경 시계 정지. 준비 대상 보스 이동 잠금. 배치 중 경과 시간은 누적하지 않음 | `PREPARING` 유지 |
| `PREPARING` | 구형 저장 데이터의 무효한 준비 복구 | 이미 대상이 `DEFEATED`·`EXPIRED`이거나 다른 노드·비활성 상태, 미완료 정산·라운드·이탈 전이 없음, 본인 미참가 | 해당 준비와 참가 대기만 해제. 보유품·기여도·영수증 보존. 개시 응답 또는 복구 조회 후 `RESUME_MANUAL`로 지도 복귀 | 플레이어 탐험 `ACTIVE`, combat `PENDING` |
| `ENGAGED` | 전투 패배 / 도주 | Run 미종료 | 보스 잔여 HP 보존, `FAILED` 기록 후 다시 틱마다 게이지 충전 및 노드 순찰/추격 재개 | `FAILED` |
| `FAILED` | 행동 게이지 충전 및 이동 처리 | 잔여 HP > 0 | 인접 원정대 추격 또는 순찰 이동을 지속 | `AWAKENED` |
| `ENGAGED` | 전투 승리 | battle key 미처리 | 히든 드롭 원본 기록, 전역 처치 기록, 보스 이동 액터 영구 비활성화 | `DEFEATED` |
| `ENGAGED` | 이동 충돌의 전투 처리 오류 | HP 입력·결과 적용 등에서 명시적 오류 반환 | 기존 오류 코드를 상위 시뮬레이션에 전달하고 현재 진행을 중단. 미해결 `pendingNodeBattle`을 성공으로 소비하지 않음 | 오류 반환 |

공유 보스의 `PREPARING` 로스터는 유한 미리보기이며 LIVE가 아니다. `ENGAGED` 로스터는 런타임에 고정된 `simRuleVersion`과 현재 틱을 포함해 서버 종료 큐까지 전투 과정을 재생한다. 지도에는 교전 진행·틱 진행 버튼을 표시하지 않는다. 실제 공유 전투 패배로 참가자가 이탈하면 보스 잔여 HP를 보존하고, 리타이어 대상이 아닌 탐험대는 `COMBAT_DEFEAT_PUSHBACK` 경로로 열린 연결 최단거리 2인 노드에 우선 후퇴한 뒤 `ACTIVE` 탐험을 재개한다. 재공략은 보스 노드로 다시 이동해 배치·개시해야 한다.

수동 플레이어가 지도에 있으면 다른 탐험대의 `ENGAGED` 상태는 입력 대기 중 정지한다. 행동 후 다음 행동권까지 실제 진행한 던전 틱만 `AdvanceMapTick`으로 공유 전투에 반영한다(던전 10틱 = 전투 내부 200단계). 플레이어의 직접 참가 중에는 `AdvanceAuthority`가 진행하고, 이탈 직후 남은 프레임 시간은 버린다. NPC만 참가했다는 이유로 입력 대기를 실시간 전투로 바꾸지 않는다. 자동 탐험은 자동 진행을 유지한다.

서버 실행 예산이 소진되면 요청 기반 시뮬레이션은 기존 계정 업무 경계를 유지한 채 다음 프레임으로 양보한다. 대기한 작업부터 실행 기회를 배정하며, 취소되어 재개하지 못한 작업은 뒤 작업을 막지 않는다. 같은 Run 시계의 중첩 호출은 진행을 보류하고 보스 합류만 반영한다. 시계가 새 delta를 수락하기 전 실패하거나 재진입으로 보류하면 해당 시간을 프레임 누적에 한 번 복구한다. `PlayerRunStateComponent.OnUpdate`는 시간 누적과 단일 타이머 예약만 수행한다. 타이머 작업은 기존 계정 업무 경계를 획득한 뒤 Run을 다시 검증하고, 공유 보스 및 NPC 일반 전투를 분할 실행한 후 결과를 게시한다. 처리 중 프레임은 부분 변경된 Run을 조회하지 않으며 새 시간은 `pendingMs`, 수락한 시간은 기존 `clock.combatDebtMs`로 구분해 보존한다. 이후 프레임은 새 50ms가 쌓이지 않아도 이 부채를 처리한다. 배치 대기·플레이어 이탈·최종 종료에서 시간을 버리는 기존 규칙은 그대로 적용한다.

플레이어의 활성 LIVE `ENGAGED` 전투에서 배속을 선택하면 `RequestSharedBossPlaybackSpeed`가 기존 계정 큐 뒤 Run·보스·combat과 현재 참가 상태를 확인해 RAM 배율만 바꾼다. 다음 서버 프레임부터 0.5/1/2배속을 모든 동시 보스전·비전투 탐험대·환경에 함께 적용한다. 이미 예약된 프레임 작업도 승인된 새 배율로 다음 delta를 누적하며, 이전 배율로 누적한 시간은 보존한다. `PREPARING`·지도 입력 대기·전투 종료는 이 요청으로 해제하지 않으며 오래된 선택은 요청 순서로 거절한다. 전투 교체·이탈은 배율을 폐기하고 구형 클라이언트의 기본은 1이다.

제단 상태는 던전 Run 전체가 공유합니다. A/B 이벤트는 폐기했습니다. 소환 중에는 누구도 추가 제물을 바칠 수 없고 이동은 가능합니다. 출현 후에는 기존 기동력 기반 순찰·추격을 유지합니다.

공유 보스의 전멸·시간 초과 패배 전이에 실패하면 HP·슬롯·대원 유닛·기여도·영수증을 전이 전 RAM 상태로 복원하고 `ENGAGED`를 유지한다. `participantDetachPending`·`roundEndPending`은 다음 서버 진행에서 같은 전이를 재시도하는 선택 필드이며, 없던 구형 상태는 기존 정상 경로를 따른다. 종료된 전투 틱·RNG·피해를 다시 실행하지 않고 성공할 때만 이탈·라운드 종료를 확정한다. 체크포인트는 이 재시도 표식을 보존하며 기존 버전·키는 유지한다.

공유 시계 호출 중 예외가 발생하면 `SHARED_BOSS_CLOCK_FAILED`로 반환하며 해당 호출 시작의 모든 보스전·던전 시간·HP·RNG·보상을 함께 복원한다. 전투 계산용 임시 컨텍스트·큐 예산·상수 바인딩도 복원한다. 플레이어 LIVE 전투의 기존 복구 대기는 3회 실패 뒤 진행을 멈추고 소유권이 확인된 재시도로 재개한다. 보스전은 `bossInstanceId` 정렬 순서로 처리하여 두 전투의 동시 전멸 후퇴가 해시 순서에 따라 달라지지 않는다. 저장 스키마와 영수증 키는 유지한다.

## Notice Popup Queue

| Current state | Trigger | Guard | Side effect | Next state |
|---|---|---|---|---|
| `IDLE (Closed)` | `Show(message)` / `ShowNotice(record)` | Popup available, not duplicate | `CurrentNotice = record`, `IsShowing = true`, render message/buttons, `GroupAlpha = 1`, `Enable = true` | `SHOWING` |
| `SHOWING` | `ShowNotice(record)` | Duplicate (`dedupKey` or 0.25s burst key) | Drop duplicate, return `true` | `SHOWING` |
| `SHOWING` | `ShowNotice(record)` | Not duplicate, queue depth < 10 | Enqueue record to `NoticeQueue`, return `true` | `SHOWING (Queued)` |
| `SHOWING` | `ShowNotice(record)` | Not duplicate, queue depth >= 10 | Reject, log overflow warning, return `false` | `SHOWING` |
| `SHOWING` | OK button (`HandleConfirm`) / Cancel (`HandleCancel`) | `IsShowing = true`, `IsTransitioning = false` | `IsTransitioning = true`, disable buttons, `GroupAlpha = 0`, start 0.08s timer | `TRANSITIONING` |
| `TRANSITIONING` | 0.08s transition timer expires or timer reservation returns 0 | Current pending notice/generation/outcome identity and `SessionGeneration` match | Consume pending completion once before callback via `pcall`; then advance the FIFO | `SHOWING` (next) or `IDLE` |
| `ANY` | Screen route change (`ResetSession(action)`) | Always | Increment `SessionGeneration`, invalidate pending completion before clearing its timer, keep `KEEP_ONCE` records (promoted to `DROP`), discard `DROP` records | `SHOWING` or `IDLE` |

`OnEndPlay` invalidates pending completion and advances the client generation before releasing timers, inputs and the shared root. `OnBeginPlay` uses the same End cleanup before initialization; an old completion cannot clear or advance a replacement notice.

`NoticePopupLogic`의 `dedupKey` 비교 범위는 현재 표시 중인 레코드와 대기열에 남아 있는 레코드까지입니다. 팝업 완료 후 `CurrentNotice`가 비워진 뒤에도 같은 서버 DTO가 polling/재렌더로 재투영될 수 있으므로, 수동 탐험 월드 알림은 `ManualExplorationUILogic.WorldNotificationConsumedKeys`에 `WORLD_NOTIF:<runId>:<turn>:<localeKey>`를 별도로 기록합니다. `ShowNotice()`가 `true`를 반환해 표시 또는 큐 입장이 승인된 뒤에만 키를 소비하며, 같은 `runId`에서는 노드 이동·인벤토리 왕복·조우 복귀·재렌더가 발생해도 같은 키를 다시 입장시키지 않습니다. `runId`가 바뀔 때만 소비 집합을 새로 시작하며, 이 경로는 강화 보스 포효와 히든 보스 제단 소환 월드 알림(`event.altar.summoning`·`event.altar.awakened`)에 동일하게 적용됩니다. 자동 탐험 완료 리플레이(`AutoReplayActive`)는 이미 끝난 아카이브를 재생하는 관측자 화면이므로, 진행 중 런을 전제한 공지(폐쇄 경고·침략·보급 고갈·지진·월드 알림)는 `ShowNotice()` 호출 전에 admit 판정에서 차단합니다. 큐 상태 기계 자체는 바뀌지 않고 호출자가 걸러냅니다.

## Empowered Boss State

| Current state | Trigger | Guard | Side effect | Next state |
|---|---|---|---|---|
| `STANDARD` | 테마 채집 이벤트(`evt_luminous_bloom_*`)에서 [채집하기] 선택 | 보스 생존 (`bossDefeated == false`), 보스 미강화 (`bossTier == "STANDARD"`) | `bossTier = "EMPOWERED"`, 최대 HP ×1.5 및 잔여 HP 비례 스케일링, 공격력/마력 ×1.5, 전역 포효 알림 게시(클라이언트는 `runId`/`turn`/`localeKey` 소비 키로 1회 표시), 희귀 재료 지급 | `EMPOWERED` |
| `EMPOWERED` | 보스전 승리 | `bossTier == "EMPOWERED"` | `empoweredBossDefeated = true` 기록, 자원 배율 1.25배 및 부록 12 보스 경험치 누적, 탈출 시 보존율 적용 | `DEFEATED` |
| `STANDARD` / `DEFEATED` | 채집 이벤트 노드 진입 | 보스 사망 또는 이미 강화됨 | 이벤트 추첨 후보에서 원샷 제외 | `STANDARD` / `DEFEATED` |

## Manual Combat Preparation

| Current state | Trigger | Guard | Side effect | Next state |
|---|---|---|---|---|
| 조우 준비 | 등록된 전투 Navigate | 준비용 preview | SPAWN만 표시, 대원·빈칸 선택 및 시작 버튼 활성 | `Preparing=true` |
| 준비 | 대원·셀 선택 | 왼쪽 28칸, 다른 아군과 비중복 | 로컬 시작 배치·강조 표시 변경 | 준비 유지 |
| 준비 | `StartPreparedBattle` | 수동 뷰 유효, 요청 IDLE | 세 칸을 `START_COMBAT`으로 제출, 시작 버튼을 비활성 `시작 중...`으로 유지하고 중복 입력 잠금 | `StartPending=true` |
| 시작 요청 | 서버 명령 처리 | 소유자·버전·3개 연속 정수 셀·영역·중복 검증 | 서버 결과·재생 기록·pendingBattle 저장 성공 후 전달 | 전투 재생 |
| 시작 요청 | 일반 실패 응답 | 현재 세션 유효 | 오류 표시·현재 준비 상태 렌더링, 요청 IDLE 복귀 시 시작 버튼 재활성 | 준비 |
| 시작 요청 | BATTLE_REPLAY_PENDING 또는 버전 충돌로 재조회 | 현재 세션 유효 | 조회 결과에 미확인 전투가 있으면 저장 기록 재생, 없으면 현재 준비 상태 복구 | 전투 재생 또는 준비 |
| 전투 재생 | END 및 완료 callback | 현재 재생 세대 | 결과 표시 후 ACK 저장, 피해·화물 재적용 없이 지도 또는 정산으로 진행 | 전투 확인 완료 |
| ANY | 종료·세션 교체 | — | Stop으로 모션·타이머·드롭·callback 정리 | 비활성 |

자동 탐험·기록 리플레이는 `BeginWithCompletion`으로 전투 재생에 진입한다. 사용자 재배치가 잠겨도 전투 중 양 팀의 서버 `CELL_MOVE`는 계속된다.

## Combat Replay Startup

현재 `ExpeditionCombatSessionOrchestratorLogic.BeginCombatReplay`는 리플레이 타이머를 정리하고 `BeginWithCompletion` 뒤 `CombatReplayDirectorLogic:ContinueStartupAfterReady`로 진행한다. 같은 세션의 배치 준비에서 시작할 때는 이미 열린 NODE 화면·보드·던전 배경을 유지하고 준비 입력만 종료한다. 새 진입과 다른 세션은 화면과 보드를 초기화한다. 현재 `simRuleVersion`과 다른 규칙의 기록은 기존 결과만 표시한다.

구형 횡스크롤 초기화·일괄 아바타 게이트·전용 actor/handler는 제거했다. 개별 아바타 비동기 로드·세대 검사는 해당 아바타 로직의 계약을 따르며, 그 완료를 전투 결과 확정 조건으로 사용하지 않는다.

## UI Transition

종료 입력은 UIScreenDismissLogic이 처리한다. 일반 L 뒤로가기는 `<` 문양이다. UIScreenHistoryLogic.Visits는 완료된 L 방문과 선택 상태를 push하고 RESTORE_L_HISTORY 복원 완료 시 한 항목을 pop한다. 일반 이동으로 같은 화면을 다시 방문하면 새 항목이며 M·S 팝업·로딩 임시 화면·탐험 정산 RESULT는 깊이에 포함하지 않는다. RESULT는 이전 준비 이력을 비우고 뒤로가기·홈·화면 수준 ESC를 제공하지 않는다. 정산 후 던전 선택에서 뒤로가기를 누르면 HOME으로 복귀한다. HOME 위 방문 깊이가 2 이상이면 오른쪽 홈 버튼을 표시하고 OPEN_PRODUCT_HOME 복귀 시 기록을 초기화한다. MANUAL_DUNGEON·AUTO_REPLAY·NODE·COMBAT 진입은 이전 준비 화면 기록을 비우는 경계다. 탐험·전투 화면에는 뒤로가기 버튼과 화면 수준 ESC 종료가 없으며 열린 보조 창만 닫는다. L의 ESC와 좌상단 버튼은 같은 방문 스택을 사용하고 PRODUCT_HOME/HOME에서 멈춘다. M의 우상단 X와 M·S 바깥 클릭은 기존 취소/닫기 경로를 사용한다. 전환·이력 복원 중 연속 뒤로가기와 홈 입력은 무시한다. 외모 변경(APPEARANCE) 진입과 MEMBER_DETAIL로의 복원은 검은 덮개(0.3초 덮기 → 덮인 채 라우트·조회·복원 완료 → 0.3초 걷기) 안에서 전환한다(2026-10-17). 덮개는 도착 화면이 준비될 때까지 유지되고 그동안 입력은 막힌다. 리그 정산도 실제 직전 L 방문으로 돌아가며 ACK 없이 pendingSettlement를 유지한다.

일반 L·M·S 화면은 로컬 알파 페이드만 사용한다. 최초 실행과 확정 탐험 진입은 별도 일러스트 오버레이가 일반 화면 위에서 대기한다.

| Current state | Trigger | Guard | Side effect | Next state |
|---|---|---|---|---|
| IDLE | 등록된 Navigate | — | 이전 루트 보존·입력 잠금. 본부 배경 복귀는 RouteImmediate를 완료 시점으로 지연, 나머지는 즉시 1회 실행 | PREPARING |
| PREPARING | route 반환 또는 본부 배경 복귀 준비 | 현재 세대 | 일반 교체는 순차 교체(`SCREEN_SWAP_OUT` 후 `SCREEN_SWAP_IN`), 본부 배경 복귀는 전면 창만 퇴장 페이드. `fadeGate.<screen>` 포트가 읽기 대기를 알리면 교체를 보류(포트 상한이 있으면 그 시간까지) | CROSS_FADING |
| PREPARING / CROSS_FADING | 준비·프레임 콜백 예외 | 현재 세대 | 복구를 실행해 입력·알파·캡처·타이머 정리. 게이트 시작/조회 실패는 준비 완료로 간주하지 않고 등록된 복구 액션(기본 본부) 사용 | 복구 전환 또는 IDLE |
| CROSS_FADING | 공통 진행률 1 | 현재 세대 | 퇴장 알파 0 확정, 지연한 본부 복귀 RouteImmediate 1회, 이전 루트 정리·입력 복원·TRANSITION_DONE | IDLE |
| ANY | 교체·오류·시간 초과 | — | 모션 취소, 입력 해제 | IDLE |

### Illustrated Loading

| Current state | Trigger | Guard | Side effect | Next state |
|---|---|---|---|---|
| 비활성 | 최초 본부 진입 | 세션 첫 실행 | 테마 무작위 선택, 팁 50:50 풀 선택, 이미지 preload | 준비 중 |
| 비활성 | 수동 파견 확정 / 자동 전략 확정 출발 | 유효한 요청 티켓 | 선택 테마 표시, 입력 차단, preload | 준비 중 |
| 준비 중 | 콘텐츠 완료 | 동일 모드·티켓 | 준비 플래그, 자동이면 재생 Navigate 예약 | 준비 중 |
| 준비 중 | preload 완료 및 콘텐츠 완료 | 탐험 이미지 표시 4초 이상; 최초 실행 추가 대기 없음 | 예약 Navigate 실행, 일반 전환 완료 대기 | 준비 중 |
| 준비 중 | 모든 조건 충족 | 일반 페이드 유휴 | 100%, REVEAL 로그 | 페이드 종료 중 |
| 페이드 종료 중 | 0.25초 경과 | — | 오버레이·입력 차단 해제 | 비활성 |
| ANY | 다른 화면 이동·세션 종료·리소스 실패·30초 초과 | 현재 세대 | 해제; 확보된 자동 결과 내비게이션 복구 | 비활성 |

진행률은 대기 연출 값이다. 준비 전 100%를 표시하지 않으며 세대 번호가 다른 프리로드 콜백은 무시한다. `UITransitionStatusLogic:IsIdle()`은 일러스트 소유권도 포함한다.

### 전환 실행·정리 계약

`UITransitionRouteData`는 실제 사용하는 `CROSS_FADE`·`NONE`만 허용한다. 페이지·커튼 실행부와 `TransitionGroup`은 제거했다. 일반 전환은 `SCREEN_SWAP_OUT`으로 이전 루트를 먼저 물리고 `SCREEN_SWAP_IN`의 delay 뒤 새 루트를 들인다(알파·크기, 크기는 루트의 원래 UIScale에 곱하고 완료·취소 시 복원). 시작 로그는 `CROSS_FADE_BEGIN ... simultaneous=false duration=<초> gated=<bool>`이다. 즉시 전리품·도감·수동 탐험 복귀뿐 아니라 전환 데이터에 없거나 비활성인 등록 액션(`OPEN_MEMBER_DETAIL`, `OPEN_APPEARANCE` 등)도 `UITransitionLogic.FinishImmediate`로 현재 화면의 준비 모션을 취소하고 저장된 알파(없으면 1)와 입력을 복원한다. 복원 후 소유권 불변식과 `TRANSITION_DONE ... immediate=true`를 기록한다. 미등록 액션은 `ROUTE_UNKNOWN`으로 남기며 완료로 기록하지 않는다. 리그 결산 두 화면의 `OPEN_PRODUCT_HOME` 복귀는 `IllustratedLoadingLogic`의 RETURN 모드가 OUT → COVERED → SETTLE → IN으로 처리한다. 검은 막이 완전히 덮인 다음 갱신에서 기존 즉시 route를 실행해 내부 메인을 복원한다. 최소 2회 갱신·0.15초의 정착 후 검은 막만 페이드인하며, 그동안 ILLUSTRATED 입력 소유권을 유지한다. 다른 내비게이션·오류·5초 상한·세션 종료는 가림과 입력 소유권을 해제한다.

던전 검은 덮개(2026-10-13): `UITransitionLogic.Request`는 교차 페이드 전에 `ResolveDungeonCover`를 본다. NODE가 아닌 화면에서의 `START_MANUAL_REPLAY`·`START_AUTO_BATTLE_REPLAY`, NODE에서의 `RESUME_MANUAL`·`RESUME_AUTO_REPLAY`, `SHOW_MANUAL_SETTLEMENT`는 `IllustratedLoadingLogic.BeginCoveredRoute`의 RETURN 모드로 간다: OUT(검게) → COVERED(이동, 또는 `hooks.covered`) → SETTLE(STANDARD·STYLE 전환이 끝나고 `UITransitionStatusLogic.IsRevealHeld()`가 거짓이 된 뒤 2프레임·0.15초; 정산 대기 화면은 claim 응답까지 `SETTLEMENT_CLAIM` 보류를 걸어 검은 화면을 유지하며 이때 덮개 상한은 6초 대신 14초, 2026-10-16) → IN(드러냄) → `Cancel("DONE")`. 이동한 뒤의 후속 경로(전투 복귀 뒤 결산 등)는 덮개 아래에서 그대로 통과하고, 이동 전에 다른 경로가 오면 덮개를 취소하되 맡은 `hooks.covered`는 한 번 실행한다. 진입 연출(`BattleTransitionOverlayLogic`, 모드 INTRO → 넘김 또는 ABORT, 결과 배너는 RESULT)이 켜져 있으면 전투 경로는 `AcceptRoute`가 보류하고 동시에 선택적 외형 준비를 요청한다. INTRO의 `OnUpdate`가 숨긴 아바타를 최대 2명씩 적용하며, 화면이 검어지고 준비가 끝나면 `BeginCoveredRoute(out=0)`로 넘긴다. 준비 실패 또는 `BATTLE_INTRO_WAIT_LIMIT_SECONDS` 상한 도달 시 준비만 취소하고 받은 전투 경로는 계속 넘긴다. 화면 이탈·재생 세대 변경·route 교체 뒤에는 이전 준비 완료를 적용하지 않는다. 요청 진행 중이 아니고 보류한 경로도 없으면 ABORT로 0.3초에 걷는다. 일반 전투 종료는 `ExpeditionCombatSessionOrchestratorLogic.BeginExitCover`가 판을 남긴 채 덮개를 시작하고 COVERED에서 판 해제·복귀 경로를 실행한다. 보스 승리 회고가 대기 중이면 기존 경로를 쓴다.

같은 action/payload가 진행 중이면 중복 요청을 무시한다. 다른 요청은 세대를 교체하고, 늦게 도착한 타이머는 무시한다. 본부 배경 복귀는 전면 창 페이드 뒤 route를 한 번 실행하며, 타이머 실패·timeout 복구도 재실행하지 않는다. Reduced Motion은 데이터 준비를 생략하지 않고 준비된 화면을 최종 상태로 정착시킨다. 보상 폭죽은 `UITransitionStatusLogic:IsIdle()` 뒤에 재생하며, 그 전에 대상 화면이 숨겨지거나 삭제되면 재생하지 않는다.

## Combat Report / Rule Codex Ownership

| Current state | Trigger | Guard | Side effect | Next state |
|---|---|---|---|---|
| `MODAL/REWARD_SUMMARY` | 하단 [전투 분석] → `OPEN_COMBAT_REPORT` | END cue까지 검증된 report와 전투 종류의 확정 보상 존재 | 결산 payload를 return payload로 보존, 얼굴 초상화·기여 통계 렌더(현재 체력 없음) | `MODAL/COMBAT_REPORT` |
| `BASE/NODE` 전투 리플레이 중 | 좌측 [전투 분석] 토글 | 배치 보드가 전투 리플레이를 재생 중(준비 보드 아님) | 화면 전환 없이 HUD 패널을 왼쪽에서 밀어 내거나 접음, 화살표 `>`/`▼` 전환, cue 누적 막대 갱신 | 같은 `BASE/NODE` (보드 리셋 시 숨김) |
| `MODAL/COMBAT_REPORT` | 상황 조언 [자세히] → `OPEN_RULE_CODEX` | 유효 topic 또는 context fallback | returnAction 보존, 도감 렌더 | `MODAL/RULE_CODEX` |
| `MODAL/RULE_CODEX` | 닫기 | returnAction=`OPEN_COMBAT_REPORT` | canonical Navigate | `MODAL/COMBAT_REPORT` |
| `MODAL/RULE_CODEX` | 닫기 | returnAction=`RESUME_MANUAL`(호환 경로, 현재 진입점 없음) | canonical Navigate, 보존된 지도·Run 재렌더 | `MODAL/MANUAL_DUNGEON` |
| `MODAL/COMBAT_REPORT` | 닫기 | `returnAction=OPEN_REWARD_SUMMARY`와 유효 결산 payload | 원본 payload 재검증 후 결산 렌더 | `MODAL/REWARD_SUMMARY` |

## Help Overlay / First-Entry Card

| Current state | Trigger | Guard | Side effect | Next state |
|---|---|---|---|---|
| `CLOSED` | 공용 ? 버튼(또는 탐험 화면 [도움말] → `ManualExplorationUILogic.OpenRuleCodex`, 자동 탐험 창 ?) | 현재 화면에 보이는 `HelpOverlayData` callout 1개 이상, `FilmState=READY`(공지 팝업·그 필름의 COVER 대상이 보이지 않음), 전환·로딩 없음, 첫 진입 필름이 열려 있지 않음 | `OpenHelp(screen, false)`: 보이는 대상 최대 8개를 동시에 필름에서 뚫어 금색 테두리·제목·본문·화살표 표시(라벨끼리 40px, 강조 영역과 18px 간격, 글은 안전 영역 안). 화면 소유권·선택 상태는 바꾸지 않음 | `OPEN` |
| `OPEN` | 필름 탭, 같은 버튼 재탭 | 없음 | 필름 숨김(`Close("TAP")`, 읽음) | `CLOSED` |
| `OPEN` | ACTION 대상 버튼 누름(`HookAction`) | 필름에 보이는 ACTION 행이 있음(이때 `Dim` 대신 구멍 둘레 네 조각이 탭을 받음) | 누름은 그 버튼에 그대로 전달, 필름 숨김(`Close("ACTION")`, 읽음) | `CLOSED` |
| `OPEN` | 화면 변경 또는 전환 시작 | 없음 | 필름 숨김(`Close("SCREEN")`, 읽지 않음) | `CLOSED` |
| `OPEN` | 강조 대상이 모두 사라짐 또는 공지 팝업·COVER 대상이 뜸(`FilmState≠READY`, `OnUpdate`) | 없음 | 필름 숨김(`Close("GONE")`, 읽지 않음) | `CLOSED` |
| `CARD_IDLE` | 화면이 안정되고 미확인 카드가 있음(`PendingCardKeys`: 화면 카드 먼저, 트리거 카드는 올린 순서. `HelpOverlayLogic.OpenPendingIntro`) | 계정 스냅샷의 `tutorialState.seenCards` 수신 완료, 필름 닫힘, 그 카드 필름이 `READY` | 첫 `READY` 카드의 `helpKey` 필름을 `OpenHelp(helpKey, true)`로 표시, `FeatureIntroCardLogic.MarkOpened`. 강제 튜토리얼 오버레이 대기 | `CARD_OPEN` |
| `CARD_IDLE` | 소유 화면의 `RaiseTrigger("SCREEN:TRIGGER")` — 노드 첫 도착·첫 이동(`ManualNodeGuideLogic`), 도착 팝업(`CHOICE_*`), 이벤트 창, 조우 선택창, 전술행동 메뉴, 전투 배치, 경쟁 약탈 결산 | 같은 카드가 미확인이고 대기열에 없음 | 대기열 끝에 넣음. 호스트 화면이 안정되고 필름이 `READY`가 되면 위 행처럼 표시 | `CARD_IDLE` → `CARD_OPEN` |
| `CARD_IDLE` | 트리거를 올린 팝업·창이 필름을 읽기 전에 닫힘(`WithdrawTrigger`) | 없음 | 확인 표시 없이 대기열에서 뺌. 다음에 그 장면이 뜨면 다시 올림 | `CARD_IDLE` |
| `CARD_IDLE` | 카드 필름이 `COVERED`(팝업 뒤) | 없음 | 기다림. 3초 포기 시간을 쓰지 않음(팝업 자신의 카드는 먼저 열 수 있음) | `CARD_IDLE` |
| `CARD_IDLE` | 화면이 안정된 뒤 3초 동안 필름이 강조할 대상이 하나도 보이지 않음(`MISSING`) | 없음 | 트리거 카드는 대기열에서 뺌(`WithdrawCard`, 서버 저장 없음), 화면 카드는 이번 세션만 확인 처리(`SkipForSession`, 서버 저장 없음). 튜토리얼이 막히지 않음 | `CARD_IDLE` |
| `CARD_OPEN` | 필름 탭(`Close("TAP")`) 또는 ACTION 버튼 누름(`Close("ACTION")`) | 없음 | `FinishCard(key, true)`: 로컬 확인 표시 후 `RequestMarkIntroCardSeen` 저장(`TutorialIntroCard` 결과로 서버 상태 병합) | `CARD_IDLE` |
| 소개 카드 읽음 저장 미확정 | 응답 없음·SAVE_FAILED | 원 cardKey·requestId 보존 | 필름은 닫힌 상태 유지, 원 요청 metadata 1회 또는 정확한 저장 확정으로만 완료. 침묵을 큐 거절로 간주해 재전송하지 않음. 명시적 일시 admission 거절만 같은 ID 총3시도, 후속 카드 저장은 선행 확인 뒤 진행 | 비차단 관측 또는 다음 카드 저장 |
| `CARD_OPEN` | 여러 쪽 카드(`helpKey`가 `A\|B…`)의 마지막이 아닌 쪽을 탭(2026-10-11) | `HasNextPage(key)` | 확인 표시·저장 없이 `PageByCard[key]`+1(`DE-INTRO PAGE`), 카드는 대기 그대로 → 다음 갱신에 다음 쪽 필름 | `CARD_IDLE` → `CARD_OPEN` |
| `CARD_OPEN` | 화면 이탈(`Close("SCREEN")`) 또는 대상 사라짐·팝업 가림(`Close("GONE")`) | 없음 | `FinishCard(key, false)`: 확인 표시 없이 숨김(다음에 다시 표시) | `CARD_IDLE` |

`OpenExclusive()` 뒤 `UIScreenFocusPresenterLogic:ApplyOwner(screen, rootPath)`는 `UIScreenFocusPolicyData`에 행이 있는 화면만 `OWNER_DIM`을 적용한다. 현재 행은 `COMBAT_REPORT`·`RULE_CODEX`·`DIALOG`·`REWARD_SUMMARY`다. 미등록 화면은 no-op이며 숨긴 이전 owner를 다시 켜지 않는다. 프레젠터는 정책만 해석하고 dim 적용은 `_UIMotionLogic:Spotlight(dimEntity, dimAlphaBp / 10000, blockDimInput)`이 소유한다 — 어둡기·입력 봉인·`SPOTLIGHT_DIM_IN` 페이드가 한 곳에 모여 있고, 프레젠터가 alpha를 직접 쓰는 경로는 없다.

## 새 대원 계약 연출 (2026-10-03)

`RecruitRevealUILogic` 한 명분의 단계다. 시간은 각 단계 진입부터 잰다. 표시 전용이며 영입·가져오기 저장과 무관하다.

| 현재 단계 | 입력·조건 | 가드 | 부수 효과 | 다음 단계 |
|---|---|---|---|---|
| 대기열 | 스카우트 수령·즉시 완료 `Enqueue`, 이적 도착 `TakeArrivals` | `CanBegin`: 화면 확정, 수동 던전·자동 재생·노드·전투·결과 화면 아님, 전환 유휴, 튜토리얼 가림 없음, 첫 진입 안내 카드(`IsIntroBlocking`)·도움말 오버레이(`HelpOpen`) 없음, 아이템 획득 오버레이 닫힘 | 내용 채움·아바타 미리 불러오기. 감소 모션이면 바로 정착 | `ENTER` / `SETTLED` |
| `ENTER` | 0.8초 경과 | 없음 | 0.55초 봉투 착지 흔들림, `RECRUIT_HEARTBEAT` 반복 시작 | `WAIT` |
| `WAIT` | 끌기 중 | 없음 | 오른쪽으로 끌면 찢고 왼쪽으로 끌면 다시 닫힌다. 빛은 열린 정도만큼 세고(다 닫으면 꺼짐), 좁을 때 흰빛에서 넓어질수록 구간색으로 바뀐다. 8% 눈금을 넘을 때마다(양방향) 종이 틱 | `WAIT` |
| `WAIT` | 끌기 후 손 뗌 | 진행도 ≥ 0.65 | 남은 띠를 자동으로 찢음 | `AUTO` |
| `WAIT` | 끌기 후 손 뗌 | 진행도 < 0.65 | 찢긴 만큼(빛도 그만큼) 유지, 다음 끌기가 이어서 찢거나 닫음 | `WAIT` |
| `WAIT`·`AUTO` | 진행도 1 | 없음 | `RECRUIT_TEAR_DONE`, 종이 조각, 손 안내 숨김. 보라(85~90) 이상은 연출 루트 흔들림(`RECRUIT_OPEN_RARE`, 영웅 `RECRUIT_OPEN_HERO`)·구간색 섬광(추가 소리 없음) | `OPENED` |
| `OPENED` | 0.38초(보라 0.42초, 영웅 0.62초) 경과 | 없음 | 섬광·방사광·입자(구간이 높을수록 많음), 박동·남은 영입 효과음 중지. 영웅은 한 번 더 흔들림 | `BURST` |
| `ENTER`·`WAIT`·`AUTO`·`OPENED` | 건너뛰기·뒤로 가기 | 없음 | 폭발 뒤 정착 카드 표시, 오케스트라 팡파르 1회 | `BURST` → `SETTLED` |
| `BURST` | 0.12초 경과 | 없음 | 계약 단계 시작. 카드 첫 표시(t>0)에 `RECRUIT_BURST` 오케스트라 팡파르 1회 | `REVEAL` |
| `REVEAL` | 2.25초 경과, 또는 막·확인·뒤로 가기 | 없음 | 계약서·서명·도장·별·그래프 최종값. 추가 효과음 없음, 진행 중 팡파르는 계속 재생 | `SETTLED` |
| `SETTLED` | 막·확인·뒤로 가기 | 없음 | 0.22초 페이드, 닫힐 때 영입 소리 정지 | `CLOSING` → 닫힘 콜백 1회 → 다음 대기열 |

늦게 끝난 아바타 미리 불러오기는 연출 번호가 다르면 버린다. 실패해도 연출은 정착까지 진행한다. 닫힘 콜백 오류는 `log_error`로 남기고 대기열을 계속 처리한다. 건너뛰기 처리 도중 끼어든 프레임이나 뒤로 가기가 먼저 정착·닫기를 시작했으면 건너뛰기는 그 상태를 되감지 않고, 정착은 한 번만 일어난다.

## Dialog / Screen Shake / Power Toast

| Current state | Trigger | Guard | Side effect | Next state |
|---|---|---|---|---|
| 등록 화면 | `OPEN_DIALOG` | 유효 `dialogId` | 좌·우 참여자, UTF-8 타자, 패널 클릭=`Next()`, 선택지 중 hit area 비활성 | `MODAL/DIALOG` |
| 대화 시작·다음·선택 응답 대기 | 2초 무응답 | 같은 방문·원 requestId | 대화 overlay 종료와 transient 세션 취소. 선택 재전송·지급 추정 없음. 늦은 응답은 새 방문에 적용하지 않음 | 이전 소유 화면 |
| 신규 계정 HOME | 성공한 Load + 전환 완료 | 기존 introPending 값과 무관 | 안내인 자동 대화 없음; 인트로 대기 해제 후 기존 튜토리얼 진행 | BASE/PRODUCT_HOME |
| 운영자 콘솔 | intro / intro.play / introreset | Maker, FEATURE_ADMIN | 튜토리얼 상태 보존; HOME 복귀 후 INTRO 재생 | MODAL/DIALOG |
| 리플레이 피격 | DAMAGE cue | 처치 일격, `bossImpact` 또는 critical | 처치 일격이면 `HIT_KILL`, 아니면 `bossImpact`면 `HIT_BOSS`, 치명타면 `HIT_CRITICAL`. 같은 키 쿨다운·낮은 우선순위는 `MAX_OR_REPLACE`로 거부. 일반 hit는 흔들림 없이 피격 넉백만 적용 | 리플레이 유지 |
| 플레이어 조작 거부 | 비배경 operation의 REQUEST_RESULT `ok=false` | 전환 IDLE | `UI_ERROR` cue + 현재 화면 루트에 `UI_ERROR_LIGHT` | 화면 유지 |
| 새 대원 봉투 개봉 | 서류봉투를 다 찢음 | 보라(85~90) 이상 구간, 감소 모션 아님 | 연출 루트에 `RECRUIT_OPEN_RARE`, 영웅은 `RECRUIT_OPEN_HERO`(폭발 때 한 번 더) | 연출 유지 |
| 서버 mutation 성공 | 장비·스킬·편성·성장 응답 | 현재 pending generation의 `clientActionId`와 일치하는 fresh snapshot | 비차단 전투력 토스트. mutation 실패·Load 실패·디코드 실패·Bridge 없음은 Pending 삭제. Notice FIFO에 넣지 않음 | 현재 화면 유지 |

계정 `displaySettings` persist는 오디오와 같이 `load-` bootstrap만 허용한다. 로컬 변경 뒤 늦은 `SERVER_LOADED`는 덮어쓰지 않는다.
## Expedition League Season / Match

### 1:1 시즌 (2026-10-23, `season.format="DUEL_V1"`)

시즌 상태는 `season.phase`(`DUEL` → `COMPLETE`)가 소유한다. 다이아의 판 사이 상태는 `season.series`가 소유하며 `pendingMatch`는 쓰지 않는다.

| Current state | Trigger | Guard | Side effect | Next state |
|---|---|---|---|---|
| 시즌 없음 / 개편 전 시즌 완료 | `EnsureSeason` | 카탈로그 로드 성공 | 등급 `battleSize`·`roundsToWin`·`revealOpponents`로 1:1 시즌 생성, 22라운드 대진·상대 로스터 동결 | `DUEL` 라운드 1 |
| 개편 전 `REGULAR`/`PLAYOFF` | `EnsureSeason` → `MigrateLegacySeason` | 열린 pendingMatch·미확인 결산 없음 | PLAYOFF면 정규 보상 대기열 추가 → 원본을 `legacySeasonArchive`에 1회 보관 → 같은 등급 다음 번호 1:1 시즌 생성. 진행권·보상 대기열·기록 유지 | `DUEL` 라운드 1 |
| 개편 전, 열린 경기/결산 있음 | `EnsureSeason` | — | 이관 보류(`LEGACY_PENDING`), 기존 경로로 정산·ACK | ACK 뒤 이관 |
| `DUEL` | `StartDuelBattle` 첫 판 | 결산 대기 없음, 다이아는 등록 완료, `expectedEntryVersion == dataVersion`, 인원·칸 유효, 진행권 ≥ 1, 다이아 상대 소대 읽기 성공(실패 시 `LEAGUE_RIVAL_READ_FAILED`, 변경 없음) | 한 판 전투, 진행권 1장 소모. 다이아는 그 판 편성을 마커 `formations[판]`에 저장(바뀐 경우 `publicationPending`). 다이아에서 아직 2선승 전이면 `series` 저장 | `DUEL` + series 진행 |
| `DUEL` + series 진행 | `StartDuelBattle` 다음 판 | 같은 라운드 series | 진행권 소모 없이 한 판 추가 | 같은 상태 또는 결정 |
| 경기 결정 | 같은 요청 안 | 전투 후 `dataVersion` 재확인 | 같은 라운드 AI 5쌍 실제 전투 → `ApplyDuelRound`(승3/패0, series 해제, 라운드+1) → 보상 상자·`pendingSettlement(DUEL_V1)` | `DUEL` 다음 라운드 또는 `COMPLETE` |
| 마지막 라운드 결정 | 같은 요청 안 | — | 상위 2 승격 / 11~12 강등 / 나머지 잔류, 시즌 보상 대기열 추가(플레이오프 없음) | `COMPLETE` → ACK 때 이월 |

클라이언트 한 번의 방문은 `LeagueDuelSessionLogic.Phase`가 소유한다(ClientOnly, 저장하지 않음). 팝업·배치판 뷰(`LeagueDuelEntryPopupUILogic`·`LeagueDuelBoardUILogic`)는 세션 값을 읽어 그리고, 배치판 시작 버튼·검은 퇴장 덮개·뒤로 키는 `UIScreenShellPortsLogic`이 등록한 포트로 세션을 부른다.

| Current state | Trigger | Guard | Side effect | Next state |
|---|---|---|---|---|
| `""` | 본부 `리그 진행하기` / `OPEN_LEAGUE_ENTRY`(본부를 열고 팝업) / 경기 후 귀환 | 브리지 있음 | 팝업 LOADING 게시, `GetLeagueEntry` 요청(15초 기한) | `ENTRY_READ` |
| `ENTRY_READ` | entry 응답 | 같은 요청 ID | 미확인 결산이면 결산 흐름 시작(복귀 `OPEN_PRODUCT_HOME`) 후 `""`; 개편 전 경기가 아직 열려 있으면(`format ≠ DUEL_V1`) 팝업을 닫고 `ui.league.038` 토스트 후 `""`; 아니면 팝업 MATCH(다이아 미등록이면 REGISTER) | `READY` 또는 `""` |
| `ENTRY_READ`/`READY` | X·배경 탭·ESC / 거절·기한 초과 | — | 팝업 닫기(소모 없음) | `""` |
| `READY` | `대전 시작` / `수비 편성 등록` | MATCH: 배치판 있음, 첫 판이면 진행권 ≥ 1 | VS 진입 연출 → `START_LEAGUE_DUEL_REPLAY`(상대 미리 보기, 숨김 등급은 `PreviewHidden`; 미리 보기가 없거나 등록이면 빈 적 진영) | `STAGING` |
| `STAGING` | 배치판 라우트(`LeagueDuelBoardUILogic.BeforePrepare`) | — | 인원 `battleSize`(등록은 5) 확정, 지난 편성 채움, 숨김 등급 상대는 보이지 않게 세우고(`SetOpponentsHidden`) 상대 진영에 안개를 깖. 3판 2선승이면 `BannerActive`: `Round N!` 연출이 끝날 때(`FinishBanner`)까지 카드 띠·시작 잠금, 끝나면 카드 띠 표시 | `PREPARED` |
| `PREPARED` | 시작 포트(`전투 시작`) | 전원 배치, 배너 끝남 | MATCH: `StartLeagueDuel` 요청(60초 기한). 숨김 등급은 숨겨 둔 상대를 공개(`RevealSerial`)하고 안개가 걷히는 동안(`FogLeft`, `LEAGUE_DUEL_FOG_CLEAR_SECONDS`) 기다린 뒤 3초 카운트다운, 공개 등급은 바로 카운트다운. REGISTER: 그 판 편성 보관, 3판째면 `RegisterLeagueDuelRoster` 요청 | `START_REQUEST` / `PREPARED`(다음 판) / `REGISTER_REQUEST` |
| `START_REQUEST` | 응답 | — | 미리 보기 없이 연 배치판이면 응답의 상대 공개 큐 게시. 카운트다운이 끝났으면 공개 큐가 있을 때 `LEAGUE_DUEL_LATE_REVEAL_HOLD_SECONDS` 대기(`RevealHoldLeft`) 뒤, 없으면 바로 전투 재생. 안개가 걷히는 중이거나 카운트다운 중이면 카운트다운이 끝날 때 재생 | `BATTLE` |
| `START_REQUEST`/`REGISTER_REQUEST` | 거절 | 기한 초과·버전 불일치 등 낡은 배치판 | 본부로 퇴장 | `LEAVING` |
| `START_REQUEST`/`REGISTER_REQUEST` | 그 밖의 거절 | — | 배치판 돌려줌 | `PREPARED` |
| `PREPARED` | `후퇴` / 뒤로 | — | 검은 덮개 아래 본부(소모 없음) | `LEAVING` → `""` |
| `PREPARED`/`START_REQUEST` | 시작 거절로 배치판 반환 | 숨김 등급 | 공개됐던 상대를 다시 숨기고 안개 복귀 | `PREPARED` |
| `BATTLE` | 재생 끝(퇴장 포트) | — | 시리즈 결정이면 경기 결과 화면. 다이아 시리즈 진행이면 덮개 아래에서 응답의 다음 판 배치판으로 `START_LEAGUE_DUEL_REPLAY`(`ContinueSeries`, 응답에 배치판이 없으면 본부 + 다음 판 팝업) | `""` 또는 `STAGING` 또는 `ENTRY_READ` |
| 아무 상태 | 전투 무대 해제(release 포트) | — | 배치판 배치 크기 원복, `PREPARED`/`STAGING`이면 방문 종료 | 그대로 또는 `""` |

### 개편 전 던전 시즌

2026-10-23 1:1 개편 정리로 던전 경기 진입(`BeginMatch`·`RequestStartLeagueMatch`·`RequestObserveLeagueEntry`), 출전 편성 화면, `자동진행`이 제거되었다. 아래 표에서 `BeginMatch`가 트리거인 행과 진입 화면(`OPEN_LEAGUE_ENTRY` → 출전 편성) 행은 당시 기록이다. 업데이트 전에 열린 pendingMatch·pendingSettlement를 마무리하는 행(정산·몰수·로그인 취소·ACK·`PreserveClaimedRunBeforeDispatch`·`GetEntryOptions` 복구)은 현재도 동작한다.

시즌 상태는 `season.phase`(`REGULAR` → `PLAYOFF` → `COMPLETE`) 하나가 소유하고, 한 경기의 진행 여부는 `data.pendingMatch.active` 하나가 소유한다. 두 값 모두 ServerOnly이며 클라이언트는 투영만 받는다.

한 경기를 어느 진행 스택이 소유하는지는 `data.pendingMatch.progressMode`(`MANUAL` / `AUTO`)가 정하고,
`BeginMatch`의 `autoProgress` 인자가 이를 한 번만 확정한다. 값이 없는 옛 pendingMatch는 `MANUAL`로 읽는다.
**최초 정산은 그 모드의 claim에서 일어난다** — 수동은 `RequestClaimResult`, 자동은 `RequestClaimAutoExploration`이며,
반대쪽 claim은 `LEAGUE_MATCH_MODE_MISMATCH`로 아무것도 하지 않고 빠진다. 한 진행권이 두 번 채점되지 않게
하려는 경계다. 수동 claim이 이미 저장됐지만 리그 반영이 남은 경우에는 `GetEntryOptions`가 같은 완료 기록과 경기 식별 검증으로 결산 대기를 복구한다.

| Current state | Trigger | Guard | Side effect | Next state |
|---|---|---|---|---|
| 시즌 없음 | `GetSnapshot` / `GetEntryOptions` / `BeginMatch` | 카탈로그 로드 성공 | 최하위 등급(BRONZE) 시즌 1 생성. 시드에서 상대 11팀 로스터와 30라운드 대진을 결정적으로 저작 | `REGULAR` 라운드 1 |
| `REGULAR` | `BeginMatch` | 진행권 ≥ 1, 남은 라운드 존재, pendingMatch 없음, 활성 pendingSettlement 없음, 제출 로스터 3명이 보유·중복 없음·출전 가능 | 진행권 1장 소모 → 등급 던전 난이도 안에서 랜덤 테마 배정 → 선택 3명을 `specialFormations.LEAGUE`에 저장하고 `squad-league`를 확정 → `progressMode`를 포함한 pendingMatch 확정 | `REGULAR` + pendingMatch 열림 |
| `REGULAR`, pendingMatch 없음 | `BeginMatch(autoProgress=false)` | ActiveRun 상태가 `NONE`/`CLAIMED`가 아님 | 진행권을 소모하거나 pendingMatch를 만들지 않고 `LEAGUE_RUN_IN_PROGRESS` | 현재 상태 유지 |
| pendingMatch 열림 (`MANUAL`) | 같은 `RequestStartLeagueMatch`의 후속 `StartRun` | 진행권·편성 및 소대·던전·모드·대원·최초 action의 `-run` ID 일치 | `squad-league` ActiveRun 생성. 브리지는 현재 세션의 authoritative RAM run을 다시 검증해 client DTO로 투영한다. 미확정 UI는 원 start를 재전송하지 않으며, 전체 요청 완료 metadata 뒤 `RequestObserveLeagueEntry`로 같은 entry/run만 읽는다 | pendingMatch 열림 + ActiveRun `ACTIVE_WAITING_INPUT` |
| pendingMatch 열림 (`AUTO`) | 클라이언트 진입 | 자동 잡 시작 시 소대·던전·모드·대원 순서 일치 | 리그가 run을 만들지 않는다. 자동 파견 화면이 `squad-league`로 전략·에너지·잡을 직접 소유한다 | pendingMatch 열림, ActiveRun 없음 |
| 첫 출전 성장 미확정 | 진행권·run 슬롯·던전·편성 검증 실패 | 출전 엔트리를 열지 않음 | 성장 로스터 사본 폐기·기존 로스터와 rosterGrowthFrozen 유지; 이미 소모한 진행권은 기존 규칙으로 환불 | 성장 미확정 유지 |
| 열린 경기 | 다른 소대·던전·모드·대원 또는 수동 시작 action으로 run/job 시작 요청 | 경기 계약 불일치 | `LEAGUE_MATCH_*_MISMATCH`; run/job 생성·에너지 차감 없음 | 열린 경기 유지 |
| pendingMatch 열림 (`MANUAL`/`AUTO`) | `BeginMatch` 재요청 | pendingMatch 활성 | 진행권·run 변경 없이 `LEAGUE_MATCH_ALREADY_OPEN`; entry 조회는 시작 RPC를 보내지 않음 | 상태 유지 |
| pendingMatch 열림 | 소대 배정 실패, `StartRun` 실패, 또는 시작된 run payload 누락 (`AbortMatch`) | pendingMatch 활성 | 진행권 환불, pendingMatch 해제 (`MATCH_ABORTED`) | 직전 phase, pendingMatch 없음 |
| pendingMatch 열림 (`MANUAL`) | 탐험 정산 (`RequestClaimResult` → `SettleMatch`) | 저장된 바깥/run 상태 CLAIMED, COMPLETE settlement cargo 존재, runId·소대·던전·대원 순서·최초 진입 action 일치 | 공개 run 투영·완료 cargo와 비공개 공유 보스 참가 영수증을 성과 점수로 환산 → 라운드의 두 매치 6+6 해소 → 승점·누적 성과 반영 → pendingMatch 해제·pendingSettlement 생성 | 다음 라운드 또는 `PLAYOFF`/`COMPLETE` + 결산 대기 |
| 저장된 pendingMatch 열림 (`MANUAL`) + ActiveRun `CLAIMED` | 명시적 리그 입장 `GetEntryOptions` | `SettleMatch`의 동일한 완료·경기 식별 검증 | `EnsureSeason` 전에 저장된 완료 cargo로 리그 반영을 복구. 보상·진행권·run은 변경하지 않고 별도 즉시 저장도 추가하지 않음. 불일치는 거절 | pendingMatch 해제 + pendingSettlement; 기존 정산 화면·ACK로 연결 |
| pendingMatch 열림 (`AUTO`) | 자동 파견 정산 (`RequestClaimAutoExploration` → `SettleAutoMatch`) | pendingMatch 활성이고 `progressMode == "AUTO"` | 자동 잡의 `result.settlement.cargo`와 `result.report.summary.outcomeCode`를 같은 성과 점수로 환산한 뒤 수동과 동일한 라운드 해소 | 다음 라운드 또는 `PLAYOFF`/`COMPLETE` |
| pendingSettlement 활성 | `BeginMatch` | 미확인 결산 존재 | `LEAGUE_SETTLEMENT_PENDING`, 진행권 소비·다음 경기 시작 차단 | 현재 상태 유지 |
| ActiveRun `CLAIMED` + 연결된 미확인 리그 결과 | 새 수동 `StartRun`의 사전 검증 통과 | 동일 시작 action의 pendingMatch 또는 현재 runId의 pendingSettlement | `PreserveClaimedRunBeforeDispatch`가 같은 정산 검증으로 복구하고 `League`를 먼저 저장. 실패 시 run 교체·새 탐험 비용 차감 전에 종료 | 성공: 결산 보존 후 새 탐험 생성; 실패: CLAIMED run·결산 대기 유지 |
| `COMPLETE` + pendingSettlement 활성 | `EnsureSeason` | 미확인 결산 존재 | 시즌 교체를 보류하여 결산 DTO 보존 | `COMPLETE` 유지 |
| pendingSettlement 활성 | `AcknowledgeLeagueSettlement` | settlementId 일치 | pending 비활성화·`lastAcknowledgedSettlementId` 저장 후 `EnsureSeason` 호출(시즌 완료 시 즉시 롤오버). 실패 시 pending/이전 ACK를 복구; 같은 ID 재요청은 중복 ACK로 처리 | 결산 확인 완료 또는 새 시즌 `REGULAR` |
| pendingSettlement 활성 + HOME | HOME 리그 snapshot 렌더 | `settlement.available == true` | HOME 순위표만 렌더하고 정산 모달은 자동으로 열지 않는다 | HOME 유지 |
| pendingSettlement 활성 + League 명시 진입 | `리그 진행하기`/`OPEN_LEAGUE_ENTRY` → 대전 팝업의 `GetLeagueEntry` | `settlement.available == true` | 팝업을 닫고 `LeagueSettlementFlowLogic`이 경기 정산을 시작, 복귀 액션을 `OPEN_PRODUCT_HOME`으로 기록 | `LEAGUE_MATCH_SETTLEMENT` |
| 결산 ACK 대기 | 5초 타임아웃 | 같은 요청 ID 대기 중 | 원래 ID로 최대 2회 자동 재전송, 상한 뒤 버튼 재활성화. 늦은 응답·명시 재시도도 같은 ID 유지 | 재시도 가능 |
| 결산 ACK 타임아웃 | 늦은 성공 ACK | 최초 전송·재시도의 동일 요청 ID | 정상 완료 콜백·복귀 실행, 타이머 정리 | 결산 확인 완료 |
| 미선택 리그 상자 | 닫기 또는 표시 실패 | 확정 선택 없음 | 1번 서버 선택 요청; 진행 중 선택 유지. 저장 성공 응답 뒤에만 진행 | 선택 대기 또는 2단계/ACK |
| 리그 보상 연출 | ACK 성공 뒤 표시/완료 오류 | 서버 ACK 확정 | 단일 완료·본부 복구, 이전 flow의 늦은 완료 무시; 재지급/재ACK 없음 | 다음 화면 또는 PRODUCT_HOME |
| 탐험 정산 처리 중 | 응답 대기 2초 | 원 run·claim ID 보존 | 가림·입력 대기 해제, 닫기/확인은 본부 이동만 수행. 원 결과 metadata 1회·확정 후 완료 영수증 RAM 관측 1회. 추가 8초 안에 본부 복귀, 새 claim 전송 없음 | SETTLEMENT_RECOVERING 또는 PRODUCT_HOME |
| 순위 연출 대기/재생 | 건너뛰기 | 시작 대기 타이머 또는 애니메이터 RUNNING | 타이머·연출 취소 후 최종 순위 표시; 서버 ACK를 보내지 않음 | 최종 순위 확인 대기 |
| 결산 ACK 대기 | SAVE_FAILED | 저장 1000005 + 성공 키 0개 + 영수증 없음 | 서버 UoW 복원, 접속 유지, 클라이언트 확인 버튼 재활성화; 자동 재저장 없음 | 확인 재시도 가능 |
| 결산 ACK 완료 | 같은 결산 ID 재전송 | 활성 pendingSettlement 없음 + lastAcknowledgedSettlementId 일치 + 미지급 시즌 보상 outbox 없음 | duplicate 성공 응답, seasonRewards 빈 목록; 버전 증가·저장·재지급 없음 | 결산 ACK 완료 |
| 각성석 사용 요청 | 서버 소모 검증 | 영웅 잠재력 <80 / 전설 80 이상 90 미만 / 궁극 90 이상 100 미만 | 허용 구간에서 1개 소모·잠재력 +1·기대값 가중치로 스탯 하나 +1/어빌 +1, 구간 밖·추첨 불가면 무변경; 새 성공 응답만 성장 그래프 연출 | 원자 저장 후 완료 또는 거절 |
| pendingSettlement 표시 중 | Stage 1 다음 / Stage 2 확인 | ACK 성공 | active flow를 비우고 시즌 보상 창 → 시즌 종료면 등급 변동 카드를 확인받은 뒤 명시된 `returnAction`으로 Navigate. 결산 화면은 확인 버튼만 잠근 채 남겨 두고 다음 route의 화면 전환이 덮으며 닫는다(먼저 닫으면 성장 큐 로딩 동안 빈 화면이 보였다). 대전 팝업에서 연 정산은 `OPEN_PRODUCT_HOME`; 경기 직후 정산은 성장 큐가, 자동 탐험은 결산 화면을 그대로 둔 `ContinueAfterLeagueAck`(job ACK → 성장 큐)가 후속 route를 소유하며 결산창(`REWARD_SUMMARY`)을 다시 열지 않는다 | 본부 또는 성장 큐 목적지 |
| `REGULAR` 라운드 30 종료 | 라운드 해소 | `PLAYOFF_ENABLED=1`이고 최종 순위 3~8위, 승격 경로 있는 등급 (현재 `PLAYOFF_ENABLED=0`이라 발생하지 않음) | 3경기 플레이오프 대진 생성 | `PLAYOFF` |
| `REGULAR` 라운드 30 종료 | 라운드 해소 | 1~2위 / 3~10위 / 11~12위 | 승격·잔류·강등 결과 확정 (BRONZE 11~12위는 잔류, DIAMOND 1~2위는 잔류) | `COMPLETE` |
| `PLAYOFF` | 3경기 모두 해소 | 모든 동결 경기의 참가자 일치·유일한 플레이어·완전한 유한 정수 합산 점수 | 합산 성과 1위 1팀만 승격으로 확정 (스위치를 끄기 전에 진입한 시즌도 이 규칙으로 끝냄) | `COMPLETE` |
| `COMPLETE` | 다음 `GetSnapshot` / `GetEntryOptions` / `BeginMatch` | 활성 pendingSettlement 없음 | 시즌 기록에 push 후 `outcome.nextTierId` 등급으로 다음 시즌 생성 | 새 시즌 `REGULAR` 라운드 1 |
| 새 시즌을 만든 `BeginMatch` | 이후 phase·roster·tier·dungeon 검증 실패 | `EnsureSeason.mutated == true` | 후속 조기 반환 전에 `domains.league:Store(data)`로 새 시즌과 마크 reconciliation을 보존하고 `DE-LEAGUE ENSURE_STORED_BEFORE_FAILURE` 기록 | 새 시즌 `REGULAR` 라운드 1 |
| 임의 상태 | `RechargeTicket` | 구매 후 보유량 ≤ 20(`TICKET_HOLD_MAX`), 당일 충전 횟수 < 한도, 차원 결정 잔액 충분 | 지갑 차감·영수증과 진행권 +5(`TICKET_RECHARGE_AMOUNT`)를 원자 커밋. 9 → 14·15 → 20 허용, 16~20장에서는 묶음 구매 거절. 이미 처리한 요청은 추가 지급 없음. 저장 실패는 양쪽 복원 | 현재 상태 유지 |

동점은 승점 → 누적 탐험 성과 점수 순으로 가린다. 진행권 일일 지급 경계는 한국 04:00(UTC 19:00)이며 클라이언트가 날짜를 정하지 않는다.

## 탐험 대원 선택 프리셋

`MEMBERS / IDLE`에서 빈 슬롯 선택은 현재 대원 선택을 유지하고, 저장된 슬롯 선택은 현재 출정 가능한 대원만 복원한다. 정확히 3명 선택 후 저장은 `COMMAND:SAVE_PRESET`으로 이동한다. `ExpeditionDispatchRequestRecoveryLogic`은 2초 비차단·10초 표시 종료와 원 명령의 미확정 상태를 분리한다. 일반 snapshot은 미확정 저장을 해제하지 않으며 정확한 metadata 또는 저장 확정 후 fresh read를 한 번 요청한다. 무응답 재저장은 하지 않는다. 빠른 같은 방문의 `SetSquad` 성공만 기존 `StartManual/StartAuto`를 이어가고, 늦은 완료는 화면을 갱신하며 강제 출정하지 않는다.

## Expedition Identity (Name / Mark)

계정의 원정대 이름과 마크는 리그가 아니라 **계정 프로필**(`PlayerCoreDataComponent` schema 2 페이로드의 선택 필드
`expeditionName` / `emblemId` / `ownedEmblemIds`)이 소유한다. 소셜·랭킹·DIAMOND 고스트가 같은 값을 읽기
때문이며, 리그 저장 도메인에 두면 우편·이적시장에서 쓸 때 도메인 경계가 어긋난다.

| Current state | Trigger | Guard | Side effect | Next state |
|---|---|---|---|---|
| `UNCONFIGURED` | HOME 리그 스냅샷 도착 | `profile.configured == false`이고 이 클라이언트 세션에서 아직 안내하지 않음 | `ProfilePrompted` 래치, `OPEN_EXPEDITION_PROFILE` Navigate | `EDITING` |
| `UNCONFIGURED` | HOME 리그 스냅샷 재도착 | 같은 세션에서 이미 안내함 | 없음 — 미설정 계정이 화면에 갇히지 않는다 | `UNCONFIGURED` |
| `UNCONFIGURED` / `CONFIGURED` | HOME 상단 원정대 이름 옆 편집 버튼 | 항상 | `OPEN_EXPEDITION_PROFILE` Navigate | `EDITING` |
| `EDITING` | `RequestGetExpeditionProfile` 응답 | `ok == true`이고 `envelope.clientActionId == PendingRequestId` | 이름·현재 마크·활성 문장 전체(현재 13종)·보유 여부 렌더 | `EDITING` |
| `EDITING` / `SUBMITTING` | Get/Set 응답 | `envelope.clientActionId != PendingRequestId` | 상태를 바꾸지 않고 `DE-PROFILE RESPONSE_IGNORED` 기록 | 현재 상태 유지 |
| `EDITING` | 미보유 마크 슬롯 선택 | `option.unlocked ~= true` | 미보유 문구 표시, 선택은 바뀌지 않음 | `EDITING` |
| `EDITING` | `확정` | 마크가 선택됐고 `Submitting == false` | `SetSubmitting(true)`로 논리 guard와 `ConfirmButton.Enable=false`를 함께 적용, 새 `PendingRequestId`로 `RequestSetExpeditionProfile` 호출 — 서버가 트림·길이(2~12자)·허용 문자·예약 이름·마크 보유를 재검증 | `SUBMITTING` |
| `SUBMITTING` | `확정` 재호출 | `Submitting == true` | 요청을 보내지 않고 `DE-PROFILE SUBMIT_IGNORED` 기록 | `SUBMITTING` |
| `SUBMITTING` | 서버 성공 | exact `clientActionId` 일치 | `PlayerCore`와 `Resources` 원자 저장(`EXPEDITION_PROFILE_SET`; 최초 설정·마크만 변경은 무료, 이후 이름 변경은 변경권 1개 소비), `dataVersion` 증가, 갱신된 프로필 재렌더, 제출 guard 해제 | `CONFIGURED` |
| `SUBMITTING` / 조회 대기 | 응답 만료·성공 payload 파손 | 원요청 ID/operation 유지 | 확인 버튼 재활성화; 최초 이름·마크를 같은 ID로 명시 재확인, 닫기/재진입에도 미확정 Set 보존; 자동 변경 재전송 없음 | 재확인 대기 |
| `SUBMITTING` | 서버 실패 | exact `clientActionId` 일치 및 `EXPEDITION_NAME_LENGTH_INVALID` / `EXPEDITION_NAME_CHARACTER_INVALID` / `EXPEDITION_NAME_RESERVED` / `EXPEDITION_EMBLEM_LOCKED` / `EXPEDITION_EMBLEM_UNKNOWN` | 화면을 닫지 않고 내부 enum suffix 없이 로컬라이즈된 플레이어 문구를 표시하고 제출 guard 해제 | `EDITING` |
| `UNCONFIGURED` / `CONFIGURED` | trusted `EXPEDITION_EMBLEM` entitlement | 활성·known·event-only 마크이며 entitlement operation이 미처리 | `Resources`의 entitlement 멱등 기록과 `PlayerCore.ownedEmblemIds`를 같은 UnitOfWork로 원자 저장, `GrantEmblem()`이 `dataVersion` 증가 | 기존 프로필 상태 유지 |
| `CONFIGURED` | 이름 변경으로 상대 팀과 마크가 겹침 | `EnsureSeason`의 `ReconcileEmblems` | **해당 상대 1팀만** 미사용 문장으로 교체(`DE-LEAGUE EMBLEM_RECONCILED`) | `CONFIGURED` |
| `CONFIGURED` | 시즌에 저장된 상대 마크 id가 카탈로그에서 비활성화됨 | 같은 `ReconcileEmblems` | 빈 값과 동일하게 취급해 시즌 시드에서 상대 마크 전체를 다시 채운다. 그러지 않으면 폴백 문장으로 여러 상대가 몰린다 | `CONFIGURED` |
| `CONFIGURED` | 공개 스냅샷 게시 (`BuildOwnedPublicSnapshot`) | 활성 소대 3명 유효 | 팀 단위 identity(`expeditionName`/`emblemId`)만 익명 경계를 넘김. 대원 개인 식별자는 계속 익명화 | `CONFIGURED` |

`SetProfile`은 최초 설정과 이후 편집을 같은 경로로 처리한다. 이후 이름 변경에 변경권이 없으면 프로필을 바꾸지 않는다. `Resources.appliedOps`의 `expedition-profile:<clientActionId>`는 무료 편집도 기록해 재시도로 재소비하거나 이전 이름을 덮어쓰지 않는다. 저장 실패 시 프로필·수량·영수증을 함께 되돌린다. 카탈로그가 팀 수보다 작으면 마크 중복을 허용한다 — 장식 문제로
시즌 생성을 실패시키지 않는다.

## LiveOps 카탈로그 갱신 (2026-09-08)

아래 상태는 `LiveOpsCatalogLogic`의 실행·대기 플래그 조합을 설명하며 저장된 게임 상태 enum이 아니다. 이미 게시한 이벤트 일정의 시간 전이는 기존 UTC 계약을 따른다.

| Current state | Trigger | Guard | Side effect | Next state |
|---|---|---|---|---|
| 초기/대기 | 첫 `EnsureLoaded`, 명시 `Reload`, 30초 재조회 | 조회 미실행 | 이벤트·공지 override 두 문서 조회 | 조회 중 |
| 최초 조회 중 | 다른 `EnsureLoaded` | 정상 카탈로그 아직 없음 | 실행 중인 첫 조회 완료 대기. 추가 저장소 조회 없이 같은 성공/실패를 전달 | 조회 결과에 따름 |
| 대기 | `LiveOpsRevisionChangedEvent` | 허용 policy key, 알려진 값보다 큰 revision | 0.1초 단발 타이머 예약, 추가 알림 병합 | 갱신 대기 |
| 조회 중 | 추가 알림 | — | 후속 갱신 플래그 기록 | 조회 중 |
| 조회 중 | 명시 `Reload` / 운영 명령의 재로드 | 같은 실행 세대 | 기존 조회 완료 대기 후 새 조회·후보 적용. 완료 전 성공을 반환하지 않음 | 새 조회 중 → 적용 결과에 따름 |
| 재로드 대기/조회 중 | 운영 명령 적용 실패 또는 세션 종료 | CAS는 이미 성공할 수 있음 | 적용 오류 또는 `LOAD_SESSION_ENDED`를 호출자에게 실패로 전달. CAS 성공 방송은 이미 발신 | 마지막 정상 카탈로그/종료 |
| 조회 중 | 두 문서 로드 완료 | revision 동일, 강제 아님 | 현재 카탈로그 유지, 이전 오류 상태 해제 | 대기/예약된 후속 갱신 |
| 조회 중 | 로드·후보 검증 성공 | 변경 또는 강제 | 카탈로그와 저장 revision을 함께 교체 | 대기/예약된 후속 갱신 |
| 조회 중 | 저장소/후보 검증 실패 | — | 마지막 정상 카탈로그 유지, 오류 기록 | 대기/예약된 후속 갱신 |
| 모든 상태 | `OnEndPlay` | — | 두 타이머·대기 플래그 해제, 준비 상태 해제, 세대 증가 | 종료 |
| 이전 세대 조회 중 | 종료 후 지연 응답 | 세대 불일치 | 카탈로그·타이머를 갱신하지 않고 반환 | 종료/새 세션 상태 유지 |

### 운영 예약·복원 보완 (2026-09-29)

`LiveOpsEventLogic.BuildVisibleSnapshot`은 상태 캐시와 무관하게 현재 UTC로 1(미공개) → 2(Preview) → 3(Active) → 4(Grace) → 5(Closed)를 판정하고 2~4만 반환한다. 삭제/비활성은 다음 `RefreshStatuses`에서 캐시도 제거한다. `GMMessageScheduleLogic`은 카탈로그 교체 시 동일 공지의 NextAt을 유지하고 바뀐 공지만 재예약한다. 취소/종료는 제외, 준비 실패는 해당 틱 발행 중단, 세션 종료는 반복 이력·표시 대기 시간 정리다. 기한이 가장 오래 지난 공지를 먼저 선택하고 동률이면 priority 내림차순·ID 오름차순으로 정한다. 선택한 공지만 다음 반복 시각으로 이동하며 나머지는 대기한다. 이전 배너의 showSeconds가 인스턴스 경과 시간 기준으로 끝난 뒤 다음 배너를 발행한다.

복원은 검증된 RECLAIM 영수증 → 미리보기 → 계정 작업 경계/BIND 재검사 → 자산별 권한·감사 → 복원 자산+RESTORE 영수증 저장 → 결과 감사 순서다. 읽기 불확실·미확정·대상/종류 불일치·권한 부족은 효과 적용 전 중단한다. 기존 BIND는 재지급을 차단하며 BIND만으로 완료를 뜻하지 않는다. 자산 저장 이후 결과 감사 실패는 COMMITTED/RESULT_PENDING으로 구분한다.

## 배치 전투 상태 전이 (2026-09-07)

상태 제한의 공통 판정은 `CombatStatusLogic:CanMove`·`CanAttack`·`CanUseSkill`이다. 기절은 모든 행동을 막고, 속박은 자발적 이동만 막으며, 마나봉인은 스킬만 막는다. 일반 상태·스탯 보정·몬스터 표식은 같은 관리자에서 교체·만료·해제하고, 고유스킬의 독·둔화 등은 `UniqueSkillStatusAdapterLogic`이 수명·종류·보정을 연결한다. 기존 이벤트 상태의 전투 진입 수명과 예약 DOT의 마지막 틱 처리 순서는 유지한다.

서버 프레임의 공유 보스 시계는 `FINISHED_UNCLAIMED`·`CLAIMED` 또는 `IsPlayerTerminalForSettlement=true`에서 중단하고 누적 프레임·복구 대기를 비운다. 보관본 안의 `ENGAGED` 기록은 전투 재개 조건이 아니며 결과·정산 영수증은 그대로 보존한다.

상태 행 조회/순회는 `CombatStatusLogic.Get`·`Bucket`을 사용한다. JSON에서 빈 `combatStatusState.channels`·`owned`가 생략된 경우 `State`가 누락된 컨테이너만 복구하고 기존 효과·소유자·만료·인스턴스 번호를 보존한다. 행동 경계의 `StepUnitsAdvanceUnit`은 누락된 빈 `cooldownUntil`을 복구하고, 존재하는 쿨타임은 원래 종료 틱까지 적용한다. `RegisterTarget`은 스택 추가·수확·둔화·종류 조회 시 수신자만 갱신하며 다른 대상의 상태 인덱스를 교체하지 않는다. 시간 경과·이동·시전자 사망 때는 전체 갱신으로 만료 및 장판 출입을 반영한다. 고유 시전 선택/조건 → 마나 지불 → 시전 효과 → 행동 후 훅 → RECOVERY 순서는 등록 함수로 나누어도 유지한다. 효과 필드 검증은 전투 진입 전 Catalog 단계에서 실행한다. 종류별 허용 필드 및 활성화 조건을 반영한 중첩/발동/용량 관계도 같은 스키마로 거절한다. PASSIVE 단계의 미발동 수확 값은 활성 단계의 조건으로 검사하지 않는다.

냉기 빙결의 종료 전이는 `sourceId`·`sourceSkillId`·`statusInstanceId`가 모두 일치할 때만 상태 행을 제거한다. 동일 시전자의 다른 냉기 스킬이 적용한 기절 또는 일반 기절로 교체되었으면 이전 스킬의 빙결 파괴/사망 정리는 그 행을 유지한다. 고유 초기화·방어·사망·다음 처리 시각은 `UniqueSkillLifecycleLogic`, 공격 시작/온힛·DOT/낙인·장판 종료는 각 등록 훅으로 전이하며 기존 순서를 보존한다. 장착 인스턴스 순회는 `ForState`의 `state`·`skill`을 명시 전달한다. 중첩 호출·훅 오류가 발생해도 캐릭터의 native `evolution`·`resolvingSkill` 참조를 복원할 필요가 없도록 임시 교체를 제거했다. 예약/주기 피해는 `CaptureDeferred`/`ForDeferred`로 공통 실행 정보를 생성·복원하며 실제 시전자 수치를 교체하지 않는다. 몬스터 예약 큐도 같은 `CaptureDeferredMetadata`/`BuildDeferredContext`를 사용해 재예약 시 원본 태그·행동 ID를 이어받는다. 메타데이터 없는 기존 큐는 빈 태그를 사용하며 기존 root는 보존한다. 투사체는 발사 시 행동·착탄 효과를 복사하고 착탄 전 큐를 소비한다. `LandProjectile`에서 명시적인 `actionSkill`이 피해·평타·마나·온힛·반사·연출 판정을 연결하며 현재 `resolvingSkill`은 교체하지 않는다. 착탄 오류는 로그 후 전파하고 실패 투사체는 재시도하지 않으며 미래 투사체는 유지한다. 부분 적용된 피해의 롤백을 뜻하지 않는다. `RunQueuedItem`의 실패 전이는 고유 이벤트/몬스터 예약 작업의 현재 시도를 소비하고 미시도 꼬리·미래 항목·새 자식 작업을 유지한 뒤 오류를 전파한다. 고유 지속 장판은 피해 전에 `nextTick`을 진행하며 오류 후 남은 수명은 유지하고 최종 피해 틱은 소비한다. 구형 `ExecuteDamage`도 명시 `actionSkill`을 사용한다. `CaptureOffense`와 계산 투영은 같은 `OffenseFields` 목록을 사용한다. 행동·예약·DOT·장판·연결·오라·낙인은 `CaptureSkillMetadata`로 원본 ID·태그를 소유하고 파생 피해의 `originSkill`에 전달한다. 다음 행동으로 태그가 바뀌어도 기존 효과의 성격 판정은 바뀌지 않으며 화상 전파도 기존 화상의 태그를 유지한다. 첫 타격 보너스 소비·방어 훅·피해/보호막 기여도는 실제 객체에 기록한다. 생성 단계는 검증 스키마의 필드/조건/비교 참조와 종류별 목록 모순을 먼저 검사한다. 처리 도중 오류가 난 스킬의 이미 소비한 MP·부분 효과를 롤백한다는 의미는 아니다.

전투 상세 오버레이(2026-09-29): `Begin`은 선택/보스/툴팁/발동 중복 기록과 아군 스킬 페이지를 초기화하고, SPAWN으로 표시 유닛을 등록한다. 아군 스킬은 왼쪽 상단에 등록 순서로 3명씩 표시하며 페이지 변경은 정보 표시만 바꾸고 전투를 멈추지 않는다. 아군 효과도 스킬 행 아래로 옮기고 머리 위 아이콘은 제거한다. 오른쪽 상세는 보스·일반 몬스터·라이벌을 클릭한 뒤에만 표시하고 닫으면 숨긴다. Begin·SPAWN·사망·Refresh로 보스 상세를 자동 표시하거나 복원하지 않는다. 준비/재생 단계의 PC 좌클릭·모바일 첫 터치는 ScreenTouchEvent(TouchId=1)로 활성 상대 배우 영역을 판정하고, 기존 Mouse1 우클릭·UITouchUp 탭도 지원한다. 모달·전환·스킬 창·시작 요청·승패 마감 중에는 입력을 무시한다. 상대 클릭·우클릭·탭은 `SelectedId`만 변경한다. `BossId`와 `HideBossPanel`은 기존 호환 필드이며 상세 가시성을 소유하지 않는다. `INSPECTION`은 상태 전체를 교체하고 만료 tick은 재생 CursorTick으로 판정한다. `STACK_PROC`는 발동 ID당 한 번 `FLIGHT → IMPACT → RELEASE`를 실행하며 0.32초에 도착, 0.95초에 제거한다. Pause는 이동과 클립을 함께 정지하고 배속은 동일 delta에 적용한다. Skip은 남은 INSPECTION·MP를 포함해 최종 상태를 반영하고 발동 연출을 지운다. Stop은 구독·툴팁·아이콘·투사체·초상화 캐시를 정리한다. 보드의 0.5/1/2배속 선택은 클라이언트 재생 시계만 바꾸며 준비 → 재생/다음 전투에서 선택값을 유지한다. 일시정지 상태에서 배속을 바꿔도 재생을 시작하지 않는다. 독립 게임 상태 전이는 없고 기존 전투 표시 수명을 따른다. Maker 실기 검증은 대기 상태다.

`HeadlessCombatActionLogic`의 기절·선딜·피해 해결·회복·쿨타임은 유지합니다. 적이 현재 행동의 `CombatSkillRangePolicyLogic.Reach` 밖에 있으면 PARTY와 MONSTER(라이벌 대원 포함) 모두 `PlacementCombatGridLogic.Approach`로 빈 칸을 한 칸씩 이동합니다. 선택 중인 스킬 → 예약 스킬 → 일반 공격 순서로 사거리를 해석하고 경로 탐색도 같은 거리 안에 도달해야 멈춥니다. 무기 사거리 안이라는 이유로 더 짧은 스킬의 접근을 중단하지 않으며 자동 후퇴는 하지 않습니다. 공유 보스는 중앙 상단 고정이라 이동하지 않고, 대상 파티의 가장 가까운 생존 대원까지 사거리를 넓혀(`SharedBossCombatPolicyLogic.RefreshAnchoredReach`) 사거리 밖 원거리 생존자 앞에서 정지하지 않습니다. 수동 몬스터 전투는 입장 → `PREPARING`(대원을 드래그해 왼쪽 28칸에 배치, 점유 칸은 자리 교환) → `START_COMBAT`(최종 배치 검증 및 서버 계산) → 리플레이 순서입니다. 준비 상태에서는 전투 계산·재생 타이머를 시작하지 않습니다. 드래그는 단일 TouchId를 잡고 놓을 때만 배치를 확정하며, 영역 밖은 복귀합니다. 드래그 중에는 시작 요청을 막고 짧은 탭만 스킬 조회로 연결합니다. 화면 이탈·재생 시작은 잡기와 착지 표시를 정리합니다. 클라이언트 `StartPending` 또는 `PlacementCombatPresenterLogic.Active` 동안 재배치를 잠그며 END에서 기존 결과 전환을 예약하고 Release/OnEndPlay에서 표시 타이머를 전부 해제합니다. 전투 동작은 `motionKind`(ATTACK/SKILL)로 보호하고 `pendingMotion` 하나를 스킬 우선으로 예약합니다. 엔진 종료 신호 또는 신호 누락 복구 제한에 도달하면 예약 동작으로 전환하며, 예약이 없으면 현재 이동·대기로 복귀합니다. 사망·Stop/OnEndPlay에서는 예약 동작과 아바타·몬스터 재생 이벤트 연결도 해제합니다.


드롭 아이콘은 몬스터 DEATH에서 `AIRBORNE → LANDED`로 진행합니다. 0.85초 동안 최대 105 UI px 높이의 포물선과 3~4회 회전을 재생하고 착지 좌표·회전 0도로 고정합니다. 이동 루트와 중앙 Visual의 회전을 분리하며, 동일 출발점에서 바깥쪽일수록 낮은 좁은 부채꼴 궤적으로 퍼져 아이콘 크기 + 2 UI px(현재 중심 간 56 UI px) 간격으로 착지합니다. Visual은 원본 스프라이트 피벗 보존을 끄고 그림 자체 중앙에서 회전합니다. 일반 몬스터·상대 탐험대 전투에서 내 탐험대가 승리하면 종료 대기 구간의 절반(기본 1초)에 `LANDED → PICKUP → RELEASED`로 진행합니다. 기존 아이콘은 가장 가까운 생존 아군에게 높이 28~60 UI px의 낮은 포물선으로 가속 이동하고 기본 0.65초 뒤 도착과 함께 사라집니다. 종료 대기 설정이 짧으면 비행도 줄여 배너 전에 끝내며, 종료 시계와 일시정지·배속을 공유합니다. 보스·패배·유효한 생존 대원이 없는 경우 기존 착지 상태를 유지합니다. Release/재시작·흡수 중 건너뛰기는 소유자 단위로 제거합니다. 중복 DEATH 및 건너뛰기 cue는 새 연출을 만들지 않고, 모션 감소 설정에서는 즉시 정방향으로 착지하며 승리 시 흡수 시점에 비행 없이 제거합니다.


## 화면 요청 세션 (마법각인)

| 현재 상태 | 입력 | 조건 | 결과 | 다음 상태 |
|---|---|---|---|---|
| 없음/종료 | Navigate 진입 | 화면 lifecycle 등록됨 | 이전 구독 정리, 새 방문 세션 생성 | READY |
| READY | 조회·변경 요청 | operation/actionId 유효 | 상관관계 기록 후 Bridge 호출 | PENDING |
| PENDING | 추가 요청 | 기존 응답 대기 중 | 새 요청 거부 | PENDING |
| PENDING | 응답 | operation/actionId 모두 일치 | 요청 소모 후 결과 반영 | READY |
| PENDING | 다른 요청·이전 방문 응답 | 상관관계 불일치 | 무시 | PENDING |
| ANY | 화면 이탈 | Registry reset | 세션 무효화, 구독·GridView 콜백·팝업 정리 | CLOSED |
| CLOSED/READY | 중복·늦은 응답 | 유효한 pending 없음 | 무시 | 유지 |

## Market Bid and Refund Recovery

신규 시스템 매물은 레벨에 맞는 승급 구간에서 생성하며 고유스킬만 차수별 1개씩 보유하고 일반스킬 슬롯은 비운다. Lv10/20/30/40에서 다음 차수를 미리 지급하지 않는다. 2026-10-21부터 방출 대원은 매물이 되지 않는다. 이미 입찰이 성립한 구형 방출 경매의 낙찰권 → 영입/재로드는 기존 고유스킬 목록·장착 선택·일반스킬 슬롯·숙련도·전승 정보를 보존한다. 기존 시스템 매물과 구형 승급 경계 보유 내역도 소급 변경하지 않는다.

| Current state | Trigger | Guard | Side effect | Next state |
|---|---|---|---|---|
| No bid intent | Valid PlaceBid | Owner, amount, fingerprint, balance, no pending bid, valid encodable BID state | Atomically save escrow debit and MARKET_BID intent plus marketVersion/listingVersion in Resources | DEBITED |
| DEBITED | BID response is uncertain | Account debit confirmed; no durable shared decision confirmed | Keep original intent; queue the existing background continuation and rediscover clean saved work on login; do not refund | DEBITED |
| DEBITED | Persisted accepted BID decision | Same server operationId and fingerprint | Save local terminal record once | COMMITTED, marketAckPending=true |
| DEBITED | Persisted rejected BID decision | Same server operationId and fingerprint | Refund original debit once and save terminal record | COMPENSATED, marketAckPending=true |
| No bid intent | Storage preflight fails | Candidate schema/encoding invalid | Return failure without a debit or intent; large valid states use fragmented storage | No bid intent |
| New bid draft | Wallet admission | Owner pins retained; normalized draft exceeds Resources warnBytes | Roll back before debit save; leave resolution/ACK headroom | No new bid intent |
| Completed financial receipt | Count or byte retention | Terminal and shared ACK complete | Same FIFO eligibility in both retention paths; protect unfinished/unknown work | Retained or trimmed |
| MARKET reset requested | Before final backup/reset | Current stored actor authorization and all PendingBids reconciled | Include resolved bids in shared purge; otherwise defer reset | Reset may proceed or waits |
| DEBITED | No receipt and target listing changed; legacy intent market version advanced; or recovery revision CAS confirmed | Prior expected token can no longer commit; unrelated writes do not reject new intents; regressed/uncertain versions are insufficient | Refund original debit once and save terminal record | COMPENSATED, marketAckPending=true |
| Terminal, ACK pending | ACK_BID succeeds | Local terminal save confirmed | Remove shared decision, then save local pin release | Terminal, marketAckPending=false |
| Any retained bid intent | Reused clientActionId with changed listing/amount | Fingerprint differs | Reject without another debit or global BID | Unchanged |
| Refund PENDING | Market/mailbox read | No saved payout receipt | Project claimable refund mail without crediting gold | PENDING |
| Refund PENDING | Claim / Claim all | Owner right exists and byte-bounded amount-bound local save succeeds | Credit one batch and save receipts, then shared ACK; only confirmed ACK allows the next batch | Claimed or ACK pending |
| Refund claim in progress | Later batch save/ACK fails | Earlier batches are durable | Keep completed grants, stop further batches, return remaining mails and recovery code | Partial claim, retry safe |
| Refund received | Global refund ACK unavailable | Local amount-bound receipt saved | Preserve receipt through history eviction; queue the existing background ACK continuation; do not credit again | marketAckPending=true |
| Refund ACK pending | Global ACK succeeds or was already applied | Same entitlement | Save local receipt pin release | marketAckPending=false |
| Clean hydrated market work | Coordinator recovery discovery after login | Ready account, available domain, current generation equals saved generation | Discover existing MARKET_BID / refund ACK marker / acquisition receipt / release outbox in RAM only; no native scan or new grant | Existing background continuation |
| Dirty or isolated market domain | Recovery discovery | Saved authority not established | Preserve raw state and skip that domain; already registered work remains protected when its switch is OFF | Unchanged |
| Entitlement synchronization | Refund/import/local save fails | `SyncEntitlements.ok=false` | Return the failure from market/mailbox reads and stop a new bid before preparing/debiting it | Rights and receipts retained for recovery |

이적시장 UI는 방문별 요청 ID와 준비 상태로 입찰을 제한한다. 조회·입찰 응답 대기 중에는 선택·다시 그리기로 버튼이 다시 활성화되지 않는다. 요청 시간이 `UI_REQUEST_TIMEOUT_SECONDS`를 넘으면 입찰을 재전송하지 않고 현재 방문에서 최대 두 번 조회하며, 계속 실패하면 새로고침으로 다시 시도한다. 현재 요청의 유효한 시장·잔액 응답을 적용한 뒤에만 입찰을 다시 허용한다. 이전 방문·중복·늦은 응답과 잘못된 성공 본문은 기존 명단·잔액을 덮어쓰지 않는다. 서버 페이지는 전체/내 최고 입찰 필터별로 조회하며 탭 전환 시 새 요청 ID로 1페이지를 요청한다. 입찰 성공 뒤 현재 페이지를 다시 조회하고, 만료로 페이지 수가 줄면 서버가 마지막 유효 페이지로 보정한다. 마감 정산은 유료 경매부터 모든 만료 건을 한 REFRESH에서 처리한다.

연맹 상점 지급은 `RESERVED → 개인 GRANTED/pin → 공유 DELIVERED → 개인 pin 해제`로 복구한다. 공유 ACK가 실패하면 개인 영수증을 보존하며 새 차감/지급을 반복하지 않는다. 완료 재진입은 남아 있는 legacy/pin을 기존 Resources UoW로 정리하고, 이미 정리된 완료 영수증은 no-op이다. 원문 보존·미지원 header/표식 거절·feature gate와 과거 소실 증거/구형 writer의 미확인 경계를 유지한다.
| Member present | ReleaseCharacter (2026-10-21) | Eligible; payout receipt `market-release-payout:release:<clientActionId>` absent | One UoW removes the member, clears squads/gear, sells exclusive gear, pays the payout under that receipt and mails the sale; no market write, no outbox | Member released |
| Member released | Same ReleaseCharacter retried | Payout receipt saved and member absent from roster | Return success with `duplicate=true`, payout 0; no save, no second payout | Member released |
| Member present | ReleaseCharacter reusing a saved action ID | Payout receipt saved but this member still in roster | Reject `OPERATION_FINGERPRINT_CONFLICT`; nothing changes | Member present |
| Release local save | Commit fails or result uncertain | UoW rolled back in memory; frozen write may still land | Return `MARKET_RELEASE_SAVE_FAILED`; write recovery resumes the frozen save and the receipt prevents a second payout | Pending write recovery |
| Legacy outbox row (pre-2026-10-21) | ReconcileReleaseOutbox (query, quote, release, mailbox, claim, login continuation) | Load succeeded and no local write in progress | Ack the row in a PendingJobs-only UoW; publish nothing; save failure rolls back and keeps the row | Row removed |
| Legacy outbox row | ReconcileReleaseOutbox | LoadSucceeded=false or WriteInProgress=true | Do nothing; never save an empty outbox | Row kept |
| USER_RELEASE RELEASE_PENDING | Any REFRESH (RetireLegacyUserListings) | Legacy reservation | Mark DELETED (`RELEASE_LISTING_DISCONTINUED`), drop the character snapshot; archive by the normal retirement path; no right | DELETED then archived |
| USER_RELEASE LISTED, no bid | Any REFRESH | currentBid 0 and no bidder | Same closure; a first bid meanwhile is refused `LISTING_NOT_AVAILABLE` (recorded, so a DEBITED intent is compensated) | DELETED then archived |
| USER_RELEASE BIDDING | Bids / due REFRESH | Saved auction end | Accept higher bids until the fixed end, then award the winner, refund outbid escrow and notify; seller receives no bid money | AWARDED |
| Any | RESERVE_RELEASE / ACTIVATE_RELEASE / CANCEL_RELEASE / RECONCILE_RELEASES from an old caller | Command removed | Refuse `MARKET_ACTION_INVALID` without mutation | Unchanged |

The account RPC queue admits at most 16 waiting requests, captures engine caller identity before deferring work, and rechecks the owning Bridge before execution. A thrown application call blocks unsafe follow-up saves. These rows describe authored server behavior. Historical Maker coverage is recorded in the [merge verification](../Archive/Operations/20260911/Develop_UI_Merge_Verification_20260911.md); the [Private Release matrix](Operations/Private_Release_Verification.md) owns remaining native storage, cross-server and payment checks. Recovery procedures are in the [release runbook](Operations/Release_Runbook.md#이적시장-미완료-거래-복구).

## 원정대 레벨 및 결산 안내

| 현재 상태 | 사건 | 조건 | 처리 | 다음 상태 |
|---|---|---|---|---|
| Lv N / XP x | 수동·자동 결산 COMPLETE | 일반 보상이며 해당 결산 XP 영수증 없음 | PlayerCore·Resources·결산 영수증을 같은 보상 UoW에 저장; +10 XP(임시), 필요 XP(Lv1~9는 `EXPEDITION_LEVEL_EARLY_XP` 표, 이후 80+15×N) 도달마다 승급 및 잔여 XP 이월(한 번에 여러 레벨 가능, 로드 시에는 승급하지 않음); 상승한 레벨마다 에너지 +100(초과 보유 허용)·무료 스카우트권 +1·무료 차원결정 +1 | 갱신된 레벨·XP·에너지 |
| 결산 연출 / 캐릭터 성장 선택 | 성장 큐 종료 | 미해결 성장 없음, 현재 레벨 > 확인 레벨·이번 세션 표시 레벨 | SHOW_EXPEDITION_LEVEL_UP Navigate → 레벨업 보상 카드(에너지·스카우트권·차원결정 슬롯) | 안내 대기 |
| 정산 뒤 성장 큐 Load / ResolveLevelUp | 응답 지연·미확정 | 원 요청 ID 유지 | 2초 안에 방문을 반환하고 pending offer를 보존. mutation은 exact 결과/저장 proof로만 해제하며 PENDING/부재 스냅샷을 근거로 재전송하지 않음. 화면 이탈 후 확정은 요약·보상창을 열지 않음 | 원 화면 사용 / 원 성장 요청 백그라운드 관측 |
| 안내 대기 | 확인 | 현재 서버 레벨 이하의 유효한 정수 | `획득하기`: 확인한 알림을 현재 알림에서 먼저 해제; RequestAcknowledgeExpeditionLevel로 확인 레벨 단조 증가 저장; 지정된 복귀 경로 실행; 공용 획득 연출 1회(표시 전용). 복귀 중 KEEP_ONCE 재표시 금지 | 정상 화면 |
| 임의 상태 | 중복 결산 / 연습 / 취소 / 미완료 | XP 지급 대상 아님 | 원정대 XP 유지 | 기존 상태 |

### 임무·업적 상태 (2026-09-10)
2026-10-07 보상 표 변경 후에도 기존 CLAIMED 업적은 그대로 유지하고 추가 코인을 소급 지급하지 않는다. 미수령 업적은 현재 `rewardJson`의 메소·원정대 토큰·특수 아이템을 같은 UoW로 지급한다. 저장 실패는 지급 재화와 수령 상태를 함께 복원하며 재시도로 중복 지급하지 않는다.

| 대상 | 전이 | 조건 |
|---|---|---|
| 일일임무 | IN_PROGRESS → COMPLETABLE → CLAIMED | 목표 충족 시 COMPLETABLE(받기 대기). 개별 수령·모두 받기로 CLAIMED가 된 임무의 activityPoints만 당일 점수에 합산 |
| 일일 점수 보상 | IN_PROGRESS → COMPLETABLE → CLAIMED | 40/60/80/100점 충족 후 개별 또는 모두 받기 |
| 업적 | IN_PROGRESS → COMPLETABLE → CLAIMED | 각 독립 단계 목표 달성 후 보상 저장 성공 |
| 첫 탐험 업적 | IN_PROGRESS → COMPLETABLE | 첫 STANDARD 탐험 정산(결과 무관)에서 수령 자격 저장; 기존 미수령 첫 탈출 offer도 같은 자격으로 투영 |
| 첫 탐험 업적 | COMPLETABLE → CLAIMED | 개별 수령 또는 모두 받기로 고정 스킬석 `작열탄` 1개·메소 1,000·원정대 토큰 100개·즉시완료권(`promotion_speed_ticket_free`, 무료 출처) 1장(2026-10-10 추가, 이미 수령한 계정에 소급 지급 없음)과 수령 기록을 원자 저장. 성공 시 클라이언트가 튜토리얼 신호 `OBJECTIVE_CLAIMED:ACH_FIRST_NORMAL_ESCAPE` 발행 |
| 기존 첫 탈출 수령 기록 | CLAIMED 유지 | 과거 수령 증거와 새 업적을 같은 계정 1회 보상으로 해석, 재접속·새 요청에 중복 지급 없음 |
| 첫 탐험 업적(운영 초기화) | CLAIMED → 미달성 | 운영자 계정 초기화는 PROGRESS·CURRENCY·INVENTORY·ROSTER 범위를 모두 초기화할 때만 수령 기록·자격을 함께 지운다(2026-10-10; Maker 전용 `tutorialreset`은 같은 날 폐기) |
| 일일 초기화 | 지난 게임일 임무·점수 보상 → IN_PROGRESS | UTC 19:00(한국시간 04:00), 해당 도메인의 cycleReset.DAY가 지난 경우만 초기화. 다른 도메인의 오래된 marker는 현재 진행·수령 상태에 영향 없음. 로그인 또는 연속 접속 중 60초 주기 확인으로 새 게임일 출석 반영 |
| 업적 유지 | CLAIMED 유지 | 일일 초기화 및 재접속에도 평생 누적·수령 상태 유지 |

## 계정 작업 및 요청 복구 (2026-09-10)

계정 요청 경계는 로드 중(`RequestReady=false`) → 필수 안전 훅과 실행 가능한 로그인 훅 완료(`RequestReady=true`) → 계정 작업 점유(`OperationInProgress=true`) → 작업 종료 순서다. run-lock 저장 미확정은 Characters·ActiveRun·PendingJobs 보호와 해당 훅 보류로 제한한다. 같은 문자열의 저장이 확인되면 직렬 후처리가 미실행 훅만 재개하고, 그 뒤 자기 보호 범위를 해제한다. 완료·예외 훅의 메모리 진행표와 기존 미확정 거래는 플래그 OFF로 지우지 않는다. 일반 저장 복구는 로그인 훅을 건너뛰어 RequestReady를 켜지 않는다. 초기화 예약·필수 안전 훅 실패·소유자 소멸은 준비 상태를 열지 않는다. 접속 종료는 `Closing=true`로 신규 진입을 차단하고 진행 중 작업·저장을 배출한 뒤 최종 dirty 저장을 시도한다. 30초 대기 초과 또는 저장 실패를 성공으로 취급하지 않는다.

각인 변경은 원요청 고정 → 2초 하위 대기 팝업 숨김 → 10초 표시 대기 해제 → 원요청 metadata/정확한 계정 저장 확정 → 필요 시 같은 방문·장비의 최신 스냅샷 순서다. metadata와 확정 후 조회는 합계 최대 2회이며 혼돈 재추첨·선택 대체·상속 재전송은 없다. 화면 종료는 표시 세션만 닫고 미확정 경제 원요청을 보존한다. 확정 후 화면 조회 예산만 소진되면 기존 표시값과 읽기 전용 안내를 유지한다.

임무/업적은 기존 공통 요청 세션의 일치 응답 수용·유한 만료·조회 복구를 사용한다. 출정 조회/편성은 대기 → 2초 표시 해제 → 일치 응답 수용 또는10초 관찰 만료 → 최대2회 자동 조회 복구 순서다. 복구 OFF여도 표시 해제와 관찰 만료는 유지한다. 만료 후 비운 조회 ID의 늦은 응답은 `LOADING`을 복원하지 않는다. 응답 소비 예외에서도 미확정 원 명령 ID는 보존하고, 확정된 조회는 표시 실패 때문에 새 명령을 계속 막지 않는다. 복구 중 같은 변경 요청은 금지하며 변경 명령을 자동 재전송하지 않는다. 출정 조회는 현재 요청 ID와 개요/대원 범위 일치가 필수다. 화면 종료는 이전 표시 소유권을 무효화하며 서버 명령 취소를 뜻하지 않는다.

업적 일괄 수령은 항목 검증/보상 적용 → 실패 항목만 복원 → 성공 항목 집합 단일 저장 순서다. 최종 저장 실패 시 묶음 전체를 복원하고 수령 0건을 응답한다. 성공 시 성공분을 확정하며 실패분은 재시도할 수 있다.

## 탐험 기동력 효과 수명 (2026-09-10)

AI 라이벌은 `ACTIVE + lastCombatDefeat.routed != true + 회복 목표 미달 대원 존재`에서 회복 우선 행동으로 전환합니다. 이전 목표와 기능 대기를 취소하고 알려진 적·패배 지점에서 벗어나 현재 위치가 아닌 휴식/포트 노드로 이동합니다(이미 휴식 노드 위면 한 칸 나갔다 재진입). 휴식 노드 진입이 HP를 회복하며(2026-10-24, `WAIT` 회복은 야영 폐지로 없음), 갈 수 있는 휴식 노드가 없으면 원래 전략으로 넘어갑니다. 회복 이동은 휴식 진입 회복 외의 도착 기능을 자동 실행하지 않습니다. 각 대원의 HP가 `min(CAMP_TARGET_HP_PERCENT, 해당 대원의 부상 회복 상한)`(현재 정상 95%·경상 80%·중상 50%) 이상이면 원래 전략으로 돌아가며 이후 HP가 다시 낮아지면 같은 패배 기록을 근거로 회복을 다시 우선합니다. 조우 중 유효한 후퇴가 있으면 `RETREAT`, 없으면 기존 조우 점수 판정을 사용합니다. 중상·폐쇄 임박·보급 고갈에 따른 긴급 탈출과 종결 상태가 우선하며 플레이어 소대에는 적용하지 않습니다. 조우 상황 조회(`BuildEncounterSituation` → `GetForcedShelterTarget`)는 패배 회복 행동 선택을 호출하지 않는다. 행동 선택(`GetForcedSurvivalTarget`)만 긴급 생존 판정 이후 패배 회복을 평가하므로 pending SQUAD 조우에서도 순환 호출 없이 종료한다(2026-10-03).

`MOBILITY_FLAT` 성공 적용 → 파티별 `mobilityEffects` 활성화 → 현재 기동력 재계산 및 증감 기록. `count > 0`이면 `expiresTick = elapsedTicks + count`로 저장하고 해당 마지막 틱의 행동 게이지 충전 후 제거한다. 동결·전투 중에도 던전 전역 틱이 진행하면 수명은 줄어든다. `count = 0`은 탐험 종료까지 유지하며 다음 Run에는 이월하지 않는다. 효과가 만료되면 남은 효과를 합산하여 재계산하고 실제 기동력 감소만 HUD에 전달한다.

### 차원 침략 상태

`invasionActive=false → true`는 런당 초반 1회 판정입니다(현재 `INVASION_CHANCE_BP=0`, 설계값 500=5%). 일반 보스는 처치 처리 없이 철수하고 `centralGateOpen=true`가 됩니다. 중앙 게이트는 처치·침략 철수 어느 쪽으로 열렸든 1회용입니다(2026-10-19): `USE_CENTRAL_GATE` 성공 시 `centralGateUsed=false/없음 → true`가 되고, 이후 요청은 `CENTRAL_GATE_USED`로 거절합니다. `centralGateOpen`은 개방 기록으로 그대로 남습니다. 진행 중 MAIN 공유 전투는 `EXPIRED`, END는 `CANCELLED/INVASION`으로 종료하며 확정 보상·영수증은 보존합니다. `erodedNodes[nodeId]=침식틱`은 해제되지 않고 `invasionNextSpreadTick`마다 자연 확산 1칸을 처리합니다(간격 40틱). 소환·이동 노드는 즉시 침식하며 휴식 포트는 기존 개방 시각을 유지합니다. 차원 보스는 `active → ENGAGED → DEFEATED/FAILED`로 전이하고, DEFEATED여도 invasionActive와 확산은 유지됩니다. 침식 노드의 일반·긴급·게이트 탈출 명령은 INVASION_ESCAPE_BLOCKED로 거절합니다. 해당 지점에서 실패로 종료되면 invasionCargoLost=true, retainedRewardBp=0을 고정합니다. 창고 교환 도메인은 파편 부족 시 무변경, 성공 시 100:1 변경과 operation receipt를 함께 처리하며 재요청은 무변경 성공입니다. 교환 요청은 Character bridge의 소유권·rate 정책을 거치고, 저장 실패 시 두 잔액과 receipt를 함께 복구합니다. 중복 요청은 자원을 다시 차감하지 않고 현재 dataVersion으로 응답합니다. 신규 Run의 차원 보스 경험치는 공유 영수증의 자격 파티에 적립합니다. 막타 소대 ID는 조건이 아닙니다. 결정은 총 1개를 최대잔여법으로 나누고, 이미 진행 중인 침식은 처치 후에도 계속됩니다.

수동 게이지 대기·시뮬레이션 중 차원 침략자 보스와 교전하면 `HasPendingPlayerBattle`이 공유 `pendingSharedBoss`와 구형 `pendingNodeBattle`을 모두 확인하여 `REPLAY` 정지점을 우선합니다. 전투 준비 중에는 대기 중 이동을 실행하거나 추가 틱을 진행하지 않습니다.

공유 교전 종료: `runtime.terminal → 참가/패배/보상 확정 → END 전달 → ACK_BATTLE_REPLAY` 순서입니다. 확정 실패 중에는 END·종료 플래그·해당 cue 커서가 대기하며 같은 처리를 재시도합니다. 후퇴로 `bossEngaged=false`가 된 플레이어는 다른 소대의 교전에 묶이지 않습니다. ACK는 확정된 후퇴 노드를 게시하고, 강제퇴각·던전 폐쇄라면 공용 종료 판정으로 `ACTIVE_WAITING_INPUT → FINISHED_UNCLAIMED → 기존 정산`을 연결합니다. 중복 ACK는 보상·부상·버전을 다시 적용하지 않습니다. 배회 재교전은 현재 위치만 갱신하고 같은 보스의 HP·기여도·영수증을 유지하며 이동 해제가 DEFEATED를 덮어쓰지 않습니다.

`ExecuteTransition`은 JOIN·DETACH·ROUND_END·SETTLE·FORFEIT의 HP 반영 이전 RAM 그래프를 보관합니다. 실패 반환·예외·잘못된 결과는 원본 참조를 유지한 복원 후 실패로 반환합니다. 라운드 종료 실패는 `roundEndPending`, 처치 확정 실패는 `settlementPending`으로 기존 권위 진행에서 재시도하며 재화·영수증·처치 상태가 일부만 남은 결과를 완료로 전달하지 않습니다. 마지막 이탈의 중첩 종료 실패는 이탈 전체를 복원하고, `ForfeitBossContributionOnExit`는 `TryForfeitParty` 실패를 권리 포기·퇴장 성공으로 소비하지 않습니다. 저장 키·스키마·DB 호출·저장 주기는 추가하지 않습니다.

탈진·던전 폐쇄의 강제퇴장 실패도 명령/환경/던전 틱으로 반환합니다. 실패한 명령은 작업 복사본을 게시하지 않으며, 폐쇄의 두 번째 소대 처리 실패는 기존 권위 시계 경계가 앞선 소대·HP·장부를 함께 복원합니다. 실패를 `TIMEOUT`·`SETTLEMENT` 성공으로 소비하거나 폐쇄 완료 로그를 먼저 남기지 않습니다.

지속 공유 전이 실패: `LIVE 대기 → 3회 서버 실패 관측 또는 3초 클라이언트 무진행 → 지도 복구 선택 → RETRY_SHARED_BOSS / 기존 확인 ABANDON_RUN`입니다. 준비 완료 후 정상 무연출 전투의 증가하는 동일 서버 틱은 전투 시간 1초 간격으로 무응답 시계를 초기화하며, 중복/역행/다른 전투 신호와 준비 미완료는 감시를 늦추지 않습니다. 진행 신호는 재생 cursor·완료·보상을 변경하지 않습니다. 복구 중 pendingBattle·HP·화물·영수증은 보존하고 ACK/일반 이동은 허용하지 않습니다. 다시 시도는 같은 전투와 보관 재생을 사용하며 성공한 종료 또는 이미 확정된 보관 END만 정상 ACK로 이어집니다. 포기 확인은 기존 탐험 결과 포기/UoW 경로로 기지 진행을 엽니다. 정지 중 delta/debt를 무한 축적하지 않으며 복구 상태는 컴포넌트/클라이언트 RAM에만 둡니다. 사용자 pause와 다른 전투의 늦은 응답은 복구/완료 판정에 섞지 않습니다.

`ManualExplorationRequestPollSupportLogic.SupportPoll`의 고아 입력 잠금 복구는 공유 보스 복구 선택·미확인 전투 재생(`pendingBattleId`)·화면 전환 중의 의도된 잠금을 해제하지 않는다. 일반 IDLE 지도에서 조건이 모두 해제된 잠금만 복구하며, 인벤토리 버튼이 실제 활성화된 경우에만 `INTERACTION_LOCK_RECOVERED`를 남긴다.

LIVE 전송은 같은 식별자의 RAM 리플레이 기록 갱신 후 수행합니다. 화면 이탈 중 소비된 END도 같은 접속 세션의 재진입 BEGIN에서 복구되며 확정 승리 요약을 예약합니다. 다른 소대의 다음 라운드가 시작되면 이탈한 소대의 이전 combat ID에 대응하는 END까지 전달하고 새 라운드의 cue·victory는 전달하지 않습니다.

이미 출현한 차원 보스의 게이지 이동에서 전투·후속 보상 처리 오류가 반환되면 `StepDimensionalBoss`는 `ok=false`·원래 오류 코드·`SIMULATION_ERROR`를 반환합니다. `SupportAdvanceDimensionalBossStep → AdvanceUntilStop`은 오류 코드를 그대로 전달하고 후속 행동을 중단합니다. 정상 NPC 패배의 `SETTLEMENT`는 플레이어 탐험 전체의 종료로 승격하지 않습니다.

최초 소환 충돌 오류는 `DimensionalInvasionDomainLogic.Advance`의 실패 결과로 반환합니다. 전역 틱·게이지 준비·행동 선택자는 오류 코드를 유지하며 정상 배우나 대기 완료로 반환하지 않습니다. 명령 후 `UpdateEnvironment`도 실패를 전달하여 `ApplyCommand`의 복사본 게시를 차단하고, 자동 `SimulateFrozenSnapshotStep`·live `Advance`는 실패한 단계를 완료 처리하지 않습니다. 정상 소환·NPC 패배·수동 `REPLAY` 전이는 유지합니다.

발동 조건을 만족했지만 보스 풀 또는 소환 노드가 없으면 `INVASION_SPAWN_DATA_MISSING`으로 중단하고 `invasionActive`·보스 객체·침식 상태를 새로 만들지 않습니다. 동결된 던전 참조에 대응하는 콘텐츠가 없는 경우도 성공한 무동작으로 처리하지 않습니다.

## 각인 계승·개척 무기 수령 (2026-09-14)

| 상태 | 입력/결과 | 다음 상태 |
|---|---|---|
| 계승 미리보기 | 대상 선택 | 미리보기, 확인 해제 |
| 계승 미리보기 | 첫 확인 | 원본 소모 최종 확인 |
| 최종 확인 | 두 번째 확인 | InheritEngraving PENDING (기존 화면 요청 세션) |
| PENDING | 성공 | 새 Inventory 스냅샷·대상 선택 |
| PENDING | 비용 부족/저장 실패 | 장비·메소 보존, 오류 안내 |
| 패키지 미구매 | 판매 활성 시 유료 차원결정 결제·구매 기록 저장 성공 | 유료분 차감 + 무기 미수령 권한(현재 판매 중지) |
| 무기 미수령 | 선택 후 두 번 확인 | ClaimStarterWeapon 대기 |
| 수령 대기 | 창고 부족 등 확정 거절 | 미수령 권한 유지 |
| 수령 대기 | 저장 결과 불명 | 원 선택·요청 ID 유지, 결과 조회/저장 proof로만 확인, 신규 수령 요청 없음 |
| 수령 대기 | 저장 성공 | 무기 1개 지급 + 영구 수령 완료 |
| 수령 완료 | 동일 선택 재요청 | 추가 지급 없이 성공 |
| 수령 대기 | 2초/10초 무응답 | 2초 비차단·10초 표시 해제. 원 요청 결과 조회 후 현재 방문의 상점 읽기만 실행(선택적 조회 총 2회 상한), 다른 방문의 늦은 보상 표시 없음 |

### 차원 침략 테스트 예약

| 현재 상태 | 입력 | 결과 |
|---|---|---|
| 미예약/예약 | Maker `invasion` | Resources에 다음 탐험 1회 예약 저장(누적 없음) |
| 예약 | 수동/자동 출발 성공 | 예약 소모 + 해당 탐험 첫 틱 강제 침략 |
| 예약 | 출발 실패/중복 요청 | 예약 유지 |
| 소모 후 | 다음 출발 | 기본 침략 확률 적용 |

### 치료소·스카우트 시설 분리 (2026-09-14)

시설 관리 탭은 치료소로 대체한다. 치료소는 5개 고정 슬롯을 제공하며 슬롯 아래 치료할 대원 선택 → 대원 목록 → 빈 슬롯 수까지 다중 선택 → 무료 등록·치료 시간 확인 → 확인 순서로 중상 치료를 등록하고, 선택 대원을 빈 슬롯 순서대로 하나씩 요청해 배정한다. 슬롯별 치료 상태·남은 시간·완료 수령·취소를 제공하며 서버도 동시 5명과 중복 대원·슬롯 점유를 검증한다. 스카우트 확률·잠재력 구간·성장 선호는 스카우트 탭에 표시한다. 스카우트·치료소 각각 우측 하단 업그레이드 버튼을 제공하고 팝업에서 레벨과 보유/필요 재료 및 시설 포인트(Lv5→6부터)를 확인한 뒤 강화한다. 하급·중급·상급 광석은 창고 > 재료에 표시한다. 마나석 3종은 탐험 정산 시 메소로 환산하므로 창고에 표시하지 않으며, 기존 지갑 보유량은 로드 마이그레이션에서 보상 없이 0으로 정리한다. 승급은 1~4차 각각 3·6·9·12시간 대기하며(승급 중 대원은 정비·탐험대원 선택 화면에 '승급중'으로 표시), 승급을 시작하면 완료 수령 전까지 취소할 수 없으며 소모 재화는 환불하지 않는다. 시간가속기(원정대 토큰 상점 2,000토큰, 차원결정 상점 2개) 1개로 진행 중인 승급 또는 스카우트 1건을 즉시 완료한다. 시설 화면의 교관 해제는 제거한다. 승급 인장·초월 핵은 신규 지급·천장 보정·시설 표시를 폐지하고 과거 저장 필드만 호환용으로 보존한다. 승급은 메소와 던전 파밍 재료(MAT_*_ESSENCE 계열)를 사용한다.

### 치료 슬롯 및 시설 팝업 전이

| 현재 상태 | 입력·조건 | 결과 |
|---|---|---|
| LIFECYCLE 빈 슬롯 있음 | 치료할 대원 선택 또는 빈 슬롯 | 같은 화면 내부 FacilityDialog SELECT, 경상·중상 대원만 아바타 5열 스크롤 그리드 표시(경상은 자연 회복 안내, 중상만 빈 슬롯 수까지 다중 선택) |
| SELECT | 중상 대원 선택·무료 등록 확인 | 요청 전송 전에 선택창을 즉시 닫고 치료소 화면에서 순차 배정 대기. 빈 슬롯에 짝지어 한 명씩 요청하고, 서버 검증·비용 차감 없이 슬롯 저장 후 RUNNING. 성공 시 다음 대원 요청, 실패 시 남은 배정 중단·상태 문구 표시 |
| 치료 등록 대기 | 응답 유실·자동 조회 한도 도달 | 선택창을 다시 열지 않음. 새 배정은 잠그고 치료소 `같은 요청 재확인` 버튼으로 원래 요청 ID만 재시도 |
| RUNNING | 완료 시각 도달 후 조회 갱신 | READY, 수령 전까지 슬롯 점유 |
| RUNNING | 메소 즉시완료 확인 | 서버 견적 차감·치료 수령을 같은 UoW로 확정, CLAIMED·슬롯 해제. 이미 자연 완료되었으면 무료 |
| READY | 해당 슬롯 완료 수령 | 부상 회복·CLAIMED, 슬롯 해제 |
| RUNNING/READY | 취소 확인·서버 성공 | CANCELLED, 규칙에 따른 환불·슬롯 해제 |
| SCOUT/LIFECYCLE | 업그레이드 | 같은 화면 내부 UPGRADE → 일치하는 성공 응답 → 상단 펼침·레벨 릴 → 자동 마감. 실패는 비용 안내로 복귀 |
| SELECT/UPGRADE/CANCEL | X·바깥 클릭·ESC | 내부 팝업만 닫음; 새로운 변경 요청 없음 |
| SCOUT | 성장 선호 변경 | 기존 RequestSetScoutPreference로 서버 검증·응답 반영 |

Maker 침략 예약은 `미예약 → invasion → Resources.nextExplorationInvasion=true → 다음 출발 성공 → false`다. 출발한 탐험의 `environment.testForceInvasion=true`가 첫 진행 틱 침략을 보장한다. 반복 명령은 예약 1회를 유지하고, 출발 실패는 트랜잭션 복원으로 예약을 보존한다. 일반 플레이의 현재 발생률은 0%이며 설계값은 탐험당 5%다.

## 확정 전투 재생 및 live 자동 탐험

| 현재 상태 | 요청/사건 | 결과 |
|---|---|---|
| Stage3 수동 전투 실행 | 서버 계산 및 메모리 반영 성공 | 피해·가방·pendingBattle·replay를 현재 Player Entity RAM에 함께 반영 후 재생. 일반 진행 저장 0. terminal 정산만 durable 경계 사용 |
| legacy 수동 미확인 전투 | 일반 재접속 | 저장된 같은 battleId와 기록을 처음부터 재생 |
| Stage3 ACTIVE 탐험 | 접속 종료 / 새 Player Entity 로그인 | terminal이면 exact settlement draft를 먼저 보존·정산하고, 그 외 ACTIVE는 미정산 보상 0·입장비 미환불로 작은 헤더/잠금을 정리. 같은 판 진행은 복원하지 않음 |
| Stage3 로그인 정산 | 원 draft 일시 읽기 실패 / 정산 쓰기 UNKNOWN | 해당 run/job와 물리 의존 영역 보호·hook deferred → 독립 로그인/플레이 계속 → 기존 recovery tick으로 같은 draft/거래만 재확인 → 확정된 후속 처리 후 보호 해제. 부재·형식 오류·식별자 교체는 보호 유지이며 포기·신규 보상으로 우회하지 않음 |
| 수동 미확인 전투 | 다른 행동·정산·취소 | BATTLE_REPLAY_PENDING, 상태 유지 |
| 미확인 전투 | ACK_BATTLE_REPLAY / AUTO_ACK_REPLAY | 일치 ID만 확인 처리, 피해·보상 재적용 없음 |
| `LIVE_V1` 수동 전투 진행 중 (`manual.liveCombat`, 결과 미확정) | ACK_BATTLE_REPLAY / 다른 행동 | BATTLE_REPLAY_PENDING, 상태 유지. 서버 프레임이 승패를 정하면 분리 사본에서 결과 적용 후 RAM Run 교체 → END·보상 요약 송신 → ACK가 `liveCombat`을 지우고 후속(라이벌 후퇴·패주) 반환. 클라 준비 신호가 없어도 5초 뒤 서버 시계 시작 |
| RUNNING 자동 작업 | AUTO_STEP | 서버 메모리의 다음 행동·가방·버전·공개 노드 연출을 함께 반영. 미확인 전투가 있으면 대기. 정상 도착 이동 → 활동 선택지(2초) → 이벤트 결과(최소 3초) 순으로 감상. 패배 후 후퇴·이벤트 강제 이동을 전투·이벤트보다 먼저 걷기 연출로 보여주지 않음 |
| Stage3 자동 STEP | NPC 행동 | 기존 틱·게이지 순서로 즉시 연속 처리. 플레이어 행동·표시 경계·미확인 전투·종료 또는 최대 64회에서 응답; 내 행동만 1.25초 대기(보스 합류 도착은 대기 없이 같은 배치에서 replay까지 진행. 단, 합류 대기 중 다른 소대가 그 보스에서 패배·합류하거나 라운드가 끝나면 그 자리에서 응답하고 한 걸음 간격 뒤 합류) |
| Stage3 자동 STEP 실행 중 | 실패 반환·비정상 결과·Lua 예외 | 이전 job/session·버전·다음 실행 시각으로 RAM 복원 후 실패 반환. 진행 저장·성공 정산으로 대체하지 않음 |
| 자동 탐험 완료 | SHOW_AUTO_SETTLEMENT | 확정 cargo로 공용 REWARD_SUMMARY 결산 연출 → 확인 → 기존 리그 흐름·job ACK·성장 큐. 별도 자동 완료 요약 없음. ACK 오류는 확인만 재시도하며 보상 연출을 재생하지 않음 |
| 자동 도착 보류 | ARRIVAL_WINDOW | 전략 여부와 관계없이 공통 도착 처리. RANDOM은 도착 추첨, 휴식은 쿨타임·횟수 제한 없이 매 진입 정비. 같은 도착 중복 회복 방지. 다른 노드의 쿨타임·점유 통과 및 완료·거절 기준은 유지 |
| 자동 식량 고갈 안내 | 실제 표시 후 3초 | 정보 안내만 자동 닫힘. 보상 수령·선택 확인에는 자동 닫힘 적용 안 함 |
| 자동 조우 후 보존된 도착 | 상대 이동·종료·소실 / 라이벌 전투 완료 | 수동 공통 도착과 이벤트·채집·전투 후속 처리로 연결. 선택지 없는 SQUAD_ENCOUNTER 보류는 ARRIVAL_WINDOW로 정규화하여 WAIT 고착 방지 |
| 만료·거절된 동맹 상대와 재조우 | AI 선택 / 수동 COOPERATE 제출 | AI는 불가능한 협력을 후보에서 제외. 수동은 성공 해산 없이 다른 선택을 기다림. 이전 동맹 이력 보존 |
| 한쪽이 이미 다른 소대와 `ACTIVE` 동맹인 조우 | 조우 준비 / COOPERATE 제출 / AI 선택 / 경쟁 소대 충돌 | 협력 버튼 숨김(`cooperationAvailable=false`), 수동 명령은 다른 선택을 기다림, AI 후보 제외, 충돌 협력은 물러나기로 처리 |
| 자동탐험 플레이어 소대의 조우 | AI 선택 | 협력 검증 전이라 협력을 고르지 않음(`IsAiCooperationOpen`). 실시간 자동 선택창에 협력 버튼 없음 |
| 규칙 이전 다중 동맹에서 아직 `ACTIVE`인 첫 동맹 상대와 같은 노드 | 이동·대기 후 조우 검사 | `AreAllied`가 쌍 기록으로 우호 판정 → 조우를 열지 않음. 만료 시 그 동맹을 표시 중인 소대 ID만 비움 |
| 자동 조우 선택 대기 | 공통 접근 완료 + 선택지 2초 표시 | 수동 조우 UI의 선택지는 표시하되 입력 비활성. 다음 AUTO_STEP에서 공통 명령 경로로 AI 선택; 새 행동 턴·게이지 소비 없음. 숨겨진 화면은 표시 시간과 다음 STEP을 대기 |
| 자동 채집 감상 | GATHER | 공통 접근 → 함정 동작 → 공통 채집 전환 → 채집 동작. 함정 뒤 접근·주의 표시를 반복하지 않음. 전투로 중단된 잔여 입력도 새 행동 턴 없이 완료 |
| 자동 전리품 감상 | REWARD_OPENING → REWARD | 공통 전리품 화면의 실제 소유권을 기다린 뒤 표시 중 3초 후 기존 Confirm → RESUME_MANUAL. 숨겨진 화면은 카운트다운 대기. 완료 전 후속 STEP·재생·전환·결산 대기 |
| 자동 전투 감상 | START_MANUAL_REPLAY → 공통 재생 종료 | 전리품 요약·패배 안내를 수동 공통 handoff에 준비. 전환 예약으로 버전 변경 시 요약만 갱신하며 재생 반복 없음. 패배 안내 종료 뒤 ACK |
| 자동 후퇴 손실 | OUTCOME | 공통 손실 안내가 끝날 때까지 다음 STEP·전환 대기. 다른 활동 뒤에도 이전 actionId 전리품을 다시 표시하지 않음 |
| 자동 이벤트·채집 감상 | 프롬프트 → 선택/단계 완료 | 선택 전 표시 사본 → 이벤트 결과/단계별 파티 상태 반영. 전투 이후 HP를 프롬프트에 선반영하지 않음 |
| 자동 조우 결정 수신 | ENCOUNTER_CHOICE | 기존 선택 버튼에 1초 선택 표시 후 확정 결과 적용. 대기 중 STEP·ACK 추가 전송 없음 |
| 공통 조우 접근 연출 | 화면 숨김 / 복귀 | 타이머 유지·경과 일시정지 / 같은 장면 재개. 미완료 키의 타이머 유실 시 재구성 |
| 자동 조우 접근 대기 | 완료 신호 시간 초과 | 기존 최대 3회 AUTO_LOAD 복구와 수동 전환 경로 사용. 새 출정·DB 진행 저장 없음 |
| 자동 전리품 진입 | REWARD_OPENING 시간 초과 | 보류 결과 해제·지도 소유권 복구·자동 진행 정지. 명시적 수동 전환으로 같은 run 재조회 가능 |
| Stage3 변경된 진행 | 30초 타이머 / 다른 계정 업무 저장 | Ephemeral 진행 본문을 포함하지 않음. ActiveRun/PendingJobs 작은 헤더가 dirty가 아니면 탐험 관련 write 0 |
| legacy/J2 변경된 진행 | 30초 타이머 / 다른 계정 업무 저장 | 기존 checkpoint 선저장 → owner 참조 확인 → 이전 참조 차집합 정리 |
| Stage3 탐험 중 | 서버 메모리 소실 후 재접속 | 진행 복구·재시뮬레이션 금지. ACTIVE 표식은 0보상·미환불 종료; durable terminal/settlement만 정산 복구 |
| legacy/J2 탐험 중 | 서버 비정상 종료 | 마지막 성공 체크포인트의 같은 던전·난수 상태로 복원 |
| RUNNING 일반 자동 작업 | 마지막 허용 step 완료 또는 이미 단계 상한에 도달한 저장본의 AUTO_STEP | 추가 시뮬레이션 없이 finished를 확정. 남은 replay는 모두 확인하며, checkpoint·owner commit 성공 후 미확인 전투가 없을 때만 CLAIMABLE. hard/no-progress 실패는 종료 성공으로 바꾸지 않음 |
| 미정산 구버전 live 작업 | AUTO_LOAD / 첫 명령 | 저장된 획득 근거와 가방 영수증으로 미뤄진 아이템 보충, 저장 실패 시 원본 유지. 저장 성공 뒤 같은 가방 공개, 과거 확정 약탈 계획 재작성 없음 |
| Stage3 RUNNING 자동 작업 | AUTO_TAKEOVER | 다른 수동 Run이 없으면 같은 접속 RAM에 전환 의사 예약. 미확인 전투가 있으면 ACK까지 대기하되 예약 자체 저장 0 |
| Stage3 자동→수동 인계 | ACK 후 미종료 + commit 성공 | current RAM → detached manual draft → PendingJobs 작은 auto 헤더 제거 + ActiveRun 작은 manual 헤더 + Characters 제한을 1 원자 경계로 확정 → 성공 후 RAM publish. 전체 session write 0 |
| Stage3 자동→수동 인계 응답 유실 | 같은 접속 재요청/AUTO_LOAD | 이미 commit된 ActiveRun과 같은 Entity RAM으로 중복 지급·재차감 없이 응답. 재접속 후 takeover/resume은 지원하지 않음 |
| Stage3 RUNNING 자동 작업 | 화면 이탈 | 같은 서버 접속이 유지되는 동안 현재 RAM에서 대기 |
| Stage3 RUNNING 자동 작업 | 접속 종료 | UserLeaveEvent terminal fence 후 ACTIVE는 0보상·미환불 종료. progress checkpoint 저장 없음 |
| 탐험 종료·모든 전투 확인 | ClaimAuto | 저장된 가방에 수동과 같은 보존율 적용·계정 지급, 전투 재시뮬레이션·아이템 재추첨 없음 |
| 종료된 자동 탐험·전환 예약 | 마지막 전투 ACK | 수동 Run을 새로 만들지 않고 CLAIMABLE 정산으로 진행 |
| 자동 UI 요청 대기 | 수동 전환 클릭 | DeferredTakeover 보존, 현재 요청 종료 후 전송 |
| 자동 요청 실패·시간 초과 | 복구 예약 | 다음 STEP 정지, 완료 재생 ACK 보존, 2/4/8초 뒤 최대 3회 AUTO_LOAD |
| 자동 오류로 지도 진행 정지 | 닫기 / 수동 전환 클릭 | 기존 원정 선택 화면으로 나가기 / 같은 run 복구 재시도. 재조회가 계속 실패해도 닫기 유지 |
| 자동 복구 조회 성공 | 같은 pendingBattleId | 이미 재생을 마쳤으면 ACK 재전송. 조회 성공만으로 재시도 횟수를 초기화하지 않음 |
| 자동 복구 한도 소진 | 추가 실패 | 오류 표시 후 대기. 예약된 전환도 버튼을 다시 누를 수 있으며, 명시적 클릭으로 1초 뒤 같은 run의 AUTO_LOAD·ACK·전환 재시도. 새 출정·재차감 없음 |
| 수동 ACK 실패·BATTLE_REPLAY_PENDING | ManualRunDetail | 저장된 미확인 전투 우선 재생. 상세 조회 실패는 자동 반복하지 않음 |

Stage3 live 작업도 R1 탐험 진입 팝업의 CancelAuto 요청으로 종료할 수 있다. 2026-10-16부터 자동 진행 중 노드맵의 `탐험 포기` [예]도 같은 CancelAuto를 보낸다(`LiveAutoExplorationUILogic.RequestExit`, 요청 단계 `COMMAND:AUTO_EXIT`). 확인 팝업이 열린 순간부터 응답까지 자동 진행은 정지(HOLD)하며, 성공하면 본부(`OPEN_PRODUCT_HOME`)로, 거절이면 HOLD를 풀고 진행을 재개한다. 확인창·HOLD 중에도 통신 제한 시간은 흐른다. 앞선 AUTO_STEP 등의 응답이 유실되면 요청 소유권을 만료시킨 뒤 대기 중인 CancelAuto를 보낸다. CancelAuto 응답 자체가 유실되면 포기 전에 보관한 응답과 진행 중인 노드 연출의 보류 결과를 폐기하고 HOLD를 푼다. AUTO_LOAD가 성공하기 전에는 자동 STEP·ACK·수동 전환을 재개하지 않으며, 재조회 실패 시 기존 복구 횟수 제한을 유지한다. 이전 요청 ID의 지연 응답은 무시한다. 취소되는 작업이 리그 소대(`squad-league`)이고 진행 중인 리그 경기가 AUTO 모드면 `FacilityJobApplicationLogic.CancelAutoExploration`이 같은 UoW에 League 도메인을 넣고 `LeagueApplicationSupportLogic.ForfeitMatch("AUTO_EXIT")`로 기권 결산을 만든다(본부 R1 정리 경로 포함). 기권이 실패하면 작업 삭제까지 함께 롤백한다. 미정산 Ephemeral 작업은 작은 PendingJobs 헤더와 RAM을 정리해 소대 슬롯을 해제하고 시작 에너지는 환불하지 않는다. 별도 진행 checkpoint가 없으므로 checkpoint 삭제를 만들지 않는다. legacy live는 기존 checkpoint 정리를 유지하고, SETTLEMENT는 두 형식 모두 기존 정산 확인 경로로 종료한다.

### 창고 카드 준비·P/M 설명 표시 (2026-09-14)

분류 클릭 → `BeginCategoryChange`에서 양쪽 카드 내용 비활성화 → 선택 정리·분류 설정 → `StageHidden`으로 비활성 아이콘 채움 → 다음 프레임 이후 1번부터 순차 활성화. 새 클릭은 이전 클릭 순번과 채움 소유권을 무효화한다. 알파 복원·타이머 취소로는 대기 카드가 켜지지 않는다.

| 현재 상태 | 이벤트·조건 | 처리 | 결과 |
|---|---|---|---|
| 카드 준비 중 | 창고 진입(`OPEN_WAREHOUSE`)·분류 변경 | 목록 루트를 알파 0으로 숨기고 `UseScroll=false`로 입력 스크롤 잠금, reveal 예약 | 카드 준비 중 |
| 카드 준비 중 | 예약된 네이티브 스크롤이 첫 페이지에서 이탈 | 스크롤을 처음으로 복구하고 셀 매핑 준비 확인을 다시 시작 | 카드 준비 중 |
| 카드 준비 중 | 목록이 활성인 상태에서 그리드 구성(데이터 반영) | 채움 창을 열고 Refresh. 다음 프레임에 GridView가 넘기는 셀마다 내용물 채움을 대기열에 올리고 셀 MotionContent를 `CARD_FILL_IN` 시작 자세로 숨긴 뒤, 첫 페이지 전체가 Stage되고 같은 셀 매핑이 다음 프레임까지 유지되면 목록 루트 공개·스크롤 잠금 해제 후 1번부터 등장(빈 목록은 구성 직후 공개·잠금 해제). 셀은 알파 0인 템플릿에서 숨긴 채 복제되고 Stage 직전에만 기본 자세로 돌아옴 | 카드 채움 대기 |
| 카드 채움 대기 | 화면 교체 종료 뒤 매 프레임 | 칸 번호 순서(`Order`)로 `UI_PROGRESSIVE_FILL_CARDS_PER_FRAME`장씩 최신 DTO로 채우고 숨긴 채 등장 대기열에 넣음. 등장 대기열은 같은 순서로 `UI_PROGRESSIVE_REVEAL_STAGGER_SECONDS`(전체 `UI_PROGRESSIVE_REVEAL_MAX_SPAN_SECONDS` 이내)마다 한 장씩 `CARD_FILL_IN` 등장. `WaitFor` 대상이 꺼져 있으면 `UI_PROGRESSIVE_REVEAL_WAIT_SECONDS`까지 차례 대기. 재사용되어 다른 칸이 된 셀의 채움은 건너뜀 | 두 대기열이 비고 `UI_PROGRESSIVE_FILL_GRACE_SECONDS`가 지나면 창 닫힘(프레임당 최대 한 간격만 셈. 이후 셀은 즉시 채움) |
| 카드 준비·채움 중 | 분류 변경·화면 이탈·세션 종료 | 목록 루트를 먼저 숨긴 뒤 대기 채움 폐기(`UIProgressiveFillLogic:Cancel`), 네이티브 풀 전체의 모션 취소·카드 숨김. 새 등장 창은 스크롤을 1번으로 초기화 | 숨김/새 분류 준비 |
| P/M 설명 숨김 | 활성 무기 배지 마우스 진입 | 현재 언어 문구 실측, 여백 포함 크기 설정 | 설명 표시 |
| P/M 설명 표시 | 마우스 이탈 또는 장비 선택 변경 | 툴팁 비활성화 | 설명 숨김 |

카드 레벨은 가상화 셀 갱신 시 현재 장비 DTO로 갱신한다. 레벨 배지·정렬·툴팁 변경은 표시 상태이며 아이템 소유권이나 저장 구조를 변경하지 않는다.


### 대원 능력 별의 표시 상태

대원 관리·출전 선택·이적시장·영입 결과의 `AbilityRating`은 현재능력과 잠재력이 있는 대상 선택 시 표시하고, 빈 대상·불완전 데이터·영입 로딩 중에는 숨긴다. 대상 변경과 recycler 재바인딩은 다섯 별의 `Current`·`Potential` 채움 및 활성 여부를 모두 다시 설정한다. 별 1개=20의 공통 0~100 척도에서 1단위로 연속 채우며 금색=현재능력, 밝은 윤곽=잠재력, 짙은 실루엣 채움=잠재력 밖의 구간이다. `Unavailable`은 오른쪽 채움으로 잠재력 경계와 정확히 맞물리고, `Potential`의 회청색 윤곽은 밝은 배경에서도 구분된다. 잠재력 90이면 마지막 별의 오른쪽 반쪽만 어두운 실루엣이다. 별은 새로운 게임 상태나 입력 동작을 만들지 않으며 기존 상세 숫자를 유지한다. 승급차수 문구는 표시하지 않으며 `Lv.N`(1~50)이 차수를 함축한다.

### 정비 갤러리·대원 상세 (2026-09-15)

| 현재 상태 | 입력 | 처리 | 결과 |
|---|---|---|---|
| MANAGEMENT 갤러리 | OPEN_MEMBER_DETAIL | 선택 대원·탭 인수 적용 | MEMBER_DETAIL M |
| MANAGEMENT 대원 갤러리 | 진입·탭 전환·필터/정렬 변경 | 선택 정리 전에 이전 카드 숨김, 템플릿·풀 `MotionContent` 비활성화, 방문 세대 갱신·이전 로딩 폐기, 1번부터 새 GridView 갱신 | 카드 준비 중 |
| 대원 카드 준비 중 | 비동기 셀 전달 | 첫 페이지 전체 순번 배정과 다음 프레임의 동일 배정 확인 후 목록 가림 해제. 각 카드 내용은 비활성 상태로 채움 | 초상화 준비·순서 대기 |
| 대원 초상화 준비·순서 대기 | 현재 요청의 리소스 로딩 완료 | 현재 세대·셀 요청만 외형 적용, 다음 프레임 이후 1번부터 프레임당 최대 한 장 활성화. 로딩 실패는 이전 외형을 숨긴 빈 초상화로 진행 | 순차 공개 후 스크롤 허용 |
| 대원 카드 채움·공개 중 | 다른 탭·화면 이탈·세션 종료·셀 재사용 | 카드 먼저 비활성화, 이전 채움·등장 취소, 늦은 초상화 완료 무효화. 이전 순번의 OnClear는 새 셀 바인딩을 지우지 않음 | 숨김/새 목록 준비 |
| MANAGEMENT 캐릭터/교관 갤러리 | 세로 드래그 | 5열 GridView 스크롤, 셀 식별자 재연결 | 같은 목록 |
| MANAGEMENT 캐릭터/교관 갤러리 | 필터/정렬 변경 | 캐시 목록 재구성, 스크롤 시작점 복귀 | 같은 갤러리 |
| MEMBER_DETAIL | 개요/성장방침/기록 | 로컬 탭 갱신, L 이력 추가 없음 | 같은 M |
| MEMBER_DETAIL 커스텀 편집 | 탭/대원/닫기/하단 행동 | 저장 또는 되돌리기 전 입력 차단 | 편집 유지 |
| MEMBER_DETAIL | OPEN_APPEARANCE | 같은 대원의 서버 검증 외모 선택 초기화 | APPEARANCE L |
| APPEARANCE | 부위/좌우 페이지 | 최대 12개 후보 조회, 선택 외모는 유지 | 해당 부위 카드 페이지 |
| APPEARANCE | 후보 카드 | 인덱스 변경 후 서버 검증 미리보기 | 저장되지 않은 변경 후 외모 |
| APPEARANCE | 새 선택·초기화·화면 이탈 | 이전 미리보기 요청/로딩/settle serial 무효화 | 미리보기 준비 대기 |
| APPEARANCE | 저장·구매 후 변경 | 완료된 변경 후 미리보기와 선택 일치, 유료 대기 없음 | 외형·대원·요청 ID 고정, 편집 잠금 |
| APPEARANCE | 미리보기 8초 초과 | 이전 요청 무효화, 재불러오기 안내 | 변경 후 버튼으로 재요청 |
| APPEARANCE | 유료 요청 8초 초과 | 고정 거래 보존 | 같은 요청 재확인 활성화 |
| APPEARANCE | 같은 요청 재확인 | 동일 구매/적용 ID와 외형 재전송 | 유료 응답 대기 |
| APPEARANCE | 현재 방문의 일치하는 유료 응답 | 해당 거래만 종결, 다른/중복 응답 무시 | 성공 시 직전 방문, 실패 시 편집 재개 |
| APPEARANCE | 이전 방문의 유료 응답 | 거래 대기 종결·현재 입력 갱신, 자동 적용·선택 초기화·화면 이동 없음 | 새 방문 유지 |
| APPEARANCE | 대원 Snapshot 조회 실패·8초 초과 | 이전 대원과 유료·프리셋 편집 잠금, 오래된 요청 ID 무효화 | 대원 정보 재조회 활성화 |
| APPEARANCE | 대원 정보 재조회 | 새 읽기 요청 ID로 대상 대원 재조회 | 현재 요청의 성공 응답만 편집 활성화 |
| APPEARANCE | 프리셋 저장·확인 | 유료 확정 차단, 완료·실패·시간 초과 시 입력 재계산 | 편집 유지 |
| APPEARANCE | 로딩 중 소스 프리셋 revision 변경 | 이전 미리보기 무효화·새 revision으로 재검증 | 미리보기 준비 대기 |
| APPEARANCE | 기본·의상·장식 그룹/부위 선택 | 17개 항목 중 후보 페이지 변경, 미저장 외형 유지 | 같은 APPEARANCE 유지 |
| APPEARANCE | 피부·귀·장식 카드/헤어·눈동자 색 선택 | 서버 범위 검증 후 미리보기, 색상은 같은 스타일 변형 | 변경권 적용 전 원본 유지 |
| APPEARANCE | 프리셋 슬롯 선택 | 계정 공용 1~3 중 선택, 미리보기는 유지 | 선택한 슬롯 표시 |
| APPEARANCE | 프리셋 저장 | 표시 완료된 미리보기만 저장, 기존 슬롯은 덮어쓰기 확인·revision 검사 | Resources dirty, 기존 주기·퇴장 저장 |
| APPEARANCE | 프리셋 불러오기 | 로딩·현재 비교와 무관하게 실제 미저장 편집 교체 확인, 변경권 소모 없이 부위 복원 | 계속 편집 가능한 미리보기 |
| APPEARANCE | 거래 대기 중 변경 후 방문 복원 | 현재 방문·대원·선택으로 미리보기 대기 등록 | 거래 종결 후 같은 편집만 서버 검증 |
| APPEARANCE | 이전 방문 구매 완료 | 지갑 version이 더 오래되지 않으면 보유 수량 갱신, 자동 적용 없음 | 새 방문 유지·불필요한 재구매 방지 |
| APPEARANCE | PRESET_CHANGED | 슬롯 재불러오기 또는 초기화 안내 | 저장하지 않은 편집 유지 |
| APPEARANCE | 프리셋 확인창 ESC/취소 | 현재 미리보기·저장 슬롯 유지 | 확인창만 닫고 APPEARANCE 유지 |
| 소스 프리셋 미리보기 준비 | 저장 응답의 최신 소스 무효 | revision 변경·소스 누락·사용 불가 시 이전 로딩 취소·구매/적용 차단, 편집 값 유지 | 슬롯 재불러오기·초기화 안내 |
| 소스 슬롯 덮어쓰기 대기 | 저장 응답 시간 초과 | 소스 변경 여부 불확실, 이전 미리보기 준비 상태 무효화 | 서버 미리보기 재검증 후 확정 가능 |
| APPEARANCE | 지정 대원 조회 누락 | 대상 ID 유지, 다른 대원 선택·방문 초안 복원 금지 | 대원 없음 안내·편집 비활성 |
| 현재 모습 비교 | 완료 거래 재조회 | 다른 방문에서 복원된 편집 초안 유지, 저장 비교 외형만 갱신 | 현재 비교 유지·변경 후로 초안 확인 가능 |
| 외형 방문 복원 | 날개 후보 목록 변경 | wingCosmeticId로 새 위치 확인, 미보유 ID는 NONE | 같은 날개 또는 날개 없음 |
| 완료 거래 재조회 | 같은 방문의 복원 초안 | Snapshot 갱신 중 초안 유지, 완료 응답 후 미리보기 재개 | 복원 초안 편집 유지 |
| Snapshot 대기 | 같은 요청 ID의 오래된 대원 버전 | 응답 적용·대기 종결 금지 | 시간 초과 후 재조회 가능 |
| APPEARANCE | 구매/적용의 일시적 거절 | 원래 거래 ID·외형 유지, 새 차감 요청 생성 금지 | 같은 요청 재확인 활성화 |
| 외형 거래 완료 | 같은 ID 재확인 | 저장 중 상태 제외 후 기존 영수증 확인, 이후 대원·프리셋 상태와 무관하게 재변경·차감 없음 | 완료 응답 |
| 대원 조회 대기 | 오래된 지갑 버전의 응답 | 대원 정보는 반영하되 더 최신 변경권·차원 결정 수량 유지 | 최신 지갑 표시 유지 |
| APPEARANCE | 현재와 같은 변경 후 외형 | 구매·변경권 적용 차단, 무료 프리셋 저장 허용 | 동일 외형 안내 |
| 소스 프리셋 미리보기 준비 | 자신의 소스 슬롯 덮어쓰기 완료 | 새 revision의 변경 후 미리보기 재검증, 현재 모습 비교는 유지 | 검증 완료 전 유료 확정 차단 |
| 프리셋 저장/대원 조회 대기 | 오래된 슬롯 목록 응답 | 최신 appearancePresetsVersion 보존, 지갑 version과 별도 비교 | 최신 슬롯 목록 유지 |
| APPEARANCE | 취소/완료 | 실제 직전 방문 복원 | 갤러리 또는 같은 대원·같은 상세 탭 |
| MEMBER_DETAIL | 뒤로가기 | 열린 확인 창 우선 닫기, 이후 L 방문 스택 복귀 | 이전 갤러리/진입 화면 |

### 계정 저장 소유권과 복구 (2026-09-20)

2026-10-19 표시 설정 보정 전이: `알려진 비경제 필드 오류 → 읽기 값 보정 + 원본 사본 준비 → 같은 원자 저장의 양쪽 ACK → 정상 로드`. 저장 실패/불완전 ACK에는 원본·사본·보정본의 확인 상태를 유지하며 성공으로 열지 않는다. 튜토리얼 안내 전이는 `원래 ID로 요청 → 2초 안내 숨김 → 10초 표시 대기 정리 → 원래 요청 결과 확인`이다. 무응답에는 mutation을 다시 보내지 않으며 같은 ID의 일시적 사전 거절만 총 3회 이내 재시도한다. 확정 전에는 다음 진행 저장을 대기시키고, 검증 거절에는 안내만 중지한다. 완료/수령 상태를 타임아웃으로 바꾸지 않고 늦은 확인이 화면을 강제로 열지 않는다.

2026-10-20 오류 전이: 최초 확인 → 영향 물리 영역만 WRITE_UNCONFIRMED + 전체 UI 차단 해제 → 서버 자동 확인 최대 3회차 → 확정 시 보호 해제 / 미확정은 다음 로드 대조. 잘못된 데이터는 재시도하지 않고 격리한다. 리그 저널 키는 이미 저장돼 있던 chest.grantOperationId를 사용한 opsjournal:<operationId>이며 계정 도메인 스키마/버전은 그대로다. 기존 DE_ACCOUNT_JOURNAL v1에 chestRecovery(거래·정산 ID·선택 슬롯)만 선택 필드로 추가한다. 새 로그인 훅은 새로 읽은 수령 상태·기존 지급 영수증과 이 저널을 대조하며 보상을 재계산/재지급하지 않는다. 반출된 저널이나 정리된 오래된 영수증 때문에 이미 선택한 상자를 다시 열지 않는다. 조회 실패를 미지급 증거로 취급하지 않으며, 모순된 영수증은 해당 물리 영역을 격리한다. 조회는 미확인 정산 상자가 있는 로그인에서만 1회이며 정상 계정의 quarantine 읽기를 추가하지 않는다.

계정은 `MSW 접속·엔티티 생성 → 로드·변환 검증 → RequestReady → UserLeaveEvent의 Closing·업무 drain·저장 ACK → 저장 gate 닫기` 순서다. 자체 세션 토큰·소유권 확보·해제 상태는 없다. 불확실한 쓰기는 현재 엔티티의 gate를 닫는다. 인스턴스 수명과 재접속은 [MSW 책임 경계](Operations/MSW_Responsibility_Boundary.md)에 맡기며 플랫폼 장애 재현을 필수 출시 게이트로 두지 않는다.

마이그레이션은 `원본 도메인·참조 읽기 → 별도 키 복사 → 원문 재조회 검증 → manifest 완료 → 검증된 계정 transaction` 순서다. 단계 실패는 계정 쓰기를 막는다. 복구 후보 생성은 즉시 재저장을 뜻하지 않으며 결제·공유 거래·우편과 대조한 복구 계획이 필요하다.

부상 전이(v3): 정상 → 패배 추첨 NONE/LIGHT/HEAVY, LIGHT → 패배 시 HEAVY, 패배 직전 HEAVY → 강제 리타이어. 던전 종료 정산에서 LIGHT → NONE. 진행 중 수동 탐험 포기·취소·접속 종료는 런에서 생긴 부상을 Characters에 적용하지 않고 ACTIVE → NONE으로 초기화하며, 출발 전 부상은 유지한다. 최종 전투의 FINISHED_UNCLAIMED도 pendingBattle이 남아 있으면 포기할 수 있으나 ACK가 끝난 최종 결과는 정상 정산한다. 중상 치료는 무료 RUNNING → 현실 시간 경과 READY → 수령 CLAIMED/NONE 또는 메소 즉시완료 CLAIMED/NONE. 은퇴 시작은 예약 은퇴 인원을 제외하고 3명 초과일 때만 허용하며, 은퇴 수령·방출의 실제 제거 시점에도 최소 3명을 검증한다.

### 진단 상세·경제 증거 연결 (2026-09-20)

문의 format 3는 오류 코드, 요청/업무 ID, 처리 단계·시간, 화면/일부 탭, 빌드·콘텐츠·밸런스 버전을 통합 동의 후 자동 첨부한다. 2시간/500묶음의 수집 범위와 통합 동의 opt-in을 유지하며 보유한 모든 묶음을 분할 전송·저장한다. 개별 요청 기록은 합치지 않으며 TIMEOUT 이후의 성공도 LATE_RESPONSE로 보존한다. 운영 조회의 선택 입력에 구매 ID 또는 `ref:요청ID`/`ref:업무ID`를 사용할 수 있다. RunHistory를 포함한 9개 도메인을 읽되 게임 상태 변경은 하지 않는다.

Resources의 선택 필드 `supportReceipts`는 상점/우편의 당시 처리 요약(최대 20건, JSON 3,500바이트)을 기존 저장에 동봉한다. 계정 마이그레이션·기본값 생성·별도 저장 호출은 추가하지 않는다. 누락된 과거 기록은 재구성하지 않는다. 이 보조 필드는 지급/중복 방지 판정에 사용하지 않는다. 저장 실패 시 기존 UoW와 함께 롤백된다. 상세 계약과 빌드 ID 생성 절차는 문의 운영 문서의 format 3 절을 따른다.


### 2026-09-20 결산 문의 근거 연결

`ExplorationSettlementServiceLogic.RecordClaimEvidence`는 기존 RunHistory 행에 최초 수령 요청 ID와
`claimEvidenceVersion=1`/`claimState=COMPLETE`를 보상과 동일 UoW로 저장한다. 실패 시 함께 복원되며 중복 요청은 갱신하지 않는다.
신규 이력은 실행에 존재하는 시드·던전·규칙/콘텐츠/밸런스 버전과 자동 탐험 아카이브 참조/만료 시각도 보관한다.
모두 선택 필드이며 schemaVersion·코덱 ID·보관 한도를 변경하지 않는다. 과거 이력의 누락값을 추정하지 않는다.
운영 조회 reportVersion 3은 중첩 결산 ID, 중단 단계, 당시 보상 항목과 재현 자료 참조를 읽기 전용으로 표시한다.
예정 cargo는 지급 증명이 아니며 완료/중단/단순 보관 기록을 구별한다. 재현 본문 로드·자동 보상·추가 저장 호출은 없다.


### 문의 CASE 내보내기 (2026-09-21)

운영 문의함의 **이 문의 로그 다운로드**는 공식 HttpService와 기존 LiveOps HTTPS 설정으로 Oracle 수집기의 `/ingest`에 전송한다. 수집기는 분석 자료와 분리된 `support.sqlite`에 export ID 단위로 원자 저장하며 동일 재시도는 멱등 처리하고 충돌은 거절한다. `tools/msw/liveops/StartSupportExports.cmd`가 인증된 목록·파일 API에서 새 자료를 내려받아 루트 `SupportExports/MAKER/` 또는 `SupportExports/PUBLISHED/`에 원본 JSON과 HTML을 저장한다. ID를 비우면 접수 당시 자료만 사용하고, 입력하면 기존 현재 계정/관련 기록 심화 조회를 사용한다. 최대 1,200,000바이트이며 길이·체크섬·SHA-256·스키마 검증 전에는 저장 완료나 PC 커서를 전진시키지 않는다. 수동 내보내기 UI의 STORED는 Oracle 커밋 및 선택 문의의 5분 유효 링크 발급 완료다. 자동 보관의 archive.state=STORED는 외부 원자 저장 ACK이며 링크 발급·PC 파일 저장과 별개다. 표시된 주소를 브라우저에 붙여넣어 해당 문의의 HTML/JSON을 받으며 프로젝트·Python·CMD가 필요하지 않다. 만료 후 다시 요청하며 PC 저장 여부는 브라우저 다운로드 목록에서 확인한다. tools/msw/liveops/StartSupportExports.cmd는 이미 내보낸 자료의 선택적 일괄 보관 도구다. Discord에는 문의 알림만 보내며 MSW 엔진 전체 로그는 사용하지 않는다.

SUPPORT_INBOX의 문의 선택 → 선택 ID/구매 ID 입력 → CASE 생성 → 페이지 조회 → 돌아가기. 생성은 SUPPORT_READ+ACCOUNT_READ와 감사 성공 후 진행한다. 페이지 토큰은 문의/세션에 묶이고 5분 후 CASE_EXPIRED가 된다. 선택 변경·세션 종료·권한 거부 때 UI 자료를 지운다. READ 실패나 자료 없음은 지급 없음 상태가 아니다. 게임 계정의 정산 상태를 전이시키지 않는다.

## 운영 사건·일괄 우편·수동 제한 (2026-09-21)

| 대상 | 상태와 변경 조건 |
|---|---|
| 운영 사건 | OPEN/INVESTIGATING/MITIGATED/RESOLVED/CLOSED. revision CAS, RESOLVED/CLOSED에 resolution 필요 |
| 보상 작업 | READY ↔ PAUSED, 모든 대상 QUEUED이면 COMPLETE. 각 변경 revision CAS |
| 보상 대상 | PENDING → UNKNOWN 먼저 저장 → 큐 확인 시 QUEUED. 명확한 큐 진입 전 실패만 FAILED_BEFORE_QUEUE → retry → PENDING |
| 불확실 보상 | UNKNOWN은 보존 큐/영수증 증거로만 QUEUED 전환. 증거 부재는 수동 조사이며 재지급 전이가 아님 |
| 게임 제한 | MARKET/SHOP/EQUIPMENT 신규 업무의 기한 검사. 만료/0시간 해제, 최대 30초 캐시. 정산·복구·유료 지급은 제외 |
| 운영 역할 | 고정 제작자가 READ/SUPPORT/OPERATIONS/REVOKE 명시 지정. 제작자의 기본 조회 역할은 별도 유지 |
| 상세 순차 수집 | READY → COMPLETE(열거 끝) 또는 LIMIT_REACHED. 상한 연장 시 READY. 읽기 실패는 같은 위치 유지, 명시 scan-skip만 실패 행으로 넘김 |
| 복사 묶음 | 수집 → 38 KB 초과/마지막 결과 → 복사 대기 → copied/다음 결과 → 다음 묶음. pause/resume은 자료를 버리지 않음 |
| 수집 재시도 | scan-next의 예상 위치 검사. 직전 단계 중복은 캐시 재전송, 다른 낡은 위치는 거절. 취소/만료/서버 종료 시 일시 커서 폐기 |

| 대상 | 상태와 변경 조건 |
|---|---|
| 운영 목록/일반 상세 | FRESH → AUTO/FORCE 대기 → 완전 성공 FRESH(새 세대) 또는 STALE/PARTIAL/UNAVAILABLE(이전 행·페이지·성공 시각 유지). 순수 보류는 RATE_LIMITED/LOADING이며 성공/실제 시도 시각을 갱신하지 않음 |
| 공개 페이지 이동 | 동일 소유권·스냅샷·세대의 명시 REUSE PAGE는 실패/진행 중 보관 페이지로 이동 가능. 로컬 이전/다음은 배치별 요청 커서/메타데이터 복원. 실패한 FORCE/AUTO의 첫 페이지는 현재 페이지를 대체하지 않음 |
| 목록/상세 커서 만료 | SNAPSHOT_EXPIRED → 이전 표시 유지·낡은 이어보기 제거 → 첫 페이지 REUSE 최대1회. 재만료/폐기 소유권은 반복하지 않음 |
| 최초 조회 | LOADING → FRESH(정상 빈 결과 포함) 또는 PARTIAL/UNAVAILABLE(성공 시각 미확인). 실패를 정상 빈 결과로 바꾸지 않음 |
| 감사만 조회 불가 | 독립 검증된 메뉴 권한은 유지, admin.auditState=UNAVAILABLE/audit 생략. 같은 계정·권한의 이전 이력은 원래 시각과 실패 안내로 표시; 새 감사 polling 없음 |
| 권한 상태 | OPERATOR_AUTH_UNAVAILABLE는 이전 표시만 보존하고 서버 실행 권한이 아님. 확정 거절/기능 중단·운영자 계정 변경·OnEndPlay는 보호 캐시/선택/상세/승인 제거 |

정식 화면에서 목록/선택 계정의 일반 상세만 약30초 AUTO이며 숨은 페이지에서는 멈춘다. 계정 세션 상태 전이나 플랫폼 제재를 추가하지 않는다. [명령·보존 계약](Operations/LiveOps_Console.md)

자동 수집 `accounts archive`: READY → 정확한 외부 ACK 후 다음 계정 → COMPLETE/LIMIT_REACHED. 읽기 실패는 PAUSED이며 동일 scanId 재실행은 외부 checkpoint로 이미 보관한 계정을 건너뛴다. 검증 실패/명시 skip은 별도 실패 레코드다. 자동 보상 `run`은 automatic/authorizedBy를 저장하고 60초마다 권한·감사·revision을 재검사한다. UNKNOWN 증거 부재는 PAUSED 수동 조사이며 자동 재지급하지 않는다. Discord 큐는 PENDING → IN_FLIGHT → SENT/RETRY/BLOCKED이고 재시작 후 미완료 건을 재개한다. 이는 외부 알림·게임 업무 상태이며 MSW 계정 세션 상태가 아니다.


### 문의 직접 알림 (2026-09-21)

문의 안내 버전 7은 통합 동의 후 게임 기록 자동 첨부, 운영자 Discord 알림, 통합 기록의 개발자 관리 서버 보관을 알린다. 기존 버전 5·6 문의의 알림 재시도도 계속 지원한다. 새 문의는 MSW 저장본의 discord 필드에 PENDING/SENDING/SENT/RETRY/BLOCKED 및 시도 횟수를 보존한다. SupportDiscordStorageLogic이 서버 전용 `config.webhook`으로 **알림 채널**에 문의 내용을 발송하며 전체 진단 로그는 포함하지 않는다. 접속 장애는 같은 알림 채널로 오류 번호·프로필 코드·시각·초기화 단계 등 제한된 진단 요약을 별도 전송한다. 첨부에 동의한 noticeVersion=7 저장 문의의 통합 기록은 `SupportInquiryArchiveStorageLogic`이 접수 당시 자료만 고정한 format1 본문으로 LiveOps HTTPS 수집기에 자동 보관한다. 기존 v7 inline/blob 저장본도 같은 조건으로 재발견하며 v5/v6는 자동 보관 동의로 추정하지 않고 원본 읽기·수동 내보내기를 유지한다. 운영자의 명시적 수동 내보내기도 계속 제공한다. 과거 문의 알림은 소급 전송하지 않는다.

자동 보관의 작은 archive 메타데이터는 `PENDING/RETRY → SENDING → STORED`로 진행하며 영구 오류·본문 지문 변경은 `BLOCKED`로 원본을 보존한다. HTTP/상태 ACK 유실은 같은 ID·본문의 재전송으로 복구하고 알 수 없는 형식·상태는 덮어쓰지 않는다. 건강한 설정의 새 접수 힌트는 다음 갱신 틱에 우선 처리한다. 전송은 한 건씩, 최초 2건의 여유 후 5초당 한 번 시작하며 별도 재탐색은 초기 1초·이후 60초 주기로 최대 50개 헤더와 네이티브 목록/페이지 한 단계만 읽는다. 전체 순회 완료 뒤에는 300초 쉰다. 비활성 설정은 60초, 일시 조회 불가는 최소 5초 후 확인하고, HTTP 실패는 60초~1시간 재시도·중단된 SENDING은 120초 후 복구한다. 중복 접수 확인은 기존 재시도 시각을 앞당기지 않는다. 네이티브 HTTP 공유 크레딧·대기·30초 시간 초과가 적용되므로 항상 즉시 완료한다고 보장하지 않는다.

운영 연결 OPS_CONNECTION: 로그 수집기/Discord 선택 → 서버 권한·STATUS 확인 → 입력 → CHECK 또는 SAVE → 권한 재검사·외부 유효성 확인 → SAVE는 감사·설정 저장 후 재조회 → 결과. 요청 중 탭 전환 차단, 전송/이탈 시 비밀 입력 삭제. Discord 설정 변경은 기존 문의의 PENDING/SENDING/SENT/RETRY/BLOCKED 영수증을 변경하지 않는다.

경로 분리: `DE_SUPPORT_DISCORD_PRIVATE_V1/config.webhook`은 문의 및 접속 장애 요약 알림용이다. 통합 기록은 `DE_LIVEOPS_TRANSPORT_PRIVATE_V1/config`으로 Oracle 수집기에 보내며 Discord 웹훅으로 대체하지 않는다. 다운로드는 수집·분석 토큰과 다른 PC 전용 `DE_SUPPORT_DOWNLOAD_TOKEN`을 사용한다. Maker와 게시 환경의 LiveOps 설정은 각각 등록한다.

문의하기(`SUPPORT`)는 임무 패널과 같은 M 팝업으로 홈을 유지하고, 닫을 때 홈을 다시 페이드인하지 않는다. 운영탭(`OPERATIONS_ADMIN`)은 창고와 같은 L 화면·전체 배경·상단 제목·좌상단 뒤로가기를 사용하며 바깥 클릭으로 닫지 않는다. 서버 권한 조회와 레이아웃 준비가 끝난 뒤 운영 화면 페이드를 시작한다. 두 화면의 종료 중 루트 표시 상태는 공통 전환기가 소유한다.

현재 `MonsterDropData`는 678행이다. 일반·정예 BASE 스킬석은 2%, 일반 보스는 8%이며 기존 테마·기여도·행운 보정을 유지한다. 히든·차원 보스는 등급별 1개씩인 신규 5개 스킬 중 소유한 5개 중 던전 등급 상한까지 전투에서 사용하는 스킬마다 `BOSS_TIER_SKILL_STONE_CHANCE_BP`(역할×던전 등급×스킬 등급)로 각각 판정한다. 궁극 등급 보스 스킬석은 최상급에서만 나온다(테마·기여도 보정 전 히든 7%·차원 10%). CSV의 신규 보스 스킬석 45행은 소유권·설명 자료이며 해당 정산에서 중복 추첨하지 않는다. 영수증 키는 서로 같은 등급인 스킬도 구별하도록 skillId를 포함한다. 내부 `SKILL_STONE` 분류는 유지하고, 제거한 75종의 보유 스킬·스킬북 ID는 현행 교체 대상으로 전환한다.

스킬 시연의 몬스터 보기: `OPEN_SKILL_SHOWCASE` 진입 시 전체 189종·빈 검색어·효과 설명으로 시작한다. `획득 정보` ↔ `효과 설명`은 `ShowDropInfo`만 전환하며 선택·재생 상태는 유지한다. 액티브/패시브/궁극 필터와 계열 변경은 효과 설명으로 돌아온다.

### 레벨업 스킬 선택 호환 경계 (2026-09-21)

`SKILL_CHOICE` 상태의 일반 후보만 `SkillSelectionPolicyLogic:MigratePendingLevelUpSkills`에서 몬스터 스킬로 정규화한다. 구형 일반 ID는 일반 슬롯 교체 규칙을 사용하고 과거 일반 궁극 후보는 4등급 후보로 결정적으로 교체한다. 고유 전승 후보와 `source=INHERITED`인 고유 장착 슬롯은 ID·레벨·출처를 보존한다. 미결 선택 수·상태와 `RESOLVED` 기록은 유지한다. 신규 레벨업은 무작위 몬스터 후보를 생성하지 않고 교관 전수만 판정한다. 최종 `GrowthChoiceLogic`은 1~4등급 몬스터 스킬 또는 고유 전승 후보만 허용하고 미해금 슬롯과 다른 슬롯의 중복을 거부한다. 대상 슬롯과 같은 스킬(몬스터·고유 전승 호환 ID 포함)이면 숙련도와 메타데이터를 보존하고 환급 없이 해당 선택만 `RESOLVED`로 처리한다. 다른 스킬이면 기존 숙련도 경험치에서 계산한 돌을 지급하고 새 숙련도는 Lv1·EXP 0이다.

레벨업 스킬 처리(2026-10-13): 신규 `PENDING`은 스탯 상승·교관 보너스 후 교관 전승만 판정한다. 전승 성공은 원래 offerId의 `SKILL_CHOICE` 1건이며 `skillAcquisitionSource=INHERITED`, 미발생은 `RESOLVED`로 완료한다. 몬스터 무작위 습득과 실패 보정·최초 보장은 실행하지 않는다. 전승 습득은 기존 선택 UI에서 장착·교체·거절하며, 빈 슬롯 거절은 무보상·만석 거절은 해당 등급 보상을 한 번 지급한다. 구형 저장본의 일반 후보와 이미 분리된 전승 오퍼는 기존 권리·완료 기록·영수증을 보존해 처리한다.

### 고유스킬 선택 및 은퇴 전승 (2026-09-21)

정비 화면의 고유 슬롯 선택은 획득 목록을 변경하지 않는다. 서버는 `CHARACTER_RUN_LOCKED`, `CHARACTER_JOB_LOCKED`, `CHARACTER_RETIRED`, `UNIQUE_SKILL_INVALID`, `UNIQUE_SKILL_LOCKED`, `VERSION_CONFLICT`를 검증한 뒤 장착 ID와 버전을 갱신한다. 승급 완료는 다음 차수의 일반 고유스킬 하나를 독립 추첨하여 획득 목록에 추가하고 이전 보유분·장착 선택을 유지한다. 은퇴 화면은 보유한 일반 고유스킬 목록과 장착 슬롯 스킬 목록에서 1~4등급 하나를 선택하고 등급을 유지한다. 5등급은 `LEGACY_TOP_GRADE_FORBIDDEN`, 미보유 스킬은 `LEGACY_SKILL_NOT_OWNED`로 거부한다. 전승 액티브/혼합은 공유 MP 3에서 발동 가능 항목을 순환하며 실패한 조건 검사로 MP나 순서를 소비하지 않는다.


## 활동 경험치 장부와 정산 (2026-09-22)

수동·자동의 논리 탐험 파티에 선택적 `dungeonExperience={schemaVersion=1,total,mining,monster,boss,appliedKeys}`를 저장합니다. 활동 확정과 누적·중복 방지 키는 같은 기존 작업 사본·체크포인트·UoW로 저장합니다. 별도 저장 호출은 추가하지 않습니다. 기존 JSON·텍스트 키·압축 코덱은 미등록 키를 그대로 보존하므로 기존 사전 슬롯을 변경하지 않습니다.

활동 누적과 정산 투영은 `DungeonExperienceLogic.ReadSupportedLedger`의 같은 읽기 경계를 사용합니다. 장부가 있으면 schema V1, 비음수 유한 정수 경험치 4개와 비어 있지 않은 활동 ID→`true` 처리 표식의 `appliedKeys` 맵을 요구하며 손상·미지원 버전을 빈 장부나 0보상으로 해석하지 않습니다. 실패는 원본과 처리 이력을 보존하고 새 cargo 확정을 중단합니다. 추가 필드는 그대로 보존하며 이미 확정된 cargo는 장부를 재해석하지 않습니다.

장부가 없는 이전 진행 중 탐험은 새 규칙 이후 발생한 활동부터 0에서 누적합니다. 과거 전리품·드롭·보스 플래그로 소급 생성하지 않습니다. 이미 확정된 settlement cargo는 기존 금액·버전을 유지해 재시도하며 재산정하지 않습니다. 새 cargo 버전은 `settlement-v9-emergency-bag`, 내역은 `experienceSettlement={schemaVersion=1,ruleVersion,accumulated,mining,monster,boss,retainedBp,granted,lost}`입니다. 기존 settlement ID의 중복 지급 방지와 레벨업·숙련도 처리를 유지합니다.

누적 경험치는 가방 약탈로 이전되지 않으며 최종 종료 사유의 보존율을 적용합니다. 보스 처치 전에 이탈한 참가자는 적립 대상에서 제외하고 일반/강화·히든·차원 보스의 중복 방지는 각각 독립입니다.

### 탐험가방 명령

`ACTIVE_WAITING_INPUT`에서 `BAG_SWAP`·`BAG_DISCARD`·`BAG_SORT`(등급순 1회 정렬)를 처리하고 같은 상태를 유지합니다. 노드 전리품 규칙 런(`nodeLootRuleVersion=1`, 2026-10-22)에서는 `LOOT_TAKE`(현재 노드 전리품 → 가방)·`EQUIP_ITEM`·`UNEQUIP_ITEM`(대원 장비 교체)도 같은 조건으로 처리하고, `BAG_DISCARD`는 종류를 현재 노드 전리품으로 옮깁니다. 정상 탈출이 아닌 종료(`ROUTED`·`FORCED_ROUTED`·`DEFEATED`·`ABANDON_RUN`, 2026-10-23)는 가방 첫 칸을 뺀 나머지·남은 보급품·착용 장비를 그 노드 전리품으로 옮긴 뒤(명령·STEP 경계의 `DropDeadParties`) 기존 종료 전이를 그대로 탑니다. `LOOT_TAKE`의 보급품 칸은 가방 대신 보급품 게이지로 들어갑니다. 가방 변경은 ActiveRun 버전만 올리며 턴·틱·행동 게이지·보급품은 유지합니다. 전투 재생·자동 관전·진행 중 활동에서는 거절합니다. 비상 탈출(2026-10-17 폐지)은 `FINISHED_ESCAPE / EMERGENCY_ESCAPE`로 종료하며 경험치 100%, 가방 위쪽 10종류 전량을 정산했습니다. 현재 서버는 `EMERGENCY_ESCAPE` 명령을 `PORT_ALREADY_USED`로 거절해 이 전이를 만들지 않으며, 이미 끝난 기록의 종료 사유 해석만 유지합니다. 사용된 탈출 포트(`environment.portsUsed[nodeId]=true`)에서는 `OPEN_REST_PORTS`도 `PORT_ALREADY_USED`로 거절되어 `ACTIVE_WAITING_INPUT`에 머뭅니다.

히든 5종·차원 4종은 각각 신규 5개 스킬을 사용한다(신규 45종). 구형 히든 스킬·책 25종은 별칭으로 해석한다. 보스 원안과 리소스 출처는 `Docs/plan/Boss_Skill_Expansion_20260929.md`를 참조하며, 병합본의 경제·전승·보유 호환은 이 문서의 현행 계약을 따른다.

### 몬스터·스킬 병합 (2026-09-29)

2026-10-05 확정 로스터: 일반·정예 공용 50종·던전별 일반 보스 20종·테마 히든 5종·등급 차원 4종, 정식 79종입니다. 일반 출현 풀은 100행이며 정예와 다음 등급 일반이 같은 ID·스킬·기본 능력치를 공유합니다. 공용 스킬은 다음 등급 일반 항목을 기준으로 통일합니다. 일반 스킬은 하급 일반·중급 희귀·상급 영웅·최상급 전설이고 최상급 정예도 전설입니다. 침략 전용 일반·정예의 스킬 등급도 이 등급/역할 규칙을 따릅니다. 최상급 일반 보스는 자기 전설과 다른 무작위 전설 하나를 보유하며 추가 스킬은 HP 50% 이하부터 사용합니다. 히든·차원 보스는 일반~궁극 각 1개, 총 5개를 소유하고 난이도별로 3/4/4/5개를 사용합니다. 몬스터 궁극은 히든 5개·차원 4개만이며 캐릭터의 4차 승급 후 5단계 고유스킬 10종이 궁극입니다. 평상시 정예는 다음 등급 일반의 최종 스펙을 공유하며, 2026-10-17부터 던전별 주는 피해 배율로 권장 전투력 기준 소대의 평균 HP 손실 약 65%를 목표로 합니다. 받는 피해는 100%이며 침략 정예의 기존 50%/150% 보정은 유지합니다. 기본 공격력·방어력 감소와 별도 정예 HP 약화는 폐기합니다. 전체 정의·외형 149행에는 침략 12종·저장 호환 58행이 포함되며, 스킬 189행(대표 144·전용 45) 중 호환 대표 62행은 획득 비활성입니다. 신규 38개 정의는 기존에 검증한 효과·아이콘·모션을 새 ID로 연결하고 기존 75개 교체 별칭과 이미 소유한 정예 전용 효과를 보존합니다. MonsterDropData는 678행이며 비활성 스킬의 드롭 확률은 0입니다.

마나 자연 회복은 `CombatManaStateLogic`, v2 피격·회복은 `HeadlessCombatHitPipelineLogic`·`HeadlessCombatDamageResolutionLogic`·`HeadlessCombatVitalEffectLogic`, 투사체·장판 표시는 `PlacementCombatEffectsPresenterLogic`에 연결한다. `PlacementCombatPresenterLogic`은 설치형 화면 컨텍스트와 장애물 액터를 유지한다.

라이벌 결과 반영은 아군 `partyStates`와 상대 `rivalStates`의 멤버 HP를 같은 결과 트랜잭션 사본에 적용한 뒤 약탈·패배 부상·회복 하한으로 진행한다. 상대의 잔여 HP를 전투 전 값으로 되돌리지 않는다. `ApplyRivalBattleResult`의 ID·HP 검증이 실패하면 양쪽 HP와 후속 전리품·부상 상태를 게시하지 않는다. 기존 저장 결과에 상대 HP 목록이 없거나 NPC 프록시 결과이면 기존 경로를 유지한다. 플레이어 승리로 상대의 정규 패배가 `routed=true`(강제 리타이어)이면 `SupportApplyRivalReplayOutcome`이 일회성 `applied.rivalRouted`를 만들고 `SupportBuildManualCommandResult`가 응답 선택 필드 `rivalRouted`로만 전달한다(run 저장 없음). 클라이언트는 이를 지도 마커 유령 연출에만 쓴다.

전투 즉시 결산 버그: 서버의 `placement-hex-56-monster-balance-v12`를 화면이 v11 외 구형 기록으로 오판했다. `ExpeditionCombatSessionOrchestratorLogic.BeginCombatReplay`는 v11·v12·v13의 인트로와 저장 cue를 재생하고 지원 목록 밖의 기록만 결과 화면을 표시한다. 저장 전투를 재계산하거나 보상을 다시 지급하지 않는다. `combat_intro_presentation_regression.py::ReplayVersionRegression`은 서버 생성 버전과 화면 허용 버전의 연결을 검사한다.

자동 탐험 신규 로스터(`schemaVersion=2`)는 출정 매칭 객체를 동결한 뒤 같은 소대·팀 수로 `RUNNING` 세션을 만든다. 구형 dispatch 배열도 원래 구성을 유지한다. 현재 로스터가 잘못되거나 `1 + 라이벌 수`와 동결 시작점 수가 다르면 `RECOVERY_REQUIRED`로 세션 생성을 중단하고 런을 게시하지 않는다. 리그의 수동·자동 입장은 등급과 콘텐츠를 유지하면서 고정 대진 6팀과 정확히 같은 수의 시작점 그래프를 선택한다.

## 장비 최적화

| 현재 상태 | 입력 | 검증·처리 | 다음 상태 |
|---|---|---|---|
| 대원 장비 선택 PICKER | 최적화 | 아이템·대원·Inventory 버전을 고정하고 영구 귀속 안내 | CONFIRM / OPTIMIZE |
| 최적화 확인 | 취소·뒤로 | 저장 요청 없이 확인 종류 초기화 | PICKER |
| 최적화 확인 | 확정 | 서버 권한·버전·대원 작업 제한·장비 잠금·현재 착용자·미최적화 검사 후 원자 저장 | 요청 결과 후 새 스냅샷 |
| 최적화 완료 | 같은 요청 재전송 | 장비에 보존된 optimizationActionId 일치 시 추가 변경 없음 | 동일 |
| 최적화 완료 | 재최적화·다른 대원 착용·귀속 위반 맞교환 | 거부, 소유자·성능 유지 | 동일 |
| 최적화 완료·착용 중 | 착용 해제 | 현재 binding만 제거, 영구 귀속·보너스 유지 | 최적화 완료·미착용 |

## 다이아 주력 등록

| 상태 | 입력/조건 | 다음 상태 | 저장·소비 |
|---|---|---|---|
| 주력 미등록 | 본인 대원 3명 확정 | 개인 마커 저장·공개 발행 대기 | League forceSave; 진행권 미소비 |
| 발행 대기 | 공개 발행 성공 | 고정 상대 확정 대기 | 익명 주력 공개; setupComplete는 아직 false |
| 고정 상대 확정 대기 | 11팀 구성과 개인 저장 성공 | 등록 완료 | setupComplete=true forceSave; registrationOnly 응답 |
| 개인 marker/완료 저장 ACK 유실 | 기존 계정 저장 복구의 exact 확인 | 같은 등록의 후속 단계 | 원 ID·공개 문자열·상대 구성 보존; 재등록·재차감 없음 |
| 공개 발행/인덱스 결과 불명 | 백그라운드 body 확인 | exact body이면 인덱스/개인 완료만 진행 | 안정 body 재전송 없음; 1000005로 거절된 기존 낮은 version만 CAS |
| 공개 body 없음·원문 충돌 | UNKNOWN/거절 확인 후에도 생성 증명 불가 또는 다른 version | 해당 등록 미확정·충돌 시 격리 | 다른 플레이 유지; absent만으로 새 Set하지 않음; 이 분기의 자동 완료는 미입증 |
| 등록 완료 | 경기 출전 확정 | 기존 리그 경기 | 기존 진행권·pendingMatch 계약 |
| 등록 완료·현재 다이아 | 주력 삭제·은퇴 후 리그 조회 | 주력 재선택·비활성 발행 대기 | setupComplete=false; version은 대기 진입 때만 증가; 개인 forceSave 후 공개 활성 0 |
| 무효 주력 | 조회 없이 경기 신청 | 새 유효 3명 재등록 | registrationOnly; 진행권·경기 미생성; 확정 상대 보존 |
| 무효 주력·비활성 발행 완료 | 반복 리그 조회 | 주력 재선택 유지 | 추가 저장·발행 없음 |
| 현재 다이아 | 시즌 전환으로 강등 | 공개 갱신 대기 | 새 시즌·publicationPending을 League forceSave한 뒤 membership index=0; 개인 마커 보존 |
| 공개 갱신 대기 | 개인 저장 ACK 유실·공개 발행 실패 | 같은 세션의 동결 후처리 | 개인 확정 전 공개 갱신 금지; 원 version·멤버·공개 문자열로 자동 확인; 새 조회·등록을 재시도로 요구하지 않음 |
| 공개 갱신 확정 | 원 본문·인덱스 확인 | publicationPending 해제 | 기존 지연 저장 유지; 정상 추가 native IO 0. 후처리 예외는 같은 capability로 재개하고 원문 충돌·owner 소멸은 추가 발행 금지 |

## 생명의 샘 상태 전이

| 상태 | 입력/판정 | 효과 | 다음 상태 |
|---|---|---|---|
| 이벤트 선택 대기 | 지나간다 | 파티 변경 없음 | 결과 확인 |
| 이벤트 선택 대기 | 쉬었다 가기·70% | 전원 HP 100%·경상/중상 해제·이전 부상 사실 치료 표시 | 성공 결과 확인 |
| 이벤트 선택 대기 | 쉬었다 가기·30% | 최대 HP 30% 즉시 피해 → TEMP_DAMAGE_TAKEN 2000bp, 만료=현재 던전 틱+50 | 실패 결과 확인 |
| 저주 활성 | 현재 틱이 만료 틱에 도달 | 효과 제거·다음 전투 전달 중단 | 저주 없음 |

정산은 치료한 과거 부상을 재적용하지 않고 회복 이후 새로 입은 부상만 기존 규칙에 따라 반영한다.

스킬 습득·거절·은퇴 UI 응답은 제출 ID·작업·방문·대원·offer·화면 소유권이 일치할 때만 처리한다. 대기 중 추가 제출을 막으며 실패는 입력을 복구한다. 닫기·새 방문·세션 종료 뒤의 늦은 응답은 현재 화면을 닫거나 환급을 표시하지 않는다.

스킬 요청 대기에서 UI_REQUEST_TIMEOUT_SECONDS 경과 시 같은 요청 재확인 상태로 전환한다. 스킬 관리의 조회/변경, 선택/거절/은퇴 모두 최초 ID·작업·대상·슬롯·버전을 유지하고 재확인 버튼을 누를 때만 원 요청을 보낸다. 새 ID·자동 변경 재시도는 없으며 닫기·화면 이탈·새 방문은 재확인을 무효화한다. 확인창의 스킬 동일성은 skillRules.skillAliases를 사용하고 다른 고유 차수는 교체로 유지한다.

SKILL_LOADOUT_POPUP의 최신 조회에서 대원이 사라지거나 snapshot 해석이 실패하면 이전 대원·슬롯·후보·선택·확인을 제거한 읽기 불가 상태로 전환한다. snapshot 미수용 응답에는 저장 완료/환급 표시를 하지 않는다. VERSION_CONFLICT 재조회 대기는 RPC 전에 적용 비활성 상태를 표시한다.

아이템 등급 표시는 서버 게임 상태를 바꾸지 않습니다. 셀 표시·재사용 시 `아이템 ID/장비 레벨 → 공통 등급 → 슬롯·그리드 자식 GradeFrame 표시·그라데이션 갱신`, 빈 셀 시 `GradeFrame 숨김`을 수행합니다. 여러 아이템의 그리드 셀만 대상이며 상점 전체·상세·툴팁·확인·드래그·드롭에는 테두리를 생성하지 않습니다. 우편 첨부는 알려진 아이템만 표시하고 화폐·미확인 ID는 숨깁니다. 테두리는 입력을 받지 않습니다.


### 최초 로딩 배치 확정 경계

| 상태 | 입력/조건 | 처리 | 다음 상태 |
|---|---|---|---|
| 최초 로딩 | 자산·계정 콘텐츠·UI warmup·전환 완료 및 viewport settle 완료 | FreezeSessionLayout으로 최초 기기 수치·화면별 배율·본부 버튼 배치 확정 후 reveal | 배치 고정 |
| 최초 로딩 | 정상 reveal 전 TIMEOUT·자산 실패로 종료 | Cancel이 FreezeSessionLayout(true)로 같은 배치를 확정한 뒤 종료 | 배치 고정 |
| 배치 고정 | 정비/상점에서 OPEN_PRODUCT_HOME 또는 홈 방문 복원 | 기존 소유권 전환만 실행; 본부 글꼴·아이콘·크기 재계산 생략 | 배치 고정 |
| 배치 고정 | 기기 수치(화면 크기·안전 영역)가 바뀐 뒤 0.5초 이상 유지되고 화면 전환 없음 | WatchViewport → CommitViewport로 수치 재확정, 본부 블록 배율·배경 덮개 갱신, 본부 외 fixedFactor 환산, 현재 L 화면만 재배치 | 배치 고정 |
| 배치 고정 | 새 게임 세션 시작 | OnBeginPlay에서 확정 상태 초기화; 최초 로딩에서 다시 계산 | 최초 로딩 |

몬스터 기본 공격 연출(2026-09-30): `PlacementCombatEffectsPresenterLogic.MonsterPoses`는 전투 칸·서버 좌표를 바꾸지 않고 UI 표시 좌표·크기·회전만 합성한다. 근접은 축소·기울임 준비 → 표적 앞 돌진 → 충돌 확대 → 원위치·원각도 복귀 순서이고 피해 표시는 충돌 시점까지 대기한다. 보스(`SPAWN cue.boss`)는 몸을 기울이지 않고(회전 0) 돌진 거리를 일반 몬스터의 40%로 줄여 큰 몸집의 무게감을 유지한다(2026-10-07). 보스 스프라이트는 생성 시 첫 대원 앞 형제 순서로 옮겨 겹칠 때 대원이 앞에 보이며, 전투 시작 시 `ArrangeBoardLayers`가 순서를 복원한다. 원거리는 0.2초 몸 흔들기와 발사 반동을 주며 서버 PROJECTILE cue 뒤 투사체를 최소 0.25초 표시한다. 재생 속도·일시정지를 따르고 사망·건너뛰기·화면 종료·감소 모션에서 원래 변환을 복원한다.

전투 즉시 결산 버그: 서버의 `placement-hex-56-monster-balance-v12`를 화면이 v11 외 구형 기록으로 오판했다. `ExpeditionCombatSessionOrchestratorLogic.BeginCombatReplay`는 v11·v12 모두 인트로와 cue를 재생하고 더 오래된 기록만 결과 화면을 표시한다. 저장 전투를 재계산하거나 보상을 다시 지급하지 않는다. `combat_intro_presentation_regression.py::ReplayVersionRegression`은 서버 생성 버전과 화면 허용 버전의 연결을 검사한다.

### 전투 테마 렌더러 수명 (2026-09-29)

| 전환 | 표시 처리 |
|---|---|
| 최초 배치 준비/새 전투 | 이전 테마 복원 → replay dungeonId/themeId로 배경 적용 → 실제 차원 보스 SPAWN이면 전용 색상 조명 |
| 같은 세션의 배치 준비 → 전투 시작 | NODE·보드 유지, 같은 던전·배경·보스 조명은 재적용 없이 유지; 테마가 바뀐 경우에만 교체 |
| 일반·히든 전투 | 현재 던전 배경·맵 조명 유지 |
| 새 리플레이/Stop/OnEndPlay | 원래 ImageRUID/Color/Type/PreserveSprite 복원, ThemeLighting 비활성, 보관 참조 정리 |

테마 처리는 클라이언트 표시 전용이며 전투 상태·배치·피해·보상을 변경하지 않는다. Maker 화면 검증은 남아 있다.

전투 조작·원거리 기본 공격 수정(2026-10-01): 준비 화면의 대원 이동은 드래그로만 한다(2026-10-03 갱신: 칸 클릭 이동 폐지). 대원을 눌러 끌면 들어 올려져 따라오고, 빈 왼쪽 칸에 놓으면 이동, 다른 대원 위나 그 칸에 놓으면 자리를 교환한다. 끌지 않고 누른 뒤 떼면 그 대원의 스킬 창을 연다. 놓기·자리 교환은 기존 배치 커밋 경로를 사용한다. 활의 ARROW 기본 공격은 shoot1 Onetime과 화살 클립을, 스태프의 MAGIC 기본 공격은 마법탄을 사용한다. 각 basicAttackId의 PROJECTILE cue에서 한 번 발사하며 아바타 동작 종료 신호를 기다리지 않는다. 피해·사망은 서버 확정 및 최소 0.25초 비행 완료 뒤 반영한다.

### 2026-10-02 기록의 손상 문구와 현행 화면·이벤트 계약

이전 문구가 손상되어 당시 Maker 화면/BGM 확인 결과는 이 기록만으로 확인할 수 없다. 현행 `UIScreenRouteLogic`은 등록된 `OPEN_UI_TOUR`·`OPEN_SOUND_SHOWCASE`를 해당 화면 경로로 처리하고 `UIScreenCoordinatorLogic`은 `UI_TOUR`·`SOUND_SHOWCASE`를 등록한다. `LiveOpsEventLogic.BuildVisibleSnapshot`은 현재 UTC 일정과 기능 gate로 보이는 이벤트를 판정하고, 게시판 push는 검증된 cached revision이 바뀔 때만 수행한다. 이 설명은 코드 계약이며 새 Maker·운영 DB 검증 결과가 아니다.

### 스카우트 지역 정책

정책 조회는 PENDING → READY 또는 UNAVAILABLE이며 서버 API의 명시적인 true(READY + paidAllowed=false)만 유료 확률 소모품 구매·사용을 제한한다. false·PENDING·UNAVAILABLE는 제한하지 않는다. 미확인 응답의 재시도는 30초 후 다음 요청으로 시작한다. 무료권 소비로 증명된 작업은 모든 정책 상태에서 RUNNING → READY → CLAIMED가 가능하며 유·무료 즉시완료권 모두로 가속할 수 있다. true 유저의 유료/기존 작업은 수령 및 가속을 거절하고 슬롯의 취소·환불로 CANCELLED에 도달할 수 있다. CLAIMED 재조회는 새 뽑기 없이 기존 결과를 반환한다. 무료/유료권 차감과 원래 종류 환불은 기존 PendingJobs·Resources UoW를 유지한다. 각인·정제·전승 보조제의 신규 판정도 같은 정책으로 무료분을 먼저 선택한다. 재료 부족 또는 유료분 제한이면 추첨·차감 전에 거절하며 완료된 요청은 재추첨하지 않는다. 이미 준비된 혼돈 각인 후보의 선택은 추가 추첨·과금 없이 완료할 수 있다. 승급 가속은 확률 정책과 무관하게 기존 무료 우선 소비를 적용한다.

### 운영자 계정 초기화 사전 백업

BACKUP_PENDING → 대상 계정 업무 직렬화/게임 조작 차단 오버레이 → dirty 저장 → 백업 ACK·preDisconnectBackup 저장 → WAITING_TARGET → 성공 안내 → EXECUTION_RESERVED → 적용 직전 백업·기존 UoW/영수증 → 공유 정리/결과 감사 → COMPLETED → MSW 연결 종료. 공유 정리/감사 미완료여도 계정 저장이 확인된 경우 연결을 종료하고 다음 접속에서 영수증으로 후속 처리한다. 백업/준비 실패는 BACKUP_FAILED로 중단하고 조작 차단을 해제하며 명시 재시도만 허용한다. 불확실한 결과는 PREPARATION_UNKNOWN으로 안내한다. 로컬 엔티티가 없는 대상은 TargetProfileCode/OperationId 힌트를 전체 인스턴스로 보내고 해당 엔티티가 있는 서버가 같은 처리를 한다. 어느 서버에도 접속하지 않은 대상은 다음 로그인에서 게임 준비를 열기 전에 처리한다. resetBackupPreparing과 accountResetDisconnectPending은 게임 업무/퇴장 저장 순서용 메모리 표시다.

백업 설정의 확정 비활성/부재는 BACKUP_TRANSPORT_DISABLED, 읽기·파싱·설정 검증 실패는 BACKUP_TRANSPORT_UNAVAILABLE로 구분한다. 후자는 기존 자료 보존과 잠시 후 재검토 안내이며 성공 백업/초기화 상태가 아니다.

초기화 재시도 보완: BACKUP_FAILED → BACKUP_PENDING은 명시적 재시도와 CAS 성공 때만 수행한다. 단순 로그인 또는 다른 운영 작업의 힌트는 BACKUP_FAILED를 재시도하지 않는다. 대기 중 거절된 중복 호출은 상태 전이와 타 호출의 메모리 중지 해제를 하지 않는다.

### 몬스터 진입 기습의 선택 대기 (2026-10-07)

수동 몬스터 진입의 `NODE_FUNCTION_CHOICE` 중 선택적 `nodeFunctionAmbush=true`이면 USER_CHOICE 상태에서 [확인]만 허용하고 `NODE_FUNCTION_CHOICE/USE` 뒤 기존 REPLAY·전투배치 준비 경로로 이어진다. SKIP·이동·대기·직접 USE_NODE 우회는 거절한다. 기존 선택 대기의 스케줄러 정지·보스/상대 소대 우선순위·전투 결과/정산은 유지한다. 이전 저장 선택에는 기습 표시값을 소급 추가하지 않는다. 2026-10-19부터 기습이 기본이고 확률 판정은 없다. 회피 조건을 만족하면 같은 USER_CHOICE에서 선택적 `nodeFunctionEvade`(`SENSE`/`MOBILITY`)로 USE(전투한다)·SKIP(회피한다)을 모두 허용한다. 광맥 도착은 USER_CHOICE를 거치지 않고 바로 채광 활동(`pendingActivity=FARMING`)으로 간다. 유적·휴식은 예/아니오 선택을 유지한다. 2026-10-21부터 회피 불가 기습의 USER_CHOICE는 클라이언트가 도착 렌더 뒤 `NODE_FUNCTION_CHOICE/USE`를 자동 전송해 빠져나가며(확인창 생략), 서버 상태 전이는 동일하다. 자동 전송이 실패하면 기존 [확인]으로 같은 전이를 수동 진행한다.

수동 정산 화면(구형 RESULT 제거): 성공/실패 종료 → `SHOW_MANUAL_SETTLEMENT` → 신형 정산 대기(Window 숨김·입력 비활성, 모달 소유권 유지)·coordinator에서 기존 claim 1회 시작 → ACK 성공 시 실제 cargo를 준비한 뒤 위에서 내려오는 연출로 신형 최종 정산 표시, 응답 대기 2초 뒤 가림·입력 대기 해제와 닫기·확인 허용 → 원 claim을 재전송하지 않고 서버 정산 상태를 유지한 채 `OPEN_PRODUCT_HOME`으로 본부 복귀(추가 8초 안에 자동 복귀) → 최종 정산 확인 후 기존 성장/리그 결산. 대기 중 입력과 같은 요청의 중복 ACK는 무시하고, 닫기 후 이전 요청 ACK는 화면을 다시 열지 않는다. 확정 영수증의 Decode·전달·Navigate 예외는 동일 원 요청 보호를 남기고 새 claim을 만들지 않는다. 문구·연출 취소·합계 렌더 예외에도 복귀 시계와 화면 정리를 먼저 수행하며 완료 콜백은 1회만 소비한다. 빈 cargo도 최종 화면을 거치며 서버 보상 계산은 유지한다.

`CLAIMED`·`COMPLETE` 후 claim 재요청은 보상 지급 없이 기존 cargo를 반환한다. 최소 헤더 복구에서는 같은 settlement ID와 runId를 가진 기존 탐험 기록 요약에서 표시용 영수증을 읽는다. 다른 run의 요약을 사용하거나 드롭을 재생성하지 않는다. 최종 정산 HUD는 초기·변환·완료·스킵 모든 단계에서 메소만 표시한다.
요청 대기는 기존 `REQUEST_TIMEOUT_SECONDS` 이후 재시도로 전환한다. BASE/RESULT는 등록 해제되어 명시적인 SHOW_BASE/ForceBase 호출도 현재 화면을 해제하지 않는다.


### 일일 탐험·리그 시작 횟수 (2026-10-07)

목표 입력의 지원 형식 검증 → legacy 기본값·시각/배열 변환 → Stage/PrepareDrain → 기존 UoW Commit 순서를 따른다. QuestProgress·AchievementProgress의 읽기 캐시와 작업사본은 `ObjectiveProgressPayloadPolicyLogic.Normalize`를 공유한다. 손상 컬렉션·미지원 내부 버전·중복/혼합/희소 outbox 배열은 원문을 보존하고 검증 실패로 중단한다. outbox 직렬화 실패는 성공이나 처리 영수증으로 인정하지 않으며 호출자가 기존 UoW로 진행도·pending·receipt를 복원한다. 정상 구형 데이터의 누적값·기수령 상태·영수증과 feature gate는 유지한다.

일일 탐험·리그 진행 임무는 2026-10-16부터 **정산된 탐험만** 센다. `GameplayFactOutboxLogic:StageExplorationAttempt`는 수동 결산(`ExplorationSettlementServiceLogic`의 manual-clear 옆)과 자동 결산(auto-clear 옆)에서 run/job ID별 DUNGEON_ENTER 1회와 리그 소대의 LEAGUE_ENTER 1회를 결산 UoW에 적재하고, 결산의 기존 PrepareDrain이 투영한다(결과 무관: 정상 탈출·철수·패배). 던전 안의 취소·포기(`CANCEL_RUN`/`ABANDON_RUN`)와 자동 탐험 취소는 결산을 거치지 않으므로 에너지만 쓰고 횟수는 오르지 않는다. 출발 UoW에는 더 이상 목표 도메인을 넣지 않는다. 이전 빌드가 출발 시 남긴 영수증(`exploration-start:MANUAL|AUTO:<id>`)이 있으면 결산에서 다시 세지 않으므로 배포 경계의 진행 중 탐험도 한 번만 센다. 연습·재전송·인계는 추가 횟수를 만들지 않으며, 결산 시각의 게임 날짜에 귀속된다. 횟수·영수증은 결산의 기존 periodic/leave flush 단위로 지연 저장한다. 실패는 기존 UoW 롤백을 사용한다. 일일임무 ID·활동도·보상은 유지한다. QuestProgress의 선택 필드 dailyAttemptRevision=1로 기존 당일 DUNGEON_CLEAR 실적을 DUNGEON_ENTER로 한 번 계승하고, 바뀐 임무의 기존 달성·수령은 선택 필드 grandfatheredDailyCompletion으로 유지한다. 기존 조건별 값도 지우지 않는다. 다음 게임일에는 기존 일일 행·facts 초기화가 이 계승을 만료하며 새 리그 횟수로 계산한다. 업적·주간·기간 임무의 DUNGEON_CLEAR는 결산 기준을 유지한다.

### 리그 입장 레벨 잠금 (2026-10-07)

| 현재 상태 | 입력 | 조건/처리 | 결과 |
|---|---|---|---|
| 원정대 레벨 < 해제 레벨(현재 1이라 기본 레벨 1에서도 발생하지 않음) | HOME 렌더 / 리그 진입 | 입장·충전 버튼 비활성, 해제 레벨 표시; 직접 Navigate도 거절 | HOME 유지 |
| 잠금 | 성공한 Load/GetResourceHud 성장 투영 | 원정대 level >= 해제 레벨 | 재진입 없이 레벨 잠금 해제; 기존 진행권·경기 조건 적용 |
| 원정대 레벨 ≥ 해제 레벨(현재 1) | 리그 대전·다이아 등록·충전 | 서버 PlayerCore 성장값 재검사 | 기존 처리 계속 |
| 원정대 레벨 < 해제 레벨(현재 1이라 발생하지 않음) | 직접 서버 대전·등록·충전 요청 | 변경 전 LEAGUE_LEVEL_LOCKED | 비용·편성 변경 없음 |

기존 온보딩 진행도는 이 잠금을 해제하지 않는다. 후속 튜토리얼의 자동 시작·완료 상태는 이번 구현에 포함하지 않는다.

던전 지도 사건 표시: 기본 NONE → “특이사항 없음”. 일반 보스 강화 성공 → BOSS_RAMPAGE, 제단 소환 완료 → HIDDEN_BOSS_UNSEALED, 침략 시작 성공 → DIMENSIONAL_INVASION. 최신 성공 사건 하나가 이전 표시를 대체하며 게임 진행 상태·타이머·보상 처리는 바꾸지 않는다.

### 선택 영역 데이터 오류 (2026-10-20)

선택적 6영역 오류: LOAD → DOMAIN_ISOLATED(원문 유지, 재시도 없음) → READY_WITH_UNAVAILABLE_DOMAINS. 해당 UoW/Store/Save 및 관련 로그인 훅은 보류하고 독립 요청/저장은 허용한다. 인프라 읽기 실패는 이 상태로 전환하지 않는다. 리그·기록·목표 격리의 ActiveRun/PendingJobs 보호는 퇴장 정산/포기에도 적용한다. 다음 로드는 원문을 새로 검증한다. 핵심 7개 자체 오류의 terminal 처리는 남는다.
