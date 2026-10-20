"""Authored dispatch entry/step contracts; explicit native/UI ports, no storage writes."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class DispatchEntryBoundaryRegression(unittest.TestCase):
    def selection_harness(self):
        h = create_harness()
        h.load_class('ExpeditionDispatchSelectionPolicyLogic')
        h.lua.execute('''
            _PresentationCopyCatalogLogic = {Text=function(_, key) return key end}
            selectionPolicy = _ExpeditionDispatchSelectionPolicyLogic
            selectionSnapshot = {squadRules={regularMemberRequired=3},characters={
                {characterId='C1'},{characterId='C2'},{characterId='C3'},
                {characterId='C4',injury={severity='LIGHT'}}}}
            selectedIds = {'C1','C2','C3'}
        ''')
        return h

    def test_retained_selection_requires_current_eligible_distinct_members(self):
        h = self.selection_harness()
        h.lua.execute('''
            local policy, snapshot = selectionPolicy, selectionSnapshot
            local function view(ids)
                return policy:BuildMemberSelection(snapshot, policy:BuildRosterCharacters(snapshot), ids, 'C1')
            end
            assert(view(selectedIds).confirmEnabled)
            snapshot.characters[1].injury={severity='HEAVY'}
            local dto=view(selectedIds)
            assert(not dto.confirmEnabled,'refreshed heavy injury still authorizes retained draft')
            assert(dto.entries[1].selected and dto.entries[1].state=='ui.dispatch.035',
                'selected badge hides the current lock')
            assert(#selectedIds==3 and selectedIds[1]=='C1','render must preserve selection intent')
            snapshot.characters[1].injury=nil
            snapshot.characters[1].pendingLevelUps={count=1}
            assert(not view(selectedIds).confirmEnabled)
            snapshot.characters[1].pendingLevelUps=nil
            snapshot.lifecycle={jobs={J1={characterId='C1',kind='PROMOTE',state='READY'}}}
            assert(not view(selectedIds).confirmEnabled)
            snapshot.lifecycle=nil
            snapshot.characters[1].runLockId='R1'
            snapshot.activeRun={state='FINISHED_UNCLAIMED',run={runId='R1',memberIds={'C1'}}}
            assert(not view(selectedIds).confirmEnabled)
            snapshot.activeRun.state='CLAIMED'
            assert(view(selectedIds).confirmEnabled,'terminal/orphan run lock must remain non-blocking')
            snapshot.characters[1].retired=true
            assert(not view(selectedIds).confirmEnabled)
            snapshot.characters[1].retired=nil
            assert(not view({'missing','C2','C3'}).confirmEnabled)
            assert(not view({'C1','C1','C3'}).confirmEnabled)
            local sparse={'C1','C2','C3','C4'}
            sparse[1000]='C4';sparse[2]=nil;sparse[4]=nil
            assert(#sparse==3 and not view(sparse).confirmEnabled)
            assert(not view({C1='C1',C2='C2',C3='C3'}).confirmEnabled)
            assert(not view({'C1','C2'}).confirmEnabled)
            assert(view({'C4','C2','C3'}).confirmEnabled,'light injury remains selectable')
            assert(#selectedIds==3 and snapshot.characters[1].runLockId=='R1')
        ''')

    def test_roster_lists_strongest_members_first(self):
        # 2026-10-11: the member cards show combat power, so the roster is ordered by it (ties: name, then id).
        h = self.selection_harness()
        h.lua.execute('''
            local snapshot={characters={
                {characterId='C1',name='하엘',power=120},{characterId='C2',name='샤인',power=480},
                {characterId='C3',name='피오',power=120},{characterId='C4',name='가람'},
                {characterId='C5',name='나비',power=900,retired=true},{characterId='C6',name='피오',power=120}}}
            selectionPolicy.CharacterName=function(_,c) return c.name end
            local order={}
            for _,c in ipairs(selectionPolicy:BuildRosterCharacters(snapshot)) do table.insert(order,c.characterId) end
            assert(table.concat(order,',')=='C2,C3,C6,C1,C4', table.concat(order,','))
        ''')

    def test_member_grid_fills_five_columns_and_keeps_its_authored_width(self):
        # Playtest 2026-10-11: four fixed-width cards left both sides of the list empty. Five columns now share the
        # live width between the side paddings, and pooled cells follow the template width.
        h = create_harness()
        h.load_class('UISafeContentLayoutLogic', {'ResizeTree', 'FitMemberGrid'})
        h.lua.execute('''
            local logic=_UISafeContentLayoutLogic
            logic.Geometry={}
            Vector2=function(x,y) return {x=x,y=y} end
            Vector3=function(x,y,z) return {x=x,y=y,z=z} end
            isvalid=function(v) return v~=nil end
            log=function() end
            _SlicedButtonPresentationLogic={FrozenEntities={},IsTransitionRetained=function() return false end}
            _UIPresentationRuleCatalogLogic={GetInteger=function(_,id) assert(id=='DISPATCH_MEMBER_GRID_COLUMNS') return 5 end}
            local refreshed=0
            local item={Name='ItemTemplate',UITransformComponent={RectSize=Vector2(178,206)}}
            local pooled={Name='Item1',UITransformComponent={RectSize=Vector2(178,206)}}
            local scroll
            local recycler={Item=item,Padding={x=14,y=20,z=14,w=14},Spacing=Vector2(0,0),CrossAxisItemCount=4,
                Refresh=function() refreshed=refreshed+1 end}
            recycler.SetViewportRectSize=function(_,size) scroll.UITransformComponent.RectSize=size end
            scroll={Id='scroll',Name='MemberScroll',Parent={Name='MembersStep'},RecycleScrollView=recycler,
                UITransformComponent={anchoredPosition=Vector2(-238,-70),RectSize=Vector2(944,460),
                    AnchorsMin=Vector2(0.5,0.5),AnchorsMax=Vector2(0.5,0.5)},
                Children={ToTable=function() return {item,pooled} end}}
            recycler.ViewPort=scroll; recycler.Entity=scroll
            logic.Ports={dispatchMemberRecycler=function() return recycler end}
            logic:ResizeTree(scroll,1.0952,{},false)
            local t=scroll.UITransformComponent
            local width=944*1.0952
            local card=(width-28)/5
            assert(math.abs(t.RectSize.x-width)<0.01 and recycler.CrossAxisItemCount==5, tostring(t.RectSize.x))
            assert(math.abs(item.UITransformComponent.RectSize.x-card)<0.01, 'cards fill the row: ' .. tostring(item.UITransformComponent.RectSize.x))
            assert(math.abs(pooled.UITransformComponent.RectSize.x-card)<0.01, 'pooled cells follow the template width')
            assert(item.UITransformComponent.RectSize.y==206 and refreshed==1)
            -- A foreign write (seen live: 944 -> 1167) must not become the authored width of the next pass.
            t.RectSize=Vector2(1167,460)
            logic:ResizeTree(scroll,1.0952,{},false)
            assert(math.abs(t.RectSize.x-width)<0.01, 'drifted roster width was adopted: ' .. tostring(t.RectSize.x))
            assert(math.abs(t.anchoredPosition.x+238*1.0952)<0.01 and recycler.CrossAxisItemCount==5)
            assert(math.abs(item.UITransformComponent.RectSize.x-card)<0.01)
            -- A MemberScroll no port owns is never fitted, and the dispatch recycler is not fitted to it.
            local stray={Id='stray',Name='MemberScroll',Parent={Name='MyPanel'},
                UITransformComponent={anchoredPosition=Vector2(0,0),RectSize=Vector2(600,400),
                    AnchorsMin=Vector2(0.5,0.5),AnchorsMax=Vector2(0.5,0.5)}}
            local before=refreshed
            logic:ResizeTree(stray,1.0,{},false)
            assert(refreshed==before and math.abs(item.UITransformComponent.RectSize.x-card)<0.01)
            -- 2026-10-11: the league lineup reuses the dispatch grid; its own recycler gets the same five columns.
            local leagueItem={Name='ItemTemplate',UITransformComponent={RectSize=Vector2(178,206)}}
            local leagueScroll
            local leagueRecycler={Item=leagueItem,Padding={x=14,y=20,z=14,w=14},Spacing=Vector2(0,0),CrossAxisItemCount=4,
                Refresh=function() refreshed=refreshed+1 end}
            leagueRecycler.SetViewportRectSize=function(_,size) leagueScroll.UITransformComponent.RectSize=size end
            leagueScroll={Id='league',Name='MemberScroll',Parent={Name='MembersStep'},RecycleScrollView=leagueRecycler,
                UITransformComponent={anchoredPosition=Vector2(-238,-70),RectSize=Vector2(944,460),
                    AnchorsMin=Vector2(0.5,0.5),AnchorsMax=Vector2(0.5,0.5)},
                Children={ToTable=function() return {leagueItem} end}}
            leagueRecycler.ViewPort=leagueScroll; leagueRecycler.Entity=leagueScroll
            logic.Ports.leagueMemberRecycler=function() return leagueRecycler end
            before=refreshed
            logic:ResizeTree(leagueScroll,1.0952,{},false)
            assert(refreshed==before+1 and leagueRecycler.CrossAxisItemCount==5)
            assert(math.abs(leagueItem.UITransformComponent.RectSize.x-card)<0.01, 'league cards match dispatch width')
            assert(math.abs(item.UITransformComponent.RectSize.x-card)<0.01, 'dispatch grid untouched by the league pass')
        ''')

    def test_locked_selected_member_can_be_removed_but_not_added(self):
        h = self.selection_harness()
        h.lua.execute('''
            local policy, snapshot = selectionPolicy, selectionSnapshot
            snapshot.characters[1].injury={severity='HEAVY'}
            local lock=policy:CharacterLockLabel(snapshot,snapshot.characters[1])
            assert(policy:ToggleMember(snapshot,selectedIds,'C1',lock)=='CHANGED',
                'eligibility check traps an existing locked selection')
            assert(#selectedIds==2 and selectedIds[1]=='C2' and selectedIds[2]=='C3')
            assert(policy:ToggleMember(snapshot,selectedIds,'C1',lock)=='LOCKED')
            assert(#selectedIds==2)
            assert(policy:ToggleMember(snapshot,selectedIds,'C4','')=='CHANGED')
            assert(policy:ToggleMember(snapshot,selectedIds,'C1','')=='LIMIT_REACHED')
            snapshot.squadRules=nil
            assert(policy:ToggleMember(snapshot,selectedIds,'C4','')=='CHANGED')
            assert(policy:ToggleMember(snapshot,selectedIds,'C4','')=='RULES_UNAVAILABLE')
            assert(#selectedIds==2 and snapshot.characters[1].injury.severity=='HEAVY')
        ''')

    def test_confirmation_and_failed_save_share_current_selection_admission(self):
        h = self.selection_harness()
        h.load_class('ExpeditionDispatchUILogic', {'ConfirmMembers'})
        h.load_class('ExpeditionDispatchLifecycleSupportLogic', {'SupportApplyDispatchFailure'})
        h.lua.execute('''
            local view=_ExpeditionDispatchUILogic
            local sent, refreshed=0,0
            local snapshot=selectionSnapshot
            snapshot.squads={{squadId='S1',version=7}}
            view.Snapshot=snapshot;view.SelectedMemberIds=selectedIds;view.SelectedSquadId='S1'
            view.StatusText={};view.RequestPhase='IDLE';view._T={dispatchSession={}}
            view.ConfirmMembersEntity={ButtonComponent={Enable=true}}
            view.GetBridge=function() return {} end
            _UIScreenRequestSessionLogic={CanRequest=function() return true end,Track=function()return true end}
            _ExpeditionDispatchRequestRecoveryLogic:Install({GetTemp=function()return view._T end,GetRequestPhase=function()return view.RequestPhase end})
            _PowerChangeFeedbackLogic={CaptureMutation=function() return 'formation-request' end}
            _GameRequestBridgeCharacterLogic={RequestSetSquad=function(_,bridge,squad,a,b,c,version)
                assert(squad=='S1' and a=='C1' and b=='C2' and c=='C3' and version==7)
                sent=sent+1
            end}
            snapshot.characters[1].injury={severity='HEAVY'}
            view:ConfirmMembers()
            assert(sent==0 and view.RequestPhase=='IDLE','invalid draft crossed the client request boundary')
            local context={StatusText=view.StatusText,
                SetRequestPhase=function(value)view.RequestPhase=value end,
                GetSnapshot=function()return snapshot end,
                GetSelectedMemberIds=function()return selectedIds end,
                GetConfirmMembersEntity=function()return view.ConfirmMembersEntity end,
                RefreshMemberSelectionState=function(rebuild)
                    assert(not rebuild);refreshed=refreshed+1
                    local dto=selectionPolicy:BuildMemberSelection(snapshot,
                        selectionPolicy:BuildRosterCharacters(snapshot),selectedIds,'C1')
                    view.ConfirmMembersEntity.ButtonComponent.Enable=dto.confirmEnabled
                end}
            _ExpeditionDispatchLifecycleSupportLogic:SupportApplyDispatchFailure(context,true,{code='MEMBER_BUSY'})
            assert(not view.ConfirmMembersEntity.ButtonComponent.Enable and refreshed==1,
                'failed save restored a count-only confirm button')
            snapshot.characters[1].injury=nil
            _ExpeditionDispatchLifecycleSupportLogic:SupportApplyDispatchFailure(context,true,{code='VERSION_CONFLICT'})
            assert(view.ConfirmMembersEntity.ButtonComponent.Enable and refreshed==2)
            view:ConfirmMembers()
            assert(sent==1 and view.RequestPhase=='COMMAND:SET_SQUAD')
            assert(not view.ConfirmMembersEntity.ButtonComponent.Enable)
        ''')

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
        h.load_class('LaunchFeatureGateLogic', {'IsMakerOnlyVisible'})
        h.lua.execute('''
            local v=_ExpeditionDispatchUILogic
            Environment={IsPublishedPlay=function() return true end}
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
            assert(not history.Enable,'published history feature gate must stay closed')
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
