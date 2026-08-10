"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { UIBuilder } = require("../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const root = path.resolve(__dirname, "..", "..");
const failures = [];
const counts = {};

function load(name) {
  const builder = UIBuilder.read(path.join(root, "ui", name));
  counts[name] = builder.listEntities().length;
  return builder;
}

function requireEntity(builder, uiPath) {
  if (!builder.find(uiPath)) failures.push(`ENTITY_MISSING:${uiPath}`);
}

function requireComponent(builder, uiPath, component) {
  if (!builder.getComponent(uiPath, component)) failures.push(`COMPONENT_MISSING:${uiPath}:${component}`);
}

function forbidPattern(builder, pattern, label) {
  const hits = builder.listEntities().map((entity) => entity.path || entity.Path || "").filter((value) => pattern.test(value));
  if (hits.length) failures.push(`LEGACY_STATIC_NODES:${label}:${hits.length}`);
}

const dispatch = load("ExpeditionDispatchUI.ui");
const dispatchScroll = "/ui/ExpeditionDispatchUI/ScreenRoot/Window/Content/MembersStep/MemberScroll";
requireEntity(dispatch, `${dispatchScroll}/ItemTemplate`);
requireComponent(dispatch, dispatchScroll, "script.RecycleScrollView");
forbidPattern(dispatch, /\/MemberButton(?:0[2-9]|[12][0-9]|30)$/, "dispatch");

const maintenance = load("ExpeditionMaintenanceUI.ui");
const maintenanceScroll = "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/CharacterRail/RosterScroll";
requireEntity(maintenance, `${maintenanceScroll}/ItemTemplate`);
requireComponent(maintenance, maintenanceScroll, "script.RecycleScrollView");
forbidPattern(maintenance, /\/RosterButton(?:0[2-9]|[12][0-9]|30)$/, "maintenance");

const mailbox = load("MailboxUI.ui");
const mailScroll = "/ui/MailboxUI/ScreenRoot/Window/ListPanel";
requireEntity(mailbox, `${mailScroll}/ItemTemplate`);
requireComponent(mailbox, mailScroll, "script.RecycleScrollView");
forbidPattern(mailbox, /\/MailButton[2-8]$/, "mailbox");

const shop = load("ShopUI.ui");
requireComponent(shop, "/ui/ShopUI/ScreenRoot/Window/BottomBar/Pagination", "script.UICenteredPagination");

const headquarters = load("HeadquartersUI.ui");
const settings = "/ui/HeadquartersUI/ScreenRoot/Window/ContentRoot/SETTINGS";
for (const [name, component] of [
  ["LanguageDropdown", "script.UIDropdown"],
  ["StatLabelSelector", "script.UIHorizontalSelector"],
  ["VolumeSlider", "script.UISlider"],
  ["VerboseToggle", "script.UICompoundButton"],
]) requireComponent(headquarters, `${settings}/${name}`, component);
requireComponent(headquarters, "/ui/HeadquartersUI/ScreenRoot/Window/LoadingSpinner", "script.UILoadingSpinner");

const party = load("PartyStatusHudUI.ui");
for (const side of ["PlayerPartyRoot", "RivalPartyRoot"]) {
  for (let index = 1; index <= 3; index += 1) {
    requireComponent(party, `/ui/PartyStatusHudUI/ScreenRoot/${side}/Member${index}/HPBar`,
      "script.UIFilledProgressBar");
  }
}

const toast = load("ToastGroup.ui");
requireEntity(toast, "/ui/ToastGroup/MaplestoryToast/Middle/InformText");

const budgets = {
  "ExpeditionDispatchUI.ui": 60,
  "ExpeditionMaintenanceUI.ui": 145,
  "MailboxUI.ui": 20,
};
for (const [name, limit] of Object.entries(budgets)) {
  if (counts[name] > limit) failures.push(`ENTITY_BUDGET:${name}:${counts[name]}>${limit}`);
}

const manifest = JSON.parse(fs.readFileSync(path.join(root, "tools", "msw", "package_adoption_manifest.json"), "utf8"));
const packageCount = Object.keys(manifest.packages || {}).length;
if (packageCount !== 5) {
  failures.push("PACKAGE_MANIFEST:expected=5");
}

console.log(JSON.stringify({ ok: failures.length === 0, counts, packageCount, failures }, null, 2));
process.exitCode = failures.length === 0 ? 0 : 1;
