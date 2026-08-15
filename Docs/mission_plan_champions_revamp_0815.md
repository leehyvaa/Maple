# Mission: Champions League Architecture & Rule Revamp Plan

## 1. Context and Goals
Revamp the MSW **Champions League (챔피언십)** tournament structure, tournament phase schedule, stage progression rules, and tier placement reward system based on the refined design requirements:

1. **Tournament Stage Structure (3-Stage Bracket)**:
   - **Registration (신청/명단 등록)**: 5 days
   - **Preliminaries (1단계 예선)**: 2 days (3 matches allowed, top 3 in match qualifies for Main Tournament)
   - **Main Tournament (2단계 본선)**: 2 days (3 matches allowed, achieving top 2 in ANY of the 3 matches qualifies for Finals)
   - **Finals (3단계 결승전)**: 1 day (1 match, 6 players fight for 1st-6th place)
   - **Settlement & Reward Period (정산 및 수령)**: 2 days after Finals end.
   - **Total Tournament Active Period**: 12 days (5d registration + 2d prelim + 2d main + 1d finals + 2d settlement).

2. **Group-Rank / Stage-Based Placement Rewards (조별 순위 기반 단계별 보상)**:
   - Replace absolute 1000-rank scoring sorting with stage & group placement rewards:
     - **Prelim Drop (예선 탈락)**: `TIER_PRELIM_PARTICIPATION`
     - **Main Drop (본선 탈락 / 결승 미진출)**: `TIER_MAIN_PARTICIPATION`
     - **Finals 4th-6th (결승 4~6위)**: `TIER_FINAL_TOP6`
     - **Finals 3rd (결승 3위)**: `TIER_FINAL_3RD` (SILVER)
     - **Finals 2nd (결승 2위/준우승)**: `TIER_FINAL_2ND` (GOLD)
     - **Finals 1st (결승 1위/우승)**: `TIER_FINAL_1ST` (PLATINUM + Championship Title)

3. **Guaranteed Rewards for Unplayed Advanced Stages (미참여 진출자 단계 보상 보존)**:
   - If a player qualifies for Main or Finals but misses playing matches before the tournament concludes, the settlement system must guarantee the minimum reward for their highest reached stage (e.g., Main stage minimum for unplayed Main, Finals 6th place for unplayed Finals).

## 2. Planning Requirements
Provide a detailed, step-by-step implementation plan covering:
1. **Catalog & CSV Data Updates**:
   - `ChampionsSchedulePhaseData.csv` (5d, 2d, 2d, 1d, 2d phase offsets in basis points / timestamps)
   - `ChampionsRuleData.csv` (durations, match counts, qualification conditions: prelim 3 matches top 3, main 3 matches top 2, finals 1 match)
   - `ChampionsRewardTierData.csv` (reward tiers for stages and placements)
   - `LocaleData.csv` & `ContentLocaleKeys.csv` (new localization keys for stages, rewards, and UI labels)
2. **Domain & Policy Logic Updates**:
   - `ChampionsLeaguePolicyLogic.mlua` (schedule calculation, stage duration constants, qualification rules)
   - `ChampionsRegistrationDomainLogic.mlua` (stage tracking and qualification flags: `qualifiedMain`, `qualifiedFinals`)
   - `ChampionsSeasonDomainLogic.mlua` (phase transitions: `REGISTRATION` -> `PRELIMINARY` -> `MAIN_TOURNAMENT` -> `FINALS` -> `RESULTS_READY` -> `COMPLETE`)
   - `ChampionsBracketDomainLogic.mlua` & `ChampionsMatchDomainLogic.mlua` (matchmaking and round simulation for 3 stages)
   - `ChampionsLeagueCatalogLogic.mlua` (catalog loaders, tier mapping, validation)
   - `SeasonRewardDomainLogic.mlua` & `EndgameApplicationLogic.mlua` (settlement resolution, unplayed participant fallback rewards)
3. **UI Presenter Updates**:
   - `HeadquartersUILogic.mlua` (presentation for 3 stages, match limits, qualification status, and placement display)
4. **Verification & Testing Strategy**:
   - Domain unit tests & runtime fixtures in `TestingFixtureRunnerLogic.mlua`
   - Static audits (`audit_localization.cjs`, `audit_phase10_data.cjs`)
   - MSW Maker play mode verification.

## 3. Plan Deliverables
Create a rigorous architectural plan with exact file changes, schema modifications, and migration steps for local execution.
