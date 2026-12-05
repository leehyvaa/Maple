"""Authored shape projector/producer/transport with public synthetic account input.

Native DataStorage is poisoned. JSON/clock/HTTP are explicit ports, not Maker or
live account collection. Shared public B2 fixture is never a user-data copy.
"""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.tests.resilience import resilience_reporting_regression as reporting_ports
from storage_shapes import CONTRACT, capture_shape, normalize_shape, shape_hash, export_shapes
from resilience_reporting import validate_document


class StorageShapeCaptureTests(unittest.TestCase):
    def setUp(self):
        reporting_ports.ResilienceProducerTests.setUp(self)
        self.shape = self.h.load_class('ResilienceShapeLogic')
        self.lua.execute('''
            switches={};_ResiliencePolicyLogic.IsEnabled=function(_,key)return switches[key]~=false end
            memo={};shapes={}
        ''')

    def warm(self):
        reporting_ports.ResilienceProducerTests.warm(self)

    def tearDown(self):
        reporting_ports.ResilienceProducerTests.tearDown(self)

    def lua_shape(self, domain, payload, codec='RAW_JSON', bundle='LEGACY_KEY'):
        value = self.lua.table_from(payload, recursive=True) if payload is not None else None
        shaped = self.shape.Capture(self.shape, domain, value, codec, bundle)
        http = self.lua.globals()._HttpService
        return json.loads(http.JSONEncode(http, shaped))

    def test_reviewed_contract_and_actual_public_thirteen_domain_projection_match_python(self):
        self.assertEqual(json.loads(self.shape.ContractJson), CONTRACT)
        path = ROOT / 'tools/msw/fixtures/resilience/synthetic_account_corpus.json'
        payloads = json.loads(path.read_text(encoding='utf-8'))['cases'][0]['expectedLogical']
        self.assertEqual(set(payloads), set(CONTRACT['domains']))
        for domain, data in payloads.items():
            with self.subTest(domain=domain):
                expected = capture_shape(domain, data)
                actual = normalize_shape(self.lua_shape(domain, data))
                self.assertEqual(actual, expected)
                self.assertFalse(actual['incomplete'])
                self.assertEqual(shape_hash(actual), shape_hash(expected))

    def test_values_ids_and_unknown_dynamic_paths_never_reach_shape_or_http(self):
        payload = {'schemaVersion': 4, 'gold': 987654321, 'wallet': {'schemaVersion': 1, 'PRIVATE_ID_SENTINEL': 912345678},
                   'tutorialState': {'schemaVersion': 1, 'stepId': 'SECRET_VALUE_SENTINEL'},
                   'PRIVATE_FIELD_SENTINEL': {'raw': 'SECRET_VALUE_SENTINEL'}}
        safe = self.lua_shape('Resources', payload)
        self.assertTrue(safe['incomplete'])
        self.assertEqual(normalize_shape(safe), capture_shape('Resources', payload))
        self.lua.globals().shapes = self.lua.table_from([safe], recursive=True)
        self.lua.execute('_ResilienceReportLogic:RecordShapes(memo,shapes,{})')
        self.warm();self.report.Flush(self.report)
        raw = self.lua.globals().sent[1]
        validate_document(json.loads(raw))
        for private in ('PRIVATE_ID_SENTINEL', 'PRIVATE_FIELD_SENTINEL', 'SECRET_VALUE_SENTINEL', '987654321', '912345678', 'profileCode'):
            self.assertNotIn(private, raw)

    def test_account_build_dedup_exclusion_and_off_discard_do_not_access_storage(self):
        self.lua.execute('''
            local c=_ResilienceShapeLogic
            shapes={c:Capture('Resources',{schemaVersion=4,gold=123},'RAW_JSON','LEGACY_KEY'),
                c:Capture('Characters',{schemaVersion=2,characters={}},'RAW_JSON','LEGACY_KEY')}
            _ResilienceReportLogic:RecordShapes(memo,shapes,{Characters='PROTECTED'})
            _ResilienceReportLogic:RecordShapes(memo,shapes,{Characters='PROTECTED'})
            assert(#_ResilienceReportLogic._T.shapes==1 and #sent==0)
            switches.RESILIENCE_SHAPE_CAPTURE_ENABLED=false
            _ResilienceReportLogic:Flush()
            assert(#sent==0 and #_ResilienceReportLogic._T.shapes==0)
            switches.RESILIENCE_SHAPE_CAPTURE_ENABLED=true
            _SupportInquiryPolicyLogic.BuildId='next-build'
            _ResilienceReportLogic:RecordShapes(memo,shapes,{})
            assert(#_ResilienceReportLogic._T.shapes==2)
        ''')

    def test_thirteen_input_shapes_use_four_bounded_existing_http_batches(self):
        payloads = json.loads((ROOT / 'tools/msw/fixtures/resilience/synthetic_account_corpus.json').read_text(encoding='utf-8'))['cases'][0]['expectedLogical']
        safe = [self.lua_shape(domain, payload) for domain, payload in sorted(payloads.items())]
        self.lua.globals().shapes = self.lua.table_from(safe, recursive=True)
        self.lua.execute('_ResilienceReportLogic:RecordShapes(memo,shapes,{})')
        self.assertEqual(len(self.report._T.shapes), 13)
        self.assertLessEqual(self.report._T.shapeBytes, 262144)
        self.assertEqual(len(self.lua.globals().sent), 0)
        self.warm()
        for _ in range(4):
            self.report.Flush(self.report)
        documents = [json.loads(raw) for raw in self.lua.globals().sent.values()]
        self.assertEqual(len(documents), 4)
        self.assertEqual(sum(len(d['resilienceShapes']) for d in documents), 13)
        for doc in documents:
            validate_document(doc)
            self.assertLessEqual(len(doc['resilienceShapes']), 4)
            self.assertLessEqual(len(json.dumps(doc, separators=(',', ':')).encode()), 32768)
            self.assertFalse(doc['resilienceEvents'])
        with tempfile.TemporaryDirectory() as folder:
            archive = reporting_ports.Archive(Path(folder) / 'shapes.sqlite')
            for doc in documents:
                archive.ingest(doc)
            exported = export_shapes(archive, 'synthetic-world', 'PUBLISHED', 'synthetic-build')
            self.assertEqual(len(exported), 13)
            self.assertEqual({r['shapeHash'] for r in exported}, {shape_hash(s) for s in safe})

    def test_cold_transport_budget_and_retry_share_existing_queue_without_database_fallback(self):
        self.lua.execute('''
            shapes={_ResilienceShapeLogic:Capture('Resources',{schemaVersion=4},'RAW_JSON','LEGACY_KEY')}
            _ResilienceReportLogic:RecordShapes(memo,shapes,{})
            _ResilienceReportLogic:Flush();assert(#sent==0 and _ResilienceReportLogic._T.pending.attempts==0)
        ''')
        self.warm()
        for _ in range(30):
            self.assertTrue(self.budget.TryAcquire(self.budget, 'REPORTER'))
        self.report.Flush(self.report)
        self.assertEqual(len(self.lua.globals().sent), 0)
        self.lua.execute('_UtilLogic.ElapsedSeconds=61;acknowledgements=false')
        for _ in range(3):
            self.report.Flush(self.report)
            self.lua.execute('_UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+60')
        self.assertEqual(len(self.lua.globals().sent), 3)
        self.assertEqual(len(set(self.lua.globals().sent.values())), 1)
        self.assertIsNone(self.report._T.pending)

    def test_unknown_codec_and_truncation_are_explicit_incomplete_without_scalar_values(self):
        payload = {'schemaVersion': 2, 'characters': [{'level': 17, 'displayName': 'PRIVATE'} for _ in range(200)]}
        actual = self.lua_shape('Characters', payload, 'PRIVATE_CODEC', 'PRIVATE_BUNDLE')
        self.assertTrue(actual['incomplete'])
        self.assertEqual((actual['codec'], actual['bundle']), ('UNKNOWN', 'UNKNOWN'))
        self.assertNotIn('PRIVATE', json.dumps(actual))
        self.assertLessEqual(len(actual['fields']), CONTRACT['maxFields'])
        self.assertLessEqual(len(json.dumps(actual).encode()), CONTRACT['maxShapeBytes'])
        unknown = self.lua_shape('Resources', {'schemaVersion': 99, 'gold': 1})
        self.assertTrue(unknown['incomplete'])
        self.assertEqual(normalize_shape(unknown), capture_shape('Resources', {'schemaVersion': 99, 'gold': 1}))

    def test_queue_memory_bound_and_rejected_private_shape_never_escape(self):
        payload = json.loads((ROOT / 'tools/msw/fixtures/resilience/synthetic_account_corpus.json').read_text(encoding='utf-8'))['cases'][0]['expectedLogical']['Characters']
        shape = self.lua_shape('Characters', payload)
        self.lua.globals().largeShape = self.lua.table_from(shape, recursive=True)
        self.lua.execute('''
            local r=_ResilienceReportLogic
            for i=1,100 do
                largeShape.schemaVersion=i;largeShape.incomplete=true
                r:RecordShapes({}, {largeShape}, {})
            end
            assert(#r._T.shapes<=64 and r._T.shapeBytes<=262144 and r._T.droppedShapes>0 and #sent==0)
            local before=#r._T.shapes
            largeShape.profileCode='PRIVATE_CANARY';r:RecordShapes({}, {largeShape}, {})
            assert(#r._T.shapes==before)
        ''')

    def install_login_stage(self):
        self.h.load_class('PlayerBootstrapWorkflowSupportLogic', {'Begin', 'MigratePayloads', 'StageInputShapes', 'PublishInputShapes', 'ObserveActivation'})
        self.lua.execute('''
            manager={_T={},RequestReady=true,LoadComplete=true,LoadSucceeded=true,Entity={}}
            manager.Entity.PlayerComponent={ProfileCode='PRIVATE_PROFILE'}
            _PersistenceHooksLogic.SaveCoordinatorState=function()return {blockedDomains=blocked or {}}end
            _PersistenceAccountLayoutLogic.Anchor=function(_,key)return key end
            encoded={Resources='{"schemaVersion":4,"gold":198731}',Characters='{"schemaVersion":2,"characters":[]}'}
            decoded=copy(encoded);keys={'Resources','Characters'}
            context={layout={bundles={},physicalConfirmed={}}}
        ''')

    def test_actual_login_stages_input_before_migration_then_excludes_later_isolation(self):
        self.install_login_stage()
        self.lua.execute('''
            local w=_PlayerBootstrapWorkflowSupportLogic
            w:StageInputShapes(manager,context,encoded,decoded,keys)
            assert(#manager._T.bootstrapStagedShapes==2 and #_ResilienceReportLogic._T.shapes==0)
            decoded.Resources='{"schemaVersion":99,"PRIVATE_FIELD":"PRIVATE_VALUE"}'
            blocked={Characters='PHYSICAL_CLOSURE'}
            w:ObserveActivation(manager,keys,0,{changedCount=0})
            assert(manager.RequestReady and manager.LoadComplete and manager.LoadSucceeded)
            assert(#_ResilienceReportLogic._T.shapes==1 and manager._T.bootstrapStagedShapes==nil)
            local recorded=_HttpService:JSONDecode(_ResilienceReportLogic._T.shapes[1])
            assert(recorded.domain=='Resources' and recorded.schemaVersion==4)
            assert(not string.find(_ResilienceReportLogic._T.shapes[1],'PRIVATE',1,true))
        ''')

    def test_capture_failure_and_off_leave_login_success_and_economic_memory_unchanged(self):
        self.install_login_stage()
        self.lua.execute('''
            local w=_PlayerBootstrapWorkflowSupportLogic
            local original=encoded.Resources
            _ResilienceShapeLogic.Capture=function()error('PRIVATE_SOURCE_ERROR')end
            w:StageInputShapes(manager,context,encoded,decoded,keys)
            w:ObserveActivation(manager,keys,0,{changedCount=0})
            assert(manager.RequestReady and manager.LoadComplete and manager.LoadSucceeded and encoded.Resources==original)
            assert(#_ResilienceReportLogic._T.shapes==0 and #sent==0)
            local failed,succeeded=0,0
            for _,counter in pairs(_ResilienceReportLogic._T.counters)do
                if counter.metric=='shape_capture_failed'then failed=failed+counter.value end
                if counter.metric=='login_succeeded'then succeeded=succeeded+counter.value end
                assert(counter.metric~='login_failed')
            end
            assert(failed==2 and succeeded==1)
            switches.RESILIENCE_SHAPE_CAPTURE_ENABLED=false
            w:StageInputShapes(manager,context,encoded,decoded,keys)
            assert(#manager._T.bootstrapStagedShapes==0)
        ''')

    def test_failed_login_never_publishes_staged_shapes_and_known_bundle_label_has_no_key(self):
        self.install_login_stage()
        self.lua.execute('''
            context.layout={bundles={Resources=true},physicalConfirmed={Resources='{"storageCodec":"ACCOUNT_BUNDLE_PACKED_8191_1","PRIVATE_KEY":"PRIVATE_VALUE"}'}}
            local w=_PlayerBootstrapWorkflowSupportLogic
            w:StageInputShapes(manager,context,encoded,decoded,keys)
            local first=manager._T.bootstrapStagedShapes[1]
            assert(first.bundle=='ACCOUNT_BUNDLE_PACKED_8191_1' and first.codec=='RAW_JSON')
            manager.RequestReady=false;w:PublishInputShapes(manager)
            assert(#_ResilienceReportLogic._T.shapes==0 and #sent==0 and not manager.RequestReady)
        ''')

    def test_new_account_absence_requires_exact_authoritative_thirteen_domain_success(self):
        self.install_login_stage()
        self.lua.execute('''
            local w=_PlayerBootstrapWorkflowSupportLogic
            keys={};for key,_ in pairs(_ResilienceShapeLogic:Contract().domains)do table.insert(keys,key)end
            _PersistenceBootstrapWriteBatchLogic={CountPresentPayloads=function(_,data,requested)
                local n=0;for _,key in ipairs(requested)do if data[key]~=nil and data[key]~=''then n=n+1 end end;return n end}
            _PersistenceDomainRegistryLogic.IsolateForLoad=function(_,owner,key)manager._T.loadIsolatedDomains[key]='MISSING';return true end
            _CharacterProgressionRepositoryLogic={GetStarterRoster=function()return {}end}
            _SquadRuleCatalogLogic={GetInteger=function()return 0 end}
            manager.BuildFirstLoginPayloads=function()local out={};for _,key in ipairs(keys)do out[key]='{"schemaVersion":1}'end;return out end
            manager.StageBootstrapWrites=function()end
            context={batch={},originalRoots={}};manager._T.loadIsolatedDomains={}
            local built=w:MigratePayloads(manager,context,{},keys,{},'PRIVATE_PROFILE')
            assert(built.ok and manager._T.bootstrapAccountKind=='NEW' and manager._T.bootstrapShapeAllAbsent)
            w:StageInputShapes(manager,context,built.payloads,built.payloads,keys)
            assert(#manager._T.bootstrapStagedShapes==13)
            for _,shape in ipairs(manager._T.bootstrapStagedShapes)do
                assert(shape.codec=='ABSENT' and shape.schemaVersion==0 and shape.bundle=='LEGACY_KEY')
                assert(#shape.fields==1 and shape.fields[1].valueType=='missing' and not shape.incomplete)
            end
            blocked={Characters='PROTECTED'};w:PublishInputShapes(manager)
            assert(#_ResilienceReportLogic._T.shapes==0 and not manager._T.bootstrapShapeAllAbsent)
            blocked={};built=w:MigratePayloads(manager,context,{},keys,{},'PRIVATE_PROFILE')
            w:StageInputShapes(manager,context,built.payloads,built.payloads,keys);w:PublishInputShapes(manager)
            assert(#_ResilienceReportLogic._T.shapes==13 and not manager._T.bootstrapShapeAllAbsent and #sent==0)
            manager._T.bootstrapShapeAllAbsent=true
            manager.LoadComplete=false;manager.LoadSucceeded=false;manager.LoadAttempt=1
            _ProjectReadinessLogic={EnsureReady=function()return false end};manager.FailLoad=function()end
            assert(not w:Begin(manager))
            assert(not manager._T.bootstrapShapeAllAbsent and manager._T.bootstrapStagedShapes==nil)
        ''')

    def test_existing_partial_legacy_owner_and_isolated_inputs_never_become_new_absence_shapes(self):
        self.install_login_stage()
        self.lua.execute('''
            local w=_PlayerBootstrapWorkflowSupportLogic
            _PersistenceBootstrapWriteBatchLogic={CountPresentPayloads=function(_,data,requested)
                local n=0;for _,key in ipairs(requested)do if data[key]~=nil and data[key]~=''then n=n+1 end end;return n end}
            _PersistenceDomainRegistryLogic.IsolateForLoad=function(_,owner,key)manager._T.loadIsolatedDomains[key]='MISSING';return true end
            manager.BuildFirstLoginPayloads=function()error('MUST_NOT_CREATE_NEW')end
            for _,input in ipairs({{raw={Resources=encoded.Resources},roots={}}, {raw={},roots={'legacy-owner'}}, {raw={},roots={},isolated=true}})do
                manager._T.bootstrapShapeAllAbsent=true
                manager._T.loadIsolatedDomains=input.isolated and {PlayerCore='INVALID'} or {}
                context={batch={},originalRoots=input.roots}
                local result=w:MigratePayloads(manager,context,input.raw,keys,{},'PRIVATE_PROFILE')
                assert(result.ok and manager._T.bootstrapAccountKind=='RETURNING' and not manager._T.bootstrapShapeAllAbsent)
                w:StageInputShapes(manager,context,input.raw,input.raw,keys)
                for _,shape in ipairs(manager._T.bootstrapStagedShapes)do assert(shape.codec~='ABSENT')end
            end
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
