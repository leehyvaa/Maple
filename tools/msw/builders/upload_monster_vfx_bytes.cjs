'use strict';
// Receives one presigned URL through stdin, never through argv or logs.
// No credential is persisted. Only newly authored files under this asset folder can be sent.
const fs=require('node:fs');
const path=require('node:path');
const readline=require('node:readline');
const base=path.resolve(__dirname,'../../../Assets/MonsterSkillVFX');
async function handle(line){
 try{
  const input=JSON.parse(line);
  if(input.record){
   const p=path.join(base,'manifest.json');const m=JSON.parse(fs.readFileSync(p,'utf8'));
   const row=m.rows.find(r=>r.key===input.key),frame=row?.frames.find(f=>f.phase===input.phase);
   if(!frame||!/^[a-f0-9]{32}$/.test(input.ruid))throw new Error('Invalid record');
   for(const sibling of row.frames.filter(f=>f.sha256===frame.sha256)){
    sibling.ruid=input.ruid;sibling.registeredAt=new Date().toISOString();sibling.metadataVerified=!!input.metadataVerified;
   }
   m.owner={type:'group',groupCode:'D3vBO'};
   fs.writeFileSync(p,JSON.stringify(m,null,2)+'\n');console.log('RECORDED');return;
  }
  const p=path.resolve(input.png);if(!p.startsWith(base+path.sep)||path.extname(p)!=='.png')throw new Error('Invalid file');
  process.env.PAINTER_PRESIGNED_URL=input.url;
  const result=await fetch(process.env.PAINTER_PRESIGNED_URL,{method:'PUT',body:fs.readFileSync(p),redirect:'error',signal:AbortSignal.timeout(30000)});
  delete process.env.PAINTER_PRESIGNED_URL;
  console.log('UPLOAD_STATUS '+result.status);
 }catch(e){delete process.env.PAINTER_PRESIGNED_URL;console.log('FAILED '+(e.name||'Error'));}
}
if(process.argv[2]==='--record')handle(JSON.stringify({record:true,key:process.argv[3],phase:Number(process.argv[4]),ruid:process.argv[5]}));
else {
 const rl=readline.createInterface({input:process.stdin,crlfDelay:Infinity});
 rl.on('line',handle);
}
