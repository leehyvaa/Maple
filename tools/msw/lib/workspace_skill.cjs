"use strict";
const fs = require("node:fs");
const path = require("node:path");
const { execFileSync } = require("node:child_process");

function workspaceSkill(relative) {
  const root = path.resolve(__dirname, "../../..");
  const local = path.join(root, ".agents/skills", relative);
  if (fs.existsSync(local)) return local;
  // Linked worktrees do not copy ignored local tooling. Reuse the common checkout read-only.
  const gitDir = execFileSync("git", ["rev-parse", "--path-format=absolute", "--git-common-dir"], { cwd: root, encoding: "utf8", windowsHide: true }).trim();
  const shared = path.join(path.dirname(gitDir), ".agents/skills", relative);
  if (!fs.existsSync(shared)) throw new Error("Missing workspace skill tool: " + relative);
  return shared;
}
module.exports = { workspaceSkill };
