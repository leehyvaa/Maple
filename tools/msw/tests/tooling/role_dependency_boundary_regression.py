"""Exercise the moved boundaries, startup order and compatibility calls without native storage."""
import sys
import unittest
import csv
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class RoleDependencyBoundaryRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()

    def test_action_metadata_preserves_explicit_and_live_fallback_identity(self):
        self.h.lua.execute('''
            local live={id='live'}; local captured={id='queued'}
            local source={resolvingSkill=live}
            local policy=_CombatActionMetadataPolicyLogic
            assert(policy:GetActionSkill(source,{actionSkill=captured})==captured)
            assert(policy:GetActionSkill(source,{})==live)
            assert(policy:GetActionSkill(source,nil)==live)
            assert(source.resolvingSkill==live)
            assert(next(policy:GetActionSkill({},{}))==nil)
        ''')

    def test_shared_batch_io_keeps_container_payload_and_raw_result_identity(self):
        self.h.lua.execute('''
            local pages={nativePages=true}; local saved={'part1'}
            local keys={'part1','part2'}; local values={part1='one',part2='two'}
            local reads,writes,selected=0,0,''
            local storage={BatchGetAndWait=function(_,actual)
                assert(actual==keys) reads=reads+1 return 0,pages
            end, BatchSetAndWait=function(_,actual)
                assert(actual==values) writes=writes+1 return 1000006,saved
            end}
            _DataStorageService={GetGlobalDataStorage=function(_,name)
                assert(name=='season') selected='GLOBAL' return storage
            end,GetUserDataStorage=function(_,profile)
                assert(profile=='profile') selected='USER' return storage
            end}
            local io=_SharedStorageBatchLogic
            local read=io:ReadGlobal('season',keys)
            assert(read.code==0 and read.pages==pages and reads==1 and selected=='GLOBAL')
            local global=io:Write('season','',values)
            assert(global.code==1000006 and global.successKeys==saved and writes==1 and selected=='GLOBAL')
            local user=io:Write('season','profile',values)
            assert(user.code==1000006 and user.successKeys==saved and writes==2 and selected=='USER')
            assert(values.part1=='one' and values.part2=='two')
        ''')

    def test_application_compatibility_preserves_arguments_and_result_identity(self):
        self.h.load_class('ExplorationSettlementServiceLogic', {'AutoEnvelope'})
        self.h.load_class('ExplorationSettlementApplicationLogic', {'AutoEnvelope', 'ClaimManual'})
        self.h.lua.execute('''
            local expected={ok=true,code='SAVED',version=7}
            local owner={}
            local calls=0
            _ExplorationSettlementServiceLogic.ClaimManual=function(_,e,p,r,v,a)
                assert(e==owner and p=='profile' and r=='run' and v==12 and a=='action')
                calls=calls+1 return expected
            end
            assert(_ExplorationSettlementApplicationLogic:ClaimManual(owner,'profile','run',12,'action')==expected)
            assert(calls==1)
            local envelope=_ExplorationSettlementApplicationLogic:AutoEnvelope({ok=true,code='OK',job={version=7}},'payload')
            assert(envelope.ok and envelope.version==7 and envelope.payloadJson=='payload')
        ''')

    def test_bootstrap_adapter_repairs_existing_players_independent_of_start_order(self):
        self.h.lua.execute('''
            local boot=_PlayerBootstrapLogic
            local first,second={Id='a'},{Id='b'}
            _UserService.UserEntities.Values={first,second}
            local repaired,ensured,released=0,0,0
            boot.EnsurePlayerFoundation=function(_,e)
                assert(e==first or e==second)
                repaired=repaired+1
                assert(boot.BridgeFoundationPort.Ensure(e))
            end
            boot:RegisterBridgeFoundationPort({Ensure=function() ensured=ensured+1 return true end,
                Release=function()released=released+1 end})
            assert(repaired==2 and ensured==2)
            boot.BridgeFoundationPort.Release(first)
            assert(released==1)
            boot:OnEndPlay()
            assert(boot.BridgeFoundationPort==nil)
        ''')

    def test_operator_composition_survives_dispatcher_begin_play(self):
        self.h.load_class('OperatorCommandLogic', {'OnBeginPlay'})
        self.h.lua.execute('''
            _OperatorDataExplorerLogic={Run=function(_,user,tokens) return {ok=true,user=user,token=tokens[2]} end}
            _OperatorBulkMailLogic={Execute=function(_,user,tokens) return {ok=true,user=user,token=tokens[2]} end}
            local root=_ServerApplicationCompositionLogic
            local command=_OperatorCommandLogic
            root:InstallOperatorCommandLogicPorts()
            command:OnBeginPlay()
            local a=command.ServerHandlers.ACCOUNT_DIRECTORY({'directory','x'},'user')
            local b=command.ServerHandlers.OPS_BULK_MAIL({'bulk','y'},'user')
            assert(a.user=='user' and a.token=='x' and b.user=='user' and b.token=='y')
            root:InstallOperatorCommandLogicPorts()
            assert(command.ServerHandlers.ACCOUNT_DIRECTORY({'directory','z'},'user').token=='z')
        ''')

    def test_native_leave_handlers_release_only_their_own_transient_state(self):
        read_text = Path.read_text
        def handlers_as_methods(path, *args, **kwargs):
            return read_text(path, *args, **kwargs).replace('handler HandleUserLeave(', 'method void HandleUserLeave(')
        with patch.object(Path, 'read_text', handlers_as_methods):
            for name in ['DialogFlowLogic', 'OperatorPlayerDetailLogic', 'OperatorPlayerDirectoryLogic']:
                self.h.load_class(name)
        self.h.lua.execute('''
            _DialogFlowLogic.SessionsByUserId={departed={},other={}}
            _OperatorPlayerDetailLogic.Snapshots={departed={},other={}}
            _OperatorPlayerDirectoryLogic.Queries={departed={},other={}}
            _OperatorPlayerDirectoryLogic.NextScanAt={departed=10,other=20}
            _OperatorPlayerDirectoryLogic.PendingSummaries={durable={}}
            local event={UserId='departed'}
            _DialogFlowLogic:HandleUserLeave(event)
            _OperatorPlayerDetailLogic:HandleUserLeave(event)
            _OperatorPlayerDirectoryLogic:HandleUserLeave(event)
            assert(_DialogFlowLogic.SessionsByUserId.departed==nil and _DialogFlowLogic.SessionsByUserId.other~=nil)
            assert(_OperatorPlayerDetailLogic.Snapshots.departed==nil and _OperatorPlayerDetailLogic.Snapshots.other~=nil)
            assert(_OperatorPlayerDirectoryLogic.Queries.departed==nil and _OperatorPlayerDirectoryLogic.NextScanAt.departed==nil)
            assert(_OperatorPlayerDirectoryLogic.NextScanAt.other==20 and _OperatorPlayerDirectoryLogic.PendingSummaries.durable~=nil)
        ''')

    def test_diagnostic_limits_are_detached_and_reinstalled_from_cached_catalog(self):
        self.h.lua.execute('''
            local diag=_DiagnosticLogLogic
            local catalog=_OperationsPolicyCatalogLogic
            diag.PolicyRules=nil
            assert(not pcall(function()diag:GetPolicy()end))
            assert(catalog:EnsureLoaded())
            local limits=diag:GetPolicy()
            assert(limits~=catalog.Rules and limits.DIAGNOSTIC_CHANNEL_BUDGET==catalog.Rules.DIAGNOSTIC_CHANNEL_BUDGET)
            local saved=limits.DIAGNOSTIC_CHANNEL_BUDGET
            catalog.Rules.DIAGNOSTIC_CHANNEL_BUDGET=saved+1
            assert(limits.DIAGNOSTIC_CHANNEL_BUDGET==saved)
            assert(not pcall(function()diag:InstallPolicy({DIAGNOSTIC_CHANNEL_BUDGET=0})end))
            assert(diag:GetPolicy()==limits)
        ''')

    def test_shell_uses_widget_descriptor_to_avoid_double_press_feedback(self):
        self.h.load_class('UICompoundButtonStyleLogic', {'GetPressMotionOwnerTypeName'})
        self.h.load_class('UIInteractionFeedbackLogic', {'Classify', 'HasWord'})
        self.h.lua.execute('''
            local shell=_UIInteractionFeedbackLogic
            local widget={Path='/ui/Test',Name='Confirm',GetComponent=function(_,name)
                assert(name=='script.UICompoundButton') return {} end}
            assert(shell:Classify(widget)=='NONE')
            local ordinary={Path='/ui/Test',Name='Confirm',GetComponent=function() return nil end}
            assert(shell:Classify(ordinary)=='UI_CLICK_PRIMARY')
        ''')

    def test_resource_catalog_rejects_owner_slot_collisions_and_resolves_theme_snapshots(self):
        self.h.load_class('PresentationAssetCatalogLogic', {'LoadPresentationAssetEntries', 'IsPlainRuid'})
        self.h.load_class('HubThemeCatalogLogic')
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv').open(encoding='utf-8-sig', newline='') as stream:
            rows = list(csv.DictReader(stream))
        self.h.lua.globals().authoredAssets = self.h.lua.table_from({
            'GetRowCount': lambda _: len(rows),
            'GetCell': lambda _, row, key: rows[row - 1].get(key, ''),
        })
        self.h.lua.execute('''
            local assets=_PresentationAssetCatalogLogic
            local result=assets:LoadPresentationAssetEntries(authoredAssets)
            assert(result.ok)
            assets.GetRuid=function(_,key) return assert(result.entries[key],key).ruid end
            local groups=_HubThemeCatalogLogic:GetGroups()
            assert(#groups==10 and #groups[1].rows>0)
            local function inspect(value)
                for _,v in pairs(value) do
                    if type(v)=='table' then inspect(v)
                    elseif type(v)=='string' then assert(string.sub(v,1,6)~='asset:') end
                end
            end
            inspect(groups)
            local raw=authoredAssets
            local collided={GetRowCount=function()return 2 end,
                GetCell=function(_,row,key)return raw:GetCell(1,key) end}
            assert(not assets:LoadPresentationAssetEntries(collided).ok)
        ''')

    def test_season_parts_keep_partial_failure_missing_part_and_maker_contracts(self):
        self.h.load_class('ChampionsSeasonPartStorageLogic')
        self.h.load_class('SharedEndgameStorageSupportLogic', {'SupportWriteSeasonParts', 'SupportReadSeasonParts'})
        self.h.lua.execute('''
            local support=_SharedEndgameStorageSupportLogic
            local maker={}
            assert(support:SupportWriteSeasonParts('season',false,maker,{a='one',b='two'}).ok)
            assert(support:SupportReadSeasonParts('season',false,maker,{'a','b'}).values.b=='two')
            assert(support:SupportReadSeasonParts('season',false,maker,{'missing'}).code=='SEASON_PART_MISSING')
            local calls=0
            _DataStorageService={GetGlobalDataStorage=function(_,name)
                assert(name=='season')
                return {BatchSetAndWait=function(_,values)
                    calls=calls+1 assert(values.a=='one' and values.b=='two')
                    return 1000006,{'a'}
                end}
            end}
            local result=support:SupportWriteSeasonParts('season',true,{}, {a='one',b='two'})
            assert(not result.ok and result.code=='SEASON_PART_SAVE_1000006' and calls==1)
        ''')


if __name__ == '__main__':
    unittest.main()
