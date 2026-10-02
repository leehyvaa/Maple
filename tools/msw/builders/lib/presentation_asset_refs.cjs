"use strict";
// Keep generated UI snapshots portable without embedding renderer RUID literals in mLua.
function assetReferences(value, keysByRuid) {
  if (Array.isArray(value)) return value.map(entry => assetReferences(entry, keysByRuid));
  if (value && typeof value === "object") return Object.fromEntries(Object.entries(value)
    .map(([key, entry]) => [key, assetReferences(entry, keysByRuid)]));
  if (typeof value === "string" && /^[0-9a-f]{32}$/i.test(value)) {
    const key = keysByRuid.get(value);
    if (!key) throw Error(`Snapshot resource is not registered: ${value}`);
    return "asset:" + key;
  }
  return value;
}
const resolverMlua = `\t@ExecSpace("ClientOnly")
\tmethod table ResolveAssetReferences(table source)
\t\t-- Decode a fresh snapshot and resolve every registered resource through the asset catalog.
\t\tfor key, value in pairs(source) do
\t\t\tif type(value) == "table" then self:ResolveAssetReferences(value)
\t\t\telseif type(value) == "string" and string.sub(value, 1, 6) == "asset:" then
\t\t\t\tlocal ruid = _PresentationAssetCatalogLogic:GetRuid(string.sub(value, 7))
\t\t\t\tif ruid == "" then error("HUB_THEME_ASSET_MISSING " .. value) end
\t\t\t\tsource[key] = ruid
\t\t\tend
\t\tend
\t\treturn source
\tend
`;
module.exports = { assetReferences, resolverMlua };
