"""Authored season repair with isolated storage bytes; no Maker or live DB.

Copies use the existing v5/v6 fixture shapes. These are representative host
inputs, not exported production-account data or proof of native CAS behavior.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/tests/league"))
from champions_cross_instance_regression import NativeStorage, world


class ChampionsSchemaPreservation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = NativeStorage()
        cls.h = world(cls.db, 1)
        cls.lua = cls.h.lua
        cls.lua.execute("""
            function populatedSeason()
                local season=_ChampionsLeagueLogic:CreateSeasonState('TEST')
                season.registrations.RU1=registration('U1')
                season.registrations.RU1.prelimMatchesPlayed=2
                season.appliedOps['old-registration-receipt']=true
                season.matches['active-match']={matchId='active-match',status='PREPARING',
                    roundIndex=2,players={{ownerToken='U1',registrationId='RU1'}}}
                season.queues['TRACK_A:PRELIMINARY']={entries={{ownerToken='U1',registrationId='RU1'}}}
                season.legacyRegistrations={old={ownerToken='U1',rewardPending=true}}
                season.legacyRankings={U1={placement=3}}
                season.bracket={pendingReward='old-reward-id'}
                return season
            end
            function assertPreserved(season)
                assert(season.registrations.RU1.prelimMatchesPlayed==2)
                assert(season.appliedOps['old-registration-receipt']==true)
                assert(season.matches['active-match'].roundIndex==2)
                assert(season.queues['TRACK_A:PRELIMINARY'].entries[1].ownerToken=='U1')
                assert(season.legacyRegistrations.old.rewardPending==true)
                assert(season.legacyRankings.U1.placement==3)
                assert(season.bracket.pendingReward=='old-reward-id')
                for i,row in ipairs(season.registrations.RU1.roster) do
                    assert(row.sourceCharacterId=='U1C'..i)
                end
            end
        """)

    def setUp(self):
        self.db.values.clear()
        self.db.counters.clear()
        self.db.writes.clear()
        self.lua.execute("""
            _SharedEndgameStorageLogic._T.seasonShardValues={}
            DateTime.UtcNow.Elapsed=1000
        """)

    def test_unsupported_version_is_rejected_before_any_mutation(self):
        self.lua.execute("""
            for _,version in ipairs({7,99,0,-1,5.5,'6'}) do
                local season=populatedSeason()
                season.schemaVersion=version
                local before=_HttpService:JSONEncode(season)
                local result=_ChampionsLeagueLogic:EnsureSeasonSchema(season,'TEST')
                assert(not result.ok and result.code=='SEASON_SCHEMA_UNSUPPORTED',tostring(version))
                assert(_HttpService:JSONEncode(season)==before,'rejected record was mutated')
            end
        """)

    def test_future_match_and_plan_versions_block_repair_and_cas(self):
        for field in ('match', 'plans'):
            with self.subTest(field=field):
                self.setUp()
                self.lua.execute("""
                    local season=populatedSeason()
                    local match=season.matches['active-match']
                    match.schemaVersion=6
                    match.plans={schemaVersion=6,U1={memberIds={'U1C1','U1C2','U1C3'}}}
                """ + ("match.schemaVersion=99" if field == 'match' else "match.plans.schemaVersion=99") + """
                    futureMatchRaw=_HttpService:JSONEncode(season)
                    local result=_ChampionsLeagueLogic:EnsureSeasonSchema(season,'TEST')
                    assert(not result.ok and result.code=='SEASON_SCHEMA_UNSUPPORTED',
                        'future match or plan version was accepted for repair')
                    assert(_HttpService:JSONEncode(season)==futureMatchRaw)
                """)
                self.db.values['DungeonExplorersSeasons', 'season:TEST'] = self.lua.globals().futureMatchRaw
                original = dict(self.db.values)
                self.lua.execute("""
                    local result=_EndgameApplicationLogic:LoadAndAdvanceSeason('TEST',1000,true)
                    assert(not result.ok and result.code=='SEASON_SCHEMA_UNSUPPORTED')
                """)
                self.assertEqual(self.db.values, original)
                self.assertEqual(self.db.writes, [])

    def test_occupied_compact_match_id_preserves_existing_match_and_sequence(self):
        self.lua.execute("""
            local season=_ChampionsLeagueLogic:CreateSeasonState('TEST')
            local players,tokens={},{}
            for i=1,6 do
                players[i]={ownerToken='U'..i,registrationId='RU'..i,queuedAtUtcMs=1000,isAi=false}
                tokens[i]='U'..i
            end
            local key=_ChampionsLeaguePolicyLogic:CompactId('M',
                'TRACK_A:PRELIMINARY:1000:'..table.concat(tokens,',')..':1000:1')
            local prior={schemaVersion=6,matchId=key,status='RESOLVED',roundIndex=4,
                players={{ownerToken='original-owner',totalScore=77}},earnedReceipt='keep-receipt'}
            season.matches[key]=prior
            local before=_HttpService:JSONEncode(season)
            local match=_ChampionsMatchDomainLogic:CreateMatch(season,'TRACK_A','PRELIMINARY',players,1000)
            assert(match==nil,'occupied compact match id overwrote a prior match')
            assert(season.matches[key]==prior and prior.earnedReceipt=='keep-receipt')
            assert(_HttpService:JSONEncode(season)==before and season.matchSequence==nil)
        """)

    def test_unavailable_prep_rule_cannot_drain_the_ready_queue(self):
        self.lua.execute("""
            local season=_ChampionsLeagueLogic:CreateSeasonState('TEST')
            season.leagueStates.TRACK_A.state='PRELIMINARY'
            local queue={}
            for i=1,6 do
                season.registrations['RU'..i]=registration('U'..i)
                queue[i]={ownerToken='U'..i,queuedAtUtcMs=1000}
            end
            season.queues['TRACK_A:PRELIMINARY']=queue
            local before=_HttpService:JSONEncode(season)
            local original=championRules.ROUND_PREP_MS
            championRules.ROUND_PREP_MS=0
            local called,result=pcall(function()
                return _ChampionsMatchDomainLogic:TryResolveQueue(season,'TRACK_A','PRELIMINARY',1000,false)
            end)
            championRules.ROUND_PREP_MS=original
            assert(called,'ready queue crashed after its participants were removed')
            assert(result.ok==false and result.code=='CHAMPIONS_RULE_DATA_INVALID')
            assert(_HttpService:JSONEncode(season)==before and #queue==6)
        """)

    def test_match_creation_collision_blocks_scheduler_cas_without_consuming_queue(self):
        self.lua.execute("""
            local season=_ChampionsLeagueLogic:CreateSeasonState('TEST')
            season.leagueStates.TRACK_A.state='PRELIMINARY'
            local queue,tokens={},{}
            for i=1,6 do
                season.registrations['RU'..i]=registration('U'..i)
                queue[i]={ownerToken='U'..i,queuedAtUtcMs=1000};tokens[i]='U'..i
            end
            season.queues['TRACK_A:PRELIMINARY']=queue
            local key=_ChampionsLeaguePolicyLogic:CompactId('M',
                'TRACK_A:PRELIMINARY:1000:'..table.concat(tokens,',')..':3000:1')
            season.matches[key]={schemaVersion=6,matchId=key,status='RESOLVED',earnedReceipt='keep'}
            collisionRaw=_HttpService:JSONEncode(season)
        """)
        self.db.values['DungeonExplorersSeasons', 'season:TEST'] = self.lua.globals().collisionRaw
        original = dict(self.db.values)
        self.lua.execute("""
            local result=_EndgameApplicationLogic:LoadAndAdvanceSeason('TEST',3000,true)
            assert(not result.ok and result.code=='CHAMPIONS_MATCH_CREATE_FAILED',result.code)
        """)
        self.assertEqual(self.db.values, original)
        self.assertEqual(self.db.writes, [])

    def test_missing_frozen_registration_expires_only_its_match_before_any_archive(self):
        self.lua.execute("""
            local season=_ChampionsLeagueLogic:CreateSeasonState('TEST')
            season.leagueStates.TRACK_A.state='PRELIMINARY'
            local players={}
            for i=1,6 do
                if i~=1 then season.registrations['RU'..i]=registration('U'..i) end
                players[i]={ownerToken='U'..i,registrationId='RU'..i,isFill=false,isAi=false}
            end
            local match=_ChampionsMatchDomainLogic:CreateMatch(season,'TRACK_A','PRELIMINARY',players,3000)
            for i=1,6 do match.plans['U'..i]={memberIds={'U'..i..'C1','U'..i..'C2','U'..i..'C3'},
                strategyId='BOSS',strategyPlan={schemaVersion=1,strategyId='BOSS'}} end
            local other={matchId='other',status='PREP',roundIndex=1,heldReceipt='untouched'}
            season.matches.other=other
            local called,result=pcall(function()
                return _ChampionsLeagueLogic:ResolveCollectedRounds(season,{match})
            end)
            assert(called,'missing registration escaped the per-match failure boundary')
            assert(result.ok and match.status=='EXPIRED' and match.expireReason=='CHAMPIONS_ROUND_PLAN_INVALID')
            assert(season.matches.other==other and other.status=='PREP' and other.heldReceipt=='untouched')
            assert(season.registrations.RU2.prelimMatchesPlayed==0)
        """)
        self.assertEqual(self.db.writes, [])

    def test_compact_registration_collision_cannot_overwrite_another_owner_roster(self):
        self.lua.execute("""
            local policy=_ChampionsLeaguePolicyLogic
            local ownerA='P_4b5ac7ec-a02f-45bc-86d5-c4afd938d968'
            local ownerB='P_fccc14b0-a5f4-43aa-82ff-2b10070f1c60'
            local season=_ChampionsLeagueLogic:CreateSeasonState('TEST')
            local first,second=registration(ownerA),registration(ownerB)
            first.registrationId=policy:CompactId('R',ownerA..':TRACK_A')
            second.registrationId=policy:CompactId('R',ownerB..':TRACK_A')
            assert(first.registrationId==second.registrationId,'fixture must collide under authored legacy hashes')
            assert(policy:OperationKey(ownerA,'REGISTER','first-action')~=
                policy:OperationKey(ownerB,'REGISTER','second-action'))
            assert(_ChampionsSeasonDomainLogic:Register(season,first,'first-action',1000).ok)
            first.pendingEntitlement={operationId='held-reward',amount=77}
            assert(_ChampionsLeagueLogic:EnsureSeasonSchema(season,'TEST').ok)
            local before=_HttpService:JSONEncode(season)
            local rejected=_ChampionsSeasonDomainLogic:Register(season,second,'second-action',1000)
            assert(not rejected.ok and rejected.code=='CHAMPIONS_OPERATION_KEY_COLLISION',
                'compact registration key overwrote another owner')
            assert(_HttpService:JSONEncode(season)==before)
            assert(season.registrations[first.registrationId].ownerToken==ownerA)
            assert(season.registrations[first.registrationId].pendingEntitlement.amount==77)
        """)

    def test_registration_operation_collision_requires_exact_existing_owner(self):
        self.lua.execute("""
            local policy=_ChampionsLeaguePolicyLogic
            local ownerA='P_4b5ac7ec-a02f-45bc-86d5-c4afd938d968'
            local ownerB='P_fccc14b0-a5f4-43aa-82ff-2b10070f1c60'
            local season=_ChampionsLeagueLogic:CreateSeasonState('TEST')
            local first,second=registration(ownerA),registration(ownerB)
            first.registrationId=policy:CompactId('R',ownerA..':TRACK_A')
            second.league='TRACK_B';second.registrationId=policy:CompactId('R',ownerB..':TRACK_B')
            assert(first.registrationId~=second.registrationId)
            assert(policy:OperationKey(ownerA,'REGISTER','same-action')==
                policy:OperationKey(ownerB,'REGISTER','same-action'))
            assert(_ChampionsSeasonDomainLogic:Register(season,first,'same-action',1000).ok)
            assert(_ChampionsLeagueLogic:EnsureSeasonSchema(season,'TEST').ok)
            local before=_HttpService:JSONEncode(season)
            local rejected=_ChampionsSeasonDomainLogic:Register(season,second,'same-action',1000)
            assert(not rejected.ok and rejected.code=='CHAMPIONS_OPERATION_KEY_COLLISION',
                'foreign operation hash was acknowledged as completed registration')
            assert(_HttpService:JSONEncode(season)==before)
            local ownRetry=_ChampionsSeasonDomainLogic:Register(season,first,'same-action',1000)
            assert(ownRetry.ok and ownRetry.duplicate and _HttpService:JSONEncode(season)==before)
        """)

    def test_application_cannot_save_an_unsupported_stored_season(self):
        self.lua.execute("""
            local season=populatedSeason();season.schemaVersion=7
            unsupportedRaw=_HttpService:JSONEncode(season)
        """)
        self.db.values['DungeonExplorersSeasons', 'season:TEST'] = self.lua.globals().unsupportedRaw
        original = dict(self.db.values)
        self.lua.execute("""
            local result=_EndgameApplicationLogic:LoadAndAdvanceSeason('TEST',1000,true)
            assert(not result.ok and result.code=='SEASON_SCHEMA_UNSUPPORTED',result.code)
        """)
        self.assertEqual(self.db.values, original)
        self.assertEqual(self.db.writes, [])

    def test_nested_future_versions_and_bad_registration_do_not_erase_records(self):
        self.lua.execute("""
            for _,field in ipairs({'registrations','matches','queues','leagueStates','appliedOps',
                'schedule','conditions'}) do
                local season=populatedSeason();season[field].schemaVersion=99
                local before=_HttpService:JSONEncode(season)
                local result=_ChampionsLeagueLogic:EnsureSeasonSchema(season,'TEST')
                assert(not result.ok,field..' future schema accepted')
                assert(_HttpService:JSONEncode(season)==before,field..' rejection mutated data')
            end
            for _,field in ipairs({'registrationId','ownerToken','league','roster'}) do
                local season=populatedSeason();season.registrations.RU1[field]=nil
                local before=_HttpService:JSONEncode(season)
                local result=_ChampionsLeagueLogic:EnsureSeasonSchema(season,'TEST')
                assert(not result.ok and result.code=='SEASON_REGISTRATION_INVALID',field)
                assert(_HttpService:JSONEncode(season)==before,'invalid registration discarded')
            end
        """)

    def test_collection_metadata_repair_preserves_contents_and_is_replay_safe(self):
        self.lua.execute("""
            for _,version in ipairs({5,6}) do
                local season=populatedSeason();season.schemaVersion=version
                for _,field in ipairs({'registrations','matches','queues','leagueStates','appliedOps'}) do
                    season[field].schemaVersion=version==5 and 5 or nil
                end
                local result=_ChampionsLeagueLogic:EnsureSeasonSchema(season,'TEST')
                assert(result.ok and result.changed,result.code)
                assertPreserved(season)
                local again=_ChampionsLeagueLogic:EnsureSeasonSchema(season,'TEST')
                assert(again.ok and not again.changed,'repair not idempotent')
            end
        """)

    def test_damaged_frozen_entitlement_is_not_defaulted_or_saved(self):
        for field, value in (('settledRewardTier', 'false'), ('settledStageId', '{}'),
                             ('settledPlacement', '-1'), ('settledPlacement', '1.5')):
            with self.subTest(field=field, value=value):
                self.setUp()
                self.lua.execute(f"season=populatedSeason();season.registrations.RU1.{field}={value};"
                                 "invalidRewardRaw=_HttpService:JSONEncode(season)")
                self.db.values['DungeonExplorersSeasons', 'season:TEST'] = self.lua.globals().invalidRewardRaw
                original = dict(self.db.values)
                self.lua.execute("""
                    local result=_EndgameApplicationLogic:LoadAndAdvanceSeason('TEST',1000,true)
                    assert(not result.ok and result.code=='SEASON_REGISTRATION_INVALID',result.code)
                """)
                self.assertEqual(self.db.values, original)
                self.assertEqual(self.db.writes, [])

    def test_roster_with_a_hole_is_rejected_before_incomplete_validation_and_repair(self):
        self.lua.execute("""
            local season=populatedSeason()
            local registration=season.registrations.RU1
            registration.schemaVersion=5
            local roster=registration.roster
            roster[2]=nil
            roster[9]='damaged-row-after-hole'
            assert(#roster==9,'fixture must expose an interior hole past ipairs traversal')
            local result=_ChampionsLeagueLogic:EnsureSeasonSchema(season,'TEST')
            assert(not result.ok and result.code=='SEASON_REGISTRATION_INVALID',result.code)
            assert(registration.schemaVersion==5 and registration.roster==roster)
            assert(roster[2]==nil and roster[9]=='damaged-row-after-hole')
            assert(season.appliedOps['old-registration-receipt'] and season.bracket.pendingReward=='old-reward-id')
        """)

    def test_part_reference_integer_contract_precedes_key_enumeration(self):
        self.lua.execute("""
            local support=_SharedEndgameStorageSupportLogic
            for _,ref in ipairs({
                {prefix='cs:test:p',count=1,bytes=9.5,checksum=1},
                {prefix='cs:test:p',count=1,bytes=9,checksum=1.5},
                {prefix='cs:test:p',count=1,bytes=math.huge,checksum=1},
                {prefix='cs:test:p',count=1,bytes=9}}) do
                local keys={}
                local checked=support:SupportAppendSeasonPartKeys(ref,keys)
                assert(not checked.ok and checked.code=='SEASON_PART_REF_INVALID',
                    'invalid part metadata reached key enumeration')
                assert(#keys==0,'rejected reference appended dependency keys')
            end
            -- Stop immediately if the old guard attempts an unbounded enumeration.
            local insert=table.insert
            table.insert=function() error('REF_ENUMERATION_REACHED') end
            local ok,checked=pcall(function()
                return support:SupportAppendSeasonPartKeys({prefix='cs:test:p',count=math.huge,
                    bytes=math.huge,checksum=1},{})
            end)
            table.insert=insert
            assert(ok and not checked.ok and checked.code=='SEASON_PART_REF_INVALID',
                'nonfinite count reached enumeration')
            local keys={}
            assert(support:SupportAppendSeasonPartKeys({prefix='cs:released:p',count=2,bytes=9,checksum=123},keys).ok)
            assert(keys[1]=='cs:released:p:1' and keys[2]=='cs:released:p:2')
        """)
        self.assertEqual(self.db.writes, [])

    def test_replay_dictionary_holes_cannot_bypass_field_validation_or_collapse_values(self):
        self.lua.execute("""
            local archive=_ChampionsReplayArchiveStorageLogic
            for _,badField in ipairs({'first',false,{unexpected=true}}) do
                local fields={'first','second','third'}
                fields[2]=nil;fields[3]=badField
                local stored={storageCodec='CHAMPIONS_REPLAY_KEYS_1',fields=fields,
                    payload={['@1']='first-value',['@3']='third-value'}}
                assert(archive:DecodeArchive(stored)==nil,'sparse dictionary bypassed complete validation')
                assert(stored.fields==fields and fields[2]==nil and stored.payload['@1']=='first-value')
            end
            local source={first='first-value',third='third-value',nested={value=123},array={'a','b'},
                unknown={held=true}}
            local packed=archive:EncodeArchive(source)
            local restored=archive:DecodeArchive(_HttpService:JSONDecode(_HttpService:JSONEncode(packed)))
            assert(restored.first=='first-value' and restored.third=='third-value')
            assert(restored.nested.value==123 and restored.array[2]=='b' and restored.unknown.held)
            assert(archive:DecodeArchive(source)==source,'plain legacy reader changed')
        """)
        self.assertEqual(self.db.writes, [])

    def test_archive_manifest_metadata_is_checked_before_reading_parts(self):
        service = self.lua.globals()._DataStorageService
        self.addCleanup(setattr, service, 'GetGlobalDataStorage', service.GetGlobalDataStorage)
        self.lua.globals().manifestBaseStore = service.GetGlobalDataStorage
        self.lua.execute("""
            manifestPartReads=0
            _DataStorageService.GetGlobalDataStorage=function(service,name)
                local storage=manifestBaseStore(service,name)
                local read=storage.BatchGetAndWait
                storage.BatchGetAndWait=function(handle,keys)
                    manifestPartReads=manifestPartReads+1
                    return read(handle,keys)
                end
                return storage
            end
        """)
        archive = self.lua.globals()._ChampionsReplayArchiveStorageLogic
        for field, value in (('payloadBytes', 1.5), ('payloadBytes', False),
                             ('checksum', 1.5), ('checksum', None)):
            with self.subTest(field=field, value=value):
                manifest = {'storageFormat': 'CHAMPIONS_REPLAY_CHUNKS_1', 'chunkCount': 1,
                            'payloadBytes': 10, 'checksum': 1}
                manifest[field] = value
                self.db.values['DungeonExplorersSeasons', 'championship-replay:invalid-metadata'] = json.dumps(manifest)
                before = dict(self.db.values)
                result = archive.ReadChampionshipReplayOnce(archive, 'invalid-metadata')
                self.assertFalse(result.ok)
                self.assertEqual(result.code, 'CHAMPIONSHIP_REPLAY_MANIFEST_INVALID')
                self.assertEqual(self.lua.globals().manifestPartReads, 0)
                self.assertEqual(self.db.values, before)
        self.lua.execute("""
            local archive=_ChampionsReplayArchiveStorageLogic
            assert(archive:EnsureArchivePolicy())
            local markerBytes=math.min(32768,archive.ArchiveChunkBytes)+5
            local source={marker=string.rep('x',markerBytes),unknown={held=true}}
            local saved=archive:SaveChampionshipReplay('released-chunked',source)
            assert(saved.ok,saved.code)
            local loaded=archive:ReadChampionshipReplayOnce('released-chunked')
            assert(loaded.ok and #loaded.replay.marker==markerBytes and loaded.replay.unknown.held)
            assert(manifestPartReads>0,'valid chunk manifest did not use existing part reader')
        """)

    def test_v5_flat_load_repair_save_reload_preserves_progress_receipts_and_backup(self):
        self.lua.execute("""
            local season=populatedSeason();season.schemaVersion=5
            season.registrations.schemaVersion=5;season.registrations.RU1.schemaVersion=5
            -- Frozen schedule and conditions are authoritative even after catalog changes.
            season.schedule.registrationEndsAtUtcMs=123456
            season.conditions.periodSeed=12345
            legacyRaw=_HttpService:JSONEncode(season)
        """)
        self.db.values['DungeonExplorersSeasons', 'season:TEST'] = self.lua.globals().legacyRaw
        self.lua.execute("""
            local loaded=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST');assert(loaded.ok,loaded.code)
            local result=_ChampionsLeagueLogic:EnsureSeasonSchema(loaded.season,'TEST')
            assert(result.ok and result.changed,result.code)
            assertPreserved(loaded.season)
            assert(loaded.season.schedule.registrationEndsAtUtcMs==123456)
            assert(loaded.season.conditions.periodSeed==12345)
            local saved=_SharedEndgameStorageLogic:CompareAndSwapSeason('TEST',loaded.token,loaded.season)
            assert(saved.ok,saved.code)
        """)
        restarted = world(self.db, 2)
        loaded = restarted.lua.eval("_SharedEndgameStorageLogic:LoadSeasonRecord('TEST')")
        self.assertTrue(loaded.ok)
        season = loaded.season
        self.assertEqual(season.registrations.RU1.prelimMatchesPlayed, 2)
        self.assertTrue(season.appliedOps['old-registration-receipt'])
        self.assertEqual(season.matches['active-match'].roundIndex, 2)
        self.assertEqual(season.queues['TRACK_A:PRELIMINARY'].entries[1].ownerToken, 'U1')
        self.assertTrue(season.legacyRegistrations.old.rewardPending)
        self.assertEqual(season.legacyRankings.U1.placement, 3)
        self.assertEqual(season.bracket.pendingReward, 'old-reward-id')
        self.assertEqual(season.schedule.registrationEndsAtUtcMs, 123456)
        self.assertEqual(season.conditions.periodSeed, 12345)
        for i in range(1, 10):
            self.assertEqual(season.registrations.RU1.roster[i].sourceCharacterId, f'U1C{i}')
        backup = season.seasonStorageBackup
        raw = ''.join(self.db.values['DungeonExplorersSeasons', f'{backup.prefix}:{i}']
                      for i in range(1, int(backup.count) + 1))
        self.assertEqual(raw, self.lua.globals().legacyRaw)
        result = restarted.lua.globals()._ChampionsLeagueLogic.EnsureSeasonSchema(
            restarted.lua.globals()._ChampionsLeagueLogic, season, 'TEST')
        self.assertTrue(result.ok)
        self.assertFalse(result.changed)


if __name__ == '__main__':
    unittest.main(verbosity=2)
