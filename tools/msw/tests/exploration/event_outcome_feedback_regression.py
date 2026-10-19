"""Event result good/bad feedback: classifier rules, cue lifecycle and the red-edge damage flash."""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

h = create_harness()
h.load_class('EventOutcomeFeedbackPresenterLogic')
h.load_class('LowHealthVignettePresenterLogic')

# The real life-spring rest choice: its weighted FAILURE branch is the ops the server appends on a bad roll.
with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/EventEffectData.csv').open(encoding='utf-8-sig', newline='') as f:
    spring = [r for r in csv.DictReader(f) if r['choiceId'] == 'evt_life_spring__rest']
weighted = next(r for r in spring if r['op'] == 'WEIGHTED_REWARD')
failure_ops = [r['op'] for r in spring if r['parentSeq'] == weighted['seq'] and r['weight'] == '30'] + ['WEIGHTED_REWARD']
success_ops = [r['op'] for r in spring if r['parentSeq'] == weighted['seq'] and r['weight'] == '70'] + ['WEIGHTED_REWARD']
assert 'PARTY_MAX_HP_DAMAGE_RATE' in failure_ops and 'TIMED_COMBAT_STATUS' in failure_ops, failure_ops
assert success_ops == ['PARTY_FULL_RECOVERY', 'WEIGHTED_REWARD'], success_ops
h.lua.globals().springFailureOps = h.lua.table_from(failure_ops)
h.lua.globals().springSuccessOps = h.lua.table_from(success_ops)

h.lua.execute('''
Environment = { IsPublishedPlay = function() return false end }
function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
function Vector2(x,y) return {x=x,y=y} end
function Vector3(x,y,z) return {x=x,y=y,z=z} end
function DataRef(v) return {DataId=v} end
local function entity(y) return {Enable=false, EnabledInHierarchy=true,
  UITransformComponent={anchoredPosition={x=0,y=y or 0}, UIScale={x=1,y=1,z=1}, UIRotation={x=0,y=0,z=0}}} end
local function sprite(y) return {Entity=entity(y), Color={r=1,g=1,b=1,a=0}} end
plays = {}
local function particle() local p = {Entity=entity(), stops=0, plays=0}
  p.Stop = function(self) self.stops = self.stops + 1 end
  p.Play = function(self) self.plays = self.plays + 1 end
  return p end
flashes = {}; cues = {}; reduced = false
_LowHealthVignettePresenterLogic_real = _LowHealthVignettePresenterLogic
_AudioCueLogic = {Play=function(_, key) table.insert(cues, key) return true end}
_ClientDisplaySettingsLogic = {IsReducedMotion=function() return reduced end}
_UIMotionRunnerSupportLogic = {Ease=function(_, kind, p) return p end}
catalog = {}
_PresentationAssetCatalogLogic = {GetRuid=function(_, key) return catalog[key] or "" end}
local p = _EventOutcomeFeedbackPresenterLogic
p.EventRoot = entity(); p.EventRoot.Enable = true
p.FxRoot = entity()
p.HolyGlow, p.HolyRays, p.GoldGlow, p.GoldStar, p.SkullHaze = sprite(), sprite(), sprite(), sprite(), sprite()
p.Skull = sprite(20)
p.HolyParticle, p.GoldParticle = particle(), particle()

local function kinds(resolution, rows)
  return p:Classify(resolution and {eventId="evt", resolution=resolution} or {eventId="evt"},
    rows and {rows=rows} or nil).kinds
end
-- Life spring: the 70% recovery is a blessing; the 30% branch is damage plus a curse.
assert(kinds({success=true, summaryCode="EVENT_SUCCESS", appliedOps=springSuccessOps, fullRecovery=true}) == "HOLY")
assert(kinds({success=false, summaryCode="EVENT_FAILURE", appliedOps=springFailureOps}) == "SKULL,DAMAGE")
-- Gold needs a delivered item: ROLL_EQUIPMENT_DROP alone (a missed roll) shows nothing.
assert(kinds({success=true, appliedOps={"ROLL_EQUIPMENT_DROP"}}, {{kind="EQUIPMENT", quantity=1}}) == "GOLD")
assert(kinds({success=true, appliedOps={"ROLL_EQUIPMENT_DROP"}}, {}) == "")
assert(kinds({success=true, appliedOps={"RUN_MODIFIER", "DROP_SKILL_STONE"}}, {{kind="SKILL_STONE", quantity=1}}) == "HOLY,GOLD")
assert(kinds({success=true, appliedOps={"EMPOWER_BOSS"}, grantedItemId="boss_horn"}, {{kind="GATHERING_MATERIAL", quantity=1}}) == "GOLD")
-- Plain resource gains on a success read as good; a success with nothing gained is neutral.
assert(kinds({success=true, appliedOps={"RESOURCE_RANGE"}}, {{kind="RESOURCE_ITEM", quantity=3}}) == "HOLY")
assert(kinds({success=true, appliedOps={"TRIGGER_EARTHQUAKE"}}) == "")
-- Pass / "no" and a missing resolution show nothing; choice costs alone never curse.
assert(kinds({success=true, passed=true, summaryCode="EVENT_PASSED"}) == "")
assert(kinds(nil) == "")
assert(kinds({success=false, summaryCode="EVENT_FAILURE", appliedOps={"SUPPLY_FLAT", "CONSUME_ACTION"}}) == "")
assert(kinds({success=false, majorFail=true, appliedOps={"PARTY_MAX_HP_DAMAGE_RATE", "ROLL_INJURY"}}) == "SKULL,DAMAGE")
assert(kinds({success=false, appliedOps={"TARGET_MAX_HP_DAMAGE_RATE"}}) == "DAMAGE")
-- A success-branch buff status is a blessing, not a curse.
assert(kinds({success=true, appliedOps={"TIMED_COMBAT_STATUS"}}) == "HOLY")

-- Damage + curse: the red edge flashes once and only the skull pieces come up.
_LowHealthVignettePresenterLogic = {Flash=function(_, peak) table.insert(flashes, peak) end}
catalog["UI.EVENT_FEEDBACK.SKULL"] = "skullruid"
assert(p:Play({eventId="evt_life_spring", resolution={success=false, appliedOps=springFailureOps}}, nil) == "SKULL,DAMAGE")
assert(#flashes == 1 and flashes[1] == p.DamageFlashAlpha)
assert(cues[1] == "COMBAT_ALLY_HIT" and cues[2] == "DEBUFF_APPLY")
assert(p.Skull.ImageRUID.DataId == "skullruid" and p.TexturesBound)
assert(p.FxRoot.Enable and p.Skull.Entity.Enable and p.SkullHaze.Entity.Enable)
assert(not p.HolyGlow.Entity.Enable and not p.GoldStar.Entity.Enable)
assert(p.HolyParticle.plays == 0 and p.GoldParticle.plays == 0)
p:OnUpdate(0.5)
assert(p.Skull.Color.a > 0.9 and p.Skull.Entity.UITransformComponent.anchoredPosition.y > 20)
p:OnUpdate(p.SkullSeconds)
assert(p.Active == nil and not p.FxRoot.Enable and not p.Skull.Entity.Enable)
assert(p.Skull.Color.a == 0 and p.Skull.Entity.UITransformComponent.anchoredPosition.y == 20)
assert(p.Skull.Entity.UITransformComponent.UIScale.x == 1)

-- Holy + gold together; closing the event window parks the cue at once.
assert(p:Play({eventId="evt", resolution={success=true, appliedOps={"PARTY_HEAL_MAX_HP_RATE"}}},
  {rows={{kind="EQUIPMENT", quantity=1}}}) == "HOLY,GOLD")
assert(p.HolyRays.Entity.Enable and p.GoldStar.Entity.Enable and not p.Skull.Entity.Enable)
assert(p.HolyParticle.plays == 1 and p.GoldParticle.plays == 1 and #flashes == 1)
p:OnUpdate(0.2)
assert(p.HolyGlow.Color.a > 0 and p.GoldGlow.Color.a > 0)
p.EventRoot.EnabledInHierarchy = false
p:OnUpdate(0.01)
assert(p.Active == nil and not p.HolyRays.Entity.Enable and p.HolyParticle.Entity.Enable == false)
p.EventRoot.EnabledInHierarchy = true

-- Reduced motion keeps a short static tint: no rays, no particles, no scaling.
reduced = true
assert(p:Play({eventId="evt", resolution={success=true, fullRecovery=true, appliedOps={}}}, nil) == "HOLY")
assert(p.HolyGlow.Entity.Enable and not p.HolyRays.Entity.Enable and p.HolyParticle.plays == 1)
assert(p.Active.duration <= p.ReducedSeconds)
p:OnUpdate(0.1)
assert(p.HolyGlow.Color.a > 0 and p.HolyRays.Entity.UITransformComponent.UIScale.x == 1)
p:OnUpdate(p.ReducedSeconds)
assert(p.Active == nil)
reduced = false

-- A pass plays nothing and leaves the overlay parked.
local before = #cues
assert(p:Play({eventId="evt", choice="PASS", resolution={success=true, passed=true, summaryCode="EVENT_PASSED"}}, nil) == "")
assert(#cues == before and p.Active == nil and not p.FxRoot.Enable and #flashes == 1)

-- Red edge flash: rises fast, falls back, then returns to the tier alpha without breaking the tiers.
_LowHealthVignettePresenterLogic = _LowHealthVignettePresenterLogic_real
local rules = {LOW_HP_VIGNETTE_WARN_BP=5000, LOW_HP_VIGNETTE_CRITICAL_BP=3000, LOW_HP_VIGNETTE_WARN_ALPHA=0.32,
  LOW_HP_VIGNETTE_CRITICAL_ALPHA=0.6, LOW_HP_VIGNETTE_PULSE_ALPHA=0.14, LOW_HP_VIGNETTE_PULSE_SECONDS=1.6,
  LOW_HP_VIGNETTE_FADE_SECONDS=1.2, LOW_HP_VIGNETTE_COLOR_R=0.72, LOW_HP_VIGNETTE_COLOR_G=0.02, LOW_HP_VIGNETTE_COLOR_B=0.03}
_UIPresentationRuleCatalogLogic = {GetNumber=function(_, k) return rules[k] end,
  GetInteger=function(_, k) return math.floor(rules[k]) end}
_UILogic = {SetSiblingIndex=function() end}
local v = _LowHealthVignettePresenterLogic
local hud = {EnabledInHierarchy=true, UITransformComponent={RectSize={x=2200,y=1000}}}
v.Vignette = {Entity={Enable=false, Parent=hud, UITransformComponent={}}, Color={r=1,g=1,b=1,a=0}}
-- Mobile groups are inset to the safe area; every reveal re-covers the physical screen.
local covers = {}
_UIViewportLayoutLogic = {ViewportKey="2400:1080", ViewportRevision=0,
  CoverScreen=function(_, target, bleed) table.insert(covers, {target=target, bleed=bleed}) end}
v:Clear("TEST")
v:Flash(0)
assert(v.FlashClock == -1)
v:Flash(0.85)
v:OnUpdate(0.03)
assert(math.abs(v.AppliedAlpha - 0.425) < 1e-6 and v.Vignette.Entity.Enable)
v:OnUpdate(0.03)
assert(math.abs(v.AppliedAlpha - 0.85) < 1e-6)
v:OnUpdate(0.3)
assert(math.abs(v.AppliedAlpha - 0.85 * 0.25) < 1e-6)
v:OnUpdate(0.4)
assert(v.FlashClock == -1 and v.AppliedAlpha == 0 and not v.Vignette.Entity.Enable)
assert(#covers == 1 and covers[1].target == v.Vignette.Entity and covers[1].bleed == v.CoverBleed,
  'one flash covers the screen once, not every frame')
-- On a warned party the flash composes with max() and the eased tier alpha survives it.
v:ReportMemberHp(1, 4000)
assert(v.Tier == "WARN" and v.TargetAlpha == 0.32)
for _ = 1, 40 do v:OnUpdate(0.05) end
assert(math.abs(v.AppliedAlpha - 0.32) < 1e-6)
v:Flash(0.85)
v:OnUpdate(0.06)
assert(math.abs(v.AppliedAlpha - 0.85) < 1e-6)
v:OnUpdate(1.0)
assert(v.FlashClock == -1 and math.abs(v.AppliedAlpha - 0.32) < 1e-6 and v.Vignette.Entity.Enable)
assert(#covers == 2, 'the second reveal re-covers; staying visible does not')
_UIViewportLayoutLogic.ViewportRevision = 1
v:Flash(0.5)
v:OnUpdate(0.03)
assert(#covers == 3, 'a committed viewport change (rotation, fold, window) re-covers a visible overlay')
v:Flash(0.5)
v:Clear("LEFT")
assert(v.FlashClock == -1 and v.FlashPeakAlpha == 0 and v.AppliedAlpha == 0)
''')

# Asset catalog and overlay wiring stay in step with the presenter.
with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv').open(encoding='utf-8-sig', newline='') as f:
    assets = {r['assetKey']: r for r in csv.DictReader(f)}
for key in ('HOLY_GLOW', 'HOLY_RAYS', 'GOLD_GLOW', 'GOLD_STAR', 'SKULL_HAZE', 'SKULL'):
    row = assets['UI.EVENT_FEEDBACK.' + key]
    assert row['resourceType'] == 'sprite' and row['rendererUsage'] == 'IMAGE_RUID' and len(row['ruid']) == 32, row
source = (ROOT / 'RootDesk/MyDesk/Exploration/UI/ManualExplorationEventPresentationSupportLogic.mlua').read_text(encoding='utf-8')
tail = source.split('method void SupportShowEventResultPresentation', 1)[1].split('method boolean SupportDismissEventResult', 1)[0]
assert '_EventOutcomeFeedbackPresenterLogic:Play(eventResult, pendingRewardSummary)' in tail
print('PASS: event feedback classifier 14 cases, cue start/finish/close/reduced-motion/pass, vignette flash decay + tier composition')
