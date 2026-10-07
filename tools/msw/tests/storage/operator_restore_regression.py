"""OPS-05/10/11: restore only committed reclaim effects; all storage is in memory."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class RestoreTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        for name in ['OperatorOperationLogic', 'OperatorAccountFieldCatalogLogic']:
            self.h.load_class(name)
        self.h.load_class('MasterDataValueLogic', {'CopyJsonSafe'})
        self.h.load_class('OperatorOperationReceiptLogic', {'Key', 'ValidKey', 'Build'})
        self.lua.execute('''
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            now=1000;sequence=0;writes=0;commits=0;reads=0;failAudit=false;receiptMissing=false
            capabilities={ASSET_RECLAIM_ITEM=true,ASSET_RECLAIM_CURRENCY=true}
            _OperationalFlagLogic={IsFeatureEnabled=function()return true end}
            _OperatorAuthorizationLogic={HasCapability=function(_,u,c)return capabilities[c]==true end,
                ResolveCapability=function()return {ok=true,entry={capabilities=copy(capabilities)}}end,
                CapabilitiesForEntry=function(_,entry)return entry.capabilities end}
            _UtcSchedulePolicyLogic={NowUtcMs=function()return now end}
            _UtilLogic={NewGuid=function()sequence=sequence+1;return 'operation-'..sequence end}
            _UserService={UserEntities={Values={}}};isvalid=function(v)return v~=nil end
            resourceData={gold=100,energy=7,wallet={token=2},dataVersion=1}
            inventoryData={items={},stackables={potion=1},capacity=60,dataVersion=1}
            local resource={CreateWorkingCopy=function()return copy(resourceData)end,
                RestorePayload=function(_,raw)resourceData=_HttpService:JSONDecode(raw)end}
            local inventory={CreateWorkingCopy=function()return copy(inventoryData)end,
                RestorePayload=function(_,raw)inventoryData=_HttpService:JSONDecode(raw)end,
                EquipmentItemCount=function(_,data)
                    local count=0;for id,_ in pairs(data.items)do if id~='schemaVersion' then count=count+1 end end
                    return count
                end}
            local save={RunAccountOperation=function(_,operation,write,fn)
                if lockHook then lockHook()end
                return fn()
            end}
            owner={PlayerComponent={ProfileCode='target'},GetComponent=function(_,name)
                if name=='script.PlayerResourceComponent' then return resource end
                if name=='script.PlayerInventoryComponent' then return inventory end
                if name=='script.PlayerSaveCoordinatorComponent' then return save end
                error('restore must not change '..name)
            end}
            _UserService.UserEntities.Values={owner}
            intent={action='RECLAIM_ASSETS',operationId='source-operation',target={profileCode='target'},
                changes={{kind='GOLD',id='gold',quantity=50}}}
            receipt={kind='DE_OPERATOR_RECEIPT',schemaVersion=1,operationId='source-operation',
                ownerProfileCode='target',effectKind='RECLAIM',actorProfileCode='actor',
                changes={{kind='GOLD',id='gold',quantity=20}}}
            ledger={}
            _OperatorActorIdentitySupportLogic={ResolveActor=function()return {ok=true,profileCode="actor"}end}
            _OperatorAccountAuditStorageLogic={
                ResolveActor=function()return {ok=true,profileCode='actor'}end,
                EventKey=function(_,id,phase,suffix)return phase..':'..id..':'..suffix end,
                ReadKey=function(_,profile,key)
                    if key=='INTENT:source-operation:' then return {ok=true,value=_HttpService:JSONEncode(intent)}end
                    return {ok=true,missing=ledger[key]==nil,value=ledger[key] or ''}
                end,
                Append=function(_,profile,key,record)
                    if failAudit then return {ok=false}end
                    if failResult and record.phase=='RESULT' then return {ok=false}end
                    if revokeOnAudit then capabilities={}end
                    record.kind='DE_OPERATOR_AUDIT';writes=writes+1;ledger[key]=_HttpService:JSONEncode(record);return {ok=true}
                end}
            _OperatorOperationReceiptLogic.Read=function(_,profile,key)
                reads=reads+1;assert(profile=='target')
                if revokeOnRead then capabilities={}end
                if key~=_OperatorOperationReceiptLogic:Key('source-operation','RECLAIM') then
                    return {ok=true,missing=lastReceipt==nil,value=lastReceipt and lastReceipt.raw or ''}
                end
                return {ok=true,missing=receiptMissing,value=_HttpService:JSONEncode(receipt)}
            end
            _PersistenceUnitOfWorkLogic={Begin=function()return {ok=true}end,
                Commit=function(_,unit,options)commits=commits+1;lastReceipt=options.operatorReceipt;return {ok=true}end,
                Rollback=function()error('unexpected rollback')end}
            ops=_OperatorOperationLogic
            function preview()return ops:PreviewRestore('op',{sourceOperationId='source-operation',reason='verified correction'})end
            function restore()return ops:Restore('op','source-operation','verified correction')end
        ''')

    def test_preview_and_restore_use_committed_receipt_not_old_forecast(self):
        self.lua.execute('''local p=preview();assert(p.ok and p.changes[1].quantity==20)
            assert(writes==0 and commits==0)
            local r=ops:CommitRestore('op',{previewId=p.previewId,clientActionId='client-action'})
            assert(r.ok and resourceData.gold==120 and resourceData.energy==7 and commits==1)
            assert(_HttpService:JSONDecode(lastReceipt.raw).changes[1].quantity==20)
            local again=restore();assert(again.ok and again.idempotent and commits==1)
        ''')

    def test_energy_restores_actual_receipt_quantity_once(self):
        self.lua.execute('''
            resourceData.energy={current=7}
            intent.changes={{kind='ENERGY',id='energy',quantity=20}}
            receipt.changes={{kind='ENERGY',id='energy',quantity=12}}
            local reviewed=preview()
            assert(reviewed.ok and reviewed.changes[1].quantity==12)
            assert(restore().ok and resourceData.energy.current==19 and commits==1)
            assert(restore().ok and resourceData.energy.current==19 and commits==1)
        ''')

    def test_energy_restore_rejects_missing_or_overflowed_balance(self):
        self.lua.execute('''
            intent.changes={{kind='ENERGY',id='energy',quantity=20}}
            receipt.changes={{kind='ENERGY',id='energy',quantity=12}}
            assert(not restore().ok and commits==0)
            resourceData.energy={current=9007199254740991}
            assert(not restore().ok and commits==0 and resourceData.energy.current==9007199254740991)
        ''')

    def test_uncommitted_source_is_blocked(self):
        self.lua.execute('''receiptMissing=true
            assert(preview().code=='RESTORE_SOURCE_UNCOMMITTED')
            assert(restore().code=='RESTORE_SOURCE_UNCOMMITTED' and writes==0 and commits==0)
        ''')

    def test_foreign_or_wrong_kind_receipt_is_blocked(self):
        self.lua.execute('''for _,change in ipairs({{'ownerProfileCode','foreign'},{'operationId','other-operation'},
                {'effectKind','RESTORE'},{'kind','OTHER'},{'schemaVersion',9}}) do
                local original=receipt[change[1]];receipt[change[1]]=change[2]
                assert(not preview().ok,change[1]);assert(not restore().ok,change[1])
                receipt[change[1]]=original
            end
            assert(writes==0 and commits==0)
        ''')

    def test_item_permission_does_not_restore_currency(self):
        self.lua.execute('''capabilities={ASSET_RECLAIM_ITEM=true}
            assert(not preview().ok);assert(not restore().ok)
            assert(writes==0 and commits==0)
        ''')

    def test_permission_revoked_during_receipt_read_blocks_effect(self):
        self.lua.execute('''revokeOnRead=true
            assert(not restore().ok and writes==0 and commits==0)
        ''')

    def test_start_audit_failure_has_no_effect(self):
        self.lua.execute('''failAudit=true
            assert(restore().code=='AUDIT_UNAVAILABLE')
            assert(resourceData.gold==100 and commits==0)
        ''')

    def test_result_audit_failure_reports_committed_not_failed_effect(self):
        self.lua.execute('''failResult=true
            local r=restore();assert(r.ok and r.code=='AUDIT_RESULT_PENDING' and r.effectState=='COMMITTED')
            assert(resourceData.gold==120 and commits==1)
            assert(restore().code=='AUDIT_RESULT_PENDING' and commits==1)
        ''')

    def test_revoke_during_audit_blocks_effect(self):
        self.lua.execute('''revokeOnAudit=true
            assert(not restore().ok and resourceData.gold==100 and commits==0)
        ''')

    def test_binding_created_while_waiting_for_account_lock_prevents_replay(self):
        self.lua.execute('''lockHook=function()
                ledger['BIND::restore-source-operation']=_HttpService:JSONEncode({operationId='other-restore'})
            end
            assert(not restore().ok and resourceData.gold==100 and commits==0)
        ''')

    def test_invalid_amounts_and_empty_changes_are_not_restored(self):
        self.lua.execute('''for _,q in ipairs({0,-1,0.5,1000000000001,'20'}) do
                receipt.changes[1].quantity=q;assert(not restore().ok)
            end
            receipt.changes={};assert(not restore().ok)
            assert(writes==0 and commits==0)
        ''')

    def test_equipment_restores_unlocked_and_does_not_restore_other_domains(self):
        self.lua.execute('''receipt.changes={{kind='EQUIPMENT',id='gear-1',quantity=1,
                snapshot={id='gear-1',locked=true,templateId='sword'}}}
            intent.changes=copy(receipt.changes)
            assert(restore().ok)
            assert(inventoryData.items['gear-1'].locked==false and resourceData.energy==7 and commits==1)
        ''')

    def test_existing_equipment_blocks_entire_restore(self):
        self.lua.execute('''receipt.changes={{kind='GOLD',id='gold',quantity=20},
                {kind='EQUIPMENT',id='gear-1',quantity=1,snapshot={id='gear-1'}}}
            intent.changes=copy(receipt.changes);inventoryData.items['gear-1']={id='gear-1'}
            assert(not restore().ok and resourceData.gold==100 and commits==0)
        ''')

    def test_full_inventory_defers_entire_restore_until_space_is_available(self):
        self.lua.execute('''receipt.changes={{kind='GOLD',id='gold',quantity=20},
                {kind='EQUIPMENT',id='gear-1',quantity=1,snapshot={id='gear-1'}}}
            intent.changes=copy(receipt.changes)
            inventoryData.capacity=1;inventoryData.items['filler']={id='filler'}
            local first=restore()
            assert(first.code=='INVENTORY_FULL' and resourceData.gold==100 and commits==0)
            assert(inventoryData.items['gear-1']==nil and inventoryData.items['filler']~=nil)
            inventoryData.items['filler']=nil
            local second=restore()
            assert(second.ok and resourceData.gold==120 and commits==1)
            assert(inventoryData.items['gear-1']~=nil)
        ''')

    def test_expired_or_foreign_preview_cannot_commit(self):
        self.lua.execute('''local p=preview();assert(p.ok)
            assert(ops:CommitRestore('other',{previewId=p.previewId,clientActionId='client-action'}).code=='PREVIEW_STALE')
            now=p.expiresAtUtcMs+1
            assert(ops:CommitRestore('op',{previewId=p.previewId,clientActionId='client-action'}).code=='PREVIEW_STALE')
            assert(writes==0 and commits==0)
        ''')


if __name__ == '__main__':
    unittest.main()
