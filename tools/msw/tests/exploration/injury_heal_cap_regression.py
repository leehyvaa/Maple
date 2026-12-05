"""In-dungeon injuries cap recovery: LIGHT at 80% and HEAVY at 50% of max HP; the healing spring is exempt."""
import csv
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness
DATA = ROOT / 'RootDesk/MyDesk/Data/Catalogs'


def numeric_rules():
    with (DATA / 'ExplorationNumericRuleData.csv').open(encoding='utf-8-sig', newline='') as f:
        return {r['ruleId']: int(float(r['value'])) for r in csv.DictReader(f) if r['value']}


class InjuryHealCapRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ('ExplorationPartyHpDomainLogic', 'DungeonEventLogic', 'AutoExplorationPartyIdentityLogic'):
            self.h.load_class(name)
        self.h.load_class('CombatManaStateLogic', {'TickPassives'})
        self.h.load_class('HeadlessCombatVitalEffectLogic', {'GetHealCeilingHp'})
        self.lua = self.h.lua
        self.lua.globals().rules = self.lua.table_from(numeric_rules())
        self.lua.execute('''
            _ExplorationRuleCatalogLogic={GetInteger=function(_,key) return rules[key] end}
            _AsyncSnapshotLogic={CopyValue=function(_,v) return copy(v) end}
            _FixedPointMathLogic={BasisPointsFull=function() return 10000 end,
                BasisPointsPerPercent=function() return 100 end}
            _DungeonExplorationRulesLogic={ApplyPartyHpDeltaBp=function(_,p,delta)
                return _ExplorationPartyHpDomainLogic:ApplyPartyHpDeltaBp(p,delta) end}
            function party(hp)
                return {partyId='p',snapshots={{characterId='n',injurySeverity='NONE'},
                    {characterId='l',injurySeverity='LIGHT'},{characterId='h',injurySeverity='HEAVY'}},
                    memberHpBp={schemaVersion=2,n=hp.n,l=hp.l,h=hp.h}}
            end
        ''')

    def test_rest_and_event_heals_stop_at_the_ceiling_without_lowering_higher_hp(self):
        self.lua.execute('''
            local p=party({n=2000,l=2000,h=2000})
            assert(_ExplorationPartyHpDomainLogic:ApplyPartyHpDeltaBp(p,10000).ok)
            assert(p.memberHpBp.n==10000 and p.memberHpBp.l==8000 and p.memberHpBp.h==5000)
            p=party({n=9000,l=9000,h=7000})
            assert(_ExplorationPartyHpDomainLogic:ApplyPartyHpDeltaBp(p,500).ok)
            assert(p.memberHpBp.n==9500 and p.memberHpBp.l==9000 and p.memberHpBp.h==7000)
            assert(_ExplorationPartyHpDomainLogic:ApplyPartyHpDeltaBp(p,-1000).ok)
            assert(p.memberHpBp.l==8000 and p.memberHpBp.h==6000)
            assert(_ExplorationPartyHpDomainLogic:ApplyPartyHpDeltaBp(p,3000).ok)
            assert(p.memberHpBp.l==8000 and p.memberHpBp.h==6000)
        ''')

    def test_defeat_floor_and_battle_result_respect_the_ceiling(self):
        self.lua.execute('''
            local p=party({n=1000,l=1000,h=1000})
            assert(_ExplorationPartyHpDomainLogic:ApplyMemberHpFloor(p,9000).ok)
            assert(p.memberHpBp.n==9000 and p.memberHpBp.l==8000 and p.memberHpBp.h==5000)
            p=party({n=4000,l=4000,h=4000})
            local battle={partyStates={{characterId='n',hpBp=9000},{characterId='l',hpBp=9000},
                {characterId='h',hpBp=3000}}}
            assert(_ExplorationPartyHpDomainLogic:ApplyBattleResult(p,battle,nil).ok)
            assert(p.memberHpBp.n==9000 and p.memberHpBp.l==8000 and p.memberHpBp.h==3000)
        ''')

    def test_potion_heals_one_member_revives_and_keeps_the_ceiling(self):
        # Healing potion (2026-10-24): one chosen member, 0 HP stands up, injury ceilings still hold.
        self.lua.execute('''
            local hp=_ExplorationPartyHpDomainLogic
            local p=party({n=0,l=6000,h=6000})
            local r=hp:ApplyMemberHealBp(p,'n',5000)
            assert(r.ok and r.beforeBp==0 and r.afterBp==5000 and p.memberHpBp.n==5000)
            assert(p.memberHpBp.l==6000 and p.memberHpBp.h==6000)
            r=hp:ApplyMemberHealBp(p,'l',10000)
            assert(r.ok and r.afterBp==8000 and p.memberHpBp.l==8000)
            r=hp:ApplyMemberHealBp(p,'h',10000)
            assert(r.ok and r.beforeBp==6000 and r.afterBp==6000 and p.memberHpBp.h==6000)
            assert(hp:ApplyMemberHealBp(p,'x',5000).code=='MEMBER_HP_UNKNOWN_CHARACTER')
            assert(hp:ApplyMemberHealBp(p,'n',0).code=='MEMBER_HP_DELTA_INVALID')
        ''')

    def test_combat_snapshots_carry_the_ceiling_only_for_injured_members(self):
        self.lua.execute('''
            _ExplorationResourceDeltaDomainLogic={BuildEventCombatStatuses=function() return {} end,
                GetEventEffectBp=function() return 0 end}
            local p=party({n=5000,l=5000,h=5000})
            local built=_ExplorationPartyHpDomainLogic:BuildCombatSnapshots(p,nil)
            assert(built.ok)
            assert(built.snapshots[1].injuryHealCapBp==nil)
            assert(built.snapshots[2].injuryHealCapBp==8000 and built.snapshots[3].injuryHealCapBp==5000)
            assert(p.snapshots[2].injuryHealCapBp==nil)
        ''')

    def test_combat_ceiling_and_passive_regeneration(self):
        self.lua.execute('''
            local vital=_HeadlessCombatVitalEffectLogic
            assert(vital:GetHealCeilingHp({hp=300,maxHp=1000})==1000)
            assert(vital:GetHealCeilingHp({hp=300,maxHp=1000,injuryHealCapBp=5000})==500)
            assert(vital:GetHealCeilingHp({hp=700,maxHp=1000,injuryHealCapBp=5000})==700)
            _CombatStatusLogic={Expire=function() end,RefreshLinked=function() end}
            _HeadlessCombatResultLogic={PushCue=function() end}
            local unit={id='u',alive=true,hp=450,maxHp=1000,injuryHealCapBp=5000,
                nextPassiveHealTick=1,passiveHealInterval=1,passiveHealAmount=100}
            _CombatManaStateLogic:TickPassives({unit},{},1)
            assert(unit.hp==500,'passive heal crossed the HEAVY ceiling: '..unit.hp)
            _CombatManaStateLogic:TickPassives({unit},{},2)
            assert(unit.hp==500)
        ''')

    def test_healing_spring_restores_full_hp_and_cures_the_injury(self):
        self.lua.execute('''
            local p=party({n=2000,l=2000,h=2000})
            local run={playerPartyId='p',parties={p=p}}
            assert(_DungeonEventLogic:RecoverPartyFully(run,p).ok)
            assert(p.memberHpBp.n==10000 and p.memberHpBp.l==10000 and p.memberHpBp.h==10000)
            assert(p.snapshots[2].injurySeverity=='NONE' and p.snapshots[3].injurySeverity=='NONE')
            assert(_ExplorationPartyHpDomainLogic:ApplyPartyHpDeltaBp(p,-5000).ok)
            assert(_ExplorationPartyHpDomainLogic:ApplyPartyHpDeltaBp(p,5000).ok and p.memberHpBp.h==10000)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
