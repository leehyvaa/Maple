const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../..');
function csv(name) {
  const lines = fs.readFileSync(path.join(root, 'RootDesk/MyDesk/Data/Catalogs', name + '.csv'), 'utf8').trim().split(/\r?\n/);
  function row(line) {
    const out=[]; let value='', quoted=false;
    for(let i=0;i<line.length;i++) {
      const c=line[i];
      if(c==='"' && quoted && line[i+1]==='"') { value+='"'; i++; }
      else if(c==='"') quoted=!quoted;
      else if(c===',' && !quoted) { out.push(value); value=''; }
      else value+=c;
    }
    out.push(value); return out;
  }
  const headers=row(lines.shift());
  return lines.map(line=>Object.fromEntries(row(line).map((v,i)=>[headers[i],v])));
}
function audit() {
  const sources=csv('SkillSourceData'), animations=csv('SkillSourceAnimationData');
  const groups=new Map();
  const known={'1001003':'e9c90ecd65224980b56903dba89ef856','2001003':'52f2a28c2bd44ce3990fc6899158ce7b','3001003':'203e6f14e7914724aa53a0b429f4d0ed'};
  for(const s of sources) {
    const id=s.sourceSkillId || s.sourceSkillKey;
    const clips=animations.filter(a=>a.sourceSkillKey===s.sourceSkillKey);
    const primary=clips.filter(a=>['effect','effect/0','hit/0'].includes(a.relativePath) || s.sourceSkillId==='2001004' && a.relativePath==='ball');
    if(!primary.length && !known[id]) {
      if(!groups.has(id)) groups.set(id,{id,name:s.displayName,kind:s.skillKind,family:s.family,keys:[],clips:[]});
      const g=groups.get(id); g.keys.push(s.sourceSkillKey);
      for(const c of clips) if(!g.clips.some(a=>a.animationRuid===c.animationRuid)) g.clips.push(c);
    }
  }
  const reserved=new Set(animations.map(a=>a.animationRuid));
  for(const file of ['MonsterSkillData','UniqueSkillEvolutionData','SkillVisualData']) {
    const filename=path.join(root,'RootDesk/MyDesk/Data/Catalogs',file+'.csv');
    if(fs.existsSync(filename)) for(const id of fs.readFileSync(filename,'utf8').matchAll(/\b[a-f0-9]{32}\b/g)) reserved.add(id[0]);
  }
  for(const id of Object.values(known)) reserved.add(id);
  return {sources,animations,missing:[...groups.values()],reserved:[...reserved]};
}
module.exports={csv,audit,root};
if(require.main===module) {
  const a=audit();
  // Identities without a primary clip are covered at runtime by SkillSourcePresentationFallbackData, keyed the
  // same way SkillSourceCatalogLogic:GetPresentationFallback keys them (sourceSkillId, else sourceSkillKey).
  // The former Docs/plan mapping JSON was the migration input for this dataset and was removed on 2026-09-25.
  const fallbacks=new Map(csv('SkillSourcePresentationFallbackData').map(r=>[r.fallbackKey,r]));
  const invalid=[...fallbacks.values()].filter(r=>!/^[a-f0-9]{32}$/.test(r.animationRuid)||!['caster','hit'].includes(r.slot)||!(Number(r.frameCount)>0)).map(r=>r.fallbackKey);
  const remaining=a.missing.filter(g=>!fallbacks.has(g.id));
  console.log(JSON.stringify({sourceRows:a.sources.length,baselineMissingIdentities:a.missing.length,baselineMissingRows:a.missing.reduce((n,g)=>n+g.keys.length,0),fallbackRows:fallbacks.size,remaining:remaining.map(g=>g.id),invalidFallbacks:invalid},null,2));
  if(remaining.length||invalid.length)process.exitCode=1;
}
