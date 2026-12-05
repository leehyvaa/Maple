"use strict";
// Maker tower editor store (2026-10-23): reads InfiniteTowerFloorData.csv and replaces or appends one floor row.
// The game server validates the floor with the battle rules before posting; this store only guards the file shape,
// the revision and the append-only floor numbering (cleared floor numbers are saved player progress).
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const { readCsv, serializeCsv } = require("../builders/dataset_generation_support.cjs");

const HEADERS = ["floor", "enabled", "bossFloor", "statGradeOrder", "statBp", "placements", "reinforcementMonsterId",
  "reinforcementCount", "rewards", "maintainerNote"];
const PATTERNS = {
  floor: /^[1-9]\d{0,5}$/,
  enabled: /^(true|false)$/,
  bossFloor: /^(true|false)$/,
  statGradeOrder: /^[1-4]$/,
  statBp: /^[1-9]\d{3,6}$/,
  placements: /^(\d{1,2}:[a-z0-9_]{1,64})(\|\d{1,2}:[a-z0-9_]{1,64}){0,31}$|^$/,
  reinforcementMonsterId: /^[a-z0-9_]{0,64}$/,
  reinforcementCount: /^\d{1,3}$/,
  rewards: /^[a-z0-9_]{1,64}:[1-9]\d{0,8}(\|[a-z0-9_]{1,64}:[1-9]\d{0,8}){0,15}$/,
};
const NEW_FLOOR_NOTE = "Added with the Maker tower editor";
const hash = bytes => crypto.createHash("sha256").update(bytes).digest("hex");

class TowerFloorStore {
  constructor(root) {
    this.root = fs.realpathSync(root);
    this.file = path.join(this.root, "RootDesk/MyDesk/Data/Catalogs/InfiniteTowerFloorData.csv");
  }
  read() {
    const bytes = fs.readFileSync(this.file);
    const data = readCsv(this.file);
    if (data.headers.join(",") !== HEADERS.join(",")) throw new Error("INVALID_FLOOR_COLUMNS");
    data.rows.forEach((row, index) => {
      if (String(row.floor) !== String(index + 1)) throw new Error("INVALID_FLOOR_ORDER");
    });
    return { ok: true, schema: 1, revision: hash(bytes), rows: data.rows.map(row => ({ ...row })) };
  }
  save(request) {
    if (!request || request.schema !== 1) throw new Error("SCHEMA_MISMATCH");
    const before = this.read();
    if (request.revision !== before.revision) throw new Error("REVISION_CONFLICT");
    const floor = request.floor;
    if (!floor || typeof floor !== "object" || Array.isArray(floor)) throw new Error("INVALID_FLOOR");
    for (const [key, pattern] of Object.entries(PATTERNS)) {
      if (typeof floor[key] !== "string" || !pattern.test(floor[key])) throw new Error("INVALID_FLOOR_FIELD");
    }
    const number = Number(floor.floor);
    if (number > before.rows.length + 1) throw new Error("FLOOR_GAP");
    const rows = before.rows.map(row => ({ ...row }));
    const existing = rows[number - 1];
    const next = {};
    for (const key of Object.keys(PATTERNS)) next[key] = floor[key];
    next.maintainerNote = existing ? existing.maintainerNote : NEW_FLOOR_NOTE;
    if (existing) rows[number - 1] = next; else rows.push(next);
    const bom = fs.readFileSync(this.file).subarray(0, 3).equals(Buffer.from([0xef, 0xbb, 0xbf]));
    const original = fs.readFileSync(this.file, "utf8");
    const content = serializeCsv(HEADERS, rows, { bom, newline: original.includes("\r\n") ? "\r\n" : "\n" });
    const temporary = this.file + ".tmp-" + crypto.randomUUID();
    try {
      const fd = fs.openSync(temporary, "wx");
      try { fs.writeFileSync(fd, content, "utf8"); fs.fsyncSync(fd); } finally { fs.closeSync(fd); }
      if (this.read().revision !== before.revision) throw new Error("REVISION_CONFLICT");
      fs.renameSync(temporary, this.file);
    } finally { if (fs.existsSync(temporary)) fs.unlinkSync(temporary); }
    const result = this.read();
    if (result.revision !== hash(Buffer.from(content, "utf8"))) throw new Error("VERIFY_FAILED");
    return result;
  }
}
module.exports = { TowerFloorStore, HEADERS };
