const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const INPUT = "ui/SeasonPassUI.ui";
const OUTPUT = "ui/SeasonPassUI.ui";
const OLD_ROOT = "/ui/SeasonPassUI";
const NEW_ROOT = "/ui/SeasonPassUI";

const b = UIBuilder.read(INPUT);
b.group_name = "SeasonPassUI";
b.root_path = NEW_ROOT;

for (const entity of b.entities) {
  const json = b._entityJson(entity);
  const oldPath = json.path || entity.path || "";
  if (oldPath !== OLD_ROOT && !oldPath.startsWith(`${OLD_ROOT}/`)) {
    throw new Error(`Unexpected SeasonPass source path: ${oldPath}`);
  }
  const newPath = NEW_ROOT + oldPath.slice(OLD_ROOT.length);
  entity.path = newPath;
  json.path = newPath;
  json.pathConstraints = b._pathConstraints(newPath);
  if (oldPath === OLD_ROOT) json.name = "SeasonPassUI";
}

b.patchComponent(NEW_ROOT, "MOD.Core.UIGroupComponent", {
  // SeasonPass is controlled by its child ScreenRoot from a global UI logic.
  // Keep the group alive and use the HUD/default layer to avoid auto-popup QA.
  DefaultShow: true,
  GroupType: 1,
});
b.patch("ScreenRoot/Window", { pos: [0, -90] });
b.patch("ScreenRoot/Window/RightPanel/Guide", { pos: [0, 120] });
b.patch("ScreenRoot/Window/CloseButton", { rect_size: [88, 88] });
b.patch("ScreenRoot/Window/CloseButton/Icon", { rect_size: [40, 40] });

// Product-facing naming: the old convenience prototype is presented as one
// coherent SeasonPass screen, while individual benefits stay explicit.
b.patchComponent("ScreenRoot/Window/Title", "MOD.Core.TextGUIRendererComponent", {
  Text: "시즌패스",
});
b.patchComponent("ScreenRoot/Window/LeftPanel/Header", "MOD.Core.TextGUIRendererComponent", {
  Text: "탐험 편의 혜택",
});
b.patchComponent("ScreenRoot/Window/RightPanel/Header", "MOD.Core.TextGUIRendererComponent", {
  Text: "시즌패스 보상",
});
b.patchComponent("ScreenRoot/Window/RefreshButton", "MOD.Core.TextGUIRendererComponent", {
  Text: "새로고침",
});
b.patchComponent("ScreenRoot/Window/LeftPanel/SelectAutoButton", "MOD.Core.TextGUIRendererComponent", {
  Text: "자동 탐험 선택",
});
b.patchComponent("ScreenRoot/Window/RightPanel/Guide", "MOD.Core.TextGUIRendererComponent", {
  Text: "일반 던전 정산: 시즌 XP 100 · 장식 토큰 1개\n월정액·프리미엄 권한은 서버 영수증으로만 반영됩니다.",
});

// Maintain the 88px touch targets with at least 16px between actionable rows.
b.patch("ScreenRoot/Window/RightPanel/CosmeticText", { pos: [0, 8] });
b.patch("ScreenRoot/Window/RightPanel/CosmeticButton", { pos: [0, -88] });
b.patch("ScreenRoot/Window/RightPanel/FreeClaimButton", { pos: [0, -192] });
b.patch("ScreenRoot/Window/RightPanel/PremiumClaimButton", { pos: [0, -296] });

b.write(OUTPUT, { lint: true, strict: true, lint_verbose: true });
console.log(JSON.stringify({ output: OUTPUT, entities: b.listEntities().length }));
