---
id: 309
category: "Services"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/DataStorageService"
content_sha256: 8be5980938b546fee0eaac23719c8356613105deb0e83639a3680b47bf9832c6
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 33
html_tables: 33
type_badges: []
full_official_content: true
---

# DataStorageService

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `DataStorageService`
- 분류: `Services / DataStorageService`
- 페이지 ID: `309`
- 멤버 행: `33`
- 원문 HTML 표: `33`
- 상속 출처: `Service`
- 섹션별 멤버: `Methods` 33
- 배지: `ServerOnly` 28, `Yield` 11, `Deprecated` 5

## 소스

[원본 API JSON](../../_source/api/p309.json) · [원본 content](../../_source/pages/p309.md) · [원본 info](../../_source/info/p309.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/DataStorageService)

## 멤버 빠른 찾기

<a id="member-int32-deletecreatordatastorageandwait-0001-66f3e0b1"></a>
### `int32 DeleteCreatorDataStorageAndWait()`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: CreatorDataStorage를 삭제하고, 에러 코드를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-int32-deletecreatordatastorageandwait-string-name-0002-72324843"></a>
### `int32 DeleteCreatorDataStorageAndWait(string name)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 특정 이름의 CreatorDataStorage를 삭제하고, 에러 코드를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-deletecreatordatastorageasync-func-int32-callbackfunction-0003-9964bdac"></a>
### `void DeleteCreatorDataStorageAsync(func<int32> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: CreatorDataStorage를 삭제합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-void-deletecreatordatastorageasync-string-name-func-int32-string-callbackfunctio-0004-b423d885"></a>
### `void DeleteCreatorDataStorageAsync(string name, func<int32, string> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 특정 이름의 CreatorDataStorage를 삭제합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, CreatorDataStorage의 이름과 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-int32-deleteglobaldatastorageandwait-string-name-0005-693455bb"></a>
### `int32 DeleteGlobalDataStorageAndWait(string name)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 특정 이름의 GlobalDataStorage를 삭제하고, 에러 코드를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-deleteglobaldatastorageasync-string-name-func-int32-string-callbackfunction-0006-8e0dcc8b"></a>
### `void DeleteGlobalDataStorageAsync(string name, func<int32, string> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 특정 이름의 GlobalDataStorage를 삭제합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, GlobalDataStorage의 이름과 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-int32-deletesortabledatastorageandwait-string-name-0007-84374ebf"></a>
### `int32 DeleteSortableDataStorageAndWait(string name)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 특정 이름의 SortableDataStorage를 삭제하고, 에러 코드를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-deletesortabledatastorageasync-string-name-func-int32-string-callbackfuncti-0008-b4db98fa"></a>
### `void DeleteSortableDataStorageAsync(string name, func<int32, string> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 특정 이름의 SortableDataStorage를 삭제합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, SortableDataStorage의 이름과 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-int32-deleteuserdatastorageandwait-string-userid-0009-d85f0f58"></a>
### `int32 DeleteUserDataStorageAndWait(string userId)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: userId에 해당하는 UserDataStorage를 삭제하고, 에러 코드를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-deleteuserdatastorageasync-string-userid-func-int32-string-callbackfunction-0010-dcb97988"></a>
### `void DeleteUserDataStorageAsync(string userId, func<int32, string> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: userId에 해당하는 UserDataStorage를 삭제합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, userId와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-string-getandwait-string-storagename-string-key-0011-c49e5f2f"></a>
### `string GetAndWait(string storageName, string key)`
- 종류: `Methods`
- 배지: `Deprecated`, `ServerOnly`, `Yield`
- 설명: 더는 사용하지 않는 함수입니다. 각 DataStorage의 GetAndWait() 함수를 사용하세요.

<a id="member-void-getasync-string-storagename-string-key-func-int32-string-string-callbackfun-0012-37499d1d"></a>
### `void GetAsync(string storageName, string key, func<int32, string, string> callbackFunction)`
- 종류: `Methods`
- 배지: `Deprecated`, `ServerOnly`
- 설명: 더는 사용하지 않는 함수입니다. 각 DataStorage의 GetAsync() 함수를 사용하세요.

<a id="member-creatordatastorage-getcreatordatastorage-0013-d0b531eb"></a>
### `CreatorDataStorage GetCreatorDataStorage()`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: CreatorDataStorage를 얻어옵니다.

<a id="member-creatordatastorage-getcreatordatastorage-string-name-0014-44d0daa4"></a>
### `CreatorDataStorage GetCreatorDataStorage(string name)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 특정 이름의 CreatorDataStorage를 얻어옵니다.

<a id="member-int32-creatordatastoragepages-getcreatordatastoragepagesandwait-0015-6f34e085"></a>
### `int32, CreatorDataStoragePages GetCreatorDataStoragePagesAndWait()`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: CreatorDataStorage를 페이지 단위로 조회합니다. 작업이 완료되면 에러 코드와 조회용 객체를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-getcreatordatastoragepagesasync-func-int32-creatordatastoragepages-callback-0016-ed68759b"></a>
### `void GetCreatorDataStoragePagesAsync(func<int32, CreatorDataStoragePages> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: CreatorDataStorage를 페이지 단위로 조회합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-datastorage-getdatastorage-string-name-0017-79c13be8"></a>
### `DataStorage GetDataStorage(string name)`
- 종류: `Methods`
- 배지: `Deprecated`, `ServerOnly`
- 설명: 더는 사용하지 않는 함수입니다. 용도에 맞게 GetGlobalDataStorage(string), GetUserDataStorage(string), GetCreatorDataStorage(), GetSortableDataStorage(string) 함수 중 하나를 사용하세요.

<a id="member-globaldatastorage-getglobaldatastorage-string-name-0018-5055f42b"></a>
### `GlobalDataStorage GetGlobalDataStorage(string name)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 특정 이름의 GlobalDataStorage를 얻어옵니다.

<a id="member-int32-globaldatastoragepages-getglobaldatastoragepagesandwait-0019-8e547c12"></a>
### `int32, GlobalDataStoragePages GetGlobalDataStoragePagesAndWait()`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: GlobalDataStorage를 페이지 단위로 조회합니다. 작업이 완료되면 에러 코드와 조회용 객체를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-getglobaldatastoragepagesasync-func-int32-globaldatastoragepages-callbackfu-0020-e09ac814"></a>
### `void GetGlobalDataStoragePagesAsync(func<int32, GlobalDataStoragePages> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: GlobalDataStorage를 페이지 단위로 조회합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-sortabledatastorage-getsortabledatastorage-string-name-0021-0eaff00e"></a>
### `SortableDataStorage GetSortableDataStorage(string name)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 특정 이름의 SortableDataStorage를 얻어옵니다.

<a id="member-int32-sortabledatastoragepages-getsortabledatastoragepagesandwait-0022-36f4f45b"></a>
### `int32, SortableDataStoragePages GetSortableDataStoragePagesAndWait()`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: SortableDataStorage를 페이지 단위로 조회합니다. 작업이 완료되면 에러 코드와 조회용 객체를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-getsortabledatastoragepagesasync-func-int32-sortabledatastoragepages-callba-0023-09a0e2c9"></a>
### `void GetSortableDataStoragePagesAsync(func<int32, SortableDataStoragePages> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: SortableDataStorage를 페이지 단위로 조회합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-userdatastorage-getuserdatastorage-string-userid-0024-789f5bce"></a>
### `UserDataStorage GetUserDataStorage(string userId)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 특정 유저용 UserDataStorage를 얻어옵니다.

<a id="member-int32-userdatastoragepages-getuserdatastoragepagesandwait-0025-37e06971"></a>
### `int32, UserDataStoragePages GetUserDataStoragePagesAndWait()`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: UserDataStorage를 페이지 단위로 조회합니다. 작업이 완료되면 에러 코드와 조회용 객체를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-getuserdatastoragepagesasync-func-int32-userdatastoragepages-callbackfuncti-0026-402653d7"></a>
### `void GetUserDataStoragePagesAsync(func<int32, UserDataStoragePages> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: UserDataStorage를 페이지 단위로 조회합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-boolean-setandwait-string-storagename-string-key-string-value-0027-b5cf6939"></a>
### `boolean SetAndWait(string storageName, string key, string value)`
- 종류: `Methods`
- 배지: `Deprecated`, `ServerOnly`, `Yield`
- 설명: 더는 사용하지 않는 함수입니다. 용도에 맞는 DataStorage의 SetAndWait() 함수를 사용하세요.

<a id="member-void-setasync-string-storagename-string-key-string-value-func-int32-string-callb-0028-27d87996"></a>
### `void SetAsync(string storageName, string key, string value, func<int32, string> callbackFunction)`
- 종류: `Methods`
- 배지: `Deprecated`, `ServerOnly`
- 설명: 더는 사용하지 않는 함수입니다. 용도에 맞는 DataStorage의 SetAsync() 함수를 사용하세요.

<a id="member-eventhandlerbase-connectevent-string-key-iscriptfunction-eventhandler-0029-296e59cf"></a>
### `EventHandlerBase ConnectEvent(string key, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-eventhandlerbase-connectevent-type-eventtype-iscriptfunction-eventhandler-0030-ac25a2d8"></a>
### `EventHandlerBase ConnectEvent(Type eventType, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-boolean-disconnectevent-string-key-eventhandlerbase-eventhandler-0031-cfe55f87"></a>
### `boolean DisconnectEvent(string key, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다.

<a id="member-boolean-disconnectevent-type-eventtype-eventhandlerbase-eventhandler-0032-288624ca"></a>
### `boolean DisconnectEvent(Type eventType, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다.

<a id="member-void-sendevent-eventtype-sendevent-0033-6c400833"></a>
### `void SendEvent(EventType sendEvent)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 발생시킵니다.

<!-- OFFICIAL_CONTENT_START postId=309 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

다양한 DataStorage 접근 기능을 제공합니다.
# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">DeleteCreatorDataStorageAndWait</span>() <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">CreatorDataStorage를 삭제하고, 에러 코드를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">DeleteCreatorDataStorageAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">특정 이름의 CreatorDataStorage를 삭제하고, 에러 코드를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">DeleteCreatorDataStorageAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">CreatorDataStorage를 삭제합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">DeleteCreatorDataStorageAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, string&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">특정 이름의 CreatorDataStorage를 삭제합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, CreatorDataStorage의 이름과 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">DeleteGlobalDataStorageAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">특정 이름의 GlobalDataStorage를 삭제하고, 에러 코드를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">DeleteGlobalDataStorageAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, string&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">특정 이름의 GlobalDataStorage를 삭제합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, GlobalDataStorage의 이름과 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">DeleteSortableDataStorageAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">특정 이름의 SortableDataStorage를 삭제하고, 에러 코드를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">DeleteSortableDataStorageAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, string&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">특정 이름의 SortableDataStorage를 삭제합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, SortableDataStorage의 이름과 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">DeleteUserDataStorageAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">userId</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">userId에 해당하는 UserDataStorage를 삭제하고, 에러 코드를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">DeleteUserDataStorageAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">userId</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, string&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">userId에 해당하는 UserDataStorage를 삭제합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, userId와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">GetAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">storageName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. 각 DataStorage의 GetAndWait() 함수를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">GetAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">storageName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, string, string&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. 각 DataStorage의 GetAsync() 함수를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p701--creatordatastorage.md>CreatorDataStorage</a></span></span> <span style="font-weight:bold">GetCreatorDataStorage</span>() <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">CreatorDataStorage를 얻어옵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p701--creatordatastorage.md>CreatorDataStorage</a></span></span> <span style="font-weight:bold">GetCreatorDataStorage</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">특정 이름의 CreatorDataStorage를 얻어옵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1371--creatordatastoragepages.md>CreatorDataStoragePages</a></span></span> <span style="font-weight:bold">GetCreatorDataStoragePagesAndWait</span>() <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">CreatorDataStorage를 페이지 단위로 조회합니다. 작업이 완료되면 에러 코드와 조회용 객체를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">GetCreatorDataStoragePagesAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, CreatorDataStoragePages&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">CreatorDataStorage를 페이지 단위로 조회합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p632--datastorage.md>DataStorage</a></span></span> <span style="font-weight:bold">GetDataStorage</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. 용도에 맞게 GetGlobalDataStorage(string), GetUserDataStorage(string), GetCreatorDataStorage(), GetSortableDataStorage(string) 함수 중 하나를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p708--globaldatastorage.md>GlobalDataStorage</a></span></span> <span style="font-weight:bold">GetGlobalDataStorage</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">특정 이름의 GlobalDataStorage를 얻어옵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p709--globaldatastoragepages.md>GlobalDataStoragePages</a></span></span> <span style="font-weight:bold">GetGlobalDataStoragePagesAndWait</span>() <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">GlobalDataStorage를 페이지 단위로 조회합니다. 작업이 완료되면 에러 코드와 조회용 객체를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">GetGlobalDataStoragePagesAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, GlobalDataStoragePages&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">GlobalDataStorage를 페이지 단위로 조회합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p710--sortabledatastorage.md>SortableDataStorage</a></span></span> <span style="font-weight:bold">GetSortableDataStorage</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">특정 이름의 SortableDataStorage를 얻어옵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p713--sortabledatastoragepages.md>SortableDataStoragePages</a></span></span> <span style="font-weight:bold">GetSortableDataStoragePagesAndWait</span>() <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">SortableDataStorage를 페이지 단위로 조회합니다. 작업이 완료되면 에러 코드와 조회용 객체를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">GetSortableDataStoragePagesAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, SortableDataStoragePages&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">SortableDataStorage를 페이지 단위로 조회합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p716--userdatastorage.md>UserDataStorage</a></span></span> <span style="font-weight:bold">GetUserDataStorage</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">userId</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">특정 유저용 UserDataStorage를 얻어옵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p717--userdatastoragepages.md>UserDataStoragePages</a></span></span> <span style="font-weight:bold">GetUserDataStoragePagesAndWait</span>() <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">UserDataStorage를 페이지 단위로 조회합니다. 작업이 완료되면 에러 코드와 조회용 객체를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">GetUserDataStoragePagesAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, UserDataStoragePages&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">UserDataStorage를 페이지 단위로 조회합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">SetAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">storageName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. 용도에 맞는 DataStorage의 SetAndWait() 함수를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">storageName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">value</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, string&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. 용도에 맞는 DataStorage의 SetAsync() 함수를 사용하세요. </td> </tr> </tbody> </table>

##### inherited from Service:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>

# Examples
#### GetGlobalDataStorage
DataStorageService를 활용해서 GlobalDataStorage를 가져오는 예제입니다.

```lua
local sampleStorage = _DataStorageService:GetGlobalDataStorage("sampleStorage")
```

#### GetGlobalDataStoragePagesAsync
DataStorageService를 활용해서 모든 GlobalDataStorage를 제거하는 예제입니다.

```lua
_DataStorageService:GetGlobalDataStoragePagesAsync(function(errorCode, pages)
if errorCode ~= 0 then
	return
end
     
while true do
	local dataStorages = pages:GetCurrentPageDatas()

	for i, dataStorage in ipairs(dataStorages) do
		_DataStorageService:DeleteGlobalDataStorageAndWait(dataStorage.Name)
	end
	         
	if pages.IsLastPage == true then
		break
	end
	         
	pages:MoveToNextPageAndWait()
	end
end)
```

# SeeAlso
* <span style="color:#3167ad"><a href=../misc/p702--datastorageitem.md>DataStorageItem</a></span>
* <span style="color:#3167ad"><a href=../misc/p703--datastorageitempages.md>DataStorageItemPages</a></span>
* <span style="color:#3167ad"><a href=../misc/p704--datastoragekeyinfo.md>DataStorageKeyInfo</a></span>
* <span style="color:#3167ad"><a href=../misc/p706--datastorageversionpages.md>DataStorageVersionPages</a></span>
* <span style="color:#3167ad"><a href=../misc/p695--datetime.md>DateTime</a></span>
* <span style="color:#3167ad"><a href=../misc/p708--globaldatastorage.md>GlobalDataStorage</a></span>
* <span style="color:#3167ad"><a href=../misc/p709--globaldatastoragepages.md>GlobalDataStoragePages</a></span>
* <span style="color:#3167ad"><a href=../misc/p710--sortabledatastorage.md>SortableDataStorage</a></span>
* <span style="color:#3167ad"><a href=../misc/p711--sortabledatastorageitem.md>SortableDataStorageItem</a></span>
* <span style="color:#3167ad"><a href=../misc/p712--sortabledatastorageitempages.md>SortableDataStorageItemPages</a></span>
* <span style="color:#3167ad"><a href=../misc/p713--sortabledatastoragepages.md>SortableDataStoragePages</a></span>
* <span style="color:#3167ad"><a href=../misc/p716--userdatastorage.md>UserDataStorage</a></span>
* <span style="color:#3167ad"><a href=../misc/p717--userdatastoragepages.md>UserDataStoragePages</a></span>
* [Data DB 저장 및 불러오기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p68.md)
* [DataStorage 활용하기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p692.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=309 -->
