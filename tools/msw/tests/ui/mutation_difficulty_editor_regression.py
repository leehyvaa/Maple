"""Mutation difficulty editor request ownership and modal UI regressions.

Executes the authored dispatch/editor/session bodies through the shared Lua54
harness. The UI asset checks read MutationDifficultyEditUI through UIBuilder,
never by parsing the .ui JSON directly.
"""

import json
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools" / "msw"))

from mlua_test_harness import create_harness  # noqa: E402
from ui_request_ownership_regression import load_authored_handler


class MutationDifficultyEditorRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.view = self.h.load_class(
            "ExpeditionDispatchUILogic",
            {
                "ApplyMutationConfigs",
                "GetMutationConfig",
                "SaveMutationConfig",
                "OpenDifficultyEdit",
                "OnUpdate",
                "Close",
            },
        )
        self.lifecycle = self.h.load_class(
            "ExpeditionDispatchLifecycleSupportLogic",
            {
                "Install",
                "GetContext",
                "SupportResetSession",
                "SupportOnEndPlay",
                "ApplyDispatchRequestResult",
                "SupportApplyMutationConfigResult",
                "SupportResolveDispatchPayload",
                "SupportApplyDispatchOutcome",
                "SupportApplyEmergencyBranch",
                "SupportApplyEmergencyAbandon",
                "SupportApplyEmergencyClaim",
                "SupportApplyDispatchFailure",
                "SupportApplyDispatchSuccess",
                "SupportApplySetSquadSuccess",
            },
        )
        self.h.load_class("ExpeditionDispatchRequestRecoveryLogic")
        self.h.load_class("UIRequestWaitLogic")
        load_authored_handler(self.h,"ExpeditionDispatchRequestRecoveryLogic","OnWriteConfirmed")
        self.session = self.h.load_class("UIScreenRequestSessionLogic")
        self.editor = self.h.load_class(
            "MutationDifficultyEditUILogic", {"Close", "UnwireEvents", "OnEndPlay"}
        )
        self.h.load_class("UIScreenStateLogic", {"UnbindAll"})
        self.h.load_class("UIScreenDismissCatalogLogic", {"GetEntries"})
        self.h.load_class(
            "MutationDifficultyPolicyLogic",
            {"ResolveThemeKey", "NormalizeConfig", "NormalizeConfigMap", "GetDefaultConfig"},
        )
        self.lua.execute(
            """
            _test_rpc_calls=0
            _test_read_calls=0
            _test_metadata_calls=0
            _UIRequestWaitLogic:RegisterPolicyPort({enabled=function()return true end})
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function()_test_metadata_calls=_test_metadata_calls+1 end}
            _test_refresh_calls=0
            _test_disconnects=0
            _test_action_id=''
            _test_payload=nil
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            _ExpeditionDispatchBackgroundSupportLogic={RestoreDungeonSelectionBackground=function()end,RestoreDefaultBackground=function()end}
            _UIScreenStateLogic.Navigate=function()end
            _UtilLogic.NewGuid=function() return 'guid' end
            _GameRequestBridgeExplorationLogic={RequestSetMutationConfig=function(_,bridge,theme,raw,actionId)
                _test_rpc_calls=_test_rpc_calls+1
                _test_action_id=actionId
                _test_theme=theme
                _test_raw=raw
            end}
            _UIPresentationEventBusLogic={DecodeObject=function(_,raw,operation)
                return copy(_test_payload)
            end}
            _ExpeditionDispatchRosterViewSupportLogic={ApplyPresetResult=function()end}
            local view=_ExpeditionDispatchUILogic
            view._T.dispatchSession=_UIScreenRequestSessionLogic:Begin()
            view._T.dispatchReadId=''
            view._T.dispatchReadScope='DISPATCH_OVERVIEW'
            view._T.pendingMutationTheme=''
            view.SessionActive=true
            view.RequestPhase='IDLE'
            view.CurrentStep='DUNGEON'
            view.MutationConfigs={schemaVersion=1,FOREST={schemaVersion=1,monsterTier='UPPER',
                supplyShortage=false,trapOverload=false,recoveryReduction=false,
                physicalDef=0,magicRes=0,monsterAtk=0,rivalBuff=false}}
            view.Snapshot={mutationConfigs=copy(view.MutationConfigs)}
            view.SelectedDungeon={dungeonId='DUN_MUT_FOREST',grade='MUTATION'}
            view.StatusText={Text=''}
            view.ScreenRoot={Enable=true}
            view.ManualEmergencyConfirmRoot={Enable=false}
            view.ConfirmMembersEntity={ButtonComponent={Enable=true}}
            view.EditDifficultyButton={Entity={Enable=true}}
            view.AvatarRevealTimerId=0
            view.DetailAvatarTimerId=0
            view.MemberCellBindings={}
            view.MemberCellIndexes={}
            view.Handlers=nil
            view.RosterAvatarsReady=true
            view.GetBridge=function() return {} end
            view.RefreshDungeonSelection=function(self) _test_refresh_calls=_test_refresh_calls+1 end
            view.CancelMemberCascade=function() end
            _MutationDifficultyEditUILogic.ScreenRoot={Enable=false}
            _MutationDifficultyEditUILogic.CurrentConfig=nil
            _MutationDifficultyEditUILogic.CurrentDungeonId=''
            _MutationDifficultyEditUILogic.OnApplyCallback=nil
            _MutationDifficultyEditUILogic.Handlers={}
            local context={ StatusText=view.StatusText,
                GetCurrentStep=function()return view.CurrentStep end,
                RequestDispatchSnapshot=function()_test_read_calls=_test_read_calls+1 end,
                GetTemp=function() return view._T end,
                GetSessionActive=function() return view.SessionActive end,
                SetSessionActive=function(value) view.SessionActive=value end,
                GetRequestPhase=function() return view.RequestPhase end,
                SetRequestPhase=function(value) view.RequestPhase=value end,
                GetSnapshot=function() return view.Snapshot end,
                SetSnapshot=function(value) view.Snapshot=value end,
                GetMutationConfigs=function() return view.MutationConfigs end,
                GetSelectedGrade=function() return view.SelectedGrade end,
                SetSelectedGrade=function(value) view.SelectedGrade=value end,
                GetSelectedMemberIds=function() return view.SelectedMemberIds end,
                GetDispatchPurpose=function() return view.DispatchPurpose end,
                SetDispatchPurpose=function(value) view.DispatchPurpose=value end,
                GetPendingManualEmergencyRunId=function() return view.PendingManualEmergencyRunId end,
                GetConfirmMembersEntity=function() return view.ConfirmMembersEntity end,
                GetSelectedDetailCharacterId=function() return view.SelectedDetailCharacterId end,
                GetSelectedSquadId=function() return view.SelectedSquadId end,
                GetAutomaticExploration=function() return view.AutomaticExploration end,
                SetPendingManualEmergencyRunId=function(value) view.PendingManualEmergencyRunId=value end,
                GetRosterAvatarsReady=function() return view.RosterAvatarsReady end,
                SetRosterAvatarsReady=function(value) view.RosterAvatarsReady=value end,
                GetAvatarRevealTimerId=function() return view.AvatarRevealTimerId end,
                SetAvatarRevealTimerId=function(value) view.AvatarRevealTimerId=value end,
                GetDetailAvatarTimerId=function() return view.DetailAvatarTimerId end,
                SetDetailAvatarTimerId=function(value) view.DetailAvatarTimerId=value end,
                GetHandles=function() return view.Handlers end,
                SetHandles=function(value) view.Handlers=value end,
                GetMemberCellBindings=function() return view.MemberCellBindings end,
                SetMemberCellBindings=function(value) view.MemberCellBindings=value end,
                SetMemberCellIndexes=function(value) view.MemberCellIndexes=value end,
                GetBridge=function() return view:GetBridge() end,
                ManualEmergencyConfirmRoot=view.ManualEmergencyConfirmRoot or {Enable=false},
                RefreshDungeonSelection=function() view:RefreshDungeonSelection() end,
                ApplyMutationConfigs=function(configs) view:ApplyMutationConfigs(configs) end,
                CancelMemberCascade=function() view:CancelMemberCascade() end,
                LoadCatalog=function() return true end,
                SetStep=function(step) view.CurrentStep=step end,
                SelectGrade=function() end, SelectEntryStep=function() end,
                StartAuto=function() end, StartManual=function() end }
            _ExpeditionDispatchLifecycleSupportLogic:Install('default', context)
            _ExpeditionDispatchRequestRecoveryLogic:Install(context)
            """
        )

    def _event(self, action="SetMutationConfig"):
        return self.lua.table_from({"Action": action})

    def _envelope(self, ok, action_id, code="OK", payload="authoritative"):
        return self.lua.table_from(
            {
                "ok": ok,
                "code": code,
                "clientActionId": action_id,
                "payloadJson": payload,
            }
        )

    def test_save_waits_for_correlated_authoritative_ack(self):
        self.view.SaveMutationConfig(
            self.view, "DUN_MUT_FOREST", self.lua.table_from({"monsterAtk": 2})
        )
        action_id = str(self.lua.globals()._test_action_id)
        self.assertEqual(self.lua.globals()._test_rpc_calls, 1)
        self.assertEqual(self.view.RequestPhase, "COMMAND:MUTATION_CONFIG")
        self.assertEqual(self.view._T.dispatchSession.operation, "SetMutationConfig")
        self.assertEqual(self.view._T.pendingMutationTheme, "FOREST")
        self.assertFalse(self.view.ConfirmMembersEntity.ButtonComponent.Enable)
        self.assertFalse(self.view.EditDifficultyButton.Entity.Enable)
        self.assertEqual(self.view.MutationConfigs.FOREST.monsterAtk, 0, "must not save optimistically")

        # The ACK map is the authority: FOREST disappears when the server only returns RUINS.
        self.lua.globals()._test_payload = self.lua.table_from(
            {
                "mutationConfigs": self.lua.table_from(
                    {
                        "schemaVersion": 1,
                        "RUINS": self.lua.table_from({"monsterAtk": 3}),
                    }
                )
            }
        )
        self.lifecycle.ApplyDispatchRequestResult(
            self.lifecycle, "default", self._event(), self._envelope(True, action_id)
        )
        self.assertEqual(self.view.RequestPhase, "IDLE")
        self.assertIsNone(self.view.MutationConfigs.FOREST)
        self.assertEqual(self.view.MutationConfigs.RUINS.monsterAtk, 3)
        self.assertIsNone(self.view.Snapshot.mutationConfigs.FOREST)
        self.assertEqual(self.view.Snapshot.mutationConfigs.RUINS.monsterAtk, 3)

        # Duplicate/late ACK is consumed and cannot overwrite the authoritative map again.
        self.lua.globals()._test_payload = self.lua.table_from(
            {"mutationConfigs": self.lua.table_from({"schemaVersion": 1, "FOREST": self.lua.table_from({"monsterAtk": 1})})}
        )
        self.lifecycle.ApplyDispatchRequestResult(
            self.lifecycle, "default", self._event(), self._envelope(True, action_id)
        )
        self.assertIsNone(self.view.MutationConfigs.FOREST)
        self.assertEqual(self.view.MutationConfigs.RUINS.monsterAtk, 3)

    def test_editor_callback_rejects_stale_selection_before_request(self):
        self.lua.execute(
            """
            _test_editor_callback=nil
            _MutationDifficultyEditUILogic.Open=function(_,dungeonId,currentConfig,callback)
                _test_editor_callback=callback
            end
            """
        )
        self.view.OpenDifficultyEdit(self.view)
        self.assertIsNotNone(self.lua.globals()._test_editor_callback)
        self.view.SelectedDungeon = self.lua.table_from(
            {"dungeonId": "DUN_MUT_RUINS", "grade": "MUTATION"}
        )
        self.lua.globals()._test_editor_callback(self.lua.table_from({"monsterAtk": 3}))
        self.assertEqual(self.lua.globals()._test_rpc_calls, 0)
        self.assertEqual(self.view.RequestPhase, "IDLE")

    def test_failure_retains_previous_map_and_timeout_rereads_without_retry(self):
        before = self.view.MutationConfigs.FOREST
        self.view.SaveMutationConfig(
            self.view, "DUN_MUT_FOREST", self.lua.table_from({"monsterAtk": 2})
        )
        action_id = str(self.lua.globals()._test_action_id)
        self.lifecycle.ApplyDispatchRequestResult(
            self.lifecycle,
            "default",
            self._event(),
            self._envelope(False, action_id, code="SAVE_FAILED", payload=""),
        )
        self.assertEqual(self.view.RequestPhase, "IDLE")
        self.assertEqual(self.view.MutationConfigs.FOREST.monsterAtk, before.monsterAtk)
        self.assertEqual("ui.support.domain_unavailable", self.view.StatusText.Text)

        # An uncertain first attempt never becomes a new mutation. Only exact proof permits the final read.
        self.view.SaveMutationConfig(self.view, "DUN_MUT_FOREST", self.lua.table_from({"monsterAtk": 3}))
        self.lua.execute("""
            _UIRequestWaitLogic:Advance(2);_ExpeditionDispatchUILogic:OnUpdate(2)
            _UIRequestWaitLogic:Advance(2)
            _ExpeditionDispatchRequestRecoveryLogic:OnWriteConfirmed({RequestId=_test_action_id,
                RequestOperation='RequestSetMutationConfig',StorageOperation='MUTATION_CONFIG'})
            _UIRequestWaitLogic:Advance(2)
        """)
        self.assertEqual(self.lua.globals()._test_rpc_calls, 1)
        self.assertEqual(self.lua.globals()._test_metadata_calls, 1)
        self.assertEqual(self.lua.globals()._test_read_calls, 1)
        self.assertEqual(self.view.RequestPhase, "IDLE")
        self.assertEqual(self.view.MutationConfigs.FOREST.monsterAtk, before.monsterAtk)

    def test_empty_authoritative_map_replaces_stale_client_themes(self):
        self.view.ApplyMutationConfigs(self.view, self.lua.table_from({"schemaVersion": 1}))
        self.assertEqual(self.view.MutationConfigs.schemaVersion, 1)
        self.assertIsNone(self.view.MutationConfigs.FOREST)

    def test_parent_teardown_closes_editor_and_editor_endplay_unbinds(self):
        editor = self.editor
        # The presentation context is already installed for "default" in setUp.

        def arm_editor():
            editor.ScreenRoot.Enable = True
            editor.CurrentConfig = self.lua.table_from({"monsterAtk": 2})
            editor.CurrentDungeonId = "DUN_MUT_FOREST"
            editor.OnApplyCallback = self.lua.eval("function() end")

        arm_editor()
        self.lifecycle.SupportResetSession(self.lifecycle, "default")
        self.assertFalse(editor.ScreenRoot.Enable)
        self.assertIsNone(editor.CurrentConfig)
        self.assertIsNone(editor.OnApplyCallback)

        arm_editor()
        self.view.SessionActive = True
        self.view.Close(self.view)
        self.assertFalse(editor.ScreenRoot.Enable)
        self.assertIsNone(editor.CurrentConfig)

        arm_editor()
        self.view.Handlers = None
        self.lifecycle.SupportOnEndPlay(self.lifecycle, "default")
        self.assertFalse(editor.ScreenRoot.Enable)

        # The editor itself releases BindClick connections when its Logic ends.
        self.lua.execute(
            """
            local entity={DisconnectEvent=function(self,event,connection) _test_disconnects=_test_disconnects+1 end}
            _MutationDifficultyEditUILogic.ScreenRoot={Enable=true}
            _MutationDifficultyEditUILogic.CurrentConfig={monsterAtk=2}
            _MutationDifficultyEditUILogic.OnApplyCallback=function()end
            _MutationDifficultyEditUILogic.Handlers={__clickBindings={{entity=entity,connection={}}}}
            """
        )
        editor.OnEndPlay(editor)
        self.assertEqual(self.lua.globals()._test_disconnects, 1)
        self.assertFalse(editor.ScreenRoot.Enable)
        self.assertIsNone(editor.Handlers.__clickBindings)

    def test_dismiss_catalog_and_builder_asset_are_modal(self):
        self.lua.execute(
            """
            mutationDismiss=nil
            for _,entry in ipairs(_UIScreenDismissCatalogLogic:GetEntries()) do
                if entry.owner=='/ui/MutationDifficultyEditUI/ScreenRoot' then mutationDismiss=entry break end
            end
            assert(mutationDismiss~=nil)
            assert(mutationDismiss.target=='/ui/MutationDifficultyEditUI/ScreenRoot/Window/CancelButton')
            assert(mutationDismiss.dim=='/ui/MutationDifficultyEditUI/ScreenRoot/Dimmer')
            """
        )

        node_script = r"""
const path=require('path');
const root=process.cwd();
let skillRoot=path.join(root,'.agents/skills');
if(!require('fs').existsSync(skillRoot)) {
  const common=require('node:child_process').execFileSync('git',['rev-parse','--git-common-dir'],{encoding:'utf8'}).trim();
  skillRoot=path.join(path.dirname(path.resolve(root,common)),'.agents/skills');
}
const {UIBuilder}=require(path.join(skillRoot,'msw-ui-system/scripts/msw_ui_builder.cjs'));
const b=UIBuilder.read(path.join(root,'ui','MutationDifficultyEditUI.ui'));
const S='MOD.Core.SpriteGUIRendererComponent', B='MOD.Core.ButtonComponent';
const result={
  screenEnable:b.find('ScreenRoot').jsonString.enable,
  dimmerRaycast:b.getComponent('ScreenRoot/Dimmer',S)?.RaycastTarget,
  windowRaycast:b.getComponent('ScreenRoot/Window',S)?.RaycastTarget,
  dimmerButton:!!b.getComponent('ScreenRoot/Dimmer',B),
  windowButton:!!b.getComponent('ScreenRoot/Window',B)
};
console.log('MUTATION_UI_RESULT='+JSON.stringify(result));
"""
        proc = subprocess.run(
            ["node", "-e", node_script], cwd=ROOT, capture_output=True, text=True, check=True
        )
        marker = next(
            line for line in proc.stdout.splitlines() if line.startswith("MUTATION_UI_RESULT=")
        )
        result = json.loads(marker.split("=", 1)[1])
        self.assertFalse(result["screenEnable"])
        self.assertTrue(result["dimmerRaycast"])
        self.assertTrue(result["windowRaycast"])
        self.assertTrue(result["dimmerButton"])
        self.assertTrue(result["windowButton"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
