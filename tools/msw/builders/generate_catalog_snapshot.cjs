"use strict";
// Native immutable catalog projections. --publish writes local authoring files only, never a live world.
const fs = require("node:fs"), path = require("node:path"), crypto = require("node:crypto");
const {readCsv, serializeCsv, existingTextFormat, parseGenerationArgs, finalizeOutputs} = require("./dataset_generation_support.cjs");
const ROOT = path.resolve(__dirname, "../../.."), DATA = path.join(ROOT, "RootDesk/MyDesk/Data/Catalogs");
const PREFIX = "RLS_", INDEX = "CatalogReleaseIndexData";
const sha = raw => crypto.createHash("sha256").update(raw).digest("hex");
function mix(hash, input) {
  const value = Buffer.from(String(input).replace(/\r\n?/g,"\n"), "utf8");
  for (const byte of Buffer.concat([Buffer.from(value.length+":"),value])) hash=(hash*131+byte)%2147483647;
  return hash;
}
function fingerprint(table) {
  let hash=mix(mix(17,table.headers.length),table.rows.length);
  for (const header of table.headers) hash=mix(hash,header);
  for (const row of table.rows) for (const header of table.headers) hash=mix(hash,row[header]);
  return hash;
}
function uuid(name) {
  const hex=sha("DE_RELEASED_CATALOG_V1:"+name);
  return `${hex.slice(0,8)}-${hex.slice(8,12)}-5${hex.slice(13,16)}-8${hex.slice(17,20)}-${hex.slice(20,32)}`;
}
function metadata(name, source, serverOnly) {
  const value=structuredClone(source), id=uuid(name);
  value.EntryKey="userdataset://"+id;
  value.CoreVersion=JSON.parse(fs.readFileSync(path.join(ROOT,"Environment/config"),"utf8")).CoreVersion;
  value.UsePublish=1;value.UseService=serverOnly?1:0;
  value.ContentProto.Json={...value.ContentProto.Json,name,id,serveronly:serverOnly,syncDataSetWebUrl:""};
  return JSON.stringify(value,null,2)+"\n";
}
function walk(directory) {
  return fs.readdirSync(directory,{withFileTypes:true}).flatMap(entry=>entry.isDirectory()?walk(path.join(directory,entry.name)):[path.join(directory,entry.name)]);
}
function statePlan() {
  const excluded=new Set(["LiveOpsCatalogLogic","LiveOpsRuntimeCatalogSupportLogic","OperationsPolicyCatalogLogic","GameDataRepositoryLogic","CatalogReleasedSnapshotRepositoryLogic","CatalogRuntimeStateLogic","CatalogResiliencePortLogic"]);
  const groups=new Map(), validators=[];
  for(const file of walk(path.join(ROOT,"RootDesk/MyDesk")).filter(file=>file.endsWith(".mlua")).sort()) {
    const name=path.basename(file,".mlua");
    if(excluded.has(name)||/^Catalog\w+RuntimeStateLogic$/.test(name))continue;
    if(!name.includes("Catalog")&&!name.endsWith("RepositoryLogic")&&!['ContentValidatorLogic','PersistenceDomainRegistryLogic'].includes(name))continue;
    const source=fs.readFileSync(file,"utf8");
    let properties=[...source.matchAll(/^\s*property\s+\w+\s+(\w+)\s*=\s*([^\r\n]+)/gm)].map(row=>[row[1],row[2]]);
    if(name==='PersistenceDomainRegistryLogic')properties=properties.filter(([key])=>key.startsWith('Cached')||['IsReady','LastErrorCode'].includes(key));
    if(!properties.length&&!source.includes('_T.'))continue;
    const ensure=/\bmethod\s+(\w+)\s+EnsureLoaded\(/.exec(source);
    const prior=ensure?source.slice(0,ensure.index).trimEnd().split(/\r?\n/).at(-1).trim():null;
    if(ensure?.[1]==='boolean'&&prior!=='@ExecSpace("ClientOnly")'&&name!=='FeatureCatalogLogic')validators.push(name);
    const synced=new Set([...source.matchAll(/@Sync\s+property\s+\w+\s+(\w+)/g)].map(row=>row[1]));
    const client=!!ensure&&prior!=='@ExecSpace("ServerOnly")';
    const relative=path.relative(path.join(ROOT,'RootDesk/MyDesk'),file).replaceAll('\\','/');
    let group='World';
    if(relative.startsWith('Character/'))group='Character';
    else if(relative.startsWith('Skill/')||relative.startsWith('Combat/'))group='Combat';
    else if(/^(Alliance|Champions|Economy|Facility|Inventory|League|Mail|Market|Objectives|Operator|Season|Settlement|Squad|Support)\//.test(relative))group='Economy';
    else if(relative.startsWith('Shared/Presentation/')||relative.startsWith('Effects/'))group='Presentation';
    else if(relative.startsWith('Shared/Persistence/')||relative.startsWith('Shared/Storage/'))group='Persistence';
    const list=groups.get(group)||[];list.push({name,properties,client,synced});groups.set(group,list);
  }
  const outputs=new Map(), all=[];
  for(const [group,owners]of groups) {
    // Keep each generated unit within the existing class/method budgets without changing those budgets.
    for(let offset=0;offset<owners.length;offset+=12) {
      const part=owners.slice(offset,offset+12),suffix=owners.length>12?String(offset/12+1):'';
      const name=`Catalog${group}${suffix}RuntimeStateLogic`;all.push({name,owners:part});
      const lines=['@Logic',`script ${name} extends Logic`,'','\t-- Generated typed catalog cache access. No account data or storage.'];
      lines.push('\t@ExecSpace("ServerOnly")','\tmethod table Capture()','\t\treturn {');
      for(const row of part)lines.push(`\t\t\t${row.name}=_MasterDataValueLogic:CopyValue({${row.properties.map(([key])=>`${key}=_${row.name}.${key}`).concat(`runtime=_${row.name}._T`).join(',')}}),`);
      lines.push('\t\t}','\tend','','\t@ExecSpace("ServerOnly")','\tmethod void Restore(table snapshot)');
      part.forEach((row,index)=>lines.push(`\t\tself:Apply${index}(snapshot.${row.name})`));lines.push('\tend','');
      lines.push('\t@ExecSpace("ServerOnly")','\tmethod void Reset()');
      part.forEach((row,index)=>lines.push(`\t\tself:Apply${index}({${row.properties.map(([key,value])=>`${key}=${value}`).concat('runtime={}').join(',')}})`));lines.push('\tend','');
      lines.push('\t@ExecSpace("ClientOnly")','\tmethod void ResetClient()');
      part.forEach((row,index)=>{if(row.client)lines.push(`\t\tself:ApplyClient${index}({${row.properties.filter(([key])=>!row.synced.has(key)).map(([key,value])=>`${key}=${value}`).concat('runtime={}').join(',')}})`);});lines.push('\tend','');
      part.forEach((row,index)=>{
        for(const client of [false,true]) {
          if(client&&!row.client)continue;
          lines.push(client?'\t@ExecSpace("ClientOnly")':'\t@ExecSpace("ServerOnly")',`\tmethod void Apply${client?'Client':''}${index}(table row)`);
          for(const [key]of row.properties)if(!client||!row.synced.has(key))lines.push(`\t\t_${row.name}.${key} = _MasterDataValueLogic:CopyValue(row.${key})`);
          lines.push(`\t\tfor key, _ in pairs(_${row.name}._T) do _${row.name}._T[key] = nil end`,`\t\tfor key, value in pairs(row.runtime or {}) do _${row.name}._T[key] = _MasterDataValueLogic:CopyValue(value) end`,'\tend','');
        }
      });
      for(let i=lines.length-1;i>=0;i--)if(/^\s*method\b/.test(lines[i]))lines.splice(i+1,0,'\t\t-- Applies only this catalog group cache; account state and native storage are untouched.');
      lines.push('end','');outputs.set(`RootDesk/MyDesk/Shared/Catalog/${name}.mlua`,lines.join('\n'));
    }
  }
  const lines=['@Logic','script CatalogRuntimeStateLogic extends Logic','','\t@ExecSpace("ServerOnly")','\tmethod table Capture()','\t\tlocal result = {}'];
  for(const {name}of all)lines.push(`\t\tfor key, value in pairs(_${name}:Capture()) do result[key] = value end`);
  lines.push('\t\treturn result','\tend','');
  for(const action of ['Restore','Reset','ResetClient']) {
    lines.push(action==='ResetClient'?'\t@ExecSpace("ClientOnly")':'\t@ExecSpace("ServerOnly")',`\tmethod void ${action}(${action==='Restore'?'table snapshot':''})`);
    for(const {name}of all)lines.push(`\t\t_${name}:${action}(${action==='Restore'?'snapshot':''})`);
    lines.push('\tend','');
  }
  lines.push('\t@ExecSpace("ServerOnly")','\tmethod table ValidateTypedOwners()');
  for(const name of validators)lines.push(`\t\tif not _${name}:EnsureLoaded() then return {ok=false,code="CATALOG_TYPED_OWNER_INVALID",owner="${name}"} end`);
  lines.push(`\t\treturn {ok=true,count=${validators.length}}`,'\tend','','end','');
  for(let i=lines.length-1;i>=0;i--)if(/^\s*method\b/.test(lines[i]))lines.splice(i+1,0,'\t\t-- Coordinates all typed catalog groups as one revision.');
  outputs.set('RootDesk/MyDesk/Shared/Catalog/CatalogRuntimeStateLogic.mlua',lines.join('\n'));
  return {outputs,owners:all.flatMap(row=>row.owners.map(owner=>owner.name)),parts:all.map(row=>row.name),validators};
}
function buildPlan() {
  const outputs=new Map(), sources=new Map(),locale=[];
  for(const file of fs.readdirSync(DATA).filter(name=>name.endsWith('.csv')&&!name.startsWith(PREFIX)&&name!==INDEX+'.csv').sort()) {
    const name=file.slice(0,-4),table=readCsv(path.join(DATA,file));
    const meta=path.join(DATA,name+'.userdataset');
    if(!fs.existsSync(meta)){if(!fs.existsSync(path.join(DATA,name+'.localedataset')))throw Error('DATASET_METADATA_MISSING:'+name);locale.push({name,sha256:sha(fs.readFileSync(path.join(DATA,file)))});continue;}
    sources.set(name,{table,text:fs.readFileSync(path.join(DATA,file),'utf8'),meta:JSON.parse(fs.readFileSync(meta,'utf8').replace(/^\uFEFF/,''))});
  }
  const manifest=sources.get('DataSetManifestData'),original=manifest.table.rows.filter(row=>!row.dataSetName.startsWith(PREFIX)&&row.dataSetName!==INDEX);
  const count=original.length+sources.size+1;
  const manifestRows=original.map(row=>({...row,minRows:row.dataSetName==='DataSetManifestData'?String(count):row.minRows}));
  for(const [name,source]of sources) {
    const declaration=original.find(row=>row.dataSetName===name);if(!declaration)throw Error('SOURCE_NOT_DECLARED:'+name);
    manifestRows.push({dataSetName:PREFIX+name,category:'COMPATIBILITY',primaryKey:declaration.primaryKey,minRows:String(name==='DataSetManifestData'?count:source.table.rows.length),cardinalityMode:'EXACT',maintainerNote:'Generated immutable deployment snapshot of '+name});
  }
  manifestRows.push({dataSetName:INDEX,category:'COMPATIBILITY',primaryKey:'logicalName',minRows:String(sources.size),cardinalityMode:'EXACT',maintainerNote:'Generated snapshot identity checksums and native visibility'});
  manifest.table={...manifest.table,rows:manifestRows};manifest.text=serializeCsv(manifest.table.headers,manifestRows,existingTextFormat(path.join(DATA,'DataSetManifestData.csv')));
  outputs.set('RootDesk/MyDesk/Data/Catalogs/DataSetManifestData.csv',manifest.text);
  const entries=[];
  for(const [name,source]of sources) {
    entries.push({name,snapshotName:PREFIX+name,rows:source.table.rows.length,columns:source.table.headers,serverOnly:source.meta.ContentProto.Json.serveronly,fingerprint:fingerprint(source.table),sha256:sha(source.text),utf8Bytes:Buffer.byteLength(source.text)});
    outputs.set(`RootDesk/MyDesk/Data/Catalogs/${PREFIX+name}.csv`,source.text);
    outputs.set(`RootDesk/MyDesk/Data/Catalogs/${PREFIX+name}.userdataset`,metadata(PREFIX+name,source.meta,source.meta.ContentProto.Json.serveronly));
  }
  const revision=sha(JSON.stringify(entries));
  const indexRows=entries.map(row=>({logicalName:row.name,snapshotName:row.snapshotName,rowCount:row.rows,columnsJson:JSON.stringify(row.columns),fingerprint:row.fingerprint,serverOnly:String(row.serverOnly),revision}));
  outputs.set(`RootDesk/MyDesk/Data/Catalogs/${INDEX}.csv`,serializeCsv(['logicalName','snapshotName','rowCount','columnsJson','fingerprint','serverOnly','revision'],indexRows));
  outputs.set(`RootDesk/MyDesk/Data/Catalogs/${INDEX}.userdataset`,metadata(INDEX,sources.values().next().value.meta,false));
  const reader='RootDesk/MyDesk/Shared/Catalog/CatalogReleasedSnapshotRepositoryLogic.mlua';
  outputs.set(reader,fs.readFileSync(path.join(ROOT,reader),'utf8').replace(/property string Revision = "[^"]*"/,`property string Revision = "${revision}"`).replace(/property integer ExpectedCount = \d+/,`property integer ExpectedCount = ${sources.size}`).replace(/property number IndexFingerprint = \d+/,`property number IndexFingerprint = ${fingerprint({headers:['logicalName','snapshotName','rowCount','columnsJson','fingerprint','serverOnly','revision'],rows:indexRows})}`));
  const state=statePlan();for(const [file,text]of state.outputs)outputs.set(file,text);
  const summary={schemaVersion:2,revision,source:'CURRENT_AUTHORED_NATIVE_DEPLOYMENT_SET',datasets:sources.size,registeredSnapshotDatasets:sources.size+1,totalRows:entries.reduce((sum,row)=>sum+row.rows,0),snapshotCsvUtf8Bytes:entries.reduce((sum,row)=>sum+row.utf8Bytes,0),validatedSourceCsvFiles:sources.size+locale.length,nativeLocaleFiles:locale,entries,runtimeOwners:state.owners,runtimeStateParts:state.parts,typedValidators:state.validators};
  outputs.set('tools/msw/fixtures/resilience/catalog_release_manifest.json',JSON.stringify(summary,null,2)+'\n');
  return {outputs,summary};
}
function main(argv) {
  const mode=parseGenerationArgs(argv,{rootDir:ROOT,liveDir:ROOT});
  const {outputs,summary}=buildPlan();
  const result=finalizeOutputs({liveDir:ROOT,outputs,mode,label:'catalog-snapshot'});
  console.log(JSON.stringify({ok:true,mode:result.mode,changed:result.changed.length,datasets:summary.datasets,registeredSnapshotDatasets:summary.registeredSnapshotDatasets,bytes:summary.snapshotCsvUtf8Bytes,revision:summary.revision}));
}
module.exports={buildPlan,statePlan,fingerprint,mix,ROOT};
if(require.main===module)main(process.argv.slice(2));
