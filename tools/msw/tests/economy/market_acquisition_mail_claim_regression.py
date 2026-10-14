"""Won transfer-market members wait in the market mailbox until claimed (2026-10-10). Host Lua only.

SyncEntitlementsClaiming / WithAcquisitionMails are production bodies. Roster, wallet,
inventory, unit of work, shared ACK and reveal push are explicit fakes, so this does not
claim Maker DataStorage timing or the client mailbox UI.
"""
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools" / "msw"))

from mlua_test_harness import create_harness


class MarketAcquisitionMailClaimRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class("TransferMarketApplicationLogic", {
            "SyncEntitlements", "SyncEntitlementsClaiming", "SyncEntitlementBatch",
            "ProjectAfterEntitlements", "WithAcquisitionMails"})
        self.lua.execute(r'''
            app = _TransferMarketApplicationLogic
            acked, pushed, committed = {}, {}, 0
            _PersistenceDomainRegistryLogic = {ResourcesKey='Resources', CharactersKey='Characters', InventoryKey='Inventory'}
            _PersistenceUnitOfWorkLogic = {
                Begin=function() return {ok=true} end,
                Commit=function() committed = committed + 1; return {ok=true} end,
                Rollback=function() end,
            }
            capacityFull = false
            _CharacterMetaDomainLogic = {ValidateRosterCapacityData=function()
                if capacityFull then return {ok=false, code='ROSTER_CAPACITY_FULL'} end
                return {ok=true, code='OK'}
            end}
            _RecruitArrivalPresentationLogic = {PushArrivals=function(_, _, list)
                for _, c in ipairs(list) do table.insert(pushed, c.characterId) end
            end}
            _TransferMarketLogic = {CharacterDisplayName=function(_, c) return c.displayName end}
            _SystemTextCatalogLogic = {
                Get=function(_, key) return key end,
                Format=function(_, key, args) return key .. ':' .. args.characterName end,
            }
            app.AcknowledgeEntitlements = function(_, _, ids)
                for id, _ in pairs(ids) do table.insert(acked, id) end
                return {ok=true}
            end

            -- Roster fake mirrors ImportFromMarket's receipt idempotency (CharacterDataComponent).
            function newCharacters()
                local data = {characters={}, marketAcquisitionReceipts={}}
                local chars = {}
                function chars:GetData() return data end
                function chars:FindMarketAcquisitionReceipt(id) return data.marketAcquisitionReceipts[id] end
                function chars:FindMarketCharacterByAssetId(assetId)
                    for _, c in ipairs(data.characters) do if c.marketAssetId == assetId then return c end end
                    return nil
                end
                function chars:FindCharacter(id)
                    for _, c in ipairs(data.characters) do if c.characterId == id then return c end end
                    return nil
                end
                function chars:ImportFromMarket(character, assetId, entitlementId)
                    local receipt = data.marketAcquisitionReceipts[entitlementId]
                    if receipt ~= nil then return {ok=true, code='OK', mutated=false, duplicate=true, consumed=true,
                        characterId=receipt.characterId} end
                    local existing = chars:FindMarketCharacterByAssetId(assetId)
                    if existing ~= nil then
                        data.marketAcquisitionReceipts[entitlementId] = {characterId=existing.characterId}
                        return {ok=true, code='OK', mutated=true, duplicate=true, characterId=existing.characterId}
                    end
                    if character.invalid then return {ok=false, code='MARKET_CHARACTER_INVALID', mutated=false} end
                    local id = 'MARKET_' .. assetId
                    table.insert(data.characters, {characterId=id, marketAssetId=assetId})
                    data.marketAcquisitionReceipts[entitlementId] = {characterId=id}
                    return {ok=true, code='OK', mutated=true, characterId=id}
                end
                return chars
            end
            function newOwner(chars)
                local gold = {}
                local resources = {}
                function resources:GetData() return {appliedOps={}} end
                function resources:AddGoldOnce(id, amount) gold[id] = amount; return {ok=true, mutated=true} end
                local inventory = {}
                function inventory:EnsureMarketCharacterSlots() return {ok=true, mutated=true} end
                local components = {
                    ['script.PlayerResourceComponent']=resources,
                    ['script.CharacterDataComponent']=chars,
                    ['script.PlayerInventoryComponent']=inventory,
                }
                return {GetComponent=function(_, name) return components[name] end}, gold
            end
            function acquisition(n, at, extra)
                local a = {entitlementId='acquire:L' .. n, listingId='L' .. n, awardedAtUtcMs=at,
                    character={displayName='member' .. n}}
                for k, v in pairs(extra or {}) do a.character[k] = v end
                return a
            end
            function query(list, refunds)
                return {entitlements={acquisitions=list, refunds=refunds or {}},
                    mailbox={schemaVersion=1, serverNowUtcMs=50, mails={{mailId='sale:1', title='sold', createdAtUtcMs=999}}}}
            end
            function sorted(t) table.sort(t); return table.concat(t, ',') end
        ''')

    def test_background_sync_leaves_both_refunds_and_won_members_for_mailbox_claim(self):
        result = self.lua.eval("""(function()
            local chars = newCharacters()
            local owner, gold = newOwner(chars)
            local r = app:SyncEntitlements(owner, query({acquisition(1, 10)},
                {{entitlementId='refund:1', amount=500}}))
            return r.ok, #chars:GetData().characters, gold['refund:1'], sorted(acked), #pushed, next(r.held) == nil
        end)()""")
        self.assertEqual((True, 0, None, "", 0, True), tuple(result))

    def test_claiming_one_mail_imports_only_that_member_and_reveals_it(self):
        result = self.lua.eval("""(function()
            local chars = newCharacters()
            local owner = newOwner(chars)
            local r = app:SyncEntitlementsClaiming(owner, query({acquisition(1, 10), acquisition(2, 20)}),
                {['acquire:L2']=true})
            return r.ok, r.arrived, sorted(acked), table.concat(pushed, ','), #chars:GetData().characters
        end)()""")
        self.assertEqual((True, 1, "acquire:L2", "MARKET_L2", 1), tuple(result))

    def test_claim_all_imports_simultaneous_wins_in_one_commit(self):
        result = self.lua.eval("""(function()
            local chars = newCharacters()
            local owner = newOwner(chars)
            local r = app:SyncEntitlementsClaiming(owner,
                query({acquisition(1, 10), acquisition(2, 20), acquisition(3, 30)}), {ALL=true})
            return r.arrived, committed, sorted(acked), #pushed
        end)()""")
        self.assertEqual((3, 1, "acquire:L1,acquire:L2,acquire:L3", 3), tuple(result))

    def test_a_retried_claim_never_imports_or_reveals_the_member_twice(self):
        result = self.lua.eval("""(function()
            local chars = newCharacters()
            local owner = newOwner(chars)
            local q = query({acquisition(1, 10)})
            app:SyncEntitlementsClaiming(owner, q, {ALL=true})
            local again = app:SyncEntitlementsClaiming(owner, q, {ALL=true})
            return again.ok, again.arrived, #chars:GetData().characters, #pushed
        end)()""")
        self.assertEqual((True, 0, 1, 1), tuple(result))

    def test_full_roster_holds_the_claim_and_keeps_the_right_unacknowledged(self):
        result = self.lua.eval("""(function()
            capacityFull = true
            local chars = newCharacters()
            local owner = newOwner(chars)
            local r = app:SyncEntitlementsClaiming(owner, query({acquisition(1, 10)}), {ALL=true})
            return r.ok, r.held['acquire:L1'], #acked, #chars:GetData().characters
        end)()""")
        self.assertEqual((True, "ROSTER_CAPACITY_FULL", 0, 0), tuple(result))

    def test_invalid_member_is_held_unacknowledged_while_other_claims_land(self):
        result = self.lua.eval("""(function()
            local chars = newCharacters()
            local owner = newOwner(chars)
            local r = app:SyncEntitlementsClaiming(owner,
                query({acquisition(1, 10, {invalid=true}), acquisition(2, 20)}), {ALL=true})
            return r.ok, r.held['acquire:L1'], sorted(acked), r.arrived
        end)()""")
        self.assertEqual((True, "MARKET_CHARACTER_INVALID", "acquire:L2", 1), tuple(result))

    def test_mails_list_waiting_members_newest_first_before_seller_mail(self):
        result = self.lua.eval("""(function()
            local chars = newCharacters()
            local owner = newOwner(chars)
            local box = app:WithAcquisitionMails(owner, query({acquisition(1, 10), acquisition(2, 20)}))
            local m = box.mails
            return #m, m[1].mailId, m[2].mailId, m[3].mailId, m[1].claimable, m[1].isRead,
                m[1].attachmentJson, m[1].message, m[3].claimable == nil, box.serverNowUtcMs
        end)()""")
        self.assertEqual((3, "acquire:L2", "acquire:L1", "sale:1", True, False,
                          '{"character":{"name":"member2"}}', "market.mail.acquire_message:member2", True, 50),
                         tuple(result))

    def test_members_imported_earlier_are_acknowledged_and_never_offered_again(self):
        # A right imported by the pre-mailbox auto-import (receipt or MARKET_ row) only waits for its ACK.
        result = self.lua.eval("""(function()
            local chars = newCharacters()
            local owner = newOwner(chars)
            chars:GetData().marketAcquisitionReceipts['acquire:L1'] = {characterId='MARKET_L1'}
            table.insert(chars:GetData().characters, {characterId='MARKET_L1', marketAssetId='L1'})
            table.insert(chars:GetData().characters, {characterId='MARKET_L2', marketAssetId='L2'})
            local q = query({acquisition(1, 10), acquisition(2, 20), acquisition(3, 30)})
            local box = app:WithAcquisitionMails(owner, q)
            local r = app:SyncEntitlements(owner, q)
            return #box.mails, box.mails[1].mailId, sorted(acked), #pushed, #chars:GetData().characters
        end)()""")
        # Only L3 is offered; L1 (receipt) and L2 (MARKET_ row, receipt backfilled) are ACKed without a reveal,
        # while L3 keeps waiting for its claim.
        self.assertEqual((2, "acquire:L3", "acquire:L1,acquire:L2", 0, 2), tuple(result))


if __name__ == "__main__":
    unittest.main()
