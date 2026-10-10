"""Exclusive gear sale proceeds arrive by mail (2026-10-10 feedback).

When a member is released or retires, every item optimized for that member (worn or in the warehouse) is
sold at the regular price inside the same save, and the total arrives as one general mail
("{name} 대원에게 귀속된 장비를 판매처리한 대금입니다."). The mail is keyed by the release listing / retirement job,
so a retry adds nothing; a full mailbox does not refuse it, and when the mail cannot be kept the meso is
credited directly under the same once-key instead of being lost.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class EquipmentSaleProceedsMailRegression(unittest.TestCase):
    def setUp(self):
        self.h = h = create_harness()
        h.load_class("PlayerGeneralMailComponent", {"DeliverEquipmentSaleProceeds"})
        h.lua.execute(r"""
            mailOn = true
            _OperationalFlagLogic = {IsFeatureEnabled=function(_, key) return key == 'GENERAL_MAIL_ENABLED' and mailOn end}
            _UtcSchedulePolicyLogic = {NowUtcMs=function() return 1000000 end}
            _OperationsPolicyCatalogLogic = {GetRules=function() return {MAIL_TERMINAL_RETENTION_DAYS=30, MAIL_TERMINAL_HISTORY_MAX=32} end}
            budget = 100000
            _PersistenceDomainRegistryLogic = {GeneralMailKey='GeneralMail', GetDescriptor=function() return {warnBytes=budget} end}
            local texts = {['equipment.sale.mail_title']='TITLE', ['equipment.sale.mail_sender']='SENDER'}
            _SystemTextCatalogLogic = {Get=function(_, k) return texts[k] or k end,
                Format=function(_, k, v) return k .. ':' .. tostring(v.characterName) end}
            _HttpService = {JSONEncode=function(_, v)
                local function enc(x)
                    if type(x) == 'table' then
                        local parts = {}
                        for k, val in pairs(x) do table.insert(parts, '"' .. tostring(k) .. '":' .. enc(val)) end
                        table.sort(parts)
                        return '{' .. table.concat(parts, ',') .. '}'
                    elseif type(x) == 'string' then return '"' .. x .. '"' end
                    return tostring(x)
                end
                return enc(v)
            end}
            mailbox = {mails={}, delivered={}, claimed={}}
            stored = 0
            mailComponent = _PlayerGeneralMailComponent
            mailComponent.CreateWorkingCopy = function() return mailbox end
            mailComponent.Store = function(_, d) mailbox = d; stored = stored + 1 end
            gold, credits = 0, {}
            resources = {AddGoldOnce=function(_, key, amount)
                if credits[key] == nil then credits[key] = amount; gold = gold + amount end
                return {ok=true, gold=gold}
            end}
            mailComponent.Entity = {GetComponent=function(_, name)
                if name == 'script.PlayerResourceComponent' then return resources end
            end}
        """)

    def test_sale_total_arrives_as_one_mail_once(self):
        self.h.lua.execute(r"""
            local m = mailComponent
            local r = m:DeliverEquipmentSaleProceeds('market-release-sale:L1', 2400, 'Ann')
            assert(r.ok and r.mailed and gold == 0, 'mailed, not credited')
            local mail = mailbox.mails['mail:market-release-sale:L1']
            assert(mail ~= nil and mail.title == 'TITLE' and mail.sender == 'SENDER', 'system text title / sender')
            assert(mail.message == 'equipment.sale.mail_message:Ann', 'body names the member')
            assert(mail.attachmentJson == '{"items":{"gold":2400}}', mail.attachmentJson)
            assert(not mail.claimed and not mail.read and mail.expiresAtUtcMs == 1000000 + 90 * 86400000)
            assert(mailbox.delivered['market-release-sale:L1'] == 1000000)
            local again = m:DeliverEquipmentSaleProceeds('market-release-sale:L1', 2400, 'Ann')
            assert(again.ok and again.code == 'ALREADY_DELIVERED' and stored == 1, 'a retry adds nothing')
            local none = m:DeliverEquipmentSaleProceeds('retirement-sale:J1', 0, 'Ann')
            assert(none.ok and not none.mailed and mailbox.mails['mail:retirement-sale:J1'] == nil, 'nothing sold, no mail')
        """)

    def test_mail_unavailable_credits_directly_once(self):
        self.h.lua.execute(r"""
            local m = mailComponent
            mailOn = false
            local r = m:DeliverEquipmentSaleProceeds('retirement-sale:J2', 500, 'Bo')
            assert(r.ok and not r.mailed and gold == 500 and next(mailbox.mails) == nil, 'feature off: direct credit')
            m:DeliverEquipmentSaleProceeds('retirement-sale:J2', 500, 'Bo')
            assert(gold == 500, 'the direct credit shares the once-key')
            mailOn, budget = true, 10
            local full = m:DeliverEquipmentSaleProceeds('retirement-sale:J3', 300, 'Bo')
            assert(full.ok and not full.mailed and gold == 800 and stored == 0, 'over the save budget: direct credit, mailbox untouched')
        """)


if __name__ == "__main__":
    unittest.main()
