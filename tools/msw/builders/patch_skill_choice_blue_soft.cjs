"use strict";
// Skill learning (SkillChoiceUI SKILL mode): a new-skill card with icon, name and
// kind/grade/slot line (effect only in the icon hover), icon slot cards with the current skill,
// the yes/no pair under the slots, and an old → new icon comparison in the replace confirmation.
// The decision-step loadout icon row and the hidden card description come from
// patch_skill_choice_slot_icon_row.cjs, chained before write so a rerun reproduces them.
// SkillChoiceUI is a shared group: rerun
//   node tools/msw/builders/complete_non_dungeon_blue_sky.cjs --shared-only
// afterwards so HubThemeCatalogLogic carries the new geometry. Bound UUIDs are kept.
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const manifest = JSON.parse(fs.readFileSync(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json"), "utf8"));
const r = Object.fromEntries(manifest.assets.map(a => [a.id, a.ruid]));

const FILE = path.join(root, "ui/SkillChoiceUI.ui");
const B = "ScreenRoot/Window/Body";
const P = "ScreenRoot/SkillConfirmPopup/Panel";
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent";
const navy = { r: 0.12, g: 0.2, b: 0.35, a: 1 }, slate = { r: 0.29, g: 0.35, b: 0.47, a: 1 };
const H = { left: 1, center: 2, right: 4 }, V = { top: 256, middle: 512, bottom: 1024 };

const b = UIBuilder.read(FILE);

function place(p, pos, size, anchor = "middle-center") {
  b.patch(p, { anchor, pivot: [0.5, 0.5], pos, rect_size: size });
}

function style(p, { size, color, bold = false, h = H.center, v = V.middle, overflow = 1, pad, fit = false }) {
  const patch = { Font: "Maple", FontSize: size, FontColor: color, FontStyle: bold ? 1 : 0, HorizontalAlignment: h,
    VerticalAlignment: v, Overflow: overflow, BestFit: fit, MinSize: Math.min(16, size), MaxSize: size, OutlineWidth: 0 };
  if (pad) patch.Padding = pad;
  b.patchComponent(p, T, patch);
}

// Added parts are created once and patched afterwards so localization flags survive reruns.
function sprite(p, id, pos, size, { type = 0, flip = false, enable } = {}) {
  if (b.find(p)) place(p, pos, size);
  else b.sprite(p, { image_ruid: r[id], sprite_type: type, color: "#FFFFFF", pos, rect_size: size, raycast: false });
  b.patchComponent(p, S, { ImageRUID: { DataId: r[id] }, Type: type, RaycastTarget: false, FlipX: flip });
  if (enable != null) b.patch(p, { enable });
}

function label(p, text, pos, size, opts) {
  if (b.find(p)) place(p, pos, size);
  else b.text(p, text, { pos, rect_size: size, size: opts.size });
  style(p, opts);
  b.patchComponent(p, S, { RaycastTarget: false });
}

// New skill card across the top of the body.
const C = `${B}/NewSkillCard`;
sprite(C, "panel-row", [0, 222], [1180, 150], { type: 1 });
sprite(`${C}/Icon`, "icon-skill", [-500, 0], [108, 108]);
label(`${C}/Name`, "", [-60, 36], [700, 44], { size: 30, color: navy, bold: true, h: H.left, fit: true });
label(`${C}/Meta`, "", [-10, -2], [800, 30], { size: 20, color: slate, h: H.left });
label(`${C}/Desc`, "", [-10, -44], [800, 50], { size: 18, color: navy, h: H.left, overflow: 1, fit: true });
place(`${B}/SelectedText`, [440, 270], [300, 30]);
style(`${B}/SelectedText`, { size: 18, color: slate, h: H.right });

// Prompt, slot cards and the decision row.
place(`${B}/GuideText`, [0, 110], [1140, 52]);
style(`${B}/GuideText`, { size: 24, color: { r: 0.94, g: 0.93, b: 0.89, a: 1 }, bold: true, overflow: 2, fit: true });
for (let i = 1; i <= 5; i++) {
  const x = -444 + (i - 1) * 222;
  place(`${B}/Slot${i}Label`, [x, 62], [210, 30]);
  place(`${B}/Slot${i}Button`, [x, -18], [210, 120]);
  style(`${B}/Slot${i}Button`, { size: 20, color: { r: 1, g: 1, b: 1, a: 1 }, v: V.bottom, pad: { left: 10, right: 10, top: 0, bottom: 12 } });
  sprite(`${B}/Slot${i}Button/SkillIcon`, "icon-skill", [0, 20], [58, 58]);
}
// Hover remains available while the parent slot button is disabled in the initial question.
for (const p of [`${C}/Icon`, ...Array.from({length:5}, (_, i) => `${B}/Slot${i+1}Button/SkillIcon`)]) {
  b.patchComponent(p, S, {RaycastTarget:true});
  if (!b.hasComponent(p, "MOD.Core.UITouchReceiveComponent")) b.addComponent(p, "MOD.Core.UITouchReceiveComponent");
  if (p.endsWith("/SkillIcon") && !b.hasComponent(p, "MOD.Core.ButtonComponent"))
    b.addComponent(p, "MOD.Core.ButtonComponent", {Enable:true,Transition:0});
  if (p.endsWith("/SkillIcon")) b.sprite(p + "/TouchArea", { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0],
    rect_size: [88, 88], alpha: 0, color: "#FFFFFF", raycast: true });
}
place(`${B}/GeneralButton`, [-170, -136], [300, 80]);
place(`${B}/InheritedButton`, [170, -136], [300, 80]);
place(`${B}/StatusText`, [0, -200], [1100, 34]);
place(`${B}/RejectButton`, [0, -262], [380, 72]);

// Replace confirmation: outgoing icon → incoming icon above the message.
sprite(`${P}/OldIcon`, "icon-skill", [-150, 120], [92, 92]);
sprite(`${P}/Arrow`, "icon-back", [0, 120], [48, 48], { flip: true });
sprite(`${P}/NewIcon`, "icon-skill", [150, 120], [92, 92]);
place(`${P}/MessageText`, [0, -24], [660, 190]);

// Explicit sibling order: card backdrop first.
b.patch(C, { display_order: 0 });
require("./patch_skill_choice_slot_icon_row.cjs").apply(b);

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/SkillChoiceUI.ui", entities: b.listEntities().length }));
