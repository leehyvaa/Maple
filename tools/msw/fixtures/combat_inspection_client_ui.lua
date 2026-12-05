-- Host renderer/input ports shared by inspection regressions; not Maker evidence.
local serial=0
uiWrites={image=0}
local function renderer()
    local values={}
    return setmetatable({}, {__index=values,__newindex=function(_,key,value)
        if key=='ImageRUID' then uiWrites.image=uiWrites.image+1 end
        values[key]=value
    end})
end
function entity()
    serial=serial+1
    local e={Id=tostring(serial),Enable=true,EnabledInHierarchy=true,children={},events={},
        UITransformComponent={RectSize=Vector2(190,34),anchoredPosition=Vector2(0,0),Pivot=Vector2(.5,.5)},SpriteGUIRendererComponent=renderer(),PolygonGUIRendererComponent={},TextGUIRendererComponent={Text='',GetPreferredHeight=function() return 160 end},AvatarGUIRendererComponent={}}
    function e:GetChildByName(name)
        if not self.children[name] then self.children[name]=entity() end
        return self.children[name]
    end
    function e:ConnectEvent(kind,callback) self.events[kind]=callback;return callback end
    function e:DisconnectEvent(kind,callback) self.events[kind]=nil end
    return e
end
Color=setmetatable({white={}},{__call=function(_,r,g,b,a) return {r=r,g=g,b=b,a=a} end})
DataRef=function(value) return value end
PreserveSpriteType={AspectOnly=0}
ImageType={Simple=0,Filled=3}; FillMethodType={Radial360=4}
_InputService={GetCursorPosition=function() return Vector2(0,0) end}
UITouchUpEvent='up';UITouchEnterEvent='enter';UITouchExitEvent='exit';ButtonClickEvent='click'
_UILogic={SetSiblingIndex=function() end}
_UIScreenStateLogic={CurrentLayer='BASE',CurrentScreen='NODE'}
_ExpeditionPresentationUILogic={PlayClick=function() end}
_MonsterSkillCatalogLogic={GetPresentation=function(_,id) return {name='검증 효과',iconRuid='registered'} end,Get=function() return nil end}
local nodes={}
function p:Find(path) if not nodes[path] then nodes[path]=entity() end;return nodes[path] end
function spawn(id,boss)
    local record={entity=entity(),hpText=entity(),displayName=id,team='MONSTER',boss=boss,dead=false,
        hp=100,maxHp=100,mp=.5,maxMp=3,avatar=false,visual={stand='registered'}}
    local rows={}
    for i=1,14 do rows[i]={key='stack:'..i,skillId='test',sourceId=id,kind='STACK',count=i,cap=20,expireTick=50,values={attack=5}} end
    p:Spawn({unitId=id,inspection={stats={attack=105,magic=10},effects=rows}},record)
    return record
end
