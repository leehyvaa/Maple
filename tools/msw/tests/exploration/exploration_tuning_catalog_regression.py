"""Extracted exploration rules: values, rejection, sensing and retained event boundaries."""
import csv
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness
EXPECTED={
    'MANA_DROP_ELITE_G1_EXTRA_CHANCE_BP': 5000,
    'MANA_DROP_ELITE_G1_JACKPOT_CHANCE_BP': 800,
    'MANA_DROP_ELITE_G2_BASE_CHANCE_BP': 5000,
    'MANA_DROP_ELITE_G2_JACKPOT_CHANCE_BP': 200,
    'MANA_DROP_ELITE_G3_EXTRA_CHANCE_BP': 5000,
    'MANA_DROP_ELITE_G3_JACKPOT_CHANCE_BP': 500,
    'MANA_DROP_ELITE_G4_JACKPOT_CHANCE_BP': 800,
    'MANA_DROP_NORMAL_G1_BASE_CHANCE_BP': 2500,
    'MANA_DROP_NORMAL_G1_JACKPOT_CHANCE_BP': 50,
    'MANA_DROP_NORMAL_G2_BASE_CHANCE_BP': 4000,
    'MANA_DROP_NORMAL_G2_MID_CHANCE_BP': 1000,
    'MANA_DROP_NORMAL_G2_JACKPOT_CHANCE_BP': 30,
    'MANA_DROP_NORMAL_G3_BASE_CHANCE_BP': 2500,
    'MANA_DROP_NORMAL_G3_JACKPOT_CHANCE_BP': 100,
    'MANA_DROP_NORMAL_G4_BASE_CHANCE_BP': 5000,
    'MANA_DROP_NORMAL_G4_JACKPOT_CHANCE_BP': 200,
    'MANA_DROP_ELITE_G2_BASE_QUANTITY': 3,
    'MANA_DROP_ELITE_G4_BASE_QUANTITY': 3,
    'MANA_DROP_ORE_G1_EXTRA_CHANCE_BP': 5000,
    'MANA_DROP_ORE_G1_JACKPOT_CHANCE_BP': 500,
    'MANA_DROP_ORE_G2_EXTRA_CHANCE_BP': 5000,
    'MANA_DROP_ORE_G2_JACKPOT_CHANCE_BP': 200,
    'MANA_DROP_ORE_G3_EXTRA_CHANCE_BP': 5000,
    'MANA_DROP_ORE_G3_JACKPOT_CHANCE_BP': 500,
    'MANA_DROP_ORE_G4_JACKPOT_CHANCE_BP': 1000,
    'MANA_DROP_ORE_G1_BASE_QUANTITY': 3,
    'MANA_DROP_ORE_G3_BASE_QUANTITY': 4,
    "HIDDEN_BOSS_DEFAULT_MOBILITY": 5,
    "DIMENSIONAL_BOSS_DEFAULT_MOBILITY": 6,
    "ALTAR_FALLBACK_BOSS_MOBILITY": 4,
    "ALTAR_CRYSTAL_OFFERING_COUNT": 5,
    "ALTAR_SUMMON_DELAY_TICKS": 15,
    "MINING_EXPERIENCE_BONUS_CAP_BP": 2000,
    "RESOURCE_DELTA_RETAINED": 128,
    "RUINS_FARMING_ENCOUNTER_CHANCE_PERCENT": 30,
    "ADJACENT_RIVAL_SENSE_DIFFERENCE_MIN": -5,
    "JOURNAL_HEALTHY_PERCENT_MIN": 70,
    "JOURNAL_WORN_PERCENT_MIN": 30,
    "FRONTIER_VISITED_RANK": 1000,
    "FRONTIER_CENTER_RANK_BONUS": 100,
    "LIVE_AUTO_STEP_INTERVAL_MS": 1250,
    "LIVE_AUTO_STEPS_PER_REQUEST": 64
}

class ExplorationTuningCatalogRegression(unittest.TestCase):
    def setUp(self):
        self.h=create_harness()
        self.h.load_class('ValidationResultLogic')
        self.lua=self.h.lua

    def test_original_values_and_cached_consumers(self):
        self.h.load_class('HiddenBossAltarDomainLogic', {'GetTuning'})
        self.lua.execute('local rules=_HiddenBossAltarDomainLogic:GetTuning();assert(rules.crystalCount==5 and rules.summonDelay==15)')
        for key,value in EXPECTED.items():
            self.assertEqual(self.lua.globals().authoredExplorationRules[key],value)
        self.lua.execute("_ExplorationRuleCatalogLogic.GetInteger=function()error('repeated query')end;assert(_HiddenBossAltarDomainLogic:GetTuning().summonDelay==15)")

    def test_missing_invalid_and_inverted_rules_reject_loading(self):
        for name,methods in {
            'ExplorationRuleCatalogLoaderLogic':{'BuildNumberRules','ParseNumberRulesRows','ValidateNumberRulesConstraints'},
            'ExplorationRuleCatalogLoaderSupportLogic':None,
            'ExplorationRuleCatalogParseLogic':{'Upper','ParseBoolean'},
        }.items():self.h.load_class(name,methods)
        with (ROOT/'RootDesk/MyDesk/Data/Catalogs/ExplorationNumericRuleData.csv').open(encoding='utf-8-sig',newline='') as stream:
            rows=list(csv.DictReader(stream))
        catalog=self.lua.globals()._ExplorationRuleCatalogLoaderLogic
        weekly=self.lua.table_from([{}]*10,recursive=True)
        def valid(records):
            data=self.lua.table_from({'GetRowCount':lambda _:len(records),'GetCell':lambda _,index,key:records[int(index)-1].get(key,'')})
            return catalog.BuildNumberRules(catalog,data,weekly)['ok']
        self.assertTrue(valid(rows))
        for key in EXPECTED:
            with self.subTest(missing=key):self.assertFalse(valid([r for r in rows if r['ruleId']!=key]))
        for key,value in [('ALTAR_CRYSTAL_OFFERING_COUNT','0'),('RUINS_FARMING_ENCOUNTER_CHANCE_PERCENT','101'),('JOURNAL_WORN_PERCENT_MIN','80')]:
            self.assertFalse(valid([dict(r,value=value) if r['ruleId']==key else r for r in rows]))

    def test_sense_health_and_retention_boundaries(self):
        self.h.load_class('RivalEncounterPolicyLogic',{'GetTuning','CanSenseAdjacentRival'})
        self.h.load_class('ExplorationJournalDomainLogic',{'GetTuning','CaptureCondition'})
        self.h.load_class('ExplorationResourceDeltaDomainLogic',{'GetTuning','Record'})
        self.lua.execute('''
            _ExplorationRunQueryLogic={GetBestSense=function(_,p)return p.sense end}
            local policy=_RivalEncounterPolicyLogic
            assert(policy:CanSenseAdjacentRival({sense=5},{sense=10,state='ACTIVE'}))
            assert(not policy:CanSenseAdjacentRival({sense=4},{sense=10,state='ACTIVE'}))
            _ExplorationPartyHpDomainLogic={BuildPartyHpPlan=function(_,p)return {ok=true,averagePercent=p.hp}end}
            local journal=_ExplorationJournalDomainLogic
            assert(journal:CaptureCondition({hp=71}).health=='HEALTHY')
            assert(journal:CaptureCondition({hp=70}).health=='WORN')
            assert(journal:CaptureCondition({hp=31}).health=='WORN')
            assert(journal:CaptureCondition({hp=30}).health=='EXHAUSTED')
            local party={};local delta=_ExplorationResourceDeltaDomainLogic
            for i=1,130 do delta:Record(party,'SUPPLY',i,i+1)end
            assert(#party.resourceDeltas==128 and party.resourceDeltas[1].sequence==3)
            assert(party.resourceDeltas[128].sequence==130)
        ''')

if __name__=='__main__':unittest.main(verbosity=2)
