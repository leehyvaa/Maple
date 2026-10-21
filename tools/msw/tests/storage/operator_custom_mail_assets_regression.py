"""Validate operator-selected identities/quantities with authored catalog and reclaim methods."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class CustomMailAssetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.h.load_class("OperatorAccountFieldCatalogLogic")
        cls.h.load_class("OperatorAssetMutationLogic")
        cls.h.load_class("GameRequestBridgeOperatorLogic", {'EncodeAdminArray','EncodePayload','EncodeOwnRole','EncodeCandidates','EncodeCandidate'})
        cls.h.load_class("GameRequestBridgeSupportLogic", {'JsonString','JsonNumber','JsonBoolean','JsonStringArray'})
        cls.h.load_class("PaidRandomConsumablePolicyLogic")
        cls.h.lua.execute('''
catalog=_OperatorAccountFieldCatalogLogic
catalog.PolicyRules={OPS_ASSET_SELECTION_MAX=20,OPS_RECLAIM_CURRENCY_MAX=1000000000000,
 OPS_RECLAIM_CRYSTAL_MAX=1000000000,OPS_RECLAIM_ITEM_MAX=1000000}
_ResourceLedgerCatalogLogic={DynamicStackablePrefix='skill_stone.',
 DynamicStackableSkillId=function(_,id) return string.sub(id,1,12)=='skill_stone.' and string.sub(id,13) or '' end,
 GetStore=function(_,id)
  if id=='gold' then return 'GOLD' end
  if id=='dimension_crystal' or id=='major_remedy' then return 'WALLET' end
  if id=='material' or string.sub(id,1,12)=='skill_stone.' then return 'STACKABLE' end
  return ''
 end}
_MonsterSkillCatalogLogic={Get=function(_,id) return id=='skill_monster_test' and {name='Test'} or nil end}
_SkillDefinitionCatalogLogic={GetSkill=function(_,id) return id=='legacy_skill' and {} or nil end}
_EquipmentCatalogLogic={Get=function(_,id) return id=='sword' and {} or nil end}
_DimensionCrystalSplitLogic={IsGradedAsset=function() return false end}
function attachment(kind,id,quantity) return catalog:MailAttachment({{kind=kind,id=id,quantity=quantity}}) end
''')

    def test_all_supported_stores_and_quantities(self):
        self.h.lua.execute('''
assert(attachment('GOLD','gold','25').attachment.items.gold==25)
assert(attachment('WALLET','major_remedy','7').attachment.items.major_remedy==7)
assert(attachment('WALLET','paid_dimension_crystal','8').attachment.paidDimensionCrystal==8)
assert(attachment('STACKABLE','material','11').attachment.items.material==11)
assert(attachment('ENERGY','energy','99').attachment.energy==99)
assert(#attachment('EQUIPMENT','sword','3').attachment.equipment==3)
        ''')

    def test_custom_preview_freezes_locale_keys_without_server_localization(self):
        h=create_harness()
        h.load_class('OperatorCompensationMailLogic', {'PreviewForProfile'})
        h.lua.execute('''
            local service=_OperatorCompensationMailLogic
            service.Previews={}
            service.RequireMailAuthority=function() return {ok=true} end
            service.ResolveProfile=function() return {ok=true,userId='recipient',profileCode='profile'} end
            service.GetPolicy=function() return {OPS_REASON_MAX=100,OPS_REASON_MIN=1,OPS_MAIL_RETENTION_DAYS=30} end
            service.ApplyCrystalGrade=function(self,json) return {ok=true,attachmentJson=json,grade='NONE',crystal=0} end
            _OperationalFlagLogic={IsFeatureEnabled=function() return true end}
            _OperatorAccountFieldCatalogLogic={SanitizeText=function(self,text) return text end,
                MailAttachment=function() return {ok=true,attachment={items={gold=10}}} end,
                PreviewTtlMs=function() return 1000 end}
            _UtcSchedulePolicyLogic={NowUtcMs=function() return 100 end}
            local serial=0
            _UtilLogic={NewGuid=function() serial=serial+1;return 'guid'..serial end}
            _LocalizationService={GetText=function() error('server localized client copy') end}
            local result=service:PreviewForProfile('operator',{targetProfileCode='profile',reason='Grant reason',
                templateId='OPERATOR_CUSTOM',assets={{kind='GOLD',id='gold',quantity='10'}}})
            assert(result.ok and result.title=='mail.operator.custom.title')
            local payload=service.Previews[result.previewId].payload
            assert(payload.sender=='mail.operator.sender' and payload.sourceTemplateId=='OPERATOR_CUSTOM')
            assert(payload.message=='Grant reason' and _HttpService:JSONDecode(payload.attachmentJson).items.gold==10)
        ''')

    def test_snapshot_encoder_preserves_full_asset_catalog_and_empty_arrays(self):
        self.h.lua.execute('''
local raw=_GameRequestBridgeOperatorLogic:EncodePayload({admin={mailAssets={
 {id='energy',kind='ENERGY',category='CURRENCY',maxQuantity=1000},
 {id='sword',kind='EQUIPMENT',category='EQUIPMENT',name='Sword',maxQuantity=20}}}})
local payload=_HttpService:JSONDecode(raw)
assert(#payload.admin.mailAssets==2 and payload.admin.mailAssets[1].id=='energy')
assert(payload.admin.mailAssets[2].maxQuantity==20)
assert(string.find(raw,'"candidates":[]',1,true))
assert(_GameRequestBridgeOperatorLogic:EncodeAdminArray('mailAssets',{})=='[]')
''')

    def test_mail_picker_offers_current_items_only(self):
        # Retired LEGACY rows and save-migrated IDs stay mailable/reclaimable but are not offered (2026-10-20).
        self.h.lua.execute('''
local ledger,equipment,skills=_ResourceLedgerCatalogLogic,_EquipmentCatalogLogic,_MonsterSkillCatalogLogic
local stores={
 GOLD={order={'gold'},byId={gold={category='CURRENCY'}}},
 WALLET={order={'scout_ticket','scout_ticket_free','scout_instant_ticket','scout_instant_ticket_free',
  'promotion_speed_ticket','major_remedy','appearance_token'},
  byId={scout_ticket={category='TICKET'},scout_ticket_free={category='TICKET'},scout_instant_ticket={category='TICKET'},
  scout_instant_ticket_free={category='TICKET'},promotion_speed_ticket={category='TICKET'},
  major_remedy={category='LEGACY'},appearance_token={category='COSMETIC'}}},
 STACKABLE={order={'engraving_scroll_chaos','engraving_scroll_high_str'},
  byId={engraving_scroll_chaos={category='ENGRAVING'},engraving_scroll_high_str={category='LEGACY'}}}}
_ResourceLedgerCatalogLogic={EnsureLoaded=function() return true end,DynamicStackablePrefix='skill_stone.',
 GetEntriesByStore=function(_,store) return stores[store] end}
_EquipmentCatalogLogic={EnsureLoaded=function() return true end,TemplateOrder={}}
_MonsterSkillCatalogLogic={EnsureLoaded=function() return true end,GetIds=function() return {} end}
local ids={}
for _,row in ipairs(catalog:MailAssetRows()) do ids[#ids+1]=row.id end
_ResourceLedgerCatalogLogic,_EquipmentCatalogLogic,_MonsterSkillCatalogLogic=ledger,equipment,skills
assert(table.concat(ids,',')=='gold,scout_ticket,scout_ticket_free,promotion_speed_ticket,appearance_token,'
 ..'engraving_scroll_chaos,energy,league_ticket',table.concat(ids,','))
-- Hiding is presentation only: a legacy balance is still a valid mail identity for old flows.
assert(attachment('WALLET','major_remedy','1').ok)
''')

    def test_dynamic_stones_reject_unknown_skills(self):
        self.h.lua.execute('''
assert(attachment('STACKABLE','skill_stone.skill_monster_test','9').ok)
assert(attachment('STACKABLE','skill_stone.legacy_skill','9').ok)
assert(not attachment('STACKABLE','skill_stone.forged','9').ok)
assert(catalog:AssetPolicy('STACKABLE','skill_stone.skill_monster_test').reclaimAllowed)
''')

    def test_wrong_identity_or_store_and_duplicate_entries(self):
        self.h.lua.execute('''
assert(not attachment('WALLET','gold','2').ok)
assert(not attachment('GOLD','material','2').ok)
assert(not attachment('ENERGY','gold','2').ok)
assert(not attachment('EQUIPMENT','forged','2').ok)
assert(not attachment('WALLET','unregistered','2').ok)
assert(not catalog:MailAttachment({{kind='GOLD',id='gold',quantity='2'},{kind='GOLD',id='gold',quantity='3'}}).ok)
''')

    def test_integer_limits_and_array_shape(self):
        self.h.lua.execute('''
for _,amount in ipairs({'0','-1','1.5','1e3','NaN','01','1000000000001','9007199254740992'}) do
 assert(not attachment('GOLD','gold',amount).ok,amount)
end
assert(not attachment('EQUIPMENT','sword','21').ok)
assert(not catalog:MailAttachment({[1]={kind='GOLD',id='gold',quantity='1'},[3]={kind='GOLD',id='gold',quantity='1'}}).ok)
assert(not catalog:MailAttachment({[1]={kind='GOLD',id='gold',quantity='1'},injected=true}).ok)
''')

    def test_energy_reclaim_uses_resources_and_rechecks_balance(self):
        self.h.lua.execute('''
local resources={energy={current=30},dataVersion=1}
local inventory={stackables={},dataVersion=1}
local assets={{kind='ENERGY',id='energy',quantity='12'}}
local plan=_OperatorAssetMutationLogic:Evaluate(resources,inventory,{}, {},assets,false)
assert(plan.ok and plan.domainKeys[1]=='Resources' and plan.changes[1].after=='18')
resources.energy.current=11
assert(not _OperatorAssetMutationLogic:Apply(resources,inventory,{}, {},plan,false).ok)
assert(resources.energy.current==11)
resources.energy.current=30
assert(_OperatorAssetMutationLogic:Apply(resources,inventory,{}, {},plan,false).ok)
assert(resources.energy.current==18)
''')

    def test_legacy_wallet_and_exact_equipment_count(self):
        self.h.lua.execute('''
local resources={wallet={major_remedy=5}}
local inventory={items={unique={templateId='sword'}}}
local plan=_OperatorAssetMutationLogic:Evaluate(resources,inventory,{}, {},{{kind='WALLET',id='major_remedy',quantity='4'}},false)
assert(plan.ok)
assert(_OperatorAssetMutationLogic:Apply(resources,inventory,{}, {},plan,false).ok)
assert(resources.wallet.major_remedy==1)
assert(not _OperatorAssetMutationLogic:Evaluate(resources,inventory,{}, {},{{kind='EQUIPMENT',id='unique',quantity='2'}},false).ok)
''')


if __name__ == '__main__':
    unittest.main()
