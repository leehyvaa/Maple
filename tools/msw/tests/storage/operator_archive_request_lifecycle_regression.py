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
            -- 2026-10-10: a repeated start reports the running job instead of replacing it.
            local again=start()
            assert(again.code=='AUTOMATIC_ARCHIVE_ACTIVE' and again.report.scanId=='archive-copy-1234' and reads==1)
            assert(explorer.Sessions.operator.scan.id=='archive-copy-1234')
            explorer.Sessions.operator.scan.status='PAUSED';_UtilLogic.ElapsedSeconds=109
            assert(start().code=='EXPLORER_STORAGE_COOLDOWN' and reads==1, 'a paused job may restart after the storage interval')
        ''')

    def test_fresh_start_reports_an_unfinished_job_and_a_restart_keeps_its_extended_range(self):
        self.h.lua.execute(r'''
            assert(start().ok and reads==1)
            for _,status in ipairs({'PAUSED','LIMIT_REACHED'}) do
                explorer.Sessions.operator.scan.status=status;explorer.Sessions.operator.scan.limit=2000
                _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+3
                local fresh=explorer:Run('operator',{'accounts','archive','1000'})
                assert(fresh.code=='ARCHIVE_UNFINISHED' and fresh.report.scanId=='archive-copy-1234' and fresh.report.status==status)
                assert(reads==1 and explorer.Sessions.operator.scan.id=='archive-copy-1234', 'a fresh start replaced the unfinished job')
            end
            explorer.Sessions.operator.scan.status='PAUSED';_UtilLogic.ElapsedSeconds=200
            local retried=explorer:Run('operator',{'accounts','archive','1000','archive-copy-1234'})
            assert(retried.ok and retried.report.limit==2000 and reads==2, 'retry shrank the range extended with scan-more')
            explorer.Sessions.operator.scan.status='COMPLETE';_UtilLogic.ElapsedSeconds=300
            local next=explorer:Run('operator',{'accounts','archive','1000'})
            assert(next.ok and next.report.scanId~='archive-copy-1234' and next.report.limit==1000, 'a finished job must not block a new one')
        ''')

    def test_stalled_running_archive_restarts_only_under_its_own_scan_id(self):
        # A READY job whose error repeats with no progress used to block every restart until the 600 s TTL.
        self.h.lua.execute(r'''
            assert(start().ok and reads==1)
            local session=explorer.Sessions.operator
            session.scan.lastFailure={code='ACCOUNT_LIST_FAILED'}
            _UtilLogic.ElapsedSeconds=200 -- one 60 s tick without progress: still working
            assert(not explorer:ScanStatus('operator').report.stalled)
            local early=explorer:Run('operator',{'accounts','archive','1000','archive-copy-1234'})
            assert(early.code=='AUTOMATIC_ARCHIVE_ACTIVE' and reads==1)
            _UtilLogic.ElapsedSeconds=230 -- two ticks (120 s) since the last progress
            assert(explorer:ScanStatus('operator').report.stalled==true)
            _UtilLogic.ElapsedSeconds=233
            local fresh=explorer:Run('operator',{'accounts','archive','1000'})
            assert(fresh.code=='AUTOMATIC_ARCHIVE_ACTIVE' and reads==1, 'a fresh start replaced the stalled job')
            _UtilLogic.ElapsedSeconds=236
            local other=explorer:Run('operator',{'accounts','archive','1000','another-scan-0001'})
            assert(other.code=='AUTOMATIC_ARCHIVE_ACTIVE' and reads==1, 'another scan ID replaced the stalled job')
            _UtilLogic.ElapsedSeconds=239
            local retried=explorer:Run('operator',{'accounts','archive','1000','archive-copy-1234'})
            assert(retried.ok and retried.report.scanId=='archive-copy-1234' and retried.report.status=='READY' and reads==2)
            assert(not retried.report.stalled and explorer.Sessions.operator.scan.lastFailure==nil)
        ''')

    def test_single_account_export_cannot_replace_the_archive_document_in_flight(self):
        self.h.lua.execute(r'''
            assert(start().ok)
            local session=explorer.Sessions.operator
            _MasterDataValueLogic={CopyJsonSafe=function(_,value) return value end}
            explorer.BuildAccountExport=function(_,profile) return {ok=true,report={exportId='export-'..profile,profileCode=profile}} end
            local journalReady,sent=false,{}
            _LiveOpsTransportStorageLogic.Request=function() return {ok=true,present=false,count=0,failed=0} end
            _LiveOpsTransportStorageLogic.Send=function(_,document) table.insert(sent,document) return true end
            _LiveOpsJournalStorageLogic={ArchivePage=function() return {ok=true,complete=journalReady} end}
            explorer:ArchiveAccount('operator',session)
            assert(#sent==0 and session.pendingArchiveProfile=='profile-copy','the journal page should keep the account pending')
            local single=explorer:ExportAccount('operator','profile-other')
            assert(single.ok and single.report.exportId=='export-profile-other' and single.report.scanId==nil,
                'a direct export must not be tagged as part of the archive scan')
            journalReady=true
            explorer:ArchiveAccount('operator',session)
            assert(#sent==1 and sent[1].profileCode=='profile-copy' and sent[1].scanId=='archive-copy-1234', 'the archive sent another account')
            assert(session.scan.exported==1 and session.archiveRaw==nil)
            assert(session.exportId=='export-profile-other' and explorer:ExportPart('operator','export-profile-other',1).ok,
                'archive progress expired the operator export pages')
        ''')


if __name__=='__main__':
    unittest.main(verbosity=2)
