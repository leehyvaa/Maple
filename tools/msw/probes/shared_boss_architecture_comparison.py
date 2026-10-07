"""Compare shared-boss architecture candidates against frozen authored mLua.

Host-only design experiment. No product source, Maker or storage is modified.
The split control and guarded candidate execute the same extracted method bodies.
Native effects remain the explicit ports supplied by each registered regression.
"""
import argparse
import hashlib
import json
import re
import runpy
import statistics
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT / 'tools/msw'))
import mlua_test_harness as mh
BASE_CREATE_HARNESS = mh.create_harness

GROUPS = {
    'State': 'GetTuning GridCellResolver IsEnabled HasActiveEncounter OwnsBoss InstanceId '
             'GetEncounter GetEncounterForParty EnsureEncounter ProjectHp CountActive '
             'FindFreeSlot FreezeMovement ReleaseMovement',
    'Runtime': 'MinimalRuntime GetBossUnit BindRuntime BuildBossCombatEncounter EnsureRuntime '
               'StampUnassignedParty ApplySharedEntryHp AppendPartyUnits ApplyParticipantFormation '
               'BuildParticipantHpPlan CommitParticipantHp CommitActiveParticipantHp',
    'Participation': 'TryJoinMany TryJoin TryJoinBody RollbackJoin TryJoinFromLegacy',
    'Round': 'DetachParty DetachPartyBody EndRound EndRoundBody ForfeitParty SweepDeadParties',
    'Settlement': 'ResolveSharedSourceEntries ClaimSharedDropItems ScoreLedger AllocateIntegerPool '
                  'WeightedChanceBp RecordSharedDropSources FinalizeDefeat',
    'Replay': 'DescribeHandoff BuildRosterReplay TakeReplayChunk BuildVictoryPresentation BuildVictoryDropRows',
    'Checkpoint': 'BuildRuntimeCheckpoint BuildCheckpoint RestoreCheckpoint',
    'Coordinator': 'BuildPreparationReplay AdvanceActiveCombats',
}
OWNER = {method: group for group, names in GROUPS.items() for method in names.split()}
SOURCE = 'RootDesk/MyDesk/Exploration/Domain/SharedBossEncounterDomainLogic.mlua'
TRANSITIONS = ('TryJoin', 'DetachParty', 'EndRound', 'FinalizeDefeat')


def definitions(root):
    return list(mh.method_bodies((root / SOURCE).read_text(encoding='utf-8-sig')))


def rewrite_calls(body):
    # Mask comments/strings without changing offsets; never rewrite quoted source text.
    code = list(body)
    for token in mh._LUA_WORDS.finditer(body):
        if token.group('word') is None:
            code[token.start():token.end()] = [' '] * (token.end() - token.start())
    edits = []
    for match in re.finditer(r'\bself\s*:\s*(\w+)\s*\(', ''.join(code)):
        method = match.group(1)
        assert method in OWNER, method
        edits.append((match.start(), match.end(), '_Boss' + OWNER[method] + ':' + method + '('))
    for start, end, replacement in reversed(edits):
        body = body[:start] + replacement + body[end:]
    return body


def compile_body(lua, params, body):
    names = [p.strip().split()[-1] for p in params.split(',') if p.strip()]
    lowered = mh.lower_continue(mh.lower_compound_assignments(body))
    return lua.eval('function(self' + (', ' + ', '.join(names) if names else '') + ')\n' + lowered + '\nend')


GUARD = '''
function _BossBoundary:Execute(root, operation, execute)
    -- One synchronous RAM boundary; no timer, yield, RPC, storage or global transaction state.
    if operation~='JOIN' and operation~='DETACH' and operation~='ROUND_END' and operation~='SETTLE' then
        return {ok=false,code='SHARED_BOSS_TRANSITION_UNKNOWN'}
    end
    local snapshot = _MasterDataValueLogic:CaptureTableState(root)
    local called, result = pcall(execute)
    if not called then
        _MasterDataValueLogic:RestoreTableState(snapshot)
        log_error('DE-BOSS TRANSITION_EXCEPTION op='..operation)
        return {ok=false,code='SHARED_BOSS_TRANSITION_EXCEPTION',operation=operation}
    end
    if type(result) ~= 'table' or type(result.ok) ~= 'boolean' then
        _MasterDataValueLogic:RestoreTableState(snapshot)
        log_error('DE-BOSS TRANSITION_RESULT_INVALID op='..operation)
        return {ok=false,code='SHARED_BOSS_TRANSITION_RESULT_INVALID',operation=operation}
    end
    if result.ok ~= true then _MasterDataValueLogic:RestoreTableState(snapshot) end
    return result
end
'''


WRAPPERS = {
    'TryJoin': '''
        return _BossBoundary:Execute(run, 'JOIN', function()
            return _BossParticipation:TryJoinBody(run,partyId,bossInstanceId,actionContext)
        end)
    ''',
    'DetachParty': '''
        return _BossBoundary:Execute(run, 'DETACH', function()
            return _BossRound:DetachPartyBody(run,partyId,bossInstanceId,reason,forfeitLedger)
        end)
    ''',
    'EndRound': '''
        local run = type(encounterOrReason)=='table' and runOrEncounter or nil
        local encounter = run ~= nil and encounterOrReason or runOrEncounter
        local roundReason = run ~= nil and reason or encounterOrReason
        if encounter == nil then return {ok=true,code='ROUND_MISSING'} end
        local result = _BossBoundary:Execute(run or encounter, 'ROUND_END', function()
            return _BossRound:EndRoundBody(runOrEncounter,encounterOrReason,reason)
        end)
        encounter.roundEndPending = result.ok ~= true and roundReason or nil
        return result
    ''',
    'FinalizeDefeat': '''
        local encounter = _BossState:GetEncounter(run,bossInstanceId)
        -- Preserve the existing preflight and duplicate-receipt result without paying for a snapshot.
        if encounter == nil then return {ok=false,code='ENCOUNTER_MISSING'} end
        if encounter.settlementReceipt ~= nil then
            return {ok=true,code='ALREADY_SETTLED',receipt=encounter.settlementReceipt,alreadyDefeated=true}
        end
        local hp = encounter.bossUnit ~= nil and (encounter.bossUnit.hp or 0) or (encounter.hp or 0)
        local damage = 0
        for _, row in pairs(encounter.contributionLedger or {}) do damage=damage+(row.damage or 0) end
        local maxHp = encounter.maxHp or (encounter.bossUnit ~= nil and encounter.bossUnit.maxHp) or 1
        local defeated = hp<=0 or (damage>=maxHp and maxHp>0)
        if not defeated and run.sharedBossFailSettlement ~= true then return {ok=false,code='BOSS_ALIVE'} end
        local result = _BossBoundary:Execute(run,'SETTLE',function()
            return _BossSettlement:FinalizeDefeatBody(run,bossInstanceId,defeatEventId)
        end)
        if result.ok ~= true then
            if defeated then encounter.settlementPending=true end
            if result.code=='SETTLEMENT_COMMIT_FAILED' then run.sharedBossFailSettlement=nil end
        end
        return result
    ''',
}


def install_candidate(h, root, variant):
    ds = definitions(root)
    assert {n for n, _, _ in ds} == set(OWNER), 'Source changed: review the explicit ownership map.'
    lua, base = h.lua, h.lua.globals()._SharedBossEncounterDomainLogic
    children, originals, facade_wrappers = {}, {}, {}
    for group in GROUPS:
        children[group] = base if variant == 'boundary' else lua.table()
        lua.globals()['_Boss' + group] = children[group]
    children['State'].Mode, children['State'].Tuning = base.Mode, base.Tuning
    lua.globals()._BossBoundary = lua.table()
    lua.execute(GUARD)
    for name, params, body in ds:
        if variant in ('guarded', 'boundary') and name == 'FinalizeDefeat':
            body = body.replace('local rollbackSnapshot = _MasterDataValueLogic:CaptureTableState(run)',
                                '-- Snapshot is owned by the common transition boundary.')
            body = body.replace('_MasterDataValueLogic:RestoreTableState(rollbackSnapshot)',
                                '-- The caller restores the same graph on explicit failure.')
            children['Settlement'].FinalizeDefeatBody = compile_body(lua, params,
                body if variant == 'boundary' else rewrite_calls(body))
        if variant in ('guarded', 'boundary') and name in WRAPPERS:
            body = WRAPPERS[name]
        func = compile_body(lua, params, body if variant == 'boundary' else rewrite_calls(body))
        children[OWNER[name]][name] = func
        originals[name] = func

    if variant == 'boundary':
        h.architecture_children = children
        return h

    def sync_test_ports():
        # Existing tests deliberately replace production self helpers. Bind those explicit test ports
        # to their new owner; this adapter is not proposed product service lookup or state management.
        for name in originals:
            changed = base[name] != facade_wrappers[name]
            children[OWNER[name]][name] = base[name] if changed else originals[name]
        children['State'].Tuning = base.Tuning
        children['State'].Mode = base.Mode

    for name in originals:
        def entry(_, *args, name=name):
            sync_test_ports()
            value = children[OWNER[name]][name](children[OWNER[name]], *args)
            base.Tuning = children['State'].Tuning
            return value
        facade_wrappers[name] = entry
        base[name] = entry
    # Index the actual Python function objects, not Lua's transient wrapper proxies.
    for name in facade_wrappers:
        facade_wrappers[name] = base[name]
    h.architecture_children = children
    return h


def configure(root, variant):
    mh.ROOT = root
    original_create = BASE_CREATE_HARNESS

    def create():
        h = original_create()
        load, installed = h.load_class, False

        def intercepted(name, only=None):
            nonlocal installed
            value = load(name, only)
            if name == 'SharedBossEncounterDomainLogic' and not installed and variant != 'baseline':
                installed = True
                install_candidate(h, root, variant)
            return value
        h.load_class = intercepted
        return h
    mh.create_harness = create
    return create


def run_module(root, variant, file):
    configure(root, variant)
    sys.argv = [str(root / file)]
    sys.path.insert(0, str(root))
    sys.path.insert(0, str((root / file).parent))
    runpy.run_path(str(root / file), run_name='__main__')


def structure(root):
    ds, edges, methods = definitions(root), set(), []
    if any(name == 'ExecuteTransition' for name, _, _ in ds):
        return {'mode': 'implemented-boundary', 'comparisonEligible': False,
                'methodCount': len(ds), 'baselineBodyLines': sum(len(b.splitlines()) for _, _, b in ds),
                'sourceSha256': hashlib.sha256((root / SOURCE).read_bytes()).hexdigest()}
    for name, params, body in ds:
        for target in re.findall(r'\bself\s*:\s*(\w+)\s*\(', body):
            if OWNER[name] != OWNER[target]: edges.add((OWNER[name], OWNER[target]))
        methods.append({'method': name, 'owner': OWNER[name], 'bodyLines': len(body.splitlines())})
    # Kahn traversal: a cycle makes this design invalid rather than being hidden by ports/proxies.
    remaining, ordered = set(GROUPS), []
    while remaining:
        leaves = sorted(g for g in remaining if not any(a == g and b in remaining for a, b in edges))
        assert leaves, ('Cyclic candidate', sorted(edges))
        ordered.extend(leaves); remaining.difference_update(leaves)
    return {'methods': methods, 'edges': sorted(edges), 'dependencyOrder': ordered,
            'groupBodyLines': {g: sum(m['bodyLines'] for m in methods if m['owner'] == g) for g in GROUPS},
            'baselineBodyLines': sum(m['bodyLines'] for m in methods),
            'sourceSha256': hashlib.sha256((root / SOURCE).read_bytes()).hexdigest()}


EXPERIMENT_PORTS = '''
-- This fixture isolates synchronous domain mutation. HP/defeat/cargo are explicit ports;
-- separate registered suites execute their authored implementations.
_ExplorationPartyHpDomainLogic=nil
_DungeonExperienceLogic=nil
_ManualProgressionCargoSupportLogic=nil
_ManualRewardSummaryDomainLogic={
    AllocateLargestRemainder=function(self,total,rows)
        return {ok=true,allocations={{key=rows[1].key,quantity=total}}} end,
    AddRecoveredResources=function(self,party,resources)
        party.recoveredResources=party.recoveredResources or {}
        for key,qty in pairs(resources) do
            party.recoveredResources[key]=(party.recoveredResources[key] or 0)+qty end end,
    BuildCandidate=function() return {ok=true,candidate={rows={}}} end,
    BuildHiddenBossResourceBundle=function() return {resources={rare_ore=5}} end,
    BuildSharedBossResourceBundle=function() return {resources={low_mana_stone=1}} end}
_ExplorationCombatDefeatDomainLogic={
    ApplyPlayerRegularCombatDefeat=function(self,run,party)
        party.state='FORCED_ROUTED';return {ok=true} end,
    ApplyRegularCombatDefeat=function(self,run,party)
        party.state='FORCED_ROUTED';return {ok=true} end,
    BuildRegularCombatDefeatPlan=function() return {ok=true} end,
    CommitRegularCombatDefeatPlan=function(self,run,party)
        party.state='FORCED_ROUTED';return {ok=true} end}
function fingerprint(root,ignoreEncounter)
    local visited,nextId={},0
    local function visit(value)
        if type(value)~='table' then return value end
        if visited[value] then return {ref=visited[value]} end
        nextId=nextId+1;local id=nextId;visited[value]=id
        local keys,entries={},{}
        for key,_ in pairs(value) do
            if value~=ignoreEncounter or (key~='settlementPending' and key~='roundEndPending') then
                table.insert(keys,key) end end
        table.sort(keys,function(a,b) return type(a)..tostring(a)<type(b)..tostring(b) end)
        for _,key in ipairs(keys) do table.insert(entries,{key=key,value=visit(value[key])}) end
        return {id=id,entries=entries}
    end
    return _HttpService:JSONEncode(visit(root))
end
function prepareFaultRun(kind)
    local run=makeRun()
    run.parties.P01.recoveredResources={dimension_crystal=2}
    local id='architecture:'..kind
    local joined=_SharedBossEncounterDomainLogic:TryJoin(run,'P01',id,
        {bossKind=kind,nodeId='N1',hp=100,maxHp=100,requestId='join:1'})
    assert(joined.ok and joined.joined)
    local second=_SharedBossEncounterDomainLogic:TryJoin(run,'P02',id,
        {bossKind=kind,nodeId='N1',hp=100,maxHp=100,requestId='join:2'})
    assert(second.ok and second.joined)
    local encounter=_SharedBossEncounterDomainLogic:GetEncounter(run,id)
    return run,encounter,id
end
'''


FAULT_CASES = {
    'join_after_target': '''
        run=makeRun(); id='architecture:JOIN'; encounter=nil
        _SharedBossCombatPolicyLogic.RefreshBossTarget=function() error('injected target failure') end
        function operation() return shared:TryJoin(run,'P01',id,
            {bossKind='MAIN',nodeId='N1',hp=100,maxHp=100,requestId='join:1'}) end
    ''',
    'detach_after_member_removal': '''
        run,encounter,id=prepareFaultRun('DIMENSIONAL')
        _ExplorationCombatDefeatDomainLogic.ApplyPlayerRegularCombatDefeat=function()
            error('injected defeat failure') end
        _ExplorationCombatDefeatDomainLogic.ApplyRegularCombatDefeat=function()
            error('injected defeat failure') end
        function operation() return shared:DetachParty(run,'P01',id,'DEFEATED',false) end
    ''',
    'timeout_second_party': '''
        run,encounter,id=prepareFaultRun('DIMENSIONAL');local commits=0
        _ExplorationCombatDefeatDomainLogic.CommitRegularCombatDefeatPlan=function(self,r,p)
            p.state='FORCED_ROUTED';commits=commits+1
            if commits==2 then error('injected second-party failure') end
            return {ok=true} end
        function operation() return shared:EndRound(run,encounter,'TIME_LIMIT') end
    ''',
    'settlement_after_currency': '''
        run,encounter,id=prepareFaultRun('DIMENSIONAL')
        encounter.hp=0;encounter.bossUnit.hp=0
        encounter.contributionLedger.P01.damage=100
        local grant=_ManualRewardSummaryDomainLogic.AddRecoveredResources
        _ManualRewardSummaryDomainLogic.AddRecoveredResources=function(self,p,resources)
            grant(self,p,resources);error('injected after currency') end
        function operation() return shared:FinalizeDefeat(run,id,'kill:1') end
    ''',
    'settlement_after_receipt': '''
        run,encounter,id=prepareFaultRun('DIMENSIONAL')
        encounter.hp=0;encounter.bossUnit.hp=0
        encounter.contributionLedger.P01.damage=100
        _ManualRewardSummaryDomainLogic.BuildCandidate=function() error('injected recap failure') end
        function operation() return shared:FinalizeDefeat(run,id,'kill:1') end
    ''',
    'settlement_during_release': '''
        run,encounter,id=prepareFaultRun('DIMENSIONAL')
        encounter.hp=0;encounter.bossUnit.hp=0
        encounter.contributionLedger.P01.damage=100
        shared.ReleaseMovement=function(self,r,e)
            r.environment.dimensionalBoss.encounterState='BROKEN';error('injected release failure') end
        function operation() return shared:FinalizeDefeat(run,id,'kill:1') end
    ''',
    'settlement_partial_hp_return_failure': '''
        run,encounter,id=prepareFaultRun('DIMENSIONAL')
        encounter.hp=0;encounter.bossUnit.hp=0
        encounter.contributionLedger.P01.damage=100
        local commits=0
        _ExplorationPartyHpDomainLogic={
            BasisPointsFull=function() return 10000 end,
            BuildBattleResultPlan=function(self,party) return {ok=true} end,
            CommitBattleResultPlan=function(self,party,plan)
                party.memberHpBp={schemaVersion=2,hero=1234};commits=commits+1
                return {ok=commits~=2,code=commits==2 and 'HP_COMMIT_FAILED' or 'OK'} end}
        function operation() return shared:FinalizeDefeat(run,id,'kill:1') end
    ''',
    'join_invalid_body_result': '''
        run=makeRun();id='architecture:JOIN';encounter=nil
        shared.TryJoinBody=function(self,r,partyId)
            r.parties[partyId].bossEngaged=true
            return nil end
        function operation() return shared:TryJoin(run,'P01',id,{bossKind='MAIN'}) end
    ''',
}


def boot_experiment(root, variant):
    configure(root, variant)
    path = root / 'tools/msw/tests/exploration/shared_boss_incremental_regression.py'
    namespace = runpy.run_path(str(path), run_name='architecture_fixture')
    h = namespace['boot']()
    h.lua.execute(EXPERIMENT_PORTS)
    h.lua.execute('shared=_SharedBossEncounterDomainLogic')
    return h


def experiments(root, output):
    rows = []
    for variant in ('baseline', 'split', 'boundary', 'guarded'):
        h = boot_experiment(root, variant)
        lua = h.lua
        for name, setup in FAULT_CASES.items():
            lua.execute(EXPERIMENT_PORTS)
            # The deliberate release override is a test port; remove it between cases.
            if variant != 'baseline':
                # Rebuild service/facade functions from the frozen source before each injected case.
                install_candidate(h, root, variant)
            else:
                ds = dict((n, (ps, b)) for n, ps, b in definitions(root))
                for n in ('ReleaseMovement', 'TryJoinBody'):
                    ps, body = ds[n]
                    lua.globals()._SharedBossEncounterDomainLogic[n] = compile_body(lua, ps, body)
            spawn = lua.globals()._HeadlessCombatLogic.EmitBattleSpawnCues
            target = lua.globals()._SharedBossCombatPolicyLogic.RefreshBossTarget
            lua.execute(setup)
            if name.startswith('settlement'):
                lua.execute('''
                    encounter.runtime.terminal=true
                    encounter.runtime.cues={{type='END',tick=9,winner='PARTY',combatSerial=encounter.combatSerial}}
                    local p=run.parties.P01
                    p.sharedBossReplayInstanceId=id;p.sharedBossReplayReady=true
                    p.sharedBossReplayCombatId=encounter.combatSerial;p.sharedBossReplayCursor=0
                ''')
            lua.execute('''
                beforeFault=fingerprint(run,encounter)
                local party=run.parties.P01
                local boss=encounter~=nil and encounter.bossUnit or nil
                local called,result=pcall(operation)
                outcome={called=called,code=called and result.code or 'UNCAUGHT_EXCEPTION',
                    after=fingerprint(run,encounter),
                    partyIdentity=run.parties.P01==party,
                    bossIdentity=encounter==nil or encounter.bossUnit==boss}
            ''')
            outcome = lua.globals().outcome
            preserved = json.loads(lua.globals().beforeFault) == json.loads(outcome.after)
            row = {'variant': variant, 'fault': name, 'preserved': preserved,
                   'called': bool(outcome.called), 'code': outcome.code,
                   'identities': bool(outcome.partyIdentity and outcome.bossIdentity)}
            if name.startswith('settlement'):
                lua.execute('local chunk=shared:TakeReplayChunk(run,run.parties.P01);terminalLeaked=chunk~=nil and chunk.terminal==true')
                row['terminalLeaked'] = bool(lua.globals().terminalLeaked)
            if variant in ('guarded', 'boundary'):
                assert preserved and row['identities'] and row['called'], row
                assert not row.get('terminalLeaked', False), row
                # Restore failed ports, then retry the same operation and identity.
                lua.execute(EXPERIMENT_PORTS)
                lua.globals()._HeadlessCombatLogic.EmitBattleSpawnCues = spawn
                lua.globals()._SharedBossCombatPolicyLogic.RefreshBossTarget = target
                install_candidate(h, root, variant)
                lua.execute('''
                    local result=operation()
                    assert(result.ok,'repaired operation was not retryable')
                    if encounter~=nil and encounter.settlementReceipt~=nil then
                        local again=shared:FinalizeDefeat(run,id,'kill:1')
                        assert(again.ok and again.alreadyDefeated)
                        assert(run.parties.P01.recoveredResources.dimension_crystal==3)
                        assert(encounter.state=='DEFEATED' and shared:CountActive(encounter)==0)
                        local p=run.parties.P01
                        local chunk=shared:TakeReplayChunk(run,p)
                        assert(chunk~=nil and chunk.terminal)
                        assert(shared:TakeReplayChunk(run,p)==nil)
                    end
                ''')
                row['retryPassed'] = True
            lua.globals()._HeadlessCombatLogic.EmitBattleSpawnCues = spawn
            lua.globals()._SharedBossCombatPolicyLogic.RefreshBossTarget = target
            rows.append(row); print(json.dumps(row), flush=True)
    (output / 'fault-results.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')
    return rows


NORMAL_SEQUENCE = '''
function normalSequence(index)
    local run=makeRun();run.seed=index
    local kind=({'MAIN','HIDDEN','DIMENSIONAL'})[(index%3)+1]
    local id='normal:'..index
    local results={}
    for party=1,4 do
        local partyId=string.format('P%02d',party)
        results[party]=shared:TryJoin(run,partyId,id,
            {bossKind=kind,nodeId='N1',hp=100,maxHp=100,requestId='join:'..party})
    end
    local encounter=shared:GetEncounter(run,id)
    results.repeatJoin=shared:TryJoin(run,'P01',id,
        {bossKind=kind,nodeId='N1',hp=100,maxHp=100,requestId='join:1'})
    -- Round close/re-entry preserves damage and changes participation identity once.
    if index%4==0 then
        results.round=shared:EndRound(run,encounter,'NO_PARTICIPANTS')
        results.rejoin=shared:TryJoin(run,'P01',id,
            {bossKind=kind,nodeId='N1',hp=100,maxHp=100,requestId='rejoin:1'})
    elseif index%4==1 then
        results.detach=shared:DetachParty(run,'P02',id,'LEFT',false)
    elseif index%4==2 then
        results.detach=shared:DetachParty(run,'P02',id,'DEFEATED',false)
    end
    for partyId,row in pairs(encounter.contributionLedger) do
        local p=tonumber(string.sub(partyId,2))
        row.damage=index%17+p*7;row.tanking=index%11+p;row.healing=index%5+p
    end
    results.checkpoint=shared:BuildCheckpoint(run)
    encounter.hp=0;encounter.bossUnit.hp=0
    results.kill=shared:FinalizeDefeat(run,id,'kill:'..index)
    assert(results.kill.ok)
    results.repeatKill=shared:FinalizeDefeat(run,id,'kill:'..index)
    local player=run.parties.P01
    player.sharedBossReplayInstanceId=id;player.sharedBossReplayReady=true
    player.sharedBossReplayCombatId=encounter.combatSerial;player.sharedBossReplayCursor=0
    results.chunk=shared:TakeReplayChunk(run,player)
    assert(results.chunk.terminal)
    return fingerprint({run=run,results=results})
end
'''


def normal_matrix(root, output, cases=240, variants=('baseline', 'split', 'boundary', 'guarded')):
    baseline = None
    summary = []
    for variant in variants:
        h = boot_experiment(root, variant)
        h.lua.execute(NORMAL_SEQUENCE)
        observed = [json.loads(h.lua.globals().normalSequence(i)) for i in range(1, cases + 1)]
        if baseline is None: baseline = observed
        assert observed == baseline, 'Normal state/receipt/checkpoint/output changed: ' + variant
        (output / ('normal-' + variant + '.json')).write_text(json.dumps(observed), encoding='utf-8')
        row = {'variant': variant, 'equivalentCases': cases}
        summary.append(row); print(json.dumps(row), flush=True)
    (output / 'normal-results.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    return summary


def benchmark(root, output, repeats=7, iterations=300):
    rows = []
    for variant in ('baseline', 'split', 'boundary', 'guarded'):
        h = boot_experiment(root, variant)
        lua = h.lua
        if variant != 'baseline':
            # Measure proposed Lua-to-Lua wiring, excluding Python's test-port synchronization.
            lua.execute('''
                shared={TryJoin=function(_,...) return _BossParticipation:TryJoin(...) end,
                    FinalizeDefeat=function(_,...) return _BossSettlement:FinalizeDefeat(...) end,
                    DetachParty=function(_,...) return _BossRound:DetachParty(...) end}
            ''')
        for size, operation in [(s, op) for s in (0, 80, 400) for op in ('SETTLE', 'LEAVE')]:
            lua.execute('''
                benchRun,benchEncounter,benchId=prepareFaultRun('DIMENSIONAL')
                benchEncounter.hp=0;benchEncounter.bossUnit.hp=0
                benchEncounter.contributionLedger.P01.damage=100
                benchRun.environment.erodedNodes={}
            ''')
            for i in range(size):
                lua.execute("benchRun.environment.erodedNodes['node:'..tostring(...)]={at=5,revision=1}", i)
            lua.globals().benchOperation = operation
            lua.execute('''
                benchTemplate=_MasterDataValueLogic:CaptureTableState(benchRun)
                captureOriginal=_MasterDataValueLogic.CaptureTableState
                captureCalls=0;captureEntries=0
                _MasterDataValueLogic.CaptureTableState=function(self,root)
                    local records=captureOriginal(self,root);captureCalls=captureCalls+1
                    for _,record in ipairs(records) do captureEntries=captureEntries+#record.entries end
                    return records
                end
                function benchLoop(iterations)
                    for i=1,iterations do
                        local result = nil
                        if benchOperation=='SETTLE' then
                            result=shared:FinalizeDefeat(benchRun,benchId,'kill')
                        else
                            result=shared:DetachParty(benchRun,'P01',benchId,'LEFT',false)
                        end
                        assert(result.ok)
                        _MasterDataValueLogic:RestoreTableState(benchTemplate)
                    end
                end
            ''')
            samples, cpu_samples = [], []
            for _ in range(repeats):
                lua.execute("collectgarbage('collect')")
                start = time.perf_counter()
                cpu_start = time.process_time()
                lua.globals().benchLoop(iterations)
                cpu_samples.append((time.process_time() - cpu_start) * 1000 / iterations)
                samples.append((time.perf_counter() - start) * 1000 / iterations)
            row = {'variant': variant, 'operation': operation, 'extraNodes': size, 'iterationsPerSample': iterations,
                   'samplesMs': samples, 'medianMs': statistics.median(samples),
                   'cpuSamplesMs': cpu_samples, 'medianCpuMs': statistics.median(cpu_samples),
                   'captureCallsPerOperation': lua.globals().captureCalls / (repeats * iterations),
                   'capturedEntriesPerOperation': lua.globals().captureEntries / (repeats * iterations)}
            rows.append(row); print(json.dumps(row), flush=True)
            lua.execute('_MasterDataValueLogic.CaptureTableState=captureOriginal')
    (output / 'benchmark-results.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')
    return rows


def suites(root, output, workers=3, variants=('baseline', 'split', 'guarded')):
    files = [p.relative_to(root).as_posix() for p in sorted(
        (root / 'tools/msw/tests/exploration').glob('shared_boss_*regression.py'))]
    files += ['tools/msw/tests/exploration/' + n + '_regression.py' for n in (
        'dimensional_boss_step', 'dimensional_invasion_review', 'dimensional_spawn_failure',
        'manual_command_response', 'hidden_boss_collision', 'injury_v3')]
    files += ['tools/msw/tests/storage/' + n + '_regression.py' for n in (
        'ephemeral_manual_detail_recovery', 'manual_replay_identity', 'active_run_replay_size')]
    files += ['tools/msw/tests/ui/manual_settlement_route_regression.py']
    assert all((root / f).is_file() for f in files)
    script = str(Path(__file__).resolve())
    rows = []

    def execute(variant, file):
        began = time.perf_counter()
        p = subprocess.run([sys.executable, script, '--root', str(root), '--variant', variant,
                            '--module', file], capture_output=True, text=True, encoding='utf-8', errors='replace')
        text = p.stdout + p.stderr
        (output / (variant + '-' + Path(file).stem + '.log')).write_text(text, encoding='utf-8')
        count = re.search(r'Ran (\d+) tests?', text)
        return {'variant': variant, 'module': file, 'exit': p.returncode,
                'tests': int(count.group(1)) if count else None, 'seconds': time.perf_counter() - began}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(execute, v, f) for v in variants for f in files]
        for f in as_completed(futures):
            row = f.result(); rows.append(row); print(json.dumps(row), flush=True)
            result_file = '-'.join(variants) + '-suite-results.json'
            (output / result_file).write_text(json.dumps(rows, indent=2), encoding='utf-8')
    return rows


def freeze_source(source, output):
    target = output / 'baseline'
    assert not target.exists(), 'Freeze target already exists; preserve the earlier comparison.'
    manifest = {}
    files = list((source / 'RootDesk/MyDesk').rglob('*.mlua'))
    files += list((source / 'RootDesk/MyDesk/Data').rglob('*.csv'))
    files += list((source / 'tools/msw').rglob('*.py'))
    files += [p for p in (source / 'tools/msw/fixtures').rglob('*') if p.is_file()]
    files += list((source / 'master').rglob('*.json'))
    for original in files:
        relative = original.relative_to(source)
        copied = target / relative
        copied.parent.mkdir(parents=True, exist_ok=True)
        contents = original.read_bytes()
        copied.write_bytes(contents)
        manifest[relative.as_posix()] = hashlib.sha256(contents).hexdigest()
    (output / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=PROJECT, help='Source/test root; prefer --freeze')
    parser.add_argument('--freeze', type=Path, help='New directory outside the project for a frozen comparison')
    parser.add_argument('--variant', choices=['baseline', 'split', 'guarded', 'boundary'], default='baseline')
    parser.add_argument('--variants', nargs='+', choices=['baseline', 'split', 'guarded', 'boundary'],
                        help='Current implemented boundary defaults to baseline only; old sources use comparison variants')
    parser.add_argument('--module')
    parser.add_argument('--suites', action='store_true')
    parser.add_argument('--experiments', action='store_true')
    parser.add_argument('--normal', action='store_true')
    parser.add_argument('--benchmark', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.freeze:
        output = args.freeze.resolve()
        assert not output.is_relative_to(PROJECT), 'Keep comparison artifacts outside the project.'
        output.mkdir(parents=True, exist_ok=True)
        args.root = freeze_source(args.root, output)
        args.output = output
    if args.module:
        run_module(args.root, args.variant, args.module)
    else:
        output = args.output or (Path(tempfile.mkdtemp(prefix='de-boss-architecture-'))
                                 if args.root.resolve() == PROJECT else args.root.parent)
        assert not output.resolve().is_relative_to(PROJECT), 'Keep comparison artifacts outside the project.'
        info = structure(args.root)
        implemented = info.get('mode') == 'implemented-boundary'
        variants = args.variants or (['baseline'] if implemented else ['baseline', 'split', 'guarded'])
        if implemented and (args.experiments or args.benchmark or any(v != 'baseline' for v in variants)):
            parser.error('Historical candidates require the frozen pre-boundary source; current source supports baseline only')
        (output / 'structure.json').write_text(json.dumps(info, indent=2), encoding='utf-8')
        if args.suites: suites(args.root, output, variants=tuple(variants))
        elif args.experiments: experiments(args.root, output)
        elif args.normal: normal_matrix(args.root, output, variants=tuple(
            args.variants or (['baseline'] if implemented else ['baseline', 'split', 'boundary', 'guarded'])))
        elif args.benchmark: benchmark(args.root, output)
        else: print(json.dumps(info, indent=2))


if __name__ == '__main__':
    main()
