'use strict';
const {ruid: SOLID_RUID} = require('../../../../Assets/UI/SolidRectangle/manifest.json');
const S = 'MOD.Core.SpriteGUIRendererComponent';
const U = 'MOD.Core.UITransformComponent';
const known = new Set([SOLID_RUID, 'c26a3cc43a2347979a54ad4d35292271',
  '2860136c06ab075439721c027de365af', 'd7982a45762a4fb2b74cdbecf65dff17',
  '7b617f65408d4e3a8879892b8499c684', 'f0911af597259044aa624a11332c0595',
  'be1c64218e8549498fd2bb5fd44a37e4', '4c276fb0f112432cb5a42f36f1be2d17',
  '9bb8e4d004fb46bb9c1b528b3c1ebf9f', '07a2c0f92d3041a5be77eeec75975bdb']);
// Tapered de-blue-divider: flattened only on tab/selection indicators; tooltip/panel dividers keep the art.
const TAPERED_DIVIDER = '6a379e281f664c8992b6cac142b2e798';

function stripRole(b, path) {
  if (/^\/ui\/(?:Reference|IllustratedLoading)/.test(path)) return null;
  const s = b.getComponent(path, S), u = b.getComponent(path, U);
  const ruid = s?.ImageRUID?.DataId;
  if (ruid === TAPERED_DIVIDER && !/\/(?:Selected|Active)$/.test(path)) return null;
  if (!s || s.Enable === false || !(known.has(ruid) || ruid === TAPERED_DIVIDER) || !u ||
      b.hasComponent(path, 'MOD.Core.ButtonComponent')) return null;
  // Preserve radial cooldown images and invisible hit areas.
  if (s.Type === 3 && s.FillMethod >= 2) return null;
  if (s.Color?.a === 0) return null;
  const {x: w, y: h} = u.RectSize;
  if (!(h > 0)) return null;
  const leaf = path.slice(path.lastIndexOf('/') + 1);
  if (/^(?:Theme)?Divider$|^deco_line$/.test(leaf) && h <= 18 && w >= h * 3) return 'divider';
  if (/^(Selected|Accent|Underline|Active)$/.test(leaf) && h <= 18 && w >= h * 5) return 'indicator';
  if (/\/Radar\/(?:Grid|Spoke|Axis)/.test(path) && h <= 2 && w >= h * 3) return 'grid';
  if (/\/MiningPanel\/Gauge(?:\/Inset)?$/.test(path)) return 'bar';
  if (/\/SupplyChip\/Track(?:\/Fill)?$/.test(path)) return 'bar';
  if (h > 36) return null;
  if (/Bar(?:Bg|Fill)?$|Track$|Gauge$/.test(leaf) && w >= h * 3) return 'bar';
  if (/Fill$/.test(leaf)) {
    // Empty fills start at width 0/1; their parent retains the full track size.
    const parent = path.slice(0, path.lastIndexOf('/'));
    const pu = b.getComponent(parent, U);
    if (pu && /(?:Bar(?:Bg)?|Track|Gauge|Probability[0-5])$/.test(parent) && pu.RectSize.x >= h * 3) return 'bar';
  }
  return null;
}

function applySolidStripPolicy(b) {
  const changed = [];
  for (const e of b.listEntities()) {
    const kind = stripRole(b, e.path);
    if (!kind) continue;
    const s = b.getComponent(e.path, S), oldRuid = s.ImageRUID.DataId;
    const updates = {ImageRUID: {DataId: SOLID_RUID}, PreserveSprite: 0,
      Outline: false, DropShadow: false};
    // A borderless opaque texture is also safe for existing native horizontal Filled bars.
    // Keep their Type, FillAmount, color, pivot and runtime width contract.
    if (oldRuid === 'be1c64218e8549498fd2bb5fd44a37e4') {
      const c = s.Color;
      updates.Color = {...c, r: c.r * 178/255, g: c.g * 203/255, b: c.b * 231/255};
    }
    if (oldRuid === '4c276fb0f112432cb5a42f36f1be2d17') {
      const c = s.Color;
      updates.Color = {...c, r: c.r * 247/255, g: c.g * 201/255, b: c.b * 75/255};
    }
    if (oldRuid === TAPERED_DIVIDER) {
      // Alpha-weighted average of the divider art (pale fill + navy rim).
      const c = s.Color;
      updates.Color = {...c, r: c.r * 151/255, g: c.g * 184/255, b: c.b * 225/255};
    }
    if (oldRuid === '07a2c0f92d3041a5be77eeec75975bdb') {
      updates.Color = {r: 184/255, g: 142/255, b: 85/255, a: s.Color.a};
      updates.LocalScale = {x: 1, y: 2/b.getComponent(e.path, U).RectSize.y};
    }
    if (Object.entries(updates).some(([k,v]) => JSON.stringify(s[k]) !== JSON.stringify(v))) {
      b.patchComponent(e.path, S, updates); changed.push(e.path);
    }
  }
  return changed;
}
module.exports = {SOLID_RUID, stripRole, applySolidStripPolicy};
