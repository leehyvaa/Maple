"use strict";

// Native patch() rebuilds UITransform and resets unrelated scale/rotation/platform
// fields. Keep those authored fields while letting the builder compute geometry.
function patchAuthoredLayout(builder, target, options) {
  const type = "MOD.Core.UITransformComponent";
  const transform = builder.getComponent(target, type);
  const retained = transform ? structuredClone(transform) : null;
  builder.patch(target, options);
  if (retained && ["anchor", "pivot", "pos", "rect_size"].some(key => options[key] != null)) {
    for (const key of ["AlignmentOption", "AnchorsMin", "AnchorsMax", "Pivot", "RectSize",
      "anchoredPosition", "OffsetMin", "OffsetMax"]) delete retained[key];
    builder.patchComponent(target, type, retained);
  }
  return builder;
}
module.exports = { patchAuthoredLayout };
