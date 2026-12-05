"""Execute the changed mLua method bodies in Lua with deterministic service fakes.

Requires lupa (pip install lupa), or --lua-deps PATH to an isolated installation.
This checks behavior and failure handling; it does not replace Maker compilation/play.
"""
import argparse
import csv
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser()
parser.add_argument("--lua-deps")
args, remaining = parser.parse_known_args()
if args.lua_deps:
    sys.path.insert(0, args.lua_deps)
from lupa.lua53 import LuaRuntime, lua_type
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import lower_continue


class Harness:
    def __init__(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.decode_count = 0
        self.lua.globals().encode_json = self.encode
        self.lua.globals().decode_json = self.decode
        self.lua.execute("""
            logs = {}
            function log(s) table.insert(logs, s) end
            log_error, log_warning = log, log
            function isvalid(v) return v ~= nil end
            published = false
            Environment = {IsPublishedPlay = function() return published end}
            _HttpService = {
                JSONEncode = function(_, v) return encode_json(v) end,
                JSONDecode = function(_, s) return decode_json(s) end
            }
            _ChampionsLeagueCatalogLogic = {GetRuleInteger = function() return 128 end}
        """)
        self.load("DiagnosticLogLogic")
        self.lua.globals()._DiagnosticLogLogic._T = self.lua.table()
        self.load("MasterDataValueLogic")
        self.load("DeterministicRandomLogic")
        self.load("CoreSchemaLogic")
        self.load("OperationsPolicyCatalogLogic")
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/OperationsPolicyData.csv").open(encoding="utf-8-sig", newline="") as f:
            rules = {row["ruleId"]: float(row["value"]) for row in csv.DictReader(f)}
        self.lua.globals()._OperationsPolicyCatalogLogic.Rules = self.table(rules)
        self.lua.globals()._OperationsPolicyCatalogLogic.EnsureLoaded(
            self.lua.globals()._OperationsPolicyCatalogLogic)
        self.lua.execute("""
            guidSequence=0
            _UtilLogic={ElapsedSeconds=0,NewGuid=function()
                guidSequence=guidSequence+1
                return string.format('00000000-0000-4000-8000-%012d',guidSequence)
            end}
        """)

    def table(self, value):
        if isinstance(value, dict):
            return self.lua.table_from({k: self.table(v) for k, v in value.items()})
        if isinstance(value, list):
            return self.lua.table_from([self.table(v) for v in value])
        return value

    def plain(self, value):
        if lua_type(value) != "table":
            return value
        keys = list(value.keys())
        if keys and all(isinstance(k, (int, float)) for k in keys) and set(keys) == set(range(1, len(keys) + 1)):
            return [self.plain(value[i]) for i in range(1, len(keys) + 1)]
        return {str(k): self.plain(value[k]) for k in keys}

    def encode(self, value):
        return json.dumps(self.plain(value), ensure_ascii=False, separators=(",", ":"))

    def decode(self, raw):
        self.decode_count += 1
        return self.table(json.loads(raw))

    @staticmethod
    def _property_initializer(lines, start, rhs):
        """Collect one authored property initializer, including balanced multiline tables."""
        pieces = [rhs]
        depth = 0
        quote = None
        escaped = False

        def scan(text):
            nonlocal depth, quote, escaped
            i = 0
            while i < len(text):
                ch = text[i]
                if quote is not None:
                    if escaped:
                        escaped = False
                    elif ch == "\\":
                        escaped = True
                    elif ch == quote:
                        quote = None
                    i += 1
                    continue
                if ch in {'"', "'"}:
                    quote = ch
                elif ch == "-" and i + 1 < len(text) and text[i + 1] == "-":
                    break
                elif ch in "{[(":
                    depth += 1
                elif ch in "}])":
                    depth -= 1
                    if depth < 0:
                        raise AssertionError(f"unbalanced property initializer near line {start + 1}")
                i += 1

        scan(rhs)
        end = start
        while depth > 0:
            end += 1
            if end >= len(lines):
                raise AssertionError(f"unterminated property initializer near line {start + 1}")
            pieces.append(lines[end].strip())
            scan(lines[end])
        if quote is not None:
            raise AssertionError(f"unterminated property string near line {start + 1}")
        return "\n".join(pieces), end

    def load(self, name, only=None):
        existing = self.lua.globals()["_" + name]
        if existing is not None:
            return existing
        path = next((ROOT / "RootDesk/MyDesk").rglob(name + ".mlua"))
        source = path.read_text(encoding="utf-8-sig")
        lines = source.splitlines()
        # MSW supplies each script's transient table even without an authored property.
        chunks = [f"_{name} = {{_T={{}}}}"]
        p = 0
        while p < len(lines):
            prop = re.match(r"\s*property\s+\S+\s+(\w+)\s*=\s*(.*)", lines[p])
            if prop:
                initializer, p = self._property_initializer(lines, p, prop[2])
                chunks.append(f"_{name}.{prop[1]} = {initializer}")
            p += 1
        i = 0
        while i < len(lines):
            head = re.match(r"^(\s*)(?:method\s+\w+\s+|handler\s+)(\w+)\s*\(", lines[i])
            if not head:
                i += 1
                continue
            declaration = lines[i]
            while ")" not in declaration:
                i += 1
                declaration += lines[i]
            params = declaration[declaration.index("(") + 1:declaration.index(")")]
            names = [p.strip().split()[-1] for p in params.split(",") if p.strip()]
            body = []
            i += 1
            while i < len(lines) and lines[i].rstrip() != head[1] + "end":
                body.append(lines[i])
                i += 1
            if only is None or head[2] in only:
                # Only compound arithmetic on simple locals/fields is used in these methods.
                text = "\n".join(body)
                text = re.sub(r"\b([\w.]+(?:\[[^\]\n]+\])?)\s*([+\-])=", lambda m: f"{m[1]} = {m[1]} {m[2]}", text)
                # mLua `continue` (e.g. DiagnosticLogLogic since 9451f674c) -> scoped goto, valid in Lua 5.3.
                text = lower_continue(text)
                chunks.append(f"function _{name}:{head[2]}({','.join(names)})\n{text}\nend")
            i += 1
        self.lua.execute("\n".join(chunks), name=str(path))
        return self.lua.globals()["_" + name]

    def storage(self):
        self.load("ChampionsReplayArchiveStorageLogic")
        self.lua.execute("""
            local s = _ChampionsReplayArchiveStorageLogic
            s.EnsureArchivePolicy = function() return true end
            s.ArchiveChunkBytes, s.ArchiveStorageName = 32768, 'season'
            s.MakerReplayValues = {}
            kv, transactions, sets, batchReads, rootReads = {}, 0, 0, 0, 0
            failTransaction, omitReceipt, failPage = false, false, false
            native = {}
            function native:GetAndWait(key)
                rootReads = rootReads + 1
                if kv[key] == nil then return 1000002, nil end
                local value = kv[key]
                if onStorageGet ~= nil then local fn=onStorageGet; onStorageGet=nil; fn() end
                return 0, value
            end
            function native:SetAndWait(key, value)
                sets = sets + 1; kv[key] = value; return 0
            end
            function native:TransactSetAndWait(values)
                transactions = transactions + 1
                if failTransaction then return 1000006, {} end
                local keys = {}
                for key, value in pairs(values) do kv[key] = value; table.insert(keys, key) end
                if omitReceipt then table.remove(keys) end
                return 0, keys
            end
            function native:BatchGetAndWait(keys)
                batchReads = batchReads + 1
                local items = {}
                for _, key in ipairs(keys) do
                    if kv[key] ~= nil then table.insert(items, {KeyInfo={Key=key}, Value=kv[key]}) end
                end
                local pages = {at=1, IsLastPage=#items <= 2}
                function pages:GetCurrentPageDatas()
                    local result = {}
                    for i=self.at, math.min(self.at+1, #items) do table.insert(result, items[i]) end
                    return result
                end
                function pages:LoadNextPageAndWait() return failPage and 1000004 or 0 end
                function pages:MoveToNextPageAndWait()
                    self.at = self.at + 2; self.IsLastPage = self.at + 1 >= #items
                end
                return 0, pages
            end
            function native:BatchDeleteAndWait(keys)
                for _, key in ipairs(keys) do kv[key] = nil end
                return 0, keys
            end
            _DataStorageService = {GetGlobalDataStorage=function() return native end}
        """)
        return self.lua.globals()._ChampionsReplayArchiveStorageLogic


def replay_fixture():
    cues = [{"type": "DAMAGE", "tick": i, "unitId": "party-1-member-2",
             "targetId": "monster-3", "damage": 12, "hpRemaining": 2000-i,
             "critical": False, "skillId": "monster-basic-attack"} for i in range(1800)]
    return {"schemaVersion": 1, "dungeonName": "검증 던전 🗡️", "memberIds": ["A", "B"],
            "battleReplays": [{"turn": 1, "partyId": "P01", "replay": {"cues": cues, "winner": "PARTY"}}],
            "parties": {"P01": {"partyId": "P01", "hpPercent": 100}},
            "graph": {"@1": {"x": 0, "note": "quotes \" / slash \\"}, "1": {"x": -1}}}


class OptimizationTests(unittest.TestCase):
    def test_actual_combat_injury_risk_retirement_and_duplicate(self):
        h = Harness()
        for name in ["FixedPointMathLogic", "ExplorationPartyHpDomainLogic", "ExplorationCombatDefeatDomainLogic"]:
            h.load(name)
        # 497ed87bc: injury heal caps read the authored exploration rule catalog.
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/ExplorationNumericRuleData.csv").open(encoding="utf-8-sig", newline="") as f:
            exploration_rules = {row["ruleId"]: int(float(row["value"])) for row in csv.DictReader(f)}
        h.lua.globals().explorationRules = h.table(exploration_rules)
        h.lua.execute('''
            _ExplorationRuleCatalogLogic={GetInteger=function(_,key)
                return assert(explorationRules[key],"missing exploration rule "..tostring(key)) end}
        ''')
        h.lua.execute('''
            _AsyncSnapshotLogic=_MasterDataValueLogic
            _AutoExplorationPathfindingLogic={ChooseVacantRetreatNeighbor=function() return {nodeId="B"} end,
                ChooseBossRetreatNode=function() return {nodeId="B"} end}
            _AutoExplorationPartyIdentityLogic={TreatAsPlayerParty=function() return true end}
            _ManualExplorationPartyDomainLogic={ApplyForcedRoutExit=function() return {ok=true} end,
                AfterPartyRelocated=function(_,run,party,node) party.nodeId=node end}
            -- 8fbf4c3ed: a rout drops the bag and worn gear on the node; this run predates node loot (drops nothing).
            _NodeLootDomainLogic={DropRoutedBag=function() return {ok=true,code="OK"} end}
            _DungeonEquipmentDomainLogic=_DungeonEquipmentDomainLogic or {}
            _DungeonEquipmentDomainLogic.DropWorn=function() return {ok=true,code="OK"} end
            local policy={schemaVersion=2,algorithm="player-combat-injury-v2",bpFull=10000,
                hpFloorBp=3000,retainedRewardBp=3000,vitBaseline=10,vitPointResistBp=200,
                vitResistCapBp=4000,luckBaseline=10,luckPointResistBp=100,luckResistCapBp=2000,
                totalResistCapBp=6000,baseRiskBp={MONSTER_DEFEAT=2500,RIVAL_DEFEAT=2500,BOSS_FAILURE=5000}}
            local run={combatDefeatPolicy=policy,seed=1}
            local party={partyId="P",nodeId="A",snapshots={{characterId="a",stats={vit=10,luck=10}}},memberHpBp={a=0}}
            local d=_ExplorationCombatDefeatDomainLogic
            _DeterministicRandomLogic.HashV1=function() return 0 end
            for _,case in ipairs({{10,10,0,2500},{15,15,0,2125},{30,30,5000,1000}}) do
                party.snapshots[1].stats={vit=case[1],luck=case[2]}; party.snapshots[1].injuryResistBp=case[3]
                local built=d:BuildRegularCombatDefeatPlan(run,party,"risk","MONSTER","MONSTER_DEFEAT",nil)
                assert(built.ok and built.plan.riskRows[1].finalRiskBp==case[4])
                local boss=d:BuildRegularCombatDefeatPlan(run,party,"boss","BOSS","BOSS_FAILURE",nil)
                assert(boss.plan.riskRows[1].finalRiskBp==case[4]*2)
            end
            local first=d:ApplyRegularCombatDefeat(run,party,"one","MONSTER","MONSTER_DEFEAT",nil)
            assert(first.ok and not first.outcome.routed and party.snapshots[1].injurySeverity=="LIGHT")
            assert(party.memberHpBp.a==3000)
            local duplicate=d:ApplyRegularCombatDefeat(run,party,"one","MONSTER","MONSTER_DEFEAT",nil)
            assert(duplicate.ok and duplicate.duplicate and not duplicate.outcome.routed)
            local second=d:ApplyRegularCombatDefeat(run,party,"two","MONSTER","MONSTER_DEFEAT",nil)
            assert(second.ok and second.outcome.routed)
            party.snapshots[1].injurySeverity="HEAVY"
            assert(d:BuildRegularCombatDefeatPlan(run,party,"heavy","MONSTER","MONSTER_DEFEAT",nil).plan.routed)
        ''')

    def test_actual_rival_plunder_capacity_and_rounding(self):
        h = Harness()
        h.load("ManualExplorationRivalPlunderPolicyLogic", {"BuildRivalPlunderPlan"})
        h.lua.execute('''
            local p=_ManualExplorationRivalPlunderPolicyLogic
            p.ValidateRivalPlunderPolicy=function(_,policy) return {ok=true,policy=policy} end
            _ManualRewardSummaryDomainLogic={GetOrderedResourceIds=function() return {"ORE"} end,
                CreateRecoveredResources=function() return {ORE=0} end}
            _TreasureChestDomainLogic={HasKey=function() return false end}
            local run={seed=1,rivalPlunderPolicy={schemaVersion=1,bpFull=10000,supplyBp=10000,itemBp=5000}}
            local winner={partyId="W",supply=95,maxSupply=100}
            local loser={partyId="L",supply=100,recoveredResources={ORE=25}}
            local result=p:BuildRivalPlunderPlan(run,winner,loser,"battle")
            assert(result.ok and result.plan.supplyAmount==5 and result.plan.itemUnits==12 and result.plan.resources.ORE==12)
            assert(winner.supply==95 and loser.recoveredResources.ORE==25)
            loser.supply=0
            assert(p:BuildRivalPlunderPlan(run,winner,loser,"battle").plan.supplyAmount==0)
        ''')

    def test_personality_actual_selector_boundaries_and_detached_snapshot(self):
        h = Harness()
        h.load("PersonalityTagLogic")
        h.load("PersonalityCatalogLogic", {"CopyValue", "GetDefinition", "GetWeightedDefinitionSnapshot"})
        h.load("PersonalityPolicyLogic", {"SelectTag"})
        h.lua.execute('''
            local c = _PersonalityCatalogLogic
            c.EnsureLoaded = function() return true end
            c.WeightedDefinitions = {{tag="A",weight=2},{tag="B",weight=3}}
            c.DefinitionsByTag = {A=c.WeightedDefinitions[1], B=c.WeightedDefinitions[2]}
            c.TotalWeight = 5
            local p = _PersonalityPolicyLogic
            p.EnsureLoaded = function() return true end
            local rng = _DeterministicRandomLogic.LegacyFacilityRollV1
            for _, seed in ipairs({-100000,-1,0,1,100000}) do
                assert(p:SelectTag(seed) == p:SelectTag(seed))
            end
            _DeterministicRandomLogic.LegacyFacilityRollV1 = function(_, seed) return seed end
            assert(p:SelectTag(0)=="A" and p:SelectTag(1)=="A")
            assert(p:SelectTag(2)=="B" and p:SelectTag(4)=="B")
            local snapshot = c:GetWeightedDefinitionSnapshot()
            snapshot.definitions[1].weight=999; snapshot.totalWeight=999
            local definition = c:GetDefinition("A"); definition.tag="CHANGED"
            assert(c:GetWeightedDefinitionSnapshot().definitions[1].weight==2)
            assert(c:GetDefinition("A").tag=="A" and c.TotalWeight==5)
            c.TotalWeight=0; assert(p:SelectTag(0)=="")
        ''')

    def test_actual_manual_failure_clears_command_and_movement(self):
        h = Harness()
        h.load("ManualExplorationRequestViewPolicyLogic")
        h.lua.execute('''
            _ManualExplorationActivityPresenterLogic={FormatRequestError=function(_,code) return code end}
            local p=_ManualExplorationRequestViewPolicyLogic
            local state={requestPhase="COMMAND:WAIT",pendingMoveFrom="A",pendingMoveTo="B",pendingCommandResult={}}
            local plan=p:ProcessLoadOperationFailure("ManualCommand","REQUEST_FAILED",state,{})
            assert(p:GetPendingCommand(state.requestPhase)=="")
            assert(state.pendingMoveFrom=="" and state.pendingMoveTo=="")
            assert(state.pendingCommandResult==nil and plan.action=="RENDER")
        ''')

    def test_actual_auto_claim_rejects_incomplete_settlement(self):
        h = Harness()
        h.load("ExplorationSettlementApplicationLogic", {"ClaimAuto"})
        h.load("ExplorationSettlementServiceLogic", {"ClaimAuto"})
        h.load("PendingJobSupportLogic", {"SupportIsEphemeralAutoHeader"})
        h.lua.execute('''
            _PersistenceUnitOfWorkLogic={Begin=function() return {ok=true} end}
            _PersistenceDomainRegistryLogic={}
            DateTime={UtcNow={Elapsed=100}}
            local job={jobId="J",state="SETTLEMENT",result={status="BLOCKED_USER_CHOICE"}}
            local pending={RefreshAutoExploration=function() return {ok=true} end,
                CreateWorkingCopy=function() return {} end,GetAutoJobFromData=function() return job end}
            local owner={GetComponent=function(_,name)
                if name=="script.PendingJobComponent" then return pending end
                return {}
            end}
            local app=_ExplorationSettlementServiceLogic
            app.ClaimAutoFinalizeResponse=function(_,owner,unit,domains,data,result) return result end
            app.ClaimAutoSettleClaimableJob=function() error("must not grant blocked or duplicate job") end
            app.ApplyAutoCharacterMeta=function() end
            local facade=_ExplorationSettlementApplicationLogic
            local blocked=facade:ClaimAuto(owner,"S","J","ACTION")
            assert(not blocked.ok and blocked.code=="JOB_NOT_READY" and not blocked.mutated)
            job.result.status="COMPLETE"
            local duplicate=facade:ClaimAuto(owner,"S","J","ACTION")
            assert(duplicate.ok and duplicate.duplicate and not duplicate.mutated)
        ''')

    def test_unavailable_report_normalization_is_not_a_pass(self):
        h = Harness()
        h.load("TestingFixtureRunnerLogic", {"RunManualReportNormalizationFixture"})
        h.lua.execute('''
            _UserService={UserEntities={Values={}}}
            local result=_TestingFixtureRunnerLogic:RunManualReportNormalizationFixture()
            assert(result.cases==0 and result.skipped==1 and result.status=="NOT_RUN" and not result.ok)
            for _,message in ipairs(logs) do assert(not string.find(message,"NORMALIZATION_OK",1,true)) end
        ''')

    def test_actual_member_hp_distribution_and_migration(self):
        h = Harness()
        h.load("FixedPointMathLogic")
        h.load("ExplorationPartyHpDomainLogic")
        h.lua.execute('''
            local hp=_ExplorationPartyHpDomainLogic
            local distributed=hp:BuildEvenDistribution({"a","b","c"},10001)
            assert(distributed.ok and distributed.memberHpBp.a==3334 and distributed.memberHpBp.c==3333)
            assert(not hp:BuildEvenDistribution({"a","b"},20001).ok)
            local canonical=hp:ValidateCanonicalSnapshots({{characterId="a"},{characterId="b"},{characterId="c"}})
            local party={memberHpBp={a=1000},hpPercent=30}
            local migrated=hp:BuildMigratedMap(party,canonical,false)
            assert(migrated.ok and migrated.memberHpBp.a==1000 and migrated.memberHpBp.b==4000 and migrated.memberHpBp.c==4000)
            assert(party.memberHpBp.b==nil)
            party.memberHpBp.a=10000; party.hpPercent=1
            assert(not hp:BuildMigratedMap(party,canonical,false).ok)
            local fullParty={snapshots={{characterId="a"},{characterId="b"}},memberHpBp={a=9000,b=10000}}
            assert(hp:ApplyPartyHpDeltaBp(fullParty,2000).ok)
            assert(fullParty.memberHpBp.a==10000 and fullParty.memberHpBp.b==10000)
            fullParty.memberHpBp={a=1000,b=5000}
            assert(hp:ApplyPartyHpDeltaBp(fullParty,2000).ok)
            assert(fullParty.memberHpBp.a==3000 and fullParty.memberHpBp.b==7000)
        ''')
        h.load("ManualExplorationPartyDomainLogic", {"ApplyRecoveryAttenuation"})
        h.lua.execute('''
            _ExplorationRuleCatalogLogic={GetInteger=function(_,key)
                return ({MANUAL_BP_FULL=10000,MANUAL_PERCENT_FULL=100,MANUAL_WEEKLY_REST_HEALING_PERCENT=50})[key]
            end}
            assert(_ManualExplorationPartyDomainLogic:ApplyRecoveryAttenuation(
                {environment={weeklyMutation={restHealingReduced=true}}},{exhaustionPenalty={healingBp=5000}},3000)==750)
        ''')

    def test_diagnostic_channels_are_opt_in_bounded_and_release_disabled(self):
        h = Harness()
        diag = h.load("DiagnosticLogLogic")
        self.assertFalse(diag.ShouldLogServer(diag, "APPEARANCE"))
        diag.ConfigureServer(diag, "APPEARANCE|SKILL")
        self.assertFalse(diag.ShouldLogClient(diag, "APPEARANCE"))
        self.assertFalse(diag.ShouldLogServer(diag, "GRAPH"))
        diag.PolicyRules.DIAGNOSTIC_CHANNEL_BUDGET = 2
        self.assertTrue(diag.ShouldLogServer(diag, "SKILL"))
        self.assertTrue(diag.ShouldLogServer(diag, "SKILL"))
        self.assertFalse(diag.ShouldLogServer(diag, "SKILL"))
        diag.ConfigureServer(diag, "SKILL")
        self.assertTrue(diag.ShouldLogServer(diag, "SKILL"))
        h.lua.globals().published = True
        self.assertFalse(diag.ShouldLogServer(diag, "SKILL"))

    def test_archive_checksum_matches_legacy_and_bounds_byte_calls(self):
        h = Harness()
        storage = h.storage()
        h.lua.execute('''
            local s = _ChampionsReplayArchiveStorageLogic
            local samples = {"", "a", "ab", "abc", string.char(0, 1, 127, 128, 255)}
            for _, size in ipairs({191, 192, 193, 4097, 32769}) do
                table.insert(samples, string.rep("x", size))
            end
            table.insert(samples, string.rep("한글🗡️", 1000))
            local rawByte = string.byte
            for _, sample in ipairs(samples) do
                local expected = _DeterministicRandomLogic:HashV1(7919, sample)
                local calls = 0
                string.byte = function(...)
                    calls = calls + 1
                    return rawByte(...)
                end
                local actual = s:ComputeArchiveChecksum(sample)
                string.byte = rawByte
                assert(actual == expected, "legacy checksum changed")
                assert(calls == math.floor(#sample / 3) + (#sample % 3), "byte calls not grouped")
            end
        ''')

    def setUp(self):
        self.h = Harness()

    def test_envelope_decode_once_and_subscriber_isolation(self):
        h = self.h
        h.load("UIPresentationBridgeSupportLogic")
        bus = h.load("UIPresentationEventBusLogic")
        raw = json.dumps({"ok": True, "payloadJson": "x" * 300000,
                          "requestContext": {"owner": "A"}, "clientActionId": "action-7"})
        for _ in range(14):
            envelope = bus.DecodePresentationEnvelope(bus, "REQUEST_RESULT", "Load", raw, "REQUEST_RESULT")
            self.assertEqual(envelope.requestContext.owner, "A")
            envelope.requestContext.owner = "mutated"
        self.assertEqual(h.decode_count, 1)
        self.assertIsNone(bus.DecodePresentationEnvelope(bus, "NAVIGATION", "Load", raw, "REQUEST_RESULT"))
        self.assertEqual(h.decode_count, 1)
        # An interleaved response may evict the one-entry cache; it cannot corrupt the previous response.
        bus.DecodePresentationEnvelope(bus, "REQUEST_RESULT", "Buy", '{"ok":false}', "REQUEST_RESULT")
        again = bus.DecodePresentationEnvelope(bus, "REQUEST_RESULT", "Load", raw, "REQUEST_RESULT")
        self.assertEqual(again.clientActionId, "action-7")
        for _ in range(3):
            self.assertIsNone(bus.DecodePresentationEnvelope(bus, "REQUEST_RESULT", "Load", "broken", "REQUEST_RESULT"))
        self.assertEqual(h.decode_count, 4)
        bridge = h.lua.globals()._UIPresentationBridgeSupportLogic
        bridge._T.snapshotJson = "cached snapshot"
        bridge._T.snapshotObject = h.table({"version": 1})
        bus.OnEndPlay(bus)
        self.assertFalse(bus.HasCachedRequest)
        self.assertEqual(bus.CachedRequestJson, "")
        self.assertIsNone(bridge._T.snapshotJson)
        self.assertIsNone(bridge._T.snapshotObject)

    def test_archive_codec_round_trip_and_byte_cache(self):
        h = self.h
        archive = h.load("ChampionsReplayArchiveStorageLogic")
        replay = h.table(replay_fixture())
        packed = archive.EncodeArchive(archive, replay)
        encoded = h.encode(packed)
        restored = archive.DecodeArchive(archive, h.decode(encoded))
        self.assertEqual(h.plain(restored), replay_fixture())
        ratio = len(encoded.encode()) / len(h.encode(replay).encode())
        self.assertLess(ratio, 0.95)
        print(f"representative archive: plain={len(h.encode(replay).encode())} compact={len(encoded.encode())} bytes")
        packed.storageCodec = "UNKNOWN"
        self.assertIsNone(archive.DecodeArchive(archive, packed))
        packed = archive.EncodeArchive(archive, replay)
        packed.payload["@999999"] = True
        self.assertIsNone(archive.DecodeArchive(archive, packed))
        archive.ReplayCacheByteLimit = len(encoded.encode()) + 10
        archive.PutEncodedReplay(archive, "first", encoded)
        archive.PutEncodedReplay(archive, "second", encoded)
        self.assertIsNone(archive.ReplayCache["first"])
        self.assertEqual(archive.ReplayCacheBytes, len(encoded.encode()))
        archive.PutEncodedReplay(archive, "second", "{}")
        self.assertEqual(archive.ReplayCacheBytes, 2)
        archive.OnEndPlay(archive)
        self.assertEqual(archive.ReplayCacheBytes, 0)

    def test_large_archive_atomic_round_trip_and_old_format(self):
        h = self.h
        storage = h.storage()
        archive = h.load("ChampionsReplayArchiveStorageLogic")
        h.lua.globals().published = True
        replay = h.table(replay_fixture())
        result = archive.SaveReplay(archive, "TEST:R1", replay)
        self.assertTrue(result.ok)
        self.assertEqual(h.lua.globals().transactions, 1)
        self.assertEqual(h.lua.globals().sets, 0)
        self.assertTrue(all(len(v.encode()) <= 32768 for v in h.lua.globals().kv.values()))
        archive.OnEndPlay(archive)  # Force the durable path, including all BatchGet pages.
        loaded = archive.LoadReplay(archive, "TEST:R1")
        self.assertEqual(h.plain(loaded), replay_fixture())
        loaded.parties.P01.hpPercent = 0
        self.assertEqual(archive.LoadReplay(archive, "TEST:R1").parties.P01.hpPercent, 100)
        old = '{"schemaVersion":1,"dungeonId":"legacy"}'
        h.lua.globals().kv[storage.ChampionshipReplayStorageKey(storage, "old")] = old
        self.assertEqual(archive.LoadReplay(archive, "old").dungeonId, "legacy")
        compatibility = h.load("SharedEndgameStorageLogic")
        compatibility_result = compatibility.LoadChampionshipReplay(compatibility, "TEST:R1")
        self.assertEqual(h.plain(compatibility_result.replay), replay_fixture())
        self.assertIsNone(compatibility_result.encodedReplay)
        self.assertTrue(storage.DeleteChampionshipReplay(storage, "TEST:R1").ok)
        self.assertFalse(any("TEST:R1" in key for key in h.lua.globals().kv.keys()))
        self.assertIsNone(archive.LoadReplay(archive, "TEST:R1"))
        self.assertTrue(storage.DeleteChampionshipReplay(storage, "TEST:R1").ok)

    def test_archive_overwrite_delete_and_inflight_cache_invalidation(self):
        for published in (False, True):
            with self.subTest(published=published):
                h = Harness()
                archive = h.storage()
                h.lua.globals().published = published
                self.assertTrue(archive.SaveReplay(archive, "replace", h.table(replay_fixture())).ok)
                self.assertTrue(archive.SaveChampionshipReplay(archive, "replace", h.table({"value": False})).ok)
                self.assertIs(archive.LoadReplay(archive, "replace").value, False)
                if published:
                    for index in range(1, archive.ReplayChunkCountMax + 1):
                        part = archive.ChampionshipReplayChunkKey(archive, "replace", index)
                        self.assertEqual(h.lua.globals().kv[part], "")
                self.assertTrue(archive.DeleteChampionshipReplay(archive, "replace").ok)
                self.assertIsNone(archive.LoadReplay(archive, "replace"))
                self.assertEqual(archive.ReplayCacheBytes, 0)
                # A legacy single-key archive may fit even when its hypothetical part keys do not.
                cache_key = "x" * (100 - len(archive.ChampionshipReplayStorageKey(archive, "")))
                self.assertTrue(archive.SaveReplay(archive, cache_key, h.table({"value": 1})).ok)
                self.assertTrue(archive.DeleteChampionshipReplay(archive, cache_key).ok)

        h = self.h
        archive = h.storage()
        h.lua.globals().published = True
        archive.SaveReplay(archive, "race", h.table({"value": "before"}))
        archive.OnEndPlay(archive)
        h.lua.execute("""
            onStorageGet=function() _ChampionsReplayArchiveStorageLogic:DeleteChampionshipReplay('race') end
        """)
        self.assertEqual(archive.LoadReplay(archive, "race").value, "before")
        self.assertIsNone(archive.ReplayCache["race"])
        self.assertIsNone(archive.LoadReplay(archive, "race"))

    def test_storage_failures_never_become_durable_success(self):
        h = self.h
        storage = h.storage()
        archive = h.load("ChampionsReplayArchiveStorageLogic")
        h.lua.globals().published = True
        h.lua.globals().failTransaction = True
        failed = archive.SaveReplay(archive, "fail", h.table(replay_fixture()))
        self.assertFalse(failed.ok)
        self.assertTrue(failed.retryable)
        self.assertEqual(list(h.lua.globals().kv.keys()), [])
        self.assertIsNone(archive.ReplayCache)
        h.lua.globals().failTransaction = False
        h.lua.globals().omitReceipt = True
        self.assertFalse(archive.SaveReplay(archive, "ack", h.table(replay_fixture())).ok)
        h.lua.globals().omitReceipt = False
        self.assertTrue(archive.SaveReplay(archive, "ack", h.table(replay_fixture())).ok)
        archive.OnEndPlay(archive)
        key = storage.ChampionshipReplayChunkKey(storage, "ack", 1)
        saved = h.lua.globals().kv[key]
        h.lua.globals().kv[key] = None
        before_reads = h.lua.globals().rootReads
        self.assertEqual(storage.LoadChampionshipReplay(storage, "ack").code, "CHAMPIONSHIP_REPLAY_PART_MISSING")
        self.assertEqual(h.lua.globals().rootReads - before_reads, 3)
        h.lua.globals().kv[key] = saved + "x"
        before_reads = h.lua.globals().rootReads
        self.assertEqual(storage.LoadChampionshipReplay(storage, "ack").code, "CHAMPIONSHIP_REPLAY_PART_MISMATCH")
        self.assertEqual(h.lua.globals().rootReads - before_reads, 3)
        self.assertIsNone(archive.ReplayCache)
        h.lua.globals().kv[key] = saved
        h.lua.globals().failPage = True
        before_reads = h.lua.globals().rootReads
        self.assertEqual(storage.LoadChampionshipReplay(storage, "ack").code, "CHAMPIONSHIP_REPLAY_PARTS_PAGE")
        self.assertEqual(h.lua.globals().rootReads - before_reads, 1)

    def test_archive_read_recovers_identical_rewrite_with_different_dictionary(self):
        h = self.h
        archive = h.storage()
        h.lua.globals().published = True
        source = replay_fixture()
        self.assertTrue(archive.SaveReplay(archive, "rewrite", h.table(source)).ok)
        original = h.plain(h.lua.globals().kv)
        packed = h.plain(archive.EncodeArchive(archive, h.table(source)))
        field_count = len(packed["fields"])

        def remap(value):
            if isinstance(value, list):
                return [remap(child) for child in value]
            if isinstance(value, dict):
                return {"@" + str(field_count + 1 - int(key[1:])): remap(child)
                        for key, child in value.items()}
            return value

        # Another instance may assign aliases in a different pairs() order. Make that
        # difference deterministic so this regression never depends on Lua's hash seed.
        packed["fields"].reverse()
        packed["payload"] = remap(packed["payload"])
        self.assertTrue(archive.SaveChampionshipReplay(archive, "rewrite", h.table(packed)).ok)
        replacement = h.plain(h.lua.globals().kv)
        self.assertEqual(h.plain(archive.LoadReplay(archive, "rewrite")), source)
        h.lua.globals().kv = h.table(original)
        h.lua.globals().replacement = h.table(replacement)
        archive.OnEndPlay(archive)
        h.lua.execute("onStorageGet=function() kv=replacement end")
        before_reads = h.lua.globals().rootReads
        self.assertEqual(h.plain(archive.LoadReplay(archive, "rewrite")), source)
        self.assertEqual(h.lua.globals().rootReads - before_reads, 2)
        self.assertEqual(h.plain(archive.LoadReplay(archive, "rewrite")), source)
        self.assertEqual(h.lua.globals().rootReads - before_reads, 2)  # Recovered value is cached.

    def test_archive_retry_reloads_manifest_after_replacement_by_single_key(self):
        h = self.h
        archive = h.storage()
        h.lua.globals().published = True
        self.assertTrue(archive.SaveReplay(archive, "shrink", h.table(replay_fixture())).ok)
        root_key = archive.ChampionshipReplayStorageKey(archive, "shrink")
        h.lua.globals().replacement = h.table({root_key: '{"schemaVersion":1,"value":"new"}'})
        archive.OnEndPlay(archive)
        h.lua.execute("onStorageGet=function() kv=replacement end")
        before_reads = h.lua.globals().rootReads
        self.assertEqual(archive.LoadReplay(archive, "shrink").value, "new")
        self.assertEqual(h.lua.globals().rootReads - before_reads, 2)

    def test_utf8_chunk_boundaries_and_transaction_budget(self):
        h = self.h
        storage = h.storage()
        for suffix in ("검", "🗡️", '"\\\\'):
            raw = '{"value":"' + "x" * 32755 + suffix * 1000 + '"}'
            write = storage.BuildChampionshipReplayWrite(storage, "utf8", raw)
            self.assertTrue(write.ok)
            parts = [write["values"][storage.ChampionshipReplayChunkKey(storage, "utf8", i)]
                     for i in range(1, write.chunkCount + 1)]
            self.assertEqual("".join(parts), raw)
            self.assertTrue(all(len(p.encode("utf8")) <= 32768 for p in parts))
        limit = 32768 * 19
        self.assertTrue(storage.BuildChampionshipReplayWrite(storage, "limit", "x" * limit).ok)
        self.assertFalse(storage.BuildChampionshipReplayWrite(storage, "limit", "x" * (limit + 1)).ok)
        self.assertFalse(storage.BuildChampionshipReplayWrite(storage, "x" * 100, "small").ok)

    def test_round_is_applied_only_after_the_complete_archive_is_stored(self):
        h = self.h
        archive = h.storage()
        league = h.load("ChampionsLeagueLogic", {"ResolvePendingRound"})
        h.lua.globals().published = True
        h.lua.globals().preparedRound = h.table({"ok": True, "roundIndex": 1, "variantKey": "fixed",
                                                "shared": {"replay": replay_fixture()}})
        h.lua.execute("""
            appliedRounds=0
            _ChampionsMatchDomainLogic={PrepareRound=function() return preparedRound end}
            function _ChampionsMatchDomainLogic:ApplyRound(season, match, prepared, cacheKey, durable)
                local stored=_ChampionsReplayArchiveStorageLogic:LoadChampionshipReplay(cacheKey)
                assert(stored.ok and stored.durable and durable, 'archive missing at commit')
                appliedRounds=appliedRounds+1; return {ok=true}
            end
        """)
        season, match = h.table({"seasonId": "TEST"}), h.table({"matchId": "MATCH"})
        h.lua.globals().failTransaction = True
        self.assertFalse(league.ResolvePendingRound(league, season, match).ok)
        self.assertEqual(h.lua.globals().appliedRounds, 0)
        h.lua.globals().failTransaction = False
        self.assertTrue(league.ResolvePendingRound(league, season, match).ok)
        self.assertEqual(h.lua.globals().appliedRounds, 1)

    def test_archive_projection_keeps_live_combat_and_other_fields(self):
        h = self.h
        simulation = h.load("ChampionsSimulationDomainLogic", {"BuildChampionshipRawReplay"})
        h.lua.execute("""
            _DungeonCatalogLogic = {GetDungeon=function() return {displayName='dungeon'} end}
            _ChampionsSimulationDomainLogic.ProjectReplayNodeLayout = function() return {layout=1} end
        """)
        run = {"parties": {"P01": {"partyId": "P01", "hpPercent": 70,
                                  "lastCombatReplay": {"cues": [{"type": "DAMAGE"}]}}},
               "autoBattleReplays": [{"replay": {"cues": [{"type": "DAMAGE"}]}}]}
        live = h.table({"run": run})
        replay = simulation.BuildChampionshipRawReplay(simulation, h.table({"memberIds": ["A"]}),
                                                       h.table({"dungeonId": "d", "frozenInput": {}}), live, "SAFE", 1)
        self.assertIsNotNone(live.run.parties.P01.lastCombatReplay)
        self.assertIsNone(replay.parties.P01.lastCombatReplay)
        self.assertEqual(replay.parties.P01.hpPercent, 70)
        self.assertEqual(h.plain(replay.battleReplays), run["autoBattleReplays"])

    def test_boot_does_not_run_fixtures_and_explicit_qa_still_does(self):
        h = self.h
        ready = h.load("ProjectReadinessLogic")
        validator = h.load("ContentValidatorLogic", {"OnBeginPlay", "RunStartupValidation"})
        runner = h.load("TestingFixtureRunnerLogic", {"RunReadinessDiagnostics"})
        source = next((ROOT / "RootDesk").rglob("ProjectReadinessLogic.mlua")).read_text()
        for dependency in set(re.findall(r"(_\w+):\w+\(", source)):
            if h.lua.globals()[dependency] is None:
                h.lua.globals()[dependency] = h.lua.table()
            for method in set(re.findall(re.escape(dependency) + r":(\w+)\(", source)):
                h.lua.execute(f"{dependency}.{method} = function() return true end")
        # 568431a10: readiness runs per-owner content probes (not ValidateAll) and scopes failures
        # to features; probes return result tables and the feature map returns feature lists.
        content_probes = sorted(set(re.findall(r"_ContentValidatorLogic:(Validate\w+)\(", source)))
        self.assertIn("ValidateDataSetManifest", content_probes)
        h.lua.globals().contentProbeNames = h.table(content_probes)
        h.lua.execute("""
            _CharacterDomainLogic = {}
            _PersistenceDomainRegistryLogic.ValidateRegistry = function() return {ok=true} end
            _CatalogRuntimeStateLogic.ValidateTypedOwners = function() return {ok=true,failures={}} end
            _CatalogFeatureAvailabilityLogic.FeaturesForOwner = function() return {"EXPLORATION"} end
            _CatalogFeatureAvailabilityLogic.FeaturesForDataSet = function() return {"EXPLORATION"} end
            _AutoBattlerAdoptionDataValidatorLogic.Validate = function() return {ok=true} end
            validationCalls=0
            contentFailure=nil
            for _,name in ipairs(contentProbeNames) do
                _ContentValidatorLogic[name] = function()
                    if name=="ValidateDataSetManifest" then validationCalls=validationCalls+1 end
                    if contentFailure~=nil and name=="ValidateDataSetManifest" then return {ok=false,code=contentFailure} end
                    return {ok=true,dataSetCount=1,total=1}
                end
            end
            _ProjectReadinessLogic.ValidateBasisPointConvention = function() return true end
            startupTimers={}
            _TimerService={SetTimerOnce=function(_,callback)
                table.insert(startupTimers,callback); return #startupTimers
            end}
            fixtureCalls=0
            _TestingFixtureRunnerLogic.RunDomainFixtures = function()
                fixtureCalls=fixtureCalls+1; return {ok=true, evidence='full-suite'}
            end
        """)
        # Exercise both actual lifecycle owners and delayed callbacks, not just EnsureReady.
        if validator.OnBeginPlay is not None:
            validator.OnBeginPlay(validator)
        ready.OnBeginPlay(ready)
        h.lua.execute("for _,callback in ipairs(startupTimers) do callback() end")
        self.assertTrue(ready.EnsureReady(ready))
        self.assertTrue(ready.EnsureReady(ready))
        self.assertEqual(h.lua.globals().validationCalls, 1)
        self.assertEqual(h.lua.globals().fixtureCalls, 0)
        self.assertEqual(runner.RunReadinessDiagnostics(runner).evidence, "full-suite")
        self.assertEqual(h.lua.globals().fixtureCalls, 1)
        # A cached result is only re-validated by the explicit refresh (568431a10).
        h.lua.execute("contentFailure='BROKEN_CONTENT'")
        self.assertFalse(ready.RefreshCatalogs(ready))
        self.assertFalse(ready.EnsureReady(ready))
        self.assertFalse(ready.IsReady)
        self.assertEqual(ready.LastCode, "BROKEN_CONTENT")
        self.assertEqual(h.lua.globals().validationCalls, 2)
        h.lua.globals().published = True
        self.assertFalse(runner.RunReadinessDiagnostics(runner).ok)
        self.assertEqual(h.lua.globals().fixtureCalls, 1)

    def startup_smoke(self):
        h = self.h
        smoke = h.load("GameRequestBridgeMakerTestingSupportLogic")
        h.lua.execute("""
            maker=true
            Environment.IsMakerPlay=function() return maker end
            DateTime={UtcNow={Elapsed=0}}
            _ProjectReadinessLogic={IsReady=true}
            smokeTimers,smokeDelays,smokeCalls={},{},{}
            nextSmokeTimer=0
            _TimerService={
                SetTimerOnce=function(_,callback,delay)
                    nextSmokeTimer=nextSmokeTimer+1
                    smokeTimers[nextSmokeTimer]=callback
                    table.insert(smokeDelays,delay)
                    return nextSmokeTimer
                end,
                ClearTimer=function(_,id) smokeTimers[id]=nil end
            }
            function runNextSmokeTimer()
                local first=nil
                for id in pairs(smokeTimers) do
                    if first==nil or id<first then first=id end
                end
                if first==nil then return false end
                local callback=smokeTimers[first]
                smokeTimers[first]=nil
                callback()
                return true
            end
            _AutoExplorationLogic={Simulate=function(_,seed,snapshots,directive)
                table.insert(smokeCalls,{seed=seed,directive=directive,power=snapshots[1].power})
                snapshots[1].power=999
                DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+100
                if #smokeCalls==1 and smokeFailure=='ERROR' then error('simulation failed') end
                return {ok=not (#smokeCalls==1 and smokeFailure=='FAILED'),
                    signature=tostring(seed)}
            end}
        """)
        smoke.OnBeginPlay(smoke)
        return smoke

    def test_maker_startup_smoke_runs_two_distinct_samples_once(self):
        h, smoke = self.h, self.startup_smoke()
        smoke.ScheduleStartupSmokeAfterLoad(smoke)
        smoke.ScheduleStartupSmokeAfterLoad(smoke)
        self.assertTrue(h.lua.globals().runNextSmokeTimer())
        self.assertTrue(h.lua.globals().runNextSmokeTimer())
        self.assertFalse(h.lua.globals().runNextSmokeTimer())
        smoke.ScheduleStartupSmokeAfterLoad(smoke)
        smoke.RunStartupSmokeStep(smoke)
        self.assertEqual(h.plain(h.lua.globals().smokeCalls), [
            {"seed": 1, "directive": "SAFE", "power": 120},
            {"seed": 7, "directive": "BOSS", "power": 120},
        ])
        self.assertEqual(h.plain(h.lua.globals().smokeDelays), [1, 0.5])
        self.assertTrue(smoke.StartupSmokeOk)
        self.assertEqual(smoke.StartupSmokeStep, 2)
        self.assertEqual(smoke.StartupSmokeTimerId, 0)
        messages = "\n".join(h.plain(h.lua.globals().logs))
        self.assertIn("STARTUP_SMOKE_OK samples=2 replayChecks=0", messages)
        self.assertNotIn("replayMatch=", messages)

    def test_startup_smoke_never_runs_in_published_or_non_maker_play(self):
        h, smoke = self.h, self.startup_smoke()
        for maker, published in ((True, True), (False, False), (False, True)):
            with self.subTest(maker=maker, published=published):
                h.lua.globals().maker = maker
                h.lua.globals().published = published
                smoke.ScheduleStartupSmokeAfterLoad(smoke)
                smoke.RunStartupSmokeStep(smoke)
                self.assertFalse(h.lua.globals().runNextSmokeTimer())
                self.assertEqual(len(h.lua.globals().smokeCalls), 0)
                self.assertFalse(smoke.StartupSmokeScheduled)

    def test_startup_smoke_preserves_first_failure_and_still_checks_boss(self):
        h, smoke = self.h, self.startup_smoke()
        for failure in ("ERROR", "FAILED"):
            with self.subTest(failure=failure):
                smoke.OnBeginPlay(smoke)
                h.lua.execute("smokeCalls={}; logs={}")
                h.lua.globals().smokeFailure = failure
                smoke.ScheduleStartupSmokeAfterLoad(smoke)
                self.assertTrue(h.lua.globals().runNextSmokeTimer())
                self.assertTrue(h.lua.globals().runNextSmokeTimer())
                self.assertFalse(h.lua.globals().runNextSmokeTimer())
                self.assertEqual(len(h.lua.globals().smokeCalls), 2)
                self.assertFalse(smoke.StartupSmokeOk)
                messages = "\n".join(h.plain(h.lua.globals().logs))
                self.assertIn("STARTUP_SMOKE_WARN samples=2 replayChecks=0 ok=false", messages)
                self.assertNotIn("STARTUP_SMOKE_OK", messages)

    def test_startup_smoke_releases_pending_timer_and_resets_next_session(self):
        h, smoke = self.h, self.startup_smoke()
        smoke.ScheduleStartupSmokeAfterLoad(smoke)
        self.assertTrue(h.lua.globals().runNextSmokeTimer())
        smoke.OnEndPlay(smoke)
        self.assertFalse(h.lua.globals().runNextSmokeTimer())
        self.assertEqual(smoke.StartupSmokeTimerId, 0)
        smoke.OnBeginPlay(smoke)
        smoke.ScheduleStartupSmokeAfterLoad(smoke)
        self.assertTrue(h.lua.globals().runNextSmokeTimer())
        self.assertTrue(h.lua.globals().runNextSmokeTimer())
        self.assertFalse(h.lua.globals().runNextSmokeTimer())
        self.assertEqual(len(h.lua.globals().smokeCalls), 3)

    def test_startup_smoke_skips_when_content_readiness_failed(self):
        h, smoke = self.h, self.startup_smoke()
        h.lua.globals()._ProjectReadinessLogic.IsReady = False
        smoke.ScheduleStartupSmokeAfterLoad(smoke)
        self.assertTrue(h.lua.globals().runNextSmokeTimer())
        self.assertFalse(h.lua.globals().runNextSmokeTimer())
        self.assertEqual(len(h.lua.globals().smokeCalls), 0)
        self.assertEqual(smoke.StartupSmokeStep, 0)

    def liveops(self, runtime=False):
        h = self.h
        catalog = h.load("LiveOpsCatalogLogic")
        datasets = {}
        for name in ("LiveOpsEventData", "OperationalFlagData", "GMMessageData"):
            with (ROOT / f"RootDesk/MyDesk/Data/Catalogs/{name}.csv").open(encoding="utf-8-sig", newline="") as f:
                datasets[name] = list(csv.DictReader(f))
        h.lua.globals().datasetRows = h.table(datasets)
        # f9e6f4e3a: the catalog reads datasets through the canonical repository boundary.
        h.load("GameDataRepositoryLogic")
        h.lua.execute("""
            _DataService={GetTable=function(_,name)
                local rows=datasetRows[name]
                return {GetRowCount=function() return #rows end, GetCell=function(_,row,col) return rows[row][col] end}
            end}
            _UtcSchedulePolicyLogic={IsValidWindow=function(_,a,b,c,d) return a<=b and b<c and c<=d end}
            timers, nextTimer, reads = {}, 0, 0
            _TimerService={}
            function _TimerService:SetTimerRepeat(fn, interval, delay)
                nextTimer=nextTimer+1; timers[nextTimer]={fn=fn,interval=interval,delay=delay}; return nextTimer
            end
            function _TimerService:SetTimerOnce(fn, delay)
                nextTimer=nextTimer+1; timers[nextTimer]={fn=fn,delay=delay}; return nextTimer
            end
            function _TimerService:ClearTimer(id) timers[id]=nil end
            function fire(id)
                local timer=timers[id]
                if timer.interval==nil then timers[id]=nil end
                timer.fn()
            end
            eventState={ok=true,data={revision=0,items={}}}
            announcementState={ok=true,data={revision=0,items={}}}
            -- Cooperative scheduling exists only in this Lua service fake, never in mLua.
            function wait(seconds) assert(seconds>0); coroutine.yield('wait') end
            function resumeTask(task)
                local ok, reason=coroutine.resume(task)
                assert(ok, reason)
                return reason
            end
            function _LiveOpsCatalogLogic:LoadOverrideState(policyKey, stateKey)
                reads=reads+1
                local current=stateKey=='event-schedules' and eventState or announcementState
                local snapshot=_MasterDataValueLogic:CopyValue(current)
                if onRead ~= nil then local fn=onRead; onRead=nil; fn() end
                return snapshot
            end
        """)
        if runtime:
            h.load("LiveOpsOverrideSupportLogic")
            h.lua.execute("""
                -- Storage fake serves the actual runtime writer, not the read-only catalog.
                announcementRaw=_HttpService:JSONEncode(announcementState.data)
                _LiveOpsOverrideSupportLogic.Load=function(_,policyKey,stateKey)
                    local raw=stateKey=='announcements' and announcementRaw or nil
                    local state=_LiveOpsCatalogLogic:LoadOverrideState(policyKey,stateKey)
                    if state.ok then
                        state.storageName=stateKey
                        state.raw=raw or _HttpService:JSONEncode(state.data)
                    end
                    return state
                end
            """)
            return h.load("LiveOpsRuntimeCatalogSupportLogic")
        return catalog

    def test_liveops_notifications_coalesce_and_reconcile_recovers_misses(self):
        h = self.h
        c = self.liveops()
        c.OnBeginPlay(c)
        self.assertTrue(c.IsReady)
        self.assertEqual(h.lua.globals().reads, 2)
        timer = c.ReconcileTimerId
        self.assertEqual(h.lua.globals().timers[timer].interval,
                         h.lua.globals()._OperationsPolicyCatalogLogic.Rules.CATALOG_RECONCILE_SECONDS)
        revision = c.Revision
        h.lua.globals().fire(timer)
        h.lua.globals().fire(timer)
        self.assertEqual(h.lua.globals().reads, 6)  # One read pair per authored reconcile interval.
        self.assertEqual(c.Revision, revision)
        h.lua.globals().eventState.data.revision = 1
        event = h.table({"PolicyKey": "LIVEOPS_EVENT_SCHEDULE_STORAGE_NAME", "Revision": 1})
        c.OnSharedRevisionChanged(c, event)
        pending = c.RefreshTimerId
        c.OnSharedRevisionChanged(c, event)
        self.assertEqual(c.RefreshTimerId, pending)
        h.lua.globals().fire(pending)
        self.assertEqual(c.EventStorageRevision, 1)
        self.assertEqual(h.lua.globals().reads, 8)  # No second read pair while rebuilding.
        c.OnSharedRevisionChanged(c, event)
        self.assertEqual(c.RefreshTimerId, 0)
        h.lua.globals().announcementState.data.revision = 2  # Simulate a lost notification.
        h.lua.globals().fire(timer)
        self.assertEqual(c.AnnouncementStorageRevision, 2)
        before = c.Revision
        h.lua.globals().eventState.ok = False
        h.lua.globals().eventState.code = "STORAGE_DOWN"
        h.lua.globals().fire(timer)
        self.assertEqual(c.Revision, before)
        self.assertTrue(c.IsReady)
        self.assertEqual(c.LastErrorCode, "STORAGE_DOWN")
        c.OnEndPlay(c)
        self.assertEqual(list(h.lua.globals().timers.keys()), [])

    def test_liveops_notification_during_yield_schedules_followup(self):
        h = self.h
        c = self.liveops()
        c.EnsureLoaded(c)
        h.lua.execute("""
            onRead=function()
                _LiveOpsCatalogLogic:OnSharedRevisionChanged({PolicyKey='LIVEOPS_EVENT_SCHEDULE_STORAGE_NAME',Revision=4})
            end
        """)
        c.RefreshSharedOverrides(c, False)
        self.assertFalse(c.RefreshInProgress)
        self.assertGreater(c.RefreshTimerId, 0)
        h.lua.globals().eventState.data.revision = 4
        h.lua.globals().fire(c.RefreshTimerId)
        self.assertEqual(c.EventStorageRevision, 4)

    def test_liveops_readiness_joins_the_first_inflight_load(self):
        h = self.h
        c = self.liveops()
        h.lua.execute("""
            waited=0
            function wait(seconds)
                assert(seconds>0)
                waited=waited+1
                _LiveOpsCatalogLogic.RefreshInProgress=false
                _LiveOpsCatalogLogic.IsReady=true
            end
        """)
        c.RefreshInProgress = True
        self.assertTrue(c.EnsureLoaded(c))
        self.assertEqual(h.lua.globals().waited, 1)
        self.assertEqual(h.lua.globals().reads, 0)  # The other caller owns the sole initial read pair.
        c.IsReady, c.RefreshInProgress = False, True
        h.lua.execute("wait=function() _LiveOpsCatalogLogic.RefreshInProgress=false end")
        self.assertFalse(c.EnsureLoaded(c))  # A failed owner read remains fail-closed.
        c.RefreshInProgress = True
        h.lua.execute("wait=function() _LiveOpsCatalogLogic:OnEndPlay() end")
        self.assertFalse(c.EnsureLoaded(c))

    def test_liveops_force_reload_and_session_end_survive_yield(self):
        h = self.h
        c = self.liveops()
        c.OnBeginPlay(c)
        revision = c.Revision
        h.lua.execute("""
            onRead=function() coroutine.yield('storage') end
            backgroundTask=coroutine.create(function() _LiveOpsCatalogLogic:RefreshSharedOverrides(false) end)
            assert(resumeTask(backgroundTask)=='storage')
            forceTask=coroutine.create(function() forceResult=_LiveOpsCatalogLogic:Reload() end)
            assert(resumeTask(forceTask)=='wait')
            assert(forceResult==nil)
            resumeTask(backgroundTask)
        """)
        self.assertEqual(c.Revision, revision)
        h.lua.execute("resumeTask(forceTask)")
        self.assertTrue(h.lua.globals().forceResult)
        self.assertEqual(c.Revision, revision + 1)  # Success means the forced refresh actually completed.
        h.lua.globals().eventState.data.revision = None
        c.LastErrorCode = "PREVIOUS_FAILURE"
        self.assertTrue(c.RefreshSharedOverrides(c, False))
        self.assertEqual(c.LastErrorCode, "")
        self.assertEqual(c.Revision, revision + 1)
        h.lua.execute("onRead=function() _LiveOpsCatalogLogic:OnEndPlay() end")
        self.assertFalse(c.RefreshSharedOverrides(c, True))
        self.assertFalse(c.IsReady)
        self.assertEqual(c.Revision, revision + 1)
        self.assertEqual(list(h.lua.globals().timers.keys()), [])
        c.OnBeginPlay(c)
        self.assertTrue(c.IsReady)
        self.assertEqual(c.Revision, revision + 2)

    def test_liveops_operator_durable_ack_survives_deferred_refresh(self):
        for outcome in ("applied", "storage_failure", "session_end"):
            with self.subTest(outcome=outcome):
                self.h = Harness()
                h = self.h
                c = self.liveops(runtime=True)
                self.assertTrue(c.EnsureLoaded(c))
                h.load("LiveOpsOverrideSupportLogic")
                h.lua.execute("""
                    _SharedStoragePolicyCatalogLogic={WaitBeforeCasRetry=function() end}
                    _SharedStorageLogic={CompareAndSwap=function(_,storageName,stateKey,old,new)
                        assert(old==announcementRaw)
                        announcementRaw=new
                        announcementState={ok=true,data=_HttpService:JSONDecode(new)}
                        return {ok=true}
                    end}
                    local read=_LiveOpsOverrideSupportLogic.Load
                    function _LiveOpsOverrideSupportLogic:Load(policyKey,stateKey)
                        if pauseAnnouncement and stateKey=='announcements' then
                            pauseAnnouncement=false
                            onRead=function() coroutine.yield('storage') end
                        end
                        return read(self,policyKey,stateKey)
                    end
                    pauseAnnouncement=true
                    backgroundTask=coroutine.create(function() _LiveOpsRuntimeCatalogSupportLogic:Refresh(false) end)
                    assert(resumeTask(backgroundTask)=='storage')
                    operatorTask=coroutine.create(function()
                        operatorResult=_LiveOpsRuntimeCatalogSupportLogic:UpsertAnnouncement('REVIEW',0,9999999999999,60,10,1,'new message')
                    end)
                    resumeTask(operatorTask)
                    assert(operatorResult.ok, 'durable ACK must remain successful')
                """)
                self.assertEqual(h.lua.globals().announcementState.data.revision, 1)  # Durable CAS already succeeded.
                self.assertIsNone(c.Messages.REVIEW)
                h.lua.execute("resumeTask(backgroundTask)")
                self.assertEqual(c.AnnouncementStorageRevision, 0)  # Background read captured the old snapshot.
                if outcome == "storage_failure":
                    h.lua.globals().announcementState = h.table({"ok": False, "code": "STORAGE_DOWN"})
                elif outcome == "session_end":
                    c.OnEndPlay(c)
                result = h.lua.globals().operatorResult
                # Mutation cannot claim its revision was displayed while the old snapshot owns refresh.
                self.assertTrue(result.refreshPending)
                self.assertEqual(result.effectState, "COMMITTED")
                if outcome == "applied":
                    self.assertGreater(c.RefreshTimerId, 0)
                    h.lua.globals().fire(c.RefreshTimerId)
                    self.assertTrue(result.ok)
                    self.assertEqual(c.AnnouncementStorageRevision, 1)
                    self.assertEqual(c.Messages.REVIEW.message, "new message")
                else:
                    if outcome == "storage_failure":
                        h.lua.globals().fire(c.RefreshTimerId)
                        self.assertEqual(c.LastErrorCode, "STORAGE_DOWN")
                    self.assertTrue(result.ok)
                    self.assertIsNone(c.Messages.REVIEW)

    def test_liveops_broadcast_is_best_effort_and_follows_durable_mutation(self):
        h = self.h
        support = h.load("LiveOpsOverrideSupportLogic")
        h.lua.execute("""
            sentEvents={}
            LiveOpsRevisionChangedEvent=function() return {} end
            SendEventRequestResultCode={OK=0}
            _WorldInstanceService={RequestSendEventToAllWorldInstancesAsync=function(_, event, callback)
                if throwSend then error('transport unavailable') end
                table.insert(sentEvents, event); callback(sendCode or 0, event)
            end}
        """)
        support.NotifyRevision(support, "LIVEOPS_ANNOUNCEMENT_STORAGE_NAME", 7)
        self.assertEqual(len(h.lua.globals().sentEvents), 0)
        h.lua.globals().published = True
        support.NotifyRevision(support, "LIVEOPS_ANNOUNCEMENT_STORAGE_NAME", 7)
        self.assertEqual(h.lua.globals().sentEvents[1].Revision, 7)
        h.lua.globals().sendCode = 1000005
        support.NotifyRevision(support, "LIVEOPS_ANNOUNCEMENT_STORAGE_NAME", 8)
        h.lua.globals().throwSend = True
        support.NotifyRevision(support, "LIVEOPS_ANNOUNCEMENT_STORAGE_NAME", 9)
        self.assertEqual(len(h.lua.globals().logs), 2)
        h.lua.globals().throwSend = False
        h.lua.globals().sendCode = 0
        catalog = self.liveops(runtime=True)
        h.lua.execute("""
            mutationOk=false
            _LiveOpsOverrideSupportLogic.Mutate=function() return {ok=mutationOk,revision=10} end
            _LiveOpsRuntimeCatalogSupportLogic.Reload=function(self) self.LastErrorCode='RELOAD_FAILED'; return false end
        """)
        before = len(h.lua.globals().sentEvents)
        catalog.MutateOverride(catalog, "LIVEOPS_ANNOUNCEMENT_STORAGE_NAME", "announcements", "x", h.table({}), False)
        self.assertEqual(len(h.lua.globals().sentEvents), before)
        h.lua.globals().mutationOk = True
        result = catalog.MutateOverride(catalog, "LIVEOPS_ANNOUNCEMENT_STORAGE_NAME", "announcements", "x", h.table({}), False)
        self.assertTrue(result.ok)
        self.assertEqual(result.effectState, "COMMITTED")
        self.assertTrue(result.refreshPending)
        self.assertEqual(result.refreshCode, "RELOAD_FAILED")
        self.assertEqual(len(h.lua.globals().sentEvents), before + 1)  # Durable change still reaches peers.
        static = h.lua.globals()._LiveOpsCatalogLogic
        self.assertEqual(static.MutateOverride(static, "LIVEOPS_ANNOUNCEMENT_STORAGE_NAME",
                                              "announcements", "x", h.table({}), False).code,
                         "CATALOG_READ_ONLY")
        self.assertEqual(len(h.lua.globals().sentEvents), before + 1)


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0], *remaining], verbosity=2)
