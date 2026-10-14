-- Native UI/Tween ports for host regressions; this does not simulate Maker rendering.
function isvalid(entity) return type(entity) == "table" and not entity.destroyed end
local vector2Meta = {__add = function(a, b) return Vector2(a.x + b.x, a.y + b.y) end}
Vector2 = setmetatable({}, {__call = function(_, x, y) return setmetatable({x=x, y=y}, vector2Meta) end})
Vector3 = setmetatable({}, {__call = function(_, x, y, z) return {x=x, y=y, z=z} end})
function Vector2.Lerp(a, b, t)
    t = math.max(0, math.min(1, t))
    return Vector2(a.x + (b.x-a.x)*t, a.y + (b.y-a.y)*t)
end
function Vector3.Lerp(a, b, t)
    t = math.max(0, math.min(1, t))
    return Vector3(a.x + (b.x-a.x)*t, a.y + (b.y-a.y)*t, a.z + (b.z-a.z)*t)
end
Color = setmetatable({white={r=1,g=1,b=1,a=1}}, {__call=function(_,r,g,b,a) return {r=r,g=g,b=b,a=a} end})
function DataRef(ruid) return {DataId=ruid} end
EaseType = {Linear=0, QuadEaseOut=1, QuadEaseIn=2}
ImageType = {Simple=0}; PreserveSpriteType = {None=0}
TextHorizontalAlignmentOption = {Center=2}; TextVerticalAlignmentOption = {Middle=512}
spawned, tweens = {}, {}
spawnCalls, makeTweenCalls, destroyCalls, siblingOrder = 0, 0, 0, 0
_UILogic = {SetSiblingIndex=function(_, transform, index)
    assert(index==1000000); siblingOrder=siblingOrder+1; transform.frontOrder=siblingOrder
end}
_EntityService = {Destroy=function(_, entity)
    assert(not entity.destroyed, "double entity destroy")
    entity.destroyed=true; destroyCalls=destroyCalls+1
end}
local function cloneFields(source)
    if source==nil then return nil end
    local result={}; for key,value in pairs(source) do result[key]=value end; return result
end
_SpawnService = {SpawnByEntity=function(_, template, name, position, parent, includeChild)
    assert(isvalid(template) and isvalid(parent) and includeChild==false)
    spawnCalls=spawnCalls+1
    if spawnCalls==failSpawnAt then return nil end
    local entity={Id="visual-"..spawnCalls, Name=name, Parent=parent, Enable=template.Enable,
        UITransformComponent=cloneFields(template.UITransformComponent),
        TextGUIRendererComponent=cloneFields(template.TextGUIRendererComponent),
        SpriteGUIRendererComponent=cloneFields(template.SpriteGUIRendererComponent)}
    table.insert(spawned, entity)
    if spawnHook then spawnHook(entity) end
    return entity
end}
_TweenLogic = {}
function _TweenLogic:Ease(from, to, duration, ease, time)
    local t=math.max(0, math.min(1, time/duration))
    if ease==EaseType.QuadEaseOut then t=t*(2-t)
    elseif ease==EaseType.QuadEaseIn then t=t*t
    else assert(ease==EaseType.Linear) end
    return from+(to-from)*t
end
function _TweenLogic:MakeTween(from, to, duration, ease, update)
    makeTweenCalls=makeTweenCalls+1
    if makeTweenCalls==failTweenAt then return nil end
    local tween={from=from,to=to,duration=duration,ease=ease,update=update,AutoDestroy=true}
    function tween:SetOnEndCallback(callback) self.done=callback end
    function tween:Play() assert(not self.destroyed); self.playing=true end
    function tween:Sample(progress)
        local t=_TweenLogic:Ease(0,1,1,self.ease,progress)
        local value
        if type(self.from)=="number" then value=self.from+(self.to-self.from)*t
        elseif self.from.z~=nil then value=Vector3.Lerp(self.from,self.to,t)
        else value=Vector2.Lerp(self.from,self.to,t) end
        self.update(value)
    end
    function tween:Destroy()
        assert(not self.destroyed, "double tween destroy")
        self.destroyed=true; self.playing=false
        if callbacksOnDestroy then self:Sample(1); if self.done then self.done() end end
    end
    function tween:Finish()
        self:Sample(1); self.playing=false
        if self.done then self.done() end
        if self.AutoDestroy and not self.destroyed then self:Destroy() end
    end
    table.insert(tweens,tween)
    if makeTweenHook then makeTweenHook(tween) end
    return tween
end
-- Kept for comparison against the original three-tween implementation.
function _TweenLogic:PlayTween(...)
    local tween=self:MakeTween(...); if tween then tween:Play() end; return tween
end
function visualTemplate(id, text)
    local entity={Id=id,Enable=false,UITransformComponent={},SpriteGUIRendererComponent={Color=Color.white}}
    if text then entity.TextGUIRendererComponent={FontColor=Color.white} end
    return entity
end
function entryCount(entries)
    local n=0; for _ in pairs(entries) do n=n+1 end; return n
end
