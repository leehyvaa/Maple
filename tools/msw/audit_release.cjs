const requestedArgs=process.argv.slice(2);
if(!requestedArgs.length||requestedArgs.includes("--help")){
  console.log("No audit runs by default. Use --code-only for the full host audit, --full for the original full profile, or explicit incremental selection. Routine live checks: tools/msw/tests/run_architecture_review.cjs --suite live");
  process.exit(0);
}
const fs=require("node:fs");
const path=require("node:path");
const {stripMluaForScan,extractDependencies}=require("./lib/audit_mlua_extract.cjs");
const {loadClassRoles,loadRoleDependencies,roleOf:roleOfRegistry}=require("./lib/audit_roles.cjs");
const {runPhase0Audit}=require("./lib/audit_phase0.cjs");
const {runMasterDataAudit}=require("./lib/audit_master_data.cjs");
const {runPollingAudit}=require("./lib/audit_polling.cjs");
const {evaluatePorts,evaluateSubranks}=require("./lib/audit_ports.cjs");
const {loadLocaleCatalog,readExpectedCoreVersion}=require("./lib/locale_catalog.cjs");
const {runLogTierAudit}=require("./lib/audit_log_tier.cjs");
const {evaluateLocaleRoutes}=require("./lib/locale_partition_contract.cjs");
const releaseRules=require("./lib/audit_release_rules.cjs");
const incrementalAudit=require("./lib/audit_release_select.cjs");
const root=process.cwd();
const codeOnly=process.argv.includes("--code-only");
const full=process.argv.includes("--full");
const incrementalArgs=requestedArgs.filter(arg=>arg!=="--code-only"&&arg!=="--full");
if(full&&(codeOnly||incrementalArgs.length))throw new Error("--full cannot be combined with another audit profile");
if(codeOnly&&incrementalArgs.length)throw new Error("--code-only is a full audit profile and cannot be combined with incremental selection");
const incrementalSelection=incrementalAudit.parseArgs(incrementalArgs);
if(incrementalSelection){
  const result=incrementalAudit.main(incrementalArgs,{rootDir:root});
  console.log(JSON.stringify(result,null,2));
  if(result.status==="FAIL_OPEN")process.exitCode=1;
  else if(result.status==="BLOCKED")process.exitCode=2;
}else{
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
for(const file of mswTools){
  const relative=path.relative(root,file).replaceAll("\\","/");
  const text=fs.readFileSync(file,"utf8");
  for(const operation of releaseRules.generatorDirectWriteOperations(relative,text)){
    failures.push(`GENERATOR_DIRECT_WRITE:${relative}:${operation}`);
  }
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
const bridgeTexts=new Map(bridgeLogicFiles.map(file=>[path.basename(file),fs.readFileSync(file,"utf8")]));
const directAuthRpcs=[];
const authorizingDispatchHelpers=releaseRules.collectAuthorizingDispatchHelpers(supportLogicText);
if(authorizingDispatchHelpers.length<1)failures.push("RPC_AUTH_DISPATCH_HELPERS_MISSING");
for(const file of bridgeLogicFiles){
  const text=bridgeTexts.get(path.basename(file));
  const methods=[...text.matchAll(/@ExecSpace\("Server"\)\s+method void (Request[A-Za-z0-9_]+)\(/g)];
  serverRpcCount+=methods.length;
  for(const [,name] of methods){
    const authorization=releaseRules.rpcAuthorizationStatus(text,name,supportLogicText,bridgeTexts);
    if(!authorization.authorized){
      failures.push(`RPC_AUTH:${path.basename(file)}:${name}`);
    }
    // Step 20 (A-7). Session 3 kept a handful of RPCs on inline Authorize* because their envelopes are
    // real branches, not boilerplate, and the plan accepted that judgement (2.5). But the reason lived
    // only in comments while the gate accepted BOTH shapes, so a new RPC could copy the inline form for
    // no reason at all and still pass. The exception is now a registered contract.
    if(authorization.direct&&!authorization.dispatch){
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
  if(releaseRules.hasRuidLiteral(relativeFile,t,packageRuidLiteralFiles))failures.push(`RUID_LITERAL:${path.relative(root,file)}`);
  if(releaseRules.hasLegacyContentLiteral(t))failures.push(`LEGACY_CONTENT_LITERAL:${path.relative(root,file)}`);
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
  const presentation=releaseRules.presentationReferencesFromMlua(text,localizedKeys);
  for(const key of presentation.references)presentationCopyReferences.add(key);
  for(const key of presentation.directKeys){
    if(!localizedKeys.has(key))failures.push(`PRESENTATION_COPY_KEY_MISSING:${path.relative(root,file)}:${key}`);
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
  const keyColumns=releaseRules.presentationLocaleKeyColumns(header);
  for(const row of rows.slice(1))for(const index of keyColumns){
    const key=row[index]||"";
    if(!key.startsWith("ui."))continue;
    presentationCopyReferences.add(key);
    if(!localizedKeys.has(key))failures.push(`PRESENTATION_COPY_DATA_KEY_MISSING:${name}:${key}`);
  }
}
// A .ui text node flagged IsLocalizationKey is localized by the engine at runtime, so its Text is a live
// reference even when no script names the key. Unflagged key-looking text is a placeholder and does not count.
{
  const { UIBuilder:ReferenceUIBuilder }=require("./builders/lib/project_ui_builder.cjs");
  const quietLog=console.log;
  for(const file of ui){
    let builder=null;
    console.log=()=>{};
    try{builder=ReferenceUIBuilder.read(file);}catch{builder=null;}finally{console.log=quietLog;}
    if(!builder)continue;
    for(const entity of builder.listEntities()){
      for(const type of ["MOD.Core.TextGUIRendererComponent","MOD.Core.TextComponent"]){
        const text=builder.getComponent(entity.path,type);
        if(text&&text.IsLocalizationKey===true&&localizedKeys.has(text.Text||""))presentationCopyReferences.add(text.Text);
      }
    }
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
for(const [name,entry] of classes){
  const relativeFile=path.relative(root,entry.file).replaceAll("\\","/");
  for(const dep of entry.deps){
    if(releaseRules.facadeBackReferenceViolation(name,relativeFile,dep))facadeBackReferences.push(`${name}->${dep}`);
  }
  if(releaseRules.directDataServiceViolation(name,entry.text))failures.push(`DIRECT_DATA_SERVICE:${name}`);
  if(releaseRules.directDataStorageViolation(name,entry.text))failures.push(`DIRECT_DATA_STORAGE:${name}`);
  if(/UILogic$/.test(name)&&entry.text.includes("_DataService"))failures.push(`UI_DATA_SERVICE:${name}`);
  if(/UILogic$/.test(name)){
    if(/\b(?:ResultSequence|ClientSequence)\b/.test(entry.text))failures.push(`UI_RESPONSE_SEQUENCE_POLLING:${name}`);
    for(const line of releaseRules.uiExecSpaceViolationLines(entry.text))failures.push(`UI_EXEC_SPACE:${name}:line=${line}`);
  }
  {
    const lines=entry.text.split(/\r?\n/);
    for(let index=0;index<lines.length;index+=1){
      if(releaseRules.codeTextLiteralViolation(lines[index])){
        failures.push(`CODE_TEXT_LITERAL:${name}:line=${index+1}`);
      }
    }
  }
  if(/ApplicationLogic$/.test(name)&&/(Save(?:All|Dirty)AndWait|MarkDomain(?:s)?Dirty)/.test(entry.text))failures.push(`APPLICATION_UOW_BYPASS:${name}`);
  if(/(?:DomainLogic|PolicyLogic|RulesLogic)$/.test(name)&&/(?:_EntityService|_UserService|GetComponent\()/.test(entry.text))failures.push(`DOMAIN_ENTITY_ACCESS:${name}`);
  for(const dep of entry.deps){
    if(releaseRules.applicationPeerViolation(name,dep))applicationPeerEdges.push(`${name}->${dep}`);
    if(releaseRules.layerDirectionViolation(name,dep))layerViolations.push(`${name}->${dep}`);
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
// Dependency-cycle plan 2026-09-27 D1: composition-root ports are callbacks, invisible to the token
// graph. Their listed service -> implementation edges join the augmented graph so a cycle routed
// through a port is still reported; unlisted registrations fail closed (lib/audit_ports.cjs).
const portAudit=evaluatePorts({root,classes,roleOf});
for(const failure of portAudit.failures)failures.push(failure);
for(const edge of portAudit.edges)addEdge(augmentedAdjacency,edge);
const subrankAudit=evaluateSubranks({root,adjacency:couplingAdjacency});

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
  if(releaseRules.supportContractStale(name,classes,roleOf,supportContracts))failures.push(`SUPPORT_CONTRACT_STALE:${name}`);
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
      if(!releaseRules.roleAllows(roleDependencyRegistry.map,role,depRole))roleDependencyViolations.push(`ROLE_DEPENDENCY:${role}->${depRole}:${name}->${dep}`);
    }
  }
  // Event-mediated role crossings. Reported separately from ROLE_DEPENDENCY because the publisher
  // holds no reference to the subscriber, so the fix is to move the subscriber or retarget the
  // topic - not to remove a direct dependency that does not exist.
  for(const edge of [...(phase0.topicEdges||[])].sort()){
    const [from,to]=edge.split("->");
    if(!classes.has(from)||!classes.has(to))continue;
    const fromRole=contractRoleOf(from),toRole=contractRoleOf(to);
    if(!releaseRules.roleAllows(roleDependencyRegistry.map,fromRole,toRole))topicRoleCrossings.push(`TOPIC_ROLE_CROSSING:${fromRole}->${toRole}:${from}->${to}`);
  }
}
for(const edge of roleDependencyViolations.sort())failures.push(edge);
const oversized=[];
for(const [name,entry] of classes){
  const role=roleOf(name);
  const budget=releaseRules.classBudget(name,role);
  if(!budget)continue;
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
let tuningFileWarnings=[];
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
      const inventory=JSON.parse(stdout.toString("utf8"));
      tuningFileWarnings=inventory.fileWarnings||[];
      const measured=inventory?.summary?.tuningNumberCandidates;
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
const regressionScripts=releaseRules.regressionScripts;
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
    const scriptArgs=/^audit_priority[12]_adoption\.cjs$/.test(script) ? ["--skip-integration"] : [];
    if(codeOnly&&script==="combat_regression.cjs")scriptArgs.push("--backend","host");
    execFileSync(process.execPath,[scriptPath,...scriptArgs],{cwd:root,stdio:"pipe"});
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
  verification:{profile:codeOnly?"code-only":"release",combatBackend:codeOnly?"host-lua54":"maker",makerEvidenceRequired:!codeOnly},
  localization:{keys:localeCatalog.entries.length,datasets:localeCatalog.datasets.length,routing:{layout:localeRoutes.layout,assigned:localeRoutes.assigned,plannedTargets:localeRoutes.plannedTargets}},
  architecture:{classes:classes.size,edges:[...classes.values()].reduce((sum,entry)=>sum+entry.deps.size,0),mutual:mutual.length,scc:scc.length,applicationPeerEdges:applicationPeerEdges.length,layerViolations:[...new Set(layerViolations)].length,facadeBackReferences:[...new Set(facadeBackReferences)].length,oversizedClasses:[...new Set(oversized)].length,
    augmentedEdges:[...augmentedAdjacency.values()].reduce((sum,deps)=>sum+deps.size,0),augmentedMutual:augmentedMutual.length,augmentedScc:augmentedScc.length,
    compositionPorts:{listed:portAudit.listed,registrations:portAudit.registrations,edges:portAudit.edges.length},subranks:{classes:subrankAudit.classes,warnings:subrankAudit.warnings.length}},
  roleDependency:{tableLoaded:roleDependencyRegistry.loaded,violations:roleDependencyViolations.length,topicRoleCrossings:topicRoleCrossings.length},
  phase0:{metrics:phase0.metrics,warningCount:phase0.warnings.length,registryLoaded:phase0.registryLoaded},
  masterData:masterData.metrics,
  hardcode:{tuningNumberCandidates,tuningCandidateBaseline},
  conventions:{fillerComments:{total:Object.values(fillerCommentCounts).reduce((sum,count)=>sum+count,0),counts:fillerCommentCounts,baselines:fillerCommentBaselines}},
  gateScripts:{wired:regressionScripts.map(([script])=>script),deferred:[...deferredGateScripts.keys()]},
  logTier:{metrics:logTier.metrics,warningCount:logTier.warnings.length},
  warnings:[...tuningFileWarnings,...phase0.warnings,...augmentedWarnings,...subrankAudit.warnings,...topicRoleCrossings,...masterData.warnings,...logTier.warnings],
  failures};
console.log(JSON.stringify(result,null,2));
if(!result.ok)process.exitCode=1;
}
