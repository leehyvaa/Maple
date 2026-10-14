"""Exercise announcement persistence failures with real authored storage methods.

Native storage and peer delivery are memory ports; no public notices are sent.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class AnnouncementWriteRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class('SharedStorageLogic')
        self.h.load_class('LiveOpsOverrideSupportLogic')
        self.h.load_class('LiveOpsRuntimeCatalogSupportLogic', {'MutateOverride', 'UpsertAnnouncement'})
        self.lua.execute('''
        raw=''; election=0; sets=0; resets=0; updates=0; mode='ok'; readCode=0; resetCode=0
        _DiagnosticLogLogic={}
        _SharedStoragePolicyCatalogLogic={EnsureLoaded=function()return true end,
            GetString=function(_,key)return 'notice-test' end,
            GetInteger=function()return 30720 end,WaitBeforeCasRetry=function()end}
        _DataStorageService={GetGlobalDataStorage=function()return {
            GetAndWait=function()
                if readCode~=0 then return readCode,nil end
                if raw=='' then return 1000002,nil end
                return 0,raw
            end,
            SetAndWait=function(_,key,value)
                sets=sets+1
                if mode=='credit' then mode='ok';return 1000005 end
                if mode=='timeout' then return 1000004 end
                if mode=='credit-read-fail' then readCode=1000004;return 1000005 end
                if mode=='newer' then raw='{"schemaVersion":1,"revision":9,"items":{"other":{"message":"newer"}}}';return 1000004 end
                raw=value
                if mode=='lost' then return 1000004 end
                return 0
            end,
            UpdateAndWait=function(_,key,expected,value)
                updates=updates+1
                if raw~=expected then return 2000000,raw end
                raw=value;return 0,raw
            end} end,
            GetSortableDataStorage=function()return {
                IncreaseAndWait=function(_,key,delta)election=election+delta;return 0,election end,
                SetAndWait=function(_,key,value)assert(value==0);resets=resets+1;if resetCode==0 then election=value end;return resetCode end}
            end}
        _LiveOpsOverrideSupportLogic.NotifyRevision=function()end
        _LiveOpsRuntimeCatalogSupportLogic.Reload=function()return true end
        function writeNotice(id)
            return _LiveOpsRuntimeCatalogSupportLogic:UpsertAnnouncement(id or 'test-notice',1000,9000,60,8,1,'공지 "내용" | 확인')
        end
        ''')

    def test_rejected_first_create_can_be_retried_by_later_request(self):
        self.lua.execute('''
        mode='credit'
        local first=writeNotice()
        assert(not first.ok and first.nativeCode==1000005)
        assert(first.resourceExhausted and first.retryable==false)
        assert(raw=='' and election==0 and resets==1 and sets==1)
        local second=writeNotice()
        assert(second.ok and sets==2 and updates==0)
        ''')

    def test_lost_create_response_with_exact_readback_is_success(self):
        self.lua.execute('''
        mode='lost'
        local result=writeNotice()
        assert(result.ok and result.reconciled and sets==1 and resets==0)
        assert(_HttpService:JSONDecode(raw).items['test-notice'].message=='공지 "내용" | 확인')
        ''')

    def test_ambiguous_timeout_never_resets_or_repeats_unconditional_write(self):
        self.lua.execute('''
        mode='timeout'
        assert(not writeNotice().ok)
        assert(not writeNotice().ok)
        assert(raw=='' and election==2 and sets==1 and resets==0)
        ''')

    def test_saved_notice_is_not_failed_when_local_refresh_fails(self):
        self.lua.execute('''
        local runtime=_LiveOpsRuntimeCatalogSupportLogic
        runtime.Reload=function(self)self.LastErrorCode='STORAGE_READ_FAILED';return false end
        runtime.RequestRefresh=function()refreshRequested=true end
        local result=writeNotice()
        assert(result.ok and result.refreshPending and result.refreshCode=='STORAGE_READ_FAILED')
        assert(result.effectState=='COMMITTED' and refreshRequested and sets==1)
        assert(_HttpService:JSONDecode(raw).revision==1)
        ''')

    def test_refresh_exception_does_not_erase_confirmed_commit(self):
        self.lua.execute('''
        local runtime=_LiveOpsRuntimeCatalogSupportLogic
        runtime.Reload=function()error('refresh exception')end
        runtime.RequestRefresh=function()refreshRequested=true end
        local result=writeNotice()
        assert(result.ok and result.refreshPending and result.effectState=='COMMITTED')
        assert(result.refreshCode=='LOAD_EXCEPTION' and refreshRequested and sets==1)
        ''')

    def test_stale_missing_snapshot_never_initializes(self):
        self.lua.execute('''
        _SharedStorageLogic:RememberLastKnownGood('notice-test','announcements','')
        readCode=1000004
        local result=writeNotice()
        assert(not result.ok and sets==0 and election==0)
        ''')

    def test_existing_empty_document_is_corrupt_and_never_reinitialized(self):
        self.lua.execute('''
        local storage=_DataStorageService:GetGlobalDataStorage('notice-test')
        storage.GetAndWait=function()return 0,'' end
        _DataStorageService.GetGlobalDataStorage=function()return storage end
        local state=_LiveOpsOverrideSupportLogic:Load('LIVEOPS_ANNOUNCEMENT_STORAGE_NAME','announcements')
        assert(not state.ok and state.code=='LIVEOPS_OVERRIDE_INVALID')
        local result=writeNotice()
        assert(not result.ok and result.code=='LIVEOPS_OVERRIDE_INVALID')
        assert(raw=='' and sets==0 and updates==0 and election==0)
        assert(_SharedStorageLogic.Quarantine['notice-test|announcements']~=nil)
        ''')

    def test_unsupported_envelope_and_revision_preserve_original(self):
        self.lua.execute('''
        for _,value in ipairs({'false','1','"text"',
            '{"schemaVersion":1,"revision":"7","items":{}}',
            '{"schemaVersion":1,"revision":-1,"items":{}}',
            '{"schemaVersion":1,"items":{"schemaVersion":2}}'})do
            raw=value
            local ok,result=pcall(writeNotice)
            assert(ok and not result.ok and result.code=='LIVEOPS_OVERRIDE_INVALID')
            assert(raw==value and sets==0 and updates==0 and election==0)
        end
        ''')

    def test_edit_and_delete_use_cas_and_preserve_other_notices(self):
        self.lua.execute('''
        assert(writeNotice().ok);assert(writeNotice('other-notice').ok)
        local result=_LiveOpsOverrideSupportLogic:Mutate('LIVEOPS_ANNOUNCEMENT_STORAGE_NAME','announcements','test-notice',{},true)
        assert(result.ok and sets==1 and updates==2)
        local data=_HttpService:JSONDecode(raw)
        assert(data.revision==3 and data.items['test-notice'].deleted and data.items['other-notice'].message)
        ''')

    def test_reserved_schema_id_is_rejected_before_storage(self):
        self.lua.execute('''
        local result=writeNotice('schemaVersion')
        assert(not result.ok and result.code=='ANNOUNCEMENT_INVALID' and sets==0)
        ''')

    def test_unavailable_readback_never_releases_initializer(self):
        self.lua.execute('''
        mode='credit-read-fail'
        local result=writeNotice()
        assert(not result.ok and result.resourceExhausted and resets==0 and sets==1 and election==1)
        ''')

    def test_different_fresh_document_is_not_overwritten_or_reset(self):
        self.lua.execute('''
        mode='newer'
        local result=writeNotice()
        assert(not result.ok and resets==0 and sets==1 and updates==0)
        local data=_HttpService:JSONDecode(raw)
        assert(data.revision==9 and data.items.other.message=='newer' and data.items['test-notice']==nil)
        ''')

    def test_failed_initializer_reset_does_not_claim_recovery(self):
        self.lua.execute('''
        mode='credit';resetCode=1000005
        local result=writeNotice()
        assert(not result.ok and not result.initializerReset and result.initializerResetNativeCode==1000005)
        assert(not writeNotice().ok and sets==1 and election==2)
        ''')

    def test_initializer_rejects_account_or_unrelated_namespace(self):
        self.lua.execute('''
        local shared=_SharedStorageLogic
        assert(not shared:InitializeLiveOpsDocument('ACCOUNT_STORAGE','announcements','{}').ok)
        assert(not shared:InitializeLiveOpsDocument('LIVEOPS_ANNOUNCEMENT_STORAGE_NAME','account-session:v1','{}').ok)
        assert(sets==0 and resets==0 and election==0)
        ''')

    def test_operator_copy_distinguishes_commit_from_refresh_failure(self):
        self.h.load_class('OperatorOperationPresenterLogic', {'Describe'})
        self.lua.execute('''
        _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
        local copy=_OperatorOperationPresenterLogic:Describe({effectState='COMMITTED',refreshPending=true},true,'OK')
        assert(copy=='ui.p2.admin2.operation_presenter.saved_refresh_pending')
        assert(_OperatorOperationPresenterLogic:Describe({},true,'OK')=='ui.p2.admin2.operation_presenter.applied')
        ''')

    def test_refresh_never_replaces_confirmed_catalog_with_stale_empty_read(self):
        self.h.load_class('LiveOpsRuntimeCatalogSupportLogic', {'Refresh'})
        self.lua.execute('''
        local runtime=_LiveOpsRuntimeCatalogSupportLogic
        runtime.IsReady=true;runtime.Messages={kept={message='confirmed'}};runtime.Revision=7
        _LiveOpsCatalogLogic={EnsureLoaded=function()return true end,
            BuildCandidate=function()error('stale snapshot must not become current catalog')end}
        _LiveOpsOverrideSupportLogic.Load=function()
            return {ok=true,stale=true,data={revision=0,items={schemaVersion=1}}}
        end
        assert(not runtime:Refresh(true))
        assert(runtime.IsReady and runtime.Messages.kept.message=='confirmed' and runtime.Revision==7)
        assert(runtime.LastErrorCode=='STORAGE_READ_FAILED' and not runtime.RefreshInProgress)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
