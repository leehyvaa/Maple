import copy,json,unittest
from pathlib import Path
from tools.msw.balance.power_skill_iterative import STATE,numeric_candidate,assert_preserved,strength_paths,install_arena_boundary
from tools.msw.balance.power_calibration_host import CalibrationHost
from tools.msw.balance.power_balance_design import BalanceDesign
from tools.msw.balance.power_skill_quick import install_inspection_boundary

ROOT=Path(__file__).resolve().parents[4]

class NumericConstraintTests(unittest.TestCase):
    def setUp(self):
        STATE['contract']=json.loads((ROOT/'schemas/skill_effect_contract.json').read_text())

    def target(self):
        row={'skillId':'skill_monster_fixture','kind':'ACTIVE','grade':'EPIC','selector':'NEAREST_ENEMY','cooldownSec':'10',
             'parametersJson':json.dumps({'coefficientBp':7000,'cooldownSec':10,'v2':{'coefficientBp':7000,'hits':3,'targets':2,
                 'ops':[{'op':'CONTROL','kind':'STUN','sec':.4}], 'radius':2,'element':'FIRE'}})}
        return {'id':row['skillId'],'kind':'slot','row':row}

    def test_damage_changes_without_hit_count_or_operation_changes(self):
        target=self.target();candidate=numeric_candidate(target,target['row'],factor=2)
        p=json.loads(candidate['parametersJson']);self.assertEqual(p['v2']['coefficientBp'],14000)
        self.assertEqual(p['v2']['hits'],3);self.assertEqual(p['v2']['ops'],json.loads(target['row']['parametersJson'])['v2']['ops'])
        self.assertEqual(p['v2']['radius'],2)

    def test_cooldown_bounds_use_original_not_previous_round(self):
        target=self.target();original=copy.deepcopy(target['row'])
        target['row']=numeric_candidate(target,original,cd_factor=.5)
        self.assertEqual(float(numeric_candidate(target,original,cd_factor=.5)['cooldownSec']),5)
        target['row']=numeric_candidate(target,original,cd_factor=8)
        self.assertEqual(float(target['row']['cooldownSec']),20)

    def test_disabled_unique_features_and_counts_stay_disabled(self):
        row={'familyId':'flurry','stageSkillId':'unique_v2_flurry_s1','stage':'1','activationMode':'PASSIVE',
             'parametersJson':json.dumps({'hasteBp':800,'comboHasteBp':0,'comboMax':5,'echoEvery':3,'echoBp':0,'cloneBp':0,'cooldownSec':10})}
        target={'kind':'unique','family':'flurry','row':row};candidate=numeric_candidate(target,row,factor=8,cd_factor=.1)
        p=json.loads(candidate['parametersJson']);self.assertEqual(p['echoBp'],0);self.assertEqual(p['echoEvery'],3)
        self.assertEqual(p['comboMax'],5);self.assertEqual(p['cooldownSec'],5)

    def test_mechanic_change_is_rejected(self):
        original=self.target()['row'];bad=copy.deepcopy(original);p=json.loads(bad['parametersJson']);p['v2']['hits']=2
        bad['parametersJson']=json.dumps(p)
        with self.assertRaises(ValueError):assert_preserved(original,bad,'slot')

    def test_no_replay_boundary_keeps_all_returned_combat_metrics_and_proc_state(self):
        full,bench=CalibrationHost(ROOT),CalibrationHost(ROOT)
        install_inspection_boundary(full,publish=True);install_arena_boundary(bench)
        design=BalanceDesign(full)
        for identifier in ['skill_monster_mon_orange_mushroom','skill_monster_boss_leviathan','unique_v2_flurry_s5','unique_v2_venom_s5']:
            target=next(t for t in design.targets if t['id']==identifier)
            left,right=design.pair(target,'physical',20,'solo')
            for mode in [1,3]:
                self.assertEqual(bench.duel(left,right,556788,mode,[left,right]),full.duel(left,right,556788,mode,[left,right]))
        proc=bench.load('CombatInspectionProjectionLogic')['Proc'];source=bench.table({'id':'test'})
        cue=proc(bench.load('CombatInspectionProjectionLogic'),bench.table([]),1,source,source,'test',3)
        self.assertEqual(source.inspectionProcSequence,1);self.assertEqual(cue.beforeStacks,3)

if __name__=='__main__':unittest.main()
