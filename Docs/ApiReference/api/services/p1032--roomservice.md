---
id: 1032
category: "Services"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/RoomService"
content_sha256: c9a4791ba480af9d913495bca58a33a4e4994272f28a214a95835034cee3ded8
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 24
html_tables: 24
type_badges: []
full_official_content: true
---

# RoomService

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `RoomService`
- 분류: `Services / RoomService`
- 페이지 ID: `1032`
- 멤버 행: `24`
- 원문 HTML 표: `24`
- 상속 출처: `Service`
- 섹션별 멤버: `Properties` 3, `Methods` 19, `Events` 2
- 배지: `ReadOnly` 3, `ServerOnly` 9, `Yield` 9

## 소스

[원본 API JSON](../../_source/api/p1032.json) · [원본 content](../../_source/pages/p1032.md) · [원본 info](../../_source/info/p1032.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/RoomService)

## 멤버 빠른 찾기

<a id="member-readonlydictionary-string-instanceroom-instancerooms-0001-e29a69b2"></a>
### `ReadOnlyDictionary<string, InstanceRoom> InstanceRooms`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 활성화된 모든 인스턴스 룸의 목록입니다.

<a id="member-string-roomkey-0002-1e9059fb"></a>
### `string RoomKey`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 현재 룸의 key입니다. 현재 룸이 인스턴스 룸이면 생성 시 지정한 key 값을, 정적 룸이면 StaticRoomKey와 같은 값을 나타냅니다.

<a id="member-string-staticroomkey-0003-e0699166"></a>
### `string StaticRoomKey`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 정적 룸의 key입니다. 정적 룸의 RoomKey로 사용되는 문자열 상수 ("__main__") 입니다.

<a id="member-instanceroom-createinstanceroom-string-key-table-string-mapnames-float-firstuser-0004-afcb30ec"></a>
### `InstanceRoom CreateInstanceRoom(string key, table<string> mapNames, float firstUserWaitSeconds = 10)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: key에 해당하는 인스턴스 룸을 생성해 반환합니다. mapNames에 맵 목록을 지정하면 해당 맵들만 생성하고, 비어 있다면 MapComponent의 InstanceMap 프로퍼티가 true인 맵들을 생성합니다. 인스턴스 룸 생성 후 firstUserWaitSeconds 안에 입장하는 첫 유저가 없으면 그 인스턴스 룸은 파괴됩니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-sharedmemoryresultcode-deletesharedmemoryandwait-string-name-0005-4b911bcd"></a>
### `SharedMemoryResultCode DeleteSharedMemoryAndWait(string name)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 공유 메모리를 삭제합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-deletesharedmemoryasync-string-name-func-sharedmemoryresultcode-callbackfun-0006-6807aa65"></a>
### `void DeleteSharedMemoryAsync(string name, func<SharedMemoryResultCode> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 공유 메모리를 삭제합니다. 작업이 완료되면 결과 코드와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-instanceroom-getorcreateinstanceroom-string-key-float-firstuserwaitseconds-10-0007-0e001228"></a>
### `InstanceRoom GetOrCreateInstanceRoom(string key, float firstUserWaitSeconds = 10)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: key에 해당하는 인스턴스 룸을 얻어오거나 생성해 반환합니다. 생성 후 firstUserWaitSeconds 안에 입장하는 첫 유저가 없으면 그 룸은 파괴됩니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-sharedmemoryresultcode-roomsharedmemory-getsharedmemory-string-name-0008-69f89c7e"></a>
### `SharedMemoryResultCode, RoomSharedMemory GetSharedMemory(string name)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 같은 월드 인스턴스 내 룸끼리 공유하는 공유 메모리 객체를 반환합니다. 같은 이름의 공유 메모리가 이미 존재할 경우 기존 것을 얻어오고, 없을 경우 새로 생성합니다.

<a id="member-boolean-isinstanceroom-0009-31652fda"></a>
### `boolean IsInstanceRoom()`
- 종류: `Methods`
- 배지: 없음
- 설명: 현재 인스턴스 룸인지를 확인합니다.

<a id="member-int32-moveuserstoinstanceroom-string-key-table-string-userids-string-mapname-nil-0010-2ff2890e"></a>
### `int32 MoveUsersToInstanceRoom(string key, table<string> userIds, string mapName = nil)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: key에 해당하는 인스턴스 룸으로 userId에 해당하는 유저들을 이동시킵니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-int32-moveuserstostaticroom-table-string-userids-string-mapname-nil-0011-1571ff06"></a>
### `int32 MoveUsersToStaticRoom(table<string> userIds, string mapName = nil)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: userIds에 해당하는 유저들을 정적 맵으로 이동시킵니다. mapName을 사용하지 않으면, 시작 맵으로 이동합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-boolean-moveusertoinstanceroom-string-key-string-userid-string-mapname-nil-0012-ecd0c1ca"></a>
### `boolean MoveUserToInstanceRoom(string key, string userId, string mapName = nil)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: key에 해당하는 인스턴스 룸으로 userIds에 해당하는 유저를 이동시킵니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-boolean-moveusertostaticroom-string-userid-string-mapname-nil-0013-32f9a2ac"></a>
### `boolean MoveUserToStaticRoom(string userId, string mapName = nil)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: userId에 해당하는 유저를 정적 맵으로 이동시킵니다. mapName을 사용하지 않으면, 시작 맵으로 이동합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-sendeventrequestresultcode-requestsendeventtoallroomsandwait-eventtype-sendevent-0014-79536e81"></a>
### `SendEventRequestResultCode RequestSendEventToAllRoomsAndWait(EventType sendEvent)`
- 종류: `Methods`
- 배지: `Yield`
- 설명: 이벤트를 모든 룸에 전송합니다. 수신자는 RoomService에 핸들러를 등록해 이벤트를 수신할 수 있습니다. 수행하는 동안 스크립트 실행을 중단합니다. Entity, EntityRef, Component, ComponentRef를 Event에 담아 전송하면 유효하지 않은 값이 전달될 수 있으므로 주의해야 합니다.

<a id="member-void-requestsendeventtoallroomsasync-eventtype-sendevent-func-sendeventrequestre-0015-2309d70a"></a>
### `void RequestSendEventToAllRoomsAsync(EventType sendEvent, func<SendEventRequestResultCode, EventType> callbackFunction)`
- 종류: `Methods`
- 배지: 없음
- 설명: 이벤트를 모든 룸에 전송합니다. 수신자는 RoomService에 핸들러를 등록해 이벤트를 수신할 수 있습니다. 작업이 완료되면 결과 코드, 이벤트 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다. Entity, EntityRef, Component, ComponentRef를 Event에 담아 전송하면 유효하지 않은 값이 전달될 수 있으므로 주의해야 합니다.

<a id="member-sendeventrequestresultcode-requestsendeventtoroomandwait-eventtype-sendevent-str-0016-6d4132b4"></a>
### `SendEventRequestResultCode RequestSendEventToRoomAndWait(EventType sendEvent, string targetRoomKey)`
- 종류: `Methods`
- 배지: `Yield`
- 설명: 이벤트를 특정 룸에 전송합니다. 수신자는 RoomService에 핸들러를 등록해 이벤트를 수신할 수 있습니다. 수행하는 동안 스크립트 실행을 중단합니다. Entity, EntityRef, Component, ComponentRef를 Event에 담아 전송하면 유효하지 않은 값이 전달될 수 있으므로 주의해야 합니다.

<a id="member-void-requestsendeventtoroomasync-eventtype-sendevent-string-targetroomkey-func-s-0017-95f7489e"></a>
### `void RequestSendEventToRoomAsync(EventType sendEvent, string targetRoomKey, func<SendEventRequestResultCode, EventType> callbackFunction)`
- 종류: `Methods`
- 배지: 없음
- 설명: 이벤트를 특정 룸에 전송합니다. 수신자는 RoomService에 핸들러를 등록해 이벤트를 수신할 수 있습니다. 작업이 완료되면 결과 코드, 이벤트 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다. Entity, EntityRef, Component, ComponentRef를 Event에 담아 전송하면 유효하지 않은 값이 전달될 수 있으므로 주의해야 합니다.

<a id="member-eventhandlerbase-connectevent-string-key-iscriptfunction-eventhandler-0018-296e59cf"></a>
### `EventHandlerBase ConnectEvent(string key, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-eventhandlerbase-connectevent-type-eventtype-iscriptfunction-eventhandler-0019-ac25a2d8"></a>
### `EventHandlerBase ConnectEvent(Type eventType, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-boolean-disconnectevent-string-key-eventhandlerbase-eventhandler-0020-cfe55f87"></a>
### `boolean DisconnectEvent(string key, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다.

<a id="member-boolean-disconnectevent-type-eventtype-eventhandlerbase-eventhandler-0021-288624ca"></a>
### `boolean DisconnectEvent(Type eventType, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다.

<a id="member-void-sendevent-eventtype-sendevent-0022-6c400833"></a>
### `void SendEvent(EventType sendEvent)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 발생시킵니다.

<a id="member-roombeginevent-0023-3fefdb14"></a>
### `RoomBeginEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 룸이 생성될 때 해당 룸에서 발생하는 이벤트입니다.

<a id="member-roomendevent-0024-5f8752e1"></a>
### `RoomEndEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 룸이 파괴될 때 해당 룸에서 발생하는 이벤트입니다.

<!-- OFFICIAL_CONTENT_START postId=1032 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

룸 관련 기능을 제공합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1025--readonlydictionary-2.md>ReadOnlyDictionary&lt;string, InstanceRoom&gt;</a></span> <span style="font-weight:bold">InstanceRooms</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">활성화된 모든 인스턴스 룸의 목록입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">RoomKey</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 룸의 key입니다. 현재 룸이 인스턴스 룸이면 생성 시 지정한 key 값을, 정적 룸이면 StaticRoomKey와 같은 값을 나타냅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">StaticRoomKey</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">정적 룸의 key입니다. 정적 룸의 RoomKey로 사용되는 문자열 상수 ("__main__") 입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p965--instanceroom.md>InstanceRoom</a></span></span> <span style="font-weight:bold">CreateInstanceRoom</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;string&gt;</a></span></span> <span style="font-weight:normal">mapNames</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">firstUserWaitSeconds</span> = <span style="font-weight:normal">10</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">key에 해당하는 인스턴스 룸을 생성해 반환합니다. mapNames에 맵 목록을 지정하면 해당 맵들만 생성하고, 비어 있다면 MapComponent의 InstanceMap 프로퍼티가 true인 맵들을 생성합니다. 인스턴스 룸 생성 후 firstUserWaitSeconds 안에 입장하는 첫 유저가 없으면 그 인스턴스 룸은 파괴됩니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p1005--sharedmemoryresultcode.md>SharedMemoryResultCode</a></span></span> <span style="font-weight:bold">DeleteSharedMemoryAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">공유 메모리를 삭제합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">DeleteSharedMemoryAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;SharedMemoryResultCode&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">공유 메모리를 삭제합니다. 작업이 완료되면 결과 코드와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p965--instanceroom.md>InstanceRoom</a></span></span> <span style="font-weight:bold">GetOrCreateInstanceRoom</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">firstUserWaitSeconds</span> = <span style="font-weight:normal">10</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">key에 해당하는 인스턴스 룸을 얻어오거나 생성해 반환합니다. 생성 후 firstUserWaitSeconds 안에 입장하는 첫 유저가 없으면 그 룸은 파괴됩니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p1005--sharedmemoryresultcode.md>SharedMemoryResultCode</a></span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1026--roomsharedmemory.md>RoomSharedMemory</a></span></span> <span style="font-weight:bold">GetSharedMemory</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">같은 월드 인스턴스 내 룸끼리 공유하는 공유 메모리 객체를 반환합니다. 같은 이름의 공유 메모리가 이미 존재할 경우 기존 것을 얻어오고, 없을 경우 새로 생성합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsInstanceRoom</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 인스턴스 룸인지를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">MoveUsersToInstanceRoom</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;string&gt;</a></span></span> <span style="font-weight:normal">userIds</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">mapName</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">key에 해당하는 인스턴스 룸으로 userId에 해당하는 유저들을 이동시킵니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">MoveUsersToStaticRoom</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;string&gt;</a></span></span> <span style="font-weight:normal">userIds</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">mapName</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">userIds에 해당하는 유저들을 정적 맵으로 이동시킵니다. mapName을 사용하지 않으면, 시작 맵으로 이동합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">MoveUserToInstanceRoom</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">userId</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">mapName</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">key에 해당하는 인스턴스 룸으로 userIds에 해당하는 유저를 이동시킵니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">MoveUserToStaticRoom</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">userId</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">mapName</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">userId에 해당하는 유저를 정적 맵으로 이동시킵니다. mapName을 사용하지 않으면, 시작 맵으로 이동합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p1004--sendeventrequestresultcode.md>SendEventRequestResultCode</a></span></span> <span style="font-weight:bold">RequestSendEventToAllRoomsAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>) <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 모든 룸에 전송합니다. 수신자는 RoomService에 핸들러를 등록해 이벤트를 수신할 수 있습니다. 수행하는 동안 스크립트 실행을 중단합니다. Entity, EntityRef, Component, ComponentRef를 Event에 담아 전송하면 유효하지 않은 값이 전달될 수 있으므로 주의해야 합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">RequestSendEventToAllRoomsAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;SendEventRequestResultCode, EventType&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 모든 룸에 전송합니다. 수신자는 RoomService에 핸들러를 등록해 이벤트를 수신할 수 있습니다. 작업이 완료되면 결과 코드, 이벤트 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다. Entity, EntityRef, Component, ComponentRef를 Event에 담아 전송하면 유효하지 않은 값이 전달될 수 있으므로 주의해야 합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p1004--sendeventrequestresultcode.md>SendEventRequestResultCode</a></span></span> <span style="font-weight:bold">RequestSendEventToRoomAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">targetRoomKey</span>) <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 특정 룸에 전송합니다. 수신자는 RoomService에 핸들러를 등록해 이벤트를 수신할 수 있습니다. 수행하는 동안 스크립트 실행을 중단합니다. Entity, EntityRef, Component, ComponentRef를 Event에 담아 전송하면 유효하지 않은 값이 전달될 수 있으므로 주의해야 합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">RequestSendEventToRoomAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">targetRoomKey</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;SendEventRequestResultCode, EventType&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 특정 룸에 전송합니다. 수신자는 RoomService에 핸들러를 등록해 이벤트를 수신할 수 있습니다. 작업이 완료되면 결과 코드, 이벤트 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다. Entity, EntityRef, Component, ComponentRef를 Event에 담아 전송하면 유효하지 않은 값이 전달될 수 있으므로 주의해야 합니다. </td> </tr> </tbody> </table>

##### inherited from Service:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>

# Events
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p1007--roombeginevent.md>RoomBeginEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">룸이 생성될 때 해당 룸에서 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p1008--roomendevent.md>RoomEndEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">룸이 파괴될 때 해당 룸에서 발생하는 이벤트입니다. </td> </tr> </tbody> </table>

# Examples

#### 인스턴스 룸 입장
특정 맵들을 사용하는 인스턴스 룸을 생성하고, 인스턴스 룸의 지정한 맵으로 입장하는 예제입니다.

```lua
Property:
[None]
integer GameIdx = "0"

Method:
[server only]
void EnterGame (table userIds)
{
	-- 중복되지 않는 인스턴스 룸 식별자를 만듭니다.
	local roomKey = "Game" .. tostring(self.gameIdx)
	self.gameIdx = self.GameIdx + 1
	 
	-- 맵 GameMap01, GameMap02를 사용하는 인스턴스 룸을 생성합니다.
	-- 이 맵들은 InstanceMap 속성이 true로 지정되어야 합니다.
	-- 정적 룸에서 실행되어야 합니다.
	local instanceRoom = _RoomService:CreateInstanceRoom(roomKey, {"GameMap01", "GameMap02"})
	 
	-- 이미 사용 중인 식별자이거나 자주 요청했을 경우 생성에 실패할 수 있습니다.
	if instanceRoom == nil then
		log_error("Cannot create instance room. roomKey: " .. roomKey)
		return
	end
	 
	-- 생성된 인스턴스 룸의 특정 맵으로 유저들을 입장시킵니다.
	-- _RoomService:MoveUsersToInstanceRoom() 함수를 사용할 수도 있습니다.
	instanceRoom:MoveUsers(userIds, "GameMap01")
}
```

#### 정적 룸으로 복귀

```lua
Method:
[server only]
void ReturnToLobby (table userIds)
{
        -- 정적 룸의 특정 맵으로 유저들을 입장시킵니다.
        _RoomService:MoveUsersToStaticRoom(userIds, "LobbyMap")
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=p302--instancemapservice.md>InstanceMapService</a></span>
* [월드 인스턴스](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p984.md)
* [인스턴스 맵 만들기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p540.md)
* [RoomService를 활용해 룸끼리 통신하기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p1035.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1032 -->
