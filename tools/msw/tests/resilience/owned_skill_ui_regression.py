"""Owned UI uses the authored retained reader, never a generation-pool substitute."""
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness


class OwnedSkillUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h=create_harness();cls.lua=cls.h.lua
        cls.h.load_class('UniqueSkillEvolutionCatalogLogic', {'Get','GetOwned','GetReadMaximumStage'})
        cls.h.load_class('SkillChoiceUILogic', {'GetSkillKind','GetEquippedSkillKind','StageSkillId','SlotSkillId','DisplaySkillName','SlotSkillLabel'})
        cls.h.load_class('SkillLoadoutUILogic', {'Apply','MasteryRefundConfirmation'})

    def setUp(self):
        self.lua.execute('''
          isvalid=function(v)return type(v)=='table'end
          _DataStorageService=setmetatable({},{__index=function()error('UNEXPECTED_DB')end})
          catalog=_UniqueSkillEvolutionCatalogLogic
          catalog.Stages={};catalog.Families={};catalog.EnsureLoaded=function()return true end
          catalog.GetMaximumStage=function()return 2 end
          local old={stageSkillId='retained-stage-4',activationMode='ACTIVE'}
          _ReleasedOwnedCatalogLogic={ReadLimit=function()return 4 end,Get=function(_,kind,id)
            assert(kind=='EVOLUTION');if id=='retained-stage-4' or id=='retained-family@4' then return old end end}
          _MasterDataValueLogic={CopyValue=function(_,v)local out={} for k,x in pairs(v)do out[k]=x end return out end}
          _SkillRulePresentationLogic={ProjectedSkillId=function(_,r,id)return id end,
            SameProjectedSkillAtLevels=function(_,r,a,al,b,bl)return a==b and al==bl end}
          _PresentationAssetCatalogLogic={GetSkillDisplayName=function(_,id)return id end}
          _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
          view=_SkillChoiceUILogic;view.SkillRules={};view.FindProjectedSkillRule=function()return nil end
          view.InheritedSkillId='retained-family';view._T.inheritedSkillLevel=4
          view.CharacterSkillSlots={slot1='retained-family'};view.CharacterSkillMastery={slot1={inheritedLevel=4}}
        ''')

    def test_removed_owned_stage_and_old_limit_still_render_from_released_definition(self):
        self.lua.execute('''
          assert(catalog:Get('retained-stage-4',1)==nil and catalog:Get('retained-family',4)==nil)
          assert(view:GetSkillKind('retained-family')=='ACTIVE' and view:GetEquippedSkillKind('slot1')=='ACTIVE')
          assert(view:StageSkillId('retained-family')=='retained-stage-4' and view:SlotSkillId(1)=='retained-stage-4')
          assert(view:DisplaySkillName('retained-family')=='retained-stage-4' and view:SlotSkillLabel(1)=='retained-stage-4')
          assert(catalog:GetOwned('invented',1)==nil and catalog:GetOwned('retained-family',5)==nil)
          assert(catalog:Get('retained-stage-4',1)==nil,'owned read populated generation catalog')
        ''')

    def test_removed_owned_unique_uses_unique_equip_route_without_consuming_a_skill_stone(self):
        self.lua.execute('''
          local load=_SkillLoadoutUILogic
          load.PendingIntent=nil;load.IsOpen=true;load.PendingId='';load.Confirming=true;load.CharacterId='member-a'
          load.SelectedSlot=5;load.SelectedSkillId='retained-stage-4';load.ParentScreen='MANAGEMENT'
          load.Snapshot={inventory={dataVersion=7},characterDataVersion=11}
          load.CanChange=function()return true end;load.Status=function()end
          local dispatched=0;load.DispatchPendingRequest=function()dispatched=dispatched+1 return true end
          _UtilLogic={NewGuid=function()return 'choice-a' end}
          _UserService={LocalPlayer={GetComponent=function()return {}end}}
          _ExpeditionMaintenanceUILogic={TrackChildSkillMutation=function()end}
          load:Apply()
          assert(dispatched==1 and load.PendingOperation=='EquipFifthSlotUniqueSkill')
          assert(load._T.pendingSkillRequest.skillId=='retained-stage-4' and load._T.pendingSkillRequest.inventoryVersion==7)
        ''')


if __name__=='__main__':unittest.main()
