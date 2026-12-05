"""Authored bounded journal/activity continuation with detached native pages.

No player writes outside the dedicated archive keys; no HTTP or Maker.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class ArchivePaginationTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('MasterDataValueLogic', {'ContainsEveryKey'})
        self.h.load_class('LiveOpsJournalStorageLogic')
        self.lua = self.h.lua
        self.lua.execute(r'''
            j=_LiveOpsJournalStorageLogic;now=100*86400000
            _UtcSchedulePolicyLogic={NowUtcMs=function()return now end}
            _UtilLogic.ElapsedSeconds=1
            sequence=0;_UtilLogic.NewGuid=function()sequence=sequence+1;return 'bundle-'..sequence end
            db={};deleted={};sends=0;loads=0;listReads=0;proofReads=0
            ack=true;failNext=false;partialDelete=false;lostDelete=false;duringSend=nil;sentBodies={}
            _LiveOpsTransportStorageLogic={Configuration=function()return {enabled=true}end,
                Send=function(_,doc)
                    sends=sends+1
                    local raw=_HttpService:JSONEncode(doc)
                    assert(sentBodies[doc.bundleId]==nil or sentBodies[doc.bundleId]==raw)
                    sentBodies[doc.bundleId]=raw
                    if duringSend then duringSend()end
                    return ack
                end}
            function activity(day)
                return _HttpService:JSONEncode({kind='DE_ACCOUNT_ACTIVITY',schemaVersion=1,
                    eventId='profile:'..day,profileCode='profile',dayUtc=day,createdAtUtcMs=1})
            end
            function journal(id)
                return _HttpService:JSONEncode({kind='DE_ACCOUNT_JOURNAL',schemaVersion=1,
                    eventId=id,profileCode='profile',atUtcMs=now,changes={{path='Resources.gold',delta=1}}})
            end
            pagesInput={}
            storage={
                GetPagesAndWait=function(_,tag)
                    listReads=listReads+1
                    local index=1
                    return 0,{IsLastPage=#pagesInput<=1,
                        GetCurrentPageDatas=function()return pagesInput[index]or{}end,
                        LoadNextPageAndWait=function()loads=loads+1;return failNext and 1000004 or 0 end,
                        MoveToNextPageAndWait=function(self)index=index+1;self.IsLastPage=index==#pagesInput end}
                end,
                BatchDeleteAndWait=function(_,keys)
                    local success={}
                    for index,key in ipairs(keys)do
                        if not partialDelete or index==1 then db[key]=nil;deleted[key]=true;table.insert(success,key)end
                    end
                    return lostDelete and 1000004 or partialDelete and 1000006 or 0,success
                end,
                BatchGetAndWait=function(_,keys)
                    proofReads=proofReads+1
                    local rows={}
                    for _,key in ipairs(keys)do if db[key] then table.insert(rows,{KeyInfo={Key=key},Value=db[key]})end end
                    return 0,{IsLastPage=true,GetCurrentPageDatas=function()return rows end}
                end
            }
            _DataStorageService={GetUserDataStorage=function(_,profile)assert(profile=='profile');return storage end}
            function item(key,raw)db[key]=raw;return {KeyInfo={Key=key},Value=raw}end
        ''')

    def test_retained_current_day_does_not_block_later_activity_and_manual_completion(self):
        self.lua.execute(r'''
            pagesInput={{item('opsactivity:100',activity(100)),item('opsactivity:99',activity(99))},
                {item('opsactivity:90',activity(90))}}
            local first=j:ArchivePage('profile','opsactivity')
            assert(first.ok and not first.complete and sends==1 and listReads==1)
            local transition=j:ArchivePage('profile','opsactivity')
            assert(transition.ok and not transition.complete and loads==1)
            local final=j:ArchivePage('profile','opsactivity')
            assert(final.ok and final.complete and sends==2 and listReads==1)
            assert(deleted['opsactivity:90'] and db['opsactivity:100'] and db['opsactivity:99'])
        ''')

    def test_exact_immutable_pending_batch_and_offset_survive_lost_remote_ack(self):
        self.lua.execute(r'''
            pagesInput={{item('opsjournal:a',journal('a'))},{item('opsjournal:b',journal('b'))}}
            ack=false
            assert(not j:ArchivePage('profile','opsjournal').ok)
            assert(not deleted['opsjournal:a'] and listReads==1)
            local id=next(sentBodies)
            ack=true
            assert(j:ArchivePage('profile','opsjournal').ok)
            assert(sentBodies[id]~=nil and sequence==1 and sends==2 and deleted['opsjournal:a'])
            assert(j:ArchivePage('profile','opsjournal').ok and loads==1)
            assert(j:ArchivePage('profile','opsjournal').complete and deleted['opsjournal:b'])
        ''')

    def test_partial_delete_and_lost_delete_ack_verify_missing_keys_before_advance(self):
        self.lua.execute(r'''
            for _,mode in ipairs({'partial','lost'})do
                j:OnEndPlay();db={};deleted={};sentBodies={};sequence=0;sends=0;proofReads=0
                pagesInput={{item('opsjournal:a',journal('a')),item('opsjournal:b',journal('b'))}}
                partialDelete=mode=='partial';lostDelete=mode=='lost'
                assert(not j:ArchivePage('profile','opsjournal').ok)
                assert(deleted['opsjournal:a'] and sends==1)
                partialDelete=false;lostDelete=false
                local result=j:ArchivePage('profile','opsjournal')
                assert(result.ok and result.complete and proofReads==1 and sends==1)
                assert(db['opsjournal:a']==nil and db['opsjournal:b']==nil)
            end
        ''')

    def test_failed_next_page_retains_continuation_and_is_never_complete(self):
        self.lua.execute(r'''
            pagesInput={{item('opsactivity:100',activity(100))},{item('opsactivity:90',activity(90))}}
            assert(j:ArchivePage('profile','opsactivity').ok)
            failNext=true
            local failed=j:ArchivePage('profile','opsactivity')
            assert(not failed.ok and not failed.complete and listReads==1 and sends==1)
            failNext=false
            assert(j:ArchivePage('profile','opsactivity').ok and loads==2)
            assert(j:ArchivePage('profile','opsactivity').complete and sends==2)
        ''')

    def test_cleanup_during_http_prevents_old_completion_deleting_new_session_records(self):
        self.lua.execute(r'''
            pagesInput={{item('opsjournal:a',journal('a'))}}
            duringSend=function()j:OnEndPlay()end
            local result=j:ArchivePage('profile','opsjournal')
            assert(not result.ok and db['opsjournal:a']~=nil and not deleted['opsjournal:a'])
            duringSend=nil
            assert(j:ArchivePage('profile','opsjournal').complete and deleted['opsjournal:a'])
        ''')

    def test_cleanup_during_delete_proof_cannot_delete_after_old_query_resumes(self):
        self.lua.execute(r'''
            pagesInput={{item('opsjournal:a',journal('a')),item('opsjournal:b',journal('b'))}}
            partialDelete=true;assert(not j:ArchivePage('profile','opsjournal').ok)
            partialDelete=false
            local get=storage.BatchGetAndWait
            storage.BatchGetAndWait=function(self,keys)
                local code,pages=get(self,keys);j:OnEndPlay();return code,pages
            end
            local result=j:ArchivePage('profile','opsjournal')
            assert(not result.ok and db['opsjournal:b']~=nil and not deleted['opsjournal:b'])
        ''')

    def test_concurrent_initial_page_read_reserves_one_query_and_cleanup_ignores_old_read(self):
        self.lua.execute(r'''
            pagesInput={{item('opsjournal:a',journal('a'))}}
            local get=storage.GetPagesAndWait
            storage.GetPagesAndWait=function(self,tag)
                coroutine.yield('native list held');return get(self,tag)
            end
            local worker=coroutine.create(function()result=j:ArchivePage('profile','opsjournal')end)
            assert(coroutine.resume(worker))
            local concurrent=j:ArchivePage('profile','opsjournal')
            assert(not concurrent.ok and concurrent.code=='ARCHIVE_BUSY' and sends==0)
            j:OnEndPlay();assert(coroutine.resume(worker))
            assert(not result.ok and result.code=='ARCHIVE_EXPIRED' and sends==0 and db['opsjournal:a'])
        ''')

    def test_recovery_keeps_journal_until_confirmation_finishes(self):
        self.lua.execute(r'''
            local save={WriteInProgress=true,recoveryPending=false}
            local owner={PlayerComponent={ProfileCode='profile'},GetComponent=function()return save end}
            _UserService.UserEntities={Values={owner}}
            _PersistenceHooksLogic:RegisterSaveCoordinatorStatePort(function(entity)
                assert(entity==owner);return {writeInProgress=save.WriteInProgress,recoveryPending=save.recoveryPending}
            end)
            pagesInput={{item('opsjournal:a',journal('a'))}}
            local held=j:ArchivePage('profile','opsjournal')
            assert(not held.ok and held.code=='ACCOUNT_WRITE_PENDING' and sends==0)
            assert(db['opsjournal:a'] and not deleted['opsjournal:a'])
            save.WriteInProgress=false
            save.recoveryPending=true
            assert(j:ArchivePage('profile','opsjournal').code=='ACCOUNT_WRITE_PENDING' and sends==0)
            save.recoveryPending=false
            duringSend=function()save.WriteInProgress=true end
            held=j:ArchivePage('profile','opsjournal')
            assert(not held.ok and held.code=='ACCOUNT_WRITE_PENDING' and sends==1)
            assert(db['opsjournal:a'] and not deleted['opsjournal:a'])
            save.WriteInProgress=false;duringSend=nil
            assert(j:ArchivePage('profile','opsjournal').complete and deleted['opsjournal:a'] and sends==1)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
