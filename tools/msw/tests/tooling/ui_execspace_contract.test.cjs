"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { uiExecSpaceViolationLines: scan } = require("../../lib/audit_release_rules.cjs");
const source = (kind, parent, space, method = "ReceiveProgress", declaration = "method void") =>
  `@${kind}\nscript Probe extends ${parent}\n\t@ExecSpace("${space}")\n\t${declaration} ${method}()\n\tend\nend\n`;
assert.deepEqual(scan(source("Logic", "Logic", "Client")), []);
assert.deepEqual(scan(source("Logic", "Logic", "ClientOnly", "OnUpdate")), []);
assert.deepEqual(scan(source("Component", "Component", "ClientOnly")), []);
for (const space of ["Server", "ServerOnly", "Multicast", "Client"]) {
  assert.deepEqual(scan(source("Component", "Component", space)), [4]);
}
for (const space of ["Server", "ServerOnly", "Multicast"]) assert.deepEqual(scan(source("Logic", "Logic", space)), [4]);
assert.deepEqual(scan(source("Logic", "Component", "Client")), [4]);
assert.deepEqual(scan(source("Component", "Logic", "Client")), [4]);
assert.deepEqual(scan(source("Logic", "Logic", "Client", "OnBeginPlay")), [4]);
assert.deepEqual(scan(source("Logic", "Logic", "Client", "OnEvent", "handler")), [4]);
assert.deepEqual(scan('-- @Logic\n' + source("Component", "Component", "Client")), [5]);
assert.deepEqual(scan('--[[\n@Logic\n]]\n' + source("Component", "Component", "Client")), [7]);
assert.deepEqual(scan(source("Logic", "Logic", "ClientOnly").replace('@ExecSpace("ClientOnly")', '-- @ExecSpace("ClientOnly")')), [4]);
assert.deepEqual(scan(source("Logic", "Logic", "ClientOnly").replace('@ExecSpace("ClientOnly")', '@ExecSpace("ServerOnly")\n\t@ExecSpace("ClientOnly")')), [5]);
assert.deepEqual(scan('property string Example = [[\nmethod void Fake()\nend\n]]\n' + source("Logic", "Logic", "ClientOnly")), []);
const actual = fs.readFileSync(path.resolve(__dirname, '../../../../RootDesk/MyDesk/Operator/UI/OperatorAccountResetUILogic.mlua'), 'utf8');
assert.deepEqual(scan(actual), [], 'real global UI RPC endpoint remains legal');
console.log('PASS UI execution-space scanner: global client RPC, component/server/lifecycle/handler rejection, lexical spoof protection');
