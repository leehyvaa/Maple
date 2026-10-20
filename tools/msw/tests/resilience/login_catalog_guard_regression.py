"""Cached catalog failures defer only mail login work; no native/Maker execution."""
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bootstrap_run_lock_recovery_regression as run_lock_fixture


class LoginCatalogGuardTests(unittest.TestCase):
    def setUp(self):
        run_lock_fixture.BootstrapRunLockRecoveryTests.setUp(self)
        self.h.load_class('ProjectReadinessLogic')
        self.h.load_class('PersonalMailDeliveryLogic',{'OnUpdate','TryIngestOnline','GetPolicy'})
        self.h.load_class('GlobalMailCampaignLogic',{'OnUpdate','ReconcileOnlineRevision'})
        self.lua.execute('''
          lockMode='OK';mailCalls=0;catalogCalls=0;catalogPollIO=0
          _ProjectReadinessLogic.IsReady=false;_ProjectReadinessLogic.BootstrapReady=true
          _ProjectReadinessLogic._T.validationFinished=true
          _ProjectReadinessLogic._T.blockedFeatures={MAIL='MAIL_TEMPLATE_INVALID'}
          _ProjectReadinessLogic._T.invalidOwners={MailCatalogLogic=true}
          _OperationsPolicyCatalogLogic={GetRules=function()catalogCalls=catalogCalls+1;error('must not re-read invalid policy')end}
          _MailCatalogLogic={EnsureLoaded=function()catalogCalls=catalogCalls+1;error('must not reparse invalid CSV')end}
          for _,id in ipairs({'MAILBOX_MAINTENANCE','GLOBAL_MAIL','PERSONAL_MAIL'})do
            _AccountLoginHookRegistryLogic:RegisterOrdered(id,200,function()
              mailCalls=mailCalls+1
              assert(_ProjectReadinessLogic._T.blockedFeatures.MAIL==nil,'invalid catalog reached mail hook')
            end)
          end
          _UserService.UserEntities={Values={rewrite_owner}}
          _OperationalFlagLogic={IsFeatureEnabled=function()return true end}
          function validate_fixed_catalog()
            -- Existing explicit validation method, not a newly invented live refresh trigger.
            _ProjectReadinessLogic.ValidateWorkingSet=function()return true end
            assert(_ProjectReadinessLogic:RefreshCatalogs())
            _PersonalMailDeliveryLogic.PolicyRules={MAIL_POLL_SECONDS=300}
          end
        ''')

    def test_invalid_catalog_skips_existing_poll_and_hint_without_reparse_or_io(self):
        self.lua.execute('''
          rewrite_manager:LoadAndBootstrap()
          local reads,writes=rewrite_reads,lockWrites
          local save=rewrite_coordinator
          save._T.globalMailReconcilePending=true;save._T.globalMailRegistryFailureCode='MAIL_REGISTRY_UNAVAILABLE'
          save._T.globalMailWaitCatalogRevision=7;save._T.globalMailRetryAtElapsedSeconds=300
          for index=1,20 do
            _PersonalMailDeliveryLogic:OnUpdate(300)
            _GlobalMailCampaignLogic:OnUpdate(300)
            _GlobalMailCampaignLogic:ReconcileOnlineRevision()
            _PersonalMailDeliveryLogic:TryIngestOnline(rewrite_owner,'rewrite-user')
          end
          assert(catalogCalls==0 and mailCalls==0 and rewrite_reads==reads and lockWrites==writes)
          assert(save._T.globalMailRegistryFailureCode=='MAIL_REGISTRY_UNAVAILABLE')
          assert(save._T.globalMailWaitCatalogRevision==7 and save._T.globalMailRetryAtElapsedSeconds==300)
        ''')

    def test_explicit_successful_revalidation_resumes_mail_once_on_existing_poll(self):
        self.lua.execute('''
          rewrite_manager:LoadAndBootstrap()
          local reads,writes=rewrite_reads,lockWrites
          validate_fixed_catalog()
          _PersonalMailDeliveryLogic:OnUpdate(300)
          assert(mailCalls==3 and rewrite_hooks==1 and lockReset==1 and lockEphemeral==1)
          assert(rewrite_reads==reads and lockWrites==writes and catalogCalls==0)
          local p=rewrite_manager._T.bootstrapHookProgress
          assert(next(p.deferred)==nil and p.completed.GLOBAL_MAIL and p.completed.PERSONAL_MAIL)
          assert(not rewrite_coordinator.OperationInProgress and rewrite_manager.RequestReady)
          -- Re-enter the authenticated application callback: the completed registry work stays completed.
          rewrite_coordinator:RunAccountOperation('PERSONAL_MAIL_INGEST',false,function()
            return _PersistenceBootstrapPortLogic:ResumeDeferredMailHooks(rewrite_owner)
          end)
          assert(mailCalls==3 and rewrite_hooks==1 and lockReset==1)
        ''')

    def test_off_and_closing_preserve_unexecuted_mail_progress(self):
        self.lua.execute('''
          rewrite_manager:LoadAndBootstrap();validate_fixed_catalog();lockFlags=false
          _PersonalMailDeliveryLogic:OnUpdate(300);assert(mailCalls==0)
          assert(rewrite_manager._T.bootstrapHookProgress.deferred.GLOBAL_MAIL)
          lockFlags=true;rewrite_coordinator.Closing=true
          _PersonalMailDeliveryLogic:OnUpdate(300);assert(mailCalls==0)
          rewrite_coordinator.Closing=false;_PersonalMailDeliveryLogic:OnUpdate(300)
          assert(mailCalls==3 and lockReset==1 and rewrite_hooks==1)
        ''')

    def test_operations_policy_failure_cannot_bypass_mandatory_reset(self):
        self.lua.execute('''
          _ProjectReadinessLogic._T.blockedFeatures={OPERATIONS='POLICY_INVALID'}
          _ProjectReadinessLogic._T.invalidOwners={OperationsPolicyCatalogLogic=true}
          lockResetPending=true;rewrite_manager:LoadAndBootstrap()
          assert(lockReset==1 and not rewrite_manager.RequestReady and mailCalls==0 and catalogCalls==0)
          _PersonalMailDeliveryLogic:OnUpdate(300);_GlobalMailCampaignLogic:OnUpdate(300)
          assert(mailCalls==0 and catalogCalls==0)
        ''')

    def test_unrelated_market_failure_does_not_defer_healthy_mail(self):
        self.lua.execute('''
          _ProjectReadinessLogic._T.blockedFeatures={MARKET='MARKET_CATALOG_INVALID'}
          _ProjectReadinessLogic._T.invalidOwners={MarketCatalogLogic=true}
          rewrite_manager:LoadAndBootstrap()
          assert(rewrite_manager.RequestReady and mailCalls==3 and lockReset==1 and rewrite_hooks==1)
          assert(catalogCalls==0 and next(rewrite_manager._T.bootstrapHookProgress.deferred)==nil)
        ''')

    def test_exception_after_revalidation_is_not_replayed_on_later_poll(self):
        self.lua.execute('''
          local hooks=_AccountLoginHookRegistryLogic
          hooks:RegisterOrdered('PERSONAL_MAIL',400,function()mailCalls=mailCalls+1;error('injected post-side-effect failure')end)
          rewrite_manager:LoadAndBootstrap();validate_fixed_catalog()
          _PersonalMailDeliveryLogic:OnUpdate(300);_PersonalMailDeliveryLogic:OnUpdate(300)
          assert(mailCalls==3 and rewrite_hooks==1 and lockReset==1)
          assert(rewrite_manager._T.bootstrapHookProgress.failed.PERSONAL_MAIL)
          assert(rewrite_manager.RequestReady and rewrite_kicks==0)
        ''')

    def test_owner_lost_during_deferred_mail_hook_prevents_later_hooks(self):
        self.lua.execute('''
          local oldValid=isvalid
          isvalid=function(value)return oldValid(value) and not (type(value)=='table' and value.destroyed)end
          _AccountLoginHookRegistryLogic:RegisterOrdered('MAILBOX_MAINTENANCE',190,function()
            mailCalls=mailCalls+1;rewrite_owner.destroyed=true
          end)
          rewrite_manager:LoadAndBootstrap();validate_fixed_catalog()
          _PersonalMailDeliveryLogic:OnUpdate(300)
          assert(mailCalls==1 and lockReset==1 and rewrite_hooks==1)
          assert(not rewrite_coordinator.OperationInProgress and rewrite_kicks==0)
        ''')

    def test_invalid_mail_catalog_defers_three_hooks_without_failing_independent_login(self):
        self.lua.execute('''
          rewrite_manager:LoadAndBootstrap()
          assert(rewrite_manager.RequestReady and not rewrite_manager._T.protectedShell)
          assert(mailCalls==0 and catalogCalls==0 and rewrite_hooks==1 and lockReset==1)
          local p=rewrite_manager._T.bootstrapHookProgress
          assert(p.deferred.MAILBOX_MAINTENANCE and p.deferred.GLOBAL_MAIL and p.deferred.PERSONAL_MAIL)
          assert(lockEphemeral==1 and rewrite_kicks==0)
        ''')


if __name__=='__main__':unittest.main()
