# 현재 유지보수 재개 안내

2026-10-08 문서 정리 기준. 종료된 연속 코드리뷰를 자동 재개하지 않는다. 이전 소유자별 인계·실행 수치·성공/실패 기록은 [당시 Control](../../Archive/Operations/20261008/Continuous_Review_Control.md)과 [누적 Status](../../Archive/Operations/20261008/Continuous_Review_Status.md)에 보존했다.

## 현재 상태

- 이전 검토 종료 상태는 REVIEW_COMPLETE_NO_MEANINGFUL_WORK다. 새 사용자 요청, 실제 실패 로그·입력, 관련 구현 변경이 있을 때 필요한 영역만 재개한다.
- develop 라이브 긴급 수정 병합과 프로젝트 정리 기록은 보관된 Status의 2026-10-07 절을 따른다. 당시 검사 결과를 이후 변경의 검증으로 사용하지 않는다.
- 문서 이관은 구현 수정이나 재검증이 아니다. 이번 정리에서 테스트·감사·Maker·시뮬레이션을 실행하지 않았다. 라이브 기능 차단과 데이터 보호 규칙은 유지한다.
- 캐시·복구본은 C:/DE에 있다. 위치와 복구 방법은 [ReviewEvidence 안내](ReviewEvidence/README.md)를 따른다.

## 보류·미확인 기록의 재개 위치

아래는 당시 보류·미실행 기록을 찾는 안내다. 이번 정리에서 현행 코드의 결함으로 재판정하거나 해결 처리하지 않았다. 재개할 때 후속 변경과 기존 해결 기록부터 확인한다.

| 대상 | 기록과 재개 조건 |
|---|---|
| 실제 출시 데이터·DB·재접속·신구 writer/롤백 | [배포·복구 런북](Release_Runbook.md), [게시 환경 경계](Private_Release_Verification.md). 변경에 필요한 호환 경로를 확인하기 전 업데이트 준비 완료로 판정하지 않는다. |
| 리그 보상 뒤 접속 종료와 탐험 결과 정체 | [리그 조사](../../Archive/Operations/20261008/League_Reward_Chest_Disconnect_Investigation_20261007.md), [탐험 조사](../../Archive/Operations/20261008/Exploration_Result_Report_Processing_Investigation_20261007.md). 실제 장애 시점 로그 또는 게시 환경 재현 요청이 있을 때 재개한다. |
| 챔피언십 단계 종료·수락 마감 우선순위와 UI 공동 수정 보류 | [후속 인계 원문](../../Archive/Operations/20261008/DungeonExplorers_Deferred_Maker_UI_Review_20261003.md). 정책 대기·공동 수정 보류·Maker 미실행을 구분하고 최신 구현을 확인한 뒤 해당 항목만 재개한다. |
| 저장 비용 목표·native 계측과 저장 관측 누락 | [DB 최적화 요약](DB_Optimization_Summary.md), [종료 시점 인계](../../Archive/Operations/20261008/Continuous_Review_Control.md). 과거 수치나 호스트 결과만으로 운영 비용·전체 관측 완료를 주장하지 않는다. |
| 운영 수집·HTTPS·외부 알림·다중 인스턴스 | [확장 작업 원문](../../Archive/Operations/20261008/LiveOps_Expansion_Plan.md), [현행 사용 안내](LiveOps_Console.md). 실제 설정·배포·발송은 새 요청과 해당 범위의 권한이 있을 때 진행한다. |
| 그 밖의 과거 개별 후보 | [운영 기록 색인](../../Archive/Operations/20261008/README.md). 기록이 남았다는 이유로 일괄 재실행하지 않는다. |

새로운 사실이 생기면 이 안내의 해당 행을 갱신한다. 날짜별 PASS 목록이나 전체 실행 로그를 다시 누적하지 않는다.
