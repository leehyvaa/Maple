"""Boss location/engagement projection, adjacent visibility, cache and pooled badge reset."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class BossNodeMarkerRegression(unittest.TestCase):
    def test_main_boss_cannot_join_a_different_node(self):
        self.h.load_class('ExplorationRunQueryLogic', {'GetBossNodeId'})
        self.h.load_class('SharedBossEncounterDomainLogic', {'TryJoinFromLegacy'})
        self.h.lua.execute('''
            local run={graph={bossNodeId='B'},environment={}}
            local result=_SharedBossEncounterDomainLogic:TryJoinFromLegacy(run,{nodeId='A'},'MAIN',{})
            assert(not result.ok and result.code=='BOSS_NODE_MISMATCH')
        ''')

    def setUp(self):
        self.h = create_harness()
        self.h.lua.execute("Vector2=function(x,y) return {x=x,y=y} end")
        for name, methods in {
            'PlayerRunStateClientProjectionSupportLogic': {
                'ProjectClientEnvironment', 'IsBossEngagedForProjection', 'CopyClientSafe'},
            'ManualExplorationMapViewPolicyLogic': {'BuildBossNodeHealth', 'BuildNodeDTOs', 'CaptureBossObservation'},
            'ManualExplorationMapGraphPresenterLogic': {'BuildGraphRenderSignature'},
            'ManualExplorationMapPresenterLogic': {'ApplyBossNodeMarker'},
        }.items():
            self.h.load_class(name, methods)
        self.h.lua.execute("""
        Vector2=function(x,y) return {x=x,y=y} end
        Color=setmetatable({white={r=1,g=1,b=1,a=1}},
            {__call=function(_,r,g,b,a) return {r=r,g=g,b=b,a=a} end})
        _SystemTextCatalogLogic={Get=function(_,key) return key end}
        _SupplyBlackoutOverlayLogic={IsScreenBlack=function() return false end}
        _ManualExplorationFogPresenterLogic={BeginWalk=function() end,EndWalk=function() end,
            ApplyCamera=function() end,Hide=function() end,Release=function() end,
            IsShowing=function() return true end,Sync=function() end}
        _DimensionalInvasionDomainLogic={IsEroded=function(_,r,id)
            return (r.environment.erodedNodes or {})[id]~=nil end}
        _PresentationCopyCatalogLogic={Text=function(_,key)
            return key=='ui.manual.boss.engaged' and '교전 중' or key end}
        _PresentationAssetCatalogLogic={GetMonsterVisual=function(_,id)
            if id=='missing' then return nil end
            return {stand='stand:'..id}
        end}
        ImageType={Simple=0};PreserveSpriteType={AspectOnly=1}
        _ManualExplorationPresentationCatalogLogic={GetInteger=function() return 30 end,
            GetColor=function() return {r=1,g=0.2,b=0.2,a=1} end}
        local policy=_ManualExplorationMapViewPolicyLogic
        policy.GetPresentationNodes=function(_,r) return r.graph.presentationNodes end
        policy.GetNodePosition=function() return Vector2(0,0) end
        policy.GetCanonicalNodeType=function(_,r,id) return r.graph.nodeLayout[id].nodeType end
        policy.BuildNodeDisplayTypeLabel=function() return '' end
        -- 2026-10-16: the walk also redraws edges from the node being left and freezes under a live hold.
        policy.GetMoves=function() return {} end
        policy.BuildEdgeDTOs=function() return {} end
        _LiveAutoExplorationHandoffLogic={HasLiveJob=function() return false end,
            IsPresentationHeld=function() return false end}
        function markerRun()
            return {graph={graphId='qa',bossNodeId='B',hiddenBossNodeId='H',
                adjacency={A={'B'},B={'A'},C={},H={}},activeNodes={A=true,B=true,C=true,H=true},
                nodeLayout={A={nodeType='START'},B={nodeType='BOSS'},C={nodeType='REST'},H={nodeType='BOSS'}},
                presentationNodes={{nodeId='A'},{nodeId='B'},{nodeId='C'},{nodeId='H'}},edgeOrder={}},
                environment={bossHealth={hpPercent=80,defeated=false,engaged=true},
                    hiddenBossHealth={hpPercent=75,awakened=false,engaged=true},erodedNodes={}}},
                {nodeId='A',visited={A=true},discoveredNodeTypes={A='START'}}
        end
        function bossDto(r,p,moves)
            for _,dto in ipairs(policy:BuildNodeDTOs(r,p,moves or {})) do
                if dto.nodeId=='B' then return dto end
            end
        end
        """)

    def test_pool_clones_start_hidden(self):
        # MSW Clone switches the copy and every template-hidden child on; a fresh node flashed the prefab's
        # white boss portrait and HP bar on a non-boss node until RenderNodes reached it (2026-10-17).
        self.h.load_class('ManualExplorationMapPresenterLogic', {'AcquireNode', 'AcquireEdge', 'AcquireRival'})
        self.h.lua.execute('''
            local p=_ManualExplorationMapPresenterLogic
            local function template() return {Clone=function() return {Enable=true} end} end
            p.NodeTemplate, p.EdgeTemplate, p.RivalTemplate = template(), template(), template()
            assert(p:AcquireNode('N16').Enable==false)
            assert(p:AcquireEdge('N16>N17').Enable==false)
            assert(p:AcquireRival('P02').Enable==false)
            -- An existing pooled entity keeps the state RenderNodes gave it.
            p.NodeByKey.N16.Enable=true
            assert(p:AcquireNode('N16').Enable==true)
        ''')

    def setup_moving_boss_map(self):
        self.h.load_class('ManualExplorationMapPresenterLogic')
        self.h.load_class('ManualExplorationMapGraphPresenterLogic', {'SupportAnimatePartyMarker'})
        self.h.load_class('ManualExplorationRequestViewPolicyLogic', {'PlanCommandMarkerAnimation'})
        self.h.lua.execute('''
            DataRef=function(id) return {DataId=id} end
            _PresentationCopyCatalogLogic.CurrentLocaleId=function() return 'ko' end
            _DungeonUISkinLogic={ActiveTheme=function() return 'FOREST' end,
                Ruid=function() return 'skin' end,ApplyNodeStates=function() end}
            _FeatureIntroCardLogic={RaiseTriggerAt=function() end}
            _ClientDisplaySettingsLogic={ShouldLogHotPath=function() return false end,IsReducedMotion=function() return false end}
            MapleAvatarBodyActionState={Walk='Walk',Stand='Stand'}
            _ManualExplorationPresentationCatalogLogic.GetNumber=function(_,key)
                if key=='RIVAL_MOVE_DURATION_SECONDS' then return .42 end
                return .02
            end
            _ManualExplorationPresentationCatalogLogic.GetSharedWalkReturnSeconds=function() return .72 end
            _ManualExplorationPresentationCatalogLogic.GetSharedMotionTickSeconds=function() return .016 end
            _ManualExplorationPresentationCatalogLogic.GetSharedIdlePlayRate=function() return 1 end
            _ManualExplorationMapViewPolicyLogic.GetPlayerParty=function(_,r) return r and r.parties.P end
            _ManualExplorationMapViewPolicyLogic.GetNodePosition=function(_,r,id)
                local n=r.graph.nodeLayout[id];return Vector2(n.x,n.y)
            end
            local nextTimer=0
            timers={};_UtilLogic.ElapsedSeconds=100
            _TimerService={SetTimerRepeat=function(_,fn) nextTimer=nextTimer+1;timers[nextTimer]=fn;return nextTimer end,
                ClearTimer=function(_,id) timers[id]=nil end}
            function at(time)
                _UtilLogic.ElapsedSeconds=time
                local callbacks={};for _,fn in pairs(timers) do table.insert(callbacks,fn) end
                for _,fn in ipairs(callbacks) do fn() end
            end
            function entity(children)
                return {Enable=false,EnabledInHierarchy=true,UITransformComponent={anchoredPosition=Vector2(0,45),
                    RectSize=Vector2(92,20)},SpriteGUIRendererComponent={},TextGUIRendererComponent={},
                    ButtonComponent={},GetChildByName=function(_,key) return (children or {})[key] end}
            end
            function makeBossNode()
                local bar=entity({HpFill=entity(),HpText=entity()})
                return entity({BossMarker=entity({Portrait=entity(),HpBar=bar,CombatBadge=entity()})})
            end
            mp=_ManualExplorationMapPresenterLogic
            mp.NodeTemplate={};mp.NodeByKey={A=makeBossNode(),B=makeBossNode(),C=makeBossNode(),D=makeBossNode()}
            mp.NodeVisuals={};mp.AltarFlashTicks={}
            function snapshot(kind,bossNode,partyNode)
                local r,p=markerRun()
                r.graph={graphId='moving-boss',bossNodeId='',hiddenBossNodeId=kind=='HIDDEN' and bossNode or '',
                    adjacency={A={'B','C'},B={'A'},C={'A','D'},D={'C'}},
                    activeNodes={A=true,B=true,C=true,D=true},edgeOrder={},
                    nodeLayout={A={nodeType='REST',x=0,y=0},B={nodeType='REST',x=100,y=0},
                        C={nodeType='REST',x=0,y=100},D={nodeType='REST',x=100,y=100}},
                    presentationNodes={{nodeId='A'},{nodeId='B'},{nodeId='C'},{nodeId='D'}}}
                p.nodeId=partyNode;p.visited={A=true,B=true,C=true,D=true}
                r.playerPartyId='P';r.parties={P=p}
                r.environment.hiddenBossHealth={awakened=true,hpPercent=75,monsterId='hidden-boss'}
                if kind=='DIMENSIONAL' then
                    r.environment.dimensionalInvader={nodeId=bossNode,active=true,hpPercent=80,monsterId='dim-boss'}
                end
                return r,p
            end
            function render(r)
                mp:RenderNodes(_ManualExplorationMapViewPolicyLogic:BuildNodeDTOs(r,r.parties.P,{}))
            end
            function bossAt(id) return mp.NodeByKey[id]:GetChildByName('BossMarker') end
            function assertBossesHidden()
                for _,id in ipairs({'A','B','C','D'}) do assert(not bossAt(id).Enable,'remote boss flashed at '..id) end
            end
        ''')

    def test_mobile_boss_never_flashes_from_mixed_before_and_after_snapshots(self):
        self.setup_moving_boss_map()
        self.h.lua.execute('''
            for _,kind in ipairs({'HIDDEN','DIMENSIONAL'}) do
                local before=snapshot(kind,'D','A')
                local after=snapshot(kind,'C','B')
                local original=_HttpService:JSONEncode(before)
                render(before);assertBossesHidden()
                local state={manual=after,pendingMoveFrom='A',pendingMoveTo='B'}
                local result={run={manual=after}};local plan={}
                assert(_ManualExplorationRequestViewPolicyLogic:PlanCommandMarkerAnimation(state,plan,result,'','MOVE_PARTY',before))
                assert(plan.action=='ANIMATE_MOVE' and next(after.presentationBossObservation)==nil)
                local markerTimer=0;local presented=false
                local view={GetMarkerTimerId=function() return markerTimer end,SetMarkerTimerId=function(v) markerTimer=v end,
                    GetNodePosition=function(id) return Vector2(id=='A' and 0 or 100,0) end,ApplyMapCamera=function() end,
                    GetPartyMarkerAvatar=function() return nil end,GetManual=function() return after end,
                    SetMapGraphRenderSignature=function() end,PlayAvatarBodyState=function() end,
                    GetAutoReplayActive=function() return false end,GetAutoReplaySpeed=function() return 1 end,
                    GetPendingCommandResult=function() return result end,SetPendingCommandResult=function() end,
                    PresentCommandResult=function()
                        assert(after.presentationBossObservation==nil and after.presentationObservationNodeId==nil)
                        render(after);presented=true
                    end}
                _ManualExplorationMapGraphPresenterLogic.GetContext=function() return view end
                local start=_UtilLogic.ElapsedSeconds
                _ManualExplorationMapGraphPresenterLogic:SupportAnimatePartyMarker('default',plan.fromNodeId,plan.toNodeId)
                assertBossesHidden();at(start+.5);render(after);assertBossesHidden()
                at(start+.73);assert(presented);assertBossesHidden()
                assert(_HttpService:JSONEncode(before)==original,'old snapshot was mutated')
                assert(mp.BossMarkerTimerId==0,'invisible motion allocated a timer')
            end
        ''')

    def test_walk_holds_old_position_identity_hp_and_engagement_until_arrival(self):
        self.setup_moving_boss_map()
        self.h.lua.execute('''
            local before=snapshot('HIDDEN','C','A');before.environment.hiddenBossHealth.engaged=true
            local after=snapshot('HIDDEN','D','B')
            local state={manual=after,pendingMoveFrom='A',pendingMoveTo='B'}
            local plan={}
            _ManualExplorationRequestViewPolicyLogic:PlanCommandMarkerAnimation(state,plan,{},'','MOVE_PARTY',before)
            before.environment.hiddenBossHealth.hpPercent=1
            after.presentationObservationNodeId='A';render(after)
            assert(bossAt('C').Enable and not bossAt('D').Enable)
            assert(bossAt('C'):GetChildByName('HpBar'):GetChildByName('HpText').TextGUIRendererComponent.Text=='75%')
            assert(bossAt('C'):GetChildByName('CombatBadge').Enable)
            after.presentationBossObservation=nil;after.presentationObservationNodeId=nil
            render(after);assertBossesHidden()
        ''')

    def test_live_auto_captures_before_snapshot_before_its_first_render(self):
        self.setup_moving_boss_map()
        self.h.load_class('LiveAutoExplorationUILogic', {'ApplyLiveResult', 'ApplyPresentationParty'})
        self.h.lua.execute('''
            local manual=snapshot('HIDDEN','D','A');local run={manual=manual}
            local after=snapshot('HIDDEN','C','B');local result={liveAuto=true,run={manual=after}}
            local rendered=false;local moved=false
            local context={GetManual=function() return manual end,GetRun=function() return run end,
                GetPlayerParty=function() return manual.parties.P end,
                SetRun=function(value) run=value end,SetManual=function(value) manual=value end,
                Render=function()
                    assert(manual.presentationObservationNodeId=='A')
                    assert(manual.presentationBossObservation~=nil and next(manual.presentationBossObservation)==nil)
                    render(manual);assertBossesHidden();rendered=true
                end,
                AnimatePartyMarker=function(a,b) assert(rendered and a=='A' and b=='B');moved=true end}
            local live=_LiveAutoExplorationUILogic
            live.GetContext=function() return context end
            live.StartEncounterChoicePresentation=function() return false end
            live.CaptureRivalOrigins=function() return {} end
            live.CloseNodePresentation=function() end
            live.ShouldAnimateMovement=function() return true end
            assert(live:ApplyLiveResult('default','COMMAND:AUTO_STEP',result))
            assert(moved and live.PresentationPhase=='MOVE')
        ''')

    def test_recorded_replay_captures_before_mutating_the_party_node(self):
        self.setup_moving_boss_map()
        self.h.load_class('ManualExplorationRequestPollSupportLogic', {'SupportApplyReplayMove'})
        self.h.lua.execute('''
            local manual,party=snapshot('HIDDEN','C','A');party.partyId='P'
            local rendered=false;local moved=false
            local context={Render=function()
                assert(party.nodeId=='B' and manual.presentationObservationNodeId=='A')
                assert(manual.presentationBossObservation.C.visible)
                render(manual);assert(bossAt('C').Enable);rendered=true
            end,AnimatePartyMarker=function(a,b) assert(rendered and a=='A' and b=='B');moved=true end}
            _ManualExplorationRequestPollSupportLogic:SupportApplyReplayMove('default',context,manual,party,
                {partyId='P',argument='B'})
            assert(moved)
        ''')

    def test_visible_mobile_boss_moves_portrait_hp_and_badge_without_restarting_on_repaint(self):
        self.setup_moving_boss_map()
        self.h.lua.execute('''
            for _,kind in ipairs({'HIDDEN','DIMENSIONAL'}) do
                mp:ResetBossMarkerMotion();render(snapshot(kind,'C','A'))
                local after=snapshot(kind,'D','A');after.graph.adjacency.A={'C','D'}
                local start=_UtilLogic.ElapsedSeconds
                render(after)
                local marker=bossAt('D');local timer=mp.BossMarkerTimerId
                assert(timer>0 and marker.Enable and not bossAt('C').Enable)
                assert(marker.UITransformComponent.anchoredPosition.x==-100)
                assert(marker:GetChildByName('Portrait').Enable and marker:GetChildByName('HpBar').Enable)
                at(start+.21)
                assert(math.abs(marker.UITransformComponent.anchoredPosition.x+50)<.001)
                after.environment.hiddenBossHealth.hpPercent=25
                render(after)
                assert(mp.BossMarkerTimerId==timer and math.abs(marker.UITransformComponent.anchoredPosition.x+50)<.001)
                at(start+.43)
                assert(marker.UITransformComponent.anchoredPosition.x==0 and marker.UITransformComponent.anchoredPosition.y==45)
                assert(mp.BossMarkerTimerId==0 and next(mp.BossMarkerMotions)==nil)
            end
        ''')

    def test_remote_origin_new_sighting_defeat_and_screen_close_do_not_leave_motion(self):
        self.setup_moving_boss_map()
        self.h.lua.execute('''
            render(snapshot('HIDDEN','C','A'))
            local after=snapshot('HIDDEN','D','A');after.graph.adjacency.A={'D'}
            render(after)
            assert(bossAt('D').Enable and mp.BossMarkerTimerId==0,'remote origin must not travel across fog')
            render(snapshot('HIDDEN','D','B'));assertBossesHidden()
            after.graph.adjacency.A={'C','D'};render(after)
            assert(mp.BossMarkerTimerId==0,'new sighting animated an undisclosed origin')
            local nextRun=snapshot('HIDDEN','C','A');nextRun.graph.adjacency.A={'C','D'}
            render(nextRun);assert(mp.BossMarkerTimerId>0)
            nextRun.environment.hiddenBossHealth.defeated=true;render(nextRun)
            assertBossesHidden();assert(mp.BossMarkerTimerId==0)
            assert(bossAt('C').UITransformComponent.anchoredPosition.x==0)
            nextRun.environment.hiddenBossHealth.defeated=false;render(nextRun);render(after)
            local stale=timers[mp.BossMarkerTimerId];assert(stale~=nil)
            mp:ResetBossMarkerMotion()
            assert(mp.BossMarkerTimerId==0 and bossAt('D').UITransformComponent.anchoredPosition.x==0)
            render(nextRun);assert(mp.BossMarkerTimerId==0,'new screen inherited old boss history')
            render(after);local timer=mp.BossMarkerTimerId;local position=bossAt('D').UITransformComponent.anchoredPosition.x
            stale();assert(mp.BossMarkerTimerId==timer and bossAt('D').UITransformComponent.anchoredPosition.x==position)
            bossAt('D').EnabledInHierarchy=false;at(_UtilLogic.ElapsedSeconds+.1)
            assert(mp.BossMarkerTimerId==0 and bossAt('D').UITransformComponent.anchoredPosition.x==0)
        ''')

    def test_two_bosses_retarget_from_inflight_positions_and_restore_pooled_anchors(self):
        self.setup_moving_boss_map()
        self.h.lua.execute('''
            local run=snapshot('HIDDEN','C','A');run.graph.adjacency.A={'C','D'}
            run.environment.dimensionalInvader={nodeId='D',active=true,hpPercent=80,monsterId='dim-boss'}
            render(run)
            run.graph.hiddenBossNodeId='D';run.environment.dimensionalInvader.nodeId='C';render(run)
            local timer=mp.BossMarkerTimerId;assert(timer>0)
            at(100.1)
            local hiddenX=100+bossAt('D').UITransformComponent.anchoredPosition.x
            local dimX=bossAt('C').UITransformComponent.anchoredPosition.x
            run.graph.hiddenBossNodeId='C';run.environment.dimensionalInvader.nodeId='D';render(run)
            assert(math.abs(bossAt('C').UITransformComponent.anchoredPosition.x-hiddenX)<.001)
            assert(math.abs(100+bossAt('D').UITransformComponent.anchoredPosition.x-dimX)<.001)
            assert(mp.BossMarkerTimerId==timer,'one shared timer should own both motions')
            at(100.53)
            assert(mp.BossMarkerTimerId==0 and next(timers)==nil)
            assert(bossAt('C').UITransformComponent.anchoredPosition.x==0)
            assert(bossAt('D').UITransformComponent.anchoredPosition.x==0)
        ''')

    def test_clear_presentation_timers_releases_walk_observation_and_boss_motion(self):
        # This map-cleanup fixture must include the current delegated minigame cancellation port.
        self.h.lua.execute('_ManualExplorationMiniGameTimingLogic={Cancel=function() end}')
        self.setup_moving_boss_map()
        self.h.load_class('ManualExplorationRequestPollSupportLogic', {'SupportClearPresentationTimers'})
        self.h.lua.execute('''
            local run=snapshot('HIDDEN','C','A');render(run)
            run.graph.adjacency.A={'C','D'};run.graph.hiddenBossNodeId='D';render(run)
            assert(mp.BossMarkerTimerId>0)
            run.presentationObservationNodeId='A';run.presentationBossObservation={C={visible=true}}
            local context={GetManual=function() return run end}
            for _,prefix in ipairs({'Marker','RivalAnimation','Activity','MiniGame','EncounterScene'}) do
                context['Get'..prefix..'TimerId']=function() return 0 end
                context['Set'..prefix..'TimerId']=function(v) assert(v==0) end
            end
            _ManualExplorationRequestPollSupportLogic.GetContext=function() return context end
            _ManualExplorationRequestPollSupportLogic:SupportClearPresentationTimers('default')
            assert(run.presentationObservationNodeId==nil and run.presentationBossObservation==nil)
            assert(mp.BossMarkerTimerId==0 and next(timers)==nil and next(mp.BossMarkerStates)==nil)
            assert(bossAt('D').UITransformComponent.anchoredPosition.x==0)
        ''')

    def test_dimensional_lifecycle_and_main_boss_withdrawal_invalidate_graph_cache(self):
        self.h.lua.execute('''
            local run,party=markerRun()
            local signature=function() return _ManualExplorationMapGraphPresenterLogic:BuildGraphRenderSignature(run,party,{}) end
            run.environment.dimensionalInvader={active=true,defeated=false,nodeId='B',hpPercent=80}
            local before=signature();run.environment.dimensionalInvader.active=false
            assert(signature()~=before,'despawn without HP change must repaint')
            before=signature();run.environment.dimensionalInvader.defeated=true
            assert(signature()~=before,'defeat without HP change must repaint')
            before=signature();run.environment.invasionActive=true
            assert(signature()~=before,'invasion must hide the withdrawn main boss')
        ''')

    def test_current_shared_and_legacy_combat_states_disclose_only_boolean(self):
        self.h.lua.execute("""
        local env={bossHp=800,bossMaxHp=1000,bossSession={status='ENGAGED'},
            bossEncounters={main={bossKind='MAIN',state='ENGAGED',
                participantsByParty={secret={active=true,state='ENGAGED',privateAccount='hidden'}}},
                hidden={bossKind='HIDDEN',state='ENGAGED',participantsByParty={old={active=false,state='ENGAGED'}}}},
            hiddenBoss={active=true,hp=500,maxHp=1000,encounterState='ENGAGED'}}
        local projector=_PlayerRunStateClientProjectionSupportLogic
        local p=projector:ProjectClientEnvironment(env)
        assert(p.bossHealth.engaged and not p.hiddenBossHealth.engaged)
        assert(p.bossHealth.hpPercent==80 and p.bossEncounters==nil)
        env.bossEncounters.main.participantsByParty.secret.active=false
        assert(not projector:ProjectClientEnvironment(env).bossHealth.engaged,
            'historical/stale legacy participants must not keep shared combat lit')
        env.bossEncounters=nil
        assert(projector:ProjectClientEnvironment(env).bossHealth.engaged)
        env.bossDefeated=true
        assert(not projector:ProjectClientEnvironment(env).bossHealth.engaged)
        """)

    def test_adjacent_image_and_combat_show_even_when_movement_is_blocked(self):
        self.h.lua.execute("""
        local r,p=markerRun()
        local dto=bossDto(r,p,{})
        assert(dto.bossVisible and dto.bossEngaged and not dto.canMove)
        p.nodeId='B';assert(bossDto(r,p,{}).bossVisible)
        p.nodeId='C';assert(not bossDto(r,p,{}).bossVisible and not bossDto(r,p,{}).bossEngaged)
        p.nodeId='A';r.environment.bossHealth.defeated=true
        dto=bossDto(r,p,{B=true})
        assert(not dto.bossVisible and not dto.bossEngaged and dto.bossDefeated)
        assert(not _ManualExplorationMapViewPolicyLogic:BuildBossNodeHealth(r,p,'H','BOSS').visible)
        """)

    def test_engagement_alone_invalidates_graph_cache(self):
        self.h.lua.execute("""
        local r,p=markerRun();local presenter=_ManualExplorationMapGraphPresenterLogic
        local before=presenter:BuildGraphRenderSignature(r,p,{B=true})
        r.environment.bossHealth.engaged=false
        assert(before~=presenter:BuildGraphRenderSignature(r,p,{B=true}))
        """)

    def test_actual_boss_identity_projection_and_cache_do_not_copy_private_state(self):
        self.h.lua.execute('''
            local env={bossMonsterId='old-main',hiddenBoss={monsterId='old-hidden'},
                dimensionalBoss={monsterId='old-dim',active=true,nodeId='C',hp=60,maxHp=100},
                bossEncounters={main={bossKind='MAIN',monsterId='session-main',runtime={private=true}},
                    hidden={bossKind='HIDDEN',monsterId='session-hidden',contributionLedger={private=true}},
                    dim={bossKind='DIMENSIONAL',monsterId='session-dim'}}}
            local before=_HttpService:JSONEncode(env)
            local projected=_PlayerRunStateClientProjectionSupportLogic:ProjectClientEnvironment(env)
            assert(projected.bossHealth.monsterId=='session-main')
            assert(projected.hiddenBossHealth.monsterId=='session-hidden')
            assert(projected.dimensionalInvader.monsterId=='session-dim')
            assert(projected.bossEncounters==nil and projected.bossHealth.runtime==nil)
            assert(before==_HttpService:JSONEncode(env),'projection changed authoritative state')
            local r,p=markerRun();r.environment.bossHealth.monsterId='main'
            assert(bossDto(r,p,{}).bossMonsterId=='main')
            local signature=_ManualExplorationMapGraphPresenterLogic:BuildGraphRenderSignature(r,p,{})
            r.environment.bossHealth.monsterId='replacement'
            assert(signature~=_ManualExplorationMapGraphPresenterLogic:BuildGraphRenderSignature(r,p,{}))
            r.environment.hiddenBossHealth.monsterId='hidden';r.environment.hiddenBossHealth.awakened=true
            p.nodeId='H'
            assert(_ManualExplorationMapViewPolicyLogic:BuildBossNodeHealth(r,p,'H','BOSS').monsterId=='hidden')
            r.environment.dimensionalInvader=projected.dimensionalInvader;p.nodeId='C'
            assert(_ManualExplorationMapViewPolicyLogic:BuildBossNodeHealth(r,p,'C','REST').monsterId=='session-dim')
            p.nodeId='A';assert(bossDto(r,p,{}).bossMonsterId=='replacement')
            p.nodeId='C';assert(bossDto(r,p,{}).bossMonsterId=='','remote portrait identity leaked')
        ''')

    def test_before_first_combat_uses_same_boss_candidate_without_mutating_run(self):
        self.h.load_class('PlayerRunStateClientProjectionSupportLogic', {'ProjectClientManual'})
        self.h.lua.execute('''
            local projector=_PlayerRunStateClientProjectionSupportLogic
            projector.BuildClientPartyProjection=function() return {} end
            projector.BuildClientGraphProjection=function() return {graph={}} end
            projector.ProjectClientNodeStates=function() return {} end
            _ManualExplorationProjectionPolicyLogic={ProjectClientCombatDefeat=function() return nil end}
            local lookups=0
            _DungeonContentRepositoryLogic={GetDungeonMonsterPool=function(_,id,role)
                assert(id=='DUN_LOW_FOREST' and role=='BOSS');lookups=lookups+1
                return {{monsterId='actual-forest-boss'}}
            end}
            local manual={dungeonId='DUN_LOW_FOREST',environment={},parties={}}
            local before=_HttpService:JSONEncode(manual)
            local projected=projector:ProjectClientManual(manual)
            assert(projected.environment.bossHealth.monsterId=='actual-forest-boss' and lookups==1)
            assert(before==_HttpService:JSONEncode(manual))
            manual.environment.bossEncounters={main={bossKind='MAIN',monsterId='frozen-boss'}}
            projected=projector:ProjectClientManual(manual)
            assert(projected.environment.bossHealth.monsterId=='frozen-boss' and lookups==1)
        ''')

    def test_remembered_discovery_and_walking_destination_do_not_reveal_boss(self):
        self.h.lua.execute('''
            local r,p=markerRun()
            p.nodeId='C';p.visited.B=true;p.discoveredNodeTypes.B='BOSS'
            assert(not bossDto(r,p,{}).bossVisible,'visited/discovered boss leaked at a remote node')
            p.nodeId='A';r.presentationObservationNodeId='C'
            assert(not bossDto(r,p,{}).bossVisible,'destination leaked before arrival')
            local before=_ManualExplorationMapGraphPresenterLogic:BuildGraphRenderSignature(r,p,{})
            r.presentationObservationNodeId=nil
            assert(bossDto(r,p,{}).bossVisible,'adjacent arrival did not disclose boss')
            assert(before~=_ManualExplorationMapGraphPresenterLogic:BuildGraphRenderSignature(r,p,{}))
            p.nodeId='C'
            assert(not bossDto(r,p,{}).bossVisible,'leaving adjacency retained boss icon')
        ''')

    def test_walk_hides_destination_boss_until_arrival_and_clears_observation(self):
        self.h.load_class('ManualExplorationMapGraphPresenterLogic',{'SupportAnimatePartyMarker'})
        self.h.lua.execute('''
            local r,p=markerRun();r.playerPartyId='P';r.parties={P=p};p.nodeId='A'
            local frame=nil;local presented=false;local rendered=nil
            local avatar={AvatarGUIRendererComponent={FlipX=false}}
            local positions={C=Vector2(0,0),A=Vector2(100,50)}
            local replay=false
            _UtilLogic.ElapsedSeconds=100
            _TimerService={SetTimerRepeat=function(self,callback) frame=callback;return 1 end,ClearTimer=function() end}
            MapleAvatarBodyActionState={Walk='Walk',Stand='Stand'}
            _ClientDisplaySettingsLogic={ShouldLogHotPath=function() return false end,IsReducedMotion=function() return false end}
            _ManualExplorationPresentationCatalogLogic.GetNumber=function() return 1 end
            _ManualExplorationPresentationCatalogLogic.GetSharedWalkReturnSeconds=function() return 1 end
            _ManualExplorationPresentationCatalogLogic.GetSharedMotionTickSeconds=function() return .016 end
            _ManualExplorationPresentationCatalogLogic.GetSharedIdlePlayRate=function() return 1 end
            _ManualExplorationMapPresenterLogic.RenderNodes=function(self,rows)
                for _,row in ipairs(rows) do if row.nodeId=='B' then rendered=row.bossVisible end end
            end
            _ManualExplorationMapPresenterLogic.RenderEdges=function() end
            _ManualExplorationMapPresenterLogic.ArmRevealFade=function() end
            local view={GetMarkerTimerId=function() return 0 end,SetMarkerTimerId=function() end,
                GetNodePosition=function(id) return positions[id] end,ApplyMapCamera=function() end,
                GetManual=function() return r end,SetMapGraphRenderSignature=function() end,
                PlayAvatarBodyState=function(actor,state)
                    if state=='Walk' then assert(actor.AvatarGUIRendererComponent.FlipX) end
                end,GetPartyMarkerAvatar=function() return avatar end,
                GetAutoReplayActive=function() return replay end,GetAutoReplaySpeed=function() return 3 end,
                GetPendingCommandResult=function() return {} end,
                SetPendingCommandResult=function() end,PresentCommandResult=function()
                    assert(r.presentationObservationNodeId==nil)
                    assert(bossDto(r,p,{}).bossVisible);presented=true
                end}
            local presenter=_ManualExplorationMapGraphPresenterLogic
            presenter.GetContext=function() return view end
            presenter:SupportAnimatePartyMarker('default','C','A')
            assert(r.presentationObservationNodeId=='C' and rendered==false and not presented)
            assert(avatar.AvatarGUIRendererComponent.FlipX,'rightward facing must change before walking')
            _UtilLogic.ElapsedSeconds=101;frame()
            assert(presented and r.presentationObservationNodeId==nil)
            assert(avatar.AvatarGUIRendererComponent.FlipX,'arrival must retain facing')
            view.PlayAvatarBodyState=function() end
            replay=true
            presenter:SupportAnimatePartyMarker('default','A','C')
            assert(not avatar.AvatarGUIRendererComponent.FlipX,'leftward replay must face left')
            _UtilLogic.ElapsedSeconds=102;frame()
            assert(not avatar.AvatarGUIRendererComponent.FlipX)
            positions.A=Vector2(0,50)
            presenter:SupportAnimatePartyMarker('default','C','A')
            assert(not avatar.AvatarGUIRendererComponent.FlipX,'vertical move preserves left')
            avatar.AvatarGUIRendererComponent.FlipX=true
            presenter:SupportAnimatePartyMarker('default','A','C')
            assert(avatar.AvatarGUIRendererComponent.FlipX,'vertical move preserves right')
            avatar=nil
            presenter:SupportAnimatePartyMarker('default','A','C')
        ''')

    def test_pooled_badge_resets_on_idle_hidden_and_defeated_states(self):
        self.h.lua.execute("""
        isvalid=function(v) return v~=nil end
        DataRef=function(ruid) return {DataId=ruid} end
        local function entity(children)
            return {Enable=true,GetChildByName=function(_,name) return (children or {})[name] end}
        end
        local badge=entity();badge.TextGUIRendererComponent={Text=''}
        local portrait=entity();portrait.SpriteGUIRendererComponent={}
        portrait.UITransformComponent={RectSize=Vector2(84,84)}
        local fill=entity();fill.UITransformComponent={RectSize=Vector2(92,20)};fill.SpriteGUIRendererComponent={}
        local hpText=entity();hpText.TextGUIRendererComponent={Text=''}
        local bar=entity({HpFill=fill,HpText=hpText});bar.UITransformComponent={RectSize=Vector2(92,20)}
        local marker=entity({CombatBadge=badge,Portrait=portrait,HpBar=bar})
        local node=entity({BossMarker=marker});local presenter=_ManualExplorationMapPresenterLogic
        local dto={bossVisible=true,bossEngaged=true,bossHpPercent=80,bossHpText='80%',bossTier='MAIN',bossMonsterId='actual-main'}
        presenter:ApplyBossNodeMarker(node,dto)
        assert(marker.Enable and portrait.Enable and badge.Enable and badge.TextGUIRendererComponent.Text=='교전 중')
        assert(portrait.SpriteGUIRendererComponent.ImageRUID.DataId=='thumbnail://stand:actual-main')
        assert(portrait.SpriteGUIRendererComponent.Type==ImageType.Simple)
        assert(portrait.SpriteGUIRendererComponent.PreserveSprite==PreserveSpriteType.AspectOnly)
        assert(portrait.UITransformComponent.RectSize.x==84 and portrait.UITransformComponent.RectSize.y==84)
        dto.bossMonsterId='actual-hidden';dto.bossTier='HIDDEN';presenter:ApplyBossNodeMarker(node,dto)
        assert(portrait.SpriteGUIRendererComponent.ImageRUID.DataId=='thumbnail://stand:actual-hidden')
        dto.bossMonsterId='actual-dim';dto.bossTier='DIMENSIONAL';presenter:ApplyBossNodeMarker(node,dto)
        assert(portrait.SpriteGUIRendererComponent.ImageRUID.DataId=='thumbnail://stand:actual-dim')
        dto.bossMonsterId='missing';presenter:ApplyBossNodeMarker(node,dto)
        assert(not portrait.Enable and portrait.SpriteGUIRendererComponent.ImageRUID.DataId=='')
        dto.bossMonsterId='actual-main';presenter:ApplyBossNodeMarker(node,dto)
        dto.bossEngaged=false;presenter:ApplyBossNodeMarker(node,dto)
        assert(not badge.Enable and badge.TextGUIRendererComponent.Text=='')
        dto.bossEngaged=true;dto.bossDefeated=true;presenter:ApplyBossNodeMarker(node,dto)
        assert(not marker.Enable and not portrait.Enable and not badge.Enable and not bar.Enable)
        dto.bossVisible=false;presenter:ApplyBossNodeMarker(node,dto)
        assert(not marker.Enable and not badge.Enable)
        """)


if __name__ == '__main__':
    unittest.main(verbosity=2)
