// Exports the in-dungeon UI skin parts as PNGs and keeps manifest.json in sync.
//   node Assets/UI/DungeonSkin/export.mjs
// Existing `ruid` values in manifest.json are preserved, so re-exporting after a
// palette tweak only needs re-uploading the files whose sha256 changed.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { THEMES, panel, well, track, button, slot, chip, barFill, plate, nodeToken, noiseTile, dataUri } from './parts.mjs';

const here = path.dirname(new URL(import.meta.url).pathname.replace(/^\/(\w:)/, '$1'));
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
export const SKIN_THEMES = ['forest', 'snow', 'ruins', 'lava', 'canyon'];

// Role -> part factory. Border order in the manifest is MSW's left/right/top/bottom.
export function themedParts(t) {
  return {
    PANEL: panel(t), WINDOW: panel(t, { scale: 1.3, window: true }), WELL: well(t),
    BTN_PRIMARY: button(t, 'primary'), BTN_SECONDARY: button(t, 'secondary'), BTN_DANGER: button(t, 'danger'),
    SLOT: slot(t, 'empty'), SLOT_ITEM: slot(t, 'item'), SLOT_SELECTED: slot(t, 'selected'),
    CHIP: chip(t, 'dark'), TRACK: track(t), PLATE: plate(t), NODE_VISITED: nodeToken(t, 'visited'),
    BAR_ACCENT: barFill([t.patina, t.patinaDark, t.patinaDark]),
  };
}
export function genericParts() {
  const t = THEMES.forest;
  return {
    SLOT_LOSS: slot(t, 'loss'), CHIP_GOLD: chip(t, 'gold'), CHIP_RED: chip(t, 'red'), CHIP_GREEN: chip(t, 'green'),
    BAR_HP: barFill(t.hp), BAR_HP_WARN: barFill(['#ffe98a', '#f2b53a', '#b97a12']), BAR_FOOD: barFill(['#ffd98a', '#f0a43a', '#b86a18']),
    NODE_REACHABLE: nodeToken(t, 'reachable'), NODE_UNKNOWN: nodeToken(t, 'unknown'), NODE_BOSS: nodeToken(t, 'boss'),
    TEX_NOISE: { w: 160, h: 160, svg: noiseTile(t), tiled: true },
  };
}

function render(svg, w, h, out) {
  const html = out + '.html';
  fs.writeFileSync(html, `<html><body style="margin:0;background:transparent"><img src="${dataUri(svg)}" style="display:block;width:${w}px;height:${h}px"></body></html>`);
  execFileSync(CHROME, ['--headless=new', '--disable-gpu', '--hide-scrollbars', '--default-background-color=00000000',
    `--window-size=${w},${h}`, `--screenshot=${out.replace(/\\/g, '/')}`, 'file:///' + html.replace(/\\/g, '/')], { stdio: 'pipe' });
  fs.unlinkSync(html);
}

function main() {
  const manifestPath = path.join(here, 'manifest.json');
  const old = fs.existsSync(manifestPath) ? JSON.parse(fs.readFileSync(manifestPath, 'utf8')) : { assets: [] };
  const prev = new Map(old.assets.map((a) => [a.key, a]));
  const assets = [];
  const emit = (folder, theme, role, part) => {
    const w = Math.round(part.w), h = Math.round(part.h);
    const rel = `${folder}/${role.toLowerCase().replace(/_/g, '-')}.png`;
    const abs = path.join(here, rel);
    fs.mkdirSync(path.dirname(abs), { recursive: true });
    render(part.svg, w, h, abs);
    const sha256 = crypto.createHash('sha256').update(fs.readFileSync(abs)).digest('hex');
    const key = theme ? `UI.DUNGEON_SKIN.${theme}.${role}` : `UI.DUNGEON_SKIN.${role}`;
    const [top, right, bottom, left] = part.slice || [0, 0, 0, 0];
    const p = prev.get(key);
    assets.push({ key, theme: theme || 'GENERIC', role, file: rel, size: [w, h],
      border: part.slice ? { left, right, top, bottom } : null, imageType: part.tiled ? 'Tiled' : part.slice ? 'Sliced' : 'Simple',
      sha256, ruid: p && p.sha256 === sha256 ? p.ruid : null, ...(p && p.sha256 !== sha256 && p.ruid ? { previousRuid: p.ruid } : {}) });
  };
  for (const id of SKIN_THEMES) {
    const t = THEMES[id];
    for (const [role, part] of Object.entries(themedParts(t))) emit(id, t.themeId, role, part);
  }
  for (const [role, part] of Object.entries(genericParts())) emit('generic', null, role, part);
  const manifest = {
    theme: 'dungeon-ui-skin', groupCode: 'D3vBO',
    source: 'Assets/UI/DungeonSkin/parts.mjs (vector) rendered by export.mjs',
    note: 'Sliced parts: SpriteGUIRenderer Type=1 with border_* registered on the resource. Display size must be >= left+right and >= top+bottom.',
    assets,
  };
  fs.writeFileSync(manifestPath, JSON.stringify(manifest, null, 2) + '\n');
  console.log(`exported ${assets.length} parts; missing ruid: ${assets.filter((a) => !a.ruid).length}`);
}

if (process.argv[1] && process.argv[1].endsWith('export.mjs')) main();
