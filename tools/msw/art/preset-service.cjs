"use strict";
const http = require("node:http");
const path = require("node:path");
const { PresetStore } = require("./preset-store.cjs");
const { SoundVolumeStore } = require("./sound-volume-store.cjs");
const { TowerFloorStore } = require("./tower-floor-store.cjs");

function createService(root) {
  const store = new PresetStore(root);
  const soundVolumes = new SoundVolumeStore(root);
  const towerFloors = new TowerFloorStore(root);
  return http.createServer(async (req, res) => {
    const reply = (status, value) => { res.writeHead(status, { "Content-Type": "application/json", "Cache-Control": "no-store" }); res.end(JSON.stringify(value)); };
    // No CORS, no arbitrary paths, no external listener. Browser requests cannot write files.
    if (req.headers.origin || !/^127\.0\.0\.1(?::\d+)?$/.test(req.headers.host || "") ||
        req.headers["x-de-art-editor"] !== "1") return reply(403, { ok: false, error: "LOCAL_EDITOR_ONLY" });
    const selected = req.url === "/v1/presets" ? store : req.url === "/v1/sound-volumes" ? soundVolumes
      : req.url === "/v1/tower-floors" ? towerFloors : null;
    if (!selected) return reply(404, { ok: false, error: "NOT_FOUND" });
    try {
      if (req.method === "GET") return reply(200, selected.read());
      if (req.method !== "POST") return reply(405, { ok: false, error: "METHOD_NOT_ALLOWED" });
      if (!/^application\/json(?:;|$)/i.test(req.headers["content-type"] || "")) return reply(415, { ok: false, error: "JSON_REQUIRED" });
      let body = "";
      for await (const part of req) {
        body += part;
        if (Buffer.byteLength(body) > 1024 * 1024) return reply(413, { ok: false, error: "PAYLOAD_TOO_LARGE" });
      }
      reply(200, selected.save(JSON.parse(body)));
    } catch (error) { reply(error.message === "REVISION_CONFLICT" ? 409 : 400, { ok: false, error: error.message }); }
  });
}

if (require.main === module) {
  const root = path.resolve(__dirname, "../../..");
  const server = createService(root);
  server.on("error", error => { console.error(error.code === "EADDRINUSE" ? "Art preset service is already running on port 27841. Close its launcher before opening another workspace." : error.message); process.exitCode = 1; });
  server.listen(27841, "127.0.0.1", () => console.log("Art preset save service ready: " + root + "\nKeep this window open while editing in Maker. Ctrl+C stops the service."));
}
module.exports = { createService };
