"""Authored dispatch entry/step contracts; explicit native/UI ports, no storage writes."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class DispatchEntryBoundaryRegression(unittest.TestCase):
    def test_optional_route_payload_does_not_decode_blank_normal_entry(self):
        h = create_harness()
        h.load_class('ExpeditionDispatchUILogic', {'OpenWithPurpose', 'Open'})
        h.load_class('UIPresentationEventBusLogic', {'DecodeObject'})
        h.load_class('UIPresentationBridgeSupportLogic', {'DecodeObject'})
        h.lua.execute('''
            local v=_ExpeditionDispatchUILogic
            local errors,decodes,opened={},0,0
            log_error=function(message)table.insert(errors,message)end
            _HttpService={JSONDecode=function(_,raw)
                decodes=decodes+1
                if raw=='{}' then return {} end
                if raw=='ALLIANCE' then return {purpose='ALLIANCE_WAR',allianceId='A1'} end
                error('invalid JSON')
            end}
            _ExpeditionDispatchBackgroundSupportLogic={RestoreDefaultBackground=function()end}
            _ExpeditionDispatchLifecycleSupportLogic={SupportOpen=function(_,key)
                assert(key=='default');opened=opened+1
            end}
            v.DispatchPurpose='ALLIANCE_WAR';v.DispatchAllianceId='OLD'
            v:OpenWithPurpose('')
            assert(#errors==0 and decodes==0,'blank normal route was decoded as alliance JSON')
            assert(v.DispatchPurpose=='' and v.DispatchAllianceId=='' and opened==1)
            v:OpenWithPurpose(nil)
            assert(#errors==0 and decodes==0 and opened==2)
            v:OpenWithPurpose('{}')
            assert(#errors==0 and decodes==1 and v.DispatchPurpose=='')
            v:OpenWithPurpose('ALLIANCE')
            assert(decodes==2 and v.DispatchPurpose=='ALLIANCE_WAR' and v.DispatchAllianceId=='A1')
            v:OpenWithPurpose('broken')
            assert(#errors==1 and decodes==3,'nonempty malformed payload must still be reported')
            assert(v.DispatchPurpose=='' and v.DispatchAllianceId=='')
            v:OpenWithPurpose('ALLIANCE');v:Open()
            assert(v.DispatchPurpose=='' and v.DispatchAllianceId=='','plain entry retained alliance context')
        ''')

    def test_current_entry_and_active_run_recovery_do_not_need_retired_cards(self):
        h = create_harness()
        h.load_class('ExpeditionDispatchUILogic', {
            'SelectEntryStep', 'SelectSquad', 'GetSquad', 'FindAutoJob', 'GetManualRun',
            'ResolveAutoDisplayState', 'OpenManualForRun',
        })
        h.load_class('ExpeditionDispatchLifecycleSupportLogic', {'Install', 'GetContext', 'SupportRenderSquadOverview'})
        h.lua.execute('''
            local v = _ExpeditionDispatchUILogic
            local routes = {}
            _UIScreenStateLogic = {Navigate=function(self, action, payload) table.insert(routes, action) end}
            _PresentationCopyCatalogLogic = {Text=function(self,key) return key end,
                ContentText=function(self,kind,id,fallback) return fallback end}
            _HttpService = {JSONEncode=function(self,payload) return payload end}
            _UIPresentationEventBusLogic = {Publish=function() end}
            _ExpeditionDispatchBackgroundSupportLogic = {RestoreDefaultBackground=function() end}
            v.ScreenRoot={Enable=true}; v.DetailText={}; v.StatusText={}
            v.SetStep=function(self, step) self.CurrentStep=step end
            local squad={squadId='S1',memberIds={'C1','C2','C3'}}
            v.Snapshot={squads={squad},pendingJobs={},activeSquadId='S1'}
            v:SelectEntryStep()
            assert(v.CurrentStep=='DUNGEON' and v.SelectedSquadId=='S1' and #routes==0)
            assert(not v.ManualOccupied and v.ManualSquadId=='')
            local originalIds=squad.memberIds
            for _, state in ipairs({'ACTIVE_WAITING_INPUT','FINISHED_UNCLAIMED'}) do
                v.SessionActive=true
                v.Snapshot.activeRun={state=state,run={squadId='S1',runId='R1',dungeonId='D1',dungeonName='Dungeon'}}
                v:SelectEntryStep()
                assert(routes[#routes]=='OPEN_MANUAL' and v.ManualOccupied and v.ManualSquadId=='S1')
                assert(not v.SessionActive and not v.ScreenRoot.Enable)
            end
            v.Snapshot.activeRun=nil
            for _, state in ipairs({'CLAIMABLE','DISPATCHED','SETTLEMENT'}) do
                v.Snapshot.pendingJobs={job={jobType='AUTO_EXPLORATION',state=state,
                    snapshot={squadId='S1'},jobId='J1',dungeonId='D1',dungeonName='Dungeon'}}
                v:SelectEntryStep()
                assert(routes[#routes]==(state=='SETTLEMENT' and 'OPEN_AUTO' or 'OPEN_AUTO_CLAIM'))
                assert(v.Snapshot.pendingJobs.job.state==state)
            end
            local support=_ExpeditionDispatchLifecycleSupportLogic
            local context={ DetailText=v.DetailText, StatusText=v.StatusText,
                GetManualRun=function() return v:GetManualRun() end,
                GetSnapshot=function() return v.Snapshot end,
                SetManualOccupied=function(value) v.ManualOccupied=value end,
                SetManualSquadId=function(value) v.ManualSquadId=value end }
            support:Install('default', context)
            support:SupportRenderSquadOverview('default')
            assert(not v.ManualOccupied and v.StatusText.Text=='ui.dispatch.016')
            v.Snapshot.activeRun={state='ACTIVE_WAITING_INPUT',run={runId='R1'}}
            support:SupportRenderSquadOverview('default')
            assert(v.ManualOccupied and v.ManualSquadId=='S1' and v.StatusText.Text=='ui.dispatch.015')
            assert(squad.memberIds==originalIds and #originalIds==3)
            support:SupportRenderSquadOverview('missing')
        ''')

    def test_legacy_history_alias_and_current_steps_preserve_visibility_and_selection(self):
        h = create_harness()
        h.load_class('ExpeditionDispatchUILogic', {'SetStep'})
        h.lua.execute('''
            local v=_ExpeditionDispatchUILogic
            Color=function(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            local captures, refreshed, members, hidden = 0,0,0,0
            _UIScreenHistoryLogic={CaptureCurrent=function() captures=captures+1 end}
            _PresentationCopyCatalogLogic={Text=function(self,key) return key end}
            _ExpeditionDispatchRosterViewSupportLogic={HideMonsterDrops=function() hidden=hidden+1 end}
            local history={Enable=false}
            _EntityService={GetEntityByPath=function() return history end}
            v.DungeonStep={Enable=false,Parent={SpriteGUIRendererComponent={}}}
            v.MembersStep={Enable=false}; v.BackButton={Entity={Enable=true}}
            v.ConfirmMembersEntity={Enable=false,ButtonComponent={}}
            v.EditDifficultyButton={Entity={Enable=true}}
            v.DetailText={Entity={Enable=true}}; v.StepText={}
            v.SelectedDungeon={dungeonId='D1',grade='LOWER'}
            v.SelectedMemberIds={'C1','C2'}
            v.CancelMemberCascade=function() end
            v.CancelPageTurn=function() end
            v.RefreshAutoExploreToggle=function() end
            v.RefreshDungeonSelection=function() refreshed=refreshed+1 end
            v.RenderMemberSelection=function() members=members+1 end
            v:SetStep('SQUADS')
            assert(v.CurrentStep=='DUNGEON' and v.DungeonStep.Enable and not v.MembersStep.Enable)
            assert(v.ConfirmMembersEntity.Enable and v.ConfirmMembersEntity.ButtonComponent.Enable)
            assert(v.StepText.Text=='ui.dispatch.077' and refreshed==1)
            v:SetStep('MEMBERS')
            assert(not v.DungeonStep.Enable and v.MembersStep.Enable and members==1)
            assert(v.StepText.Text=='ui.dispatch.078')
            v:SetStep('LOADING')
            assert(not v.DungeonStep.Enable and not v.MembersStep.Enable and not v.ConfirmMembersEntity.Enable)
            assert(captures==3 and hidden==3 and #v.SelectedMemberIds==2 and v.SelectedDungeon.dungeonId=='D1')
        ''')


    def test_removed_base_screen_cannot_release_current_modal(self):
        h = create_harness()
        h.load_class('UIScreenRegistryLogic', {'ResolvePresentationRootPath'})
        h.load_class('UIScreenStateLogic', {'ShowBase', 'ForceBase'})
        h.load_class('UIScreenCoordinatorLogic', {'RouteImmediate'})
        h.load_class('ExpeditionPresentationSupportLogic', {'SupportSetScreen'})
        h.lua.execute('''
            local state = _UIScreenStateLogic
            state.CurrentLayer = 'MODAL'; state.CurrentScreen = 'DUNGEON_EXPEDITION'
            state.HideModalRoots = function() error('must preserve current modal') end
            state.HideLegacyControls = function() error('must not mutate presentation') end
            state.SetEnabled = function() error('must not toggle any root') end
            local view = {SetCombatPresentation=function() error('must not release combat') end}
            _ExpeditionPresentationViewRegistryLogic = {GetContext=function() return view end}
            _UIScreenHistoryLogic = {BeforeRoute=function() error('must not mutate history') end}
            _UIScreenCoordinatorLogic.ActionHandlers = {SHOW_BASE=function() error('must reject before dispatch') end}
            for _, key in ipairs({'SQUAD', 'RESULT', 'UNREGISTERED', ''}) do
                assert(_UIScreenRegistryLogic:ResolvePresentationRootPath('BASE', key) == '')
                state:ShowBase(key)
                state:ForceBase(key)
                _ExpeditionPresentationSupportLogic:SupportSetScreen('default', key)
                _UIScreenCoordinatorLogic:RouteImmediate('SHOW_BASE', key)
                assert(state.CurrentLayer == 'MODAL' and state.CurrentScreen == 'DUNGEON_EXPEDITION')
            end
            assert(_UIScreenRegistryLogic:ResolvePresentationRootPath('BASE', 'RESULT') == '')
            for _, key in ipairs({'HOME', 'NODE'}) do
                assert(_UIScreenRegistryLogic:ResolvePresentationRootPath('BASE', key) ~= '')
            end
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
