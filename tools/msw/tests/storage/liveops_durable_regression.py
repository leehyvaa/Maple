"""Durable journal, daily activity, transport and automatic operation failure paths."""
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness


class DurableTests(unittest.TestCase):
    def setUp(self):
        self.h=create_harness();self.lua=self.h.lua
        for name in ['LiveOpsJournalStorageLogic','LiveOpsActivityStorageLogic','LiveOpsTransportStorageLogic','OperatorBulkMailLogic','OperatorDataExplorerLogic']:
            self.h.load_class(name)
        self.h.load_class('MasterDataValueLogic',{'CopyJsonSafe','ContainsEveryKey'})
        self.lua.execute('''
            now=864000000; writes=0; sent=0; nativeCode=0; acknowledged=true
            _UtcSchedulePolicyLogic={NowUtcMs=function()return now end}
            _UtilLogic={ElapsedSeconds=0,NewGuid=function()return 'stable-guid-1234'end}
            -- be2e932d6 gates Maker-only ACK fault injection on IsMakerPlay; host fixtures are not Maker play.
            Environment={WorldId='world',IsPublishedPlay=function()return false end,IsMakerPlay=function()return false end}
            isvalid=function(v)return v~=nil end
            -- f1142b5a6: journal reads honour the authored load-isolation check; keep it, only port descriptors.
            _PersistenceDomainRegistryLogic.GetDescriptor=function(_,key)return {componentType=key}end
            resource={PayloadJson=_HttpService:JSONEncode({gold=100,wallet={token=3}})}
            inventory={PayloadJson=_HttpService:JSONEncode({stackables={ore=4}})}
            owner={PlayerComponent={ProfileCode='profile',UserId='user'},GetComponent=function(_,key)
              if key=='Resources'then return resource elseif key=='Inventory'then return inventory end end}
            DataStorageKeyInfo=function(key,version,tag)return {Key=key,Tag=tag}end
            savedValues={};storage={TransactSetByInfoAndWait=function(_,values)
              writes=writes+1;savedValues=values;local keys={};for k,v in pairs(values)do table.insert(keys,k)end
              if not acknowledged then table.remove(keys)end;return nativeCode,keys end}
            _DataStorageService={GetUserDataStorage=function()return storage end}
        ''')

    def test_journal_keeps_all_economic_paths_and_only_committed_domains(self):
        self.lua.execute('''local j=_LiveOpsJournalStorageLogic;local before=j:Balances(owner)
            resource.PayloadJson=_HttpService:JSONEncode({gold=80,wallet={token=8}})
            inventory.PayloadJson=_HttpService:JSONEncode({stackables={ore=1}})
            local prepared=j:Prepare(owner,before,{'Resources'},'BUY')
            assert(prepared.ok);local data=_HttpService:JSONDecode(prepared.raw)
            assert(#data.changes==2 and prepared.balances['Inventory.stackables.ore']==4)
            local written=j:Write(owner,{Resources='new'},prepared)
            assert(written.code==0 and #written.keys==2 and writes==1)
            local count=0;for key,raw in pairs(savedValues)do if key.Tag=='opsjournal'then count=count+1;assert(raw==prepared.raw)end end
            assert(count==1)
        ''')

    def test_journal_does_not_truncate_twenty_change_sample_limit(self):
        self.lua.execute('''local j=_LiveOpsJournalStorageLogic;local before=j:Balances(owner);local items={}
            for i=1,100 do items['item'..i]=i end
            inventory.PayloadJson=_HttpService:JSONEncode({stackables=items})
            local p=j:Prepare(owner,before,{'Inventory'},'REWARD')
            assert(#_HttpService:JSONDecode(p.raw).changes==101)
        ''')

    def test_daily_marker_retries_without_claiming_failed_write_or_reinventing_signup(self):
        self.lua.execute('''stored=nil;fail=true
            storage.GetAndWait=function()return stored and 0 or 1000002,stored end
            storage.SetByInfoAndWait=function(_,info,raw)writes=writes+1;if fail then return 1000005 end;stored=raw;return 0 end
            local a=_LiveOpsActivityStorageLogic
            assert(not a:RecordDay(owner,0));assert(not a:RecordDay(owner,0));assert(writes==1)
            now=now+30001;fail=false;assert(a:RecordDay(owner,0));assert(a:RecordDay(owner,0));assert(writes==2)
            a:OnEndPlay();assert(a:RecordDay(owner,0));assert(writes==2)
            assert(_HttpService:JSONDecode(stored).createdAtUtcMs==0)
        ''')

    def test_archive_requires_matching_ack_and_preserves_failed_documents(self):
        self.lua.execute('''local j=_LiveOpsJournalStorageLogic
            local p=j:Prepare(owner,j:Balances(owner),{'Resources'},'BUY')
            _LiveOpsTransportStorageLogic.Send=function()return false end
            storage.DeleteAndWait=function()error('must not delete without ACK')end
            assert(not j:ArchiveRecord('profile',p.key,p.raw))
            _LiveOpsTransportStorageLogic.Send=function()return true end
            storage.DeleteAndWait=function(_,key)assert(key==p.key);return 0 end
            assert(j:ArchiveRecord('profile',p.key,p.raw))
            assert(not j:ArchiveRecord('another',p.key,p.raw))
        ''')

    def test_native_missing_value_can_be_success_with_nil(self):
        self.lua.execute('''storage.GetAndWait=function()return 0,nil end
            storage.SetByInfoAndWait=function(_,info,raw)writes=writes+1;return 0 end
            assert(_LiveOpsActivityStorageLogic:RecordDay(owner,0));assert(writes==1)
        ''')

    def test_activity_archive_identity_survives_account_recreation_on_same_day(self):
        self.lua.execute('''
            local j=_LiveOpsJournalStorageLogic
            local created=0
            local sentBodies={}
            _LiveOpsTransportStorageLogic.Configuration=function()return {enabled=true}end
            _LiveOpsTransportStorageLogic.Send=function(_,bundle)
                local doc=bundle.documents[1]
                local raw=_HttpService:JSONEncode(doc)
                assert(sentBodies[doc.eventId]==nil or sentBodies[doc.eventId]==raw,'identity collision')
                sentBodies[doc.eventId]=raw
                return true
            end
            storage.GetPagesAndWait=function()
                return 0,{IsLastPage=true,GetCurrentPageDatas=function()
                    return {{KeyInfo={Key='opsactivity:10'},Value=_HttpService:JSONEncode({
                        kind='DE_ACCOUNT_ACTIVITY',schemaVersion=1,eventId='profile:10',
                        profileCode='profile',dayUtc=10,createdAtUtcMs=created})}}
                end}
            end
            storage.BatchDeleteAndWait=function()error('current marker must remain stored')end
            assert(j:ArchivePage('profile','opsactivity').ok)
            assert(j:ArchivePage('profile','opsactivity').ok)
            created=1234567890123
            assert(j:ArchivePage('profile','opsactivity').ok)
            assert(j:ArchivePage('profile','opsactivity').ok)
            local count=0;for _ in pairs(sentBodies)do count=count+1 end
            assert(count==2)
            assert(sentBodies['activity:v2:profile:10:0']~=nil)
            assert(sentBodies['activity:v2:profile:10:1234567890123']~=nil)
        ''')

    def test_transport_disabled_and_wrong_ack_are_not_success(self):
        self.lua.execute('''local t=_LiveOpsTransportStorageLogic
            t.Configuration=function()return {}end
            assert(not t:Send({eventId='x'}))
            t.Request=function()return {ok=true,ackId='wrong'}end
            assert(not t:Send({eventId='x'}))
            t.Request=function()return {ok=true,ackId='x'}end
            assert(t:Send({eventId='x'}))
        ''')

    def test_auto_bulk_revocation_and_unknown_are_not_replayed(self):
        self.lua.execute('''local b=_OperatorBulkMailLogic
            local data={id='job-id-1234',automatic=true,status='READY',authorizedBy='operator',revision=3,targets={{status='UNKNOWN'}}}
            b.AutomaticJobs[data.id]=true;b.Read=function()return {ok=true,data=data}end
            _OperatorAuthorizationLogic={HasCapability=function()return false end}
            b.Execute=function()error('revoked operator must not execute')end;b:AdvanceAutomatic()
            b.AutomaticJobs[data.id]=true;_OperatorAuthorizationLogic.HasCapability=function()return true end
            _OperatorAuditStorageLogic={Record=function()return {ok=true}end}
            b.Execute=function(_,user,tokens)assert(tokens[2]=='reconcile');return {ok=false,code='NO_RETAINED_EVIDENCE_MANUAL_REVIEW'}end
            b.Save=function(_,record)assert(record.data.status=='PAUSED');return {ok=true}end
            b:AdvanceAutomatic();assert(next(b.AutomaticJobs)==nil)
        ''')

    def test_archive_resume_skips_durable_checkpoint_without_reading_account(self):
        self.lua.execute('''local e=_OperatorDataExplorerLogic;e.Allowed=function()return true end
            local session={scan={id='scan-1234',archive=true,status='READY',limit=10,offset=1,scanned=0,
                pages={IsLastPage=true,GetCurrentPageDatas=function()return {{UserId='profile'}}end}}}
            _LiveOpsTransportStorageLogic.Request=function()return {ok=true,present=true,count=1}end
            e.EncodeAccountExport=function()error('completed profile must not be reread')end
            e:ArchiveAccount('operator',session)
            assert(session.scan.offset==2 and session.scan.exported==1)
            e:ArchiveAccount('operator',session);assert(session.scan.status=='COMPLETE')
        ''')

    def test_archive_lost_ack_keeps_exact_export_and_cursor_for_retry(self):
        self.lua.execute('''local e=_OperatorDataExplorerLogic;e.Allowed=function()return true end
            local session={scan={id='scan-1234',archive=true,status='READY',limit=10,offset=1,scanned=0,
                pages={IsLastPage=true,GetCurrentPageDatas=function()return {{UserId='profile'}}end}}}
            _LiveOpsTransportStorageLogic.Request=function()return {ok=true,present=false,count=0}end
            local reads=0;e.EncodeAccountExport=function()reads=reads+1;return {ok=true,raw='{"exportId":"stable"}',exportId='stable'}end
            _LiveOpsJournalStorageLogic.ArchivePage=function()return {ok=true,complete=true}end
            _LiveOpsTransportStorageLogic.Send=function(_,doc)assert(doc.exportId=='stable');return false end
            e:ArchiveAccount('operator',session);assert(session.scan.offset==1 and reads==1)
            _LiveOpsTransportStorageLogic.Send=function(_,doc)assert(doc.exportId=='stable');return true end
            e:ArchiveAccount('operator',session);assert(session.scan.offset==2 and reads==1)
        ''')

    def test_archive_invalid_store_is_a_failed_checkpoint_not_a_success(self):
        self.lua.execute('''local e=_OperatorDataExplorerLogic;e.Allowed=function()return true end
            local session={scan={id='scan-1234',archive=true,status='READY',limit=10,offset=1,scanned=0,
                pages={IsLastPage=true,GetCurrentPageDatas=function()return {{UserId='profile'}}end}}}
            _LiveOpsTransportStorageLogic.Request=function()return {ok=true,present=false,count=0}end
            e.EncodeAccountExport=function()return {ok=false,code='OWNER_UNVERIFIED'}end
            _LiveOpsTransportStorageLogic.Send=function(_,doc)assert(doc.kind=='DE_ACCOUNT_EXPORT_FAILURE');return true end
            e:ArchiveAccount('operator',session)
            assert(session.scan.offset==2 and session.scan.exported==0 and session.scan.failed==1)
        ''')

if __name__=='__main__': unittest.main()
