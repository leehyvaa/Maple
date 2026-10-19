"""Event choice/result artwork continuity using production presentation methods."""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

h = create_harness()
h.load_class('ManualExplorationEventPresentationSupportLogic', {
    'ApplyIllustration', 'ResetIllustration', 'OnEndPlay', 'GetContext', 'SupportStartEventPresentation',
    'SupportShowEventResultPresentation', 'ApplyEventLayout', 'ApplyEventCopy', 'ApplyChanceChip'})
art = json.loads((ROOT / 'GameCatalog/assets/events/prompts.json').read_text(encoding='utf-8'))
with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv').open(encoding='utf-8-sig', newline='') as f:
    catalog = {r['assetKey']: r for r in csv.DictReader(f)}
with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/EventData.csv').open(encoding='utf-8-sig', newline='') as f:
    event_ids = [r['eventId'] for r in csv.DictReader(f)]
assert len(event_ids) == 26
for row in art:
    assert catalog['EVENT.' + row['id'] + '.ILLUSTRATION']['ruid'] == row['ruid']
h.lua.globals().entries = h.lua.table_from(catalog, recursive=True)
h.lua.globals().eventIds = h.lua.table_from(event_ids)
h.lua.execute('''
function isvalid(value) return value ~= nil end
function DataRef(value) return {DataId=value} end
function Vector2(x,y) return {x=x,y=y} end
function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
local function noop() end
local function button() return {Entity={Enable=true,UITransformComponent={},TextGUIRendererComponent={}}} end
_PresentationAssetCatalogLogic={Get=function(_,key) return entries[key] end}
loads={}
PreloadResultStatus={Success=0,NetworkError=9}
_ResourceService={PreloadAsync=function(_,ids,callback) table.insert(loads,{ruid=ids[1],complete=callback}) end}
function finishLoad(status,index)
 local request=table.remove(loads,index or 1)
 assert(request,'expected an artwork request')
 request.complete({status or PreloadResultStatus.Success})
end
_PresentationCopyCatalogLogic={Text=function(_,key) return key end}
_PresentationEffectPlayerLogic={RestartStaticEffect=noop}
_HiddenBossAltarPresenterLogic={Hide=noop,Show=noop}
_ManualExplorationActivityPresenterLogic={
 BuildEventView=function() return {hasMultipleChoices=true,story='S',checkTag='T',choice1ChanceBp=6500,choice2ChanceBp=-1} end,
 BuildEventResultView=function() return {story='R',checkTag='',choice1ChanceBp=-1,choice2ChanceBp=-1} end, ApplyEventView=noop}
-- Landscape rendering has dedicated entry regression coverage; this fixture owns event artwork/copy.
_ManualExplorationMapPresenterLogic={ApplyActivityLandscape=noop}
intro={}; liveJob=false; replay=false
_FeatureIntroCardLogic={RaiseTrigger=function(_,key) table.insert(intro,'+'..key) end,
 WithdrawTrigger=function(_,key) table.insert(intro,'-'..key) end}
_LiveAutoExplorationHandoffLogic={HasLiveJob=function() return liveJob end, WatchInput=function() end, ShowWatchedChoice=function() end, IsPresentationHeld=function() return false end}
-- The result view hands every outcome to the good/bad feedback cue (covered by event_outcome_feedback_regression).
feedback={}
_EventOutcomeFeedbackPresenterLogic={Play=function(_,result,summary) table.insert(feedback,result.eventId) return "" end}
local p=_ManualExplorationEventPresentationSupportLogic
p.EventIllustration={Entity={Enable=true},ImageRUID=DataRef('authored-default-cart')}
p.EventStageBackplate={Parent={GetChildByName=function() return {} end}}
p.EventStageFrame={} p.EventInfoHeader={} p.EventKicker={}
p.EventCheckTag={} p.EventCheckTagText={} p.EventChance1={} p.EventChance1Text={}
p.EventChance2={} p.EventChance2Text={}
local c={ClearPresentationTimers=noop,SetIsShowingEventResult=noop,
 GetAutoReplayActive=function() return replay end,
 GetRun=function() return nil end,GetSelectedDungeonId=function() return 'DUN_LOW_FOREST' end,
 SetPendingEventRewardSummary=noop,SetActiveActivity=noop,GetMapWindow=function() return {} end,
 ActivityRoot={},EventRoot={},EventEffectEntity={},EventLog={Entity={UITransformComponent={}}},EventTitle={},
 EventContinueButton=button(),EventPassButton=button()}
p.InstalledContexts={default=c}
-- Observe the exact moment the popup opens, including the first authored default image.
local eventVisible=false
c.EventRoot=setmetatable({}, {__index=function(_,key) if key=='Enable' then return eventVisible end end,
 __newindex=function(_,key,value)
  if key=='Enable' then
   if value and p.EventIllustration.Entity.Enable then
    assert(p.IllustrationReady and p.EventIllustration.ImageRUID.DataId==p.IllustrationRuid,'stale art on open')
   end
   eventVisible=value
  end
 end})
for _,id in ipairs(eventIds) do
 p:SupportStartEventPresentation('default',{eventId=id})
 local expected=entries['EVENT.'..id..'.ILLUSTRATION'].ruid
 assert(not p.EventIllustration.Entity.Enable and p.EventIllustration.ImageRUID.DataId=='')
 assert(#loads==1 and loads[1].ruid==expected)
 finishLoad()
 assert(p.EventIllustration.Entity.Enable and p.EventIllustration.ImageRUID.DataId==expected)
 assert(c.EventEffectEntity.Enable==false and c.EventPassButton.Entity.Enable)
 -- Two stacked choices; the odds sit in a chip beside choice 1 and the stat in the corner tag.
 assert(p.EventCheckTag.Enable and p.EventCheckTagText.Text=='T' and c.EventLog.Text=='S')
 assert(p.EventChance1.Enable and p.EventChance1Text.Text=='65%' and not p.EventChance2.Enable)
 assert(c.EventContinueButton.Entity.UITransformComponent.anchoredPosition.y==158)
 assert(c.EventContinueButton.Entity.UITransformComponent.RectSize.x==376)
 assert(p.EventStageFrame.Enable and p.EventKicker.Text=='ui.manual.event.kicker')
 -- The open choice window raises the first-event film; its result withdraws it unread.
 assert(intro[#intro]=='+MANUAL_DUNGEON:NODE_EVENT')
 p:SupportShowEventResultPresentation('default',{eventId=id},nil)
 assert(#loads==0,'same-event result must retain the ready illustration without reloading')
 assert(intro[#intro]=='-MANUAL_DUNGEON:NODE_EVENT')
 assert(p.EventIllustration.Entity.Enable and p.EventIllustration.ImageRUID.DataId==expected)
 assert(c.EventEffectEntity.Enable==false and not c.EventPassButton.Entity.Enable)
 assert(not p.EventCheckTag.Enable and not p.EventChance1.Enable and c.EventLog.Text=='R')
 assert(c.EventContinueButton.Entity.UITransformComponent.anchoredPosition.y==58)
 assert(c.EventContinueButton.Entity.UITransformComponent.RectSize.x==508)
 assert(p.EventKicker.Text=='ui.manual.event.kicker.result')
 assert(feedback[#feedback]==id)
end
assert(#feedback==#eventIds)
-- A replay or a live automatic job is only watched; the hidden altar is not an event choice.
local raised=#intro
replay=true; p:SupportStartEventPresentation('default',{eventId=eventIds[1]})
replay=false; liveJob=true; p:SupportStartEventPresentation('default',{eventId=eventIds[1]})
liveJob=false
p:SupportStartEventPresentation('default',{eventId='evt_altar',isAltar=true})
assert(#intro==raised)
assert(not p.EventIllustration.Entity.Enable)
assert(not p.EventStageFrame.Enable and not p.EventCheckTag.Enable and not p.EventChance1.Enable and not p.EventInfoHeader.Enable)
p:SupportStartEventPresentation('default',{eventId='missing'})
assert(not p.EventIllustration.Entity.Enable and c.EventEffectEntity.Enable)
while #loads>0 do finishLoad() end
assert(not p.EventIllustration.Entity.Enable,'obsolete live/replay download must stay hidden')
-- The second selection wins even when the first download completes last.
p:ApplyIllustration(eventIds[2],false)
p:ApplyIllustration(eventIds[3],false)
finishLoad(PreloadResultStatus.Success,2)
local latest=p.EventIllustration.ImageRUID.DataId
finishLoad()
assert(latest==entries['EVENT.'..eventIds[3]..'.ILLUSTRATION'].ruid)
assert(p.EventIllustration.ImageRUID.DataId==latest and p.EventIllustration.Entity.Enable)
-- A failed download stays blank and can be retried; it never exposes the prior event.
p:ApplyIllustration(eventIds[4],false)
assert(not p.EventIllustration.Entity.Enable and p.EventIllustration.ImageRUID.DataId=='')
finishLoad(PreloadResultStatus.NetworkError)
assert(not p.EventIllustration.Entity.Enable and not p.IllustrationReady)
p:ApplyIllustration(eventIds[4],false);finishLoad()
assert(p.EventIllustration.Entity.Enable)
-- Switching to an altar or ending Play invalidates pending callbacks.
p:ApplyIllustration(eventIds[5],false);p:ApplyIllustration('evt_altar',true);finishLoad()
assert(not p.EventIllustration.Entity.Enable and p.EventIllustration.ImageRUID.DataId=='')
p:ApplyIllustration(eventIds[6],false);p:OnEndPlay();finishLoad()
assert(not p.EventIllustration.Entity.Enable and p.EventIllustration.ImageRUID.DataId=='')
''')
print(f'PASS: {len(event_ids)} event choice/result illustrations, no stale first frame, async ordering/failure/retry/teardown, altar/missing reset, dungeon window layout')
