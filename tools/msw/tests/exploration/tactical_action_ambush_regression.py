import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from exploration_journal_regression import footprint_harness

ROOT = Path(__file__).resolve().parents[4]

class TacticalActionAmbushRegression(unittest.TestCase):
    def setUp(self):
        self.h = footprint_harness()
        self.h.lua.execute("""
            _DungeonExplorationRulesLogic.ApplyPartyHpDeltaBp = function(self, party, deltaBp)
                return _ExplorationPartyHpDomainLogic:ApplyPartyHpDeltaBp(party, deltaBp)
            end
        """)

    def test_ambush_hp_recovery_and_combat_buffs(self):
        lua = self.h.lua
        lua.execute("""
            testParty = {
                partyId = "P01",
                nodeId = "N02",
                snapshots = {
                    { characterId = "C01", currentHpBp = 8000, modifiers = {} },
                    { characterId = "C02", currentHpBp = 9000, modifiers = {} }
                },
                memberHpBp = {
                    schemaVersion = 2,
                    C01 = 8000,
                    C02 = 9000
                }
            }
            testRun = {
                turn = 5,
                traces = {}
            }

            -- 1. ApplyAmbush
            ambushResult = _ManualExplorationPartyDomainLogic:ApplyAmbush(testRun, testParty)

            -- 2. BuildCombatSnapshots
            combatPrep = _ExplorationPartyHpDomainLogic:BuildCombatSnapshots(testParty, nil)
        """)

        # Check ambush result
        self.assertTrue(lua.globals().ambushResult.ok)
        self.assertTrue(lua.globals().testParty.ambushBuff)
        self.assertTrue(lua.globals().testParty.defensePrepared)
        # HP recovered by 500 bp (5%)
        self.assertEqual(lua.globals().testParty.memberHpBp.C01, 8500)
        self.assertEqual(lua.globals().testParty.memberHpBp.C02, 9500)

        # Check combat buffs
        combat_prep = lua.globals().combatPrep
        self.assertTrue(combat_prep.ok)
        snapshots = combat_prep.snapshots
        self.assertEqual(snapshots[1].modifiers.damageDoneBp, 2000)
        self.assertEqual(snapshots[1].modifiers.damageReductionBp, 2000)
        self.assertEqual(snapshots[2].modifiers.damageDoneBp, 2000)
        self.assertEqual(snapshots[2].modifiers.damageReductionBp, 2000)

        # 3. Repeated ApplyAmbush (should not stack buffs)
        lua.execute("""
            ambushResult2 = _ManualExplorationPartyDomainLogic:ApplyAmbush(testRun, testParty)
            combatPrep2 = _ExplorationPartyHpDomainLogic:BuildCombatSnapshots(testParty, nil)
        """)
        snapshots2 = lua.globals().combatPrep2.snapshots
        self.assertEqual(snapshots2[1].modifiers.damageDoneBp, 2000)
        self.assertEqual(snapshots2[1].modifiers.damageReductionBp, 2000)

    def test_ambush_buff_cleared_on_relocation(self):
        lua = self.h.lua
        lua.execute("""
            party = {
                partyId = "P01",
                nodeId = "N02",
                ambushBuff = true,
                defensePrepared = true
            }
            run = {
                turn = 5,
                traces = {}
            }
            _ManualExplorationPartyDomainLogic:AfterPartyRelocated(run, party, "N03", "N02")
        """)
        self.assertEqual(lua.globals().party.nodeId, "N03")
        self.assertIsNone(lua.globals().party.ambushBuff)
        self.assertIsNone(lua.globals().party.defensePrepared)

    def test_reduce_own_trace_scoped_and_cleared(self):
        lua = self.h.lua
        lua.execute("""
            run = {
                turn = 10,
                traces = {
                    N02 = {
                        { partyId = "P01", expiresTurn = 12, noticeId = "t1" },
                        { partyId = "P02", expiresTurn = 15, noticeId = "t2" }
                    },
                    N05 = {
                        { partyId = "P01", expiresTurn = 14, noticeId = "t3" }
                    }
                }
            }
            party = {
                partyId = "P01",
                nodeId = "N02"
            }
            _ManualExplorationPartyDomainLogic:ReduceOwnTrace(run, party, 3)
        """)
        # N02: P01's trace reduced from 12 to 9, which is <= 10 (turn), so removed!
        n02_traces = lua.globals().run.traces.N02
        self.assertEqual(len(n02_traces), 1)
        self.assertEqual(n02_traces[1].partyId, "P02")

        # N05: untouched!
        n05_traces = lua.globals().run.traces.N05
        self.assertEqual(len(n05_traces), 1)
        self.assertEqual(n05_traces[1].expiresTurn, 14)

if __name__ == "__main__":
    unittest.main()
