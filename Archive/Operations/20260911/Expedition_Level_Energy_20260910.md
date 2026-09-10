> 2026-09-11 보관: 날짜별 작업·검증 기록을 현행 지침에서 분리했다. **지시문 재실행 금지.** 아래 구현·수치·완료 여부는 작성 당시 기록이며 현재 계약은 [현행 정본](../../../Docs/GameDesignDocument.md)을 따른다. 보관 자체는 남은 문제의 해결을 뜻하지 않는다. 미결 검증은 [Private Release 매트릭스](../../../Docs/Operations/Private_Release_Verification.md), 구조·감사 미결은 [아키텍처 감사 보고서](../../../Docs/Architecture_Audit_Report.md)에서 관리한다.

# 원정대 레벨업 에너지 검증

- 브랜치: feature/expedition-level-energy (feature/ui ba3aa88f에서 분리).
- 완료 결산의 XP 처리에서 상승 레벨마다 에너지 100을 추가한다. PlayerCore, Resources, 결산 영수증은 기존 수동·자동 보상 UoW에 포함된다.
- 100은 자연회복 상한이며 보유 상한이 아니다. 100 이상에서는 회복 시각을 0으로 두고, 소비 후 100 미만일 때부터 기존 6분 간격 회복을 시작한다.
- 초과 보유값의 저장 검증을 허용하고 회복 상한 변경 마이그레이션·취소 환급에서 초과분을 자르지 않는다.
- 기존 레벨에 소급 지급하지 않으며 중복 결산, 연습, 레벨 상승 없는 XP 지급, 안내 팝업 확인은 에너지를 추가하지 않는다.

## 검증

- Maker refresh 및 build 로그 오류 0. Play에서 계정 로드 성공.
- tools/msw/fixtures/expedition_level_energy_checks.lua를 server_main에서 실행하고 normal 로그로 성공 확인.
- 계정 복사본과 순수 테이블만 사용했으며 실제 계정에 테스트 보상을 저장하지 않았다.
- 검증 결과: 30→130, 같은 결산 재처리 +0, JSON 저장·복원 및 마이그레이션 후 130 유지, 100 이상 장시간 경과 +0, 100→90 소비 후 6분에 91, 자연회복 최대 100, 130→120 소비·환급 후 130, 중복 환급 +0, 두 레벨 상승 시 130→330, 연습 및 무승급 +0.
- 수동·자동 결산 양쪽의 기존 GrantExpeditionExperience 호출과 Resources/PlayerCore UoW 포함은 코드로 확인했다. 실제 탐험 전체 흐름 및 저장 실패 주입은 이번 검증에서 수행하지 않았다.
- audit_phase10_data 및 git diff --check 통과.

증거 로그: DE-EXPEDITION ENERGY_TEST_PASS levelUp=30->130 duplicate=0 persisted=130 regenAboveCap=0 resume=90->91 cap=100 refund=130 multiLevel=330 practice=0 noLevel=0
