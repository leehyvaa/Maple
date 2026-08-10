const fs = require("node:fs");
const path = require("node:path");
const { randomUUID } = require("node:crypto");
const { parseGenerationArgs, finalizeOutputs } = require("./dataset_generation_support.cjs");

const ROOT = path.resolve(__dirname, "../../..");
const OUT = path.join(ROOT, "RootDesk/MyDesk/Data/Catalogs");
const names = [
  "LiveOpsEventData", "OperationalFlagData", "GMMessageData", "ObjectiveDefinitionData",
  "GeneralMailTemplateData", "DialogScriptData", "CommandDefinitionData",
];
const mode = parseGenerationArgs(process.argv.slice(2), { rootDir: ROOT, liveDir: OUT });
const outputs = new Map();

for (const name of names) {
  const csv = path.join(OUT, `${name}.csv`);
  if (!fs.existsSync(csv)) throw new Error(`[priority2-dataset] missing ${csv}`);
  const meta = path.join(OUT, `${name}.userdataset`);
  let data;
  if (fs.existsSync(meta)) {
    data = JSON.parse(fs.readFileSync(meta, "utf8"));
  } else {
    const id = randomUUID();
    data = {
    Id: "", GameId: "", EntryKey: `userdataset://${id}`,
    ContentType: "x-mod/userdataset", Content: "", Usage: 0, UsePublish: 1, UseService: 1,
    CoreVersion: "26.5.0.0", StudioVersion: "0.1.0.0", DynamicLoading: 0,
    ContentProto: { Use: "Json", Json: { name, id, serveronly: true, syncDataSetWebUrl: "", dynamicloading: 0 } },
    };
  }
  data.CoreVersion = "26.5.0.0";
  outputs.set(`${name}.userdataset`, `${JSON.stringify(data, null, 2)}\n`);
}

const result = finalizeOutputs({ liveDir: OUT, outputs, mode, label: "priority2-dataset" });
console.log(JSON.stringify({ ok: true, ...result }));
