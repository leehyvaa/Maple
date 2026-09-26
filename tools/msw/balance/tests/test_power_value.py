import copy
import gzip
import json
import tempfile
import unittest
from pathlib import Path
from tools.msw.balance.power_host import PowerHost
from tools.msw.balance.power_value import (ValueDesigner, configuration, validate_config,
    choose_candidate, blended, references, load_context)
from tools.msw.balance.power_study import sha
from tools.msw.balance.power_study import checked_snapshot
from tools.msw.balance.power_value_report import render

ROOT=Path(__file__).resolve().parents[4]


class ValueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.host=PowerHost(ROOT,verify_each_snapshot=False)
        cls.config=configuration();cls.config['stat_budgets']=[10]
        cls.designer=ValueDesigner(cls.host,cls.config)
        cls.plan=cls.designer.plan()

    def test_all_catalog_targets_and_four_candidates(self):
        targets=self.plan['targets']
        for kind,rows,key in [('skill',self.designer.d.skills,'skillId'),('weapon',self.designer.d.weapons,'templateId'),('unique',self.designer.d.uniques,'stageSkillId')]:
            self.assertEqual({r[key] for r in rows},{r['key'] for r in targets if r['kind']==kind})
        self.assertTrue(all(len(e['candidates'])==4 for c in self.plan['contexts'] for e in c['experiments']))

    def test_all_builds_are_source_legal(self):
        for ctx in self.plan['contexts']:
            for build in ctx['builds'].values():checked_snapshot(self.host,build)
        self.host.verify()

    def test_skill_solo_has_no_extra_slots(self):
        for ctx in self.plan['contexts']:
            for e in ctx['experiments']:
                if e['kind']!='skill':continue
                (after,_),(before,_)=e['solo']
                a,b=(ctx['builds'][k] for k in (after,before))
                self.assertEqual([e['key']],[v for v in a['character']['skillSlots'].values() if v])
                self.assertFalse(any(b['character']['skillSlots'].values()))

    def test_support_control_keeps_same_slots_and_only_removes_target(self):
        for ctx in self.plan['contexts']:
            for e in ctx['experiments']:
                if e['kind']!='skill':continue
                for candidate in e['candidates']:
                    after,before=(copy.deepcopy(ctx['builds'][k]) for k,_ in candidate['terms'])
                    after['character']['skillSlots']={k:('' if v==e['key'] else v) for k,v in after['character']['skillSlots'].items()}
                    self.assertEqual(after,before)
                    self.assertEqual(2,sum(bool(v) for v in before['character']['skillSlots'].values()))

    def test_unique_reference_is_equal_stage_one_and_coefficients_zero_sum(self):
        for ctx in self.plan['contexts']:
            for e in ctx['experiments']:
                for terms in [e['solo']]+[c['terms'] for c in e['candidates']]:
                    self.assertAlmostEqual(0,sum(v for _,v in terms))
                    if e['kind']=='unique':
                        self.assertEqual(11,len(terms))
                        self.assertTrue(all(ctx['builds'][k]['character']['equippedUniqueSkillId'].endswith('_s1') for k,_ in terms[1:]))

    def test_count_step_exactly_one_extra_skill(self):
        for ctx in self.plan['contexts']:
            for e in ctx['experiments']:
                if e['kind']!='count_step':continue
                for terms in [e['solo']]+[c['terms'] for c in e['candidates']]:
                    a,b=(ctx['builds'][k]['character']['skillSlots'] for k,_ in terms)
                    changed=[k for k in a if a[k]!=b[k]]
                    self.assertEqual(1,len(changed));self.assertFalse(b[changed[0]])

    def test_disjoint_training_validation_required(self):
        c=configuration();c['validation_seeds'][0]=c['train_seeds'][0]
        with self.assertRaises(ValueError):validate_config(c)

    def test_selection_uses_marginal_not_total_and_never_unknown(self):
        candidates=[{'index':0,'terms':[['a',1],['b',-1]]},{'index':1,'terms':[['c',1],['d',-1]]}]
        self.assertEqual(1,choose_candidate(candidates,{'a':1000,'b':990,'c':50,'d':10},1)['index'])
        self.assertEqual(0,choose_candidate(candidates,{'a':1000,'b':990,'c':None,'d':10},1)['index'])
        self.assertIsNone(choose_candidate(candidates,{'a':None,'b':990,'c':None,'d':10},1))

    def test_exact_70_30_and_no_clamping(self):
        self.assertEqual(130,blended(100,200));self.assertEqual(70,blended(100,0))
        self.assertIsNone(blended(100,None));self.assertEqual(-13,blended(-10,-20))

    def test_solo_is_training_floor_and_wins_ties(self):
        candidates=[{'index':-1,'terms':[['a',1],['b',-1]]},{'index':0,'terms':[['c',1],['d',-1]]}]
        self.assertEqual(-1,choose_candidate(candidates,{'a':20,'b':10,'c':110,'d':100},1)['index'])
        self.assertEqual(-1,choose_candidate(candidates,{'a':20,'b':10,'c':105,'d':100},1)['index'])

    def test_ladder_includes_unarmed_floor(self):
        refs=references(self.host,self.plan['contexts'][0],self.config,self.designer)
        self.assertEqual(sorted(set(refs['powers'])),refs['powers'])
        self.assertFalse(refs['anchors'][0][0]['equipmentBonuses'].get('weaponTemplateId'))

    def test_checkpoint_tampering_and_identity_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            self.assertIsNone(load_context(folder,'run'))
            with gzip.open(folder/'result.json.gz','wt',encoding='utf-8') as f:json.dump({'run_id':'run'},f)
            commit={'run_id':'run','files':{'result.json.gz':sha(folder/'result.json.gz')}}
            (folder/'COMMITTED.json').write_text(json.dumps(commit),encoding='utf-8')
            self.assertEqual('run',load_context(folder,'run')['run_id'])
            with self.assertRaises(ValueError):load_context(folder,'different')
            with (folder/'result.json.gz').open('ab') as f:f.write(b'changed')
            with self.assertRaises(ValueError):load_context(folder,'run')


if __name__=='__main__':unittest.main()
