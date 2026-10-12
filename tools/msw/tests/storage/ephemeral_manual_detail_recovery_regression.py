"""Authored detail recovery methods; entity, JSON, storage and UI output ports are doubles."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class EphemeralManualDetailRecoveryRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        for name in ('PlayerRunStateClientProjectionSupportLogic', 'MasterDataValueLogic',
                      'ManualExplorationProjectionPolicyLogic', 'CharacterLifecycleCatalogLogic'):
            self.h.load_class(name)
        self.h.load_class('PendingJobSupportLogic', {'SupportCaptureEquipmentReservation'})
        self.h.load_class('PlayerRunStateComponent', {
            'EnsureEphemeralRuntimeState',
            'GetData', 'BuildClientData', 'BuildClientRun', 'PrepareEphemeralRuntime',
            'CheckExplorationEquipmentReservation',
            'PublishEphemeralRuntime', 'CreateEphemeralRuntimeWorkingCopy',
            'ReplaceEphemeralRuntimeData', 'GetAuthoritativeRunData'})
        self.h.load_class('ExplorationBattleReplayPersistenceLogic', {'PrepareEphemeral', 'Load'})
        self.h.load_class('PlayerClientSnapshotProjectorLogic', {
            'BuildManualRunDetailJson', 'BuildManualRunProjectionSignature'})
        self.h.load_class('PlayerDBManagerComponent', {'BuildManualRunDetailJson'})
        self.lua.execute('''
        _SystemTextCatalogLogic={Get=function(self,key) return key end}
        _PresentationCopyCatalogLogic={Text=function(self,key) return key end}
        _UIPresentationEventBusLogic={DecodeObject=function(self,raw) return _HttpService:JSONDecode(raw) end}
        rs=_PlayerRunStateComponent
        owner={Id='detail-recovery-owner',PlayerComponent={ProfileCode='profile'}}
        inventory={GetData=function() return {items={},equippedByCharacter={}} end}
        pending={_T={}}
        function owner:GetComponent(name)
            if name=='script.PlayerRunStateComponent' then return rs end
            if name=='script.PlayerInventoryComponent' then return inventory end
            if name=='script.PendingJobComponent' then return pending end
        end
        rs.Entity=owner
        rs:EnsureEphemeralRuntimeState() -- Hydrated manual reservation view, as on the real login path.
        _PlayerDBManagerComponent.Entity=owner
        full={schemaVersion=1,dataVersion=7,version=4,state='ACTIVE_WAITING_INPUT',ownerProfileCode='profile',
          run={runId='run-1',version=4,state='ACTIVE_WAITING_INPUT',ownerProfileCode='profile',
            squadId='squad-1',memberIds={'c1'},manual={elapsedTicks=1}}}
        draft=rs:PrepareEphemeralRuntime(full,'MANUAL','MANUAL','',1)
        assert(draft.ok)
        rs.PayloadJson=draft.headerJson
        assert(rs:PublishEphemeralRuntime('run-1',draft.token))
        reads=0
        _SharedEndgameStorageLogic={LoadUserJson=function() reads=reads+1;return {ok=false,code='NOT_FOUND'} end}
        ''')

    def detail(self):
        raw = self.lua.eval('_PlayerDBManagerComponent:BuildManualRunDetailJson()')
        return json.loads(raw)['activeRun'] if raw else None

    def stage(self):
        self.lua.execute('''
        data=rs:CreateEphemeralRuntimeWorkingCopy('run-1')
        data.version=5;data.run.version=5;data.run.manual.elapsedTicks=50
        assert(rs:ReplaceEphemeralRuntimeData('run-1',data))
        result={ok=true,mutated=true,replay={schemaVersion=1,winner='PLAYER',endTick=50}}
        assert(_ExplorationBattleReplayPersistenceLogic:PrepareEphemeral(owner,rs,result,'run-1').ok)
        ''')

    def test_timeout_load_detail_selects_current_ram_replay(self):
        self.stage()
        detail = self.detail()
        self.assertEqual(detail['version'], 5)
        self.assertEqual(detail['run']['pendingBattleReplay']['winner'], 'PLAYER')
        self.assertEqual(self.lua.eval('reads'), 0)
        self.h.load_class('ManualExplorationRequestViewPolicyLogic', {
            'RecoverTimeout', 'ProcessLoadOperationLoadSuccess'})
        self.h.load_class('ManualExplorationMapGraphRequestPresenterLogic', {'SupportApplyPlanNavigation'})
        self.lua.globals().detailJson = json.dumps({'activeRun': detail})
        self.lua.execute('''
        policy=_ManualExplorationRequestViewPolicyLogic
        state={requestPhase='COMMAND:START_COMBAT',now=100,requestTimeoutSeconds=10}
        timeout=policy:RecoverTimeout(state)
        assert(timeout.request.kind=='LOAD')
        summary=rs:BuildClientData();summary.run.manual.graph=nil
        load=policy:ProcessLoadOperationLoadSuccess('Load',_HttpService:JSONEncode({activeRun=summary}),state,{})
        assert(load.request.kind=='DETAIL')
        plan=policy:ProcessLoadOperationLoadSuccess('ManualRunDetail',detailJson,state,{})
        actions={};renders=0
        _UIScreenStateLogic={Navigate=function(self,action) table.insert(actions,action) end}
        context={GetRun=function() return state.run end,Render=function() renders=renders+1 end,
            PresentPendingActivityIfNeeded=function() end}
        _ManualExplorationMapGraphRequestPresenterLogic:SupportApplyPlanNavigation(context,plan)
        assert(#actions==1 and actions[1]=='START_MANUAL_REPLAY' and renders==0)
        ''')

    def test_warm_detail_observes_ram_changes_and_missing_records(self):
        self.assertEqual(self.detail()['version'], 4)
        self.stage()
        self.assertEqual(self.detail()['version'], 5)
        self.assertEqual(self.lua.eval('_PlayerClientSnapshotProjectorLogic:BuildManualRunProjectionSignature(owner)'), '')
        self.lua.execute("rs:GetEphemeralRuntimeData('run-1').run.pendingBattle.battleId='mismatch'")
        self.assertIsNone(self.detail())
        self.lua.execute("rs:GetEphemeralRuntimeData('run-1').run.pendingBattle.battleId=result.pendingBattleId;rs._T.ephemeralBattleReplays['run-1']=nil")
        self.assertIsNone(self.detail())
        self.lua.execute("rs._T.ephemeralRuns['run-1']=nil")
        self.assertIsNone(self.detail())

    def test_detail_survives_native_nested_empty_table_rejection(self):
        # Maker JSONEncode throws LEA-3001 UnknownType on an empty table nested in another table (top-level
        # {} is accepted). Measured 2026-10-11: an empty list in the manual projection failed
        # RequestGetManualRunDetail and the account blocked its saves (LOAD_TERMINAL). This fixture run has
        # no party, so moveTargets/partyOrder/matchSummary project as empty tables.
        original = self.lua.globals()._HttpService.JSONEncode
        lua_type = self.lua.globals().type

        def reject_nested_empty(value, depth=0):
            if lua_type(value) != "table":
                return
            entries = list(value.items())
            if depth > 0 and not entries:
                raise ValueError("LEA-3001 LuaTableToJsonType.UnknownType")
            for _, child in entries:
                reject_nested_empty(child, depth + 1)

        def strict(http, value):
            reject_nested_empty(value)
            return original(http, value)

        self.lua.execute("assert(#rs:BuildClientData().run.manual.moveTargets == 0)")
        self.lua.globals()._HttpService.JSONEncode = strict
        detail = self.detail()
        self.assertIsNotNone(detail)
        self.assertEqual(detail['version'], 4)
        self.assertNotIn('moveTargets', detail['run']['manual'])

    def test_legacy_signature_and_detached_replay_remain_compatible(self):
        self.stage()
        first = self.detail()
        first['run']['pendingBattleReplay']['winner'] = 'COPY_MUTATED'
        self.assertEqual(self.detail()['run']['pendingBattleReplay']['winner'], 'PLAYER')
        self.lua.execute('rs.PayloadJson=_HttpService:JSONEncode(full)')
        self.assertEqual(self.lua.eval('_PlayerClientSnapshotProjectorLogic:BuildManualRunProjectionSignature(owner)'), '7:4')
        self.assertEqual(self.detail()['version'], 4)


if __name__ == '__main__':
    unittest.main()
