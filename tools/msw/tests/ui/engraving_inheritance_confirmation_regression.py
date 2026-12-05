"""Authored dialog-to-inheritance version contract; fake RPC/UI, no Maker or live IO."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class EngravingConfirmationTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('UIRequestWaitLogic')
        self.h.load_class('UIScreenRequestSessionLogic')
        self.h.load_class('EngravingRequestRecoveryLogic')
        self.h.load_class('EngravingInheritanceUILogic', {'Confirm', 'Render', 'Close'})
        self.h.load_class('EngravingInheritanceLogic', {'ApplyState'})
        self.h.lua.execute('''
            dialog=_EngravingInheritanceUILogic
            data={dataVersion=7,extension=false,items={
                source={itemInstanceId='source',kind='EQUIPMENT',slot='WEAPON',equipmentLevel=7,
                    engravingSockets={{occupied=true,optionType='STAT_STR',tier='T7',value=17}}},
                destination={itemInstanceId='destination',kind='EQUIPMENT',slot='WEAPON',equipmentLevel=7,
                    engravingSockets={{occupied=true,optionType='STAT_AGI',tier='T2',value=2}}}}}
            snapshot={inventory=data}
            dialog.SnapshotProvider=function()return snapshot end
            dialog.SourceId='source';dialog.Candidates={'destination'};dialog.CandidateIndex=1
            dialog.RequestSession=_UIScreenRequestSessionLogic:Begin()
            _EngravingRequestRecoveryLogic:Install(dialog.RequestSession,{current=function()return true end,
                item=function()return 'destination' end,bridge=function()return {}end,release=function()end,
                apply=function()end,unavailable=function()end,failed=function()end})
            dialog.Panel={Enable=true};dialog.SourceText={};dialog.DestinationText={};dialog.NoticeText={}
            dialog.ConfirmButton={Entity={TextGUIRendererComponent={}}}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            _ExpeditionMaintenanceRosterPolicyLogic={EquipmentDisplayName=function(_,item)return item.itemInstanceId end}
            _MagicEngravingPresenterLogic={FormatSocketLine=function(_,socket)return {title=socket and tostring(socket.value)or 'empty'}end}
            _PlayerInventorySupportLogic={HasPendingEngravingChoice=function()return false end,
                EnsureItemEngravingSockets=function()end}
            _OperationsPolicyCatalogLogic={GetRules=function()return {ENGRAVING_INHERITANCE_RECEIPTS_MAX=64}end}
            local bridge={}
            _UserService.LocalPlayer={GetComponent=function(_,name)
                assert(name=='script.GameRequestBridgeComponent');return bridge end}
            calls=0;lastVersion=nil;lastResult=nil
            _GameRequestBridgeCharacterLogic={RequestInheritEngraving=function(_,sentBridge,source,destination,version,actionId)
                assert(sentBridge==bridge and source=='source' and destination=='destination')
                calls=calls+1;lastVersion=version
                -- The application applies to a detached copy and publishes only a successful mutation.
                local working=_HttpService:JSONDecode(_HttpService:JSONEncode(data))
                lastResult=_EngravingInheritanceLogic:ApplyState(working,source,destination,version,actionId)
                if lastResult.ok and lastResult.mutated then data=working;snapshot.inventory=data end
            end}
        ''')

    def test_snapshot_update_after_first_confirmation_cannot_consume_unreviewed_inventory(self):
        self.h.lua.execute('''
            dialog:Confirm();assert(dialog.ConfirmArmed and calls==0)
            data.dataVersion=8;data.items.destination.engravingSockets[1].value=99
            local before=_HttpService:JSONEncode(data)
            dialog:Confirm()
            assert(calls==1 and lastVersion==7,'confirmation adopted a newer inventory version')
            assert(not lastResult.ok and lastResult.code=='VERSION_CONFLICT',lastResult.code)
            assert(_HttpService:JSONEncode(data)==before and data.items.source~=nil)
        ''')

    def test_unchanged_review_applies_original_sockets_and_receipt_once(self):
        self.h.lua.execute('''
            dialog:Confirm();assert(calls==0)
            dialog:Confirm();assert(calls==1 and lastVersion==7 and lastResult.ok,lastResult.code)
            assert(data.items.source==nil and data.items.destination.engravingSockets[1].value==17)
            assert(data.dataVersion==8 and data.extension==false)
            assert(data.inheritanceReceiptOrder[1]~=nil and not dialog.ConfirmArmed)
        ''')


if __name__ == '__main__':
    unittest.main()
