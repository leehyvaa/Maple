# MISSION: 챔피언십 월간 12일 사이클 및 KST 05:00 개편 종합 구조/기능 검토

## 1. 프로젝트 및 작업 배경

- **프로젝트**: MapleStory Worlds (MSW) - 던전 익스플로러 (`C:\DungeonExplorers`)
- **작업 내용**:
  1. **월간 12일 고정 사이클 (매월 1회 12일간 개최, 잔여일 비시즌/OFF_SEASON)**
  2. **매일 KST 05:00 (새벽 5시) 일일 갱신 기준 (+14,400,000 ms 시프트 기반 캘린더 변환)**
  3. **3단계 토너먼트 구조 (예선 3판 중 3위 이내 -> 본선 3판 중 2위 이내 -> 결승 1판 1~6위)**
  4. **조별 순위 기반 단계별 보상 및 미참여 진출자 보장 보상 체계**
  5. **비시즌(13일차 05:00 ~ 익월 1일 05:00) 사전 가드 및 미수령 보상 안전 수령**
  6. **Champions aggregate 및 registration 스키마 v6 단일화 및 무손실 마이그레이션**

## 2. 검토 대상 핵심 소스 코드 및 데이터

1. `RootDesk/MyDesk/Data/Catalogs/ChampionsRuleData.csv` (31개 룰)
2. `RootDesk/MyDesk/Data/Catalogs/ChampionsSchedulePhaseData.csv` (6개 Phase)
3. `RootDesk/MyDesk/Data/Catalogs/ChampionsRewardTierData.csv` & `ChampionsRewardData.csv`
4. `RootDesk/MyDesk/Champions/Catalog/ChampionsLeagueCatalogLogic.mlua`
5. `RootDesk/MyDesk/Champions/Policy/ChampionsLeaguePolicyLogic.mlua`
6. `RootDesk/MyDesk/Champions/Domain/ChampionsRegistrationDomainLogic.mlua`
7. `RootDesk/MyDesk/Champions/Domain/ChampionsBracketDomainLogic.mlua`
8. `RootDesk/MyDesk/Champions/Domain/ChampionsSeasonDomainLogic.mlua`
9. `RootDesk/MyDesk/Champions/Domain/ChampionsMatchDomainLogic.mlua`
10. `RootDesk/MyDesk/Endgame/EndgameApplicationLogic.mlua` & `EndgameApplicationSupportLogic.mlua`
11. `RootDesk/MyDesk/Season/Domain/SeasonRewardDomainLogic.mlua` & `SeasonPassEntitlementLogic.mlua`
12. `RootDesk/MyDesk/Expedition/UI/HeadquartersUILogic.mlua`
13. `RootDesk/MyDesk/Testing/TestingFixtureRunnerLogic.mlua`

## 3. 중점 검토 요청 항목

1. **캘린더 / 시간 정합성**:
   - `DateTime(year, month, 1, 0, 0, 0).Elapsed - shiftMs` 및 `businessDate` 계산이 연도 바뀜(12월->1월), 윤년, 월말 일수 차이(28/30/31일)에서 100% 안전한지.
2. **토너먼트 3단계 진출 및 판수 제한**:
   - 예선 3판, 본선 3판, 결승 1판의 참가 자격 검사(`JoinQueue`), 결과 기록(`FinishMatch`), 단계별 진출 확정 플래그(`qualifiedMain`, `qualifiedFinals`) 처리가 논리적으로 완전한지.
3. **보상 정산 및 미참여 보장**:
   - 경기 미참여 시(본선 진출 후 미플레이, 결승 진출 후 미플레이) 6위 기본 보상 보장 및 1위 전용 칭호 부여의 안정성.
   - 비시즌 중 이전/현재 월 미수령 보상 수령 로직의 결함 유무.
4. **비시즌(OFF_SEASON) 안전 가드 및 UI 동기화**:
   - 큐 등록, 참가 신청, 라운드 제출의 사전 차단 및 클라이언트 버튼 `Enable` 처리의 견고함.
5. **DataStorage / 동시성 / 롤백 안전성**:
   - optimistic CAS 재시도 루프 및 데이터 손실 위험 여부.

## 4. 산출물 요청

- 발견된 모든 구조적/기능적 결함 또는 개선 권장사항.
- 수정이 필요한 경우 구체적인 코드 수정안 제시.
