const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const manifest = JSON.parse(fs.readFileSync(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json"), "utf8"));
const ruids = Object.fromEntries(manifest.assets.map((asset) => [asset.id, asset.ruid]));
const sprite = "MOD.Core.SpriteGUIRendererComponent";
const text = "MOD.Core.TextGUIRendererComponent";

const facility = UIBuilder.read(path.join(root, "ui/FacilityManagementUI.ui"));
const chip = "ScreenRoot/Window/FacilityPointChip";
facility.panel(chip, {
  anchor: "top-right",
  pos: [-16, -16],
  rect_size: [320, 72],
  sprite_type: 1,
  color: "#1E3348",
  alpha: 0.94,
});
facility.sprite(chip + "/ThemeIcon", {
  image_ruid: ruids["home-ref-icon-facility"],
  sprite_type: 0,
  color: "#FFFFFF",
  pos: [-118, 0],
  rect_size: [48, 48],
  raycast: false,
});
facility.patchComponent(chip + "/ThemeIcon", sprite, { PreserveSprite: 1 });
facility.text(chip + "/Label", "시설 포인트", {
  anchor: "middle-center",
  pos: [-28, 0],
  rect_size: [130, 48],
  size: 22,
  alignment: 4,
  bestfit: true,
  min_size: 14,
  max_size: 22,
  color: "#E8F1FA",
});
facility.text(chip + "/ValueText", "0", {
  anchor: "middle-center",
  pos: [92, 0],
  rect_size: [110, 48],
  size: 28,
  alignment: 4,
  bestfit: true,
  min_size: 16,
  max_size: 28,
  color: "#FFFFFF",
});
facility.write(path.join(root, "ui/FacilityManagementUI.ui"), { lint_verbose: true });

const skill = UIBuilder.read(path.join(root, "ui/SkillChoiceUI.ui"));
if (skill.find("ScreenRoot/Window/Retirement/Reward")) skill.remove("ScreenRoot/Window/Retirement/Reward");
skill.patch("ScreenRoot/Window/Retirement/Confirm", { pos: [0, -319], rect_size: [640, 88] });
skill.write(path.join(root, "ui/SkillChoiceUI.ui"), { lint_verbose: true });

const maintenance = UIBuilder.read(path.join(root, "ui/ExpeditionMaintenanceUI.ui"));
if (maintenance.find("ScreenRoot/Window/Gallery/Filter3")) maintenance.remove("ScreenRoot/Window/Gallery/Filter3");
const record = "ScreenRoot/Window/Gallery/Instructors/Detail/Record";
maintenance.button(record, "공적 기록", {
  pos: [0, 300],
  rect_size: [280, 88],
  font_size: 24,
  bg_color: "#2E456C",
  color: "#FFFFFF",
  sprite_type: 1,
});
maintenance.patchComponent(record, text, { BestFit: true, MinSize: 16, MaxSize: 24 });
maintenance.write(path.join(root, "ui/ExpeditionMaintenanceUI.ui"), { lint_verbose: true });
