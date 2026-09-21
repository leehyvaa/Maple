// Apply the reviewed resource manifest; never changes imported source facts or combat rules.
const fs=require('node:fs'), path=require('node:path'), os=require('node:os'), assert=require('node:assert/strict');
const {root,audit}=require('./audit_skill_presentation_coverage.cjs');
const manifestPath=path.join(root,'Docs/plan/Skill_Presentation_Completion_Mapping.json');
const previousManifest=fs.existsSync(manifestPath)?JSON.parse(fs.readFileSync(manifestPath,'utf8')):null;
const cache=process.argv.includes('--from-discovery')
 ? JSON.parse(fs.readFileSync(path.join(os.tmpdir(),'maple-skill-presentation-candidates-20260921.json'),'utf8'))
 : {rows:previousManifest.rows.filter(r=>r.origin!=='PREVIOUS_FIX')};
const a=audit();
assert.equal(cache.rows.length,a.missing.length);
assert.equal(new Set(cache.rows.map(r=>r.ruid)).size,cache.rows.length);
for(const g of a.missing)assert(cache.rows.some(r=>r.id===g.id));
const previousFixes=previousManifest?.rows.filter(r=>r.origin==='PREVIOUS_FIX')||[
 {id:'1001003',name:'아이언 바디',kind:'ACTIVE',keys:a.sources.filter(s=>s.sourceSkillId==='1001003').map(s=>s.sourceSkillKey),ruid:'e9c90ecd65224980b56903dba89ef856',frameCount:9,reference:'아이언 월 피적용 보호막',role:'affected',origin:'PREVIOUS_FIX'},
 {id:'2001003',name:'매직 아머',kind:'ACTIVE',keys:a.sources.filter(s=>s.sourceSkillId==='2001003').map(s=>s.sourceSkillKey),ruid:'52f2a28c2bd44ce3990fc6899158ce7b',frameCount:10,reference:'싸이킥 실드',role:'effect',origin:'PREVIOUS_FIX'},
 {id:'3001003',name:'포커스',kind:'ACTIVE',keys:a.sources.filter(s=>s.sourceSkillId==='3001003').map(s=>s.sourceSkillKey),ruid:'203e6f14e7914724aa53a0b429f4d0ed',frameCount:4,reference:'로프 커넥트 조준점',role:'aim',origin:'PREVIOUS_FIX'},
];
const rows=[...cache.rows,...previousFixes].sort((x,y)=>x.id.localeCompare(y.id));
assert.equal(new Set(rows.map(r=>r.ruid)).size,rows.length);
for(const r of rows) {
 assert(/^[a-f0-9]{32}$/.test(r.ruid));assert(r.frameCount>=2);
 // Buffs and passive previews stay on the caster; attack hit clips attach to the target.
 r.slot=r.slot || (r.kind==='ACTIVE' && /(^|\/)(hit|mob)(\/|$)/.test(r.role) && !/가드|회복|HP|MP|아킬레스|블로킹|스탠스|강화|마스터리|레지스턴스/.test(r.name)?'hit':'caster');
 r.reference=r.reference||'메이플 연출 '+r.role;
}
const manifest={date:'2026-09-21',scope:'SkillSourceData presentation completion; imported source facts unchanged',sourceRows:a.sources.length,newIdentities:cache.rows.length,rows};
fs.writeFileSync(path.join(root,'Docs/plan/Skill_Presentation_Completion_Mapping.json'),JSON.stringify(manifest,null,2)+'\n');
const p=path.join(root,'RootDesk/MyDesk/Skill/Catalog/SkillSourceCatalogLogic.mlua');
let text=fs.readFileSync(p,'utf8').replace(/\r\n/g,'\n');
if(!text.includes('property table PresentationFallbacks'))text=text.replace('\tproperty boolean IsReady = false','\tproperty table PresentationFallbacks = nil\n\tproperty boolean IsReady = false');
const quote=s=>JSON.stringify(s);
const method=`\tmethod table GetPresentationFallback(string sourceSkillId, string sourceSkillKey)
\t\t-- Reviewed native clips; generated from Docs/plan/Skill_Presentation_Completion_Mapping.json.
\t\tif self.PresentationFallbacks == nil then
\t\t\tself.PresentationFallbacks = {
${rows.map(r=>`\t\t\t\t[${quote(r.id)}] = { ruid = ${quote(r.ruid)}, reference = ${quote(r.reference)}, slot = ${quote(r.slot)}, frameCount = ${r.frameCount} },`).join('\n')}
\t\t\t}
\t\tend
\t\tlocal key = sourceSkillId ~= "" and sourceSkillId or sourceSkillKey
\t\treturn self.PresentationFallbacks[key]
\tend

\tmethod table GetPresentationAnimations(string sourceSkillKey)
\t\tlocal clips = self:GetAnimations(sourceSkillKey)
\t\tlocal source = self:Get(sourceSkillKey)
\t\tif source == nil then return clips end
\t\tlocal fallback = self:GetPresentationFallback(source.sourceSkillId, source.sourceSkillKey)
\t\tif fallback == nil then return clips end
\t\tfor _, clip in ipairs(clips) do
\t\t\tif clip.animationRuid == fallback.ruid then return clips end
\t\tend
\t\ttable.insert(clips, { relativePath = fallback.slot == "hit" and "hit/presentation" or "presentation",
\t\t\tanimationRuid = fallback.ruid, frameCount = fallback.frameCount, presentationReference = fallback.reference })
\t\treturn clips
\tend

`;
const marker='\tmethod table GetSourcePresentation(string sourceSkillKey)';
if(!text.includes('method table GetPresentationFallback'))text=text.replace(marker,method+marker);
else text=text.replace(/\tmethod table GetPresentationFallback[\s\S]*?(?=\tmethod table GetSourcePresentation)/,method);
const replacement=`\t\t-- Preserve real primary clips; fill only an entirely missing playback presentation.
\t\tif visual.casterRuid == "" and visual.hitRuid == "" and visual.projectileRuid == "" then
\t\t\tlocal fallback = self:GetPresentationFallback(source.sourceSkillId, source.sourceSkillKey)
\t\t\tif fallback ~= nil then
\t\t\t\tif fallback.slot == "hit" then visual.hitRuid = fallback.ruid
\t\t\t\telse visual.casterRuid = fallback.ruid end
\t\t\t\tvisual.presentationReference = fallback.reference
\t\t\tend
\t\tend
`;
text=text.replace(/\t\t-- These legacy active buffs[\s\S]*?(?=\t\t-- Lucky Seven)/,replacement);
fs.writeFileSync(p,text);
console.log(JSON.stringify({mapped:rows.length,new:cache.rows.length,rowsCovered:rows.reduce((n,r)=>n+r.keys.length,0)}));
