"""Archive starts share the explorer's authorization and request lifecycle.

Executes authored methods with local roster, transport configuration, clock and
directory-page ports. No HTTP, Maker, account DB or archive receiver is accessed.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class OperatorArchiveRequestLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('OperatorDataExplorerLogic')
        self.h.lua.execute(r'''
            explorer=_OperatorDataExplorerLogic
            explorer.PolicyRules={OPS_SCAN_LIMIT_MAX=1000,OPS_SCAN_TTL_SECONDS=600,
                OPS_ARCHIVE_INTERVAL_SECONDS=60,OPS_STORAGE_READ_INTERVAL_SECONDS=5,
                OPS_USER_READ_INTERVAL_SECONDS=2}
            _UtilLogic.ElapsedSeconds=100
            _UtcSchedulePolicyLogic={NowUtcMs=function() return 1000 end}
            Environment={WorldId='synthetic-world',IsPublishedPlay=function() return true end}
            allowed,enabled,throwRead,revokeRead=true,true,false,false
            reads,sends,authReads=0,0,0
            _OperatorAuthorizationLogic={HasCapability=function(_,user,cap)
                assert(user=='operator' and cap=='ACCOUNT_READ')
                authReads=authReads+1;return allowed
            end}
            _LiveOpsTransportStorageLogic={Configuration=function() return {enabled=enabled} end,
                Send=function() sends=sends+1;error('external archive transport forbidden') end,
                Request=function() sends=sends+1;error('external checkpoint transport forbidden') end}
            _SharedStorageLogic={ReadAccountDirectoryPages=function()
                reads=reads+1
                if throwRead then error('synthetic directory failure') end
                if revokeRead then allowed=false end
                return {code=0,pages={IsLastPage=true,
                    GetCurrentPageDatas=function() return {{UserId='profile-copy'}} end}}
            end}
            function start()
                return explorer:Run('operator',{'accounts','archive','10','archive-copy-1234'})
            end
            function reset()
                explorer:OnEndPlay();_UtilLogic.ElapsedSeconds=100
                allowed=true;reads=0;authReads=0
            end
        ''')

    def test_revocation_during_archive_directory_read_denies_response_and_discards_the_job(self):
        self.h.lua.execute(r'''
            revokeRead=true
            local result=start()
            assert(not result.ok and result.code=='CAPABILITY_FORBIDDEN','archive bypassed final authority')
            assert(result.report==nil and explorer.Sessions.operator==nil and not explorer.Busy.operator)
            assert(reads==1 and sends==0)
        ''')

    def test_archive_read_exception_has_the_same_failure_and_cleanup_as_normal_explorer_reads(self):
        self.h.lua.execute(r'''
            throwRead=true
            local result=start()
            assert(not result.ok and result.code=='EXPLORER_READ_FAILED')
            assert(explorer.Sessions.operator==nil and not explorer.Busy.operator and reads==1 and sends==0)
            throwRead=false;_UtilLogic.ElapsedSeconds=200
            assert(start().ok and reads==2,'failed archive request left the reader busy')
        ''')

    def test_normal_and_archive_requests_remain_busy_until_final_roster_read_finishes(self):
        self.h.lua.execute(r'''
            for _,verb in ipairs({'help','archive'}) do
                reset()
                local nested=nil
                _OperatorAuthorizationLogic.HasCapability=function(_,user,cap)
                    authReads=authReads+1
                    if authReads==2 then
                        assert(explorer.Busy.operator==true,'busy released before final authority read')
                        _UtilLogic.ElapsedSeconds=103
                        nested=explorer:Run(user,{'accounts','help'})
                    end
                    return true
                end
                local result=verb=='archive' and start() or explorer:Run('operator',{'accounts','help'})
                assert(result.ok and nested.code=='EXPLORER_BUSY' and not explorer.Busy.operator)
                assert(sends==0)
            end
        ''')

    def test_direct_archive_entry_uses_the_same_authorized_lifecycle(self):
        self.h.lua.execute(r'''
            revokeRead=true
            local result=explorer:StartArchive('operator',{'accounts','archive','10','archive-copy-1234'})
            assert(not result.ok and result.code=='CAPABILITY_FORBIDDEN' and result.report==nil)
            assert(explorer.Sessions.operator==nil and not explorer.Busy.operator and reads==1 and sends==0)
        ''')

    def test_released_archive_progress_identity_limits_and_disabled_transport_are_preserved(self):
        self.h.lua.execute(r'''
            enabled=false
            assert(start().code=='TRANSPORT_DISABLED' and reads==0 and sends==0 and explorer.NextStorageRead==0)
            enabled=true;_UtilLogic.ElapsedSeconds=103
            local result=start()
            assert(result.ok and result.report.kind=='DE_ACCOUNT_SCAN' and result.report.schemaVersion==1)
            assert(result.report.scanId=='archive-copy-1234' and result.report.automaticArchive)
            assert(result.report.limit==10 and result.report.scanned==0 and result.report.exported==0)
            assert(result.report.status=='READY' and not result.report.enumerationComplete)
            assert(explorer.NextStorageRead==163 and reads==1 and sends==0)
            _UtilLogic.ElapsedSeconds=106
            assert(start().code=='EXPLORER_STORAGE_COOLDOWN' and reads==1)
            assert(explorer.Sessions.operator.scan.id=='archive-copy-1234')
        ''')


if __name__=='__main__':
    unittest.main(verbosity=2)
