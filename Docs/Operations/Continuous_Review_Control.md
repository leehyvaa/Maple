# 연속 검토 제어 기록

갱신: 2026-09-14 10:39 UTC (19:39 KST). 권위: [Contract](Continuous_Review_Contract.md)의 사용자 원문·추가 지시. 실제 지시 변경이 없어 Contract 유지.

## 현재 작업

- 진행 중 `PROMOTION-CHOICE-STATE-20260914`, 단계 분석. 성격 선택/레벨업 선택이 같은 Characters 저장 상태를 덮어쓸 가능성을 실제 caller·현재값 조회·원자 저장으로 대조한다. 직전 두 수정은 완료 유지. 독립 검증 `/root/promotion_guard_check`는 성격 선택 경로 읽기만 담당하며 산출물 수정 없음; 주 에이전트는 성장 선택 경로 담당.
- `/dungeonexplorers` = `C:\DungeonExplorers`; branch `feature/ui2`, HEAD `90efeabc3fc8f78300b6a09660168edf7425d924`. 최초 tracked/untracked/index 깨끗함(`5b9734`), 현재 아래 두 단위 미커밋 변경 유지. commit/staging/branch 전환 없음.
- 현재 ID `PROMOTION-OVERFLOW-CLAIM-20260914`; 단계 **로컬 검증·문서 완료 / 엔진 대기**. GDD12:90의 승급 직후 XP 이월과 달리 기존 ClaimJob_HandlePromote가 실제 정산 보관분을 삭제하던 결함.
- 최소 수정: FacilityJobDomainLogic의 승급 수령에서 overflow→exp 이전 후 신규XP0으로 기존 XP 변환기 호출. 기존 CLAIMED 중복 방어·UoW 유지, 숙련도 추가 지급 없음. 정상 Lv10 생산분은 새 승급 Lv1→2 상한.
- 같은 최종 회귀 `e49cc6b62191cdabe161447a6a206c8545babc71d43d3034dabb0507247ec467`: 전 `455bed/43eb44` 이월 관련17실패/기타5통과 → 후 `616f33/0b1e09` **6methods/22scenarios 통과**. 4승급 구간×0/부분/정확/상한초과, 중복2, 저장/사실기록 실패복원2, 미완료1, 보존된 성장offer1.
- 마지막 새 근거: 10:37:10Z 소스·입력91개 지문 중 FacilityJobDomainLogic만 변경. [이월 검증 증거](ReviewEvidence/2026-09-14/promotion_overflow_claim_20260914.json)에 전후지문·실행·대역·시험 준비 오류 구분. 같은 파일의 Claim 수정은 완료된 시작 점유를 다시 여는 근거가 아니다.
- 문서: GDD 본문·09·12에 이월 후 Lv2 선택 대기를 명확히 했다. Architecture/StateMachine/관련 DATA_EDIT_HERE·ASSET_EDIT_HERE 추가 충돌 없음. 신규 회귀와 catalog/README 등록; lifecycle --list 14항목 통과(전체 suite 실행 아님).
- 직전 `PROMOTION-AUTO-OCCUPANCY-20260914` **DONE 유지**: support guard에 PROMOTE 추가, 로컬14사례 + 은퇴10 + 치료20 통과. 상세는 [첫 증거](ReviewEvidence/2026-09-14/promotion_auto_occupancy_20260914.json)와 Status. 기존 injury fixture 실제 dependency1행·HEAD부터 누락된 engraving 회귀 등록 보완도 보존.
- 현재 변경군: 게임 source2, GDD4, 테스트 신규2/기존1, catalog/README, Control/Status, 위 evidence2. 첫 단위9개 변경을 보존하고 두 번째 단위6개 파일 추가(총15).
- 최종 보존 검사 `6b8c7d`: 91지문 일치, Control100행, Status 기존 본문 보존, 예상15파일만 변경, index 비어 있음, ClaimJob_HandlePromote 외 domain 메서드 동일, diff --check 통과.
- 검증 한계: Lua5.4/Python 실제 메서드; CSV hydration·JSON·Entity·clock·personality 선택·outbox Stage/Drain 저장·atomic 저장은 명시 대역. **이번 웹 작업은 Maker refresh/build/play/logs·엔진/실제 저장/재접속 미실행**.
- 재개 조건: 관련 동작 변경·새 도달 입력·회귀 결함만. 과거 XP 손실 복구는 정확한 과거값·복구정책 필요, 임의 보상 없음. 기존 auto/승급 공존 복구도 실제 저장본·정책 전까지 보류.
- 미검토 영역/다음 행동 **하나**: 승급 완료 뒤 성격 선택과 레벨업 선택의 서버 저장 경계를 대조한다. 현재 캐릭터 상태를 덮어쓰는지, 재요청/실패복원이 문서와 맞는지 코드 근거로 판정. 완료 기준: 확정 결함 또는 근거 있는 기각·보류; UI 최적화 제외.
- 연속 정체 **0**. 독립 검증 `/root/promotion_guard_check` 완료: 0신규XP 숙련도 미재지급, job별 offer namespace, 성장 소비·보존 호환 확인. 담당 파일은 SkillMasteryProgressPolicyLogic/GrowthLogic/CharacterPersistencePolicyLogic 읽기 전용; 파일/산출물 수정·남은 행동 없음, 결과는 이월 증거에 요약.
- Loop: 10:37 session_finish는 HELD. 최종 결과·지문·기록 정리 후 후속 지시 대기. 사용자 중단/RELEASED 전 최종 답변으로 종료하지 않는다.

## 이전 완료 항목

| 항목 | 현재 상태 | 다음 루프 처리 |
|---|---|---|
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

최초 원문 로드 2026-09-13 T37/10942b. 2026-09-14 재개 `93b315`에서 아래 12개 SHA-256 동일 확인. Foundation은 사용자 재개 예외로 복원, AGENTS·scripting·verify·datastorage·Any 규칙 원문 확인. 신규 엔진 API·타입 변경 없음. 다음 재개도 해시 및 실제 변경 도메인으로 필요한 원문만 읽는다.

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

핵심 제약: UI 최적화·기획/밸런스 변경 제외. commit/amend/push/staging/branch 전환/reset/clean 금지. 시작 변경과 타 세션 작업 보존. Archive/.ai-bridge·지침·스킬·자동화 설정은 수정하지 않는다. 구조 파일은 builder 사용, Environment/.d.mlua·codeblock·directory·common 엔진 메타데이터 보호. any 작업은 지정 규정 선행. CoreVersion 26.7.0.0 확인. 이번 대상은 저장/시간 논리이며 맵·엔티티 배치·UI 구조 작업은 없다.
이전 웹 루프의 예외·검증 이력: 로컬 스킬은 Core read로 읽음. Maker 연결 요청·대체 proxy/wrapper/HTTP 탐색 금지였으며 당시 Maker 및 실제 서비스·재접속은 미실행이었다. 이번 호스트 검토는 제공된 Maker MCP로 refresh/build/play/logs와 위 4그룹을 확인했다. 실제 서비스 장애·재접속은 여전히 미검증이다. 패키지 카탈로그는 확인했으나 기존 구현의 결함 수정이므로 신규 패키지 도입 없음.
