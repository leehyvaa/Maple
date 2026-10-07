'use strict';
const {SOLID_RUID} = require('./ui_solid_strip_policy.cjs');
const S = 'MOD.Core.SpriteGUIRendererComponent';
const slider = 'MOD.Core.SliderComponent';
const mint = {r: 87/255, g: 196/255, b: 175/255, a: 1};
const track = {r: 52/255, g: 65/255, b: 80/255, a: 1};
// Light backing for bars that carry dark overlay text (skill mastery exp label sits on the bar).
const lightTrack = {r: 204/255, g: 217/255, b: 235/255, a: 1};
function role(path) {
  // Pixel objective gauges keep disabled sprite companions on the same solid track/fill contract.
  if (/^\/ui\/QuestAchievementUI\/ScreenRoot\/SafeArea\/Window\/ObjectiveList\/ItemTemplate\/Gauge(?:\/Fill)?$/.test(path))
    return path.endsWith('/Fill') ? 'fill' : 'track';
  // Skill mastery exp bars were a stretched thin divider sprite with tapering ends.
  if (/^\/ui\/SkillMasteryUI\/.*\/Row[1-5]\/ExpBarBg(?:\/ExpBarFill)?$/.test(path))
    return path.endsWith('/ExpBarFill') ? 'fill' : 'lightTrack';
  // Pill-shaped track/fill art stretched horizontally; the achievement count and scout rate legend stay separate texts.
  if (/^\/ui\/QuestAchievementUI\/.*\/AchievementSummary\/Bar(?:\/Fill)?$/.test(path))
    return path.endsWith('/Fill') ? 'fill' : 'track';
  if (/^\/ui\/FacilityManagementUI\/.*\/ScoutFocusPanel\/Rates\/Track$/.test(path)) return 'track';
  if (/^\/ui\/ExpeditionDispatchUI\/.*\/SquadAnalysis\/(?:PowerBar|Stat[1-6]\/Bar)(?:\/Fill)?$/.test(path))
    return path.endsWith('/Fill') ? 'fill' : 'track';
  if (/^\/ui\/ExpeditionMaintenanceUI\/.*\/CharacterTab\/AvatarPanel\/LoyaltyBar(?:\/Fill)?$/.test(path))
    return path.endsWith('/Fill') ? 'fill' : 'track';
  if (/^\/ui\/ExpeditionMaintenanceUI\/.*\/GrowthTab\/Probability[0-5]\/Fill$/.test(path)) return 'fill';
  // Combat report metric bars: only the rounded bar-track backing joins the strip; the solid red/purple/green/blue
  // segment fills keep their meaning colours (CombatReportUILogic.SetBarSegment sizes them).
  if (/^\/ui\/CombatReportUI\/.*\/ItemTemplate\/(?:DamageBar|TakenBar|SupportBar)$/.test(path)) return 'track';
  if (/^\/ui\/HeadquartersUI\/SettingsRoot\/.*\/(?:VolumeSlider|BGMVolumeSlider|SFXVolumeSlider)\/Slider$/.test(path)) return 'slider';
  return null;
}
function applyProgressPolicy(b) {
  const changed = [];
  for (const e of b.listEntities()) {
    const kind = role(e.path);
    if (!kind) continue;
    const s = b.getComponent(e.path, S);
    if (!s) continue;
    const updates = {ImageRUID: {DataId: SOLID_RUID}, Type: 1, PreserveSprite: 0, FillAmount: 1,
      LocalPosition: {x: 0, y: 0}, LocalScale: {x: 1, y: 1},
      Color: kind === 'fill' ? mint : kind === 'lightTrack' ? lightTrack : track,
      Outline: false, DropShadow: false, RaycastTarget: kind === 'slider'};
    if (Object.entries(updates).some(([key, value]) => JSON.stringify(s[key]) !== JSON.stringify(value))) {
      b.patchComponent(e.path, S, updates); changed.push(e.path);
    }
    if (kind === 'slider') {
      const c = b.getComponent(e.path, slider);
      const fill = {FillRectImageRUID: {DataId: SOLID_RUID}, FillRectColor: mint};
      if (c && Object.entries(fill).some(([key, value]) => JSON.stringify(c[key]) !== JSON.stringify(value))) {
        b.patchComponent(e.path, slider, fill); changed.push(e.path + ':slider-fill');
      }
    }
  }
  return changed;
}
module.exports = {applyProgressPolicy, role};
