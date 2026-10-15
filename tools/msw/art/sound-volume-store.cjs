"use strict";
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const { readCsv, serializeCsv } = require("../builders/dataset_generation_support.cjs");
const hash = bytes => crypto.createHash("sha256").update(bytes).digest("hex");
const validPercent = value => Number.isInteger(value) && value >= 0 && value <= 100;

class SoundVolumeStore {
  constructor(root) {
    this.root = fs.realpathSync(root);
    this.directory = path.join(this.root, "RootDesk/MyDesk/Data/Catalogs");
    this.file = path.join(this.directory, "SoundVolumeData.csv");
  }
  keys() {
    const rows = name => readCsv(path.join(this.directory, name + ".csv")).rows;
    const keys = new Set();
    for (const r of rows("AudioCueData")) if (r.enabled === "true" && /^[a-f0-9]{32}$/i.test(r.ruid)) keys.add(r.ruid);
    for (const r of rows("BGMTrackData")) if (r.enabled === "true" && /^[a-f0-9]{32}$/i.test(r.ruid)) keys.add(r.ruid);
    for (const r of rows("MonsterVisualData")) {
      for (const field of ["attackSfxRuid", "damageSfxRuid", "dieSfxRuid"]) if (/^[a-f0-9]{32}$/i.test(r[field])) keys.add(r[field]);
    }
    return keys;
  }
  read() {
    const bytes = fs.readFileSync(this.file);
    const data = readCsv(this.file);
    if (data.headers.join(",") !== "soundRuid,volumePercent") throw new Error("INVALID_VOLUME_COLUMNS");
    const volumes = Object.create(null);
    for (const r of data.rows) {
      const n = Number(r.volumePercent);
      if (!/^[a-f0-9]{32}$/i.test(r.soundRuid) || Object.hasOwn(volumes, r.soundRuid) ||
          !/^\d+$/.test(r.volumePercent) || !validPercent(n)) throw new Error("INVALID_VOLUME_DATA");
      volumes[r.soundRuid] = n;
    }
    return { ok: true, schema: 1, revision: hash(bytes), workspace: this.root, volumes };
  }
  save(request) {
    if (!request || request.schema !== 1) throw new Error("SCHEMA_MISMATCH");
    const before = this.read();
    if (request.revision !== before.revision) throw new Error("REVISION_CONFLICT");
    const changes = request.changes;
    if (!changes || typeof changes !== "object" || Array.isArray(changes) || Object.keys(changes).length > 4096) throw new Error("INVALID_VOLUME_CHANGES");
    const allowed = this.keys();
    const volumes = Object.assign(Object.create(null), before.volumes);
    for (const [key, value] of Object.entries(changes)) {
      if (!allowed.has(key) || !validPercent(value)) throw new Error("INVALID_SOUND_OR_VOLUME");
      volumes[key] = value;
    }
    if (Object.entries(changes).every(([key, value]) => (before.volumes[key] ?? 50) === value)) return before;
    // Retain entries no longer in the active catalogue; IDs and other saved mixes are never deleted.
    const content = serializeCsv(["soundRuid", "volumePercent"], Object.keys(volumes).sort().map(soundRuid => ({ soundRuid, volumePercent: volumes[soundRuid] })));
    const temporary = this.file + ".tmp-" + crypto.randomUUID();
    try {
      const fd = fs.openSync(temporary, "wx");
      try { fs.writeFileSync(fd, content, "utf8"); fs.fsyncSync(fd); } finally { fs.closeSync(fd); }
      if (this.read().revision !== before.revision) throw new Error("REVISION_CONFLICT");
      fs.renameSync(temporary, this.file);
    } finally { if (fs.existsSync(temporary)) fs.unlinkSync(temporary); }
    const result = this.read();
    if (result.revision !== hash(content)) throw new Error("VERIFY_FAILED");
    return result;
  }
}
module.exports = { SoundVolumeStore };
