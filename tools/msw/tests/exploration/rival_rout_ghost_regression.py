"""Rival retirement ghost: server flag only on a routed rival, map marker pinned through the replay."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class RivalRoutGhostRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua

    def load_server(self):
        self.h.load_class('PlayerRunStateSupportLogic', {
            'SupportApplyRivalReplayOutcome', 'SupportBuildManualCommandResult'})
        self.lua.execute('''
        function copy(v) if type(v)~='table' then return v end local r={} for k,x in pairs(v) do r[k]=copy(x) end return r end
        _AsyncSnapshotLogic={CopyValue=function(_,v) return copy(v) end}
        _ExplorationPartyHpDomainLogic={BuildCombatSnapshots=function() return {ok=true} end,
            ApplyBattleResult=function() return {ok=true} end, ApplyRivalBattleResult=function() return {ok=true} end}
        _ExplorationResourceDeltaDomainLogic={ApplyThemeActionResult=function() return {ok=true} end}
        _DungeonExplorationRulesLogic={ApplyThemeAction=function() return {} end}
        _ManualExplorationRivalPlunderPolicyLogic={EnsureRivalPlunderPolicy=function() return {ok=true} end,
            EnsureRivalPlunderBattleKey=function() return {ok=true,battleKey='B1'} end,
            GetRivalPlunderOutcome=function() return nil end,
            BuildRivalPlunderPlan=function() return {ok=true,plan={supplyAmount=0,itemUnits=0}} end}
        _ManualRewardSummaryDomainLogic={EnsureRecoveredResources=function(_,p) p.recoveredResources={schemaVersion=2} end,
            CaptureParty=function() return {} end, TryBuildPlunderCandidate=function() return {ok=true} end}
        _ManualExplorationActivityDomainLogic={ApplyRivalPlunderPlan=function() return {ok=true} end}
        _ExplorationRuleCatalogLogic={GetInteger=function() return 0 end}
        _ManualExplorationPartyDomainLogic={FreezeActionGauge=function() end}
        _ManualExplorationNodeDomainLogic={HandlePlayerArrivalNode=function() return 'NONE' end}
        _PlayerRunStateClientProjectionSupportLogic={CopyClientSafe=function(_,v) return copy(v) end}
        function defeatReturning(outcome)
            _ExplorationCombatDefeatDomainLogic={GetProcessedCombatDefeat=function() return nil end,
                ApplyRegularCombatDefeat=function(_,m,party) return {ok=true,outcome=outcome} end,
                ApplyManualPlayerRegularCombatDefeat=function() return {ok=true,stopReason='COMBAT_DEFEAT_PUSHBACK'} end}
        end
        function runBattle(winner)
            local data={version=7,run={runId='RUN',manual={playerPartyId='P01',parties={
                P01={partyId='P01',state='ACTIVE',nodeId='N5'},
                P02={partyId='P02',state='ACTIVE',nodeId='N5'}},
                pendingRivalBattle={rivalPartyId='P02'}}}}
            local applied={stopReason='RIVAL_REPLAY'}
            local out=_PlayerRunStateSupportLogic:SupportApplyRivalReplayOutcome(data,applied,
                data.run.manual.parties.P01,{winner=winner},100,{})
            assert(out.ok, tostring(out.code))
            local handle={EncodeData=function() return '{}' end,Success=function(_,r,v) return {run=r,version=v} end}
            return _PlayerRunStateSupportLogic:SupportBuildManualCommandResult(data,handle,out.applied,{winner=winner},'MOVE_PARTY','a'), data
        end
        ''')

    def test_server_flags_only_a_rival_that_retires(self):
        self.load_server()
        self.lua.execute('''
        defeatReturning({routed=true,defeatNodeId='N5',stopReason='SETTLEMENT'})
        local result,data=runBattle('PARTY')
        assert(result.rivalRouted~=nil and result.rivalRouted.partyId=='P02' and result.rivalRouted.nodeId=='N5')
        assert(data.run.manual.rivalRouted==nil and data.run.rivalRouted==nil,'flag must never persist')
        -- A replayed command (duplicate defeat key) carries the same committed outcome.
        defeatReturning({routed=true,defeatNodeId='N5'})
        assert(runBattle('PARTY').rivalRouted.partyId=='P02')
        -- Normal defeat: pushed back and still ACTIVE, so no retirement presentation.
        defeatReturning({routed=false,defeatNodeId='N5',destinationNodeId='N4'})
        assert(runBattle('PARTY').rivalRouted==nil)
        -- The player losing never signals the rival.
        defeatReturning({routed=true,defeatNodeId='N5'})
        assert(runBattle('RIVAL').rivalRouted==nil)
        ''')

    def load_client(self):
        self.lua.execute('function Vector2(x,y) return {x=x,y=y} end function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end')
        self.h.load_class('ManualExplorationMapPresenterLogic', {
            'AcquireRival', 'GetRivalMarker', 'DisableAllPooledRivals', 'IsRivalMarkerHeld', 'HoldRivalMarker',
            'CaptureRivalMarkerParts', 'ApplyRivalMarkerAlpha', 'BeginRivalGhost', 'UpdateRivalGhosts',
            'ReleaseRivalMarker', 'RenderRivals', 'ReleaseMapPool'})
        self.h.load_class('ManualCombatOutcomePresenterLogic', {
            'Install', 'GetContext', 'StageCommand', 'StageRivalRout', 'FinishRivalGhost', 'ArmReturn',
            'UseRun', 'ClearVisuals', 'OnUpdate', 'UpdateRivalGhost', 'OnEndPlay', 'DeferSettlement'})
        self.lua.execute('''
        function isvalid(e) return type(e)=='table' and not e.destroyed end
        _ManualExplorationFogPresenterLogic={Hide=function() end,Release=function() end}
        _ManualExplorationBrawlPresenterLogic={Sync=function() end,Hide=function() end,Release=function() end,ApplyCamera=function() end}
        _ManualExplorationLandmarkPresenterLogic={Sync=function() end,Hide=function() end,Release=function() end,ApplyCamera=function() end}
        function Vector2(x,y) return {x=x,y=y} end
        function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
        MapleAvatarBodyActionState={Dead='dead',Stand='stand'}
        reduced=false
        _ClientDisplaySettingsLogic={IsReducedMotion=function() return reduced end}
        _AvatarMotionPresenterLogic={PlayBodyActionState=function(_,e,s) e.state=s; return true end}
        _ManualExplorationMapViewPolicyLogic={GetRivalMarkerPosition=function(_,m,p,n) return Vector2(500,600) end}
        _FeatureIntroCardLogic={RaiseTriggerAt=function() end, RaiseTrigger=function() end}
        _LiveAutoExplorationHandoffLogic=_LiveAutoExplorationHandoffLogic or {HasLiveJob=function() return false end}
        _UIScreenStateLogic={CurrentScreen='MANUAL_DUNGEON',Navigate=function() end}
        _UITransitionStatusLogic={IsIdle=function() return true end}
        function entity(children)
            local e={Enable=true,UITransformComponent={anchoredPosition=Vector2(0,0)},children=children or {}}
            function e:GetChildByName(n) return self.children[n] end
            return e
        end
        mp=_ManualExplorationMapPresenterLogic
        mp.RivalTemplate={Clone=function()
            return entity({Avatar=entity(),Badge=entity(),TagBackground=entity(),Tag=entity()}) end}
        mp:ReleaseMapPool()
        mp.RivalTemplate={Clone=function()
            local m=entity({Avatar=entity(),Badge=entity(),TagBackground=entity(),Tag=entity()})
            m.children.Avatar.AvatarGUIRendererComponent={Color=Color(1,1,1,1)}
            m.children.Badge.SpriteGUIRendererComponent={Color=Color(1,0,0,1)}
            m.children.TagBackground.SpriteGUIRendererComponent={Color=Color(0.1,0.1,0.1,0.88)}
            m.children.Tag.TextGUIRendererComponent={FontColor=Color(1,1,1,1)}
            return m end}
        co=_ManualCombatOutcomePresenterLogic
        co.EffectLayer=nil; co.Notice={Enable=false,CanvasGroupComponent={GroupAlpha=0}}
        screen={Enable=true}
        run={runId='RUN'}
        clientManual={}
        partyAvatar=nil
        co:Install('default',{GetRun=function() return run end, GetManual=function() return clientManual end,
            GetSessionActive=function() return true end, GetTemp=function() return {} end,
            GetPlayerParty=function() return nil end, ScreenRoot=screen,
            GetPartyMarkerAvatar=function() return partyAvatar end,
            IsPlacementCombatActive=function() return false end})
        function rivals(list) return {markers=list} end
        function contact() return rivals({{partyId='P02',visible=true,position=Vector2(10,20),
            color=Color(1,0,0,1),tag='Rival',isUser=false}}) end
        ''')

    def test_routed_rival_marker_survives_projection_and_ghost_then_hides(self):
        self.load_client()
        self.lua.execute('''
        mp:RenderRivals(contact(),nil)
        local marker=mp:GetRivalMarker('P02'); assert(marker.Enable)
        local avatar=marker.children.Avatar
        co:StageCommand('default',{action='REPLAY'},{replay={winner='PARTY'},rivalRouted={partyId='P02',nodeId='N5'}})
        assert(mp:IsRivalMarkerHeld('P02') and co.RivalGhosts~=nil and co.RivalGhosts.P02~=nil)
        -- Replay owns the screen: nothing starts while the map is hidden.
        screen.Enable=false; co:OnUpdate(0.2); assert(avatar.state==nil)
        -- RESUME_MANUAL re-renders without the routed party: the pin keeps its marker at the contact point.
        mp:RenderRivals(rivals({}),nil)
        assert(marker.Enable and marker.UITransformComponent.anchoredPosition.x==10)
        co:ArmReturn(); screen.Enable=true
        co:OnUpdate(0.016)
        assert(avatar.state=='dead' and marker.Enable)
        mp:RenderRivals(rivals({}),nil); assert(marker.Enable,'render must not cut the ghost')
        local hold=_UIPresentationRuleCatalogLogic:GetNumber('MAP_RIVAL_GHOST_HOLD_SECONDS')
        local fade=_UIPresentationRuleCatalogLogic:GetNumber('MAP_RIVAL_GHOST_FADE_SECONDS')
        assert(hold>0 and fade>0)
        co:OnUpdate(hold+fade/2)
        local a=avatar.AvatarGUIRendererComponent.Color.a
        assert(a>0 and a<1 and marker.Enable)
        assert(math.abs(marker.children.TagBackground.SpriteGUIRendererComponent.Color.a-0.88*a)<1e-6)
        co:OnUpdate(fade)
        assert(not marker.Enable and not mp:IsRivalMarkerHeld('P02') and co.RivalGhosts==nil)
        assert(avatar.AvatarGUIRendererComponent.Color.a==1 and marker.children.Badge.SpriteGUIRendererComponent.Color.a==1)
        assert(avatar.state=='stand','pooled avatar must not stay dead')
        -- The same command result delivered again never replays the ghost.
        co:StageCommand('default',{action='REPLAY'},{replay={winner='PARTY'},rivalRouted={partyId='P02',nodeId='N5'}})
        assert(co.RivalGhosts==nil and not mp:IsRivalMarkerHeld('P02'))
        ''')

    def test_normal_defeat_has_no_ghost_and_hidden_marker_uses_contact_node(self):
        self.load_client()
        self.lua.execute('''
        mp:RenderRivals(contact(),nil)
        local marker=mp:GetRivalMarker('P02')
        co:StageCommand('default',{action='REPLAY'},{replay={winner='PARTY'}})
        assert(co.RivalGhosts==nil and not mp:IsRivalMarkerHeld('P02'))
        co:ArmReturn(); co:OnUpdate(0.5)
        assert(marker.children.Avatar.state==nil)
        -- Pushed back and still ACTIVE: the projection moves the same marker, no pin interferes.
        mp:RenderRivals(rivals({{partyId='P02',visible=true,position=Vector2(70,80),color=Color(1,0,0,1),tag='Rival'}}),nil)
        assert(marker.Enable and marker.UITransformComponent.anchoredPosition.x==70)
        -- A rival never drawn on this client is pinned at its contact node.
        co:StageCommand('default',{action='REPLAY'},{replay={winner='PARTY'},rivalRouted={partyId='P03',nodeId='N7'}})
        local hidden=mp:GetRivalMarker('P03')
        assert(hidden.Enable and hidden.UITransformComponent.anchoredPosition.x==500)
        ''')

    def test_reduced_motion_and_interruptions_release_the_pin(self):
        self.load_client()
        self.lua.execute('''
        reduced=true
        mp:RenderRivals(contact(),nil)
        local marker=mp:GetRivalMarker('P02')
        co:StageCommand('default',{action='REPLAY'},{replay={winner='PARTY'},rivalRouted={partyId='P02',nodeId='N5'}})
        co:ArmReturn(); co:OnUpdate(0.01)
        assert(marker.children.Avatar.state==nil,'reduced motion skips the rise')
        local fade=_UIPresentationRuleCatalogLogic:GetNumber('MAP_RIVAL_GHOST_FADE_SECONDS')
        co:OnUpdate(fade/2); assert(marker.Enable)
        co:OnUpdate(fade); assert(not marker.Enable and co.RivalGhosts==nil)
        -- Leaving the map mid-ghost finishes it at once.
        reduced=false; run={runId='RUN2'}
        mp:RenderRivals(contact(),nil)
        co:StageCommand('default',{action='REPLAY'},{replay={winner='PARTY'},rivalRouted={partyId='P02',nodeId='N5'}})
        co:OnUpdate(0.01); assert(marker.children.Avatar.state=='dead')
        screen.Enable=false; co:OnUpdate(0.01)
        assert(not marker.Enable and not mp:IsRivalMarkerHeld('P02') and co.RivalGhosts==nil)
        -- A run change releases a staged pin that never got to play.
        screen.Enable=true; run={runId='RUN3'}
        mp:RenderRivals(contact(),nil)
        co:StageCommand('default',{action='REPLAY'},{replay={winner='PARTY'},rivalRouted={partyId='P02',nodeId='N5'}})
        assert(mp:IsRivalMarkerHeld('P02'))
        co:UseRun('RUN4')
        assert(not mp:IsRivalMarkerHeld('P02') and not marker.Enable)
        ''')

    def test_saved_notices_ghost_each_visible_rout_once_and_history_never_replays(self):
        self.load_client()
        self.lua.execute('''
        clientManual={graph={nodeLayout={schemaVersion=1,N5={x=0,y=0},N7={x=10,y=0}}},
            routedRivalNotices={{partyId='P09',nodeId='N5'}}}
        -- First sight of the run (reconnect / map reopen): an older retirement is history.
        co:OnUpdate(0.01)
        assert(co.RivalGhosts==nil and not mp:IsRivalMarkerHeld('P09'))
        mp:RenderRivals(rivals({{partyId='P02',visible=true,position=Vector2(10,20),color=Color(1,0,0,1),tag='A'},
            {partyId='P03',visible=true,position=Vector2(30,40),color=Color(1,0,0,1),tag='B'}}),nil)
        local a,b=mp:GetRivalMarker('P02'),mp:GetRivalMarker('P03')
        -- A poll reports two rivals routed by monsters/bosses; the projection no longer carries either.
        table.insert(clientManual.routedRivalNotices,{partyId='P02',nodeId='N5'})
        table.insert(clientManual.routedRivalNotices,{partyId='P03',nodeId='N7'})
        table.insert(clientManual.routedRivalNotices,{partyId='P04',nodeId='N99'})
        mp:RenderRivals(rivals({}),nil)
        co:OnUpdate(0.01)
        assert(co.RivalGhosts.P02.started and co.RivalGhosts.P03.started, 'every routed rival ghosts at once')
        assert(a.Enable and b.Enable and a.children.Avatar.state=='dead' and b.children.Avatar.state=='dead')
        assert(a.UITransformComponent.anchoredPosition.x==500, 'pinned at the notice node')
        assert(co.RivalGhosts.P04==nil and not mp:IsRivalMarkerHeld('P04'), 'node outside the map is skipped')
        local hold=_UIPresentationRuleCatalogLogic:GetNumber('MAP_RIVAL_GHOST_HOLD_SECONDS')
        local fade=_UIPresentationRuleCatalogLogic:GetNumber('MAP_RIVAL_GHOST_FADE_SECONDS')
        co:OnUpdate(hold+fade+0.01)
        assert(co.RivalGhosts==nil and not a.Enable and not b.Enable)
        co:OnUpdate(0.01)
        assert(co.RivalGhosts==nil and not mp:IsRivalMarkerHeld('P02'), 'a notice never replays')
        -- The player's own win stages the same rival from the command result; the saved notice must not double it.
        mp:RenderRivals(rivals({{partyId='P05',visible=true,position=Vector2(70,80),color=Color(1,0,0,1),tag='C'}}),nil)
        screen.Enable=false
        co:StageCommand('default',{action='REPLAY'},{replay={winner='PARTY'},rivalRouted={partyId='P05',nodeId='N5'}})
        table.insert(clientManual.routedRivalNotices,{partyId='P05',nodeId='N5'})
        co:OnUpdate(0.01)
        co:ArmReturn(); screen.Enable=true
        co:OnUpdate(0.01)
        local held=0
        for _ in pairs(co.RivalGhosts) do held=held+1 end
        assert(held==1 and co.RivalGhosts.P05.started)
        co:OnUpdate(hold+fade+0.01); co:OnUpdate(0.01)
        assert(co.RivalGhosts==nil and not mp:IsRivalMarkerHeld('P05'))
        ''')

    def test_first_notice_after_omitted_empty_list_is_a_new_rout(self):
        self.load_client()
        self.lua.execute('''
        -- The server omits routedRivalNotices entirely until a visible rival retires.
        clientManual={graph={nodeLayout={schemaVersion=1,N5={x=0,y=0}}}}
        co:OnUpdate(0.01)
        mp:RenderRivals(contact(),nil)
        clientManual.routedRivalNotices={{partyId='P02',nodeId='N5'}}
        co:OnUpdate(0.01)
        assert(co.RivalGhosts~=nil and co.RivalGhosts.P02.started,
            'the first live retirement must not be mistaken for reconnect history')
        local duration=_UIPresentationRuleCatalogLogic:GetNumber('MAP_RIVAL_GHOST_HOLD_SECONDS')
            + _UIPresentationRuleCatalogLogic:GetNumber('MAP_RIVAL_GHOST_FADE_SECONDS')
        co:OnUpdate(duration+0.01)
        co:OnUpdate(0.01)
        assert(co.RivalGhosts==nil, 'a notice is presented only once')
        -- Entering another run with pre-existing notices still skips its history.
        run={runId='RUN2'}
        co:OnUpdate(0.01)
        assert(co.RivalGhosts==nil and not mp:IsRivalMarkerHeld('P02'))
        ''')

    def test_player_rout_plays_own_ghost_before_settlement(self):
        self.load_client()
        self.lua.execute('''
        co.Notice=nil
        _UIScreenStateLogic.Navigate=function(_,action) navigation=action end
        partyAvatar={AvatarGUIRendererComponent={Color=Color(1,1,1,1)}}
        clientManual={combatDefeat={latest={kind='MONSTER',routed=true}}}
        co:StageCommand('default',{action='REPLAY',payloadJson='{}'},{replay={winner='MONSTER'}})
        co:ArmReturn()
        assert(co:DeferSettlement(), 'a routed defeat with no cargo loss still waits for its ghost')
        co:OnUpdate(0.01)
        assert(partyAvatar.state=='dead' and co.PlayerGhost~=nil and navigation==nil)
        local hold=_UIPresentationRuleCatalogLogic:GetNumber('MAP_RIVAL_GHOST_HOLD_SECONDS')
        local fade=_UIPresentationRuleCatalogLogic:GetNumber('MAP_RIVAL_GHOST_FADE_SECONDS')
        co:OnUpdate(hold+fade/2)
        local alpha=partyAvatar.AvatarGUIRendererComponent.Color.a
        assert(alpha>0 and alpha<1 and navigation==nil)
        co:OnUpdate(fade)
        assert(navigation=='RESUME_MANUAL' and partyAvatar.AvatarGUIRendererComponent.Color.a==0,
            'settlement follows the fade and the marker stays hidden through the transition')
        assert(not co:DeferSettlement())
        screen.Enable=false; co:OnUpdate(0.01)
        assert(co.PlayerGhost==nil and partyAvatar.AvatarGUIRendererComponent.Color.a==1 and partyAvatar.state=='stand')
        -- A surviving defeat neither defers settlement nor touches the party marker.
        screen.Enable=true; navigation=nil; run={runId='RUN2'}; partyAvatar.state=nil
        clientManual={combatDefeat={latest={kind='MONSTER',routed=false}}}
        co:StageCommand('default',{action='REPLAY',payloadJson='{}'},{replay={winner='MONSTER'}})
        co:ArmReturn()
        assert(not co:DeferSettlement())
        co:OnUpdate(0.01)
        assert(partyAvatar.state==nil and co.PlayerGhost==nil)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
