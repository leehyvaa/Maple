# MISSION: 챔피언십 월간 12일 사이클 및 KST 05:00(새벽 5시) 일일 갱신 체계 검토

## 1. 프로젝트 및 작업 배경

- **프로젝트**: MapleStory Worlds (MSW) - 던전 익스플로러 (`C:\DungeonExplorers`)
- **언어 및 환경**: mLua, MSW Maker, Client/Server 분리 아키텍처
- **현재 구현 상태**:
  - 12일 6개 Phase (`REGISTRATION` 5일 -> `PRELIMINARY` 2일 -> `MAIN_TOURNAMENT` 2일 -> `FINALS` 1일 -> `RESULTS_READY` 2일 -> `COMPLETE`)
  - 3단계 조별 순위 기반 진출 (예선 상위 3위 -> 본선 상위 2위 -> 결승 1~6위)
  - 조별 순위 기반 단계별 보상 및 미참여 진출자 보장 보상 체계 완료

## 2. 사용자 신규 기획 요구사항

1. **KST 새벽 5시 (05:00 KST / 20:00 UTC 전날) 일일 갱신 기준**:
   - 일반 상용 모바일 게임처럼, 자정(00:00)이 아니라 **매일 한국 시각 새벽 5시 (05:00 KST)**를 기준으로 다음 날로 진행(Phase 전이 및 경기 기회 갱신 등).
2. **월간(1개월) 정기 대회 사이클 (월 12일 개최 + 나머지 날 비시즌 휴식기)**:
   - "12일마다 연속 무한 반복"이 아니라 **"매월 1회 열리는 12일간의 월간 정기 대회"**임.
   - 매월 1일 05:00 KST에 대회가 시작되어 정확히 12일간(5일 신청 + 2일 예선 + 2일 본선 + 1일 결승 + 2일 정산) 진행됨.
   - 13일차 05:00 KST부터 해당 월 말일까지는 **비시즌(휴식기 / `OFF_SEASON`)**으로 대회가 닫혀있음.
   - 다음 달 1일 05:00 KST가 되면 새로운 월간 대회(예: `C_2026_08`, `C_2026_09` 또는 월별 고유 ID)가 개막함.

## 3. GPT 검토모드 중점 점검 항목

1. **시간 계산 및 캘린더 알고리즘 (UTC vs KST 05:00)**:
   - MSW 서버 시계(`DateTime.UtcNow.Elapsed` ms)로부터 KST(UTC+9) 기준 현재 연, 월, 일, 시각 및 KST 05:00 기준 일수/시작 시각을 오차 없이 계산하는 수식.
   - 월별 일수 차이(28, 29, 30, 31일) 및 윤년 처리 안정성.
2. **이벤트 식별자 (`EventId`) 및 DataStorage 파티셔닝**:
   - 기존 `C<n>` (12일 고정 정수 나눗셈)에서 월간 식별자(`C_2026_08` 또는 결정론적 월간 인덱스)로 변경 시 DataStorage 키 및 Alliance/SeasonPass 등 타 시스템과의 분리 정합성.
3. **비시즌(`OFF_SEASON` / `DORMANT`) 상태 처리**:
   - 13일차 05:00 KST 이후부터 다음 달 1일 05:00 KST 전까지:
     - 큐 등록(`JoinQueue`) 및 명단 신청(`RegisterSeason`) 차단.
     - 직전 월간 대회 미수령 보상(`RESULTS_READY` / `COMPLETE`) 안전 수령 보장.
     - UI 상태 표시 ("다음 대회 준비 중 / 비시즌").
4. **일일 경기 기회 및 Phase 전이 타이밍**:
   - 신청 마감, 예선 시작/종료, 본선 시작/종료, 결승 시작/종료, 정산 발표 시각이 모두 KST 05:00에 정확히 떨어지는지 검증.
5. **CSV 카탈로그 및 정책 로직 영향도**:
   - `ChampionsRuleData.csv`, `ChampionsSchedulePhaseData.csv`, `ChampionsLeaguePolicyLogic.mlua`, `ChampionsSeasonDomainLogic.mlua`, `EndgameApplicationLogic.mlua`, `HeadquartersUILogic.mlua` 등의 수정 범위와 구체적인 구현 방안.

## 4. 산출물 요청

- 발견된 잠재적 문제점 및 엣지 케이스 분석.
- KST 05:00 기준 월간 12일 사이클을 위한 완전하고 구체적인 mLua 및 CSV 수정안 작성.
