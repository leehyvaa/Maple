"use strict";
// Maintenance gallery: the roster well (and its grid) now ends on the same baseline as the
// member quick-detail panel on the right, with the drag hint inside the well's bottom edge.
// The instructor roster mirrors it against its own detail card. Gallery space (1480x760).
// Usage: node tools/msw/builders/patch_maintenance_gallery_height.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "ExpeditionMaintenanceUI" + ".ui");
const G = "ScreenRoot/Window/Gallery";
const U = "MOD.Core.UITransformComponent";
const b = UIBuilder.read(FILE);

function rect(p) {
  const t = b.getComponent(p, U);
  return { x: t.anchoredPosition.x, y: t.anchoredPosition.y, w: t.RectSize.x, h: t.RectSize.y };
}
function stretchTo(p, top, bottom) {
  const t = rect(p);
  b.patch(p, { pos: [t.x, (top + bottom) / 2], rect_size: [t.w, top - bottom] });
}

// Member roster: well top stays under the filter row; bottom matches Quick's bottom.
const quick = rect(`${G}/Quick`);
const well = rect(`${G}/Well`);
const top = well.y + well.h / 2;
const bottom = quick.y - quick.h / 2;
stretchTo(`${G}/Well`, top, bottom);
stretchTo(`${G}/RosterGrid`, top, bottom + 56);
stretchTo(`${G}/Empty`, top, bottom + 56);
b.patch(`${G}/ScrollHint`, { pos: [well.x, bottom + 30] });

// Instructor roster: same baseline against the instructor detail card.
const detail = rect(`${G}/Instructors/Detail`);
const iBottom = detail.y - detail.h / 2;
const iGrid = rect(`${G}/Instructors/RosterGrid`);
stretchTo(`${G}/Instructors/RosterGrid`, iGrid.y + iGrid.h / 2, iBottom + 56);
stretchTo(`${G}/Instructors/Empty`, iGrid.y + iGrid.h / 2, iBottom + 56);

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ wellTop: top, bottom, instructorBottom: iBottom }));
