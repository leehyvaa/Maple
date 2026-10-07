"""Actual impact methods with explicit native-yield and presentation-output ports."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import (
    method_bodies, property_initializers, lower_compound_assignments, lower_continue)
from lupa.lua54 import LuaRuntime


class ImpactGenerationRegression(unittest.TestCase):
    def setUp(self):
        # This boundary needs no broad combat/storage bootstrap or gameplay stubs.
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        source = (ROOT / 'RootDesk/MyDesk/Replay/Presentation/PlacementCombatEffectsPresenterLogic.mlua').read_text(
            encoding='utf-8-sig')
        obj = self.lua.table()
        obj._T = self.lua.table()
        self.lua.globals()._PlacementCombatEffectsPresenterLogic = obj
        for name, value in property_initializers(source):
            obj[name] = self.lua.eval(value)
        methods = {'GetContext', 'DrainImpacts', 'CreateImpactEffect', 'ClearImpactEffects', 'ReleaseImpactEffect'}
        for name, params, body in method_bodies(source):
            if name in methods:
                args = [param.strip().split()[-1] for param in params.split(',') if param.strip()]
                signature = 'self' + (', ' + ', '.join(args) if args else '')
                obj[name] = self.lua.eval('function(' + signature + ')\n'
                    + lower_continue(lower_compound_assignments(body)) + '\nend')
        self.lua.execute('''
            isvalid = function(entity) return entity ~= nil and not entity.destroyed end
            local vector = {}
            Vector2 = function(x, y) return setmetatable({x=x, y=y}, vector) end
            vector.__add = function(a, b) return Vector2(a.x+b.x, a.y+b.y) end
            Vector3 = function(x, y, z) return {x=x, y=y, z=z} end
            Color = {white={r=1, g=1, b=1, a=1}}
            ImageType = {Simple=0}; PreserveSpriteType = {NativeSize=2}
            SpriteAnimClipPlayType = {Loop=1, Onetime=0}; SpriteGUIAnimPlayerEndEvent = {}
            DataRef = function(ruid) if onResource then onResource() end return ruid end
            log = function() end; log_warning = function() end
            Environment = {IsPublishedPlay=function() return true end}
            _CombatReplayDirectorLogic = {Speed=1}
            _UILogic = {SetSiblingIndex=function() end}
            _EntityService = {Destroy=function(_, entity) entity.destroyed=true end}
            _SpawnService = {SpawnByEntity=function(_, template, name, position, parent)
                local entity = {Enable=true, UITransformComponent={}, SpriteGUIRendererComponent={}}
                entity.ConnectEvent = function(_, event, callback) return callback end
                entity.DisconnectEvent = function() end
                if onSpawn then onSpawn() end
                return entity
            end}
            p = _PlacementCombatEffectsPresenterLogic
            generation=1; effects={}; jobs={}; queues={}; applied={}; applying=false; pendingEnd=nil
            target = {entity={UITransformComponent={anchoredPosition=Vector2(10,20),
                RectSize=Vector2(80,100)}}, hp=100}
            p.InstalledContexts = {default={GetGeneration=function() return generation end,
                GetImpactEffects=function() return effects end, GetImpactJobs=function() return jobs end,
                GetImpactQueues=function() return queues end, GetUnits=function() return {t=target} end,
                GetDropTemplate=function() return {} end, Find=function() return {} end,
                SetApplyingImpact=function(value) applying=value end,
                GetPendingEnd=function() return pendingEnd end, SetPendingEnd=function(value) pendingEnd=value end,
                ApplyCue=function(key, cue) table.insert(applied,cue); if onApply then onApply() end end}}
            function oldResult()
                local job = {ready=true, hits={}, visual={hitRuid='hit'}}
                jobs.old=job
                queues.t={{sessionKey='old', cue={type='DAMAGE', amount=10, tick=1}, job=job}}
            end
            function replace()
                p:ClearImpactEffects(); generation=generation+1; effects={}; jobs={}
                queues={next={{sessionKey='new', cue={type='NEW'}}}}
                pendingEnd={sessionKey='new', cue={type='END_NEW'}}
            end
        ''')

    def test_native_spawn_and_resource_replacement_never_apply_old_result(self):
        for native in ('onSpawn', 'onResource'):
            with self.subTest(native=native):
                self.setUp()
                self.lua.execute('oldResult(); ' + native + '=function() '
                    + native + '=nil; replace() end; p:DrainImpacts(false); '
                    + 'assert(#applied==0,"old result reached replacement replay"); '
                    + 'assert(#queues.next==1 and pendingEnd.cue.type=="END_NEW")')

    def test_result_sink_replacement_keeps_new_guard_and_pending_result(self):
        self.lua.execute('''
            oldResult(); jobs.old.visual=nil
            onApply=function() onApply=nil; replace(); applying=true end
            p:DrainImpacts(false)
            assert(#applied==1 and applying==true,'old call cleared replacement guard')
            assert(pendingEnd.cue.type=='END_NEW')
        ''')

    def test_normal_and_failed_result_guards_keep_their_contract(self):
        self.lua.execute('''
            oldResult(); jobs.old.visual=nil; p:DrainImpacts(false)
            assert(#applied==1 and not applying)
            oldResult(); jobs.old.visual=nil; onApply=function() error('EXPECTED_FAIL') end
            local ok, reason=pcall(function() p:DrainImpacts(false) end)
            assert(not ok and tostring(reason):find('EXPECTED_FAIL',1,true) and not applying)
        ''')

    def test_outro_replacement_keeps_new_guard(self):
        self.lua.execute('''
            pendingEnd={sessionKey='old',cue={type='END'}}
            onApply=function() onApply=nil; replace(); applying=true end
            p:DrainImpacts(false)
            assert(#applied==1 and applying==true and pendingEnd.cue.type=='END_NEW')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
