# Mission: 챔피언십 AI 매칭, 전략 복제, 큐 수명주기 및 정산 2차 심층 검토 (Re-Check)

## 1. 1차 검토 피드백 반영 완료 현황
1차 검토에서 지적된 8개 사항에 대한 수정을 완료했습니다:
1. **Maker 60초 타임아웃 우회 제거**: `MAKER_FILL_ENABLED` 바이패스를 제거하고 60초 대기 통일.
2. **큐 이탈 & 정규화 (`LeaveQueue`, `NormalizeQueueEntries`)**: 큐 이탈 함수 추가, legacy string 변환 및 무효/중복 큐 prune 시 `changed = true`로 CAS 저장 보장, stale phase 큐 prune (`PruneInvalidQueueEntries`).
3. **Match ID 고유성 & AI 토큰 명명 규칙**: `oldestQueuedAt + humanTokens + nowUtcMs + matchSequence` 해시 기반 matchId 생성, AI 토큰 `AI:G:<matchId>:S<slot>` / `AI:P:<matchId>:S<slot>` 형식 적용.
4. **Procedural AI 5직업군 순환 분배 & 방어력 산출**: 5개 직업군(`WARRIOR`, `MAGE`, `ROGUE`, `ARCHER`, `PRIEST`) 및 속성/사거리 순환 분배, 평균 전투력 기반 방어력 산출, generic name/visual 적용, deterministic template 선택.
5. **3중 방어적 전략 정제 (Repair / Freeze / Use 경계)**: `RepairSeasonRegistrations`, Ghost AI Freeze, `AutoPlanForFill` 세 경계 모두에서 `NormalizeStrategyPlan` 및 타겟 토큰(`huntTokens`, `avoidTokens`, `cooperateTokens`) 비움 강제.
6. **클라이언트 큐 대기 뷰 강화**: `BuildOwnerMatchView`에 `queued`, `queuePhase`, `queueWaitingCount`, `queueWaitRemainingMs` 필드 추가.
7. **Match Active 판정 안전화**: `FindActiveMatch`에서 `OPEN`, `IN_PROGRESS`, `PREP` 상태만 허용.

---

## 2. 2차 검토 요청 사항
다음 핵심 파일들을 대상으로 전체 챔피언십 수명주기(신청 -> 예선 -> 본선 -> 결승 -> 결산 -> 보상) 및 매칭/시뮬레이션/전략/DB 직렬화에 잠재적 버그, 엣지 케이스, 레이스 컨디션, MSW 플랫폼 제약(32KB DataStorage 제한, 클라이언트-서버 동기화 등) 위반이 없는지 전수 검토해 주세요.

### 검토 대상 주요 파일:
- `RootDesk/MyDesk/Champions/Domain/ChampionsMatchDomainLogic.mlua`
- `RootDesk/MyDesk/Champions/Domain/ChampionsSeasonDomainLogic.mlua`
- `RootDesk/MyDesk/Champions/Domain/ChampionsRegistrationDomainLogic.mlua`
- `RootDesk/MyDesk/Champions/Domain/ChampionsBracketDomainLogic.mlua`
- `RootDesk/MyDesk/Champions/Domain/ChampionsSimulationDomainLogic.mlua`
- `RootDesk/MyDesk/Champions/Catalog/ChampionsLeagueCatalogLogic.mlua`
- `RootDesk/MyDesk/Champions/Policy/ChampionsLeaguePolicyLogic.mlua`
- `RootDesk/MyDesk/Champions/ChampionsLeagueLogic.mlua`

### 중점 점검 항목:
1. **60초 타임아웃 큐 & 6인 매치 생성의 완전성**:
   - 1명 진입 시 60초 후 5인 AI(Ghost+Procedural)로 정상 채워지는가?
   - 6명 동시 진입 시 즉시 6인 human 매치가 성사되는가?
   - 2~5명 진입 후 60초 경과 시 남은 슬롯만 AI로 정상 보충되는가?
   - 큐에서 `LeaveQueue` 호출 시 즉시 제거되고 다른 매치에 끌려가지 않는가?
2. **동일 방 내 중복 출전 원천 차단**:
   - `excludeTokens`가 실제 human 유저 토큰 및 이미 선택된 Ghost donor 토큰을 완벽히 차단하여同一 방에 동일 유저의 탐험대가 2개 이상 들어갈 가능성이 0%인가?
3. **전략 로깅, 정제 및 AI 복제의 안전성**:
   - 유저가 제출한 전략이 `registration.lastStrategyPlan`에 올바르게 저장되는가?
   - 타겟 토큰(`huntTokens`, `avoidTokens`, `cooperateTokens`)이 완전히 제거되어 다른 방에서 AI로 출전할 때 이전 방의 타겟 ID를 찾으려다 크래시/비정상 동작을 일으키지 않는가?
4. **전투 시뮬레이션 호환성**:
   - Procedural AI로 생성된 9인 로스터와 Ghost AI의 로스터가 6인 공유 던전 시뮬레이션(`SimulateSharedChampionshipRound`)에서 정상적으로 전투를 수행하고 점수를 획득하는가?
5. **정산 격리 및 전적 보존**:
   - Ghost AI로 출전한 유저의 실제 원본 registration 전적(`prelimMatchesPlayed`, `prelimBestPlacement`, `mainBestPlacement` 등)과 보상 티어가 AI 출전 결과로 인해 전혀 오염되지 않는가?
   - 실제 유저만 `RecordStagePlacement`를 통해 전적/순위가 기록되는가?
6. **32KB Payload 안전성 및 메모리 관리**:
   - 시즌 데이터 구조(registrations, matches, queues, leagueStates)가 MSW DataStorage의 32KB 제한을 초과하지 않도록 적절히 관리되는가?
7. **기타 추가 개선점 및 잠재적 결함**.
