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

            _StarterWeaponUILogic = {
                Waiting = false,
                Install = function() end,
                Dispose = function() end
            }
            _PresentationCopyCatalogLogic = {
                Text = function(self,key) return key end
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

            local view = _ShopUILogic
            view.ScreenRoot = {Enable=false}
            view.StatusText = {Text=''}
            view.Bridge = {}
            view.GetBridge = function(self) return self.Bridge end
            view.BringChromeForward = function() end
            view.CloseConfirmPopup = function() end
            view.RebuildVisibleProducts = function() end
            view.Render = function() _test_render_calls = _test_render_calls + 1 end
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
        purchase_b = self._purchase()
        self.assertNotEqual(purchase_a, purchase_b)
        self.assertTrue(self.view.PurchaseInFlight)
        self.assertEqual(self.view.SelectedProductId, "MESO_PACK")

        self._respond("PurchaseShop", purchase_a, "late-a")
        self.assertTrue(self.view.PurchaseInFlight)
        self.assertEqual(self.view.SelectedProductId, "MESO_PACK")
        self.assertNotEqual(self.view.Snapshot.marker, "late-a")

        self._respond("PurchaseShop", purchase_b, "current-b")
        self.assertFalse(self.view.PurchaseInFlight)
        self.assertEqual(self.view.SelectedProductId, "")
        self.assertEqual(self.view.Snapshot.marker, "current-b")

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
        self.lua.globals()._StarterWeaponUILogic.Waiting = True
        self._respond("ClaimStarterWeapon", "starter-claim-2", "starter-current")
        self.assertEqual(self.view.Snapshot.marker, "starter-current")
        self._respond("GetShop", stale_starter_get, "stale-pre-starter")
        self.assertEqual(self.view.Snapshot.marker, "starter-current")

    def test_starter_weapon_result_remains_async_and_unowned_by_shop_request_ids(self):
        self.view.Open(self.view)
        self.lua.globals()._StarterWeaponUILogic.Waiting = True

        self._respond("ClaimStarterWeapon", "starter-claim-external", "starter-result")

        self.assertFalse(self.lua.globals()._StarterWeaponUILogic.Waiting)
        self.assertEqual(self.view.Snapshot.marker, "starter-result")
        self.assertEqual(self.view.StatusText.Text, "선택한 7레벨 무기를 창고에 지급했습니다.")


if __name__ == "__main__":
    unittest.main()
