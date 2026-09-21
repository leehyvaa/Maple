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
  const p=path.join(root,'Docs/plan/Skill_Presentation_Completion_Mapping.json');
  const mapped=fs.existsSync(p)?JSON.parse(fs.readFileSync(p,'utf8')).rows:[];
  const remaining=a.missing.filter(g=>!mapped.some(r=>r.id===g.id));
  console.log(JSON.stringify({sourceRows:a.sources.length,baselineMissingIdentities:a.missing.length,baselineMissingRows:a.missing.reduce((n,g)=>n+g.keys.length,0),mappedIdentities:mapped.length,remaining:remaining.map(g=>g.id)},null,2));
  if(remaining.length)process.exitCode=1;
}
