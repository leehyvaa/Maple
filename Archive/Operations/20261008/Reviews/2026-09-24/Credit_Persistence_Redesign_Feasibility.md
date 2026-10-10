# 저장 구조 개편 시제품 검토

2026-09-24. **사전 비용 기준 미충족으로 제품 이행 중단.** 사용자가 승인한
[개편 제안 §6](../../../../../Docs/plan/2026-09-23_Credit_Persistence_Redesign_Proposal.md)의 첫 단계를 실행했다.
현재 저장값을 완전히 복원하는 호스트 시제품과 재현 도구는 구현했지만, 제품 Reader/Writer는 전환하지 않았다.
10 Set/유저/분 달성 또는 개편 전체 완료 보고가 아니다.

## 결과

동일한 96 STEP + 5 ACK 탐험의 소스 대기 모델 124.8초를 사용했다.
UI의 1.25초 대기와 0.1초 poll을 반영한 1.3초/STEP이며, 전투 ACK·렌더·통신·DB 대기는 0이다.
이는 요청 수요 모델이고 실제 사용자 플레이 시간·서버 처리량·과금 잔액의 실측이 아니다.

| 항목 | 현재 설정의 호스트 기준 | 새 표현 후보 | 판정 |
|---|---:|---:|---|
| 진행 구간 Set/분 | 21.15 | 낙관적 부분합 16.83 | 출정·정산 등을 더하기 전부터 8/10 목표 초과 |
| 체크포인트 본문 UTF-8 | 10,658~14,525B | 7,550~11,082B | 4,000B 목표 미충족 |
| 진행 불변 기록의 본문 Set 합계 | 22 | 후보별 최솟값 합계 21 | 바이트 감소 대부분이 과금 단위 경계를 넘지 못함 |
| 단일 Claim의 AccountHead 후보 | 기존 원자 commit 30 Set | 본문 5,850B, 작은 감사 기록 하나 포함 시 이론상 6 Set | 기준본 통합·나머지 정산 비용 미포함, 제품 절감 실적으로 인정하지 않음 |

현재 21.15에는 해당 진행 경로의 owner 저장이 포함된다. 후보 16.83은 그 비용까지 제외한 부분합이므로
두 값을 같은 범위의 개선 전후 실적으로 비교해서는 안 된다.

후보의 부분합은 `(체크포인트 본문 14 + 진행 기록 21) / 124.8 × 60 = 16.826923 Set/분`이다.
이 계산에는 owner envelope, 출정·정산·ACK, 기준본 쓰기/통합, 최종 보관 게시, 정리와 재시도가 빠져 있다.
빠진 양의 비용을 더하기 전부터 목표를 넘으므로 이 후보를 전면 이행하지 않는다.
**모든 다른 저장 구조도 불가능하다는 하한 증명은 아니다.** 전체 경로 비용을 완결해서 측정한 것도 아니다.

| 저장 시점(모델 초) | 현재 본문 B / Set | 누적 after-image 본문 B / Set |
|---|---:|---:|
| 30 | 10,658 / 3 | 7,550 / 2 |
| 60 | 11,566 / 3 | 8,546 / 3 |
| 90 | 13,446 / 4 | 9,870 / 3 |
| 120 | 14,302 / 4 | 10,674 / 3 |
| 124.8 | 14,525 / 4 | 11,082 / 3 |

표는 PendingJobs owner 전체가 아닌 코덱 적용 본문이다. 비용 모델은 기존 조사 도구와 동일하게
키별 `max(1, ceil(UTF8 bytes / 4000))`, Transact는 해당 합계의 2배를 적용한다.
출처는 [공식 DataStorage 안내](https://maplestoryworlds-creators.nexon.com/ko/docs?postId=1045)이며
이번 Maker 관측에서 실제 과금 수치를 측정한 것은 아니다.

## 구현한 조사 범위

- `credit_persistence_representation_probe.py`: 실제 프로젝트 코드를 호스트에서 연결해
  로그인→출정→진행→정산/사실 처리→ACK→UserLeave→콜드 계정/보관 기록 로드를 수행한다.
  추가 저장 없이 출정과 5개 저장 시점의 논리 값·불변 기록을 수집한다.
- `credit_persistence_candidate_probe.py`: 초기 기준본에 대한 누적 after-image,
  배열 행 표현, actor별 확정 cue 템플릿을 비교한다. 게임 명령이나 AI/RNG를 다시 실행하지 않는다.
  기존 mLua 저장 코덱을 호스트에서 호출하며 zlib 등의 별도 압축률로 대체하지 않는다.
- 단일 정산의 AccountHead 크기 비교는 원본 참조와 after-image의 본문 실험이다.
  기준본 통합, 원본 백업, 모든 Writer/운영자 Reader 연결과 이행·실패 복구는 구현하지 않았다.
  새 탐험 Reader/Writer와 보관 공유 통합도 미착수다.

일반 patch 실험은 제안서에 명시한 준비 자료로 남긴다. 실제 계정 전체 저장 구조의 완성 구현으로 승격하지 않는다.
30초 체크포인트, 서버 권위, 정산 원자성·중복 방지, 로드 실패/불확실 저장 차단과 기록 보관은
이번 작업에서 변경하지 않았다. MSW의 계정 세션·서버 수명 책임을 대신하는 기능도 추가하지 않았다.

## 기존 기준 비용 정정

역사적 비교 도구는 공통 출정에 한해 압축을 끈 상태로 두고 이후 writer들을 비교하고 있었다.
`build_actual_lifecycle_report(..., current_dispatch_writer=True)`를 추가해 이번 관측은 출정부터
현재 `Packed8191WritesEnabled` 설정을 사용했다. 기존 비교 모드의 기본값은 유지한다.

- 출정 비용: 42 → 34 Set. 고정 본문 12 → 5 Set, 초기 세션 본문 3 → 2 Set 차이다.
- 초기 계정 생성 포함 연결 실행: 173 → **165 Set**, 현재 Get 154 / Delete 9 / ListSorted 3.
- 초기 생성 제외 반복 경로: 136 → **128 Set**, 현재 Get 107 / Delete 9 / ListSorted 3.
- 진행 중 44 Set/124.8초 = **21.15 Set/분**은 동일하다.

8 Set 차이는 **측정 설정 정정**이며 이번 작업의 제품 최적화 효과가 아니다.
후보의 Get/Delete·최종 전체 경로는 미측정이므로 해당 그룹의 운영 안정권을 새로 선언하지 않는다.

## 검증과 한계

호스트 연결 실행의 최종 13도메인, 공개 응답, 명령, 실제 job, RNG/세션, 보관 기록,
소스 모델 시간과 명령별 시각 등 비교 항목 8개가 모두 일치했다. 실행 중 입력 변경은 0개다.
모든 수집 checkpoint/record 후보와 단일 Claim after-image에서 논리 원본 복원을 확인했다.

`persistence_candidate_probe_regression.py`의 5개 검사가 통과했다. bool/숫자, 없음/null,
배열 추가·삭제·재배열과 빈 객체/배열, 250개 결정적 혼합 입력, 확정 전투 cue 순서·미지 필드,
예약 표식 충돌의 거절과 입력 불변성을 검사한다. tooling 카탈로그 등록도 확인했다.
제품 전체 회귀는 이번에 재실행하지 않았고, 기존 미해결 실패를 해결됐다고 간주하지 않는다.

Maker MCP의 Play→서버 execute_script→normal 로그→Stop을 실제 호출했다.
작은 코덱 대조 입력은 `DE-CREDIT SMALL_CODEC_RESULT ok=true bytes=138`로 완료를 확인했다.
큰 Claim 후보는 원문 14,835B/스키마 로그까지만 확인했고 인코딩 완료 로그는 없었다.
원인은 확정하지 않았으며 native 인코딩/복원·처리량·과금 검증 통과로 쓰지 않는다.
첫 호출은 잘못된 `context_key` 인자로 클라이언트에서 실행되어 assert 오류가 났고,
이후 `context=server_main`으로 수정했다. 매 execute 뒤 normal 로그를 확인했으며 편집 모드로 종료했다.
Maker에 투입한 큰 후보는 초기 비교 입력에서 만든 값이므로 최종 정정 입력의 native 검증 근거도 아니다.

## 재현 자료와 문서 영향

명령은 [조사 도구 안내](../../../../../tools/msw/probes/README.md)의 저장 구조 개편 항목에 있다.
로컬 관측 자료는 Git에서 제외하며 새 실행은 시스템 임시 폴더에 저장한다.

- [현재 설정 연결 결과](../../../../../Docs/Operations/ReviewEvidence/2026-09-24/persistence_representation_current_dispatch.json)
- [후보 최종 결과](../../../../../Docs/Operations/ReviewEvidence/2026-09-24/persistence_candidates_final.json)
- [Maker 관측 범위](../../../../../Docs/Operations/ReviewEvidence/2026-09-24/persistence_candidate_maker_observation.json)

후보 입력 fixture SHA-256: `e4e4f9847999148e94cdbee23229808da251c5ff51e275ce62fa29da0143831d`.
연결 실행 및 후보 결과에 각각 사용 소스 해시를 기록했다. 합성 계정 원문 fixture를 일반 보고에 싣지 않는다.

제품 코드 변경 없음. GDD·부록·아키텍처·상태 매트릭스의 현재 구현 사실에는 **문서 영향 없음**.
[실행 기록](../../../../../Docs/plan/2026-09-24_Credit_Persistence_Redesign_Implementation.md)과 도구/테스트 안내를 갱신했다.
