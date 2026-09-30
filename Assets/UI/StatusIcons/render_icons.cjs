// Original shared effect icons: 32px hand-pixelled silhouettes rendered to 64px PNGs.
// This is reusable asset source; each icon is independent of a character or skill.
const fs=require('node:fs'),path=require('node:path'),{spawnSync}=require('node:child_process');
const root=path.resolve(__dirname,'../../..');
const policy=JSON.parse(fs.readFileSync(path.join(__dirname,'icon_policy.json'),'utf8'));
const entries=[];
const add=(id,name,shape,polarity='BUFF',description=name)=>{if(policy.activeIconIds.includes(id))entries.push({id,name,shape,polarity,description,status:'drawn',path:`Assets/UI/StatusIcons/${id.toLowerCase()}.png`,assetKey:`STATUS.${id}.ICON`,includeInCatalog:!policy.hiddenIconIds.includes(id)});};
add('DEFAULT','공용 강화 효과','star'); add('DEFAULT_DEBUFF','공용 약화 효과','skull','DEBUFF');
for(const [id,name,shape,polarity] of [
 ['TEMP_DAMAGE_DONE','주는 피해량 증가','burst','BUFF'],['TEMP_DAMAGE_REDUCTION','입는 피해량 감소','broken','BUFF'],
 ['TEMP_HEALING_DONE','주는 회복량 증가','heart','BUFF'],
 ['SHIELD','보호막','ward','BUFF'],['STUN','기절','star','DEBUFF'],['SLOW','둔화','boot','DEBUFF'],
 ['WEAKEN','약화','chains','DEBUFF'],['BLEED','출혈','blood','DEBUFF'],['POISON','중독','poison','DEBUFF'],
 ['BURN','화상','flame','DEBUFF'],['VULNERABLE','취약','shield','DEBUFF'],['MANA_SEAL','마나 봉인','lock','DEBUFF'],
 ['MOBILITY_UP','기동력 증가','boot','BUFF'],['ELITE_DROP_RATE','정예 전리품 획득률 증가','chest','BUFF'],
 ['FARM_RATE','채광 수율 증가','pick','BUFF'],['ENVIRONMENT_IMMUNITY_LAVA','화산 환경 피해 면역','flame','BUFF']])add(id,name,shape,polarity);
const ramps={metal:['#293449','#526880','#8ba8b7','#c9dcd9','#f5f5d8'],gold:['#664828','#ae762f','#e9b752','#ffe395','#fff6cd'],
 rose:['#65283d','#a94358','#dd7086','#f4ada8','#ffe5c5'],blue:['#243d73','#426cae','#78b6dc','#b4e5f0','#ebf7e4'],
 purple:['#3c315f','#705491','#aa84c6','#d5b5e1','#f5e2ea'],green:['#28513b','#498b58','#8bbd70','#c6de96','#f4edbb']};
function art(entry){
 const pixels=new Map(),put=(x,y,col)=>{if(x>=0&&x<32&&y>=0&&y<32)pixels.set(x+32*y,col);};
 const fill=(test,ramp)=>{for(let y=0;y<32;y++)for(let x=0;x<32;x++)if(test(x,y)){
  const edge=!test(x-1,y)||!test(x+1,y)||!test(x,y-1)||!test(x,y+1);
  put(x,y,ramp[edge?0:Math.max(1,Math.min(4,4-Math.floor((x+y-10)/10)))]);
 }};
 const poly=(points,ramp)=>fill((x,y)=>{let inside=false;for(let i=0,j=points.length-1;i<points.length;j=i++){
  const [a,b]=points[i],[c,d]=points[j];if((b>y)!=(d>y)&&x<(c-a)*(y-b)/(d-b)+a)inside=!inside;
 }return inside;},ramp);
 const disk=(cx,cy,r,ramp)=>fill((x,y)=>(x-cx)**2+(y-cy)**2<=r*r,ramp);
 const line=(x0,y0,x1,y1,width,ramp)=>{let dx=x1-x0,dy=y1-y0;fill((x,y)=>{let t=Math.max(0,Math.min(1,((x-x0)*dx+(y-y0)*dy)/(dx*dx+dy*dy)));return (x-x0-t*dx)**2+(y-y0-t*dy)**2<=width*width;},ramp);};
 const spark=(x,y,r,color)=>{for(let i=-r;i<=r;i++){put(x+i,y,color);put(x,y+i,color);}put(x,y,'#fff3d5');};
 // The cool bevel and warm highlight echo the legibility of the official small skill icons.
 for(let y=0;y<32;y++)for(let x=0;x<32;x++)if(!((x<2||x>29)&&(y<2||y>29))){
  let edge=Math.min(x,y,31-x,31-y);put(x,y,edge===0?'#28354e':edge===1?'#adb7c2':edge===2?'#e8e6d2':edge===3?'#455771':(y<14?'#c1d3d3':y<23?'#9fb5c7':'#7b90aa'));
 }
 const palette=entry.polarity==='BUFF'?ramps.gold:ramps.purple;
 disk(15,16,11,entry.polarity==='BUFF'?['#71928a','#9bba97','#b8d2a2','#d9e3b7','#eef0d1']:['#747795','#9293b2','#aea7c4','#c9bfd6','#e1d4e0']);
 const shield=()=>poly([[8,7],[23,7],[22,21],[16,27],[9,21]],ramps.blue);
 const sword=()=>{poly([[8,24],[21,6],[25,5],[24,10],[11,26]],ramps.metal);line(6,19,14,25,2,ramps.gold);line(5,26,9,22,2,ramps.rose);};
 switch(entry.shape){
 case 'sword':sword();break;
 case 'burst':poly([[15,4],[18,10],[25,8],[22,15],[28,18],[21,20],[22,27],[15,24],[9,28],[9,21],[4,17],[10,13],[8,7]],palette);sword();break;
 case 'staff':line(10,26,19,9,2,ramps.gold);poly([[16,5],[23,5],[26,10],[20,16],[14,10]],ramps.purple);spark(20,9,2,'#f7e5ef');break;
 case 'shield':shield();poly([[15,10],[18,10],[18,15],[21,15],[21,18],[18,18],[18,23],[15,23],[15,18],[11,18],[11,15],[15,15]],ramps.gold);break;
 case 'broken':shield();poly([[17,7],[13,14],[18,17],[14,26],[20,17],[17,14],[21,7]],entry.polarity==='BUFF'?ramps.gold:ramps.rose);spark(23,9,3,'#fff0c8');break;
 case 'ward':poly([[16,4],[26,12],[23,24],[16,28],[9,24],[6,12]],ramps.blue);poly([[16,8],[21,15],[16,23],[11,15]],ramps.purple);spark(16,15,4,'#e8f0d5');break;
 case 'heart':poly([[6,11],[9,7],[13,7],[16,10],[19,7],[23,7],[26,11],[25,18],[16,27],[7,18]],ramps.rose);spark(12,12,2,'#ffe8cc');break;
 case 'star':poly([[16,5],[19,12],[27,12],[21,17],[23,25],[16,21],[9,25],[11,17],[5,12],[13,12]],ramps.gold);if(entry.polarity==='DEBUFF'){disk(11,23,2,ramps.purple);disk(23,8,2,ramps.purple);}break;
 case 'boot':poly([[11,6],[21,6],[19,18],[24,21],[24,26],[6,26],[6,21],[11,18]],ramps.rose);line(8,24,23,24,2,ramps.gold);line(10,11,20,11,1,ramps.gold);break;
 case 'chains':disk(11,12,6,ramps.metal);disk(20,21,6,ramps.metal);disk(11,12,3,ramps.purple);disk(20,21,3,ramps.purple);line(10,20,22,9,2,ramps.rose);break;
 case 'blood':poly([[16,5],[23,15],[25,22],[21,27],[12,27],[7,22],[9,16]],ramps.rose);line(12,19,12,23,1,ramps.gold);break;
 case 'poison':disk(16,17,10,ramps.green);disk(12,15,3,ramps.purple);disk(21,15,3,ramps.purple);poly([[11,21],[13,19],[16,22],[19,19],[22,21],[21,25],[12,25]],ramps.purple);break;
 case 'skull':disk(16,15,10,ramps.metal);disk(12,14,3,ramps.purple);disk(21,14,3,ramps.purple);poly([[10,22],[23,22],[23,27],[10,27]],ramps.gold);break;
 case 'flame':poly([[16,3],[18,13],[23,9],[27,19],[24,27],[9,27],[5,19],[11,10],[12,18]],ramps.rose);poly([[16,12],[20,20],[19,26],[12,26],[10,22]],ramps.gold);break;
 case 'lock':disk(16,13,9,ramps.blue);disk(16,13,5,['#24374c','#82a4be','#c1d3d3','#c1d3d3','#c1d3d3']);poly([[8,15],[25,15],[25,27],[8,27]],ramps.gold);disk(16,20,2,ramps.purple);line(16,21,16,24,1,ramps.purple);break;
 case 'chest':poly([[6,10],[10,6],[23,6],[27,10],[27,25],[6,25]],ramps.rose);line(6,14,26,14,2,ramps.gold);line(8,8,8,24,1,ramps.gold);line(23,8,23,24,1,ramps.gold);disk(17,18,3,ramps.gold);break;
 case 'pick':line(9,26,20,10,2,ramps.rose);poly([[6,10],[14,6],[24,7],[28,13],[20,11],[14,12]],ramps.metal);spark(23,22,3,'#ffedb5');break;
 case 'fist':poly([[9,7],[12,7],[12,11],[15,5],[18,6],[18,11],[21,7],[24,9],[25,16],[21,24],[10,26],[6,17],[7,12],[10,13]],ramps.rose);line(11,20,21,20,1,ramps.gold);break;
 case 'wing':poly([[6,21],[6,15],[10,16],[12,8],[16,12],[20,4],[24,11],[26,17],[23,24],[11,27]],ramps.blue);line(10,23,23,10,1,ramps.gold);break;
 case 'book':poly([[5,8],[14,6],[16,9],[18,6],[27,8],[26,26],[18,24],[16,27],[13,24],[6,26]],ramps.purple);line(16,10,16,25,1,ramps.gold);line(9,12,13,11,1,ramps.gold);line(19,12,23,13,1,ramps.gold);line(9,17,13,16,1,ramps.gold);break;
 case 'eye':poly([[4,16],[10,9],[16,7],[23,10],[28,16],[23,22],[16,25],[10,23]],ramps.metal);disk(16,16,6,ramps.blue);disk(16,16,3,ramps.purple);spark(14,14,1,'#f5efd2');break;
 case 'clover':for(const [x,y]of[[12,11],[21,11],[12,20],[21,20]])disk(x,y,6,ramps.green);line(16,18,18,28,1,ramps.gold);break;
 }
 // Shared polarity marker: an outlined ascending/descending rune, not font text.
 const up=entry.polarity==='BUFF';poly(up?[[25,18],[30,23],[28,23],[28,29],[23,29],[23,23],[21,23]]:[[23,18],[28,18],[28,24],[30,24],[25,29],[21,24],[23,24]],up?ramps.green:ramps.rose);
 spark(6,6,1,'#f9f3db');
 return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" width="100%" height="100%" shape-rendering="crispEdges">'+[...pixels].map(([i,col])=>`<rect x="${i%32}" y="${Math.floor(i/32)}" width="1" height="1" fill="${col}"/>`).join('')+'</svg>';
}
const previousManifest=fs.existsSync(path.join(__dirname,'manifest.json'))?JSON.parse(fs.readFileSync(path.join(__dirname,'manifest.json'),'utf8')):{};
const previous=previousManifest.items||[];
for(const e of entries){const old=previous.find(x=>x.id===e.id);if(old?.ruid){e.ruid=old.ruid;e.status=old.status;}fs.writeFileSync(path.join(__dirname,e.id.toLowerCase()+'.svg'),art(e));
 if(!process.argv.includes('--source-only')){const r=spawnSync(process.execPath,[path.join(root,'.agents/skills/msw-painter/scripts/render.cjs'),'--type','svg','--in',path.join(__dirname,e.id.toLowerCase()+'.svg'),'--out',path.join(root,e.path),'--width','64','--height','64'],{stdio:'pipe',env:process.env});if(r.status!==0)throw Error(String(r.stderr));console.log('rendered '+e.id);}}
fs.writeFileSync(path.join(__dirname,'manifest.json'),JSON.stringify({...previousManifest,schemaVersion:2,groupCode:'D3vBO',usage:'공용 효과 아이콘 16종 + 기본 대체용 2종; 같은 계열은 그림만 공유하며 효과 판정은 별개',style:'Original MapleStory-inspired pixel skill art; 32px logical grid, 64px PNG',referenceRuids:['f693da5a03a74cf095e79a47e1a3bb50','e65b2d0a925e448789f67eab8aa9c244','4e13bdd422934dfebd884e0eea3a296f'],aliases:policy.aliases,items:entries},null,2)+'\n');
