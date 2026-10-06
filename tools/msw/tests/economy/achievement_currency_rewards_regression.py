"""Shipped achievement bundles through actual claims/ledger; native save and clock are host ports."""
import csv
import json
import unittest

import objective_claim_cycle_regression as fixture


class AchievementCurrencyRewards(unittest.TestCase):
    def setUp(self):
        fixture.ObjectiveClaimCycleRegression.setUp(self)

    def test_single_claim_pays_both_currencies_once_and_keeps_legacy_claims(self):
        self.lua.execute('''
            fixture(false,true,false)
            local data=achievements:GetData();data.facts.DUNGEON_CLEAR=50
            achievements:ReplaceData(data)
            progress:BuildSnapshot(owner)
            local first=progress:Claim(owner,'ACH_CLEAR_50','clear-50')
            assert(first.ok,tostring(first.code))
            assert(resources:GetData().gold==3500 and resources:GetData().wallet.expedition_token==500)
            assert(saveAttempts==1 and achievements:GetData().achievements.ACH_CLEAR_50.state=='CLAIMED')
            local before=resources.PayloadJson
            for _,action in ipairs({'clear-50','retry-with-new-id'}) do
                assert(not progress:Claim(owner,'ACH_CLEAR_50',action).ok)
                assert(resources.PayloadJson==before and saveAttempts==1)
            end
            -- The already claimed pre-update login achievement must not receive the new coin retroactively.
            assert(not progress:Claim(owner,'ACH_LOGIN_1','old-claim').ok)
            assert(resources.PayloadJson==before and saveAttempts==1)
            resources:Hydrate(resources.PayloadJson);achievements:Hydrate(achievements.PayloadJson)
            assert(not progress:Claim(owner,'ACH_CLEAR_50','after-reload').ok)
            assert(resources.PayloadJson==before and saveAttempts==1)
        ''')

    def test_bulk_claim_and_save_failure_preserve_currency_and_claim_atomicity(self):
        self.lua.execute('''
            fixture(false,true,false)
            local data=achievements:GetData();data.facts.DUNGEON_CLEAR=50
            achievements:ReplaceData(data);progress:BuildSnapshot(owner)
            local before=resources.PayloadJson;saveFails=true
            local failed=progress:ClaimAll(owner,'ACHIEVEMENT','bulk-fail')
            assert(not failed.ok and resources.PayloadJson==before)
            assert(achievements:GetData().achievements.ACH_CLEAR_10.state=='COMPLETABLE')
            assert(achievements:GetData().achievements.ACH_CLEAR_50.state=='COMPLETABLE')
            saveFails=false
            local result=progress:ClaimAll(owner,'ACHIEVEMENT','bulk-success')
            assert(result.ok and _HttpService:JSONDecode(result.payloadJson).claimed==2,
                tostring(result.code)..':'..tostring(result.payloadJson))
            assert(resources:GetData().gold==4500 and resources:GetData().wallet.expedition_token==600)
            assert(saveAttempts==2)
            before=resources.PayloadJson
            assert(progress:ClaimAll(owner,'ACHIEVEMENT','bulk-repeat').ok)
            assert(resources.PayloadJson==before and saveAttempts==2)
        ''')

    def test_catalog_has_exact_coin_steps_and_preserves_special_rewards(self):
        with (fixture.ROOT/'RootDesk/MyDesk/Data/Catalogs/ObjectiveDefinitionData.csv').open(
                encoding='utf-8-sig', newline='') as source:
            rows=list(csv.DictReader(source))
        groups={}
        for row in rows:
            if row['kind']=='ACHIEVEMENT' and row['enabled']=='true':
                groups.setdefault(row['parentObjectiveId'],[]).append(row)
        coins=[100,500,2000,3000,5000,10000]
        meso=[1000,3000,10000,30000,60000,100000,150000,250000,500000]
        self.assertEqual(sum(map(len,groups.values())),54)
        for group, series in groups.items():
            series.sort(key=lambda r: int(r['sortOrder']) if group=='LEAGUE' else int(r['targetValue']))
            for index,row in enumerate(series):
                items=json.loads(row['rewardJson'])['items']
                self.assertEqual(items['expedition_token'],coins[min(index,5)],row['objectiveId'])
                self.assertEqual(items['gold'],meso[index],row['objectiveId'])
                self.assertEqual((row['cycle'],row['repeatable']),('NONE','false'))
        by_id={r['objectiveId']:r for r in rows}
        self.assertEqual(json.loads(by_id['ACH_FIRST_NORMAL_ESCAPE']['rewardJson'])['items'][
            'skill_stone.skill_monster_mon_lava_fire_stone_ball'],1)
        self.assertEqual(json.loads(by_id['ACH_LEAGUE_DIAMOND']['rewardJson'])['items'][
            'engraving_refine_stone_free'],9)
        self.assertEqual(json.loads(by_id['DAILY_REWARD_60']['rewardJson']),
            {'items':{'expedition_token':100}})


if __name__=='__main__':
    unittest.main(verbosity=2)
