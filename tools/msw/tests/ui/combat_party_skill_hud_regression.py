"""Combat skill rows + side cast feed; native UI doubles, not Maker proof.

2026-10-13: the battle screen no longer shows the top-left portrait/HP cards. Local members' active skills
(clockwise cooldown) sit in a row under their card in the live analysis panel; rival expedition skills stay
under the rival HUD portraits.
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from native_localization_test_support import install_native_localization
import combat_status_icon_regression as status_icons


class PartySkillHud(unittest.TestCase):
    def setUp(self):
        status_icons.StatusIcons.setUp(self)
        install_native_localization(self.h)
        self.h.load_class('SkillDescriptionPresenterLogic', only={'Num', 'Fill', 'ColorizeName'})
        self.h.load_class('ItemGradePresentationLogic', only={'GradeColorHex'})
        self.h.load_class('MonsterInfoTooltipPresenterLogic', only={'PaintCooldown', 'ShowSkillEntry',
            'ShowSkill', 'BaseSkillDescription', 'GradeLine', 'SkillIconRuid'})
        self.h.load_class('PartyStatusHudSinkLogic', only={'MapReplayUnit', 'LiveAnalysisSkillRow'})
        self.lua = self.h.lua
        self.lua.execute('''
            ImageType.Filled=3;FillMethodType={Radial360=3}
            ButtonClickEvent='click'
            MapleAvatarBodyActionState={Stand=0}
            local baseEntity=entity
            -- dc769dffb: the HUD layout measures the HP label's gauges through their pivot.
            function entity() local e=baseEntity() e.UITransformComponent.anchoredPosition=Vector2(0,0)
                e.UITransformComponent.Pivot=Vector2(.5,.5) return e end
            nodes={['']=entity(),['/Tooltip']=entity()}
            for _,side in ipairs({'Party','Enemy'}) do
                local feed=nodes[''].children['CastFeed'..side] or nodes['']:GetChildByName('CastFeed'..side)
                feed.UITransformComponent.anchoredPosition=Vector2(side=='Party' and 12 or -12,-330)
                for i=1,5 do feed:GetChildByName('Card'..i).CanvasGroupComponent={GroupAlpha=1} end
            end
            function p:Find(path) return nodes[path] end
            function p:Panel() end
            function p:CanInspect() return self.Active end
            _ExpeditionPresentationUILogic={PlayClick=function() end}
            _CombatReplayDirectorLogic={Speed=1,CursorTick=0}
            p:Install({GetReplaySpeed=function() return _CombatReplayDirectorLogic.Speed end,
                SetReplaySpeed=function(v) _CombatReplayDirectorLogic.Speed=v end,
                GetReplayCursor=function() return _CombatReplayDirectorLogic.CursorTick end,
                GetStartPending=function() return false end,GetOutroStarted=function() return false end})
            _ExpeditionPresentationRuleCatalogLogic={IsReplaySpeedSupported=function() return true end}
            reduced=false
            _ClientDisplaySettingsLogic={IsReducedMotion=function() return reduced end}
            applied={}
            _AvatarAppearanceUILogic={Apply=function(_,avatar,appearance) table.insert(applied,appearance) end}
            _AvatarMotionPresenterLogic={PlayBodyActionState=function() end}
            _SkillSourceCatalogLogic={GetFirstJobPresentation=function() return nil end}
            _PresentationAssetCatalogLogic.GetSkillVisual=function(_,id)
                return skillRows[id] or stageRows[id]
            end
            _MonsterInfoTooltipPresenterLogic.Apply=function(_,panel,icon,name,kind,state,body)
                tooltip={panel=panel,icon=icon,name=name,kind=kind,state=state,body=body}
            end
            _MonsterInfoTooltipPresenterLogic.Show=function(_,panel) panel.Enable=true end
            hudNodes={}
            function _PartyStatusHudPresenterLogic:GetEntity(path)
                if not hudNodes[path] then hudNodes[path]=entity() end
                return hudNodes[path]
            end
            _EntityService={GetEntityByPath=function(_,path) return _PartyStatusHudPresenterLogic:GetEntity(path) end}
            hudSlots={C01={side='player',index=1},C02={side='player',index=2},M01={side='rival',index=1}}
            _PartyStatusHudSinkLogic.Handlers={mapReplayUnit=function(id,rival)
                local slot=hudSlots[id]
                if slot==nil or (slot.side=='rival')~=rival then return nil end
                return slot
            end}
            function card(side,index) return _PartyStatusHudPresenterLogic:GetEntity(_PartyStatusHudPresenterLogic:MemberRootPath(side,index)) end
            -- Local members resolve their row through the live analysis panel (CombatLiveAnalysisUILogic.SkillRow).
            function analysisRow(index) return _PartyStatusHudPresenterLogic:GetEntity('/ui/PartyStatusHudUI/ScreenRoot/LiveAnalysis/Panel/Row'..index..'/Skills') end
            analysisMembers={C01=1,C02=2}
            _PartyStatusHudSinkLogic.LiveAnalysisHandlers={skillRow=function(id)
                local index=analysisMembers[id]
                return index~=nil and analysisRow(index) or nil
            end}
            function skillRow(side,index)
                if side=='player' then return analysisRow(index) end
                return card(side,index):GetChildByName('Skills')
            end
            function skillSlot(index,side,member) return skillRow(side or 'player',member or 1):GetChildByName('Skill'..index) end
            hudTooltip=_PartyStatusHudPresenterLogic:GetEntity('/ui/PartyStatusHudUI/ScreenRoot/BossSkillTooltip')
            p:Begin({stepSeconds=.05})
            function party(id,skills,effects)
                local record={team='PARTY',avatar=true,displayName='대원 '..id,dead=false,hpText=entity(),entity=entity()}
                p:Spawn({unitId=id,appearance={face=id},inspection={skills=skills or {},effects=effects or {},stats={}}},record)
                return record
            end
            function enemy(id,boss,avatar,skills)
                -- Placement records always carry vitals; the selected panel prints them on every refresh.
                local record={team=avatar and 'ENEMY' or 'MONSTER',avatar=avatar==true,boss=boss,displayName='적 '..id,dead=false,
                    hp=100,maxHp=100,mp=0,maxMp=3,
                    hpText=entity(),entity=entity(),visual={stand='0123456789abcdef0123456789abcdef'}}
                p:Spawn({unitId=id,inspection={skills=skills or {},effects={}}},record)
                return record
            end
            activeId='skill_monster_mon_evil_eye'
            passiveMonsterId='skill_monster_mon_slime'
            passiveId='unique_v2_venom_s3'
            uniqueActiveId='unique_v2_vitality_s1'
            feed=_CombatSkillCastFeedPresenterLogic
            function feedCards(side)
                local result={}
                for _,c in ipairs(feed.Cards) do if c.side==side then table.insert(result,c) end end
                return result
            end
        ''')

    def test_skill_cooldown_in_analysis_row_tracks_replay_ticks_projection_and_death(self):
        self.lua.execute('''
            actor=party('C01',{{skillId=activeId,readyTick=100,durationTicks=100}})
            local slot=skillSlot(1)
            assert(skillRow('player',1).Enable,'active skills show in the analysis row')
            assert(p.HudRows[card('player',1):GetChildByName('Skills').Id]==nil,'the hidden HUD portrait card gets no skills')
            assert(slot.Enable and slot:GetChildByName('Icon').SpriteGUIRendererComponent.ImageRUID==skillRows[activeId].iconRuid)
            assert(slot:GetChildByName('CooldownText').TextGUIRendererComponent.Text=='5')
            _CombatReplayDirectorLogic.CursorTick=60;p:Update(.1,2)
            assert(slot:GetChildByName('Cooldown').SpriteGUIRendererComponent.FillAmount==.4)
            assert(slot:GetChildByName('Cooldown').SpriteGUIRendererComponent.FillClockWise==false,'sector clears clockwise')
            assert(slot:GetChildByName('CooldownText').TextGUIRendererComponent.Text=='2')
            p:Update(0,0)
            assert(slot:GetChildByName('CooldownText').TextGUIRendererComponent.Text=='2','pause keeps the replay deadline')
            p:Apply({type='INSPECTION',tick=60,unitId='C01',inspection={skills={{skillId=activeId,readyTick=70,durationTicks=50}},effects={}}})
            p:Flush()
            assert(slot:GetChildByName('Cooldown').SpriteGUIRendererComponent.FillAmount==.2,'refund replaces deadline and duration')
            _CombatReplayDirectorLogic.CursorTick=70;p:Update(.1,1)
            assert(not slot:GetChildByName('Cooldown').Enable and slot:GetChildByName('CooldownText').TextGUIRendererComponent.Text=='')
            p:Apply({type='INSPECTION',tick=70,unitId='C01',inspection={skills={{skillId=activeId,readyTick=170,durationTicks=100}},effects={}}})
            p:Flush()
            actor.dead=true;p:Refresh()
            assert(not slot:GetChildByName('Cooldown').Enable)
        ''')

    def test_passives_stay_off_the_row_and_rival_status_strip_moves_below_rows(self):
        self.lua.execute('''
            party('C01',{{skillId=passiveId,readyTick=0,durationTicks=0},{skillId=passiveMonsterId,readyTick=0,durationTicks=0}})
            assert(not skillRow('player',1).Enable,'passive-only characters have no skill row')
            local skills={}
            for i=1,4 do skills[i]={skillId=i==4 and uniqueActiveId or activeId,readyTick=0,durationTicks=100} end
            skills[5]={skillId=passiveId,readyTick=0,durationTicks=0}
            p:Apply({type='INSPECTION',tick=1,unitId='C01',inspection={skills=skills,effects={}}})
            p:Flush()
            assert(skillRow('player',1).Enable and skillSlot(4).Enable and not skillSlot(5).Enable)
            local playerStrip=card('player',1):GetChildByName('StatusStrip').UITransformComponent
            assert(playerStrip.anchoredPosition.y==0,'the analysis row never moves the hidden HUD card strip')
            enemy('M01',false,true,skills)
            local strip=card('rival',1):GetChildByName('StatusStrip').UITransformComponent
            assert(skillRow('rival',1).Enable and skillSlot(4,'rival',1).Enable)
            assert(strip.anchoredPosition.y==-166-2*46,'two rival rows push the rival status strip down')
            p:Apply({type='INSPECTION',tick=2,unitId='M01',inspection={skills={skills[5]},effects={}}})
            p:Flush()
            assert(not skillRow('rival',1).Enable and strip.anchoredPosition.y==-164)
        ''')

    def test_monsters_never_claim_a_rival_row_and_unpanelled_members_stay_off_the_hud(self):
        self.lua.execute('''
            enemy('M02',false,false,{{skillId=activeId,readyTick=0,durationTicks=100}})
            assert(p.HudRows[skillRow('rival',2).Id]==nil,'monsters never claim a rival portrait row')
            analysisMembers.C02=nil
            party('C02',{{skillId=activeId,readyTick=0,durationTicks=100}})
            assert(p.HudRows[analysisRow(2).Id]==nil and card('player',2):GetChildByName('Skills').Enable==false,
                'a member without an analysis row keeps the hidden HUD card dark')
        ''')

    def test_hover_uses_hud_tooltip_and_empty_slot_reuse(self):
        self.lua.execute('''
            actor=party('C01',{{skillId=activeId,readyTick=100,durationTicks=100}})
            local slot=skillSlot(1)
            slot.events.enter({})
            assert(hudTooltip.Enable and tooltip.panel==hudTooltip and tooltip.name:find(skillRows[activeId].name,1,true))
            assert(not nodes['/Tooltip'].Enable,'board tooltip would be drawn under the HUD cards')
            assert(tooltip.body:find(skillRows[activeId].description,1,true),'full effect remains in the shared card')
            assert(tooltip.kind:find('등급'),'grade owns the first metadata row')
            assert(tooltip.state==_PresentationCopyCatalogLogic:Text('ui.monster_info.kind_active'),'kind owns the second metadata row')
            assert(tooltip.body:find('5s',1,true),'actual cooldown and readiness remain below the standard description')
            slot.events.exit({});assert(not hudTooltip.Enable)
            slot.events.up({TouchId=1});assert(hudTooltip.Enable)
            actor.dead=true;p:Refresh();assert(tooltip.body:find('사망',1,true))
            actor.dead=false
            p:Apply({type='INSPECTION',tick=0,unitId='C01',inspection={skills={},effects={}}})
            p:Flush()
            assert(not slot.Enable and not hudTooltip.Enable)
            assert(p.Slots[slot.Id].skill==nil,'empty recycled slot must lose its old tooltip identity')
        ''')

    def test_stop_hides_rows_releases_handlers_and_has_no_left_panel(self):
        self.lua.execute('''
            party('C01',{{skillId=activeId,readyTick=0,durationTicks=100}})
            party('C02',{{skillId=activeId,readyTick=0,durationTicks=100}})
            assert(skillRow('player',2).Enable)
            skillSlot(1).events.enter({});assert(hudTooltip.Enable)
            assert(nodes['/PartySkills']==nil and p.PartyPage==nil,'the left skill panel is gone')
            p:Stop()
            assert(next(skillSlot(1).events)==nil and not skillRow('player',1).Enable and not skillRow('player',2).Enable)
            assert(not hudTooltip.Enable and #p.PartyOrder==0 and not nodes[''].Enable)
        ''')

    def test_enemy_panel_opens_only_on_selection_and_close_never_restores_boss(self):
        self.lua.execute('''
            nodes['/Boss']=entity();nodes['/Selected']=entity();nodes['/Selected/Action']=entity()
            function p:Panel(name,id) nodes['/'..name].Enable=self.Records[id]~=nil end
            p:Begin({})
            enemy('boss',true);enemy('monster',false)
            assert(not nodes['/Boss'].Enable and not nodes['/Selected'].Enable)
            p:Select('boss')
            assert(nodes['/Selected'].Enable and not nodes['/Boss'].Enable)
            p:Select('monster')
            assert(p.BossId=='boss' and nodes['/Selected'].Enable and not nodes['/Boss'].Enable)
            nodes['/Selected/Action'].events.click({})
            assert(p.SelectedId=='' and not nodes['/Boss'].Enable and not nodes['/Selected'].Enable)
            p:Refresh();assert(not nodes['/Boss'].Enable and not nodes['/Selected'].Enable)
            p:Select('boss');p:Begin({})
            assert(p.SelectedId=='' and not nodes['/Boss'].Enable and not nodes['/Selected'].Enable)
        ''')

    def test_cast_cards_mirror_by_team_dedupe_and_skip_passives(self):
        self.lua.execute('''
            party('C01',{});enemy('boss',true);enemy('M01',false,true)
            p:OnSkillCast('C01',uniqueActiveId,10)
            p:OnSkillCast('C01',uniqueActiveId,10)
            assert(#feedCards('Party')==1,'one card per committed cast')
            local ally=feedCards('Party')[1].entity
            assert(ally.Enable and ally:GetChildByName('SkillName').TextGUIRendererComponent.Text==stageRows[uniqueActiveId].name)
            assert(ally:GetChildByName('Caster').TextGUIRendererComponent.Text=='대원 C01')
            assert(ally:GetChildByName('IconFrame'):GetChildByName('Icon').SpriteGUIRendererComponent.ImageRUID==stageRows[uniqueActiveId].iconRuid)
            local portrait=ally:GetChildByName('PortraitFrame'):GetChildByName('Portrait')
            assert(portrait:GetChildByName('Avatar').Enable and applied[1].face=='C01' and not portrait:GetChildByName('Monster').Enable)
            assert(ally.UITransformComponent.anchoredPosition.x<0,'ally card enters from the left edge')
            p:OnSkillCast('boss',activeId,11)
            local foe=feedCards('Enemy')[1].entity
            assert(foe.UITransformComponent.anchoredPosition.x>0,'enemy card enters from the right edge')
            local monster=foe:GetChildByName('PortraitFrame'):GetChildByName('Portrait'):GetChildByName('Monster')
            assert(monster.Enable and monster.SpriteGUIRendererComponent.ImageRUID=='thumbnail://0123456789abcdef0123456789abcdef')
            p:OnSkillCast('M01',activeId,12)
            assert(#feedCards('Enemy')==2,'rival expedition casters use the right feed')
            p:OnSkillCast('boss',passiveMonsterId,13);p:OnSkillCast('C01',passiveId,13)
            assert(#feedCards('Enemy')==2 and #feedCards('Party')==1,'passives never announce a cast')
        ''')

    def test_cast_cards_queue_push_up_fade_pause_and_recycle(self):
        self.lua.execute('''
            party('C01',{})
            p:OnSkillCast('C01',activeId,1)
            local first=feedCards('Party')[1]
            p:Update(.2*2,2)
            assert(math.abs(first.age-.2)<1e-9,'feed time is real time at every replay speed')
            p:Update(.1,1)
            assert(first.entity.UITransformComponent.anchoredPosition.x==0,'slide-in completes')
            local y1=first.entity.UITransformComponent.anchoredPosition.y
            p:Update(.5,1)
            assert(first.entity.UITransformComponent.anchoredPosition.y>y1,'card drifts upward')
            assert(first.entity.CanvasGroupComponent.GroupAlpha<1,'card fades while rising')
            p:OnSkillCast('C01',activeId,2)
            local second=feedCards('Party')[2]
            assert(first.rank==1 and second.rank==0,'new card enters below and pushes the older one up')
            for i=1,30 do p:Update(1/60,1) end
            assert(first.entity.UITransformComponent.anchoredPosition.y>second.entity.UITransformComponent.anchoredPosition.y+80)
            local age=second.age
            p:Update(.5,0);assert(second.age==age,'paused replay freezes the feed')
            p:Update(2,1)
            assert(#feedCards('Party')==0 and not first.entity.Enable and not second.entity.Enable,'cards vanish after ~2s')
            for tick=10,15 do p:OnSkillCast('C01',activeId,tick) end
            assert(#feedCards('Party')==5,'five pooled cards; the oldest is recycled for the newest cast')
            p:ClearSkillCasts()
            assert(#feed.Cards==0)
        ''')

    def test_enemy_feed_steps_left_of_open_detail_panel_and_reduced_motion(self):
        self.lua.execute('''
            nodes['/Boss']=entity();nodes['/Boss'].Enable=false
            enemy('boss',true)
            local feedEntity=nodes[''].children.CastFeedEnemy
            p:Update(0.016,1)
            assert(feedEntity.UITransformComponent.anchoredPosition.x==-12)
            nodes['/Boss'].Enable=true;p:Update(0.016,1)
            assert(feedEntity.UITransformComponent.anchoredPosition.x==-12-492)
            reduced=true
            p:OnSkillCast('boss',activeId,3)
            local c=feedCards('Enemy')[1]
            assert(c.entity.UITransformComponent.anchoredPosition.x==0,'reduced motion: no slide')
            p:Stop()
            assert(feedEntity.UITransformComponent.anchoredPosition.x==-12 and not c.entity.Enable)
        ''')

    def test_builder_hud_rows_feeds_and_no_left_panel(self):
        script = '''
            const assert=require('node:assert/strict');
            const {UIBuilder}=require('./tools/msw/builders/lib/project_ui_builder.cjs');
            const ext='.'+'ui';
            const b=UIBuilder.read('ui/ExpeditionPresentationUI'+ext);
            const board='SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame';
            const root=board+'/Inspection';
            const transform=(x,p)=>x.getComponent(p,'MOD.Core.UITransformComponent');
            assert.equal(b.find(root+'/PartySkills'),null);
            assert.equal(transform(b,root+'/Boss').AnchorsMin.x,1);
            for (const [side,anchor] of [['Party',0],['Enemy',1]]) {
              const feed=root+'/CastFeed'+side;
              assert.equal(transform(b,feed).AnchorsMin.x,anchor);
              for(let i=1;i<=5;i++){
                const card=feed+'/Card'+i;
                assert.ok(b.getComponent(card,'MOD.Core.CanvasGroupComponent'));
                for(const child of ['PortraitFrame/Portrait/Avatar','PortraitFrame/Portrait/Monster','IconFrame/Icon','Caster','SkillName'])
                  assert.ok(b.find(card+'/'+child),card+'/'+child);
              }
            }
            const hud=UIBuilder.read('ui/PartyStatusHudUI'+ext);
            for (const side of ['PlayerPartyRoot','RivalPartyRoot']) for(let m=1;m<=3;m++) for(let j=1;j<=6;j++) {
              const slot='ScreenRoot/'+side+'/Member'+m+'/Skills/Skill'+j;
              assert.equal(transform(hud,slot).RectSize.x,42);
              assert.ok(hud.find(slot+'/Cooldown'));assert.ok(hud.find(slot+'/CooldownText'));assert.ok(hud.find(slot+'/Icon'));
              assert.ok(hud.getComponent(slot,'MOD.Core.UITouchReceiveComponent'));
            }
            // Local members' skills: a row of six 40px slots in the gap under each analysis card.
            const panel='ScreenRoot/LiveAnalysis/Panel';
            assert.equal(transform(hud,'ScreenRoot/LiveAnalysis').anchoredPosition.y,-24,'toggle takes the old portrait spot');
            for(let m=1;m<=3;m++){
              const row=panel+'/Row'+m, skills=row+'/Skills';
              const rowT=transform(hud,row), skillsT=transform(hud,skills);
              assert.ok(skillsT.anchoredPosition.y<=-rowT.RectSize.y,'skills sit below the card');
              if(m<3){
                const next=transform(hud,panel+'/Row'+(m+1));
                assert.ok(next.anchoredPosition.y<rowT.anchoredPosition.y-rowT.RectSize.y-skillsT.RectSize.y,'next card starts below the skill row');
              }
              for(let j=1;j<=6;j++){
                const slot=skills+'/Skill'+j;
                const t=transform(hud,slot);
                assert.equal(t.RectSize.x,40);assert.equal(t.anchoredPosition.y,0);
                if(j>1)assert.ok(t.anchoredPosition.x>transform(hud,skills+'/Skill'+(j-1)).anchoredPosition.x,'horizontal row');
                assert.ok(hud.find(slot+'/Cooldown'));assert.ok(hud.find(slot+'/CooldownText'));assert.ok(hud.find(slot+'/Icon'));
                assert.ok(hud.getComponent(slot,'MOD.Core.UITouchReceiveComponent'));
              }
            }
            const panelT=transform(hud,panel), last=transform(hud,panel+'/Row3');
            assert.ok(-last.anchoredPosition.y+last.RectSize.y+46<=panelT.RectSize.y,'the panel covers the last skill row');
            assert.equal(b.find(board+'/GridSurface/PartyHPTemplate/InspectionStrip'),null);
            assert.ok(b.listEntities().some(e=>JSON.stringify(e).includes('MonsterHPTemplate/InspectionStrip')));
            console.log(JSON.stringify({passed:true}));
        '''
        result = subprocess.run(['node', '-e', script], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(result.returncode, 0, result.stdout[-1500:] + result.stderr[-1500:])
        self.assertTrue(json.loads(result.stdout.strip().splitlines()[-1])['passed'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
