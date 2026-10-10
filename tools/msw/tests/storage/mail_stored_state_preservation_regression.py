"""Authored mail readers/codecs preserve legacy evidence and reject unsupported storage.

JSON and shared I/O are detached ports; Queue/CAS and both storage readers run
their actual mLua bodies. This does not verify native IO or live player data.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class MailStoredStatePreservationRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ('PersonalMailQueueStorageLogic', 'GlobalMailCampaignStateStorageLogic'):
            self.h.load_class(name)
        self.h.lua.execute('''
            raw, missing, writes, corrupt = '', true, 0, 0
            _SharedStorageLogic = {
                Get=function()return {ok=true,value=raw,missing=missing,stale=false}end,
                RecordCorrupt=function()corrupt=corrupt+1 end,
                InitializeMailDocument=function(_,storage,key,nextRaw)
                    writes=writes+1;raw=nextRaw;missing=false;return {ok=true}
                end,
                CompareAndSwap=function(_,storage,key,expected,nextRaw)
                    assert(expected==raw);writes=writes+1;raw=nextRaw;return {ok=true}
                end}
            _OperationalFlagLogic={IsFeatureEnabled=function()return true end}
            _MailCatalogLogic={EnsureLoaded=function()return true end,
                MailTemplates={TEST={enabled=true}}}
            _UtcSchedulePolicyLogic={NowUtcMs=function()return 1800000000000 end}
            function setStored(data)
                raw=_HttpService:JSONEncode(data);missing=false;writes=0;corrupt=0
            end
        ''')

    def test_v1_migration_and_queue_cold_retry_preserve_unknown_fields_and_existing_receipts(self):
        self.h.lua.execute('''
            setStored({schemaVersion=1,revision=7,unknown={keep='top'},
                deliveries={{deliveryId='finished',templateId='TEST',delivered=true,unknown='done'},
                    {deliveryId='pending',templateId='TEST',deliverAtUtcMs=1800000001000,unknown='pending'}},
                receipts={schemaVersion=1,earlier=1790000000000}})
            local before=raw
            local port=_PersonalMailQueueStorageLogic
            local state=port:LoadState('recipient')
            assert(state.ok and state.data.schemaVersion==2)
            assert(state.data.unknown.keep=='top','migration discarded a stored unknown field')
            assert(state.data.receipts.earlier==1790000000000,'migration discarded an existing receipt')
            assert(state.data.receipts.finished==1800000000000)
            assert(#state.data.deliveries==1 and state.data.deliveries[1].unknown=='pending')
            assert(raw==before and writes==0,'load must not save a migration')
            assert(port:Queue('recipient','TEST','new',1800000002000).ok)
            local cold=port:LoadState('recipient')
            assert(cold.ok and cold.data.schemaVersion==2 and cold.data.revision==8)
            assert(cold.data.unknown.keep=='top' and cold.data.receipts.earlier==1790000000000)
            assert(cold.data.receipts.finished==1800000000000 and #cold.data.deliveries==2)
            before=raw
            assert(port:Queue('recipient','TEST','new',1800000002000).code=='ALREADY_QUEUED')
            assert(port:Queue('recipient','TEST','finished',1800000002000).code=='ALREADY_DELIVERED')
            assert(raw==before and writes==1)
        ''')

    def test_codec_preserves_unknown_envelope_fields_and_explicit_empty_array_without_mutation(self):
        self.h.lua.execute('''
            local data={schemaVersion=2,revision=3,deliveries={},
                receipts={schemaVersion=1,old=1790000000000},unknown={keep='envelope'}}
            local before=_HttpService:JSONEncode(data)
            local encoded=_PersonalMailQueueStorageLogic:EncodeState(data)
            assert(string.find(encoded,'"deliveries":[]',1,true),'empty deliveries must retain their array shape')
            local cold=_HttpService:JSONDecode(encoded)
            assert(cold.unknown.keep=='envelope' and cold.receipts.old==1790000000000,
                'codec must not select a subset of stored fields')
            assert(_HttpService:JSONEncode(data)==before)
        ''')

    def test_existing_empty_documents_are_rejected_and_genuine_absence_keeps_defaults(self):
        self.h.lua.execute('''
            raw='';missing=false
            local personal=_PersonalMailQueueStorageLogic:LoadState('recipient')
            local campaign=_GlobalMailCampaignStateStorageLogic:LoadCampaignState()
            assert(not personal.ok and personal.code=='PERSONAL_MAIL_STATE_INVALID')
            assert(not campaign.ok and campaign.code=='MAIL_CAMPAIGN_SCHEMA_INVALID')
            assert(raw=='' and writes==0 and corrupt==2)
            assert(not _PersonalMailQueueStorageLogic:Queue('recipient','TEST','new',1).ok)
            assert(writes==0)
            missing=true
            personal=_PersonalMailQueueStorageLogic:LoadState('recipient')
            campaign=_GlobalMailCampaignStateStorageLogic:LoadCampaignState()
            assert(personal.ok and personal.data.schemaVersion==2 and #personal.data.deliveries==0)
            assert(campaign.ok and campaign.data.schemaVersion==1 and #campaign.data.campaigns==0)
        ''')

    def test_unsupported_receipt_branch_and_invalid_revision_never_reach_queue_write(self):
        self.h.lua.execute('''
            local port=_PersonalMailQueueStorageLogic
            for _,receipts in ipairs({false,'corrupt',{schemaVersion=2,old={future='keep'}},
                {schemaVersion=1,old={future='keep'}}}) do
                setStored({schemaVersion=2,revision=7,deliveries={{deliveryId='pending',templateId='TEST'}},
                    receipts=receipts,unknown={keep='bytes'}})
                local before=raw
                local state=port:LoadState('recipient')
                assert(not state.ok and state.code=='PERSONAL_MAIL_STATE_INVALID')
                local ok,result=pcall(function()return port:Queue('recipient','TEST','new',1)end)
                assert(ok and not result.ok and result.code=='PERSONAL_MAIL_STATE_INVALID')
                assert(raw==before and writes==0)
            end
            for _,revision in ipairs({false,'7',-1,0.5,9007199254740992}) do
                setStored({schemaVersion=2,revision=revision,deliveries={},receipts={schemaVersion=1}})
                local before=raw
                local ok,result=pcall(function()return port:Queue('recipient','TEST','new',1)end)
                assert(ok and not result.ok and result.code=='PERSONAL_MAIL_STATE_INVALID')
                assert(raw==before and writes==0)
            end
        ''')

    def test_supported_v1_v2_legacy_missing_fields_and_disabled_feature_keep_contract(self):
        self.h.lua.execute('''
            local port=_PersonalMailQueueStorageLogic
            for _,version in ipairs({1,2}) do
                setStored({schemaVersion=version,deliveries={{deliveryId='pending',templateId='TEST'}},
                    unknown={keep='legacy'}})
                assert(port:LoadState('recipient').ok)
                assert(port:Queue('recipient','TEST','new',1).ok)
                local cold=port:LoadState('recipient')
                assert(cold.ok and cold.data.schemaVersion==2 and cold.data.revision==1)
                assert(cold.data.unknown.keep=='legacy' and #cold.data.deliveries==2)
                local before=raw
                _OperationalFlagLogic.IsFeatureEnabled=function()return false end
                assert(port:Queue('recipient','TEST','blocked',1).code=='FEATURE_DISABLED')
                assert(raw==before and writes==1)
                _OperationalFlagLogic.IsFeatureEnabled=function()return true end
            end
        ''')

    def test_mailbox_validation_refuses_unsupported_branches_before_cache_normalization(self):
        self.h.load_class('PlayerGeneralMailComponent')
        self.h.lua.execute('''
            local mail=_PlayerGeneralMailComponent
            for _,key in ipairs({'mails','delivered','claimed'}) do
                for _,branch in ipairs({false,'corrupt',{schemaVersion=2}}) do
                    local data={schemaVersion=1,mails={schemaVersion=1},
                        delivered={schemaVersion=1},claimed={schemaVersion=1},unknown={keep='bytes'}}
                    data[key]=branch
                    local original=_HttpService:JSONEncode(data)
                    mail:Hydrate(original)
                    local ok,valid=pcall(function()return mail:ValidatePayload()end)
                    assert(ok and not valid,'unsupported mailbox was accepted or threw during normalization')
                    assert(mail:CreateWorkingCopy()==nil and mail.PayloadJson==original)
                end
            end
            for _,rows in ipairs({{{mailId='legacy'},{unknown='unreadable-row'}},
                {{mailId='legacy',unknown='first'},{mailId='legacy',unknown='second'}}}) do
                local original=_HttpService:JSONEncode({schemaVersion=1,mails=rows,
                    delivered={schemaVersion=1},claimed={schemaVersion=1}})
                mail:Hydrate(original)
                assert(not mail:ValidatePayload() and mail:CreateWorkingCopy()==nil,
                    'legacy array conversion must not discard or overwrite an existing mail row')
                assert(mail.PayloadJson==original)
            end
        ''')

    def test_mailbox_legacy_array_and_current_maps_keep_receipts_rows_and_unknown_fields(self):
        self.h.load_class('PlayerGeneralMailComponent')
        self.h.lua.execute('''
            _UtcSchedulePolicyLogic.NormalizePersistedUtcMs=function(_,value)return value end
            local mail=_PlayerGeneralMailComponent
            for _,mails in ipairs({{{mailId='legacy',createdAtUtcMs=10,expiresAtUtcMs=20,
                claimed=false,read=false,revoked=false,unknown='row'}},
                {schemaVersion=1,legacy={mailId='legacy',createdAtUtcMs=10,expiresAtUtcMs=20,
                claimed=false,read=false,revoked=false,unknown='row'}}}) do
                local data={schemaVersion=1,mails=mails,delivered={old=11},claimed={older=12},unknown={keep='top'}}
                local original=_HttpService:JSONEncode(data)
                mail:Hydrate(original)
                assert(mail:ValidatePayload() and mail.PayloadJson==original)
                local draft=mail:CreateWorkingCopy()
                assert(draft.mails.legacy.unknown=='row' and draft.unknown.keep=='top')
                assert(draft.delivered.old==11 and draft.claimed.older==12)
                draft.mails.legacy.read=true
                mail:ReplaceData(draft)
                local cold=mail:CreateWorkingCopy()
                assert(cold.mails.legacy.read and not cold.mails.legacy.claimed)
                assert(cold.delivered.old==11 and cold.claimed.older==12 and cold.unknown.keep=='top')
            end
        ''')

    def test_durable_claim_receipt_is_authority_for_single_all_and_display_even_with_legacy_flag(self):
        import importlib.util
        path = ROOT / 'tools/msw/tests/economy/mail_working_copy_regression.py'
        spec = importlib.util.spec_from_file_location('mail_claim_fixture', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        case = module.MailWorkingCopyRegression(methodName='runTest')
        case.setUp()
        case.lua.execute('''
            fixture({legacy=entry('legacy',now+100000,false)},false)
            local data=mail:CreateWorkingCopy()
            data.claimed.legacy=now-1000
            data.mails.legacy.claimed=false
            mail:ReplaceData(data)
            local originalResources=resources.PayloadJson
            local single=_GeneralMailLogic:Claim(owner,'legacy','single-new-action')
            assert(single.ok and single.code=='ALREADY_CLAIMED' and balance()==0)
            local all=_GeneralMailLogic:ClaimAll(owner,'all-new-action')
            assert(all.ok and all.claimedCount==0,'ClaimAll ignored a durable claim receipt')
            assert(balance()==0 and resources.PayloadJson==originalResources)
            assert(state('legacy')=='CLAIMED','display ignored the same durable claim receipt')
            assert(mail:GetData().claimed.legacy==now-1000)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
