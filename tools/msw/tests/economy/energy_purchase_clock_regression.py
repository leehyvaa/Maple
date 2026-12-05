"""Exercise the production energy purchase, resource and UoW paths with a fixed MSW clock.

Native DataStorage and Maker are not exercised here; the save port can succeed or fail.
"""

import csv
import re
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
CATALOG = ROOT / "RootDesk" / "MyDesk" / "Data" / "Catalogs"
sys.path.insert(0, str(ROOT / "tools" / "msw"))

from mlua_test_harness import create_harness


with (CATALOG / "PlayerResourceRuleData.csv").open(encoding="utf-8-sig", newline="") as stream:
    RULES = {row["ruleId"]: int(row["numberValue"]) for row in csv.DictReader(stream)
             if row["enabled"] == "true"}


class EnergyPurchaseClockRegression(unittest.TestCase):
    def setUp(self):
        self.harness = create_harness()
        self.lua = self.harness.lua
        self.harness.load_class("EnergyPurchaseApplicationLogic", {"PurchaseEnergy", "BuildHud", "Failure"})
        self.harness.load_class("PlayerClientSnapshotProjectorLogic", {"BuildEnergyPurchaseRule"})
        self.lua.globals().rules = self.lua.table_from(RULES)
        self.lua.execute("""
            local offset = _UtcSchedulePolicyLogic.UnixEpochOffsetMs
            raw_start = 1790942400000 + offset -- 2026-10-02 12:00 UTC in MSW epoch
            interval = rules.ENERGY_RECHARGE_INTERVAL_MS
            assert(interval == 360000 and rules.ENERGY_MAX == 100)
            assert(rules.ENERGY_HOLD_MAX == 1000 and rules.ENERGY_PURCHASE_AMOUNT == 100)
            assert(rules.ENERGY_PURCHASE_CRYSTAL_COST == 1)
            DateTime.UtcNow.Elapsed = raw_start

            _ResourceEconomyCatalogLogic = {
                GetNumber = function(self, key) return rules[key] end,
            }
            _PersistenceHooksLogic.SaveCoordinatorState = function(self, target)
                return {present=true, writeInProgress=false, bufferExploration=false}
            end

            save_ok, writes, persisted = true, 0, nil
            manager = {_T={}, LoadComplete=true, LoadSucceeded=true,
                MarkDomainsDirty=function() end,
                SaveDomainsAtomicAndWait=function(self, keys, reason)
                    writes = writes + 1
                    assert(#keys == 1 and keys[1] == 'Resources' and reason == 'ENERGY_PURCHASE')
                    if not save_ok then return false end
                    persisted = resource.PayloadJson
                    return true
                end}
            resource = setmetatable({CachedJson='', _T={}}, {__index=_PlayerResourceComponent})
            owner = {GetComponent=function(self, name)
                if name == 'script.PlayerResourceComponent' then return resource end
                if name == 'script.PlayerDBManagerComponent' then return manager end
                return nil
            end}
            resource.Entity = owner

            function reset_state(current, nextAt, crystals)
                resource:Hydrate(_HttpService:JSONEncode({schemaVersion=4, dataVersion=1,
                    energy={current=current, max=rules.ENERGY_MAX,
                        rechargeIntervalMs=interval, nextRechargeAtUtcMs=nextAt},
                    wallet={schemaVersion=1, dimension_crystal=crystals},
                    appliedOps={schemaVersion=1}, appliedOpOrder={'__ORDER_SENTINEL__'}}))
                save_ok, writes, persisted = true, 0, nil
            end
            function purchase(id)
                return _EnergyPurchaseApplicationLogic:PurchaseEnergy(owner, 1, id)
            end
        """)

    def test_due_recharge_is_preserved_before_paid_bundle(self):
        self.lua.execute("""
            reset_state(90, raw_start + interval, 5)
            DateTime.UtcNow.Elapsed = raw_start + 10 * interval
            local result = purchase('due-1')
            assert(result.ok and result.granted == 100 and result.cost == 1)
            assert(result.hud.energy.current == 200)
            assert(writes == 1 and persisted == resource.PayloadJson)
            local data = resource:GetData()
            assert(data.energy.current == 200 and data.energy.nextRechargeAtUtcMs == 0)
            assert(data.wallet.dimension_crystal == 4)
            assert(data.appliedOps['energy-purchase:due-1'] == true)
        """)

    def test_six_minute_boundary_and_hud_projection_do_not_change_saved_bytes(self):
        self.lua.execute("""
            reset_state(90, raw_start + interval, 5)
            local before = resource.PayloadJson
            DateTime.UtcNow.Elapsed = raw_start + interval - 1
            assert(_EnergyPurchaseApplicationLogic:BuildHud(owner).energy.current == 90)
            DateTime.UtcNow.Elapsed = raw_start + interval
            local hud = _EnergyPurchaseApplicationLogic:BuildHud(owner)
            assert(hud.energy.current == 91)
            assert(hud.energy.nextRechargeAtUtcMs == raw_start + 2 * interval)
            assert(resource.PayloadJson == before and writes == 0)
            assert(purchase('exact-1').ok)
            assert(resource:GetData().energy.current == 191)
            assert(resource:GetData().energy.nextRechargeAtUtcMs == 0)
        """)

    def test_natural_cap_overflow_hold_cap_and_purchase_rejection(self):
        self.lua.execute("""
            reset_state(98, raw_start + interval, 5)
            DateTime.UtcNow.Elapsed = raw_start + 30 * interval
            assert(purchase('cap-1').ok)
            assert(resource:GetData().energy.current == 200) -- regeneration stops at 100

            reset_state(150, 0, 5)
            assert(purchase('overflow-1').ok)
            assert(resource:GetData().energy.current == 250) -- owned overflow is preserved

            reset_state(950, 0, 5)
            local before = resource.PayloadJson
            local refused = purchase('hold-1')
            assert(not refused.ok and refused.code == 'ENERGY_HOLD_LIMIT')
            assert(refused.maxBundles == 0 and refused.hud.energy.current == 950)
            assert(resource.PayloadJson == before and writes == 0)
        """)

    def test_replayed_action_does_not_charge_or_grant_twice(self):
        self.lua.execute("""
            reset_state(90, raw_start + interval, 5)
            DateTime.UtcNow.Elapsed = raw_start + interval
            assert(purchase('retry-1').ok)
            local committed = resource.PayloadJson
            local replay = purchase('retry-1')
            assert(replay.ok and replay.duplicate and replay.granted == 0)
            assert(resource.PayloadJson == committed and writes == 1)
            assert(resource:GetData().energy.current == 191)
            assert(resource:GetData().wallet.dimension_crystal == 4)
        """)

    def test_failed_save_rolls_back_energy_crystal_receipt_and_retry_succeeds(self):
        self.lua.execute("""
            reset_state(90, raw_start + interval, 5)
            DateTime.UtcNow.Elapsed = raw_start + 10 * interval
            local before = resource.PayloadJson
            save_ok = false
            local failed = purchase('save-1')
            assert(not failed.ok and failed.code == 'SAVE_FAILED')
            assert(failed.hud.energy.current == 100) -- fresh projection after rollback
            assert(resource.PayloadJson == before and persisted == nil)
            assert(resource:GetData().appliedOps['energy-purchase:save-1'] == nil)
            save_ok = true
            assert(purchase('save-1').ok)
            assert(resource:GetData().energy.current == 200)
            assert(resource:GetData().wallet.dimension_crystal == 4)
            assert(writes == 2)
        """)

    def test_rejected_purchase_hud_shows_due_recharge_without_committing_it(self):
        self.lua.execute("""
            reset_state(90, raw_start + interval, 0)
            DateTime.UtcNow.Elapsed = raw_start + 10 * interval
            local before = resource.PayloadJson
            local rejected = purchase('poor-1')
            assert(not rejected.ok and rejected.code == 'RESOURCE_LOW_dimension_crystal')
            assert(rejected.hud.energy.current == 100)
            assert(resource.PayloadJson == before and writes == 0)
        """)


class EnergyPurchasePopupLifetimeRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('HeadquartersEnergyPurchaseUILogic')
        self.h.load_class('UIScreenRequestSessionLogic')
        self.h.lua.execute('_UIScreenRequestSessionLogic.OperationsPolicy={UI_REQUEST_TIMEOUT_SECONDS=10}')
        self.lua = self.h.lua
        source = (ROOT / 'RootDesk/MyDesk/Expedition/UI/HeadquartersEnergyPurchaseUILogic.mlua').read_text(encoding='utf-8')
        body = re.search(r'\thandler OnPurchaseResult\([^\n]+\)\n(.*?)^\tend', source, re.M | re.S).group(1)
        self.lua.globals()._HeadquartersEnergyPurchaseUILogic.OnPurchaseResult = self.lua.eval(
            'function(self,event)\n' + body + '\nend')
        self.lua.execute('''
            purchaseView=_HeadquartersEnergyPurchaseUILogic
            purchaseRequests={};purchaseNotices=0;purchaseSerial=0;hudApplies=0
            local view=purchaseView
            local function control()
                return {Enable=true,Entity={TextGUIRendererComponent={}},TextGUIRendererComponent={}}
            end
            for _,key in ipairs({'HudPlusButton','MinusButton','PlusButton','ConfirmButton','CancelButton',
                'TitleText','DescText','GainText','QuantityText','EnergyText','CostText','StatusText',
                'LeagueCostText','LeagueGainText','RemainingText','LeagueTicketsText','LeagueCostSummaryText',
                'EnergyRateRow','QuantityRow','EnergySummary','LeagueRoot'}) do view[key]=control() end
            view.PopupRoot={Enable=false,UITransformComponent={}}
            view.EnergyCurrent=50;view.Crystals=5;view.BundleAmount=100
            view.CrystalCost=1;view.HoldMax=1000;view.PurchaseMaxBundles=10
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end,
                FormatText=function(_,key,args)return key end}
            _UILogic={SetSiblingIndex=function()end}
            _UtilLogic={NewGuid=function()purchaseSerial=purchaseSerial+1;return tostring(purchaseSerial)end}
            _UserService={LocalPlayer={GetComponent=function()return {} end}}
            _GameRequestBridgeSessionLogic={RequestPurchaseEnergy=function(_,bridge,bundles,id)
                assert(bundles==1 and view.PendingActionId==id)
                table.insert(purchaseRequests,id)
            end}
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,topic,action,payload)return payload end,
                DecodeObject=function(_,payload)return payload end}
            _NoticePopupLogic={Show=function()purchaseNotices=purchaseNotices+1 end}
            _DimensionCrystalTooltipPresenterLogic={Remember=function()end}
            view:Install('default',{ApplyResourceHud=function()hudApplies=hudApplies+1 end})
            function purchase_reply(id,ok,code,payload)
                view:OnPurchaseResult({Topic='REQUEST_RESULT',Action='PurchaseEnergy',
                    PayloadJson={clientActionId=id,ok=ok,code=code,payloadJson=payload or {granted=100}}})
            end
        ''')

    def test_close_and_reopen_cannot_replace_an_inflight_paid_action(self):
        self.lua.execute('''
            local view=purchaseView
            view:Open();view:Confirm()
            local original=purchaseRequests[1]
            assert(original~='' and not view.ConfirmButton.Enable and view.StatusKey=='SUBMITTING')
            for _,mode in ipairs({'CANCEL','SESSION_RESET','OPEN_AGAIN'}) do
                if mode=='CANCEL' then view:Cancel()
                elseif mode=='SESSION_RESET' then view:ResetSession() end
                view:Open()
                assert(view.PendingActionId==original,'opening a visit erased ownership of a paid request')
                assert(view.StatusKey=='SUBMITTING' and not view.ConfirmButton.Enable)
                view:Confirm();view:Increase()
                assert(#purchaseRequests==1 and view.Bundles==1,'reopening sent a second charge under a new ID')
            end
            purchase_reply('unrelated',true,'OK')
            assert(view.PendingActionId==original and not view.PopupRoot.Enable)
            purchase_reply(original,true,'OK')
            assert(view.PendingActionId=='' and not view.PopupRoot.Enable and purchaseNotices==0)
            purchase_reply(original,true,'OK')
            assert(purchaseNotices==0)
            view:Open();view:Confirm()
            assert(#purchaseRequests==2 and purchaseRequests[2]~=original)
            local retry=purchaseRequests[2]
            view:Cancel();view:Open()
            purchase_reply(retry,false,'SAVE_FAILED')
            assert(view.PendingActionId==retry and not view.PopupRoot.Enable)
            purchase_reply(retry,false,'RESOURCE_LOW_dimension_crystal')
            assert(view.PendingActionId=='')
            view:Open();assert(view.PopupRoot.Enable and view.ConfirmButton.Enable)
        ''')

    def test_late_energy_result_keeps_league_confirmation_and_defers_old_hud(self):
        self.lua.execute('''
            local view=purchaseView
            view:Open();view:Confirm()
            local original=purchaseRequests[1]
            local ticket={balance=1,rechargeCost=2,rechargeAmount=1,rechargeRemaining=3}
            view:Cancel();view:OpenLeagueTicket(ticket)
            assert(view.PendingActionId==original and view:IsLeagueMode())
            purchase_reply(original,true,'OK',{granted=100,hud={energyPurchase={
                maxBundles=10,holdMax=1000,amount=100,crystalCost=1}}})
            assert(hudApplies==0 and view.PendingActionId=='')
            assert(view.PopupRoot.Enable and view:IsLeagueMode() and view.LeagueTicket==ticket)
            assert(purchaseNotices==0 and #purchaseRequests==1)
            view:Cancel();view:Open()
            assert(not view:IsLeagueMode() and view.PendingActionId=='' and view.StatusKey=='')
        ''')


if __name__ == "__main__":
    unittest.main()
