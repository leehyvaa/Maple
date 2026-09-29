"use strict";

// These expressions define the existing wire encoding, not designer controls.
// Match the exact method AND expression, then only its mathematical literals.
// A changed coefficient or an added allocation/CPU limit must return to review.
const FILE = "RootDesk/MyDesk/Shared/Persistence/PersistenceTextKeyCodecLogic.mlua";
const compact = line => line.replace(/\s+/g, "");
const expressions = new Map();
function register(method, reason, lines, values) {
  for (const line of lines) expressions.set(`${method}:${compact(line)}`, { reason, values: new Set(values) });
}
register("Packed8191Adler32", "adler32-field-identity", [
  "local modulus = 65521", "return b * 65536 + a",
], ["65521", "65536"]);
register("Packed8191Decompress", "adler32-field-identity", [
  "a = a % 65521", "b = b % 65521",
  'if (b % 65521) * 65536 + (a % 65521) ~= checksum then return { ok = false, code = "CHECKSUM" } end',
], ["65521", "65536"]);
register("Packed8191Base64Encode", "base64-bit-packing-identity", [
  "local encodedLength = 4 * math.ceil(#raw / 3)",
  "for index = 1, #raw, 3 do",
  "local v1 = math.floor(b1 / 4)",
  "local v2 = (b1 % 4) * 16 + math.floor(b2 / 16)",
  "local v3 = (b2 % 16) * 4 + math.floor(b3 / 64)",
  "local v4 = b3 % 64",
], ["3", "4", "16", "64"]);
register("Packed8191Base64Decode", "base64-bit-packing-identity", [
  "if #text % 4 ~= 0 then",
  "for index = 1, #text, 4 do",
  "local c1, c2, c3, c4 = string.byte(text, index, index + 3)",
  'if c1 == 61 or c2 == 61 then return { ok = false, code = "BASE64_PADDING" } end',
  "local v3 = c3 == 61 and 0 or values[c3]",
  "local v4 = c4 == 61 and 0 or values[c4]",
  "local last = index + 3 == #text",
  "if (c3 == 61 or c4 == 61) and not last then",
  "if c3 == 61 and (c4 ~= 61 or v2 % 16 ~= 0) then",
  "if c4 == 61 and c3 ~= 61 and v3 % 4 ~= 0 then",
  "local chunk = string.char(v1 * 4 + math.floor(v2 / 16))",
  "if c3 ~= 61 then",
  "chunk = chunk .. string.char((v2 % 16) * 16 + math.floor(v3 / 4))",
  "if c4 ~= 61 then chunk = chunk .. string.char((v3 % 4) * 64 + v4) end",
], ["3", "4", "16", "61", "64"]);
function codecAlgorithmNumberReason(relative, method, line, value) {
  if (relative !== FILE) return "";
  const entry = expressions.get(`${method}:${compact(line)}`);
  return entry?.values.has(value) ? entry.reason : "";
}
module.exports = { codecAlgorithmNumberReason };
