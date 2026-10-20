"""Actual mastery/starter child-to-parent ownership; native network/UI are memory ports."""
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
sys.path.insert(0,str(ROOT/'tools/msw/tests/ui'))
from mlua_test_harness import create_harness
from ui_request_ownership_regression import load_authored_handler


class DetachedChildRequestWaitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h=create_harness();cls.lua=cls.h.lua
        for name in ('UIRequestWaitLogic','StarterWeaponUILogic'):
            cls.h.load_class(name)
        cls.h.load_class('ShopUILogic', {'OnUpdate'})
        cls.h.load_class('SkillMasteryUILogic', {'RegisterMutationRequestPort','Confirm','Close','TotalSpend','ObserveMastery','ConfirmMastery',
            'ReadMasterySnapshot','FinishMastery','ConsumeMasteryResult','OnUpdate','OnEndPlay','ResetSession'})
        cls.h.load_class('ExpeditionMaintenanceUILogic', {'TrackChildSkillMutation'})
        cls.h.load_class('UIScreenShellPortsLogic', {'InstallSkillMasteryUILogicPorts'})
        for clsname, names in [('ShopUILogic', ('OnShopRequestResult',)),
                              ('StarterWeaponUILogic', ('OnClaimObserved','OnClaimWriteConfirmed')),
                              ('SkillMasteryUILogic', ('OnMasteryObserved','OnMasteryWriteConfirmed'))]:
            for name in names:load_authored_handler(cls.h,clsname,name)

    def setUp(self):
        self.lua.execute('''
          isvalid=function(v)return type(v)=='table'end
          log=function()end;log_warning=function()end;log_error=function()end
          _DataStorageService=setmetatable({},{__index=function()error('NO_CLIENT_DB')end})
          _UIPresentationEventBusLogic={DecodeObject=function(_,v)return type(v)=='table' and v or nil end,
            DecodePresentationEnvelope=function(_,topic,op,v)return v end}
          _PresentationCopyCatalogLogic={Text=function(_,key)return key end,FormatLegacy=function(_,key)return key end}
          calls={};rewards={};renders=0;serial=0;enabled=true;notices=0
          _UtilLogic={NewGuid=function()serial=serial+1 return 'id'..serial end}
          waiters=_UIRequestWaitLogic;waiters:OnEndPlay();waiters:RegisterPolicyPort({enabled=function()return enabled end})
          _UIScreenStateLogic={CurrentScreen='SHOP'}
          bridge={RequestLoadCached=function(_,id)table.insert(calls,{op='Load',id=id})end}
          _UserService={LocalPlayer={GetComponent=function()return bridge end}}
          _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,query)
            table.insert(calls,{op='ObservedResult',originalOp=op,original=id,id=query})end}
          _GameRequestBridgeSeasonLogic={RequestGetShop=function(_,b,id)table.insert(calls,{op='GetShop',id=id})end}
          _GameRequestBridgeCharacterLogic={RequestClaimStarterWeapon=function(_,b,template,id)
            assert(picker.ClaimIntent.id==id);table.insert(calls,{op='ClaimStarterWeapon',template=template,id=id})end,
            RequestUseMasteryItem=function(_,b,character,item,spends,version,id)
              assert(mastery.MasteryIntent.id==id);table.insert(calls,{op='UseMasteryItem',character=character,item=item,spends=spends,version=version,id=id})end}
          _RandomConsumablePresentationLogic={NotifyFailure=function()return false end}
          _RewardAcquireOverlayLogic={Show=function(_,items)table.insert(rewards,items)end}
          _NoticePopupLogic={Show=function()notices=notices+1 end}
          picker=_StarterWeaponUILogic;picker.ClaimIntent=nil;picker.ClaimedChoice=nil;picker._T={visit=1,visitActive=true}
          picker.Connections={};picker.Panel={Enable=false};picker.WeaponText={};picker.NoticeText={}
          picker.ConfirmButton={Enable=true,Entity={TextGUIRendererComponent={}}};picker.ClaimButton={Entity={}}
          picker.Pending=true;picker.Waiting=false;picker.Armed=true;picker.SelectedIndex=1
          picker.Choices={{templateId='weapon_A',name='A'},{templateId='weapon_B',name='B'}}
          shop=_ShopUILogic;shop._T={};shop.ScreenRoot={Enable=true};shop.PendingGetShopId='';shop.PendingPurchaseId=''
          shop.Snapshot={resourceDataVersion=1,marker='old'};shop.StatusText={};shop.PurchaseInFlight=false
          shop.CloseConfirmPopup=function()end;shop.RebuildVisibleProducts=function()end
          shop.Render=function()renders=renders+1 end;shop.ErrorMessage=function(_,code)return code end
          function shopReply(op,id,ok,payload,code)shop:OnShopRequestResult({Topic='REQUEST_RESULT',Action=op,
            PayloadJson={clientActionId=id,ok=ok,payloadJson=payload,code=code or 'OK'}})end
          mastery=_SkillMasteryUILogic;mastery.MasteryIntent=nil;mastery._T={parentScreen='MANAGEMENT',expectedCharacterVersion=8}
          mastery.CharacterId='C1';mastery.ItemId='mastery_stone';mastery.InventoryVersion=4;mastery.bridgeHandle=bridge;mastery.IsOpen=true
          rows={{trainable=true,slot='slot1',expectedSkillId='skillA',spendCount=2},{trainable=true,slot='slot2',expectedSkillId='skillB',spendCount=3}}
          mastery.RowViews=function()return rows end;mastery.SetOpen=function(_,value)mastery.IsOpen=value end
          parent=_ExpeditionMaintenanceUILogic;parent._T={waitOwner={active=true}};parent.ScreenRoot={Enable=true}
          parent.SelectedCharacterId='C1';parent.Bridge=bridge;parent.StatusText={}
          mastery.MutationRequestPort=function(op,id,c,screen)return parent:TrackChildSkillMutation(op,id,c,screen)end
        ''')

    def test_starter_normal_ack_uses_frozen_choice_once_without_extra_read(self):
        self.lua.execute('''
          picker:Confirm();local id=calls[1].id;picker.Choices[1].name='changed'
          shopReply('ClaimStarterWeapon',id,true,{shop={resourceDataVersion=2,marker='claimed'}})
          shopReply('ClaimStarterWeapon',id,true,{shop={resourceDataVersion=2,marker='duplicate'}});waiters:Advance(100)
          assert(#calls==1 and #rewards==1 and rewards[1][1].name=='A' and shop.Snapshot.marker=='claimed')
          assert(picker.ClaimIntent==nil and not picker.Waiting)
        ''')

    def test_starter_foreign_ack_cannot_clear_original_or_display_wrong_weapon(self):
        self.lua.execute('''
          picker:Confirm();local intent=picker.ClaimIntent
          shopReply('ClaimStarterWeapon','foreign',true,{shop={resourceDataVersion=99}})
          assert(picker.ClaimIntent==intent and #rewards==0 and shop.Snapshot.marker=='old' and picker.Waiting)
        ''')

    def test_starter_timeout_keeps_entitlement_identity_and_exact_proof_only_refreshes(self):
        self.lua.execute('''
          picker:Confirm();local intent=picker.ClaimIntent;waiters:Advance(2)
          assert(not picker.Waiting and not picker.Panel.Enable);waiters:Advance(8);waiters:Advance(2)
          picker:Confirm();picker:Select(1);assert(#calls==2 and calls[2].original==intent.id and picker.SelectedIndex==1)
          picker:OnClaimObserved({Operation='ClaimStarterWeapon',RequestId=intent.id,QueryId=calls[2].id,Known=false})
          assert(picker.ClaimIntent==intent)
          picker:OnClaimWriteConfirmed({RequestId=intent.id,RequestOperation='RequestClaimStarterWeapon',StorageOperation='STARTER_WEAPON_CLAIM'})
          waiters:Advance(2);assert(calls[3].op=='GetShop')
          shopReply('GetShop',calls[3].id,true,{shop={resourceDataVersion=2,marker='recovered'}})
          assert(#calls==3 and #rewards==0 and picker.ClaimIntent==nil and shop.Snapshot.marker=='recovered')
        ''')

    def test_starter_close_reopen_preserves_claim_and_late_reply_never_paints_new_visit(self):
        self.lua.execute('''
          picker:Confirm();local intent=picker.ClaimIntent;picker:Dispose()
          picker._T.visitActive=true;picker.Pending=true;picker.Choices={{templateId='weapon_B',name='B'}};picker.Armed=true
          picker:Confirm();shopReply('ClaimStarterWeapon',intent.id,true,{shop={resourceDataVersion=99,marker='old-visit'}})
          waiters:Advance(100);assert(#calls==1 and #rewards==0 and shop.Snapshot.marker=='old' and picker.ClaimIntent==nil)
        ''')

    def test_starter_success_replaces_queued_metadata_and_off_retains_finite_ui(self):
        self.lua.execute('''
          picker:Confirm();local intent=picker.ClaimIntent;enabled=false
          shopReply('ClaimStarterWeapon',intent.id,false,nil,'SAVE_FAILED');waiters:Advance(10)
          assert(#calls==1 and not picker.Waiting)
          enabled=true;picker:OnUpdate(1)
          picker:OnClaimWriteConfirmed({RequestId=intent.id,RequestOperation='RequestClaimStarterWeapon',StorageOperation='STARTER_WEAPON_CLAIM'})
          waiters:Advance(2);assert(#calls==2 and calls[2].op=='GetShop' and intent.owner.waitReads==1)
          picker:OnClaimObserved({Operation='ClaimStarterWeapon',RequestId=intent.id,QueryId='foreign',Known=true,Ok=false})
          assert(intent.confirmed)
        ''')

    def test_starter_confirmed_read_loss_stops_at_two_and_never_reissues_claim(self):
        self.lua.execute('''
          picker:Confirm();local intent=picker.ClaimIntent;shopReply('ClaimStarterWeapon',intent.id,true,{})
          waiters:Advance(2);shopReply('GetShop',calls[2].id,false,nil,'1000006')
          waiters:Advance(2);shopReply('GetShop',calls[3].id,false,nil,'1000006')
          for i=1,10 do picker:OnUpdate(20);waiters:Advance(20)end
          assert(#calls==3 and picker.ClaimIntent==nil and not picker.Waiting and #rewards==0)
        ''')

    def test_mastery_parent_rejection_dispatches_zero_item_spends(self):
        self.lua.execute('''
          _UIScreenStateLogic.CurrentScreen='SHOP';mastery:Confirm()
          assert(#calls==0 and mastery.MasteryIntent==nil and not mastery.IsOpen)
        ''')

    def test_mastery_actual_composition_returns_parent_capability_before_dispatch(self):
        self.lua.execute('''
          _UIScreenShellPortsLogic:InstallSkillMasteryUILogicPorts()
          _UIScreenStateLogic.CurrentScreen='MANAGEMENT';mastery:Confirm()
          assert(#calls==1 and mastery.MasteryIntent~=nil and mastery.MasteryIntent.ports.current())
          parent.SelectedCharacterId='C2';assert(not mastery.MasteryIntent.ports.current())
        ''')

    def test_mastery_normal_ack_keeps_existing_single_parent_read_even_off(self):
        self.lua.execute('''
          _UIScreenStateLogic.CurrentScreen='MANAGEMENT';enabled=false;mastery:Confirm()
          local intent=mastery.MasteryIntent;assert(#calls==1 and calls[1].version==4 and #calls[1].spends==2)
          assert(calls[1].spends[1].expectedCharacterVersion==8 and calls[1].spends[2].count==3)
          assert(not mastery.IsOpen and rows[1].spendCount==0)
          assert(mastery:ConsumeMasteryResult('UseMasteryItem',{clientActionId=intent.id,ok=true}))
          assert(#calls==2 and calls[2].op=='Load' and parent._T.maintenanceLoadId==calls[2].id)
          assert(not mastery:ConsumeMasteryResult('Load',{clientActionId=calls[2].id,ok=true,payloadJson={characters={}}}))
          waiters:Advance(100);assert(#calls==2 and mastery.MasteryIntent==nil)
        ''')

    def test_mastery_unknown_retains_distribution_and_other_member_receives_no_late_read(self):
        self.lua.execute('''
          _UIScreenStateLogic.CurrentScreen='MANAGEMENT';mastery:Confirm();local intent=mastery.MasteryIntent
          mastery:ConsumeMasteryResult('UseMasteryItem',{clientActionId=intent.id,ok=false,code='SAVE_FAILED'})
          rows[1].spendCount=99;mastery:Confirm();waiters:Advance(2)
          assert(#calls==2 and calls[2].op=='ObservedResult' and calls[2].original==intent.id and intent.spends[1].count==2)
          parent.SelectedCharacterId='C2'
          mastery:OnMasteryWriteConfirmed({RequestId=intent.id,RequestOperation='RequestUseMasteryItem',StorageOperation='MASTERY_STONE_USE'})
          waiters:Advance(100);assert(#calls==2 and mastery.MasteryIntent==nil and parent._T.maintenanceLoadId==nil)
        ''')

    def test_mastery_reset_does_not_erase_original_or_consume_again(self):
        self.lua.execute('''
          _UIScreenStateLogic.CurrentScreen='MANAGEMENT';mastery:Confirm();local intent=mastery.MasteryIntent
          mastery:ResetSession();parent._T.waitOwner={active=true};mastery.CharacterId='C1';rows[1].spendCount=1
          mastery:Confirm();assert(#calls==1 and mastery.MasteryIntent==intent)
          mastery:ConsumeMasteryResult('UseMasteryItem',{clientActionId=intent.id,ok=true})
          assert(#calls==1 and mastery.MasteryIntent==nil and notices==0)
        ''')

    def test_mastery_confirmation_replaces_queued_proof_and_negative_evidence_cannot_undo(self):
        self.lua.execute('''
          _UIScreenStateLogic.CurrentScreen='MANAGEMENT';mastery:Confirm();local intent=mastery.MasteryIntent
          mastery:ConsumeMasteryResult('UseMasteryItem',{clientActionId=intent.id,ok=false,code='SAVE_FAILED'})
          mastery:OnMasteryWriteConfirmed({RequestId=intent.id,RequestOperation='RequestUseMasteryItem',StorageOperation='OTHER'})
          assert(not intent.confirmed)
          mastery:OnMasteryWriteConfirmed({RequestId=intent.id,RequestOperation='RequestUseMasteryItem',StorageOperation='MASTERY_STONE_USE'})
          mastery:OnMasteryObserved({RequestId=intent.id,Operation='UseMasteryItem',QueryId='stale',Known=true,Ok=false})
          waiters:Advance(2);assert(#calls==2 and calls[2].op=='Load' and intent.owner.waitReads==1 and intent.confirmed)
        ''')

    def test_mastery_confirmed_snapshot_budget_is_finite_without_spend_replay(self):
        self.lua.execute('''
          _UIScreenStateLogic.CurrentScreen='MANAGEMENT';mastery:Confirm();local intent=mastery.MasteryIntent
          mastery:OnMasteryWriteConfirmed({RequestId=intent.id,RequestOperation='RequestUseMasteryItem',StorageOperation='MASTERY_STONE_USE'})
          waiters:Advance(2);mastery:ConsumeMasteryResult('Load',{clientActionId=calls[2].id,ok=false,code='1000006'})
          waiters:Advance(2);mastery:ConsumeMasteryResult('Load',{clientActionId=calls[3].id,ok=false,code='1000006'})
          for i=1,10 do mastery:OnUpdate(20);waiters:Advance(20)end
          assert(#calls==3 and mastery.MasteryIntent==nil and not parent._T.maintenanceLoading)
        ''')

    def test_mastery_off_releases_display_and_on_resumes_original_observer_only(self):
        self.lua.execute('''
          _UIScreenStateLogic.CurrentScreen='MANAGEMENT';mastery:Confirm();local intent=mastery.MasteryIntent;enabled=false
          waiters:Advance(2);waiters:Advance(8)
          assert(#calls==1 and not mastery.IsOpen and parent.StatusText.Text=='ui.support.persistence_background')
          enabled=true;mastery:OnUpdate(1);waiters:Advance(2)
          assert(#calls==2 and calls[2].op=='ObservedResult' and calls[2].original==intent.id)
          mastery.Handlers={};mastery:OnEndPlay();waiters:Advance(100)
          assert(mastery.MasteryIntent==nil and #calls==2)
        ''')


if __name__=='__main__':unittest.main()
