-- CLIENT ONLY via Maker after real Navigate and TRANSITION_DONE/owner log.
-- Actual UIWait SDK/frame clock; no content RPC or economic command.
assert(Environment:IsMakerPlay() and not Environment:IsPublishedPlay(), 'Maker client probe only')
local result=_ResilienceMakerClientProbeLogic:Begin()
log('[VRF] C1_UI_RUN_RETURN '.._HttpService:JSONEncode(result))
assert(result.ok, result.code)
