"""Exercise production flag policy with isolated host storage; never connects to Maker/live."""
import csv
import json
import math
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness, method_bodies, lower_compound_assignments

FLAG_PATH = 'RootDesk/MyDesk/LiveOps/Application/OperationalFlagLogic.mlua'
CSV_PATH = ROOT / 'RootDesk/MyDesk/Data/Catalogs/OperationalFlagData.csv'


class ResiliencePolicyRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('OperationalFlagLogic')
        self.h.load_class('ResiliencePolicyLogic')
        with CSV_PATH.open(encoding='utf-8-sig', newline='') as stream:
            self.rows = list(csv.DictReader(stream))
        self.h.lua.globals().flagRowsJson = json.dumps(self.rows)
        self.h.lua.execute('''
            local catalog={}
            for _,row in ipairs(_HttpService:JSONDecode(flagRowsJson)) do
                catalog[row.flagId]={valueType=row.valueType,defaultValue=row.defaultValue,
                    enabled=row.enabled=='true',clientSync=row.clientSync=='true'}
            end
            _LiveOpsCatalogLogic={Flags=catalog,Revision=1,EnsureLoaded=function()return true end}
            Environment.IsMakerPlay=function()return true end
            reads,writes,notifications=0,0,0
            storedRaw=_HttpService:JSONEncode({schemaVersion=1,revision=0,values={}})
            _SharedStorageLogic={Get=function(_,storage,key)
                reads=reads+1;return {ok=true,value=storedRaw,missing=false}
            end,CompareAndSwap=function(_,storage,key,expected,value)
                writes=writes+1;assert(expected==storedRaw);storedRaw=value;return {ok=true}
            end,SetOnce=function(_,storage,key,value)writes=writes+1;storedRaw=value;return {ok=true}end,
                ElectInitializer=function()return {ok=true}end}
            _LiveOpsOverrideSupportLogic={NotifyFlagRevision=function()notifications=notifications+1 end}
            flag='RESILIENCE_ROLLFORWARD_ENABLED'
        ''')

    def test_approved_21_flags_defaults_and_normal_state_byte_tier(self):
        added = [r for r in self.rows if r['flagId'].startswith('RESILIENCE_')]
        self.assertEqual(21, len(added))
        expected_false = {'RESILIENCE_REPAIR_AUDIO_V1_ENABLED', 'RESILIENCE_REPAIR_DISPLAY_V1_ENABLED',
                          'RESILIENCE_OPERATOR_REPAIR_ENABLED', 'RESILIENCE_ENFORCE_ENABLED',
                          'RESILIENCE_FAULT_INJECTION_ENABLED', 'RESILIENCE_LEGACY_TERMINAL_MIGRATION_ENABLED',
                          'RESILIENCE_OWNED_CATALOG_RECOVERY_ENABLED'}
        self.assertEqual(expected_false, {r['flagId'] for r in added if r['defaultValue'] == 'false'})
        before = dict(schemaVersion=1, revision=1, values={r['flagId']: 'false' for r in self.rows if r not in added})
        after = dict(schemaVersion=1, revision=1, values={r['flagId']: 'false' for r in self.rows})
        sizes = [len(json.dumps(v, separators=(',', ':')).encode('utf-8')) for v in (before, after)]
        self.assertEqual([761, 1700], sizes)
        self.assertEqual([1, 1], [math.ceil(n / 4000) for n in sizes])
        self.h.lua.execute('''for _,row in ipairs(_HttpService:JSONDecode(flagRowsJson)) do
            assert(_ResiliencePolicyLogic:IsKnownFlag(row.flagId)==(string.sub(row.flagId,1,11)=='RESILIENCE_'))
        end''')

    def test_cold_stale_unknown_and_native_fault_gate_are_memory_only(self):
        self.h.lua.execute('''
            local policy=_ResiliencePolicyLogic
            assert(not policy:IsEnabled(flag))
            _OperationalFlagLogic:RefreshCatalog()
            local before=reads
            _LiveOpsCatalogLogic.EnsureLoaded=function()error('hot path must not load catalog')end
            for i=1,100 do assert(policy:IsEnabled(flag)) end
            assert(not policy:IsEnabled('RESILIENCE_RAW_PRESERVATION_ENABLED'))
            _OperationalFlagLogic.Values.RESILIENCE_FAULT_INJECTION_ENABLED=true
            Environment.IsMakerPlay=function()return false end
            assert(not policy:IsEnabled('RESILIENCE_FAULT_INJECTION_ENABLED'))
            DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+661000
            assert(not policy:IsEnabled(flag))
            assert(reads==before and writes==0)
        ''')

    def test_missing_state_queries_only_twenty_released_legacy_ids(self):
        self.h.lua.execute('''
            local keys={}
            _SharedStorageLogic.Get=function(_,storage,key)
                reads=reads+1;keys[key]=true
                assert(string.sub(key,1,11)~='RESILIENCE_')
                return {ok=true,value=key=='OBJECTIVES_ENABLED' and 'false' or '',missing=true}
            end
            local state=_OperationalFlagLogic:LoadState()
            assert(state.ok and state.data.values.OBJECTIVES_ENABLED=='false')
            assert(reads==21 and writes==0)
        ''')

    def test_existing_document_refresh_is_one_get_with_all_twenty_one_features(self):
        self.h.lua.execute('''
            _OperationalFlagLogic:RefreshCatalog()
            assert(reads==1 and writes==0)
            for _,row in ipairs(_HttpService:JSONDecode(flagRowsJson)) do
                if _ResiliencePolicyLogic:IsKnownFlag(row.flagId) then
                    assert(_ResiliencePolicyLogic:IsEnabled(row.flagId)==(row.defaultValue=='true'))
                end
            end
            assert(reads==1 and writes==0)
        ''')

    def test_committed_peer_off_is_immediate_without_get_and_old_on_cannot_restore_it(self):
        self.h.lua.execute('''
            local f=_OperationalFlagLogic
            f:RefreshCatalog();assert(_ResiliencePolicyLogic:IsEnabled(flag))
            local before=reads
            f:ObserveCommittedChange(flag,'false',2,'COMMITTED_OFF_HINT')
            assert(not _ResiliencePolicyLogic:IsEnabled(flag) and reads==before)
            f:RefreshCatalog() -- stale revision zero response
            assert(not _ResiliencePolicyLogic:IsEnabled(flag) and f.StorageRevision==0)
            storedRaw=_HttpService:JSONEncode({schemaVersion=1,revision=2,values={[flag]='true'}})
            f:RefreshCatalog() -- even a contradictory same-revision ON cannot remove the OFF latch
            assert(not _ResiliencePolicyLogic:IsEnabled(flag))
            storedRaw=_HttpService:JSONEncode({schemaVersion=1,revision=3,values={[flag]='true'}})
            f:RefreshCatalog();assert(_ResiliencePolicyLogic:IsEnabled(flag))
            f:ObserveCommittedChange(flag,'false',2,'COMMITTED_OFF_HINT')
            assert(_ResiliencePolicyLogic:IsEnabled(flag))
        ''')

    def test_on_hint_never_enables_and_inflight_old_response_is_discarded(self):
        self.h.lua.execute('''
            local f=_OperationalFlagLogic
            f:RefreshCatalog()
            local original=_SharedStorageLogic.Get
            _SharedStorageLogic.Get=function(...)
                local captured=original(...)
                f:ObserveCommittedChange(flag,'false',4,'COMMITTED_OFF_HINT')
                return captured
            end
            f:RefreshCatalog()
            assert(not _ResiliencePolicyLogic:IsEnabled(flag) and f.StorageRevision==0)
            _SharedStorageLogic.Get=original
            f:ObserveCommittedChange(flag,'true',5,'COMMITTED_OFF_HINT')
            assert(not _ResiliencePolicyLogic:IsEnabled(flag))
            storedRaw=_HttpService:JSONEncode({schemaVersion=1,revision=5,values={[flag]='true'}})
            f:OnUpdate(0)
            assert(_ResiliencePolicyLogic:IsEnabled(flag) and f.StorageRevision==5)
        ''')

    def test_authored_event_handler_accepts_off_and_keeps_legacy_hint_compatible(self):
        source = (ROOT / FLAG_PATH).read_text(encoding='utf-8-sig').replace(
            'handler OnFlagRevisionChanged(', 'method void OnFlagRevisionChanged(')
        body = next(body for name, _, body in method_bodies(source) if name == 'OnFlagRevisionChanged')
        self.h.lua.globals().eventHandler = self.h.lua.eval('function(self,event)\n' + body + '\nend')
        self.h.lua.execute('''
            local f=_OperationalFlagLogic
            f:RefreshCatalog()
            eventHandler(f,{PolicyKey='OTHER',Revision=2,FlagId=flag,FlagValue='false'})
            assert(_ResiliencePolicyLogic:IsEnabled(flag))
            eventHandler(f,{PolicyKey='OPERATIONAL_FLAGS',Revision=1}) -- old sender, no new fields
            assert(_ResiliencePolicyLogic:IsEnabled(flag))
            eventHandler(f,{PolicyKey='OPERATIONAL_FLAGS',Revision=2,FlagId=flag,FlagValue='false'})
            assert(not _ResiliencePolicyLogic:IsEnabled(flag) and reads==1 and writes==0)
        ''')

    def test_successful_local_off_notifies_before_followup_read_and_preserves_unknowns(self):
        self.h.lua.execute('''
            local f=_OperationalFlagLogic
            storedRaw=_HttpService:JSONEncode({schemaVersion=1,revision=7,values={FUTURE_FLAG='opaque'}})
            f:RefreshCatalog()
            local original=_SharedStorageLogic.Get
            _SharedStorageLogic.Get=function(...)
                if writes>0 then
                    assert(not _ResiliencePolicyLogic:IsEnabled(flag))
                    assert(notifications==1,'notify before a possibly delayed follow-up read')
                end
                return original(...)
            end
            assert(f:SetValue(flag,'false'))
            assert(_HttpService:JSONDecode(storedRaw).values.FUTURE_FLAG=='opaque')
            assert(writes==1 and notifications==1 and not _ResiliencePolicyLogic:IsEnabled(flag))
        ''')

    def test_failed_commit_never_emits_authoritative_off(self):
        self.h.lua.execute('''
            local f=_OperationalFlagLogic
            f:RefreshCatalog()
            _SharedStorageLogic.CompareAndSwap=function()writes=writes+1;return {ok=false}end
            local before=storedRaw
            assert(not f:SetValue(flag,'false'))
            assert(notifications==0 and storedRaw==before and _ResiliencePolicyLogic:IsEnabled(flag))
        ''')

    def test_new_flag_write_cannot_raise_existing_poll_credit_tier(self):
        self.h.lua.execute('''
            local f=_OperationalFlagLogic
            storedRaw=_HttpService:JSONEncode({schemaVersion=1,revision=0,values={FUTURE_PADDING=string.rep('x',3900)}})
            assert(#storedRaw<=4000)
            local before=storedRaw
            assert(not f:SetValue('RESILIENCE_REQUEST_EXCEPTION_GUARD_ENABLED','false'))
            assert(f.LastErrorCode=='FLAG_STATE_CREDIT_TIER_INCREASE')
            assert(writes==0 and notifications==0 and storedRaw==before)
        ''')

    def test_old_reader_and_writer_keep_all_new_overrides_and_unknown_metadata(self):
        old_source = subprocess.check_output(['git', 'show', f'a23a64a6:{FLAG_PATH}'], cwd=ROOT).decode('utf-8-sig')
        for name, params, body in method_bodies(old_source):
            if name in ('LoadState', 'SetValue'):
                args = ','.join(['self'] + [p.strip().split()[-1] for p in params.split(',') if p.strip()])
                self.h.lua.globals()['old' + name] = self.h.lua.eval(
                    'function(' + args + ')\n' + lower_compound_assignments(body) + '\nend')
        self.h.lua.execute('''
            local f=_OperationalFlagLogic
            local vals={FUTURE_UNRECOGNIZED='preserve'}
            for _,row in ipairs(_HttpService:JSONDecode(flagRowsJson)) do vals[row.flagId]='false' end
            storedRaw=_HttpService:JSONEncode({schemaVersion=1,revision=20,values=vals,extra='keep'})
            local allFlags=_LiveOpsCatalogLogic.Flags
            local legacy={}
            for id,item in pairs(allFlags) do if f:IsLegacyFlagId(id) then legacy[id]=item end end
            _LiveOpsCatalogLogic.Flags=legacy
            local loaded=oldLoadState(f)
            assert(loaded.ok and loaded.data.extra=='keep')
            local old=setmetatable({LoadState=oldLoadState,RefreshCatalog=function()end,
                RefreshGeneration=0,Values={},AccDelta=0,LastVerifiedAt=0},{__index=f})
            _LiveOpsOverrideSupportLogic.NotifyRevision=function()end
            assert(oldSetValue(old,'OBJECTIVES_ENABLED','true'))
            assert(_HttpService:JSONDecode(storedRaw).revision==21)
            _LiveOpsCatalogLogic.Flags=allFlags
            local reloaded=f:LoadState()
            assert(reloaded.ok and reloaded.data.extra=='keep')
            for id in pairs(allFlags) do
                if string.sub(id,1,11)=='RESILIENCE_' then assert(reloaded.data.values[id]=='false') end
            end
            assert(reloaded.data.values.FUTURE_UNRECOGNIZED=='preserve')
        ''')

    def test_application_evidence_is_bounded_local_copy_and_expiry_is_not_success(self):
        self.h.lua.execute('''
            local f=_OperationalFlagLogic
			_UtcSchedulePolicyLogic.NowUtcMs=function()return 1792412935837 end
            f:RefreshCatalog()
            local rows=f:GetApplicationEvidence();assert(#rows==21)
            assert(rows[1].atUtcMs==1792412935837,'collector timestamps use Unix milliseconds, not native epoch')
            rows[1].source='tampered'
            assert(f:GetApplicationEvidence()[1].source~='tampered')
            DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+661000
            for _,row in ipairs(f:GetApplicationEvidence()) do
                assert(not row.snapshotVerified and not row.effectiveValue)
            end
            assert(reads==1 and writes==0)
            f:OnEndPlay()
            assert(#f:GetApplicationEvidence()==0 and not _ResiliencePolicyLogic:IsEnabled(flag))
        ''')

    def test_typed_operator_request_preserves_flag_and_string_value_field_boundaries(self):
        self.h.load_class('OperatorCommandLogic', {'ExecuteStructured'})
        self.h.lua.execute('''
            local c=_OperatorCommandLogic
            c.ExecuteAuthorizedTokens=function(_,user,tokens)
                assert(user=='operator' and tokens[1]=='flag' and tokens[2]==flag and tokens[3]=='false')
                return {ok=true}
            end
            assert(c:ExecuteStructured('operator',{actionId='flag',fields={flagId=flag,value='false'}}).ok)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
