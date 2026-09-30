-- Read-only presentation fixture. No plunder, claim, grant, or save request is issued.
-- Supply/generic entries are sample DTOs for renderer coverage, not credited cargo.
local cargo = {gold = 0, walletRewards = {low_ore = 2, expedition_token = 1}, items = {
    {kind = "SUPPLY", quantity = 25},
    {templateId = "mastery_stone", quantity = 1},
    {kind = "EQUIPMENT", templateId = "wp_rust_sword", quantity = 1},
    {kind = "SKILL_STONE", templateId = "skill_stone.skill_monster_mon_slime", quantity = 1},
    {kind = "GATHERING_MATERIAL", templateId = "luminous_bloom_forest", quantity = 1},
    {kind = "MATERIAL", templateId = "MAT_FOREST_ESSENCE", quantity = 1},
    {kind = "CONSUMABLE", templateId = "engraving_scroll_chaos", quantity = 1},
}}
_ManualRewardSummaryHandoffLogic:StageFinalSettlement({cargo = cargo, previousGold = 0, newGold = 0})
_UIScreenStateLogic:Navigate("OPEN_REWARD_SUMMARY", "FINAL_SETTLEMENT")
