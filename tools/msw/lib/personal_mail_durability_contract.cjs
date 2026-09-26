"use strict";
const { collectMethodBlocks } = require("./audit_mlua_extract.cjs");

function body(source, name) {
  const block = collectMethodBlocks(source).find(item => item.name === name);
  return block ? source.split(/\r?\n/).slice(block.bodyStart, block.end).join("\n") : "";
}

function personalMailDurabilityViolation(delivery, queue) {
  const frozen = body(delivery, "DeliverFrozen");
  const ingest = body(delivery, "Ingest");
  const normalCommit = ingest.indexOf('_PersistenceUnitOfWorkLogic:Commit(unit, { reason = "PERSONAL_MAIL_INGEST"');
  const normal = normalCommit >= 0 ? ingest.slice(normalCommit) : "";
  const ordered = (source, markers) => {
    let cursor = 0;
    return markers.every(marker => {
      const index = source.indexOf(marker, cursor);
      if (index < 0) return false;
      cursor = index + marker.length;
      return true;
    });
  };
  return !queue.includes("schemaVersion = 2") || !queue.includes("receipts")
    || !ordered(frozen, ["_PersistenceUnitOfWorkLogic:Commit(", "if not committed.ok then return { ok = false", 'return { ok = true, code = "DELIVERED" }'])
    || !ordered(ingest, ["local frozen = self:DeliverFrozen(owner, delivery)", "if frozen.ok then deliveredIds[delivery.deliveryId] = true", "_SharedStorageLogic:CompareAndSwap("])
    || !ordered(normal, ["if not committed.ok then", "return failure", "state.data.receipts[delivery.deliveryId] = now", "_SharedStorageLogic:CompareAndSwap("]);
}

module.exports = { personalMailDurabilityViolation };
