"""Exercise actual locale ownership and formatting methods with explicit native ports."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mlua_test_harness import create_harness
from native_localization_test_support import install_native_localization

class NativeLocalization(unittest.TestCase):
    def setUp(self):
        self.h=create_harness()
        self.service=install_native_localization(self.h)

    def test_native_locale_and_cache_are_language_scoped(self):
        self.h.lua.execute('''
            c=_PresentationCopyCatalogLogic
            assert(c:Text('ui.league.column_rank')=='순위')
            _LocalizationService.CurrentLocaleId='en'
            assert(c:CurrentLocaleId()=='en')
            assert(c:Text('ui.league.column_rank')=='Rank')
            _LocalizationService.CurrentLocaleId='fr'
            assert(c:CurrentLocaleId()=='fr','unsupported language must remain owned by MSW')
            assert(c:Text('ui.league.column_rank')=='순위','dynamic source fallback')
            assert(c.SetLocale==nil and c.SelectedLocaleId==nil)
            c:ClearCache()
            _LocalizationService.GetText=function() return '' end
            _LocalizationService.GetTranslatorForLocale=function() return {GetText=function() return '\"\"quoted\"\"' end} end
            assert(c:Text('ui.quoted')=='\"quoted\"','CSV transport is normalized exactly once')
        ''')

    def test_formatting_preserves_percentage_arguments_and_precision(self):
        self.h.lua.execute('''
            c=_PresentationCopyCatalogLogic
            assert(c:FormatText('{1} / {0}',{'25%','이름'})=='이름 / 25%')
            assert(c:FormatLegacy('%s %.1f%%',{'Attack',12.54})=='Attack 12.5%')
            assert(c:FormatLegacy('%d / %s',{3,'25%'})=='3 / 25%')
            assert(c:FormatLegacy('%s',{'\"quoted\"'})=='\"quoted\"','quoted live values are not CSV transport')
            assert(c:FormatText('{0}',{'literal\\\\nvalue'})=='literal\\\\nvalue','live escapes are preserved')
            assert(c:Format('ui.monster_info.boss.line_dodge',{'25%'})=='회피 25%')
        ''')

    def test_operator_custom_mail_fixed_labels_follow_reader_language_including_legacy_records(self):
        self.h.lua.execute('''
            local c=_PresentationCopyCatalogLogic
            local legacy={templateId='OPERATOR_CUSTOM',title='운영자 지급 우편',sender='운영팀',message='운영자가 입력한 사유'}
            local stored={templateId='OPERATOR_CUSTOM',title='mail.operator.custom.title',sender='mail.operator.sender'}
            local preview={title='mail.operator.custom.title'}
            for _,locale in ipairs({'ko','en','zh-cn','zh-tw','ja','es'}) do
                _LocalizationService.CurrentLocaleId=locale
                local title=c:Text('mail.operator.custom.title')
                local sender=c:Text('mail.operator.sender')
                assert(title~='mail.operator.custom.title' and sender~='mail.operator.sender')
                assert(c:MailText(legacy,'title')==title and c:MailText(legacy,'sender')==sender)
                assert(c:MailText(stored,'title')==title and c:MailText(stored,'sender')==sender)
                assert(c:MailText(preview,'title')==title,'operator review without template id leaked a key')
                assert(c:MailText(legacy,'message')==legacy.message,'operator-entered text was replaced')
            end
            assert(legacy.title=='운영자 지급 우편' and legacy.sender=='운영팀','display mutated frozen mail')
            assert(c:MailText({templateId='OTHER',title='User title',sender='User sender'},'title')=='User title')
            assert(c:MailText({templateId='OTHER',title='mail.operator.custom.title'},'title')=='mail.operator.custom.title')
            assert(c:MailText(nil,'sender')=='')
        ''')

    def test_dynamic_defaults_never_overwrite_native_keys(self):
        self.h.load_class('LocalizedUIBindingLogic',{'ApplyAll','ApplyDefaults','ReadBindingText','RefreshUntouchedDefaults'})
        self.h.lua.execute('''
            native={Text='ui.league.column_rank'};dynamic={Text=''}
            _LocalizedUIBindingCatalogLogic={GetBindings=function() return {
                {uiPath='native',localeKey='ui.league.column_rank',textMode='STATIC',textField='Text'},
                {uiPath='dynamic',localeKey='ui.league.column_rank',textMode='DYNAMIC',textField='Text'}
            } end}
            _EntityService={GetEntityByPath=function(_,p) return {TextGUIRendererComponent=p=='native' and native or dynamic} end}
            _LocalizedUIBindingLogic:ApplyAll()
            assert(native.Text=='ui.league.column_rank')
            assert(dynamic.Text=='순위')
        ''')

    def test_language_refresh_updates_only_untouched_defaults(self):
        self.h.load_class('LocalizedUIBindingLogic',{'ApplyAll','ApplyDefaults','ReadBindingText','RefreshUntouchedDefaults'})
        self.h.lua.execute('''
            entities={
                ['native']={TextGUIRendererComponent={Text='ui.league.column_rank'}},
                ['default']={TextGUIRendererComponent={Text=''}},
                ['live']={TextGUIRendererComponent={Text=''}},
                ['PlayerNameText1']={TextGUIRendererComponent={Text=''}},
                ['input']={TextGUIRendererComponent={Text=''},TextGUIRendererInputComponent={Text=''}}
            }
            _EntityService={GetEntityByPath=function(_,p) return entities[p] end}
            _LocalizedUIBindingCatalogLogic={GetBindings=function() return {
                {uiPath='native',localeKey='ui.league.column_rank',textMode='STATIC',textField='Text'},
                {uiPath='default',localeKey='ui.league.column_rank',textMode='DYNAMIC',textField='Text'},
                {uiPath='live',localeKey='ui.league.column_rank',textMode='DYNAMIC',textField='Text'},
                {uiPath='PlayerNameText1',localeKey='ui.league.column_rank',textMode='DYNAMIC',textField='Text'},
                {uiPath='input',localeKey='ui.league.column_rank',textMode='DYNAMIC',textField='Text'}
            } end}
            local owner=_LocalizedUIBindingLogic
            owner:ApplyAll()
            entities.live.TextGUIRendererComponent.Text='실시간 소대 전투력 42'
            _LocalizationService.CurrentLocaleId='en'
            owner:RefreshUntouchedDefaults()
            assert(entities.default.TextGUIRendererComponent.Text=='Rank')
            assert(entities.live.TextGUIRendererComponent.Text=='실시간 소대 전투력 42')
            assert(entities.PlayerNameText1.TextGUIRendererComponent.Text=='순위')
            assert(entities.input.TextGUIRendererComponent.Text=='순위')
            assert(entities.native.TextGUIRendererComponent.Text=='ui.league.column_rank')
        ''')

if __name__=='__main__':unittest.main(verbosity=2)
