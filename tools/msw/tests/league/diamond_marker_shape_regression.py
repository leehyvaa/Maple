"""Stored Diamond markers share one exact membership shape at every consumer.

Authored component/registration/requirement methods use copied host records;
ownership and native storage are explicit ports from the league fixture.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/league'))
import league_transaction_review as FIXTURE


class DiamondMarkerShape(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        FIXTURE.LeagueTransactionReview.setUpClass()
        cls.h, cls.lua = FIXTURE.LeagueTransactionReview.harness, FIXTURE.LeagueTransactionReview.lua
        cls.h.load_class('LeagueRivalRosterLogic', {'NeedsDiamondRegistration', 'HasDiamondMemberIds', 'DiamondSideSize',
                                                    'DiamondGameCount', 'IsFormation', 'UnionMemberIds'})
        cls.h.load_class('DiamondLeagueRegistrationLogic', {'HasUsableMarker', 'IsRequired'})

    def setUp(self):
        FIXTURE.LeagueTransactionReview().setUp()
        self.lua.execute('''
            local original=_LeagueCatalogLogic.GetRuleInteger
            _LeagueCatalogLogic.GetRuleInteger=function(self,key)
                if key=='ROSTER_SIZE' then return 3 end
                return original(self,key)
            end
            local originalTier=_LeagueCatalogLogic.GetTier
            _LeagueCatalogLogic.GetTier=function(self,id)
                if id=='DIAMOND' then return {tierId='DIAMOND',battleSize=5,roundsToWin=2} end
                return originalTier and originalTier(self,id) or nil
            end
            _PlacementCombatGridLogic=_PlacementCombatGridLogic or {CellCount=56,Columns=8,TeamColumns=4,
                IsReserved=function(_,cell) return (cell-1)%8>=4 end}
            domains={characters={FindCharacter=function(_,id)
                if id=='C1' or id=='C2' or id=='C3' or id=='C4' or id=='C5' then return {characterId=id,retired=false} end
                return nil
            end}}
        ''')

    def test_future_and_corrupt_marker_is_rejected_without_paid_write_or_replacement(self):
        for bad in ('false', "'broken'", '{schemaVersion=99,memberIds={"C1","C2","C3"},setupComplete=true}',
                    '{schemaVersion=1,memberIds=false}', '{schemaVersion=1,setupComplete="true"}'):
            with self.subTest(marker=bad):
                self.setUp()
                self.lua.execute('''
                    local data=_HttpService:JSONDecode(league:BuildDefaultPayload())
                    data.diamondRoster=''' + bad + '''
                    local raw=_HttpService:JSONEncode(data)
                    league:Hydrate(raw)
                    local beforeWallet=resources.PayloadJson
                    assert(league:GetData()==nil and not league:ValidatePayload(),'invalid marker admitted to mutable account')
                    assert(not purchase('invalid-marker-recharge').ok)
                    assert(league.PayloadJson==raw and resources.PayloadJson==beforeWallet and #writes==0)
                ''')

    def test_duplicate_and_sparse_members_require_reselection_at_both_consumers(self):
        self.lua.execute('''
            for _,ids in ipairs({{'C1','C1','C3'},{'C1','C2',''}}) do
                local marker={schemaVersion=1,memberIds=ids,setupComplete=true}
                local data={season={tierId='DIAMOND'},diamondRoster=marker}
                assert(_DiamondLeagueRegistrationLogic:IsRequired(data),'invalid member IDs bypassed registration')
                assert(not _DiamondLeagueRegistrationLogic:HasUsableMarker(domains,marker))
            end
            local ids={'C1','C2','C3'};ids[2]=nil
            assert(#ids==3)
            local marker={schemaVersion=1,memberIds=ids,setupComplete=true}
            assert(_DiamondLeagueRegistrationLogic:IsRequired({season={tierId='DIAMOND'},diamondRoster=marker}))
            assert(not _DiamondLeagueRegistrationLogic:HasUsableMarker(domains,marker),'sparse marker considered publishable')
            assert(marker.memberIds==ids and marker.setupComplete and ids[3]=='C3')
        ''')

    def test_valid_and_incomplete_legacy_markers_preserve_ids_receipts_and_readiness(self):
        # 2026-10-23 duel contract: a usable marker is one formation per Diamond game (5 members plus cells each).
        # Pre-revamp three-member markers still load with ids and receipts intact but must re-register.
        self.lua.execute('''
            for _,ids in ipairs({{}, {'C1'}, {'C1','C2','C3'}, {'C1','C2','C3','C4','C5'}}) do
                local data=_HttpService:JSONDecode(league:BuildDefaultPayload())
                data.diamondRoster={memberIds=ids,setupComplete=#ids>=3,publicationPending=true,
                    formations=#ids==5 and {{memberIds=ids,cells={1,9,17,25,33}},{memberIds=ids,cells={1,9,17,25,33}},
                        {memberIds=ids,cells={1,9,17,25,33}}} or nil,
                    registeredActionId='old-register',legacyReceipt={operationId='old-marker-receipt'}}
                local raw=_HttpService:JSONEncode(data);league:Hydrate(raw)
                local loaded=league:GetData();assert(loaded and league:ValidatePayload())
                assert(loaded.diamondRoster.registeredActionId=='old-register')
                assert(loaded.diamondRoster.legacyReceipt.operationId=='old-marker-receipt')
                local state={season={tierId='DIAMOND'},diamondRoster=loaded.diamondRoster}
                assert(_DiamondLeagueRegistrationLogic:IsRequired(state)==(#ids~=5))
                assert(_DiamondLeagueRegistrationLogic:HasUsableMarker(domains,loaded.diamondRoster)==(#ids==5))
                league:Store(loaded);league:Hydrate(league.PayloadJson)
                assert(league:GetData().diamondRoster.memberIds[#ids]==ids[#ids])
            end
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
