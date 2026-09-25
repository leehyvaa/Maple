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
const csvEscape=value=>'"'+String(value??'').replaceAll('"','""')+'"';
const fallbackCsv=['fallbackKey,animationRuid,presentationReference,slot,frameCount',
 ...rows.map(r=>[r.id,r.ruid,r.reference,r.slot,r.frameCount].map(csvEscape).join(','))].join('\n')+'\n';
fs.writeFileSync(path.join(root,'RootDesk/MyDesk/Data/Catalogs/SkillSourcePresentationFallbackData.csv'),fallbackCsv);
console.log(JSON.stringify({mapped:rows.length,new:cache.rows.length,rowsCovered:rows.reduce((n,r)=>n+r.keys.length,0)}));
