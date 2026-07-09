---
id: 1366
category: "Services"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/OverlayLightService"
content_sha256: 9f1466e46f44a051bacd3caba324e24232ba2ac6f2605120e071da47e8239195
info_sha256: 9e43efa15161f91956c47f368971b70e976116f226487753d047273ed53a68ab
member_rows: 15
html_tables: 15
type_badges: ["Preview"]
full_official_content: true
---

# OverlayLightService

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `OverlayLightService`
- 분류: `Services / OverlayLightService`
- 페이지 ID: `1366`
- 멤버 행: `15`
- 원문 HTML 표: `15`
- 타입 배지: `Preview`
- 상속 출처: `Service`
- 섹션별 멤버: `Methods` 15
- 배지: `ClientOnly` 10

## 소스

[원본 API JSON](../../_source/api/p1366.json) · [원본 content](../../_source/pages/p1366.md) · [원본 info](../../_source/info/p1366.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/OverlayLightService)

## 멤버 빠른 찾기

<a id="member-void-destroyoverlaylight-integer-serial-0001-2e1bd720"></a>
### `void DestroyOverlayLight(integer serial)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 광원을 제거합니다. serial에 제거할 광원의 식별 번호를 전달합니다.

<a id="member-void-setoverlaylightenabled-boolean-enable-0002-1e90c5de"></a>
### `void SetOverlayLightEnabled(boolean enable)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 오버레이 라이트의 활성 여부 결정합니다.

<a id="member-integer-spawnfreeformtypeoverlaylight-freeformtypeoverlaylightinfo-overlaylighti-0003-69b8a59c"></a>
### `integer SpawnFreeformTypeOverlayLight(FreeformTypeOverlayLightInfo overlayLightInfo)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: Freeform 타입의 광원을 맵에 스폰합니다. overlayLightinfo에 Freeform 타입 광원 정보인 FreeformTypeOverlayLightInfo를 전달합니다. 반환값은 생성된 광원의 식별 번호로, 생성에 실패할 경우 0을 반환합니다.

<a id="member-integer-spawnfreeformtypeoverlaylightattached-attachedfreeformtypeoverlaylightin-0004-94df41ae"></a>
### `integer SpawnFreeformTypeOverlayLightAttached(AttachedFreeformTypeOverlayLightInfo overlayLightInfo)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: Freeform 타입의 광원을 자식 엔티티로 스폰합니다. overlayLightinfo에 Freeform 타입 광원 정보인 AttachedFreeformTypeOverlayLightInfo를 전달합니다. 반환값은 생성된 광원의 식별 번호로, 생성에 실패할 경우 0을 반환합니다.

<a id="member-integer-spawnglobaltypeoverlaylight-globaltypeoverlaylightinfo-overlaylightinfo-0005-565faccf"></a>
### `integer SpawnGlobalTypeOverlayLight(GlobalTypeOverlayLightInfo overlayLightInfo)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: Global 타입의 광원을 맵에 스폰합니다. overlayLightinfo에 Global 타입 광원 정보인 GlobalTypeOverlayLightInfo를 전달합니다. 반환값은 생성된 광원의 식별 번호로, 생성에 실패할 경우 0을 반환합니다.

<a id="member-integer-spawnglobaltypeoverlaylightattached-attachedglobaltypeoverlaylightinfo-o-0006-3c466f48"></a>
### `integer SpawnGlobalTypeOverlayLightAttached(AttachedGlobalTypeOverlayLightInfo overlayLightInfo)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: Global 타입의 광원을 자식 엔티티로 스폰합니다. overlayLightinfo에 Global 타입 광원 정보인 AttachedGlobalTypeOverlayLightInfo를 전달합니다. 반환값은 생성된 광원의 식별 번호로, 생성에 실패할 경우 0을 반환합니다.

<a id="member-integer-spawnspottypeoverlaylight-spottypeoverlaylightinfo-overlaylightinfo-0007-1643af30"></a>
### `integer SpawnSpotTypeOverlayLight(SpotTypeOverlayLightInfo overlayLightInfo)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: Spot 타입의 광원을 맵에 스폰합니다. overlayLightinfo에 Spot타입 광원 정보인 SpotTypeOverlayLightInfo를 전달합니다. 반환값은 생성된 광원의 식별 번호로, 생성에 실패할 경우 0을 반환합니다.

<a id="member-integer-spawnspottypeoverlaylightattached-attachedspottypeoverlaylightinfo-overl-0008-e27a96f3"></a>
### `integer SpawnSpotTypeOverlayLightAttached(AttachedSpotTypeOverlayLightInfo overlayLightInfo)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: Spot 타입의 광원을 자식 엔티티로 스폰합니다. overlayLightinfo에 Spot 타입 광원 정보인 AttachedSpotTypeOverlayLightInfo를 전달합니다. 반환값은 생성된 광원의 식별 번호로, 생성에 실패할 경우 0을 반환합니다.

<a id="member-integer-spawnspritetypeoverlaylight-spritetypeoverlaylightinfo-overlaylightinfo-0009-8e78053f"></a>
### `integer SpawnSpriteTypeOverlayLight(SpriteTypeOverlayLightInfo overlayLightInfo)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: Sprite 타입의 광원을 맵에 스폰합니다. overlayLightinfo에 Sprite 타입 광원 정보인 SpriteTypeOverlayLightInfo를 전달합니다. 반환값은 생성된 광원의 식별 번호로, 생성에 실패할 경우 0을 반환합니다.

<a id="member-integer-spawnspritetypeoverlaylightattached-attachedspritetypeoverlaylightinfo-o-0010-49b29fdd"></a>
### `integer SpawnSpriteTypeOverlayLightAttached(AttachedSpriteTypeOverlayLightInfo overlayLightInfo)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: Sprite 타입의 광원을 자식 엔티티로 스폰합니다. overlayLightinfo에 Sprite 타입 광원 정보인 AttachedSpriteTypeOverlayLightInfo를 전달합니다. 반환값은 생성된 광원의 식별 번호로, 생성에 실패할 경우 0을 반환합니다.

<a id="member-eventhandlerbase-connectevent-string-key-iscriptfunction-eventhandler-0011-296e59cf"></a>
### `EventHandlerBase ConnectEvent(string key, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-eventhandlerbase-connectevent-type-eventtype-iscriptfunction-eventhandler-0012-ac25a2d8"></a>
### `EventHandlerBase ConnectEvent(Type eventType, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-boolean-disconnectevent-string-key-eventhandlerbase-eventhandler-0013-cfe55f87"></a>
### `boolean DisconnectEvent(string key, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다.

<a id="member-boolean-disconnectevent-type-eventtype-eventhandlerbase-eventhandler-0014-288624ca"></a>
### `boolean DisconnectEvent(Type eventType, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다.

<a id="member-void-sendevent-eventtype-sendevent-0015-6c400833"></a>
### `void SendEvent(EventType sendEvent)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 발생시킵니다.

<!-- OFFICIAL_CONTENT_START postId=1366 -->

<!-- OFFICIAL_INFO_START -->
<img src="../../assets/media/716c739197f39c25-Preview.svg" alt="Preview" title="크리에이터에게 선공개된 Preview API입니다. 추후 정식 배포될 API와 다를 수 있습니다." data-nodeid="4">
<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

광원의 생성 및 파괴 기능을 제공합니다.
# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">DestroyOverlayLight</span>(<span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">serial</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">광원을 제거합니다. serial에 제거할 광원의 식별 번호를 전달합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetOverlayLightEnabled</span>(<span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">enable</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">오버레이 라이트의 활성 여부 결정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">SpawnFreeformTypeOverlayLight</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1362--freeformtypeoverlaylightinfo.md>FreeformTypeOverlayLightInfo</a></span></span> <span style="font-weight:normal">overlayLightInfo</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Freeform 타입의 광원을 맵에 스폰합니다. overlayLightinfo에 Freeform 타입 광원 정보인 FreeformTypeOverlayLightInfo를 전달합니다. 반환값은 생성된 광원의 식별 번호로, 생성에 실패할 경우 0을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">SpawnFreeformTypeOverlayLightAttached</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1359--attachedfreeformtypeoverlaylightinfo.md>AttachedFreeformTypeOverlayLightInfo</a></span></span> <span style="font-weight:normal">overlayLightInfo</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Freeform 타입의 광원을 자식 엔티티로 스폰합니다. overlayLightinfo에 Freeform 타입 광원 정보인 AttachedFreeformTypeOverlayLightInfo를 전달합니다. 반환값은 생성된 광원의 식별 번호로, 생성에 실패할 경우 0을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">SpawnGlobalTypeOverlayLight</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1363--globaltypeoverlaylightinfo.md>GlobalTypeOverlayLightInfo</a></span></span> <span style="font-weight:normal">overlayLightInfo</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Global 타입의 광원을 맵에 스폰합니다. overlayLightinfo에 Global 타입 광원 정보인 GlobalTypeOverlayLightInfo를 전달합니다. 반환값은 생성된 광원의 식별 번호로, 생성에 실패할 경우 0을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">SpawnGlobalTypeOverlayLightAttached</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1358--attachedglobaltypeoverlaylightinfo.md>AttachedGlobalTypeOverlayLightInfo</a></span></span> <span style="font-weight:normal">overlayLightInfo</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Global 타입의 광원을 자식 엔티티로 스폰합니다. overlayLightinfo에 Global 타입 광원 정보인 AttachedGlobalTypeOverlayLightInfo를 전달합니다. 반환값은 생성된 광원의 식별 번호로, 생성에 실패할 경우 0을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">SpawnSpotTypeOverlayLight</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1364--spottypeoverlaylightinfo.md>SpotTypeOverlayLightInfo</a></span></span> <span style="font-weight:normal">overlayLightInfo</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Spot 타입의 광원을 맵에 스폰합니다. overlayLightinfo에 Spot타입 광원 정보인 SpotTypeOverlayLightInfo를 전달합니다. 반환값은 생성된 광원의 식별 번호로, 생성에 실패할 경우 0을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">SpawnSpotTypeOverlayLightAttached</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1360--attachedspottypeoverlaylightinfo.md>AttachedSpotTypeOverlayLightInfo</a></span></span> <span style="font-weight:normal">overlayLightInfo</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Spot 타입의 광원을 자식 엔티티로 스폰합니다. overlayLightinfo에 Spot 타입 광원 정보인 AttachedSpotTypeOverlayLightInfo를 전달합니다. 반환값은 생성된 광원의 식별 번호로, 생성에 실패할 경우 0을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">SpawnSpriteTypeOverlayLight</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1365--spritetypeoverlaylightinfo.md>SpriteTypeOverlayLightInfo</a></span></span> <span style="font-weight:normal">overlayLightInfo</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Sprite 타입의 광원을 맵에 스폰합니다. overlayLightinfo에 Sprite 타입 광원 정보인 SpriteTypeOverlayLightInfo를 전달합니다. 반환값은 생성된 광원의 식별 번호로, 생성에 실패할 경우 0을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">SpawnSpriteTypeOverlayLightAttached</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1361--attachedspritetypeoverlaylightinfo.md>AttachedSpriteTypeOverlayLightInfo</a></span></span> <span style="font-weight:normal">overlayLightInfo</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Sprite 타입의 광원을 자식 엔티티로 스폰합니다. overlayLightinfo에 Sprite 타입 광원 정보인 AttachedSpriteTypeOverlayLightInfo를 전달합니다. 반환값은 생성된 광원의 식별 번호로, 생성에 실패할 경우 0을 반환합니다. </td> </tr> </tbody> </table>

##### inherited from Service:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1366 -->
