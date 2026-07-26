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
const codeblocks=walk(path.join(root,"RootDesk","MyDesk"),[".codeblock"]);
const ui=walk(path.join(root,"ui"),[".ui"]);
const datasets=walk(path.join(root,"RootDesk","MyDesk","Data"),[".userdataset"]);
const localeDatasets=walk(path.join(root,"RootDesk","MyDesk","Data"),[".localedataset"]);
const csv=walk(path.join(root,"RootDesk","MyDesk","Data"),[".csv"]);
const mswTools=walk(path.join(root,"tools","msw"),[".cjs",".js",".mjs"]);
const failures=[];

// Milestone labels are not part of the production naming contract. The only
// allowed old value is the read-time squad alias required to migrate existing saves.
const milestoneSources=[...mlua,...datasets,...localeDatasets,...csv,...mswTools];
for(const file of milestoneSources){
  const relative=path.relative(root,file).replaceAll("\\","/");
  if(/^M[12](?=[A-Z_]|$)/i.test(path.basename(file)))failures.push(`MILESTONE_PREFIX_PATH:${relative}`);
  let text=fs.readFileSync(file,"utf8");
  if(path.basename(file)==="SquadRuleCatalogLogic.mlua"){
    const prototypeAlias="squad-"+"m"+"1-default";
    text=text.replaceAll(prototypeAlias,"squad-prototype-default");
  }
  if(/(^|[^A-Za-z0-9_])m[12](?=[A-Z_]|[-_.][A-Za-z0-9_-]*|[^A-Za-z0-9_]|$)/i.test(text)){
    failures.push(`MILESTONE_PREFIX_REFERENCE:${relative}`);
  }
}

// Dataset generators/synchronizers must plan in memory and delegate every live
// mutation to the reviewed staging/publish transaction implementation.
const directWriterWhitelist=new Set(["tools/msw/dataset_generation_support.cjs"]);
for(const file of mswTools){
  const relative=path.relative(root,file).replaceAll("\\","/");
  if(!/(?:generate|generation|sync)/i.test(path.basename(file))||directWriterWhitelist.has(relative))continue;
  const text=fs.readFileSync(file,"utf8");
  const directCalls=[...text.matchAll(/\b(?:fs\s*\.\s*)?(writeFileSync|renameSync)\s*\(/g)].map(match=>match[1]);
  for(const operation of new Set(directCalls))failures.push(`GENERATOR_DIRECT_WRITE:${relative}:${operation}`);
}
const codeblockSet=new Set(codeblocks.map(file=>path.resolve(file)));
const mluaSet=new Set(mlua.map(file=>path.resolve(file)));
for(const file of mlua){
  const pair=path.resolve(file.slice(0,-".mlua".length)+".codeblock");
  if(!codeblockSet.has(pair))failures.push(`MLUA_CODEBLOCK_PAIR:${path.relative(root,file)}`);
}
for(const file of codeblocks){
  const pair=path.resolve(file.slice(0,-".codeblock".length)+".mlua");
  if(!mluaSet.has(pair))failures.push(`CODEBLOCK_MLUA_PAIR:${path.relative(root,file)}`);
}
const parseCsv=(text,label)=>{
  const rows=[];let row=[],cell="",quoted=false;
  const source=text.charCodeAt(0)===0xfeff?text.slice(1):text;
  for(let index=0;index<source.length;index+=1){
    const char=source[index];
    if(quoted){
      if(char==='"'&&source[index+1]==='"'){cell+='"';index+=1;}
      else if(char==='"')quoted=false;
      else cell+=char;
    }else if(char==='"')quoted=true;
    else if(char===','){row.push(cell);cell="";}
    else if(char==='\n'){row.push(cell);rows.push(row);row=[];cell="";}
    else if(char!=='\r')cell+=char;
  }
  if(quoted)failures.push(`CSV_UNTERMINATED_QUOTE:${label}`);
  if(cell!==""||row.length>0){row.push(cell);rows.push(row);}
  return rows;
};
const csvRows=new Map();
for(const file of csv){
  const label=path.relative(root,file);
  const rows=parseCsv(fs.readFileSync(file,"utf8"),label);
  csvRows.set(file,rows);
  if(rows.length===0){failures.push(`CSV_EMPTY:${label}`);continue;}
  const header=rows[0];
  if(header.length===0||header.some(column=>column.trim()===""))failures.push(`CSV_HEADER_EMPTY:${label}`);
  if(new Set(header).size!==header.length)failures.push(`CSV_HEADER_DUPLICATE:${label}`);
  for(let index=1;index<rows.length;index+=1){
    if(rows[index].length!==header.length)failures.push(`CSV_WIDTH:${label}:row=${index+1}:expected=${header.length}:actual=${rows[index].length}`);
  }
}

// Flat-combat positional selectors are a sunset contract. TrapData is deliberately
// outside this scan because FRONTMOST_ALLY there describes exploration order, not combat.
const combatSelectorFiles=[
  ...mlua.filter(file=>file.includes(`${path.sep}Combat${path.sep}`)),
  ...csv.filter(file=>["SkillCatalogData.csv","MonsterFullData.csv","CombatEffectData.csv"]
    .includes(path.basename(file)))
];
for(const file of combatSelectorFiles){
  const text=fs.readFileSync(file,"utf8");
  const match=text.match(/\b(?:FRONTMOST|BACKMOST|AIRBORNE)(?:_[A-Z]+)?\b/);
  if(match)failures.push(`COMBAT_POSITIONAL_SELECTOR:${path.relative(root,file)}:${match[0]}`);
}

// New spatial judgement rows must gain a real source reference. Presentation-only
// dimensions are intentionally exempt from hit judgement but remain explicit data contracts.
// When adding one, mark its note PRESENTATION: and update presentationSpatialKeys in the same change.
const spatialFile=csv.find(file=>path.basename(file)==="CombatSpatialRuleData.csv");
const weaponReachFile=csv.find(file=>path.basename(file)==="WeaponReachRuleData.csv");
const mluaText=mlua.map(file=>fs.readFileSync(file,"utf8")).join("\n");
const presentationSpatialKeys=new Set(["BODY_HEIGHT_MILLI","WEAPON_PX_PER_WORLD_UNIT"]);
if(spatialFile){
  const rows=csvRows.get(spatialFile)||[];
  const header=rows[0]||[];
  const keyIndex=header.indexOf("ruleId");
  const noteIndex=header.indexOf("note");
  for(const row of rows.slice(1)){
    const key=row[keyIndex]||"";
    const note=row[noteIndex]||"";
    const presentation=note.startsWith("PRESENTATION:");
    if(!note.startsWith("JUDGEMENT:")&&!presentation)failures.push(`SPATIAL_RULE_PURPOSE_MISSING:${key}`);
    if(presentation&&!presentationSpatialKeys.has(key))failures.push(`SPATIAL_PRESENTATION_ALLOWLIST:${key}`);
    if(!presentation&&!mluaText.includes(`"${key}"`))failures.push(`UNUSED_SPATIAL_RULE_ROW:${key}`);
  }
}
if(weaponReachFile){
  const rows=csvRows.get(weaponReachFile)||[];
  const header=rows[0]||[];
  const keyIndex=header.indexOf("weaponType");
  for(const row of rows.slice(1)){
    const weaponType=row[keyIndex]||"";
    if(weaponType!==""&&!mluaText.includes(`"${weaponType}"`)){
      failures.push(`UNUSED_SPATIAL_RULE_ROW:WeaponReachRuleData:${weaponType}`);
    }
  }
}

const bridgeFile=mlua.find(file=>path.basename(file)==="GameRequestBridgeComponent.mlua");
// Bridge RPC surface moved to GameRequestBridge*Logic @ExecSpace("Server") entry points.
const bridgeLogicFiles=mlua.filter(file=>/GameRequestBridge\w+Logic\.mlua$/.test(path.basename(file)));
let serverRpcCount=0;
for(const file of bridgeLogicFiles){
  const text=fs.readFileSync(file,"utf8");
  const methods=[...text.matchAll(/@ExecSpace\("Server"\)\s+method void (Request[A-Za-z0-9_]+)\(/g)];
  serverRpcCount+=methods.length;
  for(const [,name] of methods){
    const marker=`method void ${name}(`;
    const start=text.indexOf(marker);
    if(start<0)continue;
    const nextExec=text.indexOf("@ExecSpace",start+marker.length);
    const body=text.slice(start,nextExec>0?nextExec:text.length);
    if(!body.includes("AuthorizeMutation")&&!body.includes("AuthorizeRead")&&!body.includes("AuthorizeBootstrap")){
      failures.push(`RPC_AUTH:${path.basename(file)}:${name}`);
    }
  }
}
if(!bridgeFile)failures.push("RPC_BRIDGE_MISSING");
const bridge=bridgeFile?fs.readFileSync(bridgeFile,"utf8"):"";
const legacyComponentRpc=[...bridge.matchAll(/@ExecSpace\("Server"\)\s+method void (Request[A-Za-z0-9_]+)\(/g)];
for(const [,name] of legacyComponentRpc)failures.push(`RPC_BRIDGE_WRAPPER_REMAINING:${name}`);
for(const file of mlua){
  const t=fs.readFileSync(file,"utf8");
  if(/log(?:_error)?\([^\n]*(PayloadJson|profileCode|ProfileCode|token|seed\s*=)/.test(t))failures.push(`SENSITIVE_LOG:${path.relative(root,file)}`);
  if(/SetTimerRepeat\(/.test(t)&&!/ClearTimer\(/.test(t))failures.push(`TIMER_CLEANUP:${path.relative(root,file)}`);
  if(/["'](?:thumbnail:\/\/)?[0-9a-f]{32}["']/i.test(t))failures.push(`RUID_LITERAL:${path.relative(root,file)}`);
  if(/["']char-(?:guardian|scout|mage)["']|리온|로빈|루미|EQ_STARTER_/i.test(t))failures.push(`LEGACY_CONTENT_LITERAL:${path.relative(root,file)}`);
}
const dataSetIds=new Map();
const dataSetNames=new Set();
for(const file of datasets){
  const base=file.slice(0,-".userdataset".length);
  const label=path.relative(root,file);
  if(!fs.existsSync(base+".csv"))failures.push(`DATASET_PAIR:${label}`);
  let meta;
  try{meta=JSON.parse(fs.readFileSync(file,"utf8"));}
  catch{failures.push(`DATASET_JSON:${label}`);continue;}
  const id=meta.ContentProto?.Json?.id||"";
  const name=meta.ContentProto?.Json?.name||"";
  if(!meta.EntryKey?.startsWith("userdataset://")||id!==meta.EntryKey.slice(14)||!/^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(id))failures.push(`DATASET_META:${label}`);
  if(meta.ContentType!=="x-mod/userdataset"||meta.CoreVersion!=="26.5.0.0"||typeof meta.ContentProto?.Json?.serveronly!=="boolean")failures.push(`DATASET_CONTRACT:${label}`);
  if(name!==path.basename(base))failures.push(`DATASET_NAME:${label}:declared=${name}`);
  if(dataSetIds.has(id))failures.push(`DATASET_UUID_DUPLICATE:${label}<->${path.relative(root,dataSetIds.get(id))}`);
  else dataSetIds.set(id,file);
  if(dataSetNames.has(name))failures.push(`DATASET_DECLARED_NAME_DUPLICATE:${name}`);
  dataSetNames.add(name);
}
const localeDataSetNames=new Set();
for(const file of localeDatasets){
  const base=file.slice(0,-".localedataset".length);
  const label=path.relative(root,file);
  const dataFile=base+".csv";
  if(!fs.existsSync(dataFile)){failures.push(`LOCALE_DATASET_PAIR:${label}`);continue;}
  let meta;
  try{meta=JSON.parse(fs.readFileSync(file,"utf8"));}
  catch{failures.push(`LOCALE_DATASET_JSON:${label}`);continue;}
  const id=meta.ContentProto?.Json?.id||"";
  const name=meta.ContentProto?.Json?.name||"";
  const prefix="localedataset://";
  if(!meta.EntryKey?.startsWith(prefix)||id!==meta.EntryKey.slice(prefix.length)||!/^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(id))failures.push(`LOCALE_DATASET_META:${label}`);
  if(meta.ContentType!=="x-mod/localedataset"||meta.CoreVersion!=="26.5.0.0"||typeof meta.ContentProto?.Json?.serveronly!=="boolean")failures.push(`LOCALE_DATASET_CONTRACT:${label}`);
  if(name!==path.basename(base))failures.push(`LOCALE_DATASET_NAME:${label}:declared=${name}`);
  if(dataSetIds.has(id))failures.push(`DATASET_UUID_DUPLICATE:${label}<->${path.relative(root,dataSetIds.get(id))}`);
  else dataSetIds.set(id,file);
  if(localeDataSetNames.has(name))failures.push(`LOCALE_DATASET_DECLARED_NAME_DUPLICATE:${name}`);
  localeDataSetNames.add(name);
  const rows=csvRows.get(dataFile)||[];
  const header=rows[0]||[];
  if(header[0]!=="Key"||header[1]!=="Source"||header[2]!=="Note"||header.length<4)failures.push(`LOCALE_DATASET_COLUMNS:${label}`);
  const keys=new Set();
  for(let index=1;index<rows.length;index+=1){
    const key=rows[index][0]||"";
    if(key==="")failures.push(`LOCALE_KEY_EMPTY:${label}:row=${index+1}`);
    if((rows[index][1]||"")===""||(rows[index][2]||"")==="")failures.push(`LOCALE_METADATA_EMPTY:${label}:row=${index+1}:key=${key}`);
    if(rows[index].slice(3).some(value=>value===""))failures.push(`LOCALE_VALUE_EMPTY:${label}:row=${index+1}:key=${key}`);
    if(keys.has(key))failures.push(`LOCALE_KEY_DUPLICATE:${label}:row=${index+1}:key=${key}`);
    keys.add(key);
  }
}
const localeCsv=csv.find(file=>path.basename(file)==="LocaleData.csv");
const localeContractCsv=csv.find(file=>path.basename(file)==="ContentLocaleKeys.csv");
const localizedKeys=new Set();
const generatedUiKeys=new Set();
if(localeCsv&&localeContractCsv){
  for(const row of (csvRows.get(localeCsv)||[]).slice(1)){
    const key=row[0]||"";
    if(key!=="")localizedKeys.add(key);
    if((row[1]||"").startsWith("UI_"))generatedUiKeys.add(key);
  }
  const contractRows=csvRows.get(localeContractCsv)||[];
  const contractHeader=contractRows[0]||[];
  const keyIndex=contractHeader.indexOf("localeKey");
  if(keyIndex<0)failures.push("LOCALE_CONTRACT_COLUMN:ContentLocaleKeys:localeKey");
  else{
    const contractKeys=new Set();
    for(let index=1;index<contractRows.length;index+=1){
      const key=contractRows[index][keyIndex]||"";
      if(key!==""&&!localizedKeys.has(key))failures.push(`LOCALE_CONTRACT_MISSING:${key}`);
      if(key!=="")contractKeys.add(key);
    }
    for(const key of localizedKeys)if(!contractKeys.has(key))failures.push(`LOCALE_CONTRACT_UNREGISTERED:${key}`);
  }
}
const presentationCopyReferences=new Set();
const systemTextReferences=new Set();
for(const file of mlua){
  const text=fs.readFileSync(file,"utf8");
  for(const match of text.matchAll(/_DataService:GetTable\("([^"]+)"\)/g)){
    if(!dataSetNames.has(match[1]))failures.push(`DATASET_REFERENCE:${path.relative(root,file)}:${match[1]}`);
  }
  for(const match of text.matchAll(/_PresentationCopyCatalogLogic:Text\("([^"]+)"\)/g)){
    presentationCopyReferences.add(match[1]);
    if(!localizedKeys.has(match[1]))failures.push(`PRESENTATION_COPY_KEY_MISSING:${path.relative(root,file)}:${match[1]}`);
  }
  for(const match of text.matchAll(/_SystemTextCatalogLogic:(?:Get|Format)\("([^"]+)"/g))systemTextReferences.add(match[1]);
}
// Explicit UI locale-key columns are runtime references too. This keeps authored
// presentation rows extensible without adding a code branch for every new key.
for(const file of csv){
  const name=path.basename(file);
  if(name==="LocaleData.csv"||name==="ContentLocaleKeys.csv")continue;
  const rows=csvRows.get(file)||[];
  const header=rows[0]||[];
  const keyColumns=[];
  for(let index=0;index<header.length;index+=1){
    if(/^(?:labelKey|localeKey|titleKey|descriptionKey|textKey)$/i.test(header[index]||""))keyColumns.push(index);
  }
  for(const row of rows.slice(1))for(const index of keyColumns){
    const key=row[index]||"";
    if(!key.startsWith("ui."))continue;
    presentationCopyReferences.add(key);
    if(!localizedKeys.has(key))failures.push(`PRESENTATION_COPY_DATA_KEY_MISSING:${name}:${key}`);
  }
}
for(const key of generatedUiKeys)if(!presentationCopyReferences.has(key))failures.push(`PRESENTATION_COPY_ORPHAN:${key}`);
const systemTextCsv=csv.find(file=>path.basename(file)==="SystemTextData.csv");
if(systemTextCsv){
  const rows=csvRows.get(systemTextCsv)||[];
  const keys=new Set(rows.slice(1).map(row=>row[0]).filter(Boolean));
  for(const key of systemTextReferences)if(!keys.has(key))failures.push(`SYSTEM_TEXT_KEY_MISSING:${key}`);
  for(const key of keys)if(!systemTextReferences.has(key))failures.push(`SYSTEM_TEXT_ORPHAN:${key}`);
}
for(const file of ui){const text=fs.readFileSync(file,"utf8");if(!text.includes("ContentProto"))failures.push(`UI_WRAPPER:${path.relative(root,file)}`);}
const contentNames=["SkillCatalogData","EquipmentCatalogData","MonsterFullData","EventData","EventChoiceData","AutoDirectiveData","ContentLocaleKeys"];
for(const name of contentNames){if(!datasets.some(f=>path.basename(f)===`${name}.userdataset`)||!csv.some(f=>path.basename(f)===`${name}.csv`))failures.push(`CONTENT_DATASET:${name}`);}
const autoDirectiveCsv=csv.find(file=>path.basename(file)==="AutoDirectiveData.csv");
if(autoDirectiveCsv){
  const header=(csvRows.get(autoDirectiveCsv)||[])[0]||[];
  const expected=["directiveId","scoreProfile","target","nodeScore"];
  if(JSON.stringify(header)!==JSON.stringify(expected))failures.push(`AUTO_DIRECTIVE_SCHEMA:${header.join("|")}`);
}
const inventoryBootstrapCsv=csv.find(file=>path.basename(file)==="InventoryBootstrapData.csv");
if(!inventoryBootstrapCsv)failures.push("INVENTORY_BOOTSTRAP_MISSING:InventoryBootstrapData");
else{
  const rows=csvRows.get(inventoryBootstrapCsv)||[];
  const header=rows[0]||[];
  const expected=["recordKind","capacity"];
  if(JSON.stringify(header)!==JSON.stringify(expected))failures.push(`INVENTORY_BOOTSTRAP_SCHEMA:${header.join("|")}`);
  if(rows.length!==2)failures.push(`INVENTORY_BOOTSTRAP_ROW_COUNT:${Math.max(0,rows.length-1)}`);
  const record=rows[1]||[];
  const capacity=Number(record[1]);
  if(record[0]!=="CONFIG"||!Number.isInteger(capacity)||capacity<1){
    failures.push(`INVENTORY_BOOTSTRAP_CONFIG:${record.join("|")}`);
  }
}

// Typed dataset manifest: every project UserDataSet must be discoverable, minimally
// populated and keyed without requiring a maintainer to inspect runtime code.
const manifestFile=csv.find(file=>path.basename(file)==="DataSetManifestData.csv");
let manifestRows=0;
if(!manifestFile)failures.push("MANIFEST_MISSING:DataSetManifestData");
else{
  const rows=csvRows.get(manifestFile)||[];
  const header=rows[0]||[];
  const columns=Object.fromEntries(header.map((column,index)=>[column,index]));
  const required=["dataSetName","category","primaryKey","minRows","cardinalityMode","maintainerNote"];
  for(const column of required)if(columns[column]===undefined)failures.push(`MANIFEST_COLUMN:${column}`);
  const entries=new Map();
  const categories=new Set(["SYSTEM","BALANCE","CONTENT","ASSET","COMPATIBILITY"]);
  const cardinalityModes=new Set(["MINIMUM","EXACT"]);
  for(let index=1;index<rows.length;index+=1){
    const row=rows[index];
    if(row.length!==header.length)continue;
    const name=row[columns.dataSetName]||"";
    const category=row[columns.category]||"";
    const primaryKey=row[columns.primaryKey]||"";
    const minimumRaw=row[columns.minRows]||"";
    const cardinalityMode=row[columns.cardinalityMode]||"";
    const note=row[columns.maintainerNote]||"";
    const minimum=Number(minimumRaw);
    if(name===""||entries.has(name))failures.push(`MANIFEST_NAME:${name||`row-${index+1}`}`);
    if(!categories.has(category))failures.push(`MANIFEST_CATEGORY:${name}:${category}`);
    if(primaryKey==="")failures.push(`MANIFEST_PRIMARY_KEY_EMPTY:${name}`);
    if(!Number.isInteger(minimum)||minimum<0)failures.push(`MANIFEST_MIN_ROWS:${name}:${minimumRaw}`);
    if(!cardinalityModes.has(cardinalityMode))failures.push(`MANIFEST_CARDINALITY_MODE:${name}:${cardinalityMode}`);
    if(note.trim()==="")failures.push(`MANIFEST_NOTE_EMPTY:${name}`);
    entries.set(name,{primaryKey,minimum,cardinalityMode});

    const dataFile=csv.find(file=>path.basename(file)===`${name}.csv`);
    const metaFile=datasets.find(file=>path.basename(file)===`${name}.userdataset`);
    if(!dataFile||!metaFile){failures.push(`MANIFEST_PAIR:${name}`);continue;}
    const dataRows=csvRows.get(dataFile)||[];
    const dataHeader=dataRows[0]||[];
    const dataColumns=Object.fromEntries(dataHeader.map((column,columnIndex)=>[column,columnIndex]));
    const keys=primaryKey.split(",").map(value=>value.trim()).filter(Boolean);
    for(const key of keys)if(dataColumns[key]===undefined)failures.push(`MANIFEST_KEY_COLUMN:${name}:${key}`);
    const actual=Math.max(0,dataRows.length-1);
    if(Number.isInteger(minimum)&&cardinalityMode==="MINIMUM"&&actual<minimum){
      failures.push(`MANIFEST_ROW_COUNT:${name}:mode=MINIMUM:minimum=${minimum}:actual=${actual}`);
    }
    if(Number.isInteger(minimum)&&cardinalityMode==="EXACT"&&actual!==minimum){
      failures.push(`MANIFEST_ROW_COUNT:${name}:mode=EXACT:declared=${minimum}:actual=${actual}`);
    }
    if(keys.every(key=>dataColumns[key]!==undefined)){
      const seen=new Set();
      for(let dataIndex=1;dataIndex<dataRows.length;dataIndex+=1){
        const values=keys.map(key=>dataRows[dataIndex][dataColumns[key]]??"");
        if(values.some(value=>value===""))failures.push(`DATASET_PRIMARY_KEY_EMPTY:${name}:row=${dataIndex+1}`);
        const compound=JSON.stringify(values);
        if(seen.has(compound))failures.push(`DATASET_PRIMARY_KEY_DUPLICATE:${name}:row=${dataIndex+1}:key=${compound}`);
        seen.add(compound);
      }
    }
  }
  manifestRows=entries.size;
  const selfEntry=entries.get("DataSetManifestData");
  if(!selfEntry)failures.push("MANIFEST_SELF_MISSING:DataSetManifestData");
  if(selfEntry&&selfEntry.cardinalityMode!=="EXACT")failures.push(`MANIFEST_SELF_MODE:declared=${selfEntry.cardinalityMode}:required=EXACT`);
  if(selfEntry&&selfEntry.minimum!==manifestRows)failures.push(`MANIFEST_SELF_COUNT:declared=${selfEntry.minimum}:actual=${manifestRows}`);
  for(const file of datasets){
    if(path.basename(path.dirname(file))!=="Catalogs")continue;
    const name=path.basename(file,".userdataset");
    if(!entries.has(name))failures.push(`MANIFEST_UNREGISTERED_DATASET:${name}`);
  }
}

// Architecture guard: user-authored classes must remain an acyclic, one-way graph.
const classes=new Map();
for(const file of mlua){
  const text=fs.readFileSync(file,"utf8");
  const match=text.match(/\bscript\s+([A-Za-z0-9_]+)\s+extends\s+([A-Za-z0-9_]+)/);
  if(!match){failures.push(`CLASS_DECLARATION:${path.relative(root,file)}`);continue;}
  if(text.trim().split(/\r?\n/).at(-1)?.trim()!=="end")failures.push(`SCRIPT_TERMINATOR:${path.relative(root,file)}`);
  classes.set(match[1],{file,text,parent:match[2],deps:new Set()});
}
for(const [name,entry] of classes){
  if(classes.has(entry.parent)&&entry.parent!==name)entry.deps.add(entry.parent);
  for(const match of entry.text.matchAll(/_([A-Za-z0-9_]+(?:Logic|Component))\b/g))if(classes.has(match[1])&&match[1]!==name)entry.deps.add(match[1]);
  for(const match of entry.text.matchAll(/GetComponent\("script\.([A-Za-z0-9_]+)"\)/g))if(classes.has(match[1])&&match[1]!==name)entry.deps.add(match[1]);
}
const mutual=[];
for(const [name,entry] of classes)for(const dep of entry.deps)if(name<dep&&classes.get(dep)?.deps.has(name))mutual.push(`${name}<->${dep}`);
for(const edge of mutual)failures.push(`MUTUAL_DEPENDENCY:${edge}`);

let tarjanIndex=0;
const indices=new Map(),lowLinks=new Map(),stack=[],onStack=new Set(),scc=[];
const strongConnect=name=>{
  indices.set(name,tarjanIndex);lowLinks.set(name,tarjanIndex);tarjanIndex+=1;stack.push(name);onStack.add(name);
  for(const dep of classes.get(name).deps){
    if(!indices.has(dep)){strongConnect(dep);lowLinks.set(name,Math.min(lowLinks.get(name),lowLinks.get(dep)));}
    else if(onStack.has(dep))lowLinks.set(name,Math.min(lowLinks.get(name),indices.get(dep)));
  }
  if(lowLinks.get(name)===indices.get(name)){
    const component=[];let member;
    do{member=stack.pop();onStack.delete(member);component.push(member);}while(member!==name);
    if(component.length>1)scc.push(component.sort());
  }
};
for(const name of classes.keys())if(!indices.has(name))strongConnect(name);
for(const component of scc)failures.push(`DEPENDENCY_SCC:${component.join("->")}`);

const applicationPeerEdges=[];
const layerViolations=[];
const facadeBackReferences=[];
const forbiddenStorageDomains=new Set([
  "TransferMarketLogic","AllianceLogic","ChampionsLeagueLogic","SeasonPassEntitlementLogic",
  "FacilityLogic","GrowthLogic","ManualExplorationLogic","AutoExplorationLogic","SettlementLogic",
  "CharacterDomainLogic","CharacterMetaDomainLogic"
]);
// Compatibility facades may know their lower-level implementation modules;
// those modules must never know the facade. Keep this direction executable.
const facadeLowerLayerRules=[
  {
    facade:"MasterDataRepositoryLogic",
    matches:(name)=>new Set([
      "CalendarRuleCatalogLogic","CharacterProgressionRepositoryLogic","CharacterLifecycleCatalogLogic",
      "SkillGrowthRuleCatalogLogic","AutoExplorationPolicyCatalogLogic",
      "CombatDefinitionRepositoryLogic","DungeonContentRepositoryLogic",
      "DungeonCombatCatalogLogic","MasterDataValueLogic"
    ]).has(name)
  },
  {facade:"AllianceLogic",matches:(name)=>/^Alliance.*(?:Domain|Policy|Catalog)Logic$/.test(name)},
  {facade:"ChampionsLeagueLogic",matches:(_name,file)=>file.includes("RootDesk/MyDesk/Champions/")},
  {facade:"FacilityLogic",matches:(_name,file)=>file.includes("RootDesk/MyDesk/Facility/")},
  {facade:"HeadlessCombatLogic",matches:(_name,file)=>file.includes("RootDesk/MyDesk/Combat/HeadlessCombat")},
  {facade:"AutoExplorationLogic",matches:(_name,file)=>file.includes("RootDesk/MyDesk/Exploration/Auto/")},
  {facade:"ManualExplorationLogic",matches:(_name,file)=>/RootDesk\/MyDesk\/Exploration\/(?:Application|Domain|Presentation)\//.test(file)},
  {facade:"SkillCatalogLogic",matches:(_name,file)=>file.includes("RootDesk/MyDesk/Skill/")},
  {facade:"ExpeditionPresentationUILogic",matches:(_name,file)=>file.includes("RootDesk/MyDesk/Replay/Expedition")},
  {facade:"ExpeditionMaintenanceUILogic",matches:(name)=>new Set([
    "ExpeditionMaintenanceRosterPolicyLogic","ExpeditionMaintenanceGrowthItemPolicyLogic",
    "ExpeditionMaintenanceGrowthPolicyLogic","ExpeditionMaintenancePresenterLogic",
    "ExpeditionMaintenanceActionControllerLogic"
  ]).has(name)},
  {facade:"ExpeditionDispatchUILogic",matches:(name)=>new Set([
    "ExpeditionDispatchSelectionPolicyLogic","ExpeditionDispatchRosterPresenterLogic"
  ]).has(name)},
  {facade:"ManualExplorationUILogic",matches:(name)=>new Set([
    "ManualExplorationMapViewPolicyLogic","ManualExplorationMapPresenterLogic",
    "ManualExplorationActivityPresenterLogic","ManualExplorationRequestViewPolicyLogic"
  ]).has(name)}
];
for(const [name,entry] of classes){
  const relativeFile=path.relative(root,entry.file).replaceAll("\\","/");
  for(const rule of facadeLowerLayerRules){
    if(rule.matches(name,relativeFile)&&entry.deps.has(rule.facade))facadeBackReferences.push(`${name}->${rule.facade}`);
  }
  if(entry.text.includes("_DataService")&&!/(?:CatalogLogic|RepositoryLogic|RegistryLogic|ValidatorLogic|PolicyLogic)$/.test(name))failures.push(`DIRECT_DATA_SERVICE:${name}`);
  if(entry.text.includes("_DataStorageService")&&!/(?:StorageLogic|DBManagerComponent|SaveCoordinatorComponent)$/.test(name))failures.push(`DIRECT_DATA_STORAGE:${name}`);
  if(/UILogic$/.test(name)&&entry.text.includes("_DataService"))failures.push(`UI_DATA_SERVICE:${name}`);
  if(/UILogic$/.test(name)){
    if(/\b(?:ResultSequence|ClientSequence)\b/.test(entry.text))failures.push(`UI_RESPONSE_SEQUENCE_POLLING:${name}`);
    const lines=entry.text.split(/\r?\n/);
    for(let index=0;index<lines.length;index+=1){
      if(!/^\s*(?:method|handler)\s+/.test(lines[index]))continue;
      let previous=index-1;
      let clientOnly=false;
      while(previous>=0){
        const annotation=lines[previous].trim();
        if(annotation===""){previous-=1;continue;}
        if(!annotation.startsWith("@"))break;
        if(/@ExecSpace\("ClientOnly"\)/.test(annotation))clientOnly=true;
        previous-=1;
      }
      if(!clientOnly)failures.push(`UI_EXEC_SPACE:${name}:line=${index+1}`);
    }
  }
  {
    const lines=entry.text.split(/\r?\n/);
    for(let index=0;index<lines.length;index+=1){
      if(/^\s*--/.test(lines[index]))continue;
      if(/"(?:\\.|[^"\\])*[가-힣](?:\\.|[^"\\])*"/.test(lines[index])){
        failures.push(`CODE_TEXT_LITERAL:${name}:line=${index+1}`);
      }
    }
  }
  if(/ApplicationLogic$/.test(name)&&/(Save(?:All|Dirty)AndWait|MarkDomain(?:s)?Dirty)/.test(entry.text))failures.push(`APPLICATION_UOW_BYPASS:${name}`);
  if(/(?:DomainLogic|PolicyLogic|RulesLogic)$/.test(name)&&/(?:_EntityService|_UserService|GetComponent\()/.test(entry.text))failures.push(`DOMAIN_ENTITY_ACCESS:${name}`);
  for(const dep of entry.deps){
    if(/ApplicationLogic$/.test(name)&&/ApplicationLogic$/.test(dep))applicationPeerEdges.push(`${name}->${dep}`);
    if(/UILogic$/.test(name)&&/(?:ApplicationLogic|DomainLogic|StorageLogic)$/.test(dep))layerViolations.push(`${name}->${dep}`);
    if(/BridgeComponent$/.test(name)&&/(?:DomainLogic|StorageLogic)$/.test(dep))layerViolations.push(`${name}->${dep}`);
    if(/(?:CatalogLogic|RepositoryLogic|RegistryLogic)$/.test(name)&&/(?:ApplicationLogic|UILogic|BridgeComponent|StorageLogic)$/.test(dep))layerViolations.push(`${name}->${dep}`);
    if(/(?:DomainLogic|PolicyLogic|RulesLogic)$/.test(name)&&/(?:ApplicationLogic|UILogic|BridgeComponent|StorageLogic)$/.test(dep))layerViolations.push(`${name}->${dep}`);
    if(/StorageLogic$/.test(name)&&(/(?:ApplicationLogic|UILogic|BridgeComponent)$/.test(dep)||forbiddenStorageDomains.has(dep)))layerViolations.push(`${name}->${dep}`);
    if(/Component$/.test(name)&&!/BridgeComponent$/.test(name)&&/(?:ApplicationLogic|UILogic|BridgeComponent)$/.test(dep))layerViolations.push(`${name}->${dep}`);
  }
}
for(const edge of applicationPeerEdges)failures.push(`APPLICATION_PEER:${edge}`);
for(const edge of [...new Set(layerViolations)])failures.push(`LAYER_DIRECTION:${edge}`);
for(const edge of [...new Set(facadeBackReferences)])failures.push(`FACADE_BACK_REFERENCE:${edge}`);

// Maintainability budget: a compatibility facade may stay broad, but no class may
// silently grow back into an unreviewable God object. The limits are role-specific
// and intentionally sit just above the reviewed post-refactor architecture.
const roleOf=name=>{
  if(/UILogic$/.test(name))return "UI";
  if(/BridgeComponent$/.test(name))return "BRIDGE";
  if(/ApplicationLogic$/.test(name))return "APPLICATION";
  if(/DomainLogic$/.test(name))return "DOMAIN";
  if(/(?:PolicyLogic|RulesLogic)$/.test(name))return "POLICY";
  if(/CatalogLogic$/.test(name))return "CATALOG";
  if(/RepositoryLogic$/.test(name))return "REPOSITORY";
  if(/RegistryLogic$/.test(name))return "REGISTRY";
  if(/StorageLogic$/.test(name))return "STORAGE";
  if(/ProjectorLogic$|PresenterLogic$/.test(name))return "PRESENTATION";
  if(/DataComponent$/.test(name))return "AGGREGATE";
  if(/Component$/.test(name))return "COMPONENT";
  return "FACADE_OR_SERVICE";
};
const classBudgets={
  UI:{lines:900,methods:80},BRIDGE:{lines:1000,methods:90},APPLICATION:{lines:750,methods:45},
  DOMAIN:{lines:600,methods:35},POLICY:{lines:750,methods:65},CATALOG:{lines:850,methods:45},
  REPOSITORY:{lines:550,methods:60},REGISTRY:{lines:350,methods:25},STORAGE:{lines:500,methods:30},
  PRESENTATION:{lines:450,methods:35},AGGREGATE:{lines:500,methods:30},COMPONENT:{lines:900,methods:50},
  FACADE_OR_SERVICE:{lines:750,methods:50}
};
const classBudgetOverrides={
  ManualExplorationLogic:{lines:450,methods:70},
  AutoExplorationLogic:{lines:500,methods:75},
  SkillCatalogLogic:{lines:400,methods:55}
};
const oversized=[];
for(const [name,entry] of classes){
  const role=roleOf(name);
  const budget=classBudgetOverrides[name]||classBudgets[role];
  const lines=entry.text.split(/\r?\n/).length;
  const methods=[...entry.text.matchAll(/^\s*method\s+/gm)].length;
  if(lines>budget.lines){failures.push(`CLASS_LINE_BUDGET:${name}:role=${role}:actual=${lines}:limit=${budget.lines}`);oversized.push(name);}
  if(methods>budget.methods){failures.push(`CLASS_METHOD_BUDGET:${name}:role=${role}:actual=${methods}:limit=${budget.methods}`);oversized.push(name);}
}

const {execFileSync}=require("node:child_process");
try{
  execFileSync(process.execPath,[path.join(root,"tools","msw","combat_regression.cjs")],{cwd:root,stdio:"pipe"});
}catch(error){
  failures.push("COMBAT_REGRESSION_FAILED");
}
try{
  execFileSync(process.execPath,[path.join(root,"tools","msw","codec_sunset_status.cjs")],{cwd:root,stdio:"pipe"});
}catch(error){
  failures.push("CODEC_SUNSET_STATUS_FAILED");
}
try{
  execFileSync(process.execPath,[path.join(root,"tools","msw","weapon_reach_alignment.cjs")],{cwd:root,stdio:"pipe"});
}catch(error){
  failures.push("WEAPON_REACH_ALIGNMENT_FAILED");
}

const result={ok:failures.length===0,serverRpcCount,mluaFiles:mlua.length,codeBlockFiles:codeblocks.length,uiFiles:ui.length,userDataSets:datasets.length,localeDataSets:localeDatasets.length,csvFiles:csv.length,manifestRows,
  architecture:{classes:classes.size,edges:[...classes.values()].reduce((sum,entry)=>sum+entry.deps.size,0),mutual:mutual.length,scc:scc.length,applicationPeerEdges:applicationPeerEdges.length,layerViolations:[...new Set(layerViolations)].length,facadeBackReferences:[...new Set(facadeBackReferences)].length,oversizedClasses:[...new Set(oversized)].length},failures};
console.log(JSON.stringify(result,null,2));
if(!result.ok)process.exitCode=1;
