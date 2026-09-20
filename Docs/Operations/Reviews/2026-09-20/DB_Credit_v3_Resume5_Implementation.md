# MSW DB Credit v3 — Resume5 구현·검증 기록

기준 인수: 2026-09-20, `feature/ui4`, HEAD `59c325306c3f73ed4c915d508210a7ad6b449d98`.

## 판정 범위

이 문서는 실제 `C:\DungeonExplorers` working tree에서 이어서 수정한 DB 비플레이 작업의 기록이다. 첨부 계획 패키지를 전체 소스나 적용 완료 패치로 취급하지 않았다. 초기 Support/문서 변경과 동시 진행된 다른 코드 변경은 보존한다. 성장 밸런스 시뮬레이터, 경제 기획과 화면 구현은 이 작업의 수정 대상이 아니다. 운영 DB, 결제, 배포, 운영 flag 변경 및 Maker/native 실행은 하지 않았다.

**진행 중 기록:** 일부 단독 회귀는 통과했지만 연결 검사와 최신 전체 인수는 아직 회수 중이다. 따라서 현재 문서가 M1/M2 전체 완료나 M3 운영 합격을 선언하지 않는다. 아래 숫자는 지정한 실행 또는 표본에 한정한다.

## 비용 근거와 사용자 결정

이 작업의 산식은 공식 문서 보존본을 기반으로 사용자가 지정한 `ARCHIVED_MODEL`이다. 최종 UTF-8 값 B바이트의 비용은 `max(1, ceil(B/4000))`; Batch는 실제 요청 키마다 합산하고 Transact Set은 그 합계의 두 배다. 함수 그룹은 서로 독립이며 N은 월드 전체 접속자 수다.

| 독립 함수 그룹 | 분당 지급 모델 | 최대 누적 모델 |
|---|---:|---:|
| Get | 100 + 10N | 분당 지급량의 2배 |
| Set | 100 + 10N | 분당 지급량의 2배 |
| Delete | 50 + 2N | 분당 지급량의 2배 |
| ListSorted | 50 + 2N | 분당 지급량의 2배 |
| List | 10 + 2N | 분당 지급량의 2배 |
| ListDataStorage | 10 + 2N | 분당 지급량의 2배 |
| DeleteDataStorage | 10 + 2N | 분당 지급량의 2배 |

없는 키 조회, 실제 페이지 로드, 영수증, 재시도와 복구·정리 비용을 포함한다. Delete 요청 키 수를 native 실청구라고 단정하지 않는다. 인스턴스마다 기본량을 중복 지급하거나 Get/Set을 하나의 예산으로 합치지 않는다. N=25, 분당 10단계, 안전 비율 0.75는 설명용 가정이며 출시 목표는 `UNCONFIRMED`다. 이번 온라인 공식 페이지 조회에서 정책 상세 본문을 새로 회수하지 못했으므로 최신 native 과금 검증과 보존 모델을 구분한다.

플랫폼 계정 세션 소유권은 MSW 책임이다. 자체 lease/TTL/token/owner 표·강제 계정 인계를 추가하지 않는다. 게임 업무 UoW/CAS/영수증/불확실 저장 차단과 동기 UserLeave는 유지한다. 자동 탐험의 **수동 플레이 인계** 검사는 이 플랫폼 소유권과 다른 게임 기능이다.

## 1. Codec 경계 재현과 새 reader-first 후보

현재 부상 정책이 추가한 `severeChanceBp` 및 cause map 때문에 기존 fixture가 byte 경계를 넘었다. 기존 v4 사전이 바뀐 것이 아니며 검사 상수만 바꾸어 3→2 목표를 없애지 않았다.

| 입력 / 실제 코덱 | 최종 UTF-8 바이트 | 모델 Set 키 비용 |
|---|---:|---:|
| 과거 injury-v2 frozen 호환 입력 / v3 | 9,286 | 3 |
| 같은 과거 입력 / v4 | 7,990 | 2 |
| 현재 injury-v3 입력 / v3 | 9,426 | 3 |
| 같은 현재 입력 / v4 | 8,110 | 3 |
| 같은 현재 입력 / 새 v5 | 7,891 | 2 |

`PersistenceCodecAliasData.csv`에 새 ID `ACTIVE_RUN_TEXT_KEYS_5`의 267행만 추가하고 `DataSetManifestData.csv`의 해당 EXACT 행 수를 939→1206으로 맞췄다. 기존 v2/v3/v4 지문은 각각 `1052553641`, `1628085858`, `407196009`; 새 v5 지문은 `1262708432`다. 과거 ID의 사전·순서·뜻을 수정하지 않는다.

제품 변경은 `PersistenceCodecAliasCatalogLogic`의 새 ID reader 등록과 `PersistencePayloadCodecLogic`의 내부 writer 선택이다. ActiveRun public descriptor와 writable ID는 v4를 유지한다. `EnableActiveRunV5Writes=false` 기본값에서 현재 v4를 계속 쓰며, v5 저장값은 writer rollback에도 읽고 불필요한 재작성/다운그레이드를 하지 않는다. v5를 선택한 격리 시험과 운영 활성화는 별개다.

ActiveRun 4개, checkpoint decode 4개, frozen session 9개의 로컬 회귀가 통과했다. `codec_worker1_final01`의 child exit는 0이지만 다른 소스 변경이 감지된 기록이므로 최종 고정 입력 인수로 사용하지 않는다. 실제 연결 계정 전체 비용의 v4/v5 비교는 별도 회수 대상이다.

## 2. 퇴장 fixture와 RunHistory 의존성

기존 full-flow fixture는 clean UserLeave로 RequestReady/LoadComplete/LoadSucceeded가 닫힌 manager를 dirty 퇴장에 재사용했다. 독립 clean/dirty 계정으로 교정해 clean은 저장 0회, dirty outbox는 실제 최종 값 저장과 dirty 해제·계정 닫힘을 검사한다. 제품의 미로드 계정 저장 금지 조건은 완화하지 않았다. 해당 full-flow 9개 및 dispatch 7개 회귀 통과는 전체 cold 재접속과 native UserLeave 검증을 뜻하지 않는다.

RunHistory 용량 회귀의 6 ERROR는 Support 진단/정산 응답 호출이 추가된 이후 선택적 호스트 loader가 실제 메서드를 싣지 않은 원인이었다. `run_history_capacity_probe.py`에 실제 `SupportDiagnosticLogic`/정책 및 `ManualRewardSummaryHandoffLogic` 의존성을 연결했다. 7개 회귀 통과, 이 표본은 논리 39,711B·저장 21,812B·최대 30,720B·보존 20행이다. 이 completed-input fixture가 정상 행동으로 성장한 성숙 계정은 아니다. 그 경계는 별도 연결 probe로 확인한다.

## 3. 정산 ACK 이후 보존 archive 참조 소실 수정

이전 코드는 archive를 원래 7일 동안 보존하면서 job에만 key/deadline을 남겼다. 정산 ACK가 job을 제거하면 이후 정상 cleanup이 그 archive를 찾을 정리 참조도 소실됐다.

`AutoSnapshotRetentionLogic.RetainAcknowledgedDetail`와 `PendingJobComponent.AcknowledgeAutoExploration`은 검증된 원래 job 식별자와 deadline의 작은 참조를 **동일 PendingJobs ACK UoW**에 유지한다. 새 domain이나 추가 ACK DB 호출은 만들지 않았다. 본문·보상·기록·보존 기간은 그대로다. 현재 job pin, 정확한 원래 기한, 알려진 key/manifest identity/schema 확인 후에만 처리하며 성공해야 참조를 제거한다. 1000005·읽기/삭제 오류·불확실 결과에는 참조를 유지하고 해당 cleanup pass의 추가 시도를 중단한다. 기존 embedded record는 필드를 보존하고 원래 요약 정책을 유지한다. 미래/잘못된 metadata를 추정 삭제하지 않는다.

정리 상한은 **Cleanup 호출당 expired detached archive 1개**다. 게임 속도나 보존 개수 제한이 아니다. 사용자 RPC 하나에서 cleanup이 여러 번 호출될 수 있으므로 RPC당 1개라고 해석하지 않는다. 큐에는 실제 7일 동안 참조가 쌓이므로 whole PendingJobs 바이트·Group별 추가 비용·실패 뒤 적체 해소를 따로 측정해야 한다. 과거에 이미 유실된 unknown orphan 참조를 자동 검색/삭제하지 않는다.

`auto_archive_retention_reference_regression.py`는 명시적 settled 시험 입력/native I/O 포트와 실제 PJC/UoW/codec/cleanup을 사용한다. ACK 실패 복원·중복 no-op, 직접/청크 본문 만료 전 보존, 소진 무추가 시도, 청크 실패 복구, foreign/future manifest 거절, job pin, legacy 보존, **삭제 성공 뒤 owner commit 실패→참조 복원→cold missing 재시도**를 검사한다. `retention_refs05`는 9개 child exit 0 및 실행 중 입력 불변을 확인했다. 정상 계정의 ClaimAuto/ACK/실제 기한 Get/cold 연결은 별도 검증한다.

## 4. Inline 원인 관측과 활동별 용량 계산

`credit_inline_selection_probe.py`는 원래 `SaveSessionForJob` 및 원래 JSON/codec 호출을 각 1회 실행하고 최종 body/whole-owner 바이트와 선택 조건만 비식별 scalar로 수집한다. 추가 storage I/O는 없고 값·공개 응답·RNG를 바꾸지 않는다. metadata 오류/상한 초과는 저장 성공으로 둔갑시키거나 원래 실패를 숨기지 않는다. 전체 trace가 source drift 등으로 실패하면 **partial diagnostic only**로 표시하고 원래 비정상 종료를 유지한다.

관측 자체의 5개 회귀와 `activity_capacity_regression.py`의 5개 산술/스키마 회귀가 통과했다. 후자는 synthetic 수학 검사이지 플레이/native 비용 증거가 아니다. 실제 inline 선택 탈락 gate와 추가 절감은 최신 trace 결과를 회수한 후 기록한다.

새 증거 디렉터리의 `activity_capacity.py`는 최초 로그인, 탐험 출발~ACK, 퇴장, 재접속 로그인, 보존 기록 조회를 분리한다. 실제 전체 trace 합과 활동 합이 정확히 같아야 한다. 선택적인 분석 입력은 활동률과 다른 작업의 모든 독립 그룹 부하를 명시해야 하며, 미측정 그룹/unknown traffic을 0이나 합격으로 바꾸지 않는다. 기본 제공 인구/비율 조합은 출시 목표가 아닌 분석용 상한이다. 정리 큐의 도착률·처리 상한 모델은 보존 기간을 줄이거나 건수에서 바이트/크레딧을 만들어내지 않는다.

## 5. 전체 검사 인수 상태

최초 `catalog_probe01`은 기존 미분류 `market_pricing_regression.py` 때문에 실행 전에 종료했다. 그 뒤 발견한 기존 연출 5개 회귀까지 총 6개를 catalog/README에 등록했다. 기존 테스트 본문이나 UI/시장 기획 코드는 변경하지 않았다. `catalog_probe02`는 전체 실행 중이며 일부 connected 검사의 source drift 및 한 파일에 합쳐진 장기 회귀의 timeout이 확인됐다. 실패를 제외하거나 전체 PASS로 세지 않는다.

최종 인수에는 각 실행의 명령·child 종료 코드·로그 hash·입력 manifest·실행 중 변경 목록과 전체 terminal summary를 함께 사용한다. 테스트 **파일 수**와 파일 안의 **case 수**는 구별한다. Maker 항목은 host runner가 실행하지 않는다.

## 6. 아직 닫지 않은 경계

현재 actual battle/ACK/수동 인계의 13-domain cold 연결, aged archive의 원래 기한 cleanup과 정상 login hook 변화, 같은 계정 20+1 정상 정산의 history 퇴거·장기 정리, v5 후보 whole-flow 비용, 실제 inline 탈락 gate, 최종 전체 검사/현재 source 대조를 회수·보완 중이다. 이 항목은 native 담당에게 미완성으로 넘길 작업이 아니다.

M3에만 별도로 남는 것은 실제 MSW native 최종 UTF-8/키·페이지·ACK/실청구, 실제 서버/클라이언트 사용 경로·체감, 사용자 확정 출시 부하의 여유 검증이다. 플랫폼 내부 계정 lease/fencing 재현이나 운영 DB 변경은 새로 요구하지 않는다.
