"""Actual authored lookup methods; native storage is read-only and explicit."""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class AccountInspectionTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        for name in ['OperatorInspectionPolicyLogic', 'OperatorAccountInspectionLogic', 'PersistencePayloadCodecLogic', 'MasterDataValueLogic']:
            self.h.load_class(name)
        self.h.load_class('SharedStorageLogic', {'ReadAccountInspectionKeys', 'ReserveOperatorAuditSequence', 'ReadOperatorAuditPartition'})
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv').open(encoding='utf-8-sig') as f:
            desc = {r['domainKey']: dict(codecId=r['codecId'], schemaVersion=int(r['schemaVersion']), maxBytes=int(r['maxBytes'])) for r in csv.DictReader(f)}
        self.lua.globals().descriptors = self.lua.table_from(desc, recursive=True)
        self.lua.execute('''
            inspector = _OperatorAccountInspectionLogic
            reads=0; allowed=true; fail=false; pageFail=false; revoke=false; values={}
            _OperatorAuthorizationLogic={HasCapability=function(_,user,cap)
                assert(user=='operator' and cap=='ACCOUNT_READ'); return allowed end}
            _UtcSchedulePolicyLogic={NowUtcMs=function() return 123456 end}
            _PersistenceDomainRegistryLogic={GetDescriptor=function(_,key) return descriptors[key] end}
            _DataStorageService={GetUserDataStorage=function(_,profile)
                assert(profile=='target'); reads=reads+1
                return setmetatable({BatchGetAndWait=function(_,keys)
                    assert(#keys==10)
                    local anchors={}; for _,key in ipairs(keys)do anchors[key]=true end
                    assert(anchors.PlayerCore and anchors.QuestProgress)
                    if fail then return 42,nil end
                    if revoke then allowed=false end
                    local items={}
                    for _,key in ipairs(keys) do if values[key] then
                        table.insert(items,{KeyInfo={Key=key},Value=values[key]}) end end
                    return 0,{IsLastPage=not pageFail,GetCurrentPageDatas=function() return items end,
                        LoadNextPageAndWait=function() return 99 end}
                end},{__index=function(_,name) error('Unexpected storage operation: '..name) end})
            end}
        ''')

    def test_exact_reference_lookup_before_twenty_row_sample(self):
        self.lua.execute('''local ops={schemaVersion=1}
            for i=1,35 do ops['bid:req-'..i]={operationId='op-'..i,amount=i,status='COMMITTED'} end
            values.Resources=_HttpService:JSONEncode({schemaVersion=4,financialOps=ops})
            local r=inspector:InspectWithReceipt('operator','target','ref:req-35')
            assert(r.ok and reads==1)
            local out=_HttpService:JSONEncode(r.account.rows)
            assert(string.find(out,'amount=35',1,true) and string.find(out,'matches=1',1,true))
            assert(not string.find(out,'amount=34',1,true))
            revoke=true
            assert(inspector:InspectWithReceipt('operator','target','ref:req-35').account==nil)
        ''')

    def test_nested_settlement_evidence_and_planned_amount_are_distinct(self):
        self.lua.execute("""
            values.PendingJobs=_HttpService:JSONEncode({schemaVersion=descriptors.PendingJobs.schemaVersion,jobs={squad={jobId='auto-1',
                state='CLAIMABLE',settlement={settlementId='settlement:auto-1',state='BLOCKED_USER_CHOICE',
                appliedStages={GRANT_RESOURCES=true},cargo={gold=123}}}}})
            local r=inspector:InspectWithReceipt('operator','target','ref:settlement:auto-1')
            assert(r.ok)
            local out=_HttpService:JSONEncode(r.account.rows)
            assert(string.find(out,'matches=1',1,true))
            assert(string.find(out,'SETTLEMENT_CHECKPOINT_RECORDED',1,true))
            assert(string.find(out,'BLOCKED_USER_CHOICE',1,true))
            assert(string.find(out,'applied.GRANT_RESOURCES=true',1,true))
            assert(string.find(out,'PLANNED_CARGO_NOT_PROOF_OF_GRANT',1,true))
            assert(not string.find(out,'COMPLETED_CLAIM_RECORDED',1,true))
        """)

    def test_completed_auto_nested_result_and_replay_reference(self):
        self.lua.execute("""
            local rows={}
            inspector:ProjectMatching(rows,'PendingJobs',{jobs={squad={jobId='auto-2',state='SETTLEMENT',
                result={status='COMPLETE',snapshotStorageKey='archive:auto-2',signature='sig-1',
                settlement={settlementId='settlement:auto-2',state='COMPLETE',cargo={gold=50}}}}}},'settlement:auto-2')
            local out=_HttpService:JSONEncode(rows)
            assert(#rows==1 and string.find(out,'COMPLETED_SETTLEMENT_RECORDED',1,true))
            assert(string.find(out,'archive:auto-2',1,true))
            assert(string.find(out,'NOT_LOADED_OR_VALIDATED',1,true))
            assert(not inspector:MatchesReference('x',{runId='x'},''))
            assert(not inspector:MatchesReference('x',{runId='x'},'xx'))
        """)

    def test_denied_and_invalid_never_access_target_storage(self):
        self.lua.execute('''
            allowed=false
            assert(inspector:Inspect('operator','target').code=='CAPABILITY_FORBIDDEN')
            allowed=true
            for _,v in ipairs({'','a b','a/b','<x>',string.rep('x',65)}) do
                assert(inspector:Inspect('operator',v).code=='PROFILE_CODE_INVALID')
            end
            assert(reads==0)
        ''')

    def test_missing_read_failure_page_failure_and_revocation_distinct(self):
        self.lua.execute('''
            local result=inspector:Inspect('operator','target')
            assert(result.ok and result.code=='ACCOUNT_STORAGE_EMPTY')
            assert(#result.account.rows==10 and result.account.rows[2].label=='PlayerCore / MISSING')
            fail=true; assert(inspector:Inspect('operator','target').code=='ACCOUNT_READ_FAILED')
            fail=false; pageFail=true
            assert(inspector:Inspect('operator','target').code=='ACCOUNT_READ_FAILED')
            pageFail=false; revoke=true
            local denied=inspector:Inspect('operator','target')
            assert(denied.code=='CAPABILITY_FORBIDDEN' and denied.account==nil)
        ''')

    def test_actual_codec_invalid_future_and_legacy_no_rewrite(self):
        self.lua.execute('''
            values.Resources='{"schemaVersion":4,"gold":987,"wallet":{"schemaVersion":1,"crystal":4},"financialOps":{"schemaVersion":1}}'
            values.Characters='{"schemaVersion":2,"characters":[]}'
            values.Inventory='{"schemaVersion":999}'
            values.ActiveRun='broken-json'
            local before=_HttpService:JSONEncode(values)
            local result=inspector:Inspect('operator','target')
            assert(result.ok and result.code=='ACCOUNT_PARTIAL')
            local out=_HttpService:JSONEncode(result.account.rows)
            assert(string.find(out,'gold=987',1,true))
            assert(string.find(out,'FUTURE_SCHEMA',1,true))
            assert(string.find(out,'DECODE_FAILED',1,true))
            assert(string.find(out,'legacy=true',1,true))
            assert(_HttpService:JSONEncode(values)==before and reads==1)
            assert(result.account.source=='PERSISTED_ONLY')
        ''')

    def test_bound_projection_sanitization_and_nested_pending_state(self):
        self.lua.execute('''
            local data={schemaVersion=1,mails={schemaVersion=1},claimed={schemaVersion=1}}
            for i=1,120 do data.mails['mail'..i]={mailId='mail'..i,templateId='<bad>',claimed=false,secret='NEVER_EXPOSE'} end
            local rows={}; inspector:Project(rows,'GeneralMail',data)
            assert(#rows==22 and string.find(rows[1].detail,'storedCount=120',1,true))
            local out=_HttpService:JSONEncode(rows)
            assert(not string.find(out,'NEVER_EXPOSE',1,true) and not string.find(out,'<bad>',1,true))
            assert(string.find(out,'_bad_',1,true))
            rows={}; inspector:Project(rows,'PendingJobs',{jobs={a={jobId='job',result={status='BLOCKED'}}},
                marketReleaseOutbox={listing={listingId='L',state='ACTIVATE_PENDING'}},
                lifecycle={jobs={heal={jobId='H',kind='HEAL',state='RUNNING'}}}})
            out=_HttpService:JSONEncode(rows)
            assert(string.find(out,'BLOCKED',1,true) and string.find(out,'ACTIVATE_PENDING',1,true)
                and string.find(out,'HEAL',1,true))
        ''')

    def test_command_catalog_and_audit_required_before_read(self):
        self.h.load_class('OperatorCommandLogic')
        with (ROOT/'RootDesk/MyDesk/Data/Catalogs/CommandDefinitionData.csv').open(encoding='utf-8-sig') as f:
            row=next(r for r in csv.DictReader(f) if r['commandId']=='ACCOUNT_INSPECT')
        self.assertEqual((row['requiredCapability'],row['isMutation'],row['isPublishedBuildAllowed']),('ACCOUNT_READ','false','true'))
        self.lua.execute('''
            Environment={IsMakerPlay=function() return true end, IsPublishedPlay=function() return false end}
            _OperationalFlagLogic.IsFeatureEnabled=function() return true end
            _OperatorAuthorizationLogic.IsAuthorized=function() return true end
            _OperatorCatalogLogic={EnsureLoaded=function() return true end,Resolve=function()
                return {enabled=true,execSpace='SERVER',handlerId='ACCOUNT_INSPECT',keyword='accountinspect',
                    requiredCapability='ACCOUNT_READ',minArgs=1,maxArgs=1,redactionPolicy='TARGET_ONLY',isPublishedBuildAllowed=true}
            end}
            local auditOK=false; local events={}
            _OperatorAuditStorageLogic={Record=function(_,user,action,target)
                table.insert(events,action); assert(target=='accountinspect:target')
                return {ok=auditOK,recordId='audit1'} end}
            local command=_OperatorCommandLogic; command:OnBeginPlay()
            assert(command:ExecuteForUser('operator','accountinspect target').code=='AUDIT_UNAVAILABLE')
            assert(reads==0)
            auditOK=true; local r=command:ExecuteForUser('operator','accountinspect target')
            assert(r.ok and reads==1 and r.auditId=='audit1' and r.auditState=='COMMITTED')
            assert(events[#events]=='COMMAND_RESULT')
        ''')

    def test_empty_stored_value_is_not_missing(self):
        self.lua.execute('''
            values.Resources=''
            local result=inspector:Inspect('operator','target')
            assert(result.code=='ACCOUNT_PARTIAL')
            assert(string.find(_HttpService:JSONEncode(result.account.rows),'EMPTY_PAYLOAD',1,true))
        ''')

    def test_server_receipts_are_bounded_recent_and_read_only(self):
        self.lua.execute('''
            local data={financialOps={schemaVersion=1},financialOpOrder={'__ORDER_SENTINEL__'},appliedOps={schemaVersion=1}}
            for i=1,35 do local id='bid'..i
                data.financialOps[id]={kind='MARKET_BID',status=i==35 and 'DEBITED' or 'COMMITTED',
                    amount=i*100,debit=i*100,resultCode='OK',marketAckPending=i==35,secret='NEVER_EXPOSE'}
                table.insert(data.financialOpOrder,id)
            end
            local before=_HttpService:JSONEncode(data)
            local rows={};inspector:Project(rows,'Resources',data)
            local first=nil;local count=0
            for _,row in ipairs(rows) do if string.find(row.label,'trade and grant receipts / ',1,true) then
                first=first or row;count=count+1 end end
            assert(count==20 and string.find(first.detail,'id=bid35',1,true))
            assert(string.find(first.detail,'status=DEBITED',1,true) and string.find(first.detail,'resultCode=OK',1,true))
            assert(not string.find(_HttpService:JSONEncode(rows),'NEVER_EXPOSE',1,true))
            assert(_HttpService:JSONEncode(data)==before)
        ''')

    def test_exact_payment_receipt_owner_missing_failure_and_permission(self):
        self.h.load_class('PaidCrystalLedgerLogic')
        self.lua.execute('''
            local receiptReads=0; local missing=false; local broken=false; local receiptRevoke=false
            local receipt={schemaVersion=1,purchaseId='purchase-1',productId='SKU',ownerProfileCode='target',
                purchasedAtUtcMs=1000,baseQuantity=100,bonusQuantity=100,grantedQuantity=200,
                firstPurchaseBonus=true,benefitEpoch=0}
            _PaidCrystalLedgerLogic.ReceiptKey=function(_,id)return 'PaidCrystalV1:'..id end
            _PaidCrystalReceiptStorageLogic={ReadReceipt=function(_,profile,key)
                receiptReads=receiptReads+1;assert(profile=='target' and key=='PaidCrystalV1:purchase-1')
                if receiptRevoke then allowed=false end
                if broken then return {ok=false} end
                return {ok=true,found=not missing,raw=_HttpService:JSONEncode(receipt)} end}
            allowed=false
            assert(inspector:InspectWithReceipt('operator','target','purchase-1').code=='CAPABILITY_FORBIDDEN')
            allowed=true
            assert(inspector:InspectWithReceipt('operator','target','a b').code=='PURCHASE_ID_INVALID')
            assert(reads==0 and receiptReads==0)
            local result=inspector:InspectWithReceipt('operator','target','purchase-1')
            assert(result.account.paymentReceiptStatus=='GAME_GRANT_RECORDED')
            assert(string.find(result.account.rows[1].detail,'grantedQuantity=200',1,true))
            receipt.ownerProfileCode='another'
            result=inspector:InspectWithReceipt('operator','target','purchase-1')
            assert(result.account.paymentReceiptStatus=='INVALID_RECEIPT')
            assert(not string.find(result.account.rows[1].detail,'grantedQuantity',1,true))
            missing=true;assert(inspector:InspectWithReceipt('operator','target','purchase-1').account.paymentReceiptStatus=='NOT_FOUND')
            broken=true;assert(inspector:InspectWithReceipt('operator','target','purchase-1').account.paymentReceiptStatus=='READ_FAILED')
            receiptRevoke=true;result=inspector:InspectWithReceipt('operator','target','purchase-1')
            assert(result.code=='CAPABILITY_FORBIDDEN' and result.account==nil)
        ''')

    def test_audit_unique_slots_holes_limits_and_legacy_snapshot(self):
        self.h.load_class('OperatorAuditStorageLogic')
        self.lua.execute('''
            local audit=_OperatorAuditStorageLogic
            audit.PolicyRules={OPS_AUDIT_RECORDS_PER_DAY_MAX=4, OPS_AUDIT_SNAPSHOT_DAYS=1, OPS_AUDIT_SNAPSHOT_MAX=50}
            local count=0; local failWrite=false; local records={}
            _SharedStoragePolicyCatalogLogic={GetString=function() return 'audit' end}
            _UtcSchedulePolicyLogic.GetCycleStartUtcMs=function() return 123 end
            _UtcSchedulePolicyLogic.NormalizePersistedUtcMs=function(_,v) return v end
            _DataStorageService={GetSortableDataStorage=function(_,name)
                assert(name=='audit_INDEX_V2')
                return {IncreaseAndWait=function() count=count+1; return 0,count end,
                    GetAndWait=function() return 0,count end}
            end,GetGlobalDataStorage=function(_,name)
                assert(name=='audit')
                return {BatchGetAndWait=function(_,keys)
                    local items={}
                    for _,key in ipairs(keys) do if records[key] then table.insert(items,{KeyInfo={Key=key},Value=records[key]}) end end
                    return 0,{IsLastPage=true,GetCurrentPageDatas=function() return items end}
                end}
            end}
            _SharedStorageLogic.SetOnce=function(_,name,key,value)
                assert(records[key]==nil, 'Audit entry overwritten')
                if failWrite then return {ok=false,nativeCode=1000004} end
                records[key]=value; return {ok=true}
            end
            _SharedStorageLogic.Get=function() return {ok=true,value='{"schemaVersion":1,"records":[{"recordId":"legacy","atUtcMs":1}]}'} end
            assert(audit:Record('op','READ','target',true,'OK').ok)
            failWrite=true; assert(not audit:Record('op','READ','target',true,'OK').ok)
            failWrite=false; assert(audit:Record('op','READ','target',true,'OK').ok)
            local rows=audit:BuildSnapshot()
            assert(#rows==3 and rows[3].recordId=='legacy')
            assert(records['day:123:record:1'] and records['day:123:record:2']==nil and records['day:123:record:3'])
            assert(audit:Record('op','READ','target',true,'OK').ok)
            assert(audit:Record('op','READ','target',true,'OK').code=='OPERATOR_AUDIT_PARTITION_FULL')
        ''')

    def test_ui_ignores_stale_and_closed_responses(self):
        self.h.load_class('OperationsAdminUILogic', {'HandleAccountResult'})
        self.lua.execute('''
            ui=_OperationsAdminUILogic
            ui.AccountRequestId='current';ui.CurrentTab='ACCOUNT';ui.ScreenRoot={Enable=true}
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function() return {clientActionId='old'} end,
                DecodeObject=function() error('Stale result was decoded') end}
            ui:HandleAccountResult({Topic='REQUEST_RESULT',Action='ExecuteOperatorCommand'})
            assert(ui.AccountRequestId=='current')
            ui.ScreenRoot.Enable=false
            _UIPresentationEventBusLogic.DecodePresentationEnvelope=function() error('Closed screen accepted result') end
            ui:HandleAccountResult({Topic='REQUEST_RESULT',Action='ExecuteOperatorCommand'})
        ''')


if __name__ == '__main__':
    unittest.main()
