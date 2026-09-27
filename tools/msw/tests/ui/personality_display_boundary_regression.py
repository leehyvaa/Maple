"""Authored personality formatting and owner tooltip with explicit native UI/locale ports."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class PersonalityDisplayBoundaryRegression(unittest.TestCase):
    def test_snapshot_formatter_and_owner_tooltip_preserve_names_values_and_cleanup(self):
        h = create_harness()
        h.load_class('CharacterPersonalityDisplaySupportLogic', {
            'NormalizePersonalityTag', 'FormatDisplayName', 'PersonalityNameFromSnapshot',
            'PersonalityDescriptionFromSnapshot', 'FormatPersonalityModifiersFromSnapshot',
        })
        h.load_class('PersonalityTagLogic')
        h.load_class('CharacterDetailUILogic', {
            'ShowPersonalityTooltip', 'HidePersonalityTooltip', 'TogglePersonalityTooltip',
        })
        h.lua.execute('''
            local display = _CharacterPersonalityDisplaySupportLogic
            local owner = _CharacterDetailUILogic
            _PresentationCopyCatalogLogic = {Text=function(self,key)
                local text={['test.prefix']='Brave',['test.name']='Bold',['test.description']='Description',
                    ['personality.effect.mobility']='Mobility {value}'}
                return text[key] or key
            end}
            local snapshot={personalityDefinitions={BOLD={namePrefixLocaleKey='test.prefix',
                traitNameLocaleKey='test.name',descriptionLocaleKey='test.description',modifiers={mobilityFlat=3}}}}
            local character={personalityTag='BOLD'}
            owner.Snapshot=snapshot
            owner.CurrentCharacter=function() return character end
            owner.PersonalityTooltip={Enable=false}
            owner.PersonalityTooltipTitle={Text=''}
            owner.PersonalityTooltipDescription={Text=''}
            owner.PersonalityTooltipEffects={Text=''}
            assert(display:FormatDisplayName(snapshot,'Alice','BOLD','GENERATED')=='Brave Alice')
            assert(display:FormatDisplayName(snapshot,'Alice','BOLD','CUSTOM')=='Alice')
            assert(display:FormatDisplayName(nil,'Alice','','GENERATED')=='Alice')
            assert(display:FormatDisplayName(snapshot,'','BOLD','GENERATED')=='')
            -- A formatter needs no owner singleton, even while used by promotion comparison.
            _CharacterDetailUILogic=nil
            assert(display:PersonalityNameFromSnapshot(snapshot,'BOLD')=='Bold')
            assert(display:PersonalityDescriptionFromSnapshot(snapshot,'BOLD')=='Description')
            assert(string.find(display:FormatPersonalityModifiersFromSnapshot(snapshot,'BOLD'),'Mobility +3',1,true))
            owner:ShowPersonalityTooltip()
            assert(owner.PersonalityTooltip.Enable and owner.PersonalityTooltipTitle.Text=='Bold')
            assert(owner.PersonalityTooltipDescription.Text=='Description')
            assert(string.find(owner.PersonalityTooltipEffects.Text,'Mobility +3',1,true))
            owner:TogglePersonalityTooltip(); assert(not owner.PersonalityTooltip.Enable)
            owner:TogglePersonalityTooltip(); assert(owner.PersonalityTooltip.Enable)
            character=nil; owner:ShowPersonalityTooltip(); assert(not owner.PersonalityTooltip.Enable)
            owner:HidePersonalityTooltip(); owner:HidePersonalityTooltip()
            assert(snapshot.personalityDefinitions.BOLD.modifiers.mobilityFlat==3)
            assert(snapshot.personalityDefinitions.BOLD.namePrefixLocaleKey=='test.prefix')
            owner.PersonalityTooltip=nil; owner:HidePersonalityTooltip()
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
