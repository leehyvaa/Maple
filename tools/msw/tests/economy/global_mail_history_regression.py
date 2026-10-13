"""Bounded global-mail heads retain immutable v1 evidence, payouts and retry IDs.

Authored mail/CAS/UoW methods execute against detached native storage ports.
No live accounts, mail campaigns or shared storage are used.
"""
from pathlib import Path
import csv
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import campaign_revoke_regression as fixture


class GlobalMailHistoryRegression(unittest.TestCase):
    def setUp(self):
        self.case = fixture.CampaignRevokeRegression(methodName="runTest")
        self.case.setUp()
        self.h, self.lua = self.case.h, self.case.lua
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/GeneralMailTemplateData.csv").open(encoding="utf-8-sig", newline="") as f:
            templates = {r["templateId"]: {**r, "enabled": r["enabled"] == "true", "retentionDays": int(r["retentionDays"])} for r in csv.DictReader(f)}
        self.lua.globals().authoredTemplates = self.lua.table_from(templates, recursive=True)
        self.lua.execute('''
            _UserService.UserEntities.Values={}
            port=_GlobalMailCampaignStateStorageLogic
            pages,pageWrites,guid,limit,pageReadCode,pageWriteMode={},0,0,32768,0,'ok'
            _SharedStoragePolicyCatalogLogic.GetInteger=function()return limit end
            _UtilLogic.NewGuid=function()guid=guid+1;return string.format('%032x',guid)end
            local get,update=globalStore.GetAndWait,globalStore.UpdateAndWait
            globalStore.GetAndWait=function(self,key)
                if key=='campaigns' then return get(self,key) end
                assert(string.sub(key,1,8)=='history:')
                if pageReadCode~=0 then return pageReadCode,nil end
                if pages[key]==nil then return 1000002,nil end
                return 0,pages[key]
            end
            globalStore.SetAndWait=function(self,key,value)
                assert(string.sub(key,1,8)=='history:' and pages[key]==nil)
                pageWrites=pageWrites+1
                if pageWriteMode=='credit' then return 1000005 end
                if pageWriteMode=='timeout' then return 1000004 end
                pages[key]=value
                if pageWriteMode=='lost' then return 1000004 end
                return 0
            end
            function seedNearLimit()
                local rows={}
                for i=1,8 do rows[i]={campaignId='old-'..i,templateId='TEST',createdAtUtcMs=now,
                    revoked=true,unknown=string.rep('x',70)} end
                rows[9]={campaignId='first',templateId='TEST',createdAtUtcMs=now,revoked=false}
                globalRaw=_HttpService:JSONEncode({schemaVersion=1,revision=18,campaigns=rows,unknown={keep='root'}})
                original=globalRaw;limit=#globalRaw+100
            end
            function readyPaid()
                for id,t in pairs(authoredTemplates)do _MailCatalogLogic.MailTemplates[id]=t end
                resources:Hydrate('{"schemaVersion":1,"dataVersion":1,"gold":0,"wallet":{"schemaVersion":1,"dimension_crystal":0},"paidDimensionCrystal":0,"appliedOps":{"schemaVersion":1}}')
                persisted.Resources=resources.PayloadJson
                assert(campaign:Register('PAID_CRYSTAL_COMPENSATION_10','paid').ok)
                assert(campaign:ReconcileCampaigns(owner,campaign:LoadCampaignState().data).complete)
                assert(campaign:SaveOnlineMail(owner,'PAID_FIXTURE',2))
            end
        ''')

    def test_actual_paid_template_single_claim_reload_and_duplicate(self):
        self.lua.execute('''readyPaid()
            assert(_GeneralMailLogic:Claim(owner,'mail:campaign:paid','one').ok)
            local wallet=_DimensionCrystalSplitLogic:BuildView(resources:GetData())
            assert(wallet.total==10 and wallet.paid==10 and wallet.free==0)
            assert(mail:GetData().mails['mail:campaign:paid'].campaignPaidCrystalGranted==10)
            finishLogin()
            assert(_GeneralMailLogic:Claim(owner,'mail:campaign:paid','again').code=='ALREADY_CLAIMED')
            assert(resources:GetData().paidDimensionCrystal==10)
            assert(mail:GetData().mails['mail:campaign:paid'].campaignPaidCrystalGranted==10)
        ''')

    def test_paid_claim_all_rollback_then_retry_keeps_paid_receipt_once(self):
        self.lua.execute('''readyPaid();accountCode=1000001
            assert(not _GeneralMailLogic:ClaimAll(owner,'failed').ok)
            assert(resources:GetData().paidDimensionCrystal==0)
            assert(not mail:GetData().mails['mail:campaign:paid'].claimed)
            assert(mail:GetData().mails['mail:campaign:paid'].campaignPaidCrystalGranted==nil)
            accountCode=0;finishLogin()
            assert(_GeneralMailLogic:ClaimAll(owner,'retry').ok)
            assert(resources:GetData().paidDimensionCrystal==10)
            finishLogin();assert(_GeneralMailLogic:ClaimAll(owner,'again').claimedCount==0)
            assert(resources:GetData().paidDimensionCrystal==10)
        ''')

    def test_projection_keeps_legacy_free_history_and_marks_pending_and_new_paid_claims(self):
        self.lua.execute('''readyPaid()
            local function projected()
                for _,row in ipairs(_GeneralMailLogic:BuildSnapshot(owner))do
                    if row.mailId=='mail:campaign:paid'then return row end
                end
            end
            local original=mail.PayloadJson
            assert(projected().paidCrystalAttachment and mail.PayloadJson==original)
            local data=mail:CreateWorkingCopy()
            data.mails['mail:campaign:paid'].claimed=true
            data.claimed['mail:campaign:paid']=now
            data.mails['mail:campaign:paid'].unknown={keep='past'}
            mail:Store(data);original=mail.PayloadJson
            assert(not projected().paidCrystalAttachment and mail.PayloadJson==original)
            assert(_GeneralMailLogic:Claim(owner,'mail:campaign:paid','old-already-claimed').code=='ALREADY_CLAIMED')
            assert(resources:GetData().paidDimensionCrystal==0 and mail:GetData().mails['mail:campaign:paid'].unknown.keep=='past')
        ''')

    def test_revoked_campaign_cannot_pay_paid_and_personal_template_stays_free(self):
        self.lua.execute('''readyPaid();assert(campaign:Revoke('paid').ok)
            assert(not _GeneralMailLogic:Claim(owner,'mail:campaign:paid','blocked').ok)
            assert(_GeneralMailLogic:DeliverTemplate(owner,'PAID_CRYSTAL_COMPENSATION_10','personal:test'))
            assert(_GeneralMailLogic:Claim(owner,'mail:personal:test','personal').ok)
            local wallet=_DimensionCrystalSplitLogic:BuildView(resources:GetData())
            assert(wallet.total==10 and wallet.paid==0 and wallet.free==10)
        ''')

    def test_rollover_preserves_exact_original_unknown_fields_and_reconnect_evidence(self):
        self.lua.execute('''seedNearLimit()
            assert(campaign:Register('TEST','new').ok)
            local head=_HttpService:JSONDecode(globalRaw)
            assert(head.schemaVersion==2 and pages[head.historyPageKey]==original and #globalRaw<=limit)
            port:OnEndPlay();_SharedStorageLogic.LastKnownGood={}
            local loaded=campaign:LoadCampaignState()
            assert(loaded.ok and #loaded.data.campaigns==10 and loaded.data.unknown.keep=='root')
            assert(campaign:CountActiveCampaigns(loaded.data.campaigns)==2)
            local before,writes=globalRaw,casCalls
            assert(campaign:Register('TEST','old-1').code=='ALREADY_REGISTERED')
            assert(campaign:Revoke('old-1').code=='ALREADY_REVOKED')
            assert(globalRaw==before and casCalls==writes)
            local seen={};for _,row in ipairs(loaded.data.campaigns)do seen[row.campaignId]=row end
            assert(seen['old-1'].unknown==string.rep('x',70) and seen['old-1'].revoked)
            assert(campaign:ReconcileCampaigns(owner,loaded.data).complete)
            assert(campaign:SaveOnlineMail(owner,'HISTORY_RELOAD',loaded.data.revision))
            finishLogin()
            assert(mail:GetData().delivered['campaign:first']==now and mail:GetData().mails['mail:campaign:new'])
            assert(not mail:GetData().mails['mail:campaign:old-1'])
        ''')

    def test_global_paid_approval_does_not_allow_frozen_only_energy_or_league_grants(self):
        self.lua.execute('''readyPaid()
            for _,attachment in ipairs({{energy=1},{leagueTicket=1}})do
                local result=_GeneralMailLogic:GrantAttachmentWithApproval(owner,attachment,'restricted',false,true)
                assert(not result.ok and result.code=='MAIL_ATTACHMENT_ITEM_INVALID')
            end
            assert(resources:GetData().paidDimensionCrystal==0)
        ''')

    def test_more_than_83_real_template_cycles_preserve_all_ids_under_bound(self):
        self.lua.execute('''
            for id,t in pairs(authoredTemplates)do _MailCatalogLogic.MailTemplates[id]=t end
            for i=1,250 do
                local id='history-'..i
                local result=campaign:Register('PAID_CRYSTAL_COMPENSATION_10',id)
                assert(result.ok,result.code);assert(campaign:Revoke(id).ok)
                assert(#globalRaw<=limit)
            end
            port:OnEndPlay();_SharedStorageLogic.LastKnownGood={}
            local state=campaign:LoadCampaignState()
            assert(state.ok and #state.data.campaigns==251 and campaign:CountActiveCampaigns(state.data.campaigns)==1)
            assert(pageWrites>=3)
            for _,raw in pairs(pages)do assert(#raw<=limit)end
            assert(campaign:Register('TEST','history-1').code=='ALREADY_REGISTERED')
        ''')

    def test_archive_write_failure_never_replaces_root_and_later_retry_recovers(self):
        self.lua.execute('''
            for _,mode in ipairs({'credit','timeout'})do
                seedNearLimit();pageWriteMode=mode
                local before=globalRaw;local result=campaign:Register('TEST','new')
                assert(not result.ok and result.code=='MAIL_CAMPAIGN_ARCHIVE_UNCONFIRMED' and result.retryable==false)
                assert(globalRaw==before and casCalls==0)
            end
            pageWriteMode='ok';assert(campaign:Register('TEST','new').ok)
            assert(#campaign:LoadCampaignState().data.campaigns==10)
        ''')

    def test_lost_archive_ack_requires_exact_fresh_readback(self):
        self.lua.execute('''seedNearLimit();pageWriteMode='lost'
            assert(campaign:Register('TEST','new').ok and pageWrites==1)
            assert(pages[_HttpService:JSONDecode(globalRaw).historyPageKey]==original)
        ''')

    def test_cas_conflict_retains_peer_change_and_no_duplicate_history(self):
        self.lua.execute('''seedNearLimit()
            local update=globalStore.UpdateAndWait;local calls=0
            globalStore.UpdateAndWait=function(self,key,expected,replacement)
                calls=calls+1
                if calls==1 then
                    local peer=_HttpService:JSONDecode(globalRaw);peer.revision=peer.revision+1;peer.peer='kept'
                    globalRaw=_HttpService:JSONEncode(peer);return 2000000,globalRaw
                end
                return update(self,key,expected,replacement)
            end
            assert(campaign:Register('TEST','new').ok)
            local state=campaign:LoadCampaignState()
            assert(state.ok and state.data.peer=='kept' and state.data.revision==20 and #state.data.campaigns==10)
            assert(pageWrites==2)
        ''')

    def test_committed_root_with_lost_reply_retries_without_second_campaign(self):
        self.lua.execute('''seedNearLimit()
            local update=globalStore.UpdateAndWait;local lost=true
            globalStore.UpdateAndWait=function(self,key,expected,replacement)
                local code,value=update(self,key,expected,replacement)
                if code==0 and lost then lost=false;return 1000004,'' end
                return code,value
            end
            local result=campaign:Register('TEST','new')
            assert(result.ok and result.code=='ALREADY_REGISTERED')
            local state=campaign:LoadCampaignState()
            assert(state.ok and #state.data.campaigns==10 and pageWrites==1 and casCalls==1)
        ''')

    def test_cyclic_or_non_decreasing_history_revision_is_rejected(self):
        self.lua.execute('''seedNearLimit();assert(campaign:Register('TEST','new').ok)
            local head=_HttpService:JSONDecode(globalRaw);local key=head.historyPageKey
            for _,revision in ipairs({head.revision,head.revision-1})do
                port:OnEndPlay()
                pages[key]=_HttpService:JSONEncode({schemaVersion=2,revision=revision,
                    historyPageKey=key,campaigns={}})
                assert(campaign:LoadCampaignState().code=='MAIL_CAMPAIGN_ARCHIVE_INVALID')
            end
        ''')

    def test_missing_corrupt_or_unavailable_history_blocks_writes_and_claims(self):
        self.lua.execute('''seedNearLimit();assert(campaign:Register('TEST','new').ok)
            local key=_HttpService:JSONDecode(globalRaw).historyPageKey;local good=pages[key]
            local before,writes=globalRaw,casCalls
            for _,bad in ipairs({'','false','{"schemaVersion":999}'})do
                port:OnEndPlay();_SharedStorageLogic.LastKnownGood={};pages[key]=bad
                assert(not campaign:LoadCampaignState().ok)
                assert(not campaign:Register('TEST','blocked').ok and not campaign:Revoke('first').ok)
                assert(not campaign:LoadClaimableCampaigns().ok)
                assert(globalRaw==before and casCalls==writes)
            end
            pages[key]=good;port:OnEndPlay();_SharedStorageLogic.LastKnownGood={};pageReadCode=1000004
            assert(not campaign:LoadCampaignState().ok and globalRaw==before)
            pageReadCode=0;assert(campaign:LoadCampaignState().ok)
        ''')

    def test_bad_row_types_duplicate_ids_sparse_arrays_and_revisions_fail_closed(self):
        self.lua.execute('''local valid=globalRaw
            for _,change in ipairs({
                function(d)d.campaigns[1].revoked='false'end,
                function(d)d.campaigns[1].campaignId=9 end,
                function(d)d.campaigns[1].templateId=false end,
                function(d)d.campaigns[1].createdAtUtcMs='1800000000000'end,
                function(d)d.campaigns[2]=d.campaigns[1]end,
                function(d)d.campaigns={first=d.campaigns[1]}end,
                function(d)d.revision='1'end,
                function(d)d.revision=-1 end})do
                local data=_HttpService:JSONDecode(valid);change(data);globalRaw=_HttpService:JSONEncode(data)
                local before,writes=globalRaw,casCalls
                assert(campaign:LoadCampaignState().code=='MAIL_CAMPAIGN_SCHEMA_INVALID')
                assert(not campaign:Register('TEST','new').ok and not campaign:Revoke('first').ok)
                assert(globalRaw==before and casCalls==writes)
            end
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
