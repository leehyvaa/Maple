# 연속 검토 제어 기록

갱신: 2026-10-02. 웹 전체 리뷰·정기 점검은 종료됐으며 이번 요청은 R029/R037/R082/R089의 로컬 재확인만이다.

현재 `feature/ui5`, HEAD `71e45ff44f546d067b8ea855bb78f80f2e377345`; 시작 작업 트리는 clean이었다. R037 projector 두 메서드와 R089 최초 HOME 복구 한 메서드를 최소 수정하고 관련 격리 회귀를 통과했다. R082는 기존 가드·부록17 계약과 격리 실행으로 이미 해결됨을 확인해 수정하지 않았다. R029는 미확정 차단이며 제품 변경·거부된 쓰기 재시도 없음. 관련 기획 두 문서와 회귀·등록 목록을 함께 갱신했다.

실제 Maker UI/RPC/영속 저장은 미검증이다. root가 Play를 호출하지 않았는데 edit→play로 바뀌었으며 단독 사용·테스트 계정/저장소 격리 질문은 미응답이다. R029 독립 세션의 월드 조회는 승인 정책으로 거절됐고 재시도하지 않았다. 그 세션의 필수 UI 문서 전문 출력도 잘려 최신 의도 대조를 중단했다. 다음 최소 행동은 사용자가 격리·Maker 소유권을 확인한 뒤 R037/R089의 Refresh/build/실제 경로를 확인하는 것이며, R029는 별도의 실제 네이티브 입력 증거와 승인 조건이 먼저 필요하다. 자동 리뷰 재개 없음.

상세 결과·네 독립 모델/세션 지문은 시스템 임시 `de-local-review-20261002-NgG4X6`에, 장기 판정은 [Status](Continuous_Review_Status.md)의 2026-10-02 항목에 있다. 아래는 당시 이력이며 과거 PASS를 현재 제품 전체 PASS로 해석하지 않는다.

## 이전 작업 (2026-09-19 이력)

- 현재 ID `RUN-HISTORY-CODEC-COMPATIBILITY-20260919 / BOOTSTRAP_COMMIT_ACK / LEGACY_OWNER_COPY`: **가설 기각·회귀 확장 유지 / 최종 작업 트리 검사 마감 / 엔진 미검증**. 이번 후속은 새8-key 조사로 넘어가지 않고 이전 마감 공백을 종결한다. 제품·UI 최적화 변경0, 기존 UI 회귀의 catalog/README 등록1건만 보완했다.
- branch `feature/ui4`, HEAD `77cff9732c4984f0be1bec7742d52005cd2dbd86`. 이번 시작 시14경로가 이미 staged였으며 빈 index를 요구하지 않고 기존 index/패치를 그대로 보존했다. TEMP `de-final-tree-20260919-rddm1rw8/baseline.json`·whole_tree_baseline.json에 Git 관리/비무시9133파일 SHA를 보존했다. 이전106파일도94개 바이트동일·12개 변경분류·유실0이다. 본 에이전트 Git 변경0.
- 코드 근거: Batch:81-125는 목적지 foundCount==0일 때만 구주소를 읽고 원본을 staging한다. Stage:40-67과 Manager:254-301은 legacyOwnerCopy:13+codecRewrite:1+publicOwnerId:1을 중복 없는13-key 단일 commit으로 수집한다. Batch:128-145는12개만 ACK되어도 BOOTSTRAP_WRITE_0, 실패 뒤 요청·일반/자동 저장은 계속 차단된다.
- 새11사례: 정상1, 오류1000004/예외×DB 미반영/전체 반영4, RunHistory 또는 값이 그대로인 Resources ACK 누락×미반영/전체 반영4, 원본/목적지의 필수 Resources 누락2다. 원본 쓰기/삭제0·모든 원문 보존, 목적지 부분 계정의 구주소 혼합 금지, 미반영 때만 새 세션에서1회 재복사를 확인했다. native 결과는 호스트 주입이다.
- 실행: 직전 bootstrap7메서드/22사례(ad9df0/session40418)는38입력이 같아 재사용했다. 이번 현행 기록 코덱7메서드34.247초·체크포인트4메서드4.029초 모두PASS(e077ed/session92622/3c94f1),220입력 실행 전후동일. UI 회귀2검증구간 및 실제 실행기PASS(08ab97). 목록105개는 실행 개수가 아니며 호스트 전체 스위트/Maker 미실행이다.
- [기존 증거와 final_tree_completion](ReviewEvidence/2026-09-19/run_history_bootstrap_owner_copy_verification.json). bootstrap SHA `44c7fe0f089b0644dfaf083eaec5bcfc255852bf466bc187b590e1d57fa05748`, 코덱 SHA `e1c13425f659e7760d559e25c8b9cb6109168fbd2ef700c4b61306c8a7957fbf` 유지. staged/unstaged/HEAD diffcheck·문법·전체 catalog/README·기존 기록/지침14개 보존을 검사했다. 과거6+4의196입력은 역사적 기록이며 이번220입력/11메서드 실행과 구분한다.
- 상태 소유권/한계: 원본은 바이트 동일, 목적지13도메인은 의도한 publicOwnerId 보충 외 전체 논리값 동일이다. 이미 저장된 목적지는 새 로드 후 바이트도 동일·추가 쓰기0이며 원본의 구 TEXT는 남는다. 합성13-key/기록3건 입력이고5/8-key 확장·다른 도메인 의미 검증/변환·native JSON/IO/List ACK·타이머/kick/훅은 포트다. 실제 재접속·native 원자성/가시성 보장으로 확대하지 않는다.
- 다음 행동 하나: 같은 코덱 호환 ID에서 구8-key(legacy5+Inventory/PendingJobs/RunHistory) 입력의 실제 AccountInitializationLogic.BuildExpansionPayloads→누락5도메인 추가→CODEC_UPGRADE→최종 검증/단일 commit을 좁게 연결한다. 완료 기준은 기존 기록/원본 보존과 확장 값의 검증 전 무쓰기 새 근거다. 이번13-key 실패표와 기존 크기/순서는 새 변경 없이 반복하지 않는다.
- 문서 영향: 게임 문서 영향 없음, 시험 README/catalog 및 Control/Status/기존 증거만 수정했다. 이전3eae9a의 예상 외부 파일 집합/빈 index 가정은 실제 소유권·SHA 비교로 대체했다. 새 회귀 누락의 Unclassified test를218257로 재현해 실행기 변경/시험 제거 없이 수정했다. 임시 검사기의 ignored 지침 조회·셸 한글 표식 처리도 정정 후25항목PASS(568f64/session43326). 정책 보류 유지·정체0·위임0·Maker 미실행.

## 직전 게임 계약 (이력)

- `GAMEPLAY-CONTRACT-UNIFICATION-20260917` 완료: 당시 호스트78/78·Maker5 미실행(세션48911/71c9dd). [구현·검증 보고서](Reviews/2026-09-17/gameplay_contract_unification.md), 백업 `de-contract-unification-20260917-rlgj65b8`. 승급 이전/후보 선택과 닫기·강제종료의 이전 성격 유지, 첫 정상 탈출의 임무 업적 선택 보상, 코스메틱의 성격 독립, 수동/자동/AI 라이벌의 실제 가방 약탈 계약을 유지한다. 손실 증거만 있는 구 가방을 추측해 재지급하지 않는다.

## 직전 호스트 검증 (이력)

- `HOST-REGRESSION-71-20260917` 및 `CHARACTER-META-WALLET-REPLAY-20260917` 완료. 당시 전체71/71, 메타4/4(24하위 사례), 세션91456/3d3dfb. [Status](Continuous_Review_Status.md), [선택 출력·그룹 집계](ReviewEvidence/2026-09-17/host_71_verification_91456.json), [감사 보고서](../Architecture_Audit_Report.md)에 원인·변경·제약을 보존한다.
- 당시 feature/ui4, HEAD df611da6 위 미커밋 상태다. 로그 `de-review-20260917-9g7q86_d`/`de-worker2-regressions-20260917`. 현재 전역 통과의 근거가 아니며 일반 우편 보관·자동 장비 예약 정책 보류와 엔진 미검증은 유지한다.

## 직전 작업 (이력 — 아래 다음 행동은 당시 기록)

- `GENERAL-SHOP-PURCHASE-RETRY-20260915 / COSMETIC` 기각·종결. 영구 소유·저장 실패・영수증 정리 후 재구매 로컬12사례는 Status의 2026-09-17 04:06 UTC 항목(217d8e/b9b264/cb2e88)에 있다. 당시 baseline은 시스템 임시 `de-cosmetic-review-adtqyu4s/baseline.json`; source 집합 SHA 및 당시 외부 UI 변경 보존 범위도 Status를 따른다.
- 에너지 종결·일반 상점 이력 수명·자동 장비 예약 정책 보류와 [UNSTAGED 감사 종결](Reviews/2026-09-15/Unstaged_Change_Review_20260915.md)을 유지한다. 과거 worker `/root/donation_guard_check`의 결과는 Status에 있고 남은 행동 없음이라는 이전 기록을 보존한다. 현재 worker 상태 확인으로 주장하지 않는다.

## 이전 완료 항목

| 항목 | 현재 상태 | 다음 루프 처리 |
|---|---|---|
| `FACT-OUTBOX-DRAIN-SET-BOUNDARY-20260914` | **REJECTED / 로컬6사례+생성/복구 코드근거·엔진 미검증** | ACK/정리 집합 동일, 정상 중첩·초과 생성/병합 없음. 기존 비정상 저장본은 출처/복구정책 확보 시만 재개. |
| `MANUAL-SETTLEMENT-FACT-FAILURE-20260914` | **DONE / 새회귀4·기존실패7·수동12/자동12 로컬검증 / 엔진미검증** | legacy 배열 정규화를 detached draft에도 적용, fact소실 방지·거절복원/재로드/중복 보존. 새반례만 재개. |
| `ACTIVE-RUN-SERIALIZATION-IDENTITY-20260914` | **REJECTED / 표현4사례·동시성 국소검증** | bytes는캐시/dirty 감지에 영향, codec·요청·재개 의미결과 보존. layout/alias 지문은필드/카탈로그. 새반례만 재개. |
| `INVENTORY-BLOCKED-SETTLEMENT-20260914` | **REJECTED / 자동8+수동10사례·엔진 미검증** | 자동 rollback/재계산과 수동 저장cargo 재개를 구분. 중단/공간/최종 실패·재로드·연습·중복 보존. Matrix49 사실 정정, 새 반례만 재개. |
| `PRACTICE-SETTLEMENT-FACTS-20260914` | **REJECTED / 로컬9사례·엔진 미검증** | 연습경제/XP/목표제외·history/경력/충성도기록·실패재로드/중복보존. 기존STANDARD fact Drain 구분. 새 반례만 재개. |
| `AUTO-TAKEOVER-CANCEL-BOUNDARY-20260914` | **DONE / 로컬16사례+기존23tests / 엔진 미검증** | 행동 전 live 인계의 취소 환불 우회 차단. 최초수동/명시복구·실패복원/재로드 환불1회 보존. 새 반례만 재개. |
| `AUTO-TAKEOVER-COMMIT-BOUNDARY-20260914` | **REJECTED / 로컬24사례·native 미검증** | 일반/리그 즉시·예약/마지막ACK의 실패복원과 재로드ActiveRun복구, 상태/비용 보존. 현재NONE·미종료 입력, 새 반례만 재개. |
| `AUTO-START-COMMIT-BOUNDARY-20260914` | **REJECTED / 로컬7사례·native 미검증** | 소비 후 frozen/live/최종 저장 실패 복원 및 재로드 재시도의10소비·job/영수증 일치 확인. 현재job/영수증 보존 경계, 새 반례만 재개. |
| `AUTO-CANCEL-REFUND-BOUNDARY-20260914` | **REJECTED / 로컬6사례·native 미검증** | 지원 비-live 취소의 두 도메인 복원·환불1회·불완전ACK 차단/재로드 확인. 신규 live는 거절 유지. 새 실제 반례만 재개. |
| `AUTO-SETTLEMENT-ATOMIC-BOUNDARY-20260914` | **REJECTED / 로컬5사례·native 미검증** | 정산7도메인의 변경키 단일 Transact전달·일반실패복원·불완전ACK차단/재로드재시도 확인. 별도 archive와 후행Drain을 구분. 새 부분저장반례만 재개. |
| `AUTO-ACK-SESSION-CLEANUP-20260914` | **REJECTED / 로컬6사례·업무예외 차단 유지** | 삭제 실패 뒤 job 재노출/중복 없음. 고아 청크 자동청소 미구현·예외 후 fresh load 필요는 명시 한계. 새 실제 도달성/저장반례/복구정책만 재개. |
| `AUTO-META-RECEIPT-LIFETIME-20260914` | **DONE / 로컬4회귀 / 엔진 미검증** | ACK된 자동 작업의 누적 표식을 다음 메타 처리에서 정리. 현재 jobId/legacy 슬롯·누적 경력 보존, 실패 복원·용량 경계 통과. 새 소비/재삽입 경로·실패 반례만 재개. |
| `EXPEDITION-META-REEXPOSURE-20260914` | **REJECTED / 실제 finalize 포함 로컬4사례** | 수동 lastRun표식·자동 replay 제거로 중복 없음. inline replay 저장본의 도달성·지원 계약 확보 시만 같은 ID 재개. |
| `CHARACTER-META-RESPONSE-REFRESH-20260914` | **REJECTED / 코드·로컬2사례 / 엔진 미검증** | 선택 저장 이후 응답 갱신 false·재시도·복구에서 선택/영수증 보존. native timeout·불확실 ACK는 미검증. |
| `PROMOTION-CHOICE-STATE-20260914` | **DONE / 로컬10사례 / 엔진 미검증** | 보존된 과거 선택 ID의 후속 승급 후보 소비 방지. 영수증 소실 후 세대 결합·과거 복구는 정책 보류. |
| `PROMOTION-OVERFLOW-CLAIM-20260914` | **DONE / 로컬22사례 / 엔진 대기** | 실제 이월 XP 적용·숙련도 미재지급·성장offer 생성. 과거손실 보상은 정확한 기록·정책 필요. |
| `PROMOTION-AUTO-OCCUPANCY-20260914` | **DONE / 로컬14사례 / 엔진 대기** | 자동 점유 승급 가드 한 조건 추가. 정상/보존 중 재전송/실패 복원 유지. 실제 공존 저장본 복구는 정책·자료 필요. |
| `UNSTAGED-REVIEW-20260913 / LOOP-BATCH-2` | **DONE / 63개 변경 유지·검증 도구/기록 2건 보완** | 로컬 105 methods 및 Maker 한정 4그룹 확인. 전체 저장/RPC 검증으로 확대하지 않으며 관련 새 근거 없이 반복하지 않는다. |
| `RETIREMENT-CLAIM-RETRY-20260913` | **DONE / 로컬6사례 / 엔진 대기** | 완료job은중복wallet억제/unlink유지. 정상영수증정리·최초실패복원 검증. 과거피해복구보류. |
| `RETIREMENT-AUTO-OCCUPANCY-20260913` | **DONE / 로컬10사례 / 엔진 대기** | 자동점유 은퇴시작 guard확장, 정상/retained/저장false보존. 과거공존복구정책보류. |
| `FACILITY-UPGRADE-RETRY-20260913` | **DONE / 로컬8사례 / 엔진 대기** | 완료receipt 차감전검사·시설/목표레벨비용키. 양방향원장정리/실패복원/기존max오류 보존. |
| `LIFECYCLE-START-RETAINED-RETRY-20260913 / EVICTED_START_RECEIPT` | **DONE / 로컬7사례 / 엔진 대기** | 신규job별비용키. 실제64/65소실·legacy·실패retry 전후 검증; retained기각은 유지. |
| `LIFECYCLE-START-RETAINED-RETRY-20260913` | **REJECTED / 소스·계약** | 정규화 후 보존된 시작 요청은 변경 kind/character에도 새 job·추가 비용 없음. 선행 schema 정규화와 응답 차이는 구분. |
| `LIFECYCLE-CANCEL-REFUND-BINDING-20260913` | **DONE / 로컬5사례 / 과거피해복구 DEFERRED** | 환불을서버job별별도namespace로결합. 동일job재전송/실패복원/옛receipt보존. 엔진대기. |
| `SCOUT-INSTANT-JOB-BINDING-20260913` | **DONE / 로컬5사례 / 엔진 대기** | 비용 영수증만으로 다른 남은대기 종료 거절. 같은 완료job·실패retry·자연완료 보존, 영구ID정책 아님. |
| `SCOUT-INSTANT-DEADLINE-20260913` | **DONE / 로컬11사례 / 엔진 대기** | 만료 RUNNING은 티켓 없이 기존 수령. 정상 즉시완료·완료 재전송·수령/저장실패 복원 유지. |
| `PROMOTION-ACCELERATOR-DEADLINE-20260913` | **재활성 (2026-09-29)** | 2026-09-14 폐지했던 승급 가속을 '승급 즉시완료권'으로 재활성했다. Application은 PendingJobs+Resources 원자 저장으로 1장을 소비한다. 회귀 `promotion_accelerator_deadline_regression.py`가 현행 계약(1장 소비·단일 저장·재시도 무중복)을 검사한다. |
| `AUTO-SETTLEMENT-FINAL-RETRY-20260913 / MIXED_LEGACY_JOB_INPUT` | **입력선택 확인 / 도달성·복구정책 DEFERRED** | 실제5입력. 정상 forward생성근거 없음. 실제저장본·버전/codec경로·지원복구정책 확보 시 재개. |
| `AUTO-SETTLEMENT-FINAL-RETRY-20260913` — 정상 완료 저장 후 응답 유실 | **REJECTED / 종결 유지** | 완료job·보상 원자저장/duplicate 유지. 혼합입력 후속과 구분. |
| `LEVELUP-COMMIT-RETRY-20260913` — 레벨업 저장·같은 offer | **REJECTED / native 순서 DEFERRED** | 단일Characters/Transact원자성 및 로드상태별중복분기 확인. timeout완료·재접속read순서 공식/실증근거 필요. |
| `AUTO-LEVELUP-REPLAY-20260913` — 실제 레벨업 후 auto 재정산 | **REJECTED / 코드·계약** | 저장된 blocked checkpoint→일반 레벨업→동일 job claim은 현재 상태·XP receipt 보존. 다른 mutation 장기 누적은 미검토. |
| `GROWTH-POLICY-AUTO-20260913` — CLAIMABLE 성장 설정 | **REJECTED / 허용 시점 DEFERRED** | setter는 frozen 전투·XP 스탯 결과를 소급 변경하지 않음. 점유 중 설정 허용·방침 적용 시점은 명시 정책 필요. |
| `RELEASE-RESERVATION-FAILURE-20260913` — 예약 후 로스터 거절 | **REJECTED / 재시도 정책 DEFERRED** | 자산 보존·비거래 pending·고아 복구 확인. 실패 action 재사용/응답 통일은 명시 정책 필요. |
| `RELEASE-AUTO-OCCUPANCY-20260913` — 자동 미정산 대원 방출 | **REJECTED / 코드·계약** | 예약 전후/로스터 제거/연결 해제 모두 기존 점유 검사. 새 가드·시험·GDD 변경 없음. 예약 실패 후 복구는 별도 현재 단위. |
| `INJURY-FACILITY-COMPLETION-20260913` — 자동 미정산 대원 치료 시작 | **DONE / 엔진 대기** | 치료 시작 점유 가드7행. 동일 회귀6methods/20scenarios 전후 확인. 기존 공존 저장본 복구는 정책 보류. |
| `INJURY-REMEDY-RETRY-20260913` — 회복제 실패·재전송 | **REJECTED / 정리 후 계약 DEFERRED** | 보존 중 중복 약속은 구현과 일치. 정리 뒤 no-op 보장 범위·서버 만료 처리는 미정. caller 자동 재전송 없음; 영구화/스키마 임의 변경 없음. |
| `SKILL-MASTERY-SPEND-20260913` — 배치 소비 후반 거절의 부분 적용 | **REJECTED / 코드 분석** | 전체 plan 검증·분리된 character 초안·성공 후 게시. 새 테스트/코드 변경 없음. shared-state 새 호출자만 재개 조건. |
| `SKILL-FRAGMENT-EXCHANGE-20260913` — 조각 교환 실패·재전송 | **제품 가설 기각 / 검증 의존성 보완 DONE** | 2026-09-18 진화 Catalog 로드 보완 후 기존4메서드/25사례 통과. 과거 성장 문서 정정 유지. 엔진 미실행. |
| `ENGRAVING-REFINE-RETRY-20260913` — 완료 정제 보호 비용 재차감 | **DONE / 엔진 대기** | 동일 회귀 전후 5 methods/18 scenarios 확인. 완료 action은 비용 전에 반환. 엔진 미실행. |
| `INVENTORY-DISMANTLE-COMMIT-20260913` — 재화 영수증 정리 후 분해 재지급 | **DONE / 엔진 대기** | 동일 회귀 전후 확인, 5 methods/11 scenarios 통과. 완료 분해는 지급을 재호출하지 않는다. |
| `OBJECTIVE-CLAIM-CACHE-20260913` — 조기 반환 캐시 변경의 진행/지급 영향 | **REJECTED / 문서 정정** | 선정한 3개 사례에서 재계산·후속 게시 확인. 복원 불가능한 새 입력·새 소비 경로만 재개 조건. |
| `OBJECTIVE-CLAIM-CYCLE-20260913` — 서로 다른 도메인 주기의 수령 상태 삭제 | **DONE / 엔진 대기** | 로컬 5 methods / 12 scenarios 통과. 도메인별 주기 보존, 정상 경계·복원·재시도 확인. native partial 저장·실제 재접속은 미검증. |
| `MAIL-CAMPAIGN-REVOKE-20260913` — 철회 후 재접속 조회 장애 | **DONE / 엔진 대기** | 고유 로컬 회귀 11개 및 기존 로그인 11개 통과. 조회 장애는 로그인 시도 종료, 정상 재접속에서 재반영. 실제 Maker/저장/재접속은 미검증. |
| `MAIL-PERSONAL-ACK-20260913` — 템플릿 퇴역 뒤 개인 배송 ACK | **DONE / 엔진 대기** | 동일 회귀 전후 검증 완료. 실제 Maker/native 저장/재접속·동시 실행은 미검증. 새 반례·관련 변경만 재개 조건이다. |
| `MAIL-WORKING-COPY-NORMALIZATION-20260913` — 우편 명령 정규화 | **DONE / 엔진 대기** | 기존 NormalizeData 수정 보존. 이번 GeneralMail 변경 위에서도 7/7 확인했으며 새 반례 없이 재개하지 않는다. |
| `NPC-CMD-NORMALIZATION-20260913` — NPC 명령 정규화 결함 | **DONE** | 관련 새 증거가 없으면 건너뛴다. 분석·수정·검증·문서 반영 완료. |
| `UNSTAGED-REVIEW-20260913` — 이전 루프의 미스테이지 변경 검토 | **DONE** | 시작 시 39개 변경의 근거·구현을 검토. 타당한 변경 유지, 새 탐험 전 리그 정산 보존 누락 보완. 관련 새 증거 없이 동일 수정·검증을 반복하지 않는다. |
| NPC 목표 캐시의 pending NONE 차단 완화 | **DEFERRED / 별도 최적화** | 명령 정규화 미완료로 취급하지 않는다. 단순 조건 완화는 금지하며 독립 영역으로 이동한다. |

완료 근거: [NPC 명령 정규화 보고서](Reviews/2026-09-13/NPC_Command_Normalization_Review_20260913.md). 현재 코드의 원문 SHA-256과 실제 Maker 로그 발췌는 [검증 증거 JSON](ReviewEvidence/2026-09-13/npc_command_normalization_maker_review_20260913.json)에 있다. HEAD만으로 판정하지 않는다. 검증 대상은 `feature/ui2`, HEAD `2c3c667075d8e500de66adf7736f255ee0de9846` 위의 미커밋 작업 트리였다.

미스테이지 변경 검토 근거: [완료 보고서](Reviews/2026-09-13/Unstaged_Change_Review_20260913.md). 새 수동 탐험 전 리그 보존을 포함한 최종 코드·검증 범위가 권위이며, 과거 기록의 “별도 저장 없음”을 출정 직전 보존 경계에 적용하지 않는다.

## 재검토 조건

회귀의 새 실패·사용자 재현, 실제 계약에 관련된 변경, 기존 판정을 뒤집는 새 실행 증거에서만 완료 항목을 다시 연다. NPC는 정규화/전략/ApplyCommand, 리그 보존은 완료 run/결산/출정 저장 경계가 해당한다.
파일 해시는 관련 diff를 확인할 단서다. 무관한 변경·새 대화·모델·문맥 축약·기록 시각·과거 미확정 표시는 재개 근거가 아니다. 같은 입력과 의존성이면 결과를 재사용한다.
새 증거만 짧게 기록하고 과거 보고서/성공 로그를 복사하지 않는다. 같은 자료에서 근거가 늘지 않으면 Contract의 정체 기준에 따라 범위를 줄이거나 보류한다.

## 이어갈 때 지킬 범위

- DONE은 각 보고서에 명시한 변경 범위의 판정이다. 프로젝트 전체·출시·실제 저장 장애 및 재접속 검증 완료를 뜻하지 않는다.
- 기존 정상 코드와 미커밋 변경을 보존한다. UI 최적화와 기획·밸런스 변경은 제외하며, commit/amend/push/staging을 하지 않는다.
- 다른 항목의 이력은 [연속 검토 상태](Continuous_Review_Status.md)에서 필요 부분만 확인한다. 이전 루프의 전체 미완료 목록을 이 파일에서 새로 확정하지 않는다.
## 지침 로드 기록

최초 원문 로드 2026-09-13 T37/10942b. 이번 재개에서 아래14개 SHA가 모두 일치했다(a862d3). AGENTS·Foundation·scripting의 기존 기록을 복원하고 Any·verify·datastorage 원문을 다시 읽었다. 동일 Foundation 전문과 무관한 도메인 스킬은 반복하지 않았다. HttpService.d.mlua:19-21의 table 계약 guard를 유지하고 UserDataStorage.d.mlua:100-103의 TransactSetAndWait 인자/결과를 직접 확인했다. 엔진 정의·any 시그니처 변경 없음.
| 경로 | SHA-256 |
|---|---|
| `AGENTS.md` | `5b67c62513d43ffde862ec9566e120cc07c01a69ad9981960dc399fc0fddc54a` |
| `.agents/skills/msw-general/SKILL.md` | `021033eb72af05e5b4e2101500d6e53b073a2f3abd252a01817a20c89d4f78d1` |
| `.agents/skills/msw-ui-system/SKILL.md` | `25df9ddf9b999c906cf16156bc59750a01cb23d64bbb85778203414d129ce10f` |
| `.agents/skills/msw-general/references/platform.md` | `d9809ff10f5a27e63bafe27559d6766d6b678859f3469cf402e9e990fa25d400` |
| `.agents/skills/msw-general/references/workspace.md` | `b3788c99515851fb711437959c38b568126e920721ce89a1da9984f8737025fc` |
| `.agents/skills/msw-general/references/entity.md` | `e8d88df019eed382117b1a9f429ccf188e65ca41f65e116c5c715d2a2af2e1b7` |
| `.agents/skills/msw-general/references/authoring.md` | `7a3a7ed7a5b1c53e19535bbc61dfbcba8034089453235d15dd8d15ad7076e29f` |
| `.agents/skills/msw-scripting/SKILL.md` | `0c1745418a36dacdecec25abde98b8e15caa8a4d8dd4690dff12879da0fcb37f` |
| `.agents/skills/msw-scripting/references/verify-checklist.md` | `786b43fc22471d67d06dbb9e02d3400796ad822dedf2207e4d745f6ee1df01dd` |
| `.agents/skills/msw-scripting/references/datastorage.md` | `5e7d49f2d4e444c660d32f134e11b433cf5a65e77fab8f0a0d5a637d8a033312` |
| `Docs/Operations/Any_Parameter_Migration.md` | `e5ba4dbd2c0dc40acca9b434c265fb25c242a10b4a6d87d94803ad8b108d98fe` |
| `.agents/skills/msw-packages/SKILL.md` | `0eec1cb46e35de485693f7d2b3bd2ad0c0c9e3a99aec05c99c06ab682ce46809` |
| `.agents/skills/msw-combat-system/SKILL.md` | `5c23a667f0d8a7d8cd3a52cb98cd7d01cac5066d467b30c308089f3c05ccc717` |
| `.agents/skills/msw-general/references/dataset.md` | `afbb15ffd02b7254c9d5a9eae381203415e262de48c73bb18dbcb1c44368225e` |

핵심 제약: UI 최적화·기획/밸런스 변경 제외. commit/amend/push/staging/branch 전환/reset/clean 금지. 시작 변경과 타 세션 작업 보존. Archive·지침·스킬·자동화 설정 수정 금지. 구조 파일 builder 사용, Environment/.d.mlua·codeblock·directory·common 메타데이터 보호. any 작업은 지정 규정 선행. 이번 대상은 탐험 저장/복원 경계이며 UI 구조 변경 없음.
실행 환경: 호스트 로컬 파일 도구와 공식 MSW 스킬을 사용하고 런타임 검증은 Maker MCP로 수행한다. 후속 작업은 실제 사용자 지시를 따른다.
