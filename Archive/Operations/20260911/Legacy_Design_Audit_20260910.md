> 2026-09-11 보관: 날짜별 작업·검증 기록을 현행 지침에서 분리했다. **지시문 재실행 금지.** 아래 구현·수치·완료 여부는 작성 당시 기록이며 현재 계약은 [현행 정본](../../../Docs/GameDesignDocument.md)을 따른다. 보관 자체는 남은 문제의 해결을 뜻하지 않는다. 미결 검증은 [Private Release 매트릭스](../../../Docs/Operations/Private_Release_Verification.md), 구조·감사 미결은 [아키텍처 감사 보고서](../../../Docs/Architecture_Audit_Report.md)에서 관리한다.

# 폐지 기능 및 레거시 기획 점검 — 2026-09-10

> 후속 변경: `c9f4dc08` 이후 시즌패스 자체와 월정액 보급품 +10 혜택도 제거되었다. 아래 패스 4·9단계와 보급품 유지 설명은 중간 구현 기록이다. 현재 계약은 [경제 명세](../../../Docs/GDD_Appendices/12_Progression_Economy_Master_Data.md)를 따른다.

> 이 문서는 개편 전 감사 기록이다. 현재 월정액 구매·일일 지급·메소 배율 정책은 `../GDD_Appendices/12_Progression_Economy_Master_Data.md`의 월정액 정책 절을 따른다. 아래 과거 검증 결과는 현재 동작의 근거로 사용하지 않는다.

## 반영한 변경

사용자 지시로 탐험 가속권과 개인 거점 장식 기능을 폐지했다. 가속권·장식 토큰의 재화 정의, 상점·연맹 상점 상품, 패스 보상, 정산 지급, 지급 권한, RPC, 화면 버튼·문구·바인딩, 장식 카탈로그와 선택 상태 생성, UI 생성 도구를 제거했다. 이전 JSON 마스터의 `exploration_speed_ticket`도 제거했다. 캐릭터 날개 및 연맹 상징은 개인 거점 장식과 별개 기능이다.

시즌 패스는 기존 4주·10단계·단계당 XP 100 구조를 유지한다. `SeasonRewardData.csv`는 `rewardId`를 기본 키로 사용하며 삭제한 보상 행의 `walletKey`·`quantity`는 모두 공란이다. 무료 4·9단계는 원정 토큰 35개를 유지하고 추가 보상 자리만 비웠다. 프리미엄 1·6단계는 공란이다. 대체 보상은 없다. 공란 단계는 수령 후보에서 건너뛰며 직접 청구는 `SEASON_REWARD_EMPTY`로 거부한다.

기존 저장 데이터에 남은 미사용 키를 강제 삭제하는 저장소 마이그레이션은 수행하지 않았다. 폐지 항목을 새로 지급·소비·선택·표시하는 경로는 제거했다.

## 발견한 구기획과 처리

| 항목 | 현재 근거 | 처리 |
|---|---|---|
| 자동 탐험 4·6·8·12시간 대기 및 60초 QA 설명 | `PendingJobSupportLogic.SupportPersistAutoJob`는 예약 완료 시각 없이 즉시 CLAIMABLE로 생성한다. 현재 즉시 시뮬레이션 흐름에는 대기 시간을 줄이는 아이템이 필요하지 않다. | 부록 07·08·10·12의 현재 규칙을 정정했다. GDD 과거 변경 이력은 당시 규칙임을 표시했다. |
| 수동 전용 보상 충전 4/4, 자동 탐험은 충전 재화를 사용하지 않는다는 설명 | `PlayerResourceRuleData`: 에너지 최대 100, 입장 비용 10, 6분마다 1 회복. `PendingJobSupportLogic`도 `ConsumeEnergy` 사용. | 부록 04·07·08·10·12·18을 공용 에너지 기준으로 정정했다. |
| 자동 탐험 취소 시 입장 비용 미환불 설명 | `FacilityJobApplicationLogic.CancelAutoExploration`의 에너지 환불 처리 | 부록 10·12를 현재 환불 동작에 맞췄다. 폐지 가속권 환불 분기는 제거했다. |
| 예전 마스터의 별도 가속권 ID | `master/items.json`의 `exploration_speed_ticket`, 완료 가능 시간 감소 효과 | 함께 삭제했다. |
| 시즌 장식 구매의 미사용 공개 메서드 | `ChampionsLeagueLogic.PurchaseCosmetic`가 존재하지 않는 도메인 메서드를 호출하던 상태 | 호출 껍데기와 사용되지 않는 장식 자격 검사도 삭제했다. |

## 후속 처리 결과와 남은 재검토 항목

1. **월정액 자동 탐험 슬롯 +1 — 제거 완료**: 후속 사용자 지시로 혜택 계산, 카탈로그 규칙, 응답 필드, UI 표시 및 상품 설명을 제거했다. 월정액 유무와 관계없이 기존 기본 한도 3을 사용한다. 일반 던전 시작·최대 보급품 +10은 유지한다.
2. **자동 탐험의 예약 완료 시각·카운트다운 — 제거 완료**: 신규 작업의 completeAtUtcMs와 가짜 DISPATCHED 시작 이력, UI 타이머·포맷터·표시 규칙·문구·폴링 허용 항목을 제거했다. 구 DISPATCHED 작업은 서버 조회/청구 시 즉시 CLAIMABLE로 전환하고 자동 탐험의 예약 시각 필드를 지운다.
3. **자동 탐험 시간 상·하한 상수 — 제거 완료**: 후속 사용자 지시로 두 CSV 행, 필수 스칼라 목록 및 대소 검증을 제거했다. 나머지 스칼라 sortOrder는 연속되도록 재정렬했다.
4. **구 마스터와 호환 데이터**: `master/` 및 manifest의 `COMPATIBILITY` 데이터는 런타임 정본과 분리되어 있다. 이번 점검에서 직접 발견한 폐지 가속권은 제거했으나 모든 게임 시스템의 과거 설계가 완전히 없다는 보장은 하지 않는다. 이번 점검 범위는 패스·편의 상품·거점 장식과 연결되는 현재 기획, 코드, 데이터, 생성 도구다.

승급 가속권, 치료·스카우트 대기, 던전의 폐쇄 가속 변이는 실제 별개 기능이므로 유지한다.

## 검증

- Maker Refresh 후 빌드 오류 0개, 경고 15개.
- 새 Play에서 `STARTUP_CONTENT_OK datasets=180`, 상점 30개 및 판매 항목 0개인 연맹 상점의 카탈로그 로드 확인. 홈 진입 성공, 오류·경고 없음.
- `Navigate("OPEN_CONVENIENCE", "")` → `GetConvenience ok=true` 및 `TRANSITION_DONE ... screen=CONVENIENCE` 확인.
- `Navigate("OPEN_SHOP", "")` → `GetShop ok=true` 및 화면 전환 완료 확인.
- 서버의 일회성 메모리 데이터로 빈 보상 청구 거부, 다음 수령 단계 2·7, 무료 4·9단계 토큰 35 유지, 프리미엄 6단계 공란을 assert로 확인했다. 테스트 데이터는 저장하지 않았다.
- `audit_phase10_data.cjs`, `audit_self_call_resolution.cjs`, `combat_regression.cjs` 통과.
- 데이터 지문 변경 후 Maker `RunDiagnostics`로 전투 6개 시나리오를 각각 두 번 실행했다. 기존 결과 지문과 모두 동일하고 전체 계약 검사가 통과했다. 재실행 로그는 `tools/msw/fixtures/combat_determinism_runtime.log`에 저장했다.
- 전체 `audit_release.cjs`는 통과 상태가 아니다. HEAD 별도 체크아웃과 비교해 남은 실패는 기존 구조·메서드 길이·UI 예산·번역·기능 도입 감사 항목이다. 삭제로 의존 순환 구성과 일부 길이·UI 개수 수치는 줄었다. 이번 삭제로 생긴 마스터 해시·폐지 문구 orphan·전투 지문 불일치는 모두 수정하고 관련 검사를 통과시켰다.
- 번역 감사는 28개 실패가 남지만, 별도 HEAD 체크아웃과 비교해 모두 변경 전부터 있던 동일 실패이며 신규 실패는 0개다.

관련 기획은 `GameDesignDocument.md`, 부록 01·02·03·04·07·08·09·10·11·12·16·18 및 데이터 편집 안내를 함께 갱신했다. `Docs/plan/UIUX_Layout_Draft_v2_example.html`의 개인 거점 장식 패널도 제거했다. Archive와 과거 Oracle 실행 기록은 수정하지 않았다.

## 후속 정리와 3번의 정확한 범위

신규 자동 탐험은 `PendingJobSupportLogic:SupportPersistAutoJob`에서 처음부터 CLAIMABLE로 저장한다. transitionTrace도 CLAIMABLE부터 시작하며 예약 완료 시각을 만들지 않는다.

구 저장 작업이 DISPATCHED이고 완료 예정 시각이 미래여도 `NormalizeAutoExplorationState`가 즉시 CLAIMABLE로 바꾼다. 이미 결과 계산 중이거나 정산된 작업은 상태를 유지하고 불필요한 예약 시각만 제거한다. 치료·스카우트·승급의 실제 완료 시각은 유지한다.

CLAIMABLE(서버에 결과 계산을 요청할 수 있음), SIMULATING(결과 계산 중), SETTLEMENT(정산 결과 있음)는 현재도 필요한 처리 단계다. 예를 들어 과거 실패 결과 SETTLEMENT/BLOCKED를 CLAIMABLE로 복구하는 코드가 같은 Refresh 메서드에 있다. 시간 대기 기능과 결과 처리·복구 기능을 통째로 같은 레거시로 보면 안 된다. 현재 신규 탐험은 즉시 결과 계산 요청으로 이어지지만 계산 자체가 CPU 시간이나 통신 없이 끝난다는 뜻은 아니다.

후속 구현 확인: Maker 빌드 오류 0, 신규 Play 데이터 검증 및 홈 진입 성공. 일회성 서버 데이터로 월정액 비활성/활성 모두 슬롯 한도 3, 보급 +10/+10 유지, autoSlotBonus 미생성을 assert로 확인했다. 패스 화면은 Navigate 경로로 GetConvenience 성공과 전환 완료를 확인했다. 저장소 압축 키 사전의 autoSlotBonus 두 항목은 과거 데이터 해독 계약이므로 그대로 유지한다.

후속 정리의 전체 감사 결과는 직전 작업 결과와 실패 항목 집합이 동일했다. 패스 화면의 실제 SubscriptionText 로그에서 슬롯 혜택 문구가 제거된 것을 확인했다. 월정액 비활성 상태의 기존 보급 +0 표시는 이번 변경 범위에 포함하지 않았다.

후속 데이터 변경 후 전투 회귀도 다시 완료했다. 6개 시나리오 각 2회, 기존 fingerprint 동일, SUMMARY ok=true, combat_regression 통과. 최종 Maker 빌드 오류 0개·경고 15개, 런타임 오류 0개를 확인하고 Play를 종료했다.

## 신규 탐험 후속 정리

자동 탐험의 처리 가능 상태에서 재시도와 미정산 작업 취소가 가능하다. 결과 계산·리플레이·정산·BLOCKED 복구는 유지한다. 문서의 현실 시간 경과 후 완료 흐름도 즉시 결과 계산 요청 흐름으로 정정했다.

이번 정리 검증: Maker 빌드 오류 0개·경고 15개, 새 Play 카탈로그 검증 성공. 저장하지 않는 서버 테스트에서 미래 DISPATCHED의 즉시 CLAIMABLE 전환, 반복 변환의 무변경, CLAIMABLE/SIMULATING/SETTLEMENT 상태 유지, 시설 작업 완료 시각 유지를 확인했다. Navigate로 원정 선택과 자동 탐험 화면 전환을 확인했고 자동 탐험 데이터 로드, NONE 상태에서 대기 패널 비활성 및 리플레이 타이머 0을 로그로 확인했다. phase10 데이터·self-call 검사는 통과했고 전체 감사는 직전 결과와 비교해 줄 번호·길이 수치 변화 외 신규 실패 유형이 없었다. 실제 저장된 구 파견을 일괄 조회하거나 변경하지 않았으며 해당 작업 조회/청구 시 변환한다.

최종 전투 회귀: Maker 6개 시나리오 각 2회 실행, 기존 결과 지문 모두 동일, SUMMARY ok=true 및 combat_regression 통과. 최종 빌드 오류 0개·경고 15개, 런타임 오류 0개를 확인하고 Play를 종료했다.
