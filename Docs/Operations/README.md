# 운영 문서 안내

이 폴더에는 현재 운영·유지보수에서 반복해서 사용하는 지침과 짧은 재개 안내만 둔다. 과거 계획, 구현 완료 보고, 날짜별 검증 결과는 [운영 기록 보관소](../../Archive/Operations/20261008/README.md)에서 찾는다.

## 계속 사용하는 문서

| 목적 | 문서 |
|---|---|
| 배포·복구·변경 범위별 검사 선택 | [Release Runbook](Release_Runbook.md) |
| 라이브 콘텐츠 갱신 | [Live Content Update Runbook](Live_Content_Update_Runbook.md) |
| 운영 콘솔·분석 도구 | [LiveOps Console](LiveOps_Console.md) |
| 문의 접수·처리 | [Support Inquiries](Support_Inquiries.md) |
| 계정 조회·복구 판단 | [Account Inspection](Account_Inspection.md) |
| 저장 실패 보호·원본 복구·호환 배포 | [Live Release Hardening](Live_Release_Hardening.md) |
| 플랫폼과 게임의 책임 구분 | [MSW Responsibility Boundary](MSW_Responsibility_Boundary.md) |
| 저장 비용의 적용·미채택 판단 근거 | [DB Optimization Summary](DB_Optimization_Summary.md) — 수치는 기록 당시 기준 |
| 운영 중인 판매 설정·계승·구매 권리 | [Equipment Inheritance / Starter Package](Equipment_Inheritance_Starter_Package.md) |
| 게시 환경에서 확인해야 하는 경계 | [Private Release Verification](Private_Release_Verification.md) — 필요한 변경에 맞춰 선택 |
| UI 진입·로그 증거 규칙 | [Runtime UI Verification](Runtime_UI_Verification.md) |
| Maker 실행 성능 측정의 해석 | [Maker Runtime Performance](Maker_Runtime_Performance.md) |
| 개발·출시 정책 참고 | [MSW Development Policy Reference](MSW_Development_Policy_Reference.md) |
| 파라미터 타입 변경 규정 | [Any Parameter Migration](Any_Parameter_Migration.md) |
| 검토의 시작·종료·보존 원칙 | [Review Contract](Continuous_Review_Contract.md) |
| 종료 상태·보류 항목의 재개 위치 | [Review Control](Continuous_Review_Control.md) |

## 기록과 도구

- 과거 운영 기록: [Archive/Operations/20261008](../../Archive/Operations/20261008/README.md). 상위 문서 17개의 당시 원문과 날짜별 Reviews 40개를 보관했다. Contract와 Control은 현재 적용할 짧은 안내만 이 폴더에 남겼다.
- 원문 기록의 이동은 미해결 항목의 해결이나 검증 통과를 뜻하지 않는다. 보류·미실행 위치는 Control에서 안내한다. 과거 세션 명령·소유자 배정·전체 감사 요구를 현재 지시로 다시 실행하지 않는다.
- [선별 근거와 복구본](ReviewEvidence/README.md)은 기존 참조를 위해 유지한다. 반복 로그·임시 사본·중간 산출물은 프로젝트 밖 임시 폴더에 둔다.
- [검사 실행 안내](../../tools/msw/tests/README.md) · [재사용 조사 도구](../../tools/msw/probes/README.md) · [현재 연구 결과](../../SimulationReports/README.md).
- 새 채팅이나 정리 작업마다 계획서·감사 보고서를 만들지 않는다. 진행 정보는 Control에 간결하게 갱신하고, 종료된 기록은 보관소에 둔다.
