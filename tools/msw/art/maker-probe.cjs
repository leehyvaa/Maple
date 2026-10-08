"use strict";
// Small stdio MCP client for explicit local verification when the host exposes no Maker connector.
const { spawn } = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");
const configured = process.env.MSW_MAKER_MCP_EXE || process.env.MSW_MAKER_MCP_PATH;
const candidates = [configured && (/\.bat$/i.test(configured) ? path.join(path.dirname(configured), "MakerMCP.exe") : configured)];
if (process.env.LOCALAPPDATA) candidates.push(path.join(process.env.LOCALAPPDATA, "Nexon/MapleStory Worlds/MakerMCP/MakerMCP.exe"));
for (const drive of "CDEFGHIJKLMNOPQRSTUVWXYZ") candidates.push(drive + ":/Nexon/MapleStory Worlds/MakerMCP/MakerMCP.exe");
const exe = candidates.find(file => file && fs.existsSync(file));
if (!exe) { console.error("Set MSW_MAKER_MCP_EXE to the installed Maker MCP executable."); process.exit(1); }
const child = spawn(exe, [], { stdio: ["pipe", "pipe", "pipe"], windowsHide: true });
let buffer = "", nextId = 1;
const pending = new Map();
child.stdout.on("data", data => {
  buffer += data;
  let end;
  while ((end = buffer.indexOf("\n")) >= 0) {
    const line = buffer.slice(0, end); buffer = buffer.slice(end + 1);
    try {
      const response = JSON.parse(line);
      const resolve = pending.get(response.id);
      if (resolve) { pending.delete(response.id); resolve(response); }
    } catch {}
  }
});
child.stderr.on("data", data => process.stderr.write(data));
child.on("error", error => { console.error(error.message); process.exit(1); });
const timer = setTimeout(() => { console.error("Maker MCP request timed out"); child.kill(); process.exit(2); }, 55000);
function call(method, params) {
  return new Promise(resolve => {
    const id = nextId++;
    pending.set(id, resolve);
    child.stdin.write(JSON.stringify({ jsonrpc: "2.0", id, method, params }) + "\n");
  });
}
(async () => {
  const init = await call("initialize", { protocolVersion: "2024-11-05", capabilities: {}, clientInfo: { name: "de-art-verification", version: "1" } });
  if (init.error) throw new Error(JSON.stringify(init.error));
  child.stdin.write(JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" }) + "\n");
  const tool = process.argv[2];
  const args = process.argv[3] ? JSON.parse(fs.readFileSync(process.argv[3], "utf8").replace(/^\uFEFF/, "")) : {};
  const response = await call(tool ? "tools/call" : "tools/list", tool ? { name: tool, arguments: args } : {});
  const result = response.result || response;
  if (tool === "maker_logs" && result.content?.[0]?.text) {
    const logs = JSON.parse(result.content[0].text);
    const file = require("node:path").join(require("node:os").tmpdir(), "de-art-maker-" + args.kind + ".json");
    fs.writeFileSync(file, JSON.stringify(logs, null, 2));
    const errors = (logs.logs || []).filter(row => row.logType === "Error" || row.logType === "Exception");
    const markers = (logs.logs || []).filter(row => /\[VRF\]|DE-SHOWCASE|DE-ART|mlua conversion/i.test(row.message || ""));
    const brief = row => ({at:row.dateTime,message:row.message,stack:(row.stackTrace||[]).slice(0,3)});
    console.log(JSON.stringify({ status: logs.status, kind: logs.kind, count: logs.count, errors: errors.length,
      errorLogs: errors.slice(-20).map(brief), markers: markers.slice(-16).map(brief), fullLog: file }, null, 2));
  } else console.log(JSON.stringify(result, null, 2));
})().catch(error => { console.error(error.message); process.exitCode = 1; }).finally(() => { clearTimeout(timer); child.kill(); });
