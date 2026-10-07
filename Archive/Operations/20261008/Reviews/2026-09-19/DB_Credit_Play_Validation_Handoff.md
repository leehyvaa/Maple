# DB 크레딧 변경 — 실제 엔진/플레이 검증 담당 인계

작업 ID: `DB-CREDIT-V2-IMPLEMENTATION-20260919`. 대상 `C:\DungeonExplorers` / `feature/ui4` / HEAD `01a48557bfa1c3602fe5a4d662dcb6b4e8933c23` 위 작업 트리다. HEAD만 같다고 같은 입력으로 판단하지 않는다.

사용자는 비플레이 구현·호스트 검증은 주 담당이 마무리하고 실제 플레이 검증만 다른 에이전트가 수행하도록 지정했다. 이 문서는 구현을 새로 기획하거나 정상 행동을 늦추라는 지시가 아니다. 현재 구현·판정은 [구현 보고서 §8](DB_Credit_Optimization_Implementation.md#8-후속-비플레이-구현-및-최종-검증), 정확한 입력은 `../../ReviewEvidence/2026-09-19/db_credit_all_nonplay_final2_inputs.json`, 전체 호스트 결과는 `db_credit_all_nonplay_final2_result.json`을 먼저 읽는다.

## 1. 실행 전 보호 조건

프로젝트 AGENTS/관련 MSW Skill과 실제 Maker MCP 절차를 따른다. refresh/compile/play와 실제 로그 확인을 실행하고, 도구 호출 전달 성공만으로 내부 스크립트 성공을 판정하지 않는다. 웹용 proxy/wrapper로 Maker를 대신 조작하지 않는다. 실제 플레이는 정식 사용자 요청·Navigate 경로를 사용하며 뷰 Open을 직접 호출해 정상 진입으로 보고하지 않는다.

승인된 격리 Maker 또는 비공개 시험 환경의 폐기 가능한 시험 계정만 사용한다. 이 지시는 운영 DB 수정·실제 결제·배포·고아 자동삭제를 승인하지 않는다. native 다중 인스턴스에 별도 권한/환경이 없으면 해당 사례를 NOT_RUN으로 남긴다. 호스트 반환 코드 주입을 실제 DataStorage 장애로 표현하지 않는다.

기존 사용자/다른 세션 변경·Control/Contract·기록·영수증을 보존한다. commit/staging/reset/clean/브랜치 전환을 하지 않는다. 기대값 완화·보상/틱/기록 수 변경·정상 간격/10초 요청 제한 연장은 금지한다. 실행 중 반례가 발견되면 입력/순서/실제 로그와 최소 재현을 남기며 임의의 전면 저장 프로토콜 변경으로 시험을 통과시키지 않는다.

## 2. 준비된 배포 스위치

아래는 서버 Logic의 기존/신규 property이며 클라이언트가 선택하는 모드가 아니다. 각 인스턴스에서 시험 계정의 최초 저장 전에 실제 적용값을 확인한다. 설정 전환은 관련 계정 작업과 native 저장이 진행 중이지 않은 경계에서만 한다. 준비된 본문과 main/owner commit 사이에 스위치를 바꾸며 정상 배포를 재현했다고 하지 않는다. 진단 목적으로 서버 메모리 property를 바꾸는 것과 배포된 모든 서버의 설정 변경은 다르다.

| 단계 | EnableActiveRunV4Writes | ReplaySegmentsEnabled | ReplayBodyReuseEnabled |
|---|---|---|---|
| A: reader-first 준비 | false | false | false |
| B: v4 사전 쓰기 | true | false | false |
| C: 구간/중복 본문 쓰기 | true | true | true |
| D: 호환 복구 빌드 | false | false | false |

첫 속성은 `_PersistencePayloadCodecLogic`, 뒤 두 속성은 `_LiveAutoExplorationApplicationLogic`에 있다. 현재 소스 기본값은 모두 true이므로 A 시험을 기본 실행이라고 가정하지 않는다. A→B/C 전환은 모든 기존 reader가 신형 포맷을 이해하거나 구 인스턴스가 정리된 조건에서만 진행한다. D도 **현재 decoder를 가진 빌드**다. 기존 구간 저장본은 플래그를 꺼도 남을 수 있다. 구 decoder 실행 파일·이전 고정 키·이전 계정 snapshot으로 재산을 되돌리지 않는다.

모든 단계에서 v2/v3 사전/지문·v4 reader, 누적/구간 replay reader와 마지막 전투 body binding reader를 유지한다. A/D는 v3를 v3로 반복 재작성하지 않으며 v4 읽기도 강제 downgrade하지 않는다. public v3 descriptor 쓰기는 여전히 거절된다. v2는 현행 호환 writer로 한 번 재작성될 수 있다.

## 3. 실제 확인할 사례

| ID | 실행 | 반드시 확인할 결과 |
|---|---|---|
| N01 | 현재 소스 refresh/compile/play, 새 계정 및 기존 계정 로그인 | mLua 문법/타입 오류 없음. 전체 hydrate/검증·로그인 훅 완료 전 요청 준비가 열리지 않음. 실패/미로딩을 빈 계정으로 저장하지 않음. |
| N02 | A에서 만든 v3 저장본을 다시 로그인, B/C로 읽고 쓰고 D로 재접속 | v3 rewrite 반복 없음. v4/구간/본문 binding을 D에서도 읽음. 기존 재화·가방·전투 ID·영수증·RNG·선택 상태 보존. |
| N03 | 작은 전투와 실제 큰 전투가 포함된 자동 탐험, 일반 이동·ACK·재접속 | 새 전투가 없는 행동은 replay prefix 재사용. 구간+tail 합계8청크 이하, main 뒤 replay 한 배치. 같은 확정 전투 재생, 추가 피해/지급/추첨 없음. |
| N04 | 여러 큰 확정 전투를 가진 포착된 유효 세션으로 native 저장/복원 경계 시험 | 7개 닫힌 구간을 넘는 준비는 전체 본문으로 합침. 성공 전 prefix/메타 공개 없음. 구/신 논리값·배열 순서·lastCombatReplay 독립 복원 동등. 구성 입력 시험은 정상 전체 플레이와 분리 표기. |
| N05 | 실제 전투 확인 전/후 자동→수동 개입, 인계 응답 유실 뒤 재접속 | 동일 run·가방·HP·게이지·잠금과 입장비 유지. 미확인 전투 건너뛰기/선계산·두 번 차감 없음. 최근 기록/전체 reportFacts 유지. |
| N06 | 지원되는 실제 장애 조건의 부분 ACK/저장 오류/timeout/복구 | 미저장 결과 공개 없음. 결과 불확실 시 후속 저장 차단. 이미 저장된 사실을 재추첨/환불/재지급하지 않음. 코드 주입은 별도 호스트/격리 사례이고 native 증거로 대체 금지. |
| N07 | 두 서버/세션의 같은 계정 쓰기, 이전 native 요청이 새 세션 뒤 끝나는 조건 | 새 확정 상태를 이전 쓰기가 덮지 않음. 실제 native 제출/완료 순서와 각 세션의 값/버전을 기록. 메모리 대기·로컬 mutex·payload epoch만으로 PASS 금지. |
| N08 | 우편 활성 시험의 같은 서버/다른 서버 알림·중복/역순/유실·예약·명시 새로고침 | 빈 큐30초/조회 합치기5초, 기한은 UTC, 간격은 ElapsedSeconds. 알림만으로 지급하지 않음. 개인 저장 후 전역 ACK 실패는 지급/영수증 보존. 철회·만료 우편을 stale 캐시로 지급하지 않음. 기본 비활성 기능을 운영에서 임의 활성화 금지. |
| N09 | 에너지/시설의 기한 전/정확한 기한/지난 시각·재접속·재시도 | 현재 CSV 상한/주기 유지, 중복 완료/회복 없음. 과거 시각을 가진 격리 입력은 실제 수개월 미접속 시험이라고 표현하지 않음. 호스트 OS/운영 서버 시계 변경 금지. |
| N10 | 시장 방출·입찰·마감·outbox 확인 저장 실패 후 복구 | 서버 기한 판정, 소급 입찰 없음. 확인되지 않은 outbox 유지, 이미 확정된 방출/지급 반복 없음. 실제 지갑/낙찰/환불 소비까지 확인한 범위를 구분. |
| N11 | 참조 교체/컴팩션/정리 실패·동시 읽기·불확실 후보 | 살아 있는 prefix 보존, 불완전 삭제 ACK를 성공 처리하지 않음. 소유 세션 로드 실패 시 main 삭제도 보류. BatchDelete 1000002가 섞인 키에서 의미하는 바와 지연 쓰기 후 고아 생성은 실제 API로 별도 확인. |
| N12 | 장비/성장 목록 정상 진입·스크롤·클릭 | 런타임에서도 8열112 셀과 내용·viewport가 맞고 잘림/클릭 오프셋이 없음. 소스 authoring 통과를 렌더 통과로 대신하지 않음. 작은 텍스트를 축소 screenshot으로 판독했다고 주장하지 않음. |

N07은 특히 중요한 출시 관문이다. `credit_session_order_probe.py`에는 **늦은 쓰기를 허용하는 포트에서의 조건부 반례**가 있다. 그 포트가 실제 MSW 동작이라는 증거는 없다. 반대로 재현을 못 했다는 사실만으로 native 소유권/순서 보장이 입증되는 것도 아니다. 실제 API/서버 수명 근거가 부족하면 UNPROVEN으로 보고한다. 이 작업에 도입하지 않은 AccountHead/공유 예산 조정기의 시험을 실행했다고 표시하지 않는다.

## 4. 측정과 비교

서버 진단 컨텍스트에서 다음 기존 함수를 사용한다. 함수 호출은 메모리 관측 세대만 변경하며 DB 잔액·계정 상태를 초기화하지 않는다. 클라이언트 진단 RPC를 새로 추가하지 않는다.

```lua
_DiagnosticLogLogic:ConfigureStorageMetrics(true)
-- 정식 플레이/검증을 수행한다.
_DiagnosticLogLogic:ReportStorageMetrics()
```

Get/Set/Delete/ListSorted를 따로 보고, 반복 누적 덤프를 더하지 않는다. 같은 시각 범위가 아닌 서버/세대의 분당 수치를 합치지 않는다. `--users`는 운영자가 입력한 월드 전체 N이며 도구가 측정한 값이 아니다. Activity는 native 호출/과금이 아니고 LOGIN_TOTAL·ACCOUNT_OPERATION의 중첩 시간을 서로 더하지 않는다. 히스토그램 p95/p99는 구간이며 정확한 응답 지연이 아니다.

```powershell
node tools/msw/storage_credit_report.cjs --users 25 Docs/Operations/ReviewEvidence/2026-09-19/native_credit_sample.log
```

`native_credit_sample.log`는 앞으로 실제로 수집해야 하는 예시 이름이다. 기존 호스트 로그에 native라는 이름을 붙여 대신하지 않는다. 공식 사용량 문서 1044/1045는 웹 파서에서 제목/2026-08 갱신일만 확보됐으므로 실제 최신 정책 본문·BatchDelete/Update 세부 비용과 운영 계측을 대조한다. 프로젝트 보존본의 키별4000B/Transact2배/그룹별 예산은 모델로 구분한다.

작은/일반/대형 계정, 짧은/긴 탐험, 큰 전투, 정상 빠른 조작, 몰리는 로그인, 우편/시장/정산/정리가 겹치는 조건을 나눈다. 실제 성공 내부 단계 수와 전투 확인 시간을 기록하고, 입력 속도를 늦춰 맞추지 않는다. 누적 버퍼를 넘는 지속 구간과 여러 전체 탐험·로그인·퇴장·정리 주기를 포함한다. 출발·전체 훅·보상/기록/fact outbox·재접속·정리 비용을 포함해야 전체 주기라고 부른다.

복원 비교는 가능한 한 같은 포착된 유효 입력의 격리 저장 경계에서 수행한다. live 운영 계정에 과거 snapshot을 복구해 A/B 시험하지 않는다. 물리적 checkpoint prefix/참조배열/binding과 진단 시간만 사전에 지정한 비교 제외 대상이다. run/job/item/receipt ID, RNG, tick, HP/가방/보상/배열 순서는 제외하지 않는다. JSON 객체의 단순 키 출력 순서가 다른 경우 논리 객체로 대조하며, 정규화 항목을 결과 전에 고정한다.

## 5. 정리 자료와 결과 형식

고아 후보 조사에는 `tools/msw/probes/README.md`의 `credit_checkpoint_inventory.py` 입력 형식을 사용한다. 한 계정의 모든 enabled root와 RunHistory/auto-snapshot 등의 보조 manifest, actual 청크 크기/decoded body, 준비·불확실·읽기 pin을 포함해야 한다. namespace 목록의 완전성, native 늦은 쓰기/읽기 종료, 권한은 별도 사실이다. 도구는 삭제를 실행하지 않으며 `deletionAuthorized=false`를 유지한다. 실제 삭제는 이 검증 지시의 범위가 아니다.

각 사례는 다음을 보고한다.

```text
source HEAD + 검사 입력 SHA / runtime SDK / 격리 환경 범위
case ID / 실제 서버 writer flags / PASS 또는 FAIL 또는 NOT_RUN·UNPROVEN
실제 실행 도구·요청 / native 제출·완료·응답·재접속 순서
원래 결과 코드 / 재화·영수증·run·리플레이·참조의 보존 결과
그룹별 비용 / 성공 내부 단계 수 / 정상 추가 대기 / 응답·복구 지연
호스트 포트·구성 입력·실제 전체 플레이의 구분
근거 로그/파일 / 미실행 사유 / 발견된 정확한 반례
```

원문과 로그는 새 `Docs/Operations/ReviewEvidence/<날짜>/` 파일로 남기고 기존 증거를 덮어쓰지 않는다. 정상 목표에서 반복적인 추가 credit wait/정리 적체 또는 늦은 쓰기 덮어쓰기가 있으면 해당 관문은 FAIL이다. 데이터 보호용 차단이 작동한 것과 정상 용량을 충족한 것은 별도 판정이다.
