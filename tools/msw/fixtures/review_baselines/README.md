# 검증 도구의 고정 입력

2026-09-23 리뷰 산출물 정리에서 실제 도구가 읽던 파일 3개를 옮겼다. 원문 바이트와 SHA-256은 이동 전과 같다.

| 파일 | 사용하는 도구 | 의미 |
|---|---|---|
| `db_credit_last_replay_green.log` | `credit_full_flow_probe.py`, 관련 회귀 | 저장·재생 비용 비교의 과거 입력 |
| `db_credit_resume_all3.log` | `credit_completion_probe.py` | 2026-09-19 전체 호스트 실행 원문 |
| `db_credit_resume_all3_inputs.json` | `credit_completion_probe.py` | 위 실행 당시 소스 해시 |

이전 위치는 모두 `Docs/Operations/ReviewEvidence/2026-09-19/`다. 원문 내부의 옛 경로·해시는 당시 기록으로 유지한다. 현재 소스의 PASS나 Maker 검증을 뜻하지 않는다. 실행 결과로 이 파일들을 덮어쓰지 않는다.

`credit_completion_probe.baseline_review()`는 과거 입력과 현재 소스의 차이를 표시한다. 현재 검증은 회귀 실행기로 별도 실행한다. 이 파일들은 새 리뷰 출력이 아니라 재사용되는 고정 입력이므로 Git에 유지한다.
