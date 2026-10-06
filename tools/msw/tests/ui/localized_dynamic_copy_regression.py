"""CSV copy and authored render paths preserve live arguments in all six languages."""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class LocalizedDynamicCopy(unittest.TestCase):
    def setUp(self):
        self.h = h = create_harness()
        h.load_class('PresentationCopyCatalogLogic', {'Text', 'CurrentLocaleId', 'TextForLocale',
            'NormalizeText', 'Format', 'FormatText'})
        h.load_class('ShopUILogic', {'ErrorMessage', 'PurchaseSelected'})
        h.load_class('SkillChoiceUILogic', {'RenderSkillMode'})
        h.load_class('ExpeditionMaintenanceGrowthPolicyLogic', {'ApplyGrowthPolicyEditorTexts'})
        rows = {}
        for file in (ROOT / 'RootDesk/MyDesk/Data/Catalogs').glob('Locale*Data.csv'):
            with file.open(encoding='utf-8-sig', newline='') as stream:
                rows.update({row['Key']: row for row in csv.DictReader(stream)})
        h.lua.globals().copyRows = h.lua.table_from(rows, recursive=True)
        h.lua.execute('''
            locale='ko'
            local function text(key) return copyRows[key] and copyRows[key][locale] or key end
            local function format(value,...)
                local args={...}
                return (string.gsub(value,'{(%d+)}',function(i) return tostring(args[tonumber(i)+1]) end))
            end
            _LocalizationService={CurrentLocaleId='ko',GetText=function(_,key)return text(key)end,
                GetTextFormat=function(_,key,...)return format(text(key),...)end,SmartFormat=function(_,value,...)return format(value,...)end}
            function language(value) locale=value;_LocalizationService.CurrentLocaleId=value end
            function once(value,token)
                local start,finish=string.find(value,token,1,true)
                assert(start~=nil,value)
                assert(string.find(value,token,finish+1,true)==nil,value)
                assert(not string.find(value,'{%d+}'),value)
            end
            local skill=_SkillChoiceUILogic
            skill.TitleText,skill.GuideText,skill.SelectedText={},{},{}
            local function button()return {Entity={TextGUIRendererComponent={}}}end
            skill.GeneralButton,skill.InheritedButton,skill.RejectButton=button(),button(),button()
            skill.SelectedSkillId='skill';skill.DisplaySkillName=function()return 'SKILL_NAME' end
            skill.RenderSlotCards=function()end;skill.AreUnlockedSlotsFull=function()return false end
            _GrowthPolicyRulesLogic={ResolvePolicyWithRules=function()return {}end}
            _ClientDisplaySettingsLogic={StatLabel=function()return 'MAIN_STAT' end}
            local shop=_ShopUILogic
            shop.Snapshot={resourceDataVersion=1,balanceRows={{walletKey='gold'}}}
            shop.CurrencyCopy=function()return 'CURRENCY_NAME' end
            shop.SelectedProduct=function()return {productId='fixture',currencyKey='gold'}end
            shop.GetBridge=function()return {}end;shop.MaximumQuantity=function()return 9 end
            shop.ProductCopy=function()return 'PRODUCT_NAME' end
            shop.StatusText={};shop.CloseConfirmPopup=function()end;shop.Render=function()end
            _SupportDiagnosticLogic={BeginRequest=function()return 'request' end}
            _GameRequestBridgeSeasonLogic={RequestPurchaseShopProduct=function()end}
        ''')

    def test_shop_skill_and_growth_render_live_arguments_once_in_six_locales(self):
        self.h.lua.execute('''
            for _,lang in ipairs({'ko','en','ja','zh-cn','zh-tw','es'})do
                language(lang)
                local shop=_ShopUILogic
                once(shop:ErrorMessage('RESOURCE_LOW_gold'),'CURRENCY_NAME')
                shop._T.shopOrder=nil;shop.PurchaseInFlight=false;shop.SelectedQuantity=3;shop:PurchaseSelected()
                once(shop.StatusText.Text,'PRODUCT_NAME');once(shop.StatusText.Text,'3')
                if lang=='ko' then assert(shop.StatusText.Text=='PRODUCT_NAME 3개 주문을 처리하고 있습니다.')end
                local skill=_SkillChoiceUILogic
                for _,step in ipairs({'SLOT','PICK'})do
                    skill.SkillStep=step;skill:RenderSkillMode();once(skill.GuideText.Text,'SKILL_NAME')
                end
                if lang=='ko' then assert(skill.GuideText.Text=='새로 SKILL_NAME을(를) 배웠습니다. 장착하시겠습니까?')end
                local dto={presetActive={}}
                _ExpeditionMaintenanceGrowthPolicyLogic:ApplyGrowthPolicyEditorTexts(dto,{},
                    {growthPolicy={kind='BALANCED'}},'CUSTOM_SECONDARY','str',{'agi'},0,'PHYSICAL')
                once(dto.growthText,'MAIN_STAT');once(dto.growthText,'(1/2)')
                local release=_PresentationCopyCatalogLogic:Format('ui.facility.046',{'MEMBER_NAME'})
                once(release,'MEMBER_NAME')
                if lang=='ko' then assert(release=='MEMBER_NAME을(를) 원정대에서 방출합니다.')end
            end
        ''')

    def test_tooltip_wording_and_translations_keep_skill_name_and_seconds_contract(self):
        self.h.lua.execute('''
            for _,lang in ipairs({'ko','en','ja','zh-cn','zh-tw','es'})do
                language(lang)
                local name=_PresentationCopyCatalogLogic:Format('ui.monster_info.stone_teaches',{'SKILL_NAME'})
                once(name,'SKILL_NAME')
                local cooldown=_PresentationCopyCatalogLogic:Format('ui.monster_info.cooldown',{'18.4'})
                once(cooldown,'18.4');assert(string.sub(cooldown,-1)=='s',cooldown)
                if lang=='ko' then assert(name=='스킬 이름: SKILL_NAME' and cooldown=='쿨타임 : 18.4s')end
            end
        ''')


if __name__ == '__main__':
    unittest.main()
