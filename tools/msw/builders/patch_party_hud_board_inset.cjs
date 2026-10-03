"use strict";
// Combat party HUD (PartyStatusHudUI) vs the placement board frame (ExpeditionPresentationUI BoardFrame,
// 1800x1040 centred, i.e. 60 in from each screen edge). The HUD cards were 24 in from the screen edge, so the
// portrait strip and the boss card hung over the frame border. They now line up with the board's own
// inspection panels (PartySkills / Boss, 12 inside the frame = 72 from the screen edge). The map rail layout
// (PartyStatusHudUILogic.ApplyExplorationLayout) overrides these values on the exploration map.
// Usage: node tools/msw/builders/patch_party_hud_board_inset.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "PartyStatusHudUI" + ".ui");
const S = "ScreenRoot";
const U = "MOD.Core.UITransformComponent";
const b = UIBuilder.read(FILE);

for (const [p, x, y] of [
  ["PlayerPartyRoot", 72, -24],
  ["RivalPartyRoot", -288, -24],
  ["BossCard", -72, -24],
  ["BossDetail", -72, -200],
]) {
  const scale = b.getComponent(`/ui/PartyStatusHudUI/${S}/${p}`, U).UIScale;
  b.patch(`${S}/${p}`, { pos: [x, y] });
  if (scale) b.patchComponent(`${S}/${p}`, U, { UIScale: scale });
}

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/PartyStatusHudUI" }));
