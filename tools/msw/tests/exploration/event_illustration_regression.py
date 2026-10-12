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
    'ApplyIllustration', 'GetContext', 'SupportStartEventPresentation',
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
_LiveAutoExplorationHandoffLogic={HasLiveJob=function() return liveJob end}
-- The result view hands every outcome to the good/bad feedback cue (covered by event_outcome_feedback_regression).
feedback={}
_EventOutcomeFeedbackPresenterLogic={Play=function(_,result,summary) table.insert(feedback,result.eventId) return "" end}
local p=_ManualExplorationEventPresentationSupportLogic
p.EventIllustration={Entity={Enable=false}}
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
for _,id in ipairs(eventIds) do
 p:SupportStartEventPresentation('default',{eventId=id})
 local expected=entries['EVENT.'..id..'.ILLUSTRATION'].ruid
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
''')
print(f'PASS: {len(event_ids)} event choice/result illustrations, catalog parity, altar/missing reset, dungeon window layout')
