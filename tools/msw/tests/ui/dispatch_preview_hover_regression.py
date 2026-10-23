"""Authored hover wiring keeps both tooltip levels alive across pointer transfers."""
import csv
import json
import re
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness

class PreviewHover(unittest.TestCase):
    def test_level_ten_previews_share_combat_scaling_for_entire_catalog(self):
        h=create_harness()
        h.load_class('MonsterSkillCatalogLogic', {'BuildMasteryPreview','GetMasteryReferenceDescriptions','Get'})
        h.load_class('SkillMasteryScalingLogic')
        h.load_class('PlayerClientSnapshotProjectorLogic', {'BuildDispatchDataJson'})
        h.load_class('ExpeditionDispatchRosterViewSupportLogic', {'RenderDungeonPreview'})
        h.load_class('MonsterInfoTooltipPresenterLogic', {'BaseSkillDescription'})
        def rows(name):
            with (ROOT/'RootDesk/MyDesk/Data/Catalogs'/name).open(encoding='utf-8-sig',newline='') as f:
                return list(csv.DictReader(f))
        rules={r['skillId']:{'id':r['skillId'],'skillId':r['skillId'],'kind':r['kind'],
            'description':r['description'],'cooldown_sec':float(r['cooldownSec']),
            'parameters':json.loads(r['parametersJson']),
            'previewOmitPattern':r['previewOmitPattern'], 'previewCooldownPattern':r['previewCooldownPattern'],
            'previewCooldownFormat':r['previewCooldownFormat']} for r in rows('MonsterSkillData.csv')}
        curve={int(r['masteryLevel']):{'powerBp':int(r['powerBp']),'sensitiveBp':int(r['sensitiveBp'])}
            for r in rows('SkillMasteryRuleData.csv')}
        runtime={r['ruleId']:int(r['integerValue']) for r in rows('CombatRuntimeRuleData.csv') if r['valueType']=='INTEGER'}
        h.lua.globals().catalog_rules=h.lua.table_from(rules,recursive=True)
        h.lua.globals().curve=h.lua.table_from(curve,recursive=True)
        h.lua.globals().runtime=h.lua.table_from(runtime)
        h.lua.execute('''
            -- a68c9f651: mastery scaling reads exact current curve rows through GetOwnedMasteryLevel.
            _SkillGrowthRuleCatalogLogic={GetMasteryLevel=function(_,level)return curve[level] end,
                GetOwnedMasteryLevel=function(_,level)return curve[level] end}
            _CombatRuntimeCatalogLogic={GetInteger=function(_,key)assert(runtime[key]);return runtime[key]end}
            -- The dispatch DTO also carries the infinite tower block; this preview contract does not read it.
            _InfiniteTowerPresentationLogic={BuildDispatchTowerDto=function()return {schemaVersion=1,available=false} end}
            local c=_MonsterSkillCatalogLogic
            c.Rules=catalog_rules;c.Order={};c.EnsureLoaded=function()return true end
            for id in pairs(c.Rules) do table.insert(c.Order,id) end
            local before=_HttpService:JSONEncode(c.Rules)
            previews=c:GetMasteryReferenceDescriptions()
            assert(c:GetMasteryReferenceDescriptions()==previews,'static preview cache is reused')
            local count=0
            for id,rule in pairs(c.Rules) do
                count=count+1
                assert(previews[id].level==10 and previews[id].description~='')
                assert(c:BuildMasteryPreview(rule,1).description==rule.description,'Lv1 remains neutral')
                if rule.kind=='ACTIVE' then
                    local ticks=math.max(1,math.ceil(rule.cooldown_sec*runtime.MILLISECONDS_PER_SECOND/runtime.STEP_MS))
                    local skill=_SkillMasteryScalingLogic:ScaleHeadlessSkill({cooldownTicks=ticks,
                        effect={kind='MONSTER_STRIKE',parameters=rule.parameters}},10)
                    assert(previews[id].cooldownSec==skill.cooldownTicks*runtime.STEP_MS/runtime.MILLISECONDS_PER_SECOND)
                end
            end
            assert(count==#c.Order and count>0)
            assert(before==_HttpService:JSONEncode(c.Rules),'previews cannot mutate combat source data')
            local function has(id,text)assert(string.find(previews[id].description,text,1,true),id..': '..text)end
            has('skill_monster_mon_orange_mushroom','84.66%')
            has('skill_monster_mon_orange_mushroom','10%') -- range transfer ratio stays fixed
            has('skill_monster_mon_orange_mushroom','20%') -- fixed damage cap stays fixed
            has('skill_monster_mon_slime','48.96%');has('skill_monster_mon_slime','7.5%') -- 36% * Lv10 1.36
            has('skill_monster_boss_dimensional_forest','10.72%')
            has('skill_monster_boss_hidden_stumpy__sap_barrier','9.41%') -- 6.92% * Lv10 1.36
            has('skill_monster_boss_dimensional_ruins__death_pulse','29.14%') -- 21.43% * Lv10 1.36
            has('skill_monster_mon_forest_curse_eye','3.84%') -- 3% * sensitive Lv10 1.28
            has('skill_monster_invader_g1_raider','44.95%') -- each hit, not total damage
            has('skill_monster_boss_crimson_balrog','31.87%')
            has('skill_monster_mon_ruins_samiho_elite','55.17%')
            has('skill_monster_mon_forest_curse_eye_elite','재사용 9.15초')
            has('skill_monster_mon_green_mushroom','22.39%') -- V2 control coefficient does not grow
            has('skill_monster_mon_green_mushroom','3스택')
            has('skill_monster_mon_horned_mushroom','1.4062배')
            assert(not string.find(previews['skill_monster_mon_horned_mushroom'].description,'최종 기본 계수',1,true))
            local projector=_PlayerClientSnapshotProjectorLogic
            projector.SupportProjectCharacterRoster=function()return {}end
            projector.BuildDispatchDungeonPreviews=function()return {}end
            projector.ProjectPendingJobs=function()return {}end
            _CombatDefinitionRepositoryLogic={GetCombatInteger=function()return 10000 end}
            _SquadRuleCatalogLogic={BuildClientRuleSnapshot=function()return {}end}
            -- The projector's dependency barrier sees every core domain readable (no isolation, no protected shell).
            _PersistenceDomainRegistryLogic={ReadIsolationState=function()return {}end,
                GetStorageKeys=function()return {'PlayerCore','Resources','Characters','Inventory','Squads','ActiveRun','PendingJobs'}end}
            _PersistenceResiliencePortLogic={ReadResilienceState=function()return {}end}
            local components={
                ['script.CharacterDataComponent']={GetData=function()return {characters={}}end},
                ['script.PlayerInventoryComponent']={GetData=function()return {}end},
                ['script.SquadDataComponent']={GetData=function()return {squads={}}end},
                ['script.PendingJobComponent']={GetData=function()return {jobs={}}end},
                ['script.PlayerRunStateComponent']={BuildClientSummaryData=function()return {}end},
                ['script.PlayerResourceComponent']={GetData=function()return {}end}}
            local owner={GetComponent=function(_,key)return components[key]end}
            local dispatch=_HttpService:JSONDecode(projector:BuildDispatchDataJson(owner,false))
            assert(dispatch.skillRules==nil and dispatch.monsterSkillMasteryPreviews['skill_monster_mon_orange_mushroom'].level==10)
            local view=_ExpeditionDispatchRosterViewSupportLogic
            view.GetContext=function()return {GetSnapshot=function()return dispatch end}end
            view.HideMonsterDrops=function()end
            _EntityService={GetEntityByPath=function()return nil end}
            view:RenderDungeonPreview('test')
            assert(_MonsterInfoTooltipPresenterLogic.SkillReferenceDescriptions['skill_monster_mon_orange_mushroom'].description
                ==previews['skill_monster_mon_orange_mushroom'].description,'producer and consumer use the dispatch DTO, not bootstrap skillRules')
        ''')

    def test_refine_price_tracks_protection_without_hardcoded_costs(self):
        h=create_harness()
        h.load_class('MagicEngravingUILogic', {'RenderRefineCost','ToggleProtectCheckbox'})
        h.lua.execute('''
            local label={TextGUIRendererComponent={}}
            _EntityService={GetEntityByPath=function()return label end}
            local s=_MagicEngravingUILogic
            s.Snapshot={skillRules={refineGoldCost=10000,protectedRefineGoldCost=50000}}
            s.ProtectDowngrade=false;s.ProtectCheckmark=nil
            s:RenderRefineCost();assert(label.TextGUIRendererComponent.Text=='10000')
            s:ToggleProtectCheckbox();assert(label.TextGUIRendererComponent.Text=='50000')
            s.Snapshot.skillRules.refineGoldCost=12345
            s:ToggleProtectCheckbox();assert(label.TextGUIRendererComponent.Text=='12345')
        ''')

    def test_card_bounds_flip_and_internal_pointer(self):
        h=create_harness()
        h.load_class('MonsterInfoTooltipPresenterLogic', {'Position'})
        h.load_class('ExpeditionDispatchRosterViewSupportLogic', {'IsPointerInside'})
        h.lua.execute('''
            Vector2=setmetatable({zero={x=0,y=0}},{__call=function(_,x,y)return {x=x,y=y}end})
            Vector3=function(x,y,z)return {x=x,y=y,z=z}end
            local parent={RectSize=Vector2(1000,600),Pivot=Vector2(0.5,0.5)}
            local transform={RectSize=Vector2(420,380)}
            local card={Enable=true,UITransformComponent=transform,Parent={UITransformComponent=parent}}
            local cursor=Vector2(950,300)
            _InputService={GetCursorPosition=function()return cursor end}
            _UILogic={ScreenWidth=1920,ScreenHeight=1080,
                ScreenToLocalUIPosition=function(_,p,t)
                    if t==parent then return Vector2(p.x-960,p.y-540) end
                    return Vector2(p.x,p.y)
                end}
            _MonsterInfoTooltipPresenterLogic:Position(card,cursor)
            local p,s=transform.anchoredPosition,transform.UIScale.x
            assert(p.y-transform.RectSize.y*s>cursor.y-540,'bottom row must open above the pointer')
            assert(p.x>=-488 and p.x+420*s<=488 and p.y<=288 and p.y-380*s>=-288)
            cursor=Vector2(50,-100)
            assert(_ExpeditionDispatchRosterViewSupportLogic:IsPointerInside(card))
            cursor=Vector2(421,-100)
            assert(not _ExpeditionDispatchRosterViewSupportLogic:IsPointerInside(card))
            card.Enable=false;cursor=Vector2(50,-100)
            assert(not _ExpeditionDispatchRosterViewSupportLogic:IsPointerInside(card))
        ''')

    def test_stone_copy_and_colored_grade_survive_layout(self):
        h=create_harness()
        h.load_class('MonsterInfoTooltipPresenterLogic', {'ResolveItem','Layout'})
        h.load_class('SkillDescriptionPresenterLogic', {'Fill','ColorizeName','Num'})
        h.load_class('PresentationCopyCatalogLogic', {'FormatText','FormatLegacy'})
        h.load_class('WarehouseItemDialogLogic', {'ConfirmSelection'})
        # 13f36c47d: the confirmation shares the picker's authored awakening range text.
        h.load_class('ExpeditionMaintenanceGrowthItemPolicyLogic', {'AwakeningRequirementText'})
        def copy(path):
            with path.open(encoding='utf-8-sig',newline='') as f:
                return {r['Key']:r['ko'] for r in csv.DictReader(f)}
        data=copy(ROOT/'RootDesk/MyDesk/Data/Catalogs/LocaleCharacterData.csv')
        data.update(copy(ROOT/'RootDesk/MyDesk/Data/Catalogs/LocaleAdventureData.csv'))
        h.lua.globals().copy=h.lua.table_from(data)
        h.lua.execute('''
            Vector2=function(x,y)return {x=x,y=y}end
            _LocalizationService={SmartFormat=function(_,text,...)
                local args={...}
                return (string.gsub(text,'{(%d+)}',function(i)return tostring(args[tonumber(i)+1] or '')end))
            end}
            _PresentationCopyCatalogLogic.Text=function(_,k)return copy[k] or k end
            _GrowthItemCatalogLogic={ItemName=function()return '스킬석' end,ItemIconRuid=function()return 'icon' end,
                ItemDescription=function()return copy['ui.growthitem.skill_stone.desc'] end}
            _MonsterSkillCatalogLogic={Get=function()return {id='test',name='대지의 철권',grade='LEGENDARY',description='Lv1 원본',
                previewCooldownPattern='재사용%s+(%d+%.?%d*)초'}end}
            _MonsterInfoTooltipPresenterLogic.SkillReferenceDescriptions={test={description='스킬 효과 136%. 재사용 18.35초.',level=10,cooldownSec=18.35,cooldownInDescription=true}}
            _ItemGradePresentationLogic={GradeColorHex=function()return '#904ECB' end}
            local r=_MonsterInfoTooltipPresenterLogic:ResolveItem({}, {kind='SKILL_STONE',templateId='skill_stone.test'})
            assert(string.find(r.body,'대원에게 해당 스킬을 익히게 할 수 있는 돌입니다.',1,true))
            assert(string.find(r.body,'스킬 이름: 대지의 철권 ',1,true))
            assert(string.find(r.body,'(전설)</color>',1,true) and string.find(r.body,'<color=',1,true))
            assert(not string.find(r.body,'환급',1,true) and not string.find(r.body,'숙련의 돌',1,true))
            assert(string.find(r.body,'스킬 효과',1,true))
            assert(string.find(r.body,'숙련도 Lv.10 기준',1,true))
            assert(string.find(r.body,'136%',1,true) and not string.find(r.body,'Lv1 원본',1,true))
            assert(string.find(r.body,'쿨타임 : 18.4s',1,true))
            assert(not string.find(r.body,'재사용',1,true) and not string.find(r.body,'마다',1,true))
            local children={}
            for _,k in ipairs({'Title','Grade','Level','Description','Divider','Icon','IconFrame'}) do
                children[k]={Enable=true,UITransformComponent={},TextGUIRendererComponent={Text='',GetPreferredHeight=function()return 180 end}}
            end
            children.Description.TextGUIRendererComponent.Text=r.body
            local card={UITransformComponent={},GetChildByName=function(_,k)return children[k] end}
            _MonsterInfoTooltipPresenterLogic:Layout(card)
            assert(children.Description.TextGUIRendererComponent.Text==r.body,'layout must preserve colored grade')
            local controls={}
            local dialog=_WarehouseItemDialogLogic
            dialog.Stage='PICKER';dialog.SelectedIndex=1;dialog.Mode='USE';dialog.TargetCharacterId='member'
            dialog.ResolveUseSlot=function()return {usable=true,kind='SKILL_STONE',name='스킬석'}end
            dialog.GetContext=function()return {GetSnapshot=function()return {}end}end
            dialog.Copy=function()return '스킬석을 사용하시겠습니까?' end
            dialog.Control=function(_,key)
                controls[key]=controls[key] or {UITransformComponent={},TextGUIRendererComponent={GetPreferredHeight=function()return 200 end}}
                return controls[key]
            end
            _ExpeditionMaintenanceRosterPolicyLogic={CharacterNameById=function()return '대원' end}
            dialog:ConfirmSelection()
            assert(dialog.Stage=='CONFIRM')
            assert(string.find(controls['Confirm/Window/Message'].TextGUIRendererComponent.Text,copy['ui.skillstone.use_notice'],1,true))
            assert(controls['Confirm/Window'].UITransformComponent.RectSize.y==402)
            dialog.Stage='PICKER'
            dialog.ResolveUseSlot=function()return {usable=true,kind='AWAKENING',itemId='awakening_stone_low',name='각성석'}end
            dialog.GetContext=function()return {GetSnapshot=function()return {skillRules={awakeningRules={{stoneId='awakening_stone_low',potentialMin=0,potentialCap=80}}}}end}end
            dialog:ConfirmSelection()
            assert(string.find(controls['Confirm/Window/Message'].TextGUIRendererComponent.Text,'80 미만',1,true))
        ''')

    def test_crossing_popup_and_item_card_cancels_pending_hide(self):
        h=create_harness()
        h.load_class('ExpeditionDispatchRosterViewSupportLogic', {'WireExplorationPreview','BindInfoHover','ScheduleInfoTooltipHide'})
        h.lua.execute('''
            UITouchEnterEvent='enter';UITouchExitEvent='exit';ButtonStateChangeEvent='state'
            ButtonState={Hover=1,Normal=0};timers={}
            _TimerService={SetTimerOnce=function(_,fn)table.insert(timers,fn)end}
            local function node()
                return {Id=tostring({}),Enable=false,events={},
                    ConnectEvent=function(self,key,fn)self.events[key]=fn;return fn end,
                    GetChildByName=function()return nil end}
            end
            local boss,popup,info,row=node(),node(),node(),node()
            local skills,slot,touch,close=node(),node(),node(),node()
            popup.GetChildByName=function(_,name)
                if name=='Skills' then return skills elseif name=='Close' then return close end
            end
            skills.GetChildByName=function(_,name)if name=='Slot1' then return slot end end
            slot.GetChildByName=function(_,name)if name=='TouchArea' then return touch end end
            _EntityService={GetEntityByPath=function(_,p)
                if string.match(p,'/DungeonInfo/Boss$') then return boss end
                if string.match(p,'/DropPopup$') then return popup end
                if string.match(p,'/InfoTooltip$') then return info end
            end}
            _UIScreenStateLogic={BindClick=function(_,_,entity,fn)if entity then entity.events.click=fn end end}
            local s=_ExpeditionDispatchRosterViewSupportLogic
            s.RegisteredContexts={test={GetHandles=function()return {}end}}
            s.IsPointerOverPreview=function()return false end
            s.IsPointerInside=function()return false end
            s.ShowMonsterDrops=function(self,_,_,pinned)
                assert(pinned==true)
                self._T.dropPinned=pinned
                self._T.dropExitSerial=(self._T.dropExitSerial or 0)+1
                popup.Enable=true
            end
            s.HideMonsterDrops=function()popup.Enable=false end
            s.HideInfoTooltip=function()info.Enable=false end
            local paints=0
            s.ShowPreviewItem=function(_,index)assert(index==2);info.Enable=true;paints=paints+1 end
            local skillPaints=0
            s.ShowPreviewSkill=function(_,index)assert(index==1);info.Enable=true;skillPaints=skillPaints+1 end
            s:WireExplorationPreview('test')
            touch.events.enter();slot.events.enter()
            assert(info.Enable and skillPaints==1,'the actual skill hit area opens on hover, with no click')
            info.Enable=false
            assert(boss.events.enter==nil and boss.events.exit==nil,'monster hover never opens the drop table')
            boss.events.click();assert(popup.Enable)
            popup.events.exit();local pending=#timers
            info.events.enter();timers[pending]();assert(popup.Enable)
            s._T.dropRowIndex={[tostring(row.Id)]=2}
            s:BindInfoHover({},row,'ITEM',0)
            row.events.enter();assert(info.Enable)
            row.events.state({state=ButtonState.Hover});row.events.enter()
            assert(paints==1,'duplicate hover must not repaint or move an open item card')
            row.events.exit();pending=#timers
            info.events.enter();timers[pending]();assert(info.Enable)
            info.events.exit()
            timers[#timers-1]();timers[#timers]()
            assert(not info.Enable and popup.Enable,'click-opened drop table stays open when the pointer leaves')
            close.events.click();assert(not popup.Enable)
        ''')

if __name__=='__main__':unittest.main(verbosity=2)
