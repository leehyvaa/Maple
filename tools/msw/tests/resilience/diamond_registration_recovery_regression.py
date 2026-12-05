"""Actual registration/UoW/coordinator/public storage; native IO and roster generation are ports.

This host suite proves no blind stable-body rewrite. Missing UNKNOWN bodies remain
unconfirmed (NOT evidence that every storage outage can be completed in-session).
"""
import json
import sys
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import request_exception_recovery_regression as request_ports
import mlua_test_harness as authored


class DiamondRegistrationRecoveryTests(unittest.TestCase):
    def setUp(self):
        request_ports.RequestExceptionRecoveryRegression.setUp(self)
        for name in ('DiamondLeagueRegistrationLogic', 'DiamondLeagueRosterStorageLogic',
                     'EndgameSnapshotStorageLogic', 'SharedEndgameStorageLogic', 'SharedEndgameStorageSupportLogic'):
            self.h.load_class(name)
        self.lua.execute('''
            manager.IsLoading=false;characters={}
            characters.FindCharacter=function(_,id)return {characterId=id,retired=false}end
            combatPower=100;builds=0;queries=0
            characters.BuildCombatantSnapshot=function(_,id)return {characterId=id,power=combatPower}end
            core={GetOrCreatePublicOwnerId=function()return 'public-diamond-owner'end,
                GetExpeditionProfile=function()return {name='synthetic',emblemId='E1'}end}
            domains={league=league,characters=characters,inventory=inventory,core=core}
            _LeagueApplicationSupportLogic.ResolveDomains=function()return domains end
            _LeagueRivalRosterLogic={HasDiamondMemberIds=function(_,m)return type(m)=='table' and type(m.formations)=='table' and #m.memberIds==3 end,
                ReferenceRoster=function(_,d,ids)local rows={};for _,id in ipairs(ids)do table.insert(rows,d.characters:BuildCombatantSnapshot(id,d.inventory))end;return rows end,
                GradeAnchor=function()return 100 end}
            _ExpeditionProfileDomainLogic={ResolveDisplay=function(_,p)return p end}
            _LeagueCatalogLogic.GetTier=function()return {tierId='DIAMOND'}end
            -- The Diamond roster body has its own byte rule since the 2026-10-23 duel revamp.
            local catalogRule=_LeagueCatalogLogic.GetRuleInteger
            _LeagueCatalogLogic.GetRuleInteger=function(c,key)if key=='DIAMOND_ROSTER_MAX_BYTES' then return 50000 end;return catalogRule(c,key)end
            _LeagueTeamDomainLogic={BuildSeasonTeams=function(_,request)
                builds=builds+1;return {ok=true,teams={{power=request.growthReference[1].power,isPlayer=true}}}end}
            _AsyncSnapshotLogic={Publish=function(_,request,now,ttl,version)
                local rows={};for _,row in ipairs(request.combatants)do table.insert(rows,{power=row.power})end
                return {snapshotId='snapshot:temporary',publicOwnerId=request.publicOwnerId,version=version,
                    privateUserId='',storageKey='',combatants=rows,power=request.power,
                    expeditionName=request.expeditionName,emblemId=request.emblemId}end}
            _DiamondLeagueRosterStorageLogic.StorageName='DE_DiamondLeagueRoster_V1'
            _DiamondLeagueRosterStorageLogic.Query=function()queries=queries+1;return {ok=true,snapshots={}}end
            _SharedEndgameStorageLogic.EnsurePolicy=function()return true end
            _SharedEndgameStorageLogic.MaxPayloadBytes=50000;_SharedEndgameStorageLogic.MaxJsonDepth=20
            Environment.IsPublishedPlay=function()return true end
            shared={};publicSets=0;publicReads=0;publicCas=0;indexSets=0;indexValue=nil
            publicStorage={
                SetByInfoAndWait=function(_,info,raw)publicSets=publicSets+1;shared[info.Key]=raw;return 0 end,
                GetAndWait=function(_,key)publicReads=publicReads+1;return shared[key] and 0 or 1000002,shared[key]end,
                UpdateByInfoAndWait=function(_,info,expected,raw)
                    publicCas=publicCas+1
                    if shared[info.Key]~=expected then return 2000000,shared[info.Key] end
                    shared[info.Key]=raw;return 0,raw
                end}
            index={SetAndWait=function(_,key,value)indexSets=indexSets+1;indexValue=value;return 0 end}
            _EndgameSnapshotStorageLogic.GetSnapshotStorage=function()return publicStorage end
            _EndgameSnapshotStorageLogic.GetPowerIndex=function()return index end
            local data=league:GetData();data.pendingSettlement=nil
            data.ticket={balance=7,receipt='old-ticket'}
            data.season={schemaVersion=1,tierId='DIAMOND',seasonSeed=101,playerTeamIndex=1,
                rivalAnchorPower=100,teams={{power=100,isPlayer=true}},schedule={{round=1}},standings={{wins=0}}}
            league:Hydrate(_HttpService:JSONEncode(data))
            stored.League=league.PayloadJson
            coordinator._T.accountLayout.confirmed.League=league.PayloadJson
            coordinator._T.accountLayout.physicalConfirmed.League=league.PayloadJson
            notices={};action='diamond-entry-original'
            local ports=_PersistenceResiliencePortLogic.ResilienceRecoveryPort
            ports.identity=function()return {requestId=action,requestOperation='RequestStartLeagueMatch'}end
            ports.business=function(entity,family)assert(family=='DIAMOND_REGISTRATION');return _DiamondLeagueRegistrationLogic:Finalize(entity)end
            ports.notify=function(_,kind,detail)table.insert(notices,{kind=kind,detail=detail})end
            -- 2026-10-23 duel revamp: a marker carries one formation per Diamond game.
            formations={{memberIds={'C1','C2','C3'},cells={1,2,3}}}
            function register()
                return coordinator:RunAccountOperation('RequestStartLeagueMatch',false,function()
                    return _DiamondLeagueRegistrationLogic:Register(owner,domains,league:GetData(),{'C1','C2','C3'},action,formations)
                end)
            end
            function recover()coordinator:OnUpdate(1);fire()end
            function record()return league._T.diamondRegistrationRecovery end
            function assert_complete()
                assert(record().done and league:GetData().diamondRoster.setupComplete)
                assert(league:GetData().ticket.balance==7 and resources:GetData().gold==1000)
                assert(league:GetData().unknown.keep=='legacy-value')
                assert(league:GetData().season.teams[1].power==100 and builds==1 and queries==1)
                assert(manager.RequestReady and not manager.UnsafeSession and not coordinator.OperationInProgress)
            end
        ''')

    def test_normal_registration_has_two_account_writes_and_no_confirmation_read(self):
        self.lua.execute('''
            assert(register().ok);assert_complete()
            assert(writes==2 and publicSets==1 and publicReads==0 and publicCas==0 and indexSets==1)
            assert(next(coordinator._T.pendingBusinessContinuations)==nil)
            assert(register().duplicate and writes==2 and publicSets==1)
        ''')

    def test_normal_native_call_count_matches_actual_a23_registration(self):
        old = subprocess.check_output(['git', 'show', 'a23a64a6:RootDesk/MyDesk/League/Application/DiamondLeagueRegistrationLogic.mlua'], cwd=ROOT).decode('utf-8-sig')
        for name, parameters, body in authored.method_bodies(old):
            if name not in {'Register', 'PublishMarker', 'HasUsableMarker'}:
                continue
            args = [item.strip().split()[-1] for item in parameters.split(',') if item.strip()]
            body = authored.lower_continue(authored.lower_compound_assignments(body))
            self.lua.globals()._DiamondLeagueRegistrationLogic[name] = self.lua.eval('function(self,' + ','.join(args) + ')\n' + body + '\nend')
        self.lua.execute("assert(register().ok);assert(league:GetData().diamondRoster.setupComplete)")
        before = tuple(self.lua.eval(name) for name in ('writes', 'publicSets', 'publicReads', 'indexSets', 'queries'))
        self.setUp()
        self.lua.execute('assert(register().ok);assert_complete()')
        after = tuple(self.lua.eval(name) for name in ('writes', 'publicSets', 'publicReads', 'indexSets', 'queries'))
        self.assertEqual(before, after)
        self.assertEqual(after, (2, 1, 0, 1, 1))

    def test_private_marker_ack_loss_freezes_roster_and_resumes_after_exact_account_confirmation(self):
        self.lua.execute('''
            local native=storage.TransactSetByInfoAndWait;local calls=0
            storage.TransactSetByInfoAndWait=function(self,values)
                calls=calls+1;local code,keys=native(self,values)
                if calls==1 then return 1000001,{}end
                return code,keys
            end
            assert(not register().ok and publicSets==0 and writes==1)
            combatPower=999;_LeagueTeamDomainLogic.BuildSeasonTeams=function()error('frozen teams must not rebuild')end
            recover();assert(publicSets==0 and coordinator._T.pendingBusinessContinuations.DIAMOND_REGISTRATION)
            recover();assert_complete()
            assert(writes==2 and reads==1 and publicSets==1 and publicReads==0)
            assert(notices[#notices].kind=='BUSINESS' and notices[#notices].detail.requestId==action)
        ''')

    def test_completion_ack_loss_never_republishes_or_rebuilds(self):
        for incomplete_code in (1000004,0):
            with self.subTest(incomplete_code=incomplete_code):
                self.setUp()
                self.lua.globals().incomplete_code=incomplete_code
                self.lua.execute('''
                    local native=storage.TransactSetByInfoAndWait;local calls=0
                    storage.TransactSetByInfoAndWait=function(self,values)
                        calls=calls+1;local code,keys=native(self,values)
                        if calls==2 then return incomplete_code,{}end
                        return code,keys
                    end
                    assert(not register().ok and record().phase=='COMPLETION')
                    recover();recover();assert_complete()
                    assert(writes==2 and reads==1 and publicSets==1 and indexSets==1)
                ''')

    def test_public_ack_loss_confirms_identical_bytes_and_only_finishes_index(self):
        self.lua.execute('''
            local native=publicStorage.SetByInfoAndWait
            publicStorage.SetByInfoAndWait=function(self,info,raw)native(self,info,raw);return 1000004 end
            assert(not register().ok and indexSets==0 and writes==1)
            local frozen=record().publication.raw;combatPower=999
            recover();assert_complete()
            assert(shared[record().publication.snapshot.snapshotId]==frozen)
            assert(publicSets==1 and publicReads==1 and publicCas==0 and indexSets==1 and writes==2)
        ''')

    def test_unknown_absent_is_read_only_until_the_original_late_write_arrives(self):
        self.lua.execute('''
            publicStorage.SetByInfoAndWait=function()publicSets=publicSets+1;return 1000001 end
            assert(not register().ok)
            recover();recover();assert(publicSets==1 and publicReads==2 and indexSets==0 and writes==1)
            assert(coordinator:RunAccountOperation('INDEPENDENT',false,function()return {ok=true}end).ok)
            shared[record().publication.snapshot.snapshotId]=record().publication.raw
            recover();assert_complete();assert(publicSets==1 and publicReads==3 and writes==2)
        ''')

    def test_credit_rejection_only_replaces_exact_older_body_with_cas(self):
        self.lua.execute('''
            shared['snapshot:diamond:public-diamond-owner']=_HttpService:JSONEncode({publicOwnerId='public-diamond-owner',version=0})
            publicStorage.SetByInfoAndWait=function()publicSets=publicSets+1;return 1000005 end
            assert(not register().ok);recover();assert_complete()
            assert(publicSets==1 and publicReads==1 and publicCas==1 and indexSets==1)
        ''')

    def test_competing_newer_body_is_never_overwritten_or_indexed_by_old_recovery(self):
        self.lua.execute('''
            publicStorage.SetByInfoAndWait=function()publicSets=publicSets+1;return 1000005 end
            assert(not register().ok)
            local newer=_HttpService:JSONEncode({publicOwnerId='public-diamond-owner',version=2,active=false})
            shared[record().publication.snapshot.snapshotId]=newer
            recover()
            assert(coordinator._T.pendingBusinessContinuations.DIAMOND_REGISTRATION.requiresRepair)
            assert(shared[record().publication.snapshot.snapshotId]==newer and publicCas==0 and indexSets==0 and writes==1)
        ''')

    def test_cas_race_preserves_winner_and_next_observation_stops_recovery(self):
        self.lua.execute('''
            local key='snapshot:diamond:public-diamond-owner'
            shared[key]=_HttpService:JSONEncode({publicOwnerId='public-diamond-owner',version=0})
            publicStorage.SetByInfoAndWait=function()publicSets=publicSets+1;return 1000005 end
            local native=publicStorage.UpdateByInfoAndWait
            publicStorage.UpdateByInfoAndWait=function(self,info,expected,raw)
                shared[key]=_HttpService:JSONEncode({publicOwnerId='public-diamond-owner',version=2})
                return native(self,info,expected,raw)
            end
            assert(not register().ok);recover();assert(publicCas==1 and indexSets==0)
            local winner=shared[key];recover()
            assert(shared[key]==winner and coordinator._T.pendingBusinessContinuations.DIAMOND_REGISTRATION.requiresRepair)
        ''')

    def test_index_failure_never_rewrites_body_and_has_no_foreground_sleep(self):
        self.lua.execute('''
            local normal=index.SetAndWait
            index.SetAndWait=function()indexSets=indexSets+1;return 1000004 end
            assert(not register().ok and _UtilLogic.ElapsedSeconds==0 and indexSets==1)
            index.SetAndWait=normal;recover();assert_complete()
            assert(publicSets==1 and publicReads==1 and indexSets==2)
        ''')

    def test_leave_during_public_write_starts_no_index_or_completion_write(self):
        self.lua.execute('''
            local native=publicStorage.SetByInfoAndWait
            publicStorage.SetByInfoAndWait=function(self,info,raw)local code=native(self,info,raw);coordinator.Closing=true;return code end
            assert(not register().ok and writes==1 and publicSets==1 and indexSets==0)
            coordinator:OnUpdate(1);assert(scheduled==nil and #notices==0)
        ''')

    def test_index_exception_retains_phase_and_recovery_does_not_republish_body(self):
        self.lua.execute('''
            local normal=index.SetAndWait
            index.SetAndWait=function(self,key,value)normal(self,key,value);error('lost index response')end
            assert(not register().ok and record().publication.phase=='INDEX_PENDING')
            assert(coordinator._T.pendingBusinessContinuations.DIAMOND_REGISTRATION~=nil)
            index.SetAndWait=normal;recover();assert_complete()
            assert(publicSets==1 and publicReads==1 and indexSets==2 and writes==2)
        ''')

    def test_off_preserves_original_plan_and_on_confirms_without_new_mutation(self):
        self.lua.execute('''
            local native=publicStorage.SetByInfoAndWait
            publicStorage.SetByInfoAndWait=function(self,info,raw)native(self,info,raw);return 1000004 end
            assert(not register().ok);local held=record()
            local enabled=false;_ResiliencePolicyLogic.IsEnabled=function()return enabled end
            coordinator:OnUpdate(1);assert(scheduled==nil and publicReads==0)
            enabled=true;recover();assert_complete();assert(held==record() and publicSets==1)
        ''')

    def test_changed_private_marker_is_preserved_without_stale_completion_write(self):
        self.lua.execute('''
            publicStorage.SetByInfoAndWait=function()publicSets=publicSets+1;return 1000004 end
            assert(not register().ok)
            local data=league:GetData();data.ticket.balance=8;league:Store(data)
            local changed=league.PayloadJson;recover()
            assert(league.PayloadJson==changed and writes==1 and publicReads==0)
            assert(coordinator._T.pendingBusinessContinuations.DIAMOND_REGISTRATION.requiresRepair)
        ''')

    def test_rejected_absent_has_no_unguarded_create_retry(self):
        self.lua.execute('''
            publicStorage.SetByInfoAndWait=function()publicSets=publicSets+1;return 1000005 end
            assert(not register().ok);recover();recover()
            assert(not record().done and publicSets==1 and publicCas==0 and indexSets==0)
            assert(publicReads==2 and writes==1 and manager.RequestReady)
        ''')

    def test_current_saved_marker_round_trips_actual_a23_league_reader_writer(self):
        self.load_released_league()
        self.lua.execute('''
            assert(register().ok);assert_complete()
            local current=league.PayloadJson
            releasedLeague:Hydrate(current);assert(releasedLeague:ValidatePayload())
            local old= releasedLeague:GetData()
            assert(old.diamondRoster.registeredActionId==action and old.diamondRoster.memberIds[3]=='C3')
            assert(old.diamondRoster.setupComplete and not old.diamondRoster.publicationPending)
            assert(old.ticket.receipt=='old-ticket' and old.unknown.keep=='legacy-value')
            releasedLeague:Store(old)
            league:Hydrate(releasedLeague.PayloadJson);assert(league:ValidatePayload())
            assert(league:GetData().season.teams[1].power==100 and league:GetData().ticket.balance==7)
            assert(writes==2 and publicSets==1)
        ''')

    def load_released_league(self):
        old = subprocess.check_output(['git', 'show', 'a23a64a6:RootDesk/MyDesk/League/State/PlayerLeagueComponent.mlua'], cwd=ROOT).decode('utf-8-sig')
        required = {'Hydrate', 'RestorePayload', 'GetData', 'ValidateStoredRecord', 'ValidateStoredRewardChest', 'ValidatePayload', 'Store'}
        self.lua.execute('releasedLeague={_T={},Entity=owner,CachedJson=""}')
        loaded = set()
        for name, parameters, body in authored.method_bodies(old):
            if name not in required:
                continue
            args = [item.strip().split()[-1] for item in parameters.split(',') if item.strip()]
            body = authored.lower_continue(authored.lower_compound_assignments(body))
            self.lua.globals().releasedLeague[name] = self.lua.eval('function(self,' + ','.join(args) + ')\n' + body + '\nend' if args else 'function(self)\n' + body + '\nend')
            loaded.add(name)
        self.assertEqual(loaded, required)

    def prepare_membership(self):
        self.lua.execute('''
            assert(register().ok);notices={}
            membership=copy(league:GetData());membership.season.tierId='BRONZE'
            membership.diamondRoster.version=2;membership.diamondRoster.publicationPending=true
            local ports=_PersistenceResiliencePortLogic.ResilienceRecoveryPort
            ports.identity=function()return {requestId='membership-original',requestOperation='RequestGetLeague'}end
            function flush_membership()
                return coordinator:RunAccountOperation('RequestGetLeague',false,function()
                    return _DiamondLeagueRegistrationLogic:FlushPublication(owner,domains,membership)
                end)
            end
            function assert_membership_complete()
                assert(record().done and not league:GetData().diamondRoster.publicationPending)
                assert(league:GetData().diamondRoster.publishedTier=='' and indexValue==0)
                assert(manager.RequestReady and not manager.UnsafeSession and not coordinator.OperationInProgress)
            end
        ''')

    def test_membership_private_ack_loss_resumes_frozen_publication_after_confirmation(self):
        self.prepare_membership()
        self.lua.execute('''
            local native=storage.TransactSetByInfoAndWait;local count=0
            storage.TransactSetByInfoAndWait=function(self,values)
                count=count+1;local code,keys=native(self,values)
                if count==1 then return 1000001,{}end;return code,keys
            end
            assert(not flush_membership().ok and publicSets==1)
            _AsyncSnapshotLogic.Publish=function()error('membership projection must remain frozen')end
            recover();assert(publicSets==1)
            recover();assert_membership_complete()
            assert(publicSets==2 and indexSets==2 and writes==3 and reads==1)
            assert(notices[#notices].detail.requestId=='membership-original')
        ''')

    def test_membership_public_ack_loss_confirms_only_original_body_without_new_private_write(self):
        self.prepare_membership()
        self.lua.execute('''
            local native=publicStorage.SetByInfoAndWait
            publicStorage.SetByInfoAndWait=function(self,info,raw)native(self,info,raw);return 1000001 end
            assert(not flush_membership().ok and publicSets==2 and indexSets==1)
            _AsyncSnapshotLogic.Publish=function()error('must not recompute membership')end
            recover();assert_membership_complete()
            assert(publicSets==2 and publicReads==1 and indexSets==2 and writes==3)
        ''')

    def test_membership_normal_path_adds_no_native_confirmation_or_completion_write(self):
        self.prepare_membership()
        self.lua.execute('''
            assert(flush_membership().ok);assert_membership_complete()
            assert(publicSets==2 and indexSets==2 and publicReads==0 and writes==3)
            assert(flush_membership().ok and publicSets==2 and writes==3)
        ''')

    def test_membership_prewrite_exception_keeps_prior_dirty_progress_and_has_no_public_effect(self):
        self.prepare_membership()
        self.lua.execute('''
            resources.PayloadJson='{"gold":1234,"olderDirty":true}'
            coordinator:MarkDomainDirty('Resources')
            local before=league.PayloadJson;local generation=coordinator.DomainGenerations.Resources
            _AsyncSnapshotLogic.Publish=function()error('private preparation value')end
            assert(not flush_membership().ok)
            assert(league.PayloadJson==before and resources.PayloadJson=='{"gold":1234,"olderDirty":true}')
            assert(coordinator.DomainGenerations.Resources==generation and writes==2 and publicSets==1)
            assert(manager.RequestReady and not manager.UnsafeSession and not coordinator.OperationInProgress)
        ''')

    def test_membership_late_public_write_waits_read_only_and_finishes_after_same_body_appears(self):
        self.prepare_membership()
        self.lua.execute('''
            publicStorage.SetByInfoAndWait=function()publicSets=publicSets+1;return 1000001 end
            assert(not flush_membership().ok)
            local frozen=record().publication.raw
            recover();assert(publicSets==2 and indexSets==1 and not record().done)
            local native=publicStorage.GetAndWait
            publicStorage.GetAndWait=function()publicReads=publicReads+1;return 1000006,nil end
            recover();assert(publicSets==2 and indexSets==1 and manager.RequestReady)
            publicStorage.GetAndWait=native
            shared[record().publication.snapshot.snapshotId]=frozen
            recover();assert_membership_complete()
            assert(publicSets==2 and writes==3 and record().publication.raw==frozen)
        ''')

    def test_membership_post_store_exception_finishes_dirty_mark_without_second_store_or_publication(self):
        self.prepare_membership()
        self.lua.execute('''
            local native=league.Store;local count=0;local reports=0
            _ResilienceReportLogic.Record=function(_,entity,event)
                assert(entity==owner and event.exceptionType=='string' and event.requestId=='membership-original')
                assert(event.action=='LOCAL_STORE' and event.payloadJson==nil);reports=reports+1
            end
            league.Store=function(self,data)
                count=count+1;native(self,data)
                if count==2 then error('after exact local assignment')end
            end
            assert(not flush_membership().ok and record().finalRaw==league.PayloadJson)
            local after=league.PayloadJson
            recover();assert_membership_complete()
            assert(league.PayloadJson==after and count==2 and writes==3 and publicSets==2 and indexSets==2 and reports==1)
        ''')

    def test_membership_off_and_owner_leave_never_rebuild_or_publish_a_new_epoch(self):
        self.prepare_membership()
        self.lua.execute('''
            local native=publicStorage.SetByInfoAndWait
            publicStorage.SetByInfoAndWait=function(self,info,raw)native(self,info,raw);return 1000001 end
            assert(not flush_membership().ok)
            local frozen=record().publication.raw
            local flags={RESILIENCE_RECHECK_ENABLED=false}
            _ResiliencePolicyLogic.IsEnabled=function(_,key)return flags[key]~=false end
            coordinator:OnUpdate(1)
            assert(publicReads==0 and publicSets==2 and record().publication.raw==frozen)
            flags.RESILIENCE_RECHECK_ENABLED=true
            coordinator.Closing=true
            local result=_DiamondLeagueRegistrationLogic:Finalize(owner)
            assert(not result.ok and publicReads==0 and publicSets==2 and indexSets==1)
            assert(record().publication.raw==frozen and #notices==0)
            coordinator.Closing=false
            recover();assert_membership_complete()
            assert(record().publication.raw==frozen and publicSets==2)
        ''')

    def test_membership_normal_native_calls_and_saved_fields_match_actual_a23_flush(self):
        self.prepare_membership()
        old = subprocess.check_output(['git', 'show', 'a23a64a6:RootDesk/MyDesk/League/Application/DiamondLeagueRegistrationLogic.mlua'], cwd=ROOT).decode('utf-8-sig')
        for name, parameters, body in authored.method_bodies(old):
            if name not in {'FlushPublication', 'PublishMarker'}:
                continue
            args = [item.strip().split()[-1] for item in parameters.split(',') if item.strip()]
            body = authored.lower_continue(authored.lower_compound_assignments(body))
            self.lua.globals()._DiamondLeagueRegistrationLogic[name] = self.lua.eval('function(self,' + ','.join(args) + ')\n' + body + '\nend')
        self.lua.execute('assert(flush_membership().ok)')
        old_counts = tuple(self.lua.eval(name) for name in ('writes', 'publicSets', 'publicReads', 'indexSets'))
        old_account = self.lua.globals().league.PayloadJson
        old_body = dict(self.lua.globals().shared.items())
        self.setUp()
        self.prepare_membership()
        self.lua.execute('assert(flush_membership().ok);assert_membership_complete()')
        self.assertEqual(old_counts, tuple(self.lua.eval(name) for name in ('writes', 'publicSets', 'publicReads', 'indexSets')))
        current_account = self.lua.globals().league.PayloadJson
        self.assertTrue(json.loads(old_account) == json.loads(current_account), 'normal membership fields changed')
        self.assertEqual(len(old_account.encode('utf-8')), len(current_account.encode('utf-8')))
        current_body = dict(self.lua.globals().shared.items())
        self.assertEqual(set(old_body), set(current_body))
        for key, raw in old_body.items():
            self.assertTrue(json.loads(raw) == json.loads(current_body[key]), 'normal public membership fields changed')
            self.assertEqual(len(raw.encode('utf-8')), len(current_body[key].encode('utf-8')))
        self.load_released_league()
        self.lua.execute('''
            releasedLeague:Hydrate(league.PayloadJson);assert(releasedLeague:ValidatePayload())
            local old=releasedLeague:GetData()
            assert(old.season.tierId=='BRONZE' and old.diamondRoster.publishedTier=='')
            assert(not old.diamondRoster.publicationPending and old.diamondRoster.version==2)
            assert(old.ticket.receipt=='old-ticket' and old.unknown.keep=='legacy-value')
            releasedLeague:Store(old);league:Hydrate(releasedLeague.PayloadJson)
            assert(league:ValidatePayload() and league:GetData().diamondRoster.memberIds[3]=='C3')
            assert(league:GetData().ticket.balance==7 and writes==3)
        ''')

    def test_finalizer_both_normal_command_branches_match_actual_released_native_credit_baselines(self):
        # The direct Finalize entry has registration and membership modes. Exercise
        # both authored caller paths (which invoke Finalize), not just Register's cost.
        self.test_normal_native_call_count_matches_actual_a23_registration()
        self.setUp()
        self.test_membership_normal_native_calls_and_saved_fields_match_actual_a23_flush()

    def test_registration_prewrite_exception_preserves_prior_dirty_progress_without_native_submission(self):
        self.lua.execute('''
            resources.PayloadJson='{"gold":1234,"olderDirty":true}';coordinator:MarkDomainDirty('Resources')
            local before=league.PayloadJson;local generation=coordinator.DomainGenerations.Resources
            _LeagueTeamDomainLogic.BuildSeasonTeams=function()error('private roster value')end
            assert(not register().ok and writes==0 and publicSets==0)
            assert(league.PayloadJson==before and resources.PayloadJson=='{"gold":1234,"olderDirty":true}')
            assert(coordinator.DomainGenerations.Resources==generation and manager.RequestReady and not manager.UnsafeSession)
        ''')

    def test_registration_and_membership_incomplete_success_ack_confirm_before_publication(self):
        for membership in (False, True):
            with self.subTest(membership=membership):
                self.setUp()
                if membership:
                    self.prepare_membership()
                self.lua.globals().membership_mode = membership
                self.lua.execute('''
                    local native=storage.TransactSetByInfoAndWait;local count=0;local beforePublic=publicSets
                    storage.TransactSetByInfoAndWait=function(self,values)
                        count=count+1;local code,keys=native(self,values)
                        if count==1 then return 0,{}end;return code,keys
                    end
                    local result=membership_mode and flush_membership() or register()
                    assert(not result.ok and publicSets==beforePublic and coordinator._T.pendingWriteRecovery~=nil)
                    recover();assert(publicSets==beforePublic)
                    recover()
                    if membership_mode then assert_membership_complete() else assert_complete() end
                    assert(reads==1 and publicSets==beforePublic+1 and manager.RequestReady)
                ''')

    def test_exception_after_publication_retains_original_registration_or_membership_continuation(self):
        for membership in (False, True):
            with self.subTest(membership=membership):
                self.setUp()
                if membership:
                    self.prepare_membership()
                self.lua.globals().membership_mode = membership
                self.lua.execute('''
                    local confirm=_DiamondLeagueRosterStorageLogic.ConfirmPublication;local injected=false;local reports=0
                    _ResilienceReportLogic.Record=function(_,entity,event)
                        assert(entity==owner and event.exceptionType=='string' and event.action=='FINALIZE')
                        assert(event.requestId==(membership_mode and 'membership-original' or action));reports=reports+1
                    end
                    _DiamondLeagueRosterStorageLogic.ConfirmPublication=function(self,attempt)
                        local result=confirm(self,attempt)
                        if result.ok and not injected then injected=true;error('after original publication')end
                        return result
                    end
                    local result=membership_mode and flush_membership() or register()
                    assert(not result.ok and result.code=='DIAMOND_FINALIZE_EXCEPTION' and injected and reports==1)
                    assert(coordinator._T.pendingBusinessContinuations.DIAMOND_REGISTRATION~=nil)
                    local before=publicSets;recover()
                    if membership_mode then assert_membership_complete() else assert_complete() end
                    assert(publicSets==before and reports==1 and manager.RequestReady)
                ''')

    def test_finalize_exception_before_publication_keeps_confirmed_marker_and_queues_once(self):
        self.lua.execute('''
            local confirm=_DiamondLeagueRosterStorageLogic.ConfirmPublication;local injected=false
            _DiamondLeagueRosterStorageLogic.ConfirmPublication=function(self,attempt)
                if not injected then injected=true;error('before publication')end
                return confirm(self,attempt)
            end
            local result=register()
            assert(not result.ok and injected and writes==1 and publicSets==0)
            local frozen=record().publication.raw
            assert(coordinator._T.pendingBusinessContinuations.DIAMOND_REGISTRATION~=nil)
            recover();assert_complete()
            assert(record().publication.raw==frozen and writes==2 and publicSets==1 and indexSets==1)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
