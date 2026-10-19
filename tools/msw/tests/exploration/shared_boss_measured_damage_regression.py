"""Actual hit/formula/shield application -> shared contribution; no Maker/full battle.

Only actors and an empty ledger are fixture inputs. No damage result or measured
event is injected, and no product method is replaced. TANK intentionally includes
absorbed damage; DAMAGE against the boss credits only its actual HP decrease.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.balance.power_host import PowerHost


class SharedBossMeasuredDamageTests(unittest.TestCase):
    def setUp(self):
        self.h = PowerHost(ROOT, gates={})
        self.h.load("HeadlessCombatHitPipelineLogic")
        self.h.load("HeadlessCombatDamageResolutionLogic")
        self.h.lua.execute("""
            function measuredFixture(bossHp)
                local ledger={P01={damage=0,healing=0,tanking=0},
                    P02={damage=0,healing=0,tanking=0}}
                local function actor(id,party,boss,hp,attack)
                    local unit={id=id,partyId=party,ownerPartyId=party,boss=boss,
                        team=boss and 'MONSTER' or 'PARTY',stableIndex=boss and 3 or 1,
                        alive=true,state='IDLE',hp=hp,maxHp=hp,attack=attack,magic=attack,
                        mp=0,maxMp=0,criticalBp=0,dodgeBp=0,physicalDodgeBp=0,
                        physicalReductionBp=0,magicReductionBp=0,vulnerableBp=10000,
                        rangeCells=1,hitIFrameTicks=2,stats={},modifiers={},statuses={},
                        shieldStacks={},evolutions={},contributionLedger=ledger,
                        basicSkill={id='fixture_basic',effect={damageType='PHYSICAL'}},
                        resolvingSkill={id='fixture_active',kind='ACTIVE',tags={}}}
                    _MonsterSkillV2CombatLogic:Initialize(unit)
                    return unit
                end
                local a=actor('P01:1','P01',false,100,10)
                local b=actor('P02:1','P02',false,100,500)
                b.stableIndex=2
                local boss=actor('BOSS','',true,bossHp,10)
                local units={a,b,boss}
                local resolve=function(cell) return _CombatGridGeometryLogic:Cell(cell) end
                _SharedBossCombatPolicyLogic:PlaceUnit(a,1,1,resolve)
                _SharedBossCombatPolicyLogic:PlaceUnit(b,2,1,resolve)
                _SharedBossCombatPolicyLogic:PlaceUnit(boss,0,1,resolve)
                boss.committedAttackPartyId='P01'
                local cues={}
                _HeadlessCombatResultLogic:ResetCueBudget()
                return a,b,boss,units,cues,ledger,{state=11,drawIndex=0}
            end
            function measuredHit(source,target,units,cues,rng,tick)
                _HeadlessCombatHitPipelineLogic:ApplyDirectHit(source,target,
                    {kind='DAMAGE',damageType='PHYSICAL',coefficientBp=10000,element='',
                        actionSkill={id='fixture_active',kind='ACTIVE',tags={}}},
                    units,{},cues,tick,rng,10000)
                for i=#cues,1,-1 do
                    local cue=cues[i]
                    if cue.type=='DAMAGE' and cue.tick==tick and cue.sourceId==source.id
                        and cue.targetId==target.id then return cue end
                end
                return nil
            end
            function measuredShield(unit,units,cues,rng)
                _HeadlessCombatVitalEffectLogic:ApplyBuffKindEffects(unit,unit,
                    {kind='ADD_SHIELD',amount=40,durationTicks=100},units,cues,0,rng,10000)
                assert(#unit.shieldStacks==1 and unit.shieldStacks[1].amount==40)
            end
        """)

    def tearDown(self):
        self.h.verify()
        self.assertEqual(self.h.adaptations, [])

    def test_overkill_credits_only_remaining_boss_hp_and_measured_threat(self):
        self.h.lua.execute("""
            local a,b,boss,units,cues,ledger,rng=measuredFixture(5)
            a.attack=500
            local cue=measuredHit(a,boss,units,cues,rng,1)
            assert(cue and cue.amount>5 and boss.hp==0)
            assert(ledger.P01.damage==5 and ledger.P02.damage==0)
            assert(boss.partyThreat.P01==5*_SharedBossCombatPolicyLogic:GetThreatRules().damage)
        """)

    def test_boss_shield_absorption_is_excluded_from_damage_contribution(self):
        self.h.lua.execute("""
            local a,b,boss,units,cues,ledger,rng=measuredFixture(100)
            measuredShield(boss,units,cues,rng)
            local blocked=measuredHit(a,boss,units,cues,rng,1)
            assert(blocked and blocked.absorbed>0 and blocked.amount==0 and boss.hp==100)
            assert(ledger.P01.damage==0 and (boss.partyThreat.P01 or 0)==0)
            local shieldLeft=boss.shieldStacks[1].amount
            a.attack=60
            local cue=measuredHit(a,boss,units,cues,rng,4)
            local hpLost=100-boss.hp
            assert(cue and cue.absorbed==shieldLeft and hpLost>0 and boss.hp>0)
            assert(boss.shieldStacks[1].amount==0 and boss.protectionDone==40)
            assert(ledger.P01.damage==hpLost and ledger.P02.damage==0)
            assert(boss.partyThreat.P01==hpLost*_SharedBossCombatPolicyLogic:GetThreatRules().damage)
        """)

    def test_partial_and_final_hits_attribute_each_partys_actual_hp_delta(self):
        self.h.lua.execute("""
            local a,b,boss,units,cues,ledger,rng=measuredFixture(100)
            local first=measuredHit(a,boss,units,cues,rng,1)
            local remaining=boss.hp
            assert(first and remaining>0 and remaining<100)
            assert(ledger.P01.damage==100-remaining)
            -- A different party can hit in the same tick; boss iframes are per party.
            local last=measuredHit(b,boss,units,cues,rng,1)
            assert(last and last.amount>remaining and boss.hp==0)
            assert(ledger.P02.damage==remaining)
            assert(ledger.P01.damage+ledger.P02.damage==100)
            _HeadlessCombatResultLogic:MarkDeaths(units,cues,1)
            _HeadlessCombatResultLogic:MarkDeaths(units,cues,2)
            local deaths=0
            for _,cue in ipairs(cues) do
                if cue.type=='DEATH' and cue.unitId==boss.id then deaths=deaths+1 end
            end
            assert(deaths==1 and boss.alive==false)
        """)

    def test_tanking_preserves_absorption_policy_and_rejects_neutral_party_hits(self):
        self.h.lua.execute("""
            local a,b,boss,units,cues,ledger,rng=measuredFixture(100)
            measuredShield(a,units,cues,rng)
            local shieldHit=measuredHit(boss,a,units,cues,rng,1)
            assert(shieldHit and shieldHit.absorbed>0 and a.hp==100)
            assert(ledger.P01.tanking==shieldHit.absorbed and ledger.P02.tanking==0)
            boss.attack=60
            local hit=measuredHit(boss,a,units,cues,rng,4)
            assert(hit and a.hp>0 and a.hp<100)
            assert(ledger.P01.tanking==100-a.hp+40)
            assert(ledger.P01.damage==0 and ledger.P02.damage==0)
            local hp,tanking=a.hp,ledger.P01.tanking
            assert(measuredHit(b,a,units,cues,rng,7)==nil)
            assert(a.hp==hp and ledger.P01.tanking==tanking and ledger.P02.damage==0)
        """)


if __name__ == "__main__":
    unittest.main()
