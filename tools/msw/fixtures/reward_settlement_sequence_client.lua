-- Read-only presentation fixture for the final receipt sequence (2026-10-11): lowered window, card deal,
-- 1 s hold, then either mana conversion (SUCCESS) or lost cards crumbling + survivors sliding (LOST).
-- No claim, grant or save request is issued; meso values only drive the on-screen counters.
-- Run once per case: set CASE below to "SUCCESS" or "LOST", execute, then read maker_logs(kind="normal").
-- Expected [VRF] lines, in order:
--   SUCCESS: DROP_DONE seconds=0.70 -> CARDS_DEALT n=6 rows=6 lost=0 -> MANA_CONVERT n=2 meso=1200
--            -> REFLOW_DONE reason=CONVERT moved=4 removed=2 rows=4 -> COMPLETE phase=MESO rows=4
--   LOST:    DROP_DONE seconds=0.70 -> CARDS_DEALT n=8 rows=8 lost=4 -> CRUMBLE n=4 chips=32
--            -> REFLOW_DONE reason=LOST moved=3 removed=4 rows=4 -> MANA_CONVERT n=1 meso=200
--            -> REFLOW_DONE reason=CONVERT moved=3 removed=1 rows=3 -> COMPLETE phase=MESO rows=3
-- (DROP_DONE seconds may read a little above 0.70 on slow frames; the motion is frame-time driven.)
-- Final counters: SUCCESS meso 1,450; LOST meso 450. No top-right wallet panel or flying coins (removed 2026-10-15).
-- Pressing "결과 바로 보기" mid-way logs COMPLETE phase=<current phase> with the same final rows.
--   LEAGUE (2026-10-11 league score-only receipt): DROP_DONE -> CARDS_DEALT n=5 rows=5 lost=0
--            -> LEAGUE_VANISH n=5 rows=5 score=1230 seconds=1.01 -> LEAGUE_VANISH_DONE n=5
--            -> COMPLETE phase=LEAGUE_SCORE rows=0. Bottom label 최종점수 counts 0 -> 1,230;
--            no acquired overlay on confirm.
local CASE = "SUCCESS"

local kept = {
    walletRewards = {low_ore = 6, high_ore = 2},
    items = {{kind = "EQUIPMENT", templateId = "wp_rust_sword", quantity = 1}},
}
local cargo
local leagueScore = nil
if CASE == "LEAGUE" then
    -- Shape written by SettlementLogic.ApplyLeagueScoreOnlyRule: every grant field zeroed, display rows kept.
    cargo = {gold = 0, explorationScore = 61,
        manaSettlement = {schemaVersion = 1, totalMeso = 0, rows = {}},
        mesoBonus = {schemaVersion = 1, baseMeso = 0, bonusMeso = 0, totalMeso = 0, multiplierBp = 10000},
        walletRewards = {schemaVersion = 1, low_ore = 0, high_ore = 0},
        leagueConversion = {schemaVersion = 1, rule = "LEAGUE_SCORE_ONLY_V1", forfeitedGold = 1450, grantsExperience = true,
            rows = {
                {kind = "RESOURCE_ITEM", resourceId = "low_mana_stone", quantity = 2, isManaStone = true},
                {kind = "RESOURCE_ITEM", resourceId = "mid_mana_stone", quantity = 1, isManaStone = true},
                {kind = "RESOURCE_ITEM", resourceId = "high_ore", quantity = 2, isManaStone = false},
                {kind = "RESOURCE_ITEM", resourceId = "low_ore", quantity = 6, isManaStone = false},
                {kind = "EQUIPMENT", templateId = "wp_rust_sword", quantity = 1},
            }}}
    leagueScore = {base = 300, resource = 610, token = 0, rivalDefeat = 120, bossBonus = 200, total = 1230}
elseif CASE == "LOST" then
    cargo = {gold = 450,
        manaSettlement = {totalMeso = 200, rows = {
            {resourceId = "low_mana_stone", quantity = 2, mesoPerUnit = 100, mesoAmount = 200}}},
        mesoBonus = {baseMeso = 450, bonusMeso = 0, totalMeso = 450, multiplierBp = 10000},
        walletRewards = kept.walletRewards, items = kept.items,
        -- Optional display-only field written by SettlementLogic.BuildRewardCargo; older cargo has none.
        lostRows = {
            {kind = "RESOURCE_ITEM", resourceId = "low_mana_stone", quantity = 2},
            {kind = "RESOURCE_ITEM", resourceId = "high_ore", quantity = 2},
            {kind = "RESOURCE_ITEM", resourceId = "low_ore", quantity = 5},
            {kind = "EQUIPMENT", templateId = "wp_rust_sword", quantity = 1},
        }}
else
    cargo = {gold = 1450,
        manaSettlement = {totalMeso = 1200, rows = {
            {resourceId = "low_mana_stone", quantity = 2, mesoPerUnit = 100, mesoAmount = 200},
            {resourceId = "mid_mana_stone", quantity = 1, mesoPerUnit = 1000, mesoAmount = 1000}}},
        mesoBonus = {baseMeso = 1450, bonusMeso = 0, totalMeso = 1450, multiplierBp = 10000},
        walletRewards = {low_ore = 6, high_ore = 2, expedition_token = 1}, items = kept.items}
end
_ManualRewardSummaryHandoffLogic:StageFinalSettlement({cargo = cargo, leagueScore = leagueScore,
    previousGold = 1000, newGold = 1000 + cargo.gold})
_UIScreenStateLogic:Navigate("OPEN_REWARD_SUMMARY", "FINAL_SETTLEMENT")
