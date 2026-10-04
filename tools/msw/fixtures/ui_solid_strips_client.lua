-- Read-only verification of registered UI strips; no navigation or gameplay writes.
local ruid = "de1380bc4dda462a81801d6c31f252ba"
local sprite = _ResourceService:LoadSpriteAndWait(ruid)
assert(sprite ~= nil and sprite.IsLoadComplete and sprite.Width == 64 and sprite.Height == 64)
local border = sprite.Border
assert(border.x == 0 and border.y == 0 and border.z == 0 and border.w == 0)
log("SOLID_RESOURCE_LOADED width=64 height=64 border=0")
local paths = {
    "/ui/CombatReportUI/ScreenRoot/SafeArea/Window/MemberList/ItemTemplate/DamageBar",
    "/ui/CombatReportUI/ScreenRoot/SafeArea/Window/MemberList/ItemTemplate/DamageBar/Fill",
    "/ui/CombatReportUI/ScreenRoot/SafeArea/Window/MemberList/ItemTemplate/SupportBar",
    "/ui/CombatReportUI/ScreenRoot/SafeArea/Window/MemberList/ItemTemplate/SupportBar/HealingFill",
    "/ui/CombatReportUI/ScreenRoot/SafeArea/Window/MemberList/ItemTemplate/SupportBar/ShieldFill",
    "/ui/CombatReportUI/ScreenRoot/SafeArea/Window/MemberList/ItemTemplate/TakenBar",
    "/ui/CombatReportUI/ScreenRoot/SafeArea/Window/MemberList/ItemTemplate/TakenBar/Fill",
    "/ui/ExpeditionDispatchUI/ScreenRoot/Window/Content/DungeonStep/InfoTooltip/Divider",
    "/ui/ExpeditionDispatchUI/ScreenRoot/Window/Content/MembersStep/SelectionSlot1/Active",
    "/ui/ExpeditionDispatchUI/ScreenRoot/Window/Content/MembersStep/SelectionSlot2/Active",
    "/ui/ExpeditionDispatchUI/ScreenRoot/Window/Content/MembersStep/SelectionSlot3/Active",
    "/ui/ExpeditionDispatchUI/ScreenRoot/Window/Content/MembersStep/SquadAnalysis/PowerBar",
    "/ui/ExpeditionDispatchUI/ScreenRoot/Window/Content/MembersStep/SquadAnalysis/PowerBar/Fill",
    "/ui/ExpeditionDispatchUI/ScreenRoot/Window/Content/MembersStep/SquadAnalysis/Stat1/Bar",
    "/ui/ExpeditionDispatchUI/ScreenRoot/Window/Content/MembersStep/SquadAnalysis/Stat1/Bar/Fill",
    "/ui/ExpeditionDispatchUI/ScreenRoot/Window/Content/MembersStep/SquadAnalysis/Stat2/Bar",
    "/ui/ExpeditionDispatchUI/ScreenRoot/Window/Content/MembersStep/SquadAnalysis/Stat2/Bar/Fill",
    "/ui/ExpeditionDispatchUI/ScreenRoot/Window/Content/MembersStep/SquadAnalysis/Stat3/Bar",
    "/ui/ExpeditionDispatchUI/ScreenRoot/Window/Content/MembersStep/SquadAnalysis/Stat3/Bar/Fill",
    "/ui/ExpeditionDispatchUI/ScreenRoot/Window/Content/MembersStep/SquadAnalysis/Stat4/Bar",
    "/ui/ExpeditionDispatchUI/ScreenRoot/Window/Content/MembersStep/SquadAnalysis/Stat4/Bar/Fill",
    "/ui/ExpeditionDispatchUI/ScreenRoot/Window/Content/MembersStep/SquadAnalysis/Stat5/Bar",
    "/ui/ExpeditionDispatchUI/ScreenRoot/Window/Content/MembersStep/SquadAnalysis/Stat5/Bar/Fill",
    "/ui/ExpeditionDispatchUI/ScreenRoot/Window/Content/MembersStep/SquadAnalysis/Stat6/Bar",
    "/ui/ExpeditionDispatchUI/ScreenRoot/Window/Content/MembersStep/SquadAnalysis/Stat6/Bar/Fill",
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/CharacterTab/AvatarPanel/LoyaltyBar",
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/CharacterTab/AvatarPanel/LoyaltyBar/Fill",
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/Gallery/Filter0/Selected",
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/Gallery/Filter1/Selected",
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/Gallery/Filter2/Selected",
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/Gallery/Instructors/Filter0/Selected",
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/Gallery/Instructors/Filter1/Selected",
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/Gallery/Instructors/Filter2/Selected",
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/GrowthTab/Probability0/Fill",
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/GrowthTab/Probability1/Fill",
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/GrowthTab/Probability2/Fill",
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/GrowthTab/Probability3/Fill",
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/GrowthTab/Probability4/Fill",
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/GrowthTab/Probability5/Fill",
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/TabBar/CharacterTabButton/Selected",
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/TabBar/InstructorTabButton/Selected",
    "/ui/ExpeditionPresentationUI/SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/GridSurface/PartyHPTemplate/MPBar",
    "/ui/ExpeditionPresentationUI/SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/GridSurface/PartyHPTemplate/MPBar/Fill",
    "/ui/HeadquartersUI/ScreenRoot/Window/ContentRoot/HOME/FacilityPanel/Divider",
    "/ui/ManualExplorationUI/ScreenRoot/ActivityRoot/MiniGamePopup/MiningPanel/Gauge",
    "/ui/ManualExplorationUI/ScreenRoot/ActivityRoot/MiniGamePopup/MiningPanel/Gauge/Inset",
    "/ui/ManualExplorationUI/ScreenRoot/ActivityRoot/MiniGamePopup/ProgressTrack",
    "/ui/ManualExplorationUI/ScreenRoot/ActivityRoot/MiniGamePopup/ProgressTrack/Fill",
    "/ui/ManualExplorationUI/ScreenRoot/EventRoot/Window/InfoHeader/Divider",
    "/ui/ManualExplorationUI/ScreenRoot/Window/HeaderStatus/SupplyChip/Track",
    "/ui/ManualExplorationUI/ScreenRoot/Window/HeaderStatus/SupplyChip/Track/Fill",
    "/ui/ManualExplorationUI/ScreenRoot/Window/MapPanel/GraphClip/GraphHost/NodeLayer/NodePrefab/BossMarker/HpBar",
    "/ui/ManualExplorationUI/ScreenRoot/Window/MapPanel/GraphClip/GraphHost/NodeLayer/NodePrefab/BossMarker/HpBar/HpFill",
    "/ui/OperationsAdminUI/ScreenRoot/SafeArea/Window/Tab1/Selected",
    "/ui/OperationsAdminUI/ScreenRoot/SafeArea/Window/Tab2/Selected",
    "/ui/OperationsAdminUI/ScreenRoot/SafeArea/Window/Tab3/Selected",
    "/ui/OperationsAdminUI/ScreenRoot/SafeArea/Window/Tab4/Selected",
    "/ui/OperationsAdminUI/ScreenRoot/SafeArea/Window/Tab5/Selected",
    "/ui/OperationsAdminUI/ScreenRoot/SafeArea/Window/Tab6/Selected",
    "/ui/PartyStatusHudUI/ScreenRoot/BossCard/HPBar",
    "/ui/PartyStatusHudUI/ScreenRoot/BossCard/HPBar/Fill",
    "/ui/PartyStatusHudUI/ScreenRoot/BossSkillTooltip/Divider",
    "/ui/PartyStatusHudUI/ScreenRoot/PlayerPartyRoot/Member1/HPBar",
    "/ui/PartyStatusHudUI/ScreenRoot/PlayerPartyRoot/Member1/HPBar/Fill",
    "/ui/PartyStatusHudUI/ScreenRoot/PlayerPartyRoot/Member2/HPBar",
    "/ui/PartyStatusHudUI/ScreenRoot/PlayerPartyRoot/Member2/HPBar/Fill",
    "/ui/PartyStatusHudUI/ScreenRoot/PlayerPartyRoot/Member3/HPBar",
    "/ui/PartyStatusHudUI/ScreenRoot/PlayerPartyRoot/Member3/HPBar/Fill",
    "/ui/PartyStatusHudUI/ScreenRoot/RivalPartyRoot/Member1/HPBar/Fill",
    "/ui/PartyStatusHudUI/ScreenRoot/RivalPartyRoot/Member2/HPBar/Fill",
    "/ui/PartyStatusHudUI/ScreenRoot/RivalPartyRoot/Member3/HPBar/Fill",
    "/ui/PopupGroup/PopupBack/PopupPanel/deco_line",
    "/ui/QuestAchievementUI/ScreenRoot/SafeArea/Window/AchievementTab/Selected",
    "/ui/QuestAchievementUI/ScreenRoot/SafeArea/Window/QuestTab/Selected",
    "/ui/SkillChoiceUI/ScreenRoot/Window/GrowthStats/Radar/Grid1_0",
    "/ui/SkillChoiceUI/ScreenRoot/Window/GrowthStats/Radar/Grid1_1",
    "/ui/SkillChoiceUI/ScreenRoot/Window/GrowthStats/Radar/Grid1_2",
    "/ui/SkillChoiceUI/ScreenRoot/Window/GrowthStats/Radar/Grid1_3",
    "/ui/SkillChoiceUI/ScreenRoot/Window/GrowthStats/Radar/Grid1_4",
    "/ui/SkillChoiceUI/ScreenRoot/Window/GrowthStats/Radar/Grid1_5",
    "/ui/SkillChoiceUI/ScreenRoot/Window/GrowthStats/Radar/Grid2_0",
    "/ui/SkillChoiceUI/ScreenRoot/Window/GrowthStats/Radar/Grid2_1",
    "/ui/SkillChoiceUI/ScreenRoot/Window/GrowthStats/Radar/Grid2_2",
    "/ui/SkillChoiceUI/ScreenRoot/Window/GrowthStats/Radar/Grid2_3",
    "/ui/SkillChoiceUI/ScreenRoot/Window/GrowthStats/Radar/Grid2_4",
    "/ui/SkillChoiceUI/ScreenRoot/Window/GrowthStats/Radar/Grid2_5",
    "/ui/SkillChoiceUI/ScreenRoot/Window/GrowthStats/Radar/Grid3_0",
    "/ui/SkillChoiceUI/ScreenRoot/Window/GrowthStats/Radar/Grid3_1",
    "/ui/SkillChoiceUI/ScreenRoot/Window/GrowthStats/Radar/Grid3_2",
    "/ui/SkillChoiceUI/ScreenRoot/Window/GrowthStats/Radar/Grid3_3",
    "/ui/SkillChoiceUI/ScreenRoot/Window/GrowthStats/Radar/Grid3_4",
    "/ui/SkillChoiceUI/ScreenRoot/Window/GrowthStats/Radar/Grid3_5",
    "/ui/SkillMasteryUI/Window/RowContainer/Row1/ExpBarBg",
    "/ui/SkillMasteryUI/Window/RowContainer/Row1/ExpBarBg/ExpBarFill",
    "/ui/SkillMasteryUI/Window/RowContainer/Row2/ExpBarBg",
    "/ui/SkillMasteryUI/Window/RowContainer/Row2/ExpBarBg/ExpBarFill",
    "/ui/SkillMasteryUI/Window/RowContainer/Row3/ExpBarBg",
    "/ui/SkillMasteryUI/Window/RowContainer/Row3/ExpBarBg/ExpBarFill",
    "/ui/SkillMasteryUI/Window/RowContainer/Row4/ExpBarBg",
    "/ui/SkillMasteryUI/Window/RowContainer/Row4/ExpBarBg/ExpBarFill",
    "/ui/SkillMasteryUI/Window/RowContainer/Row5/ExpBarBg",
    "/ui/SkillMasteryUI/Window/RowContainer/Row5/ExpBarBg/ExpBarFill",
}
-- Tooltip/panel dividers keep the tapered de-blue-divider art; only tab/selection indicators are flat.
local tapered = "6a379e281f664c8992b6cac142b2e798"
local keptDividers = {
    "/ui/CharacterDetailUI/ScreenRoot/PersonalityTooltip/Divider",
    "/ui/ExpeditionMaintenanceUI/ScreenRoot/SkillTooltip/Divider",
    "/ui/FacilityManagementUI/ScreenRoot/Window/Clinic/Slot1/ThemeDivider",
    "/ui/FacilityManagementUI/ScreenRoot/Window/Clinic/Slot2/ThemeDivider",
    "/ui/FacilityManagementUI/ScreenRoot/Window/Clinic/Slot3/ThemeDivider",
    "/ui/FacilityManagementUI/ScreenRoot/Window/Clinic/Slot4/ThemeDivider",
    "/ui/FacilityManagementUI/ScreenRoot/Window/Clinic/Slot5/ThemeDivider",
    "/ui/FacilityManagementUI/ScreenRoot/Window/ScoutFocusPanel/ThemeDivider",
    "/ui/HeadquartersUI/ScreenRoot/Window/CrystalTooltip/Accent",
    "/ui/LeagueMatchSettlementUI/ScreenRoot/Window/PlayerSummary/BreakdownPanel/Divider",
    "/ui/ShopUI/ScreenRoot/Window/HeaderBar/CrystalTooltip/Accent",
}
local failures = 0
for _, path in ipairs(paths) do
    local e = _EntityService:GetEntityByPath(path)
    local ok = isvalid(e) and e.SpriteGUIRendererComponent ~= nil
        and e.SpriteGUIRendererComponent.ImageRUID.DataId == ruid
        and e.SpriteGUIRendererComponent.PreserveSprite == PreserveSpriteType.None
    if not ok then failures = failures + 1; log_error("SOLID_STRIP_MISSING " .. path) end
end
for _, path in ipairs(keptDividers) do
    local e = _EntityService:GetEntityByPath(path)
    if not (isvalid(e) and e.SpriteGUIRendererComponent.ImageRUID.DataId == tapered) then
        failures = failures + 1; log_error("TAPERED_DIVIDER_CHANGED " .. path)
    end
end
log("SOLID_STRIPS_ALL_DONE checks=" .. tostring(#paths + #keptDividers) .. " failures=" .. tostring(failures))
