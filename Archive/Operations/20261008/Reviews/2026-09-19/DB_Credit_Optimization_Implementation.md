# MSW DB 크레딧 계획 v2 구현·검증 기록

작업 ID: `DB-CREDIT-V2-IMPLEMENTATION-20260919`

상태: 후속 비플레이 구현을 계속하여 bounded replay 구간, 마지막 전투 본문 재사용, reader-first writer 모드, 삭제 ACK/소유권 확인, 오프라인 참조 점검 및 실제 장비 grid 잘림을 수정했다. 최종 전체 호스트 재검증을 진행하며 확정 결과는 §8에 기록한다. 실제 Maker/출시 DataStorage·다중 인스턴스·운영 부하 검증은 실행 담당에게 넘기는 별도 관문이고 운영 용량 합격으로 대체하지 않는다.

## 1. 승인 범위와 결정

사용자는 DB 크레딧 통합 계획 v2에 따른 실제 수정을 승인하고 계획이 완료될 때까지 계속할 것을 요청했다. 기존 게임 규칙·선택권·보상·저장 성공 후 결과 공개·영수증·경제 원자성·실패 복구를 유지한다. 정상 유저의 행동을 늦추어 예산을 맞추거나 데이터/기록을 생략하지 않는다. 계정 전체 AccountHead 전환, 고정 청크 슬롯 재사용, 명령 묶음 실행, 정상 요청 예산 차단은 기본 계획이 아닌 조건부 대안이며 이번에는 도입하지 않았다.

저장소는 `/dungeonexplorers` = `C:\DungeonExplorers`, 기준 브랜치는 `feature/ui4`다. 착수 당시 이미 적용된 전체 I/O 관측·크레딧 소진 재시도 변경을 인수하고 그 이후 수정과 검증을 이어갔다. 기존 RunHistory 코덱·UI·다른 검토 작업의 원문은 임의로 되돌리지 않는다. Git commit·stage·운영 배포는 하지 않는다.

## 2. 크레딧 근거와 제한

정량 모델의 근거는 프로젝트에 보존된 공식 원문이다.

| 근거 | 확인한 내용 |
|---|---|
| `Docs/MapleStoryWorldsOfficialDocs/docs/01-basic/p1044.md:269–301` | 월드 인스턴스 전체의 사용량과 함수 그룹별 분리 |
| `.../01-basic/p1045.md:179–225` | Set 300000B, Update 50000B, 각 키 값의 UTF-8 4000B 올림·최소 1, 부재 조회, Batch 페이지 시점, Transact 2배 |
| `.../01-basic/p1372.md:160–201` | 동일 값 저장도 비용이 발생하며 캐시의 범위·메모리를 검토해야 함 |
| `.../03-effective-msw/p1073.md:776–809` | 주기/종료/중요 사건 저장과 사용자 요청 빈도 고려 |
| `Docs/ApiReference/api/misc/p716--userdatastorage.md:195–235` | Transact 최대 20키, expectedValue 조건부 Update는 별도 보장 |
| `Docs/ApiReference/api/services/p1034--worldinstanceservice.md:58–86` | 인스턴스 간 공유 메모리와 비영구 수명 |

Get/Set의 값별 추정 비용은 `max(1, ceil(UTF8Bytes/4000))`다. Batch는 키별 비용의 합, Transact는 같은 값 집합 비용의 두 배다. Delete를 본문 바이트 요금으로 계산하지 않는다. 각 함수 그룹의 크레딧은 서로 대신 사용할 수 없다. Get/Set은 각각 `100+10N`, Delete/ListSorted는 각각 `50+2N`, List/ListDataStorage/DeleteDataStorage는 각각 `10+2N`을 분당 시나리오 예산으로 사용한다. N은 **월드 전체 접속자 수**이며 특정 인스턴스의 수나 일일 접속자 수가 아니다.

현재 네이티브 요청의 실제 과금 잔액을 조회하지 않는다. 실패·미완료 요청은 추정 비용을 유지하고 불확실성을 별도 기록한다. 최신 공식 페이지는 재조회했지만 정책 본문 전체가 도구로 확보되지 않았으므로, 출시 전 최신 정책·실제 과금과 다시 대조해야 한다.

## 3. 구현한 변경

### 3.1 실제 I/O 관측

`Shared/Common/DiagnosticLogLogic.mlua`가 관측 helper를 소유한다. 기존 저장 adapter의 네이티브 호출 전후를 계측하고, 다른 도메인의 저장 책임을 이 Logic으로 이동하지 않는다.

최종 쓰기 인자의 키별 바이트와 Transact 배수, 추가 유료 영수증, 초기 BatchGet과 후속 페이지, 반환 값/부재 키, 시도·완료·실패·1000005·명시적 재시도·지연을 기록한다. `MasterDataValueLogic.ReadStoragePages`와 직접 페이지를 소비하는 경로도 연결한다. 이미 읽은 페이지의 cursor 이동에 비용을 이중 부과하지 않는다. 완주하지 못한 읽기의 미반환 키를 확정된 부재로 만들지 않는다.

기본 128개 버킷과 약한 참조의 페이지 컨텍스트 상한을 사용한다. 관측 호출은 `pcall`로 격리되어 관측 실패가 원래 I/O 결과를 바꾸지 않는다. private 키/본문/계정 ID를 버킷에 보관하지 않고 서버 내부의 허용 site/reason만 사용한다. 추가 DB 호출·클라이언트 진단 RPC·자동 DB 로그 저장은 없다. 현재 정적 커버리지 회귀는 네이티브 호출 지점에 관측이 붙었는지를 검사하며 실제 운영 도달성을 대신하지 않는다.

### 3.2 크레딧 소진 재시도

공용 Get/Set은 1000005를 만나면 즉시 내부 재시도를 중단한다. CAS 및 상위 GlobalMail/PersonalMail/LiveOps/Operator 작업은 원래 오류와 `resourceExhausted`/`retryable` 정보를 전달하고, 재시도할 수 없는 결과로 바깥 루프를 반복하지 않는다. 일반 일시 장애·CAS 충돌의 기존 제한 재시도는 유지한다.

미실행과 결과 불확실을 혼동하지 않는다. 계정 저장의 타임아웃·불완전 ACK·예외는 기존 후속 저장 차단과 재로드 경계로 처리한다. 저장 실패를 즉시 환불·재지급·새 난수 결과로 바꾸지 않는다. 메모리 rollback은 durable rollback의 증거가 아니다.

### 3.3 개인 우편의 온라인 소유권과 알림

`Mail/Application/PersonalMailDeliveryLogic.mlua`의 온라인 polling/새 배송은 `TryIngestOnline`으로 계정 작업 소유권을 확보하고 읽는다. 미로드·종료·busy 계정에는 DB 조회를 하지 않는다. 로그인 훅은 이미 bootstrap이 소유하므로 RequestReady가 열리기 전에 기존 직접 ingest를 유지한다.

정상 빈 큐는 30초 주기로 재확인한다. 알려진 예약 배송 시각과 아직 처리할 배송이 남은 큐는 기존 5초 polling 해상도를 유지한다. `LiveOpsRevisionChangedEvent`에 선택적 TargetUserId를 추가하고 별도 policy key를 사용해 배송 큐 CAS 이후 revision 힌트를 전송한다. 원격 힌트는 권한이나 첨부가 아니며 실제 저장소를 읽는 신호다. 원격 힌트와 우편함 직접 열기는 계정당 5초 조회 한도를 공유하고, 같은 서버가 방금 확정한 신규 배송은 기존 즉시 ingest를 유지한다.

조회 중 도착한 힌트는 세대로 기억해 다음 polling에서 잃지 않는다. 임의의 높은 알림 revision을 검증된 revision으로 저장하지 않는다. 조회 실패/stale을 정상 빈 큐로 확정하지 않는다. 알림 유실은 주기 재확인/로그인/명시 조회로 복구한다. 저장 실패가 계정 gate를 닫으면 GetGeneralMail도 성공 snapshot을 반환하지 않는다.

독립 최종 리뷰에서 새 명시 조회가 shared Get 실패를 void 반환으로 잃고 local snapshot을 OK로 반환하는 반례를 발견해 수정했다. Ingest → RefreshForMailbox → GetGeneralMail이 구조화된 실패를 전달하고, 5초 조회 합치기 중에도 직전 실패를 캐시된 성공으로 바꾸지 않는다. stale 배송 본문에서 새 개인 우편을 만들지 않는다. 반면 개인 우편 commit 후 전역 ACK만 실패한 경우는 DELIVERY_ACK_DEFERRED로 성공한 개인 상태를 보존한다. 실패 후 20회 즉시 요청의 무추가 I/O·오류 유지, 5초 후 복구, stale 거절, durable 후 ACK 지연을 별도 회귀로 검증한다.

정상 알림의 실제 인스턴스 전파는 미검증이다. 알림 유실 시 비활성 우편함의 표시는 최대 재확인 구간만큼 지연될 수 있다. 이 차이를 숨기지 않으며 만료 직전 배송·도착 UX는 배포 시험 대상으로 남긴다. 일반 우편의 기본 비활성 플래그, 영수증/기수령 판정, 첨부 원자 지급은 변경하지 않았다.

#### 3.3.1 재개 후 추가 수정: 조회 간격과 UTC 업무 시각 분리

재개 작업 `DB-CREDIT-V2-CLOCK-RESUME-20260919`는 `feature/ui4` / `01a48557bfa1c3602fe5a4d662dcb6b4e8933c23`의 기존 DB·UI 변경을 인수했다. 기존 구현을 새 작업 성과로 재분류하지 않는다. 착수 상태와 기존 파일 52개의 SHA-256은 `Docs/Operations/ReviewEvidence/2026-09-19/db_credit_clock_resume_baseline.json`에 기록했다.

새 P3 조회 제한이 UTC를 사용하여 서버 시각이 역행하거나 정지하면 명시 갱신·알림 유실 재확인·1000005 이후 복구가 멈추는 반례를 확인했다. 반대로 실제 경과 시간 없이 UTC만 앞으로 이동하면 5초 조회 한도를 우회했다. 제품 수정 전 동일 입력 6개 중 5개가 실패했고, 예약 UTC 도달 시 배송되는 대조 시험 1개는 통과했다. 원문과 소스 해시는 `db_credit_clock_red.log`와 `db_credit_clock_red.json`에 보존했다.

`ShouldRefresh`·`RememberDeliveryRead`·`HandleDeliveryHint`·`Ingest`의 서버 메모리 조회 제한/재확인 시각만 `UtilLogic.ElapsedSeconds`로 분리했다. 알려진 예약 배송의 가장 이른 `deliverAtUtcMs`는 별도로 유지하여 UTC가 앞당겨져도 도달한 예약을 기존 polling 경계에서 확인한다. 실제 배송·생성·만료는 기존 UTC를 사용하므로 재확인 시간이 지났다는 이유로 미래 우편을 미리 지급하지 않는다. 저장 schema·키·첨부·영수증·기본 비활성 플래그·5초/30초 간격은 변경하지 않았으며, 추가 메모리는 수신자별 임시 시각 필드 하나다.

회귀 fixture에는 실제 경과 시간과 UTC를 독립적으로 주입했다. 기존 정상 시각 진행 11곳은 두 시계를 함께 진행하도록 바꾸되 기존 assertion은 유지했고, 역행·정지·급증·예약 조기 지급 방지의 6개 시험을 추가했다. 첫 수정본의 메서드 선언 들여쓰기 오류는 호스트 로더에서 발견하여 제품 선언부를 바로잡았으며 공통 하네스나 기대값을 완화하지 않았다. 수정 후 `python -B tools/msw/tests/economy/personal_mail_ack_regression.py`는 **33/33 통과, exit 0**다. 결과는 `db_credit_clock_green.log`에 기록했다. 이 결과는 Lua/JSON/저장소/시계 포트 회귀이며 실제 Maker 시계·DataStorage·다중 인스턴스 검증을 대신하지 않는다.

### 3.4 ActiveRun v4 무손실 저장 사전

`ACTIVE_RUN_TEXT_KEYS_4`를 새 writer로 도입했다. 기존 v3 213개 별칭을 같은 순서로 복사하고 실제 동결 세션에서 반복된 41개 속성을 추가했다. 전체 alias 데이터는 685→939행 EXACT이며 새 버전은 254행이다. 원래 685행은 바이트 그대로 보존했고 SHA-256은 `0fbd48641118e86d1bec48e3c8a93e092ccaa5f85e82b89c495851fd4de9eac2`다.

| 코덱 | 별칭 수 | 지문 | 용도 |
|---|---:|---:|---|
| ACTIVE_RUN_TEXT_KEYS_2 | 197 | 1052553641 | 기존 읽기 호환, LEGACY_CODEC 재작성 |
| ACTIVE_RUN_TEXT_KEYS_3 | 213 | 1628085858 | 기존 읽기 호환, CODEC_UPGRADE 재작성 |
| ACTIVE_RUN_TEXT_KEYS_4 | 254 | 407196009 | 현재 쓰기/읽기 |

논리 schema 1, warn/max 163840/196608B, 분할 청크 280000B·최대 8개, 원본 영구 키, 결과·기록은 그대로다. 기존 TextKeyCodec 구현 자체는 이번 사전 확장을 위해 수정하지 않았다. 한국어·키처럼 보이는 문자열·접두사 충돌 fallback과 손상 거절을 확인했다. 기존 청크를 읽어 새 버전으로 정상 저장해도 원본 청크는 변경하지 않는다.

부트스트랩의 v3→v4 재작성은 일회성 추가 쓰기 비용을 발생시킨다. reader-first 배포로 구 서버가 새 포맷을 읽지 못하는 상황을 차단해야 하며, 롤백 버전도 v4 decoder가 필요하다. 이번에는 운영 DB 일괄 재작성·배포를 실행하지 않았다.

### 3.5 검토된 단일 값 Batch

`PlayerSaveCoordinatorComponent.CanUseSingleKeyBatch`는 아래 정확한 조합만 허용한다. 최종 저장 키가 하나여야 하고 유료 영수증이 없어야 한다.

| 값 | 허용된 서버 작업 이유 |
|---|---|
| Resources | AUDIO_SETTINGS, DISPLAY_SETTINGS, MUTATION_CONFIG |
| PendingJobs | SCOUT_PREFERENCE, AUTO_STEP, AUTO_ACK_REPLAY |

미검토 이유·다른 키·복수 참여자·추가 영수증은 Transact로 돌아간다. 최종 키/값 수집, 의미·바이트 검증, 계정 직렬화, 전체 성공 ACK, generation 대조, 불확실 결과 차단, UoW 메모리 복원은 동일하다. 사용자가 저장 모드를 선택할 수 없다. 결제·보상 정산·시장 의도와 다중 도메인의 원자성은 유지한다.

자동 단계의 체크포인트 선저장 → PendingJobs 확정 → 이전 참조 삭제·결과 공개 순서는 바뀌지 않았다. 단일 값의 Transact 배수만 제거한 것이며 저장 빈도와 Delete 호출이 사라진 것은 아니다.

### 3.6 오프라인 분석 도구

`tools/msw/storage_credit_report.cjs`는 실제 ReportStorageMetrics 로그 또는 StorageMetricsSnapshot JSON을 분석한다. known instance+generation의 최신 완전 누적 덤프만 선택하고, 불완전 창·누락 페이지·미완료 I/O·알 수 없는 인스턴스를 명시한다. 동일 누적 덤프를 계속 더하거나 서로 다른 세대를 동시 부하로 간주하지 않는다.

`--users N`은 각 창의 각 그룹에 대해서만 예산 시나리오를 비교한다. Get/Set/Delete/ListSorted의 소비를 한 예산에 합치지 않고, 시간대 정렬을 모르는 인스턴스/세대의 분당 값을 합치지 않는다. 실제 과금·잔액·운영 합격이나 정확한 p95/p99를 생성하지 않는다. 현재 로그의 실패/미완료별 과금 분할이 없다는 한계도 노출한다.

중복 필드·비정상 카운터·null/boolean 숫자·오버플로·큰 입력·허용 경로 밖 파일을 검사한다. 입력 8MiB 상한이며 DB·네트워크 요청은 없다. 합성 로그 단위 시험 외에 실제 mLua ReportStorageMetrics 출력 두 회를 파서에 연결해 누적 중복 방지와 그룹별 350/350 시나리오 분리도 검사한다.

### 3.7 최종 재개: 지연 분포와 계정 활동의 관측 공백 보완

스냅샷 분석기가 로그와 달리 `exhausted > failures`, `knownRetries > calls`, `maxElapsedMs > elapsedMs`를 허용하고, null/문자열 히스토그램과 완료 수에 맞지 않는 표본 합계를 받아들이는 반례를 추가했다. 두 입력 형식에 같은 카운터 검증을 적용했다. 제공된 지연/오류 히스토그램은 각각 완료/실패 수와 정확히 일치해야 한다. 과거 형식처럼 필드가 아예 없는 경우와 잘못된 필드가 있는 경우를 구별한다. 수정 전 원문은 `db_credit_report_tail_red.log`다.

`ReportStorageMetrics`는 이미 수집 중이던 7구간 지연·10구간 오류·미확정 과금 시도 수를 함께 출력한다. 분석기의 `latencyByEpoch`는 인스턴스·세대별 완료된 native 시도(실패 포함)의 p50/p95/p99 **구간**을 제공한다. 예를 들어 `(1000,10000]ms` 또는 `>10000ms`이며 정확한 p95/p99를 만들어내지 않는다. 표본 누락 시 전체 분포로 주장하지 않고, 서로 다른 관측 창을 하나의 실시간 분포로 합치지 않는다. 미완료 요청의 실제 지연은 알 수 없으므로 완료 표본 분포와 미완료 수를 함께 해석한다.

같은 128개 기본 버킷 안에 `method=Activity`, `group=Observation`을 추가했다. 이 행은 DB 요청이 아니고 크레딧 0이다. 분석기는 `activityByEpoch`로 분리하여 모든 native 호출·바이트·크레딧 합계와 예산 비교에서 제외한다. native 데이터가 담긴 행을 Activity로 위장한 모순 입력은 거절한다. native 메서드와 Activity의 overflow 버킷 12개도 128개 안에 포함하며 원문·계정 ID·키를 새로 보관하지 않는다.

연결한 활동은 `ACCOUNT_QUEUE`, `ACCOUNT_OPERATION`, `PAYLOAD_COLLECTION`, `LOGIN_TOTAL`, `LOGIN_HOOKS`, `LIVE_SESSION_HIT/MISS`, `SHARED_STALE_FALLBACK`이다. 지역 token 또는 해당 계정의 `_T`로 추적하고 모든 진단 호출을 `pcall`로 격리했다. 로그인 전체는 훅을 포함하여 준비 완료 또는 실패/종료까지 관측한다. 저장 준비 시간은 실제 `CollectPayloadsResult`를 포함한다. 상위 작업과 하위 I/O 시간은 겹치므로 더하지 않는다. 완료 관측 누락만으로 RPC가 여전히 실행 중이라고 단정하지 않는다.

서버 반환 이후 네트워크·클라이언트 렌더 시간, 모든 서비스의 캐시 적중률, 계정별 전체 크레딧 귀속까지 측정한 것은 아니다. LiveOps/시장/권한 캐시 정책은 그대로다. `credit_completion_probe.py`의 정적 지도는 현행 저장·페이지 호출 **42곳**의 관측 연결을 확인했지만 운영에서 모두 도달했다는 증거는 아니다.

### 3.8 시장 복구 시험의 누락 보완

신규 `economy/market_outbox_credit_regression.py`는 실제 outbox/시장 애플리케이션·도메인·저장·UoW를 실행한다. 1000005 읽기 실패의 outbox 보존, 다른 소유자 항목 비확인, 전역 활성화 뒤 개인 ACK 저장 실패의 메모리 복원, 이미 확인된 항목만 정리, 퇴거 영수증 복구, 같은 방출 재요청의 지급 포트 호출 1회, 서버 마감 전/정각 입찰을 검증한다. 클라이언트의 임의 시각 필드로 서버 마감을 되돌릴 수 없다. 기존 economy/core 분류에 등록했다.

시장 제품 코드는 이 시험 때문에 바꾸지 않았다. JSON·DataStorage·일부 대원/지갑·계정 저장·카탈로그·시계는 포트다. 이 9개 시험을 실제 지갑 영구 보존, 모든 환불/낙찰, 서버 간 경쟁의 종단간 검증으로 확대하지 않는다.

## 4. 측정한 효과와 해석 범위

| 측정 | 이전 | 이후 | 범위 |
|---|---:|---:|---|
| 빈 큐 초기 조회 이후 60초/12 polling | 초기 1 + 반복 12회 조회 | 초기 1 + 반복 2회 조회 | 명시적 호스트 시계·I/O 포트, 전체 운영 Get 절감률 아님 |
| 실제 생성 frozen 세션의 저장 크기 | 9286B | 7990B | 같은 전체 논리 객체, JSON/IO 일부는 호스트 포트 |
| 위 값의 4000B 모델 크레딧 | 3 | 2 | 값 한 개의 모델, 플랫폼 과금 실측 아님 |
| probe가 측정한 9개 쓰기 총 바이트 | 17452B | 16078B | 기존 live fixture + 실제 frozen input, 전체 플레이 비용 아님 |
| 위 9개 쓰기 값 모델 | 11 | 10 | 비용 합산에 포함하지 않은 정산/삭제/복구를 별도 계측해야 함 |
| allowlist의 4000B 이하 단일 값 커밋 | Set 2 | Set 1 | 영수증/다중 키는 대상 아님 |

신규 코덱은 데이터를 손실 없이 줄이지만 7990B는 8000B 경계에 가깝다. 한 입력에서 3→2가 되었음을 모든 계정·모든 JSON 구현에 일반화하지 않는다. 내용이 큰 입력은 계속 크기 검증을 거친다.

추가 helper 계측은 host Lua 5.4에서 I/O 관측+Activity 한 쌍을 10000회씩 5회 교차 실행했다. median은 비활성 11.722ms/활성 56.686ms로 쌍당 차이 약 4.50µs였다. 활동 버킷 117개를 남긴 GC 후 heap은 790.485→941.143KiB이고 `OnEndPlay` 후 790.423KiB였다. 계측용 합성 단일 값이며 실제 저장은 호출하지 않았다. 이는 게임 payload 절감, native CPU/프레임 지연, 전체 peak heap 보장이 아니다. 원문과 소스 지문은 `db_credit_completion_observation.json`에 보존했다.

작은 정상 자동 행동의 기존 최소 Set 3 + Delete 1은 단일 값 커밋 분기 후 최소 Set 2 + Delete 1이 된다. **월드 25명이 분당 10단계를 모두 지속하면 여전히 최소 Set 500/분·Delete 250/분이며, 보존본의 지급량 Set 350·Delete 100을 넘는다.** 실제 단계율/전투/접속 분포가 없는 상태에서 용량 해결을 선언하지 않는다. 정상 플레이를 강제로 늦추는 우회도 하지 않았다.

## 5. 채택하지 않은 변경과 재개 조건

AccountHead/전체 변경분 저장은 아직 필요성·전체 비용·마이그레이션·복구 지연을 증명하지 않았으므로 보류한다. 단순히 모든 `#keys==1` 경로를 바꾸지 않으며, 검토된 여섯 이유 외의 Transact는 유지한다.

초기 작은 표본만으로는 전투별 키 증가를 채택하지 않았다. 이후 실제 전투 생성기의 큰 결과와 동결 세션을 연결한 비교에 따라 §8의 제한된 구간 저장을 채택했다. 작은 이력은 기존 누적 방식으로 두며, 무제한 전투별 키 생성은 도입하지 않는다. 초기 기각 근거를 현재 P4 미구현 상태로 인용하지 않는다.

상대/시장/권한 캐시를 무조건 연장하지 않았다. 후보 선택 분포·마감·철회·영수증 의미가 달라질 수 있으므로 현재 조건을 유지한다. 자동삭제·고정 슬롯 재사용도 미완료 후보를 삭제하거나 늦은 조회에 다른 내용을 보일 수 있어 도입하지 않았다. 기존 고아 청크 수명과 정리 적체는 운영 관측 뒤 별도 안전 조건으로 해결해야 할 항목이다.

인스턴스별 임의 토큰·정상 요청 차단은 도입하지 않았다. 공유 메모리는 인스턴스 간 조정 후보지만 영속 잔액 저장소가 아니며, 재생성 시 초기 잔액을 중복 지급하지 않는 검증이 필요하다. 실제 운영 목표 부하가 관측된 뒤에만 필요 범위를 결정한다.

## 6. 이전 검증 이력 — 후속 현재 상태는 §8

### 6.1 완료한 실행과 재사용 범위

기준은 `feature/ui4` / `01a48557bfa1c3602fe5a4d662dcb6b4e8933c23`다. 직전 `node tools/msw/tests/run_architecture_review.cjs`의 종료 원문 `db_credit_resume_all3.log`를 회수했다. **104/105, exit 1**이며 당시 core 부분집합은 **76/76**였다. 별도 core 실행이나 현재 전체 작업 트리 통과 수치가 아니다. 실패는 `tooling/equipment_motion_hierarchy.test.cjs`의 `EquipmentGrid`에서 카드·간격·패딩·스크롤바 합계가 viewport에 들어가지 않는 검사 하나였다. 최종 재개 중 단독 재확인도 같은 실패였다. UI 최적화 제외와 타 작업자 변경 보존 조건에 따라 해당 UI와 assertion은 수정하지 않았다.

직전 전체 입력 2315개를 대조한 후, 이번에 바뀐 DB 계측·분석·로그인·live 경계와 새 시장 시험만 다시 검증했다. 최종 명령은 다음과 같다.

```powershell
python -B tools/msw/probes/credit_completion_probe.py --verify --output Docs/Operations/ReviewEvidence/2026-09-19/db_credit_completion_verification.json
```

**13/13 검사 파일 PASS, exit 0**, 시작 `2026-09-19T13:17:21Z` / 종료 `13:20:15Z`다. 제품·네이티브 정의·테스트/설정 등 감시 입력 **1502개**는 실행 중 변화가 없었다. 원문, 정확한 각 명령·시간·종료 코드·SHA는 [최종 증거 JSON](../../../../../Docs/Operations/ReviewEvidence/2026-09-19/db_credit_completion_verification.json)에 있고 `_01.log`부터 `_13.log`까지 연결된다. UI 자산/빌더는 다른 작업에서 계속 변경되므로 이 감시와 현재 전체 통과 주장에 포함하지 않는다.

| 검증 | 실제 결과 | 증거/범위 |
|---|---|---|
| 크레딧 관측·실제 로그→분석기 | 11/11 | 최종 `_01.log` |
| bootstrap 재시도·코덱 이관 | 13/13 | `_02.log` |
| 로그인 훅 실패 중단 | 19/19 | `_03.log` |
| 요청/퇴장 수명 | 6/6 | `_04.log` |
| live 체크포인트·ACK·인계·캐시 | 24/24 | `_05.log`; 기존 응답 검사 12개 포함 |
| 크레딧 소진·상위 재시도 | 21/21 | `_06.log` |
| v4 코덱·구버전 호환 | 1개 통합 검사 PASS | `_07.log`; 바이트/사전/손상 하위 assertion 포함 |
| 체크포인트 decode 실패 | 4/4 | `_08.log` |
| 시장 outbox·서버 마감 | 9/9 | `_09.log`; 일부 계정 기능은 포트 |
| 기존 최적화 회귀 | 26/26 | `_10.log` |
| 보안 검사 | 177 시나리오·386 RPC 경계 PASS | `_11.log`; native는 포트 |
| 구조 계약 | PASS | `_12.log` |
| 오프라인 분석기 | 29/29 | `_13.log` |
| 계측 통합·단계 시간·경제 저장 | 19/19, exit 0 | 별도 `python -B tools/msw/tests/storage/storage_credit_integration_regression.py`, 세션 73939, 32.772초; 이후 관련 파일 불변으로 재사용 |
| 개인 우편·시계 보정 | 33/33 | §3.3.1 및 직전 전체 원문; 새 Activity가 게임 동작을 변경한 것으로 해석하지 않음 |

신규 시장 등록 후 전체 카탈로그는 host 106개/core 77개다. **현재 106개를 새로 전부 실행한 것은 아니다.** 직전 전체 결과와 영향 재검증을 합산해 가상의 단일 전체 PASS를 만들지 않는다. 중간 실패·원문은 보존했고 기존 기대값·보존 한도·실패 처리를 완화하지 않았다.

문서 정리 후 다시 대조한 1502개 검증 입력과 13개 원문 로그의 SHA는 모두 같았다. 공통 하네스·Continuous Control/Contract도 불변이고 `git diff --check` 및 등록 목록 검증은 통과했다. HEAD와 빈 인덱스를 유지했다. [최종 종결 기록](../../../../../Docs/Operations/ReviewEvidence/2026-09-19/db_credit_completion_close.json)은 이 확인과 별도 통합 19개 결과의 도구 실행 식별자를 연결한다. 이번 마지막 계측 보완은 schema/CSV/게임 상태 전이를 바꾸지 않으므로 DB 표·StateMachine의 추가 정책 변경은 없다.

### 6.2 당시 P0–P7 판정 (이력)

| 계획 단계 | 현재 구현/검토 | 최종 배포 판정에 필요한 추가 근거 |
|---|---|---|
| P0 기준선 | 착수 SHA·Git 상태와 현재 I/O 경계 인수 | 목표 월드 접속/활동 비율·실제 단계율 확정 |
| P1 계측 | native 42개 지점·페이지·영수증, 로그→분석기, 단계/캐시/로그인 활동·지연 구간·helper 비용 확인 | Published 실제 비용, 클라이언트 포함 종단간 지연과 전체 서비스/계정 귀속 |
| P2 낭비 제거 | 1000005 내부/상위 재시도 차단, 관측 예외 격리 | 일시 장애·혼잡 시 실제 요청/복구 지연 |
| P3 공유 읽기 | 개인 우편 소유권·알림/조회 합치기·시계 보정, 시장 복구 회귀, 기존 LiveOps/권한 경계 보존 | 다중 인스턴스 알림·유실/만료 UX, 운영 플래그 상태 |
| P4 탐험 저장 | v4 무손실 사전·v2/v3 읽기·샘플 바이트 감소 | native JSON, 큰 실제 계정/전투의 전체 주기 비용·복구 속도 |
| P5 저장 경계 | 명시된 단일 값 분기와 동일 실패/ACK 보호, 다중/유료 Transact 보존 | native 부분/지연 결과·재접속 경쟁, 지원되는 writer 수명 |
| P6 운영 보호 | 독립 그룹 비용 시나리오와 불완전 관측 표기, 정상 대기 미도입 | 실제 목표 부하에서 남은 용량 차이 판정; 부족 시 추가 설계 |
| P7 통합/배포 | 직전 전체 104/105 회수, 영향 검사 13/13 및 통합 19/19, 문서/근거 연결 | 별도 UI 검사 실패, Maker build/play·reader 호환 배포·운영 부하 합격 |

따라서 로컬 구현 완료와 전체 계획의 운영 합격은 다르다. 선택적 고위험 대안을 기계적으로 구현하여 체크박스를 채우지 않지만, 위 외부 관문이나 아직 남는 처리량 하한을 완료로 처리하지도 않는다.

실제 Maker compile/play, native JSON 바이트 포맷, 인스턴스 이벤트 배달, Update/Transact의 타임아웃 후 완료·재접속 순서, 운영 접속 부하의 p95/p99·크레딧·정리 속도는 실행하지 않았다. 이 항목은 PASS가 아니라 출시 전 확인 대기다.

### 6.3 당시 안전 조건 및 S01–S24 대응 (이력)

I01–I05·I07–I08·I13·I16은 아래 대표 호스트 경계에서 소유권, 저장 후 공개, 원자성/영수증, 오류 복구와 실패 기본값을 확인했다. I06의 인스턴스 간 늦은 쓰기 차단은 native 보장이 확인되지 않아 별도 보류다. I09–I12·I14–I15의 보상·틱·선택권·기록·정상 사용자 정책은 변경하지 않았다. 이 코드 보존이 운영 지연/전체 영수증 수명/GC 경쟁까지 입증한 것은 아니다.

아래 파일은 `tools/msw/tests/` 기준이며, 모든 호스트 검증은 해당 fixture의 입력·포트 범위에 한정한다. 해당 항목 전체를 native PASS로 표시하지 않는다.

| 항목 | 현재 근거 | 남은 범위 |
|---|---|---|
| S01 동일 요청 반복 | economy/alliance_war_claim·inventory_dismantle 회귀 | 전체 서비스·native 재요청 |
| S02 다른 요청 ID의 같은 경제 효과 | alliance_war_claim의 동일 보상 식별자 | 다른 경제 도메인 전수 보장 아님 |
| S03 같은 ID/다른 인자 | inventory_dismantle·alliance_donation | 실제 RPC/서버 경쟁 |
| S04 소유자/run/키 변조 | storage/manual_replay_identity·auto_archive_detail_binding | native 신원과 다중 서버 |
| S05 숫자·크기·UTF-8 | persistence_architecture·storage_credit_observation | native JSON/마샬링 |
| S06 저장 전 종료 | exploration/minigame_persistence의 prewrite 거절·복원 | 실제 프로세스 종료 |
| S07 준비 본문 일부 성공 | storage/exploration_checkpoint_archive·storage_credit_integration | 실제 부분 성공 응답 |
| S08 저장 후 응답 유실 | minigame_persistence·personal_mail_ack | native 지연/재접속 순서 |
| S09 timeout 뒤 늦은 저장 | 기존 불확실 저장 차단 유지 | 새 세션과의 native 선후 관계 미검증 |
| S10 두 서버 경쟁 저장 | 계정 내 guard/FIFO 유지 | 서버 간 fencing 증거 없음; 취약점 존재나 해결을 단정하지 않음 |
| S11 저장 중 변경·퇴장 | storage_credit_integration·review2_request_lifecycle | native 퇴장 수명/지연 저장 |
| S12 소진·장애·충돌 | storage_credit_exhaustion | 플랫폼 실제 소진/혼잡 |
| S13 퇴거 뒤 오래된 요청 | alliance_donation·inventory_dismantle의 대표 영수증 경계 | 모든 도메인의 무기한 중복 방지 아님 |
| S14 전투 ACK·재접속 | exploration/live_auto_checkpoint·manual_command_response | 실제 재시작/네트워크 |
| S15 자동→수동 인계 실패 | live_auto_checkpoint·takeover_cancel | 실제 서버 인계 |
| S16 손상·순서 오류 | storage/checkpoint_decode_failure | 변경분 체인은 미도입; native 손상 입력 |
| S17 GC·준비/게시/읽기 경쟁 | live_auto_checkpoint·manual_replay_retention_backlog의 제한된 실패/삭제 경계 | native 경쟁·고아 생성/정리 지속률 |
| S18 우편 알림·예약 | economy/personal_mail_ack | 실제 인스턴스 전달/유실·만료 UX |
| S19 철회·권한 경쟁 | economy/campaign_revoke의 stale/조회/저장 실패 | native 조회-커밋 경쟁의 전체 순서 |
| S20 시장 복구·마감 | 신규 economy/market_outbox_credit 9개 | 실제 지갑·환불·낙찰 전체/경쟁은 별도 |
| S21 UTC·미접속·규칙 변경 | personal_mail_ack의 역행/정지/급증·예약 | 에너지/시설 전체 및 native 장기 미접속 |
| S22 구/신 포맷·재작성 | active_run_codec_credit·bootstrap_load_retry | 실제 혼합 배포·롤백 절차 |
| S23 조정기·공유 메모리 재시작 | 조정기 미도입, 선택적 대안 | 도입 결정 시 재생성/예산 중복 검증 필요 |
| S24 반복 조회/알림 | personal_mail_ack·계측 버킷/입력 상한 | 월드 전체 반복 접속·CPU·메모리 부하 |

다른 연속 검토의 Control/Contract와 UI 자산·빌더·기존 코덱 변경은 이번 DB 정리로 덮어쓰지 않는다. P0–P7의 다음 공통 행동은 승인된 실제 환경에서 현재 계측으로 정상/대형 계정의 전체 탐험·로그인·복구·정리 주기를 수집하여 §4의 잔여 용량 하한과 §6.3의 native 관문을 판정하는 것이다. 이 실행은 본 작업에서 수행하지 않았다.

## 7. 운영 검증 순서

권한이 있는 서버 진단 컨텍스트에서 `_DiagnosticLogLogic:ConfigureStorageMetrics(true)`로 관측 세대를 시작하고 실제 정상 플레이/큰 계정/재접속/우편/정산을 수행한 뒤 `_DiagnosticLogLogic:ReportStorageMetrics()`를 호출한다. 이 함수는 계정 데이터를 저장하거나 실제 크레딧 잔액을 재설정하지 않는다. 클라이언트 RPC로 노출하지 않는다.

로그를 프로젝트 내 승인된 증거 경로에 보관하고 다음처럼 분석한다.

```powershell
node tools/msw/storage_credit_report.cjs --users 25 Docs/Operations/ReviewEvidence/2026-09-19/native_credit_sample.log
node tools/msw/tests/run_architecture_review.cjs --suite core
node tools/msw/tests/run_architecture_review.cjs
```

`native_credit_sample.log`는 위 검증으로 별도 수집해야 하는 입력 예시이며 이번에 존재하거나 생성한 운영 로그가 아니다. 정확한 월드 접속자 수·활동 사용자 비율·인스턴스별 시간대·관측 누락 여부를 함께 기록한다. 정상 행동/전환/보상/기록이 보존되고 추가 인위적 대기가 없으며, 독립 그룹별 전체 주기 비용이 목표 부하 안에서 유지되어야 최종 운영 합격이다.

기존 reader가 남아 있는 운영 월드에는 v4 writer를 먼저 배포하지 않는다. 신구 reader 호환, 큰/작은 실제 값, 실패·재시도·재접속·알림 유실을 먼저 확인하고 단계적으로 적용한다. 저장 포맷 전환 후 장애 시 과거 계정 snapshot으로 복귀하지 않는다.

reader-first 준비 모드는 `PersistencePayloadCodecLogic.EnableActiveRunV4Writes=false`, `LiveAutoExplorationApplicationLogic.ReplaySegmentsEnabled=false`, `ReplayBodyReuseEnabled=false`다. CSV/registry는 현행 그대로 두며 내부 writer만 v3를 쓴다. 모든 reader는 v3/v4/누적/구간/중복 본문을 읽고, v3를 v3로 계속 재작성하지 않는다. 공개 v3 descriptor 쓰기 허용은 여전히 false다. 기존 구 서버 정리와 native 확인 후 먼저 v4, 다음 구간/본문 재사용을 활성화한다. 문제가 생기면 이 decoder를 유지한 빌드에서 writer만 끈다. 플래그를 껐다고 모든 기존 구간 저장본이 사라지지 않으므로 decoder 없는 과거 실행 파일로 롤백하지 않는다. 실제 운영 배포는 수행하지 않았다.

## 8. 후속 비플레이 구현 및 최종 검증

### 8.1 P4의 실제 추가 구현

큰 이전 리플레이 본문(16000B 이상)을 immutable prefix로 유지하고 새 tail만 저장한다. 닫힌 구간 7개와 tail의 **총 청크 합계 8**을 상한으로 두며, 다음 저장이 상한을 넘기면 기록 전체를 새 누적 본문으로 합친다. 작은 이력은 기존 누적 방식이다. 재접속은 main 뒤 모든 replay 청크를 **한 BatchGet**으로 읽고, 잘못된 manifest는 그 호출 전에 거절한다. 원본 전투·HP·가방·RNG·ID·순서·확인/수동 인계 경계를 생략하지 않는다.

추가 실측에서 real producer `AutoExplorationCombatLogic`이 같은 전투를 `autoBattleReplays`와 player `lastCombatReplay`에 함께 넣는 것을 확인했다. cycle 입력에도 이 사실을 반영하여 baseline의 매 행동 main 비용이 빠지지 않게 했다. 새 writer는 깊이32/방문100000의 정확한 값 비교가 성공할 때만 마지막 player 전투를 재사용한다. 다름/비교 상한은 인라인 보존으로 fallback한다. 복원은 독립 복사본을 생성하고 저장 전용 index를 제거한 뒤 캐시·후속 행동·인계로 전달한다. 자료가 누락되면 임의 전투 재실행이나 기본값 복구를 하지 않는다.

새 replay 준비→main 저장→PendingJobs 확정→캐시 반영→이전 참조 차집합 정리→응답 순서를 유지한다. main 성공 전 session의 저장 메타데이터를 갱신하지 않는다. main 오류/예외는 아직 게시하지 않은 새 본문만 정리하고 원래 실패를 유지한다. owner commit 결과가 불확실하면 candidate 삭제로 확정 데이터를 손상시키지 않는다. Delete/DeleteMany는 정상 코드뿐 아니라 전체 성공 키를 확인하며, 잘못된 참조 형태/길이/bytes는 무조회·무삭제로 거절한다. DeleteSession의 소유 세션 로드가 실패하면 main 삭제도 보류한다. 이 guard는 기존에 존재하던 잘못된 참조의 후행 삭제까지 막으며, bytes 형식만으로 소유권을 증명한다는 뜻은 아니다.

### 8.2 동일 입력 비교

아래는 현재 v4 codec과 실제 전투 생성 결과를 사용한 **호스트 포트 비교**다. 양쪽 성공 command 수, 전체 복원 논리 상태 SHA와 공개 DTO SHA가 동일하며 종료 후 대상 checkpoint key가 0개임을 확인했다. 출발 에너지/전체 로그인/보상·RunHistory·fact outbox 정산/다른 공유 기능은 이 trace에서 실행하지 않았으므로 전체 게임 비용으로 확대하지 않는다. 해당 별도 경계는 전체 호스트 회귀에서 검증하고 native 전체 주기 계측은 실행 담당이 수행한다.

| 입력 | commands | Get 이전→이후 | Set 이전→이후 | Delete 키 모델 이전→이후 |
|---|---:|---:|---:|---:|
| 작은 실제 전투 2회, 이동 4회, ACK/재접속/종료 정리 | 8 | 7→7 | 23→23 | 11→11 |
| 생성 동결 세션, 큰 전투 4회/이동 8회 | 16 | 205→159 | 387→127 | 21→21 |
| live 회귀 세션, 큰 전투 8회/이동 16회 | 32 | 601→521 | 939→181 | 44→41 |

근거 `db_credit_last_replay_green.log`의 `REPLAY_CYCLE_COMPARISON`이다. 큰 세션은 8번의 cold reconnect와 terminal cleanup도 합산했다. 호스트 지연/샘플 heap은 같은 로그에 있으나 JSON·저장 포트 비용을 포함하고 표본 수가 적으므로 native p95/p99 개선 보장으로 쓰지 않는다. 초기 9286→7990B 사전 비교와 이 구조 비교는 기준이 다르므로 절감률을 합산하지 않는다. 작은 무전투 행동의 최소 Set2/Delete1 하한은 그대로이며 임의 접속자 수의 용량 합격은 아니다.

### 8.3 배포 준비와 정리 점검

reader-first 모드를 제품에 구현하고 기존 v2→v3 일회 재작성, v3/v4 읽기, v3 rewrite 반복 방지, 다른 코덱 불변, 구간/중복 본문 writer rollback을 회귀로 확인했다. read 지원을 제거하지 않는 플래그 조합은 §7을 따른다. 실행 담당에게 별도 구현을 요구하지 않으며 실제 Maker/비공개 서버에서 같은 조합을 실행·검증하도록 전달한다.

`credit_checkpoint_inventory.py`는 전체 등록 root·보조 manifest·청크 inventory와 준비/불확실/read pin을 따라 현재 참조를 보호한다. actual SaveSession/checkpoint/codec가 만든 export를 시험했고, 누락/손상/불완전 자료에는 후보를 내지 않는다. 정확한 reference shape와 구간/tail/전체 개수 교차검증으로 숨은 중첩 참조와 누락된 tail을 고아라고 표시하지 않는다. 입력·방문·깊이·출력 오류 수에 상한이 있고 DB 호출/삭제 모드는 없다. `deletionAuthorized=false`는 항상 유지한다. 정리 담당은 native 쓰기/읽기 종료와 완전한 자료를 별도로 입증하고 최신 참조를 재대조해야 한다. age-only GC·고정 슬롯 덮어쓰기·무한 재시도 장부는 추가하지 않았다.

`credit_capacity_scenario.py`는 월드 전체 N의 단일 예산, 독립 그룹, 2분분 누적 버퍼 및 지속 수요와 정리 적체를 계산한다. 시나리오는 목표 동접·실제 단계율의 대체가 아니다. `credit_session_order_probe.py`는 native 포트를 늦은 쓰기 허용/거절로 구분해 필요한 보장을 드러낸다. 허용 포트의 늦은 쓰기 반례를 실 플랫폼 exploit이나 원자 커밋 API에 없는 fencing 구현의 근거로 오인하지 않는다. S09/S10은 실제 두 서버·재접속 수명의 실행 관문이다.

### 8.4 유일한 전체 실패 수정

직전 전체 실행 `db_credit_nonplay_full_final_result.json`은 **108/109, 종료1**, 실행 중 입력 변경0이었다. 실패는 장비 grid 잘림 하나다. 독립 점검에서 Equipment required1150>viewport916, Growth998>916 및 Growth root112/내용114 불일치를 확인했다. nine-slice Scale 문제가 아니었다.

기존 skin·UUID·콜백·우측 패널·높이를 유지하고 builder의 부분 geometry override만 바로잡았다. Equipment994/Growth998 viewport, 8열112, gap10/padding8을 복원했고, 양쪽 left panel은1008x760/[-265,-75]로 우측 끝239와 detail 왼쪽261의22px 간격을 유지한다. 수정은 `patch_warehouse_blue_soft_volume.cjs --repair-grid-only`와 UIBuilder만 사용했다. 1053 entity의 UUID·비대상 entity·대상 비geometry 컴포넌트 지문은 같고 두 번째 실행은 바이트 동일했다. 기존 equipment_motion_hierarchy 및 ui_nine_slice_policy 기대값을 바꾸지 않고 통과했다.

### 8.5 최신 전체 검증

최종 제품·검사·데이터·도구를 고정한 전체 호스트 실행의 실제 결과와 입력/원문 지문을 이 절에 기록한다. 과거 104/105·108/109와 개별 통과를 합친 가상 PASS를 만들지 않는다. 실행 전후 다른 작업자의 변경이 발견되면 영향 범위를 다시 확인한다. Maker·실제 데이터 저장·배포·결제는 실행하지 않았다.

### 8.6 현재 계획 대응과 실행 담당 경계

P0 기준선/전체 입력 SHA·공식 근거 범위를 남겼고 P1 단계/캐시/페이지/최종 값 계측, P2 재시도·dirty 보호, P3 우편 알림·시장 복구·로그인 관측, P4 구간/중복 본문·크기/복원 비교, P5 allowlist/reader 호환·소유권 실패 차단, P6 지속 용량/정리 점검, P7 전체 회귀·배포 스위치/인계 준비를 구현·검증한다. 모든 운영 목표나 임의 장애에서의 합격을 선언하지 않는다.

S01–S15 및 S18–S20·S24의 기존 호스트 경계는 전체 실행에서 다시 확인한다. S16은 새 manifest 순서·컴팩션·손상·중복 본문 복원 검사를 추가했다. S17은 준비/owner 실패·살아 있는 prefix·삭제 ACK·pin/inventory 검사를 추가했다. S21은 `utc_settlement_credit_regression.py`의 실제 에너지/시설 코드와 현재 CSV를 사용한 8개 역행/기한/장기 미접속/중복/저장 실패 회귀를 추가했다. S22는 v3 writer/v4 reader 및 구간/본문 writer rollback을 추가했다. S09/S10의 native 선후 관계와 S17의 실제 늦은 I/O는 호스트 포트로 해결됐다고 표시하지 않는다. S23 조정기는 도입하지 않아 예산 재생성 경로 자체가 없다.

실행 담당은 실제 Maker 컴파일/정식 플레이 경로, native JSON/ACK/페이지/1000005·타임아웃, 두 서버의 늦은 쓰기/재접속, 구 reader drain과 writer 조합, 실제 우편 알림/시장 기한, 큰 계정·전체 탐험/정산/로그인/퇴장/정리 trace를 검증한다. 그 결과가 현재 전제를 깨면 임의 설정 완화 대신 정확한 반례를 보고한다. 운영 DB·실제 결제·삭제·배포에는 별도 권한이 필요하다. 정상 행동 간격·보상·기록 축소·전면 AccountHead 전환은 실행 담당의 임의 대안이 아니다.
