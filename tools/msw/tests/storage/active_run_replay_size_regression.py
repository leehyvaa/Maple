"""Manual save size, replay recovery and rollback over authored mLua boundaries.

Combat cues come from the actual boss tick loop. The current CSV-backed codec
and save-size gate are authored. Command effects, native JSON and storage are
host ports; this does not claim Maker compilation, RPC or live storage testing.
"""
import copy
import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests'))
sys.path.insert(0, str(ROOT / 'tools/msw/tests/exploration'))
import boss_skill_expansion_regression as bosses
import manual_command_response_regression as responses


class ActiveRunReplaySizeRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        battle = bosses.BossBattleLoop()
        battle.setUp()
        # a68c9f651: headless skills resolve through the owned-skill reader.
        battle.lua.execute('''
            _SkillDefinitionCatalogLogic.GetOwnedSkill=function(self,id) return _MonsterSkillCatalogLogic:Get(id) end
        ''')
        cls.battle = json.loads(battle.lua.globals().runBoss('boss_dimensional_ruins'))
        responses.ManualCommandResponseRegression.setUpClass()
        cls.h = responses.ManualCommandResponseRegression.h
        cls.lua = cls.h.lua
        cls.h.classes.pop('MasterDataValueLogic', None)
        cls.h.load_class('MasterDataValueLogic', {'CopyValue', 'CopyJsonSafe', 'IsInteger', 'ContainsEveryKey'})
        for name in ('ValidationResultLogic', 'PersistencePayloadCodecLogic',
                     'PersistenceTextKeyCodecLogic', 'PersistenceCodecAliasCatalogLogic'):
            cls.h.load_class(name)
        cls.h.load_class('PlayerSaveCoordinatorComponent', {'BuildByteReport'})
        cls.h.classes.pop('PlayerRunStateComponent', None)
        cls.h.load_class('PlayerRunStateComponent')

    def setUp(self):
        responses.ManualCommandResponseRegression.setUp(self)
        self.lua.execute("_LeagueApplicationSupportLogic={ResolveManualAbandonMatch=function() return {ok=true} end}")
        datasets = {}
        for name in ('DataSetManifestData', 'PersistenceCodecAliasData'):
            with (ROOT / 'RootDesk/MyDesk/Data/Catalogs' / (name + '.csv')).open(
                    encoding='utf-8-sig', newline='') as stream:
                rows = list(csv.DictReader(stream))
            datasets[name] = self.lua.table_from({
                'GetRowCount': lambda _, data=rows: len(data),
                'GetCell': lambda _, i, key, data=rows: data[i - 1].get(key, ''),
            })
        self.lua.globals()._DataService = self.lua.table_from({'GetTable': lambda _, key: datasets[key]})
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv').open(
                encoding='utf-8-sig', newline='') as stream:
            descriptor = next(r for r in csv.DictReader(stream) if r['domainKey'] == 'ActiveRun')
        for key in ('schemaVersion', 'warnBytes', 'maxBytes'):
            descriptor[key] = int(descriptor[key])
        self.lua.globals().activeDescriptor = self.lua.table_from(descriptor)
        self.lua.globals().battleJson = json.dumps(self.battle, ensure_ascii=False, separators=(',', ':'))
        self.lua.execute('''
            _PersistenceDomainRegistryLogic.GetDescriptor=function() return activeDescriptor end
            assert(_PersistenceCodecAliasCatalogLogic:EnsureLoaded())
            function wire(raw)
                local encoded=_PersistencePayloadCodecLogic:EncodePayload(raw,activeDescriptor)
                assert(encoded.ok,encoded.code)
                return encoded.storedJson
            end
            function sizeReport(raw)
                return _PlayerSaveCoordinatorComponent:BuildByteReport({ActiveRun=wire(raw)},{'ActiveRun'})
            end
            battle=_HttpService:JSONDecode(battleJson)
            battle.winner='PARTY';battle.bossMaxHpTotal=1000000;battle.bossHpRemaining=123456
            battle.unitResults={{id='C001',hp=4321,mp=37,alive=true}}
            battle.partyDamageDealt=876544;battle.loot={gold=17}
            for i=3,12 do initial.run.manual.parties['P'..i]={partyId='P'..i,lastCombatReplay=copy(battle)} end
            for _,party in pairs(initial.run.manual.parties) do party.lastCombatReplay=copy(battle) end
            before_payload=_HttpService:JSONEncode(initial)
            local prepared=runState:PrepareEphemeralRuntime(initial,'MANUAL','MANUAL','',1)
            assert(prepared.ok);runState:RestorePayload(prepared.headerJson)
            assert(runState:PublishEphemeralRuntime('run-1',prepared.token))
            headerBefore=runState.PayloadJson
            characters.ClearRunLock=function() end
            _PersistenceUnitOfWorkLogic={Begin=function() return {ok=true} end,
                Commit=function() return {ok=true} end}
            local persist=manager.SaveDomainsAtomicAndWait
            manager.SaveDomainsAtomicAndWait=function(self,keys,reason)
                latestReport=sizeReport(runState.PayloadJson)
                if latestReport.overLimitKey~='' then return false end
                return persist(self,keys,reason)
            end
            _PlayerRunStateSupportLogic.SupportApplyManualCommand=function(self,data,entity,target,
                    profile,runId,command,argument,version,actionId)
                local replay=command=='START_COMBAT' and battle or nil
                return self:SupportBuildManualCommandResult(data,target,{stopReason='NONE'},replay,command,actionId)
            end
        ''')

    def command(self, command='WAIT'):
        self.lua.globals().commandName = command
        return self.lua.eval("_ManualExplorationApplicationLogic:ManualCommand(owner,'run-1',commandName,'',4,'action-1')")

    def test_oversize_wait_move_and_abandon_keep_progress_out_of_storage(self):
        before = self.lua.eval('sizeReport(before_payload)')
        self.assertEqual(before.overLimitKey, 'ActiveRun')
        for command in ('WAIT', 'MOVE_PARTY', 'ABANDON_RUN'):
            with self.subTest(command=command):
                self.setUp()
                result = self.command(command)
                self.assertTrue(result.ok, result.code)
                self.assertEqual(self.lua.eval('sizeReport(runState.PayloadJson).overLimitKey'), '')
                self.assertEqual(self.lua.globals().save_calls, 0)
                if command == 'ABANDON_RUN':
                    self.assertEqual(self.lua.eval('runState:GetData().state'), 'NONE')
                    self.assertIsNone(self.lua.eval("runState:GetEphemeralRuntimeData('run-1')"))
                else:
                    self.assertEqual(self.lua.globals().runState.PayloadJson, self.lua.globals().headerBefore)
                    self.assertEqual(self.lua.eval("#runState:GetAuthoritativeRunData('run-1').run.manual.parties.P01.lastCombatReplay.cues"), len(self.battle['cues']))
        print(f'ACTIVE_RUN_REPLAY_SIZE full={before.totalBytes} headerLimit=196608')

    def test_encoding_does_not_strip_pending_preparation_or_live_replay(self):
        self.lua.execute('''
            initial.run.manual.parties.P01.lastCombatReplay=battle
            initial.run.manual.parties.P02.lastCombatReplay=battle
            initial.run.manual.preparedCombat={preview={preparation=true,cues=copy(battle.cues)}}
            initial.run.manual.pendingRivalBattle={resolution={battle=copy(battle)}}
            local original=_HttpService:JSONEncode(initial)
            local saved=_HttpService:JSONDecode(runState:EncodeData(initial,'MANUAL_COMMAND'))
            assert(saved.run.manual.parties.P01.lastCombatReplay.cues==nil)
            assert(#saved.run.manual.preparedCombat.preview.cues==#battle.cues)
            assert(#saved.run.manual.pendingRivalBattle.resolution.battle.cues==#battle.cues)
            assert(_HttpService:JSONEncode(initial)==original,'input draft mutated')
            assert(#battle.cues>0,'live replay mutated')
        ''')

    def test_full_replay_survives_ram_load_and_ack_without_storage(self):
        result = self.command('START_COMBAT')
        self.assertTrue(result.ok, result.code)
        self.lua.execute('''
            local run=runState:GetAuthoritativeRunData('run-1').run
            local loaded=_ExplorationBattleReplayPersistenceLogic:Load(owner,run)
            assert(loaded.ok and #loaded.replay.cues==#battle.cues)
            assert(next(replay_records)==nil and save_calls==0)
            _PlayerRunStateSupportLogic.SupportApplyManualCommand=actualApplyManualCommand
            local ack=_ManualExplorationApplicationLogic:ManualCommand(owner,'run-1',
                'ACK_BATTLE_REPLAY',run.pendingBattle.battleId,5,'ack-1')
            assert(ack.ok,ack.code)
            assert(runState:GetAuthoritativeRunData('run-1').run.pendingBattle==nil)
            assert(runState:GetAuthoritativeRunData('run-1').run.manual.parties.P01.lastCombatReplay.bossHpRemaining==123456)
        ''')

    def test_existing_save_migrates_once_without_changing_command_version(self):
        h = responses.create_harness()
        h.load_class('PlayerRunStateComponent', {'MigrateToCurrent', 'HasCompleteFrozenManualLayout',
            'BuildPersistenceData', 'CreateWorkingCopy', 'RestorePayload', 'EncodeData'})
        h.load_class('ExplorationFrozenLayoutSupportLogic', {'CollectNodeEncounterRefs'})
        h.lua.globals().oldPayload = self.lua.globals().before_payload
        h.lua.execute('''
            _ContentBuildCatalogLogic={IsSupportedStoredPatchPolicy=function() return true end}
            _ExplorationCombatDefeatDomainLogic={MigrateLegacyCombatDefeatState=function() return {ok=true} end}
            _ManualExplorationRivalPlunderPolicyLogic={EnsureRivalPlunderPolicy=function() return {ok=true} end}
            _ManualRewardSummaryDomainLogic={EnsureRunRecoveredResourcesForRun=function() return {ok=true} end}
            _DungeonExplorationRulesSupportLogic={BuildNodeLayoutFingerprint=function() return 'fixture' end}
            local data=_HttpService:JSONDecode(oldPayload)
            local manual=data.run.manual
            manual.nodeLayoutVersion=1;manual.layoutFingerprint='fixture'
            manual.frozenNodeLayout={N01={nodeType='FARMING'},N02={nodeType='EVENT'},N03={nodeType='BOSS'}}
            manual.frozenEncounterLayout={}
            manual.graph.startOrder={'N01'}
            data.run.settlement.cargo={gold=17}
            migrationBefore=_HttpService:JSONEncode(data)
            local component=_PlayerRunStateComponent
            component:RestorePayload(migrationBefore)
            local result=component:MigrateToCurrent()
            assert(result.ok and result.changed,result.code)
            migrationAfter=component.PayloadJson
            local second=component:MigrateToCurrent()
            assert(second.ok and not second.changed and component.PayloadJson==migrationAfter)
        ''')
        expected = json.loads(h.lua.globals().migrationBefore)
        expected['dataVersion'] += 1
        for party in expected['run']['manual']['parties'].values():
            party['lastCombatReplay'].pop('cues')
        self.assertEqual(json.loads(h.lua.globals().migrationAfter), expected)

    def test_normal_hidden_and_dimensional_boss_hp_are_identical_after_compaction(self):
        self.h.load_class('ManualExplorationBossDomainLogic', {'ApplyBossDamageFromBattle'})
        self.lua.execute('''
            _ManualExplorationBossDomainLogic.GetPersistentBossHpState=function()
                return {ok=true,hp=700000,maxHp=1000000}
            end
            local compacted=runState:BuildPersistenceData(initial).run.manual.parties.P01.lastCombatReplay
            for _,kind in ipairs({'BOSS','HIDDEN_BOSS','DIMENSIONAL_BOSS'}) do
                local originalRun={environment={hiddenBoss={},dimensionalBoss={}}}
                local compactRun=copy(originalRun)
                local original=_ManualExplorationBossDomainLogic:ApplyBossDamageFromBattle(originalRun,battle,kind)
                local reduced=_ManualExplorationBossDomainLogic:ApplyBossDamageFromBattle(compactRun,compacted,kind)
                assert(original.ok and reduced.ok and original.hp==reduced.hp and original.damage==reduced.damage)
                assert(reduced.hp>0 and reduced.hp<700000)
            end
        ''')

    def test_replay_staging_failure_restores_large_runtime_for_retry(self):
        self.lua.execute('''
            runtimeBefore=_HttpService:JSONEncode(runState:GetAuthoritativeRunData('run-1'))
            actualPrepare=_ExplorationBattleReplayPersistenceLogic.PrepareEphemeral
            _ExplorationBattleReplayPersistenceLogic.PrepareEphemeral=function() return {ok=false,code='REPLAY_STAGE_FAILED'} end
        ''')
        result = self.command('START_COMBAT')
        self.assertFalse(result.ok)
        self.assertEqual(result.code, 'REPLAY_STAGE_FAILED')
        self.assertEqual(json.loads(self.lua.eval("_HttpService:JSONEncode(runState:GetAuthoritativeRunData('run-1'))")), json.loads(self.lua.globals().runtimeBefore))
        self.assertEqual(self.lua.globals().runState.PayloadJson, self.lua.globals().headerBefore)
        self.lua.execute('_ExplorationBattleReplayPersistenceLogic.PrepareEphemeral=actualPrepare')
        self.assertTrue(self.command('START_COMBAT').ok)


if __name__ == '__main__':
    unittest.main(verbosity=2)
