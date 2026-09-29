"""Stored inquiry notifications walk past the operator list cursor.

Deliver is an in-memory success port. Listing, clocks, and CAS are ports too.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness

h = create_harness()
h.load_class('SupportInquiryPolicyLogic', {'IsTicketKey'})
h.load_class('SupportInquiryStorageLogic', {'GetPolicy', 'List'})
h.load_class('SupportDiscordStorageLogic')
h.lua.execute(r'''
-- Delivery tests isolate copy/localization from storage traversal.
_PresentationCopyCatalogLogic={Text=function(_,key)return key end}
base = 1000000000
now = base
_UtilLogic.ElapsedSeconds = 0
_UtcSchedulePolicyLogic = {NowUtcMs=function() return now end}
store = {}
order = {}
visits = {}
sent = {}
lists = 0
pageIndex = 1
pageCount = 1
pageSize = 40
failPages = 0
maxPending = 0

function ticket(id, state, nextAt)
  return _HttpService:JSONEncode({schemaVersion=1, ticketId=id, profileCode='review', category='BUG',
    body='Controlled review only', createdAtUtcMs=base, expiresAtUtcMs=base+2592000000, noticeVersion=7,
    discord={state=state, attempts=0, nextAttemptAtUtcMs=nextAt or 0}})
end

function rebuild(count, sentPrefix)
  store = {}
  order = {}
  visits = {}
  sent = {}
  lists = 0
  pageIndex = 1
  maxPending = 0
  for i=1,count do
    local id = 'ticket:review:entry' .. string.format('%03d', i)
    table.insert(order, id)
    local state = i <= (sentPrefix or 0) and 'SENT' or 'PENDING'
    store[id] = ticket(id, state, 0)
  end
end

function currentItems()
  local items = {}
  local startAt = (pageIndex - 1) * pageSize
  for i=1,pageSize do
    local index = startAt + i
    if order[index] ~= nil then table.insert(items, {KeyInfo={Key=order[index]}, Value=store[order[index]]}) end
  end
  return items
end

pages = {
  GetCurrentPageDatas=function() return currentItems() end,
  LoadNextPageAndWait=function()
    if failPages > 0 then failPages = failPages - 1; return 7 end
    if pageIndex >= pageCount then return 7 end
    pageIndex = pageIndex + 1
    pages.IsLastPage = pageIndex >= pageCount
    return 0
  end,
  MoveToNextPageAndWait=function() end,
  IsLastPage=true
}
_DataStorageService = {GetGlobalDataStorage=function()
  return {GetPagesAndWait=function(_, tag)
    assert(tag=='inquiry')
    lists = lists + 1
    if failPages > 0 then failPages = failPages - 1; return 1, nil end
    pageIndex = 1
    pages.IsLastPage = pageCount == 1
    return 0, pages
  end}
end}
_SharedStorageLogic = {
  Get=function(_, name, key)
    assert(name=='DE_SUPPORT_INQUIRIES_V1')
    visits[key] = (visits[key] or 0) + 1
    return {ok=true, stale=false, value=store[key] or ''}
  end,
  CompareAndSwap=function(_, name, key, expected, raw)
    assert(name=='DE_SUPPORT_INQUIRIES_V1')
    if store[key] ~= expected then return {ok=false, conflict=true} end
    store[key] = raw
    return {ok=true}
  end
}
worker = _SupportDiscordStorageLogic
worker.Configuration = function() return {enabled=true, webhook='https://discord.com/api/webhooks/1/token'} end
worker.Deliver = function(_, cfg, payload)
  local data = _HttpService:JSONDecode(payload)
  local key = data.embeds[1].fields[1].value
  sent[key] = (sent[key] or 0) + 1
  return {ok=true, messageId='123456789'}
end

function resetWorker()
  worker:OnEndPlay()
  worker._T.pending = {}
  worker._T.discovery = nil
  worker._T.discoverAfter = 0
  worker._T.nextTick = 0
  worker._T.busy = false
end

function runUntil(seconds)
  for elapsed=0,seconds,10 do
    _UtilLogic.ElapsedSeconds = elapsed
    now = base + elapsed * 1000
    worker:OnUpdate(10)
    local pending = worker._T.pending or {}
    if #pending > maxPending then maxPending = #pending end
  end
end

function sentCount()
  local count = 0
  for _, value in pairs(sent) do count = count + 1 end
  return count
end

rebuild(5, 0)
pageCount = 1
pageSize = 5
pages.IsLastPage = true
local ownerState = {}
local listed = _SupportInquiryStorageLogic:List(ownerState, '')
assert(listed.ok and listed.cursor ~= '')
ownerState.supportInboxCursor.expires = now - 1
local expired = _SupportInquiryStorageLogic:List(ownerState, listed.cursor)
assert(expired.ok==false and expired.code=='CURSOR_EXPIRED')

rebuild(40, 0)
pageCount = 1
pageSize = 40
pages.IsLastPage = true
resetWorker()
lists = 0
local listsAt300 = nil
for elapsed=0,900,10 do
  _UtilLogic.ElapsedSeconds = elapsed
  now = base + elapsed * 1000
  worker:OnUpdate(10)
  if elapsed==300 then listsAt300 = lists end
end
assert(listsAt300==1)
assert(sentCount()==40)
assert(sent[order[1]]==1)
assert(sent[order[36]]==1)
assert(sent[order[40]]==1)
assert(_HttpService:JSONDecode(store[order[40]]).discord.state=='SENT')
assert(visits[order[1]]==1)

rebuild(60, 10)
pageCount = 2
pageSize = 30
pages.IsLastPage = false
resetWorker()
runUntil(900)
assert(sentCount()==50)
assert(sent[order[1]]==nil)
assert(sent[order[60]]==1)
assert(_HttpService:JSONDecode(store[order[1]]).discord.state=='SENT')
assert(maxPending<=100)

rebuild(40, 0)
pageCount = 1
pageSize = 40
failPages = 1
resetWorker()
_UtilLogic.ElapsedSeconds = 0
now = base
worker:OnUpdate(10)
assert(sentCount()==0)
assert(_HttpService:JSONDecode(store[order[40]]).discord.state=='PENDING')
failPages = 0
runUntil(900)
assert(sent[order[40]]==1)

rebuild(40, 0)
pageCount = 1
pageSize = 40
resetWorker()
local hinted = false
for elapsed=0,900,10 do
  _UtilLogic.ElapsedSeconds = elapsed
  now = base + elapsed * 1000
  if elapsed==30 and not hinted then
    local id = 'ticket:review:hint001'
    store[id] = ticket(id, 'PENDING', 0)
    worker:Queue(id)
    hinted = true
  end
  worker:OnUpdate(10)
  local pending = worker._T.pending or {}
  if #pending > maxPending then maxPending = #pending end
end
assert(sent['ticket:review:hint001']==1)
assert(sent[order[40]]==1)
assert(maxPending<=100)

rebuild(4, 0)
pageCount = 1
pageSize = 4
resetWorker()
worker.Configuration = function() return {} end
runUntil(50)
assert(sentCount()==0)
assert(_HttpService:JSONDecode(store[order[4]]).discord.state=='PENDING')
worker:OnEndPlay()
worker.Configuration = function() return {enabled=true, webhook='https://discord.com/api/webhooks/1/token'} end
runUntil(200)
assert(sentCount()==4)
assert(_HttpService:JSONDecode(store[order[1]]).body=='Controlled review only')
''')
print('PASS')
