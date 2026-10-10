"use strict";
const fs = require('node:fs');
const path = require('node:path');
const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const G = 'MOD.Core.UIGroupComponent';
// Kept above the popup/toast pair, bottom to top (see audit_ui_qa.cjs SYSTEM_TOP_OVERLAYS).
const SYSTEM_TOP_OVERLAYS = ['AccountResetOverlayUI', 'MakerSystemOverlayUI'];

function applyOverlayOrder(builders) {
  const overlays = ['PopupGroup', 'ToastGroup'];
  const rows = builders.map(b => {
    const root = b.listEntities()[0];
    return { b, root, group: b.getComponent(root.path, G) };
  });
  for (const name of overlays) if (!rows.some(r => r.root.name === name)) throw Error('Missing overlay: ' + name);
  const ordered = overlays.concat(SYSTEM_TOP_OVERLAYS.filter(name => rows.some(r => r.root.name === name)));
  const base = Math.max(0, ...rows.filter(r => !ordered.includes(r.root.name) && r.group?.GroupType !== 3)
    .flatMap(r => [r.group?.GroupOrder ?? 0, r.b.find(r.root.path).jsonString.displayOrder ?? 0]));
  ordered.forEach((name, index) => {
    const r = rows.find(r => r.root.name === name);
    r.b.patch(r.root.path, { display_order: base + index + 1 });
    r.b.patchComponent(r.root.path, G, { GroupOrder: base + index + 1 });
  });
  return rows.filter(r => ordered.includes(r.root.name));
}

if (require.main === module) {
  const uiDir = path.resolve('ui');
  const builders = fs.readdirSync(uiDir).filter(f => f.endsWith('.ui')).map(f => UIBuilder.read(path.join(uiDir, f)));
  for (const { b, root } of applyOverlayOrder(builders)) b.write(path.join(uiDir, root.name + '.ui'));
}
module.exports = { applyOverlayOrder, SYSTEM_TOP_OVERLAYS };
