"""Permanent encounter multipliers cover full hits and frozen periodic offense."""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class CombatEntryDamageRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ['CombatFormulaLogic', 'CombatElementKeyLogic', 'MasterDataValueLogic']:
            self.h.load_class(name)
        self.h.load_class('CombatDamageCalculationLogic', {'PopulateDamageDefenderScratch', 'ClearScratchTable', 'CaptureOffense'})
        data = ROOT / 'RootDesk/MyDesk/Data/Catalogs'
        with (data/'CombatFormulaData.csv').open(encoding='utf-8-sig') as stream:
            formula = {r['ruleId']: int(float(r['numberValue'])) for r in csv.DictReader(stream)}
        with (data/'CombatRuntimeRuleData.csv').open(encoding='utf-8-sig') as stream:
            runtime = {r['ruleId']: int(r['integerValue']) for r in csv.DictReader(stream) if r['integerValue']}
        self.h.lua.globals()._CombatDefinitionRepositoryLogic = self.h.lua.table_from({
            'GetCombatInteger': lambda _, key: formula[key]})
        self.h.lua.globals()._CombatRuntimeCatalogLogic = self.h.lua.table_from({
            'GetInteger': lambda _, key: runtime.get(key, formula.get(key))})
        self.h.lua.execute('''
            _CombatDamageCalculationLogic.GetTemporaryStatusValueBp=function() return 0 end
            function hit(kind,coefficient,flat,critical,done,taken)
                return _CombatFormulaLogic:ResolveDamage(
                    {attack=100,magic=100,criticalBp=0,entryDamageDoneBp=done},
                    {entryDamageTakenBp=taken},
                    {damageType=kind,coefficientBp=coefficient,flatDamage=flat,
                     forcedCriticalBp=critical,evolutionReflection=true},9999,9999).amount
            end
        ''')

    def test_full_physical_magic_true_and_critical_hit(self):
        self.h.lua.execute('''
            for _,kind in ipairs({'PHYSICAL','MAGICAL','TRUE'}) do
                assert(hit(kind,10000,100,nil,nil,nil)==200)
                assert(hit(kind,10000,100,nil,5000,nil)==100)
                assert(hit(kind,10000,100,nil,nil,15000)==300)
                assert(hit(kind,10000,100,20000,5000,15000)==300)
            end
        ''')

    def test_flat_periodic_damage_keeps_the_captured_multiplier(self):
        self.h.lua.execute('''
            local source={attack=100,magic=100,entryDamageDoneBp=5000}
            local captured=_CombatDamageCalculationLogic:CaptureOffense(source)
            source.entryDamageDoneBp=10000
            assert(captured.entryDamageDoneBp==5000)
            assert(hit('TRUE',0,100,nil,captured.entryDamageDoneBp,15000)==75)
        ''')

    def test_defender_projection_preserves_and_clears_the_entry_multiplier(self):
        self.h.lua.execute('''
            local scratch={oldKey=1}
            _CombatDamageCalculationLogic:PopulateDamageDefenderScratch(scratch,{entryDamageTakenBp=15000},0)
            assert(scratch.entryDamageTakenBp==15000 and scratch.oldKey==nil)
            _CombatDamageCalculationLogic:PopulateDamageDefenderScratch(scratch,{},0)
            assert(scratch.entryDamageTakenBp==nil)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
