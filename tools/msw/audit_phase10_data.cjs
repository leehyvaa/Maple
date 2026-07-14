const fs=require("node:fs"),path=require("node:path");
const root=path.resolve(__dirname,"../.."),dir=path.join(root,"RootDesk/MyDesk/Data/M2");
const parse=x=>{const out=[];let v="",q=false;for(let i=0;i<x.length;i++){const c=x[i];if(q){if(c==='"'&&x[i+1]==='"'){v+='"';i++}else if(c==='"')q=false;else v+=c}else if(c==='"')q=true;else if(c===','){out.push(v);v=""}else v+=c}out.push(v);return out};
const read=name=>{const l=fs.readFileSync(path.join(dir,name),"utf8").replace(/^\uFEFF/,"").trim().split(/\r?\n/),h=parse(l.shift());return l.map(x=>Object.fromEntries(parse(x).map((v,i)=>[h[i],v])))};
const fail=[],$=(ok,msg)=>{if(!ok)fail.push(msg)},ruid=x=>/^[0-9a-f]{32}$/.test(x||"");
const spec={M2SkillData:56,M2EquipmentData:52,M2MonsterFullData:32,M2EventData:18,M2EventChoiceData:22,M2ContentLocaleKeys:180,M2LocaleData:180,M2SkillVisualData:56,M2MonsterVisualData:32,M2AvatarVisualData:3,M2EquipmentVisualData:52,M2BalanceTargetData:17};
const data={}; for(const [name,count] of Object.entries(spec)){data[name]=read(`${name}.csv`); $(data[name].length===count,`${name}: expected ${count}, got ${data[name].length}`)}
const ids=(name,key)=>new Set(data[name].map(x=>x[key]));
const localeCatalog=ids("M2ContentLocaleKeys","localeKey"),localeRows=ids("M2LocaleData","Key");
for(const [name,key] of [["M2SkillData","localeKey"],["M2EquipmentData","localeKey"],["M2MonsterFullData","localeKey"],["M2EventData","localeKey"],["M2EventChoiceData","localeKey"]]) for(const row of data[name]){$(localeCatalog.has(row[key]),`${name} missing locale catalog ${row[key]}`);$(localeRows.has(row[key]),`${name} missing LocaleData ${row[key]}`)}
$(localeCatalog.size===180&&localeRows.size===180,"locale keys must be unique and complete");
const skillIds=ids("M2SkillData","skillId"),monsterIds=ids("M2MonsterFullData","monsterId"),equipmentIds=ids("M2EquipmentData","equipmentId");
for(const x of data.M2SkillVisualData){$(skillIds.has(x.skillId),`skill visual ref ${x.skillId}`);$(x.stateKey==="ATTACK"&&x.bodyActionStateName==="attack",`avatar action layer ${x.skillId}`);$(x.coreActionCandidate!=="",`action empty ${x.skillId}`);$(ruid(x.effectRuid)&&ruid(x.projectileRuid),`skill ruid ${x.skillId}`)}
for(const x of data.M2MonsterVisualData){$(monsterIds.has(x.monsterId),`monster visual ref ${x.monsterId}`);for(const k of ["standRuid","moveRuid","hitRuid","dieRuid"])$(ruid(x[k]),`monster ruid ${x.monsterId}.${k}`)}
for(const x of data.M2AvatarVisualData){for(const k of ["bodyRuid","hairRuid","faceRuid","shoesRuid"])$(ruid(x[k]),`avatar ruid ${x.templateId}.${k}`);$((x.oneHandWeaponRuid==="")!==(x.twoHandWeaponRuid===""),`avatar weapon occupancy ${x.templateId}`)}
for(const x of data.M2EquipmentVisualData){$(equipmentIds.has(x.equipmentId),`equipment visual ref ${x.equipmentId}`);$(ruid(x.avatarItemRuid),`equipment ruid ${x.equipmentId}`);$(x.iconImageRuid===`thumbnail://${x.avatarItemRuid}`,`thumbnail contract ${x.equipmentId}`)}
const balanceIds=ids("M2BalanceTargetData","metricId"); for(const k of ["START_SAFE_COMPLETION","SAFE_PATH_BREAKDOWN","LOW_BOSS_LV1_WIN","LOW_BOSS_LV45_WIN","SAME_LEVEL_BASIC_DPS_SPREAD","DAILY_NORMAL_REWARD_RUNS"])$(balanceIds.has(k),`balance target ${k}`);
const out={ok:fail.length===0,counts:Object.fromEntries(Object.entries(data).map(([k,v])=>[k,v.length])),failures:fail};console.log(JSON.stringify(out,null,2));if(fail.length)process.exitCode=1;
