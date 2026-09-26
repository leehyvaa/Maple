"""Statistical and source-connected contracts of the expanded power study."""
import copy
import gzip
import tempfile
import unittest
from pathlib import Path

from tools.msw.balance.power_host import PowerHost
from tools.msw.balance.power_sampling import Designer,default_config,fingerprint,stats_for
from tools.msw.balance.power_statistics import BOOTSTRAPS,aggregate,effect_rows,outliers,identify
from tools.msw.balance.power_study import ROOT,checked_snapshot,validate_config,load_task,write,sha,compare


def effect(context,value,*,kind='stat',key='str:5',mode='1v1',grade='5',promotion=0):
    return {'context_id':context,'points':value,'bootstrap':[value]*BOOTSTRAPS,
            'mode':mode,'kind':kind,'key':key,'grade':grade,'label':key,'promotion':promotion,
            'style':'physical','profile':'balanced','current_points':10,'score_delta_pp':0}


class StudyStatisticsTests(unittest.TestCase):
    def test_context_weighting_does_not_overweight_many_chains(self):
        rows=[effect('a',10),effect('b',30)]
        result=aggregate(rows,'x')
        repeated=aggregate([effect('a',10)]*20+[effect('b',30)],'x')
        self.assertEqual(result['mean_points'],20)
        self.assertEqual(repeated['mean_points'],20)
        self.assertEqual(repeated['contexts'],2)

    def test_missing_and_flat_are_not_zero(self):
        result=aggregate([effect('a',None),effect('b',30)],'x')
        self.assertEqual(result['coverage'],.5)
        self.assertEqual(result['mean_points'],30)
        self.assertEqual(result['status'],'LOW_COVERAGE')
        self.assertEqual(identify([100,200,300],[[.5,.5,.5]]),(None,'FLAT_CURVE'))

    def test_additive_four_arm_effect_has_zero_synergy(self):
        context={'id':'x','promotion':2,'style':'magic','profile':'balanced','background_count':0,
                 'effects':[{'id':'x:ab','context_id':'x','kind':'synergy','key':'ab','grade':'PAIR',
                 'units':1,'terms':[['ab',1],['a',-1],['b',-1],['zero',1]]}]}
        arms={k:{'power':p,'bootstrap':[p]*BOOTSTRAPS,'current_power':p,'curves':[[.5,.2]]}
              for k,p in [('zero',100),('a',130),('b',150),('ab',180)]}
        row=effect_rows(context,arms,1)[0]
        self.assertEqual(row['points'],0)
        self.assertTrue(all(v==0 for v in row['bootstrap']))

    def test_deduplicated_outlier_requires_repetition_and_modes(self):
        rows=[]
        for mode in ['1v1','3v3']:
            for i in range(8):
                for key,value in [('high',200),('a',20),('b',20),('c',20)]:
                    rows.append(effect(str(i),value,kind='skill',key=key,mode=mode,grade='COMMON'))
        found={r['key']:r for r in outliers(rows)}
        self.assertEqual(found['high']['status'],'CROSS_MODE_REPEATED')
        self.assertEqual(len([r for r in found.values() if r['key']=='high']),1)
        small=outliers([r for r in rows if int(r['context_id'])<3])
        self.assertTrue(all(r['status']=='NOT_REPEATED' for r in small))

    def test_two_weapon_peers_can_show_repeated_pair_gap(self):
        rows=[effect(str(i),value,kind='weapon',key=key,grade='5')
              for i in range(8) for key,value in [('sword',300),('staff',100)]]
        found=outliers(rows)
        self.assertTrue(all(r['comparison']=='PAIRWISE' for r in found))
        self.assertTrue(all(r['status']=='CONTEXT_DEPENDENT' for r in found))


class StudyDesignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.host=PowerHost(ROOT,verify_each_snapshot=False)
        cls.config=default_config(item_contexts=6,seeds=[2701,2702])
        cls.plan=Designer(cls.host,cls.config).plan()

    def test_deterministic_diverse_sampling_and_budget(self):
        repeated=Designer(self.host,self.config).plan()
        self.assertEqual(fingerprint(self.plan),fingerprint(repeated))
        self.assertEqual(len(self.plan['contexts']),30)
        self.assertEqual({c['promotion'] for c in self.plan['contexts']},set(range(5)))
        self.assertGreaterEqual(len({c['profile'] for c in self.plan['contexts']}),5)
        for profile in ['balanced','strength','intellect','survivor','skirmisher']:
            self.assertEqual(sum(stats_for(13,profile).values()),78)

    def test_every_generated_loadout_is_legal_and_preserved(self):
        for ctx in self.plan['contexts']:
            for key,build in ctx['builds'].items():
                with self.subTest(context=ctx['id'],build=key):checked_snapshot(self.host,build)
        self.host.verify()

    def test_counts_are_multiple_chains_with_exactly_one_added_skill(self):
        chains=set()
        for ctx in self.plan['contexts']:
            for e in ctx['effects']:
                if e['kind']!='count_step':continue
                a,b=[ctx['builds'][k]['character']['skillSlots'] for k,_ in e['terms']]
                self.assertEqual(sum(bool(v) for v in a.values())-sum(bool(v) for v in b.values()),1)
                self.assertTrue({v for v in b.values() if v}<={v for v in a.values() if v})
                chains.add((ctx['id'],e['chain']))
        self.assertEqual(len(chains),len(self.plan['contexts'])*self.config['chains'])

    def test_all_items_covered_and_ultimate_only_legal_contexts(self):
        effects=[(c,e) for c in self.plan['contexts'] for e in c['effects']]
        for kind,catalog_key in [('weapon','weapons'),('skill','skills'),('unique','unique_stages')]:
            self.assertEqual(len({e['key'] for _,e in effects if e['kind']==kind}),self.plan['catalog_counts'][catalog_key])
        self.assertTrue(all(c['promotion']==4 for c,e in effects if e['kind']=='skill' and e['grade']=='ULTIMATE'))

    def test_weapon_steps_keep_everything_except_the_weapon_fixed(self):
        rows=[]
        for ctx in self.plan['contexts']:
            for e in ctx['effects']:
                if e['kind']!='weapon_step':continue
                a,b=[copy.deepcopy(ctx['builds'][key]) for key,_ in e['terms']]
                a['equipment'].pop('weapon',None);b['equipment'].pop('weapon',None)
                self.assertEqual(a,b)
                rows.append(e)
        self.assertEqual({int(r['grade']) for r in rows},set(range(1,11)))

    def test_synergy_keeps_slots_and_repeats_pairs_across_contexts(self):
        pairs={}
        for ctx in self.plan['contexts']:
            for e in ctx['effects']:
                if e['kind']!='synergy':continue
                both,a,b,zero=[ctx['builds'][key]['character']['skillSlots'] for key,_ in e['terms']]
                for slot in both:
                    self.assertEqual(both[slot],a[slot] or b[slot])
                    self.assertFalse(a[slot] and b[slot])
                    self.assertFalse(zero[slot])
                pairs.setdefault(e['key'],set()).add(ctx['id'])
        self.assertTrue(any(len(contexts)>=6 for contexts in pairs.values()))

    def test_config_rejects_duplicate_seeds_and_modes(self):
        for patch in [{'seeds':[1,1]},{'modes':[1,1]},{'scales':[1,1,2]},{'item_contexts':0}]:
            with self.assertRaises(ValueError):validate_config(default_config(**patch))

    def test_committed_task_tamper_is_not_silently_resumed(self):
        with tempfile.TemporaryDirectory() as temporary:
            p=Path(temporary)
            with gzip.open(p/'result.json.gz','wt',encoding='utf-8') as f:f.write('{"run_id":"r"}')
            (p/'matches.jsonl.gz').write_bytes(b'original')
            write(p/'COMMITTED.json',{'run_id':'r','files':{n:sha(p/n) for n in ['result.json.gz','matches.jsonl.gz']}})
            self.assertEqual(load_task(p,'r')['run_id'],'r')
            (p/'matches.jsonl.gz').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'changed'):load_task(p,'r')


if __name__=='__main__':unittest.main()
