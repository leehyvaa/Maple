"""Mastery refund: actual policy, live data, response feedback and confirmation paths."""
import csv
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
sys.path.insert(0, str(ROOT / 'tools/msw/tests'))
from mlua_test_harness import create_harness, lower_compound_assignments
from native_localization_test_support import install_native_localization


class MasteryRefundRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('UIRequestWaitLogic')
        self.h.load_class('SkillChoiceRequestRecoveryLogic')
        self.lua = self.h.lua
        self.h.load_class('SkillGrowthRuleCatalogLogic', {'GetMasteryInvestedExp', 'GetMasteryMaxLevel', 'GetSlotPermission'})
        self.h.load_class('SkillCatalogCodecLogic', {'CopyValue'})
        self.h.load_class('SkillDefinitionCatalogLogic', {'CanonicalUniqueSkillIdAtLevel', 'CanonicalUniqueSkillId',
            'CanonicalSkillId', 'GetUniqueSkill', 'GetSkill'})
        self.h.load_class("SkillRulePresentationLogic")
        self.h.load_class('SkillProjectionDomainLogic', {'PreviewMasteryRefundStones', 'AttachMasteryRefundResult',
            'MasteryRefundPolicyText', 'MasteryRefundAmountText', 'ProjectedSkillId', 'SameProjectedSkill', 'SameProjectedSkillAtLevels'})
        folder = ROOT / 'RootDesk/MyDesk/Data/Catalogs'
        def rows(name):
            with (folder / name).open(encoding='utf-8-sig', newline='') as stream:
                return list(csv.DictReader(stream))
        values = {r['ruleId']: float(r['numberValue']) for r in rows('SkillSystemRuleData.csv') if r['numberValue']}
        levels = [{'level': int(r['masteryLevel']), 'requiredExp': int(r['requiredExp'])}
                  for r in rows('SkillMasteryRuleData.csv')]
        self.lua.globals().values = self.lua.table_from(values, recursive=True)
        self.lua.globals().levels = self.lua.table_from(levels, recursive=True)
        self.lua.globals().permissions = self.lua.table_from({int(r['slotCount']):
            {'activeAllowed': r['activeAllowed']=='true', 'topAllowed': r['topAllowed']=='true'}
            for r in rows('SkillSlotUnlockData.csv')}, recursive=True)
        self.copy = {r['Key']: r for r in rows('LocaleCharacterData.csv')}
        self.localization = install_native_localization(self.h)
        self.lua.globals().masteryPublish = self.h.load_class('UIPresentationEventBusLogic', {'Publish'}).Publish
        self.h.load_class('UIPresentationBridgeSupportLogic', {'Publish'})
        self.lua.execute('''
            -- Native event construction/delivery only; both authored publication layers run.
            masteryEvents={}
            UIPresentationEvent=function() return {} end
            _UserService.LocalPlayer={SendEvent=function(_,event) table.insert(masteryEvents,event) end}
            local cat=_SkillGrowthRuleCatalogLogic
            cat.SystemRules=values cat.MasteryLevels=levels cat.SlotPermissions=permissions
            cat.EnsureLoaded=function() return true end
            cat.GetSystemNumber=function(self,id) return values[id] end
            cat.GetMasteryLevel=function(self,lv) return levels[lv] end
            cat.GetUnlockedSlotCount=function() return 5 end
            _FixedPointMathLogic={BasisPointsFull=function() return 10000 end}
            rules={masteryLevels=levels,masterySwapRefundBp=values.MASTERY_SWAP_REFUND_BP,
                masteryStoneExp=values.MASTERY_STONE_EXP,probabilityBpScale=10000,maxSkillSlots=5}
            Vector2=function(x,y) return {x=x,y=y} end
            _UIScreenRequestSessionLogic={GetOperationsPolicy=function() return {UI_REQUEST_TIMEOUT_SECONDS=12} end}
            _UniqueSkillEvolutionCatalogLogic={GetOwned=function(self,...) return self:Get(...) end,Get=function() return nil end}
        ''')

    def handler(self, name, script, handler):
        matches = list((ROOT / 'RootDesk/MyDesk').rglob(Path(script).name))
        self.assertEqual(len(matches), 1, f'Ambiguous or missing script: {script}')
        source = matches[0].read_text(encoding='utf-8-sig')
        pattern = r'\thandler ' + handler + r'\([^)]*\)\n(.*?)\n\tend'
        body = re.search(pattern, source, re.S).group(1)
        self.lua.globals()[name][handler] = self.lua.eval('function(self,event)\n' +
            lower_compound_assignments(body) + '\nend')

    def test_real_server_and_projected_refunds_match_levels_rounding_and_changed_rules(self):
        self.lua.execute('''
            local expected={0,0,1,2,3,6,9,14,21,30}
            for lv=1,10 do
                assert(_SkillMasteryProgressPolicyLogic:ComputeSwapRefundStones(lv,0)==expected[lv])
                for _,xp in ipairs({0,1,90,99,199,200,399,400}) do
                    assert(_SkillMasteryProgressPolicyLogic:ComputeSwapRefundStones(lv,xp)
                        ==_SkillRulePresentationLogic:PreviewMasteryRefundStones(rules,lv,xp))
                end
            end
            values.MASTERY_SWAP_REFUND_BP=2500 values.MASTERY_STONE_EXP=200
            rules.masterySwapRefundBp=2500 rules.masteryStoneExp=200
            assert(_SkillMasteryProgressPolicyLogic:ComputeSwapRefundStones(7,90)==2)
            assert(_SkillRulePresentationLogic:PreviewMasteryRefundStones(rules,7,90)==2)
            local maxed=_SkillMasteryProgressPolicyLogic:AdvanceMastery(1,0,6200)
            assert(maxed.level==10 and maxed.exp==0 and maxed.wasted==90)
        ''')

    def test_same_monster_alias_and_inherited_choices_preserve_metadata_and_resolve_once(self):
        self.h.load_class('GrowthChoiceLogic', {'ResolveSkillChoice', 'IsOfferedCandidate', 'EnsureSkillSlotMetadata'})
        self.lua.execute('''
            _FacilityTrainingDomainLogic={NormalizeCharacter=function(_,c) return c end}
            _UniqueSkillEvolutionCatalogLogic={GetOwned=function(self,...) return self:Get(...) end,Get=function() return nil end,
                GetEquipped=function() return nil end}
            local canonicalAtLevel=_SkillDefinitionCatalogLogic.CanonicalUniqueSkillIdAtLevel
            _SkillDefinitionCatalogLogic={CanonicalSkillId=function(_,id)
                if id=='unique' then return '' end return id=='alias' and 'monster' or id end,
                GetSkill=function() return {grade='COMMON'} end,
                GetUniqueSkill=function(_,id) return id=='unique' and {} or nil end,
                CanonicalUniqueSkillId=function(_,id) return id end,CanonicalUniqueSkillIdAtLevel=canonicalAtLevel}
            _MonsterSkillCatalogLogic={Get=function(_,id) return id~='' and {grade='COMMON'} or nil end}
            _SkillLoadoutPolicyLogic.PlacementGrade=function(_,s) return s.grade end
            _SkillLoadoutPolicyLogic.CanPlaceSkill=function() return {ok=true} end
            _SkillLoadoutPolicyLogic.SlotIndex=function() return 1 end
            for _,pair in ipairs({{'monster','monster'},{'alias','monster'},{'unique','unique'}}) do
                local old,new=pair[1],pair[2]
                local metadata={skillId=old,masteryLevel=7,masteryExp=90,source='INHERITED',inheritedLevel=3}
                local c={skillSlots={slot1=old},skillSlotMetadata={slot1=metadata},pendingLevelUps={count=1,
                    offersById={offer={state='SKILL_CHOICE',result={generalSkillId=new,inheritedSkillId=new}}}}}
                local r=_GrowthChoiceLogic:ResolveSkillChoice(c,'offer',new,'slot1',false)
                assert(r.ok and r.masteryPreserved and r.masteryRefundStones==0)
                assert(c.skillSlotMetadata.slot1==metadata and metadata.masteryLevel==7 and metadata.masteryExp==90)
                assert(c.skillSlots.slot1==old and c.pendingLevelUps.count==0)
                assert(_GrowthChoiceLogic:ResolveSkillChoice(c,'offer',new,'slot1',false).duplicate)
            end
            local c={skillSlots={slot1='old'},skillSlotMetadata={slot1={skillId='old',masteryLevel=7,masteryExp=90}},
                pendingLevelUps={count=1,offersById={offer={state='SKILL_CHOICE',result={generalSkillId='new'}}}}}
            local r=_GrowthChoiceLogic:ResolveSkillChoice(c,'offer','new','slot1',false)
            assert(r.ok and not r.masteryPreserved and r.masteryRefundStones==10)
            assert(c.skillSlotMetadata.slot1.masteryLevel==1 and c.skillSlotMetadata.slot1.masteryExp==0)
        ''')

    def test_choice_preparation_preserves_missing_unready_and_completed_contracts(self):
        self.h.load_class('GrowthChoiceLogic', {'ResolveSkillChoice', 'RejectSkillChoice'})
        self.lua.execute('''
            _FacilityTrainingDomainLogic={NormalizeCharacter=function(_,character) return character end}
            local function request(character, reject)
                if reject then return _GrowthChoiceLogic:RejectSkillChoice(character,'offer','invalid') end
                return _GrowthChoiceLogic:ResolveSkillChoice(character,'offer','invalid','invalid',false)
            end
            for _,reject in ipairs({false,true}) do
                for _,character in ipairs({{}, {pendingLevelUps={}},
                    {pendingLevelUps={count=7,offersById={}}}}) do
                    local before=_HttpService:JSONEncode(character)
                    local result=request(character,reject)
                    assert(not result.ok and result.code=='LEVELUP_OFFER_NOT_FOUND')
                    assert(_HttpService:JSONEncode(character)==before)
                end
                for _,offer in ipairs({{state='PENDING',result={}}, {state='SKILL_CHOICE'}}) do
                    local character={pendingLevelUps={count=7,offersById={offer=offer}}}
                    local before=_HttpService:JSONEncode(character)
                    local result=request(character,reject)
                    assert(not result.ok and result.code==(reject and 'SKILL_CANDIDATE_INVALID' or 'SKILL_CHOICE_NOT_READY'))
                    assert(_HttpService:JSONEncode(character)==before)
                end
                local offer={state='RESOLVED',result={selectedSkillId='original',masteryStoneAmount=2}}
                local character={pendingLevelUps={count=7,offersById={offer=offer}}}
                local before=_HttpService:JSONEncode(character)
                local result=request(character,reject)
                assert(result.ok and result.duplicate and result.offer==offer)
                assert(_HttpService:JSONEncode(character)==before)
            end
        ''')

    def test_rejection_completion_resolves_once_preserving_other_offers_and_retry_reward(self):
        self.h.load_class('GrowthChoiceLogic', {'RejectSkillChoice'})
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/SkillGradeEconomyData.csv').open(
                encoding='utf-8-sig', newline='') as stream:
            common = next(row for row in csv.DictReader(stream) if row['grade'] == 'COMMON')
        self.lua.globals().gradeRule = self.lua.table_from({
            'dismantleYield': int(common['dismantleYield']), 'fragmentId': common['fragmentId']})
        self.lua.execute('''
            _FacilityTrainingDomainLogic={NormalizeCharacter=function(_,character) return character end}
            _SkillDefinitionCatalogLogic={GetSkill=function(_,id) assert(id=='new');return {grade='COMMON'} end}
            _SkillEconomyCatalogLogic={GetGradeEconomyRule=function(_,grade) assert(grade=='COMMON');return gradeRule end}
            local character={skillSlots={slot1='old1',slot2='old2',slot3='old3',slot4='old4',slot5='old5'},
                skillSlotMetadata={slot1={masteryLevel=7,masteryExp=90}},skillFragments=23,
                pendingLevelUps={count=2,offersById={offer={state='SKILL_CHOICE',result={generalSkillId='new'}},
                    next={state='PENDING',level=12}}}}
            local blocked=_HttpService:JSONDecode(_HttpService:JSONEncode(character))
            blocked.skillSlots.slot2=''
            -- 1a187fe5 (Docs/StateMachine_Matrix.md level-up note): declining while a slot is empty
            -- completes only this offer without stones; it no longer refuses with SKILL_SLOT_AVAILABLE.
            local blockedSlots=_HttpService:JSONEncode(blocked.skillSlots)
            local blockedMetadata=_HttpService:JSONEncode(blocked.skillSlotMetadata)
            local declined=_GrowthChoiceLogic:RejectSkillChoice(blocked,'offer','new')
            assert(declined.ok and not declined.duplicate and declined.fragmentId==''
                and declined.fragmentAmount==0 and declined.masteryStoneAmount==0)
            assert(blocked.pendingLevelUps.count==1 and blocked.pendingLevelUps.offersById.offer.state=='RESOLVED')
            assert(blocked.pendingLevelUps.offersById.next.state=='PENDING' and blocked.skillFragments==23)
            assert(blocked.pendingLevelUps.offersById.offer.result.declinedSkillId=='new')
            assert(blocked.pendingLevelUps.offersById.offer.result.masteryStoneAmount==0)
            assert(_HttpService:JSONEncode(blocked.skillSlots)==blockedSlots)
            assert(_HttpService:JSONEncode(blocked.skillSlotMetadata)==blockedMetadata)
            local declinedSaved=_HttpService:JSONEncode(blocked)
            local declinedRetry=_GrowthChoiceLogic:RejectSkillChoice(blocked,'offer','new')
            assert(declinedRetry.ok and declinedRetry.duplicate and _HttpService:JSONEncode(blocked)==declinedSaved)
            local slotsBefore=_HttpService:JSONEncode(character.skillSlots)
            local metadataBefore=_HttpService:JSONEncode(character.skillSlotMetadata)
            local result=_GrowthChoiceLogic:RejectSkillChoice(character,'offer','new')
            assert(result.ok and not result.duplicate and result.fragmentId==gradeRule.fragmentId
                and result.fragmentAmount==gradeRule.dismantleYield)
            assert(character.pendingLevelUps.count==1 and character.pendingLevelUps.offersById.offer.state=='RESOLVED')
            assert(character.pendingLevelUps.offersById.next.state=='PENDING' and character.skillFragments==23)
            assert(_HttpService:JSONEncode(character.skillSlots)==slotsBefore)
            assert(_HttpService:JSONEncode(character.skillSlotMetadata)==metadataBefore)
            local saved=_HttpService:JSONEncode(character)
            local reloaded=_HttpService:JSONDecode(saved)
            local reloadedBefore=_HttpService:JSONEncode(reloaded)
            local duplicate=_GrowthChoiceLogic:RejectSkillChoice(reloaded,'offer','different')
            assert(duplicate.ok and duplicate.duplicate and reloaded.pendingLevelUps.count==1)
            assert(duplicate.offer.result.rewardItemId==gradeRule.fragmentId)
            assert(duplicate.offer.result.masteryStoneAmount==gradeRule.dismantleYield)
            assert(_HttpService:JSONEncode(reloaded)==reloadedBefore)
            rejectionSavedJson=saved
            rejectionReloadedJson=_HttpService:JSONEncode(reloaded)
        ''')
        self.assertEqual(json.loads(self.lua.globals().rejectionSavedJson),
            json.loads(self.lua.globals().rejectionReloadedJson))

    def test_response_feedback_is_exact_and_only_added_to_successful_skill_results(self):
        self.h.load_class('SkillEquipmentApplicationLogic', {'Result'})
        self.h.load_class('GrowthApplicationLogic', {'Result'})
        self.lua.execute('''
            local owner={GetComponent=function() return {BuildClientSnapshotJson=function()
                return _HttpService:JSONEncode({inventory={stackables={mastery_stone=12}}}) end} end}
            for _,app in ipairs({_SkillEquipmentApplicationLogic,_GrowthApplicationLogic}) do
                local r=app:Result(owner,{ok=true,code='OK',masteryRefundStones=10},3)
                local snap=_HttpService:JSONDecode(r.payloadJson)
                assert(snap.masteryRefund.stones==10 and snap.inventory.stackables.mastery_stone==12)
                local same=app:Result(owner,{ok=true,code='OK',masteryRefundStones=0,masteryPreserved=true},3)
                assert(_HttpService:JSONDecode(same.payloadJson).masteryRefund.preserved)
                assert(app:Result(owner,{ok=false,code='SAVE_FAILED',masteryRefundStones=10},3).payloadJson=='')
                assert(_HttpService:JSONDecode(app:Result(owner,{ok=true,code='OK'},3).payloadJson).masteryRefund==nil)
            end
        ''')

    def test_confirm_and_notice_follow_live_rate_in_both_languages_without_unresolved_tokens(self):
        for locale in ('ko', 'en'):
            self.localization.CurrentLocaleId = locale
            self.lua.execute('''
                rules.masterySwapRefundBp=3750 rules.masteryStoneExp=200
                local text=_SkillRulePresentationLogic:MasteryRefundPolicyText(rules)
                assert(string.find(text,'37.5%%') and string.find(text,'200'))
                assert(not string.find(text,'{',1,true))
                assert(string.find(_SkillRulePresentationLogic:MasteryRefundAmountText(10,true),'10'))
                assert(string.find(_SkillRulePresentationLogic:MasteryRefundAmountText(10,false),'10'))
            ''')

    def test_loadout_distinguishes_replacement_same_unique_and_duplicate_book(self):
        self.h.load_class('SkillLoadoutUILogic', {'MasteryRefundConfirmation', 'Apply'})
        self.lua.execute('''
            _UniqueSkillEvolutionCatalogLogic={GetOwned=function(self,...) return self:Get(...) end,Get=function(_,id) return id=='unique' and {} or nil end}
            _PresentationAssetCatalogLogic={GetSkillDisplayName=function(_,id) return id end}
            local view=_SkillLoadoutUILogic
            view.Snapshot={skillRules=rules} view.Character={skillSlots={slot5='old',slot1='monster'}}
            view.Entries[5]={name='old',skillId='old',masteryLevel=7,masteryExp=90}
            view.SelectedSlot=5 view.SelectedSkillId='unique'
            assert(string.find(view:MasteryRefundConfirmation(),'10개'),view:MasteryRefundConfirmation())
            view.IsOpen=true view.PendingId='' view.CanChange=function() return true end
            view.Status=function(_,text) confirmation=text end view.Render=function() end
            view:Apply() assert(view.Confirming and string.find(confirmation,'10개'))
            view.Entries[5].skillId='unique'
            assert(view:MasteryRefundConfirmation()==_PresentationCopyCatalogLogic:Text('ui.skillmastery.same_skill'))
            view.SelectedSkillId='monster'
            assert(view:MasteryRefundConfirmation()==_PresentationCopyCatalogLogic:Text('ui.skillmastery.duplicate_book'))
            view.SelectedSlot=6 assert(view:MasteryRefundConfirmation()=='')
        ''')

    def install_refund_overlay(self):
        """Use the production reward queue/card builder with catalog lookup ports."""
        self.h.load_class('RewardAcquireOverlayLogic', {'Show', 'ShowDelayed'})
        self.h.load_class('RewardAcquireCardPresenterLogic', {'BuildCards', 'TierRank'})
        self.lua.execute('''
            _GrowthItemCatalogLogic={GetSnapshot=function() return {} end,
                GetSkillStoneVisual=function() return nil end,ItemName=function(_,_,id) return id end}
            _RewardIconStripPresenterLogic={IconRuid=function() return 'stone-icon' end,
                FormatAmount=function(_,n) return tostring(n) end}
            _ItemGradePresentationLogic={ResolveGrade=function() return 'COMMON' end}
            _UtilLogic.ElapsedSeconds=100
            _ToastPresenterLogic={ShowText=function() error('unexpected refund toast') end}
        ''')

    def test_growth_plan_projects_mastery_and_popup_shows_amount_and_reward(self):
        self.install_refund_overlay()
        self.h.load_class('ExpeditionMaintenanceGrowthPolicyLogic', {'BuildPendingGrowthPlan'})
        self.h.load_class('SkillChoiceUILogic', {'RenderSkillConfirmPopup', 'InvalidatePendingRequest',
            'BeginOwnedRequest', 'OwnsRequestResult'})
        self.handler('_SkillChoiceUILogic','RootDesk/MyDesk/Skill/UI/SkillChoiceUILogic.mlua','OnSkillChoiceRequestResult')
        self.lua.execute('''
            local offer={state='SKILL_CHOICE',result={unlockedSlotCount=5,generalSkillId='new'}}
            _ExpeditionMaintenanceGrowthPolicyLogic.FindNextOffer=function() return {offer=offer,offerId='offer'} end
            _ExpeditionMaintenanceGrowthItemPolicyLogic={GetSkillRuleSnapshot=function() return rules end}
            local c={skillSlots={slot1='old'},skillSlotMetadata={slot1={skillId='old',masteryLevel=7,masteryExp=90,inheritedLevel=4}},pendingLevelUps={count=1}}
            local plan=_ExpeditionMaintenanceGrowthPolicyLogic:BuildPendingGrowthPlan({},c,'c',false)
            assert(plan.payload.skillMastery.slot1.level==7 and plan.payload.skillMastery.slot1.exp==90)
            assert(plan.payload.skillMastery.slot1.inheritedLevel==4)
            local view=_SkillChoiceUILogic
            view.SkillRules=rules view.CharacterSkillMastery=plan.payload.skillMastery
            view.SkillConfirmPopup={Enable=true} view.SkillPopupMode='REPLACE'
            view.PendingReplaceSlot='slot1' view.PendingReplaceOldSkillId='old' view.PendingReplaceNewSkillId='new'
            view.DisplaySkillName=function(_,id) return id end
            view.SkillConfirmTitle={} view.SkillConfirmMessage={} view.RenderReplaceIcons=function() end
            view.SkillConfirmButton={Entity={UITransformComponent={},TextGUIRendererComponent={}}}
            view.SkillCancelButton={Entity={TextGUIRendererComponent={}}}
            view:RenderSkillConfirmPopup() assert(string.find(view.SkillConfirmMessage.Text,'10개'))
            view.ScreenRoot={Enable=true} view.Mode='SKILL' view.CloseSkillConfirmPopup=function() end
            local response=_HttpService:JSONEncode({masteryRefund={stones=10,preserved=false}})
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function() return {ok=true,payloadJson=response,clientActionId='one'} end,
                DecodeObject=function(_,raw) return _HttpService:JSONDecode(raw) end}
            _UIScreenStateLogic={CurrentScreen='SKILL_CHOICE',Navigate=function() end}
            view.Render=function() end
            view:BeginOwnedRequest('ResolveSkillChoice','')
            view.PendingRequestId='one'
            view:OnSkillChoiceRequestResult({Action='ResolveSkillChoice'})
            local queued=_RewardAcquireOverlayLogic.Queue
            assert(#queued==1 and queued[1].source=='SKILL_MASTERY_REFUND' and not view.ScreenRoot.Enable)
            assert(#queued[1].cards==1 and queued[1].cards[1].itemId=='mastery_stone' and queued[1].cards[1].count==10)
        ''')

    def test_loadout_receives_actual_refund_and_ignores_foreign_and_duplicate_feedback(self):
        self.install_refund_overlay()
        self.h.load_class('SkillLoadoutUILogic', set())
        self.handler('_SkillLoadoutUILogic','RootDesk/MyDesk/Skill/UI/SkillLoadoutUILogic.mlua','OnResult')
        self.lua.execute('''
            local view=_SkillLoadoutUILogic
            view.IsOpen=true view.PendingId='ours'
            view.PendingOperation='EquipFifthSlotUniqueSkill'
            view.AcceptSnapshot=function() return true end view.Status=function(_,text) feedback=text end
            local response=_HttpService:JSONEncode({masteryRefund={stones=10,preserved=false}})
            local requestId='foreign'
            _UIPresentationEventBusLogic={Publish=masteryPublish,DecodePresentationEnvelope=function() return
                {ok=true,code='OK',clientActionId=requestId,payloadJson=response} end,
                DecodeObject=function(_,raw) return _HttpService:JSONDecode(raw) end}
            view:OnResult({Action='EquipFifthSlotUniqueSkill'})
            assert(view.PendingId=='ours' and feedback==nil)
            requestId='ours' view:OnResult({Action='EquipFifthSlotUniqueSkill'})
            assert(view.PendingId=='' and not string.find(feedback,'10개'))
            local queued=_RewardAcquireOverlayLogic.Queue
            assert(#queued==1 and queued[1].cards[1].itemId=='mastery_stone' and queued[1].cards[1].count==10)
            view.PendingId='ours'
            view.PendingOperation='UseSkillStone'
            response=_HttpService:JSONEncode({masteryRefund={stones=10,preserved=false,duplicate=true}})
            view:OnResult({Action='UseSkillStone'})
            assert(not string.find(feedback,'10개') and #_RewardAcquireOverlayLogic.Queue==1)
        ''')

    def test_zero_missing_preserved_and_duplicate_refunds_never_queue_rewards(self):
        self.install_refund_overlay()
        self.h.load_class('SkillChoiceUILogic', {'InvalidatePendingRequest', 'BeginOwnedRequest', 'OwnsRequestResult'})
        self.h.load_class('SkillLoadoutUILogic', set())
        self.handler('_SkillChoiceUILogic','RootDesk/MyDesk/Skill/UI/SkillChoiceUILogic.mlua','OnSkillChoiceRequestResult')
        self.handler('_SkillLoadoutUILogic','RootDesk/MyDesk/Skill/UI/SkillLoadoutUILogic.mlua','OnResult')
        self.lua.execute('''
            local choice,loadout=_SkillChoiceUILogic,_SkillLoadoutUILogic
            choice.Mode='SKILL' choice.CloseSkillConfirmPopup=function() end choice.Render=function() end
            loadout.IsOpen=true loadout.AcceptSnapshot=function() return true end loadout.Status=function() end
            _UIScreenStateLogic={CurrentScreen='SKILL_CHOICE',Navigate=function() end}
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,_,_,raw) return raw end,
                DecodeObject=function(_,raw) return raw end}
            for _,refund in ipairs({false,{}, {stones=0}, {stones=-4}, {stones='bad'},
                    {stones=0,preserved=true}, {stones=10,preserved=true}, {stones=10,duplicate=true}}) do
                choice.ScreenRoot={Enable=true}
                local id=choice:BeginOwnedRequest('ResolveSkillChoice','')
                local envelope={ok=true,code='OK',clientActionId=id,payloadJson={masteryRefund=refund}}
                choice:OnSkillChoiceRequestResult({Action='ResolveSkillChoice',PayloadJson=envelope})
                assert(not choice.ScreenRoot.Enable)
                loadout.PendingId=id loadout.PendingOperation='EquipFifthSlotUniqueSkill'
                loadout:OnResult({Action='EquipFifthSlotUniqueSkill',PayloadJson=envelope})
                assert(loadout.PendingId=='' and #(_RewardAcquireOverlayLogic.Queue or {})==0)
            end
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
