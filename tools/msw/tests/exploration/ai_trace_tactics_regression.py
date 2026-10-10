"""Execute the shared Maker fixture against actual mLua and authored catalogs.

PowerHost supplies only native JSON/data/time ports. All decisions, trace sensing,
command transactions, ambush preparation and run codecs are production bodies.
Synthetic copies represent the existing v1 strategy/trace state, not live accounts.
"""
import sys
import csv
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.balance.power_host import PowerHost

FIXTURE = ROOT / "tools/msw/fixtures/ai_trace_tactics_server.lua"


class AiTraceTacticsRegression(unittest.TestCase):
    def test_scalar_manifest_matches_authored_rows(self):
        catalogs = ROOT / "RootDesk/MyDesk/Data/Catalogs"
        with (catalogs / "DataSetManifestData.csv").open(encoding="utf-8-sig", newline="") as stream:
            row = next(row for row in csv.DictReader(stream)
                       if row["dataSetName"] == "AutoExplorationScalarRuleData")
        with (catalogs / "AutoExplorationScalarRuleData.csv").open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(row["cardinalityMode"], "EXACT")
        self.assertEqual(int(row["minRows"]), len(rows))

    def run_case(self, name):
        host = PowerHost(ROOT, verify_each_snapshot=False, gates={})
        host.lua.globals()._UtilLogic = host.table({"ElapsedSeconds": 0})
        source = FIXTURE.read_text(encoding="utf-8")
        source = source.replace('local requestedCase = "ALL"', f'local requestedCase = "{name}"', 1)
        host.lua.execute(source)
        host.verify()

    def test_cleanup_stance_and_bounded_wait_for_player_and_rival(self):
        self.run_case("sequence")

    def test_observed_tiers_and_hidden_state_independence(self):
        self.run_case("observation")

    def test_persona_movement_and_stale_or_friendly_clues(self):
        self.run_case("persona")

    def test_encounter_scores_and_actual_surprise_attack(self):
        self.run_case("encounter")

    def test_legacy_state_codec_and_receipt_preservation(self):
        self.run_case("compatibility")

    def test_npc_and_live_or_batch_auto_dispatch(self):
        self.run_case("dispatch")

    def test_known_boss_approach_has_a_bounded_ambush(self):
        self.run_case("boss_camp")

    def test_missing_or_finished_encounter_uses_existing_cleanup(self):
        self.run_case("stale_encounter")


if __name__ == "__main__":
    unittest.main(verbosity=2)
