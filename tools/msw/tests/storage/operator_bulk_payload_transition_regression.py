"""Rejected frozen rewards cannot reserve or queue an operator bulk target.

Runs authored Execute, grade and CAS-save methods against copied v1 job documents.
Only native/shared ports are synthetic; no Maker, user data or live DB access.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class OperatorBulkPayloadTransitionTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('MasterDataValueLogic', {'CopyJsonSafe'})
        self.h.load_class('DimensionCrystalSplitLogic', {'AttachmentCrystal', 'RegradeAttachment'})
        self.h.load_class('OperatorCompensationMailLogic', {'ApplyCrystalGrade'})
        self.h.load_class('OperatorBulkMailLogic')
        self.h.lua.execute(r'''
            bulk=_OperatorBulkMailLogic
            _OperatorAuthorizationLogic={HasCapability=function() return true end}
            _OperatorFeatureGateSupportLogic={IsEnabled=function() return true end}
            _UtcSchedulePolicyLogic={NowUtcMs=function() return 1000 end}
            template={enabled=true,title='Compensation',message='Approved',sender='Support',
                attachmentJson='{"items":{"dimension_crystal":5,"gold":10}}',retentionDays=7}
            _MailCatalogLogic={EnsureLoaded=function() return true end,MailTemplates={fixture=template}}
            job={kind='DE_BULK_MAIL_JOB',schemaVersion=1,id='bulk-copy-1234',revision=7,status='READY',
                templateId='fixture',templateJson=_HttpService:JSONEncode(template),crystalGrade='PAID',
                createdBy='operator',targets={{userId='recipient',deliveryId='ops:bulk-copy-1234:1',status='PENDING'}}}
            saved=_HttpService:JSONEncode(job)
            swaps,queues=0,0
            _SharedStorageLogic={
                Get=function(_,name,key)
                    assert(name=='DE_OPERATOR_BULK_MAIL_V1' and key=='job:bulk-copy-1234')
                    return {ok=true,value=saved,stale=false}
                end,
                CompareAndSwap=function(_,name,key,expected,nextRaw)
                    assert(name=='DE_OPERATOR_BULK_MAIL_V1' and key=='job:bulk-copy-1234')
                    assert(expected==saved)
                    swaps=swaps+1; saved=nextRaw
                    return {ok=true,code='OK'}
                end
            }
            _OperatorCompensationMailLogic.QueueFrozen=function(_,actor,recipient,profile,payload,id)
                assert(actor=='operator' and recipient=='recipient' and profile=='')
                assert(id=='ops:bulk-copy-1234:1')
                local reserved=_HttpService:JSONDecode(saved)
                assert(reserved.targets[1].status=='UNKNOWN','queue preceded durable reservation')
                queues=queues+1; queuedPayload=payload
                return queueResult or {ok=true,code='QUEUE_CONFIRMED'}
            end
            function rewriteJob()
                job.templateJson=_HttpService:JSONEncode(template)
                saved=_HttpService:JSONEncode(job)
                return saved
            end
            function step()
                return bulk:Execute('operator',{'opsbulk','step',job.id,'7'})
            end
        ''')

    def test_invalid_grade_and_attachment_leave_released_pending_job_untouched(self):
        self.h.lua.execute(r'''
            for _,cause in ipairs({'GRADE','ATTACHMENT'}) do
                job.crystalGrade=cause=='GRADE' and 'INVALID' or 'PAID'
                template.attachmentJson=cause=='ATTACHMENT' and '{bad-json' or '{"items":{"dimension_crystal":5}}'
                local original=rewriteJob()
                local result=step()
                assert(not result.ok,'rejected reward reached the queue')
                assert(result.code==(cause=='GRADE' and 'CRYSTAL_GRADE_INVALID' or 'PERSONAL_MAIL_INVALID'))
                assert(saved==original and swaps==0 and queues==0,'prequeue failure mutated pending work')
            end
        ''')

    def test_approved_paid_reward_keeps_reservation_before_queue_and_completion_after_ack(self):
        self.h.lua.execute(r'''
            local original=saved
            local result=step()
            assert(result.ok and result.code=='QUEUED' and queues==1 and swaps==2)
            local paid=_HttpService:JSONDecode(queuedPayload.attachmentJson)
            assert(paid.paidDimensionCrystal==5 and paid.items.dimension_crystal==nil and paid.items.gold==10)
            local reloaded=_HttpService:JSONDecode(saved)
            assert(reloaded.schemaVersion==1 and reloaded.revision==9 and reloaded.status=='COMPLETE')
            assert(reloaded.targets[1].status=='QUEUED' and reloaded.targets[1].deliveryId=='ops:bulk-copy-1234:1')
            assert(reloaded.templateJson==job.templateJson,'approved frozen template was rewritten')
            assert(_HttpService:JSONDecode(original).targets[1].status=='PENDING')
        ''')

    def test_ambiguous_queue_result_keeps_unknown_and_its_delivery_identity(self):
        self.h.lua.execute(r'''
            queueResult={ok=false,code='PERSONAL_MAIL_CONFLICT',uncertain=true}
            local result=step()
            assert(result.ok and result.code=='UNKNOWN' and swaps==2 and queues==1)
            local reloaded=_HttpService:JSONDecode(saved)
            assert(reloaded.status=='READY' and reloaded.targets[1].status=='UNKNOWN')
            assert(reloaded.targets[1].deliveryId==job.targets[1].deliveryId)
            assert(reloaded.targets[1].code=='PERSONAL_MAIL_CONFLICT')
            local raw=saved
            local nextStep=bulk:Execute('operator',{'opsbulk','step',job.id,'9'})
            assert(nextStep.ok and nextStep.code=='NO_PENDING_TARGETS' and saved==raw and queues==1)
        ''')

    def test_feature_revocation_after_reservation_blocks_queue_without_changing_receipt_identity(self):
        self.h.lua.execute(r'''
            local swap=_SharedStorageLogic.CompareAndSwap
            _SharedStorageLogic.CompareAndSwap=function(...)
                local result=swap(...)
                _OperatorFeatureGateSupportLogic.IsEnabled=function() return false end
                return result
            end
            local result=step()
            assert(result.ok and result.code=='FAILED_BEFORE_QUEUE' and queues==0 and swaps==2)
            local reloaded=_HttpService:JSONDecode(saved)
            assert(reloaded.targets[1].code=='FEATURE_DISABLED' and reloaded.status=='READY')
            assert(reloaded.targets[1].deliveryId==job.targets[1].deliveryId)
        ''')

    def test_retained_evidence_reconciliation_uses_all_target_completion_without_queueing(self):
        self.h.lua.execute(r'''
            job.targets[1].status='UNKNOWN'
            job.targets[2]={userId='recipient-two',deliveryId='ops:bulk-copy-1234:2',status='UNKNOWN'}
            rewriteJob()
            local evidence={['ops:bulk-copy-1234:1']={operationId='retained-one'},
                ['ops:bulk-copy-1234:2']={operationId='retained-two'}}
            local originalEvidence=_HttpService:JSONEncode(evidence)
            _PersonalMailQueueStorageLogic={LoadState=function()
                return {ok=true,stale=false,data={receipts=evidence,deliveries={}}}
            end}
            local first=bulk:Execute('operator',{'opsbulk','reconcile',job.id,'7','1'})
            assert(first.ok and queues==0 and swaps==1)
            local reloaded=_HttpService:JSONDecode(saved)
            assert(reloaded.status=='READY' and reloaded.targets[1].status=='QUEUED' and reloaded.targets[2].status=='UNKNOWN')
            local second=bulk:Execute('operator',{'opsbulk','reconcile',job.id,'8','2'})
            reloaded=_HttpService:JSONDecode(saved)
            assert(second.ok and queues==0 and swaps==2 and reloaded.status=='COMPLETE')
            assert(reloaded.revision==9 and reloaded.targets[2].status=='QUEUED')
            assert(_HttpService:JSONEncode(evidence)==originalEvidence,'reconcile altered delivery receipts')
        ''')


if __name__=='__main__':
    unittest.main(verbosity=2)
