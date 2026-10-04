// Records uploaded D3vBO RUIDs into manifest.json.
//   node Assets/UI/DungeonSkin/record-ruid.mjs UI.DUNGEON_SKIN.FOREST.PANEL=<ruid> ...
import fs from 'node:fs';
import path from 'node:path';

const here = path.dirname(new URL(import.meta.url).pathname.replace(/^\/(\w:)/, '$1'));
const file = path.join(here, 'manifest.json');
const manifest = JSON.parse(fs.readFileSync(file, 'utf8'));
const byKey = new Map(manifest.assets.map((a) => [a.key, a]));
for (const arg of process.argv.slice(2)) {
  const [key, ruid] = arg.split('=');
  const asset = byKey.get(key);
  if (!asset) throw new Error(`unknown key ${key}`);
  if (!/^[0-9a-f]{32}$/.test(ruid)) throw new Error(`bad ruid for ${key}`);
  asset.ruid = ruid;
  delete asset.previousRuid;
}
fs.writeFileSync(file, JSON.stringify(manifest, null, 2) + '\n');
const missing = manifest.assets.filter((a) => !a.ruid).map((a) => a.key);
console.log(`recorded ${process.argv.length - 2}; missing ${missing.length}`);
