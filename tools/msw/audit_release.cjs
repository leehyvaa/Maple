const fs=require("node:fs");
const path=require("node:path");
const {stripMluaForScan,extractDependencies}=require("./lib/audit_mlua_extract.cjs");
const {loadClassRoles,loadRoleDependencies,roleOf:roleOfRegistry}=require("./lib/audit_roles.cjs");
const {runPhase0Audit}=require("./lib/audit_phase0.cjs");
const {runMasterDataAudit}=require("./lib/audit_master_data.cjs");
const {runPollingAudit}=require("./lib/audit_polling.cjs");
const {loadLocaleCatalog,readExpectedCoreVersion}=require("./lib/locale_catalog.cjs");
const {runLogTierAudit}=require("./lib/audit_log_tier.cjs");
const {evaluateLocaleRoutes}=require("./lib/locale_partition_contract.cjs");
const root=process.cwd();
const expectedCoreVersion=readExpectedCoreVersion(root);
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
// Balance run inputs are immutable copies of older tool revisions, not authored
// generator sources. Auditing them as live tools produces false direct-write
// violations and lets historical snapshots dominate the release result.
const mswTools=walk(path.join(root,"tools","msw"),[".cjs",".js",".mjs"])
  .filter(file=>!path.relative(root,file).replaceAll("\\","/").startsWith("tools/msw/balance/runs/"));
const failures=[];
const logCalls=text=>{
  const calls=[];
  const pattern=/\blog(?:_error|_warning)?\s*\(/g;
  for(const match of text.matchAll(pattern)){
    let depth=0,quote="",escaped=false,end=match.index;
    for(let index=match.index;index<text.length;index++){
      const char=text[index];
      if(quote){
        if(escaped)escaped=false;
        else if(char==="\\")escaped=true;
        else if(char===quote)quote="";
      }else if(char==='"'||char==="'")quote=char;
      else if(char==="(")depth++;
      else if(char===")"){
        depth--;
        if(depth===0){end=index+1;break;}
      }
    }
    calls.push({source:text.slice(match.index,end),index:match.index});
  }
  return calls;
};

// Milestone labels are not part of the production naming contract. The only
// allowed old value is the read-time squad alias required to migrate existing saves.
const milestoneSources=[...mlua,...datasets,...localeDatasets,...csv,...mswTools];
const milestoneTokenPattern=/(^|[^A-Za-z0-9_])m[12](?=[A-Z_]|[-_.][A-Za-z0-9_-]*|[^A-Za-z0-9_]|$)/i;
const priorityTokenPattern=/(^|[^A-Za-z0-9_])priority\d+(?=[A-Z_]|[-_.][A-Za-z0-9_-]*|[^A-Za-z0-9_]|$)/i;
// The milestone tokens are also ordinary local variable names (the monster fixtures use them
// heavily), so in source files the check only inspects string literals and comments - the places a
// milestone LABEL can actually live. Data files (CSV/JSON) are values end to end, so they are
// inspected whole.
const milestoneScanText=(file,text)=>{
  const ext=path.extname(file).toLowerCase();
  if(ext===".csv"||ext===".userdataset")return text;
  const fragments=[];
  for(const line of text.split(/\r?\n/)){
    for(const literal of line.matchAll(/"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'/g))fragments.push(literal[0]);
    const luaComment=line.indexOf("--");
    if(luaComment>=0)fragments.push(line.slice(luaComment));
    const jsComment=line.indexOf("//");
    if(jsComment>=0)fragments.push(line.slice(jsComment));
  }
  return fragments.join("\n");
};
for(const file of milestoneSources){
  const relative=path.relative(root,file).replaceAll("\\","/");
  const isToolSource=relative.startsWith("tools/msw/");
  if(/^M[12](?=[A-Z_]|$)/i.test(path.basename(file))
    || (!isToolSource && /^Priority\d+(?=[A-Z_]|$)/i.test(path.basename(file)))) {
    failures.push(`MILESTONE_PREFIX_PATH:${relative}`);
  }
  let text=fs.readFileSync(file,"utf8");
  if(path.basename(file)==="SquadRuleCatalogLogic.mlua"){
    const prototypeAlias="squad-"+"m"+"1-default";
    text=text.replaceAll(prototypeAlias,"squad-prototype-default");
  }
  const milestoneText=milestoneScanText(file,text);
  if(milestoneTokenPattern.test(milestoneText) || (!isToolSource && priorityTokenPattern.test(milestoneText))){
    failures.push(`MILESTONE_PREFIX_REFERENCE:${relative}`);
  }
}

// Dataset generators/synchronizers must plan in memory and delegate every live
// mutation to the reviewed staging/publish transaction implementation.
const directWriterWhitelist=new Set([
  "tools/msw/builders/dataset_generation_support.cjs",
  "tools/msw/builders/generate_class_roles.cjs",
  "tools/msw/builders/generate_domain_fixtures.cjs",
  // Canonical UUID binder generator writes only generated .mlua adapters and
  // their single OnBeginPlay hook; UI content remains builder-owned.
  "tools/msw/generate_priority1_view_bindings.cjs",
]);
for(const file of mswTools){
  const relative=path.relative(root,file).replaceAll("\\","/");
  // Node test fixtures write only disposable temporary inputs; they are not live-data generators.
  if(relative.startsWith("tools/msw/tests/") && /\.test\.cjs$/.test(relative))continue;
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
const presentationArenaFile=csv.find(file=>path.basename(file)==="ExpeditionPresentationRuleData.csv");
const readCsvRuleValue=(file,ruleId)=>{
  const rows=csvRows.get(file)||[];
  const header=rows[0]||[];
  const keyIndex=header.indexOf("ruleId");
  const valueIndex=header.indexOf("value");
  if(keyIndex<0||valueIndex<0)return null;
  for(const row of rows.slice(1)){
    if((row[keyIndex]||"")===ruleId)return Number(row[valueIndex]);
  }
  return null;
};
if(spatialFile&&presentationArenaFile){
  const arenaPairs=[
    ["ARENA_MIN_POSITION_MILLI","ARENA_MIN_MILLI"],
    ["ARENA_MAX_POSITION_MILLI","ARENA_MAX_MILLI"],
  ];
  for(const [spatialKey,presentationKey]of arenaPairs){
    const spatialValue=readCsvRuleValue(spatialFile,spatialKey);
    const presentationValue=readCsvRuleValue(presentationArenaFile,presentationKey);
    if(spatialValue!==presentationValue){
      failures.push(`ARENA_BOUNDS_MISMATCH:${spatialKey}=${spatialValue}:${presentationKey}=${presentationValue}`);
    }
  }
}

const bridgeFile=mlua.find(file=>path.basename(file)==="GameRequestBridgeComponent.mlua");
// Bridge RPC surface moved to GameRequestBridge*Logic @ExecSpace("Server") entry points.
const bridgeLogicFiles=mlua.filter(file=>/GameRequestBridge\w+Logic\.mlua$/.test(path.basename(file)));
let serverRpcCount=0;
// Dispatch helpers are derived, not a hand-maintained allowlist. A Dispatch* method in the support
// Logic counts as authorization only if its OWN body calls an Authorize* gate, so adding a helper
// that forgets to authorize does not silence RPC_AUTH for its callers.
const supportLogicText=(()=>{
  const f=bridgeLogicFiles.find(file=>path.basename(file)==="GameRequestBridgeSupportLogic.mlua");
  return f?fs.readFileSync(f,"utf8"):"";
})();
const directAuthRpcs=[];
const authorizingDispatchHelpers=[...supportLogicText.matchAll(/method void (Dispatch[A-Za-z0-9_]+)\(/g)]
  .filter(([,name])=>{
    const start=supportLogicText.indexOf(`method void ${name}(`);
    const next=supportLogicText.indexOf("@ExecSpace",start);
    const body=supportLogicText.slice(start,next>0?next:supportLogicText.length);
    return /self:Authorize(Mutation|Read|Bootstrap)\(/.test(body);
  })
  .map(([,name])=>`_GameRequestBridgeSupportLogic:${name}(`);
if(authorizingDispatchHelpers.length<1)failures.push("RPC_AUTH_DISPATCH_HELPERS_MISSING");
function hasAuthorizedLeafDelegation(body){
  if(!body.includes("senderUserId"))return false;
  for(const match of body.matchAll(/_GameRequestBridge([A-Za-z0-9_]+)Logic:([A-Za-z0-9_]+)\(/g)){
    const leafFile=bridgeLogicFiles.find(file=>path.basename(file)===`GameRequestBridge${match[1]}Logic.mlua`);
    if(!leafFile)continue;
    const leafText=fs.readFileSync(leafFile,"utf8");
    const marker=`method void ${match[2]}(`;
    const start=leafText.indexOf(marker);
    if(start<0)continue;
    const nextExec=leafText.indexOf("@ExecSpace",start+marker.length);
    const leafBody=leafText.slice(start,nextExec>0?nextExec:leafText.length);
    if(authorizingDispatchHelpers.some(call=>leafBody.includes(call)))return true;
    // A leaf that calls Authorize* directly in its OWN body is authorized by the same standard the
    // top-level RPC is held to. Judging the two paths differently was the bug, not the code.
    if(/Authorize(Mutation|Read|Bootstrap)\(/.test(leafBody))return true;
  }
  return false;
}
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
    const hasDirectAuthorization=body.includes("AuthorizeMutation")
      ||body.includes("AuthorizeRead")
      ||body.includes("AuthorizeBootstrap");
    const hasDispatchAuthorization=authorizingDispatchHelpers.some(call=>body.includes(call));
    const hasDelegatedAuthorization=hasAuthorizedLeafDelegation(body);
    if(!hasDirectAuthorization&&!hasDispatchAuthorization&&!hasDelegatedAuthorization){
      failures.push(`RPC_AUTH:${path.basename(file)}:${name}`);
    }
    // Step 20 (A-7). Session 3 kept a handful of RPCs on inline Authorize* because their envelopes are
    // real branches, not boilerplate, and the plan accepted that judgement (2.5). But the reason lived
    // only in comments while the gate accepted BOTH shapes, so a new RPC could copy the inline form for
    // no reason at all and still pass. The exception is now a registered contract.
    if(hasDirectAuthorization&&!hasDispatchAuthorization){
      directAuthRpcs.push(`${path.basename(file)}:${name}`);
    }
  }
}
{
  const allowlistPath=path.join(root,"tools","msw","rpc_direct_auth_allowlist.csv");
  if(!fs.existsSync(allowlistPath))failures.push("RPC_DIRECT_AUTH_ALLOWLIST_MISSING");
  else{
    const rows=parseCsv(fs.readFileSync(allowlistPath,"utf8"),"rpc_direct_auth_allowlist.csv")
      .filter(row=>row.some(cell=>cell.trim()!==""));
    const header=rows[0]||[];
    const expected=["bridgeFile","rpc","authorization","deviation","reason"];
    if(JSON.stringify(header)!==JSON.stringify(expected)){
      failures.push(`RPC_DIRECT_AUTH_ALLOWLIST_SCHEMA:${header.join("|")}`);
    }
    const allowed=new Set();
    for(const row of rows.slice(1)){
      const key=`${(row[0]||"").trim()}:${(row[1]||"").trim()}`;
      if(allowed.has(key))failures.push(`RPC_DIRECT_AUTH_ALLOWLIST_DUPLICATE:${key}`);
      allowed.add(key);
      // A row without a reason is the same as no row: it re-hides the exception in a file instead of a
      // comment. Deviation labels stay free-form on purpose, but they must be present.
      if((row[3]||"").trim()===""||(row[4]||"").trim()==="")failures.push(`RPC_DIRECT_AUTH_ALLOWLIST_REASON_EMPTY:${key}`);
    }
    for(const entry of directAuthRpcs)if(!allowed.has(entry))failures.push(`RPC_DIRECT_AUTH_UNREGISTERED:${entry}`);
    const present=new Set(directAuthRpcs);
    for(const key of allowed)if(!present.has(key))failures.push(`RPC_DIRECT_AUTH_ALLOWLIST_STALE:${key}`);
  }
}
if(!bridgeFile)failures.push("RPC_BRIDGE_MISSING");
const bridge=bridgeFile?fs.readFileSync(bridgeFile,"utf8"):"";
const legacyComponentRpc=[...bridge.matchAll(/@ExecSpace\("Server"\)\s+method void (Request[A-Za-z0-9_]+)\(/g)];
for(const [,name] of legacyComponentRpc)failures.push(`RPC_BRIDGE_WRAPPER_REMAINING:${name}`);
const packageAdoptionManifestPath=path.join(root,"tools","msw","package_adoption_manifest.json");
const packageAdoptionManifest=fs.existsSync(packageAdoptionManifestPath)
  ?JSON.parse(fs.readFileSync(packageAdoptionManifestPath,"utf8")):{};
const packageRuidLiteralFiles=new Set(packageAdoptionManifest.auditExemptions?.ruidLiteralFiles||[]);
for(const file of mlua){
  const t=fs.readFileSync(file,"utf8");
  const relativeFile=path.relative(root,file).replaceAll("\\","/");
  // `token` was matched as a bare substring, so gameplay currencies named `tokens` tripped the gate.
  // Only real secret identifiers and secret-shaped literals count as sensitive.
  const sensitiveLog=/(PayloadJson|profileCode|ProfileCode|userId|UserId|purchaseId|PurchaseId|(?:auth|session|access|refresh|bearer|csrf|Auth|Session|Access|Refresh|Bearer|Csrf)[Tt]oken|\bbearer\b|["'][0-9a-fA-F]{32,}["']|seed\s*=)/;
  for(const call of logCalls(t)){
    const sensitiveMatch=call.source.match(sensitiveLog);
    if(sensitiveMatch===null)continue;
    const line=t.slice(0,call.index).split(/\r?\n/).length;
    failures.push(`SENSITIVE_LOG:${path.relative(root,file)}:${line}:${sensitiveMatch[0]}`);
  }
  if(/SetTimerRepeat\(/.test(t)&&!/ClearTimer\(/.test(t))failures.push(`TIMER_CLEANUP:${path.relative(root,file)}`);
  if(/["'](?:thumbnail:\/\/)?[0-9a-f]{32}["']/i.test(t)&&!packageRuidLiteralFiles.has(relativeFile))failures.push(`RUID_LITERAL:${path.relative(root,file)}`);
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
  if(meta.ContentType!=="x-mod/userdataset"||meta.CoreVersion!==expectedCoreVersion||typeof meta.ContentProto?.Json?.serveronly!=="boolean")failures.push(`DATASET_CONTRACT:${label}`);
  if(name!==path.basename(base))failures.push(`DATASET_NAME:${label}:declared=${name}`);
  if(dataSetIds.has(id))failures.push(`DATASET_UUID_DUPLICATE:${label}<->${path.relative(root,dataSetIds.get(id))}`);
  else dataSetIds.set(id,file);
  if(dataSetNames.has(name))failures.push(`DATASET_DECLARED_NAME_DUPLICATE:${name}`);
  dataSetNames.add(name);
}
const localeCatalog=loadLocaleCatalog(path.join(root,"RootDesk","MyDesk","Data","Catalogs"),{rootDir:root,expectedCoreVersion});
failures.push(...localeCatalog.diagnostics);
for(const dataset of localeCatalog.datasets){
  const id=dataset.metadata.ContentProto?.Json?.id||"";
  if(dataSetIds.has(id))failures.push(`DATASET_UUID_DUPLICATE:${dataset.wrapperLabel}<->${path.relative(root,dataSetIds.get(id))}`);
  else if(id!=="")dataSetIds.set(id,dataset.wrapperPath);
}
const localeRoutes=evaluateLocaleRoutes(localeCatalog.entries,undefined,{datasetNames:localeCatalog.datasets.map(dataset=>dataset.datasetName)});
failures.push(...localeRoutes.diagnostics);
const localeCsvPaths=new Set(localeCatalog.datasets.map(dataset=>path.resolve(dataset.csvPath)));
const localeContractCsv=csv.find(file=>path.basename(file)==="ContentLocaleKeys.csv");
const localizedKeys=new Set(localeCatalog.entries.map(entry=>entry.key).filter(Boolean));
const generatedUiKeys=new Set(localeCatalog.entries.filter(entry=>(entry.row.Source||"").startsWith("UI_")).map(entry=>entry.key));
if(localeContractCsv){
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
  // Presentation keys can be selected in a controller and passed to Text()
  // later. Count exact localized ui.* literals so those dynamic dispatch paths
  // are not reported as orphaned merely because the call site uses a variable.
  for(const match of text.matchAll(/["'](ui\.[a-z0-9_.-]+)["']/gi)){
    if(localizedKeys.has(match[1]))presentationCopyReferences.add(match[1]);
  }
  for(const match of text.matchAll(/_SystemTextCatalogLogic:(?:Get|Format)\("([^"]+)"/g))systemTextReferences.add(match[1]);
}
// Explicit UI locale-key columns are runtime references too. This keeps authored
// presentation rows extensible without adding a code branch for every new key.
for(const file of csv){
  const name=path.basename(file);
  if(localeCsvPaths.has(path.resolve(file))||name==="ContentLocaleKeys.csv")continue;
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
  // MSW @Struct and enum-style package contracts legitimately omit `extends`.
  const match=text.match(/\bscript\s+([A-Za-z0-9_]+)(?:\s+extends\s+([A-Za-z0-9_]+))?/);
  if(!match){failures.push(`CLASS_DECLARATION:${path.relative(root,file)}`);continue;}
  if(text.trim().split(/\r?\n/).at(-1)?.trim()!=="end")failures.push(`SCRIPT_TERMINATOR:${path.relative(root,file)}`);
  classes.set(match[1],{file,text,parent:match[2] || "",deps:new Set()});
}
for(const [name,entry] of classes){
  if(classes.has(entry.parent)&&entry.parent!==name)entry.deps.add(entry.parent);
  const stripped=stripMluaForScan(entry.text);
  for(const dep of extractDependencies(entry.text,name,new Set(classes.keys())))entry.deps.add(dep);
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
  "TransferMarketLogic","AllianceLogic","ChampionsLeagueLogic","CommerceEntitlementLogic",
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
  {facade:"HeadlessCombatLogic",matches:(name)=>/^HeadlessCombat.+Logic$/.test(name)&&name!=="HeadlessCombatLogic"},
  {facade:"AutoExplorationLogic",matches:(_name,file)=>file.includes("RootDesk/MyDesk/Exploration/Auto/")},
  {facade:"ManualExplorationLogic",matches:(_name,file)=>/RootDesk\/MyDesk\/Exploration\/(?:Application|Domain|Presentation)\//.test(file)},
  {facade:"SkillCatalogLogic",matches:(_name,file)=>file.includes("RootDesk/MyDesk/Skill/")},
  {facade:"ExpeditionPresentationUILogic",matches:(_name,file)=>file.includes("RootDesk/MyDesk/Replay/Expedition")},
  {facade:"ExpeditionMaintenanceUILogic",matches:(name)=>new Set([
    "ExpeditionMaintenanceRosterPolicyLogic","ExpeditionMaintenanceGrowthItemPolicyLogic",
    "ExpeditionMaintenanceGrowthPolicyLogic","ExpeditionMaintenancePresenterLogic",
    "ExpeditionMaintenanceActionControllerLogic","ExpeditionMaintenanceSpecialFormationViewLogic"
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
const classRoleRegistry=loadClassRoles();
const roleOf=name=>roleOfRegistry(name,classRoleRegistry);

// R-6a: LAYER_DIRECTION and friends above match on class-name suffixes, so they never fired on
// the 76 classes that used to sit in the FACADE_OR_SERVICE fallback - the contract was enforced on
// part of the codebase only. This check reads the declared role of every class instead, so all of
// them are covered. It reports (warnings) rather than fails: the violations it surfaces are
// pre-existing and must be fixed in code, not absorbed into audit_baseline.json. Promote to
// failures once the list is empty; do not register a numeric baseline for it.
const phase0=runPhase0Audit({root,mlua,ui,classes});
for(const failure of phase0.failures)failures.push(failure);
const pollingAudit=runPollingAudit({root,classes});
for(const failure of pollingAudit.failures)failures.push(failure);

// F13-3 / F5-2: `entry.deps` is a class-token graph, so two real runtime dependencies are invisible
// to it - self-injection support edges (`_XSupportLogic:SupportY(self)`, where the callee calls back
// into the caller) and publish/subscribe topic edges (which carry no class token at all). They were
// counted in metrics but never summed into the graph, so MUTUAL/SCC/ROLE_DEPENDENCY were all
// measured on an incomplete picture.
//
// They are summed into a separate augmented graph rather than into `entry.deps`, because
// MUTUAL_DEPENDENCY and DEPENDENCY_SCC are hard failures: folding pre-existing event-mediated
// cycles into them would turn the gate red on debt that predates this work. The augmented findings
// are reported as warnings so they stay visible and must be fixed in code.
//
// Two graphs are built, because the two edge kinds mean different things:
//   couplingAdjacency  = deps + support self-injection. Knowledge coupling: the support class is
//                        handed `self` and calls back into the caller's methods, so it really does
//                        know that class. This is what the role table governs.
//   augmentedAdjacency = couplingAdjacency + topic edges. Runtime reachability: an event flows
//                        publisher -> subscriber, so control reaches the subscriber. This is what
//                        cycle detection needs.
// A publisher does not reference its subscribers - decoupling them is the whole point of the bus -
// so topic edges are deliberately kept out of ROLE_DEPENDENCY. Counting them there would report
// `SUPPORT->UI` for a class holding no reference to any UI class, and the implied fix (delete the
// bus) is the opposite of the intended design. They are not dropped: topic edges that cross a
// disallowed role pair are reported as TOPIC_ROLE_CROSSING below, and they still feed the cycle
// detection above.
const couplingAdjacency=new Map();
for(const [name,entry] of classes)couplingAdjacency.set(name,new Set(entry.deps));
const addEdge=(adjacency,edge)=>{
  const [from,to]=edge.split("->");
  if(!classes.has(from)||!classes.has(to)||from===to)return;
  adjacency.get(from).add(to);
};
for(const edge of phase0.selfInjectionEdges||[])addEdge(couplingAdjacency,edge);

const augmentedAdjacency=new Map();
for(const [name,deps] of couplingAdjacency)augmentedAdjacency.set(name,new Set(deps));
for(const edge of phase0.topicEdges||[])addEdge(augmentedAdjacency,edge);

const augmentedMutual=[];
for(const [name,deps] of augmentedAdjacency){
  for(const dep of deps){
    if(name<dep&&augmentedAdjacency.get(dep)?.has(name))augmentedMutual.push(`${name}<->${dep}`);
  }
}

// Tarjan over the augmented adjacency. Kept separate from the `entry.deps` pass above so the
// existing hard-failure contract is not disturbed.
const augmentedScc=[];
{
  let index=0;
  const indices=new Map(),lowLinks=new Map(),stack=[],onStack=new Set();
  const visit=name=>{
    indices.set(name,index);lowLinks.set(name,index);index+=1;stack.push(name);onStack.add(name);
    for(const dep of augmentedAdjacency.get(name)||[]){
      if(!indices.has(dep)){visit(dep);lowLinks.set(name,Math.min(lowLinks.get(name),lowLinks.get(dep)));}
      else if(onStack.has(dep))lowLinks.set(name,Math.min(lowLinks.get(name),indices.get(dep)));
    }
    if(lowLinks.get(name)===indices.get(name)){
      const component=[];let member;
      do{member=stack.pop();onStack.delete(member);component.push(member);}while(member!==name);
      if(component.length>1)augmentedScc.push(component.sort());
    }
  };
  for(const name of augmentedAdjacency.keys())if(!indices.has(name))visit(name);
}

const augmentedWarnings=[];
for(const edge of augmentedMutual.sort())augmentedWarnings.push(`AUGMENTED_MUTUAL_DEPENDENCY:${edge}`);
for(const component of augmentedScc)augmentedWarnings.push(`AUGMENTED_DEPENDENCY_SCC:${component.join("->")}`);

const roleDependencyRegistry=loadRoleDependencies();
const { loadSupportContracts, effectiveRoleOf }=require("./lib/audit_roles.cjs");
const supportContracts=loadSupportContracts();
const contractRoleOf=name=>effectiveRoleOf(name,classRoleRegistry,supportContracts);
for(const name of classes.keys()){
  if(roleOf(name)==="SUPPORT" && (!supportContracts.map.has(name) || supportContracts.map.get(name)==="SUPPORT"))
    failures.push(`SUPPORT_CONTRACT_MISSING:${name}`);
}
for(const [name,role] of supportContracts.map){
  if(!classes.has(name)||roleOf(name)!=="SUPPORT")failures.push(`SUPPORT_CONTRACT_STALE:${name}`);
  if(!roleDependencyRegistry.map.has(role)||role==="FIXTURE"||role==="FACADE_OR_SERVICE")
    failures.push(`SUPPORT_CONTRACT_INVALID:${name}:${role}`);
}
const roleDependencyViolations=[];
const topicRoleCrossings=[];
if(!roleDependencyRegistry.loaded)failures.push("ROLE_DEPENDENCY_TABLE_MISSING:tools/msw/role_dependencies.csv");
else{
  const declaredRoles=new Set([...classes.keys()].map(name=>roleOf(name)));
  for(const role of [...declaredRoles].sort()){
    if(!roleDependencyRegistry.map.has(role))failures.push(`ROLE_DEPENDENCY_UNDECLARED:${role}`);
  }
  // Evaluated on the coupling graph, not `entry.deps`: a role contract broken through a support
  // self-injection is broken just the same, and the token graph cannot see those edges.
  const roleAllows=(fromRole,toRole)=>{
    if(!roleDependencyRegistry.map.has(fromRole))return true;
    const allowed=roleDependencyRegistry.map.get(fromRole);
    return allowed===null||allowed.has(toRole);
  };
  for(const [name,deps] of couplingAdjacency){
    const role=contractRoleOf(name);
    for(const dep of deps){
      const depRole=contractRoleOf(dep);
      // Promoted from warning to failure on 2026-07-27, when the list reached 0. R-6a deliberately
      // reported instead of failing because the violations it first surfaced were pre-existing debt
      // and section 9.5(f) forbids covering them with a numeric baseline. They were closed in code
      // (20 -> 0 across F1..F6 plus the special-formation extraction), so the rule now holds the
      // line. A warning does not defend against regression: cf5d49c silently reverted 85 role
      // declarations and took this count 1 -> 258 while the gate stayed ok=true (section 9.4-14).
      if(!roleAllows(role,depRole))roleDependencyViolations.push(`ROLE_DEPENDENCY:${role}->${depRole}:${name}->${dep}`);
    }
  }
  // Event-mediated role crossings. Reported separately from ROLE_DEPENDENCY because the publisher
  // holds no reference to the subscriber, so the fix is to move the subscriber or retarget the
  // topic - not to remove a direct dependency that does not exist.
  for(const edge of [...(phase0.topicEdges||[])].sort()){
    const [from,to]=edge.split("->");
    if(!classes.has(from)||!classes.has(to))continue;
    const fromRole=contractRoleOf(from),toRole=contractRoleOf(to);
    if(!roleAllows(fromRole,toRole))topicRoleCrossings.push(`TOPIC_ROLE_CROSSING:${fromRole}->${toRole}:${from}->${to}`);
  }
}
for(const edge of roleDependencyViolations.sort())failures.push(edge);
const classBudgets={
  UI:{lines:900,methods:80},BRIDGE:{lines:1000,methods:90},APPLICATION:{lines:750,methods:45},
  DOMAIN:{lines:600,methods:35},POLICY:{lines:750,methods:65},CATALOG:{lines:850,methods:45},
  REPOSITORY:{lines:550,methods:60},REGISTRY:{lines:350,methods:25},STORAGE:{lines:500,methods:30},
  PRESENTATION:{lines:450,methods:35},AGGREGATE:{lines:500,methods:30},COMPONENT:{lines:900,methods:50},
  FACADE_OR_SERVICE:{lines:750,methods:50},SUPPORT:{lines:650,methods:40},LOADER:{lines:700,methods:20},
  FIXTURE:{lines:900,methods:60},VALIDATOR:{lines:700,methods:40},
  // R-6a: the FACADE_OR_SERVICE fallback is dissolved. A real compatibility facade keeps the
  // former 750/50 allowance because its job is a broad public surface over a narrow delegation
  // body; the other three are narrow by construction and get tighter limits than the fallback
  // ever imposed. FACADE_OR_SERVICE stays above only as a guard for unregistered classes.
  FACADE:{lines:750,methods:70},CODEC:{lines:450,methods:20},
  UTIL:{lines:250,methods:20},UISHELL:{lines:250,methods:20}
};
const classBudgetOverrides={
  ManualExplorationLogic:{lines:450,methods:70},
  AutoExplorationLogic:{lines:500,methods:75},
  // 7th A-2: SkillCatalogLogic was a ghost facade -- 30 of its 32 methods had zero
  // callers and were deleted, leaving OnBeginPlay + EnsureLoaded (35 lines / 2 methods).
  // The override is kept rather than dropped because dropping it would fall back to
  // CATALOG's 850/45 and thereby LOOSEN the line ceiling from the former 400. This is
  // now a ratchet: it pins the class near its measured size so the ghost surface cannot
  // silently grow back. Raise it only with a named consumer for each added method.
  SkillCatalogLogic:{lines:60,methods:6}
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

// F10-b: master/ and schemas/ had zero mentions in this gate, so the second authored data source
// sat above the CSVs with nothing checking that the two agreed. See lib/audit_master_data.cjs.
const masterData=runMasterDataAudit({root});
for(const failure of masterData.failures)failures.push(failure);

// F12-3 / TUNING_CANDIDATE_REGRESSION: Hardcode_Tuning_Exceptions.md registers a reviewed baseline
// for tuning candidates. Without a gate the document and the code drifted 85 -> 216 before anyone
// noticed, which is what made the exception list stop answering "what is a legitimate exception".
// The classifier is not duplicated here - hardcode_inventory.cjs owns it and is executed for its
// summary, so the number the gate enforces is the same number the document was written from.
const baselineFile=path.join(root,"tools","msw","audit_baseline.json");
let tuningNumberCandidates=null;
let tuningCandidateBaseline=null;
const fillerCommentPatterns=[
  ["performsDeclaredAuthority",/^\s*--\s+Performs .+ within the script's declared authority\.\s*$/],
  ["returnsCurrentCaller",/^\s*--\s+Returns .+ for the current caller\.\s*$/],
  ["returnsStateCondition",/^\s*--\s+Returns whether the current state satisfies the .+ condition\.\s*$/],
  ["buildsValidatedInput",/^\s*--\s+Builds .+ from validated input without changing authority\.\s*$/]
];
const fillerCommentCounts=Object.fromEntries(fillerCommentPatterns.map(([name])=>[name,0]));
for(const file of mlua){
  for(const line of fs.readFileSync(file,"utf8").split(/\r?\n/)){
    for(const [name,pattern] of fillerCommentPatterns){
      if(pattern.test(line))fillerCommentCounts[name]+=1;
    }
  }
}
let fillerCommentBaselines=null;
if(!fs.existsSync(baselineFile))failures.push("AUDIT_BASELINE_MISSING:tools/msw/audit_baseline.json");
else{
  let baseline=null;
  // Only `budgets` is enforced; `observed` is a re-recorded factual snapshot. See the file's note.
  try{
    const raw=JSON.parse(fs.readFileSync(baselineFile,"utf8"));
    baseline={...raw,...(raw.budgets||{})};
  }
  catch{failures.push("AUDIT_BASELINE_JSON:tools/msw/audit_baseline.json");}
  if(baseline!==null){
    tuningCandidateBaseline=baseline.tuningNumberCandidatesExFixture;
    if(!Number.isInteger(tuningCandidateBaseline)){
      failures.push(`TUNING_CANDIDATE_BASELINE_UNSET:${tuningCandidateBaseline===null?"null":String(tuningCandidateBaseline)}`);
      tuningCandidateBaseline=null;
    }
    fillerCommentBaselines=baseline.fillerCommentCounts;
    if(fillerCommentBaselines===null||typeof fillerCommentBaselines!=="object"||Array.isArray(fillerCommentBaselines)){
      failures.push("FILLER_COMMENT_BASELINE_UNSET:fillerCommentCounts");
      fillerCommentBaselines=null;
    }else{
      for(const [name] of fillerCommentPatterns){
        const measured=fillerCommentCounts[name];
        const expected=fillerCommentBaselines[name];
        if(!Number.isInteger(expected)||expected<0){
          failures.push(`FILLER_COMMENT_BASELINE_UNSET:${name}=${String(expected)}`);
          continue;
        }
        if(measured>expected){
          failures.push(`FILLER_COMMENT_REGRESSION:pattern=${name}:actual=${measured}:baseline=${expected}`);
        }
      }
    }
  }
}
{
  const inventoryScript=path.join(root,"tools","msw","inventory","hardcode_inventory.cjs");
  if(!fs.existsSync(inventoryScript))failures.push("TUNING_INVENTORY_MISSING:tools/msw/inventory/hardcode_inventory.cjs");
  else{
    const {execFileSync:runInventory}=require("node:child_process");
    try{
      const stdout=runInventory(process.execPath,[inventoryScript,"--summary"],{cwd:root,stdio:"pipe",maxBuffer:64*1024*1024});
      const measured=JSON.parse(stdout.toString("utf8"))?.summary?.tuningNumberCandidates;
      if(!Number.isInteger(measured))failures.push("TUNING_INVENTORY_REPORT:summary.tuningNumberCandidates");
      else{
        tuningNumberCandidates=measured;
        if(tuningCandidateBaseline!==null&&measured>tuningCandidateBaseline){
          failures.push(`TUNING_CANDIDATE_REGRESSION:actual=${measured}:baseline=${tuningCandidateBaseline}`);
        }
      }
    }catch(error){
      failures.push("TUNING_INVENTORY_FAILED:hardcode_inventory");
    }
  }
}

const {execFileSync}=require("node:child_process");
// Every regression script the plan section 9.3 criterion 2 requires must run here.
// personality_catalog_regression and character_generation_fingerprint were absent, so the
// gate stayed green while personality_catalog_regression failed with ENOENT. See R-4.
// R-4 (second round, 2026-07-27): audit_phase10_data and audit_canonical_dungeon_content were also
// absent from this list. audit_phase10_data had been failing for two independent reasons - a stale
// EquipmentCatalogData header list and a real SkillVisualData drift - and the gate stayed green the
// whole time. That is the same structure R-4 already fixed once for personality_catalog_regression,
// so every audit_*/*_regression entry point in tools/msw root now runs here. Adding a new one
// without wiring it is what makes a red script invisible.
const regressionScripts=[
  ["architecture_contract_regression.cjs","ARCHITECTURE_CONTRACT_REGRESSION_FAILED"],

  ["audit_security_hardening.cjs","SECURITY_HARDENING_AUDIT_FAILED"],
  ["dataset_generation_regression.cjs","DATASET_GENERATION_REGRESSION_FAILED"],
  ["locale_catalog_regression.cjs","LOCALE_CATALOG_REGRESSION_FAILED"],
  ["combat_regression.cjs","COMBAT_REGRESSION_FAILED"],
  ["combat_defeat_regression.cjs","COMBAT_DEFEAT_REGRESSION_FAILED"],
  ["character_generation_fingerprint.cjs","CHARACTER_GENERATION_FINGERPRINT_FAILED"],
  ["personality_catalog_regression.cjs","PERSONALITY_CATALOG_REGRESSION_FAILED"],
  ["codec_sunset_status.cjs","CODEC_SUNSET_STATUS_FAILED"],
  ["codec_rewrite_completion.cjs","CODEC_REWRITE_COMPLETION_FAILED"],
  ["weapon_reach_alignment.cjs","WEAPON_REACH_ALIGNMENT_FAILED"],
  ["audit_phase10_data.cjs","PHASE10_DATA_AUDIT_FAILED"],
  ["audit_avatar_motion_contract.cjs","AVATAR_MOTION_CONTRACT_AUDIT_FAILED"],
  ["audit_worldshop_entitlement_adapter.cjs","WORLDSHOP_ENTITLEMENT_ADAPTER_AUDIT_FAILED"],
  ["audit_canonical_dungeon_content.cjs","CANONICAL_DUNGEON_CONTENT_AUDIT_FAILED"],
  ["audit_weapon_sources.cjs","WEAPON_SOURCE_AUDIT_FAILED"],
  ["weapon_launch_regression.cjs","WEAPON_LAUNCH_REGRESSION_FAILED"],
  ["audit_skill_sources.cjs","SKILL_SOURCE_AUDIT_FAILED"],
  ["audit_skill_presentation_coverage.cjs","SKILL_PRESENTATION_COVERAGE_AUDIT_FAILED"],
  ["audit_builder_header_drift.cjs","BUILDER_HEADER_DRIFT_AUDIT_FAILED"],
  // Deleting a method while a self-call to it survives is not a build error in mlua - it is an
  // LIA-1115 Info among hundreds and an LEA-2011 at runtime. It shipped that way twice.
  ["audit_self_call_resolution.cjs","SELF_CALL_RESOLUTION_AUDIT_FAILED"],
  ["exploration_node_layout_regression.cjs","EXPLORATION_NODE_LAYOUT_REGRESSION_FAILED"],
  ["dimensional_invasion_regression.cjs","DIMENSIONAL_INVASION_REGRESSION_FAILED"],
  ["rival_symmetry_ai_regression.cjs","RIVAL_SYMMETRY_AI_REGRESSION_FAILED"],
  ["audit_ui_qa.cjs","UI_QA_AUDIT_FAILED"],
  ["audit_ui_motion_input.cjs","UI_MOTION_INPUT_AUDIT_FAILED"],
  ["audit_localization.cjs","LOCALIZATION_AUDIT_FAILED"],
  ["audit_priority1_adoption.cjs","PRIORITY1_ADOPTION_AUDIT_FAILED"],
  ["audit_priority2_adoption.cjs","PRIORITY2_ADOPTION_AUDIT_FAILED"],
  ["audit_magic_engraving.cjs","MAGIC_ENGRAVING_AUDIT_FAILED"]
];
// Structural guard against the recurrence itself: every gate entry point sitting in tools/msw root
// must either run above or be listed here with a reason. Without this, "wired it in" stays a habit
// rather than a contract, and the next unwired script is invisible again in exactly the same way.
// Empty on purpose: every gate entry point in tools/msw root currently runs above. Add an entry here
// only with a reason, and remove it in the same change that makes the script pass.
const deferredGateScripts=new Map([]);
{
  const wired=new Set(regressionScripts.map(([script])=>script));
  for(const file of fs.readdirSync(path.join(root,"tools","msw"),{withFileTypes:true})){
    if(!file.isFile()||!file.name.endsWith(".cjs"))continue;
    if(file.name==="audit_release.cjs")continue;
    // _completion.cjs added for W13: codec_rewrite_completion.cjs measures legacy-codec rewrite
    // ratio and would otherwise sit outside every suffix below, i.e. be silently unwired - the
    // exact failure mode this block exists to prevent.
    if(!/^audit_|_regression\.cjs$|_fingerprint\.cjs$|_status\.cjs$|_alignment\.cjs$|_completion\.cjs$/.test(file.name))continue;
    if(wired.has(file.name)||deferredGateScripts.has(file.name))continue;
    failures.push(`GATE_SCRIPT_UNWIRED:${file.name}`);
  }
}
for(const [script,failureCode] of regressionScripts){
  const scriptPath=path.join(root,"tools","msw",script);
  if(!fs.existsSync(scriptPath)){failures.push(`REGRESSION_SCRIPT_MISSING:${script}`);continue;}
  try{
    execFileSync(process.execPath,[scriptPath, ...(/^audit_priority[12]_adoption\.cjs$/.test(script) ? ["--skip-integration"] : [])],{cwd:root,stdio:"pipe"});
  }catch(error){
    failures.push(failureCode);
  }
}

// Log tier coverage (plan step 18 / A-10). Reported as warnings, not failures: the first slice
// guarded calls inside already-guarded files and moved coverage by ~0 (§2.2), so the point of the
// check is to stop the NEXT unguarded hot-path concatenation from landing invisibly. Promotion to
// failure waits until the coverage work itself is finished, per the plan.
const logTier=runLogTierAudit(root);

const result={ok:failures.length===0,serverRpcCount,mluaFiles:mlua.length,codeBlockFiles:codeblocks.length,uiFiles:ui.length,userDataSets:datasets.length,localeDataSets:localeDatasets.length,csvFiles:csv.length,manifestRows,
  localization:{keys:localeCatalog.entries.length,datasets:localeCatalog.datasets.length,routing:{layout:localeRoutes.layout,assigned:localeRoutes.assigned,plannedTargets:localeRoutes.plannedTargets}},
  architecture:{classes:classes.size,edges:[...classes.values()].reduce((sum,entry)=>sum+entry.deps.size,0),mutual:mutual.length,scc:scc.length,applicationPeerEdges:applicationPeerEdges.length,layerViolations:[...new Set(layerViolations)].length,facadeBackReferences:[...new Set(facadeBackReferences)].length,oversizedClasses:[...new Set(oversized)].length,
    augmentedEdges:[...augmentedAdjacency.values()].reduce((sum,deps)=>sum+deps.size,0),augmentedMutual:augmentedMutual.length,augmentedScc:augmentedScc.length},
  roleDependency:{tableLoaded:roleDependencyRegistry.loaded,violations:roleDependencyViolations.length,topicRoleCrossings:topicRoleCrossings.length},
  phase0:{metrics:phase0.metrics,warningCount:phase0.warnings.length,registryLoaded:phase0.registryLoaded},
  masterData:masterData.metrics,
  hardcode:{tuningNumberCandidates,tuningCandidateBaseline},
  conventions:{fillerComments:{total:Object.values(fillerCommentCounts).reduce((sum,count)=>sum+count,0),counts:fillerCommentCounts,baselines:fillerCommentBaselines}},
  gateScripts:{wired:regressionScripts.map(([script])=>script),deferred:[...deferredGateScripts.keys()]},
  logTier:{metrics:logTier.metrics,warningCount:logTier.warnings.length},
  warnings:[...phase0.warnings,...augmentedWarnings,...topicRoleCrossings,...masterData.warnings,...logTier.warnings],
  failures};
console.log(JSON.stringify(result,null,2));
if(!result.ok)process.exitCode=1;
