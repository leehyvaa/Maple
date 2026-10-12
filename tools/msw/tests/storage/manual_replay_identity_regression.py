"""Bind a retained manual replay to the run requested by its owner.

Runs authored archive save/load/validation, shared user-record IO, JSON-safe
copying, fingerprint and hash methods with the current numeric-rule CSV.
Native JSON/storage and owner entities are host ports. Mismatched stored bytes
are controlled inputs, not observed account corruption. No RPC, rewards,
aggregate transaction, Maker execution or replay rendering is performed.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class ManualReplayIdentityRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        for name, methods in {
            "MasterDataValueLogic": {"CopyValue", "CopyJsonSafe"},
            "ExplorationRunVersionLogic": set(),
            "DeterministicRandomLogic": {"HashV1"},
	            "DungeonExplorationRulesSupportLogic": {"BuildNodeLayoutFingerprint", "ValidateManualReplayArchive"},
	            "ExplorationFrozenLayoutSupportLogic": {"CollectNodeEncounterRefs"},
	            "PersistenceTextKeyCodecLogic": None,
            "PersistenceRecordShapeCodecLogic": None,
            "ExplorationCheckpointCodecLogic": {"SameTableValue"},
	            "SharedEndgameStorageLogic": {"SaveUserJson", "LoadUserJson"},
            "LiveAutoExplorationApplicationLogic": {"BuildRun"},
            "ExplorationSettlementServiceLogic": {
                "SaveManualReplayArchive", "BuildCompactManualReplay", "ValidateManualReplayArchive",
                "LoadManualReplay", "ExpandManualReplayArchive", "SaveLargeManualReplay", "DeleteManualReplayArchive"},
        }.items():
            cls.h.load_class(name, methods)

    def setUp(self):
        self.lua.execute('''
            records={};reads={};writes=0;readFailure=0
            function makeOwner(profile)
                return {PlayerComponent={ProfileCode=profile},GetComponent=function()
                    error('archive read unexpectedly accessed an aggregate') end}
            end
            owner=makeOwner('manual-owner')
            _DataStorageService={GetUserDataStorage=function(_,profile)
                return {
                    SetAndWait=function(_,key,raw)
                        records[profile]=records[profile] or {}
                        records[profile][key]=raw;writes=writes+1;return 0
                    end,
                    GetAndWait=function(_,key)
                        table.insert(reads,{profile=profile,key=key})
                        if readFailure~=0 then return readFailure,nil end
                        local raw=(records[profile] or {})[key]
                        if raw==nil then return 1000002,nil end
                        return 0,raw
                    end}
            end}
            function makeRun(id,dungeon)
                local version=_ExplorationRunVersionLogic
                local manual={nodeLayoutVersion=version.NodeLayoutVersion,
                    nodeLayoutAlgorithmVersion=version.NodeLayoutAlgorithmVersion,
                    graph={graphId='fixture-graph',nodeOrder={'START','ENCOUNTER'},startOrder={'START'},
                        adjacency={START={'ENCOUNTER'},ENCOUNTER={'START'}}},
                    frozenNodeLayout={START={nodeType='START'},
                        ENCOUNTER={nodeType='MONSTER',encounterId='E1'}},
                    frozenEncounterLayout={E1={encounterId='E1',handlerKind='MONSTER'}},
                    environment={schemaVersion=1},parties={P1={partyId='P1',nodeId='START'}},
                    partyOrder={'P1'},playerPartyId='P1',decisionTrace={{command='WAIT',partyId='P1'}}}
                manual.layoutFingerprint=_DungeonExplorationRulesSupportLogic:BuildNodeLayoutFingerprint(
                    manual.graph,manual.frozenNodeLayout,manual)
                return {runId=id,seed=7,dungeonId=dungeon,runRulesVersion=version.RunRulesVersion,manual=manual}
            end
            function saveRun(entity,id,dungeon)
                local result=_ExplorationSettlementServiceLogic:SaveManualReplayArchive(entity,makeRun(id,dungeon))
                assert(result.ok and result.storageKey=='manual-replay:'..id,result.code)
                return result.storageKey
            end
            function readWithoutWrites(entity,id)
                local before=copy(records);local count=writes
                local result=_ExplorationSettlementServiceLogic:LoadManualReplay(entity,id)
                assert(writes==count,'archive read wrote data')
                for profile,rows in pairs(before) do
                    for key,raw in pairs(rows) do assert(records[profile][key]==raw,'stored bytes changed') end
                end
                for profile,rows in pairs(records) do
                    for key,raw in pairs(rows) do assert(before[profile][key]==raw,'unexpected record added') end
                end
                return result
            end
            function assertFailure(result,code)
                assert(result.ok==false and result.code==code,
                    'expected '..code..', got ok='..tostring(result.ok)..' code='..tostring(result.code))
                assert(result.replay==nil and result.payloadJson==nil,'failed read exposed a replay')
            end
        ''')

    def test_matching_archive_roundtrip_preserves_owner_partition_and_bytes(self):
        self.lua.execute('''
            local other=makeOwner('other-owner')
	            saveRun(owner,'run-a','DUNGEON_A');saveRun(other,'run-a','DUNGEON_OTHER')
	            assert(_HttpService:JSONDecode(records['manual-owner']['manual-replay:run-a']).storageCodec==nil,
	                'small manual replay should stay plain')
            for _,entity in ipairs({owner,other}) do
                local result=readWithoutWrites(entity,'run-a')
                assert(result.ok and result.replay.runId=='run-a')
                local expected=entity==owner and 'DUNGEON_A' or 'DUNGEON_OTHER'
                assert(result.replay.dungeonId==expected)
                local payload=_HttpService:JSONDecode(result.payloadJson)
                assert(payload.schemaVersion==1 and payload.replay.runId=='run-a')
                assert(payload.replay.dungeonId==expected)
                assert(_ExplorationSettlementServiceLogic:ValidateManualReplayArchive(payload.replay).ok)
                assert(reads[#reads].profile==entity.PlayerComponent.ProfileCode)
                assert(reads[#reads].key=='manual-replay:run-a')
            end
	        ''')

    def test_large_archive_keeps_smaller_packed8191_and_corruption_fails_closed(self):
        self.lua.execute('''
            local run=makeRun('run-large','DUNGEON_A')
            run.manual.decisionTrace={}
            for index=1,100 do
                table.insert(run.manual.decisionTrace,{command='MOVE',partyId='P1',
                    fromNodeId='NODE_'..tostring(index%17),toNodeId='NODE_'..tostring((index+1)%17),
                    turn=index,result='OK'})
            end
            local archive={schemaVersion=1,replayKind='MANUAL',runId=run.runId,seed=run.seed,
                dungeonId=run.dungeonId,dungeonTheme=run.dungeonTheme,dungeonGrade=run.dungeonGrade,
                runRulesVersion=run.runRulesVersion,nodeLayoutVersion=run.manual.nodeLayoutVersion,
                nodeLayoutAlgorithmVersion=run.manual.nodeLayoutAlgorithmVersion,
                layoutFingerprint=run.manual.layoutFingerprint,graph=run.manual.graph,
                frozenNodeLayout=run.manual.frozenNodeLayout,frozenEncounterLayout=run.manual.frozenEncounterLayout,
                environment=run.manual.environment,parties=run.manual.parties,partyOrder=run.manual.partyOrder,
                playerPartyId=run.manual.playerPartyId,decisionTrace=run.manual.decisionTrace}
            local raw=_HttpService:JSONEncode(_MasterDataValueLogic:CopyJsonSafe(archive))
            local saved=_ExplorationSettlementServiceLogic:SaveManualReplayArchive(owner,run)
            assert(saved.ok,saved.code)
            local storedRaw=records['manual-owner'][saved.storageKey]
            local stored=_HttpService:JSONDecode(storedRaw)
            assert(stored.storageCodec=='MANUAL_REPLAY_PACKED_8191_1',tostring(stored.storageCodec))
            assert(math.ceil(#storedRaw/4000)<math.ceil(#raw/4000),'packed replay did not lower credit tier')
            -- Near-identical short rows fit the Packed8191 window, so dictionaries would only add bytes here.
            local shaped=_PersistenceRecordShapeCodecLogic:EncodePackedRecord(raw)
            assert(shaped.ok and #shaped.value>=#storedRaw,'smaller shapes candidate was ignored')
            local loaded=readWithoutWrites(owner,'run-large')
            assert(loaded.ok and #loaded.replay.decisionTrace==100 and loaded.replay.runId=='run-large')
            stored.checksum=(stored.checksum+1)%4294967296
            records['manual-owner'][saved.storageKey]=_HttpService:JSONEncode(stored)
            assertFailure(readWithoutWrites(owner,'run-large'),'MANUAL_REPLAY_CODEC_CHECKSUM')
        ''')

    def test_long_repeated_ids_use_lossless_packed_shapes_and_tampering_fails_closed(self):
        self.lua.execute('''
            local function hex(n)
                local s,x='',n*2654435761%4294967296
                for _=1,32 do x=(x*1103515245+12345)%2147483648;s=s..string.format('%x',x%16) end
                return s
            end
            local ids={} for i=1,50 do ids[i]=hex(i) end
            local run=makeRun('run-shapes','DUNGEON_A')
            local snapshots={}
            for i=1,60 do
                table.insert(snapshots,{characterId=ids[(i*7)%50+1],hp=i,maxHp=100,attack=i*3,
                    role='FRONT_LINE_GUARDIAN',status='HEALTHY'})
            end
            run.manual.parties.P1.snapshots=snapshots
            run.manual.decisionTrace={}
            for i=1,150 do
                table.insert(run.manual.decisionTrace,{command='MOVE',partyId='P1',
                    characterId=ids[(i*13)%50+1],turn=i,result='OK'})
            end
            local saved=_ExplorationSettlementServiceLogic:SaveManualReplayArchive(owner,run)
            assert(saved.ok,saved.code)
            local storedRaw=records['manual-owner'][saved.storageKey]
            local stored=_HttpService:JSONDecode(storedRaw)
            assert(stored.storageCodec=='EXPLORATION_RECORD_PACKED_8191_1',tostring(stored.storageCodec))
            local loaded=readWithoutWrites(owner,'run-shapes')
            assert(loaded.ok,loaded.code)
            local raw=_HttpService:JSONEncode(loaded.replay)
            local legacy=_PersistenceTextKeyCodecLogic:TryEncodePacked8191(raw,'MANUAL_REPLAY_PACKED_8191_1')
            assert(legacy.ok and legacy.selected and math.ceil(#storedRaw/4000)<math.ceil(#legacy.value/4000),
                'shapes did not lower the credit tier below plain Packed8191')
            assert(#loaded.replay.parties.P1.snapshots==60 and #loaded.replay.decisionTrace==150)
            assert(loaded.replay.decisionTrace[150].characterId==ids[(150*13)%50+1])
            assert(_ExplorationCheckpointCodecLogic:SameTableValue(loaded.replay,
                _HttpService:JSONDecode(_HttpService:JSONEncode(_MasterDataValueLogic:CopyJsonSafe(loaded.replay)))))
            local relabeled=_MasterDataValueLogic:CopyValue(stored)
            relabeled.storageCodec='MANUAL_REPLAY_PACKED_8191_1'
            records['manual-owner'][saved.storageKey]=_HttpService:JSONEncode(relabeled)
            assert(readWithoutWrites(owner,'run-shapes').ok==false,'codec relabel was accepted')
            relabeled.storageCodec='MANUAL_REPLAY_PACKED_8191_9'
            records['manual-owner'][saved.storageKey]=_HttpService:JSONEncode(relabeled)
            assertFailure(readWithoutWrites(owner,'run-shapes'),'MANUAL_REPLAY_CODEC_UNKNOWN_CODEC')
            stored.checksum=(stored.checksum+1)%4294967296
            records['manual-owner'][saved.storageKey]=_HttpService:JSONEncode(stored)
            assertFailure(readWithoutWrites(owner,'run-shapes'),'MANUAL_REPLAY_CODEC_CHECKSUM')
        ''')

    def test_legacy_plain_packed_archive_still_loads(self):
        self.lua.execute('''
            local run=makeRun('run-legacy','DUNGEON_A')
            run.manual.decisionTrace={}
            for index=1,100 do
                table.insert(run.manual.decisionTrace,{command='MOVE',partyId='P1',turn=index,result='OK'})
            end
            local saved=_ExplorationSettlementServiceLogic:SaveManualReplayArchive(owner,run)
            assert(saved.ok,saved.code)
            local current=readWithoutWrites(owner,'run-legacy')
            assert(current.ok,current.code)
            local raw=_HttpService:JSONEncode(current.replay)
            local legacy=_PersistenceTextKeyCodecLogic:TryEncodePacked8191(raw,'MANUAL_REPLAY_PACKED_8191_1')
            assert(legacy.ok and legacy.selected)
            records['manual-owner'][saved.storageKey]=legacy.value
            local loaded=readWithoutWrites(owner,'run-legacy')
            assert(loaded.ok and loaded.replay.runId=='run-legacy' and #loaded.replay.decisionTrace==100)
            assert(_ExplorationCheckpointCodecLogic:SameTableValue(loaded.replay,current.replay))
        ''')

    def test_another_valid_run_under_requested_key_is_not_delivered(self):
        self.lua.execute('''
            local a=saveRun(owner,'run-a','DUNGEON_A')
            local b=saveRun(owner,'run-b','DUNGEON_B')
            records['manual-owner'][a]=records['manual-owner'][b]
            local stored=_HttpService:JSONDecode(records['manual-owner'][a])
            assert(stored.runId=='run-b' and _ExplorationSettlementServiceLogic:ValidateManualReplayArchive(stored).ok)
            assertFailure(readWithoutWrites(owner,'run-a'),'MANUAL_REPLAY_ID_MISMATCH')
            assert(reads[#reads].key==a)
            local matching=readWithoutWrites(owner,'run-b')
            assert(matching.ok and matching.replay.runId=='run-b' and matching.replay.dungeonId=='DUNGEON_B')
        ''')

    def test_existing_schema_and_fingerprint_failures_remain_closed(self):
        for field, value, expected in (
            ("runId", None, "MANUAL_REPLAY_SCHEMA_INVALID"),
            ("runId", "", "MANUAL_REPLAY_SCHEMA_INVALID"),
            ("replayKind", "AUTO", "MANUAL_REPLAY_SCHEMA_INVALID"),
            ("layoutFingerprint", "wrong-layout", "MANUAL_REPLAY_FINGERPRINT_MISMATCH"),
        ):
            with self.subTest(field=field, value=value):
                self.lua.globals().badField = field
                self.lua.globals().badValue = value
                self.lua.globals().expectedCode = expected
                self.lua.execute('''
                    local key=saveRun(owner,'run-a','DUNGEON_A')
                    local value=_HttpService:JSONDecode(records['manual-owner'][key])
                    value[badField]=badValue
                    records['manual-owner'][key]=_HttpService:JSONEncode(value)
                    assertFailure(readWithoutWrites(owner,'run-a'),expectedCode)
                ''')

    def test_inherited_auto_id_roundtrips_through_the_handoff_run_wrapper(self):
        for squad_id in ("S01", "squad-league"):
            with self.subTest(squad_id=squad_id):
                self.setUp()
                self.lua.globals().squadId = squad_id
                self.lua.execute('''
                    -- PendingJobSupportLogic creates auto:<guid>; TakeOver preserves
                    -- that identity through the actual BuildRun method below.
                    local id='auto:'.._UtilLogic:NewGuid()
                    local manual=makeRun(id,'DUNGEON_A').manual
                    _HeadlessCombatLogic={SimRuleVersion='fixture'}
                    _ManualExplorationLogic={BalanceVersion='fixture',ContentVersion='fixture'}
                    local inherited=_LiveAutoExplorationApplicationLogic:BuildRun(owner,
                        {jobId=id,seed=7,dungeonId='DUNGEON_A',snapshot={squadId=squadId,memberIds={'C1'}}},
                        {run=manual},8)
                    assert(inherited.runId==id and inherited.settlementId=='claim:'..id)
                    local saved=_ExplorationSettlementServiceLogic:SaveManualReplayArchive(owner,inherited)
                    assert(saved.ok and saved.storageKey=='manual-replay:'..id)
                    local loaded=readWithoutWrites(owner,id)
                    assert(loaded.ok and loaded.replay.runId==id,
                        'saved takeover replay was rejected: '..tostring(loaded.code))
                    assert(reads[#reads].key==saved.storageKey)
                ''')

    def test_invalid_request_ids_do_not_access_storage(self):
        for value in (None, "", "other:run", "auto:", "auto:run:extra", "auto:auto:run"):
            with self.subTest(run_id=value):
                self.lua.globals().requestRunId = value
                self.lua.execute('''
                    assertFailure(readWithoutWrites(owner,requestRunId),'MANUAL_REPLAY_ID_INVALID')
                    assert(#reads==0 and writes==0 and next(records)==nil)
                ''')

    def test_missing_or_failed_read_does_not_publish_or_rewrite(self):
        self.lua.execute('''
            assertFailure(readWithoutWrites(owner,'missing'),'MANUAL_REPLAY_LOAD_FAILED')
            saveRun(owner,'run-a','DUNGEON_A');readFailure=1000006
            assertFailure(readWithoutWrites(owner,'run-a'),'MANUAL_REPLAY_LOAD_FAILED')
            readFailure=0
            assert(readWithoutWrites(owner,'run-a').ok)
        ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
