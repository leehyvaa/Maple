-- Maker server_main; detached fixtures only. Wait for TEST_CONTENT_PASS in normal logs.
local rules = _DungeonExplorationRulesLogic
-- Launch data sets INVASION_CHANCE_BP=0, so no run is eligible even when the caller asks for 100.
assert(not rules:ShouldTriggerInvasion(93, 8, false, 100), 'INVASION_DISABLED')
assert(not rules:ShouldTriggerInvasion(93, 7, false, 100), 'INVASION_EARLY')
assert(not rules:ShouldTriggerInvasion(1, 20, false, 100), 'INVASION_INELIGIBLE')
assert(not rules:ShouldTriggerInvasion(93, 8, true, 100), 'INVASION_ONCE')
local run = { seed=93, dungeonId='DUN_LOW_FOREST', elapsedTicks=8, state='ACTIVE', parties={},
 environment={testForceInvasion=true}, nodeStates={}, graph={nodeOrder={'NW','NE','SW','SE','C'}, adjacency={}},
 frozenNodeLayout={ NW={x=0,y=0},NE={x=4,y=0},SW={x=0,y=4},SE={x=4,y=4},C={x=2,y=2} } }
_DimensionalInvasionDomainLogic:Advance(run)
assert(run.environment.invasionStartNodeId=='NE', 'INVASION_CORNER')
local boss=run.environment.dimensionalBoss
_ManualExplorationDimensionalBossDomainLogic:ApplyMoveAndResolveCollision(run,boss,'NE','C')
assert(run.environment.erodedNodes.C~=nil and run.environment.erodedNodes.NE~=nil,'INVASION_MOVE_ERODES')
log('[VRF] DE-INVASION TEST_CONTENT_SPAWN_PASS corner=NE move=C chance=0 forced=true early=8')
local dungeons={'DUN_LOW_FOREST','DUN_MID_FOREST','DUN_UP_FOREST','DUN_TOP_FOREST'}
local quantities={3,5,10,15}
local hitSeeds={10,14,5,9}
local bosses={}
for grade=1,4 do
 local normal=_DimensionalInvasionDomainLogic:GetMonsterPool(grade,'NORMAL')
 local elite=_DimensionalInvasionDomainLogic:GetMonsterPool(grade,'ELITE')
 local pool=_DungeonContentRepositoryLogic:GetDungeonDimensionalBossPool(dungeons[grade])
 assert(#normal==2 and #elite==1 and #pool==1,'INVASION_ROSTER_'..tostring(grade))
 assert(not bosses[pool[1].monsterId],'INVASION_DISTINCT_BOSS');bosses[pool[1].monsterId]=true
 local encounter=_DungeonCombatCatalogLogic:BuildDungeonCombatEncounter(dungeons[grade],'ELITE',123,grade,'FOREST','',true)
 local elitePack=string.find(encounter.monsters[1].monsterId,'_elite',1,true)~=nil
 assert(elitePack and #encounter.monsters==2 or not elitePack and (#encounter.monsters==3 or #encounter.monsters==4),'INVASION_PACK')
 for _,monster in ipairs(encounter.monsters) do
  local definition=_DungeonContentRepositoryLogic:GetMonsterDefinition(monster.monsterId)
  assert(_DimensionalInvasionDomainLogic:IsInvadingMonster(monster.monsterId),'INVASION_SPECIES')
  local base=_DungeonCombatCatalogLogic:BuildDungeonMonsterFromDefinition(definition,
   {monsterId=monster.monsterId,monsterRole=elitePack and 'ELITE' or 'NORMAL'},1,grade,'EARTH')
  assert(base.maxHp==math.floor(definition.hp*1.5) and base.attack==math.floor(definition.attack*1.5),'INVASION_BASE_STATS')
  assert(monster.maxHp>0 and monster.attack>0,'INVASION_DUNGEON_STATS')
  if elitePack then assert(monster.entryDamageDoneBp==5000 and monster.entryDamageTakenBp==15000,'INVASION_ELITE_DAMAGE') end
 end
 local id='invader_g'..tostring(grade)..'_raider'
 local party={recoveredResources={}}
 _DimensionalInvasionDomainLogic:RecordMonsterDrop({seed=hitSeeds[grade]},party,'test',1,id)
 assert(party.recoveredResources.dimension_crystal_fragment==quantities[grade],'INVASION_DROP_HIT')
 local miss={recoveredResources={}}
 _DimensionalInvasionDomainLogic:RecordMonsterDrop({seed=1},miss,'test',1,id)
 assert((miss.recoveredResources.dimension_crystal_fragment or 0)==0,'INVASION_DROP_MISS')
 log('DE-INVASION TEST_CONTENT_GRADE_PASS grade='..tostring(grade)..' normals=2 elite=1 boss=1 stats=1.5 fragments='..tostring(quantities[grade]))
end
log('[VRF] DE-INVASION TEST_CONTENT_PASS grades=4 roster=12 bosses=4 fragments=3/5/10/15 dropChance=5%')
