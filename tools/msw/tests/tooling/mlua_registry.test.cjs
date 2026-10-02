'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {readRegistry}=require('../../lib/mlua_registry.cjs');
function registry(body) {
  return readRegistry(`@Logic\nscript Example extends Logic\nmethod table GetHandlers()\n${body}\nend\nend`,'GetHandlers',['handlers','self._T.Handlers']);
}
test('registry fields accept quoted keys, method references and callback parameter changes',()=>{
  const keys=registry(`local handlers={
    ["ONE"]=self.ApplyOne,
    TWO=function(different,names) if different then local inner={FAKE=true} end end,
    THREE={Before=function(event) for i=1,2 do if i>0 then log("end, FAKE=function()") end end end}
  }
  self._T.Handlers=handlers
  return handlers`);
  assert.deepEqual([...keys],['ONE','TWO','THREE']);
});
test('registry parser accepts literal field additions and excludes comments and other methods',()=>{
  const keys=registry(`-- WRONG=function(ctx,target,op) end
    local handlers={ONE=self.One}; handlers["TWO"]=self.Two
    handlers.THREE=self.Three
    local selected=handlers[requested]
    return handlers`);
  assert.deepEqual([...keys],['ONE','TWO','THREE']);
});
test('registry parser rejects duplicate and unverifiable computed keys',()=>{
  assert.throws(()=>registry('local handlers={ONE=self.One, ["ONE"]=self.Other}'),/Duplicate/);
  assert.throws(()=>registry('local handlers={}; handlers[generated]=self.One'),/Dynamic registry/);
  assert.throws(()=>registry('local handlers={[generated]=self.One}'),/literal names/);
});
