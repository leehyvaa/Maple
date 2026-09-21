"""Production combat with a native unique plus inherited stages sharing MP."""
import unittest
import combat_evolution_deadline_regression as evolution_tests


class InheritedUniqueCombat(unittest.TestCase):
    def setUp(self):
        evolution_tests.CombatEvolutionDeadlineRegression.setUp(self)
        self.lua.execute('''
            function sharedFixture(native, inherited)
                setupDuel('PARTY',1000)
                first.uniqueSkillId=native first.uniqueSkillLevel=1
                first.inheritedUniqueSkillIds=inherited
                first.rangeCells=3
                _PlacementCombatManaLogic:Initialize(first)
                castContext={units=units,cues=cues,tick=1,rng=rng,decisionIntervalTicks=1,
                    pushCue=function(cue) table.insert(cues,cue) end,
                    setState=function(unit,state,untilTick) unit.state=state unit.stateUntil=untilTick end}
            end
            function castAt(tick)
                first.mp=3 castContext.tick=tick
                return _PlacementCombatManaLogic:TryCast(castContext,first)
            end
        ''')

    def test_all_forty_inheritable_stages_initialize_with_exact_identity(self):
        self.lua.execute('''
            for _,id in ipairs(_UniqueSkillEvolutionCatalogLogic:GetIds()) do
                for stage=1,4 do
                    local inherited=id..'_s'..stage
                    sharedFixture('unique_v2_vitality_s5',{inherited})
                    assert(#first.evolutions==2)
                    assert(first.evolutions[2].rule.stageSkillId==inherited)
                    assert(first.evolutions[2].rule.stage==stage)
                end
            end
            sharedFixture('unique_v2_vitality_s1',{'unique_v2_vitality_s1','unique_v2_frost_s5'})
            assert(#first.evolutions==1, 'duplicate exact IDs and inherited grade five are excluded')
        ''')

    def test_one_shared_mp_pool_rotates_successful_casts_and_skips_passives(self):
        self.lua.execute('''
            sharedFixture('unique_v2_vitality_s1',{'unique_v2_flurry_s1','unique_v2_gravity_s2'})
            assert(first.maxMp==3 and not first.uniquePassive)
            local ids={}
            for tick=1,3 do
                first.hp=100
                assert(castAt(tick))
                assert(first.mp==0 and first.evolution.rule.stageSkillId=='unique_v2_vitality_s1')
            end
            for _,cue in ipairs(cues) do if cue.type=='MANA_SKILL' then table.insert(ids,cue.skillId) end end
            assert(#ids==3)
            assert(ids[1]=='unique_v2_vitality_s1' and ids[2]=='unique_v2_gravity_s2' and ids[3]==ids[1])
        ''')

    def test_unmet_condition_seal_and_insufficient_mp_do_not_pay_or_advance(self):
        self.lua.execute('''
            sharedFixture('unique_v2_vitality_s1',{'unique_v2_gravity_s2'})
            first.hp=first.maxHp
            assert(castAt(1), 'full-health heal is skipped in favor of gravity')
            assert(first.evolutionCastCursor==1)
            first.statuses.MANA_SEAL={}
            assert(not castAt(2) and first.mp==3 and first.evolutionCastCursor==1)
            first.statuses.MANA_SEAL=nil first.mp=2
            assert(not _PlacementCombatManaLogic:TryCast(castContext,first))
            second.cell=nil first.mp=3
            assert(not _PlacementCombatManaLogic:TryCast(castContext,first))
            assert(first.mp==3 and first.evolutionCastCursor==1)
        ''')

    def test_native_passive_allows_inherited_active_and_all_passive_has_no_mp(self):
        self.lua.execute('''
            sharedFixture('unique_v2_flurry_s1',{'unique_v2_gravity_s2'})
            assert(not first.uniquePassive and first.maxMp==3 and castAt(1))
            sharedFixture('unique_v2_flurry_s1',{'unique_v2_bulwark_s1'})
            assert(first.uniquePassive and first.maxMp==0)
            assert(first.uniqueHasteBp>0 and first.physicalReductionBp>0)
        ''')

    def test_each_inherited_dot_ticks_and_owner_death_clears_all_queues(self):
        self.lua.execute('''
            sharedFixture('unique_v2_flurry_s1',{'unique_v2_ignition_s1','unique_v2_venom_s1'})
            second.hp=10000 second.maxHp=10000
            evolutionHit(0,false)
            assert(first.evolutions[2].owned[second.id].stacks==1)
            assert(first.evolutions[3].owned[second.id].stacks==1)
            local deadline=_UniqueSkillEvolutionCombatLogic:FindNextRelevantTick(first,0,10000)
            assert(deadline==_PlacementCombatManaLogic:SecondsToTicks(1))
            local before=second.hp
            _UniqueSkillEvolutionCombatLogic:Tick(units,cues,deadline,rng)
            assert(second.hp<before)
            local hit={}
            for _,cue in ipairs(cues) do if cue.type=='UNIQUE_EFFECT' then hit[cue.skillId]=true end end
            assert(hit.unique_v2_ignition_s1 and hit.unique_v2_venom_s1)
            first.alive=false first.hp=0
            _UniqueSkillEvolutionCombatLogic:Tick(units,cues,deadline+1,rng)
            for _,state in ipairs(first.evolutions) do assert(next(state.owned)==nil and #state.events==0) end
        ''')

    def test_multiple_resonance_stages_keep_separate_action_charge_and_replays(self):
        self.lua.execute('''
            sharedFixture('unique_v2_flurry_s1',{'unique_v2_resonance_s3','unique_v2_resonance_s4'})
            for i=2,3 do first.evolutions[i].charge=first.evolutions[i].rule.parameters.chargeMax end
            local skill={id='GENERAL_ATTACK',grade='COMMON',effect={kind='DAMAGE',coefficientBp=10000}}
            _UniqueSkillEvolutionCombatLogic:BeginAction(first,skill,1)
            assert(skill.evolutionActions.unique_v2_resonance_s3.evolutionBoostBp>0)
            assert(skill.evolutionActions.unique_v2_resonance_s4.evolutionReplayBp>0)
            assert(first.evolutions[2].charge==0 and first.evolutions[3].charge==0)
            first.resolvingSkill=skill
            local effect={kind='DAMAGE',coefficientBp=10000}
            _UniqueSkillEvolutionCombatLogic:ModifyDamage(first,effect)
            assert(effect.coefficientBp>10000)
            _UniqueSkillEvolutionCombatLogic:AfterHit(first,second,effect,units,cues,1,rng,100,0)
            assert(#first.evolutions[3].events==1)
            assert(first.evolution.rule.family=='flurry' and first.resolvingSkill==skill)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
