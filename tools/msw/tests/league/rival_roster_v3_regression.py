"""Authored league/registration methods; native storage and clock are explicit ports."""
import copy
import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.balance.power_host import PowerHost
from tools.msw.balance.power_simulator import base_build


class LeagueRivalV3Tests(unittest.TestCase):
    def setUp(self):
        self.h = PowerHost(ROOT, gates={})
        self.reference = []
        for i in range(3):
            build = base_build('physical', 10)
            build['character'].update(level=30+i, promotion=i)
            self.reference.append(self.h.snapshot(build))
        rows = [dict(grade=r['grade'], recommendedPower=int(r['recommendedPower']))
                for r in self.h.rows('DungeonCatalogData') if r['enabled']=='true']
        self.h.lua.globals()._DungeonCatalogLogic = self.h.table({'GetDungeons':lambda *_:self.h.table(rows)})

    def tearDown(self):
        self.h.verify()

    def season(self, tier='SILVER', ghosts=None):
        request = dict(tier=self.h.plain(self.h.call('LeagueCatalogLogic','GetTier',tier)),
                       anchorPower=self.h.call('LeagueRivalRosterLogic','GradeAnchor',
                          'HIGHEST' if tier=='DIAMOND' else 'INTERMEDIATE'),
                       growthReference=copy.deepcopy(self.reference), ownerId='SELF', seasonSeed=77,
                       seasonIndex=1, nowUtcMs=1000, playerPower=1234, ghosts=ghosts or [])
        result=self.h.plain(self.h.call('LeagueSeasonDomainLogic','CreateSeason',request))
        self.assertTrue(result['ok'],result)
        return result['season']

    def ghost(self, owner, size=3):
        # Since the 2026-10-23 duel revamp the Diamond registry holds DIAMOND battleSize (5) members.
        generated=self.h.plain(self.h.call('RivalSquadGenerationLogic','BuildSquadOfSize',
                                          copy.deepcopy(self.reference),7740,31,'fixture:ghost',size))
        row=self.h.plain(self.h.call('AsyncSnapshotLogic','Publish',
                  dict(publicOwnerId=owner,combatants=generated['combatants'],power=7740),1000,10000,1))
        row.update(active=True,leagueTierId='DIAMOND')
        if size==5:
            # Duel defences publish one formation per Diamond game (slots into combatants plus cells).
            row['formations']=[dict(slots=[1,2,3,4,5],cells=[4,12,1,9,17]) for _ in range(3)]  # distinct lists per game
        return row

    def test_fixed_rosters_migration_and_real_scheduled_encounters(self):
        season=self.season()
        again=self.season()
        self.assertEqual(season,again)
        self.assertTrue(all(t['power']==4580 for t in season['teams'][1:]))
        reference=copy.deepcopy(self.reference)
        reference[0]['level']=99
        original=copy.deepcopy(season)
        original['standings'][2]['points']=42
        migrated=self.h.table(copy.deepcopy(original))
        result=self.h.call('LeagueRivalRosterLogic','RebuildGeneratedTeams',migrated,reference,'SELF')
        self.assertTrue(result.ok)
        rebuilt=self.h.plain(migrated)
        self.assertEqual(rebuilt['schedule'],original['schedule'])
        self.assertEqual(rebuilt['standings'],original['standings'])
        self.assertEqual([t['teamId'] for t in rebuilt['teams']],[t['teamId'] for t in original['teams']])
        self.assertEqual(rebuilt['teams'][1]['members'][0]['level'],99)
        g=self.h.lua.globals()
        g.fixtureSeason=migrated
        self.h.lua.execute('''
            fixtureData={season=fixtureSeason,pendingMatch={active=true,phase='REGULAR',roundIndex=1}}
            _LeagueApplicationLogic.ResolveDomains=function() return {
                league={GetData=function() return fixtureData end},
                core={GetOrCreatePublicOwnerId=function() return 'SELF' end}} end
        ''')
        match=self.h.plain(self.h.call('LeagueRivalRosterLogic','ResolveRunMatch',g.fixtureData,'SELF','squad-league'))
        self.assertTrue(match['ok'],match)
        groups=self.h.plain(self.h.call('LeagueScheduleDomainLogic','ResolveRoundGroups',rebuilt['schedule'],1,1))
        expected=[rebuilt['teams'][int(i)-1]['teamId'] for i in groups['playerGroup'] if i!=1]
        self.assertEqual([p['leagueTeamId'] for p in match['parties']],expected)
        self.assertEqual(len(match['parties']),5)
        self.assertTrue(all(sum(c['power'] for c in p['combatants'])==4580 for p in match['parties']))
        self.assertIsNone(self.h.call('LeagueRivalRosterLogic','ResolveRunMatch',{},'SELF','squad-regular'))

    def test_rejected_first_entry_keeps_growth_unfrozen_until_success(self):
        season=self.season()
        season['rosterGrowthFrozen']=False
        g=self.h.lua.globals()
        g.fixtureSeason=self.h.table(season)
        g.fixtureReference=self.h.table(copy.deepcopy(self.reference))
        self.h.lua.globals()._LeagueApplicationLogic
        self.h.lua.execute('''
            fixtureBlock=''
            fixtureDomains={league={GetData=function() return fixtureData end,
                HasPendingSettlement=function() return false end,
                SetPendingMatch=function(_,data,pending) data.pendingMatch=pending end,
                Store=function(_,value) fixtureSaved=_MasterDataValueLogic:CopyValue(value) end},
                core={GetOrCreatePublicOwnerId=function() return 'SELF' end,
                    GetExpeditionProgression=function() return {level=2} end},
                runState={GetData=function() return {version=1} end}}
            _LeagueApplicationLogic.ResolveDomains=function() return fixtureDomains end
            _LeagueApplicationLogic.EnsureSeason=function() return {ok=true,mutated=true} end
            _LeagueApplicationLogic.ValidateRoster=function() return {ok=true,memberIds={'C1','C2','C3'},power=1600} end
            _LeagueApplicationLogic.IsRunSlotFree=function() return fixtureBlock~='SLOT' end
            _LeagueApplicationLogic.AssignLeagueSquad=function()
                return {ok=fixtureBlock~='ASSIGN',code='ASSIGN_FAILED',squadId='squad-league'} end
            _LeagueRivalRosterLogic.ReferenceRoster=function() return fixtureReference end
            _LeagueDungeonSelectionPolicyLogic.SelectMatchDungeon=function()
                return {ok=fixtureBlock~='DUNGEON',code='DUNGEON_FAILED',dungeonId='DUN_MID_FOREST',themeId='FOREST'} end
            _LeagueTicketPolicyLogic.Consume=function(_,ticket)
                if fixtureBlock=='TICKET' then return {ok=false,code='LEAGUE_TICKET_EMPTY'} end
                ticket.balance=ticket.balance-1
                return {ok=true}
            end
            _LeagueTicketPolicyLogic.Refund=function(_,ticket) ticket.balance=ticket.balance+1 end
            _UtcSchedulePolicyLogic.NowUtcMs=function() return 1000 end
            fixtureReset=function()
                fixtureData={dataVersion=1,hasSeason=true,season=_MasterDataValueLogic:CopyValue(fixtureSeason),
                    ticket={balance=1},pendingMatch={active=false},pendingSettlement={active=false}}
                fixtureSaved=nil
            end
        ''')
        for block in ('TICKET','SLOT','DUNGEON','ASSIGN'):
            with self.subTest(block=block):
                g.fixtureReset()
                g.fixtureBlock=block
                result=self.h.plain(self.h.call('LeagueApplicationLogic','BeginMatch',{},
                    '{"entryIntent":"MATCH","expectedEntryVersion":1,"memberIds":["C1","C2","C3"]}', 'DENIED',False))
                self.assertFalse(result['ok'],result)
                saved=self.h.plain(g.fixtureSaved or g.fixtureData)
                self.assertFalse(saved['season']['rosterGrowthFrozen'])
                self.assertEqual(saved['season']['teams'],season['teams'])
                self.assertEqual(saved['ticket']['balance'],1)
        g.fixtureReset()
        g.fixtureBlock=''
        reference=copy.deepcopy(self.reference)
        for snapshot in reference: snapshot.update(level=99,promotion=4)
        g.fixtureReference=self.h.table(reference)
        self.assertTrue(self.h.call('LeagueApplicationLogic','BeginMatch',{},
            '{"entryIntent":"MATCH","expectedEntryVersion":1,"memberIds":["C1","C2","C3"]}', 'ACCEPTED',False).ok)
        saved=self.h.plain(g.fixtureSaved)
        self.assertTrue(saved['season']['rosterGrowthFrozen'])
        self.assertTrue(all(c['level']==99 and c['promotion']==4 for t in saved['season']['teams'][1:] for c in t['members']))
        self.assertEqual(saved['ticket']['balance'],0)

    def test_direct_diamond_entry_reselects_retired_or_missing_marked_members(self):
        g=self.h.lua.globals()
        g.fixtureSeason=self.h.table(self.season('DIAMOND'))
        self.h.lua.globals()._LeagueApplicationLogic
        self.h.lua.execute('''
            fixtureMissing=false
            fixtureData={dataVersion=1,hasSeason=true,season=fixtureSeason,ticket={balance=1},pendingMatch={active=false},
                diamondRoster={memberIds={'1','2','3'},setupComplete=true,publicationPending=false}}
            fixtureDomains={league={GetData=function() return fixtureData end,
                HasPendingSettlement=function() return false end},
                core={GetExpeditionProgression=function() return {level=2} end},
                characters={FindCharacter=function(_,id)
                    if id=='1' then if fixtureMissing then return nil end; return {retired=true} end
                    return {retired=false}
                end}}
            _LeagueApplicationLogic.ResolveDomains=function() return fixtureDomains end
            _LeagueApplicationLogic.EnsureSeason=function() return {ok=true,mutated=false} end
            _LeagueApplicationLogic.ValidateRoster=function() return {ok=true,memberIds={'4','5','6'},power=1600} end
            _UtcSchedulePolicyLogic.NowUtcMs=function() return 1000 end
            _DiamondLeagueRegistrationLogic.Register=function(_,owner,domains,data,ids,action)
                assert(ids[1]=='4' and ids[3]=='6' and action=='REPLACE')
                return {ok=true,registrationOnly=true}
            end
        ''')
        for missing in (False, True):
            with self.subTest(missing=missing):
                g.fixtureMissing=missing
                result=self.h.call('LeagueApplicationLogic','BeginMatch',{},
                    '{"entryIntent":"REGISTER","expectedEntryVersion":1,"memberIds":["4","5","6"]}', 'REPLACE',False)
                self.assertTrue(result.ok)
                self.assertTrue(result.registrationOnly)
                self.assertEqual(g.fixtureData.ticket.balance,1)
                self.assertFalse(g.fixtureData.pendingMatch.active)

    def test_diamond_foreign_actual_rosters_and_storage_envelope(self):
        ghosts=[self.ghost('USER_'+str(i)) for i in range(11)]
        season=self.season('DIAMOND',ghosts)
        self.assertTrue(all(t['source']=='USER_GHOST' for t in season['teams'][1:]))
        for team,row in zip(season['teams'][1:],ghosts):
            self.assertEqual(team['publicOwnerId'],row['publicOwnerId'])
            for actual,source in zip(team['members'],row['combatants']):
                for field in ('power','stats','skillSlots','equipmentBonuses','uniqueSkillId','modifiers',
                              'personalityApplied','physicalReductionBp','magicReductionBp'):
                    self.assertEqual(actual[field],source[field])
        descriptor=next(r for r in self.h.rows('PersistenceDomainData') if r['domainKey']=='League')
        size=len(json.dumps(season,ensure_ascii=False,separators=(',',':')).encode('utf-8'))
        self.assertLess(size,int(descriptor['maxBytes']))
        fallback=self.season('DIAMOND',[self.ghost('SELF')])
        self.assertTrue(all(t['source']=='GENERATED' and t['power']==7740 for t in fallback['teams'][1:]))

    def test_manual_and_auto_start_must_match_the_open_league_entry(self):
        g=self.h.lua.globals()
        g.fixtureSeason=self.h.table(self.season())
        snapshots=copy.deepcopy(self.reference)
        for i,snapshot in enumerate(snapshots): snapshot['characterId']='C'+str(i+1)
        g.fixtureSnapshots=self.h.table(snapshots)
        self.h.lua.globals()._ManualExplorationLogic
        self.h.lua.execute('''
            DateTime={UtcNow={Elapsed=1000}}
            fixturePending={active=true,phase='REGULAR',roundIndex=1,dungeonId='DUN_MID_FOREST',squadId='squad-league',clientActionId='ENTRY',
                progressMode='MANUAL',memberIds={'C1','C2','C3'}}
            fixtureLeagueData={season=fixtureSeason,pendingMatch=fixturePending}
            fixtureOwner={GetComponent=function(_,name)
                if name=='script.PlayerLeagueComponent' then return {GetData=function() return fixtureLeagueData end} end
                if name=='script.PlayerCoreDataComponent' then return {GetOrCreatePublicOwnerId=function() return 'SELF' end} end
            end}
            _ManualExplorationLogic.GetPartyCountForDungeon=function() return 6 end
        ''')
        correct={'dungeonId':'DUN_MID_FOREST','recommendedPower':3620}
        def start(mode,dungeon=correct,roster=snapshots,action='ENTRY-run'):
            if mode=='MANUAL':
                value=self.h.call('PlayerRunStateSupportLogic','SupportBuildManualRivalMatch',
                    g.fixtureOwner,roster,dungeon,77,1,{},'squad-league',action)
                return self.h.plain(value.matched)
            value=self.h.call('PendingJobSupportLogic','SupportBuildAutoExplorationRivals',
                g.fixtureOwner,{'squadId':'squad-league'},roster,dungeon,{'dataVersion':1},1000,{},'',None)
            return self.h.plain(value.matchedRivals)
        for mode in ('MANUAL','AUTO'):
            g.fixturePending.progressMode=mode
            good=start(mode)
            self.assertTrue(good['ok'],good)
            self.assertEqual(len(good['parties']),5)
            g.fixturePending.squadId='squad-01'
            with self.subTest(mode=mode,kind='SQUAD'):
                bad=start(mode)
                self.assertFalse(bad['ok'])
                self.assertEqual(bad['code'],'LEAGUE_MATCH_SQUAD_MISMATCH')
            g.fixturePending.squadId='squad-league'
            if mode=='MANUAL':
                with self.subTest(mode=mode,kind='ACTION'):
                    bad=start(mode,action='UNRELATED-run')
                    self.assertFalse(bad['ok'])
                    self.assertEqual(bad['code'],'LEAGUE_MATCH_ACTION_MISMATCH')
            for bad_dungeon in ('DUN_LOW_FOREST',''):
                with self.subTest(mode=mode,kind='DUNGEON',dungeon=bad_dungeon):
                    bad=start(mode,dict(correct,dungeonId=bad_dungeon))
                    self.assertFalse(bad['ok'])
                    self.assertEqual(bad['code'],'LEAGUE_MATCH_DUNGEON_MISMATCH')
            wrong=copy.deepcopy(snapshots)
            wrong[0]['characterId']='OTHER_OWNED_MEMBER'
            with self.subTest(mode=mode,kind='ROSTER'):
                bad=start(mode,roster=wrong)
                self.assertFalse(bad['ok'])
                self.assertEqual(bad['code'],'LEAGUE_MATCH_ROSTER_MISMATCH')
            g.fixturePending.progressMode='AUTO' if mode=='MANUAL' else 'MANUAL'
            with self.subTest(mode=mode,kind='MODE'):
                bad=start(mode)
                self.assertFalse(bad['ok'])
                self.assertEqual(bad['code'],'LEAGUE_MATCH_MODE_MISMATCH')

    def test_high_level_full_user_rosters_and_completed_history_fit_storage(self):
        for snapshot in self.reference: snapshot.update(level=90,promotion=4)
        generated=self.h.plain(self.h.call('RivalSquadGenerationLogic','BuildSquad',
                                          copy.deepcopy(self.reference),100000,77,'fixture:high'))
        published=self.h.plain(self.h.call('AsyncSnapshotLogic','Publish',
            dict(publicOwnerId='OTHER',combatants=generated['combatants'],power=100000),1000,10000,1))
        ghosts=[]
        for i in range(11):
            row=copy.deepcopy(published)
            row.update(publicOwnerId='HIGH_'+str(i),active=True,leagueTierId='DIAMOND')
            ghosts.append(row)
        season=self.h.table(self.season('DIAMOND',ghosts))
        for _ in range(30): self.assertTrue(self.h.call('LeagueSeasonDomainLogic','ApplyRegularRound',season,10000).ok)
        current=self.h.plain(season)
        descriptor=next(r for r in self.h.rows('PersistenceDomainData') if r['domainKey']=='League')
        size=len(json.dumps(current,ensure_ascii=False,separators=(',',':')).encode('utf-8'))
        self.assertTrue(all(t['source']=='USER_GHOST' for t in current['teams'][1:]))
        self.assertLess(size,int(descriptor['maxBytes']))

    def test_registry_filters_self_inactive_other_tier_and_duplicates(self):
        storage=self.h.lua.globals()._DiamondLeagueRosterStorageLogic
        self.h.lua.execute('_SharedEndgameStorageLogic.IsDurableRelease=function() return false end')
        rows=[self.ghost('SELF',5),self.ghost('A',5),self.ghost('A',5),self.ghost('B',5),self.ghost('C',5),
              self.ghost('OLD_THREE')]
        rows[3]['active']=False
        rows[4]['leagueTierId']='PLATINUM'
        rows.append(dict(rows[0],publicOwnerId='BROKEN',combatants=3))
        storage.MakerRosters=self.h.table({str(i):r for i,r in enumerate(rows)})
        result=self.h.plain(self.h.call('DiamondLeagueRosterStorageLogic','Query','SELF'))
        self.assertEqual([r['publicOwnerId'] for r in result['snapshots']],['A'])

    def test_invalid_diamond_candidates_do_not_displace_available_user_teams(self):
        invalid=self.ghost('INVALID')
        invalid['combatants'][0]['stats']={}
        valid=[self.ghost('OTHER_'+str(i)) for i in range(11)]
        ghosts=[self.ghost('SELF'),invalid,valid[0],copy.deepcopy(valid[0])]+valid[1:]
        season=self.season('DIAMOND',ghosts)
        self.assertEqual([t['publicOwnerId'] for t in season['teams'][1:]],[g['publicOwnerId'] for g in valid])
        self.assertTrue(all(t['source']=='USER_GHOST' for t in season['teams'][1:]))

    def wire_registration_owner(self):
        self.h.lua.execute('''
            fixtureDomains.league._T={}
            fixtureDomains.league.PayloadJson=_HttpService:JSONEncode(fixtureDomains.league:GetData())
            local store=fixtureDomains.league.Store
            fixtureDomains.league.Store=function(self,data)
                store(self,data);self.PayloadJson=_HttpService:JSONEncode(self:GetData())
            end
            fixtureSave={Closing=false,CanWriteDomains=function()return true end,QueueBusinessContinuation=function()end}
            _UtilLogic={NewGuid=function()return 'synthetic-diamond-continuation'end}
            fixtureOwner={GetComponent=function(_,name)
                if name=='script.PlayerSaveCoordinatorComponent'then return fixtureSave end
                return nil
            end}
            _LeagueApplicationSupportLogic.ResolveDomains=function()return fixtureDomains end
            _PersistenceResiliencePortLogic.ReadRequestIdentity=function()return {requestId='ACTION',requestOperation='RequestStartLeagueMatch'}end
        ''')

    def test_registration_recovers_frozen_setup_without_ticket_or_marker_loss(self):
        season=self.season('DIAMOND')
        g=self.h.lua.globals()
        g.fixtureSeason=self.h.table(season)
        g.fixtureReference=self.h.table(self.reference)
        # Load production entry points before replacing only external dependencies.
        self.h.lua.globals()._DiamondLeagueRegistrationLogic
        self.h.lua.globals()._LeagueApplicationLogic
        self.h.lua.execute('''
            DateTime={UtcNow={Elapsed=1000}}
            fixtureData={hasSeason=true,season=fixtureSeason,ticket={balance=0}}
            fixtureSaved=nil; fixtureCommitCount=0; fixtureFailPublish=true; fixtureFailBuild=false
            fixtureLeague={
                GetData=function() return fixtureSaved or fixtureData end,
                Store=function(_,data)
                    fixtureSaved=_MasterDataValueLogic:CopyValue(data)
                    fixtureSaved.dataVersion=(data.dataVersion or 1)+1
                end}
            fixtureDomains={league=fixtureLeague,
                characters={BuildCombatantSnapshot=function(_,id) return fixtureReference[((tonumber(id)-1)%3)+1] end,
                    FindCharacter=function(_,id) return {characterId=id,retired=false} end},
                core={GetOrCreatePublicOwnerId=function() return 'SELF' end,
                    GetExpeditionProfile=function() return {name='Test',emblemId=''} end}, inventory={}}
            _PersistenceDomainRegistryLogic={LeagueKey='League'}
            _PersistenceUnitOfWorkLogic={
                Begin=function() return {ok=true} end,
                Commit=function() fixtureCommitCount=fixtureCommitCount+1; return {ok=true} end}
            _LeagueApplicationSupportLogic={ResolveProfile=function() return {name='Test',emblemId=''} end}
            _DiamondLeagueRosterStorageLogic.Query=function() return {ok=true,snapshots={}} end
            _DiamondLeagueRosterStorageLogic.Publish=function(_,snapshot)
                fixturePublished=_MasterDataValueLogic:CopyValue(snapshot)
                return {ok=not fixtureFailPublish,code=fixtureFailPublish and 'SAVE_FAILED' or 'OK'} end
            _DiamondLeagueRosterStorageLogic.ConfirmPublication=function(_,attempt)
                fixturePublished=_MasterDataValueLogic:CopyValue(attempt.snapshot)
                return {ok=not fixtureFailPublish,code=fixtureFailPublish and 'SAVE_FAILED' or 'OK'} end
            fixtureBuild=_LeagueTeamDomainLogic.BuildSeasonTeams
            _LeagueTeamDomainLogic.BuildSeasonTeams=function(self,request)
                if fixtureFailBuild then return {ok=false,code='BUILD_FAILED'} end
                return fixtureBuild(self,request) end
        ''')
        self.wire_registration_owner()
        ids=['1','2','3','4','5','6']
        cells=[4,12,1,9,17]
        # Game 2 swaps member 5 for member 6; memberIds is the distinct union in first-use order.
        formations=[dict(memberIds=ids[:5],cells=list(cells)),dict(memberIds=['1','2','3','4','6'],cells=list(cells)),
                    dict(memberIds=ids[:5],cells=list(cells))]
        def register():
            return self.h.plain(self.h.call('DiamondLeagueRegistrationLogic','Register',g.fixtureOwner,g.fixtureDomains,
                                            g.fixtureData,ids,'ACTION',formations))
        first=register()
        self.assertFalse(first['ok'])
        self.assertEqual(self.h.plain(g.fixtureSaved.diamondRoster.memberIds),ids)
        self.assertFalse(g.fixtureSaved.diamondRoster.setupComplete)
        self.assertEqual(g.fixtureSaved.ticket.balance,0)
        g.fixtureData=g.fixtureSaved
        g.fixtureFailPublish=False
        g.fixtureFailBuild=True
        failed=register()
        self.assertFalse(failed['ok'])
        # A request cannot replace the frozen plan; only the server continuation advances it.
        self.assertFalse(self.h.call('DiamondLeagueRegistrationLogic','FlushPublication',g.fixtureOwner,g.fixtureDomains,g.fixtureData).ok)
        self.assertTrue(g.fixtureData.diamondRoster.publicationPending)
        self.assertTrue(self.h.call('DiamondLeagueRegistrationLogic','IsRequired',g.fixtureData))
        success=self.h.plain(self.h.call('DiamondLeagueRegistrationLogic','Finalize',g.fixtureOwner))
        self.assertTrue(success['ok'],success)
        self.assertTrue(success['registrationOnly'])
        self.assertTrue(g.fixtureSaved.diamondRoster.setupComplete)
        self.assertEqual(g.fixtureSaved.ticket.balance,0)
        self.assertEqual(self.h.plain(g.fixtureSaved.diamondRoster.memberIds),ids)
        self.assertTrue(g.fixtureSaved.season.rosterGrowthFrozen)
        self.assertTrue(all(c.get('characterId') is None for c in self.h.plain(g.fixturePublished.combatants)))
        self.assertEqual(len(self.h.plain(g.fixturePublished.combatants)),6)
        self.assertEqual(self.h.plain(g.fixturePublished.formations),
                         [dict(slots=[1,2,3,4,5],cells=cells),dict(slots=[1,2,3,4,6],cells=cells),dict(slots=[1,2,3,4,5],cells=cells)])
        self.assertTrue(self.h.call('DiamondLeagueRegistrationLogic','HasUsableMarker',g.fixtureDomains,g.fixtureSaved.diamondRoster))
        self.h.lua.execute('fixtureDomains.characters.FindCharacter=function(_,id) return {retired=id=="1"} end')
        self.assertFalse(self.h.call('DiamondLeagueRegistrationLogic','HasUsableMarker',g.fixtureDomains,g.fixtureSaved.diamondRoster))
        self.h.lua.execute('fixtureDomains.characters.BuildCombatantSnapshot=function(_,id) return fixtureReference[((tonumber(id)-1)%3)+1] end')
        g.fixtureData=g.fixtureSaved
        g.fixtureFailBuild=False
        replacement=self.h.plain(self.h.call('DiamondLeagueRegistrationLogic','Register',g.fixtureOwner,g.fixtureDomains,
                                              g.fixtureData,['6','7','8','9','10'],'REPLACE',
                                              [dict(memberIds=['6','7','8','9','10'],cells=list(cells)) for _ in range(3)]))
        self.assertTrue(replacement['ok'],replacement)
        self.assertEqual(self.h.plain(g.fixtureSaved.diamondRoster.memberIds),['6','7','8','9','10'])
        self.assertEqual(g.fixtureSaved.diamondRoster.version,2)

    def test_publication_waits_for_durable_tier_and_retries_failures(self):
        g=self.h.lua.globals()
        self.h.lua.globals()._DiamondLeagueRegistrationLogic
        self.h.lua.execute('''
            DateTime={UtcNow={Elapsed=1000}}
            fixtureMemory={dataVersion=2,season={tierId='PLATINUM'},diamondRoster={publicationPending=true,version=3}}
            fixtureDurable={season={tierId='DIAMOND'}}
            fixturePublishCalls=0; fixtureSaveFails=true; fixturePublicFails=false
            fixtureDomains={league={_T={},GetData=function() return fixtureMemory end,
                Store=function(_,data) fixtureMemory=_MasterDataValueLogic:CopyValue(data); fixtureMemory.dataVersion=(data.dataVersion or 1)+1 end},
                core={GetOrCreatePublicOwnerId=function()return 'SELF'end,GetExpeditionProfile=function()return {name='Test',emblemId=''}end}}
            _PersistenceDomainRegistryLogic={LeagueKey='League'}
            _PersistenceUnitOfWorkLogic={Begin=function() return {ok=true} end,
                Commit=function(_,unit,options)
                    assert(options.forceSave==true)
                    if fixtureSaveFails then return {ok=false,code='SAVE_FAILED'} end
                    fixtureDurable=_MasterDataValueLogic:CopyValue(fixtureMemory); return {ok=true}
                end}
            _SharedEndgameStorageLogic.IsDurableRelease=function()return false end
            local confirm=_DiamondLeagueRosterStorageLogic.ConfirmPublication
            _DiamondLeagueRosterStorageLogic.ConfirmPublication=function(self,attempt)
                assert(fixtureDurable.season.tierId=='PLATINUM')
                fixturePublishCalls=fixturePublishCalls+1
                if fixturePublicFails then return {ok=false,code='PUBLIC_FAILED'} end
                return confirm(self,attempt)
            end
        ''')
        self.wire_registration_owner()
        data=g.fixtureMemory
        def flush(): return self.h.call('DiamondLeagueRegistrationLogic','FlushPublication',g.fixtureOwner,g.fixtureDomains,g.fixtureMemory)
        self.assertFalse(flush().ok)
        self.assertEqual(g.fixturePublishCalls,0)
        self.assertEqual(g.fixtureDurable.season.tierId,'DIAMOND')
        self.assertTrue(data.diamondRoster.publicationPending)
        g.fixtureSaveFails=False
        g.fixturePublicFails=True
        self.assertFalse(flush().ok)
        self.assertEqual(g.fixtureDurable.season.tierId,'PLATINUM')
        self.assertTrue(data.diamondRoster.publicationPending)
        g.fixturePublicFails=False
        self.assertTrue(self.h.call('DiamondLeagueRegistrationLogic','Finalize',g.fixtureOwner).ok)
        self.assertFalse(g.fixtureMemory.diamondRoster.publicationPending)
        calls=g.fixturePublishCalls
        self.assertTrue(flush().ok)
        self.assertEqual(g.fixturePublishCalls,calls)

    def test_retired_marked_member_requires_reselection_and_removes_public_membership(self):
        g=self.h.lua.globals()
        season=self.season('DIAMOND')
        season['rosterGrowthFrozen']=True
        g.fixtureSeason=self.h.table(season)
        g.fixtureReference=self.h.table(copy.deepcopy(self.reference))
        self.h.lua.globals()._DiamondLeagueRegistrationLogic
        self.h.lua.globals()._DiamondLeagueRosterStorageLogic
        self.h.lua.execute('''
            DateTime={UtcNow={Elapsed=1000}}
            fixtureRetired=false;fixtureSaveFails=false;fixturePublicFails=false;fixtureSaveCalls=0
            fixtureData={dataVersion=1,hasSeason=true,season=fixtureSeason,ticket={balance=0},
                diamondRoster={schemaVersion=1,memberIds={'1','2','3','4','5'},version=1,
                    formations={{memberIds={'1','2','3','4','5'},cells={4,12,1,9,17}},
                        {memberIds={'1','2','3','4','5'},cells={4,12,1,9,17}},{memberIds={'1','2','3','4','5'},cells={4,12,1,9,17}}},
                    setupComplete=true,publicationPending=false,publishedTier='DIAMOND'}}
            fixtureMemory=_MasterDataValueLogic:CopyValue(fixtureData)
            fixtureDurable=_MasterDataValueLogic:CopyValue(fixtureData)
            fixtureDomains={league={_T={},GetData=function() return fixtureMemory end,
                Store=function(_,data) fixtureMemory=_MasterDataValueLogic:CopyValue(data);fixtureMemory.dataVersion=(data.dataVersion or 1)+1 end},
                characters={FindCharacter=function(_,id) return {retired=fixtureRetired and id=='1'} end,
                    BuildCombatantSnapshot=function(_,id) return fixtureReference[((tonumber(id)-1)%3)+1] end},
                core={GetOrCreatePublicOwnerId=function() return 'SELF' end,
                    GetExpeditionProfile=function() return {name='Test',emblemId=''} end},inventory={}}
            _PersistenceDomainRegistryLogic={LeagueKey='League'}
            _PersistenceUnitOfWorkLogic={Begin=function() return {ok=true} end,
                Commit=function()
                    fixtureSaveCalls=fixtureSaveCalls+1
                    if fixtureSaveFails then return {ok=false,code='SAVE_FAILED'} end
                    fixtureDurable=_MasterDataValueLogic:CopyValue(fixtureMemory)
                    return {ok=true}
                end}
            _SharedEndgameStorageLogic.IsDurableRelease=function() return false end
            _DiamondLeagueRosterStorageLogic.MakerRosters={}
            fixturePublish=_DiamondLeagueRosterStorageLogic.ConfirmPublication
            _DiamondLeagueRosterStorageLogic.ConfirmPublication=function(self,snapshot)
                if fixturePublicFails then return {ok=false,code='PUBLIC_FAILED'} end
                return fixturePublish(self,snapshot)
            end
        ''')
        self.wire_registration_owner()
        self.assertTrue(self.h.call('DiamondLeagueRegistrationLogic','PublishMarker',g.fixtureDomains,g.fixtureData).ok)
        self.assertEqual(len(self.h.plain(self.h.call('DiamondLeagueRosterStorageLogic','Query','OTHER'))['snapshots']),1)
        g.fixtureRetired=True
        g.fixtureSaveFails=True
        first=self.h.call('DiamondLeagueRegistrationLogic','FlushPublication',g.fixtureOwner,g.fixtureDomains,g.fixtureData)
        self.assertFalse(first.ok)
        self.assertTrue(g.fixtureDurable.diamondRoster.setupComplete)
        self.assertTrue(g.fixtureData.diamondRoster.setupComplete)
        self.assertFalse(g.fixtureData.diamondRoster.publicationPending)
        self.assertEqual(g.fixtureData.diamondRoster.version,1)
        g.fixtureSaveFails=False
        g.fixturePublicFails=True
        self.assertFalse(self.h.call('DiamondLeagueRegistrationLogic','FlushPublication',g.fixtureOwner,g.fixtureDomains,g.fixtureData).ok)
        self.assertEqual(g.fixtureMemory.diamondRoster.version,2)
        g.fixturePublicFails=False
        self.assertTrue(self.h.call('DiamondLeagueRegistrationLogic','Finalize',g.fixtureOwner).ok)
        self.assertFalse(g.fixtureMemory.diamondRoster.setupComplete)
        self.assertTrue(self.h.call('DiamondLeagueRegistrationLogic','IsRequired',g.fixtureMemory))
        self.assertEqual(self.h.plain(self.h.call('DiamondLeagueRosterStorageLogic','Query','OTHER'))['snapshots'],{})
        calls=g.fixtureSaveCalls
        self.assertTrue(self.h.call('DiamondLeagueRegistrationLogic','FlushPublication',g.fixtureOwner,g.fixtureDomains,g.fixtureMemory).ok)
        self.assertEqual(g.fixtureSaveCalls,calls)
        old_teams=copy.deepcopy(season['teams'])
        replacement=self.h.call('DiamondLeagueRegistrationLogic','Register',g.fixtureOwner,g.fixtureDomains,g.fixtureMemory,
                                ['6','7','8','9','10'],'REPLACE',[4,12,1,9,17])
        self.assertTrue(replacement.ok)
        self.assertEqual(self.h.plain(g.fixtureMemory.diamondRoster.memberIds),['6','7','8','9','10'])
        self.assertEqual(self.h.plain(g.fixtureMemory.season.teams),old_teams)
        self.assertEqual(g.fixtureMemory.ticket.balance,0)

    def test_stable_membership_body_survives_secondary_index_failure(self):
        snapshot=self.ghost('OTHER')
        snapshot['snapshotId']='snapshot:diamond:OTHER'
        g=self.h.lua.globals()
        self.h.lua.globals()._SharedEndgameStorageLogic
        self.h.lua.execute('''
            fixtureBody='previous'; fixtureDeletes=0; fixtureIndexFails=true
            DataStorageKeyInfo=function(key,version,tag) return {Key=key,Version=version,Tag=tag} end
            _SharedEndgameStorageLogic.IsDurableRelease=function() return true end
            _EndgameSnapshotStorageLogic={
                GetSnapshotStorage=function() return {SetByInfoAndWait=function(_,info,raw) fixtureBody=raw; return 0 end} end,
                CommitPowerIndex=function() return {ok=not fixtureIndexFails,code='INDEX_FAILED'} end,
                CompensateBody=function() fixtureDeletes=fixtureDeletes+1;fixtureBody=nil;return true end}
        ''')
        first=self.h.call('SharedEndgameStorageLogic','PublishIndexedSnapshot',snapshot,'TEST_MEMBERSHIP',{},1,True)
        self.assertFalse(first.ok)
        self.assertEqual(g.fixtureDeletes,0)
        self.assertEqual(json.loads(g.fixtureBody)['publicOwnerId'],'OTHER')
        g.fixtureIndexFails=False
        self.assertTrue(self.h.call('SharedEndgameStorageLogic','PublishIndexedSnapshot',snapshot,'TEST_MEMBERSHIP',{},1,True).ok)
        g.fixtureIndexFails=True
        self.assertFalse(self.h.call('SharedEndgameStorageLogic','PublishIndexedSnapshot',snapshot,'TEST_DISPOSABLE',{},1,False).ok)
        self.assertEqual(g.fixtureDeletes,1)

    def test_existing_frozen_growth_and_identity_survive_compact_migration(self):
        season=self.season()
        season['rosterGrowthFrozen']=True
        for team in season['teams'][1:]:
            for snapshot in team['members']:
                snapshot.pop('frozenEquipmentBonuses',None)
                snapshot.pop('frozenPowerBreakdown',None)
        original=copy.deepcopy(season)
        self.assertTrue(self.h.call('LeagueRivalRosterLogic','NeedsRosterMigration',season))
        reference=copy.deepcopy(self.reference)
        for snapshot in reference: snapshot.update(level=99,promotion=4)
        migrated=self.h.table(season)
        self.assertTrue(self.h.call('LeagueRivalRosterLogic','RebuildGeneratedTeams',migrated,reference,'SELF').ok)
        result=self.h.plain(migrated)
        self.assertFalse(self.h.call('LeagueRivalRosterLogic','NeedsRosterMigration',migrated))
        self.assertEqual(result['schedule'],original['schedule'])
        for before,after in zip(original['teams'][1:],result['teams'][1:]):
            for a,b in zip(before['members'],after['members']):
                for key in ('level','promotion','characterId','displayName','appearanceCode'):
                    self.assertEqual(a[key],b[key],key)

    def test_diamond_registration_ui_and_zero_ticket_entry(self):
        self.h.lua.globals()._LeagueEntryUILogic
        self.h.lua.globals()._HeadquartersLeaguePresenterLogic
        self.h.lua.execute('''
            _PresentationCopyCatalogLogic={Text=function(_,key) return key end}
            local view=_LeagueEntryUILogic
            view.HeaderText={Text=''}
            view.AutoProgressButton={Entity={Enable=true}}
            view.StartButton={Entity={TextGUIRendererComponent={Text=''}}}
            view.RequiredMembers=function() return 3 end
            view.RenderInfo=function() end
            view.RenderSelection=function() end
            view.RenderRival=function() end
            view.RenderTeamList=function() end
            view.RenderRivalPreview=function() end
            view.PreloadPortraits=function() end
            view.SetState=function(self,state) self.State=state end
            view.ClearSelection=function(self) self.Selected={} end
            fixtureRefreshes=0
            view.Refresh=function() fixtureRefreshes=fixtureRefreshes+1 end
            _UIScreenStateLogic={Navigate=function() error('registration must not navigate to exploration') end}
            fixtureMakerOnly=true
            _LaunchFeatureGateLogic={IsMakerOnlyVisible=function() return fixtureMakerOnly end}
            -- The tactical loadout row is presentation only; registration hides it.
            fixtureTacticalRow=nil
            _TacticalLoadoutUILogic={SetRowVisible=function(_,host,visible) fixtureTacticalRow=visible end,
                Refresh=function() end,ClosePicker=function() end,GetLoadoutCsv=function() return '' end,ConsumeLoadoutCsv=function() return '' end}
        ''')
        view=self.h.lua.globals()._LeagueEntryUILogic
        self.h.call('HeadquartersLeaguePresenterLogic','ApplyExpeditionLevel',2)
        state=dict(diamondRosterRequired=True,ticket={'balance':0},candidates=[],rivalRosters=[])
        self.h.call('LeagueEntryUILogic','ApplyEntryOptions',state)
        self.assertEqual(view.HeaderText.Text,'ui.league.diamond_roster_prompt')
        self.assertFalse(view.AutoProgressButton.Entity.Enable)
        self.assertFalse(self.h.lua.globals().fixtureTacticalRow)
        self.assertEqual(view.StartButton.Entity.TextGUIRendererComponent.Text,'ui.league.diamond_roster_confirm')
        self.assertTrue(self.h.call('HeadquartersLeaguePresenterLogic','CanEnterFromHome',state))
        self.h.call('LeagueEntryUILogic','EnterStartedMatch',{'registrationOnly':True})
        self.assertEqual(self.h.lua.globals().fixtureRefreshes,1)
        self.h.call('LeagueEntryUILogic','ApplyEntryOptions',dict(state,diamondRosterRequired=False))
        self.assertTrue(view.AutoProgressButton.Entity.Enable)
        self.assertEqual(view.StartButton.Entity.TextGUIRendererComponent.Text,'ui.league.007')
        # League auto progress is open in live (published) play too (2026-10-18; Maker-only from 2026-10-12).
        self.h.lua.execute('fixtureMakerOnly=false')
        self.h.call('LeagueEntryUILogic','ApplyEntryOptions',dict(state,diamondRosterRequired=False))
        self.assertTrue(view.AutoProgressButton.Entity.Enable)
        self.h.lua.execute('fixtureMakerOnly=true')
        self.h.lua.execute("_GameRequestBridgeLeagueLogic={RequestStartLeagueMatch=function() error('entry read must not create or resume a match') end}")
        self.h.call('LeagueEntryUILogic','ApplyEntryOptions',dict(state,pendingMatchOpen=True,diamondRosterRequired=False))
        self.assertEqual(view.State,'CONTENT')


if __name__=='__main__':
    unittest.main(verbosity=2)
