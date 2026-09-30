'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {readCsv} = require('./dataset_generation_support.cjs');
const {getResource} = require('../../../.agents/skills/msw-search/scripts/msw_resource_api.cjs');
const ROOT = path.resolve(__dirname, '../../..');
const DIR = path.join(ROOT, 'SourceAssets/skill/skill_stone_grades');

async function buildReview() {
  const manifest = JSON.parse(fs.readFileSync(path.join(ROOT, 'Assets/UI/SkillStones/manifest.json'), 'utf8'));
  const source = JSON.parse(fs.readFileSync(path.join(DIR, 'manifest.json'), 'utf8'));
  const {rows: skills} = readCsv(path.join(ROOT, 'RootDesk/MyDesk/Data/Catalogs/MonsterSkillData.csv'));
  fs.mkdirSync(path.join(DIR, 'icons'), {recursive: true});
  const missing = [...new Set(skills.map(s => s.iconRuid))].filter(id => !fs.existsSync(path.join(DIR, 'icons', id + '.png')));
  let next = 0;
  await Promise.all(Array.from({length: 5}, async () => {
    while (next < missing.length) {
      const id = missing[next++];
      const dest = path.join(DIR, 'icons', id + '.png');
      const cached = path.join(ROOT, 'output/skill-icon-review/images', id + '.png');
      if (fs.existsSync(cached)) { fs.copyFileSync(cached, dest); continue; }
      const resource = await getResource(id);
      const url = resource.payload?.thumbnail;
      if (!url) throw new Error('No official thumbnail: ' + id);
      const response = await fetch(url);
      if (!response.ok) throw new Error('Thumbnail download failed: ' + id);
      fs.writeFileSync(dest, Buffer.from(await response.arrayBuffer()));
    }
  }));
  const data = {iconScale: manifest.presentation.iconScale,
    grades: source.grades.map(g => ({grade: g.grade, label: g.label, color: g.color, file: g.file, ruid: g.ruid})),
    skills: skills.map(s => ({id: s.skillId, name: s.displayName, grade: s.grade, icon: s.iconRuid, enabled: s.acquisitionEnabled}))};
  fs.writeFileSync(path.join(DIR, 'preview-data.json'), JSON.stringify(data, null, 2) + '\n');
  const html = `<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>스킬석 · 5등급</title><style>
*{box-sizing:border-box}body{margin:0;background:#151921;color:#f3eee7;font-family:system-ui,'Malgun Gothic',sans-serif}main{max-width:1500px;padding:44px 32px;margin:auto}h1{font-size:32px;margin:0 0 12px}p{color:#aab1bc;line-height:1.6}nav{display:flex;gap:24px;margin:24px 0}label{cursor:pointer}.grades{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:16px}article{background:#222733;border:1px solid #3b4354;border-radius:18px;padding:20px;min-width:0}h2{margin:0;color:#eee;font-size:20px}.tag{font-size:12px;color:#9ca8bc;letter-spacing:1px;margin-top:6px}.stage{display:grid;place-items:center;background:radial-gradient(#353d4e,#1b202a);border-radius:12px;margin:20px 0;padding:12px}.stone{position:relative;width:100%;aspect-ratio:1;display:inline-block;vertical-align:middle}.base{width:100%;height:100%;object-fit:contain}.inset{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:40%;height:40%;background:white}.inset img{width:100%;height:100%;object-fit:fill;image-rendering:pixelated}.sizes{display:flex;align-items:center;gap:18px;min-height:84px}.stone.s84{width:84px;flex:0 0 84px}.stone.s64{width:64px;flex:0 0 64px}.stone.s36{width:36px;flex:0 0 36px}select{width:100%;margin:16px 0 6px;background:#141922;color:#eee;border:1px solid #546075;border-radius:8px;padding:10px}.name{font-size:13px;color:#c8cfdb;min-height:36px;overflow-wrap:anywhere}.ruid{font:10px monospace;color:#8793a9;overflow-wrap:anywhere;margin-top:12px}.hide-icon .inset{display:none}.light .stage{background:#e8eaf0}footer{font-size:13px;margin-top:28px;color:#8e99ab}@media(max-width:1100px){.grades{grid-template-columns:repeat(3,1fr)}}@media(max-width:650px){.grades{grid-template-columns:1fr}main{padding:24px}.stage .stone{width:220px}}
</style><main><h1>스킬석 · 5등급</h1><p>스킬 등급에 맞는 광석과 스킬 아이콘을 함께 표시합니다. 각 등급에서 다른 스킬을 선택해 비교할 수 있습니다.</p><nav><label><input id="show" type="checkbox" checked> 스킬 아이콘 표시</label><label><input id="light" type="checkbox"> 밝은 배경</label></nav><section class="grades"></section><footer>D3vBO 그룹 등록 완료 · 중앙 아이콘 40% · 아래 크기 비교: 84 / 64 / 36 px · 현재 스킬 데이터 ${data.skills.length}종</footer></main>
<script>const DATA=${JSON.stringify(data).replace(/</g, '\\u003c')};
const root=document.querySelector('.grades');
function stone(g,size=''){const box=document.createElement('div');box.className='stone '+size;const base=document.createElement('img');base.className='base';base.src=g.file;base.alt=g.label+' 스킬석';const inset=document.createElement('div');inset.className='inset';inset.style.width=inset.style.height=(DATA.iconScale*100)+'%';const icon=document.createElement('img');icon.alt='스킬 아이콘';inset.append(icon);box.append(base,inset);return box}
for(const g of DATA.grades){const card=document.createElement('article');card.dataset.grade=g.grade;const title=document.createElement('h2');title.textContent=g.label+' · '+g.color;const tag=document.createElement('div');tag.className='tag';tag.textContent=g.grade;const stage=document.createElement('div');stage.className='stage';stage.append(stone(g));const sizes=document.createElement('div');sizes.className='sizes';for(const sz of ['s84','s64','s36'])sizes.append(stone(g,sz));const select=document.createElement('select');select.setAttribute('aria-label',g.label+' 스킬 선택');const choices=DATA.skills.filter(s=>s.grade===g.grade);for(const s of choices){const option=document.createElement('option');option.value=s.id;option.textContent=s.name;select.append(option)}const name=document.createElement('div');name.className='name';const ruid=document.createElement('div');ruid.className='ruid';ruid.textContent='RUID '+g.ruid;function update(){const s=choices.find(s=>s.id===select.value);if(!s)return;for(const img of card.querySelectorAll('.inset img')){img.src='icons/'+s.icon+'.png';img.alt=s.name}name.textContent=s.id}select.addEventListener('change',update);card.append(title,tag,stage,sizes,select,name,ruid);root.append(card);update()}
document.querySelector('#show').onchange=e=>document.body.classList.toggle('hide-icon',!e.target.checked);document.querySelector('#light').onchange=e=>document.body.classList.toggle('light',e.target.checked);
</script></html>`;
  fs.writeFileSync(path.join(DIR, 'index.html'), html);
  console.log(JSON.stringify({grades: data.grades.length, skills: data.skills.length, icons: new Set(skills.map(s => s.iconRuid)).size, html: path.join(DIR, 'index.html')}));
}
if (require.main === module) buildReview().catch(error => {console.error(error);process.exitCode = 1;});
module.exports = {buildReview};
