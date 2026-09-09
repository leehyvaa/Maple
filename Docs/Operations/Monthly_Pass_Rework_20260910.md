# 월정액 개편 검증 (2026-09-10)

작업 브랜치: `feature/monthly-pass-rework` (`feature/ui`에서 분기). UI 브랜치에는 머지하지 않았다. 기존 작업 트리의 원정대 헤더·계정 성장 수정은 이번 변경과 분리한다.

## 적용 내용

- 시즌패스 상품·화면·본부 버튼·배지·진행도·경험치·보상 수령 API와 현재 보상 데이터를 제거했다. 기존 저장의 해당 진행도는 로드 시 제거한다. 챔피언스 리그 시즌과 보상은 유지한다.
- 공용 상거래 로직은 `CommerceApplicationLogic` / `CommerceEntitlementLogic`으로, 챔피언스 보상 로직은 `ChampionsRewardDomainLogic`으로 이름을 변경했다. `.codeblock` 변경은 Maker refresh가 생성했다.
- 월정액은 상점 CASH 탭에서 월드코인으로 구매하는 30일 이용권이다. 일반 지갑 구매와 trusted entitlement 경로는 월정액 구매를 거부한다. 구매 ID별 영구 영수증을 재사용해 중복 기간 연장을 방지한다.
- 매일 접속한 UTC 날짜에 차원결정 1개를 지급한다. 구매 당일에도 동일한 일일 한도를 적용하고 미접속일은 적립하지 않는다. 연속 접속 시 60초마다 날짜 변경을 확인한다. 일일 표식과 재화를 원자 저장한다.
- 보급품 +10을 제거했다. 일반 수동·자동 탐험 시작 시 월정액 상태를 고정하고 마석 환산분을 포함한 정산 메소에 1.5배를 적용한다. 소수점은 버리며 경험치·연습전·리그에는 배율을 적용하지 않는다. 이미 저장된 정산은 재계산하지 않는다.
- 결산 화면은 `Navigate("OPEN_REWARD_SUMMARY", "FINAL_SETTLEMENT")`로 진입한다. 마석 환산 → 기본 메소 → 작은 `x1.5` 표시 → 0.85초 숫자 증가 → 기존 메소 아이콘 비행 → 상단 HUD 갱신 순이다.

## 검증 근거

- Maker refresh 후 build 로그의 Error 0 확인. play에서 카탈로그 준비, 179개 데이터셋 검사, 플레이어 로드 성공 확인 후 stop했다.
- 서버 순수 테이블 회귀: 같은 날 중복 지급 없음, 다음 접속일 1개, 미접속일 누적 없음, 만료 후 지급 없음, 리그 배율 10000 확인.
- 구매 회귀: 30일 구매 후 갱신 60일, 같은 영수증 재처리 시 중복 연장 없음, 상품 불일치 영수증 거부, 차원결정 결제 거부, 월정액 지급이 유료 차원결정 누계에 섞이지 않음 확인.
- 정산 회귀: 기본 501 → 751, 자동 탐험도 자체 기본 메소의 1.5배, 경험치 동일, 저장 정산 재시도 금액 동일, 연습 보상 0, 기본 보급 100 확인.
- UI: `TRANSITION_DONE ... layer=MODAL screen=REWARD_SUMMARY`와 `modalCount=1` 확인. `MONTHLY_MESO_MULTIPLIER base=501 total=751` → `MONTHLY_MESO_ROLL_COMPLETE total=751` → `MANA_SETTLEMENT_SEQUENCE_COMPLETE` 순서를 확인했다. 최종 텍스트는 `751 <size=24>x1.5</size>`, HUD는 1000 → 1751, 확인 버튼 활성화였다. 비구독자는 501 / HUD 1501이며 배율 텍스트가 없었다. 본부 복귀 후 실행 상태 false와 타이머 0을 확인했다.
- `audit_worldshop_entitlement_adapter.cjs`, `audit_security_hardening.cjs`(RPC 124개와 제한 행 124개 일치), `audit_phase10_data.cjs`, 콘텐츠 생성기의 `--dry-run`이 통과했다.
- 재현용 서버 검사: `tools/msw/fixtures/monthly_pass_server_checks.lua`. 실제 계정이나 결제 상품을 변경하지 않는 순수 테이블 검사다. 런타임 근거는 `tools/msw/fixtures/monthly_pass_runtime_20260910.json`에 보관한다.

## 미확정 사항 및 검증 한계

- 월드코인 가격과 Maker 등록 상품 ID는 아직 제공되지 않았다. `ShopProductData.csv`의 `CASH_MONTHLY_PASS`는 `price=0`, `worldProductId` 공란으로 두고 UI에 판매 준비 중을 표시하며 구매를 차단한다. 가격·ID 등록 전에는 실제 판매할 수 없다. 실제 유료 결제·플랫폼 콜백 통합 시험은 수행하지 않았다.
- 일일 지급의 UTC 기준·접속일 한정 정책은 답변 대기 후 적용한 기본값이다.
- 전체 `audit_release.cjs`는 통과하지 않았다. 광범위한 클래스 크기·의존성·전투 source pin·UI 크기/레이어·로케일 정리 검사에 실패가 남아 있다. 이번 변경으로 생긴 로케일 키 정렬/정본 출력 문제는 수정했고 데이터·결제·보안 검사를 다시 통과했다. 전체 프로젝트 배포 준비 완료를 의미하지 않는다.
- 런타임 검증은 기존 헤더·성장 변경이 함께 있는 공유 작업 트리에서 수행했다. 해당 작업을 이번 커밋에 포함했다는 뜻은 아니다.
