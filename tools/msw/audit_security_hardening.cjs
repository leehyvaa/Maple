'use strict';
// Structural release gate. The companion Python/Lua suite executes the authored method bodies.
const fs = require('node:fs');
const path = require('node:path');
const { collectMethodBlocks, parseParams } = require('./lib/audit_mlua_extract.cjs');
const { readCsv } = require('./builders/dataset_generation_support.cjs');
const root = process.env.MSW_AUDIT_ROOT ? path.resolve(process.env.MSW_AUDIT_ROOT) : path.resolve(__dirname, '../..');
const read = p => fs.readFileSync(path.join(root,p),'utf8');
const failures = [];
function demand(value, message) { if (!value) failures.push(message); }
function walk(dir) { return fs.readdirSync(dir,{withFileTypes:true}).flatMap(e => e.isDirectory() ? walk(path.join(dir,e.name)) : [path.join(dir,e.name)]); }
function body(text,name) {
  const block=collectMethodBlocks(text).find(b=>b.name===name);
  return block ? text.split(/\r?\n/).slice(block.bodyStart,block.end).join('\n') : '';
}
const rates=readCsv(path.join(root,'RootDesk/MyDesk/Data/Catalogs/RequestRateLimitData.csv')).rows;
const rateMap=new Map(rates.map(r=>[r.functionName,r]));
demand(rateMap.size===rates.length,'duplicate RPC rate rows');
const endpoints=new Map();
for (const file of walk(path.join(root,'RootDesk/MyDesk')).filter(p=>p.endsWith('.mlua'))) {
  const source=fs.readFileSync(file,'utf8'),lines=source.split(/\r?\n/);
  for (const block of collectMethodBlocks(source)) {
    if (!lines.slice(Math.max(0,block.declarationLine-3),block.declarationLine-1).some(l=>l.includes('@ExecSpace("Server")'))) continue;
    const owner=path.basename(file,'.mlua'),text=lines.slice(block.bodyStart,block.end).join('\n');
    demand(!endpoints.has(block.name),'duplicate Server RPC name '+block.name);
    endpoints.set(block.name,owner);
    demand(source.startsWith('@Logic'),'Server RPC must live on a registered Logic: '+owner+':'+block.name);
    const spec=rateMap.get(block.name);
    demand(spec && spec.logicName===owner,'RPC rate coverage/owner mismatch: '+owner+':'+block.name);
    const params=parseParams(block.params);
    demand(params[0]?.type==='GameRequestBridgeComponent','RPC must receive an owned bridge: '+block.name);
    demand(text.includes('IsCallerBridge('),'missing first ownership guard: '+block.name);
    demand(text.includes('IsRequestEnvelope('),'missing bounded envelope guard: '+block.name);
    const call=text.search(/:(?:RunRequest|RunRequestWithLoadId|RunOperatorRequest)\s*\(/);
    demand(call>text.indexOf('IsCallerBridge(') && call>text.indexOf('IsRequestEnvelope('),'account serialization must follow ingress validation: '+block.name);
    demand(!text.slice(call).includes('senderUserId'),'reserved caller identity accessed inside deferred request: '+block.name);
    for (const param of params.filter(p=>p.type==='integer')) demand(text.includes('IsRequestInteger('+param.name+')'),'integer coercion boundary missing: '+block.name+':'+param.name);
  }
}
for (const row of rates) demand(endpoints.has(row.functionName),'stale RPC rate row: '+row.functionName);
const manifest=readCsv(path.join(root,'RootDesk/MyDesk/Data/Catalogs/DataSetManifestData.csv')).rows;
demand(Number(manifest.find(r=>r.dataSetName==='RequestRateLimitData')?.minRows)===endpoints.size,'RPC manifest cardinality mismatch');
const world=read('Global/WorldConfig.config');
for (const key of ['PlayerEntityAuthorityCheck','ServiceAuthorityCheck','RestrictedPlayerEntitySync']) demand(new RegExp('"'+key+'"\\s*:\\s*true').test(world),'disabled WorldConfig security setting: '+key);
const bridge=read('RootDesk/MyDesk/Shared/Networking/GameRequestBridgeComponent.mlua');
const caller=body(bridge,'ValidateCaller');
demand(caller.includes('SecurityReady') && caller.includes('LoadSucceeded'),'security readiness and successful hydration must gate requests');
// The Bridge bootstrap boundary moved to PlayerRequestBridgeBootstrapSupportLogic so PlayerBootstrap never
// depends on BRIDGE directly. The guarantee is unchanged: login must reach the one-time total/per-function
// registration through Ensure, and leave must release the Bridge request state through Release.
const playerBootstrap=read('RootDesk/MyDesk/Player/Application/PlayerBootstrapLogic.mlua');
const bridgeBootstrap=read('RootDesk/MyDesk/Shared/Networking/PlayerRequestBridgeBootstrapSupportLogic.mlua');
const serverComposition=read('RootDesk/MyDesk/Shared/Composition/ServerApplicationCompositionLogic.mlua');
const installFoundation=body(serverComposition,'InstallPlayerBootstrapLogicPorts');
const rateSetup=body(bridgeBootstrap,'ConfigureRateLimits');
demand(rateSetup.includes('SetTotalServerFunctionRateLimit') && rateSetup.includes('rateLimitsReady')
  && body(bridgeBootstrap,'Ensure').includes(':ConfigureRateLimits(')
  && installFoundation.includes('_PlayerBootstrapLogic:RegisterBridgeFoundationPort(')
  && installFoundation.includes('_PlayerRequestBridgeBootstrapSupportLogic:Ensure(owner)')
  && body(playerBootstrap,'EnsurePlayerFoundation').includes('self.BridgeFoundationPort.Ensure(playerEntity)')
  && body(playerBootstrap,'RegisterBridgeFoundationPort').includes('self.BridgeFoundationPort = adapter')
  && body(serverComposition,'OnBeginPlay').includes('self:InstallPlayerBootstrapLogicPorts()'),
  'total RPC budget/one-time registration missing');
const support=read('RootDesk/MyDesk/Shared/Networking/GameRequestBridgeSupportLogic.mlua');
const requestWrapper=body(support,'RunRequest');
const requestCore=body(support,'RunQueuedRequest');
demand(requestWrapper.includes('self:RunRequestWithLoadId(bridge, userId, functionName, invoke, "")')
  && body(support,'RunRequestWithLoadId').includes('self:RunQueuedRequest(bridge, userId, functionName, invoke, loadRequestId, "", "")')
  && body(support,'RunOperatorRequest').includes('self:RunQueuedRequest(bridge, userId, functionName, invoke, "", operation, requestId)')
  && requestCore.includes(':AdmitRequest(')
  && requestCore.indexOf(':AdmitRequest(')<requestCore.indexOf('self._T.requestQueues')
  && requestCore.includes(':RunAccountOperation('),'application RPC token bucket missing');
const operatorReject=body(support,'RejectQueuedOperator');
demand(operatorReject.includes(':IsCallerBridge(') && operatorReject.includes(':SendTrackedResult(')
  && operatorReject.indexOf(':IsCallerBridge(')<operatorReject.indexOf(':SendTrackedResult('),
  'operator pre-execution replies must validate the live owning bridge');
const admit=body(support,'AdmitRequest');
demand(admit.includes('spec == nil') && admit.includes('buckets.total') && admit.includes('buckets.functions'),'fallback must deny missing policy and enforce total/per-function budgets');
demand(body(playerBootstrap,'OnUserLeave').includes('self.BridgeFoundationPort.Release(playerEntity)')
  && installFoundation.includes('_PlayerRequestBridgeBootstrapSupportLogic:Release(owner)')
  && body(bridgeBootstrap,'Release').includes(':ReleaseRequestState('),'request queue/rate state must be released on leave');
const rosterSource=read('RootDesk/MyDesk/Operator/Storage/OperatorRosterStorageLogic.mlua');
const rosterDocument=body(rosterSource,'LoadDocument');
demand(rosterDocument.includes('loaded.stale == true'),'operator permissions can use stale cache');
const rosterMutation=body(rosterSource,'ApplyRoleChange');
demand(rosterMutation.includes('SECURITY_ADMIN_REQUIRED')
  && rosterMutation.includes('ApplySecurityAdminGrant')
  && rosterMutation.includes('ApplySecurityAdminRevoke')
  && rosterMutation.includes('ApplyOtherRoleChange')
  && rosterMutation.includes(':CompareAndSwap('),
  'operator governance must be revocable, dual-approved and CAS serialized');
demand(rosterSource.includes('LAST_SECURITY_ADMIN')
  && rosterSource.includes('ADMIN_APPROVAL_PENDING')
  && rosterSource.includes('ADMIN_REVOKE_APPROVAL_PENDING')
  && rosterSource.includes('pending.requestedByProfileCode')
  && body(rosterSource,'ApplySecurityAdminGrant').includes('IsActiveEntry(requester'),
  'operator admin approval must require two active administrators and protect the last administrator');
const operatorAuthorization=read('RootDesk/MyDesk/Operator/Policy/OperatorAuthorizationLogic.mlua');
demand(operatorAuthorization.includes('EnsureBootstrap(profileCode)')
  && !operatorAuthorization.includes('creatorReadFallback')
  && !operatorAuthorization.includes('return {enabled=true,capabilities='),
  'creator identity must be one-time bootstrap only');
const application=read('RootDesk/MyDesk/Market/Application/TransferMarketApplicationLogic.mlua');
const bid=body(application,'PlaceBid');
demand(bid.includes('BeginMarketBid') && !bid.includes('SpendGoldOnce'),'market bid must atomically persist durable intent');
const reconcile=body(application,'ReconcileOneBid');
demand(reconcile.includes('bid.bidRecorded ~= true') && reconcile.indexOf('ResolveMarketBid')>reconcile.indexOf('bid.bidRecorded ~= true'),'refund needs a persisted market decision');
demand(reconcile.indexOf('"ACK_BID"')>reconcile.indexOf('"MARKET_BID_RESOLVE"'),'shared receipt ACK precedes terminal local save');
// 2026-10-21: a release no longer lists the member; neither path may write the shared market.
demand(!body(application,'ReleaseCharacter').includes('ExecuteMarketCommand')
  && !body(application,'ReleaseCharacter_CommitLocal').includes('ExecuteMarketCommand'),'release must not create a market listing');
demand(!body(application,'ReconcileReleaseOutbox').includes('ExecuteMarketCommand'),'legacy release outbox is acknowledged without publishing');
const storage=read('RootDesk/MyDesk/Market/Storage/TransferMarketStorageLogic.mlua');
demand(!body(storage,'LoadState').includes('storage:SetAndWait('),'market initialization may overwrite another server');
const result={ok:failures.length===0,serverRpcs:endpoints.size,rateRows:rates.length,failures};
console.log(JSON.stringify(result,null,2));
if (!result.ok) process.exitCode=1;
