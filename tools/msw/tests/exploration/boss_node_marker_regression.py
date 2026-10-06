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
            'ManualExplorationMapViewPolicyLogic': {'BuildBossNodeHealth', 'BuildNodeDTOs'},
            'ManualExplorationMapGraphPresenterLogic': {'BuildGraphRenderSignature'},
            'ManualExplorationMapPresenterLogic': {'ApplyBossNodeMarker'},
        }.items():
            self.h.load_class(name, methods)
        self.h.lua.execute("""
        Vector2=function(x,y) return {x=x,y=y} end
        Color=setmetatable({white={r=1,g=1,b=1,a=1}},
            {__call=function(_,r,g,b,a) return {r=r,g=g,b=b,a=a} end})
        _SystemTextCatalogLogic={Get=function(_,key) return key end}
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
            _ClientDisplaySettingsLogic={ShouldLogHotPath=function() return false end}
            _ManualExplorationPresentationCatalogLogic.GetNumber=function() return 1 end
            _ManualExplorationPresentationCatalogLogic.GetSharedWalkReturnSeconds=function() return 1 end
            _ManualExplorationPresentationCatalogLogic.GetSharedMotionTickSeconds=function() return .016 end
            _ManualExplorationPresentationCatalogLogic.GetSharedIdlePlayRate=function() return 1 end
            _ManualExplorationMapPresenterLogic.RenderNodes=function(self,rows)
                for _,row in ipairs(rows) do if row.nodeId=='B' then rendered=row.bossVisible end end
            end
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
