"""Settlement replay preserves earned entitlement rather than current policy.

Authored bracket/reconciliation/league advance execute against JSON copies.
Reward policy is an explicit changing port; no native data or Maker is used.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class ChampionsFrozenReward(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        cls.h.load_class('ChampionsBracketDomainLogic')
        cls.h.load_class('ChampionsMatchDomainLogic', {'ReconcileLeagueSettlement'})
        cls.h.load_class('ChampionsSeasonDomainLogic', {'AdvanceLeague'})

    def setUp(self):
        self.lua.execute('''
            policyReads=0
            currentTier='TIER_FINAL_NEW'
            _ChampionsLeaguePolicyLogic={GetRuleInteger=function(_,key)
                return assert(({MATCH_PLAYER_COUNT=6,PRELIM_MATCH_LIMIT=3,MAIN_MATCH_LIMIT=3,
                    FINALS_MATCH_LIMIT=1,PRELIM_QUALIFY_RANK_MAX=3,MAIN_QUALIFY_RANK_MAX=3})[key],key)
            end,GetRewardTier=function() policyReads=policyReads+1;return currentTier end}
            _ChampionsRegistrationDomainLogic={GetLeagueEntrants=function() return {'A','B'} end}
            old={schemaVersion=5,league='TRACK_A',ownerToken='OWNER_A',registrationId='A',
                finalsMatchesPlayed=1,finalPlacement=1,settledStageId='FINALS',settledPlacement=1,
                settledRewardTier='TIER_FINAL_1ST',paidReceipt='old-paid-receipt',unknownLegacy={keep=true}}
            pending={schemaVersion=5,league='TRACK_A',ownerToken='OWNER_B',registrationId='B',
                finalsMatchesPlayed=1,finalPlacement=2,settledStageId='',settledPlacement=0,settledRewardTier=''}
            season={schemaVersion=5,seasonId='C8',registrations={schemaVersion=6,A=old,B=pending},
                appliedOps={schemaVersion=1,receipt='registration-receipt'},
                schedule={registrationEndsAtUtcMs=100,preliminaryEndsAtUtcMs=200,mainEndsAtUtcMs=300,
                    finalsEndsAtUtcMs=400,endsAtUtcMs=500},
                leagueStates={TRACK_A={state='SETTLED',completedStages={}}}}
        ''')

    def test_direct_settlement_retry_does_not_reprice_existing_entitlement(self):
        before = json.loads(self.lua.eval('_HttpService:JSONEncode(old)'))
        self.lua.execute('''
            local resolved=_ChampionsBracketDomainLogic:ResolveSettledReward(old,'TRACK_A')
            assert(resolved.rewardTier=='TIER_FINAL_1ST' and resolved.stageId=='FINALS' and resolved.placement==1)
            assert(policyReads==0,'frozen entitlement consulted mutable reward policy')
        ''')
        self.assertEqual(before, json.loads(self.lua.eval('_HttpService:JSONEncode(old)')))

    def test_missing_legacy_settled_flag_freezes_only_unsettled_registration(self):
        self.lua.execute('''
            season=_HttpService:JSONDecode(_HttpService:JSONEncode(season))
            local advanced=_ChampionsSeasonDomainLogic:AdvanceLeague(season,'TRACK_A',1000,false)
            assert(advanced.changed and season.leagueStates.TRACK_A.completedStages.SETTLED)
            assert(season.registrations.A.settledRewardTier=='TIER_FINAL_1ST','old entitlement repriced')
            assert(season.registrations.B.settledRewardTier=='TIER_FINAL_NEW')
            assert(season.registrations.A.paidReceipt=='old-paid-receipt' and season.registrations.A.unknownLegacy.keep)
            assert(season.appliedOps.receipt=='registration-receipt' and policyReads==1)
        ''')
        saved = json.loads(self.lua.eval('_HttpService:JSONEncode(season)'))
        self.lua.execute('''
            season=_HttpService:JSONDecode(_HttpService:JSONEncode(season))
            currentTier='TIER_FINAL_CHANGED_AGAIN'
            _ChampionsMatchDomainLogic:ReconcileLeagueSettlement(season,'TRACK_A')
            _ChampionsSeasonDomainLogic:AdvanceLeague(season,'TRACK_A',1000,false)
            assert(policyReads==1,'settlement replay recalculated frozen rewards')
        ''')
        self.assertEqual(saved, json.loads(self.lua.eval('_HttpService:JSONEncode(season)')))

    def test_preview_remains_current_and_does_not_change_frozen_entitlement(self):
        self.lua.execute('''
            local preview=_ChampionsBracketDomainLogic:ResolvePreviewReward(old,'TRACK_A')
            assert(preview.rewardTier=='TIER_FINAL_NEW')
            assert(old.settledRewardTier=='TIER_FINAL_1ST' and old.paidReceipt=='old-paid-receipt')
        ''')

    def test_completed_personal_claim_survives_retired_reward_tier_without_new_payment(self):
        self.h.load_class('ChampionsRewardDomainLogic')
        self.h.load_class('EntitlementStateDomainLogic')
        self.h.load_class('ResourceLedgerDomainLogic')
        self.lua.execute('''
            _MonetizationCatalogLogic={EnsureLoaded=function() return true end,
                GetWalletDefaults=function() return {} end,
                GetRuleInteger=function(_,key) assert(key=='CHAMPIONS_CLAIM_HISTORY_LIMIT');return 20 end,
                GetChampionsReward=function(_,tier)
                    return tier=='NEW_TIER' and {gold=999} or nil
                end}
            _ResourceLedgerCatalogLogic={GetStore=function(_,id) return id=='gold' and 'GOLD' or '' end}
            local paid={schemaVersion=4,dataVersion=17,gold=77,wallet={schemaVersion=1},
                appliedOps={schemaVersion=1,otherReceipt=true},convenience={schemaVersion=1,
                    monthlyPass={expiresAtUtcMs=0,lastDailyGrantDay=-1},cosmetics={schemaVersion=1},
                    champions={schemaVersion=1,titles={schemaVersion=1,oldTitle=true},
                        claims={schemaVersion=1,C8={league='TRACK_A',stageId='FINALS',placement=1,
                            rewardTier='RETIRED_TIER',titleId='oldTitle',operationId='original-paid',
                            claimedAtUtcMs=1,unknownEvidence={held=true}}},claimOrder={'C8'}}}}
            paid=_HttpService:JSONDecode(_HttpService:JSONEncode(paid))
            local before=_HttpService:JSONEncode(paid)
            local domain=_ChampionsRewardDomainLogic
            local retry=domain:GrantChampionsRewardState(paid,'C8','TRACK_A','FINALS',1,
                'RETIRED_TIER','original-paid',1000)
            assert(retry.ok and retry.duplicate and not retry.mutated,
                'completed claim depends on a retired current catalog row')
            assert(retry.titleId=='oldTitle' and retry.reward==nil)
            assert(_HttpService:JSONEncode(paid)==before,'retry changed wallet or completed evidence')
            -- A changed caller tier cannot substitute a new catalog payout for the stored claim.
            local changed=domain:GrantChampionsRewardState(paid,'C8','TRACK_A','FINALS',1,
                'NEW_TIER','original-paid',1000)
            assert(changed.ok and changed.duplicate and changed.reward==nil)
            assert(_HttpService:JSONEncode(paid)==before)
            local unpaid=copy(paid);unpaid.convenience.champions.claims.C8=nil
            local unpaidBefore=_HttpService:JSONEncode(unpaid)
            local blocked=domain:GrantChampionsRewardState(unpaid,'C8','TRACK_A','FINALS',1,
                'RETIRED_TIER','unpaid-claim',1000)
            assert(not blocked.ok and blocked.code=='CHAMPIONS_REWARD_TIER_INVALID')
            assert(_HttpService:JSONEncode(unpaid)==unpaidBefore)
            unpaid.convenience.champions.claimOrder=nil
            local granted=domain:GrantChampionsRewardState(unpaid,'C8','TRACK_A','FINALS',1,
                'NEW_TIER','new-paid',1000)
            assert(granted.ok and granted.mutated and not granted.duplicate and unpaid.gold==1076)
            assert(unpaid.convenience.champions.claims.C8.operationId=='new-paid')
            unpaid=_HttpService:JSONDecode(_HttpService:JSONEncode(unpaid))
            local saved=_HttpService:JSONEncode(unpaid)
            local repeated=domain:GrantChampionsRewardState(unpaid,'C8','TRACK_A','FINALS',1,
                'NEW_TIER','new-paid',2000)
            assert(repeated.ok and repeated.duplicate and not repeated.mutated)
            assert(_HttpService:JSONEncode(unpaid)==saved and unpaid.gold==1076)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
