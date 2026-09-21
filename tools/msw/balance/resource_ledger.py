"""Reconcile financial observations without inventing intra-action transfers."""
from __future__ import annotations

from typing import Any
from .metrics import balance_key, finite


def balance_snapshot(state: dict[str, Any]) -> dict[str, int | float]:
    balances: dict[str, int | float] = {}
    resources = state.get("resources") or {}
    if finite(resources.get("gold")):
        balances["resources.gold"] = resources["gold"]
    energy = resources.get("energy") or {}
    if finite(energy.get("current")):
        balances["resources.energy.current"] = energy["current"]
    for key, value in (resources.get("wallet") or {}).items():
        if key != "schemaVersion" and finite(value):
            balances["resources.wallet." + key] = value
    for key, value in ((state.get("inventory") or {}).get("stackables") or {}).items():
        if key == "schemaVersion":
            continue
        if isinstance(value, dict):
            value = next((value[name] for name in ("quantity", "amount", "count") if finite(value.get(name))), None)
        if finite(value):
            balances["inventory.stackables." + key] = value
    return balances


def _canonical_balance_path(path: str) -> str:
    if path.startswith("inventory.stackables.") and path.rsplit(".", 1)[-1] in {"quantity", "amount", "count"}:
        return path.rsplit(".", 1)[0]
    return path


def _origin(reason: str, resource: str, amount: int | float) -> str:
    if reason == "INITIAL_PROFILE":
        return "SCENARIO_INITIAL_ENDOWMENT_AND_ENTITLEMENT_COMPONENTS_IN_EVIDENCE"
    if reason in {"LOGIN", "ONLINE_TIMER_REFRESH"} and resource == "dimension_crystal" and amount > 0:
        return "SOURCE_MONTHLY_LOGIN_ENTITLEMENT"
    if reason == "REFRESH_ENERGY" and resource == "energy":
        return "SOURCE_NATURAL_REGENERATION"
    if reason == "ENERGY_EXCHANGE":
        return "DECLARED_SCENARIO_EXCHANGE_NOT_VERIFIED_PRODUCT_FEATURE"
    if reason in {"EXPEDITION", "LEAGUE_MATCH"}:
        return "SOURCE_GAMEPLAY_NET_CHANGE"
    if amount < 0 and resource == "dimension_crystal":
        return "COMMINGLED_CRYSTAL_SPEND_FREE_PAID_ALLOCATION_UNKNOWN"
    return "SOURCE_ACTION_NET_CHANGE"


def iter_account_flows(account: dict[str, Any]):
    """Project each recorded flow without loading an entire event journal."""
    for index, event in enumerate(account.get("events", [])):
        path = str(event.get("resource_id", ""))
        resource = balance_key(path)
        amount = event.get("delta")
        if event.get("kind") != "STATE_DELTA" or resource is None or not finite(amount) or amount == 0:
            continue
        details = event.get("details") or {}
        yield {"event_index": index, "time_ms": event["time_ms"], "balance_path": _canonical_balance_path(path),
               "resource_id": resource, "delta": amount, "reason": event.get("reason"),
               "before": details.get("before"), "after": details.get("after"),
               "origin": _origin(str(event.get("reason", "")), resource, amount),
               "basis": "NET_PER_ACTION_OBSERVATION_NOT_GROSS_TRANSFER"}


def account_ledger(account: dict[str, Any], *, include_flows: bool = True) -> dict[str, Any]:
    opening = account.get("opening_balances")
    closing = balance_snapshot(account.get("final_state") or {})
    totals: dict[str, int | float] = {}
    flows = []
    for flow in iter_account_flows(account):
        path, amount = flow["balance_path"], flow["delta"]
        totals[path] = totals.get(path, 0) + amount
        if include_flows:
            flows.append(flow)
    rows = []
    for path in sorted(set(opening or {}) | set(closing) | set(totals)):
        initial = opening.get(path, 0) if isinstance(opening, dict) else None
        final = closing.get(path, 0)
        delta = totals.get(path, 0)
        difference = final - initial - delta if initial is not None else None
        if account.get("status") != "COMPLETE":
            status = "UNKNOWN_INCOMPLETE_ACCOUNT"
        elif initial is None:
            status = "UNKNOWN_OPENING_BALANCE"
        else:
            status = "PASS" if abs(difference) < 1e-9 else "FAIL_OBSERVATION_CONSERVATION"
        rows.append({"balance_path": path, "resource_id": balance_key(path), "opening": initial,
                     "observed_net_change": delta, "closing": final, "unexplained_difference": difference,
                     "status": status})
    status = ("FAIL_OBSERVATION_CONSERVATION" if any(row["status"].startswith("FAIL") for row in rows)
              else "UNKNOWN" if any(row["status"].startswith("UNKNOWN") for row in rows)
              else "PASS" if rows else "NO_FINANCIAL_OBSERVATIONS")
    return {"status": status, "reconciliation": rows, "flows": flows,
            "gross_intraaction_transfers": "NOT_ESTABLISHED_BY_NET_STATE_DIFFS",
            "paid_free_spend_attribution": "UNKNOWN_FOR_COMMINGLED_SOURCE_WALLET_UNLESS_SEPARATELY_OBSERVED"}
