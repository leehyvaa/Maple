"""Headquarters member detail can change an unlocked unique skill.

The catalog and SkillLoadoutUILogic methods are the authored implementation.
UI widgets, navigation, and the request bridge are explicit test ports.
"""
import csv
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class UniqueSkillEditParentRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class("UIRequestWaitLogic")
        self.h.load_class("UniqueSkillEvolutionCatalogLogic")
        source = (ROOT / "RootDesk/MyDesk/Skill/UI/SkillLoadoutUILogic.mlua").read_text(encoding="utf-8-sig")
        self.h.load_class("SkillLoadoutUILogic", {
            "Find", "Bind", "OnBeginPlay", "OpenRoute", "Reload", "AcceptSnapshot", "ClearDisplayedCharacter",
            "BuildCandidates", "HasActiveJob", "Status", "SelectSlot", "SelectStone",
            "TurnPage", "IsHeadquartersSkillEditParent", "CanChange", "MasteryRefundConfirmation", "Apply", "Close",
            "OnUpdate", "OnEndPlay", "DispatchPendingRequest", "RetryPendingRequest",
            "TrackPendingWait", "ScheduleIntentProof", "FinishIntent",
            "SkillIconRuid", "RenderSkillIcon", "RenderCard", "CardText", "RenderCompare"})
        self.h.load_class("SkillRulePresentationLogic", {"PreviewMasteryRefundStones",
            "MasteryRefundPolicyText", "MasteryRefundAmountText", "ProjectedSkillId", "SameProjectedSkill", "SameProjectedSkillAtLevels"})
        render = re.search(r"method void Render\(\)\n(.*?)\n\tend", source, re.S).group(1)
        render = re.sub(r"(\w+)\s*\.\.=\s*", r"\1 = \1 .. ", render)
        self.lua.globals()._SkillLoadoutUILogic.Render = self.lua.eval("function(self)\n" + render + "\nend")
        result = re.search(r"handler OnResult\(UIPresentationEvent event\)\n(.*?)\n\tend", source, re.S).group(1)
        self.lua.globals()._SkillLoadoutUILogic.OnResult = self.lua.eval(
            "function(self, event)\n" + result + "\nend")
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/UniqueSkillEvolutionData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        dataset = self.lua.table_from({"GetRowCount": lambda _: len(rows),
                                      "GetCell": lambda _, index, key: rows[index - 1][key]})
        previous = self.lua.globals()._DataService.GetTable
        self.lua.globals()._DataService = self.lua.table_from({"GetTable": lambda owner, name: dataset if name == "UniqueSkillEvolutionData" else previous(owner, name)})
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/LocaleCharacterData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            copy = {row["Key"]: row["ko"] for row in csv.DictReader(stream)}
        self.lua.globals()._PresentationCopyCatalogLogic = self.lua.table_from({
            "Text": lambda _, key: copy[key]})
        self.lua.execute(r"""
            assert(_UniqueSkillEvolutionCatalogLogic:EnsureLoaded())
            _PresentationCopyCatalogLogic.FormatLegacy = function(_, text, args)
                local index = 0
                return (string.gsub(text, "%%s", function() index = index + 1 return tostring(args[index]) end))
            end
            view = _SkillLoadoutUILogic
            _SkillLoadoutViewStateLogic = {SetOpen=function() end}
            _UIScreenRequestSessionLogic={GetOperationsPolicy=function() return {UI_REQUEST_TIMEOUT_SECONDS=12} end}
            uniqueCalls, fifthCalls, stoneCalls, loadCalls = {}, {}, {}, 0
            function Color(r, g, b, a) return {r=r, g=g, b=b, a=a} end
            widgets = {}
            function view:Find(path)
                if widgets[path] == nil then
                    widgets[path] = {Enable=true, TextGUIRendererComponent={Text=""},
                        SpriteGUIRendererComponent={}, ButtonComponent={Enable=false},
                        GetChildByName=function() return nil end}
                end
                return widgets[path]
            end
            view.Root = {Enable=false}
            view.PendingId = ""
            view.Handlers = {}
            snapshot = {characterDataVersion=4, pendingJobs={},
                inventory={stackables={stone=2}, dataVersion=9},
                skillRules={skillStoneOptions={{skillId="skill_stone_demo", itemId="stone"}}},
                character={characterId="fixture-character", uniqueSkillId="unique_v2_vitality",
                    uniqueSkillLevel=3, promotion=2, runLockId="", retired=false,
                    uniqueSkillsByStage={stage1="unique_v2_vitality_s1",stage2="unique_v2_frost_s2",stage3="unique_v2_shadow_s3"},
                    equippedUniqueSkillId="unique_v2_vitality_s1"},
                activeRun={run={memberIds={"fixture-character"}}}}
            _UIScreenStateLogic = {CurrentScreen="MEMBER_DETAIL"}
            _PlacementCombatPresenterLogic = {Preparing=true, StartPending=false}
            _UIPresentationEventBusLogic = {
                DecodeObject=function(_, raw, kind)
                    if kind == "OPEN_CHARACTER_SKILLS" then
                        if _UIScreenStateLogic.CurrentScreen == "NODE" then return {unitIndex=1} end
                        return {characterId="fixture-character"}
                    end
                    if kind == "SKILL_LOADOUT" then return snapshot end
                end,
                DecodePresentationEnvelope=function()
                    return {ok=true, clientActionId=view.PendingId, payloadJson="{}", code="OK"}
                end}
            _ExpeditionMaintenanceRosterPolicyLogic = {
                FindCharacter=function(_, snap, id)
                    if snap.character ~= nil and snap.character.characterId == id then return snap.character end
                    return nil
                end,
                BuildCharacterSkillEntries=function()
                    local entries = {}
                    for index = 1, 5 do
                        entries[index] = {isUnique=false, locked=false, name="slot" .. tostring(index), detail="detail"}
                    end
                    entries[6] = {isUnique=true, locked=false, name="unique", detail="unique", level=1}
                    return entries
                end,
                FindProjectedSkillRule=function() return {skillId="skill_stone_demo"} end}
            _PresentationAssetCatalogLogic = {GetSkillDisplayName=function(_, id) return id end,
                GetSkillVisual=function() return nil end, GetRuid=function(_, key) return key end}
            _HubThemeLogic = {DungeonContext=false}
            DataRef = DataRef or function(value) return value end
            ImageType = ImageType or {Sliced=1}
            _SkillDescriptionPresenterLogic = {BuildDescription=function() return "desc" end}
            _SkillStoneIconPresentationLogic = {Clear=function() end, Apply=function() end}
            bridge = {RequestLoadCached=function(_, id, force) loadCalls = loadCalls + 1 end}
            _UserService = {}
            _UserService.LocalPlayer = {GetComponent=function(_, name)
                if name == "script.GameRequestBridgeComponent" then return bridge end
            end}
            _GameRequestBridgeCharacterLogic = {
                RequestEquipFifthSlotUniqueSkill=function(_, target, characterId, skillId, version, actionId)
                    table.insert(fifthCalls, {characterId=characterId, skillId=skillId, version=version, actionId=actionId})
                end,
                RequestEquipUniqueSkill=function(_, target, characterId, skillId, version, actionId)
                    table.insert(uniqueCalls, {characterId=characterId, skillId=skillId, version=version, actionId=actionId})
                end,
                RequestUseSkillStone=function(_, target, characterId, skillId, slot, version, characterVersion, actionId)
                    assert(characterVersion==snapshot.characterDataVersion and type(actionId)=='string')
                    table.insert(stoneCalls, {characterId=characterId, skillId=skillId, slot=slot, version=version, characterVersion=characterVersion, actionId=actionId})
                end}
            _ExpeditionMaintenanceUILogic={TrackChildSkillMutation=function() end}
            function openAndLoad(screen)
                view:Close()
                view.PendingId = ""
                snapshot.character.runLockId = ""
                snapshot.character.retired = false
                snapshot.pendingJobs = {}
                _UIScreenStateLogic.CurrentScreen = screen
                view:OpenRoute("{}")
                assert(view.ParentScreen == screen and view.PendingId ~= "" and #uniqueCalls == 0)
                view:Apply()
                assert(#uniqueCalls == 0 and #stoneCalls == 0)
                view:OnResult({Topic="REQUEST_RESULT", Action="Load", PayloadJson="{}"})
                assert(view.PendingId == "" and view.CharacterId == "fixture-character")
            end
            function selectUnique(skillId)
                view:SelectSlot(6)
                local index = nil
                for position, candidate in ipairs(view.Candidates) do
                    if candidate.rule.skillId == skillId then index = position end
                end
                assert(index ~= nil and index <= 4)
                view:SelectStone(index)
                view:Render()
            end
        """)

    def test_member_detail_apply_sends_one_versioned_unique_request(self):
        self.lua.execute(r"""
            openAndLoad("MEMBER_DETAIL")
            selectUnique("unique_v2_vitality_s1")
            assert(_UniqueSkillEvolutionCatalogLogic:ValidateSelection(view.Character, view.SelectedSkillId, false) == "OK")
            assert(view:CanChange())
            assert(widgets.Apply.ButtonComponent.Enable)
            view:Apply()
            assert(view.Confirming and #uniqueCalls == 0)
            view:Apply()
            assert(#uniqueCalls == 1)
            assert(uniqueCalls[1].characterId == "fixture-character")
            assert(uniqueCalls[1].skillId == "unique_v2_vitality_s1")
            assert(uniqueCalls[1].version == 4)
            assert(string.find(uniqueCalls[1].actionId, "skill-loadout-change-", 1, true) == 1)
            view:Apply()
            assert(#uniqueCalls == 1)
        """)

    def test_missing_member_snapshot_clears_old_skills_and_confirmation(self):
        self.lua.execute(r"""
            openAndLoad("MEMBER_DETAIL")
            view:SelectSlot(1); view:SelectStone(1); view:Apply()
            assert(view.Confirming and view.Character~=nil and view:CanChange())
            snapshot.character=nil
            view.PendingId="owned-member-refresh"; view.PendingOperation="Load"
            view:OnResult({Topic="REQUEST_RESULT",Action="Load",PayloadJson="{}"})
            assert(view.Character==nil and view.Snapshot==nil and #view.Entries==0 and #view.Candidates==0)
            assert(view.SelectedSkillId=="" and not view.Confirming and not view:CanChange())
            assert(not view:Find("Apply").ButtonComponent.Enable)
            view.PendingId="owned-change-after-release"; view.PendingOperation="UseSkillStone"
            view:OnResult({Topic="REQUEST_RESULT",Action="UseSkillStone",PayloadJson="{}"})
            assert(view:Find("Status").TextGUIRendererComponent.Text==
                _PresentationCopyCatalogLogic:Text("ui.skillchoice.loadout.character_missing"))
            _UIPresentationEventBusLogic.DecodeObject=function() return nil end
            assert(not view:AcceptSnapshot("broken-payload"))
            assert(view.Character==nil and #view.Entries==0 and not view:Find("Apply").ButtonComponent.Enable)
        """)

    def test_version_conflict_disables_apply_while_reloading(self):
        self.lua.execute(r"""
            openAndLoad("MEMBER_DETAIL")
            view:SelectSlot(1); view:SelectStone(1); view:Apply(); view:Apply()
            assert(#stoneCalls==1)
            _UIPresentationEventBusLogic.DecodePresentationEnvelope=function()
                return {ok=false,code="VERSION_CONFLICT",clientActionId=view.PendingId}
            end
            view:OnResult({Topic="REQUEST_RESULT",Action="UseSkillStone",PayloadJson="{}"})
            assert(view.PendingId~="" and view.PendingOperation=="Load")
            assert(not view:Find("Apply").ButtonComponent.Enable)
            view:Apply(); assert(#stoneCalls==1)
        """)

    def test_management_allows_and_node_blocks_unique_change(self):
        self.lua.execute(r"""
            openAndLoad("MANAGEMENT")
            selectUnique("unique_v2_vitality_s1")
            assert(view:CanChange() and widgets.Apply.ButtonComponent.Enable)
            openAndLoad("NODE")
            selectUnique("unique_v2_vitality_s1")
            assert(not view:CanChange() and not widgets.Apply.ButtonComponent.Enable)
            assert(string.find(widgets.Detail.TextGUIRendererComponent.Text, "본부 정비에서", 1, true) ~= nil)
            view:Apply()
            assert(#uniqueCalls == 0)
        """)

    def test_activity_locks_and_unapproved_selection_stay_blocked(self):
        self.lua.execute(r"""
            openAndLoad("MEMBER_DETAIL")
            selectUnique("unique_v2_vitality_s1")
            snapshot.character.runLockId = "run-1"
            view:Render()
            assert(not view:CanChange())
            snapshot.character.runLockId = ""
            snapshot.character.retired = true
            view:Render()
            assert(not view:CanChange())
            snapshot.character.retired = false
            snapshot.pendingJobs = {{characterId="fixture-character", state="RUNNING"}}
            view:Render()
            assert(view:HasActiveJob() and not view:CanChange())
            snapshot.pendingJobs = {}
            view.Entries[6].locked = true
            view:Render()
            assert(not view:CanChange())
            view.Entries[6].locked = false
            view.SelectedSkillId = "unique_v2_vitality_s5"
            view:Render()
            assert(_UniqueSkillEvolutionCatalogLogic:ValidateSelection(view.Character, view.SelectedSkillId, false) ~= "OK")
            assert(not view:CanChange())
            view:Apply()
            assert(#uniqueCalls == 0)
        """)

    def test_general_slot_keeps_the_skill_stone_request(self):
        self.lua.execute(r"""
            openAndLoad("MEMBER_DETAIL")
            view:SelectSlot(1)
            view:SelectStone(1)
            view:Render()
            assert(view:CanChange() and view.SelectedSkillId == "skill_stone_demo")
            view:Apply()
            view:Apply()
            assert(#stoneCalls == 1 and #uniqueCalls == 0)
            assert(stoneCalls[1].slot == "slot1" and stoneCalls[1].version == 9)
            assert(stoneCalls[1].skillId == "skill_stone_demo")
        """)

    def test_fifth_slot_renders_mixed_candidates_and_free_unique_reset_confirmation(self):
        self.lua.execute(r"""
            openAndLoad("MEMBER_DETAIL")
            snapshot.character.promotion=4 snapshot.character.uniqueSkillLevel=5
            snapshot.character.uniqueSkillsByStage.stage4='unique_v2_gravity_s4'
            snapshot.character.uniqueSkillsByStage.stage5='unique_v2_resonance_s5'
            view:SelectSlot(5)
            assert(#view.Candidates==6)
            assert(view.Candidates[5].rule.skillId=='unique_v2_resonance_s5')
            assert(view.Candidates[6].rule.skillId=='skill_stone_demo')
            assert(string.find(widgets.StoneHeading.TextGUIRendererComponent.Text,'고유 스킬',1,true))
            view:TurnPage(1) view:SelectStone(1)
            assert(view.SelectedSkillId=='unique_v2_resonance_s5' and view:CanChange())
            view:Apply()
            assert(string.find(widgets.Status.TextGUIRendererComponent.Text,'숙련의 돌',1,true))
            assert(string.find(widgets.Detail.TextGUIRendererComponent.Text,'Lv1/EXP 0',1,true))
            assert(string.find(widgets.Apply.TextGUIRendererComponent.Text,'스킬석')==nil)
            view:Apply()
            assert(#fifthCalls==1 and fifthCalls[1].skillId=='unique_v2_resonance_s5' and fifthCalls[1].version==4)
            assert(#stoneCalls==0 and #uniqueCalls==0)
        """)

    def test_late_or_foreign_response_does_not_replace_the_current_selection(self):
        self.lua.execute(r"""
            openAndLoad("MEMBER_DETAIL")
            selectUnique("unique_v2_vitality_s1")
            local selected, characterId = view.SelectedSkillId, view.CharacterId
            view.PendingId = "skill-loadout-load-old"
            _UIPresentationEventBusLogic.DecodePresentationEnvelope = function()
                return {ok=true, clientActionId="someone-else", payloadJson="{}", code="OK"}
            end
            view:OnResult({Topic="REQUEST_RESULT", Action="Load", PayloadJson="{}"})
            assert(view.SelectedSkillId == selected and view.CharacterId == characterId and view.PendingId == "skill-loadout-load-old")

            view.CharacterId = "other-character"
            view.SelectedSkillId = "keep-current"
            _UIPresentationEventBusLogic.DecodePresentationEnvelope = function()
                return {ok=true, clientActionId=view.PendingId, payloadJson="{}", code="OK"}
            end
            view:OnResult({Topic="REQUEST_RESULT", Action="Load", PayloadJson="{}"})
            assert(view.CharacterId == "other-character" and view.SelectedSkillId == "keep-current")
            assert(view.Character.characterId == "fixture-character")

            view.IsOpen = false
            view.PendingId = "skill-loadout-load-closed"
            view:OnResult({Topic="REQUEST_RESULT", Action="Load", PayloadJson="{}"})
            assert(view.SelectedSkillId == "keep-current" and view.PendingId == "skill-loadout-load-closed")
        """)


if __name__ == "__main__":
    unittest.main()
