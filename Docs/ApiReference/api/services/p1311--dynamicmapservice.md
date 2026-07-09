---
id: 1311
category: "Services"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/DynamicMapService"
content_sha256: e7b2a604c303d66e4fe04da4b1c4c40f811b504ab7759736194ae9b5fbe92ce6
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 8
html_tables: 8
type_badges: []
full_official_content: true
---

# DynamicMapService

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `DynamicMapService`
- 분류: `Services / DynamicMapService`
- 페이지 ID: `1311`
- 멤버 행: `8`
- 원문 HTML 표: `8`
- 상속 출처: `Service`
- 섹션별 멤버: `Methods` 8
- 배지: `ServerOnly` 3

## 소스

[원본 API JSON](../../_source/api/p1311.json) · [원본 content](../../_source/pages/p1311.md) · [원본 info](../../_source/info/p1311.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/DynamicMapService)

## 멤버 빠른 찾기

<a id="member-dynamicmapresultcode-createdynamicmap-string-sourcemapname-string-newmapname-0001-32c669cf"></a>
### `DynamicMapResultCode CreateDynamicMap(string sourceMapName, string newMapName)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 동적 맵을 생성합니다. sourceMapName은 복사할 원본 맵의 이름, newMapName은 생성할 동적 맵의 이름입니다. 원본 맵으로 사용할 수 있는 맵은 룸 종류에 따라 달라집니다.정적 룸에서는 정적 맵만, 인스턴스 룸에서는 인스턴스 맵만 원본 맵으로 사용할 수 있고, 인스턴스 룸에서는 룸에 포함된 인스턴스 맵만 원본 맵으로 사용할 수 있습니다.

<a id="member-dynamicmapresultcode-destroydynamicmap-string-mapname-0002-4fba597e"></a>
### `DynamicMapResultCode DestroyDynamicMap(string mapName)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 동적 맵을 파괴합니다. mapName은 파괴할 동적 맵의 이름입니다. 맵에 유저가 입장해 있다면 파괴할 수 없습니다.

<a id="member-table-string-getdynamicmapnamelist-0003-d6ecbb32"></a>
### `table<string> GetDynamicMapNameList()`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 존재하는 모든 동적 맵의 이름을 얻어 옵니다.

<a id="member-eventhandlerbase-connectevent-string-key-iscriptfunction-eventhandler-0004-296e59cf"></a>
### `EventHandlerBase ConnectEvent(string key, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-eventhandlerbase-connectevent-type-eventtype-iscriptfunction-eventhandler-0005-ac25a2d8"></a>
### `EventHandlerBase ConnectEvent(Type eventType, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-boolean-disconnectevent-string-key-eventhandlerbase-eventhandler-0006-cfe55f87"></a>
### `boolean DisconnectEvent(string key, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다.

<a id="member-boolean-disconnectevent-type-eventtype-eventhandlerbase-eventhandler-0007-288624ca"></a>
### `boolean DisconnectEvent(Type eventType, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다.

<a id="member-void-sendevent-eventtype-sendevent-0008-6c400833"></a>
### `void SendEvent(EventType sendEvent)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 발생시킵니다.

<!-- OFFICIAL_CONTENT_START postId=1311 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

동적 맵 제어 관련 기능을 제공합니다.
# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p1310--dynamicmapresultcode.md>DynamicMapResultCode</a></span></span> <span style="font-weight:bold">CreateDynamicMap</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">sourceMapName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">newMapName</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">동적 맵을 생성합니다. sourceMapName은 복사할 원본 맵의 이름, newMapName은 생성할 동적 맵의 이름입니다. <br/>원본 맵으로 사용할 수 있는 맵은 룸 종류에 따라 달라집니다.<br/>정적 룸에서는 정적 맵만, 인스턴스 룸에서는 인스턴스 맵만 원본 맵으로 사용할 수 있고, 인스턴스 룸에서는 룸에 포함된 인스턴스 맵만 원본 맵으로 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p1310--dynamicmapresultcode.md>DynamicMapResultCode</a></span></span> <span style="font-weight:bold">DestroyDynamicMap</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">mapName</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">동적 맵을 파괴합니다. mapName은 파괴할 동적 맵의 이름입니다. 맵에 유저가 입장해 있다면 파괴할 수 없습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;string&gt;</a></span></span> <span style="font-weight:bold">GetDynamicMapNameList</span>() <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">존재하는 모든 동적 맵의 이름을 얻어 옵니다. </td> </tr> </tbody> </table>

##### inherited from Service:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>

# 유의 사항
1. 동적 맵에 있는 모든 컴포넌트의 OnBeginPlay가 호출 된 후에 ResultCode가 반환됩니다. OnBeginPlay 실행이 오래 걸리는 맵을 동적 맵으로 생성하면 월드 성능 하락의 요인이 될 수 있습니다.

2. OnBeginPlay에서 재귀 생성을 유의해야 합니다. 원본 맵의 OnBeginPlay에서 동적 맵을 생성하면 재귀적으로 반복해서 동적 맵이 생성되어 오류가 발생할 수 있습니다.

# Examples
DynamicMap 생성, 관리, 파괴하는 시나리오 예제입니다.


```lua
Method:
[server only]
boolean TryEnterPartyBossMap(table userList,string bossName,integer difficult)
{
	-- 원본 맵의 이름을 지정합니다. 이 예제는 보스 이름 + Base+ 난이도(예: ZakumBase1)로 가정합니다.
	local bossMapName = bossName .. "Base" .. tostring(math.tointeger(difficult))
	local newMapName = bossName .. tostring(_UtilLogic:RandomInteger())
	
	-- 동적 맵은 중복된 이름을 사용할 수 없습니다. 이름이 중복되는 경우 새로운 이름을 만듭니다.
	while not self:IsValidDynamicMapName(newMapName) do
		newMapName = bossName .. tostring(_UtilLogic:RandomInteger())
	end
	
	-- 동적 맵을 생성합니다.
	local resultCode = _DynamicMapService:CreateDynamicMap(bossMapName, newMapName)
	
	if resultCode ~= DynamicMapResultCode.Success then
		-- 동적 맵 생성에 실패한 경우 에러 코드를 알려줍니다.
		self:OnError(resultCode)
		return false
	end
	
	local reservedUserEntities = {}
	local reserved = true
	
	-- 새로운 맵으로 이동할 수 있도록 예약합니다.
	for index, userId in pairs(userList) do
		local userEntity = _UserService:GetUserEntityByUserId(userId)
		reserved = reserved and  _TeleportService:ReserveTeleportToMapPosition(userEntity, Vector3.zero, newMapName)
		if not reserved then
			break
		end
		table.insert(reservedUserEntities, userEntity)
	end
	
	-- 맵 이동 예약을 실패 시의 처리 방식입니다.
	if not reserved then
		for index, userEntity in pairs(reservedUserEntities) do
			_TeleportService:UnReserveTeleport(userEntity)
		end
		self:DestroyDynamicMap(newMapName)
		return false
	end
	
	-- 동적 맵 관리에 필요한 정보를 생성한 후 예약된 맵 이동을 실행합니다.
	local userIdSet = {}
	for index, userId in pairs(userList) do
		userIdSet[userId] = true
	end
	
	self.userIdSetByDynamicMapName[newMapName] = userIdSet
	self.dynamicMapNameSet[newMapName] = true
	_TeleportService:TeleportReservedEntities()
	
	return true
}

[server only]
void OnBossCleared(string mapName)
{
	if self.dynamicMapNameSet[mapName] == nil then
		return
	end
	
	-- 동적 맵에 존재하는 모든 유저를 'Lobby' 맵으로 이동시킵니다.
	local userEntityList = _UserService:GetUsersByMapName(mapName)
	for i, userEntity in pairs(userEntityList) do
		_TeleportService:ReserveTeleportToMapPosition(userEntity, Vector3.zero, "Lobby")
	end
	_TeleportService:TeleportReservedEntities()
	
	self:DestroyDynamicMap(mapName)
}

[server only]
void DestroyDynamicMap(string mapName)
{
	-- 동적 맵을 파괴합니다.
	local resultCode = _DynamicMapService:DestroyDynamicMap(mapName)
	
	if resultCode ~= DynamicMapResultCode.Success then
		self:OnError(resultCode)
		return
	end
	
	-- 파괴한 동적 맵과 관련된 정보를 제거합니다.
	self.dynamicMapNameSet[mapName] = nil
	self.userIdSetByDynamicMapName[mapName] = nil
}

Event Handler:
[server only] [service: UserService]
HandleUserLeaveEvent (UserLeaveEvent event)
{
	-- 동적 맵에 존재하던 유저가 월드에서 퇴장 시 처리 방식입니다.
	local UserId = event.UserId
	local userEntity = _UserService:GetUserEntityByUserId(UserId)
	local mapName = userEntity.CurrentMapName
	
	-- 유저가 있던 맵이 동적 맵인지 확인합니다.
	if self.dynamicMapNameSet[mapName] == nil then
		return
	end
	
	-- 동적 맵에 입장해 있는 유저 목록에서 해당 유저를 제거합니다.
	local userSet = self.userIdSetByDynamicMapName[mapName]
	userSet[UserId] = nil
	
	-- 동적 맵에 남은 유저가 없으면 동적 맵을 파괴합니다.
	local isEmpty = (next(userSet, nil) == nil)
	if isEmpty then

		userEntity:ConnectEvent(EntityDestroyEvent, function()
			self:DestroyDynamicMap(mapName)
		end)
	end
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=../logics/p295--utillogic.md>UtilLogic</a></span>
* <span style="color:#3167ad"><a href=../lua/p918--math.md>math</a></span>
* <span style="color:#3167ad"><a href=p315--teleportservice.md>TeleportService</a></span>
* <span style="color:#3167ad"><a href=p311--userservice.md>UserService</a></span>

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1311 -->
