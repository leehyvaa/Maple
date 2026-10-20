"""Authored character RPC, admission, application and recovery boundaries.

Reuses expanded-JSON aggregate/native storage ports from the wallet receipt
fixture. Native RPC transport, compact codec layout and Maker are not exercised.
The four read tests poison every native storage call and UoW begin/commit.
"""
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[4]
SPEC = importlib.util.spec_from_file_location(
    "character_phase_wallet_fixture",
    ROOT / "tools/msw/tests/lifecycle/character_meta_wallet_receipt_regression.py")
FIXTURE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(FIXTURE)


class CharacterHandlerPhaseRegression(unittest.TestCase):
    def setUp(self):
        FIXTURE.CharacterMetaWalletReceiptRegression.setUpClass()
        self.fixture = FIXTURE.CharacterMetaWalletReceiptRegression()
        self.fixture.setUp()
        self.h, self.lua = self.fixture.h, self.fixture.lua

    def test_all_character_and_facility_rpc_ingress_rejects_foreign_or_unloaded_owners(self):
        self.h.load_class("GameRequestBridgeFacilityLogic")
        requests = json.loads((ROOT / "tools/msw/fixtures/resilience/character_facility_rpc_requests.json")
                              .read_text())["requests"]
        self.assertEqual(55, len(requests))
        self.lua.execute(r"""
            function forbidden()error('rejected ingress reached economic/native storage')end
            _DataStorageService=setmetatable({},{__index=forbidden})
            _PersistenceUnitOfWorkLogic.Begin=forbidden
            _PersistenceUnitOfWorkLogic.Commit=forbidden
            _NotificationBadgeProjectionLogic={PushMail=function()end}
            bridge.SendLegacyResult=function(_,operation,ok,code,message,raw,version,user)
                assert(user==owner.PlayerComponent.UserId)
                table.insert(responses,{ok=ok,code=code,operation=operation})
            end
            bridge.SendTrackedResult=function(_,operation,ok,code,message,raw,version,id,user)
                assert(user==owner.PlayerComponent.UserId)
                table.insert(responses,{ok=ok,code=code,operation=operation,requestId=id})
            end
            bridge.SendApplicationResult=forbidden
            fakeBridge={Entity=owner,_T={}}
            nativeActor=owner.PlayerComponent.UserId
            beforeCharacters,beforeResources=characters.PayloadJson,resources.PayloadJson
        """)
        g = self.lua.globals()
        for request in requests:
            with self.subTest(handler=request["method"]):
                obj = g["_" + request["className"]]
                args = [self.lua.table_from(value, recursive=True) if isinstance(value, dict) else value
                        for value in request["arguments"]]
                g.responses = self.lua.table()
                g.senderUserId = "foreign"
                obj[request["method"]](obj, g.bridge, *args)
                g.senderUserId = g.nativeActor
                obj[request["method"]](obj, None, *args)
                obj[request["method"]](obj, g.fakeBridge, *args)
                self.assertEqual(0, len(g.responses))
                g.manager.RequestReady = False
                obj[request["method"]](obj, g.bridge, *args)
                self.assertEqual(1, len(g.responses))
                self.assertFalse(g.responses[1].ok)
                self.assertEqual("LOAD_NOT_READY", g.responses[1].code)
                self.lua.execute(r"""
                    assert(characters.PayloadJson==beforeCharacters and resources.PayloadJson==beforeResources)
                    assert(writes==0 and kicked==0 and not coordinator.OperationInProgress and not coordinator.WriteInProgress)
                    assert(next(_GameRequestBridgeSupportLogic._T.requestQueues)==nil)
                """)
                g.manager.RequestReady = True

    def test_paid_rpc_unknown_keeps_frozen_values_and_reconciles_without_second_debit(self):
        for kind in ("Rename", "Customize"):
            for failure in ("ERROR", "ERROR_COMMITTED", "EXCEPTION_COMMITTED", "ACK_COMMITTED",
                            "PARTIAL_ACK_COMMITTED"):
                with self.subTest(kind=kind, failure=failure):
                    self.fixture.setUp()
                    self.lua.globals().kind, self.lua.globals().mode = kind, failure
                    self.lua.execute(r"""
                        _ResiliencePolicyLogic.IsEnabled=function()return true end
                        -- This synthetic account was loaded from these exact native strings.
                        coordinator._T.accountLayout.physicalConfirmed=_MasterDataValueLogic:CopyValue(durable)
                        timers={}
                        _TimerService.SetTimerOnce=function(_,callback,seconds)
                            assert(seconds>=10);table.insert(timers,callback);return #timers end
                        local original=_DataStorageService.GetUserDataStorage
                        submitted={};reads=0
                        _DataStorageService.GetUserDataStorage=function(service,profile)
                            local storage=original(service,profile)
                            local transact=storage.TransactSetByInfoAndWait
                            storage.TransactSetByInfoAndWait=function(self,tagged)
                                local frozen={}
                                for info,raw in pairs(tagged)do frozen[info.Key]=raw end
                                table.insert(submitted,frozen)
                                return transact(self,tagged)
                            end
                            storage.BatchGetAndWait=function(_,keys)
                                reads=reads+1;local rows={}
                                for _,key in ipairs(keys)do
                                    if durable[key]~=nil then table.insert(rows,{KeyInfo={Key=key},Value=durable[key]})end
                                end
                                return 0,{IsLastPage=true,GetCurrentPageDatas=function()return rows end}
                            end
                            return storage
                        end
                        local result=request(kind,'original-unknown',kind=='Customize' and 1 or 'Original',false)
                        assert(not result.ok and result.code=='SAVE_FAILED' and writes==1 and reads==0)
                        local pending=coordinator._T.pendingWriteRecovery
                        assert(pending and pending.requestOperation~='different-request')
                        assert(pending.reason==(kind=='Customize' and 'CHARACTER_CUSTOMIZE' or 'CHARACTER_RENAME'))
                        assert(manager.RequestReady and manager.LoadSucceeded and kicked==0)
                        local frozen=characters.PayloadJson
                        local held=request(kind,'different-request',kind=='Customize' and 2 or 'Other',false)
                        assert(not held.ok and held.code=='PERSISTENCE_DOMAIN_UNAVAILABLE' and writes==1)
                        assert(characters.PayloadJson==frozen)
                        local expected=mode=='ERROR' and 2 or 1
                        mode='OK';_UtilLogic.ElapsedSeconds=100
                        coordinator:ResumeWriteRecovery(pending.incidentId)
                        assert(coordinator._T.pendingWriteRecovery==nil,'confirmed descriptor did not finalize')
                        assert(reads==1 and writes==expected and kicked==0)
                        assert(next(coordinator:GetBlockedDomains())==nil and manager.RequestReady)
                        for _,values in ipairs(submitted)do
                            for key,raw in pairs(submitted[1])do assert(values[key]==raw,'recomputed frozen request')end
                        end
                        assert_applied(kind,'original-unknown')
                        local beforeC,beforeR,count=characters.PayloadJson,resources.PayloadJson,writes
                        assert(request(kind,'original-unknown',kind=='Customize' and 2 or 'Other').ok)
                        assert(characters.PayloadJson==beforeC and resources.PayloadJson==beforeR and writes==count)
                    """)

    def test_paid_rpc_prewrite_exception_restores_both_domains_and_prior_dirty_progress(self):
        for kind in ("Rename", "Customize"):
            with self.subTest(kind=kind):
                self.fixture.setUp()
                self.lua.globals().kind = kind
                self.lua.execute(r"""
                    _ResiliencePolicyLogic.IsEnabled=function()return true end
                    local data=resources:CreateWorkingCopy()
                    data.wallet.rename_token=data.wallet.rename_token+1
                    resources:ReplaceData(data);coordinator:MarkDomainDirty('Resources')
                    local beforeC,beforeR=characters.PayloadJson,resources.PayloadJson
                    local generation=coordinator.DomainGenerations.Resources
                    local acknowledged=coordinator.SavedDomainGenerations.Resources
                    local replace=characters.ReplaceData
                    local tentative=false
                    characters.ReplaceData=function(self,data)
                        replace(self,data);tentative=true
                        error('synthetic exception after wallet and character mutation before storage')
                    end
                    requestedKind=kind
                    if kind=='Rename'then
                        _GameRequestBridgeCharacterLogic:RequestCharacterMetaRename(
                            bridge,'C001','Original','prewrite-original')
                    else
                        _GameRequestBridgeCharacterLogic:RequestCharacterMetaCustomizeParts(bridge,'C001',
                            '1|1|1|0|1|0|1|1|1|0|COAT_PANTS','NONE','prewrite-original')
                    end
                    assert(tentative and #responses==0 and writes==0 and kicked==0)
                    assert(characters.PayloadJson==beforeC and resources.PayloadJson==beforeR)
                    assert(coordinator.DomainGenerations.Resources==generation
                        and coordinator.SavedDomainGenerations.Resources==acknowledged)
                    assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress)
                    assert(next(_GameRequestBridgeSupportLogic._T.requestQueues)==nil)
                    assert(coordinator._T.pendingWriteRecovery==nil and next(coordinator:GetBlockedDomains())==nil)
                    assert(manager.RequestReady and manager.LoadSucceeded)
                    characters.ReplaceData=replace
                    assert(request(kind,'prewrite-original',kind=='Customize' and 1 or 'Original').ok)
                    assert(writes==1)
                    local expected=kind=='Rename' and 100 or 99
                    assert(resources:GetData().wallet[kind=='Rename' and 'rename_token' or 'appearance_token']==expected)
                """)

    def test_paid_rpc_projection_and_transport_exceptions_preserve_the_confirmed_change(self):
        for kind in ("Rename", "Customize"):
            for phase in ("PROJECTION", "RESPONSE_THROW", "RESPONSE_DROP"):
                with self.subTest(kind=kind, phase=phase):
                    self.fixture.setUp()
                    self.lua.globals().kind, self.lua.globals().phase = kind, phase
                    self.lua.execute(r"""
                        _ResiliencePolicyLogic.IsEnabled=function()return true end
                        local storageFactory=_DataStorageService.GetUserDataStorage
                        _DataStorageService.GetUserDataStorage=function(...)
                            local storage=storageFactory(...)
                            storage.BatchGetAndWait=function()error('confirmed response path read storage')end
                            return storage
                        end
                        local snapshot=_CharacterMetaApplicationLogic.BuildSnapshot
                        local response=_CharacterMetaLogic.ReceiveMetaResult
                        if phase=='PROJECTION'then
                            _CharacterMetaApplicationLogic.BuildSnapshot=function()
                                error('synthetic postcommit character snapshot exception')
                            end
                        else
                            _CharacterMetaLogic.ReceiveMetaResult=function(...)
                                if phase=='RESPONSE_THROW'then error('synthetic character response transport exception')end
                            end
                        end
                        requestedKind=kind
                        if kind=='Rename'then
                            _GameRequestBridgeCharacterLogic:RequestCharacterMetaRename(
                                bridge,'C001','Original','confirmed-original')
                        else
                            _GameRequestBridgeCharacterLogic:RequestCharacterMetaCustomizeParts(bridge,'C001',
                                '1|1|1|0|1|0|1|1|1|0|COAT_PANTS','NONE','confirmed-original')
                        end
                        assert(#responses==0 and writes==1 and kicked==0)
                        assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress)
                        assert(next(_GameRequestBridgeSupportLogic._T.requestQueues)==nil)
                        assert(coordinator._T.pendingWriteRecovery==nil and next(coordinator:GetBlockedDomains())==nil)
                        assert(manager.RequestReady and manager.LoadSucceeded)
                        assert_applied(kind,'confirmed-original')
                        _CharacterMetaApplicationLogic.BuildSnapshot=snapshot
                        _CharacterMetaLogic.ReceiveMetaResult=response
                        local beforeC,beforeR=characters.PayloadJson,resources.PayloadJson
                        assert(request(kind,'confirmed-original',kind=='Customize' and 2 or 'Different').ok)
                        assert(characters.PayloadJson==beforeC and resources.PayloadJson==beforeR and writes==1)
                    """)

    def exercise_read(self, invocation, invalid):
        self.lua.execute(r"""
            function forbidden()error('read reached economic/native storage')end
            _DataStorageService=setmetatable({},{__index=forbidden})
            _PersistenceUnitOfWorkLogic.Begin=forbidden
            _PersistenceUnitOfWorkLogic.Commit=forbidden
            bridge.SendTrackedResult=function(_,operation,ok,code,message,raw,version,id,user)
                assert(user==owner.PlayerComponent.UserId)
                table.insert(responses,{ok=ok,code=code,payload=raw,requestId=id})
            end
            nativeActor=owner.PlayerComponent.UserId
            fault=nil;responseAttempts=0
            local meta=_CharacterMetaLogic.ReceiveMetaResult
            _CharacterMetaLogic.ReceiveMetaResult=function(...)
                responseAttempts=responseAttempts+1
                if fault=='RESPONSE'then error('synthetic response transport exception')end
                if fault=='DROP'then return end
                return meta(...)
            end
            local tracked=bridge.SendTrackedResult
            bridge.SendTrackedResult=function(...)
                responseAttempts=responseAttempts+1
                if fault=='RESPONSE'then error('synthetic response transport exception')end
                if fault=='DROP'then return end
                return tracked(...)
            end
        """)
        self.lua.execute("function invoke_read(candidate,id) " + invocation + " end")
        self.lua.execute(r"""
            for _,enabled in ipairs({false,true})do
                _ResiliencePolicyLogic.IsEnabled=function()return enabled end
                local beforeC,beforeR,count=characters.PayloadJson,resources.PayloadJson,#responses
                senderUserId='foreign';invoke_read(bridge,'read-exact')
                senderUserId=nativeActor;invoke_read(nil,'read-exact')
                invoke_read({Entity=owner,_T={}},'read-exact')
                invoke_read(bridge,string.rep('x',16385))
                assert(#responses==count,'invalid caller/envelope reached response')
                manager.RequestReady=false;invoke_read(bridge,'read-exact')
                assert(not responses[#responses].ok and responses[#responses].code=='LOAD_NOT_READY')
                manager.RequestReady=true;invoke_read(bridge,'read-exact')
                assert(responses[#responses].ok,tostring(responses[#responses].code))
                invoke_read(bridge,'read-exact')
                assert(responses[#responses].ok)
                assert(characters.PayloadJson==beforeC and resources.PayloadJson==beforeR and writes==0)
                assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress and kicked==0)
            end
        """)
        self.lua.execute(invalid)
        self.lua.execute(r"""
            local beforeC,beforeR=characters.PayloadJson,resources.PayloadJson
            invoke_read(bridge,'read-invalid')
            assert(not responses[#responses].ok)
            assert(characters.PayloadJson==beforeC and resources.PayloadJson==beforeR and writes==0)
            for _,phase in ipairs({'RESPONSE','DROP'})do
                fault=phase
                local count,attempts=#responses,responseAttempts
                invoke_read(bridge,'read-transport-'..phase)
                assert(responseAttempts==attempts+1 and #responses==count)
                assert(characters.PayloadJson==beforeC and resources.PayloadJson==beforeR and writes==0)
                assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress)
                assert(next(coordinator:GetBlockedDomains())==nil and manager.RequestReady and kicked==0)
                assert(next(_GameRequestBridgeSupportLogic._T.requestQueues)==nil)
            end
            fault=nil
        """)

    def test_legacy_appearance_preview_rpc_is_read_only(self):
        self.exercise_read(
            "_GameRequestBridgeCharacterLogic:RequestCharacterAppearancePreview(candidate,'C001',1,1,1,'NONE',id)",
            "local data=characters:CreateWorkingCopy();data.characters[1].runLockId='active';characters:ReplaceData(data)")

    def test_parts_preview_rpc_is_read_only_and_checks_owned_wing(self):
        self.exercise_read(
            "_GameRequestBridgeCharacterLogic:RequestCharacterAppearancePartsPreview(candidate,'C001','1|1|1|0|1|0|1|1|1|0|COAT_PANTS',previewWing or 'NONE',id)",
            "previewWing=wing_id")

    def test_appearance_page_rpc_is_read_only_and_rejects_unknown_category(self):
        self.h.load_class("UIPresentationRuleCatalogLogic", {"GetInteger"})
        self.lua.execute("_UIPresentationRuleCatalogLogic.GetInteger=function()return 24 end")
        self.exercise_read(
            "_GameRequestBridgeCharacterLogic:RequestCharacterAppearancePage(candidate,'C001',previewCategory or 'HAIR',1,id)",
            "previewCategory='UNKNOWN_CATEGORY'")

    def test_equipment_specs_rpc_is_read_only_and_bounds_request(self):
        self.h.load_class("GameRequestBridgeCharacterLogic", {"RequestGetEquipmentSpecs", "BuildEquipmentSpecs"})
        self.lua.execute(r"""
            _EquipmentCatalogLogic={BuildInventoryItem=function(_,instance,id,random)
                assert(instance=='' and not random)
                if id=='known'then return {slot='WEAPON',bonuses={STR=3}}end
                return nil
            end}
        """)
        self.exercise_read(
            "_GameRequestBridgeCharacterLogic:RequestGetEquipmentSpecs(candidate,specIds or 'known,missing',id)",
            "specIds=string.rep('known,',33)")

    def test_art_preset_rpc_cannot_run_in_published_or_nonmaker_environment(self):
        self.h.load_class("SkillShowcasePresetBridgeLogic", {"Request"})
        self.lua.execute(r"""
            _DataStorageService=setmetatable({},{__index=function()error('published storage reached')end})
            _HttpService.GetAndWait=function()error('published HTTP read reached')end
            _HttpService.PostAndWait=function()error('published HTTP write reached')end
            _SkillShowcasePresetBridgeLogic.Catalog=function()error('published catalog reached')end
            _SkillShowcasePresetBridgeLogic.Respond=function()error('published response reached')end
            _SkillShowcasePresetBridgeLogic.Busy={}
            for _,pair in ipairs({{false,false},{false,true},{true,true}})do
                Environment.IsMakerPlay=function()return pair[1]end
                Environment.IsPublishedPlay=function()return pair[2]end
                for _,action in ipairs({'LOAD','SAVE','CATALOG'})do
                    _SkillShowcasePresetBridgeLogic:Request(action,'{}',1)
                    assert(next(_SkillShowcasePresetBridgeLogic.Busy)==nil)
                end
            end
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
