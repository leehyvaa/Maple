# Mission: 챔피언십 AI 매칭 보충, 전략 복제 및 정산 격리 구조 심층 검토

## 1. 검토 목적 및 배경
사용자의 요구사항에 따라 MapleStory Worlds (MSW) 기반 탐험 시뮬레이션 RPG "Dungeon Explorers"의 최종 컨텐츠인 **챔피언십(Champions League)** 매칭 및 전략 시스템을 개편했습니다.

### 사용자 핵심 요구사항:
1. **부전패 완전 제거 & 60초 타임아웃 AI 보충**:
   - 매칭을 1분(60초)간 돌려보고 인원(6인)이 부족하면 부족한 슬롯만큼 해당 단계(예선/본선/결승) 진출 유저 풀에서 랜덤으로 탐험대 데이터를 가져와 AI로 참가시켜 6인 매치를 즉시 성사.
2. **동일 방 중복 출전 차단**:
   - AI를 넣을 때 해당 방에 이미 매칭된 유저의 데이터는 절대 가져오면 안 됨 (동일 방 내 동일 유저 탐험대 중복 금지).
3. **유저 최신 전략 로깅 & AI 복제 (세부전략 추살/기피/협력 제외)**:
   - 유저가 가장 최근 라운드에 쓴 전략을 DB/Registration에 기억해두고, AI로 대리 참가 시 해당 전략을 그대로 사용.
   - 단, 타겟 지향 세부전략(추살/기피/협력 등)은 방이 달라지면 의미가 없거나 충돌하므로 로깅/복제 시 필터링/제외.
4. **참가자 전무 시 평균 전투력 기반 Procedural 9인 탐험대 즉석 생성**:
   - 유저 풀이 너무 적어 다른 유저 데이터를 가져올 수 없을 경우, 해당 단계 참가 유저들의 평균 스탯(HP, 공격력, 마력, 전투력)을 기준으로 9인 탐험대를 즉석 랜덤 생성하여 투입.
5. **AI 참가자 정산 격리**:
   - AI로 대리 참가한 탐험대는 실제 유저의 전적, 랭킹, 진출 상태, 보상에 일절 영향을 주지 않아야 함.

---

## 2. 주요 코드 구현 현황

### 1) 카탈로그 룰 (`ChampionsRuleData.csv`, `ChampionsLeagueCatalogLogic.mlua`)
- `MATCH_QUEUE_TIMEOUT_MS = 60000` (60초) 추가
- `ROSTER_SIZE = 9`, `REGULAR_MEMBER_REQUIRED = 3`, `MATCH_PLAYER_COUNT = 6`

### 2) 도메인 스키마 (`ChampionsRegistrationDomainLogic.mlua`)
- `BuildRegistration` 및 `RepairSeasonRegistrations`:
  - `lastStrategyId = ""`
  - `lastStrategyPlan = nil` 필드 초기화 및 영구 보존.

### 3) 매칭 및 AI 보충 로직 (`ChampionsMatchDomainLogic.mlua`)
- **자격 검증 (`IsRegistrationEligibleForPhase`)**:
  - `PRELIMINARY`: 전체 등록 유저
  - `MAIN_TOURNAMENT`: `qualifiedMain == true`
  - `FINALS`: `qualifiedFinals == true`
- **Ghost AI 중복 방지 샘플링 (`SampleEligibleGhostRegistrations`)**:
  - 방 내 참가자(`excludeTokens`) 제외
  - candidate 풀에서 deterministic/랜덤 샘플링 후 `excludeTokens[token] = true`로 표시하여 동일 방 내 중복 완벽 방지
- **참가자 스탯 평균 계산 (`ComputeProceduralAverages`)**:
  - 해당 단계 등록자 또는 현재 매칭 큐 참가자들의 maxHp, attack, magic, power 평균 계산
- **절차적 9인 로스터 생성 (`GenerateProceduralRoster`)**:
  - 계산된 평균 스탯(avgMaxHp, avgAttack, avgMagic, avgPower)을 9인에게 분배
  - 직업군(WARRIOR, MAGE, ROGUE, ARCHER, PRIEST) 순환 배치
- **큐 처리 및 타임아웃 매치 생성 (`TryResolveQueue`, `JoinQueue`, `ProcessExpiredQueues`)**:
  - 6인 미달 시 60초(`MATCH_QUEUE_TIMEOUT_MS`) 경과 여부 확인
  - 60초 미만: 대기 상태 유지 (`queued = true, waiting = count`)
  - 60초 이상: 부족한 슬롯을 Ghost AI -> Procedural AI 순으로 채워 6인 매치 즉시 생성
  - AI 슬롯 토큰은 `AI:G:<donorRegistrationId>:<slot>` 또는 `AI:P:<seed>:<slot>` 형식으로 생성하여 실제 유저 토큰과 분리
- **전략 로깅 & 정제 (`SubmitRound`)**:
  - 유저 제출 시 `sanitizedPlan` 생성: `huntTokens = {}`, `avoidTokens = {}`, `cooperateTokens = {}`, `directive`, `action` 등 타겟 무관 필드만 보존
  - `registration.lastStrategyId = frozenPlan.strategyId`
  - `registration.lastStrategyPlan = sanitizedPlan` 영구 기억
- **AI 전략 복제 (`AutoPlanForFill`)**:
  - AI 참가자의 `frozenStrategyPlan` 또는 `registration.lastStrategyPlan`이 존재하면 해당 전략을 그대로 사용하고, 없을 경우에만 랜덤/BALANCE 디렉티브 선택
- **정산 격리 (`FinishMatch`, `ChampionsBracketDomainLogic.mlua`)**:
  - `if player.isFill ~= true and player.isAi ~= true and registration.ownerToken == player.ownerToken then`
  - 실제 유저에 대해서만 `RecordStagePlacement` 및 전적 갱신을 실행하고 AI 참가자의 원본 데이터는 불변 유지.

---

## 3. 검토 요청 사항
다음 항목들을 면밀히 검토하고, 잠재적 버그, 엣지 케이스, 성능/메모리 이슈, MSW/mLua 환경에서의 위험 요소가 있다면 구체적인 수정안을 제시해 주세요.

1. **매칭 타임아웃 & AI 채우기 엣지 케이스**:
   - 60초 큐 만료 시점에 여러 플레이어가 동시에 진입하거나 나갈 때 큐 정합성 및 중복 매칭 위험이 없는가?
   - Ghost AI 샘플링 시 candidate 수가 부족할 때 Procedural AI로 자연스럽게 fallback 되는가?
2. **동일 방 중복 방지 및 토큰 분리**:
   - Ghost AI의 `ownerToken`(`AI:G:...`)과 원본 유저의 `ownerToken`이 완벽히 분리되어, 원본 유저가 다른 방에서 직접 플레이할 때 `FindActiveMatch`에서 충돌하지 않는가?
3. **전략 로깅 & 복제 정합성**:
   - `lastStrategyPlan`의 정제(`sanitizedPlan`)가 JSON 직렬화/역직렬화 및 MSW DataStorage에 안전한 구조인가?
   - 추살/기피/협력 토큰이 완전히 비워져 다른 방의 참가자 ID와 꼬이지 않는가?
4. **절차적 9인 생성 및 전투 시뮬레이션 호환성**:
   - `GenerateProceduralRoster`로 생성된 9인 캐릭터들이 전투/던전 시뮬레이션(`SimulateSharedChampionshipRound`, `BuildPartyFromPlan`)에서 에러 없이 정상적으로 파티를 구성하고 전투력을 계산하는가?
5. **정산 및 보상 격리**:
   - AI로 참가한 유저의 원본 registration이 승리/패배로 인해 랭킹이나 다음 단계 진출 자격이 오염되지 않는가?
6. **기타 코드 구조 및 안정성 개선점**.
