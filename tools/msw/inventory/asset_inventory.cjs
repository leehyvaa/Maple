const fs = require("node:fs");
const path = require("node:path");
const { MapBuilder } = require("../../../.agents/skills/msw-general/scripts/map/msw_map_builder.cjs");

const root = path.resolve(__dirname, "..", "..", "..");
const args = process.argv.slice(2);
const requestedMap = String(args.find((value) => !value.startsWith("--")) || "").replace(/\.map$/i, "").trim();
const modelFilter = args.find((value) => value.startsWith("--model="))?.slice("--model=".length);
const ruidFilter = args.find((value) => value.startsWith("--ruid="))?.slice("--ruid=".length);
const compact = args.includes("--summary");
const mapDir = path.join(root, "map");
const mapFiles = fs.readdirSync(mapDir)
  .filter((name) => name.endsWith(".map"))
  .filter((name) => requestedMap === "" || path.basename(name, ".map") === requestedMap)
  .sort();

if (requestedMap !== "" && mapFiles.length === 0) {
  throw new Error(`Unknown map: ${requestedMap}`);
}

const collectRuidFields = (value, prefix, output) => {
  if (value === null || value === undefined) return;
  if (Array.isArray(value)) {
    value.forEach((child, index) => collectRuidFields(child, `${prefix}[${index}]`, output));
    return;
  }
  if (typeof value !== "object") return;
  for (const [key, child] of Object.entries(value)) {
    const field = prefix === "" ? key : `${prefix}.${key}`;
    if (/RUID$/i.test(key) && typeof child === "string" && child !== "") {
      output.push({ field, ruid: child });
    } else if (/RUID$/i.test(key) && child && typeof child.DataId === "string" && child.DataId !== "") {
      output.push({ field: `${field}.DataId`, ruid: child.DataId });
    }
    collectRuidFields(child, field, output);
  }
};

const maps = mapFiles.map((fileName) => {
  const builder = MapBuilder.read(path.join(mapDir, fileName));
  const entities = builder.listEntities();
  const modelUsage = new Map();
  const assetUsage = new Map();

  for (const summary of entities) {
    const modelId = summary.modelId || "(inline)";
    modelUsage.set(modelId, (modelUsage.get(modelId) || 0) + 1);

    const entity = builder.find(summary.path);
    const fields = [];
    collectRuidFields(entity?.jsonString?.["@components"] || [], "components", fields);
    for (const field of fields) {
      const key = `${field.ruid}|${field.field}`;
      if (!assetUsage.has(key)) {
        assetUsage.set(key, {
          ruid: field.ruid,
          field: field.field,
          count: 0,
          modelIds: new Set(),
          examplePaths: []
        });
      }
      const usage = assetUsage.get(key);
      usage.count += 1;
      usage.modelIds.add(modelId);
      if (usage.examplePaths.length < 3) usage.examplePaths.push(summary.path);
    }
  }

  const modelRows = [...modelUsage.entries()]
    .map(([modelId, count]) => ({ modelId, count }))
    .filter((row) => !modelFilter || row.modelId === modelFilter)
    .sort((left, right) => right.count - left.count || left.modelId.localeCompare(right.modelId));
  const assetRows = [...assetUsage.values()]
    .map((usage) => ({ ...usage, modelIds: [...usage.modelIds].sort() }))
    .filter((row) => !modelFilter || row.modelIds.includes(modelFilter))
    .filter((row) => !ruidFilter || row.ruid === ruidFilter)
    .sort((left, right) => right.count - left.count || left.ruid.localeCompare(right.ruid));
  const uniqueRuids = new Set(assetRows.map((row) => row.ruid));
  const assetInstanceReferenceCount = assetRows.reduce((sum, row) => sum + row.count, 0);

  return {
    mapId: path.basename(fileName, ".map"),
    file: `map/${fileName}`,
    tileMapMode: builder.getTileMapMode(),
    mapInfo: builder.getMapInfo(),
    entityCount: entities.length,
    modelCount: modelUsage.size,
    assetBindingCount: assetUsage.size,
    uniqueRuidCount: uniqueRuids.size,
    assetInstanceReferenceCount,
    modelUsage: compact ? modelRows.slice(0, 20) : modelRows,
    assets: compact ? assetRows.slice(0, 10) : assetRows,
  };
});

console.log(JSON.stringify({ generatedFrom: "MapBuilder", filters: { requestedMap, modelFilter, ruidFilter, compact }, maps }, null, 2));
