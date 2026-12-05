"""Execute authored case collection/export with explicit storage and authorization ports."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class SupportCaseTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        for name in ['OperatorProfileCodeLogic', 'SupportInquiryPolicyLogic', 'SupportCaseEvidenceLogic', 'SupportCaseReplayLogic', 'SupportCaseMarketLogic', 'OperatorAccountInspectionLogic', 'MasterDataValueLogic', 'PersistenceTextKeyCodecLogic', 'PersistenceRecordShapeCodecLogic']:
            self.h.load_class(name)
        self.h.load_class('OperatorInspectionPolicyLogic', {'IsProfileCode'})
        # 84d9778ec: manual archive inspection compares the authored checkpoint codec constant.
        self.h.load_class('ExplorationSettlementServiceLogic', set())
        self.lua.execute('''
            case=_SupportCaseEvidenceLogic; replay=_SupportCaseReplayLogic
            allowed=true; auditOk=true; readFail=false; revoked=false; now=1000000; reads=0; audits=0
            saved={}; timeline={}; session={}; owner={PlayerComponent={UserId='operator'}}
            ticket={ticketId='ticket:target:1234567890123456',profileCode='target',createdAtUtcMs=now-100,
                expiresAtUtcMs=now+2592000000,category='BUG',body='PRIVATE_TEXT',diagnosticsCompact='x'}
            _OperatorAuthorizationLogic={HasCapability=function(_,user,cap) return allowed end,CanReadSupportCase=function(_,user) return allowed end}
            _OperatorAuditStorageLogic={Record=function() audits=audits+1; return {ok=auditOk} end}
            _SupportInquiryStorageLogic={Read=function() return {ok=true,ticket=ticket} end}
            _SupportInquiryPolicyLogic.BuildId='test-build'
            _SupportInquiryPolicyLogic.DecodeCompact=function() return timeline end
            _SupportInquiryPolicyLogic.IsTicketKey=function(_,key) return key==ticket.ticketId end
            _UtcSchedulePolicyLogic={NowUtcMs=function() return now end}
            _UtilLogic={NewGuid=function() return 'export-token' end}
            _SharedStorageLogic={ReadAccountInspectionKeys=function(_,profile,keys)
                assert(profile=='target'); reads=reads+1
                if revoked then allowed=false end
                if readFail then return {ok=false} end
                local values={}; for _,key in ipairs(keys) do values[key]=saved[key] end
                return {ok=true,values=values}
            end}
            _OperatorAccountInspectionLogic.InspectDomain=function(_,key,raw)
                if raw==nil then return {status='MISSING'} end
                return {status='READABLE',data=raw,schemaVersion=1,dataVersion=2}
            end
            _OperatorAccountInspectionLogic.ReadPaymentReceipt=function(_,profile,id)
                assert(profile=='target'); return {status='GAME_GRANT_RECORDED',detail='grantedQuantity=300'} end
        ''')

    def test_correlates_before_sampling_one_batch_and_read_only(self):
        self.lua.execute('''
            saved.Resources={supportReceipts={}}
            for i=1,100 do saved.Resources.supportReceipts[i]={requestId='req-'..i,status='COMMITTED_WITH_ACCOUNT',quantity=i,secret='NO'} end
            timeline={{requestId='req-100',status='TIMEOUT'}}
            local out=_OperatorAccountInspectionLogic:CaseCollect(ticket,'')
            assert(reads==1 and #out.records==1 and out.records[1].facts.quantity==100)
            assert(out.records[1].assessment=='GRANT_RECORDED_CHECK_BEFORE_COMPENSATION')
            assert(not out.absenceProvesNonGrant and not out.observationIsAtomic)
            assert(not string.find(_HttpService:JSONEncode(out),'secret',1,true))
            assert(saved.Resources.supportReceipts[100].secret=='NO')
        ''')

    def test_missing_failure_and_unfinished_are_not_nonpayment(self):
        self.lua.execute('''
            timeline={{requestId='req-1'}}
            local out=_OperatorAccountInspectionLogic:CaseCollect(ticket,''); assert(#out.unmatchedReferences==1 and out.status=='PARTIAL')
            readFail=true; assert(_OperatorAccountInspectionLogic:CaseCollect(ticket,'').status=='READ_FAILED'); readFail=false
            saved.PendingJobs={jobs={one={requestId='req-1',settlement={state='BLOCKED_USER_CHOICE',cargo={gold=50},appliedStages={GRANT_RESOURCES=true}}}}}
            out=_OperatorAccountInspectionLogic:CaseCollect(ticket,'')
            assert(out.records[1].assessment=='RESUME_OR_REPAIR_BEFORE_COMPENSATION')
            assert(string.find(out.records[1].economicEvidence,'PLANNED_CARGO_NOT_PROOF_OF_GRANT',1,true))
        ''')

    def test_audit_authorization_and_revocation_fail_closed(self):
        self.lua.execute('''
            local input={ticketId=ticket.ticketId}
            allowed=false; assert(case:Read(owner,session,input).code=='FORBIDDEN' and reads==0 and audits==0)
            allowed=true; auditOk=false; assert(case:Read(owner,session,input).code=='AUDIT_FAILED' and reads==0)
            auditOk=true; now=now+11000; revoked=true
            assert(case:Read(owner,session,input).code=='FORBIDDEN' and session.supportCase==nil)
        ''')

    def test_pagination_is_frozen_expiring_and_identity_bound(self):
        self.lua.execute('''
            timeline={{requestId='req-1',status='TIMEOUT'}}
            local out=case:Read(owner,session,{ticketId=ticket.ticketId})
            assert(out.ok and out.casePage.page==1)
            local before=reads
            local page=case:Read(owner,session,{ticketId=ticket.ticketId,token=out.casePage.token,page=1})
            assert(page.ok and reads==before and page.casePage.text==out.casePage.text)
            local bundle=_HttpService:JSONDecode(page.casePage.text)
            assert(bundle.kind=='DE_SUPPORT_CASE' and bundle.clientTimeline[1].source=='CLIENT_UNVERIFIED_SESSION')
            assert(bundle.caseId=='1234567890123456' and not string.find(page.casePage.text,'PRIVATE_TEXT',1,true))
            assert(not string.find(page.casePage.text,'profileCode',1,true))
            assert(case:Read(owner,session,{ticketId=ticket.ticketId,token='bad',page=1}).code=='CASE_EXPIRED')
            now=now+300001
            assert(case:Read(owner,session,{ticketId=ticket.ticketId,token=out.casePage.token,page=1}).code=='CASE_EXPIRED')
        ''')

    def test_ticket_expiry_during_storage_and_authorization_waits_hides_first_page(self):
        self.lua.execute('''
            local originalAudit = _OperatorAuditStorageLogic.Record
            local originalAccountRead = _SharedStorageLogic.ReadAccountInspectionKeys
            for _, stage in ipairs({'audit', 'ticket', 'read_authorization', 'build', 'build_authorization'}) do
                now=1000000; allowed=true; session={}; ticket.expiresAtUtcMs=now+1
                local accessCalls=0
                _OperatorAuthorizationLogic.CanReadSupportCase=function()
                    accessCalls=accessCalls+1
                    if (stage=='read_authorization' and accessCalls==2)
                        or (stage=='build_authorization' and accessCalls==3) then now=ticket.expiresAtUtcMs end
                    return allowed
                end
                _OperatorAuditStorageLogic.Record=function(...)
                    if stage=='audit' then now=ticket.expiresAtUtcMs end
                    return originalAudit(...)
                end
                _SupportInquiryStorageLogic.Read=function()
                    if stage=='ticket' then now=ticket.expiresAtUtcMs end
                    return {ok=true,ticket=ticket}
                end
                _SharedStorageLogic.ReadAccountInspectionKeys=function(...)
                    if stage=='build' then now=ticket.expiresAtUtcMs end
                    return originalAccountRead(...)
                end
                local result=case:Read(owner,session,{ticketId=ticket.ticketId})
                assert(not result.ok and result.code=='NOT_FOUND',stage)
                assert(result.casePage==nil and session.supportCase==nil,stage)
            end
        ''')

    def test_first_page_cannot_publish_a_cache_expired_during_assembly(self):
        self.lua.execute('''
            local accountRead=_SharedStorageLogic.ReadAccountInspectionKeys
            _SharedStorageLogic.ReadAccountInspectionKeys=function(...)
                now=now+case:GetPolicy().EVIDENCE_TTL_MS
                return accountRead(...)
            end
            local result=case:Read(owner,session,{ticketId=ticket.ticketId})
            assert(not result.ok and result.code=='CASE_EXPIRED')
            assert(result.casePage==nil and session.supportCase==nil)
        ''')

    def test_capture_without_references_skips_account_decoding(self):
        self.lua.execute('''timeline={}; local out=_OperatorAccountInspectionLogic:CaseCaptureSubmission(ticket)
            assert(out.status=='NO_REFERENCES' and reads==0)''')

    def test_submission_export_includes_frozen_records_without_account_reads(self):
        self.lua.execute('''
            ticket.attached=true; timeline={{requestId='r1',status='TIMEOUT'}}
            ticket.serverEvidence={status='PARTIAL',observedAtUtcMs=now-100}
            ticket.serverResponses={status='CAPTURED',rows={{requestId='r1',code='OK'}}}
            local out=case:Read(owner,session,{ticketId=ticket.ticketId,mode='SUBMISSION'})
            assert(out.ok and reads==0 and audits==1)
            local b=_HttpService:JSONDecode(out.casePage.text)
            assert(b.inquiry.body=='PRIVATE_TEXT' and b.clientTimeline[1].evidenceId=='C1')
            assert(b.serverResponses.rows[1].requestId=='r1' and b.submissionEvidence.status=='PARTIAL')
            assert(b.serverEvidence.status=='CURRENT_ACCOUNT_NOT_REQUESTED' and not b.profileCode)
            assert(not b.constraints.fullEngineLogsIncluded and b.constraints.freeTextIncluded)
            allowed=false
            assert(case:Read(owner,session,{ticketId=ticket.ticketId,token=out.casePage.token}).code=='FORBIDDEN')
        ''')

    def test_submission_opt_out_excludes_even_injected_diagnostics(self):
        self.lua.execute('''
            ticket.attached=false; timeline={{requestId='SECRET'}}
            ticket.serverResponses={secret='SECRET'}; ticket.serverEvidence={secret='SECRET'}
            local b=case:BuildSubmission(ticket)
            local raw=_OperatorAccountInspectionLogic:CaseEncode(b)
            assert(not string.find(raw,'SECRET',1,true) and reads==0)
            assert(b.serverResponses.status=='NOT_ATTACHED' and b.submissionEvidence.status=='NOT_ATTACHED')
        ''')

    def test_capture_and_response_bounds(self):
        self.lua.execute('''
            for i=1,150 do session.supportResponses=_OperatorAccountInspectionLogic:CaseObserveResponse(session.supportResponses or {},'Claim',false,'SAVE_FAILED',2,'request-'..i) end
            assert(#session.supportResponses==128 and reads==0)
            local responses=_OperatorAccountInspectionLogic:CaseCaptureResponses(session)
            assert(#responses.rows==128 and responses.omitted==0 and not responses.isGrantProof)
            now=now+7200001; assert(#_OperatorAccountInspectionLogic:CaseCaptureResponses(session).rows==0)
            saved.Resources={supportReceipts={}}; timeline={}
            for i=1,50 do saved.Resources.supportReceipts[i]={requestId='r'..i,status='COMMITTED_WITH_ACCOUNT'}; table.insert(timeline,{requestId='r'..i}) end
            local evidence=_OperatorAccountInspectionLogic:CaseCaptureSubmission(ticket)
            assert(#_HttpService:JSONEncode(evidence)<=4000 and evidence.omittedRecords>0)
        ''')

    def test_replay_exact_binding_validation_and_scrubbing(self):
        self.lua.execute('''
            local records={{evidenceId='S1',facts={runId='run-1',replayStorageKey='manual-replay:run-2'}}}
            assert(replay:Read('target',records).status=='NO_MATCHED_ARCHIVE_REFERENCE' and reads==0)
            records[1].facts.replayStorageKey='manual-replay:run-1'
            saved['manual-replay:run-1']=_HttpService:JSONEncode({runId='run-2'})
            assert(replay:Read('target',records).status=='IDENTITY_MISMATCH')
            _DungeonExplorationRulesSupportLogic={ValidateManualReplayArchive=function() return {ok=false,code='BAD_FINGERPRINT'} end}
            saved['manual-replay:run-1']=_HttpService:JSONEncode({runId='run-1',profileCode='PRIVATE',parties={one={displayName='PRIVATE',hp=50}}})
            assert(replay:Read('target',records).status=='BAD_FINGERPRINT')
            _DungeonExplorationRulesSupportLogic.ValidateManualReplayArchive=function() return {ok=true} end
            local out=replay:Read('target',records)
            assert(out.status=='REPLAY_DATA_LOADED' and not out.deterministicResimulationVerified)
            assert(not string.find(_HttpService:JSONEncode(out),'PRIVATE',1,true) and out.archive.parties.one.hp==50)
        ''')

    def test_packed_manual_archives_are_expanded_before_binding_and_tamper_fails_closed(self):
        self.lua.execute('''
            local records={{evidenceId='S1',facts={runId='run-1',replayStorageKey='manual-replay:run-1'}}}
            _DungeonExplorationRulesSupportLogic={ValidateManualReplayArchive=function(_,archive)
                return {ok=archive.replayKind=='MANUAL' and #archive.decisionTrace==120} end}
            local trace={} for i=1,120 do trace[i]={command='MOVE',partyId='P1',turn=i} end
            local raw=_HttpService:JSONEncode({schemaVersion=1,replayKind='MANUAL',runId='run-1',
                graph={graphId='g'},parties={one={displayName='PRIVATE',hp=50}},decisionTrace=trace})
            local plain=_PersistenceTextKeyCodecLogic:TryEncodePacked8191(raw,'MANUAL_REPLAY_PACKED_8191_1')
            local shaped=_PersistenceRecordShapeCodecLogic:EncodePackedRecord(raw)
            assert(plain.ok and plain.selected and shaped.ok,tostring(shaped.code))
            for _,stored in ipairs({plain.value,shaped.value}) do
                saved['manual-replay:run-1']=stored
                local out=replay:Read('target',records)
                assert(out.status=='REPLAY_DATA_LOADED',out.status)
                assert(out.archive.parties.one.hp==50 and not string.find(_HttpService:JSONEncode(out),'PRIVATE',1,true))
            end
            local tampered=_HttpService:JSONDecode(shaped.value)
            tampered.checksum=(tampered.checksum+1)%4294967296
            saved['manual-replay:run-1']=_HttpService:JSONEncode(tampered)
            assert(replay:Read('target',records).status=='ARCHIVE_CODEC_INVALID')
            tampered=_HttpService:JSONDecode(plain.value)
            tampered.storageCodec='EXPLORATION_RECORD_PACKED_8191_1'
            saved['manual-replay:run-1']=_HttpService:JSONEncode(tampered)
            assert(replay:Read('target',records).status=='ARCHIVE_CODEC_INVALID')
        ''')

    def test_payment_receipt_is_separate_and_read_failure_does_not_destroy_case(self):
        self.lua.execute('''
            local out=case:Build(ticket,'','purchase-1'); assert(out.payment.status=='GAME_GRANT_RECORDED')
            _OperatorAccountInspectionLogic.ReadPaymentReceipt=function() error('storage') end
            out=case:Build(ticket,'','purchase-1'); assert(out.payment.status=='READ_OR_DECODE_FAILED' and out.serverEvidence~=nil)
        ''')

    def test_market_read_never_initializes_or_exports_other_accounts(self):
        self.lua.execute('''
            local market=_SupportCaseMarketLogic
            assert(market:Read('target',{}).status=='NO_MATCHED_LISTING_REFERENCE')
            _TransferMarketStorageLogic={LoadState=function(_,initial)
                assert(initial==nil)
                return {ok=true,durable=true,state={schemaVersion=1,version=12,
                    listings={L={listingId='L',state='AWARDED',currentBid=500,sellerProfileCode='OTHER'}},
                    refunds={target={{listingId='L',entitlementId='E',state='PENDING',amount=400}},
                        OTHER={{listingId='L',entitlementId='PRIVATE',amount=900}}}}}
            end}
            local out=market:Read('target',{{evidenceId='S1',facts={listingId='L'}}})
            assert(out.status=='RETAINED_SHARED_EVIDENCE' and #out.entitlements==1 and out.entitlements[1].amount==400)
            assert(not string.find(_HttpService:JSONEncode(out),'OTHER',1,true) and not string.find(_HttpService:JSONEncode(out),'PRIVATE',1,true))
        ''')

    def test_chunked_replay_uses_ordered_batch_and_rechecks_archive_identity(self):
        self.lua.execute('''
            local records={{evidenceId='S1',facts={jobId='job-1',snapshotStorageKey='auto-snapshot:job-1'}}}
            saved['auto-snapshot:job-1']=_HttpService:JSONEncode({schemaVersion=3,explorationId='job-1',storageKey='auto-snapshot:job-1',detailCheckpoint={count=2}})
            saved.chunk1='abc'; saved.chunk2='def'
            -- 84d9778ec: checkpoint bodies use the writer's {schemaVersion=1,archive=...} envelope.
            local bodyVersion=1
            _ExplorationCheckpointStorageLogic={CollectReferenceKeys=function() return {ok=true,keys={'chunk1','chunk2'}} end,
                DecodeValue=function(_,raw,reference)
                    assert(raw=='abcdef' and reference.count==2)
                    return {ok=true,value={schemaVersion=bodyVersion,archive={schemaVersion=2,explorationId='WRONG',storageKey='auto-snapshot:job-1',replay={}}}}
                end}
            assert(replay:Read('target',records).status=='ARCHIVE_INVALID' and reads==2)
            bodyVersion=2
            assert(replay:Read('target',records).status=='CHECKPOINT_SCHEMA_INVALID' and reads==4)
            saved.chunk2=nil
            assert(replay:Read('target',records).status=='CHECKPOINT_CHUNK_MISSING')
        ''')

    def test_native_empty_table_json_constraint(self):
        self.lua.execute('''
            timeline={{requestId='empty-evidence-request',status='TIMEOUT'}}
            local original=_HttpService.JSONEncode
            _HttpService.JSONEncode=function(s,value)
                local function check(t)
                    if type(t)~='table' then return end
                    assert(next(t)~=nil,'MSW cannot encode empty table')
                    for _,v in pairs(t) do check(v) end
                end
                check(value); return original(s,value)
            end
            local captured=_OperatorAccountInspectionLogic:CaseCaptureSubmission(ticket)
            assert(captured.status=='PARTIAL')
            local result=case:Read(owner,session,{ticketId=ticket.ticketId})
            assert(result.ok and result.casePage.text~='')
            local bundle=_HttpService:JSONDecode(result.casePage.text)
            assert(bundle.constraints.automaticCompensationAllowed==false)
        ''')

if __name__ == '__main__':
    unittest.main(verbosity=2)
