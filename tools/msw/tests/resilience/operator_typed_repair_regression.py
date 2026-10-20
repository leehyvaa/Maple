"""Typed repair authorization/audit and actual frozen coordinator; native boundaries only are doubled."""
import unittest

import scoped_repair_recovery_regression as fixture
import presentation_repair_rollback_regression as rollback
import legacy_terminal_recovery_regression as legacy_fixture


class OperatorTypedRepair(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.ScopedRepairRecovery.setUpClass()

    @classmethod
    def tearDownClass(cls):
        fixture.ScopedRepairRecovery.tearDownClass()

    def setUp(self):
        self.fixture = fixture.ScopedRepairRecovery()
        self.fixture.setUp()
        self.h, self.lua = self.fixture.h, self.fixture.lua
        for name in ('OperatorOperationReceiptLogic', 'OperatorRepairPlanLogic', 'OperatorTypedRepairLogic'):
            self.h.load_class(name)
        self.h.load_class('PersistenceCompositionLogic', {'InstallOperatorTypedRepairPorts'})
        self.h.load_class('SharedStorageLogic', {'MissingCode'})
        self.h.load_class('OperatorAccountAuditStorageLogic', {'EventKey', 'ReadKey', 'Append'})
        self.h.load_class('OperatorOperationReceiptStorageLogic')
        self.lua.execute('''
            op=_OperatorTypedRepairLogic
            op.Previews={};op.Approvals={};op.PendingAudit={};op.Deferred={};op.AuditTimerId=0
            op_role=true;op_auth=true;op_audit_fail=false;op_audit={};op_audit_writes=0
            op_order={};op_receipt_reads=0;op_native_gets=0;op_native_sets=0;op_get_credits=0;op_set_credits=0
            _OperatorAuthorizationLogic={ResolveCapability=function(_,user,cap)
                assert(cap=='ACCOUNT_REPAIR')
                return {ok=op_auth,entry={roles={SECURITY_ADMIN=op_role}}}
            end}
            _OperatorActorIdentitySupportLogic={ResolveActor=function(_,user)
                return {ok=true,profileCode='actor-profile',userId=user,displayName=''}
            end}
            _OperatorProfileCodeLogic={IsValid=function(_,value)return type(value)=='string' and value~='' end}
            _OperatorAccountFieldCatalogLogic={
                IsOperationId=function(_,value)return type(value)=='string' and #value>2 end,
                SanitizeText=function(_,value,limit)return string.sub(value,1,limit) end,
                PreviewTtlMs=function()return 60000 end,
                AuditEventBytes=function()return 24000 end
            }
            _OperatorOperationLogic={FindOwner=function(_,profile)
                if profile=='rewrite-profile' then return rewrite_owner end
            end}
            DataStorageKeyInfo=function(key,version,tag)return {Key=key,Version=version,Tag=tag}end
            rewrite_storages['actor-profile']={
                GetAndWait=function(_,key)
                    op_native_gets=op_native_gets+1
                    local raw=op_audit[key]
                    op_get_credits=op_get_credits+math.max(1,math.ceil(#(raw or '')/4000))
                    return 0,raw
                end,
                SetByInfoAndWait=function(_,info,raw)
                    op_native_sets=op_native_sets+1
                    op_set_credits=op_set_credits+math.max(1,math.ceil(#raw/4000))
                    if op_audit_fail then return 1000005 end
                    assert(op_audit[info.Key]==nil or op_audit[info.Key]==raw)
                    op_audit[info.Key]=raw;op_audit_writes=op_audit_writes+1
                    table.insert(op_order,_HttpService:JSONDecode(raw).phase)
                    return 0
                end
            }
            rewrite_storages['rewrite-profile'].GetAndWait=function(_,key)
                op_receipt_reads=op_receipt_reads+1;op_native_gets=op_native_gets+1
                local raw=rewrite_durable[key]
                op_get_credits=op_get_credits+math.max(1,math.ceil(#(raw or '')/4000))
                return 0,raw
            end
            _PersistenceCompositionLogic:InstallOperatorTypedRepairPorts()
            local native=rewrite_storages['rewrite-profile'].TransactSetAndWait
            rewrite_storages['rewrite-profile'].TransactSetAndWait=function(storage,values)
                assert(op_order[1]=='INTENT' and op_order[2]=='BIND')
                table.insert(op_order,'EFFECT')
                return native(storage,values)
            end
            function operator_preview()
                local result=op:Preview('actor-user',{targetProfileCode='rewrite-profile',
                    recipeId='PRESENTATION_SETTINGS_V1',reason='verified presentation fault',caseId='case-1'})
                assert(result.ok,result.code)
                return result
            end
            function operator_commit(preview)
                return op:Commit('actor-user',{previewId=preview.previewId,clientActionId='action-unique'})
            end
        ''')

    # Inherited cases use direct automatic repair, not operator audit order.
    def test_acknowledged_repair_has_no_extra_read_and_preserves_other_dirty_state(self):
        self.lua.execute('''
            local reads=rewrite_reads
            local preview=operator_preview()
            assert(preview.writeKeyCount==3 and preview.estimatedSetCredits==6)
            assert(preview.originalPayload==nil and preview.newPayload==nil)
            assert(rewrite_reads==reads and repair_calls==0 and op_audit_writes==0)
            local plan=copy(op.Previews[preview.previewId].plan)
            local result=operator_commit(preview);assert(result.ok,result.code)
            repair_assert_released();assert(repair_calls==1)
            assert(rewrite_durable[plan.receiptKey]==plan.receiptRaw)
            local status=op:Status('actor-user',{operationId=preview.operationId})
            assert(status.effectState=='CONFIRMED' and status.auditState=='COMMITTED')
            assert(operator_commit(preview).effectState=='CONFIRMED' and repair_calls==1)
        ''')

    def test_lost_ack_reconciles_with_switches_off_after_submission(self):
        self.lua.execute('''
            local preview=operator_preview();repair_mode='MISSING_ACK'
            assert(not operator_commit(preview).ok)
            repair_flags.RESILIENCE_OPERATOR_REPAIR_ENABLED=false
            repair_flags.RESILIENCE_REPAIR_AUDIO_V1_ENABLED=false
            repair_flags.RESILIENCE_REPAIR_DISPLAY_V1_ENABLED=false
            repair_flags.RESILIENCE_LIVE_RELOAD_ENABLED=false
            repair_tick();repair_assert_released();assert(repair_calls==1)
            assert(op:Status('actor-user',{operationId=preview.operationId}).effectState=='CONFIRMED')
            assert(op:Preview('actor-user',{}).code=='FEATURE_DISABLED')
        ''')

    def test_known_uncommitted_retry_uses_same_strings_once(self):
        self.lua.execute('''
            local preview=operator_preview();repair_mode='MISSING_ACK';repair_store=false
            assert(not operator_commit(preview).ok)
            local frozen=copy(repair_values[1]);repair_mode='ACK';repair_store=true
            repair_tick();repair_assert_released();assert(repair_calls==2)
            assert(_LegacyTerminalMigrationLogic:SameTable(frozen,repair_values[2]))
        ''')

    def test_exception_does_not_authorize_replay_and_late_original_releases(self):
        self.lua.execute('''
            local preview=operator_preview();repair_mode='THROW';repair_store=false
            assert(not operator_commit(preview).ok)
            for n=1,4 do repair_tick() end
            assert(repair_calls==1 and rewrite_kicks==0)
            for key,raw in pairs(repair_values[1]) do rewrite_durable[key]=raw end
            repair_tick();repair_assert_released()
        ''')

    def test_policy_enable_schedules_one_background_probe_without_frame_io(self):
        self.lua.execute('''
            op_role=false;assert(op:Preview('actor-user',{}).code=='OPERATOR_FORBIDDEN')
            op_role=true;local preview=operator_preview();op_auth=false
            local denied=operator_commit(preview)
            assert(denied.code=='OPERATOR_FORBIDDEN' and denied.effectState=='NOT_STARTED')
            assert(denied.operationId==preview.operationId and repair_calls==0)
            op_auth=true;op_audit_fail=true
            assert(operator_commit(preview).code=='AUDIT_UNAVAILABLE' and repair_calls==0)
            assert(_PersistenceDomainRegistryLogic:IsLoadIsolated(rewrite_owner,'Resources'))
        ''')

    def test_epoch_change_and_physical_tampering_are_rejected(self):
        self.lua.execute('''
            local preview=operator_preview();local plan=op.Previews[preview.previewId].plan
            op.Approvals[preview.operationId]=copy(plan.metadata)
            local tampered=copy(plan);tampered.physical.values['unrelated']='overwrite'
            assert(not _OperatorRepairPlanLogic:Validate(rewrite_owner,tampered,true))
            local core=rewrite_owner:GetComponent('script.PlayerCoreDataComponent')
            local data=_HttpService:JSONDecode(core.PayloadJson);data.resetEpoch=data.resetEpoch+1
            core.PayloadJson=_HttpService:JSONEncode(data)
            assert(not _OperatorRepairPlanLogic:Validate(rewrite_owner,plan,true))
            assert(not operator_commit(preview).ok and repair_calls==0)
        ''')

    def test_conflict_diagnostic_and_post_confirm_audit_outage_keep_player_state(self):
        self.lua.execute('''
            local preview=operator_preview();assert(operator_commit(preview).ok)
            op_audit_fail=true;op:FlushAudit()
            assert(rewrite_coordinator._T.pendingWriteRecovery==nil and repair_calls==1)
            assert(op:Status('actor-user',{operationId=preview.operationId}).auditState=='PENDING')
            rewrite_coordinator._T.pendingWriteRecoveries={conflict={requiresRepair=true}}
            local result=op:Status('actor-user',{targetProfileCode='rewrite-profile'})
            assert(result.requiresRepair and result.code=='REPAIR_EVIDENCE_REQUIRED')
            assert(not result.automaticEconomicCorrection and result.values==nil)
        ''')

    def test_busy_before_native_write_is_exact_not_started(self):
        self.lua.execute('''
            local preview=operator_preview();rewrite_coordinator.OperationInProgress=true
            local result=operator_commit(preview)
            assert(result.code=='REPAIR_BUSY' and result.effectState=='NOT_STARTED')
            assert(result.operationId==preview.operationId and repair_calls==0)
        ''')

    def test_released_reader_preserves_atomic_operator_receipt_and_quarantine(self):
        self.lua.execute('''
            local preview=operator_preview();assert(operator_commit(preview).ok)
            assert(op_native_gets==5 and op_native_sets==2)
            assert(op_get_credits==5 and op_set_credits==2)
            op:FlushAudit()
            assert(op_native_gets==8 and op_native_sets==3)
            assert(op_get_credits==8 and op_set_credits==3)
        ''')
        stored = dict(self.lua.globals().rewrite_durable.items())
        source = rollback.PresentationRepairRollbackRegression()
        old = source.make_case(stored, old=True)
        old.lua.execute('''
            rewrite_manager:LoadAndBootstrap()
            assert(rewrite_manager.RequestReady and rewrite_manager.LoadSucceeded)
            assert(rewrite_writes==0 and rewrite_kicks==0)
        ''')
        self.assertEqual(stored, dict(old.lua.globals().rewrite_durable.items()))
        again = source.make_case(stored)
        again.lua.execute('rewrite_manager:LoadAndBootstrap();assert(rewrite_manager.RequestReady and rewrite_writes==0)')
        self.assertEqual(stored, dict(again.lua.globals().rewrite_durable.items()))

    def test_authority_revoked_during_audit_never_submits_target_write(self):
        self.lua.execute('''
            local preview=operator_preview()
            local storage=rewrite_storages['actor-profile'];local original=storage.SetByInfoAndWait
            storage.SetByInfoAndWait=function(s,info,raw)
                local result=original(s,info,raw)
                if _HttpService:JSONDecode(raw).phase=='BIND' then op_auth=false end
                return result
            end
            assert(operator_commit(preview).code=='OPERATOR_FORBIDDEN')
            assert(repair_calls==0 and _PersistenceDomainRegistryLogic:IsLoadIsolated(rewrite_owner,'Resources'))
        ''')

    def test_self_target_waits_for_actor_rpc_release_and_commits_once(self):
        self.lua.execute('''
            rewrite_owner.PlayerComponent.UserId='actor-user'
            local preview=operator_preview();rewrite_coordinator.OperationInProgress=true
            local accepted=operator_commit(preview)
            assert(accepted.code=='ACCEPTED' and accepted.effectState=='PENDING' and repair_calls==0)
            assert(op:Status('actor-user',{operationId=preview.operationId}).effectState=='PENDING')
            local row=op.Deferred[preview.operationId];assert(row and row.timerId)
            rewrite_coordinator.OperationInProgress=false
            rewrite_timers[row.timerId].callback()
            repair_assert_released();assert(repair_calls==1 and op.Deferred[preview.operationId]==nil)
            assert(op:Status('actor-user',{operationId=preview.operationId}).effectState=='CONFIRMED')
            rewrite_timers[row.timerId].callback();assert(repair_calls==1)
        ''')

    def test_self_target_busy_callback_records_not_started_without_repeating(self):
        self.lua.execute('''
            rewrite_owner.PlayerComponent.UserId='actor-user'
            local preview=operator_preview();rewrite_coordinator.OperationInProgress=true
            assert(operator_commit(preview).effectState=='PENDING')
            local row=op.Deferred[preview.operationId];local timers=#rewrite_timers
            rewrite_timers[row.timerId].callback()
            assert(repair_calls==0 and op.Deferred[preview.operationId]==nil and #rewrite_timers==timers)
            local status=op:Status('actor-user',{operationId=preview.operationId})
            assert(status.effectState=='NOT_STARTED' and status.code=='REPAIR_BUSY')
        ''')

    def test_self_target_flag_off_or_native_entity_replacement_rejects_frozen_plan(self):
        self.lua.execute('''
            rewrite_owner.PlayerComponent.UserId='actor-user'
            local preview=operator_preview();assert(operator_commit(preview).effectState=='PENDING')
            repair_flags.RESILIENCE_OPERATOR_REPAIR_ENABLED=false
            local row=op.Deferred[preview.operationId];rewrite_timers[row.timerId].callback()
            local status=op:Status('actor-user',{operationId=preview.operationId})
            assert(status.effectState=='NOT_STARTED' and status.code=='FEATURE_DISABLED' and repair_calls==0)
        ''')

    def test_isolated_actor_read_admission_and_identity_are_safe(self):
        self.h.load_class('OperatorActorIdentitySupportLogic')
        self.h.load_class('PlayerCoreDataComponent', {'GetExpeditionProfile'})
        self.lua.execute('''
            local core=rewrite_owner:GetComponent('script.PlayerCoreDataComponent')
            core.GetExpeditionProfile=_PlayerCoreDataComponent.GetExpeditionProfile
            assert(_PersistenceDomainRegistryLogic:IsolateForLoad(rewrite_owner,'PlayerCore','RAW_INVALID'))
            _UserService={GetUserEntityByUserId=function()return rewrite_owner end}
            _OperatorInspectionPolicyLogic={IsProfileCode=function()return true end}
            local actor=_OperatorActorIdentitySupportLogic:ResolveActor('actor-user')
            assert(actor.ok and actor.displayName=='')
            for _,operation in ipairs({'RequestPreviewOperatorRepair','RequestCommitOperatorRepair','RequestGetOperatorRepairStatus'})do
                local rule=_ResilienceRequestDomainPolicyLogic:DomainsForOperation(operation)
                assert(rule.known and rule.actorScope=='TARGET_ACCOUNT' and #rule.reads==0)
                assert(not _PersistenceDomainRegistryLogic:IsOperationUnavailable(rewrite_owner,operation))
            end
        ''')


class OperatorLegacyRepair(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        legacy_fixture.LegacyTerminalRecovery.setUpClass()

    @classmethod
    def tearDownClass(cls):
        legacy_fixture.LegacyTerminalRecovery.tearDownClass()

    def test_legacy_wrapper_retains_frozen_rights_and_released_reader_with_operator_receipt(self):
        case = legacy_fixture.LegacyTerminalRecovery()
        case.setUp()
        for name in ('OperatorOperationReceiptLogic', 'OperatorRepairPlanLogic'):
            case.h.load_class(name)
        case.lua.execute('''
            local core=_HttpService:JSONDecode(rewrite_owner:GetComponent('script.PlayerCoreDataComponent').PayloadJson)
            local inner=_OperatorRepairPlanLogic:BuildInner(rewrite_owner,'LEGACY_TERMINAL_V1')
            assert(inner.ok,inner.code)
            local wrapped=_OperatorRepairPlanLogic:Wrap(inner.plan,{operationId='legacy-operator-1',
                actorProfileCode='actor-profile',actorUserId='actor-user',targetProfileCode='rewrite-profile',
                recipeId='LEGACY_TERMINAL_V1',resetEpoch=core.resetEpoch,atUtcMs=123})
            assert(wrapped.ok,wrapped.code)
            local audits=0
            _OperatorRepairPlanLogic:RegisterApplicationPort({canSubmit=function()return true end,
                confirmed=function()audits=audits+1 end})
            assert(_OperatorRepairPlanLogic:Validate(rewrite_owner,wrapped.plan,true))
            local result=rewrite_coordinator:SubmitScopedRepair(wrapped.plan)
            assert(result.ok,result.code);legacy_assert_released()
            assert(audits==1 and recovery_calls==1 and #wrapped.plan.physical.keys==7)
            assert(rewrite_durable[wrapped.plan.receiptKey]==wrapped.plan.receiptRaw)
            recovery_flags.RESILIENCE_OPERATOR_REPAIR_ENABLED=false
            assert(_OperatorRepairPlanLogic:ApplyConfirmed(rewrite_owner,wrapped.plan).ok and audits==1)
        ''')
        stored = dict(case.lua.globals().rewrite_durable.items())
        source = rollback.PresentationRepairRollbackRegression()
        old = source.make_case(stored, old=True)
        old.lua.execute('rewrite_manager:LoadAndBootstrap();assert(rewrite_manager.RequestReady and rewrite_writes==0)')
        self.assertEqual(stored, dict(old.lua.globals().rewrite_durable.items()))


if __name__ == '__main__':
    unittest.main()
