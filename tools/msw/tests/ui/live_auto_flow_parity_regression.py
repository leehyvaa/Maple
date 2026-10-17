"""Live auto exploration follows the manual flow (2026-10-16 playtest fixes).

Authored methods run in the mlua harness with explicit doubles; this is not Maker proof.
"""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

NEW_JOURNAL_KEYS = ('arrival_window', 'auto_activity_continue', 'auto_pending_encounter')


class JournalKindNamesWhatThePlayerSaw(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('LiveAutoExplorationApplicationLogic', {'JournalKind'})
        self.lua = self.h.lua
        self.lua.execute('''
            app=_LiveAutoExplorationApplicationLogic
            nodes={N01={nodeType='RANDOM'},R01={nodeType='REST'}}
            _ExplorationRunQueryLogic={GetNodeForRun=function(_,run,id)return nodes[id] end}
            _ExplorationJournalDomainLogic={CommandKind=function(_,command)return 'CMD:'..command end}
            function kind(step,node,battles,run)
                run=run or {playerPartyId='P01',autoBattleReplays={}}
                return app:JournalKind(run,step,node or 'N01',battles or 0)
            end
        ''')

    def test_every_wait_is_the_camp_action(self):
        # WAIT is the 야영하기 command whatever the AI's reason; there is no separate stand-by action.
        self.lua.execute('''
            assert(kind({command='WAIT',reason='CAMP_RECOVER'})=='WAIT')
            assert(kind({command='WAIT',reason='DEFEAT_RECOVERY_CAMP'})=='WAIT')
            assert(kind({command='WAIT',reason='BT_WAIT_FALLBACK'})=='WAIT')
            assert(kind({command='WAIT'})=='WAIT')
        ''')

    def test_scheduler_steps_name_nothing_except_a_chosen_rest(self):
        self.lua.execute('''
            assert(kind({command='ARRIVAL_WINDOW',reason='NODE_FUNCTION_COOLDOWN'})=='')
            assert(kind({command='ARRIVAL_WINDOW',reason='USER_CHOICE'},'R01')=='REST')
            assert(kind({command='AUTO_ACTIVITY_CONTINUE'})=='')
            assert(kind({command='AUTO_PENDING_ENCOUNTER'})=='')
            assert(kind({command='MOVE_PARTY'})=='CMD:MOVE_PARTY')
        ''')

    def test_a_new_player_battle_names_its_outcome(self):
        self.lua.execute('''
            local run={playerPartyId='P01',autoBattleReplays={
                {partyId='P01',encounterKind='NORMAL',replay={winner='PARTY'}},
                {partyId='P02',encounterKind='NORMAL',replay={winner='MONSTER'}},
                {partyId='P01',encounterKind='RIVAL',replay={winner='RIVAL'}}}}
            assert(kind({command='MOVE_PARTY'},'N01',0,run)=='RIVAL_LOSS')
            assert(kind({command='MOVE_PARTY'},'N01',2,run)=='RIVAL_LOSS')
            assert(kind({command='MOVE_PARTY'},'N01',3,run)=='CMD:MOVE_PARTY','older battles are not this step')
            run.autoBattleReplays[3]=nil
            assert(kind({command='WAIT',reason='CAMP_RECOVER'},'N01',0,run)=='MONSTER')
            run.autoBattleReplays[1].replay.winner='MONSTER'
            assert(kind({command='MOVE_PARTY'},'N01',0,run)=='MONSTER_LOSS')
        ''')


class JournalCopyNeverShowsKeys(unittest.TestCase):
    def test_unknown_kind_reads_as_arrival_and_new_keys_have_copy(self):
        h = create_harness()
        h.lua.execute("function Vector2(x,y) return {x=x,y=y} end")
        h.load_class('ExplorationJournalPresenterLogic', {'Copy', 'ActionText'})
        h.lua.execute('''
            known={['ui.manual.journal.action.wait']='camp',['ui.manual.journal.action.arrival']='arrived'}
            _PresentationCopyCatalogLogic={Text=function(_,key)return known[key] or key end}
            local p=_ExplorationJournalPresenterLogic
            assert(p:ActionText('WAIT')=='camp' and p:ActionText('STANDBY')=='camp', 'a retired STANDBY row reads as camp')
            assert(p:ActionText('ARRIVAL_WINDOW')=='arrived','an uncatalogued kind must not show its key')
        ''')
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/LocaleAdventureData.csv').open(encoding='utf-8-sig', newline='') as f:
            rows = {r[0]: r for r in csv.reader(f)}
        keys = (ROOT / 'RootDesk/MyDesk/Data/Catalogs/ContentLocaleKeys.csv').read_text(encoding='utf-8-sig').split()
        for name in NEW_JOURNAL_KEYS:
            key = 'ui.manual.journal.action.' + name
            self.assertIn(key, rows)
            self.assertTrue(all(cell.strip() for cell in rows[key][1:]), key)
            self.assertIn(key, keys)


class SkillChoiceResetKeepsVisibleLayout(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('SkillChoiceUILogic', {'ResetSession'})
        self.lua = self.h.lua
        self.lua.execute('''
            ui=_SkillChoiceUILogic;calls={}
            ui.ScreenRoot={EnabledInHierarchy=true}
            for _,name in ipairs({'HideLearningSkillTooltip','InvalidatePendingRequest','CloseSkillConfirmPopup'}) do
                ui[name]=function()table.insert(calls,name)end
            end
            ui.ConfigureGrowthLayout=function(_,enabled)table.insert(calls,'layout:'..tostring(enabled))end
            _CharacterGrowthPresentationLogic={Clear=function()table.insert(calls,'clear')end}
            function has(name) for _,c in ipairs(calls) do if c==name then return true end end return false end
        ''')

    def test_route_away_while_visible_keeps_growth_panels(self):
        # 2026-10-16: the level-up summary flashed the classic skill layout for a frame while fading out.
        self.lua.execute('''
            ui:ResetSession()
            assert(has('HideLearningSkillTooltip') and has('InvalidatePendingRequest') and has('CloseSkillConfirmPopup'))
            assert(not has('clear') and not has('layout:false'))
        ''')

    def test_hidden_screen_still_clears_presentation(self):
        self.lua.execute('''
            ui.ScreenRoot.EnabledInHierarchy=false
            ui:ResetSession()
            assert(has('clear') and has('layout:false'))
        ''')


class ReplaySpeedCycleCatalog(unittest.TestCase):
    def test_authored_cycle_is_half_normal_double(self):
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/ExpeditionPresentationRuleData.csv').open(encoding='utf-8-sig', newline='') as f:
            rows = [r for r in csv.DictReader(f) if r['groupId'] == 'REPLAY_SPEED' and r['enabled'] == 'true']
        speeds = [float(r['value']) for r in sorted(rows, key=lambda r: int(r['sortOrder']))]
        self.assertEqual(speeds, [0.5, 1.0, 2.0])


if __name__ == '__main__':
    unittest.main(verbosity=2)
