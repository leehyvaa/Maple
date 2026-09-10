"use strict";

const fs = require("node:fs");
const path = require("node:path");

// These are root-level tooling artifacts, never Maker's authored workspace.
// Do not use startsWith("RootDesk"): RootDesk-backup is outside RootDesk too.
const toolingRoots = new Set([".git", ".builder-work", ".ai-bridge"]);

function findOrphanCodeblocks(root) {
  const workspace = path.resolve(root);
  const rootDesk = path.join(workspace, "RootDesk");
  const result = [];
  function visit(directory) {
    let entries;
    try {
      entries = fs.readdirSync(directory, { withFileTypes: true });
    } catch (error) {
      // Match the release scanner's handling of Maker-owned inaccessible junctions.
      if (error.code === "EPERM" || error.code === "EACCES") return;
      throw error;
    }
    for (const entry of entries) {
      const target = path.join(directory, entry.name);
      if (entry.isDirectory()) {
        if (target === rootDesk || (directory === workspace && toolingRoots.has(entry.name))) continue;
        visit(target);
      } else if (entry.name.endsWith(".codeblock")) {
        result.push(target);
      }
    }
  }
  visit(workspace);
  return result.sort();
}

module.exports = { findOrphanCodeblocks };
