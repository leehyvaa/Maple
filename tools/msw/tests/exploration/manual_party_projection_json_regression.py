"""Run-detail projection must stay encodable by the native JSON port.

Maker 2026-10-03: after a manual battle defeat the squad had no `eventRevealedTraps`, the projection
sent `{}` and the native encoder rejected the nested empty table (LEA-3001 UnknownType). That failed
RequestGetManualRunDetail, which blocks saves for the account (LOAD_TERMINAL). Empty reveal maps are
now omitted; client readers already treat nil as "nothing revealed".
"""
from pathlib import Path
import sys
import unittest
from lupa import lua_type

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class ManualPartyProjectionJsonRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("MasterDataValueLogic", only={"CopyJsonSafe"})
        self.h.load_class("PlayerRunStateClientProjectionSupportLogic", only={"ProjectClientPlayerParty"})
        self.h.load_class("ExplorationJournalDomainLogic", only={"ProjectFootprints", "ProjectOwnFootprints"})
        self.lua = self.h.lua
        # The magnifier chip readout is covered by exploration_danger_sense_regression.py.
        self.lua.execute("_ExplorationDangerSensePolicyLogic = {BuildSenseReadout = function() return nil end}")
        http = self.lua.globals()._HttpService
        original_encode = http.JSONEncode

        def reject_nested_empty(value, depth=0):
            if lua_type(value) == "table":
                entries = list(value.items())
                if not entries and depth > 0:
                    raise RuntimeError("LuaTableToJsonType.UnknownType")
                for _, child in entries:
                    reject_nested_empty(child, depth + 1)

        def native_encode(receiver, value):
            reject_nested_empty(value)
            return original_encode(receiver, value)

        http.JSONEncode = native_encode
        self.lua.execute("""
            _ExplorationRuleCatalogLogic = { GetInteger = function() return 1 end }
            _ExplorationPartyHpDomainLogic = { BuildOrderedMemberHpSummary = function()
                return { ok = true, averageMemberHpPercent = 100, members = { { characterId = "A", hpPercent = 100 } } }
            end }
            _TreasureChestDomainLogic = { HasKey = function() return false end }
            _AsyncSnapshotLogic = { CopyValue = function(_, value) return copy(value) end }
            local support = _PlayerRunStateClientProjectionSupportLogic
            support.BuildPlayerMemberHud = function() return { { characterId = "A" } } end
            support.ProjectClientEncounter = function() return nil end
            support.ProjectClientPendingActivity = function() return nil end
            support.ProjectClientCargo = function() return { capacity = 1 } end
            support.ProjectClientDiscoveredNodeTypes = function() return nil end
            support.ProjectClientTraceIntel = function() return nil end
            support.CopyClientSafe = function(_, value) return copy(value) end
            function encodeParty(party)
                local projected = support:ProjectClientPlayerParty(nil, party)
                return _HttpService:JSONEncode({ activeRun = { run = { manual = { party = projected } } } }), projected
            end
        """)

    def test_party_without_reveal_maps_encodes(self):
        raw, projected = self.lua.eval("encodeParty")(self.lua.table_from({"partyId": "P01", "nodeId": "N22"}))
        self.assertIn('"partyId":"P01"', raw)
        self.assertIsNone(projected.eventRevealedTraps)
        self.assertIsNone(projected.eventRevealedNodes)

    def test_empty_reveal_maps_are_omitted(self):
        party = self.lua.eval("function() return { partyId = 'P01', eventRevealedTraps = {}, eventRevealedNodes = {} } end")()
        raw, projected = self.lua.eval("encodeParty")(party)
        self.assertNotIn("eventRevealedTraps", raw)
        self.assertIsNone(projected.eventRevealedNodes)

    def test_revealed_entries_survive(self):
        party = self.lua.eval(
            "function() return { partyId = 'P01', eventRevealedTraps = { N03 = true }, eventRevealedNodes = { N04 = true } } end")()
        raw, projected = self.lua.eval("encodeParty")(party)
        self.assertIn('"eventRevealedTraps":{"N03":true}', raw)
        self.assertTrue(projected.eventRevealedNodes.N04)

    def test_successful_rest_arrival_sequence_crosses_json_with_zero_cooldown(self):
        self.lua.execute("""
            _ManualExplorationNodeFunctionLedgerSupportLogic={GetNodeFunctionStatus=function()
                return {kind='REST',scope='PARTY',applicable=true,available=false,statusCode='NODE_CONSUMED',
                    readyTick=0,remainingTicks=0,restArrivalSequence=3}
            end}
            _ManualExplorationPartyDomainLogic={IsGaugeFrozen=function()return false end,
                GetGaugeFreezeRemainingTicks=function()return 0 end}
            local p={partyId='P01',nodeId='R',restSupplyClaimed={R=true},restNodeCooldowns={R={readyTick=99999}}}
            local dto=_PlayerRunStateClientProjectionSupportLogic:ProjectClientPlayerParty({},p)
            dto=_HttpService:JSONDecode(_HttpService:JSONEncode(dto))
            assert(dto.currentNodeFunction.restArrivalSequence==3 and dto.currentNodeFunction.readyTick==0)
            assert(dto.restNodeCooldowns==nil and dto.restSupplyClaimed==nil)
            assert(p.restNodeCooldowns.R.readyTick==99999 and p.restSupplyClaimed.R)
        """)


if __name__ == "__main__":
    unittest.main()
