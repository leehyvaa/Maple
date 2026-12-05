"""Release identity, bounded refund claims, unpublished parts and complete read projections.

Runs production domain/application/UoW/byte-check methods with native storage and
peripheral character/inventory ports. All inputs are synthetic released-format data.
No Maker or live account/storage access.
"""
import unittest

import market_review_fixes_regression as previous


class MarketFollowupFixesRegression(unittest.TestCase):
    def setUp(self):
        self.fixture = previous.MarketRefundMailRegression()
        self.fixture.setUp()
        self.h, self.lua = self.fixture.h, self.fixture.lua
        self.lua.execute('''
            _CharacterMetaDomainLogic={ValidateRosterCapacityData=function()
                return {ok=true,current=4,capacity=50}
            end}
            function ownPending()
                return #(readState().refunds['owner-profile'] or {})
            end
            function decodedMails(result)
                return _HttpService:JSONDecode(result.payloadJson).mailbox.mails
            end
        ''')

    def size_checked_claims(self, count=200):
        self.h.load_class('PlayerSaveCoordinatorComponent', {'BuildByteReport'})
        self.lua.globals().refundCountInput = count
        self.lua.execute('''
            descriptor=_PersistenceDomainRegistryLogic:GetDescriptor('Resources')
            assert(descriptor.maxBytes==30720 and descriptor.warnBytes==24576)
            local state=globalState();state.refunds['owner-profile']={}
            for i=1,refundCountInput do
                table.insert(state.refunds['owner-profile'],{entitlementId='refund:listing:'
                    ..'11111111-1111-1111-1111-111111111111:'..string.format('%036d',i),
                    listingId='old',amount=3000,state='PENDING'})
            end
            setGlobalState(state)
            largestResourcesBytes,grantSaves,failedSizeChecks=0,0,0
            failGrantSave=0;durableResources=resources.PayloadJson
            manager.SaveDomainsAtomicAndWait=function(self,keys,reason)
                local data=resources:GetData()
                _PlayerResourceSupportLogic:SupportNormalizeAppliedLedger(data,{})
                local prepared=_PlayerResourceSupportLogic:SupportEnforceByteWatermark(data,descriptor.warnBytes,{})
                resources:RestorePayload(prepared.payloadJson)
                local report=_PlayerSaveCoordinatorComponent:BuildByteReport({Resources=resources.PayloadJson},{'Resources'})
                largestResourcesBytes=math.max(largestResourcesBytes,report.totalBytes)
                if report.overLimitKey~='' then failedSizeChecks=failedSizeChecks+1;return false end
                if reason=='MARKET_ENTITLEMENTS' then
                    grantSaves=grantSaves+1
                    if grantSaves==failGrantSave then return false end
                end
                durableResources=resources.PayloadJson
                return true
            end
        ''')

    def test_other_character_action_id_cannot_skip_actual_release_removal(self):
        self.lua.execute('''
            _GrowthPolicyRulesLogic={BuildRuleSnapshot=function()return {presets={BALANCED={}}}end}
            local action='growth-policy-reused-for-release'
            assert(characters:SetGrowthPolicy('C1','BALANCED',1,action).ok)
            local result=app:ReleaseCharacter(owner,'C1',characters:GetData().dataVersion,action)
            assert(result.ok,result.code)
            assert(characters:FindCharacter('C1')==nil and #characters:GetData().characters==3)
            local gold=resources:GetData().gold
            local again=app:ReleaseCharacter(owner,'C1',characters:GetData().dataVersion,action)
            assert(again.ok and _HttpService:JSONDecode(again.payloadJson).duplicate and resources:GetData().gold==gold)
            -- 2026-10-21: a released member is never listed.
            local active=0
            for _,row in pairs(readState().listings) do
                if type(row)=='table' and row.state=='LISTED' then active=active+1 end
            end
            assert(active==0,'a removed member creates no tradable listing')
        ''')

    def test_shared_last_action_never_bypasses_release_version_check(self):
        self.lua.execute('''
            _GrowthPolicyRulesLogic={BuildRuleSnapshot=function()return {presets={BALANCED={}}}end}
            assert(characters:SetGrowthPolicy('C1','BALANCED',1,'same-action').ok)
            local r=app:ReleaseCharacter(owner,'C1',1,'same-action')
            assert(not r.ok and r.code=='VERSION_CONFLICT')
            assert(characters:FindCharacter('C1')~=nil and resources:GetData().gold==1000)
            for _,row in pairs(readState().listings) do
                assert(type(row)~='table' or row.state~='LISTED')
            end
        ''')

    def test_application_refuses_success_without_member_removal(self):
        self.lua.execute('''
            characters.RemoveForMarket=function()return {ok=true,mutated=true,duplicate=true}end
            local r=app:ReleaseCharacter(owner,'C1',1,'lying-remove')
            assert(not r.ok and r.code=='MARKET_RELEASE_NOT_REMOVED')
            assert(#characters:GetData().characters==4 and resources:GetData().gold==1000)
            assert(#pending:GetMarketReleaseOutbox()==0)
            for _,row in pairs(readState().listings) do
                assert(type(row)~='table' or row.state~='LISTED')
            end
        ''')

    def test_200_refunds_claim_in_bounded_commits_and_never_reappear_after_receipt_trim(self):
        self.size_checked_claims()
        self.lua.execute('''
            local result=app:ClaimMarketAcquisition(owner,'')
            assert(result.ok,result.code)
            assert(resources:GetData().gold==601000 and ownPending()==0)
            assert(grantSaves>1 and failedSizeChecks==0 and largestResourcesBytes<=30720)
            assert(#decodedMails(result)==0,'trimmed paid receipts must not recreate old virtual mails')
            resources:RestorePayload(durableResources)
            assert(app:ClaimMarketAcquisition(owner,'').ok and resources:GetData().gold==601000)
        ''')

    def test_second_batch_save_failure_preserves_prior_grants_and_can_resume(self):
        self.size_checked_claims()
        self.lua.execute('''
            failGrantSave=2
            local partial=app:ClaimMarketAcquisition(owner,'')
            assert(partial.ok and partial.code=='SAVE_FAILED','earlier durable grant is an acknowledged partial success')
            local paid=(resources:GetData().gold-1000)/3000
            assert(paid>0 and paid<200 and ownPending()==200-paid)
            assert(#decodedMails(partial)==ownPending())
            resources:RestorePayload(durableResources)
            failGrantSave=0
            local resumed=app:ClaimMarketAcquisition(owner,'')
            assert(resumed.ok and ownPending()==0 and resources:GetData().gold==601000)
        ''')

    def test_shared_ack_failure_stops_new_batches_and_recovers_without_double_credit(self):
        self.size_checked_claims()
        self.lua.execute('''
            local ack=app.AcknowledgeEntitlements
            app.AcknowledgeEntitlements=function()return {ok=false,code='TIMEOUT'}end
            local partial=app:ClaimMarketAcquisition(owner,'')
            assert(partial.ok and partial.code=='MARKET_ACK_PENDING' and grantSaves==1)
            local paid=(resources:GetData().gold-1000)/3000
            assert(paid>0 and paid<200 and ownPending()==200)
            assert(#decodedMails(partial)==200-paid)
            resources:RestorePayload(durableResources)
            app.AcknowledgeEntitlements=ack
            assert(app:ClaimMarketAcquisition(owner,'').ok)
            assert(ownPending()==0 and resources:GetData().gold==601000 and failedSizeChecks==0)
        ''')

    def test_local_ack_failure_keeps_receipt_pins_until_reconnect(self):
        self.size_checked_claims()
        self.lua.execute('''
            local save=manager.SaveDomainsAtomicAndWait
            local fail=true
            manager.SaveDomainsAtomicAndWait=function(self,keys,reason)
                if fail and reason=='MARKET_REFUND_ACK' then fail=false;return false end
                return save(self,keys,reason)
            end
            local first=app:ClaimMarketAcquisition(owner,'')
            assert(first.ok and first.code=='MARKET_ACK_PENDING' and grantSaves==1)
            assert(ownPending()<200 and ownPending()>0)
            resources:RestorePayload(durableResources)
            local resumed=app:ClaimMarketAcquisition(owner,'')
            assert(resumed.ok and ownPending()==0 and resources:GetData().gold==601000)
        ''')

    def test_single_refund_that_cannot_fit_keeps_money_and_right_untouched(self):
        self.size_checked_claims(1)
        self.lua.execute('''
            local data=resources:GetData();data.legacyExtension=string.rep('x',30450)
            resources:RestorePayload(_HttpService:JSONEncode(data));local before=resources.PayloadJson
            assert(#before<30720)
            local r=app:ClaimMarketAcquisition(owner,'')
            assert(not r.ok and r.code=='MARKET_REFUND_STORAGE_FULL')
            assert(resources.PayloadJson==before and ownPending()==1 and grantSaves==0)
        ''')

    def test_refund_batches_finish_while_full_roster_keeps_won_member_mail(self):
        self.size_checked_claims()
        self.lua.execute('''
            local state=globalState();state.acquisitions['owner-profile']={{entitlementId='acquire:held',
                listingId='held',state='PENDING',character={displayName='Held member'}}}
            setGlobalState(state)
            _CharacterMetaDomainLogic.ValidateRosterCapacityData=function()return {ok=false,code='ROSTER_CAPACITY_FULL'}end
            local r=app:ClaimMarketAcquisition(owner,'')
            assert(r.ok and r.code=='ROSTER_CAPACITY_FULL' and resources:GetData().gold==601000)
            assert(ownPending()==0 and #decodedMails(r)==1 and decodedMails(r)[1].mailId=='acquire:held')
            assert(readState().acquisitions['owner-profile'][1].state=='PENDING')
        ''')

    def test_confirmed_conflicts_reclaim_only_unpublished_fragments(self):
        self.lua.execute('''
            migrateLarge()
            for attempt=1,5 do
                local a=storage:LoadState(nil);local b=storage:LoadState(nil)
                a.state.version=a.state.version+1;a.state.refunds.offline[1].amount=900+attempt
                assert(storage:CompareAndSwap(a.token,a.state).ok)
                b.state.version=b.state.version+1;b.state.refunds.offline[1].amount=700+attempt
                local loser=storage:CompareAndSwap(b.token,b.state)
                assert(not loser.ok and loser.conflict)
                assert(readState().refunds.offline[1].amount==900+attempt)
            end
            local head=_HttpService:JSONDecode(globalRaw);local used={}
            for _,ref in pairs(head.parts) do
                for i=1,ref.count do used[ref.prefix..':'..i]=true end
            end
            for i=1,head.legacyBackup.count do used[head.legacyBackup.prefix..':'..i]=true end
            for key in pairs(globalArchive) do
                assert(key:sub(1,3)~='mp:' or used[key],'definitively unpublished fragment leaked')
            end
            assert(storage:ReadParts({legacy=head.legacyBackup}).ok,'original backup remains')
        ''')

    def test_uncertain_commit_never_deletes_possibly_published_fragments(self):
        self.lua.execute('''
            migrateLarge();local loaded=storage:LoadState(nil)
            loaded.state.version=loaded.state.version+1;loaded.state.refunds.offline[1].amount=1234
            local beforeDeletes=partDeletes;failHeadAfterCommit=true
            local r=storage:CompareAndSwap(loaded.token,loaded.state)
            assert(not r.ok and r.uncertain and partDeletes==beforeDeletes)
            assert(readState().refunds.offline[1].amount==1234)
        ''')

    def test_cleanup_failure_does_not_change_conflict_or_corrupt_winner(self):
        self.lua.execute('''
            migrateLarge();local a=storage:LoadState(nil);local b=storage:LoadState(nil)
            a.state.version=a.state.version+1;a.state.refunds.offline[1].amount=999
            assert(storage:CompareAndSwap(a.token,a.state).ok)
            globalStorage.BatchDeleteAndWait=function()return 1000005,{}end
            b.state.version=b.state.version+1
            local r=storage:CompareAndSwap(b.token,b.state)
            assert(not r.ok and r.conflict and readState().refunds.offline[1].amount==999)
        ''')

    def test_fragmented_writer_does_not_encode_the_entire_aggregate_again(self):
        self.lua.execute('''
            migrateLarge();local loaded=storage:LoadState(nil);local encode=storage.EncodePart;local whole=0
            storage.EncodePart=function(self,value)
                if value.listings~=nil and value.refunds~=nil then whole=whole+1 end
                return encode(self,value)
            end
            loaded.state.version=loaded.state.version+1
            assert(storage:CompareAndSwap(loaded.token,loaded.state).ok and whole==0)
            assert(readState().legacyExtension.stamp=='unknown-field-kept')
        ''')

    def test_unchanged_query_uses_one_confirmed_read(self):
        # 2026-10-21: the release-reservation sweep (one extra shared read) was removed with user listings.
        self.lua.execute('''
            local state=globalState()
            for i=1,900 do state.refunds['offline-'..i]={{entitlementId='refund:'..i,
                listingId='old-'..i,amount=1000,state='PENDING'}} end
            globalRaw=_HttpService:JSONEncode(market:CreateState());state.version=2
            assert(storage:CompareAndSwap(globalRaw,state).ok)
            globalReads=0;local batches=0;local read=globalStorage.BatchGetAndWait
            globalStorage.BatchGetAndWait=function(self,keys)batches=batches+1;return read(self,keys)end
            local result=app:QueryMarketPage(owner,1,6,'ALL')
            assert(result.ok and globalReads==1 and batches==1)
            assert(resources:GetData().gold==1000 and ownPending()==1)
        ''')

    def test_reading_notice_returns_complete_refund_mail_without_followup_io(self):
        self.lua.execute('''
            local state=globalState()
            state.mails['owner-profile']={{mailId='mail:notice',title='Notice',message='Transferred',sender='Market',
                createdAtUtcMs=10,dueDateUtcMs=100000,isRead=false}}
            setGlobalState(state)
            local command=app.ExecuteMarketCommand
            app.ExecuteMarketCommand=function(self,action,args)
                assert(action~='REFRESH','read notice needs no failure-prone second query')
                return command(self,action,args)
            end
            local r=app:MarkMailRead(owner,'mail:notice');assert(r.ok,r.code)
            local mails=decodedMails(r);assert(#mails==2)
            assert(mails[1].mailId==refundId and mails[1].claimable)
            assert(mails[2].mailId=='mail:notice' and mails[2].isRead)
            assert(ownPending()==1 and resources:GetData().gold==1000)
        ''')


if __name__ == '__main__':
    unittest.main()
