---
id: 315
category: "Services"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/TeleportService"
content_sha256: e8cc4abc3b32d6c8a3880109ff4be47de8b161adf51324b860e44ddc112811e8
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 30
html_tables: 30
type_badges: []
full_official_content: true
---

# TeleportService

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `TeleportService`
- 분류: `Services / TeleportService`
- 페이지 ID: `315`
- 멤버 행: `30`
- 원문 HTML 표: `30`
- 상속 출처: `Service`
- 섹션별 멤버: `Methods` 30
- 배지: `Server` 16, `Deprecated` 8, `ServerOnly` 9, `ReleaseOnly` 4, `Yield` 4

## 소스

[원본 API JSON](../../_source/api/p315.json) · [원본 content](../../_source/pages/p315.md) · [원본 info](../../_source/info/p315.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/TeleportService)

## 멤버 빠른 찾기

<a id="member-void-clearreservation-0001-cc76f624"></a>
### `void ClearReservation()`
- 종류: `Methods`
- 배지: `Server`
- 설명: 예약된 텔레포트들을 취소합니다.

<a id="member-void-clearreservation-entity-messageownerentity-nil-0002-5331811d"></a>
### `void ClearReservation(Entity messageOwnerEntity = nil)`
- 종류: `Methods`
- 배지: `Deprecated`, `Server`
- 설명: 더는 사용하지 않는 함수입니다. 다른 ClearReservation() 함수를 사용하세요.

<a id="member-warprecord-getwarprecord-string-userid-0003-c48a1186"></a>
### `WarpRecord GetWarpRecord(string userId)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: userId에 해당하는 유저의 워프 기록을 얻어옵니다.

<a id="member-boolean-reserveteleporttoentity-entity-targetentity-entity-destinationentity-boo-0004-4cea3a25"></a>
### `boolean ReserveTeleportToEntity(Entity targetEntity, Entity destinationEntity, boolean overridePrevious = true)`
- 종류: `Methods`
- 배지: `Server`
- 설명: 목적지로 설정한 Entity 위치와 동일하게 이동하는 텔레포트를 예약합니다.

<a id="member-boolean-reserveteleporttoentity-entity-targetentity-entity-destinationentity-boo-0005-3831a55f"></a>
### `boolean ReserveTeleportToEntity(Entity targetEntity, Entity destinationEntity, boolean overridePrevious = true, Entity messageOwnerEntity = nil)`
- 종류: `Methods`
- 배지: `Deprecated`, `Server`
- 설명: 더는 사용하지 않는 함수입니다. 다른 ReserveTeleportToEntity(Entity, Entity, boolean) 함수를 사용하세요.

<a id="member-boolean-reserveteleporttomapposition-entity-targetentity-vector3-destinationposi-0006-989348d8"></a>
### `boolean ReserveTeleportToMapPosition(Entity targetEntity, Vector3 destinationPosition, string destinationMapName = "", boolean overridePrevious = true)`
- 종류: `Methods`
- 배지: `Server`
- 설명: 목적지 위치로 이동하는 텔레포트를 예약합니다.

<a id="member-boolean-reserveteleporttomapposition-entity-targetentity-vector3-destinationposi-0007-145b899e"></a>
### `boolean ReserveTeleportToMapPosition(Entity targetEntity, Vector3 destinationPosition, string destinationMapName = "", boolean overridePrevious = true, Entity messageOwnerEntity = nil)`
- 종류: `Methods`
- 배지: `Deprecated`, `Server`
- 설명: 더는 사용하지 않는 함수입니다. 다른 ReserveTeleportToMapPosition(Entity, Vector3, string, boolean) 함수를 사용하세요.

<a id="member-void-teleportreservedentities-0008-7f82f4af"></a>
### `void TeleportReservedEntities()`
- 종류: `Methods`
- 배지: `Server`
- 설명: 예약된 텔레포트들을 실행시킵니다.

<a id="member-void-teleportreservedentities-entity-messageownerentity-nil-0009-5c320340"></a>
### `void TeleportReservedEntities(Entity messageOwnerEntity = nil)`
- 종류: `Methods`
- 배지: `Deprecated`, `Server`
- 설명: 더는 사용하지 않는 함수입니다. 다른 TeleportReservedEntities() 함수를 사용하세요.

<a id="member-void-teleporttoentity-entity-targetentity-entity-destinationentity-0010-3fd1765c"></a>
### `void TeleportToEntity(Entity targetEntity, Entity destinationEntity)`
- 종류: `Methods`
- 배지: `Server`
- 설명: 목적지 Entity의 위치로 Entity를 텔레포트 시킵니다.

<a id="member-void-teleporttoentity-entity-targetentity-entity-destinationentity-entity-messag-0011-60862751"></a>
### `void TeleportToEntity(Entity targetEntity, Entity destinationEntity, Entity messageOwnerEntity = nil)`
- 종류: `Methods`
- 배지: `Deprecated`, `Server`
- 설명: 더는 사용하지 않는 함수입니다. 다른 TeleportToEntity(Entity, Entity) 함수를 사용하세요.

<a id="member-void-teleporttoentitypath-entity-targetentity-string-destinationentitypath-0012-d13ce9f6"></a>
### `void TeleportToEntityPath(Entity targetEntity, string destinationEntityPath)`
- 종류: `Methods`
- 배지: `Server`
- 설명: 목적지 Path로 Entity를 텔레포트 시킵니다.

<a id="member-void-teleporttoentitypath-entity-targetentity-string-destinationentitypath-entit-0013-f3286456"></a>
### `void TeleportToEntityPath(Entity targetEntity, string destinationEntityPath, Entity messageOwnerEntity = nil)`
- 종류: `Methods`
- 배지: `Deprecated`, `Server`
- 설명: 더는 사용하지 않는 함수입니다. 다른 TeleportToEntityPath(Entity, string)를 사용하세요.

<a id="member-void-teleporttomapposition-entity-targetentity-vector3-destinationposition-strin-0014-6099a149"></a>
### `void TeleportToMapPosition(Entity targetEntity, Vector3 destinationPosition, string destinationMapName = "")`
- 종류: `Methods`
- 배지: `Server`
- 설명: 목적지 위치로 Entity를 텔레포트 시킵니다.

<a id="member-void-teleporttomapposition-entity-targetentity-vector3-destinationposition-strin-0015-aea336c5"></a>
### `void TeleportToMapPosition(Entity targetEntity, Vector3 destinationPosition, string destinationMapName = "", Entity messageOwnerEntity = nil)`
- 종류: `Methods`
- 배지: `Deprecated`, `Server`
- 설명: 더는 사용하지 않는 함수입니다. 다른 TeleportToMapPosition(Entity, Vector3, string) 함수를 사용하세요.

<a id="member-void-unreserveteleport-entity-targetentity-0016-a1a35ff3"></a>
### `void UnReserveTeleport(Entity targetEntity)`
- 종류: `Methods`
- 배지: `Server`
- 설명: 텔레포트 예약을 취소합니다.

<a id="member-void-unreserveteleport-entity-targetentity-entity-messageownerentity-nil-0017-0a7250c7"></a>
### `void UnReserveTeleport(Entity targetEntity, Entity messageOwnerEntity = nil)`
- 종류: `Methods`
- 배지: `Deprecated`, `Server`
- 설명: 더는 사용하지 않는 함수입니다. 다른 UnReserveTeleport(Entity) 함수를 사용하세요.

<a id="member-boolean-warpadmintoworldinstanceandwait-string-userid-string-destinationworldins-0018-3c68d53e"></a>
### `boolean WarpAdminToWorldInstanceAndWait(string userId, string destinationWorldInstanceId, string warpData)`
- 종류: `Methods`
- 배지: `ServerOnly`, `ReleaseOnly`, `Yield`
- 설명: 월드 제작 권한이 있는 크리에이터 또는 공동 제작 그룹 멤버를 다른 월드 인스턴스로 워프시키고 성공 여부를 반환합니다.출시된 월드 중 공개된 월드로만 이동이 가능합니다. 수행하는 동안 스크립트 실행을 중단합니다. 출시 환경에서만 동작하는 함수입니다. 메이커에서 실행하면 false를 반환합니다.월드 인스턴스에 빈 자리가 없어도 입장할 수 있으며, 플레이어 목록에 표시되지 않습니다. userId는 워프시킬 유저의 Id, destinationWorldInstanceId는 목적지 월드 인스턴스의 Id입니다. warpData로 전달한 데이터는 GetWarpRecord 함수로 확인할 수 있습니다.

<a id="member-void-warpadmintoworldinstanceasync-string-userid-string-destinationworldinstance-0019-f2f22561"></a>
### `void WarpAdminToWorldInstanceAsync(string userId, string destinationWorldInstanceId, string warpData, func<boolean> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`, `ReleaseOnly`
- 설명: 월드 제작 권한이 있는 크리에이터 또는 공동 제작 그룹 멤버를 다른 월드 인스턴스로 워프시킵니다. 출시된 월드 중 공개된 월드로만 이동이 가능합니다. 출시 환경에서만 동작하는 함수입니다. 메이커에서 실행하면 false를 반환합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 성공 여부와 함께 callbackFunction으로 전달된 함수가 호출됩니다. 월드 인스턴스에 빈 자리가 없어도 입장할 수 있으며, 플레이어 목록에 표시되지 않습니다. userId는 워프시킬 유저의 Id, destinationWorldInstanceId는 목적지 월드 인스턴스의 Id입니다. warpData로 전달한 데이터는 GetWarpRecord 함수로 확인할 수 있습니다.

<a id="member-boolean-warpuserstoworldandwait-table-string-userids-string-destinationworldid-s-0020-c8e354f7"></a>
### `boolean WarpUsersToWorldAndWait(table<string> userIds, string destinationWorldId, string warpData)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 유저들을 다른 월드로 워프시키고 성공 여부를 반환합니다. 출시된 게임 중 공개된 월드로만 이동이 가능합니다. 수행하는 동안 스크립트 실행을 중단합니다.userIds는 워프시킬 유저들의 Id, destinationWorldId는 목적지 월드의 Id입니다. warpData로 전달한 데이터는 GetWarpRecord 함수로 확인할 수 있습니다.

<a id="member-void-warpuserstoworldasync-table-string-userids-string-destinationworldid-string-0021-5c10e8b2"></a>
### `void WarpUsersToWorldAsync(table<string> userIds, string destinationWorldId, string warpData, func<boolean> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 유저들을 다른 월드로 워프시킵니다. 출시된 월드 중 공개된 월드로만 이동이 가능합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 성공 여부와 함께 callbackFunction으로 전달된 함수가 호출됩니다.userIds는 워프시킬 유저들의 Id, destinationWorldId는 목적지 월드의 Id입니다. warpData로 전달한 데이터는 GetWarpRecord 함수로 확인할 수 있습니다.

<a id="member-boolean-warpusertoworldandwait-string-userid-string-destinationworldid-string-wa-0022-8943b3ea"></a>
### `boolean WarpUserToWorldAndWait(string userId, string destinationWorldId, string warpData)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 유저를 다른 월드로 워프시키고 성공 여부를 반환합니다. 출시된 월드 중 공개된 월드로만 이동이 가능합니다. 수행하는 동안 스크립트 실행을 중단합니다.userId는 워프시킬 유저의 Id, destinationWorldId는 목적지 월드의 Id입니다. warpData로 전달한 데이터는 GetWarpRecord 함수로 확인할 수 있습니다.

<a id="member-void-warpusertoworldasync-string-userid-string-destinationworldid-string-warpdat-0023-1be081d7"></a>
### `void WarpUserToWorldAsync(string userId, string destinationWorldId, string warpData, func<boolean> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 유저를 다른 월드로 워프시킵니다. 출시된 월드 중 공개된 월드로만 이동이 가능합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 성공 여부와 함께 callbackFunction으로 전달된 함수가 호출됩니다.userId는 워프시킬 유저의 Id, destinationWorldId는 목적지 월드의 Id입니다. warpData로 전달한 데이터는 GetWarpRecord 함수로 확인할 수 있습니다.

<a id="member-boolean-warpusertoworldinstanceandwait-string-userid-string-destinationworldinst-0024-8ac914d3"></a>
### `boolean WarpUserToWorldInstanceAndWait(string userId, string destinationWorldInstanceId, string warpData)`
- 종류: `Methods`
- 배지: `ServerOnly`, `ReleaseOnly`, `Yield`
- 설명: 유저를 다른 월드 인스턴스로 워프시키고 성공 여부를 반환합니다. 출시된 월드 중 공개된 월드로만 이동이 가능합니다. 수행하는 동안 스크립트 실행을 중단합니다.userId는 워프시킬 유저의 Id, destinationWorldInstanceId는 목적지 월드 인스턴스의 Id입니다. warpData로 전달한 데이터는 GetWarpRecord 함수로 확인할 수 있습니다.출시 환경에서만 동작하는 함수입니다. 메이커에서 실행하면 false를 반환합니다.

<a id="member-void-warpusertoworldinstanceasync-string-userid-string-destinationworldinstancei-0025-937f9ca9"></a>
### `void WarpUserToWorldInstanceAsync(string userId, string destinationWorldInstanceId, string warpData, func<boolean> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`, `ReleaseOnly`
- 설명: 유저를 다른 월드 인스턴스로 워프시킵니다. 출시된 월드 중 공개된 월드로만 이동이 가능합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 성공 여부와 함께 callbackFunction으로 전달된 함수가 호출됩니다.userId는 워프시킬 유저의 Id, destinationWorldInstanceId는 목적지 월드 인스턴스의 Id입니다. warpData로 전달한 데이터는 GetWarpRecord 함수로 확인할 수 있습니다.출시 환경에서만 동작하는 함수입니다. 메이커에서 실행하면 false를 반환합니다.

<a id="member-eventhandlerbase-connectevent-string-key-iscriptfunction-eventhandler-0026-296e59cf"></a>
### `EventHandlerBase ConnectEvent(string key, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-eventhandlerbase-connectevent-type-eventtype-iscriptfunction-eventhandler-0027-ac25a2d8"></a>
### `EventHandlerBase ConnectEvent(Type eventType, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-boolean-disconnectevent-string-key-eventhandlerbase-eventhandler-0028-cfe55f87"></a>
### `boolean DisconnectEvent(string key, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다.

<a id="member-boolean-disconnectevent-type-eventtype-eventhandlerbase-eventhandler-0029-288624ca"></a>
### `boolean DisconnectEvent(Type eventType, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다.

<a id="member-void-sendevent-eventtype-sendevent-0030-6c400833"></a>
### `void SendEvent(EventType sendEvent)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 발생시킵니다.

<!-- OFFICIAL_CONTENT_START postId=315 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

Entity를 특정 위치로 이동시키는 기능과 유저를 다른 월드 인스턴스로 워프시키는 기능을 제공합니다.
# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">ClearReservation</span>() <img src="../../assets/media/f65ac96416dc8e7b-Server.svg" alt="Server" title="서버에서 실행되는 함수입니다. 클라이언트에서 호출시, 서버에 요청해 호출되게 됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">예약된 텔레포트들을 취소합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">ClearReservation</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">messageOwnerEntity</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> <img src="../../assets/media/f65ac96416dc8e7b-Server.svg" alt="Server" title="서버에서 실행되는 함수입니다. 클라이언트에서 호출시, 서버에 요청해 호출되게 됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. 다른 ClearReservation() 함수를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p718--warprecord.md>WarpRecord</a></span></span> <span style="font-weight:bold">GetWarpRecord</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">userId</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">userId에 해당하는 유저의 워프 기록을 얻어옵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">ReserveTeleportToEntity</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">targetEntity</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">destinationEntity</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">overridePrevious</span> = <span style="font-weight:normal">true</span>) <img src="../../assets/media/f65ac96416dc8e7b-Server.svg" alt="Server" title="서버에서 실행되는 함수입니다. 클라이언트에서 호출시, 서버에 요청해 호출되게 됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">목적지로 설정한 Entity 위치와 동일하게 이동하는 텔레포트를 예약합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">ReserveTeleportToEntity</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">targetEntity</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">destinationEntity</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">overridePrevious</span> = <span style="font-weight:normal">true</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">messageOwnerEntity</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> <img src="../../assets/media/f65ac96416dc8e7b-Server.svg" alt="Server" title="서버에서 실행되는 함수입니다. 클라이언트에서 호출시, 서버에 요청해 호출되게 됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. 다른 ReserveTeleportToEntity(Entity, Entity, boolean) 함수를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">ReserveTeleportToMapPosition</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">targetEntity</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">destinationPosition</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">destinationMapName</span> = <span style="font-weight:normal">""</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">overridePrevious</span> = <span style="font-weight:normal">true</span>) <img src="../../assets/media/f65ac96416dc8e7b-Server.svg" alt="Server" title="서버에서 실행되는 함수입니다. 클라이언트에서 호출시, 서버에 요청해 호출되게 됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">목적지 위치로 이동하는 텔레포트를 예약합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">ReserveTeleportToMapPosition</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">targetEntity</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">destinationPosition</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">destinationMapName</span> = <span style="font-weight:normal">""</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">overridePrevious</span> = <span style="font-weight:normal">true</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">messageOwnerEntity</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> <img src="../../assets/media/f65ac96416dc8e7b-Server.svg" alt="Server" title="서버에서 실행되는 함수입니다. 클라이언트에서 호출시, 서버에 요청해 호출되게 됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. 다른 ReserveTeleportToMapPosition(Entity, Vector3, string, boolean) 함수를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">TeleportReservedEntities</span>() <img src="../../assets/media/f65ac96416dc8e7b-Server.svg" alt="Server" title="서버에서 실행되는 함수입니다. 클라이언트에서 호출시, 서버에 요청해 호출되게 됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">예약된 텔레포트들을 실행시킵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">TeleportReservedEntities</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">messageOwnerEntity</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> <img src="../../assets/media/f65ac96416dc8e7b-Server.svg" alt="Server" title="서버에서 실행되는 함수입니다. 클라이언트에서 호출시, 서버에 요청해 호출되게 됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. 다른 TeleportReservedEntities() 함수를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">TeleportToEntity</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">targetEntity</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">destinationEntity</span>) <img src="../../assets/media/f65ac96416dc8e7b-Server.svg" alt="Server" title="서버에서 실행되는 함수입니다. 클라이언트에서 호출시, 서버에 요청해 호출되게 됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">목적지 Entity의 위치로 Entity를 텔레포트 시킵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">TeleportToEntity</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">targetEntity</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">destinationEntity</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">messageOwnerEntity</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> <img src="../../assets/media/f65ac96416dc8e7b-Server.svg" alt="Server" title="서버에서 실행되는 함수입니다. 클라이언트에서 호출시, 서버에 요청해 호출되게 됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. 다른 TeleportToEntity(Entity, Entity) 함수를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">TeleportToEntityPath</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">targetEntity</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">destinationEntityPath</span>) <img src="../../assets/media/f65ac96416dc8e7b-Server.svg" alt="Server" title="서버에서 실행되는 함수입니다. 클라이언트에서 호출시, 서버에 요청해 호출되게 됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">목적지 Path로 Entity를 텔레포트 시킵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">TeleportToEntityPath</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">targetEntity</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">destinationEntityPath</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">messageOwnerEntity</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> <img src="../../assets/media/f65ac96416dc8e7b-Server.svg" alt="Server" title="서버에서 실행되는 함수입니다. 클라이언트에서 호출시, 서버에 요청해 호출되게 됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. 다른 TeleportToEntityPath(Entity, string)를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">TeleportToMapPosition</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">targetEntity</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">destinationPosition</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">destinationMapName</span> = <span style="font-weight:normal">""</span>) <img src="../../assets/media/f65ac96416dc8e7b-Server.svg" alt="Server" title="서버에서 실행되는 함수입니다. 클라이언트에서 호출시, 서버에 요청해 호출되게 됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">목적지 위치로 Entity를 텔레포트 시킵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">TeleportToMapPosition</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">targetEntity</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">destinationPosition</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">destinationMapName</span> = <span style="font-weight:normal">""</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">messageOwnerEntity</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> <img src="../../assets/media/f65ac96416dc8e7b-Server.svg" alt="Server" title="서버에서 실행되는 함수입니다. 클라이언트에서 호출시, 서버에 요청해 호출되게 됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. 다른 TeleportToMapPosition(Entity, Vector3, string) 함수를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">UnReserveTeleport</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">targetEntity</span>) <img src="../../assets/media/f65ac96416dc8e7b-Server.svg" alt="Server" title="서버에서 실행되는 함수입니다. 클라이언트에서 호출시, 서버에 요청해 호출되게 됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">텔레포트 예약을 취소합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">UnReserveTeleport</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">targetEntity</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">messageOwnerEntity</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> <img src="../../assets/media/f65ac96416dc8e7b-Server.svg" alt="Server" title="서버에서 실행되는 함수입니다. 클라이언트에서 호출시, 서버에 요청해 호출되게 됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. 다른 UnReserveTeleport(Entity) 함수를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">WarpAdminToWorldInstanceAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">userId</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">destinationWorldInstanceId</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">warpData</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a19800834ee54126-ReleaseOnly.svg" alt="ReleaseOnly" title="출시된 월드에서만 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">월드 제작 권한이 있는 크리에이터 또는 공동 제작 그룹 멤버를 다른 월드 인스턴스로 워프시키고 성공 여부를 반환합니다.<br/>출시된 월드 중 공개된 월드로만 이동이 가능합니다. 수행하는 동안 스크립트 실행을 중단합니다. 출시 환경에서만 동작하는 함수입니다. 메이커에서 실행하면 false를 반환합니다.<br/>월드 인스턴스에 빈 자리가 없어도 입장할 수 있으며, 플레이어 목록에 표시되지 않습니다. <br/>userId는 워프시킬 유저의 Id, destinationWorldInstanceId는 목적지 월드 인스턴스의 Id입니다. warpData로 전달한 데이터는 GetWarpRecord 함수로 확인할 수 있습니다.  </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">WarpAdminToWorldInstanceAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">userId</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">destinationWorldInstanceId</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">warpData</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;boolean&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a19800834ee54126-ReleaseOnly.svg" alt="ReleaseOnly" title="출시된 월드에서만 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">월드 제작 권한이 있는 크리에이터 또는 공동 제작 그룹 멤버를 다른 월드 인스턴스로 워프시킵니다. <br/>출시된 월드 중 공개된 월드로만 이동이 가능합니다. 출시 환경에서만 동작하는 함수입니다. 메이커에서 실행하면 false를 반환합니다. <br/>이 작업은 비동기로 수행되며, 작업이 완료되면 성공 여부와 함께 callbackFunction으로 전달된 함수가 호출됩니다. <br/>월드 인스턴스에 빈 자리가 없어도 입장할 수 있으며, 플레이어 목록에 표시되지 않습니다. <br/>userId는 워프시킬 유저의 Id, destinationWorldInstanceId는 목적지 월드 인스턴스의 Id입니다. warpData로 전달한 데이터는 GetWarpRecord 함수로 확인할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">WarpUsersToWorldAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;string&gt;</a></span></span> <span style="font-weight:normal">userIds</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">destinationWorldId</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">warpData</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">유저들을 다른 월드로 워프시키고 성공 여부를 반환합니다. 출시된 게임 중 공개된 월드로만 이동이 가능합니다. 수행하는 동안 스크립트 실행을 중단합니다.<br/>userIds는 워프시킬 유저들의 Id, destinationWorldId는 목적지 월드의 Id입니다. warpData로 전달한 데이터는 GetWarpRecord 함수로 확인할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">WarpUsersToWorldAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;string&gt;</a></span></span> <span style="font-weight:normal">userIds</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">destinationWorldId</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">warpData</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;boolean&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">유저들을 다른 월드로 워프시킵니다. 출시된 월드 중 공개된 월드로만 이동이 가능합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 성공 여부와 함께 callbackFunction으로 전달된 함수가 호출됩니다.<br/>userIds는 워프시킬 유저들의 Id, destinationWorldId는 목적지 월드의 Id입니다. warpData로 전달한 데이터는 GetWarpRecord 함수로 확인할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">WarpUserToWorldAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">userId</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">destinationWorldId</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">warpData</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">유저를 다른 월드로 워프시키고 성공 여부를 반환합니다. 출시된 월드 중 공개된 월드로만 이동이 가능합니다. 수행하는 동안 스크립트 실행을 중단합니다.<br/>userId는 워프시킬 유저의 Id, destinationWorldId는 목적지 월드의 Id입니다. warpData로 전달한 데이터는 GetWarpRecord 함수로 확인할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">WarpUserToWorldAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">userId</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">destinationWorldId</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">warpData</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;boolean&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">유저를 다른 월드로 워프시킵니다. 출시된 월드 중 공개된 월드로만 이동이 가능합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 성공 여부와 함께 callbackFunction으로 전달된 함수가 호출됩니다.<br/>userId는 워프시킬 유저의 Id, destinationWorldId는 목적지 월드의 Id입니다. warpData로 전달한 데이터는 GetWarpRecord 함수로 확인할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">WarpUserToWorldInstanceAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">userId</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">destinationWorldInstanceId</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">warpData</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a19800834ee54126-ReleaseOnly.svg" alt="ReleaseOnly" title="출시된 월드에서만 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">유저를 다른 월드 인스턴스로 워프시키고 성공 여부를 반환합니다. 출시된 월드 중 공개된 월드로만 이동이 가능합니다. 수행하는 동안 스크립트 실행을 중단합니다.<br/>userId는 워프시킬 유저의 Id, destinationWorldInstanceId는 목적지 월드 인스턴스의 Id입니다. warpData로 전달한 데이터는 GetWarpRecord 함수로 확인할 수 있습니다.<br/>출시 환경에서만 동작하는 함수입니다. 메이커에서 실행하면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">WarpUserToWorldInstanceAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">userId</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">destinationWorldInstanceId</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">warpData</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;boolean&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a19800834ee54126-ReleaseOnly.svg" alt="ReleaseOnly" title="출시된 월드에서만 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">유저를 다른 월드 인스턴스로 워프시킵니다. 출시된 월드 중 공개된 월드로만 이동이 가능합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 성공 여부와 함께 callbackFunction으로 전달된 함수가 호출됩니다.<br/>userId는 워프시킬 유저의 Id, destinationWorldInstanceId는 목적지 월드 인스턴스의 Id입니다. warpData로 전달한 데이터는 GetWarpRecord 함수로 확인할 수 있습니다.<br/>출시 환경에서만 동작하는 함수입니다. 메이커에서 실행하면 false를 반환합니다. </td> </tr> </tbody> </table>

##### inherited from Service:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>

# Examples

주변 몬스터를 한 곳에 몰아넣어 공격하는 스킬을 만드는 예시입니다.

`LeftShift` 키를 입력하면 미리 설정해 둔 Tag를 이용해 몬스터를 찾고, 찾은 몬스터들을 내 캐릭터가 있는 위치로 모읍니다.  
그리고 내 캐릭터는 그보다 높은 위치로 올라가 몬스터를 덮칩니다. 

```lua
Event Handler:
[service: InputService]
HandleKeyDownEvent (KeyDownEvent event)
{
	-- Parameters
	local key = event.key
	--------------------------------------------------------
	         
	if key == KeyboardKey.LeftShift then
		local me = _UserService.LocalPlayer
		local currentMapName = me.CurrentMapName
		local currentPosition = me.TransformComponent.Position
		local allMonsters = _EntityService:GetEntitiesByTag("Monster")
		     
		for i = 1, #allMonsters do
			_TeleportService:TeleportToEntity(allMonsters[i], me)
		end
		     
		_TeleportService:TeleportToMapPosition(me, currentPosition + Vector3(0, 2), currentMapName)
	end
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=../components/p463--transformcomponent.md>TransformComponent</a></span>
* <span style="color:#3167ad"><a href=../events/p440--keydownevent.md>KeyDownEvent</a></span>
* <span style="color:#3167ad"><a href=p313--entityservice.md>EntityService</a></span>
* <span style="color:#3167ad"><a href=p311--userservice.md>UserService</a></span>
* [월드 워프하기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p743.md)
* [텔레포트](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p59.md)
* [특정 월드 인스턴스로 워프하기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p1122.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=315 -->
