# 연속 검토 제어 기록

갱신: 2026-09-17 KST. 후속 사용자 명시 요구에 따라 승급·첫 탈출 업적·코스메틱·탐험 가방 계약을 통일했다. 아래 과거 검토의 선택 보류/기능 폐지 판단을 현행 계약으로 사용하지 않는다.

## 현재 작업

- 현재 ID `GAMEPLAY-CONTRACT-UNIFICATION-20260917`: **DONE / 전체 호스트 78/78 / 엔진 미검증**. [구현·검증 보고서](Reviews/2026-09-17/gameplay_contract_unification.md).
- 사용자 확정: 승급 직후 이전/후보 선택, 닫기·ESC·이탈·선택 전 강제종료는 이전 성격 유지로 종결. 첫 정상 탈출은 별도 팝업이 아닌 임무 업적의 3종 중 1종 선택 보상. 외형은 성격과 독립인 코스메틱. 수동·자동·수동 AI 라이벌은 실제 획득 가방과 같은 약탈·정산 도메인을 사용한다.
- 기존 미수령/기수령 첫 탈출 권리와 저장 실패 재시도를 보존했다. 강제종료의 미결정 후보는 로그인 bootstrap 원자 저장에서 종결하며 이미 저장된 명시적 선택은 유지한다. 약탈 손실 증거는 있으나 drop 영수증이 없는 구 저장의 재생성 모호성은 원본 보존·명시 오류로 처리하며 추측해 재지급하지 않는다.
- 시작 HEAD `df611da6660e0135847a915916de15da0ebb17e6`, branch `feature/ui4`; 백업 `de-contract-unification-20260917-rlgj65b8`. 커밋·스테이징·reset·clean·stash 없음. 별도 세션의 journal·UI 변경은 보존하며 이번 구현으로 집계하지 않는다.
- 등록된 호스트 78개를 수정 후 단일 전체 실행으로 다시 검사한 결과 **78/78 PASS, 실패 0, 종료 코드 0**이다. 로그 `host-final-2.log`, 실행 세션 `48911`, 완료 출력 `71c9dd`. Maker 전용 5개는 미실행이다. 첫 전체 실행 74/78 뒤 구형 Run 호환 경계와 테스트의 누락된 실제 메서드 로딩을 보완했으며 기존 동작 assertion 완화·검사 제외는 하지 않았다. `git diff --check` 통과, HEAD·빈 index 유지.
- 현재 요청의 구현·기획 정합화·호스트 검증을 종료한다. 관련 새 실패나 사용자 요구 없이 반복 수정하지 않는다. 실제 기기·Maker·운영 저장소 검증 및 불완전한 구 약탈 기록의 자료 기반 복구는 이번 호스트 통과로 대체하지 않는다.

## 직전 호스트 검증 (이력)

- 현재 ID `HOST-REGRESSION-71-20260917`: **DONE / 전체 호스트 71/71 / 엔진 미검증**. 앞선 `CHARACTER-META-WALLET-REPLAY-20260917`의 이름·외형 재적용 수정도 완료·보존 상태다.
- 새 게임 수정은 `CharacterMetaApplicationLogic`의 두 경로에서 `SpendWalletOnce`의 새 차감(`mutated=true`)에만 변경·commit을 허용하는 조건이다. 기존 원자 저장·비용·이력 상한·공개 표면·스키마를 유지한다. 기존 미등록 메타 회귀 파일은 수정 없이 lifecycle/core 실행 목록에 등록했다.
- 메타 회귀는 변경 전 네 재전송 하위 사례 실패, 변경 후 4/4 메서드(24개 하위 사례) 통과와 독립 검토를 확인했다. 기존 비-UI 검사 세 파일은 누락 의존성과 호환/비활성 Application 경계를 보완했고, 영향받는 네 묶음은 31/31 메서드 통과다. 폐지 기능 복구·행동 assertion 완화는 없다.
- 이전 65/71 이후 남은 UI 네 묶음·구조 두 묶음을 보완했다. mLua continue 하네스, 누락된 UI 대역과 현재 이력 복원, 역할 등록·script 생성기, 창고 폭/현행 배치 계약을 수정했다. 현재 확인에서 전체 실행기를 한 번 재실행한 결과 **71/71, 실패 0, 종료 코드 0**이다. 개별 재실행 합산이 아니다. 상세는 [감사 보고서](../Architecture_Audit_Report.md)의 최종 확인 절을 따른다.
- 최종 실행 세션 `91456`, 출력 `3d3dfb`; [선택 출력·그룹 집계·범위 요약](ReviewEvidence/2026-09-17/host_71_verification_91456.json). 이번 상태 확인은 추가 게임/테스트 수정 없이 전량 실행과 기록 갱신만 했다. Maker 전용 5개는 별도 미실행이며 release gate 통과로 확대하지 않는다.
- 시작 HEAD `df611da6660e0135847a915916de15da0ebb17e6`, branch `feature/ui4`, index 비어 있음. 이전 전투·우편·저장 수정과 관련 회귀는 보존했다. 시작 파일 해시 및 전체 로그는 시스템 임시 `de-review-20260917-9g7q86_d`, 네 재실행 로그는 `de-worker2-regressions-20260917`에 있다. 별도 UI 시안 폴더의 외부 변경은 이번 수정/삭제/복구 대상이 아니다.
- 일반 우편 보관·자동 장비 예약 정책 보류와 전체 구조 결합의 한계는 유지한다. 정상 도달성이 입증되지 않은 시장 rollback 후보와 수치만 줄이는 분할·미세 최적화는 변경하지 않았다. Maker/native 저장·실제 재접속·다중 서버는 실행하지 않았으며, 커밋·스테이징·UI 최적화도 하지 않았다.
- 다음 자동 행동은 없다. 이번 요청은 현재 근거와 변경으로 종료하며, 새 관련 반례·검증 근거가 생길 때만 해당 경계를 재개한다.

## 직전 작업 (이력 — 아래 다음 행동은 당시 기록)

- 현재 ID `GENERAL-SHOP-PURCHASE-RETRY-20260915 / COSMETIC`: **기각·종결 / 로컬12사례 / 엔진 미검증**. 활성 오로라 날개는 영수증 정리 뒤에도 영구 소유권으로 재차감을 막는다. 에너지 종결·일반 상점 영수증 수명 및 자동 장비 예약의 정책 보류는 유지한다.
- branch `feature/ui4`, HEAD `df611da6660e0135847a915916de15da0ebb17e6`, index 비어 있음. 이번 시작은 13항목(12 tracked 변경+untracked `SourceAssets/UI_Redesign/`)이며 이전 Control의 15항목과 구분한다. `/dungeonexplorers` = `C:\DungeonExplorers` 확인.
- 최신 새 근거 2026-09-17 04:06 UTC / `217d8e`: 시작36파일 해시 동일·관련19파일 SHA 확인. `b9b264` 저장/재시도7사례, `cb2e88` 도메인5사례 PASS. 후속 구매64건으로 최초 영수증이 실제 정리된 뒤 직렬화/복원해도 old/new action 모두 SHOP_ALREADY_OWNED다.
- 이번 단위의 게임 코드·회귀·기획 수정은 없다. 이전 최소수정의 완료 근거는 Status에 보존하며 이번 단위의 변경으로 재계산하지 않는다. 수정할 결함이 없어 Control·Status만 갱신한다.
- 시작 변경 해시는 시스템 임시 폴더 `C:\Users\k05n1\AppData\Local\Temp\de-cosmetic-review-adtqyu4s\baseline.json`에 있다. 검토 중 `SourceAssets/UI_Redesign_v2/`가 추가로 나타났으나 이 단위가 생성한 파일이 아니며 그대로 보존한다. Contract 및 기존 변경에 손대지 않는다.
- 검증 범위: 실제 Application/Resources/UoW/Coordinator의 정상·codec거절·저장 전후 오류/예외·ACK누락7사례; 별도 도메인 주문0/2·잔액부족·보존ID수량변경·64건 후 정리/복원5사례. JSON·Entity·카탈로그 전달·codec·projection·native IO는 포트다. RPC·Maker·실제 저장/재접속·아바타 렌더링은 실행하지 않았다.
- 변경 기준: `217d8e`의 관련19파일 집합 SHA `6d93f654ab0879e3953d8eae925901f6ad27ba1e60c62dcc2bd3c041e74e8c4a`; ShopSupport `6d5f60d59fc4889f4be11977fb728aaa22f9fdd24991efe4a7764c05e5c88e08`, Coordinator `e99521b6b3363702356c4354cb9c28520e6888ddddf0f0dfc0a7582ddf48fd78`. 입력/실행문은 두 실행 기록, Python3.13.14·Lua5.4 및 모듈 SHA는 217d8e다.
- 다음 행동 하나: `CharacterMetaApplicationLogic:HandleCustomizeParts`(560–625)의 외형 변경권 1개 소비와 Characters/Resources 저장을 따라가 실패·재시도 시 토큰/외형/영수증이 함께 보존되는지 확인한다. 완료 기준은 현재 호출자·선택 검증·실패 복원 근거 확보다. `db138c`의 기존 메타 응답 검토는 성격 선택이며 이 명령 검증이 아니다. UI 최적화는 제외한다.
- 이번 단위는 하위 에이전트를 사용하지 않았다. 이전 `/root/donation_guard_check`의 완료 산출물은 Status의 기부/에너지 항목이며 남은 행동 없음이라는 이전 기록을 보존한다. 현재 실행 상태를 새로 확인한 것으로 주장하지 않는다. 정체0.
- `UNSTAGED-REVIEW-20260915` 감사 종결과 이전 완료 항목을 보존한다. 근거는 Status 및 기존 [감사 보고서](Reviews/2026-09-15/Unstaged_Change_Review_20260915.md). 새 반례 없이 재실행하지 않는다.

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
| `PROMOTION-ACCELERATOR-DEADLINE-20260913` | **과거 검증 보존 / 현행 기능 비활성** | 2026-09-14 승급 가속 사용·판매 폐지. Application은 FEATURE_DISABLED를 반환한다. 당시 로컬 11사례는 하위 호환 코드의 기록이며 현행 가속 기능 활성화 근거가 아니다. |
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
| `SKILL-FRAGMENT-EXCHANGE-20260913` — 조각 교환 실패·재전송 | **REJECTED / 문서 정정 DONE** | 로컬 4 methods/25 scenarios. 게임 코드 유지, 성장 부록 두 곳 일반~전설로 정정. 엔진 미실행. |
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

다음 중 하나가 확인될 때만 완료 항목을 다시 연다.

1. 저장된 회귀가 새로 실패하거나 사용자가 구체적인 재현을 제공했다.
2. 완료 항목의 실제 계약에 관련 변경이 생겼다. NPC는 정규화·전략 출력·`ApplyCommand` 입력/종료, 리그 보존은 완료 run·결산·출정/저장 경계의 관련 diff가 대상이다.
3. 기존 검증의 판정을 뒤집는 새로운 실행 증거가 확보됐다.

파일 해시 차이는 관련 diff를 확인할 단서다. 같은 파일의 무관한 변경, 새 채팅·새 루트, 모델 변경, 문맥 축약, 기록 시각의 경과, 과거 인계문에 남은 “미확정”은 재검토 조건이 아니다. 해시가 같고 새 증거도 없으면 재시험하지 않고 다음 독립 영역을 선택한다.

재개할 때는 새 증거·실패 사례·달라진 관련 코드만 짧게 기록한다. 과거 보고서나 성공 로그를 새 인계문에 통째로 복사하지 않는다. 같은 읽기·검색을 반복해도 새 근거가 나오지 않으면 해당 조사를 종료한다.

## 이어갈 때 지킬 범위

- DONE은 각 보고서에 명시한 변경 범위의 판정이다. 프로젝트 전체·출시·실제 저장 장애 및 재접속 검증 완료를 뜻하지 않는다.
- 기존 정상 코드와 미커밋 변경을 보존한다. UI 최적화와 기획·밸런스 변경은 제외하며, commit/amend/push/staging을 하지 않는다.
- 다른 항목의 이력은 [연속 검토 상태](Continuous_Review_Status.md)에서 필요 부분만 확인한다. 이전 루프의 전체 미완료 목록을 이 파일에서 새로 확정하지 않는다.
## 지침 로드 기록

최초 원문 로드 2026-09-13 T37/10942b. 2026-09-17 재개에서 아래 12개 SHA-256 동일 확인(0ec5fd). Foundation은 사용자 재개 예외로 복원하고 AGENTS·scripting·verify·datastorage·Any·packages 원문을 확인했다. 이번 정확한 저장 API 근거는 Environment/NativeScripts/Misc/UserDataStorage.d.mlua:100–103이다. 과거 CAS/가이드 조회는 이전 단위의 이력이며 이번 런타임 실행 증거가 아니다. 새 API/타입 변경 없음. 다음 재개도 해시와 실제 도메인으로 필요한 원문만 읽는다.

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

핵심 제약: UI 최적화·기획/밸런스 변경 제외. commit/amend/push/staging/branch 전환/reset/clean 금지. 시작 변경과 타 세션 작업 보존. Archive/.ai-bridge·지침·스킬·자동화 설정은 수정하지 않는다. 구조 파일은 builder 사용, Environment/.d.mlua·codeblock·directory·common 엔진 메타데이터 보호. any 작업은 지정 규정 선행. 이번 대상은 상점 소유권/저장 논리이며 맵·엔티티 배치·UI 구조 작업은 없다.
이전 웹 루프의 예외·검증 이력: 로컬 스킬은 Core read로 읽음. Maker 연결 요청·대체 proxy/wrapper/HTTP 탐색 금지였으며 당시 Maker 및 실제 서비스·재접속은 미실행이었다. 과거 호스트 검토 기록에는 제공된 Maker MCP 4그룹 확인이 있으나 이번 웹 단위의 실행 결과가 아니다. 실제 서비스 장애·재접속은 여전히 미검증이다. 패키지 카탈로그는 확인했으나 기존 구현의 결함 수정이므로 신규 패키지 도입 없음.
