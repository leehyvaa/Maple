"""Champions RPC/queue/serializer to real shared CAS, with explicit roster/combat/native ports.

Personal reward computation and roster construction use the existing tournament fixture.
This verifies these input shapes, not all reward or initial-counter uncertainty branches.
"""
import sys
import unittest
import subprocess
import copy
import json
import math
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/resilience'))
import champions_shared_write_recovery_regression as shared
from mlua_test_harness import method_bodies, lower_continue, lower_compound_assignments


LIVE_BASE = 'a23a64a6a1805e506e95f4705924e4008c46e1fd'


class NativeCreditTrace:
    """Count at the RAM native boundary, including values inside batch/transaction calls.

    A method/handle not explicitly modelled increments a poison counter before
    throwing, so a production pcall cannot silently hide an uncounted access.
    """
    def __init__(self, fixture):
        self.db, self.lua = fixture.db, fixture.lua
        self.rows, self.unexpected = [], 0
        service = self.lua.globals()._DataStorageService
        native = service.GetGlobalDataStorage

        def poison(*args):
            self.unexpected += 1
            raise AssertionError('unmodelled native storage capability')

        def record(method, name, values, group, multiplier=1):
            sizes = {str(key): len(str(value).encode('utf-8')) if value is not None else 0
                     for key, value in values.items()}
            self.rows.append({'method': method, 'storage': name, 'group': group,
                              'values': sizes, 'bytes': sum(sizes.values()),
                              'credits': multiplier * sum(max(1, math.ceil(n / 4000)) for n in sizes.values())})

        def acquire(unused, name):
            store = native(unused, name)
            originals = {key: value for key, value in store.items()}
            for method, function in originals.items():
                def wrapped(subject, *args, method=method, function=function):
                    if method == 'GetAndWait':
                        result = function(subject, *args)
                        record(method, name, {args[0]: result[1]}, 'Get')
                        return result
                    if method == 'BatchGetAndWait':
                        values = {key: self.db.values.get((name, key)) for _, key in args[0].items()}
                        record(method, name, values, 'Get')
                    elif method in ('SetAndWait', 'UpdateAndWait'):
                        record(method, name, {args[0]: args[-1]}, 'Set')
                    elif method in ('BatchSetAndWait', 'TransactSetAndWait'):
                        record(method, name, dict(args[0].items()), 'Set', 2 if method.startswith('Transact') else 1)
                    else:
                        return poison()
                    return function(subject, *args)
                store[method] = wrapped
            self.lua.globals().creditStore = store
            self.lua.globals().creditPoison = poison
            self.lua.execute('setmetatable(creditStore,{__index=function()return creditPoison()end})')
            return store

        service.GetGlobalDataStorage = acquire
        service.GetUserDataStorage = poison
        service.GetSortableDataStorage = poison
        self.lua.globals().creditPoison = poison
        self.lua.execute('setmetatable(_DataStorageService,{__index=function()return creditPoison()end})')

    def summary(self):
        return {group: {'calls': sum(row['group'] == group for row in self.rows),
                        'keys': sum(len(row['values']) for row in self.rows if row['group'] == group),
                        'bytes': sum(row['bytes'] for row in self.rows if row['group'] == group),
                        'credits': sum(row['credits'] for row in self.rows if row['group'] == group)}
                for group in ('Get', 'Set')}


class ChampionsRpcPhases(unittest.TestCase):
    COMMANDS = {
        'REGISTER': ('RegisterSeason', 'RequestRegisterChampionsRoster', 'register-one',
            "_GameRequestBridgeSeasonLogic:RequestRegisterChampionsRoster(bridge,'TRACK_A','synthetic-roster','register-one')"),
        'JOIN': ('JoinChampionsQueue', 'RequestJoinChampionsQueue', 'join-one',
            "_GameRequestBridgeSeasonLogic:RequestJoinChampionsQueue(bridge,'join-one')"),
        'SUBMIT': ('SubmitChampionsRound', 'RequestSubmitChampionsRound', 'submit-one',
            "_GameRequestBridgeSeasonLogic:RequestSubmitChampionsRound(bridge,plan,'submit-one')"),
        'LEAVE': ('LeaveChampionsQueue', 'RequestLeaveChampionsQueue', 'leave-one',
            "_GameRequestBridgeSeasonLogic:RequestLeaveChampionsQueue(bridge,'TRACK_A','PRELIMINARY','leave-one')"),
    }

    def setUp(self):
        shared.ChampionsSharedWriteRecoveryTests.setUp(self)
        self.h.classes.pop('RequestPayloadCodecLogic', None)
        self.h.load_class('RequestPayloadCodecLogic')
        for name, methods in (
            ('GameRequestBridgeSeasonLogic', None),
            ('GameRequestBridgeSupportLogic', {'IsCallerBridge', 'IsRequestEnvelope', 'AuthorizeMutation',
                'DispatchJsonMutation', 'RunRequest', 'RunRequestWithLoadId', 'RunQueuedRequest',
                'AdmitRequest', 'ConsumeRequestToken', 'RejectQueuedOperator', 'ReplyOperatorUnconfirmed', 'GetOperationsPolicy'}),
            ('PlayerSaveCoordinatorComponent', {'RunAccountOperation', 'CaptureRequestState', 'RestoreFailedRequest',
                'GetBlockedDomains', 'NoteRequestException', 'RecordRequestCompletion'}),
            ('GameRequestBridgeComponent', {'SendLegacyResult', 'SendTrackedResult', 'StageObservedResult',
                'FinalizeObservedResult', 'PublishObservedCandidate', 'PruneObservedResults', 'FindObservedResult'}),
            ('PersistenceCompositionLogic', {'InstallResilienceRecoveryPorts'}),
        ):
            self.h.load_class(name, methods)
        self.lua.execute('''
            owner.PlayerComponent={UserId='caller',ProfileCode='profile'}
            owner.Id='champions-owner'
            local resolve=owner.GetComponent
            manager={_T={},RequestReady=true,LoadSucceeded=true,LoadComplete=true}
            independent={PayloadJson='{"earlierDirty":17}',RestorePayload=function(self,raw)self.PayloadJson=raw end}
            save.Entity=owner;save.OperationInProgress=false;save.WriteInProgress=false
            save.DomainGenerations={Evidence=7};save.SavedDomainGenerations={Evidence=3}
            save.GetStorageKeys=function()return {'Evidence'}end
            setmetatable(save,{__index=_PlayerSaveCoordinatorComponent})
            bridge={Entity=owner,_T={},ValidateCaller=function(_,user,id,requiresId)
                assert(user=='caller' and requiresId==true);return authCode or 'OK' end}
            setmetatable(bridge,{__index=_GameRequestBridgeComponent})
            owner.GetComponent=function(self,name)
                if name=='script.PlayerDBManagerComponent' then return manager end
                if name=='script.PlayerSaveCoordinatorComponent' then return save end
                if name=='script.GameRequestBridgeComponent' then return bridge end
                if name=='script.CEvidenceComponent' then return independent end
                return resolve(self,name)
            end
            _UserService.GetUserEntityByUserId=function(_,id)return id=='caller' and owner or nil end
            kicks=0;_UserService.KickUser=function()kicks=kicks+1 end
            _PersistenceDomainRegistryLogic.GetDescriptor=function(_,key)assert(key=='Evidence');return {componentType='script.CEvidenceComponent'}end
            _PersistenceDomainRegistryLogic.IsOperationUnavailable=function()return false end
            _PersistenceRuntimePolicyCatalogLogic={GetRequestRateLimitSpec=function()return {maxCalls=100,refillPerSecond=100}end,
                GetInteger=function()return 100 end,GetClientLoadPollPolicy=function()return {}end}
            _OperationsPolicyCatalogLogic={GetRules=function()return {REQUEST_QUEUE_MAX=16}end}
            _OperationalRequestApplicationLogic={IsRequestAllowed=function()return true end}
            _OperatorRestrictionLogic={Check=function()return 'OK' end}
            reports={};captures=0;blockedCalls=0;results={};completed={};responseFault=nil;responseDelay=nil
            _ResilienceReportLogic={Record=function(_,entity,event)assert(entity==owner);table.insert(reports,event)end,
                RecordCounter=function()end,ObserveResponse=function()end}
            manager.CapturePersistenceFailure=function()captures=captures+1 end
            manager.BlockUnsafeSaves=function()blockedCalls=blockedCalls+1 end
            bridge.EncodeJsonSafe=function(_,value)return _HttpService:JSONEncode(value)end
            bridge.FinalizeObservedResult=function(self,value)
                table.insert(completed,value);_GameRequestBridgeComponent.FinalizeObservedResult(self,value)end
            bridge.BuildSnapshotDomainStamp=function()return ''end
            bridge.ReceiveVersionedResult=function(_,operation,ok,code,message,raw,version,id,stamp,user)
                assert(user=='caller')
                if responseFault=='THROW' then error('synthetic response failure') end
                if responseDelay~=nil then _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+responseDelay end
                if responseFault=='DROP' then return end
                table.insert(results,{operation=operation,ok=ok,code=code,raw=raw,id=id})
            end
            _GameRequestBridgeSupportLogic._T={};_GameRequestBridgeSupportLogic.OperationsPolicy=nil
            _PersistenceCompositionLogic:InstallResilienceRecoveryPorts()
            _PersistenceResiliencePortLogic.ReadRequestIdentity=function()
                return {requestId=bridge._T.authorizedRequestId or '',requestOperation=bridge._T.activeOperation or ''}
            end
            recoveryContext.operationBusy=function()return save.OperationInProgress end
            recoveryContext.writeBusy=function()return save.WriteInProgress end
            recoveryContext.runOperation=function(reason,unused,callback)return save:RunAccountOperation(reason,false,callback)end
            senderUserId='caller'
            function assertReleased()
                assert(not save.OperationInProgress and not save.WriteInProgress and bridge._T.activeOperation=='')
                assert(next(_GameRequestBridgeSupportLogic._T.requestQueues)==nil)
                assert(independent.PayloadJson=='{"earlierDirty":17}' and save.DomainGenerations.Evidence==7 and save.SavedDomainGenerations.Evidence==3)
                assert(manager.RequestReady and manager.LoadSucceeded and kicks==0 and blockedCalls==0)
            end
        ''')

    def invoke_registration(self):
        self.lua.execute("_GameRequestBridgeSeasonLogic:RequestRegisterChampionsRoster(bridge,'TRACK_A','synthetic-roster','register-one')")

    def prepare_command(self, kind):
        if kind == 'SUBMIT':
            self.lua.execute('seedReadyMatch()')
        elif kind in ('JOIN', 'LEAVE'):
            self.lua.execute("assert(registerOne().ok);DateTime.UtcNow.Elapsed=3000")
            if kind == 'LEAVE':
                self.lua.execute("local r=app:JoinChampionsQueue(owner,'seed-join');assert(r.ok,r.code)")
        operation, rpc, request_id, command = self.COMMANDS[kind]
        self.lua.globals().operation_under_test = operation
        self.lua.globals().rpc_under_test = rpc
        self.lua.globals().id_under_test = request_id
        return command

    def install_client_observer(self):
        sys.path.insert(0, str(ROOT / 'tools/msw/tests/ui'))
        from ui_request_ownership_regression import load_authored_handler
        for name in ('UIRequestWaitLogic', 'ChampionsRequestRecoveryLogic', 'ChampionsSeasonObservationLogic',
                     'GameRequestBridgeObservedResultLogic'):
            self.h.load_class(name)
        self.h.load_class('GameRequestBridgeSupportLogic', {'AuthorizeRead', 'DispatchJsonRead'})
        self.h.load_class('GameRequestBridgeComponent', {'ObserveResultUntilKnown'})
        load_authored_handler(self.h, 'ChampionsRequestRecoveryLogic', 'OnObserved')
        self.lua.execute('''
            client=_ChampionsRequestRecoveryLogic;clientApplied={};clientProofs={};visible=true
            _UIRequestWaitLogic:RegisterPolicyPort({enabled=function()return true end})
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            _UIPresentationEventBusLogic={DecodeObject=function(_,raw)return _HttpService:JSONDecode(raw)end}
            client:Install({Current=function()return visible end,Season=function()return {seasonId='TEST'}end,
                Bridge=function()return bridge end,State=function()end,Render=function()end,Notice=function()end,
                ClearMutation=function()end,Failure=function()error('unexpected failure')end,
                Apply=function(op,result)table.insert(clientApplied,{op=op,result=result})end})
            local receive=bridge.ReceiveVersionedResult
            bridge.ReceiveVersionedResult=function(self,op,ok,code,message,raw,version,id,stamp,user)
                receive(self,op,ok,code,message,raw,version,id,stamp,user)
                client:Consume(op,{ok=ok,code=code,payloadJson=raw,clientActionId=id})
            end
            bridge.ReceiveObservedResult=function(_,query,op,id,known,ok,code,version,sequence,user)
                table.insert(clientProofs,{id=id,known=known,ok=ok,code=code})
                client:OnObserved({QueryId=query,Operation=op,RequestId=id,Known=known,Ok=ok,Code=code})
            end
            function tick(dt)_UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+dt;_UIRequestWaitLogic:Advance(dt);client:OnUpdate(dt)end
        ''')

    def test_postcommit_projection_exception_still_confirms_shared_intent_without_replaying_business(self):
        self.install_client_observer()
        self.lua.execute('''
            assert(client:Begin('RegisterSeason','register-one'))
            originalProjection=_ChampionsLeagueLogic.BuildClientView
            _ChampionsLeagueLogic.BuildClientView=function()error('synthetic projection failure')end
        ''')
        self.invoke_registration()
        self.lua.execute('''
            assertReleased();assert(#results==0 and #reports==1)
            bridge:PublishObservedCandidate({operation='RegisterSeason',requestId='register-one',ok=false,code='OK',version=0})
            assert(bridge:FindObservedResult('RegisterSeason','register-one').code=='CHAMPIONS_SHARED_CONFIRMED')
            _ChampionsLeagueLogic.BuildClientView=originalProjection
            tick(2);tick(2);tick(2)
            assert(#clientProofs==1 and clientProofs[1].known and clientProofs[1].code=='CHAMPIONS_SHARED_CONFIRMED')
            assert(client.Intent==nil and #clientApplied==1 and clientApplied[1].op=='ObserveSeason')
        ''')
        self.assertEqual(len(self.db.attempts), 1)

    def released_credit_sources(self):
        names = ('GameRequestBridgeSeasonLogic', 'EndgameApplicationLogic', 'ChampionsLeagueLogic',
                 'ChampionsRegistrationDomainLogic', 'ChampionsMatchRosterDomainLogic', 'ChampionsBracketDomainLogic',
                 'ChampionsMatchDomainLogic', 'ChampionsSeasonDomainLogic', 'SharedEndgameStorageLogic',
                 'SharedEndgameStorageSupportLogic', 'ChampionsSeasonPartStorageLogic',
                 'ChampionsReplayArchiveStorageLogic', 'SharedStorageBatchLogic')
        cache = getattr(ChampionsRpcPhases, '_released_credit_sources', None)
        if cache is None:
            cache = {}
            for name in (*names, 'EndgameApplicationSupportLogic'):
                paths = list((ROOT / 'RootDesk/MyDesk').rglob(name + '.mlua'))
                self.assertEqual(len(paths), 1)
                relative = paths[0].relative_to(ROOT).as_posix()
                cache[name] = subprocess.check_output(['git', 'show', f'{LIVE_BASE}:{relative}'], cwd=ROOT).decode('utf-8-sig')
            ChampionsRpcPhases._released_credit_sources = cache
        return cache, names

    def install_credit_business(self, released):
        sources, names = self.released_credit_sources()
        if released:
            for name in names:
                for method, parameters, body in method_bodies(sources[name]):
                    args = [part.strip().split()[-1] for part in parameters.split(',') if part.strip()]
                    body = lower_continue(lower_compound_assignments(body))
                    self.lua.execute(f'function _{name}:{method}({",".join(args)})\n{body}\nend')
            # The same explicit roster/combat/calendar inputs serve both versions.
            self.lua.execute("app.BuildSeasonRegistration=function()return {ok=true,ownerToken=actorId,registration=registration(actorId)}end")
        current_support = next((ROOT / 'RootDesk/MyDesk').rglob('EndgameApplicationSupportLogic.mlua')).read_text(encoding='utf-8-sig')
        old_reward = next(row for row in method_bodies(sources['EndgameApplicationSupportLogic']) if row[0] == 'SupportTryGrantChampionsReward')
        current_reward = next(row for row in method_bodies(current_support) if row[0] == old_reward[0])
        self.assertEqual(old_reward[2].strip(), current_reward[2].strip(), 'reward policy must not be silently mixed')
        method, parameters, body = old_reward if released else current_reward
        args = [part.strip().split()[-1] for part in parameters.split(',') if part.strip()]
        self.lua.execute(f'function _EndgameApplicationSupportLogic:{method}({",".join(args)})\n' +
                         lower_continue(lower_compound_assignments(body)) + '\nend')
        self.h.load_class('PersistenceUnitOfWorkLogic', {'Begin'})
        self.lua.execute('''
            resource={PayloadJson='{"gold":1234,"diamonds":56,"appliedOps":{"existing-receipt":true}}',
                RestorePayload=function(self,raw)self.PayloadJson=raw end}
            local original=owner.GetComponent
            owner.GetComponent=function(self,name)
                if name=='script.PlayerResourceComponent' then return resource end
                return original(self,name)
            end
            _PersistenceDomainRegistryLogic.GetDescriptor=function(_,key)
                if key=='Resources' then return {componentType='script.PlayerResourceComponent'}end
                assert(key=='Evidence');return {componentType='script.CEvidenceComponent'}end
            _PersistenceHooksLogic.SaveCoordinatorStatePort=function(entity)
                assert(entity==owner);return {present=true,writeInProgress=save.WriteInProgress,
                    domainGenerations=save.DomainGenerations,savedDomainGenerations=save.SavedDomainGenerations}end
            initialResource=resource.PayloadJson
            rewardChecks=0;local reward=_EndgameApplicationSupportLogic.SupportTryGrantChampionsReward
            _EndgameApplicationSupportLogic.SupportTryGrantChampionsReward=function(...)
                rewardChecks=rewardChecks+1;local result=reward(...)
                assert(result.ok and (result.code=='RESULTS_PENDING' or result.code=='NOT_REGISTERED'),result.code)
                return result end
        ''')

    def credit_seed(self, kind, inline):
        self.setUp()
        self.install_credit_json_port()
        self.lua.execute('creditGuid=0;_UtilLogic.NewGuid=function()creditGuid=creditGuid+1;return string.format("credit-seed-%020d",creditGuid)end')
        command = self.prepare_command(kind)
        if inline:
            self.lua.execute('''
                local value=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST');assert(value.ok)
                value.season.storageCodec=nil;value.season.seasonStorageLegacyRaw=nil
                for id,row in pairs(value.season.registrations)do if id~='schemaVersion' then row.rosterStorageRef=nil end end
                inlineSeed=_HttpService:JSONEncode(value.season)
            ''')
            name = self.lua.globals()._SharedEndgameStorageLogic.SeasonStorageName
            self.db.values[name, 'season:TEST'] = self.lua.globals().inlineSeed
        return {'values': copy.deepcopy(self.db.values), 'counters': copy.deepcopy(self.db.counters),
                'plan': self.lua.globals().plan, 'now': self.lua.globals().DateTime.UtcNow.Elapsed,
                'command': command, 'kind': kind, 'inline': inline}

    def run_credit_seed(self, seed, released=False, flag=True, observe=False):
        self.setUp()
        self.install_credit_json_port()
        self.db.values = copy.deepcopy(seed['values'])
        self.db.counters = copy.deepcopy(seed['counters'])
        self.lua.globals().plan = seed['plan']
        self.lua.globals().DateTime.UtcNow.Elapsed = seed['now']
        self.lua.globals().flag = flag
        self.install_credit_business(released)
        self.lua.execute('creditGuid=0;_UtilLogic.NewGuid=function()creditGuid=creditGuid+1;return string.format("credit-work-%020d",creditGuid)end')
        trace = NativeCreditTrace(self)
        counters = copy.deepcopy(self.db.counters)
        if observe:
            self.h.load_class('GameRequestBridgeSupportLogic', {'AuthorizeRead', 'DispatchJsonRead'})
            if released:
                command = "_GameRequestBridgeSeasonLogic:RequestGetSeason(bridge,'same-observation')"
            else:
                self.h.load_class('ChampionsSeasonObservationLogic')
                command = "_GameRequestBridgeSeasonLogic:RequestObserveSeason(bridge,'TEST','same-observation')"
        else:
            command = seed['command']
        self.lua.execute(command)
        self.lua.execute('''
            assertReleased();assert(#results==1 and results[1].ok,results[1] and results[1].code or 'no response')
            assert(resource.PayloadJson==initialResource,'normal command must preserve existing wallet and receipt')
        ''')
        self.assertEqual(trace.unexpected, 0)
        self.assertEqual(self.db.counters, counters, 'existing season never consumes an initialization ticket')
        report = {'variant': 'a23' if released else 'candidate', 'flag': flag, 'kind': 'OBSERVE' if observe else seed['kind'],
                  'inputLayout': 'LEGACY_INLINE' if seed['inline'] else 'CHAMPIONS_SEASON_PARTS_1',
                  'cost': trace.summary(), 'rewardChecks': self.lua.globals().rewardChecks,
                  'trace': copy.deepcopy(trace.rows)}
        output = os.environ.get('DE_CHAMPIONS_CREDIT_REPORT')
        if output:
            with Path(output).open('a', encoding='utf-8') as stream:
                stream.write(json.dumps({'liveBase': LIVE_BASE, **report}) + '\n')
        if observe:
            self.assertEqual(self.db.values, seed['values'])
        final_values = copy.deepcopy(self.db.values)
        # Verification reads are deliberately outside the measured operation.
        self.lua.execute('''
            local loaded=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST');assert(loaded.ok,loaded.code)
            for id,row in pairs(loaded.season.registrations)do
                if id~='schemaVersion' then row.rosterStorageRef=nil end
            end
            creditLogical=_HttpService:JSONEncode(loaded.season)
            local ref=_ChampionsMatchDomainLogic:ResolveOwnerReplayRef(loaded.season,actorId)
            creditReplay=''
            if ref~=nil then
                local archive=_SharedEndgameStorageLogic:LoadChampionshipReplay(ref.cacheKey)
                assert(archive.ok,archive.code);creditReplay=_HttpService:JSONEncode(archive.replay)
            end
        ''')
        self.assertEqual(trace.unexpected, 0)
        return report, {'values': final_values, 'logical': json.loads(self.lua.globals().creditLogical),
                        'replay': self.lua.globals().creditReplay}

    def install_credit_json_port(self):
        # Isolated Lua VMs randomize table iteration. Use the SAME deterministic
        # JSON native port for both versions, otherwise checksum digit lengths
        # differ even for identical semantic input. This is not MSW wire billing.
        encode = self.lua.globals()._HttpService.JSONEncode
        self.lua.globals()._HttpService.JSONEncode = lambda _, value: json.dumps(
            json.loads(encode(_, value)), ensure_ascii=False, separators=(',', ':'), allow_nan=False, sort_keys=True)

    def compare_released_credit(self, kind):
        for inline in (False, True):
            seed = self.credit_seed(kind, inline)
            old, old_values = self.run_credit_seed(seed, released=True)
            for flag in (False, True):
                current, current_values = self.run_credit_seed(seed, flag=flag)
                with self.subTest(kind=kind, inline=inline, flag=flag):
                    for group in ('Get', 'Set'):
                        for metric in ('calls', 'keys', 'credits'):
                            self.assertEqual(current['cost'][group][metric], old['cost'][group][metric])
                        if kind != 'SUBMIT':
                            self.assertEqual(current['cost'][group]['bytes'], old['cost'][group]['bytes'])
                    self.assertEqual(current_values['logical'], old_values['logical'])
                    self.assertEqual(current_values['replay'], old_values['replay'])
                    if kind != 'SUBMIT':
                        self.assertEqual(current_values['values'], old_values['values'])
                    else:
                        # The unchanged replay field-dictionary codec enumerates pairs;
                        # two Lua VMs may assign different aliases to the same fields.
                        # Checksum digit lengths may differ by a byte; retain measured
                        # bytes in the report, compare actual value tiers, not byte equality.
                        # Both actual readers validate the bytes before logical comparison.
                        self.assertEqual(set(current_values['values']), set(old_values['values']))
                    self.assertEqual(current['rewardChecks'], old['rewardChecks'])

    def test_register_rpc_actual_released_credit_matches_inline_and_parts_with_recovery_off_on(self):
        self.compare_released_credit('REGISTER')

    def test_join_rpc_actual_released_credit_matches_inline_and_parts_with_recovery_off_on(self):
        self.compare_released_credit('JOIN')

    def test_submit_rpc_actual_released_credit_matches_inline_and_parts_with_recovery_off_on(self):
        self.compare_released_credit('SUBMIT')

    def test_leave_rpc_actual_released_credit_matches_inline_and_parts_with_recovery_off_on(self):
        self.compare_released_credit('LEAVE')

    def test_pure_observation_cost_matches_released_stable_query_without_wallet_or_shared_write(self):
        # a23 has no ObserveSeason endpoint. Its stable GetSeason is the comparable
        # read workload; schedule advancement and eligible reward claims are excluded.
        for inline in (False, True):
            seed = self.credit_seed('JOIN', inline)
            seed['now'] = 1000  # Before the schedule boundary: compare a stable read, not advancement.
            old, _ = self.run_credit_seed(seed, released=True, observe=True)
            for flag in (False, True):
                current, _ = self.run_credit_seed(seed, flag=flag, observe=True)
                self.assertEqual(current['cost'], old['cost'])
                self.assertEqual(current['cost']['Set']['calls'], 0)

    def test_normal_success_client_does_not_add_observation_reads_to_released_mutation_workload(self):
        for kind in self.COMMANDS:
            with self.subTest(kind=kind):
                self.setUp()
                command = self.prepare_command(kind)
                self.install_client_observer()
                self.lua.execute('assert(client:Begin(operation_under_test,id_under_test))')
                trace = NativeCreditTrace(self)
                self.lua.execute(command)
                original = copy.deepcopy(trace.rows)
                self.lua.execute('''
                    assert(client.Intent==nil and #clientProofs==0)
                    for i=1,35 do tick(1)end
                    assert(client.Intent==nil and #clientProofs==0 and #clientApplied==1)
                    assertReleased()
                ''')
                self.assertEqual(trace.rows, original)
                self.assertEqual(trace.unexpected, 0)

    def test_native_credit_trace_detects_unmodelled_access_even_when_a_caller_swallows_it(self):
        trace = NativeCreditTrace(self)
        self.lua.execute("assert(not pcall(function()_DataStorageService:GetUserDataStorage('synthetic')end))")
        self.assertEqual(trace.unexpected, 1)
        self.lua.execute("assert(not pcall(function()_DataStorageService:GetGlobalDataStorage('synthetic'):DeleteAndWait('x')end))")
        self.assertEqual(trace.unexpected, 2)

    def test_each_command_normal_has_no_confirmation_io_and_upgrades_scoped_proof_only_after_whole_return(self):
        for kind in self.COMMANDS:
            with self.subTest(kind=kind):
                self.setUp()
                command = self.prepare_command(kind)
                before = (self.db.reads, len(self.db.attempts))
                self.lua.execute(command)
                self.lua.execute('''
                    assertReleased();assert(results[#results].ok,results[#results].code)
                    local proof=bridge:FindObservedResult(operation_under_test,id_under_test)
                    assert(proof.known and proof.ok and proof.code=='OK')
                    assert(save._T.championsAcknowledgedRequest==nil and save._T.championsPendingWrite==nil)
                ''')
                self.assertEqual((self.db.reads-before[0],len(self.db.attempts)-before[1]), (1,1))

    def test_each_command_rejects_foreign_and_denied_callers_before_native_access(self):
        for kind in self.COMMANDS:
            with self.subTest(kind=kind):
                self.setUp()
                command = self.prepare_command(kind)
                before = (self.db.reads,len(self.db.attempts))
                self.lua.execute("senderUserId='foreign'")
                self.lua.execute(command)
                self.lua.execute("assert(#results==0);senderUserId='caller';authCode='PROFILE_NOT_LOADED'")
                self.lua.execute(command)
                self.lua.execute("assertReleased();assert(#results==1 and not results[1].ok and results[1].code=='PROFILE_NOT_LOADED')")
                self.assertEqual((self.db.reads,len(self.db.attempts)),before)

    def test_each_command_exception_before_shared_submission_preserves_stored_and_prior_dirty_values(self):
        for kind in self.COMMANDS:
            with self.subTest(kind=kind):
                self.setUp()
                command = self.prepare_command(kind)
                before = dict(self.db.values)
                attempts = len(self.db.attempts)
                self.lua.execute("_ChampionsCommandRecoveryLogic.Commit=function()error('synthetic post-domain pre-submission failure')end")
                self.lua.execute(command)
                self.lua.execute('''
                    assertReleased();assert(#reports==1 and captures==1 and completed[#completed]==false)
                    assert(not bridge:FindObservedResult(operation_under_test,id_under_test).known)
                    assert(save._T.championsPendingWrite==nil and save._T.championsAcknowledgedRequest==nil)
                ''')
                # SUBMIT may have already archived a resolved round before this injected manifest fault.
                # That immutable archive is not a shared command completion or permission to re-simulate.
                for key,value in before.items():
                    self.assertEqual(self.db.values[key],value)
                self.assertEqual(len(self.db.attempts),attempts)

    def test_ack_proof_is_bound_to_command_kind_rpc_original_id_and_native_owner(self):
        self.lua.execute('''
            _ChampionsCommandRecoveryLogic:RetainAcknowledgedRequest(owner,{kind='REGISTER',requestOperation='RequestJoinChampionsQueue',requestId='register-one'})
            assert(save._T.championsAcknowledgedRequest==nil)
            assert(not bridge:FindObservedResult('JoinChampionsQueue','register-one').known)
            save.Closing=true
            _ChampionsCommandRecoveryLogic:RetainAcknowledgedRequest(owner,{kind='REGISTER',requestOperation='RequestRegisterChampionsRoster',requestId='register-one'})
            assert(save._T.championsAcknowledgedRequest==nil)
            save.Closing=false
        ''')
        self.invoke_registration()
        self.lua.execute('''
            assert(bridge:FindObservedResult('RegisterSeason','register-one').known)
            assert(not bridge:FindObservedResult('JoinChampionsQueue','register-one').known)
            assert(not bridge:FindObservedResult('RegisterSeason','other').known)
            assertReleased()
        ''')

    def test_each_command_native_ack_loss_and_confirmation_error_preserve_one_original_effect(self):
        for kind in self.COMMANDS:
            with self.subTest(kind=kind):
                self.setUp()
                command = self.prepare_command(kind)
                before = len(self.db.attempts)
                self.db.update_fault = 1000001
                self.db.apply_fault = True
                self.lua.execute(command)
                self.lua.execute('''
                    assertReleased();assert(results[#results].code=='WRITE_UNCONFIRMED')
                    assert(save._T.championsPendingWrite.requestId==id_under_test)
                    assert(save._T.championsPendingWrite.requestOperation==rpc_under_test)
                    assert(not bridge:FindObservedResult(operation_under_test,id_under_test).known)
                ''')
                self.db.confirm_fault = 1000006
                self.lua.execute('''
                    recoverOne();assert(save._T.championsPendingWrite~=nil)
                    recoverOne();assert(save._T.championsPendingWrite==nil and #notifications==1)
                    assert(notifications[1].requestId==id_under_test and notifications[1].requestOperation==rpc_under_test)
                    assertReleased()
                ''')
                self.assertEqual(len(self.db.attempts)-before, 1)
                if kind == 'SUBMIT':
                    self.lua.execute('assert(simulations==1)')

    def test_each_command_incomplete_part_ack_confirms_frozen_parts_before_any_manifest(self):
        for kind in self.COMMANDS:
            with self.subTest(kind=kind):
                self.setUp()
                command = self.prepare_command(kind)
                self.lua.execute('''
                    local native=_DataStorageService.GetGlobalDataStorage
                    incomplete=true;partSubmissions={}
                    _DataStorageService.GetGlobalDataStorage=function(service,name)
                        local storage=native(service,name);local batch=storage.BatchSetAndWait
                        storage.BatchSetAndWait=function(self,values)
                            table.insert(partSubmissions,copy(values))
                            local code,keys=batch(self,values)
                            if incomplete then incomplete=false;assert(#keys>=2);return 0,{keys[1]}end
                            return code,keys
                        end
                        return storage
                    end
                ''')
                before=len(self.db.attempts)
                self.lua.execute(command)
                self.lua.execute('''
                    assertReleased();assert(results[#results].code=='WRITE_UNCONFIRMED')
                    local pending=save._T.championsPendingWrite
                    assert(pending~=nil and pending.write.phase=='PARTS')
                    frozenParts=copy(pending.write.values);frozenManifest=pending.write.raw
                    recoverOne();assert(save._T.championsPendingWrite==pending and pending.write.phase=='MANIFEST')
                    assert(pending.write.raw==frozenManifest)
                    for key,raw in pairs(frozenParts)do assert(pending.write.values[key]==raw)end
                    recoverOne();assert(save._T.championsPendingWrite==nil and #notifications==1)
                    assert(#partSubmissions==1);assertReleased()
                ''')
                self.assertEqual(len(self.db.attempts)-before,1)

    def test_each_command_recovery_off_preserves_original_and_on_replays_only_same_conditional_write(self):
        for kind in self.COMMANDS:
            with self.subTest(kind=kind):
                self.setUp()
                command=self.prepare_command(kind)
                self.db.update_fault=1000005
                before=len(self.db.attempts)
                self.lua.execute(command)
                submitted=self.db.attempts[-1]
                reads=self.db.reads
                self.lua.execute('''
                    pending=save._T.championsPendingWrite;assert(pending~=nil)
                    flag=false;recoverOne();assert(save._T.championsPendingWrite==pending and #notifications==0)
                ''')
                self.assertEqual((self.db.reads,len(self.db.attempts)),(reads,before+1))
                self.lua.execute('''
                    flag=true;recoverOne();assert(save._T.championsPendingWrite==nil and #notifications==1)
                    assert(notifications[1].requestId==id_under_test and notifications[1].requestOperation==rpc_under_test)
                    assertReleased()
                ''')
                self.assertEqual(self.db.attempts[before:],[submitted,submitted])

    def test_each_rpc_new_saved_command_round_trips_actual_a23_reader_and_writer_without_field_loss(self):
        from champions_cross_instance_regression import world
        from mlua_test_harness import method_bodies,lower_continue,lower_compound_assignments
        files={
            'SharedEndgameStorageLogic':'Shared/Storage',
            'SharedEndgameStorageSupportLogic':'Shared/Storage',
            'ChampionsSeasonPartStorageLogic':'Champions/Storage',
            'ChampionsSeasonDomainLogic':'Champions/Domain',
        }
        sources={name:subprocess.check_output(['git','show',f'a23a64a6:RootDesk/MyDesk/{directory}/{name}.mlua'],cwd=ROOT).decode('utf-8-sig')
                 for name,directory in files.items()}
        for kind in self.COMMANDS:
            with self.subTest(kind=kind):
                self.setUp()
                command=self.prepare_command(kind)
                old=world(self.db,2)
                for name,raw in sources.items():
                    for method,parameters,body in method_bodies(raw):
                        args=[part.strip().split()[-1] for part in parameters.split(',') if part.strip()]
                        body=lower_continue(lower_compound_assignments(body))
                        old.lua.execute(f'function _{name}:{method}({",".join(args)})\n{body}\nend')
                old.lua.execute('''
                    local loaded=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST');assert(loaded.ok,loaded.code)
                    assert(_ChampionsSeasonDomainLogic:EnsureSeasonSchema(loaded.season,'TEST').ok)
                    loaded.season.unknownKept={future=false,receipt='synthetic-only'}
                    assert(_SharedEndgameStorageLogic:CompareAndSwapSeason('TEST',loaded.token,loaded.season).ok)
                ''')
                self.lua.execute(command)
                self.lua.execute('''
                    assert(results[#results].ok,results[#results].code)
                    local loaded=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST');assert(loaded.ok)
                    savedLogical=_HttpService:JSONEncode(loaded.season)
                ''')
                old.lua.execute('''
                    local loaded=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST');assert(loaded.ok,loaded.code)
                    assert(_ChampionsSeasonDomainLogic:EnsureSeasonSchema(loaded.season,'TEST').ok)
                    assert(loaded.season.unknownKept.future==false and loaded.season.unknownKept.receipt=='synthetic-only')
                    assert(_SharedEndgameStorageLogic:CompareAndSwapSeason('TEST',loaded.token,loaded.season).ok)
                ''')
                self.lua.execute('''
                    local loaded=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST');assert(loaded.ok)
                    local before=_HttpService:JSONDecode(savedLogical)
                    -- Both released writers allocate new immutable roster fragment addresses on save.
                    -- LoadSeasonRecord has already validated each address/checksum and hydrated its roster.
                    -- Compare every semantic/unknown field while ignoring only those regenerated locators.
                    for id,registration in pairs(before.registrations)do
                        if id~='schemaVersion' then
                        local previous=registration.rosterStorageRef
                        local current=loaded.season.registrations[id].rosterStorageRef
                        assert(type(previous.prefix)=='string' and #previous.prefix>0 and type(previous.checksum)=='number')
                        assert(type(current.prefix)=='string' and #current.prefix>0 and type(current.checksum)=='number')
                        previous.prefix,previous.checksum=current.prefix,current.checksum
                        end
                    end
                    assert(_ChampionsCommandRecoveryLogic:SameValue(before,loaded.season))
                    assertReleased()
                ''')

    def test_observe_season_rpc_native_read_credit_and_no_durable_change_are_measured_at_actual_entry(self):
        self.h.load_class('ChampionsSeasonObservationLogic')
        self.h.load_class('GameRequestBridgeSupportLogic', {'AuthorizeRead', 'DispatchJsonRead'})
        self.h.load_class('DiagnosticLogLogic')
        self.lua.execute('''
            assert(registerOne().ok)
            _DiagnosticLogLogic.GetPolicy=function()return {DIAGNOSTIC_STORAGE_BUCKET_LIMIT=256}end
            _DiagnosticLogLogic:ConfigureStorageMetrics(true)
        ''')
        before=dict(self.db.values)
        before_calls=(self.db.reads,len(self.db.attempts),len(self.db.archive_attempts))
        self.lua.execute('''
            _GameRequestBridgeSeasonLogic:RequestObserveSeason(bridge,'TEST','observation-original')
            assertReleased();assert(results[#results].ok and results[#results].operation=='ObserveSeason')
            local result=_HttpService:JSONDecode(results[#results].raw)
            assert(result.season.playerRegistration.registered)
            local totals={Get=0,Set=0}
            for _,bucket in ipairs(_DiagnosticLogLogic:StorageMetricsSnapshot().buckets)do
                if totals[bucket.group]~=nil then totals[bucket.group]=totals[bucket.group]+bucket.attemptedModelCredits end
            end
            assert(totals.Get==3 and totals.Set==0)
            measured=_HttpService:JSONEncode(totals)
        ''')
        self.assertEqual(self.db.values,before)
        self.assertEqual((self.db.reads-before_calls[0],len(self.db.attempts)-before_calls[1],
                          len(self.db.archive_attempts)-before_calls[2]),(1,0,0))
        print('CHAMPIONS_OBSERVE_RPC_HOST_CREDIT',self.lua.globals().measured)

    def test_each_command_response_throw_uses_scoped_proof_and_one_pure_read_without_business_replay(self):
        for kind in self.COMMANDS:
            with self.subTest(kind=kind):
                self.setUp()
                command = self.prepare_command(kind)
                self.install_client_observer()
                self.lua.execute("assert(client:Begin(operation_under_test,id_under_test));responseFault='THROW'")
                before = len(self.db.attempts)
                self.lua.execute(command)
                self.lua.execute('''
                    assertReleased();assert(completed[#completed]==false)
                    responseFault=nil;tick(2);tick(2);tick(2)
                    assert(#clientProofs==1 and clientProofs[1].known and clientProofs[1].code=='CHAMPIONS_SHARED_CONFIRMED')
                    assert(client.Intent==nil and #clientApplied==1 and clientApplied[1].op=='ObserveSeason')
                ''')
                self.assertEqual(len(self.db.attempts)-before, 1)
                if kind == 'SUBMIT':
                    self.lua.execute('assert(simulations==1)')

    def test_failed_metadata_publication_retains_exact_ack_proof_until_successful_memory_publication(self):
        self.install_client_observer()
        self.lua.execute('''
            assert(client:Begin('RegisterSeason','register-one'))
            originalPublish=bridge.PublishObservedCandidate
            bridge.PublishObservedCandidate=function()error('synthetic cache fault')end
            _ResilienceReportLogic.Record=function()error('synthetic reporter fault')end
            responseFault='THROW'
        ''')
        self.invoke_registration()
        self.lua.execute('''
            local saved=save._T.championsAcknowledgedRequest
            assert(saved~=nil and saved.requestId=='register-one')
            assert(not _ChampionsCommandRecoveryLogic:FlushAcknowledgedRequest(owner,'JoinChampionsQueue','register-one'))
            assert(not _ChampionsCommandRecoveryLogic:FlushAcknowledgedRequest(owner,'RegisterSeason','other'))
            assert(save._T.championsAcknowledgedRequest==saved)
            assert(not app:JoinChampionsQueue(owner,'new-id').ok)
            bridge.PublishObservedCandidate=originalPublish;responseFault=nil;flag=false
            tick(2);tick(2);tick(2)
            assert(save._T.championsAcknowledgedRequest==nil and client.Intent==nil and #clientApplied==1)
            assertReleased()
        ''')
        self.assertEqual(len(self.db.attempts), 1)

    def test_personal_reward_exception_does_not_turn_shared_proof_into_reward_replay(self):
        self.install_client_observer()
        self.lua.execute('''
            assert(client:Begin('RegisterSeason','register-one'))
            rewardAttempts=0
            _EndgameApplicationSupportLogic.SupportTryGrantChampionsReward=function()
                rewardAttempts=rewardAttempts+1;error('synthetic separate personal reward failure')end
        ''')
        self.invoke_registration()
        self.lua.execute('''
            tick(2);tick(2);tick(2);assertReleased()
            assert(rewardAttempts==1 and client.Intent==nil and #clientApplied==1)
            assert(clientProofs[1].code=='CHAMPIONS_SHARED_CONFIRMED' and clientApplied[1].op=='ObserveSeason')
            assert(clientApplied[1].result.personalReward==nil)
        ''')
        self.assertEqual(len(self.db.attempts), 1)

    def test_submit_rpc_archive_unknown_keeps_frozen_round_and_applies_score_once(self):
        command = self.prepare_command('SUBMIT')
        self.db.archive_fault = 1000001
        self.db.archive_applied = True
        self.lua.execute(command)
        self.lua.execute('''
            assertReleased();assert(results[#results].code=='WRITE_UNCONFIRMED' and simulations==1)
            for i=1,5 do recoverOne()end
            assert(save._T.championsPendingWrite==nil and simulations==1 and #notifications==1)
            local loaded=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST')
            local match=loaded.season.matches[matchId]
            assert(match.roundIndex==2 and match.players[1].totalScore==99)
        ''')
        self.assertEqual(len(self.db.archive_attempts), 1)

    def test_registration_rpc_ingress_denial_and_normal_has_one_shared_read_and_cas(self):
        before = (self.db.reads, len(self.db.attempts))
        self.lua.execute('''
            senderUserId='foreign';_GameRequestBridgeSeasonLogic:RequestRegisterChampionsRoster(bridge,'TRACK_A','synthetic-roster','register-one')
            senderUserId='caller';_GameRequestBridgeSeasonLogic:RequestRegisterChampionsRoster(nil,'TRACK_A','synthetic-roster','register-one')
            _GameRequestBridgeSeasonLogic:RequestRegisterChampionsRoster({Entity=owner},'TRACK_A','synthetic-roster','register-one')
            _GameRequestBridgeSeasonLogic:RequestRegisterChampionsRoster(bridge,'TRACK_A',string.rep('x',16385),'register-one')
            assert(#results==0)
            authCode='PROFILE_NOT_LOADED'
        ''')
        self.invoke_registration()
        self.lua.execute("assert(#results==1 and not results[1].ok);authCode=nil;assertReleased()")
        self.assertEqual((self.db.reads, len(self.db.attempts)), before)
        self.invoke_registration()
        self.lua.execute("assert(results[#results].ok);assert(bridge:FindObservedResult('RegisterSeason','register-one').known);assertReleased()")
        self.assertEqual((self.db.reads-before[0], len(self.db.attempts)-before[1]), (1, 1))

    def test_registration_rpc_native_unknown_then_read_failure_recovers_same_payload_once(self):
        self.db.update_fault=1000001
        self.db.apply_fault=True
        self.invoke_registration()
        self.lua.execute("assert(not results[#results].ok and results[#results].code=='WRITE_UNCONFIRMED');assertReleased()")
        original=self.db.attempts[-1]
        self.db.confirm_fault=1000006
        self.lua.execute('recoverOne();assert(save._T.championsPendingWrite~=nil);recoverOne();assert(save._T.championsPendingWrite==nil)')
        self.assertEqual(self.db.attempts, [original])
        self.lua.execute('assert(#notifications==1);assertReleased()')

    def test_registration_rpc_prewrite_throw_preserves_prior_dirty_and_releases_queue(self):
        self.lua.execute("app.BuildSeasonRegistration=function()error('synthetic roster read failure')end")
        before=(self.db.reads,len(self.db.attempts))
        self.invoke_registration()
        self.lua.execute('assertReleased();assert(#reports==1 and captures==1 and completed[#completed]==false)')
        self.assertEqual((self.db.reads,len(self.db.attempts)),before)

    def test_registration_rpc_postcommit_response_throw_never_replays_confirmed_cas(self):
        self.lua.execute("responseFault='THROW'")
        self.invoke_registration()
        self.lua.execute("assertReleased();assert(#results==0 and #reports==1 and completed[#completed]==false);assert(save._T.championsPendingWrite==nil)")
        attempts=len(self.db.attempts)
        self.lua.execute("responseFault=nil;local loaded=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST');assert(loaded.ok and loaded.season.registrations.RU1~=nil)")
        self.assertEqual(len(self.db.attempts),attempts)

    def test_each_command_silent_or_late_transport_has_one_effect_without_retaining_queue(self):
        for kind in self.COMMANDS:
            for mode, seconds in [('DROP', None), (None, 3), (None, 10), (None, 30)]:
                with self.subTest(kind=kind, mode=mode, seconds=seconds):
                    self.setUp()
                    command = self.prepare_command(kind)
                    before = len(self.db.attempts)
                    self.lua.globals().responseFault=mode
                    self.lua.globals().responseDelay=seconds
                    self.lua.execute(command)
                    self.lua.execute('''
                        assertReleased();assert(completed[#completed]==true and save._T.championsPendingWrite==nil)
                        local proof=bridge:FindObservedResult(operation_under_test,id_under_test)
                        assert(proof.known and proof.ok and proof.code=='OK')
                    ''')
                    self.assertEqual(len(self.db.attempts)-before,1)
                    self.assertEqual(len(self.lua.globals().results),0 if mode=='DROP' else 1)
                    if seconds is not None:
                        self.assertEqual(self.lua.globals()._UtilLogic.ElapsedSeconds,seconds)


if __name__ == '__main__':
    unittest.main(verbosity=2)
