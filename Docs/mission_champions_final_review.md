# Mission: 챔피언십 AI 매칭, 전략 복제, 큐 수명주기, 스케줄 전환 및 저장 3차 최종 검토 (Final Verification)

## 1. 2차 검토 피드백 반영 완료 현황
2차 검토에서 지적된 7개 사항에 대한 수정을 완료했습니다:
1. **[CRITICAL] Stale Phase Active Match 만료 & 격리 (`ExpireStalePhaseMatches`)**:
   - `FindActiveMatch`에서 `season.leagueStates[match.league].state == match.phase` 일치 여부를 검사하여 과거 페이즈 매치가 새 단계 매칭을 가로막지 않도록 차단.
   - `AdvanceSchedule`에서 페이즈 전환 시 이전 페이즈의 미완료 매치를 `status = "EXPIRED"`로 자동 정리하는 `ExpireStalePhaseMatches` 연동 (`changed = true`로 CAS 저장).
2. **[HIGH] 32KB Payload 최적화 & 완료 매치/리플레이 경량화 (`PruneCompletedMatches`)**:
   - `StoreChampionshipReplayBundle`에서 무거운 6인 전체 `snapshot`을 시즌 레코드에서 제거하고 경량 viewer metadata만 보존.
   - `PruneCompletedMatches(season, 20)`로 완료/만료된 매치 중 오래된 매치를 최근 20개만 남기고 정리하여 32KB 초과 방지.
3. **[HIGH] `LeaveQueue` 엔드투엔드 연결 (Application, RPC Bridge)**:
   - `EndgameApplicationLogic.mlua:LeaveChampionsQueue` (CAS 트랜잭션 완결).
   - `GameRequestBridgeSeasonLogic.mlua:RequestLeaveChampionsQueue` RPC 브리지 연결.
4. **[HIGH] 전략 정제의 Use 경계 구현 (`AutoPlanForFill`)**:
   - `AutoPlanForFill`에서 `frozenStrategyPlan` 또는 `registration.lastStrategyPlan`을 적용하기 직전 `NormalizeStrategyPlan` + `huntTokens = {}`, `avoidTokens = {}`, `cooperateTokens = {}` 강제 적용.
5. **[HIGH] Repair/Migration 단일 트랜잭션 완결 & `changed` 플래그 보장**:
   - `RepairSeasonRegistrations`에서 타겟 토큰 정제 시 `changed = true` 보장.
   - `EnsureSeasonSchema`에서 v6 마이그레이션과 `CleanupSeasonLegacyPayload` 및 각 Repair가 단일 트랜잭션에서 함께 실행되도록 구조 개선.
6. **[MEDIUM] Procedural AI의 `stats` 및 `generalSkillIds` 일관성 보강**:
   - `GenerateProceduralRoster`에서 5직업군별 `stats` (`str`, `agi`, `int`, `vit`, `sense`, `luck`) 분배로 `FOCUS_STAT` 점수 산출 공정성 확보.
   - 스킬 필드를 `generalSkillIds`에 매핑.
7. **[MEDIUM] Ghost AI 샘플링 시 `seenOwners` 후보 중복 원천 차단**:
   - `SampleEligibleGhostRegistrations`에서 `seenOwners[owner] == true` 검사로 후보군 내 중복 제거.

---

## 2. 3차 최종 검토 요청 사항
다음 핵심 파일들을 대상으로 전체 챔피언십 시스템(등록 -> 예선 -> 본선 -> 결승 -> 결산 -> 보상) 및 매칭/시뮬레이션/전략/DB 직렬화에 남아있는 잠재적 결함, 엣지 케이스, 레이스 컨디션, MSW 플랫폼 제약 위반이 없는지 전수 검토하고 구체적인 수정안을 제시해 주세요.

### 검토 대상 주요 파일:
- `RootDesk/MyDesk/Champions/Domain/ChampionsMatchDomainLogic.mlua`
- `RootDesk/MyDesk/Champions/Domain/ChampionsSeasonDomainLogic.mlua`
- `RootDesk/MyDesk/Champions/Domain/ChampionsRegistrationDomainLogic.mlua`
- `RootDesk/MyDesk/Champions/Domain/ChampionsBracketDomainLogic.mlua`
- `RootDesk/MyDesk/Champions/Domain/ChampionsSimulationDomainLogic.mlua`
- `RootDesk/MyDesk/Champions/Catalog/ChampionsLeagueCatalogLogic.mlua`
- `RootDesk/MyDesk/Champions/Policy/ChampionsLeaguePolicyLogic.mlua`
- `RootDesk/MyDesk/Champions/ChampionsLeagueLogic.mlua`
- `RootDesk/MyDesk/Endgame/EndgameApplicationLogic.mlua`
- `RootDesk/MyDesk/Shared/Networking/GameRequestBridgeSeasonLogic.mlua`

### 중점 점검 항목:
1. 모든 결함 및 잠재적 문제가 완벽히 해결되었는가?
2. 추가적인 엣지 케이스나 플랫폼 위험 요소가 남아있는가?
3. 발견된 문제가 있다면 명확한 코드 수정안을 제시해 주세요.
