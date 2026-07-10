#!/usr/bin/env node
"use strict";

const fs = require("fs");
const os = require("os");
const path = require("path");
const { spawn } = require("child_process");

const candidates = [];
const seen = new Set();

function addCandidate(candidate) {
  if (!candidate) return;
  const resolved = path.resolve(candidate);
  const key = process.platform === "win32" ? resolved.toLowerCase() : resolved;
  if (seen.has(key)) return;
  seen.add(key);
  candidates.push(resolved);
}

addCandidate(process.env.MSW_MAKER_MCP_PATH);

if (process.platform === "win32") {
  if (process.env.LOCALAPPDATA) {
    addCandidate(
      path.join(
        process.env.LOCALAPPDATA,
        "Nexon",
        "MapleStory Worlds",
        "MakerMCP",
        "msw-maker-mcp.bat",
      ),
    );
  }

  for (let code = "C".charCodeAt(0); code <= "Z".charCodeAt(0); code += 1) {
    addCandidate(
      path.join(
        String.fromCharCode(code) + ":\\",
        "Nexon",
        "MapleStory Worlds",
        "MakerMCP",
        "msw-maker-mcp.bat",
      ),
    );
  }
} else if (process.platform === "darwin") {
  addCandidate("/Applications/MapleStory Worlds.app/Contents/MacOS/MakerMCP");
  addCandidate(
    path.join(
      os.homedir(),
      "Applications",
      "MapleStory Worlds.app",
      "Contents",
      "MacOS",
      "MakerMCP",
    ),
  );
}

const executable = candidates.find((candidate) => fs.existsSync(candidate));

if (!executable) {
  process.stderr.write(
    [
      "MapleStory Worlds Maker MCP was not found.",
      "Install Maker MCP or set MSW_MAKER_MCP_PATH to its batch/executable path.",
      "Checked " + candidates.length + " portable candidate path(s).",
      "",
    ].join("\n"),
  );
  process.exit(1);
}

if (process.argv.includes("--print-path")) {
  process.stdout.write(executable + "\n");
  process.exit(0);
}

const isWindows = process.platform === "win32";
const command = isWindows ? process.env.ComSpec || "cmd.exe" : executable;
const args = isWindows
  ? ["/d", "/s", "/c", 'call "' + executable.replace(/"/g, '""') + '"']
  : [];

const child = spawn(command, args, {
  stdio: "inherit",
  windowsHide: true,
});

child.once("error", (error) => {
  process.stderr.write("Failed to start Maker MCP: " + error.message + "\n");
  process.exit(1);
});

child.once("exit", (code) => {
  process.exit(code === null ? 1 : code);
});

for (const signal of ["SIGINT", "SIGTERM"]) {
  process.on(signal, () => {
    if (!child.killed) child.kill(signal);
  });
}