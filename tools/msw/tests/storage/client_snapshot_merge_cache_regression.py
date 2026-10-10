"""Execute client snapshot merging/cache lifetime and correlated result methods.

JSON, timer and RPC delivery are host ports. This complements the server/RAM
ephemeral snapshot suite; it does not certify Maker JSON containers or rendering.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class ClientSnapshotMergeCacheTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('UIPresentationBridgeSupportLogic')
        self.h.lua.execute(r'''
            support, bridge = _GameRequestBridgeSupportLogic, _GameRequestBridgeComponent
            presentation = _UIPresentationBridgeSupportLogic
            published = {}
            presentation.Publish = function(_, topic, action, raw)
                table.insert(published, {topic=topic, action=action, raw=raw})
            end
            bridge.CachedStaticContentJson = ''
            bridge.SnapshotCacheValid = false
            bridge._T = {}
            bridge.ResultPort = function(...) return support:ApplyResult(bridge, ...) end
            bridge.MailChangedPort = function() end
            sentLoads = {}
            bridge.LoadPort = function(id) table.insert(sentLoads, id) end
            _TimerService = {ClearTimer=function(_, id) table.insert(clearedTimers,id) end}
            clearedTimers = {}
            _PresentationCopyCatalogLogic = {Text=function() return 'ready' end}
            full = '{"characters":[{"id":"c1"}],"activeRun":{"version":1},' ..
                '"dungeons":[{"id":"d1"}],"skillRules":{"v":1},' ..
                '"growthPolicyRules":{"v":1},"squadRules":{"v":1}}'
            partial = '{"characters":[{"id":"c2"}],"activeRun":{"version":2},' ..
                '"gold":20,"paidRandomPolicy":{"state":"READY","paidAllowed":true}}'
            function seed()
                assert(support:MergeSnapshotStaticContent(bridge,full)==full)
            end
            function decoded(raw) return _HttpService:JSONDecode(raw) end
            function merge(raw) return support:MergeSnapshotStaticContent(bridge,raw) end
            function check(raw, character, dungeon)
                local dto = presentation:DecodeObject(raw,'fixture')
                assert(dto.characters[1].id==character and dto.dungeons[1].id==dungeon)
                assert(dto.skillRules.v==dto.growthPolicyRules.v and dto.skillRules.v==dto.squadRules.v)
                return dto
            end
            local encode, decode = _HttpService.JSONEncode, _HttpService.JSONDecode
            encodes, decodes, staticDecodes = 0, 0, 0
            _HttpService.JSONEncode = function(self, value)
                encodes = encodes+1
                if failEncode then error('fixture encode failed') end
                return encode(self, value)
            end
            _HttpService.JSONDecode = function(self, raw)
                decodes = decodes+1
                if raw==bridge.CachedStaticContentJson then staticDecodes=staticDecodes+1 end
                return decode(self, raw)
            end
            function resetCounts() encodes=0; decodes=0; staticDecodes=0 end
        ''')

    def test_exact_repeat_reduces_two_decodes_one_encode_to_zero(self):
        self.h.lua.execute(r'''
            seed(); resetCounts()
            local first=merge(partial)
            assert(decodes==2 and staticDecodes==1 and encodes==1)
            resetCounts()
            for i=1,20 do assert(merge(partial)==first) end
            assert(decodes==0 and encodes==0 and staticDecodes==0)
            check(first,'c2','d1')
            assert(bridge._T.snapshotStaticMerge.inputJson==partial)
        ''')

    def test_changed_input_reuses_only_static_parse_and_replaces_one_slot(self):
        self.h.lua.execute(r'''
            seed(); merge(partial); resetCounts()
            for i=3,12 do
                local raw=string.gsub(partial,'"version":2','"version":' .. tostring(i))
                assert(decoded(merge(raw)).activeRun.version==i)
                assert(bridge._T.snapshotStaticMerge.inputJson==raw)
            end
            assert(staticDecodes==0 and encodes==10 and decodes==20)
            local state=bridge._T.snapshotStaticMerge
            assert(state.inputJson~=partial and state.snapshot.activeRun.version==12)
            resetCounts(); merge(partial)
            assert(decodes==1 and encodes==1, 'the memo must retain no history')
        ''')

    def test_new_full_catalog_invalidates_both_even_with_identical_partial(self):
        self.h.lua.execute(r'''
            seed(); merge(partial)
            local nextFull=string.gsub(full,'d1','d2')
            nextFull=string.gsub(nextFull,'"v":1','"v":2')
            assert(merge(nextFull)==nextFull)
            assert(bridge._T.snapshotStaticMerge==nil and bridge._T.snapshotStaticParse==nil)
            resetCounts(); local result=merge(partial)
            assert(decodes==2 and staticDecodes==1 and encodes==1)
            assert(check(result,'c2','d2').skillRules.v==2)
        ''')

    def test_external_catalog_replacement_is_keyed_by_exact_bytes(self):
        self.h.lua.execute(r'''
            seed(); merge(partial)
            bridge.CachedStaticContentJson=string.gsub(bridge.CachedStaticContentJson,'d1','d3')
            resetCounts(); local result=merge(partial)
            assert(decodes==2 and staticDecodes==1 and encodes==1)
            check(result,'c2','d3')
            bridge.CachedStaticContentJson=''
            assert(merge(partial)==partial)
            bridge.CachedStaticContentJson='false'
            assert(merge(partial)==partial)
        ''')

    def test_screen_mutations_cannot_modify_memo_static_or_next_consumer(self):
        self.h.lua.execute(r'''
            seed(); local first=merge(partial)
            local consumer=check(first,'c2','d1')
            consumer.dungeons[1].id='consumer'
            consumer.characters[1].id='consumer'
            consumer.skillRules.v=99
            consumer.paidRandomPolicy.paidAllowed=false
            assert(merge(partial)==first)
            local second=check(first,'c2','d1')
            assert(second.skillRules.v==1 and second.paidRandomPolicy.paidAllowed)
            assert(bridge._T.snapshotStaticParse.content.dungeons[1].id=='d1')
            assert(bridge._T.snapshotStaticMerge.snapshot.characters[1].id=='c2')
            presentation:ResetSnapshot()
            check(merge(partial),'c2','d1')
        ''')

    def test_claim_wrapper_preserves_envelope_and_remembers_inner_snapshot(self):
        self.h.lua.execute(r'''
            seed()
            local claim='{"ok":true,"requestId":"claim-1","duplicate":false,' ..
                '"cargo":{"gold":9},"snapshot":' .. partial .. '}'
            local first=merge(claim)
            local result=decoded(first)
            assert(result.ok and not result.duplicate and result.requestId=='claim-1')
            assert(result.cargo.gold==9 and result.characters==nil and result.skillRules==nil)
            assert(result.snapshot.characters[1].id=='c2' and result.snapshot.dungeons[1].id=='d1')
            assert(presentation._T.snapshotObject.snapshot==nil)
            result.snapshot.dungeons[1].id='consumer'
            local repeated=decoded(merge(claim))
            assert(repeated.snapshot.dungeons[1].id=='d1' and repeated.cargo.gold==9)
            local other=string.gsub(claim,'claim%-1','claim-2')
            assert(decoded(merge(other)).requestId=='claim-2')
        ''')

    def test_opaque_payloads_and_full_bundle_keep_original_bytes(self):
        self.h.lua.execute(r'''
            for _,raw in ipairs({' {"mails":[],"requestId":"mail-1"} ',
                '{"snapshot":"opaque"}', '{"snapshot":{"gold":2}}',
                '{"snapshot":{"characters":false,"activeRun":{}}}',
                '{"snapshot":{"characters":[],"activeRun":"opaque"}}', 'false'}) do
                assert(merge(raw)==raw)
            end
            local claim=' {"snapshot":' .. partial .. ',"cargo":[]} '
            assert(merge(claim)==claim, 'missing catalog must keep wrapper bytes')
            seed()
            assert(merge(full)==full)
            local withEmpty=string.gsub(full,'"id":"c1"','"id":"c1","tags":[],"meta":{}')
            assert(merge(withEmpty)==withEmpty, 'full bundles preserve authored array/object bytes')
        ''')

    def test_failed_decode_encode_does_not_install_success_memo(self):
        self.h.lua.execute(r'''
            seed(); merge(partial)
            local old=bridge._T.snapshotStaticMerge
            assert(not pcall(function() merge('{invalid-json') end))
            assert(bridge._T.snapshotStaticMerge==old)
            local changed=string.gsub(partial,'"gold":20','"gold":99')
            failEncode=true
            assert(not pcall(function() merge(changed) end))
            assert(bridge._T.snapshotStaticMerge==old)
            failEncode=false
            assert(decoded(merge(changed)).gold==99)
            bridge.CachedStaticContentJson='{invalid-static'
            assert(not pcall(function() merge(partial) end))
            bridge.CachedStaticContentJson='false'
            assert(merge(partial)==partial)
        ''')

    def test_invalidation_retains_catalog_parse_but_drops_result_memo(self):
        self.h.lua.execute(r'''
            seed(); merge(partial)
            local parsed=bridge._T.snapshotStaticParse
            bridge:InvalidateSnapshotCache('PAID_RANDOM_POLICY_CHANGED')
            assert(not bridge.SnapshotCacheValid and bridge.CachedSnapshotJson=='')
            assert(bridge._T.snapshotStaticMerge==nil and bridge._T.snapshotStaticParse==parsed)
            resetCounts(); local result=merge(partial)
            assert(encodes==1 and decodes==1 and staticDecodes==0)
            local changed=string.gsub(partial,'"paidAllowed":true','"paidAllowed":false')
            assert(not decoded(merge(changed)).paidRandomPolicy.paidAllowed)
            check(result,'c2','d1')
        ''')

    def test_force_fresh_and_response_order_keep_exact_ids_epochs_and_stamps(self):
        self.h.lua.execute(r'''
            seed()
            bridge:RequestLoadThroughPort('old')
            bridge:InvalidateSnapshotCache('POLICY')
            bridge:RequestLoadThroughPort('latest')
            bridge._T.responseDomainStamp='new-stamp'
            support:ApplyResult(bridge,'Load',true,'OK','',partial,2,'latest')
            local cached=bridge.CachedSnapshotJson
            assert(bridge.SnapshotCacheValid and bridge.CachedDomainStamp=='new-stamp')
            bridge._T.responseDomainStamp='old-stamp'
            local older=string.gsub(partial,'"version":2','"version":1')
            support:ApplyResult(bridge,'Load',true,'OK','',older,1,'old')
            assert(bridge.CachedSnapshotJson==cached and bridge.CachedDomainStamp=='new-stamp')
            assert(bridge.LastClientActionId=='old' and bridge.ResultSequence==2)
            local event=decoded(published[2].raw)
            assert(event.clientActionId=='old' and decoded(event.payloadJson).activeRun.version==1)
            bridge:RequestLoadCached('forced',true)
            assert(#sentLoads==3 and sentLoads[3]=='forced', 'CPU memo must never satisfy forceFresh')
            bridge._T.responseDomainStamp='new-stamp'
            support:ApplyResult(bridge,'Load',true,'OK','',partial,2,'forced')
            assert(bridge.CachedSnapshotJson==cached and bridge.LastClientActionId=='forced')
            bridge._T.responseDomainStamp='mutation-stamp'
            support:ApplyResult(bridge,'EquipItem',true,'OK','',partial,2,'mutation')
            assert(not bridge.SnapshotCacheValid and bridge._T.snapshotStaticMerge==nil)
            assert(bridge.LastClientActionId=='mutation' and bridge.ResultSequence==4)
        ''')

    def test_load_failure_and_dispatch_skip_do_not_merge_or_lose_owner(self):
        self.h.lua.execute(r'''
            seed(); merge(partial)
            local memo, catalog=bridge._T.snapshotStaticMerge, bridge.CachedStaticContentJson
            local failed=' {"snapshot":' .. partial .. ',"error":"fixture"} '
            support:ApplyResult(bridge,'Load',false,'STORAGE_DOWN','',failed,0,'failed-load')
            assert(bridge.LastPayloadJson==failed and bridge.LastClientActionId=='failed-load')
            assert(bridge._T.snapshotStaticMerge==memo and bridge.CachedStaticContentJson==catalog)
            support:ApplyResult(bridge,'GetDispatchData',true,'OK','',partial,2,'dispatch')
            assert(bridge.LastPayloadJson==partial and bridge.LastClientActionId=='dispatch')
        ''')

    def test_end_and_begin_release_bridge_owned_cache_and_retry_timers(self):
        self.h.lua.execute(r'''
            seed(); merge(partial)
            bridge._T.loadRetries={read={timerId=3}}
            bridge:OnEndPlay()
            assert(bridge._T.snapshotStaticMerge==nil and bridge._T.snapshotStaticParse==nil)
            assert(clearedTimers[1]==3 and next(bridge._T.loadRetries)==nil)
            merge(partial)
            bridge:OnBeginPlay()
            assert(bridge._T.snapshotStaticMerge==nil and bridge._T.snapshotStaticParse==nil)
            assert(#sentLoads==1 and bridge._T.latestSnapshotLoad~=nil)
        ''')

    def test_bridge_memos_are_separate_for_separate_players(self):
        self.h.lua.execute(r'''
            seed(); local result=merge(partial)
            local other={_T={}, SnapshotCacheValid=false, CachedStaticContentJson=''}
            assert(support:MergeSnapshotStaticContent(other,partial)==partial)
            support:MergeSnapshotStaticContent(other,string.gsub(full,'d1','other'))
            check(support:MergeSnapshotStaticContent(other,partial),'c2','other')
            check(merge(partial),'c2','d1')
            assert(other._T.snapshotStaticParse~=bridge._T.snapshotStaticParse)
            assert(other._T.snapshotStaticMerge~=bridge._T.snapshotStaticMerge)
            assert(bridge._T.snapshotStaticMerge.json==result)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
