"""Profile command tests with real wallet and UoW code, controlled persistence failures."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class ProfileTicketRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ('ExpeditionProfileApplicationLogic', 'PersistenceUnitOfWorkLogic',
                     'PlayerResourceSupportLogic', 'PlayerResourceComponent', 'ExpeditionProfileUILogic'):
            self.h.load_class(name)
        self.lua = self.h.lua
        self.lua.execute('''
            a = _ExpeditionProfileApplicationLogic
            a.GetProfile = function(self,owner) return {ok=true,profile=core:GetExpeditionProfile()} end
            _LeagueEmblemCatalogLogic={EnsureLoaded=function() return true end}
            _ExpeditionProfileDomainLogic={Validate=function(self,name,mark,owned)
                name=string.match(name,'^%s*(.-)%s*$')
                if name=='' then return {ok=false,code='INVALID_NAME'} end
                if mark~='A' and mark~='B' then return {ok=false,code='EXPEDITION_EMBLEM_LOCKED'} end
                return {ok=true,name=name,emblemId=mark}
            end}
            core={PayloadJson=''}
            function core:RestorePayload(json) self.PayloadJson=json end
            function core:GetExpeditionProfile() return _HttpService:JSONDecode(self.PayloadJson) end
            function core:ApplyExpeditionProfile(name,mark)
                if applyFails then return false end
                self.PayloadJson=_HttpService:JSONEncode({name=name,emblemId=mark,configured=true})
                return true
            end
            resources=_PlayerResourceComponent
            resources.GetData=function(self) return _HttpService:JSONDecode(self.PayloadJson) end
            _PlayerResourceSupportLogic.SupportIsWalletKey=function(self,key) return key=='expedition_rename_ticket' end
            _PlayerResourceSupportLogic.SupportIndexAppliedOperation=function(self,data,id) data.appliedOps[id]=true end
            _PlayerResourceSupportLogic.SupportEncodePayload=function(self,data) return _HttpService:JSONEncode(data) end
            manager={_T={},LoadComplete=true,LoadSucceeded=true,MarkDomainsDirty=function() end,
                SaveDomainsAtomicAndWait=function() return not saveFails end}
            coordinator={_T={},WriteInProgress=false}
            _PersistenceDomainRegistryLogic={PlayerCoreKey='core',ResourcesKey='resources',
                GetDescriptor=function(self,key) return {componentType=key} end}
            owner={GetComponent=function(self,key)
                if key=='core' or key=='script.PlayerCoreDataComponent' then return core end
                if key=='resources' or key=='script.PlayerResourceComponent' then return resources end
                if key=='script.PlayerDBManagerComponent' then return manager end
                if key=='script.PlayerSaveCoordinatorComponent' then return coordinator end
            end}
            resources.Entity=owner
            function setup(configured,count)
                core:RestorePayload(_HttpService:JSONEncode({name='Alpha',emblemId='A',configured=configured}))
                resources:RestorePayload(_HttpService:JSONEncode({wallet={expedition_rename_ticket=count},appliedOps={},dataVersion=1}))
            end
            function balance() return resources:GetData().wallet.expedition_rename_ticket end
            setup(true,2)
        ''')

    def test_first_setup_free_and_retry_after_later_rename(self):
        self.lua.execute('''
            setup(false,1)
            assert(a:SetProfile(owner,'First','A','first').ok and balance()==1)
            assert(a:SetProfile(owner,'Second','B','second').ok and balance()==0)
            assert(a:SetProfile(owner,'First','A','first').ok and balance()==0)
            assert(core:GetExpeditionProfile().name=='Second')
        ''')

    def test_paid_change_and_duplicate_only_spend_once(self):
        self.lua.execute('''
            assert(a:SetProfile(owner,'Beta','B','paid').ok and balance()==1)
            assert(a:SetProfile(owner,'Beta','B','paid').ok and balance()==1)
        ''')

    def test_mark_only_and_trimmed_unchanged_name_are_free(self):
        self.lua.execute('''
            setup(true,0)
            assert(a:SetProfile(owner,' Alpha ','B','mark').ok and balance()==0)
            assert(a:SetProfile(owner,'Alpha','B','noop').ok and balance()==0)
        ''')

    def test_insufficient_ticket_preserves_name_and_mark(self):
        self.lua.execute('''
            setup(true,0)
            local before=core.PayloadJson
            local result=a:SetProfile(owner,'Beta','B','low')
            assert(not result.ok and result.code=='RESOURCE_LOW_expedition_rename_ticket')
            assert(core.PayloadJson==before and balance()==0)
        ''')

    def test_invalid_mark_does_not_spend(self):
        self.lua.execute("assert(not a:SetProfile(owner,'Beta','locked','bad').ok and balance()==2)")

    def test_save_failure_rolls_back_both_and_retry_can_succeed(self):
        self.lua.execute('''
            local beforeCore=core.PayloadJson;local beforeWallet=resources.PayloadJson
            saveFails=true
            assert(not a:SetProfile(owner,'Beta','B','retry').ok)
            assert(core.PayloadJson==beforeCore and resources.PayloadJson==beforeWallet)
            saveFails=false
            assert(a:SetProfile(owner,'Beta','B','retry').ok and balance()==1)
        ''')

    def test_apply_failure_rolls_back_ticket(self):
        self.lua.execute('''
            applyFails=true
            assert(not a:SetProfile(owner,'Beta','B','apply-fail').ok and balance()==2)
        ''')

    def test_notice_and_cost_are_mutually_exclusive(self):
        self.lua.execute('''
            v=_ExpeditionProfileUILogic
            v.FirstSetupNotice={};v.RenameCostRoot={};v.RenameTicketCountText={}
            v.RenameTicketIcon=nil
            _PresentationCopyCatalogLogic={Text=function(self,key) return key end}
            v.ProfileLoaded=false;v:RenderRenameCost()
            assert(not v.FirstSetupNotice.Enable and not v.RenameCostRoot.Enable)
            v.ProfileLoaded=true;v.Configured=false;v:RenderRenameCost()
            assert(v.FirstSetupNotice.Enable and not v.RenameCostRoot.Enable)
            v.Configured=true;v.RenameTicketCount=3;v:RenderRenameCost()
            assert(not v.FirstSetupNotice.Enable and v.RenameCostRoot.Enable)
            assert(string.find(v.RenameTicketCountText.Text,'3 / 1',1,true))
        ''')


if __name__ == '__main__':
    unittest.main()
