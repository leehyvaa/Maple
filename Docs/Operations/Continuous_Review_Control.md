# 연속 검토 제어 기록

갱신: 2026-09-13 KST. 사용자 요청 `UNSTAGED-REVIEW-20260913 / LOOP-BATCH-2` 검토 완료. 시작 변경 63개 중 게임 소스 8개·동작 변경 15건 유지, 조사 도구/보고서 2건 보완. 실제 저장·재접속 통합 검증은 별도 대기.

## 현재 작업 — 2026-09-13 KST

- **테스트 폴더 정리 DONE**: 58개를 `tools/msw/tests/<기능>/`의 8개 폴더로 이동. [현행 목록·명령](../../tools/msw/tests/README.md)을 사용한다. 경로/import·도구 내부 호출·문서 링크 수정 후 전체 호스트 57/57 통과, 외부 작업 폴더에서 도구 7/7 및 데이터 생성 검사 8개 통과. Maker 5개는 내용 보존·미실행. 과거 테스트 경로·해시 차이만으로 완료한 기능 검토를 다시 열지 않는다.
- **Loop 쓰기 제한**: Operations 바로 아래는 `Continuous_Review_Contract.md`·`Continuous_Review_Control.md`·`Continuous_Review_Status.md`만 허용한다. [Contract의 2026-09-13 추가 지시](Continuous_Review_Contract.md)를 재개 시 확인한다. Contract는 사용자 지시가 바뀔 때만 수정한다.
- 추가 기록은 꼭 필요한 경우에만 `Reviews/YYYY-MM-DD/`·`ReviewEvidence/YYYY-MM-DD/`, 조사 코드는 `tools/msw/probes/`, 회귀는 `tools/msw/tests/<기능>/`, 임시 출력은 시스템 임시 폴더에 둔다. 새 회귀는 `test_catalog.json`과 테스트 안내 목록도 갱신한다. 단순 분석·기각은 Status에 짧게 남기며 새 채팅마다 보고서를 만들지 않는다. 다른 Operations 상위 파일은 Loop에서 읽기 전용이다.
- 자료 정리 완료: 회귀는 `tools/msw/tests/`, 조사 도구는 `tools/msw/probes/`, 과거 증거 49개는 [ReviewEvidence 색인](ReviewEvidence/README.md)으로 분리했다. 이전 커밋 21개 포함, 원본 내용·해시 보존. 옛 경로는 색인으로 연결하며 이동만으로 DONE 항목을 재개하지 않는다.
- **DONE**: [두 번째 미스테이지 검토 보고서](Reviews/2026-09-13/Loop_Unstaged_Change_Review_20260913.md), [파일별 판정·검증 증거](ReviewEvidence/2026-09-13/loop_unstaged_review_20260913.json). 앞선 39개 변경 검토와 별개다.
- 18개 로컬 회귀 스위트/105 methods 통과. Maker 빌드 Error 0/Warning 15, 실제 함수 4개 검증 그룹 통과. 은퇴 cleanup은 table 대역 3개를 사용했으며 모든 RPC·실제 저장·재접속을 검증한 것은 아니다. Maker 편집 모드 복귀.
- 과거 probe JSON 덮어쓰기 방지 및 resolvedOfferOrder의 루트 공유 FIFO 설명 정정. 게임 소스 8개는 검토 시작 원문 그대로 유지. commit/staging 없음.
- 다음 루프는 같은 63개 변경의 의도 검토를 반복하지 않는다. 새 관련 diff·구체적인 반례·판정을 뒤집는 실행 증거가 있을 때 해당 부분만 재개한다. 다음 독립 후보는 기존 승급 시작 점유/성장 상태 경계이며 아직 미착수다.

## 직전 루프 단위 — 은퇴 보상 재수령

- 권위: [Contract](Continuous_Review_Contract.md)의 사용자 원문·웹 예외. 단계: 로컬 검증·문서 완료 / 엔진 대기.
- 실제 경로: `/dungeonexplorers` = `C:\DungeonExplorers`. branch `feature/ui2`, HEAD `2e885139870ca20ec8d9404ab6ffeb6e1a1aae58`.
- **DONE / 엔진 대기**: CLAIMED 은퇴job은 보존되지만 재화 영수증은 정리되어, 완료job 재수령이 저장된재화를 다시지급하던 결함.
- 실제 도달: StartRetirement+Claim 후 SCOUT start/cancel32쌍이 재화receipt64추가, 은퇴reward receipt만정리. 티켓잔액유지/CLAIMED보존. 영수증직접삭제없음.
- 같은job·같은/새action 모두 재지급. 이32쌍은 깨끗한시험입력 기준. 서버RPC지원경로이며 현재SCOUT UI에는취소버튼없음.
- 게임수정: SupportClaimLifecycleJob이 cleanup helper에 `not result.duplicate`를 grantWalletReward로전달. 중복wallet만생략, 소대/장비unlink유지. 내부bool인자·낡은comment변경, 새저장marker/schema/UI/밸런스없음.
- 동일 `retirement_claim_retry_regression.py` SHA `41b080f065acb86a5aa9e92497ee75dab7b348a1e7f9a118b945b3305e197ff8`, **5methods/6scenarios**.
- 전 `6b7ceb`/3201→`ad20e8`: 3의도실패(`wallet repeated: low_ore`)/3통과. 후 `c1e557`/35572→`1e8d7e`자동완료: **6/6PASS**, runner0.332s(준비제외).
- 즉시중복·최초savefalse·factstagefalse의6domain복원후1지급 유지. 명시적옛링크fixture에서도 중복unlink유지/재지급없음.
- 초기 `022871`/ `95400a`는 각각 실제BuildRetirementReward/Grant 메서드선택누락으로 목표실패전중단, 결함근거제외. 선택을고친 최종동일쌍만사용.
- 실제 App/Pending/Facility reward/Resources ledger/일반Squad·Inventory cleanup/UoW. native JSON/entity/clock/storage와 career정규화/빈specialformation/factStage·Drain은명시대역.
- source: App315-322 여섯참여자 원자저장, UoWsavedfalse/Stagefalse는 원래READY로복원. 중복수령재지급이 정상실패복구에필요하다는 기존comment는 current계약과불일치.
- 문서: GDD02·Architecture에 최초수령원자성/완료job재화억제추가. GDDmain/09/17/18/StateMachine/DATA/ASSET narrow검색 추가충돌없음.
- [보고서](ReviewEvidence/2026-09-13/retirement_claim_retry_review_20260913.json): 실제전후/대역/한계/소스94SHA `39fab0`02:56:21Z, 보존기준 `417a85`02:54:11Z.
- 한계: 전체career/specialformation/objective·Maker/native 미실행. 과거중복지급·비정상CLAIMED미지급복구는 실제자료·정책필요 DEFERRED. receipt부재만으로미지급추론금지.
- 최종 보존 확인 완료: 루프 `fba765`02:59:25Z에서 source94/동일test/비대상57/Status접두/최소역검증3개/staged없음/diffcheck0/HEAD 일치. 호스트 03:06:49Z에도 source94·비대상57·동일test·Status접두 일치. 사진의 스카우트11+5사례와 이 단위는 새 반례·관련 변경 없이 재개하지 않는다.
- 다음 행동 **하나**: 승급 시작의 자동탐험 점유 및 현재 성장상태 변경 경계 확인. 아직미검토.
- 연속정체0. worker-1 job보존/수정호환성source독립확인 완료, 파일·시험변경없음. recording `2026-09-13-5a4b62b2`.

| 항목 | 현재 상태 | 다음 루프 처리 |
|---|---|---|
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

2026-09-13 KST 최초 원문 로드 T37/10942b. 이번 재개 `edf155`에서 아래 12개 SHA-256 동일 확인. Foundation은 사용자 재개 예외로 복원하고 AGENTS 및 scripting/datastorage/verify/packages/any 원문을 읽었다. UserDataStorage.d.mlua 저장 계약도 조회했다. 경로는 프로젝트 루트 기준이다. 다음 재개도 해시를 비교하고 변경·누락·새 도메인에 필요한 원문만 읽는다.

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
