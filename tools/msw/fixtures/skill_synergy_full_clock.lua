-- Host regression: observe real snapshots and AdvanceBattleTo; preset isolates an already applied speed buff.

review={}
local originalDot=_UniqueSkillEvolutionCombatLogic.AddDot
_UniqueSkillEvolutionCombatLogic.AddDot=function(self,ctx,target,count)
 local answer=originalDot(self,ctx,target,count)
 local owned=(ctx.source.evolution.owned or {})[target.id]
 local family=ctx.source.evolution.rule.behaviorKey
 review.dotCalls=(review.dotCalls or 0)+1
 if owned and owned.stacks>=ctx.source.evolution.rule.parameters.stackMax and not review.firstDotCap then review.firstDotCap=ctx.tick end
 return answer
end
local originalBasic=_UniqueSkillEvolutionCombatLogic.OnBasicHit
_UniqueSkillEvolutionCombatLogic.OnBasicHit=function(self,ctx,target,effect)
 review.basicProcs=(review.basicProcs or 0)+1
 review.basicTicks=review.basicTicks or {};table.insert(review.basicTicks,ctx.tick)
 return originalBasic(self,ctx,target,effect)
end
function reviewBattle(snapshot,seed,ticks,initialMana,presetSkill)
 review={basicTicks={}}
 local state=_HeadlessCombatLogic:InitializeBattleState({snapshot},{kind='NORMAL',monsters={{id='REVIEW_TARGET',monsterId='mon_slime',level=1,hp=1000000,attack=1,magic=1}}},seed)
 local a,b=state.units[1],state.units[2]
 state.maxTicks=ticks
 local point=_PlacementCombatGridLogic:Cell(20)
 b.cell=20;b.gridQ=point.q;b.gridR=point.r;b.positionMilli=math.floor(point.x*10)
 b.hp=1000000;b.maxHp=1000000;b.attack=1;b.magic=1;b.immovable=true;b.speedPerTick=0
 b.skills={};b.monsterPassives={};b.dodgeBp=0;b.physicalReductionBp=0;b.magicReductionBp=0
 b.state='STUNNED';b.statuses.STUN={id='STUN',expireTick=ticks+1,tickInterval=0,nextTick=ticks+1,amount=0,sourceId='CONTROL'}
 b.controlImmune=true
 if initialMana then a.mp=a.maxMp end
 if presetSkill then
  local skill=_CombatSkillCatalogLogic:GetHeadlessSkill(presetSkill)
  a.resolvingSkill=skill
  _HeadlessCombatEffectLogic:ApplyEffect({source=a,target=a,effect=skill.effect,units=state.units,cues=state.cues,tick=0,rng=state.rng})
  a.resolvingSkill=a.basicSkill
 end
 _HeadlessCombatLogic:AdvanceBattleTo(state,ticks)
 local winds,casts=0,{}
 for _,cue in ipairs(state.cues) do
  if cue.type=='WINDUP' and cue.sourceId==a.id then
   if cue.skillId==a.basicSkill.id then winds=winds+1 else casts[cue.skillId]=(casts[cue.skillId] or 0)+1 end
  end
 end
 local owned=a.evolution and a.evolution.owned[b.id] or {}
 return {basics=winds,basicProcs=review.basicProcs or 0,basicTicks=review.basicTicks,dotCalls=review.dotCalls or 0,
  firstDotCap=review.firstDotCap,damage=1000000-b.hp,casts=casts,mp=a.mp,maxMp=a.maxMp,
  finalStacks=owned and owned.stacks or 0,endTick=state.currentTick,sourceHp=a.hp,
  attackSpeedBp=a.v2AttackSpeedBp or 0,uniqueHasteBp=a.uniqueHasteBp or 0,
  cues=state.cues,unitId=a.id}
end
