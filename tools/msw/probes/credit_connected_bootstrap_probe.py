"""Actual 13-domain bootstrap, four login hooks, leave and cold-load host trace.

Only engine facilities (JSON, entities, DataService, timer/clock and DataStorage)
are ports. Account initialization/migration, readiness, validation, codecs,
coordinator, login applications and backup publication run current mLua methods.
An empty shared store is an explicit scenario, never an assumed production state.
No native billing, network, Maker or operational acceptance is claimed.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tools/msw'))
sys.path.insert(0, str(ROOT / 'tools/msw/probes'))

from credit_connected_account_probe import account_case
from credit_authored_exploration_flow_probe import (
    _reload, _install_source_method, canonical,
    _install_connected_engine_context, _capture_connected_engine_context,
)
from credit_capacity_scenario import producer_hashes, PRODUCER_MANIFEST_KIND


BOOTSTRAP_CLASSES = (
    'SkillCompatibilityCatalogLogic', 'ItemUseCatalogLogic', 'ContentBuildCatalogLogic',
    'EquipmentOptionContractLogic',
    # Inventory repair and combat max-HP read optimized-equipment bonuses through this logic.
    'EquipmentOptimizationLogic',
    'StorageRetryBackoffLogic',
    'CharacterRelationshipCatalogLogic', 'MasterDataRepositoryLogic',
    'GrowthPolicyRulesLogic', 'SkillCatalogIntegrityPolicyLogic', 'SkillCatalogSupportLogic',
    'AllianceCatalogLogic', 'MarketCatalogLogic', 'WeaponSourceCatalogLogic',
    'ChampionsRewardDomainLogic', 'ChampionsLeagueCatalogLogic', 'ExpeditionPresentationRuleCatalogLogic',
    'ManualExplorationPresentationCatalogLogic', 'FacilityPresentationRuleCatalogLogic',
    'UIPresentationRuleCatalogLogic', 'PresentationAssetVariantCatalogLogic',
    'UIPresentationFeatureCatalogLogic', 'UIScreenFocusPolicyCatalogLogic',
    'ScreenShakeCatalogLogic', 'DialogCatalogLogic', 'AutoBattlerAdoptionDataValidatorLogic',
    'ContentValidatorLogic', 'CatalogRuntimeStateLogic', 'CatalogFeatureAvailabilityLogic', 'ProjectReadinessLogic',
    'PresentationEffectCatalogLogic', 'UIMotionPresetCatalogLogic', 'OperatorCatalogLogic',
    'TreasureChestRewardCatalogLogic', 'PartyStatusHudPresentationCatalogLogic', 'LeagueEmblemCatalogLogic',
    'SharedStorageLogic', 'LiveOpsOverrideSupportLogic', 'LiveOpsCatalogLogic',
    'OperationalFlagLogic', 'MailCatalogLogic', 'ObjectiveCatalogLogic',
    # Login facts resolve league milestones (ObjectiveProgressLogic -> LeagueSeasonRewardDomainLogic).
    'LeagueCatalogLogic', 'LeagueSeasonRewardDomainLogic',
    'ObjectiveProgressPayloadPolicyLogic', 'ObjectiveProgressLogic', 'ExpeditionProgressionDomainLogic',
    'ManualExplorationRivalPlunderPolicyLogic',
    'AccountLoginHookRegistryLogic', 'GameplayFactOutboxLogic',
    'GeneralMailLogic', 'GlobalMailCampaignLogic', 'PersonalMailDeliveryLogic',
    'PersonalMailQueueStorageLogic',
    'PersistenceBootstrapWriteBatchLogic', 'PersistenceRecoveryLogic',
    'PersistenceSessionOwnershipLogic', 'LiveOpsJournalStorageLogic',
    'OperatorOperationReceiptLogic', 'PlayerSaveCoordinatorComponent',
    'PlayerDBManagerComponent',
)


NATIVE_PORTS = r'''
    DataStorageKeyInfo=function(key,version,tag)return {Key=key,Version=version,Tag=tag}end
    bootPhase='WORLD_START'
    bootIo={};bootTimers={};bootLogs={};bootKickCount=0;bootFailure=nil
    local serial=0
    _UtilLogic.NewGuid=function()
        serial=serial+1
        return string.format('00000000-0000-0000-0000-%012d',serial)
    end
    -- Native UtilLogic contract: returns an engine random number in [0,1).
    -- Retry jitter changes only host timing; it never feeds gameplay/replay RNG.
    _UtilLogic.RandomDouble=function() return math.random() end
    -- MSW DateTime.Elapsed uses the 0001-01-01 epoch; gameplay schedules persist
    -- Unix milliseconds only after UtcSchedulePolicyLogic normalizes this value.
    bootUnixNowMs=1789876800000
    DateTime.UtcNow.Elapsed=_UtcSchedulePolicyLogic.UnixEpochOffsetMs+bootUnixNowMs
    _UtilLogic.ElapsedSeconds=100
    Environment={IsPublishedPlay=function()return true end,IsMakerPlay=function()return false end}
    KickReason={WorldError='WorldError'}
    function wait(seconds)
        _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+seconds
        DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+math.floor(seconds*1000)
    end
    local function capture(kind,message)
        table.insert(bootLogs,{kind=kind,message=tostring(message),phase=bootPhase})
    end
    log=function(message)capture('log',message)end
    log_warning=function(message)capture('warning',message)end
    log_error=function(message)capture('error',message)end
    _TimerService={}
    function _TimerService:SetTimerRepeat(callback,interval,initial)
        table.insert(bootTimers,{callback=callback,interval=interval,initial=initial,repeatTimer=true})
        return #bootTimers
    end
    function _TimerService:SetTimerOnce(callback,delay)
        table.insert(bootTimers,{callback=callback,initial=delay,repeatTimer=false})
        return #bootTimers
    end
    function _TimerService:ClearTimer(id)
        if bootTimers[id] then bootTimers[id].cancelled=true end
    end
    _UserService={UserEntities={Values={accountOwner}},
        GetUserEntityByUserId=function(_,id)
            if id==accountOwner.PlayerComponent.UserId then return accountOwner end
        end,
        KickUser=function()bootKickCount=bootKickCount+1 end}
    _WorldInstanceService={WorldInstanceId='host-bootstrap-instance'}
    -- Native UserDataSet.FindRow/GetRow and UserDataRow.GetItem contracts;
    -- values still come from the current CSV-backed GetCell, not rule stubs.
    local getTable=_DataService.GetTable
    _DataService.GetTable=function(self,name)
        local data=getTable(self,name)
        if data==nil then return nil end
        function data:GetRow(index)
            if type(index)~='number' or index%1~=0 or index<1 or index>self:GetRowCount() then return nil end
            return {GetItem=function(_,column)return self:GetCell(index,column)end}
        end
        function data:FindRow(column,value)
            for index=1,self:GetRowCount() do
                if self:GetCell(index,column)==value then return self:GetRow(index)end
            end
            return nil
        end
        return data
    end
    function bootRecord(method,storeName,values,keys,code)
        local sizes={}
        for key,raw in pairs(values or {}) do
            assert(type(raw)=='string','native storage values must be strings')
            sizes[key]=#raw
        end
        table.insert(bootIo,{method=method,store=storeName,phase=bootPhase,
            values=sizes,keys=copy(keys or {}),code=code or 0})
    end
    local function injected(method)
        return bootFailure~=nil and bootFailure.method==method
            and (bootFailure.phase==nil or bootFailure.phase==bootPhase)
    end
    local function storage(name)
        bootStores[name]=bootStores[name] or {}
        local records=bootStores[name]
        local result={UserId=accountOwner.PlayerComponent.ProfileCode}
        function result:GetAndWait(key)
            local fail=injected('GetAndWait')
            local raw=records[key]
            local code=fail and bootFailure.code or (raw==nil and 1000002 or 0)
            bootRecord('GetAndWait',name,{[key]=fail and '' or raw or ''},{key},code)
            return code,fail and '' or raw or ''
        end
        function result:BatchGetAndWait(keys)
            -- Current bootstrap has thirteen keys and checkpoint readers at most
            -- eight. Do not pretend that this bounded native port tested pages.
            assert(#keys<=25,'bootstrap native port requires an explicit page implementation')
            local fail=injected('BatchGetAndWait')
            local values,rows={},{}
            for _,key in ipairs(keys) do
                values[key]=fail and '' or records[key] or ''
                if not fail and records[key]~=nil then
                    table.insert(rows,{KeyInfo={Key=key},Value=records[key]})
                end
            end
            local code=fail and bootFailure.code or 0
            bootRecord('BatchGetAndWait',name,values,keys,code)
            return code,{IsLastPage=true,GetCurrentPageDatas=function()return rows end}
        end
        local function write(method,values)
            local keys={}
            for key,raw in pairs(values) do
                assert(type(raw)=='string' and #raw<=300000 and #key<=100)
                table.insert(keys,key)
            end
            if method=='TransactSetAndWait' or method=='TransactSetByInfoAndWait' then assert(#keys<=20) end
            local fail=injected(method)
            local code=fail and bootFailure.code or 0
            bootRecord(method,name,values,keys,code)
            if not fail or bootFailure.afterCommit then
                for key,raw in pairs(values) do records[key]=raw end
            end
            return code,(not fail or bootFailure.afterCommit) and keys or {}
        end
        function result:BatchSetAndWait(values)return write('BatchSetAndWait',values)end
        function result:TransactSetAndWait(values)return write('TransactSetAndWait',values)end
        function result:TransactSetByInfoAndWait(tagged)
            local values={}
            for info,raw in pairs(tagged) do values[info.Key]=raw end
            local code,keys=write('TransactSetByInfoAndWait',values)
            local infos={}
            for _,key in ipairs(keys) do table.insert(infos,{Key=key}) end
            return code,infos
        end
        function result:SetAndWait(key,raw)local code=write('SetAndWait',{[key]=raw});return code end
        function result:UpdateAndWait(key,expected,raw)
            assert(#raw<=50000)
            if records[key]~=expected then
                bootRecord('UpdateAndWait',name,{[key]=raw},{key},2000000)
                return 2000000,records[key]
            end
            local code=write('UpdateAndWait',{[key]=raw});return code,records[key]
        end
        function result:DeleteAndWait(key)
            bootRecord('DeleteAndWait',name,nil,{key},0);records[key]=nil;return 0
        end
        function result:BatchDeleteAndWait(keys)
            bootRecord('BatchDeleteAndWait',name,nil,keys,0)
            for _,key in ipairs(keys)do records[key]=nil end
            return 0,keys
        end
        return result
    end
    _DataStorageService={
        GetUserDataStorage=function(_,id)return storage('USER:'..id)end,
        GetGlobalDataStorage=function(_,name)return storage('GLOBAL:'..name)end,
        GetSortableDataStorage=function(_,name)
            error('unimplemented sortable native call: '..name)
        end}
    -- Trace wrappers change only the phase label around the actual method.
    function bootTraceMethod(target,method,phase)
        local original=assert(target[method],method)
        target[method]=function(self,...)
            local previous=bootPhase;bootPhase=phase
            local result=table.pack(pcall(original,self,...))
            bootPhase=previous
            if not result[1] then error(result[2])end
            return table.unpack(result,2,result.n)
        end
    end
'''


def plain(case, value: Any) -> Any:
    g = case.lua.globals()
    return json.loads(str(g._HttpService.JSONEncode(g._HttpService, value)))


def bootstrap_case(stores: dict | None = None, *, profile: str = 'host-connected-account',
                   mail_enabled_fixture: bool = False,
                   engine_context: dict[str, Any] | None = None):
    case = account_case()
    for name in BOOTSTRAP_CLASSES:
        _reload(case, name)
    g = case.lua.globals()
    # Engine Component/Logic base methods, not application acceptance stubs.
    for target in case.h.classes.values():
        if target.IsServer is None:
            target.IsServer = lambda *_: True
    g.accountOwner.PlayerComponent.ProfileCode = profile
    g.accountOwner.PlayerComponent.UserId = 'host-connected-user'
    supplied = dict(stores or {})
    if mail_enabled_fixture:
        # Explicit positive-path native storage input, NOT a changed CSV or a
        # product IsFeatureEnabled bypass. Defaults currently disable mail.
        name = g._SharedStorageLogic.ResolveStorageName(g._SharedStorageLogic, 'DE_OPERATIONAL_FLAGS_V1')
        namespace = 'GLOBAL:' + str(name)
        if namespace in supplied:
            raise ValueError('mail fixture cannot overwrite supplied operational state')
        supplied[namespace] = {'operational-flags:state:v1': canonical({
            'schemaVersion': 1, 'revision': 1, 'values': {'GENERAL_MAIL_ENABLED': 'true'}})}
    g.bootStores = case.lua.table_from(supplied, recursive=True)
    case.lua.execute(NATIVE_PORTS)
    # Optional continuous host input shared with the authored dispatch probe.
    # None preserves the historical bootstrap clock/GUID fixture exactly.
    case.engine_context = engine_context
    _install_connected_engine_context(case, engine_context)
    case.lua.execute(r'''
        owner=accountOwner
        manager=_PlayerDBManagerComponent;coordinator=_PlayerSaveCoordinatorComponent
        manager.Entity=owner;coordinator.Entity=owner
        local resolve=owner.GetComponent
        owner.GetComponent=function(self,name)
            if name=='script.PlayerDBManagerComponent' then return manager end
            if name=='script.PlayerSaveCoordinatorComponent' then return coordinator end
            return resolve(self,name)
        end
        _DiagnosticLogLogic:ConfigureStorageMetrics(true)
        for _,entry in ipairs({
            {_GameplayFactOutboxLogic,'LOGIN_FACT'},
            {_GeneralMailLogic,'MAILBOX_MAINTENANCE'},
            {_GlobalMailCampaignLogic,'GLOBAL_MAIL'},
            {_PersonalMailDeliveryLogic,'PERSONAL_MAIL'}}) do
            bootTraceMethod(entry[1],'OnAccountLogin',entry[2])
            entry[1]:OnBeginPlay()
        end
        bootTraceMethod(_PersistenceBootstrapWriteBatchLogic,'LoadBootstrapStoragePayloads','BOOTSTRAP_READ')
        bootTraceMethod(manager,'CommitBootstrapWrites','BOOTSTRAP_COMMIT')
        bootTraceMethod(_PersistenceRecoveryLogic,'Preserve','PRE_MIGRATION_BACKUP')
        local actualValidateAll=_ContentValidatorLogic.ValidateAll
        _ContentValidatorLogic.ValidateAll=function(self)
            local result=actualValidateAll(self)
            bootContentValidation=copy(result)
            return result
        end
        local actualRunLogin=_AccountLoginHookRegistryLogic.RunLoginWithProgress
        _AccountLoginHookRegistryLogic.RunLoginWithProgress=function(self,hookOwner,control,progress)
            bootPreHookLogical={}
            for _,descriptor in ipairs(_PersistenceDomainRegistryLogic:GetDescriptors()) do
                local component=hookOwner:GetComponent(descriptor.componentType)
                assert(component~=nil and component.PayloadJson~=nil)
                bootPreHookLogical[descriptor.key]=component.PayloadJson
            end
            return actualRunLogin(self,hookOwner,control,progress)
        end
        _OperationalFlagLogic:OnBeginPlay()
        assert(_LiveOpsCatalogLogic.IsReady,'current LiveOps catalog did not load')
        assert(_OperationalFlagLogic:IsFeatureEnabled('OBJECTIVES_ENABLED'),'objectives are not enabled in this scenario')
    ''')
    return case


def summarize(events: list[dict]) -> dict:
    totals = {'Get': 0, 'Set': 0, 'Delete': 0, 'nativeCalls': len(events)}
    phases: dict[str, dict[str, int]] = {}
    for event in events:
        method = event['method']
        group = 'List' if method == 'GetPagesAndWait' else 'Delete' if 'Delete' in method else 'Get' if 'Get' in method else 'Set'
        cost = (1 if group == 'List' else len(event['keys']) if group == 'Delete' else
                sum(max(1, (size + 3999) // 4000) for size in event['values'].values()))
        if method in ('TransactSetAndWait', 'TransactSetByInfoAndWait'):
            cost *= 2
        totals[group] = totals.get(group, 0) + cost
        row = phases.setdefault(event['phase'], {'Get': 0, 'Set': 0, 'Delete': 0, 'nativeCalls': 0})
        row[group] = row.get(group, 0) + cost
        row['nativeCalls'] += 1
    if any(sum(row.get(group, 0) for row in phases.values()) != totals[group] for group in totals):
        raise AssertionError('bootstrap phase sum diverged from native-port trace')
    return {'totals': totals, 'byPhase': phases,
            'actualBillingMeasured': False, 'allNativeCallsMetered': True}


def load_once(case, *, failure: dict | None = None) -> dict:
    g = case.lua.globals()
    g.bootFailure = case.lua.table_from(failure, recursive=True) if failure else None
    g.bootPhase = 'LOGIN_TOTAL'
    g.manager.LoadAndBootstrap(g.manager)
    _capture_connected_engine_context(case, getattr(case, 'engine_context', None))
    keys = [row['key'] for row in case.descriptors]
    logical = {}
    if g.manager.LoadSucceeded:
        for row in case.descriptors:
            component = g.owner.GetComponent(g.owner, row['componentType'])
            logical[row['key']] = str(component.PayloadJson)
    stores = plain(case, g.bootStores)
    stored = stores.get('USER:' + str(g.owner.PlayerComponent.ProfileCode), {})
    # Native-port storage inspection is independent of admission success. A
    # rejected partial account still owns its persisted domains; do not report
    # an empty store merely because the real load gate correctly stayed closed.
    expanded = g._PersistenceAccountLayoutLogic.Expand(g._PersistenceAccountLayoutLogic,
        case.lua.table_from(stored), case.lua.table_from(keys))
    domains = plain(case, expanded['values']) if expanded.ok else {}
    logs = plain(case, g.bootLogs)
    terminal_reason = ''
    login_hook_count = 0
    for row in reversed(logs):
        marker = 'DE-PH3 LOAD_TERMINAL reason='
        if marker in row['message']:
            terminal_reason = row['message'].split(marker, 1)[1]
        hook_marker = 'DE-ACCOUNT LOGIN_HOOKS_DONE count='
        if hook_marker in row['message'] and login_hook_count == 0:
            login_hook_count = int(row['message'].split(hook_marker, 1)[1])
    one_shot_timer_count = 0
    for _, timer in g.bootTimers.items():
        if not bool(timer.repeatTimer):
            one_shot_timer_count += 1
    content_validation = plain(case, g.bootContentValidation) if g.bootContentValidation is not None else None
    pre_hook = plain(case, g.bootPreHookLogical) if g.bootPreHookLogical is not None else {}
    return {
        'requestReady': bool(g.manager.RequestReady),
        'loadComplete': bool(g.manager.LoadComplete),
        'loadSucceeded': bool(g.manager.LoadSucceeded),
        'unsafeSession': bool(g.manager.UnsafeSession),
        'generalMailEnabled': bool(g._OperationalFlagLogic.IsFeatureEnabled(g._OperationalFlagLogic, 'GENERAL_MAIL_ENABLED')),
        'registeredDomainCount': len(keys),
        'hydratedDomainCount': len(logical),
        'persistedDomains': sorted(key for key in domains if key in keys),
        'physicalDomainKeys': sorted(key for key in stored if key in keys),
        'dirtyAfterLogin': bool(g.coordinator.IsDirty(g.coordinator)),
        'loadAttempt': int(g.manager.LoadAttempt),
        'loadRetryTimerId': int(g.manager.LoadRetryTimerId),
        'oneShotTimerCount': one_shot_timer_count,
        'projectReadinessReady': bool(g._ProjectReadinessLogic.IsReady),
        'projectReadinessCode': str(g._ProjectReadinessLogic.LastCode),
        'contentValidation': content_validation,
        'preHookDomainCount': len(pre_hook),
        'loginHookCount': login_hook_count,
        'terminalReason': terminal_reason,
        'storage': summarize(plain(case, g.bootIo)),
        'kickCount': int(g.bootKickCount),
        'nativeLoadExecuted': False,
        '_case': case, '_stores': stores, '_logical': logical, '_preHookLogical': pre_hook,
        '_stored': stored, '_domains': domains, '_events': plain(case, g.bootIo), '_logs': logs,
        '_engineContext': getattr(case, 'engine_context', None),
    }


def public(report: dict) -> dict:
    return {key: value for key, value in report.items() if not key.startswith('_')}


def _profile_store(stores: dict, profile: str = 'host-connected-account') -> dict:
    return stores.get('USER:' + profile, {})


def _component_json(case, component_type: str) -> dict:
    g = case.lua.globals()
    component = g.owner.GetComponent(g.owner, component_type)
    if component is None or component.PayloadJson is None:
        raise AssertionError('component payload missing: ' + component_type)
    return json.loads(str(component.PayloadJson))


def _decode_profile_store(case, stored: dict) -> dict[str, str]:
    g = case.lua.globals()
    keys = [row['key'] for row in case.descriptors]
    expanded = g._PersistenceAccountLayoutLogic.Expand(g._PersistenceAccountLayoutLogic,
        case.lua.table_from(stored), case.lua.table_from(keys))
    assert expanded.ok, expanded.code
    encoded = dict(expanded['values'].items())
    decoded = g._PersistenceDomainRegistryLogic.DecodePayloads(
        g._PersistenceDomainRegistryLogic,
        case.lua.table_from(encoded, recursive=True),
        case.lua.table_from(keys))
    if not decoded.ok:
        raise AssertionError('stored profile decode failed: ' + str(decoded.code))
    return {key: str(decoded['values'][key]) for key in keys}


def _expand_profile_store(case, stored: dict) -> dict[str, str]:
    """Read logical encoded bytes through the actual physical-layout decoder."""
    g = case.lua.globals()
    keys = [row['key'] for row in case.descriptors]
    expanded = g._PersistenceAccountLayoutLogic.Expand(g._PersistenceAccountLayoutLogic,
        case.lua.table_from(stored), case.lua.table_from(keys))
    if not expanded.ok:
        raise AssertionError('stored layout expansion failed: ' + str(expanded.code))
    values = dict(expanded['values'].items())
    if set(values) != set(keys):
        raise AssertionError('stored layout does not contain exactly all thirteen domains')
    return {key: str(values[key]) for key in keys}


def _collect_current_stored(case) -> dict[str, str]:
    g = case.lua.globals()
    keys = [row['key'] for row in case.descriptors]
    collected = g._PersistenceDomainRegistryLogic.CollectPayloadsResult(
        g._PersistenceDomainRegistryLogic, g.owner, case.lua.table_from(keys))
    if not collected.ok:
        raise AssertionError('current payload collection failed: ' + str(collected.code))
    return {key: str(collected['values'][key]) for key in keys}


def _collect_current_logical(case) -> dict[str, str]:
    g = case.lua.globals()
    values: dict[str, str] = {}
    for row in case.descriptors:
        component = g.owner.GetComponent(g.owner, row['componentType'])
        if component is None or component.PayloadJson is None:
            raise AssertionError('current logical payload missing: ' + row['key'])
        values[row['key']] = str(component.PayloadJson)
    return values


def run_dispatch_handoff_scenario(*, engine_context: dict[str, Any] | None = None, case=None) -> dict:
    """Finalize first-login persistence through the normal save API for authored dispatch."""
    if case is None:
        case = bootstrap_case(engine_context=engine_context)
    login = load_once(case)
    if not login['requestReady'] or login['hydratedDomainCount'] != 13:
        raise AssertionError('dispatch handoff first login rejected: ' + canonical(public(login)))
    g = case.lua.globals()
    keys = [row['key'] for row in case.descriptors]
    dirty_before = [str(value) for _, value in g.coordinator.GetDirtyKeys(g.coordinator).items()]
    logical_before = _collect_current_logical(case)
    login_fact_events = [row for row in login['_events'] if row['phase'] == 'LOGIN_FACT']
    # The login UoW defers fact persistence to the normal flush. Prove the
    # authored hook produced exactly one attendance and its receipt, rather
    # than requiring an obsolete extra storage round-trip during the hook.
    fact_roots = {key: json.loads(logical_before[key]) for key in
                  ('QuestProgress', 'AchievementProgress', 'GameplayFactOutbox')}
    for key in ('QuestProgress', 'AchievementProgress'):
        if fact_roots[key].get('facts', {}).get('LOGIN') != 1:
            raise AssertionError('actual LOGIN_FACT attendance missing or duplicated: ' + key)
    policy = g._UtcSchedulePolicyLogic
    now = policy.NowUtcMs(policy)
    login_id = 'login:' + str(g.owner.PlayerComponent.UserId) + ':day:' + str(
        policy.GetGameDayIndex(policy, now))
    outbox = fact_roots['GameplayFactOutbox']
    if outbox.get('receipts', {}).get(login_id) != now:
        raise AssertionError('actual LOGIN_FACT receipt missing or changed')
    if set(outbox.get('pending', {})) - {'schemaVersion'}:
        raise AssertionError('actual LOGIN_FACT left undrained facts')
    if not set(fact_roots).issubset(dirty_before):
        raise AssertionError('actual LOGIN_FACT deferred domains are not dirty')
    login_fact_write_keys = [sorted(row['keys']) for row in login_fact_events if 'Set' in row['method']]
    event_start = len(plain(case, g.bootIo))
    g.bootPhase = 'DISPATCH_HANDOFF_FLUSH'
    if not g.manager.SaveDirtyAndWait(g.manager, 'CONNECTED_DISPATCH_HANDOFF'):
        raise AssertionError('normal first-login dirty flush failed before dispatch handoff')
    _capture_connected_engine_context(case, getattr(case, 'engine_context', None))
    flush_events = plain(case, g.bootIo)[event_start:]
    if g.coordinator.IsDirty(g.coordinator):
        raise AssertionError('dispatch handoff retained dirty domains after normal save')
    logical_after = _collect_current_logical(case)
    if logical_after != logical_before:
        raise AssertionError('normal dirty save mutated logical account state')
    stores = plain(case, g.bootStores)
    stored = dict(_profile_store(stores))
    _expand_profile_store(case, stored)
    physical_keys = {str(g._PersistenceAccountLayoutLogic.Anchor(
        g._PersistenceAccountLayoutLogic, key)) for key in keys}
    stored = {key: stored[key] for key in physical_keys}
    decoded = _decode_profile_store(case, stored)
    changed = [key for key in keys if json.loads(decoded[key]) != json.loads(logical_after[key])]
    if changed:
        raise AssertionError('dispatch handoff stored/logical mismatch: ' + canonical(changed))
    bootstrap_writes = [row for row in login['_events']
                        if row['phase'] == 'BOOTSTRAP_COMMIT' and 'Set' in row['method']]
    bootstrap_keys = sorted({key for row in bootstrap_writes for key in row['keys']})
    if bootstrap_keys != sorted(physical_keys):
        raise AssertionError('empty-account bootstrap did not write exactly the physical domain roots')
    return {
        'login': public(login),
        'dirtyKeysBeforeFlush': sorted(dirty_before),
        'bootstrapMissingOnlyKeys': bootstrap_keys,
        'loginFactWriteKeys': login_fact_write_keys,
        'loginFactStorage': summarize(login_fact_events),
        'loginFactCommitMode': 'DEFERRED_TO_NORMAL_FLUSH',
        'normalFlushStorage': summarize(flush_events),
        'domainCount': len(keys),
        'logicalStoredEquivalent': True,
        'requestReadyAfterFlush': bool(g.manager.RequestReady),
        '_case': case,
        '_logical': logical_after,
        '_stored': stored,
        '_stores': stores,
        '_engineContext': getattr(case, 'engine_context', None),
        '_preDispatchAccount': {'logical': logical_after, 'stored': stored},
    }


def run_mail_enabled_scenario() -> dict:
    """Exercise the real mail hooks from one explicit valid operational-flag document."""
    case = bootstrap_case(mail_enabled_fixture=True)
    first = load_once(case)
    if not first['requestReady'] or not first['generalMailEnabled']:
        raise AssertionError('mail-enabled first login rejected: ' + canonical(public(first))
                             + '\n' + canonical(first['_logs'][-12:]))
    first_mail = _component_json(case, 'script.PlayerGeneralMailComponent')
    first_achievements = _component_json(case, 'script.PlayerAchievementProgressComponent')
    first_resources = _component_json(case, 'script.PlayerResourceComponent')
    first_mail_ids = sorted(key for key in first_mail.get('mails', {}) if key != 'schemaVersion')
    first_login_count = int(first_achievements.get('facts', {}).get('LOGIN', 0))
    first_gold = int(first_resources.get('wallet', {}).get('gold', 0))
    if first_mail_ids != [] or first_login_count != 1:
        raise AssertionError('mail/attendance first-login state unexpected')

    g = case.lua.globals()
    before_leave_events = len(plain(case, g.bootIo))
    g.bootPhase = 'MAIL_ENABLED_LEAVE'
    if not g.coordinator.FlushOnLeave(g.coordinator):
        raise AssertionError('mail-enabled leave failed')
    leave_events = plain(case, g.bootIo)[before_leave_events:]
    stores = plain(case, g.bootStores)
    stored_mail = _profile_store(stores)[next(
        row['key'] for row in case.descriptors if row['componentType'] == 'script.PlayerGeneralMailComponent')]

    cold_case = bootstrap_case(stores)
    cold = load_once(cold_case)
    if not cold['requestReady'] or not cold['generalMailEnabled']:
        raise AssertionError('mail-enabled cold login rejected: ' + canonical(public(cold)))
    cold_mail = _component_json(cold_case, 'script.PlayerGeneralMailComponent')
    cold_achievements = _component_json(cold_case, 'script.PlayerAchievementProgressComponent')
    cold_resources = _component_json(cold_case, 'script.PlayerResourceComponent')
    cold_mail_ids = sorted(key for key in cold_mail.get('mails', {}) if key != 'schemaVersion')
    cold_login_count = int(cold_achievements.get('facts', {}).get('LOGIN', 0))
    cold_gold = int(cold_resources.get('wallet', {}).get('gold', 0))
    if cold_mail_ids != first_mail_ids or cold_login_count != first_login_count or cold_gold != first_gold:
        raise AssertionError('same-day mail/attendance login duplicated state')
    if cold['dirtyAfterLogin']:
        raise AssertionError('same-day duplicate login left an unexpected dirty domain')
    cold_profile = _profile_store(cold['_stores'])
    if cold_profile.get('GeneralMail') != stored_mail:
        raise AssertionError('same-day mailbox maintenance rewrote persisted mailbox')
    return {
        'firstLogin': public(first),
        'leaveStorage': summarize(leave_events),
        'coldLogin': public(cold),
        'loginMailCount': len(first_mail_ids),
        'attendanceCount': first_login_count,
        'goldBeforeClaim': first_gold,
        'sameDayDuplicateMail': len(cold_mail_ids) - len(first_mail_ids),
        'sameDayDuplicateAttendance': cold_login_count - first_login_count,
        'sameDayExtraGold': cold_gold - first_gold,
        '_afterLeaveStores': stores,
        '_firstMail': first_mail,
        '_coldMail': cold_mail,
    }


def run_exhaustion_scenario() -> dict:
    """Inject one bootstrap read exhaustion and verify terminal no-retry behavior."""
    case = bootstrap_case()
    before = dict(_profile_store(plain(case, case.lua.globals().bootStores)))
    result = load_once(case, failure={
        'method': 'BatchGetAndWait', 'phase': 'BOOTSTRAP_READ', 'code': 1000005,
    })
    after = dict(_profile_store(result['_stores']))
    return {
        'login': public(result),
        'profileStoreUnchanged': after == before,
        'retryScheduled': result['loadRetryTimerId'] != 0 or result['oneShotTimerCount'] != 0,
        'successfulStorageWrites': [row for row in result['_events']
                                    if 'Set' in row['method'] and row['code'] == 0],
        '_result': result,
    }


def run_partial_domain_scenario(full_stores: dict) -> dict:
    """Reject a returning account missing one of the thirteen domains without overwriting it."""
    supplied = json.loads(json.dumps(full_stores))
    profile = 'host-connected-account'
    profile_store = _profile_store(supplied, profile)
    removed_key = 'League'
    if removed_key not in profile_store:
        raise AssertionError('partial-domain source missing League')
    profile_store.pop(removed_key)
    before_profile = dict(profile_store)
    case = bootstrap_case(supplied, profile=profile)
    result = load_once(case)
    after_profile = _profile_store(result['_stores'], profile)
    user_writes = [row for row in result['_events']
                   if row['store'] == 'USER:' + profile and 'Set' in row['method']]
    return {
        'login': public(result),
        'removedDomain': removed_key,
        'profileUnchanged': after_profile == before_profile,
        'userWriteCalls': len(user_writes),
        '_result': result,
        '_beforeProfile': before_profile,
        '_afterProfile': after_profile,
    }


def run_after_commit_failure_scenario() -> dict:
    """Model an ambiguous bootstrap response that committed, then prove cold pre-hook bytes exactly reload."""
    failed_case = bootstrap_case()
    failed = load_once(failed_case, failure={
        'method': 'TransactSetAndWait', 'phase': 'BOOTSTRAP_COMMIT',
        'code': 1000004, 'afterCommit': True,
    })
    failed_stores = failed['_stores']
    committed = dict(_profile_store(failed_stores))
    _expand_profile_store(failed_case, committed)

    cold_case = bootstrap_case(failed_stores)
    decoded_committed = _decode_profile_store(cold_case, committed)
    cold = load_once(cold_case)
    if cold['_preHookLogical'] != decoded_committed:
        raise AssertionError('cold load did not hydrate exact after-commit bytes before login hooks')
    cold_bootstrap_writes = [row for row in cold['_events']
                             if row['phase'] == 'BOOTSTRAP_COMMIT' and 'Set' in row['method']]
    return {
        'failedLogin': public(failed),
        'coldLogin': public(cold),
        'committedDomainCount': len(decoded_committed),
        'coldPreHookExact': True,
        'coldBootstrapWriteCalls': len(cold_bootstrap_writes),
        '_failed': failed,
        '_cold': cold,
        '_failedStores': failed_stores,
    }


def run_dirty_all13_scenario(seed_stores: dict) -> dict:
    """Drive actual periodic and leave dirty-save paths over all thirteen current domains."""
    case = bootstrap_case(seed_stores)
    loaded = load_once(case)
    if not loaded['requestReady'] or loaded['dirtyAfterLogin']:
        raise AssertionError('dirty-all13 seed login was not clean')
    g = case.lua.globals()
    keys = [row['key'] for row in case.descriptors]
    lua_keys = case.lua.table_from(keys)

    periodic_expected = _collect_current_stored(case)
    g.manager.MarkDomainsDirty(g.manager, lua_keys)
    g.bootPhase = 'PERIODIC_DIRTY_ALL13'
    periodic_start = len(plain(case, g.bootIo))
    case.lua.execute(r'''
        bootAutosaveFired=false
        local interval=_PersistenceRuntimePolicyCatalogLogic:GetAutosaveIntervalSeconds()
        for _,timer in ipairs(bootTimers) do
            if timer.repeatTimer and not timer.cancelled and timer.interval==interval then
                timer.callback();bootAutosaveFired=true;break
            end
        end
    ''')
    if not bool(g.bootAutosaveFired):
        raise AssertionError('periodic autosave timer was not registered')
    periodic_events = plain(case, g.bootIo)[periodic_start:]
    periodic_store = dict(_profile_store(plain(case, g.bootStores)))
    periodic_encoded = _expand_profile_store(case, periodic_store)
    periodic_exact = all(periodic_encoded[key] == periodic_expected[key] for key in keys)
    if not periodic_exact or g.coordinator.IsDirty(g.coordinator):
        raise AssertionError('periodic all-13 dirty save was not exact')

    leave_expected = _collect_current_stored(case)
    g.manager.MarkDomainsDirty(g.manager, lua_keys)
    g.bootPhase = 'LEAVE_DIRTY_ALL13'
    leave_start = len(plain(case, g.bootIo))
    if not g.coordinator.FlushOnLeave(g.coordinator):
        raise AssertionError('dirty-all13 leave failed')
    leave_events = plain(case, g.bootIo)[leave_start:]
    leave_store = dict(_profile_store(plain(case, g.bootStores)))
    leave_encoded = _expand_profile_store(case, leave_store)
    leave_exact = all(leave_encoded[key] == leave_expected[key] for key in keys)
    if not leave_exact:
        raise AssertionError('leave all-13 dirty save was not exact')
    return {
        'domainCount': len(keys),
        'periodicExact': periodic_exact,
        'periodicStorage': summarize(periodic_events),
        'leaveExact': leave_exact,
        'leaveStorage': summarize(leave_events),
        '_loaded': loaded,
        '_periodicExpected': periodic_expected,
        '_periodicStore': periodic_store,
        '_leaveExpected': leave_expected,
        '_leaveStore': leave_store,
    }


def run_probe() -> dict:
    before = producer_hashes()
    first_case = bootstrap_case()
    first = load_once(first_case)
    if not first['requestReady'] or first['hydratedDomainCount'] != 13:
        raise AssertionError('actual first login rejected: ' + canonical(public(first))
                             + '\n' + canonical(first['_logs'][-12:]))
    g = first_case.lua.globals()
    g.bootPhase = 'LEAVE'
    prior_calls = len(first['_events'])
    if not g.coordinator.FlushOnLeave(g.coordinator):
        raise AssertionError('actual initial leave failed')
    leave_events = plain(first_case, g.bootIo)[prior_calls:]
    after_leave = plain(first_case, g.bootStores)
    cold = load_once(bootstrap_case(after_leave))
    if not cold['requestReady'] or cold['hydratedDomainCount'] != 13:
        raise AssertionError('actual cold login rejected: ' + canonical(public(cold))
                             + '\n' + canonical(cold['_logs'][-12:]))
    profile_store = after_leave['USER:' + str(g.owner.PlayerComponent.ProfileCode)]
    encoded_before = _expand_profile_store(first_case, profile_store)
    encoded_after = _expand_profile_store(cold['_case'], cold['_stored'])
    preserved = {}
    for row in first_case.descriptors:
        key = row['key']
        preserved[key] = encoded_before[key] == encoded_after[key]
    mail_enabled = run_mail_enabled_scenario()
    after = producer_hashes()
    changed = sorted(name for name in before.keys() | after.keys() if before.get(name) != after.get(name))
    if changed:
        raise AssertionError('producer inputs changed during bootstrap: ' + canonical(changed))
    return {
        'scope': __doc__, 'firstLogin': public(first),
        'firstLeave': summarize(leave_events), 'coldLogin': public(cold),
        'mailEnabledFixture': public(mail_enabled),
        'sameStoredDomainBytesOnColdLogin': preserved,
        'initialWorldSharedState': 'empty native-store scenario; catalog default GENERAL_MAIL_ENABLED=false remains authoritative',
        'mailEnabledFixtureSource': 'explicit valid operational-flags native document; product flag parsing/authority remains unchanged',
        'nativeUserDataSetPortContract': {
            'FindRow': 'UserDataSet.FindRow(string columnName,string value)->UserDataRow|nil',
            'GetRow': 'UserDataSet.GetRow(int32 index_1based)->UserDataRow|nil',
            'GetItem': 'UserDataRow.GetItem(string columnName)->string',
        },
        'sourceHashes': before, 'producerManifestKind': PRODUCER_MANIFEST_KIND,
        'changedInputsDuringRun': [], 'operationalPassClaimed': False,
        'nativeLoadExecuted': False,
        'excludedCosts': ['network and rendered login latency', 'concurrent native server/lease behavior',
                          'nonempty shared campaigns/delivery queues', 'periodic work beyond this trace'],
        '_first': first, '_cold': cold, '_afterLeaveStores': after_leave,
        '_mailEnabledFixture': mail_enabled,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    report = public(run_probe())
    encoded = json.dumps(report, ensure_ascii=True, indent=2)
    if args.output:
        output = args.output.resolve()
        if not output.is_relative_to(ROOT / 'Docs/Operations/ReviewEvidence'):
            raise ValueError('output must be a fresh evidence path')
        output.open('x', encoding='utf-8').write(encoded + '\n')
        print(json.dumps({'output': output.relative_to(ROOT).as_posix(),
                          'firstLogin': report['firstLogin'], 'coldLogin': report['coldLogin']}))
    else:
        print(encoded)


if __name__ == '__main__':
    main()
