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
    'SupportShowEventResultPresentation'})
art = json.loads((ROOT / 'GameCatalog/assets/events/prompts.json').read_text(encoding='utf-8'))
with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv').open(encoding='utf-8-sig', newline='') as f:
    catalog = {r['assetKey']: r for r in csv.DictReader(f)}
with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/EventData.csv').open(encoding='utf-8-sig', newline='') as f:
    event_ids = [r['eventId'] for r in csv.DictReader(f)]
assert len(event_ids) == 25
for row in art:
    assert catalog['EVENT.' + row['id'] + '.ILLUSTRATION']['ruid'] == row['ruid']
h.lua.globals().entries = h.lua.table_from(catalog, recursive=True)
h.lua.globals().eventIds = h.lua.table_from(event_ids)
h.lua.execute('''
function isvalid(value) return value ~= nil end
function DataRef(value) return {DataId=value} end
function Vector2(x,y) return {x=x,y=y} end
local function noop() end
local function button() return {Entity={Enable=true,UITransformComponent={},TextGUIRendererComponent={}}} end
_PresentationAssetCatalogLogic={Get=function(_,key) return entries[key] end}
_PresentationCopyCatalogLogic={Text=function(_,key) return key end}
_PresentationEffectPlayerLogic={RestartStaticEffect=noop}
_HiddenBossAltarPresenterLogic={Hide=noop,Show=noop}
_ManualExplorationActivityPresenterLogic={
 BuildEventView=function() return {hasMultipleChoices=true} end,
 BuildEventResultView=function() return {} end, ApplyEventView=noop}
local p=_ManualExplorationEventPresentationSupportLogic
p.EventIllustration={Entity={Enable=false}}
local c={ClearPresentationTimers=noop,SetIsShowingEventResult=noop,
 SetPendingEventRewardSummary=noop,SetActiveActivity=noop,GetMapWindow=function() return {} end,
 ActivityRoot={},EventRoot={},EventEffectEntity={},EventLog={Entity={}},EventTitle={},
 EventContinueButton=button(),EventPassButton=button()}
p.InstalledContexts={default=c}
for _,id in ipairs(eventIds) do
 p:SupportStartEventPresentation('default',{eventId=id})
 local expected=entries['EVENT.'..id..'.ILLUSTRATION'].ruid
 assert(p.EventIllustration.Entity.Enable and p.EventIllustration.ImageRUID.DataId==expected)
 assert(c.EventEffectEntity.Enable==false and c.EventPassButton.Entity.Enable)
 p:SupportShowEventResultPresentation('default',{eventId=id},nil)
 assert(p.EventIllustration.Entity.Enable and p.EventIllustration.ImageRUID.DataId==expected)
 assert(c.EventEffectEntity.Enable==false and not c.EventPassButton.Entity.Enable)
end
p:SupportStartEventPresentation('default',{eventId='evt_altar',isAltar=true})
assert(not p.EventIllustration.Entity.Enable)
p:SupportStartEventPresentation('default',{eventId='missing'})
assert(not p.EventIllustration.Entity.Enable and c.EventEffectEntity.Enable)
''')
print('PASS: 25 event choice/result illustrations, catalog parity, altar/missing reset')
