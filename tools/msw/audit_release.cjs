const fs=require("node:fs");
const path=require("node:path");
const root=process.cwd();
const walk=(dir,exts)=>{
  let entries=[];
  try{entries=fs.readdirSync(dir,{withFileTypes:true});}
  catch(error){
    // Maker can expose editor-owned junctions/directories (for example Formation)
    // that are intentionally unreadable to external tools. They are not authored
    // project files, so skip only access-denied entries and keep real I/O failures.
    if(error?.code==="EPERM"||error?.code==="EACCES")return [];
    throw error;
  }
  return entries.flatMap(e=>{const p=path.join(dir,e.name);return e.isDirectory()?walk(p,exts):exts.some(x=>p.endsWith(x))?[p]:[]});
};
const mlua=walk(path.join(root,"RootDesk","MyDesk"),[".mlua"]);
const ui=walk(path.join(root,"ui"),[".ui"]);
const datasets=walk(path.join(root,"RootDesk","MyDesk","Data"),[".userdataset"]);
const csv=walk(path.join(root,"RootDesk","MyDesk","Data"),[".csv"]);
const failures=[];
const bridge=fs.readFileSync(path.join(root,"RootDesk","MyDesk","GameRequestBridgeComponent.mlua"),"utf8");
const serverMethods=[...bridge.matchAll(/@ExecSpace\("Server"\)\s+method void ([A-Za-z0-9_]+)\([^)]*\)([\s\S]*?)(?=\n\s*@ExecSpace|\nend\s*$)/g)];
for(const [,name,body] of serverMethods){if(!body.includes("ValidateCaller"))failures.push(`RPC_AUTH:${name}`);}
for(const file of mlua){const t=fs.readFileSync(file,"utf8");if(/log(?:_error)?\([^\n]*(PayloadJson|profileCode|ProfileCode|token|seed\s*=)/.test(t))failures.push(`SENSITIVE_LOG:${path.relative(root,file)}`);if(/SetTimerRepeat\(/.test(t)&&!/ClearTimer\(/.test(t))failures.push(`TIMER_CLEANUP:${path.relative(root,file)}`);}
for(const file of datasets){const base=file.slice(0,-".userdataset".length);if(!fs.existsSync(base+".csv"))failures.push(`DATASET_PAIR:${path.relative(root,file)}`);const meta=JSON.parse(fs.readFileSync(file,"utf8"));if(!meta.EntryKey?.startsWith("userdataset://")||meta.ContentProto?.Json?.id!==meta.EntryKey.slice(14))failures.push(`DATASET_META:${path.relative(root,file)}`);}
for(const file of ui){const text=fs.readFileSync(file,"utf8");if(!text.includes("ContentProto"))failures.push(`UI_WRAPPER:${path.relative(root,file)}`);}
const contentNames=["M2SkillData","M2EquipmentData","M2MonsterFullData","M2EventData","M2EventChoiceData","M2AutoDirectiveData","M2ContentLocaleKeys"];
for(const name of contentNames){if(!datasets.some(f=>path.basename(f)===`${name}.userdataset`)||!csv.some(f=>path.basename(f)===`${name}.csv`))failures.push(`CONTENT_DATASET:${name}`);}
const result={ok:failures.length===0,serverRpcCount:serverMethods.length,mluaFiles:mlua.length,uiFiles:ui.length,userDataSets:datasets.length,csvFiles:csv.length,failures};
console.log(JSON.stringify(result,null,2));
if(!result.ok)process.exitCode=1;
