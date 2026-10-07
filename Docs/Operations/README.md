# 운영 문서 안내

상시 절차, 현재 재개 정보, 날짜별 검토 보고서를 구분한다. 루프 재개 시 이 폴더 전체를 읽지 말고 `Contract → Control → 해당 문제의 근거` 순서로 필요한 문서만 읽는다.

| 목적 | 위치 |
|---|---|
| 연속 검토의 사용자 원문·권한·환경 예외 | [Contract](Continuous_Review_Contract.md) |
| 현재 판정·진행 위치·다음 행동 하나 | [Control](Continuous_Review_Control.md) |
| 과거 발견·수정·기각·보류의 누적 이력 | [Status](Continuous_Review_Status.md) — 필요한 문제 ID의 절만 읽는다 |
| 날짜별 사람이 읽는 검토 보고서 | `Reviews/YYYY-MM-DD/` — 아래 목록 |
| 당시 실행 결과·Maker 로그·소스 해시 | [ReviewEvidence](ReviewEvidence/README.md) |
| 실행할 회귀·원인 조사 도구 | [tests](../../tools/msw/tests/README.md), [probes](../../tools/msw/probes/README.md) |
| 현재 연구 결과·이전 반영 기록 | [SimulationReports](../../SimulationReports/README.md), [Balance Publication History](Balance_Publication_History.md) |
| 상시 개발·검증·배포 절차 | 아래 상시 문서 |

## 기록을 늘리지 않는 기준

기존 Contract §4·§5의 간결한 기록과 중복 금지 원칙을 다음 위치 구분에 적용한다.

- 새 채팅·루트·Loop 턴이 생겼다는 이유로 새 보고서를 만들지 않는다. 같은 문제는 같은 문제 ID와 기존 기록을 이어 쓴다.
- `Control`에는 현재 요약·다음 행동·근거 링크를 둔다. 상세 실행 과정이나 과거 성공 로그를 반복해서 넣지 않는다. 기존 약 120행 제한을 유지한다.
- 단순 기각·보류·분석 결과는 `Status`의 짧은 항목으로 충분하다. 조사 조건·결론·핵심 근거·재개 조건을 남기고 별도 Markdown/JSON을 형식적으로 추가하지 않는다.
- 독립적으로 검토할 만큼 복잡한 수정·실측만 `Reviews/`에 보고서를 둔다. 상세 설명의 본문은 한 곳에 두고 `Control`·`Status`에서는 요약과 링크로 참조한다.
- `ReviewEvidence/`에는 보고서가 재사용하는 선별 근거만 남긴다. 새 실행 출력은 기본적으로 Git 제외이며, 전체 소스 복사본·해시 목록·반복 로그는 시스템 임시 폴더에 둔다. 테스트의 고정 입력은 `tools/msw/fixtures/`로 분리한다. 원본 해시·당시 결과를 현재 값으로 덮어쓰지 않는다.
- 임시 실행 출력과 반복 확인 결과는 시스템 임시 폴더를 사용한다. 재사용할 근거가 없는 출력은 프로젝트 문서로 승격하지 않는다.
- 기록 정리·경로 이동을 새 기능 검토나 재검토 근거로 세지 않는다. `DONE`/`REJECTED`는 새 관련 변경·구체적인 반례·검증 결함이 있을 때만 다시 연다.

## 상시 문서

- [DB 최적화 시도 총정리](DB_Optimization_Summary.md) — 적용·미채택 후보, 동일 조건 비용 비교, 30초 유지 결정과 분당 목표의 검증 범위
- [any 파라미터 규정](Any_Parameter_Migration.md)
- [런타임 UI 검증](Runtime_UI_Verification.md)
- [Maker 실행 성능 조사·참고](Maker_Runtime_Performance.md)
- [MSW 개발·출시 정책 참고](MSW_Development_Policy_Reference.md)
- [비공개 출시 검증 매트릭스](Private_Release_Verification.md)
- [배포·복구 런북](Release_Runbook.md)
- [전투 확정·재접속·자동→수동 전환 검증](Exploration_Battle_Commit_Verification.md) — 2026-09-14 호스트·Maker 확인 범위와 남은 검증

## 날짜별 검토 보고서

2026-09-13 정리에서 상위에 있던 아래 8개 파일을 이동했다. **이전 경로는 모두 `Docs/Operations/<파일명>`**이다. 본문 사실·판정·검증 한계는 유지하고 상대 링크만 새 위치에 맞췄다. JSON 증거 안의 예전 문서 경로·해시는 당시 기록으로 남아 있으므로 아래에서 현재 위치를 찾는다. 폴더 위치나 링크 수정에 따른 해시 차이만으로 검토를 재개하지 않는다.

| 기존 파일명 | 현재 보고서 |
|---|---|
| `Code_Review_Leehyvaa_20260911.md` | [2026-09-11 변경 검토](Reviews/2026-09-11/Code_Review_Leehyvaa_20260911.md) |
| `Meaningful_Code_Review_20260911.md` | [핵심 아키텍처·정합성](Reviews/2026-09-11/Meaningful_Code_Review_20260911.md) |
| `Meaningful_Code_Review_Followup_20260911.md` | [후속 검토](Reviews/2026-09-11/Meaningful_Code_Review_Followup_20260911.md) |
| `Exploration_Minigame_Review_20260912.md` | [탐험 미니게임 검증](Reviews/2026-09-12/Exploration_Minigame_Review_20260912.md) |
| `Unstaged_Change_Review_20260912.md` | [9월 12일 미스테이지 검토](Reviews/2026-09-12/Unstaged_Change_Review_20260912.md) |
| `NPC_Command_Normalization_Review_20260913.md` | [NPC 명령 정규화](Reviews/2026-09-13/NPC_Command_Normalization_Review_20260913.md) |
| `Unstaged_Change_Review_20260913.md` | [9월 13일 첫 번째 변경 검토](Reviews/2026-09-13/Unstaged_Change_Review_20260913.md) |
| `Loop_Unstaged_Change_Review_20260913.md` | [9월 13일 두 번째 변경 검토](Reviews/2026-09-13/Loop_Unstaged_Change_Review_20260913.md) |

- [라이브 운영·읽기 전용 분석](LiveOps_Console.md) — 저장소 목록, HTML/CSV, 사건·보상·역할·게임 업무 제한
- [라이브 운영 확장 검증 기록](LiveOps_Expansion_Plan.md)
