"""Native-shaped remaining dispatch storage ports for the connected 13-domain probe.

This installer is intentionally narrow.  It restores the current shared-endgame
storage implementation after the frozen-session fixture has installed its
QuerySnapshots/PublishSnapshot/SaveUserJson success stubs, then supplies only the
MSW engine storage handles and DTOs underneath those authored methods.

The caller must install it after the authored full-account bridge/save pipeline is
ready and before FacilityJobApplicationLogic.StartAutoExploration executes.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/msw/probes"))

from credit_authored_exploration_flow_probe import _dataset, _install_source_method, _reload


DISPATCH_DATASETS = (
    "DataSetManifestData",
    "CalendarRuleData",
    "SharedStoragePolicyData",
    "SnapshotMatchRuleData",
    "SnapshotBandScaleData",
    "SnapshotBandSlotData",
    "SnapshotNpcMemberData",
)


def _plain(case: Any, value: Any) -> Any:
    g = case.lua.globals()
    return json.loads(str(g._HttpService.JSONEncode(g._HttpService, value)))


def _validate_initial_stores(stores: dict[str, Any]) -> None:
    if not isinstance(stores, dict):
        raise ValueError("initial_stores must be the bootstrap _stores mapping")
    total = 0
    for namespace, records in stores.items():
        if not isinstance(namespace, str) or not (
                namespace.startswith("USER:") or namespace.startswith("GLOBAL:")
                or namespace.startswith("SORTABLE:")):
            raise ValueError("unsupported dispatch storage namespace")
        prefix, _, native_name = namespace.partition(":")
        if not native_name:
            raise ValueError("dispatch storage namespace must be nonempty")
        # Global/Sortable names are actual DataStorage names. USER is a synthetic
        # host namespace whose suffix is the profile identifier, not a storage name.
        if len(native_name.encode("utf-8")) > 64:
            raise ValueError("dispatch storage name exceeds native 64-byte bound")
        if not isinstance(records, dict):
            raise ValueError("dispatch storage namespace must contain a mapping")
        for key, value in records.items():
            if not isinstance(key, str) or not key or len(key.encode("utf-8")) > 100:
                raise ValueError("invalid dispatch storage key")
            if namespace.startswith("SORTABLE:"):
                if type(value) is not int or abs(value) >= 2**53:
                    raise ValueError("sortable dispatch storage values must be safe integers")
                total += 8
            else:
                if not isinstance(value, str) or len(value.encode("utf-8")) > 300000:
                    raise ValueError("dispatch storage values must be bounded strings")
                total += len(value.encode("utf-8"))
    if total > 64 * 1024 * 1024:
        raise ValueError("dispatch storage corpus exceeds 64 MiB")


def install_dispatch_ports(case: Any, initial_stores: dict[str, Any]) -> dict[str, Any]:
    """Restore current dispatch shared-storage methods over native-shaped host I/O.

    Call after the authored full-account setup has installed ``connectedStorageRecords``
    and before ``startRequest()``.  The returned context is mutable; its Lua ``stores``
    and ``observations`` tables are updated by the actual product calls.
    """
    _validate_initial_stores(initial_stores)
    g = case.lua.globals()
    if g.owner is None:
        raise ValueError("dispatch ports require the authored full-account owner")

    # Restore only the high-level methods that the inherited start fixture replaces.
    # PendingJobSupportLogic has already been restored by the authored full-account
    # bridge and must retain its complete current method surface.
    _reload(case, "SharedEndgameStorageSupportLogic")
    _reload(case, "EndgameSnapshotStorageLogic")
    _reload(case, "SharedEndgameStorageLogic")
    _install_source_method(
        case, "RootDesk/MyDesk/Shared/Common/MasterDataValueLogic.mlua",
        "MasterDataValueLogic", "ReadStoragePages")

    # connect_actual_codec deliberately narrows DataService later in the authored
    # fixture. Keep exact current CSV-backed handles ready so activation immediately
    # before Start can restore only the datasets reached by this real product path.
    g.dispatchPortDataSets = case.lua.table_from({
        name: _dataset(case.lua, name) for name in DISPATCH_DATASETS
    })
    g.dispatchPortStores = case.lua.table_from(initial_stores, recursive=True)
    case.lua.execute(r'''
        dispatchPortIo={}
        dispatchPortArchiveSetCount=0
        dispatchPortActivateDone=false
        function dispatchPortActivate()
        if dispatchPortActivateDone then return end
        assert(connectedStorageRecords~=nil,'connected storage records not installed before dispatch start')
        assert(_DataStorageService~=nil,'connected DataStorage service not installed before dispatch start')
        local profile=assert(owner.PlayerComponent.ProfileCode)
        local userNamespace='USER:'..profile
        dispatchPortStores[userNamespace]=dispatchPortStores[userNamespace] or {}
        local userBucket=dispatchPortStores[userNamespace]
        -- The connected owner store is authoritative for the exact staged account.
        -- Bootstrap stores may also carry detached records; merge those without
        -- changing any overlapping durable account bytes.
        for key,raw in pairs(userBucket) do
            if connectedStorageRecords[key]~=nil then
                assert(connectedStorageRecords[key]==raw,'bootstrap/dispatch user store mismatch')
            else
                connectedStorageRecords[key]=raw
            end
        end
        for key,raw in pairs(connectedStorageRecords) do userBucket[key]=raw end

        local function observe(group,method,kind,name,keyCount,lengths)
            local bytes=0
            for _,length in ipairs(lengths or {}) do bytes=bytes+length end
            table.insert(dispatchPortIo,{group=group,method=method,kind=kind,name=name,
                keyCount=keyCount or 0,bytes=bytes,lengths=lengths or {}})
        end
        local function onePage(items)
            return {IsLastPage=true,
                GetCurrentPageDatas=function() return items end,
                LoadNextPageAndWait=function() return 0 end,
                MoveToNextPageAndWait=function() return 0 end}
        end
        -- Native DTO/enum shapes consumed by current SharedEndgameStorageLogic.
        DataStorageKeyInfo=function(key,version,tag)
            assert(type(key)=='string' and #key>0 and #key<=100,'DataStorageKeyInfo key bound')
            return {Key=key or '',Version=version or '',Tag=tag or ''}
        end
        SortDirection={Ascending='Ascending',Descending='Descending'}
        Environment.IsPublishedPlay=function() return true end

        -- Native dataset delivery only. Product catalog validation and selection
        -- remain unchanged and must accept the current checked-in rows themselves.
        local priorDataService=_DataService
        local priorGetTable=priorDataService~=nil and priorDataService.GetTable or nil
        _DataService={GetTable=function(_,name)
            local current=dispatchPortDataSets[name]
            if current~=nil then return current end
            if priorGetTable~=nil then return priorGetTable(priorDataService,name) end
            return nil
        end}
        assert(_SharedStoragePolicyCatalogLogic:EnsureLoaded(),
            'current shared-storage policy rejected: '..tostring(_SharedStoragePolicyCatalogLogic.LastErrorCode))
        assert(_SnapshotMatchCatalogLogic:EnsureLoaded(),
            'current snapshot-match catalog rejected: '..tostring(_SnapshotMatchCatalogLogic.LastErrorCode))
        assert(_CalendarRuleCatalogLogic:EnsureLoaded(),
            'current calendar catalog rejected: '..tostring(_CalendarRuleCatalogLogic.LastErrorCode))

        local priorService=assert(_DataStorageService)
        local priorUser=assert(priorService:GetUserDataStorage(profile))
        local priorBatchSet=priorUser.BatchSetAndWait
        local priorTransactSet=priorUser.TransactSetAndWait
        local priorBatchGet=priorUser.BatchGetAndWait
        local priorBatchDelete=priorUser.BatchDeleteAndWait
        -- Keep the authored aggregate/checkpoint meter intact while synchronising
        -- the bootstrap-derived backing store used by the new detached-user port.
        if priorBatchSet~=nil then priorUser.BatchSetAndWait=function(self,values)
            local code,keys=priorBatchSet(self,values)
            if code==0 then for key,raw in pairs(values) do userBucket[key]=raw end end
            return code,keys
        end end
        if priorTransactSet~=nil then priorUser.TransactSetAndWait=function(self,values)
            local code,keys=priorTransactSet(self,values)
            if code==0 then for key,raw in pairs(values) do userBucket[key]=raw end end
            return code,keys
        end end
        if priorBatchGet~=nil then priorUser.BatchGetAndWait=function(self,keys)
            return priorBatchGet(self,keys)
        end end
        if priorBatchDelete~=nil then priorUser.BatchDeleteAndWait=function(self,keys)
            local code,deleted=priorBatchDelete(self,keys)
            if code==0 then for _,key in ipairs(keys) do userBucket[key]=nil end end
            return code,deleted
        end end
        function priorUser:SetAndWait(key,raw)
            assert(type(key)=='string' and #key>0 and #key<=100)
            assert(type(raw)=='string' and #raw<=300000)
            connectedStorageRecords[key]=raw;userBucket[key]=raw
            observe('Set','SetAndWait','USER',profile,1,{#raw})
            -- Existing authored probe readers inspect this compatibility mirror.
            -- The bytes originate from the actual SaveUserJson SetAndWait above.
            if string.sub(key,1,14)=='auto-dispatch:' then
                dispatchRecords[key]=raw;dispatchPortArchiveSetCount=dispatchPortArchiveSetCount+1
            end
            return 0
        end
        function priorUser:GetAndWait(key)
            assert(type(key)=='string' and #key>0 and #key<=100)
            local raw=connectedStorageRecords[key]
            observe('Get','GetAndWait','USER',profile,1,{raw~=nil and #raw or 0})
            if raw==nil then return 1000002,'' end
            return 0,raw
        end
        function priorUser:DeleteAndWait(key)
            assert(type(key)=='string' and #key>0 and #key<=100)
            local existed=connectedStorageRecords[key]~=nil
            connectedStorageRecords[key]=nil;userBucket[key]=nil
            observe('Delete','DeleteAndWait','USER',profile,1,{})
            return existed and 0 or 1000002
        end

        local globalHandles={}
        local function globalStorage(name)
            if globalHandles[name]~=nil then return globalHandles[name] end
            assert(type(name)=='string' and #name>0 and #name<=64,'global storage name bound')
            local namespace='GLOBAL:'..name
            dispatchPortStores[namespace]=dispatchPortStores[namespace] or {}
            local bucket=dispatchPortStores[namespace]
            local storage={}
            function storage:SetByInfoAndWait(info,raw)
                assert(info~=nil and type(info.Key)=='string' and #info.Key>0 and #info.Key<=100)
                assert(type(raw)=='string' and #raw<=300000)
                bucket[info.Key]=raw
                observe('Set','SetByInfoAndWait','GLOBAL',name,1,{#raw})
                return 0
            end
            function storage:BatchGetAndWait(keys)
                assert(type(keys)=='table' and #keys<=25,
                    'dispatch global BatchGet requires explicit paging above 25 keys')
                local rows={};local lengths={}
                for _,key in ipairs(keys or {}) do
                    assert(type(key)=='string' and #key>0 and #key<=100)
                    local raw=bucket[key]
                    table.insert(lengths,raw~=nil and #raw or 0)
                    if raw~=nil then
                        table.insert(rows,{KeyInfo={Key=key},Value=raw})
                    end
                end
                observe('Get','BatchGetAndWait','GLOBAL',name,#(keys or {}),lengths)
                return 0,onePage(rows)
            end
            function storage:DeleteAndWait(key)
                assert(type(key)=='string' and #key>0 and #key<=100)
                local existed=bucket[key]~=nil;bucket[key]=nil
                observe('Delete','DeleteAndWait','GLOBAL',name,1,{})
                return existed and 0 or 1000002
            end
            globalHandles[name]=storage;return storage
        end

        local sortableHandles={}
        local function sortableStorage(name)
            if sortableHandles[name]~=nil then return sortableHandles[name] end
            assert(type(name)=='string' and #name>0 and #name<=64,'sortable storage name bound')
            local namespace='SORTABLE:'..name
            dispatchPortStores[namespace]=dispatchPortStores[namespace] or {}
            local bucket=dispatchPortStores[namespace]
            local storage={}
            function storage:GetSortedAndWait(direction,minimum,maximum)
                assert(direction==SortDirection.Ascending,
                    'dispatch sortable port supports the current ascending query only')
                assert(type(minimum)=='number' and minimum==math.floor(minimum)
                    and minimum==minimum and math.abs(minimum)<2^53
                    and type(maximum)=='number' and maximum==math.floor(maximum)
                    and maximum==maximum and math.abs(maximum)<2^53)
                local rows={}
                for key,value in pairs(bucket) do
                    if value>=minimum and value<=maximum then
                        table.insert(rows,{KeyInfo={Key=key},Value=value})
                    end
                end
                table.sort(rows,function(a,b)
                    if a.Value~=b.Value then return a.Value<b.Value end
                    return a.KeyInfo.Key<b.KeyInfo.Key
                end)
                assert(#rows<=25,'dispatch sortable port requires explicit paging above 25 rows')
                observe('ListSorted','GetSortedAndWait','SORTABLE',name,0,{})
                return 0,onePage(rows)
            end
            function storage:SetAndWait(key,value)
                assert(type(key)=='string' and #key>0 and #key<=100)
                assert(type(value)=='number' and value==math.floor(value) and math.abs(value)<2^53,
                    'sortable value must be a finite safe integer')
                bucket[key]=value
                observe('Set','SetAndWait','SORTABLE',name,1,{8})
                return 0
            end
            function storage:BatchDeleteAndWait(keys)
                assert(type(keys)=='table' and #keys>0 and #keys<=25,
                    'dispatch sortable BatchDelete requires explicit paging above 25 keys')
                for _,key in ipairs(keys or {}) do bucket[key]=nil end
                observe('Delete','BatchDeleteAndWait','SORTABLE',name,#(keys or {}),{})
                return 0,keys
            end
            function storage:DeleteAndWait(key)
                assert(type(key)=='string' and #key>0 and #key<=100)
                local existed=bucket[key]~=nil;bucket[key]=nil
                observe('Delete','DeleteAndWait','SORTABLE',name,1,{})
                return existed and 0 or 1000002
            end
            sortableHandles[name]=storage;return storage
        end
        _DataStorageService={
            GetUserDataStorage=function(_,id)
                assert(id==profile,'dispatch port only owns the connected account')
                return priorUser
            end,
            GetGlobalDataStorage=function(_,name)return globalStorage(name) end,
            GetSortableDataStorage=function(_,name)return sortableStorage(name) end,
        }
        dispatchPortActivateDone=true
        end

        -- The prime integration hook may run either immediately before Start or at
        -- the existing save-pipeline hook.  If the connected storage exists now,
        -- activate directly.  Otherwise defer only the engine-port installation to
        -- the first real StartAutoExploration call and delegate to the original
        -- product method unchanged.
        if connectedStorageRecords~=nil and _DataStorageService~=nil then
            dispatchPortActivate()
        else
            local actualStart=_FacilityJobApplicationLogic.StartAutoExploration
            _FacilityJobApplicationLogic.StartAutoExploration=function(self,...)
                dispatchPortActivate()
                return actualStart(self,...)
            end
        end
    ''')
    return {
        "case": case,
        "stores": g.dispatchPortStores,
        "observations": g.dispatchPortIo,
        "initialStores": initial_stores,
        "profile": str(g.owner.PlayerComponent.ProfileCode),
    }


def export_dispatch_stores(context: dict[str, Any]) -> dict[str, Any]:
    case = context["case"]
    return _plain(case, context["stores"])


def summarize_dispatch_ports(context: dict[str, Any]) -> dict[str, Any]:
    events = _plain(context["case"], context["observations"])
    groups = {
        name: {"executed": False, "calls": 0, "credits": 0, "bytes": 0}
        for name in ("Get", "Set", "Delete", "ListSorted")
    }
    for row in events:
        group = row["group"]
        bucket = groups[group]
        bucket["executed"] = True
        bucket["calls"] += 1
        bucket["bytes"] += int(row.get("bytes", 0))
        if group == "Set":
            if row["kind"] == "SORTABLE":
                bucket["credits"] += max(1, int(row.get("keyCount", 0)))
            else:
                bucket["credits"] += max(1, math.ceil(int(row.get("bytes", 0)) / 4000))
        elif group == "Get":
            # BatchGet charges each requested key independently, including missing
            # keys. Per-key lengths prevent several short/missing values from being
            # collapsed into one under-counted aggregate credit.
            lengths = row.get("lengths", [])
            if len(lengths) != int(row.get("keyCount", 0)):
                raise AssertionError("dispatch Get observation lost per-key lengths")
            bucket["credits"] += sum(max(1, math.ceil(int(length) / 4000)) for length in lengths)
        elif group == "Delete":
            bucket["credits"] += max(1, int(row.get("keyCount", 0)))
        elif group == "ListSorted":
            bucket["credits"] += 1
    g = context["case"].lua.globals()
    return {
        "groups": groups,
        "actualArchiveSetCalls": int(g.dispatchPortArchiveSetCount),
        "replacesReconstructedArchiveCost": True,
        "eventCount": len(events),
        "nativeBillingMeasured": False,
        "hostOnly": True,
    }


def user_record(context: dict[str, Any], key: str) -> str | None:
    stores = export_dispatch_stores(context)
    return stores.get("USER:" + context["profile"], {}).get(key)


def collect_dispatch_ports(context: dict[str, Any]) -> dict[str, Any]:
    """Return prime-facing measured metadata plus the mutable completed store map."""
    return {
        "summary": summarize_dispatch_ports(context),
        "_connectedStores": export_dispatch_stores(context),
    }


def sha256_text(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
