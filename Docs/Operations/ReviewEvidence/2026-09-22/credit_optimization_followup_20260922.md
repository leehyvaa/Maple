# 탐험 크레딧 추가 최적화 검증 — 2026-09-22

저장 주기·탐험 행동·보상 확정 시점은 유지했다. 이번 변경은 저장 본문을 같은 PendingJobs 값에 포함할 수 있는 범위와 인코딩/복원 계산 비용을 조정한다. 서버 권한·UoW·전체 ACK 확인·불확실한 저장 이후 차단·중복 보상 영수증은 바꾸지 않았다.

## 반영한 변경

- `LiveAutoExplorationApplicationLogic.InlineSessionBodyLimitBytes=49152`: 기존 32768B보다 큰 본문도 검토한다. 최종 PendingJobs 전체가 기존 경고 49152B 안에 들어오고, 다른 작업·영수증·JSON escape를 포함한 기존 비용 증명이 통과할 때만 inline으로 저장한다. 도메인의 최대 65536B와 복원 논리 최대 196608B는 유지한다. 초과 시 기존 불변 main 체크포인트를 쓴다.
- reader는 49152B까지 검증한다. writer를 32768로 낮추거나 끄더라도 이미 저장된 본문을 읽을 수 있다. 확장 writer를 배포하는 대상은 이 reader를 함께 갖춰야 한다.
- `PersistenceTextKeyCodecLogic.DecodePayload`: 현재 writer의 정확한 헤더라면 payload 원문을 독립적으로 JSON 파싱한 뒤 별칭을 복원한다. 중복된 스칼라 직렬화를 줄이고, 비표준 헤더·추가/중복 envelope 필드·Unicode escape는 기존 reader로 처리한다. fingerprint/schema/별칭 검증은 유지한다.
- Adler32는 8바이트 묶음, Base64는 3바이트 읽기와 문자 표를 사용한다. 복원기는 256개 바이트 문자를 재사용하고 512바이트마다 checksum 합을 줄인다. 기존 압축 바이트열과 checksum을 그대로 생성한다.
- v5 writer는 계속 비활성이다. 실제 Maker 표본의 v4/v5 압축 크기는 59635/59543B로 같은 15크레딧 구간이었다. 이번 작업에서 사전 교체나 별도 원본 참조 구조를 추가하지 않았다.

## 동일 조건 비용 비교

[전체 결과](credit_optimization_inline_capacity_sorted.json), [반복 결과](credit_optimization_inline_capacity_sorted_repeat.json)는 최초 13도메인 계정 로드 → 실제 파견 → 96단계 탐험과 전투 확인 5회(총 101명령) → 정산·fact 처리·확인 → UserLeave → 새 계정 로드 → 보관 기록 조회를 연결한다. 양쪽 모두 packed/inline writer를 켜고 본문 허용치만 32768/49152로 비교했다.

| 호스트 모델 크레딧 | 변경 전 | 변경 후 |
|---|---:|---:|
| Get | 212 | 212 |
| Set | 1404 | 1369 |
| Delete | 89 | 41 |
| ListSorted | 3 | 3 |

두 번 모두 같은 결과였다. Set 약 2.5%, Delete 약 53.9% 감소다. 최종 13개 논리 도메인, 공개 응답, 명령, 실제 작업 ID, RNG/진행 상태, 보관 아카이브가 모두 같았다.

이는 **JSON 객체 키 순서를 정렬한 호스트 포트의 통제 비교**다. 엔진의 순서를 정렬하도록 제품 코드를 바꾼 것이 아니다. 일반 Lua 순서는 런타임마다 달라 같은 논리 데이터의 압축 크기에도 영향을 준다. [순서 비고정 표본](credit_optimization_inline_capacity_variance.json) 3회에서는 Set가 1436→1428, 1446→1454, 1436→1437이었다. 증가한 2개 표본은 기존 비용 검사를 통과하지 못했으며 숨기거나 통과로 처리하지 않았다. Delete는 모두 89→50~55였다. 세 표본 이전에도 Set 증가로 거절된 1회가 있으나 당시 오류문에 수치가 없어 정량 표본에 포함하지 않는다. 따라서 실제 모든 탐험에서 Set가 일정 비율 줄어든다고 주장하지 않는다.

동시 진행 중인 다른 작업이 전체 소스 해시를 바꾸어 첫 측정들이 거절되었다. 이후 독립 복사본에서 실행했으며 최종 두 보고서의 `changedInputsDuringRun=[]`이다. 이번 구현과 비용 측정 스크립트의 해시는 보고서와 현재 작업 폴더가 일치한다. 복사 이후 변경된 다른 UI 파일까지 같은 소스 상태라고 주장하지 않는다.

수치는 분당 비용이나 실제 MSW 청구 계측이 아니다. 모델은 키별 UTF-8 4000B 올림, Transact 배수 2, Delete 요청 키 수를 사용한다. 공유 월드의 다른 이용자·시장·리그·LiveOps, 실제 네트워크와 렌더링은 별도다. `fullFlowComplete=false`, `operationalPassClaimed=false`를 유지한다.

## Maker 검증

[측정·스크립트·로그](credit_optimization_followup_native.json)를 보존했다. 동일한 실제 176397B 논리 상태를 일반 서버 TimerService 콜백에서 비교했다.

| 구간 | 이전 ms | 변경 후 ms |
|---|---:|---:|
| 압축/포장 표본 1 | 526 | 368 |
| 압축/포장 표본 2 | 341 | 304 |
| 압축/포장 표본 3 | 362 | 278 |
| 별칭 JSON 복원 표본 1 | 1094 | 363 |
| 별칭 JSON 복원 표본 2 | 983 | 375 |
| packed 본문 복원 | 108 | 95 |

압축 결과는 양쪽 모두 동일한 58962B 바이트열이었다. 복원 값도 같았다. 새 Play의 실제 계정 로드에서 `RequestReady=true`, `LoadSucceeded=true`를 확인했다. 이 작은 표본을 동시 접속 환경의 p95/p99나 프레임 지연 보장으로 해석하지 않는다.

합성 크기 경계 표본 33575B로 실제 Checkpoint SaveEncoded → Load → Delete 성공, jobId 불일치 거절, 49153B 본문 거절을 확인했다. 새 GUID의 시험 키만 생성·조회·삭제했다. 이 표본은 비용 절감 실사용 표본이나 PendingJobs 금융 트랜잭션의 네이티브 검증을 대신하지 않는다. 실제 JSON 파서가 payload 뒤의 필드/문자/두 번째 객체를 거절하는 것도 확인했다.

마지막 Maker build 로그는 948건, Error 0, Warning 42였다. 기존 다른 기능의 경고와 운영 UI 문제까지 모두 해결했다는 의미는 아니다. 모든 실행 스크립트 뒤에는 normal 로그를 확인했다.

## 회귀 검증

핵심 테스트 66개가 통과했다.

| 검사 | 통과 |
|---|---:|
| live_inline_checkpoint_credit_regression | 35 |
| active_run_packed_credit_regression | 10 |
| checkpoint_decode_failure_regression | 4 |
| active_run_codec_credit_regression | 5 |
| manual_command_response_regression | 12 |

확장 본문에서 전체 owner 크기 제한, writer 롤백 후 읽기, ACK 유실 후 재접속과 전투 재실행 차단을 추가했다. 기존 partial ACK·영수증·오래된 참조 보존·전환/정산 원자성·클라이언트 소유자 위조 검사를 유지했다. checksum/Base64는 Python 표준 라이브러리와 독립적으로 대조했고, 예전 압축 스트림/작업량의 고정 digest도 유지했다.

전체 storage_credit_integration_regression 30개 중 27개는 통과했다. 기존 문의 기능의 quota fixture 의존성 누락(`_OperatorAccountInspectionLogic`), 문의 정리 fixture, 문의/운영 native I/O 계측 coverage의 3개 검사 메서드는 실패했다(실패 1, 하위 오류 4). 이는 [앞선 검증](credit_optimization_20260922.md)에서도 제외한 범위이며 이번 변경 파일 밖이다. 전체 검사 통과로 보고하지 않는다. `git diff --check`는 통과했다.

기획문서는 `Docs/GDD_Appendices/02_DB_Table_Spec.md`, `18_Technical_Design_Document.md`의 실제 저장 한도와 복원 구현을 갱신했다. 게임 기획 의도는 변경하지 않았다.

유저 수에 따른 분당 제공 크레딧 범위 안에서 운영 가능하다는 결론은 아직 내리지 않는다. 실제 이용 속도와 동시 접속 부하의 분당 계측은 이 사이클 합계·코덱 성능 측정과 구분해야 한다.
