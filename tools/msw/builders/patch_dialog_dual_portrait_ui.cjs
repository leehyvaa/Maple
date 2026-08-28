"use strict";

const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { R } = require("./lib/dungeon_explorers_theme.cjs");

const b = UIBuilder.read("ui/DialogUI.ui");
const panel = "ScreenRoot/SafeArea/DialogPanel";

if (!b.find(`${panel}/LeftParticipant`)) {
  b.empty(`${panel}/LeftParticipant`, {
    anchor: "bottom-left",
    pos: [165, 165],
    rect_size: [250, 250],
    display_order: 4,
  });
} else {
  b.patch(`${panel}/LeftParticipant`, { pos: [165, 165], rect_size: [250, 250] });
}
if (!b.find(`${panel}/LeftParticipant/SpritePortrait`)) {
  b.sprite(`${panel}/LeftParticipant/SpritePortrait`, {
    anchor: "stretch",
    image_ruid: R.characterSlot,
    color: "#FFFFFF",
  });
} else {
  b.patch(`${panel}/LeftParticipant/SpritePortrait`, { anchor: "stretch", pos: [0, 0], rect_size: [250, 250] });
}
if (!b.find(`${panel}/LeftParticipant/AvatarPortrait`)) {
  b.avatar(`${panel}/LeftParticipant/AvatarPortrait`, {
    anchor: "bottom-center",
    pos: [0, 0],
    rect_size: [250, 330],
    pivot: [0.5, 0],
    preserve_avatar: 1,
    raycast: false,
    enable: false,
  });
}

if (!b.find(`${panel}/RightParticipant`)) {
  b.empty(`${panel}/RightParticipant`, {
    anchor: "bottom-right",
    pos: [-165, 165],
    rect_size: [250, 250],
    display_order: 4,
  });
} else {
  b.patch(`${panel}/RightParticipant`, { pos: [-165, 165], rect_size: [250, 250] });
}
if (!b.find(`${panel}/RightParticipant/SpritePortrait`)) {
  b.sprite(`${panel}/RightParticipant/SpritePortrait`, {
    anchor: "stretch",
    image_ruid: R.characterSlot,
    color: "#FFFFFF",
  });
} else {
  b.patch(`${panel}/RightParticipant/SpritePortrait`, { anchor: "stretch", pos: [0, 0], rect_size: [250, 250] });
}
if (!b.find(`${panel}/RightParticipant/AvatarPortrait`)) {
  b.avatar(`${panel}/RightParticipant/AvatarPortrait`, {
    anchor: "bottom-center",
    pos: [0, 0],
    rect_size: [250, 330],
    pivot: [0.5, 0],
    preserve_avatar: 1,
    raycast: false,
    enable: false,
  });
}

if (!b.find(`${panel}/DialogAdvanceHitArea`)) {
  b.panel(`${panel}/DialogAdvanceHitArea`, {
    anchor: "center",
    pos: [-40, 10],
    rect_size: [680, 200],
    color: "#000000",
    alpha: 0,
    raycast: true,
    display_order: 3,
  });
}
b.upsertComponent(`${panel}/DialogAdvanceHitArea`, "MOD.Core.ButtonComponent", { Transition: 1 });

if (b.find(`${panel}/Portrait`)) b.patch(`${panel}/Portrait`, { enable: false });
if (b.find(`${panel}/AvatarPortrait`)) b.patch(`${panel}/AvatarPortrait`, { enable: false });
if (b.find(`${panel}/NextButton`)) {
  b.patchComponent(`${panel}/NextButton`, "MOD.Core.ButtonComponent", { Transition: 1 });
}
if (b.find(`${panel}/SkipButton`)) {
  b.patchComponent(`${panel}/SkipButton`, "MOD.Core.ButtonComponent", { Transition: 1 });
}

b.write("ui/DialogUI.ui", {
  lint: true,
  strict: true,
  lint_verbose: true,
  bind: {
    mlua: "RootDesk/MyDesk/Dialog/UI/DungeonDialogUILogic.mlua",
    props: {
      ScreenRoot: "ScreenRoot",
      CloseButton: "ScreenRoot/SafeArea/CloseButton",
      Portrait: "ScreenRoot/SafeArea/DialogPanel/LeftParticipant/SpritePortrait",
      AvatarPortrait: "ScreenRoot/SafeArea/DialogPanel/LeftParticipant/AvatarPortrait",
      LeftParticipant: "ScreenRoot/SafeArea/DialogPanel/LeftParticipant",
      RightParticipant: "ScreenRoot/SafeArea/DialogPanel/RightParticipant",
      RightPortrait: "ScreenRoot/SafeArea/DialogPanel/RightParticipant/SpritePortrait",
      RightAvatarPortrait: "ScreenRoot/SafeArea/DialogPanel/RightParticipant/AvatarPortrait",
      DialogAdvanceHitArea: "ScreenRoot/SafeArea/DialogPanel/DialogAdvanceHitArea",
      SpeakerText: "ScreenRoot/SafeArea/DialogPanel/SpeakerText",
      BodyText: "ScreenRoot/SafeArea/DialogPanel/BodyText",
      SkipButton: "ScreenRoot/SafeArea/DialogPanel/SkipButton",
      NextButton: "ScreenRoot/SafeArea/DialogPanel/NextButton",
      ChoiceRecyclerEntity: "ScreenRoot/SafeArea/DialogPanel/ChoiceList",
    },
  },
});

console.log("dialog_dual_portrait_ui_patched");
