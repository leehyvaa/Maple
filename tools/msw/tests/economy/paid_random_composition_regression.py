"""Actual server composition, policy callback and client notification; native ports only.

The host explicitly models the last Client RPC recipient argument. It does not
claim native networking, policy service behavior, Maker or live DB verification.
"""
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class PaidRandomCompositionRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ('ServerApplicationCompositionLogic', 'PaidRandomPolicyLogic'):
            self.h.load_class(name)
        self.h.load_class('CommerceShopPresentationLogic', {'NotifyPolicyChanged'})
        self.h.load_class('UIRequestWaitLogic')
        self.h.load_class('ResilienceClientMetricBridgeLogic', {'RegisterCounterPort'})
        self.h.load_class('CharacterMetaLogic', {'RegisterObservedResultPort'})
        self.h.load_class('TransferMarketApplicationLogic', {'RegisterMarketSnapshotPort'})
        self.lua = self.h.lua
        self.lua.execute('''
            callbacks, targets, clients, hooks, registrations = {}, {}, {}, {}, 0
            _OperatorCommandLogic = {
                RegisterOperatorDirectoryPort=function() registrations=registrations+1 end,
                RegisterOperatorDirectoryInvalidationPort=function() registrations=registrations+1 end,
                RegisterOperatorBulkMailPort=function() registrations=registrations+1 end}
            _OperatorPlayerDetailLogic={RegisterDirectoryAccessPort=function(_,port)
                assert(type(port.readAccessCode)=='function' and type(port.resolveReadAccessCode)=='function'
                    and type(port.isRevoked)=='function');registrations=registrations+1 end}
            _PlayerBootstrapLogic={RegisterBridgeFoundationPort=function(_,port)
                assert(type(port.Ensure)=='function' and type(port.Release)=='function')
                registrations=registrations+1 end,
                RegisterLeaveReleasePort=function(_,port)
                assert(type(port.AfterFlush)=='function')
                registrations=registrations+1 end}
            _AccountLoginHookRegistryLogic={RegisterOrdered=function(_,id,priority,callback)
                assert(id=='PAID_RANDOM_POLICY' and priority==500);hooks[id]=callback end}
            _MonetizationCatalogLogic={GetRuleInteger=function(_,key)
                return key=='PAID_RANDOM_LOGIN_PRIORITY' and 500 or 1000 end}
            _PolicyService={GetPolicyInfoForUserAsync=function(_,id,callback)
                callbacks[id]=callbacks[id] or {};table.insert(callbacks[id],callback) end}
            _UtilLogic.NewGuid=function() return 'fixture-guid' end
            _UserService={}
            _UIPresentationEventBusLogic={Publish=function(_,topic,action,payload)
                assert(topic=='COMMERCE' and payload=='')
                table.insert(clients[currentRecipient].events,action) end}
            local notify=_CommerceShopPresentationLogic.NotifyPolicyChanged
            _CommerceShopPresentationLogic.NotifyPolicyChanged=function(self,recipient)
                assert(clients[recipient]~=nil,'missing target user')
                currentRecipient=recipient;table.insert(targets,recipient)
                _UserService.LocalPlayer=clients[recipient].player
                notify(self)
            end
            function user(id)
                local bridge={invalidations=0,loads=0}
                bridge.CancelLoadRetry=function()end
                bridge.InvalidateSnapshotCache=function(self,reason)
                    assert(reason=='PAID_RANDOM_POLICY_CHANGED');self.invalidations=self.invalidations+1 end
                bridge.RequestLoadCached=function(self,request,fresh)
                    assert(request=='random-policy-fixture-guid' and fresh);self.loads=self.loads+1 end
                local player={PlayerComponent={UserId=id},GetComponent=function(_,name)
                    assert(name=='script.GameRequestBridgeComponent');return bridge end}
                clients[id]={player=player,bridge=bridge,events={}}
                return player
            end
            function begin()
                _PaidRandomPolicyLogic:OnEndPlay()
                _PaidRandomPolicyLogic:OnBeginPlay()
                _ServerApplicationCompositionLogic:OnBeginPlay()
                assert(registrations==6 and type(hooks.PAID_RANDOM_POLICY)=='function')
                assert(type(_PaidRandomPolicyLogic._T.changedPort)=='function')
            end
        ''')

    def test_startup_policy_callback_targets_only_its_user_and_runs_actual_notification(self):
        self.lua.execute('''
            local a,b=user('A'),user('B')
            begin();hooks.PAID_RANDOM_POLICY(a);hooks.PAID_RANDOM_POLICY(b)
            callbacks.A[1]({ArePaidRandomItemsRestricted=true})
            assert(#targets==1 and targets[1]=='A')
            assert(clients.A.bridge.invalidations==1 and clients.A.bridge.loads==1)
            assert(table.concat(clients.A.events,',')=='SHOP_CHANGED,POLICY_CHANGED')
            assert(clients.B.bridge.invalidations==0 and #clients.B.events==0)
            assert(_PaidRandomPolicyLogic:GetView(a).code=='PAID_RANDOM_RESTRICTED')
            callbacks.B[1]({ArePaidRandomItemsRestricted=false})
            assert(targets[2]=='B' and clients.B.bridge.loads==1)
            assert(_PaidRandomPolicyLogic:GetView(b).paidAllowed)
        ''')

    def test_replaced_account_and_world_shutdown_do_not_deliver_stale_callbacks(self):
        self.lua.execute('''
            local first=user('A');begin();hooks.PAID_RANDOM_POLICY(first)
            local replacement=user('A');hooks.PAID_RANDOM_POLICY(replacement)
            callbacks.A[1]({ArePaidRandomItemsRestricted=true})
            assert(#targets==0 and _PaidRandomPolicyLogic.Entries.A.owner==replacement)
            callbacks.A[2]({ArePaidRandomItemsRestricted=false})
            assert(#targets==1 and clients.A.bridge.loads==1)
            local b=user('B');hooks.PAID_RANDOM_POLICY(b)
            _PaidRandomPolicyLogic:OnEndPlay()
            callbacks.B[1]({ArePaidRandomItemsRestricted=true})
            assert(#targets==1 and clients.B.bridge.loads==0)
        ''')

    def test_server_registration_survives_policy_initializer_running_later(self):
        self.lua.execute('''
            local a=user('A')
            _PaidRandomPolicyLogic:OnEndPlay()
            _ServerApplicationCompositionLogic:OnBeginPlay()
            local registered=_PaidRandomPolicyLogic._T.changedPort
            _PaidRandomPolicyLogic:OnBeginPlay()
            assert(_PaidRandomPolicyLogic._T.changedPort==registered)
            hooks.PAID_RANDOM_POLICY(a)
            callbacks.A[1]({ArePaidRandomItemsRestricted=true})
            assert(#targets==1 and targets[1]=='A' and clients.A.bridge.loads==1)
            assert(_PaidRandomPolicyLogic:GetView(a).code=='PAID_RANDOM_RESTRICTED')
        ''')

    def test_server_root_role_contract_keeps_incoming_and_unrelated_boundaries_closed(self):
        script = r'''
            const assert=require('node:assert/strict');
            const path=require('node:path');
            const root=process.argv[1];
            const graph=require(path.join(root,'tools/msw/lib/dependency_graph.cjs'));
            const roles=require(path.join(root,'tools/msw/lib/audit_roles.cjs'));
            const {roleAllows}=require(path.join(root,'tools/msw/lib/audit_release_rules.cjs'));
            const ports=require(path.join(root,'tools/msw/lib/audit_ports.cjs'));
            const {collectMethodBlocks,extractSelfInjectionSupportEdges}=
                require(path.join(root,'tools/msw/lib/audit_mlua_extract.cjs'));
            const classes=graph.loadClasses(root), declared=roles.loadClassRoles();
            const contracts=roles.loadSupportContracts(), allowances=roles.loadRoleDependencies();
            assert(allowances.loaded && declared.loaded && contracts.loaded);
            const roleOf=name=>roles.effectiveRoleOf(name,declared,contracts);
            const name='ServerApplicationCompositionLogic';
            assert.deepEqual([...classes.keys()].filter(k=>roleOf(k)==='SERVER_COMPOSITION'),[name]);
            const target=classes.get(name);
            for(const dependency of target.deps)
                assert(roleAllows(allowances.map,roleOf(name),roleOf(dependency)),dependency);
            const blocks=collectMethodBlocks(target.text);
            const spaceOf=(entry,method)=>{
                const block=collectMethodBlocks(entry.text).find(b=>b.name===method);
                assert(block,method);
                const annotation=entry.text.split(/\r?\n/)[block.declarationLine-2];
                return annotation.match(/@ExecSpace\("([^"]+)"\)/)?.[1];
            };
            for(const method of ['OnBeginPlay','InstallPaidRandomPolicyPorts'])
                assert.equal(spaceOf(target,method),'ServerOnly');
            assert.equal(spaceOf(classes.get('PaidRandomPolicyLogic'),'RegisterChangedPort'),'ServerOnly');
            assert.equal(spaceOf(classes.get('CommerceShopPresentationLogic'),'NotifyPolicyChanged'),'Client');
            const coupling=graph.adjacencyOf(classes), names=new Set(classes.keys());
            for(const [caller,entry] of classes){
                for(const edge of extractSelfInjectionSupportEdges(entry.text,caller,names)){
                    const [from,to]=edge.split('->');coupling.get(from).add(to);
                }
            }
            const incoming=adj=>[...adj].filter(([from,deps])=>from!==name && deps.has(name)).map(([from])=>from);
            assert.deepEqual(incoming(coupling),[],'lower-layer root reference');
            const audit=ports.evaluatePorts({root,classes,roleOf});
            assert.deepEqual(audit.failures.filter(f=>f.includes('PaidRandomPolicyLogic:Changed') || f.includes(name)),[]);
            assert(audit.edges.includes('PaidRandomPolicyLogic->CommerceShopPresentationLogic'));
            const registration=ports.portRegistrations(name,target.text)
                .filter(p=>p.service==='PaidRandomPolicyLogic' && p.key==='Changed');
            assert.equal(registration.length,1);
            const rogue=new Map(classes);
            rogue.set('CommerceShopPresentationLogic',{...rogue.get('CommerceShopPresentationLogic'),
                text:rogue.get('CommerceShopPresentationLogic').text+
                    '\n_PaidRandomPolicyLogic:RegisterChangedPort({changed=function(userId)end})'});
            assert(ports.evaluatePorts({root,classes:rogue,roleOf}).failures
                .includes('PORT_REGISTRAR_NOT_COMPOSITION:CommerceShopPresentationLogic:PaidRandomPolicyLogic:Changed'));
            const augmented=new Map([...coupling].map(([k,v])=>[k,new Set(v)]));
            for(const edge of audit.edges){const [from,to]=edge.split('->');augmented.get(from).add(to);}
            assert.deepEqual(incoming(augmented),[],'port-hidden root reference');
            assert(!graph.stronglyConnected(augmented).some(scc=>scc.includes(name)));
            const injected=new Map([...augmented].map(([k,v])=>[k,new Set(v)]));
            injected.get('PaidRandomPolicyLogic').add(name);
            assert.equal(incoming(injected).length,1,'negative root-edge control must be detectable');
            for(const role of ['POLICY','PRESENTATION','APPLICATION','BRIDGE','CATALOG','STORAGE','DOMAIN'])
                assert(!roleAllows(allowances.map,role,'SERVER_COMPOSITION'),role+' must not reference root');
            for(const role of ['UI','UI_COMPOSITION','DOMAIN','BRIDGE_COMPOSITION'])
                assert(!roleAllows(allowances.map,'SERVER_COMPOSITION',role),'unrelated permission '+role);
            // The approved metric composition wires STORAGE's memory-only report capability.
            assert(roleAllows(allowances.map,'SERVER_COMPOSITION','STORAGE'));
            assert(roleAllows(allowances.map,'SERVER_COMPOSITION','POLICY'));
            assert(roleAllows(allowances.map,'SERVER_COMPOSITION','PRESENTATION'));
            assert(!roleAllows(allowances.map,'POLICY','PRESENTATION'),'policy cannot name presentation directly');
        '''
        completed = subprocess.run(['node', '-e', script, str(ROOT)], cwd=ROOT,
                                   capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)


if __name__ == '__main__':
    unittest.main(verbosity=2)
