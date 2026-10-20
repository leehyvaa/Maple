"""Request-ownership regressions for the authored Shop UI.

Run from the repository root with:
    python -B tools/msw/tests/ui/shop_request_ownership_regression.py

The tests execute ShopUILogic's authored Open/Close/Refresh/PurchaseSelected methods
and OnShopRequestResult handler through mlua_test_harness. Network/native services
remain explicit ports so response ordering can be controlled deterministically.
"""

from pathlib import Path
import re
import sys
import unittest


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools" / "msw"))

from mlua_test_harness import create_harness  # noqa: E402
sys.path.insert(0, str(ROOT / "tools/msw/tests"))
from native_localization_test_support import install_native_localization


def load_authored_handler(harness, class_name, handler_name):
    matches = list((ROOT / "RootDesk" / "MyDesk").rglob(class_name + ".mlua"))
    assert len(matches) == 1, (class_name, matches)
    text = matches[0].read_text(encoding="utf-8-sig")
    found = re.search(
        rf"^\thandler\s+{re.escape(handler_name)}\((.*?)\)[ \t]*\n(.*?)^\tend[ \t]*$",
        text,
        re.M | re.S,
    )
    assert found is not None, (class_name, handler_name)
    params, body = found.groups()
    names = [p.strip().split()[-1] for p in params.split(",") if p.strip()]
    obj = harness.classes[class_name]
    obj[handler_name] = harness.lua.eval(
        "function(self"
        + (", " + ", ".join(names) if names else "")
        + ")\n"
        + body
        + "\nend"
    )
    return obj


class ShopRequestOwnershipRegressionTests(unittest.TestCase):
    def setUp(self):
        self.harness = create_harness()
        self.harness.load_class("UIRequestWaitLogic")
        self.harness.load_class("StarterWeaponUILogic")
        self.lua = self.harness.lua
        self.view = self.harness.load_class(
            "ShopUILogic",
            {
                "Open",
                "Close",
                "Refresh",
                "PurchaseSelected",
                "SelectedProduct",
                "MaximumQuantity",
            },
        )
        load_authored_handler(self.harness, "ShopUILogic", "OnShopRequestResult")
        self.lua.execute(
            """
            _test_get_ids = {}
            _test_purchase_ids = {}
            _test_render_calls = 0
            _test_payload = nil
            _test_envelope = nil

            local authoredStarter = _StarterWeaponUILogic
            _StarterWeaponUILogic = setmetatable({
                _T={visit=1,visitActive=true},
                Waiting = false,
                InstallSnapshot = function() end,
                Dispose = function() end
            }, {__index=authoredStarter})
            _PresentationCopyCatalogLogic = {
                Text = function(self,key) return key end,
                Format = function(self,key,args) return key end
            }
            _SupportDiagnosticLogic = {
                BeginRequest = function(self,operation,requestId) return requestId end,
                Record = function() end
            }
            _GameRequestBridgeSeasonLogic = {
                RequestGetShop = function(self,bridge,requestId)
                    table.insert(_test_get_ids, requestId)
                end,
                RequestPurchaseShopProduct = function(self,bridge,productId,quantity,requestId)
                    table.insert(_test_purchase_ids, requestId)
                end
            }
            _UIPresentationEventBusLogic = {
                DecodePresentationEnvelope = function() return _test_envelope end,
                DecodeObject = function() return _test_payload end
            }
            _UIScreenStateLogic = { Navigate = function() end }
            _UIProgressiveFillLogic = { Open = function() end, Cancel = function() end }

            local view = _ShopUILogic
            view.ScreenRoot = {Enable=false}
            view.ConfirmPopup = {Enable=false}
            view.StatusText = {Text=''}
            view.Bridge = {}
            view.GetBridge = function(self) return self.Bridge end
            view.BringChromeForward = function() end
            view.CloseConfirmPopup = function() end
            view.RebuildVisibleProducts = function() end
            view.Render = function() _test_render_calls = _test_render_calls + 1 end
            -- Reward rendering is a port; capture admission without altering request ownership.
            view.ShowPurchaseAcquired = function(self,operation,result) _test_acquired_operation=operation end
            view.ProductCopy = function(self,product,field) return tostring(product.productId or '') end
            view.ErrorMessage = function(self,code) return tostring(code or '') end
            view.VisibleProducts = {
                {
                    productId='MESO_PACK',
                    currencyKey='meso',
                    price=10,
                    maxPerOrder=1,
                    batchable=false,
                    purchaseAvailable=true
                }
            }
            view.Snapshot = {marker='initial',balances={meso=1000},makerTestBalance=false}
            """
        )

    def _event(self, action):
        return self.lua.table_from(
            {"Topic": "REQUEST_RESULT", "Action": action, "PayloadJson": "{}"}
        )

    def _respond(self, action, request_id, marker, ok=True):
        self.lua.globals()._test_envelope = self.lua.table_from(
            {
                "ok": ok,
                "code": "OK" if ok else "TEMP",
                "payloadJson": "{}",
                "clientActionId": request_id,
            }
        )
        self.lua.globals()._test_payload = self.lua.table_from(
            {
                "shop": {
                    "marker": marker,
                    "balances": {"meso": 1000},
                    "makerTestBalance": False,
                },
                "result": {
                    "productId": "MESO_PACK",
                    "orderQuantity": 1,
                    "grantedQuantity": 100,
                },
            },
            recursive=True,
        )
        self.view.OnShopRequestResult(self.view, self._event(action))

    def _purchase(self):
        self.view.SelectedProductId = "MESO_PACK"
        self.view.SelectedQuantity = 1
        self.view.PurchaseSelected(self.view)
        ids = self.lua.globals()._test_purchase_ids
        return str(ids[len(ids)])

    def test_late_purchase_from_previous_visit_cannot_release_current_purchase(self):
        self.view.Open(self.view)
        purchase_a = self._purchase()
        self.assertTrue(self.view.PurchaseInFlight)

        self.view.Close(self.view)
        self.view.Open(self.view)
        # A preserved uncertain order cannot be submitted again; its late ACK refreshes only the new visit.
        self.view.PurchaseSelected(self.view)
        self.assertEqual(len(self.lua.globals()._test_purchase_ids), 1)
        self._respond("PurchaseShop", purchase_a, "late-a")
        self.assertNotEqual(self.view.Snapshot.marker, "late-a")
        self.assertFalse(self.view.PurchaseInFlight)
        self.assertIsNone(self.view._T.shopOrder)
        self.assertIsNone(self.lua.globals()._test_acquired_operation)
        self.assertEqual(len(self.lua.globals()._test_purchase_ids), 1)
        self._respond("PurchaseShop", purchase_a, "duplicate-a")
        self.assertNotEqual(self.view.Snapshot.marker, "duplicate-a")

    def test_delayed_get_shop_from_previous_visit_is_ignored(self):
        self.view.Open(self.view)
        get_ids = self.lua.globals()._test_get_ids
        get_a = str(get_ids[len(get_ids)])

        self.view.Close(self.view)
        self.view.Open(self.view)
        get_b = str(get_ids[len(get_ids)])
        self.assertNotEqual(get_a, get_b)

        self._respond("GetShop", get_a, "late-get-a")
        self.assertNotEqual(self.view.Snapshot.marker, "late-get-a")

        self._respond("GetShop", get_b, "current-get-b")
        self.assertEqual(self.view.Snapshot.marker, "current-get-b")

    def test_closed_shop_consumes_original_purchase_ack_without_reopening_or_reward(self):
        self.view.Open(self.view)
        purchase_id = self._purchase()
        self.view.Close(self.view)
        get_count = len(self.lua.globals()._test_get_ids)
        self._respond("PurchaseShop", purchase_id, "closed-result")
        self.assertFalse(self.view.ScreenRoot.Enable)
        self.assertIsNone(self.view._T.shopOrder)
        self.assertNotEqual(self.view.Snapshot.marker, "closed-result")
        self.assertIsNone(self.lua.globals()._test_acquired_operation)
        self.assertEqual(len(self.lua.globals()._test_get_ids), get_count)

    def test_world_shop_async_result_does_not_release_general_purchase(self):
        self.view.Open(self.view)
        purchase_id = self._purchase()
        self.assertTrue(self.view.PurchaseInFlight)
        self.assertEqual(self.view.SelectedProductId, "MESO_PACK")

        self._respond("WorldShopCrystal", "platform-receipt-1", "world-shop")
        self.assertTrue(self.view.PurchaseInFlight)
        self.assertEqual(self.view.SelectedProductId, "MESO_PACK")
        self.assertEqual(self.view.Snapshot.marker, "world-shop")

        self._respond("PurchaseShop", purchase_id, "general-purchase")
        self.assertFalse(self.view.PurchaseInFlight)
        self.assertEqual(self.view.SelectedProductId, "")

    def test_purchase_snapshot_invalidates_older_get_shop_in_same_visit(self):
        self.view.Open(self.view)
        get_ids = self.lua.globals()._test_get_ids
        stale_get = str(get_ids[len(get_ids)])
        purchase_id = self._purchase()

        self._respond("PurchaseShop", purchase_id, "purchase-current")
        self.assertEqual(self.view.Snapshot.marker, "purchase-current")

        self._respond("GetShop", stale_get, "stale-pre-purchase")
        self.assertEqual(self.view.Snapshot.marker, "purchase-current")

    def test_async_mutation_snapshots_invalidate_older_get_shop(self):
        self.view.Open(self.view)
        get_ids = self.lua.globals()._test_get_ids
        stale_world_get = str(get_ids[len(get_ids)])

        self._respond("WorldShopCrystal", "platform-receipt-2", "world-current")
        self.assertEqual(self.view.Snapshot.marker, "world-current")
        self._respond("GetShop", stale_world_get, "stale-pre-world")
        self.assertEqual(self.view.Snapshot.marker, "world-current")

        self.view.Refresh(self.view)
        stale_starter_get = str(get_ids[len(get_ids)])
        self.lua.execute("_StarterWeaponUILogic.ClaimIntent={id='starter-claim-2',visit=1,owner={active=true},choice={}}")
        self.lua.globals()._StarterWeaponUILogic.Waiting = True
        self._respond("ClaimStarterWeapon", "starter-claim-2", "starter-current")
        self.assertEqual(self.view.Snapshot.marker, "starter-current")
        self._respond("GetShop", stale_starter_get, "stale-pre-starter")
        self.assertEqual(self.view.Snapshot.marker, "starter-current")

    def test_starter_weapon_result_requires_its_frozen_child_request_id(self):
        self.view.Open(self.view)
        self.lua.globals()._StarterWeaponUILogic.Waiting = True

        self.lua.execute("_StarterWeaponUILogic.ClaimIntent={id='starter-owned',visit=1,owner={active=true},choice={}}")
        previous = self.view.Snapshot
        self._respond("ClaimStarterWeapon", "starter-claim-external", "foreign-result")
        self.assertTrue(self.lua.globals()._StarterWeaponUILogic.Waiting)
        self.assertEqual(self.lua.globals()._StarterWeaponUILogic.ClaimIntent.id, "starter-owned")
        self._respond("ClaimStarterWeapon", "starter-owned", "starter-result")

        self.assertFalse(self.lua.globals()._StarterWeaponUILogic.Waiting)
        self.assertEqual(self.view.Snapshot.marker, "starter-result")
        self.assertEqual(self.view.StatusText.Text, "ui.shop.starter.claimed")


class StarterWeaponOwnershipRegression(unittest.TestCase):
    def test_detached_picker_confirm_proof_and_cleanup_without_shop_facade(self):
        harness = create_harness()
        install_native_localization(harness)
        harness.load_class("StarterWeaponUILogic")
        harness.load_class("UIRequestWaitLogic")
        load_authored_handler(harness,"StarterWeaponUILogic","OnClaimWriteConfirmed")
        harness.load_class("ShopUILogic", {"Refresh"})
        load_authored_handler(harness, "ShopUILogic", "OnStarterWeaponRefreshRequested")
        load_authored_handler(harness, "StarterWeaponUILogic", "OnLocalizationChanged")
        harness.lua.execute('''
            local shop = _ShopUILogic
            local picker = _StarterWeaponUILogic
            _UIRequestWaitLogic:RegisterPolicyPort({enabled=function()return true end})
            local proofs=0
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function()proofs=proofs+1 end}
            local nativeCopy = _PresentationCopyCatalogLogic
            -- Only native event/button/locale/network boundaries are controlled ports.
            _ShopUILogic = nil
            isvalid = function(value) return value ~= nil and value.valid ~= false end
            ButtonClickEvent = {}
            local connected, disconnected, claims, queries = 0, 0, 0, 0
            local function button()
                local entity = {Enable=true, TextGUIRendererComponent={Text=''}}
                entity.ConnectEvent = function(self,event,callback)
                    connected = connected + 1
                    self.callback = callback
                    return callback
                end
                entity.DisconnectEvent = function(self,event,callback)
                    assert(self.callback == callback)
                    disconnected = disconnected + 1
                    self.callback = nil
                end
                return {Entity=entity, Enable=true}
            end
            picker.Panel = {Enable=false, EnabledInHierarchy=true}
            picker.WeaponText = {Text=''}
            picker.NoticeText = {Text=''}
            for _,key in ipairs({'ClaimButton','CancelButton','PreviousButton','NextButton','ConfirmButton'}) do
                picker[key] = button()
            end
            local bridge = {}
            _UserService = {LocalPlayer={GetComponent=function(self,name)
                assert(name == 'script.GameRequestBridgeComponent') return bridge
            end}}
            _PresentationCopyCatalogLogic = setmetatable({Text=function(self,key) return key..' %s' end}, {__index=nativeCopy})
            _GameRequestBridgeCharacterLogic = {RequestClaimStarterWeapon=function(self,input,id,request)
                assert(input == bridge and id == 'weapon_b' and request ~= '')
                claims = claims + 1
            end}
            _GameRequestBridgeSeasonLogic = {RequestGetShop=function(self,input,id)
                assert(input == bridge and id ~= '') queries = queries + 1
            end}
            shop.ScreenRoot = {Enable=true}
            shop.StatusText = {Text=''}
            shop.GetBridge = function() return bridge end
            _UIPresentationEventBusLogic = {Publish=function(self,topic,action,payload)
                shop:OnStarterWeaponRefreshRequested({Topic=topic,Action=action,PayloadJson=payload})
            end}
            local snapshot = {starterWeaponPending=true, starterWeaponChoices={
                {templateId='weapon_a',name='A'}, {templateId='weapon_b',name='B'}}}
            picker:InstallSnapshot(snapshot)
            assert(connected == 5 and picker.Pending and #picker.Choices == 2)
            snapshot.starterWeaponChoices[1].name = 'changed elsewhere'
            assert(picker.Choices[1].name == 'A')
            picker.ClaimButton.Entity.callback()
            assert(picker.Panel.Enable and picker.SelectedIndex == 1)
            picker.ConfirmButton.Entity.callback()
            assert(picker.Armed and claims == 0)
            picker.NextButton.Entity.callback()
            assert(picker.SelectedIndex == 2 and not picker.Armed)
            picker:OnLocalizationChanged({Topic='LOCALIZATION',Action='LOCALE_CHANGED'})
            assert(picker.SelectedIndex == 2 and not picker.Armed)
            picker.ConfirmButton.Entity.callback()
            picker.ConfirmButton.Entity.callback()
            assert(claims == 1 and picker.Waiting and not picker.Panel.Enable)
            picker:Confirm() picker:Select(1)
            assert(claims == 1 and picker.SelectedIndex == 2)
            local intent=picker.ClaimIntent
            _UIRequestWaitLogic:Advance(2)
            assert(not picker.Waiting and queries==0)
            _UIRequestWaitLogic:Advance(8);_UIRequestWaitLogic:Advance(2)
            assert(proofs==1 and queries==0 and picker.ClaimIntent==intent)
            picker:OnClaimWriteConfirmed({RequestId=intent.id,RequestOperation='RequestClaimStarterWeapon',StorageOperation='STARTER_WEAPON_CLAIM'})
            _UIRequestWaitLogic:Advance(2)
            assert(queries==1 and intent.readId~='')
            picker:OnUpdate(100);assert(queries==1)
            picker:Dispose();assert(picker.ClaimIntent==intent)
            picker:ApplySnapshot(nil)
            assert(not picker.Pending and #picker.Choices == 0 and not picker.ClaimButton.Entity.Enable)
            picker:InstallSnapshot(snapshot)
            assert(connected == 10 and disconnected == 5 and #picker.Connections == 5)
            picker:ResetSession()
            assert(disconnected == 10 and #picker.Connections == 0 and not picker.Pending)
            assert(#picker.Choices == 0 and not picker.Waiting and picker.WaitSeconds == 0)
            assert(picker.SelectedIndex == 1 and not picker.Armed and claims == 1)
        ''')


if __name__ == "__main__":
    unittest.main()
