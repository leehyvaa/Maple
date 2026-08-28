# Review Mission: Character Personality Expansion Audit and Scout Reveal Crash Fix

## 1. Goal
1. Audit the full suite of character personality system changes made in this session:
   - 15 personality traits expansion (`BOLD`, `CAUTIOUS`, `COMPASSIONATE`, `KEEN`, `LUCKY`, `NOBLE`, `STOIC`, `VALIANT`, `BRILLIANT`, `RESOLUTE`, `NIMBLE`, `CHEERFUL`, `DILIGENT`, `CURIOUS`, `THRIFTY`).
   - Legacy migrations for `CHARISMATIC` ➔ `NOBLE` and `CUNNING` ➔ `KEEN` (DB backfill, domain normalization, UI aliases).
   - Rebalanced combat & exploration modifiers (`firstStrikeDamageBp: 5000` (+50% first hit), `criticalBp: 300`, `criticalDamageBp: 600`, `dodgeBp: 300`, etc.) and their wiring in `HeadlessCombatUnitTargetLogic.mlua` and `PersonalityPolicyLogic.mlua`.
2. Diagnose and fix the client runtime crash during facility scout recruit reveal:
   - Error: `[08:12:27] [CLIENT] [LEA-2007] AttemptToIndex : 'stats'을 인덱싱할 수 없습니다. 'stats'은 nil입니다.` at `FacilityManagementLifecycleSupportLogic.SupportPresentScoutReveal (at MyDesk/FacilityManagementLifecycleSupportLogic:262)`
   - Verify that newly scouted characters properly assemble their presentation data, appear in the roster, and render cleanly in the reveal overlay popup.

## 2. Mode & Cognitive Profile
- Mode: `review` (adversarial code audit, invariant verification, and prescriptive patch instructions)
- Authority: Review and resolution plan for MSW (MapleStory Worlds) runtime.

## 3. Evidence & Code Locations
1. **Facility Scout Reveal UI & Lifecycle:**
   - `RootDesk/MyDesk/Facility/UI/FacilityManagementLifecycleSupportLogic.mlua` (`SupportPresentScoutReveal`)
   - `RootDesk/MyDesk/Facility/UI/FacilityManagementUILogic.mlua` (`ShowScoutReveal`, `PresentScoutReveal`)
   - `RootDesk/MyDesk/Facility/Domain/FacilityJobDomainLogic.mlua` (`ClaimJob_HandleScout`)
   - `RootDesk/MyDesk/Facility/Policy/FacilityScoutPolicyLogic.mlua` (`BuildScoutCharacter`)
2. **Personality Catalogs & Domain:**
   - `RootDesk/MyDesk/Data/Catalogs/PersonalityData.csv`
   - `RootDesk/MyDesk/Data/Catalogs/LocaleCharacterData.csv`
   - `RootDesk/MyDesk/Data/Catalogs/ContentLocaleKeys.csv`
   - `RootDesk/MyDesk/Character/Catalog/PersonalityCatalogLogic.mlua`
   - `RootDesk/MyDesk/Character/Policy/PersonalityPolicyLogic.mlua`
   - `RootDesk/MyDesk/Character/Domain/CharacterDomainLogic.mlua`
   - `RootDesk/MyDesk/Character/Domain/CharacterMetaDomainSupportLogic.mlua`
   - `RootDesk/MyDesk/Character/Application/CharacterMetaApplicationLogic.mlua`
   - `RootDesk/MyDesk/Character/UI/CharacterDetailUILogic.mlua`
3. **Combat & Modifiers Wiring:**
   - `RootDesk/MyDesk/Combat/Domain/HeadlessCombatUnitTargetLogic.mlua`
   - `RootDesk/MyDesk/Combat/Domain/HeadlessCombatDamageResolutionLogic.mlua`
4. **Master Specifications & Regression Fixtures:**
   - `master/personality_tags.json`
   - `tools/msw/personality_catalog_regression.cjs`
   - `tools/msw/character_generation_fingerprint.cjs`

## 4. Key Review Questions
1. In `FacilityManagementLifecycleSupportLogic.mlua:SupportPresentScoutReveal`, `stats` was referenced without being declared (`local stats = reveal.stats or {}`). Are there any other missing variable declarations or edge cases when unpacking `reveal`?
2. When a player claims a scout job, does `ClaimJob_HandleScout` and `PlayerDBManagerComponent` guarantee that the newly created character is persisted and immediately available in the client snapshot?
3. Are the 15 personality traits, combat modifier calculations (`criticalBp`, `criticalDamageBp`, `dodgeBp`, `firstStrikeDamageBp`), and UI tooltips fully consistent across all layers without regression?
4. Provide the exact diffs and verification checklist.
