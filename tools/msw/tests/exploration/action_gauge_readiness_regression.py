"""Actual gauge preparation and server-clock deferral; detached runs, no persistence."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class ActionGaugeReadiness(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('ManualExplorationRunDomainLogic', {'PrepareActionGauge', 'AdvanceDungeonTick'})
        self.h.load_class('ManualExplorationPartyDomainLogic', {'IsGaugeFrozen'})
        self.h.load_class('SharedBossEncounterDomainLogic', {'IsEnabled', 'HasActiveEncounter', 'IsPlayerCombatActive'})
        self.h.lua.execute('''
            domain=_ManualExplorationRunDomainLogic
            _DimensionalInvasionDomainLogic={HasPendingPlayerBattle=function()return false end}
            run={elapsedTicks=157,state='ACTIVE',clock={drive=true,inAuthorityAdvance=false},
                rules={bossCombatMode='SHARED_INCREMENTAL_V1'},playerPartyId='P01',
                parties={P01={partyId='P01',state='ACTIVE',bossEngaged=true}},
                environment={bossEncounters={main={state='ENGAGED',participantsByParty={P01={active=true}}}}}}
            party={partyId='P05',actionGauge=99,gaugeFrozenUntilTick=168}
            calls=0
            local advance=domain.AdvanceDungeonTick
            domain.AdvanceDungeonTick=function(self,r) calls=calls+1;return advance(self,r) end
        ''')

    def test_deferred_server_clock_returns_immediately_without_a_false_ok_code(self):
        self.h.lua.execute('''
            local result=domain:PrepareActionGauge(run,party)
            assert(not result.ok and not result.ready and result.code=='ACTION_GAUGE_DEFERRED')
            assert(calls==1,'a deferred clock was spun to the guard limit: '..calls)
            assert(run.elapsedTicks==157 and party.actionGauge==99 and party.gaugeFrozenUntilTick==168)
        ''')

    def test_full_but_frozen_gauge_cannot_authorize_an_action(self):
        self.h.lua.execute('''
            party.actionGauge=100
            local result=domain:PrepareActionGauge(run,party)
            assert(not result.ok and not result.ready and result.code~='OK' and calls==1)
        ''')

    def test_ready_unfrozen_party_needs_no_clock_advance(self):
        self.h.lua.execute('''
            party.actionGauge=100;party.gaugeFrozenUntilTick=157
            local result=domain:PrepareActionGauge(run,party)
            assert(result.ok and result.ready and result.code=='OK' and calls==0)
        ''')

    def test_guard_exhaustion_reports_not_ready(self):
        self.h.lua.execute('''
            domain.AdvanceDungeonTick=function()calls=calls+1;return {ok=true}end
            local result=domain:PrepareActionGauge(run,party)
            assert(not result.ok and not result.ready and result.code=='ACTION_GAUGE_NOT_READY')
            assert(calls==_ExplorationRuleCatalogLogic:GetInteger('MANUAL_ACTION_GAUGE_GUARD'))
        ''')

    def test_ordinary_clock_still_waits_until_freeze_expires(self):
        self.h.lua.execute('''
            party.actionGauge=100;party.gaugeFrozenUntilTick=160
            domain.AdvanceDungeonTick=function(_,r) calls=calls+1;r.elapsedTicks=r.elapsedTicks+1;return {ok=true}end
            local result=domain:PrepareActionGauge(run,party)
            assert(result.ok and result.ready and calls==3 and run.elapsedTicks==160)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
