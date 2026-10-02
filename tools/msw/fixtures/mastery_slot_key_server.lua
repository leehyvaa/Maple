-- Actual inventory and mastery methods on detached ports, including historical hidden-slot data.
local source=nil
for _,user in ipairs(_UserService.UserEntities.Values) do
 source=user:GetComponent("script.PlayerInventoryComponent") break
end
assert(source~=nil,"inventory method source required")
local original=source.PayloadJson
local port={PayloadJson="",UseMasteryItem=source.UseMasteryItem,UseMasteryStones=source.UseMasteryStones,
 MasterySpendFingerprint=source.MasterySpendFingerprint,
 CreateWorkingCopy=function(self) return _HttpService:JSONDecode(self.PayloadJson) end,
 RestorePayload=function(self,raw) self.PayloadJson=raw end}
local function inventory()
 return _HttpService:JSONEncode({dataVersion=4,appliedOps={schemaVersion=1},
  stackables={mastery_stone=4},itemUseBindings={schemaVersion=1}})
end
local function character(slot)
 return {characterId="detached-member",promotion=0,skillSlots={[slot]="unique_v2_frost_s2"},
  skillSlotMetadata={[slot]={skillId="unique_v2_frost_s2",masteryLevel=1,masteryExp=0}}}
end
local function spends(slot)
 return {{slot=slot,count=1,expectedSkillId="unique_v2_frost_s2",expectedCharacterVersion=1}}
end
local rejected=0
for _,slot in ipairs({"slot01","slot1.0","slot1e0","slot+1","slot 1","slot1 ","slot1.5","slot5e0",
 "slot0","slot6","unique","slot9007199254740992"}) do
 for _,legacy in ipairs({false,true}) do
  local c=character(slot) port.PayloadJson=inventory()
  local beforeC,beforeI=_HttpService:JSONEncode(c),port.PayloadJson
  local r=legacy and port:UseMasteryStones(c,spends(slot),4,"bad-hidden",1)
   or port:UseMasteryItem(c,"mastery_stone",spends(slot),4,"bad-hidden",1)
  assert(not r.ok and r.code=="MASTERY_SPEND_INVALID","invalid slot accepted: "..slot)
  assert(port.PayloadJson==beforeI and _HttpService:JSONEncode(c)==beforeC,"rejected spend changed detached data")
  rejected=rejected+1
 end
end
for index=1,5 do
 local slot="slot"..tostring(index) local c=character(slot) port.PayloadJson=inventory()
 local r=port:UseMasteryItem(c,"mastery_stone",spends(slot),4,"valid-slot",1)
 assert(r.ok and r.mutated and c.skillSlotMetadata[slot].masteryLevel==2,"canonical carried slot rejected")
 local saved=port.PayloadJson
 assert(_HttpService:JSONDecode(saved).stackables.mastery_stone==3,"incorrect debit")
 assert(port:UseMasteryItem(c,"mastery_stone",spends(slot),4,"valid-slot",99).ok
  and port.PayloadJson==saved,"canonical receipt replay debited again")
end
local oldSpends=spends("slot1e0")
local fingerprint=port:MasterySpendFingerprint("mastery_stone",{characterId="detached-member"},oldSpends,4)
port.PayloadJson=_HttpService:JSONEncode({dataVersion=5,appliedOps={old=true},stackables={mastery_stone=3},
 itemUseBindings={old={fingerprint=fingerprint}}})
local before=port.PayloadJson
assert(port:UseMasteryItem({characterId="detached-member"},"mastery_stone",oldSpends,4,"old",99).ok
 and port.PayloadJson==before,"historical completed receipt was rejected")
assert(source.PayloadJson==original,"live inventory changed")
log("MASTERY_SLOT_KEY_SERVER_PASS rejected="..tostring(rejected).." canonical=5 historicalReceiptPreserved=true noAccountMutation=true")
