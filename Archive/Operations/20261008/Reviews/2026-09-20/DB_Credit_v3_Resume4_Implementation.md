# DB Credit v3 — resume4 구현과 검증 인수

## 판정 원칙

사용자 요구는 MSW 크레딧 한도 안의 안정적인 사용량, 정상 플레이의 쾌적함, 데이터 변조·중복 지급·버그 악용·손실 방지다. 분석용 인원/활동량을 사용자 운영 목표로 바꾸지 않는다. 호스트 실행, 현재 소스 일치, 실제 MSW 실행, 운영 부하 합격을 서로 다른 판정으로 남긴다.

`MSW_Responsibility_Boundary.md`의 2026-09-20 사용자 결정이 과거 자체 계정 fencing 요구보다 우선한다. MSW의 계정 세션 소유권을 lease/token/TTL/소유자 표로 재구현하지 않는다. 게임 업무의 원자성·공유 거래 CAS·확정 영수증·불확실 저장 차단·동기 UserLeave 저장은 유지한다. 운영 DB, 실제 결제, 삭제 스캔, 배포, 운영 writer flag 변경은 이 작업에서 실행하지 않는다.

**이 문서는 검증 진행 중 작성되었다. 실행 결과는 아래 증거 디렉터리의 각 `*_result.json`과 로그가 우선한다. 아직 채워지지 않은 항목을 PASS로 해석하지 않는다.**

## 1. 시작점과 증거 보존

- 작업 트리: `feature/ui4`, 인수 HEAD `a105b5c3d954bfc3c64a488d75987829b83293ac`.
- 기준 기록: `Docs/Operations/ReviewEvidence/2026-09-20/db-credit-v3-resume4/baseline.json`. 당시 Git status와 RootDesk mLua/CSV 및 도구 소스 1,077개의 SHA-256을 함께 보존했다.
- 같은 작업 폴더에서 시설·부상·전투·UI 등 별도 변경이 진행되고 있었다. 이를 되돌리거나 DB 변경의 성과로 합산하지 않았다.
- 새 실행은 `run_recorded.py`로 원문 로그, 명령, UTC 시각, exit code, 실행 전 입력 SHA-256, 실행 중 변경 목록, 로그 SHA-256을 별도 파일에 남긴다. 기존 증거 파일은 덮어쓰지 않는다.

## 2. 이번 제품 수정: 자동 탐험 상한에서 멈추는 결함

수정 범위는 `LiveAutoExplorationApplicationLogic.Advance`의 일반 자동 탐험 종료 경계다. 실제 로그인→출정으로 생성된 BOSS 입력이 기존 `AUTO_MAX_STEPS=96`에 도달한 뒤 `AUTO_STEP_BUDGET_EXHAUSTED`로 정산하지 못하는 반례가 나왔다. 일괄 자동 시뮬레이션은 같은 상한을 정상 종료 경계로 사용하고 있었다.

마지막 허용 step의 기존 처리와 진행 없음 검사가 끝나면 `finished`를 저장한다. 이미 상한에 멈춘 이전 checkpoint는 추가 시뮬레이션 없이 종료한다. 마지막 전투 확인이 남아 있으면 계속 RUNNING이며, ACK·checkpoint 저장·owner commit이 성공해야 CLAIMABLE이 된다. hard failure와 no-progress guard는 실패를 유지한다. CSV 상한, RNG, 추첨, 보상, 공유 라운드 budget을 바꾸지 않았고, 정산은 기존 deferred cargo/materialized result 경로를 사용한다.

`live_auto_step_budget_regression.py`의 5개 단독 회귀가 통과했다. 작은 정책값을 사용하는 명시적 호스트 fixture의 검사이며, 실제 CSV 96단계 입력은 별도 연결 검증이다. GDD·Architecture Guide·StateMachine Matrix에도 이 종료 계약을 반영했다.

## 3. 실제 연결 경계

`credit_full_flow_probe.py --actual-lifecycle`은 기존 조각 합산 보고서와 별도다. 현재 제품 메서드와 CSV로 다음 경계를 연결한다.

1. 실제 ProjectReadiness/ContentValidator, 13개 도메인 초기화/이관/codec/hydrate와 4개 로그인 hook.
2. 그 로그인에서 확정된 13개 logical/stored 값과 모든 개인·공유 레코드를 실제 출정에 전달. 임의 job ID나 보상 결과를 새로 만들지 않는다.
3. 실제 SharedEndgame 조회, 빈 공유 월드의 실제 NPC 보완, 공개 snapshot/index 게시, 개인 출정 archive 저장. 기존 재구성 archive 비용은 이 모드에서 0/미실행으로 대체해 이중계상하지 않는다.
4. 같은 job/session/RNG로 실제 자동 scheduler·전투·전투 ACK를 진행하여 finished/CLAIMABLE에 도달.
5. 같은 완료 입력으로 실제 ClaimAuto, 재화·인벤토리·대원 성장·RunHistory·GameplayFactOutbox·목표 projection과 원자 저장, 이후 정산 ACK.
6. 실제 OnUserLeave→FlushOnLeave, 모든 레코드를 유지한 전체 bootstrap 재접속, 실제 LoadArchive를 통한 전체 결과/동결 입력/전투 재생 기록 복원.

각 저장 표현은 독립된 native-shaped 런타임에서 같은 서버 clock/GUID 입력으로 실행한다. JSON/DateTime/GUID/entity/DataStorage는 명시적 호스트 포트다. 이것은 MSW 엔진·네트워크·실제 과금·렌더링을 실행했다는 뜻이 아니다. 공유 정렬 포트는 현재 사용하는 오름차순과 최대 25행/키만 지원하며, 그 밖의 입력은 성공으로 꾸미지 않고 거절한다.

### 내용 보존과 실패 경계

전체 13개 도메인, 공개 응답의 모든 JSON 값과 응답 envelope, 전체 보존 archive, job/session/RNG, 명령/ACK 수를 전후 비교한다. JSON transport의 속성 순서에 따른 원문 byte 차이는 별도 기록하며 내용 비교에서 필드·배열 항목·값·타입을 생략하지 않는다. 사용하지 않은 공유 레코드도 런타임 인계 중 사라지면 실패한다.

정상 흐름에서는 진단용 duplicate Claim/ACK, 강제 실패, rewind, 부분 cold reconnect를 실행하지 않는다. 실제 정상 I/O가 success Claim+첫 ACK 이벤트와 정확히 일치하는지 검사한다. 별도 진단에서는 기존 duplicate/failure/cold-retry 경로를 실제 실행하고 13개 도메인의 동일 행동 결과와 영수증을 검사한다. 정상 비용에 진단 비용을 더하거나, 실행한 진단 read를 정상 전체 I/O라고 숨기지 않는다.

## 4. 비용 판정 단위

각 Get/Set/Delete/ListSorted를 독립 집계한다. BatchGet은 요청한 각 키의 UTF-8 바이트와 부재 키를 개별 계산한다. Transact의 2배 계수는 유지한다. 이 산식과 한도는 로컬에 보존된 공식 문서 p1044/p1045의 **ARCHIVED_MODEL**이다. 최신 온라인 페이지의 본문을 회수하지 못했으므로 현재 native 한도가 동일하다는 재확인으로 확대하지 않는다.

완전 연결 correctness trace의 총비용을 탐험 횟수에 그대로 곱해서는 안 된다. trace에는 첫 계정 생성, 탐험 1회, 퇴장 1회, 전체 재접속 1회, 기록 조회 1회가 들어 있다. 활동별 정상 수요는 다음처럼 분리한다.

`분당 그룹 수요 = 탐험/분 × (출정+진행+정산+ACK) + 신규 로그인/분 × 신규 bootstrap + 재접속/분 × cold bootstrap + 퇴장/분 × leave + 기록 조회/분 × archive read + 기타 서비스 분당 비용`

FAST와 96단계 BOSS의 실제 비율, 신규/복귀 접속 빈도, 운영 우편·시장·리그·LiveOps·실패/정리 부하가 없으면 평균값을 임의로 만들지 않는다. 재접속 폭주는 정상 평균에 숨기지 않고 별도 burst로 계산한다. 최대 2분 buffer가 존재한다는 보존 문서와, 실제 burst 시작 때 그 buffer가 가득 찼다는 가정은 다르다.

기존 도구의 N=1/5/25/100, 활동 비율 25%/100%, 12/60 cycles/h와 safety=0.75는 분석용 grid/가정이다. 사용자가 승인한 운영 목표나 MSW 공식 안전 비율이 아니다. 미측정 그룹은 UNKNOWN이며 0비용/운영 PASS로 판정하지 않는다.

## 5. 기존 최적화와 채택 경계

기존 ActiveRun codec, 불변 replay segment 재사용, dirty-domain 선택 저장, allowlist 단일 키 Batch, 불필요한 retry 중단, UTC 기준 정산, 기존 참조 기반 정리 계약을 유지했다. 이미 적용된 코드와 이번 검증 도구를 혼동하지 않는다.

일반 `InlineSessionWritesEnabled` 기본값은 계속 false다. 큰 다른 작업만 외부화하는 partial-spill은 별도 기존 경계이며, 패딩 fixture의 절감률을 실제 평균 절감률로 사용하지 않는다. 고정 입력 참조 전환·새 압축 포맷·delta journal·전면 quota framework는 기존 후보 결정대로 미채택 상태를 유지한다. reader/복구/보존/실제 MSW 검증보다 writer 활성화를 앞당기지 않는다.

## 6. 실행 기록

| 증거 | 관측과 판정 |
|---|---|
| `actual_lifecycle_attempt01.log` | 실제 BOSS 96단계 종료 결함. 이후 제품 최소 수정 및 cap 단독 5회귀 통과. |
| `actual_lifecycle_fast_attempt02.log` | 실패 handler에 필요한 실제 StorageRetryBackoff loader 누락. host loader/native RandomDouble 의존만 보완; 권위/validator 우회 없음. |
| `actual_lifecycle_boss03.log`와 result | 13개 도메인·job·명령·session 동일, 공개 응답 digest 비교 불일치. 당시 raw 정산 JSON digest와 parsed live digest 기준이 달랐고 실행 중 소스 변경도 있었으므로 PASS 아님. |
| `actual_lifecycle_boss04.log`와 result | 전체 내용/전체 archive 동등성·Get/Set/Delete/ListSorted 비증가 검사를 통과한 뒤 실행 중 소스 변경 감지로 거절. 현재 입력 확정 결과나 운영 성공으로 사용하지 않음. |
| `full_catalog01.log`와 result | 동시 등록된 회복제 테스트 중복으로 실행 전 거절. 이번 작업의 중복 행만 제거하여 상대 작업의 등록과 테스트 구현 보존. |
| `full_catalog02_*` | 전체 호스트 검사 실행 기록. 실제 종료 결과 회수 후 판정. |

## 7. 아직 이 문서가 보증하지 않는 것

새/일반/장기 누적 계정의 모든 활동 조합, 수동 인계까지 포함한 전체 게임의 단일 연속 비용, 오래된 기록의 실제 퇴거까지 누적한 장기 연결 부하, 비어 있지 않은 공유 월드의 실제 접속자 믹스는 이 한 시나리오의 결과로 대체할 수 없다. 기존 개별 회귀가 존재하더라도 연결되지 않은 경계를 완료했다고 표기하지 않는다.

실제 Maker compile/play, native 저장 bytes/credit 관측, 현재 한도와 실제 월드 N/활동 빈도에 대한 운영 안정성, reader-first 배포와 승인된 writer 활성화는 별도 관문이다. 이 작업은 운영 DB·배포·유료 결제를 수행하지 않는다. 플랫폼 내부 소유권 재구현/강제 장애 재현은 위 관문의 새 필수조건으로 추가하지 않는다.
