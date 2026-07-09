---
id: 336
category: "Components"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/FootholdComponent"
content_sha256: 8ab3d017cc567d33cfbebb805f485e77acf1f06eb39de044da722e4e67381c3f
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 10
html_tables: 10
type_badges: []
full_official_content: true
---

# FootholdComponent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `FootholdComponent`
- 분류: `Components / FootholdComponent`
- 페이지 ID: `336`
- 멤버 행: `10`
- 원문 HTML 표: `10`
- 상속 출처: `Component`
- 섹션별 멤버: `Properties` 3, `Methods` 7
- 배지: `Sync` 1, `ReadOnly` 2, `HideFromInspector` 1

## 소스

[원본 API JSON](../../_source/api/p336.json) · [원본 content](../../_source/pages/p336.md) · [원본 info](../../_source/info/p336.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/FootholdComponent)

## 멤버 빠른 찾기

<a id="member-boolean-enable-0001-7f254d42"></a>
### `boolean Enable`
- 종류: `Properties` · 상속: `Component`
- 배지: `Sync`
- 설명: 컴포넌트 활성화 여부를 확인합니다.

<a id="member-boolean-enableinhierarchy-0002-b7b4cf30"></a>
### `boolean EnableInHierarchy`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`, `HideFromInspector`
- 설명: 계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다.

<a id="member-entity-entity-0003-45466671"></a>
### `Entity Entity`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`
- 설명: 이 컴포넌트를 소유한 엔티티입니다.

<a id="member-foothold-getfoothold-int32-footholdid-0004-7b5b7c23"></a>
### `Foothold GetFoothold(int32 footholdId)`
- 종류: `Methods`
- 배지: 없음
- 설명: 발판에 해당하는 Foothold를 반환합니다.

<a id="member-table-foothold-getfootholdall-0005-18a05ab4"></a>
### `table<Foothold> GetFootholdAll()`
- 종류: `Methods`
- 배지: 없음
- 설명: 맵상의 전체 발판들을 반환합니다.

<a id="member-foothold-getnearestfootholdbypoint-vector2-point-float-distance-0006-5621a05c"></a>
### `Foothold GetNearestFootholdByPoint(Vector2 point, float distance)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 점에서 distance 범위 안의 가장 가까운 발판을 찾아 반환합니다.

<a id="member-foothold-raycast-vector2-point-vector2-direction-float-distance-0007-00312be1"></a>
### `Foothold Raycast(Vector2 point, Vector2 direction, float distance)`
- 종류: `Methods`
- 배지: 없음
- 설명: point 위치에서 direction 방향으로 distance 만큼 이동하는 광선을 쏘고, 이 광선과 충돌하는 첫번째 발판을 찾아 반환합니다.

<a id="member-table-foothold-raycastall-vector2-point-vector2-direction-float-distance-0008-23a018e2"></a>
### `table<Foothold> RaycastAll(Vector2 point, Vector2 direction, float distance)`
- 종류: `Methods`
- 배지: 없음
- 설명: point 위치에서 direction 방향으로 distance 만큼 이동하는 광선을 쏘고, 이 광선과 충돌하는 모든 발판을 찾아 반환합니다.

<a id="member-boolean-isclient-0009-1a2ed48b"></a>
### `boolean IsClient()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다.

<a id="member-boolean-isserver-0010-824d5918"></a>
### `boolean IsServer()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다.

<!-- OFFICIAL_CONTENT_START postId=336 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

맵의 모든 발판을 관리합니다. 발판은 RigidbodyComponent와 상호작용합니다.
# Properties

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Enable</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">컴포넌트 활성화 여부를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableInHierarchy</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 컴포넌트를 소유한 엔티티입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p707--foothold.md>Foothold</a></span></span> <span style="font-weight:bold">GetFoothold</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">footholdId</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">발판에 해당하는 Foothold를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;Foothold&gt;</a></span></span> <span style="font-weight:bold">GetFootholdAll</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">맵상의 전체 발판들을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p707--foothold.md>Foothold</a></span></span> <span style="font-weight:bold">GetNearestFootholdByPoint</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">point</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">distance</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 점에서 distance 범위 안의 가장 가까운 발판을 찾아 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p707--foothold.md>Foothold</a></span></span> <span style="font-weight:bold">Raycast</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">point</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">direction</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">distance</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">point 위치에서 direction 방향으로 distance 만큼 이동하는 광선을 쏘고, 이 광선과 충돌하는 첫번째 발판을 찾아 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;Foothold&gt;</a></span></span> <span style="font-weight:bold">RaycastAll</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">point</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">direction</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">distance</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">point 위치에서 direction 방향으로 distance 만큼 이동하는 광선을 쏘고, 이 광선과 충돌하는 모든 발판을 찾아 반환합니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsClient</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsServer</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>

# Examples

화면을 터치하면 랜덤한 한 수를 뽑아 `GetNearestFootholdByPoint`, `Raycast`, `RaycastAll`를 매칭합니다. 이 세 함수를 사용해 탐색되는 동적 발판을 파괴하는 예제입니다.

```lua
Method:
[server]
void GetNearstFootholdByPoint(Vector point, number distance)
{
	local footholdComponent = self.Entity.CurrentMap.FootholdComponent
	if footholdComponent == nil then
		return
	end
	 
	local foothold = footholdComponent:GetNearestFootholdByPoint(point, distance)
	if foothold == nil then
		log("There is no close foothold.")
		return
	end
	 
	local entity = _EntityService:GetEntity(foothold.OwnerId)
	if entity == nil or entity.CustomFootholdComponent == nil then
		return
	end
	 
	if entity.CustomFootholdComponent.IsDynamicFoothold == false then
		return
	end
	 
	entity:Destroy()
}

[server]
void Raycast(Vector direct, number distance)
{
	local footholdComponent = self.Entity.CurrentMap.FootholdComponent
	if footholdComponent == nil then
		return
	end
	 
	local foothold = footholdComponent:Raycast(self.Entity.TransformComponent.Position:ToVector2(), direct:Normalize(), distance)
	if foothold == nil then
		log("There is no close foothold.")
		return
	end
	 
	local entity = _EntityService:GetEntity(foothold.OwnerId)
	if entity == nil or entity.CustomFootholdComponent == nil then
		return
	end
	 
	if entity.CustomFootholdComponent.IsDynamicFoothold == false then
		return
	end
	 
	entity:Destroy()
}

[server]
void RaycastAll(Vector2 direct, number distance)
{
	local footholdComponent = self.Entity.CurrentMap.FootholdComponent
	if footholdComponent == nil then
		return
	end
	 
	local footholds = footholdComponent:RaycastAll(self.Entity.TransformComponent.Position:ToVector2(), direct:Normalize(), distance)
	if footholds == nil then
		log("There is no close foothold.")
		return
	end
	 
	for i, j in ipairs(footholds) do
		local entity = _EntityService:GetEntity(j.OwnerId)
		if entity == nil or entity.CustomFootholdComponent == nil then
			return
		end
		 
		if entity.CustomFootholdComponent.IsDynamicFoothold == false then
			return
		end
		 
		entity:Destroy()
	end
}

Event Handler:
[service: InputService]
HandleScreenTouchEvent(ScreenTouchEvent event)
{
	-- Parameters
	local TouchPoint = event.TouchPoint
	--------------------------------------------------------
	local rand = _UtilLogic:RandomIntegerRange(1,3)
	log(rand)
	
	if rand == 1 then
		self:GetNearestFootholdByPoint(_UILogic:ScreenToWorldPosition(TouchPoint), 1)
	elseif rand == 2 then
		self:Raycast(_UILogic:ScreenToWorldPosition(TouchPoint), 5)
	else
		self:RaycastAll(_UILogic:ScreenToWorldPosition(TouchPoint), 10)
	end
}
```




# SeeAlso
* <span style="color:#3167ad"><a href=p331--customfootholdcomponent.md>CustomFootholdComponent</a></span>
* <span style="color:#3167ad"><a href=../logics/p294--uilogic.md>UILogic</a></span>
* <span style="color:#3167ad"><a href=../lua/p918--math.md>math</a></span>
* <span style="color:#3167ad"><a href=../services/p313--entityservice.md>EntityService</a></span>
* [발판 만들기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p71.md)
* [이동 발판 만들기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p579.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=336 -->
