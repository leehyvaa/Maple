"""Exercise real discovery, cursor and Process with a controlled clock and IO ports.

No external request or product edit. Deliver is a successful response port; all
notification scheduling, SENT filtering, claims and acknowledgements are authored.
"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[6]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

FILES = [
    'RootDesk/MyDesk/Support/Storage/SupportDiscordStorageLogic.mlua',
    'RootDesk/MyDesk/Support/Storage/SupportInquiryStorageLogic.mlua',
    'RootDesk/MyDesk/Support/Domain/SupportInquiryPolicyLogic.mlua',
    'tools/msw/mlua_test_harness.py',
]


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT).decode('utf-8').strip()


def hashes():
    return {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in FILES}


before, head_before = hashes(), git('rev-parse', 'HEAD')
h = create_harness()
h.load_class('SupportInquiryPolicyLogic', {'IsTicketKey'})
h.load_class('SupportInquiryStorageLogic', {'List'})
h.load_class('SupportDiscordStorageLogic')
h.lua.execute('''
base = 1000000000; now = base; order = {}; store = {}; visits = {}; sent = {}; lists = 0
_UtilLogic.ElapsedSeconds = 0
_UtcSchedulePolicyLogic = {NowUtcMs=function() return now end}
for i=1,40 do
  local id = 'ticket:review:entry'..string.format('%03d',i)
  table.insert(order,id)
  store[id] = _HttpService:JSONEncode({schemaVersion=1,ticketId=id,profileCode='review',
    category='BUG',body='Controlled review only',createdAtUtcMs=base,
    expiresAtUtcMs=base+2592000000,noticeVersion=7,
    discord={state='PENDING',attempts=0,nextAttemptAtUtcMs=0}})
end
_DataStorageService = {GetGlobalDataStorage=function()
  return {GetPagesAndWait=function(_,tag)
    assert(tag=='inquiry'); lists=lists+1
    local items={}
    for _,id in ipairs(order) do table.insert(items,{KeyInfo={Key=id},Value=store[id]}) end
    return 0,{IsLastPage=true,GetCurrentPageDatas=function() return items end}
  end}
end}
_SharedStorageLogic = {
  Get=function(_,name,key)
    assert(name=='DE_SUPPORT_INQUIRIES_V1')
    visits[key]=(visits[key] or 0)+1
    return {ok=true,stale=false,value=store[key] or ''}
  end,
  CompareAndSwap=function(_,name,key,expected,raw)
    assert(name=='DE_SUPPORT_INQUIRIES_V1')
    if store[key] ~= expected then return {ok=false,conflict=true} end
    store[key]=raw; return {ok=true}
  end
}
local worker = _SupportDiscordStorageLogic
worker.Configuration=function() return {enabled=true} end
worker.Deliver=function(_,cfg,payload)
  local data=_HttpService:JSONDecode(payload)
  local key=data.embeds[1].fields[1].value
  sent[key]=(sent[key] or 0)+1
  return {ok=true,messageId='123456789'}
end
for seconds=0,900,10 do
  _UtilLogic.ElapsedSeconds=seconds; now=base+seconds*1000
  worker:OnUpdate(10)
end
local seenCount,sentCount=0,0
for _,count in pairs(visits) do seenCount=seenCount+1 end
for _,count in pairs(sent) do sentCount=sentCount+1 end
local tailStates={}
for i=36,40 do tailStates[tostring(i)]=_HttpService:JSONDecode(store[order[i]]).discord.state end
assert(seenCount==35 and sentCount==35)
assert(visits[order[1]]==3 and visits[order[36]]==nil)
assert(tailStates['36']=='PENDING' and tailStates['40']=='PENDING')
result={tickets=40,simulatedFromSeconds=0,simulatedThroughSeconds=900,cadenceSeconds=10,
  uniqueReadTickets=seenCount,uniqueSentTickets=sentCount,
  firstTicketReadCount=visits[order[1]],firstTicketDeliveryCount=sent[order[1]],
  ticket36ReadCount=visits[order[36]] or 0,ticket36DeliveryCount=sent[order[36]] or 0,
  nativeListingCount=lists,tailStates=tailStates,
  allTicketsRetained=true,externalRequests=0}
''')
case = json.loads(h.lua.eval('_HttpService:JSONEncode(result)'))
after, head_after = hashes(), git('rev-parse', 'HEAD')
assert before == after, 'Source changed during probe'
assert head_before == head_after, 'HEAD changed during probe'
output = {'kind':'READ_ONLY_REVIEW_SUPPORT_DISCOVERY_PROBE',
    'completedAt':datetime.now(timezone.utc).isoformat(),
    'headBefore':head_before,'headAfter':head_after,'sourceStable':True,'sourceSha256':before,
    'result':'CURRENT_DEFECT_REPRODUCED_NOT_A_FIX','case':case,
    'boundary':'Actual OnUpdate/Discover/Queue/Process/Payload and inquiry List. Native ordered listing, raw storage CAS, clock, enabled configuration and successful Deliver are explicit ports. Fifteen simulated minutes, not a real-time wait. No network, game DB or product writes.',
    'workingTreeChangedSourceFiles':git('diff','--name-only','HEAD','--',*FILES).splitlines()}
Path(__file__).with_name('support_discovery_result.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(output,ensure_ascii=False,indent=2))
