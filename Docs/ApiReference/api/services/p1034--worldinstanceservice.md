---
id: 1034
category: "Services"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/WorldInstanceService"
content_sha256: 7f28b248252bb8a8dd3621ea22981b35398036237e1ea062674cc0328b0ef32f
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 19
html_tables: 19
type_badges: []
full_official_content: true
---

# WorldInstanceService

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `WorldInstanceService`
- 분류: `Services / WorldInstanceService`
- 페이지 ID: `1034`
- 멤버 행: `19`
- 원문 HTML 표: `19`
- 상속 출처: `Service`
- 섹션별 멤버: `Properties` 1, `Methods` 17, `Events` 1
- 배지: `ReadOnly` 1, `ServerOnly` 8, `Yield` 5, `ReleaseOnly` 2

## 소스

[원본 API JSON](../../_source/api/p1034.json) · [원본 content](../../_source/pages/p1034.md) · [원본 info](../../_source/info/p1034.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/WorldInstanceService)

## 멤버 빠른 찾기

<a id="member-string-worldinstanceid-0001-1551d5da"></a>
### `string WorldInstanceId`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 현재 월드 인스턴스의 Id입니다.

<a id="member-sharedmemoryresultcode-deletesharedmemoryandwait-string-name-0002-4b911bcd"></a>
### `SharedMemoryResultCode DeleteSharedMemoryAndWait(string name)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 공유 메모리를 삭제합니다. 해당 공유 메모리를 사용 중인 월드 인스턴스가 있더라도 삭제됩니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-deletesharedmemoryasync-string-name-func-sharedmemoryresultcode-callbackfun-0003-6807aa65"></a>
### `void DeleteSharedMemoryAsync(string name, func<SharedMemoryResultCode> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 공유 메모리를 삭제합니다. 해당 공유 메모리를 사용 중인 월드 인스턴스가 있더라도 삭제됩니다. 작업이 완료되면 결과 코드와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-division-getdivision-0004-00ff1001"></a>
### `Division GetDivision()`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 월드 인스턴스가 실행되고 있는 서버가 어느 지역의 서버인지 확인합니다. 메이커에서는 항상 Division.Unknown을 반환합니다.

<a id="member-sharedmemoryresultcode-worldinstancesharedmemory-getsharedmemory-string-name-0005-a28554c0"></a>
### `SharedMemoryResultCode, WorldInstanceSharedMemory GetSharedMemory(string name)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 월드 인스턴스끼리 공유하는 공유 메모리 객체를 반환합니다. 같은 이름의 공유 메모리가 이미 존재할 경우 기존 것을 얻어오고, 없을 경우 새로 생성합니다.

<a id="member-boolean-worldinstanceinfopages-getworldinstanceinfopagesandwait-0006-90e207e0"></a>
### `boolean, WorldInstanceInfoPages GetWorldInstanceInfoPagesAndWait()`
- 종류: `Methods`
- 배지: `ServerOnly`, `ReleaseOnly`, `Yield`
- 설명: 현재 월드의 WorldInstanceInfo를 페이지 단위로 조회합니다. 조회 결과는 반환된 객체로 확인할 수 있습니다. 수행하는 동안 스크립트 수행을 중단합니다. 출시 환경에서만 동작하는 함수입니다. 메이커에서 실행하면 false와 nil을 반환합니다.

<a id="member-void-getworldinstanceinfopagesasync-func-boolean-worldinstanceinfopages-callback-0007-c8382143"></a>
### `void GetWorldInstanceInfoPagesAsync(func<boolean, WorldInstanceInfoPages> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`, `ReleaseOnly`
- 설명: 현재 월드의 WorldInstanceInfo를 페이지 단위로 조회합니다. 조회 결과는 반환된 객체로 확인할 수 있습니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 성공 여부, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다. 출시 환경에서만 동작하는 함수입니다. 메이커에서 실행하면 false와 nil이 전달됩니다.

<a id="member-sharedmemoryresultcode-releasesharedmemoryandwait-string-name-0008-60c32a2a"></a>
### `SharedMemoryResultCode ReleaseSharedMemoryAndWait(string name)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 공유 메모리 사용을 마칩니다. 해당 공유 메모리를 사용하는 월드 인스턴스가 없으면 자동으로 삭제됩니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-releasesharedmemoryasync-string-name-func-sharedmemoryresultcode-callbackfu-0009-c950b0f1"></a>
### `void ReleaseSharedMemoryAsync(string name, func<SharedMemoryResultCode> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 공유 메모리 사용을 마칩니다. 해당 공유 메모리를 사용하는 월드 인스턴스가 없으면 자동으로 삭제됩니다. 작업이 완료되면 결과 코드와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-sendeventrequestresultcode-requestsendeventtoallworldinstancesandwait-eventtype--0010-96bd55fa"></a>
### `SendEventRequestResultCode RequestSendEventToAllWorldInstancesAndWait(EventType sendEvent)`
- 종류: `Methods`
- 배지: `Yield`
- 설명: 이벤트를 모든 월드 인스턴스에 전송합니다. 수신자는 WorldInstanceService에 핸들러를 등록해 이벤트를 수신할 수 있습니다. 수행하는 동안 스크립트 실행을 중단합니다. Entity, EntityRef, Component, ComponentRef를 Event에 담아 전송하면 유효하지 않은 값이 전달될 수 있으므로 주의해야 합니다.

<a id="member-void-requestsendeventtoallworldinstancesasync-eventtype-sendevent-func-sendevent-0011-c41f8fba"></a>
### `void RequestSendEventToAllWorldInstancesAsync(EventType sendEvent, func<SendEventRequestResultCode, EventType> callbackFunction)`
- 종류: `Methods`
- 배지: 없음
- 설명: 이벤트를 모든 월드 인스턴스에 전송합니다. 수신자는 WorldInstanceService에 핸들러를 등록해 이벤트를 수신할 수 있습니다. 작업이 완료되면 결과 코드, 이벤트 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다. Entity, EntityRef, Component, ComponentRef를 Event에 담아 전송하면 유효하지 않은 값이 전달될 수 있으므로 주의해야 합니다.

<a id="member-sendeventrequestresultcode-requestsendeventtoworldinstanceandwait-eventtype-send-0012-97d9bbe2"></a>
### `SendEventRequestResultCode RequestSendEventToWorldInstanceAndWait(EventType sendEvent, string targetWorldInstanceId)`
- 종류: `Methods`
- 배지: `Yield`
- 설명: 이벤트를 특정 월드 인스턴스에 전송합니다. 수신자는 WorldInstanceService에 핸들러를 등록해 이벤트를 수신할 수 있습니다. 수행하는 동안 스크립트 실행을 중단합니다. Entity, EntityRef, Component, ComponentRef를 Event에 담아 전송하면 유효하지 않은 값이 전달될 수 있으므로 주의해야 합니다.

<a id="member-void-requestsendeventtoworldinstanceasync-eventtype-sendevent-string-targetworld-0013-783ebe0e"></a>
### `void RequestSendEventToWorldInstanceAsync(EventType sendEvent, string targetWorldInstanceId, func<SendEventRequestResultCode, EventType> callbackFunction)`
- 종류: `Methods`
- 배지: 없음
- 설명: 이벤트를 특정 월드 인스턴스에 전송합니다. 수신자는 WorldInstanceService에 핸들러를 등록해 이벤트를 수신할 수 있습니다. 작업이 완료되면 결과 코드, 이벤트 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다. Entity, EntityRef, Component, ComponentRef를 Event에 담아 전송하면 유효하지 않은 값이 전달될 수 있으므로 주의해야 합니다.

<a id="member-eventhandlerbase-connectevent-string-key-iscriptfunction-eventhandler-0014-296e59cf"></a>
### `EventHandlerBase ConnectEvent(string key, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-eventhandlerbase-connectevent-type-eventtype-iscriptfunction-eventhandler-0015-ac25a2d8"></a>
### `EventHandlerBase ConnectEvent(Type eventType, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-boolean-disconnectevent-string-key-eventhandlerbase-eventhandler-0016-cfe55f87"></a>
### `boolean DisconnectEvent(string key, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다.

<a id="member-boolean-disconnectevent-type-eventtype-eventhandlerbase-eventhandler-0017-288624ca"></a>
### `boolean DisconnectEvent(Type eventType, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다.

<a id="member-void-sendevent-eventtype-sendevent-0018-6c400833"></a>
### `void SendEvent(EventType sendEvent)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 발생시킵니다.

<a id="member-worldinstanceexcludedevent-0019-ab01d950"></a>
### `WorldInstanceExcludedEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 월드 서버가 은퇴 상태가 되면 해당 월드 서버에 속한 월드 인스턴스에서 발생하는 이벤트입니다.

<!-- OFFICIAL_CONTENT_START postId=1034 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

월드 인스턴스 관련 기능을 제공합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">WorldInstanceId</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 월드 인스턴스의 Id입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p1005--sharedmemoryresultcode.md>SharedMemoryResultCode</a></span></span> <span style="font-weight:bold">DeleteSharedMemoryAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">공유 메모리를 삭제합니다. 해당 공유 메모리를 사용 중인 월드 인스턴스가 있더라도 삭제됩니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">DeleteSharedMemoryAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;SharedMemoryResultCode&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">공유 메모리를 삭제합니다. 해당 공유 메모리를 사용 중인 월드 인스턴스가 있더라도 삭제됩니다. 작업이 완료되면 결과 코드와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p1306--division.md>Division</a></span></span> <span style="font-weight:bold">GetDivision</span>() <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">월드 인스턴스가 실행되고 있는 서버가 어느 지역의 서버인지 확인합니다. 메이커에서는 항상 Division.Unknown을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p1005--sharedmemoryresultcode.md>SharedMemoryResultCode</a></span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1030--worldinstancesharedmemory.md>WorldInstanceSharedMemory</a></span></span> <span style="font-weight:bold">GetSharedMemory</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">월드 인스턴스끼리 공유하는 공유 메모리 객체를 반환합니다. 같은 이름의 공유 메모리가 이미 존재할 경우 기존 것을 얻어오고, 없을 경우 새로 생성합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1129--worldinstanceinfopages.md>WorldInstanceInfoPages</a></span></span> <span style="font-weight:bold">GetWorldInstanceInfoPagesAndWait</span>() <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a19800834ee54126-ReleaseOnly.svg" alt="ReleaseOnly" title="출시된 월드에서만 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 월드의 WorldInstanceInfo를 페이지 단위로 조회합니다. 조회 결과는 반환된 객체로 확인할 수 있습니다. 수행하는 동안 스크립트 수행을 중단합니다. 출시 환경에서만 동작하는 함수입니다. 메이커에서 실행하면 false와 nil을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">GetWorldInstanceInfoPagesAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad">func&lt;boolean, WorldInstanceInfoPages&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a19800834ee54126-ReleaseOnly.svg" alt="ReleaseOnly" title="출시된 월드에서만 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 월드의 WorldInstanceInfo를 페이지 단위로 조회합니다. 조회 결과는 반환된 객체로 확인할 수 있습니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 성공 여부, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다. 출시 환경에서만 동작하는 함수입니다. 메이커에서 실행하면 false와 nil이 전달됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p1005--sharedmemoryresultcode.md>SharedMemoryResultCode</a></span></span> <span style="font-weight:bold">ReleaseSharedMemoryAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">공유 메모리 사용을 마칩니다. 해당 공유 메모리를 사용하는 월드 인스턴스가 없으면 자동으로 삭제됩니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">ReleaseSharedMemoryAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;SharedMemoryResultCode&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">공유 메모리 사용을 마칩니다. 해당 공유 메모리를 사용하는 월드 인스턴스가 없으면 자동으로 삭제됩니다. 작업이 완료되면 결과 코드와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p1004--sendeventrequestresultcode.md>SendEventRequestResultCode</a></span></span> <span style="font-weight:bold">RequestSendEventToAllWorldInstancesAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>) <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 모든 월드 인스턴스에 전송합니다. 수신자는 WorldInstanceService에 핸들러를 등록해 이벤트를 수신할 수 있습니다. 수행하는 동안 스크립트 실행을 중단합니다. Entity, EntityRef, Component, ComponentRef를 Event에 담아 전송하면 유효하지 않은 값이 전달될 수 있으므로 주의해야 합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">RequestSendEventToAllWorldInstancesAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;SendEventRequestResultCode, EventType&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 모든 월드 인스턴스에 전송합니다. 수신자는 WorldInstanceService에 핸들러를 등록해 이벤트를 수신할 수 있습니다. 작업이 완료되면 결과 코드, 이벤트 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다. Entity, EntityRef, Component, ComponentRef를 Event에 담아 전송하면 유효하지 않은 값이 전달될 수 있으므로 주의해야 합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p1004--sendeventrequestresultcode.md>SendEventRequestResultCode</a></span></span> <span style="font-weight:bold">RequestSendEventToWorldInstanceAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">targetWorldInstanceId</span>) <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 특정 월드 인스턴스에 전송합니다. 수신자는 WorldInstanceService에 핸들러를 등록해 이벤트를 수신할 수 있습니다. 수행하는 동안 스크립트 실행을 중단합니다. Entity, EntityRef, Component, ComponentRef를 Event에 담아 전송하면 유효하지 않은 값이 전달될 수 있으므로 주의해야 합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">RequestSendEventToWorldInstanceAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">targetWorldInstanceId</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;SendEventRequestResultCode, EventType&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 특정 월드 인스턴스에 전송합니다. 수신자는 WorldInstanceService에 핸들러를 등록해 이벤트를 수신할 수 있습니다. 작업이 완료되면 결과 코드, 이벤트 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다. Entity, EntityRef, Component, ComponentRef를 Event에 담아 전송하면 유효하지 않은 값이 전달될 수 있으므로 주의해야 합니다. </td> </tr> </tbody> </table>

##### inherited from Service:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>

# Events
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p1009--worldinstanceexcludedevent.md>WorldInstanceExcludedEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">월드 서버가 은퇴 상태가 되면 해당 월드 서버에 속한 월드 인스턴스에서 발생하는 이벤트입니다. </td> </tr> </tbody> </table>

# Examples

#### ETag
ETag를 사용하는 예제입니다.

```lua
local code, mem = _WorldInstanceService:GetSharedMemory("memname")
  
-- current.Info.ETag에는 최신 ETag가 담겨 있습니다.
local current = mem:GetVariableAndWait("varname")
  
-- keyInfo에 최신 ETag를 담아 보내야 공유 변수가 수정됩니다. 다른 값을 담으면 수정되지 않습니다. 단, 빈 문자열이나 nil을 담으면 무조건 공유 변수가 수정됩니다.
local keyInfo = SharedVariableKeyInfo(current.Info.Name, current.Info.ETag)
 
-- 성공 시, updated.Info.ETag에는 새롭게 발급받은 최신 ETag가 담겨 있습니다.
local updated = mem:UpdateVariableAndWait(keyInfo, "new value")
 
-- ETag 불일치로 인한 실패 시, SharedMemoryResultCode.PreconditionFailed 오류 코드가 반환됩니다.
if updated.Code == SharedMemoryResultCode.PreconditionFailed then
	error ("ETag Mismatch.")
end
```

#### RequestSendEvent
RequestSendEvent를 활용해 유저가 입장했을 때 모든 월드 인스턴스에 로그를 출력하는 예제입니다.

```lua
Event Handler:
[service: UserService] 
HandleUserEnterEvent (UserEnterEvent event)
{ 
	--------------- Native Event Sender Info ----------------
	-- Sender: UserService
	-- Space: Server
	---------------------------------------------------------
	 
	-- Parameters
	local UserId = event.UserId
	---------------------------------------------------------
	 
	local worldInstanceId = _WorldInstanceService.WorldInstanceId
	local user = _UserService:GetUserEntityByUserId(UserId)
	local nickname = user.PlayerComponent.Nickname
	      
	local evt = MyUserEnterEvent()
	evt.WorldInstanceId = worldInstanceId
	evt.Nickname = nickname
	_WorldInstanceService:RequestSendEventToAllWorldInstancesAndWait(evt)
}
 
[service: WorldInstanceService]
HandleMyUserEnterEvent (MyUserEnterEvent event)
{
	 -- Parameters
	local WorldInstanceId = event.WorldInstanceId
	local Nickname = event.Nickname
	---------------------------------------------------------
	 
	local currWorldInstId = _WorldInstanceService.WorldInstanceId
	 
	if currWorldInstId == WorldInstanceId then
		log ("User '" .. Nickname .. "' has entered this world instance.")
	else
		log ("User '" .. Nickname .. "' has entered another world instance.")
	end
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=../components/p462--playercomponent.md>PlayerComponent</a></span>
* <span style="color:#3167ad"><a href=../enums/p1306--division.md>Division</a></span>
* <span style="color:#3167ad"><a href=../enums/p1005--sharedmemoryresultcode.md>SharedMemoryResultCode</a></span>
* <span style="color:#3167ad"><a href=../events/p438--userenterevent.md>UserEnterEvent</a></span>
* <span style="color:#3167ad"><a href=../misc/p1027--sharedvariableinfo.md>SharedVariableInfo</a></span>
* <span style="color:#3167ad"><a href=../misc/p1028--sharedvariablekeyinfo.md>SharedVariableKeyInfo</a></span>
* <span style="color:#3167ad"><a href=p311--userservice.md>UserService</a></span>
* [월드 인스턴스 통신](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p999.md)
* [인스턴스 맵 만들기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p540.md)
* [특정 월드 인스턴스로 워프하기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p1122.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1034 -->
