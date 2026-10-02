local prefix="DE-IMPROVE4-CONTRACT "
local cases=_HttpService:JSONDecode([==[[
  {"name":"active_harvest_over_cap","base":"unique_v2_venom_s4","patch":{"stackMax":3,"harvestMin":4},"valid":false,"field":"harvestMin"},
  {"name":"passive_harvest_dormant","base":"unique_v2_venom_s1","patch":{},"valid":true},
  {"name":"active_harvest_at_cap","base":"unique_v2_venom_s4","patch":{"stackMax":3,"harvestMin":3},"valid":true},
  {"name":"active_harvest_disabled","base":"unique_v2_venom_s4","patch":{"harvestBp":0,"harvestMin":6},"valid":true},
  {"name":"positive_poison_without_stacks","base":"unique_v2_venom_s3","patch":{"stackMax":0},"valid":false,"field":"stackMax"},
  {"name":"positive_poison_without_duration","base":"unique_v2_venom_s3","patch":{"durationSec":0},"valid":false,"field":"durationSec"},
  {"name":"pressure_without_capacity","base":"unique_v2_gravity_s3","patch":{"pressureMax":0},"valid":false,"field":"pressureMax"},
  {"name":"combo_without_capacity","base":"unique_v2_flurry_s3","patch":{"comboMax":0},"valid":false,"field":"comboMax"},
  {"name":"lightning_charge_disabled","base":"unique_v2_lightning_s1","patch":{},"valid":true},
  {"name":"link_requires_multiple_targets","base":"unique_v2_lightning_s4","patch":{"linkTargets":1},"valid":false,"field":"linkTargets"},
  {"name":"replay_without_charge","base":"unique_v2_resonance_s4","patch":{"chargeMax":0},"valid":false,"field":"chargeMax"}
]

]==])
local checks,failed=0,0
for _,entry in ipairs(cases) do
 local rule=_UniqueSkillEvolutionCatalogLogic:Get(entry.base,1)
 local p=_MasterDataValueLogic:CopyValue(rule.parameters)
 for k,v in pairs(entry.patch) do p[k]=v end
 local reason=_MonsterSkillExecutionPolicyLogic:UniqueDefinitionError(rule.behaviorKey,p,rule.activationMode)
 checks=checks+1
 local ok=(reason=="")==entry.valid
 if not entry.valid then ok=ok and string.find(reason,"parameters."..entry.field..":",1,true)~=nil end
 if ok then log(prefix.."PASS "..entry.name.." reason="..reason) else failed=failed+1;log_error(prefix.."FAIL "..entry.name.." reason="..reason) end
end
local ops={
 {op="ARM",kind="HIT_BLOCK",sec=3,charges=1,damageBp=9000},
 {op="MARK",kind="ALLY_DAMAGE",sec=3,bp=1000,capAttackBp=2000,charges=1},
 {op="STACK",kind="DEFENSE",sec=3,count=3,bp=1000,healHpBp=1000}
}
for _,op in ipairs(ops) do
 local reason=_MonsterSkillExecutionPolicyLogic:RuleError({coefficientBp=0,hits=1,targets=1,ops={op}})
 checks=checks+1
 if string.find(reason,": FIELD_FOR_KIND",1,true) then log(prefix.."PASS SUBTYPE "..op.op.." reason="..reason) else failed=failed+1;log_error(prefix.."FAIL SUBTYPE "..op.op.." reason="..reason) end
end
log(prefix.."DONE checks="..checks.." failed="..failed)
