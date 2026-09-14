// Korean display terminology. Technical keys and entity identifiers remain stable.
const fs = require('node:fs');
const path = require('node:path');
const { UIBuilder } = require('../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const root = path.resolve(__dirname, '../../..');
function normalize(text) {
  return text.replaceAll('던전 원정대', '던전 탐험대')
    .replaceAll('던전 탐험대', '\uE000TITLE\uE000')
    .replaceAll('탐험대', '원정대')
    .replace(/원정 (토큰|보급|개척)/g, '원정대 $1')
    .replace(/원정(?!대)/g, '탐험')
    .replaceAll('탐험 탐험', '탐험')
    .replace(/월정액 패스\s*(?:\(30일\)|30일)/g, '원정대 지원 계약 (30일)')
    .replaceAll('월정액 패스', '원정대 지원 계약')
    .replaceAll('월정액 30일이 적용되었습니다.', '원정대 지원 계약이 30일간 적용되었습니다.')
    .replaceAll('월정액 30일', '원정대 지원 계약 (30일)')
    .replaceAll('\uE000TITLE\uE000', '던전 탐험대');
}
function walk(dir) {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap(e => {
    if (['Archive', '.ai-bridge', 'ApiReference', 'MapleStoryWorldsOfficialDocs', 'MapleStoryWorldsOfficialRef', '__pycache__', 'node_modules'].includes(e.name)) return [];
    const p = path.join(dir, e.name);
    return e.isDirectory() ? walk(p) : [p];
  });
}
const apply = process.argv.includes('--apply');
const changes = [];
for (const file of ['Docs', 'RootDesk/MyDesk', 'tools/msw'].flatMap(p => walk(path.join(root, p)))) {
  if (file === __filename || !/\.(md|csv|mlua|cjs|py|js)$/.test(file)) continue;
  const before = fs.readFileSync(file, 'utf8');
  const after = normalize(before);
  if (before === after) continue;
  changes.push(path.relative(root, file));
  if (apply) fs.writeFileSync(file, after, 'utf8');
}
let uiFields = 0;
for (const file of walk(path.join(root, 'ui')).filter(p => p.endsWith('.ui'))) {
  const b = UIBuilder.read(file);
  let dirty = false;
  for (const e of b.listEntities()) {
    for (const type of ['MOD.Core.TextGUIRendererComponent', 'MOD.Core.TextGUIRendererInputComponent']) {
      const component = b.getComponent(e.path, type);
      if (!component) continue;
      for (const field of ['Text', 'PlaceHolder']) {
        if (typeof component[field] !== 'string') continue;
        const next = normalize(component[field]);
        if (next === component[field]) continue;
        if (apply) b.patchComponent(e.path, type, { [field]: next });
        uiFields++;
        dirty = true;
      }
    }
  }
  if (dirty) {
    changes.push(path.relative(root, file));
    if (apply) b.write(file);
  }
}
console.log(JSON.stringify({ apply, files: changes, uiFields }, null, 2));
if (!apply && changes.length) process.exitCode = 1;
