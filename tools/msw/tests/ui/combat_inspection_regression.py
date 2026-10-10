"""Public inspection/proc contract and client lifetime, using actual authored Lua.

Native renderer/input ports are doubles. This does not claim Maker execution.
"""
import sys
import unittest
import json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "exploration"))
from mlua_test_harness import create_harness
from native_localization_test_support import install_native_localization
import monster_skill_v2_effect_regression as effects
import boss_skill_expansion_regression as bosses


class InspectionProjection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        effects.V2Effects.setUpClass()
        cls.rules=effects.V2Effects.rules

    def setUp(self):
        effects.V2Effects.setUp(self)
        self.h.load_class('UniqueSkillEvolutionRuntimeDomainLogic')
        self.h.lua.execute('''
            q=_CombatInspectionProjectionLogic
            function find(rows,key)
                for _,r in ipairs(rows) do if r.key==key then return r end end
            end
            function procs()
                local n=0
                for _,c in ipairs(cues) do if c.type=='STACK_PROC' then n=n+1 end end
                return n
            end
        ''')

    def test_actual_stats_source_expiry_and_no_aliasing(self):
        self.h.lua.execute('''
            fresh();cast('boss_dimensional_snow__war_roar')
            local expectedAttack,expectedRecovery=a.attack,a.naturalManaRateBp
            assert(expectedAttack>100 and expectedRecovery>0)
            local s=q:Build(a,units,1)
            assert(s.stats.attack==expectedAttack and s.stats.naturalManaRateBp==expectedRecovery)
            local r=find(s.effects,'bonus:skill_monster_boss_dimensional_snow__war_roar:attack:')
            -- war_roar attack bp 3515 (2026-10-03) is not binary-exact: 100*1.3515-100 ~= 35.15.
            assert(r and math.abs(r.values.attack-(expectedAttack-100))<1e-9 and r.sourceId==a.id and r.expireTick==41)
            advance(41)
            local after=q:Build(a,units,41)
            assert(after.stats.attack==100 and after.stats.naturalManaRateBp==0)
            assert(s.stats.attack==expectedAttack and math.abs(r.values.attack-(expectedAttack-100))<1e-9,'snapshot must not alias engine state')
            assert(not find(after.effects,r.key))
        ''')

    def test_snapshot_reads_work_without_the_mutating_status_manager(self):
        self.h.lua.execute('''
            local slow={id='SLOW',magnitudeBp=2000,expireTick=100}
            local bonus={bonuses={attack=5},skillId='ONE',expireTick=100}
            local channels={STATUS={SLOW=slow},BONUS={X=bonus},ARM={},MARK={}}
            local unit={id='SPARSE',alive=true,hp=1,maxHp=1,v2MoveSpeedBp=1000,
                combatStatusState={channels=channels}}
            local before=_HttpService:JSONEncode(unit)
            local manager=_CombatStatusLogic
            _CombatStatusLogic=nil
            local snapshot=q:Build(unit,{unit},1)
            assert(snapshot.stats.v2MoveSpeedBp==-1000)
            assert(find(snapshot.effects,'status:SLOW').values.magnitudeBp==2000)
            assert(find(snapshot.effects,'bonus:X').values.attack==5)
            assert(_HttpService:JSONEncode(unit)==before,'inspection changed sparse status storage')
            _CombatStatusLogic=manager
            for channel,bucket in pairs(channels) do
                assert(manager:Peek(unit,channel)==bucket,'compatibility read changed bucket identity')
            end
        ''')

    def test_move_speed_shows_effective_slow_without_mutating_unit(self):
        # Playtest 2026-10-02: a slow changed movement but the panel kept the stat value.
        self.h.lua.execute('''
            fresh()
            a.v2MoveSpeedBp=1000;a.statuses={SLOW={magnitudeBp=3000,expireTick=99}};a.evolutionSlowBp=500
            local state=a.combatStatusState
            assert(q:Build(a,units,1).stats.v2MoveSpeedBp==-2000)
            assert(a.combatStatusState==state,'projection must not rebind status buckets')
        ''')

    def test_dead_clear_and_hp_only_dedup_and_stable_signature(self):
        self.h.lua.execute('''
            fresh();_HeadlessCombatResultLogic:EvaluateWinner(units,cues,1);local n=#cues
            a.hp=a.hp-10;a.mp=.3;_HeadlessCombatResultLogic:EvaluateWinner(units,cues,2);assert(#cues==n)
            assert(q:Signature({b=2,a=1})==q:Signature({a=1,b=2}))
            cast('boss_hidden_stumpy__sap_barrier');_HeadlessCombatResultLogic:EvaluateWinner(units,cues,3)
            assert(#q:Build(a,units,3).effects>0)
            a.hp=0;a.alive=false;_HeadlessCombatResultLogic:EvaluateWinner(units,cues,4)
            assert(#q:Build(a,units,4).effects==0)
        ''')

    def test_skill_deadlines_snapshot_refunds_and_idle_dedup(self):
        self.h.lua.execute("""
            fresh()
            a.skills={{id='active',cooldownTicks=80},{id='active',cooldownTicks=80}}
            a.cooldownUntil={active=81}; a.cooldownDurations={active=60}
            a.evolutions={{rule={stageSkillId='unique',parameters={cooldownSec=5}},cooldown=101}}
            local before=q:Build(a,units,21)
            assert(#before.skills==2 and before.skills[1].readyTick==81)
            assert(before.skills[1].durationTicks==60 and before.skills[2].readyTick==101)
            _HeadlessCombatResultLogic:EvaluateWinner(units,cues,21);local n=#cues
            _HeadlessCombatResultLogic:EvaluateWinner(units,cues,22);assert(#cues==n,'idle countdown must not emit snapshots')
            a.cooldownUntil.active=61
            a.evolutions[1].cooldown=91
            _HeadlessCombatResultLogic:EvaluateWinner(units,cues,23);assert(#cues>n,'refund must emit new deadline')
            assert(before.skills[1].readyTick==81 and before.skills[2].readyTick==101)
            local after=q:Build(a,units,23)
            assert(after.skills[1].readyTick==61 and after.skills[2].readyTick==91)
        """)

    def test_shared_stacks_burst_only_on_threshold_not_expiry(self):
        self.h.lua.execute('''
            fresh()
            local ctx={id='stack-test',source=a,units=units,cues=cues,tick=1,rule={},rng=rng}
            local op={kind='DECAY',count=3,sec=5,healHpBp=1000,interval=1}
            local effect=_MonsterSkillV2EffectLogic
            effect:Stack(ctx,b,op);effect:Stack(ctx,b,op)
            local row=find(q:Build(b,units,1).effects,'stack:stack-test')
            assert(row.count==2 and row.cap==3 and row.sourceId==a.id and procs()==0)
            effect:Stack(ctx,b,op);assert(procs()==1 and b.v2Stacks['stack-test'].count==0)
            ctx.tick=100;effect:Stack(ctx,b,op);assert(procs()==1 and b.v2Stacks['stack-test'].count==1)
            assert(not find(q:Build(b,units,200).effects,'stack:stack-test'))
        ''')

    def test_owned_evolution_stacks_do_not_merge_casters(self):
        self.h.lua.execute('''
            fresh()
            a.evolutions={{rule={stageSkillId='fire',parameters={stackMax=5,dotBp=1000}},owned={}}}
            a.evolutions[1].owned[b.id]={stacks=2,expire=20}
            local c={id='other',hp=1,alive=true,evolutions={{rule={stageSkillId='fire',parameters={stackMax=5}},owned={}}}}
            c.evolutions[1].owned[b.id]={stacks=4,expire=30};table.insert(units,c)
            local rows=q:Build(b,units,1).effects
            assert(find(rows,'owned:'..a.id..':fire').count==2)
            assert(find(rows,'owned:other:fire').count==4)
            rows=q:Build(b,units,20).effects
            assert(not find(rows,'owned:'..a.id..':fire') and find(rows,'owned:other:fire'))
        ''')

    def test_bomb_mark_consumption_and_strongest_heal_reduction(self):
        self.h.lua.execute('''
            fresh();cast('boss_dimensional_ruins__world_sunder')
            local s=q:Build(b,units,1);local found=false
            for _,r in ipairs(s.effects) do if r.key:sub(1,5)=='bomb:' then found=true;assert(r.expireTick==26) end end
            assert(found)
            b.v2HealingReductionBp=2000;b.evolutionHealReductionBp=3500;b.monsterHealReductionBp=1000
            assert(q:Build(b,units,1).stats.healingReductionBp==3500)
            b.v2Arms={CRITICAL_BASIC={id='x',sourceId=a.id,expireTick=40,charges=1}}
            assert(find(q:Build(b,units,1).effects,'arm:CRITICAL_BASIC'))
            b.v2Arms.CRITICAL_BASIC.charges=0
            assert(not find(q:Build(b,units,1).effects,'arm:CRITICAL_BASIC'))
        ''')


class InspectionClient(unittest.TestCase):
    def setUp(self):
        self.h=create_harness()
        install_native_localization(self.h)
        self.h.load_class('MonsterInfoTooltipPresenterLogic')
        self.h.load_class('SkillStoneIconPresentationLogic', {'Clear'})
        # Refresh lays the HP/status HUD out through the authored art preset owner (identity when unauthored).
        self.h.load_class('CombatVisualPresetCatalogLogic')
        self.h.load_class('CombatVisualPresetLogic')
        # Tooltip icons share the authored item-icon fit port.
        self.h.load_class('ItemIconFitLogic')
        self.h.lua.execute('''
            function isvalid(e) return type(e)=='table' and not e.destroyed end
            function Vector2(x,y) return {x=x,y=y} end
            function Vector3(x,y,z) return {x=x,y=y,z=z} end
            _ClientDisplaySettingsLogic={IsReducedMotion=function() return false end}
            _CombatReplayDirectorLogic={CursorTick=0,Speed=1,SetSpeed=function(self,s) self.Speed=s end}
            _ExpeditionPresentationRuleCatalogLogic={IsReplaySpeedSupported=function(_,s) return s==0.5 or s==1 or s==2 end}
            _UIScreenStateLogic={CurrentLayer='BASE',CurrentScreen='NODE'}
            _UITransitionStatusLogic={IsIdle=function() return true end}
            _SkillLoadoutUILogic={IsOpen=false}
            _SkillLoadoutViewStateLogic={IsOpen=function() return _SkillLoadoutUILogic.IsOpen end}
            _PlacementCombatPresenterLogic={}
            p=_CombatInspectionPresenterLogic;p.Active=true
            p:Install({GetReplaySpeed=function() return _CombatReplayDirectorLogic.Speed end,
                SetReplaySpeed=function(v) _CombatReplayDirectorLogic:SetSpeed(v) end,
                GetReplayCursor=function() return _CombatReplayDirectorLogic.CursorTick end,
                GetStartPending=function() return _PlacementCombatPresenterLogic.StartPending end,
                GetOutroStarted=function() return _PlacementCombatPresenterLogic.OutroStarted end})
            function p:Find() return nil end
            function sprite()
                return {UITransformComponent={},SpriteGUIRendererComponent={},Destroy=function(self) self.destroyed=true end}
            end
        ''')

    def test_expiry_pause_and_two_boss_selection(self):
        self.h.lua.execute('''
            p.Records={b={record={boss=true,dead=false}},a={record={boss=true,dead=false}},n={record={boss=false}}}
            p:NextBoss();assert(p.BossId=='a');p:NextBoss();assert(p.BossId=='b')
            p.Records.b.record.dead=true;p:NextBoss();assert(p.BossId=='a')
            p.Records.a.record.dead=true;p:NextBoss();assert(p.BossId=='')
            local entry={record={dead=false},data={effects={{key='a',kind='STACK',expireTick=10},{key='b',kind='BUFF',expireTick=0}}}}
            p.Tick=9;assert(#p:Effects(entry)==2);p:Update(0,0);assert(p.Tick==9)
            p.Tick=10;assert(#p:Effects(entry)==1)
            entry.record.dead=true;assert(#p:Effects(entry)==0)
        ''')

    def test_proc_pool_pause_speed_cleanup_and_no_damage(self):
        self.h.lua.execute('''
            local e=sprite()
            p.Bursts={{entity=e,start={x=0,y=0},finish={x=100,y=0},elapsed=0,impact=true}}
            p:Update(0,0);assert(p.Bursts[1].elapsed==0 and e.SpriteGUIRendererComponent.PlayRate==0)
            p:Update(.1*4,4);assert(p.Bursts[1].elapsed==.4 and e.UITransformComponent.anchoredPosition.x==100)
            p:ClearBursts();assert(e.destroyed and #p.Bursts==0)
            p.Bursts={{},{},{},{},{},{},{},{}};p:Burst({});assert(#p.Bursts==8)
        ''')

    def test_stop_disconnects_and_resets_portrait_generation(self):
        self.h.lua.execute('''
            local disconnected=0
            local e={DisconnectEvent=function() disconnected=disconnected+1 end}
            p.Connections={{entity=e,event='UP',subscription=1}}
            p.SelectedId='old';p._T['portrait:Selected']='old';p.Slots={x={entity=e}}
            p:Stop();assert(disconnected==1 and not p.Active and p.SelectedId=='' and next(p.Records)==nil)
            assert(p._T['portrait:Selected']==nil and not e.Enable)
            p:Stop();assert(disconnected==1)
        ''')

    def test_mobile_tap_panel_tooltip_overflow_and_replay_reuse(self):
        self.h.lua.execute('''
            local serial=0
            function entity()
                serial=serial+1
                local e={Id=tostring(serial),Enable=true,EnabledInHierarchy=true,children={},events={},
                    UITransformComponent={RectSize=Vector2(190,34),anchoredPosition=Vector2(0,0)},SpriteGUIRendererComponent={},PolygonGUIRendererComponent={},TextGUIRendererComponent={Text='',GetPreferredHeight=function() return 160 end},AvatarGUIRendererComponent={}}
                function e:GetChildByName(name)
                    if not self.children[name] then self.children[name]=entity() end
                    return self.children[name]
                end
                function e:ConnectEvent(kind,callback) self.events[kind]=callback;return callback end
                function e:DisconnectEvent(kind,callback) self.events[kind]=nil end
                return e
            end
            Color=setmetatable({white={}},{__call=function(_,r,g,b,a) return {r=r,g=g,b=b,a=a} end})
            DataRef=function(value) return value end
            PreserveSpriteType={AspectOnly=0}
            ImageType={Simple=0,Filled=3}; FillMethodType={Radial360=4}
            _InputService={GetCursorPosition=function() return Vector2(0,0) end}
            UITouchUpEvent='up';UITouchEnterEvent='enter';UITouchExitEvent='exit';ButtonClickEvent='click'
            _UILogic={SetSiblingIndex=function() end}
            _UIScreenStateLogic={CurrentLayer='BASE',CurrentScreen='NODE'}
            _ExpeditionPresentationUILogic={PlayClick=function() end}
            _MonsterSkillCatalogLogic={GetPresentation=function(_,id) return {name='검증 효과',iconRuid='registered'} end,Get=function() return nil end}
            local nodes={}
            function p:Find(path) if not nodes[path] then nodes[path]=entity() end;return nodes[path] end
            function spawn(id,boss)
                local record={entity=entity(),hpText=entity(),displayName=id,team='MONSTER',boss=boss,dead=false,
                    hp=100,maxHp=100,mp=.5,maxMp=3,avatar=false,visual={stand='registered'}}
                local rows={}
                for i=1,14 do rows[i]={key='stack:'..i,skillId='test',sourceId=id,kind='STACK',count=i,cap=20,expireTick=50,values={attack=5}} end
                p:Spawn({unitId=id,inspection={stats={attack=105,magic=10},effects=rows}},record)
                return record
            end
            p:Begin({stepSeconds=.1})
            local boss=spawn('boss',true);local mob=spawn('mob',false)
            local input=mob.entity:GetChildByName('InspectTarget')
            input.events.up({TouchId=-1});assert(p.SelectedId=='')
            input.events.up({TouchId=1});assert(p.SelectedId=='mob' and p.BossId=='boss')
            assert(p:Find('/Selected'):GetChildByName('Name').TextGUIRendererComponent.Text=='mob')
            local slot=p:Find('/Selected'):GetChildByName('Slot1')
            slot.events.enter({})
            assert(p:Find('/Tooltip').Enable)
            assert(p:Find('/Tooltip'):GetChildByName('Description').TextGUIRendererComponent.Text:find('5초 남음',1,true))
            local overflow=mob.hpText:GetChildByName('InspectionStrip'):GetChildByName('Slot5')
            assert(overflow:GetChildByName('Count').TextGUIRendererComponent.Text=='+10')
            p:Find('/Selected/Page').events.click({});assert(p.Pages.Selected==2)
            p:Apply({type='INSPECTION',unitId='mob',tick=10,inspection={stats={attack=100},effects={}}})
            assert(not slot.Enable and not p:Find('/Tooltip').Enable)
            local row=p:Find('/Selected'):GetChildByName('StatRow1')
            local value=row:GetChildByName('Value').TextGUIRendererComponent
            local arrow=row:GetChildByName('Direction')
            assert(value.Text=='100 (-5)' and value.FontColor.b==.8)
            assert(arrow.Enable and arrow.UITransformComponent.UIRotation.z==180)
            local buff={key='buff',skillId='test',kind='BUFF',count=1,cap=0,expireTick=0}
            local debuff={key='debuff',skillId='test',kind='DEBUFF',count=1,cap=0,expireTick=0}
            p:Apply({type='INSPECTION',unitId='mob',tick=11,inspection={stats={attack=130},effects={buff,debuff}}})
            assert(value.Text=='130 (+25)' and value.FontColor.r==.82)
            assert(arrow.Enable and arrow.UITransformComponent.UIRotation.z==0)
            local down=slot:GetChildByName('Direction')
            local up=p:Find('/Selected'):GetChildByName('Slot2'):GetChildByName('Direction')
            assert(down.Enable and down.UITransformComponent.UIRotation.z==180 and down.PolygonGUIRendererComponent.Color.b==.8)
            assert(up.Enable and up.UITransformComponent.UIRotation.z==0 and up.PolygonGUIRendererComponent.Color.r==.82)
            p:Apply({type='INSPECTION',unitId='mob',tick=12,inspection={stats={attack=105},effects={}}})
            assert(value.Text=='105' and value.FontColor.r==24/255 and not arrow.Enable)
            local harmful={base={healingReductionBp=0,evolutionWeakenBp=1000},data={stats={healingReductionBp=2000,evolutionWeakenBp=0}}}
            assert(p:StatDirection(harmful,'healingReductionBp')==-1 and p:StatDirection(harmful,'evolutionWeakenBp')==1)
            assert(p:StatLine(harmful,'healingReductionBp','',true)==' 20%')
            assert(p:StatDirection({data={stats={attack=10}}},'attack')==0)
            p:Stop();assert(input.events.up==nil and not p:Find('').Enable)
        ''')


class InspectionBattleContract(unittest.TestCase):
    def setUp(self):
        bosses.BossBattleLoop.setUp(self)

    def test_projection_does_not_change_battle_or_rng_and_budget_reserves_end(self):
        run=self.lua.globals().runBoss
        with_projection=json.loads(run('boss_dimensional_ruins'))
        self.lua.execute('''
            savedPublish=_CombatInspectionProjectionLogic.Publish
            _CombatInspectionProjectionLogic.Publish=function() return {} end
        ''')
        without=json.loads(run('boss_dimensional_ruins'))
        self.lua.execute('_CombatInspectionProjectionLogic.Publish=savedPublish')
        for key in ['hp','targetHp','cursor','rng']:
            self.assertEqual(with_projection[key],without[key])
        # Presentation snapshots share the existing degradable tail budget. Authoritative
        # damage/death/mana/outcome events must remain byte-for-byte equal even at that limit.
        is_presentation=self.lua.globals()._HeadlessCombatResultLogic.IsPresentationOnlyCue
        result=self.lua.globals()._HeadlessCombatResultLogic
        critical=lambda rows:[c for c in rows if not is_presentation(result,c['type'])]
        self.assertEqual(critical(with_projection['cues']),critical(without['cues']))
        self.assertTrue(any(c['type']=='INSPECTION' for c in with_projection['cues']))
        print('inspection fixture bytes='+str(len(json.dumps(with_projection,ensure_ascii=False).encode('utf-8')))
              +' cues='+str(len(with_projection['cues'])))
        self.lua.execute('''
            local result=_HeadlessCombatResultLogic
            local get=_CombatRuntimeCatalogLogic.GetInteger
            _CombatRuntimeCatalogLogic.GetInteger=function(self,key)
                if key=='MAX_CUES' then return 12 elseif key=='CUE_CRITICAL_RESERVE' then return 4 end
                return get(self,key)
            end
            result:ResetCueBudget();local list={}
            for i=1,40 do result:PushCue(list,{type='INSPECTION',tick=i}) end
            assert(#list==8 and result:GetDegradedCueCount()==32)
            result:PushCue(list,{type='DAMAGE',tick=41})
            result:PushCue(list,{type='DEATH',tick=41})
            result:PushCue(list,{type='END',tick=41})
            assert(#list==11 and list[11].type=='END' and result:GetDroppedCueCount()==0)
        ''')


if __name__=='__main__': unittest.main(verbosity=2)
