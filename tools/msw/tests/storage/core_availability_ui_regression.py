"""Host checks for unknown-value rendering and safe navigation. Native UI remains a Maker gate."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class CoreAvailabilityUI(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ('AccountAvailabilityPresentationLogic', 'ResourceHudPresentationLogic',
                     'DimensionCrystalTooltipPresenterLogic'):
            self.h.load_class(name)
        self.h.load_class('HeadquartersUILogic', {'ApplyResourceHud'})
        self.h.load_class('ExpeditionHeaderUILogic', {'Apply'})
        self.lua = self.h.lua
        self.lua.execute('''
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            _DiagnosticLogLogic={ShouldLogClient=function()return false end}
            _DataStorageService={GetUserDataStorage=function()error('unexpected storage')end,
                GetGlobalDataStorage=function()error('unexpected storage')end}
            function setUnavailable(domain)
                local availability={domains={}}
                for _,key in ipairs({'PlayerCore','Resources','Characters','Inventory','Squads','ActiveRun',
                    'PendingJobs','RunHistory','League','GeneralMail'})do
                    availability.domains[key]={readable=key~=domain,writable=key~=domain}
                end
                _AccountAvailabilityPresentationLogic:ObserveResult('Load',_HttpService:JSONEncode({
                    snapshotMode='PROTECTED',availability=availability}))
            end
        ''')

    def test_scoped_result_cannot_erase_barrier_and_fresh_full_load_clears_it(self):
        self.lua.execute('''
            local p=_AccountAvailabilityPresentationLogic
            setUnavailable('Resources');assert(not p:IsReadable('Resources'))
            p:ObserveResult('GetResourceHud','{"gold":9}')
            assert(not p:IsReadable('Resources'))
            p:ObserveResult('GetResourceHud','{"availability":{"domains":{'
                ..'"Resources":{"readable":true,"writable":true},"Inventory":{"readable":false,"writable":false}}}}')
            assert(not p:IsReadable('Resources') and not p:IsReadable('Inventory'))
            p:ObserveResult('Load','{"characters":[],"activeRun":{},"gold":9}')
            assert(p:IsReadable('Resources') and p.Current==nil)
            setUnavailable('PlayerCore');p:OnEndPlay();assert(p.Current==nil)
        ''')

    def test_independent_history_and_reference_screens_remain_available(self):
        self.lua.execute('''
            local p=_AccountAvailabilityPresentationLogic
            setUnavailable('Resources')
            assert(p:CanNavigate('OPEN_PRODUCT_HOME') and p:CanNavigate('OPEN_SETTINGS'))
            assert(p:CanNavigate('OPEN_RUN_HISTORY') and p:CanNavigate('OPEN_RULE_CODEX'))
            assert(not p:CanNavigate('OPEN_MANAGEMENT') and not p:CanNavigate('OPEN_SHOP'))
            assert(not p:CanNavigate('UNREVIEWED_SCREEN'))
            p.Current.protectedShell=true
            assert(p:CanNavigate('OPEN_PRODUCT_HOME') and not p:CanNavigate('OPEN_RUN_HISTORY'))
        ''')

    def test_unknown_hud_cancels_countup_and_never_renders_stale_or_zero_balances(self):
        self.lua.execute('''
            setUnavailable('Resources')
            local canceled=0
            _UIMotionLogic={CancelCountUp=function()canceled=canceled+1 end,
                RollNumber=function()error('unknown balance animated')end}
            local hq=_HeadquartersUILogic
            hq.ResourceHudText={Text='old'};hq.EnergyHudText={Text='old'};hq.DimensionCrystalHudText={Text='old'}
            hq:ApplyResourceHud(nil,nil,nil)
            assert(canceled==3 and hq.ResourceHudText.Text==hq.EnergyHudText.Text)
            assert(hq.ResourceHudText.Text~='0' and hq.ResourceHudText.Text~='old')
            assert(_ResourceHudPresentationLogic:BuildText(nil,nil,nil,false)~='0')
            _DimensionCrystalTooltipPresenterLogic.TotalAmount=999
            _DimensionCrystalTooltipPresenterLogic.PaidAmount=500
            assert(_DimensionCrystalTooltipPresenterLogic:BuildText()=='ui.support.domain_unavailable')
        ''')

    def test_unknown_identity_is_not_first_level_or_setup_name(self):
        self.lua.execute('''
            setUnavailable('PlayerCore')
            local h=_ExpeditionHeaderUILogic
            h.LevelText={Text='99'};h.NameText={Text='saved-name'}
            h.ExperienceFill={Entity={Enable=true}};h.ProfileButton={Enable=true}
            h:Apply(nil)
            assert(h.LevelText.Text~='1' and h.NameText.Text~='saved-name')
            assert(not h.ProfileButton.Enable and not h.ExperienceFill.Entity.Enable)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
