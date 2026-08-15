# MISSION: 챔피언십 1분 대기 기반 AI 매칭 채우기 및 전략 복제/스탯 폴백 생성 계획 수립

## 1. 프로젝트 및 작업 배경

- **프로젝트**: MapleStory Worlds (MSW) - 던전 익스플로러 (`C:\DungeonExplorers`)
- **언어 및 환경**: mLua, Client/Server 분리 아키텍처, MSW Maker
- **목표**: 챔피언십 매칭 시 부전패가 전혀 발생하지 않도록 **1분(60초) 대기 후 부족한 인원을 AI로 100% 채워 매치를 즉시 성사**시키며, AI는 **해당 단계 진출 유저의 실제 출전 명단 및 최근 사용 전략(추살/기피 제외)**을 복제하여 사용하고, 유저 풀이 극도로 부족할 경우 **평균 전투력 기반 즉석 랜덤 생성(Procedural Generation)**으로 완벽히 대응하는 고도화된 매칭/AI 파이프라인 수립.

## 2. 사용자 핵심 기획 요구사항

1. **부전패 없는 1분 대기 매칭 (6인 보장)**:
   - 큐에서 대기 시 6명이 모이면 즉시 매치 생성.
   - 1분(60초 / 60,000 ms) 동안 6명이 다 차지 않으면, 부족한 슬롯만큼 **AI 참가자**를 투입하여 6인을 맞춰 즉시 매치 성사.
2. **AI 참가자 탐험대 명단 데이터 소스 및 중복 금지**:
   - **1순위 (실제 진출 유저 풀)**: 해당 대회에서 **해당 단계(예선/본선/결승)에 진출 자격을 갖춘 다른 유저들의 출전 명단(9인 Roster)** 중에서 랜덤 선택하여 AI로 참가.
     - (본인의 탐험대가 자신이 미접속/미플레이 중일 때도 다른 유저의 방에 AI 고스트로 참가할 수 있음. 추가 보상/불이익 없음).
   - **방 내 중복 금지**: 해당 방에 이미 들어온 유저(실제 플레이어 및 이미 선택된 AI)의 명단은 절대 중복 선택 불가 (한 방에 동일 탐험대 2개 이상 존재 금지).
3. **최근 라운드 전략 로깅 및 AI 전략 적용**:
   - 유저가 매 경기 라운드 제출(`SubmitRound`) 시 사용한 최신 전략(`strategyId`, `strategyPlan`)을 DB(해당 유저의 registration 레코드)에 로깅/저장.
   - AI로 출전 시, 원본 유저의 최신 전략을 그대로 사용.
   - **단, 세부 전략 중 추살(Hunt) / 기피(Avoid)는 로깅 및 AI 복제에서 제외** (추살/기피는 매치 상황별이므로 제외).
4. **극단적 유저 부족 시 평균 전투력 기반 즉석 랜덤 생성 (폴백)**:
   - 게임 초기나 특정 리그/단계에 진출한 다른 유저가 1명도 없어서 명단을 가져올 수 없는 경우:
   - 현재 단계에 등록된 유저들의 **평균 전투력(공격력, 마력, 체력, 방어력 등)을 기준으로 9인 탐험대 스냅샷을 즉석 절차적 생성(Procedural Generation)**하여 매칭에 투입.

## 3. 계획모드 중점 설계 및 산출 항목

1. **큐 데이터 구조 및 1분 타임아웃 룰 (`ChampionsRuleData.csv`)**:
   - `MATCH_QUEUE_TIMEOUT_MS = 60000` 룰 추가 및 `season.queues` 항목 구조 `{ ownerToken, queuedAtUtcMs }` 갱신.
2. **AI 명단 샘플링 알고리즘 (`ChampionsMatchDomainLogic.mlua`)**:
   - `SampleEligibleGhostRegistrations(season, league, phase, excludeTokens, count)`:
     - `phase == "PRELIMINARY"`: 리그 내 등록자 중 1차 예선 참가 가능한 유저들
     - `phase == "MAIN_TOURNAMENT"`: `qualifiedMain == true`인 유저들
     - `phase == "FINALS"`: `qualifiedFinals == true`인 유저들
     - 방 내 이미 참여한 `ownerToken`은 완벽 제외 (`used[ownerToken] == true`).
3. **평균 전투력 기반 절차적 탐험대 생성기 (`GenerateProceduralRoster`)**:
   - 유저 풀 부족 시, 현재 등록된 명단들의 평균 HP, Attack, Magic을 계산하여 합리적인 9인 대원 스냅샷 생성.
4. **전략 로깅 스키마 (`registration.lastStrategyId`, `registration.lastStrategyPlan`)**:
   - `SubmitRound` 시 `huntToken`, `avoidToken`을 공백으로 정규화한 뒤 저장.
   - `AutoPlanForFill`에서 이를 우선 채택.
5. **결과 정산 및 보상 분리**:
   - AI 고스트 슬롯(`isFill == true` / `isAi == true`)은 랭킹/순위 판정(`FinishMatch`) 시 실제 유저의 전적/보상(`settledRewardTier`)을 변경하지 않음.

## 4. 산출물 요청

- 위 5개 영역에 대한 상세 설계 및 구체적인 mLua/CSV 변경 계획서 작성.
