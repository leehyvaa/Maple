# 현재 유지보수 재개 안내

2026-10-08 문서 정리 기준. 종료된 연속 코드리뷰를 자동 재개하지 않는다. 이전 소유자별 인계·실행 수치·성공/실패 기록은 [당시 Control](../../Archive/Operations/20261008/Continuous_Review_Control.md)과 [누적 Status](../../Archive/Operations/20261008/Continuous_Review_Status.md)에 보존했다.

## 현재 상태

- 이전 검토 종료 상태는 REVIEW_COMPLETE_NO_MEANINGFUL_WORK다. 새 사용자 요청, 실제 실패 로그·입력, 관련 구현 변경이 있을 때 필요한 영역만 재개한다.
- develop 라이브 긴급 수정 병합과 프로젝트 정리 기록은 보관된 Status의 2026-10-07 절을 따른다. 당시 검사 결과를 이후 변경의 검증으로 사용하지 않는다.
- 문서 이관은 구현 수정이나 재검증이 아니다. 이번 정리에서 테스트·감사·Maker·시뮬레이션을 실행하지 않았다. 라이브 기능 차단과 데이터 보호 규칙은 유지한다.
- 캐시·복구본은 C:/DE에 있다. 위치와 복구 방법은 [ReviewEvidence 안내](ReviewEvidence/README.md)를 따른다.

## 보류·미확인 기록의 재개 위치

아래는 당시 보류·미실행 기록을 찾는 안내다. 이번 정리에서 현행 코드의 결함으로 재판정하거나 해결 처리하지 않았다. 재개할 때 후속 변경과 기존 해결 기록부터 확인한다.

| 대상 | 기록과 재개 조건 |
|---|---|
| 실제 출시 데이터·DB·재접속·신구 writer/롤백 | [배포·복구 런북](Release_Runbook.md), [게시 환경 경계](Private_Release_Verification.md). 변경에 필요한 호환 경로를 확인하기 전 업데이트 준비 완료로 판정하지 않는다. |
| 리그 보상 뒤 접속 종료와 탐험 결과 정체 | [리그 조사](../../Archive/Operations/20261008/League_Reward_Chest_Disconnect_Investigation_20261007.md), [탐험 조사](../../Archive/Operations/20261008/Exploration_Result_Report_Processing_Investigation_20261007.md). 실제 장애 시점 로그 또는 게시 환경 재현 요청이 있을 때 재개한다. |
| 챔피언십 단계 종료·수락 마감 우선순위와 UI 공동 수정 보류 | [후속 인계 원문](../../Archive/Operations/20261008/DungeonExplorers_Deferred_Maker_UI_Review_20261003.md). 정책 대기·공동 수정 보류·Maker 미실행을 구분하고 최신 구현을 확인한 뒤 해당 항목만 재개한다. |
| 저장 비용 목표·native 계측과 저장 관측 누락 | [DB 최적화 요약](DB_Optimization_Summary.md), [종료 시점 인계](../../Archive/Operations/20261008/Continuous_Review_Control.md). 과거 수치나 호스트 결과만으로 운영 비용·전체 관측 완료를 주장하지 않는다. |
| 운영 수집·HTTPS·외부 알림·다중 인스턴스 | [확장 작업 원문](../../Archive/Operations/20261008/LiveOps_Expansion_Plan.md), [현행 사용 안내](LiveOps_Console.md). 실제 설정·배포·발송은 새 요청과 해당 범위의 권한이 있을 때 진행한다. |
| 그 밖의 과거 개별 후보 | [운영 기록 색인](../../Archive/Operations/20261008/README.md). 기록이 남았다는 이유로 일괄 재실행하지 않는다. |

새로운 사실이 생기면 이 안내의 해당 행을 갱신한다. 날짜별 PASS 목록이나 전체 실행 로그를 다시 누적하지 않는다.

## 차원침략 수정·재활성화 상태

2026-10-08 사용자의 수정 지시와 최종 탈출 규칙을 반영했다. 침략 시 일반 보스가 처치 보상 없이 철수하고 그 자리에 중앙 탈출 포트가 열린다. 휴식 포트는 기존 360/420/480/540틱을 유지한다. 발생률 `INVASION_CHANCE_BP=0`은 유지하며 운영 DB에는 검증 데이터를 쓰지 않았다.

- 공유/구형 차원 보스 준비를 모두 대기 상태로 인식하고 최초 충돌의 `REPLAY`를 상위로 전달한다. 소환 1틱 뒤 원래 명령을 소비하던 결함을 수정했다. 일반 보스의 미확정 준비 취소 후 오래된 시작 요청은 DETAIL 재조회와 `RESUME_MANUAL`로 복구한다.
- 2026-10-09 최종 검증에서 원래 END 이후의 커서로 종료 청크를 재요청하면 철수를 `MONSTER` 패배로 바꾸는 결함을 호스트와 Maker에서 재현했다(`winner=MONSTER reason=nil`). `TakeReplayChunk`의 보충 END가 `EXPIRED/CANCELLED`인 MAIN 전투를 `CANCELLED/INVASION`으로 유지하도록 수정하고 재요청 회귀를 추가했다. 저장 형식·지급 기록은 변경하지 않는다.
- 일반 보스 철수는 기존 참조 보존 RAM 복구 경계에서 HP를 반영하고 중립 END로 종료한다. 실패 시 철수·포트 개방을 함께 원복한다. 기존 처치·보상·영수증은 보존하고 철수 이후 재참가·늦은 처치 지급을 차단한다.
- 자연 확산을 40틱마다 전체 맵에서 인접 1칸으로 제한했다. 보스 소환·발자국은 즉시 침식된다. 20개 던전×8시드 도메인 실행과 매 이동이 새 노드라는 최악 조건 상한에서 포트 개방 시 미침식 노드는 최소 9/13/9/8개다. 개별 포트 보존을 보장하는 규칙은 아니며 침식된 중앙 포트도 사용할 수 없다.
- 6개 언어의 시작·탈출 제한·재시도·준비 취소 안내를 보완했다. 철수 종료에는 패배 효과음을 재생하지 않는다. 오래된 테스트의 저장 조정자 대역과 몬스터 편성·던전 보정 전제도 현행 계약으로 수정했다.

2026-10-09 최종 호스트 검증: 현재 코드의 공유 보스 175건, 침략 37건, 저장 형식 1건(텍스트 v3/v4/v5 및 각 packed 포장), 전투 종료 연출 19건으로 총 232건과 침략 카탈로그 검사가 통과했다. 저장 검사는 대표 형식 fixture의 읽기→`invasionNextSpreadTick` 보충→기존 EncodeData/체크포인트 저장→재로드·중복 보충을 실행해 HP·채집 진행·전리품·영수증과 원본 레코드 보존을 확인했다. 실제 출시 계정 사본 검증은 아니다. 선택 필드 외 저장 키·스키마 버전·콘텐츠 ID는 변경하지 않았다.

2026-10-09 최종 Maker 검증: map01에서 수정 후 Refresh 및 실행 후 build Error 0·Warning 0, 최종 런타임 Error 0. 기존 `STARTUP_SMOKE_WARN` 시간 경고 1건은 남았다(샘플 2건, ok=true). 분리된 서버 Run으로 일반 보스 철수·HP 보존·중립 END·중앙 탈출·기존 전리품 유지, 준비 취소·공유 준비 중 1틱 정지, 구형 침식 시각 보충·동일 틱 중복 방지·보스 처치 후 확산, 침식 지점 탈출 거부·실패 전리품 0·파편 교환 재시도를 확인했다. 실제 엔진의 전투 미리보기 생성→공유 참가→5틱 진행→철수→종료 청크 및 재요청에서도 중립 END와 처치 보상 미발급을 확인했다(`NATIVE_COMBAT_PASS neutralRetry=true`). 4등급의 전용 로스터·기본 능력치 1.5배·현재 정예 편성/피해 배율·파편 3/5/10/15개 드롭과 미드롭, 요약 계약·구형 처치자 경험치·일반 장비 추첨 제외도 통과했다. 검증은 실제 사용자 입력 지연의 성능 측정이 아니라 분리 입력의 기능 검증이다.

UI도 현재 코드로 재검증했다. 분리된 표시 DTO를 준비하고 `Navigate("RESUME_MANUAL", "")`의 `TRANSITION_DONE layer=MODAL screen=MANUAL_DUNGEON` 뒤 중앙 액션 `USE_CENTRAL_GATE`, 일반 보스 체력 숨김, 휴식 포트 잔여 359틱, 시작 알림 1회·번역된 탈출 오류를 확인했다. 현재 언어 안내문 실측 높이는 166, 메시지 영역 높이는 230이며 패딩을 제외한 영역에 들어간다. 확인 버튼에 연결된 실제 핸들러로 닫고 원래 UI 상태를 복구한 뒤 `OPEN_PRODUCT_HOME` 전환 완료를 확인했다. 마지막 Stop의 즉시 응답은 전환 중 PLAY였으며 후속 조회에서 map01 EDIT를 확인하고 공유 대기열에 RELEASED를 남겼다. 실계정 탐험 명령/저장 검증을 대신하지 않는다.

기획문서: GameDesignDocument, 부록 02·08·10·16·18, Architecture_Guide, StateMachine_Matrix와 Catalogs/DATA_EDIT_HERE를 최신화했고 최종 재요청 수정은 Architecture_Guide에 반영했다. 이 세션의 코드·Maker 기능 검증은 완료했다. 실계정 출발→배치→공유 전투→정산 수령→재접속 전체 경로와 실제 출시 사본의 신구 코드 병행·롤백 검증은 별도 범위이며, 발생률은 0%를 유지한다. 이 기록은 활성화·배포 준비 완료 판정이 아니다. 선별 최종 근거는 시스템 임시 폴더 `de-invasion-review/invasion-final-maker-20261009.json`, 재사용 회귀는 `tools/msw/tests`에 둔다.

## 최근 11개 커밋 요청 리뷰

범위: ff0a2997(포함)~65cd06f3와 검토 시작 시 미커밋 변경. 튜토리얼·리그 진행권 우편·운영 내보내기·던전 해금·정산 연출·무작위 노드·AI/후퇴·시연 메뉴·상세 UI의 변경 경로와 관련 회귀를 검토했다. 전체245파일의 변경 목록을 분류했으며 픽셀 단위 전 화면 점검이나 전체 라이브 서비스 무결성 판정을 의미하지 않는다.

재현 후 수정한 결함3건: (1) 우편 payload 읽기 대기 중 퇴장한 수신자 역참조 예외 → 조회 뒤 유효성 검사. (2) 개별 던전 clear 손상값의 로드 허용·정산 덮어쓰기 → 로드 차단·원본 보존. (3) 같은 경로의 재생성된 도움말 ACTION 버튼에 구독 미연결 → 이전 구독 해제·새 Entity 연결. 회귀 입력은 기존 operator_compensation_contract, dungeon_unlock, help_overlay_film 검사에 추가했다.

변경 회귀 Python50파일 모두 통과(표준 unittest 집계533건 외 별도형 실행기5개 포함), UI 터치 도구6건 통과. 수정한 세 검사 전체도 재실행해15/10/17건 통과했다. 변경 UI12개의 공식 UIBuilder validate 오류0. Maker map01 Refresh/build 오류0·경고0, 시작 카탈로그 로드와 클라이언트·서버 실행을 확인했다. RANGE_REVIEW_PROGRESS_PASS는 분리 입력의 손상값 로드 거부·정산 원본 보존·DB쓰기0, RANGE_REVIEW_HELP_PASS는 실제 Entity 두 개 사이의 구독 교체와 정리를 확인했다. 우편 조회 도중 퇴장은 호스트 실패주입으로 재현했으며 실제 계정 퇴장/재접속·실지급 검증은 하지 않았다.

기존 저장 데이터는 호스트 대표 형식·작업/영수증 보존 회귀 범위에서 확인했다. 실제 운영 계정 사본, 게시 환경 신구 writer 병행·롤백, 외부 수신기로 전체 계정 내보내기는 실행하지 않았다. 운영 DB/우편 발송·회수·초기화 없음. 별도 기능 요청으로 기획이 바뀐 부분은 현행 기획문서와 비교했으며 원문 사용자 대화가 없는 과거 변경의 의도까지 단정하지 않는다. 반복 로그/일회성 조사 파일은 시스템 임시 msw-range-review-2Maf5T에 보관했다.

## 10월 10일 커밋부터 현재 작업 트리 재검토

범위: `ff0a2997` 포함부터 `6a6f92be`까지 14개 커밋과 검토 시작 당시 미커밋 변경, 총 346개 경로. 튜토리얼·진행권 우편·운영 내보내기·던전 해금·정산/리그 보상·무작위 노드·자동 탐험/후퇴·공유 보스·UI/생성기 변경을 기획문서와 이번 대화의 요구사항에 대조했다. 원문 대화가 없는 과거 의도나 전 화면 픽셀 품질까지 확정한 결과는 아니다. 이전 절의 세 수정도 현행 회귀에서 유지됨을 확인했다.

새로 수정한 문제는 다섯 가지다.

1. 리그 프리셋 저장 응답 유실 시 편성·시작이 영구 잠김: 제한 시간 후 잠금 해제와 읽기 전용 재조회. 저장 재전송 및 늦은 응답의 새 요청 해제는 차단한다.
2. 공용 휠 라우터가 CanvasGroup 입력 잠금·숨김·비활성 리사이클러를 무시하고 오래된 화면 순서를 사용함: 상위 입력 조건과 실제 형제 순서를 매 입력에 확인한다.
3. 공지가 없는 첫 상세 응답에서 필드가 생략되면 첫 라이벌 리타이어까지 과거 기록으로 취급함: 빈 스냅샷도 관찰 기준으로 등록한다. 재접속 과거 기록 생략·중복 방지는 유지하고 Maker fixture의 강제 기준값 보정도 제거했다.
4. 시연 메뉴 추가 뒤 UI 둘러보기 생성기가 새 문구의 번역 키 누락으로 실패하고 카탈로그·검사가 옛 화면을 참조함: 운영자 메뉴를 미리보기에서 제외하고 카탈로그를 재생성했으며 메뉴 이동·복귀 검사를 최신화했다. 시연 버튼과 던전 사건 문구 5개의 6개 언어 키를 연결했다.
5. `SHOWCASE_MENU`의 BGM 경로가 누락되어 진입마다 경고가 발생함: 다른 시연 도구와 같은 `HOME` 상태에 등록했다.

호스트 회귀 74개 파일 통과(표준 unittest 695건·Node 테스트 12건, 별도 형식 실행기 5개). 초기 72개 중 네 파일은 중첩 실행 검토 요구로 미실행이었으며, 자식이 읽기 전용/메모리 UIBuilder 검사임을 확인한 후 개별 실행해 통과했다. 새 결함 3개는 수정 전 실패를 재현했고 수정 후 통과했다. UIBuilder 19개 UI 검증 오류 0, 변경 JavaScript 40개 구문 검사 및 전체 로케일 카탈로그 엄격 검증 통과.

Maker map01에서 Refresh/build 및 최종 Play의 build Error 0·Warning 0, normal Error 0. 기존 `STARTUP_SMOKE_WARN ok=true worstRunMs=5999` 1건은 남는다. Navigate 전환 완료 뒤 실제 리그 추천 버튼·합성 보류 요청으로 잠금 해제와 조회를, 네이티브 계층에서 휠 입력 차단/형제 순서 갱신을 확인했다. 분리된 공지 입력의 첫 알림 stage·과거 이력 생략, 시연 5개 버튼 존재, 실제 둘러보기 버튼→192개 방문 목록→닫기 복귀, 현재 언어 사건 문구 4개·홈 시연 번역·HOME BGM도 확인했다. 합성 프리셋 저장 요청은 전송하지 않았다. 홈 복귀 후 Stop했다.

이번 수정은 저장 키·스키마·기존 ID·게임 지급 규칙을 바꾸지 않는다. 범위 내 구형 Run/리그 보상 규칙·작업/영수증 보존은 저장 형식 fixture와 실패 주입 회귀로 확인했다. 실제 출시 계정 사본의 읽기→저장→재접속, 신구 writer 병행·롤백 및 외부 계정 아카이브 전송은 미검증이므로 배포 준비 완료 판정으로 사용하지 않는다. 운영 DB 초기화·보상 발송/회수 없음. UI 사양서 16과 Architecture_Guide를 최신화했다. 원본/검사 로그/최종 Maker 근거는 시스템 임시 폴더 `de-review-oct10-B3lHgJ`에 보관한다.

## 접속 종료 알림 확인 저장·리그 보상 배지

접속 종료 알림은 클라이언트 메모리의 세션당 표시값 때문에 매번 재실행 시 반복됐다. `ExplorationClosureNoticePolicyLogic`이 미확인 수동·자동 종료 건을 함께 투영하고, 확인 시 `ExplorationClosureNoticeApplicationLogic`이 기존 계정 UoW로 해당 종료 기록에만 `acknowledged=true`를 저장한다. 수동 runId·자동 noticeId(구형 자동은 dataVersion)를 대조하며, 확인 성공 전 이동·시간 초과 뒤 늦은 이동·새 종료 건의 오확인을 막는다. Escape로 닫으면 확인하지 않은 상태를 유지하고 탐험 버튼을 다시 사용할 수 있다. 스키마 버전과 종료 기록·작업·미수령 정산·영수증은 보존한다. 구형 코드는 추가 필드를 읽을 수 있지만 이전 UI로 롤백하면 확인한 알림이 다시 표시될 수 있다.

리그보상 카드의 5개 티어명 왼쪽에 기존 D3vBO 배지를 48px로 재사용했다. 이름 폭 150px·보상 시작 240px·아이템 폭 70px로 맞추고, 행 번호와 무관하게 tierId에 맞는 배지 하나만 표시한다. 기존 UI Entity UUID는 전부 유지했다. 기획 본문·사용 흐름·UI 사양·상태표·아키텍처와 데이터/리소스 안내를 갱신했다.

관련 Python 회귀 7파일 72건 통과, UIBuilder 검증 오류 0·보상 칸 경계 침범 0. 기존 Stage3 테스트에서 새 리그 보상 규칙의 실제 메서드 로딩이 빠진 부분과 기존 ShowcaseMenuUILogic 역할 등록도 보완했다. Maker map01에서 Navigate 전환 완료 후 5개 배지의 단일 표시·이름 폭(최대 127.74px/150px)·배지/이름/보상 경계 분리를 확인했다. 실제 구형 알림 표시, Escape 후 재진입, 오래된 확인 RPC의 VERSION_CONFLICT 거절을 확인했다. 최종 build 오류/경고 0, normal 오류 0. 기존 STARTUP_SMOKE_WARN(ok=true·worstRunMs=6049) 1건은 남는다. HOME 복귀 후 Stop·EDIT를 확인했다.

현재 Maker 계정에서 읽어 온 기존 자동 종료 기록과 완료 Run·시설 작업·영수증 사본으로 실제 작성 메서드/UoW를 실행해 확인→저장 포트→재로드→중복 확인을 검증했다. 다른 필드는 원본과 동일하다. 실제 운영 DB 확인 상태·재화·우편은 검증용으로 변경하지 않았고, 게시 환경 DataStorage 저장·재접속 및 신구 writer 병행은 실행하지 않았다. 전체 보안 구조 검사에는 작업 전과 동일한 기존 실패 10건(문의 RPC 직렬화 인식, SkillShowcasePresetBridgeLogic 전용 경로 인식 및 이에 따른 행 수)이 남으며 이번 변경의 추가 실패는 0이다. 배포 준비 완료 판정은 하지 않는다. 사본·중간 로그·검사 기준은 시스템 임시 폴더 `de-disconnect-notice-OjprHg`에 보관했다.

## 리그 공유 보스 157틱 정체 수정

실패 로그에서 P02의 라이벌 전투가 P05를 168틱까지 동결하고 게이지를 99로 낮춘 뒤, 경계 시작 때 수집한 P05 행동 후보를 그대로 실행한 것을 확인했다. 공유 시계가 소유한 틱을 `PrepareActionGauge`가 반복 대기하다 `ok=false/code=OK`를 반환했고, 157틱 경계 원복 3회가 기존 복구 정지를 유발했다. 마지막 `MATCH_FORFEIT LEAVE_ABANDON`은 그 뒤 접속 종료 처리다.

`SharedBossClockSupportLogic`은 후보 실행 직전 현재 Run의 준비 조건을 다시 검사해 무효가 된 후보만 건너뛴다. 게이지 준비는 공유 시계의 지연을 즉시 반환하고 미준비 오류 코드를 분리한다. Poll은 복구 선택·미확인 재생·화면 전환 잠금을 고아 잠금으로 오인하지 않으며, 실제 버튼을 해제했을 때만 복구 로그를 남긴다. 실제 처리 실패의 RAM 원복·3회 복구 정지와 포기 정책은 유지했다.

관련 호스트 회귀 6파일 127건 통과. 신규 실패 조건은 수정 전 실패를 확인했다. Maker map01의 분리 Run에서 실제 동결→후속 후보 생략→158·159틱 진행과 공유 시계 대기 즉시 반환을 확인했다(`BOSS_BOUNDARY_PASS`). HOME Navigate 전환 완료 후 실제 버튼·분리 Poll context로 의도된 잠금 60회 보존과 고아 잠금 20회 중 1회 해제를 확인했다(`BOSS_LOCK_POLL_PASS`). 빌드 오류/경고 0·런타임 오류 0; 기존 STARTUP_SMOKE_WARN(ok=true, 6106ms)과 검증용 고아 잠금 복구 경고 각 1건이다. Stop 후 EDIT를 확인했다.

재사용 입력은 `tools/msw/fixtures/shared_boss_candidate_clock_server.lua`·`shared_boss_lock_poll_client.lua`, 최종 근거와 수정 전 사본은 시스템 임시 폴더 `de-boss-clock-vFI3sG`에 보관한다. 실제 리그 한 경기의 출발→보스전→정산 전체 경로는 실행하지 않았다. 이번 수정은 저장 형식·DB·보상 규칙을 변경하지 않으며 검증용 Run은 계정에 연결하지 않았다. Architecture_Guide·StateMachine_Matrix·탐험 상세 부록 10을 함께 갱신했다.

## 리그 결산 다음 버튼·하단 안내·리포트 등장

일반 라운드 순위 변동 화면의 하단 승격/강등 기준 문구를 비웠다. 이전 결산 ACK의 `FinishAcknowledgedFlow`가 잠근 STAGE1 버튼이 다음 경기까지 남던 결함은 `LeagueMatchSettlementUILogic.Open`에서 다시 활성화하도록 수정했다. `RewardSummaryUILogic`은 서버 응답·표시 준비·전환 대기 동안 Window 알파 0/입력 비활성 상태를 유지하고, 화면 위에서 내려오기 시작할 때만 표시한다. 시간 초과/실패의 재시도 안내, 재시도 즉시 숨김, 빠른 완료·모션 최소화·즉시 보상 재열기의 표시 복원도 유지한다. UI 사양 부록 16·리그 부록 11·Architecture_Guide·StateMachine_Matrix를 갱신했다.

버튼 잠금과 대기 중 리포트 선노출은 수정 전 호스트 회귀로 재현했다. 관련 3파일 47건 통과; 이후 재시도 숨김과 표시 복원 보완의 영향 사례도 재확인했다. Maker Navigate 전환 완료 뒤 실제 NextButton 재활성화→순위 변동 진입·빈 하단 문구·확인 버튼 유지·언어 재렌더를 확인했다. 분리된 결산 입력은 대기 알파 0/입력 차단→시간 초과 재시도 표시→재시도 숨김→0.71초 창 내려오기→점수 1200 완료를 통과했다. 검증의 claim 진입 4회를 포트에서 차단했고 실제 claim/지급/ACK 요청을 전송하지 않았다. 최종 build 오류·경고 0, runtime 오류 0; 기존 STARTUP_SMOKE_WARN(ok=true, 6261ms)과 검증용 REQUEST_TIMEOUT 경고 각 1건이다. HOME 복귀·Stop 후 EDIT를 확인했다.

재사용 입력은 `tools/msw/fixtures/reward_settlement_pending_client.lua`, 선별 Maker 로그·수정 전 사본은 시스템 임시 폴더 `de-league-footer-UOuNEs`에 둔다. 저장 형식·지급 규칙 변경은 없으며 실제 서버 지급과 리그 한 경기 완주를 다시 실행한 검증은 아니다.

## 리그 진입 로딩·자동 플레이어 간격·상자 선택 연출

리그 수동 진입은 일반 탐험과 동일한 loadingTicket을 전달하고 초기 Run 조회 완료 뒤 공통 일러스트 로딩을 해제한다. AUTO의 실제 관전 목적지 OPEN_MANUAL도 로딩 소유권으로 인정한다. live 자동 STEP은 NPC를 틱·게이지 순서로 최대 64행동까지 묶어 처리하고, 플레이어 행동·표시 경계·미확인 전투·종료에서 응답한다. 플레이어 행동만 1250ms 대기하고 조회/ACK/NPC-only 응답은 남은 간격만 전달한다. 묶음 중 실패는 전체 job/session을 원복한다. 기본 pendingActivity/pendingEncounter의 NONE 표식을 표시 경계로 오인하지 않는 회귀도 포함한다.

리그 상자는 좌측부터 공개한 뒤 2초 유지 → 미선택 카드 숨김 → 선택 카드 0.45초 중앙 이동 → 획득 창 순서다. 안내는 “상자 하나를 선택하세요!”이며 초기 상자명·획득/놓친 보상·보상을 받았습니다 문구를 제거했다. 공개 아이템명/수량·닫기 자동선택·중복 지급 방지는 유지한다. 재진입 시 카드 위치를 복구한다. 관련 UI/리그 사양, Architecture_Guide, StateMachine_Matrix, DATA_EDIT_HERE와 UI 재생성기를 갱신했다. 신규 규칙 허용 목록 및 제거된 정적 문구 바인딩의 매니페스트 행 수도 실제 CSV에 맞췄다.

관련 호스트 회귀 12파일 177건 통과. Maker map01에서 실제 서버 스케줄러가 분리 Run의 NPC 2행동과 플레이어 1행동을 한 묶음으로 실행하고 1250ms 간격·버전 보존을 확인했다(AUTO_PACING_PASS). Navigate 소유권 확인 뒤 상자 1→2→3 개봉·3.97초에 카드 정리·4.41초에 중앙 도착 후 보상 표시, 문구 제거와 재진입 위치 복원을 확인했다. 엔진 좌표의 약 0.000009 UI 단위 반올림을 고려해 fixture 중심 비교는 0.01 이내로 검증한다. 리그 진입은 출정 요청을 포트에서 차단한 표시 fixture로 준비 전 가림·동일 티켓 완료·4초 이상 유지 후 던전 공개를 확인했다. 최종 빌드 오류/경고 0, 마지막 격리 재검증 normal 오류/경고 0. 전체 부팅의 기존 STARTUP_SMOKE_WARN(ok=true, 6036ms)은 별도 보존한다. Stop 후 EDIT 확인.

기존 저장 키·스키마·유저 보유량·보상/결제 영수증과 지급 정책은 변경하지 않았다. 실제 운영 DB 수정이나 검증용 상자 지급·리그 출정은 실행하지 않았다. 실제 경기 완주/운영 성능 실측은 이번 표시·분리 Run 검증에 포함하지 않는다. 재사용 fixture는 league_chest_opening_client.lua와 live_auto_pacing_server.lua이며 사본·선별 로그는 시스템 임시 폴더 de-league-auto-chest-gaaHNy에 보관한다.


## 원정대 레벨업 중복·수동 리플레이 크기·안내 위치

NoticePopupLogic은 확인 콜백 전에 현재 알림 소유권을 해제한다. 복귀 Navigate의 KEEP_ONCE 재표시가 같은 레벨업 알림·보상 콜백을 재실행하던 경로를 차단했다. LevelUpCard 하위 테마는 던전 문맥에서도 블루스카이로 고정했다. 전투 패배 안내는 전체 화면 중앙에 1080×162로 배치하고, 탐험 진입 로딩 안내는 Maker·게시 공통으로 상단에서 제거하고 하단 가운데에만 표시한다. UI 재생성기도 일치시켰다.

수동 리플레이가 저장 표현 선택 뒤에도 300,000바이트를 넘으면 기존 ExplorationCheckpointStorageLogic으로 분할하고 모든 조각 저장 후 MANUAL_REPLAY_CHECKPOINT_1 소유 기록을 게시한다. plain·Packed8191·구조 사전 기록의 읽기와 runId/배치 지문 검증, 문의 조회·백업·삭제 예약을 함께 연결했다. 소유 기록 쓰기의 응답이 불확실하면 조각을 보존하고 읽기 확인으로만 재생 가능을 판단한다. 게시되지 않은 고아 조각의 새 자동 수거 정책은 추가하지 않았다. SharedEndgameStorageLogic은 크기 초과를 네이티브 호출 전에 반환하고 잘못된 JSON 읽기를 실패로 유지한다. 계정 aggregate 스키마·보상·영수증은 변경하지 않는다. 롤백 시 새 분할 기록의 읽기/삭제 코드를 유지해야 한다.

호스트 회귀는 8개 파일의 선택 범위 147건 통과(공용 overlay 96, 기존 replay 9, 새 분할 8, claim 재시도 12, 보관 backlog 4, 보관 commit 실패 1, 성장 응답 8, 탐험 진입 9). 새 분할 검사는 50만 바이트 한글, 전부 읽기, 부분 저장 실패, 소유 기록 ACK 유실, 손상·미지원 형식 보존, 삭제 재시도, 문의 조회와 기존 백업의 조각 보존을 실행한다. Maker map01에서 Navigate 완료 후 전투 알림 중심 오차 x/y=0·초상화와 양의 간격, 로딩 상단 공백·하단 중심 x=0·완료 후 단계 복원, 던전 문맥의 파란 레벨업 카드와 알림/보상 각 1회·종료 후 빈 큐를 확인했다. 표시 fixture의 ACK 전송은 보류 후 원복했다. 네이티브 코덱으로 504,794바이트 본문→504,818바이트 저장 표현·2조각의 무손실 재조립과 300KB 초과 쓰기 사전 거절을 확인했다. 빌드 오류/경고 0·런타임 오류 0; 기존 시작 성능 경고와 보스 초상화 없는 분리 지도 fixture의 경고 각 1건을 구분해 보존했다.

이 검증은 게시 DataStorage 쓰기·실제 운영 계정 재접속·이미 저장 실패한 과거 기록 복구를 실행하지 않았다. 기존 저장 형식 fixture의 읽기·쓰기 포트·재로드·재시도 호환과 Maker 표시/코덱 검증을 구분하며, 배포 준비 완료 판정은 하지 않는다. UI/DB 부록 16·02, Architecture_Guide, StateMachine_Matrix를 갱신했다. 수정 전 사본과 선별 근거는 시스템 임시 폴더 de-growth-replay-notice-Fh1FZh, 앞선 로딩 수정 사본은 de-dispatch-status-fWo1uh에 보관한다.


## 치료소 선택 안정성과 자동 탐험 공통 진행 (2026-10-12)

치료소 선택·해제는 장착된 카드 색상·선택 수·확인 상태만 갱신한다. 실제 스냅샷 변경에만 후보 정렬과 GridView/아바타 재바인딩을 수행한다. 자동 탐험은 전략 여부와 관계없이 ARRIVAL_WINDOW를 공통 노드 도착 처리로 해소한다. 휴식 자동 정비와 쿨타임 중 통과, RANDOM 도착 추첨·외부 점유·재진입 규칙을 공유한다. 사용자 확인에 따라 쿨타임은 기존 완료·거절 시점 기준을 유지한다. 같은 휴식 노드의 보급품 회복은 기존 소대별 최초 1회다. 자동 식량 고갈 정보 알림만 실제 표시 후 3초에 닫으며 선택/보상 콜백은 자동 실행하지 않는다.

SHOW_AUTO_SETTLEMENT는 확정 cargo를 공용 RewardSummaryUI로 전달한다. 구형 자동 완료 요약은 표시하지 않는다. 결산 확인 → 리그 결과(해당 시) → 완료 job ACK → 성장 큐 순서를 보존한다. ACK 응답은 화면 전환 세대·방문·job에 묶고, 오류 재시도는 보상 연출을 반복하지 않는다. 구형 빈 job.squadId는 snapshot.squadId로 읽는다. gold는 클라이언트 응답에만 더한 현재 잔액이며, 저장 키·스키마·보유량·영수증은 변경하지 않는다.

관련 호스트 회귀(카드 선택, 자동/수동 보상, 랜덤·휴식·자동 도착, 알림 수명, 공용 결산, 리그 후속/ACK, 자동 재생·연출) 통과. Maker map01 Navigate 완료 뒤 실제 카드 3개를 41회 선택·해제하여 refresh=0·identityStable=true·selectedYellow=true 확인. 성공/실패 자동 결산은 REWARD_SUMMARY 소유권과 원본 cargo, 구형 소대 ID 보존을 확인했고, 표시용 확인에서는 서버 ACK를 보류했다. 식량 안내 자동 닫힘과 분리 Run의 수동/자동 랜덤 추첨·점유·거절 후 동일 readyTick=90·새 추첨을 검증했다. 최종 빌드 1327건 중 오류/경고 0, 런타임 오류 0. 기존 STARTUP_SMOKE_WARN(ok=true) 성능 안내는 별도다. 실제 탐험 완주·운영 DB ACK 실패/재접속 시험은 실행하지 않았다. 기획 부록 10·16, Architecture_Guide, StateMachine_Matrix를 갱신했다. 사본·선별 근거: 시스템 임시 폴더 de-clinic-auto-parity-Y3bKss.

리플레이 용량 후속 조사: archive가 동결 지도·전체 소대 snapshot·environment(공유 보스 runtime 포함)·결정 기록을 함께 저장하고, 기존 압축기의 280000바이트 입력 상한을 넘으면 압축 후보를 선택하지 않는 경로를 확인했다. 따라서 481432바이트와 저장 제한 초과만으로 던전 진행 반복을 단정하지 않는다. 해당 run c99788377b184afb9a3f1a9bccb0f36c는 정산 이력은 남아 있지만 replayAvailable=false다. 원본 리플레이가 저장되지 않아 그 회차의 항목별 용량·진행 정상 여부는 실측하지 못했다. 별도 보관본 조회 probe는 완료되지 않아 중단했으며 저장/진행 명령을 보내지 않았다. 앞선 50만 바이트 분할 시험은 저장 코덱 fixture이지 실제 회차 크기의 근거가 아니다.

## 치료소 등록 확인 즉시 닫기 (2026-10-12)

`FacilityClinicUILogic.Confirm`은 유효한 선택을 배정 큐로 고정한 뒤 첫 요청 전에 선택창을 닫는다. 큐·요청 소유권은 팝업 상태와 분리하고, 닫힌 선택창은 응답·주기 갱신으로 다시 그리지 않는다. 등록 중 재선택을 막고 확정 실패는 남은 배정을 중단한다. 응답 유실은 기존 자동 조회 한도와 원래 요청 ID를 보존하며 치료소의 `같은 요청 재확인` 버튼으로 이어간다. 화면 이탈·ResetSession은 방문 큐와 소유권을 정리한다.

선택/등록 회귀 9건과 즉시완료·복구 한도·서버 등록 회귀 29건 통과. Maker map01의 `Navigate(OPEN_LIFECYCLE)` 전환 완료 뒤 분리한 표시용 사본과 전송을 보류한 probe로 `immediateClosed=true`, `hiddenBeforeDispatch=true`, `closedGridRefreshes=0`, `recoveryVisible=true`, `originalRequestPreserved=true`를 확인했다. 빌드 1327건 중 오류·경고 0, 런타임 오류 0. 실제 계정의 치료 등록·운영 DB 쓰기는 검증하지 않았고 저장 형식·서버 등록 규칙은 변경하지 않았다. UI 부록 16과 StateMachine_Matrix를 갱신했다. 사본·선별 근거: 시스템 임시 폴더 de-clinic-confirm-8CYBRV.

## 리그 결산의 검은 페이드 복귀 (2026-10-12)

즉시 복귀 수정의 상태값 확인만으로는 실제 렌더링 순간의 배경 노출을 배제하지 못했고, 사용자 관찰에서도 노출이 남았다. 앞선 wait(0) 반복을 20개 렌더 프레임의 증거로 해석한 기록은 정정한다. 사용자 요청에 따라 기존 StartupBlackout을 재사용하는 IllustratedLoadingLogic RETURN 모드로 교체했다. 0.25초 페이드아웃 → 완전히 검은 프레임 → 기존 Navigate/즉시 route로 내부 본부 구성 → 최소 2회 OnUpdate·0.15초 정착 → 0.25초 페이드인 순서다. 중복 요청은 합치며 다른 내비게이션·예외·5초 상한·세션 종료는 전환막과 입력 소유권을 해제한다. 기존 정산 ACK·보상·성장·시작/던전 로딩은 유지한다.

검은 복귀 8건·기존 로딩 38건·전환 30건, 총 76건 회귀 통과. Maker map01에서 Navigate로 순위 화면 소유권을 확인하고, 메인이 열린 뒤 alpha=1 검은 막이 화면 전체를 덮는 실제 렌더 캡처와 최종 메인 캡처를 확인했다. 캡처 때만 기존 STYLE 대기 포트로 검은 구간을 유지하고 즉시 해제했다. 별도 정상 속도 검증은 양수 wait(0.016) 관측에서 coveredRoute=true·settledUpdates=7·0.685초·inputReleased=true로 종료했다. 초기에 wait(0)을 쓴 검증 스크립트 assertion 1건은 프레임 양보를 보장하지 못한 probe 문제로 교정했으며, 교정 후 런타임 로그 오류 0·최종 빌드 1307건 중 오류/경고 0을 확인했다. 표시용 정산 입력을 사용했으며 실제 리그 ACK·보상 지급·DB 변경은 실행하지 않았다. UI 부록 16·Architecture_Guide·StateMachine_Matrix를 갱신했다. 사본·선별 로그·캡처 경로: 시스템 임시 폴더 de-league-black-return-2aciqK.


## 튜토리얼 후 창고 뒤로가기 복구

대원 상세가 숨긴 공용 CloseButton을 창고가 다시 활성화하지 않아 뒤로가기와 같은 대상의 활성 상태를 검사하는 ESC가 함께 막혔다. WarehousePresentationLogic.ApplyHeader의 창고 활성 분기에서 Entity.Enable을 복구한다. 비창고 표시 정책·ButtonComponent 입력 제한·하위 창 우선 닫기는 유지한다. 원본 로그의 튜토리얼 완료와 창고 방문 깊이 1은 정상이며, 별도의 경고 로그가 이 차단의 직접 원인은 아니다.

창고 32건·기존 방문 이력 4건 회귀 통과. Maker map01에서 등록 Navigate로 대원 상세 → 스카우트 → HOME → 창고를 거쳐 숨김 상태가 true로 복구되는 것을 확인했다. 실제 연결된 ButtonClickEvent와 별도 네이티브 Escape 입력 모두 RESTORE_L_HISTORY → PRODUCT_HOME, 깊이 0을 확인했다(WAREHOUSE_BACK_BUTTON_PASS / WAREHOUSE_BACK_ESCAPE_PASS). 최종 빌드 오류·경고 0, 교정 후 검증 구간 런타임 오류 0이다. 최초 probe는 구형 BackArrow 자식명을 가정해 assertion 1건이 났으며 실제 ThemeIcon으로 교정했다. 6탭 반복 probe는 완료 전 중단하여 전체 통과 근거에서 제외했다. 계정 초기화·검증용 영입/아이템 변경 명령은 없고 저장 형식·서버 로직은 변경하지 않았다. UI 부록 16·Architecture_Guide를 갱신했다. 수정 전 사본과 선별 로그: 시스템 임시 폴더 de-warehouse-back-5jcwio.


## 휴식 노드 매 진입 정비

휴식 쿨타임과 파티·노드별 보급 1회 제한을 제거했다. 실제 이동 후 재진입마다 HP·보급품·흔적 회복을 적용한다. 선택 필드 restArrival(nodeId·sequence)는 같은 도착의 반복 처리를 막고 다음 실제 이동 때 해제된다. 구 restNodeCooldowns/restSupplyClaimed는 보존하고 제한으로 읽지 않는다. 패배 후 안전 복귀 이동도 휴식은 도착 즉시 처리하며 다른 위험 노드의 생략은 유지한다. 안내는 restArrivalSequence에 따라 다시 표시하고, 수동 확인은 로컬 닫기·실시간 자동은 3초 자동 닫기를 사용한다. 다른 노드 쿨타임과 탈출 포트 규칙은 유지한다.

관련 Python 회귀 84건(재진입·중복/실패·구형 필드 보존·실제 EncodeData 재로드·수동/자동 도착·투영·안내/자동 닫기), 로케일 카탈로그 9건과 변경 행 6언어 열 검사를 통과했다. Maker map01에서 분리 Run의 수동·자동 반복 6회 보급 100·쿨타임 0·HP 20→50%, 중복 회복 방지·구 필드 보존·작성 EncodeData 후 재로드를 확인했다(REST_EVERY_ARRIVAL_SERVER_PASS / CODEC_PASS). Navigate RESUME_MANUAL 소유권 후 표시용 입력으로 같은 휴식 노드 안내 재표시와 확인 후 반복 응답 무시, 자동 안내의 실제 3초 닫기를 확인하고 컨텍스트·임시 job ID를 원복했다(MANUAL_UI_PASS / AUTO_UI_PASS). 최종 빌드 오류/경고 0·런타임 오류 0이며 기존 STARTUP_SMOKE_WARN(ok=true) 1건은 별도다. 처음 저장 회귀의 빈 환경 fixture가 CopyJsonSafe에서 생략되는 문제는 실제 형식처럼 schemaVersion을 보충해 재검증했다. 실제 운영 계정 사본·DataStorage 쓰기/재접속은 미실행이며 계정 초기화·보유품 변경 명령은 없다. GDD·부록 02/06/10/16·Architecture·상태표·DATA_EDIT_HERE와 도움말/재생성 번역을 갱신했다. 근거·원본 사본: 시스템 임시 폴더 de-rest-every-arrival-quNahe.


## 패퇴·정산 후 공유 보스 상태 오류 반복

08:54:03 정산 완료 직후 보관된 ENGAGED 공유 보스를 PlayerRunStateComponent.OnUpdate가 계속 진행해 channels=nil 오류가 155회 반복됐다. CommitRunClaim/FinalizeEphemeralSettlement의 JSON 사본은 빈 channels/owned를 생략하지만 기존 State가 부모 테이블 존재만 검사했다. OnUpdate는 FINISHED_UNCLAIMED·CLAIMED 또는 기존 IsPlayerTerminalForSettlement 판정에서 프레임 누적·복구 대기를 해제하고 정산 보관본을 변경하지 않는다. CombatStatusLogic.State는 누락된 빈 channels/owned를 보충하며 기존 효과·소유 행·instanceSequence를 보존한다. 실제 공유 전투 재개 검증에서 추가 재현된 빈 cooldownUntil 누락은 HeadlessCombatActionLogic.StepUnitsAdvanceUnit에서 복구하고 기존 종료 틱은 유지한다. 저장 키·스키마·지급/영수증 정책은 바꾸지 않았다.

호스트 회귀 136건 통과(런타임/JSON 호환 12, 프레임 시계 20, 상태·스킬 49, 준비 11, 전이 21, 복구 23). 수정 전 channels·owned 오류와 정산 후 프레임 실행, 쿨타임 누락을 먼저 재현했다. 실제 정산 메서드의 보관 사본을 600프레임 처리해 결과·영수증 불변을 확인했고, 구형 생략 필드의 JSON 로드·복구·효과 만료·쿨타임 선택을 확인했다. Maker map01의 두 번째 검증 사이클에서 실제 상태 처리와 네이티브 JSON 코덱, 카탈로그/파티 생성기를 거친 분리 히든 보스 참가·복구 후 5틱을 통과했다(COMBAT_CHANNELS_CODEC_PASS / HIDDEN_BOSS_PRUNED_RUNTIME_PASS). 프레임 본문은 현재 작성 소스 그대로 격리 facade에서 6종 종료 상태·600회 실행했고, 실제 계정 Entity는 저장 준비 여부의 읽기 출처로만 사용했다(BOSS_TERMINAL_FRAME_BODY_PASS). 계정 컴포넌트나 Payload를 바꾸지 않았다. 최종 빌드 오류/경고 0·런타임 오류 0이며 기존 STARTUP_SMOKE_WARN(ok=true, 6970ms) 1건은 별도다.

첫 Maker 입력의 괄호·HP 원본 누락·잘못된 테마는 fixture 오류로 교정했고, 생성된 아바타 대신 기존 고정 fixture 외형을 사용했다. 첫 실제 틱에서 발견한 cooldownUntil 오류는 제품 코드와 회귀를 추가한 뒤 새 사이클로 재검증했다. 실제 튜토리얼 전체 재주행·운영 계정 사본/DB 저장·재접속은 검증하지 않았다. 검증용 계정 초기화·보상 지급은 실행하지 않았다. Architecture_Guide·StateMachine_Matrix·던전 부록 10을 갱신했다. 선별 로그·원본·분리 probe: 시스템 임시 폴더 de-combat-channels-wiK8PN.
