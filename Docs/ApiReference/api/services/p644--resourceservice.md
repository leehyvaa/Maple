---
id: 644
category: "Services"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/ResourceService"
content_sha256: 76d6172f1a56179c72640aefef6c5a754e793fb42eb791ceafd331029664461c
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 16
html_tables: 16
type_badges: []
full_official_content: true
---

# ResourceService

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `ResourceService`
- 분류: `Services / ResourceService`
- 페이지 ID: `644`
- 멤버 행: `16`
- 원문 HTML 표: `16`
- 상속 출처: `Service`
- 섹션별 멤버: `Methods` 15, `Events` 1
- 배지: `Yield` 3, `ClientOnly` 1, `ServerOnly` 1

## 소스

[원본 API JSON](../../_source/api/p644.json) · [원본 content](../../_source/pages/p644.md) · [원본 info](../../_source/info/p644.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/ResourceService)

## 멤버 빠른 찾기

<a id="member-void-clearcaches-0001-298fc71c"></a>
### `void ClearCaches()`
- 종류: `Methods`
- 배지: 없음
- 설명: 불러온 모든 리소스를 캐시에서 제거합니다. 리소스를 메모리에서 해제하려면 ClearCaches() 함수로 캐시를 먼저 제거한 후 UnloadUnusedResources() 함수를 사용합니다.

<a id="member-resourcetype-gettypeandwait-string-ruid-0002-1c9e4bd1"></a>
### `ResourceType GetTypeAndWait(string RUID)`
- 종류: `Methods`
- 배지: `Yield`
- 설명: RUID의 리소스 타입을 반환합니다.

<a id="member-animationclip-loadanimationclipandwait-string-ruid-0003-97af0db2"></a>
### `AnimationClip LoadAnimationClipAndWait(string RUID)`
- 종류: `Methods`
- 배지: `Yield`
- 설명: 애니메이션 클립 리소스를 불러옵니다. 불러온 리소스는 캐싱되어 메모리에서 해제되지 않고, 필요 시 재사용됩니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-sprite-loadspriteandwait-string-ruid-0004-85ce4fca"></a>
### `Sprite LoadSpriteAndWait(string RUID)`
- 종류: `Methods`
- 배지: `Yield`
- 설명: 스프라이트 리소스를 불러옵니다. 불러온 리소스는 캐싱되어 메모리에서 해제되지 않고, 필요 시 재사용됩니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-preloadasync-list-string-ruidlist-func-table-preloadresultstatus-completeca-0005-54bf967e"></a>
### `void PreloadAsync(List<string> ruidList, func<table<PreloadResultStatus>> completeCallback)`
- 종류: `Methods`
- 배지: 없음
- 설명: ruidList에 지정된 RUID들을 미리 불러옵니다. 불러온 리소스는 캐싱되어 메모리에서 해제되지 않고 필요 시 재사용됩니다. 비동기로 실행되며, 작업이 완료되면 completeCallback으로 전달된 함수가 호출되고 로드 결과를 ruidList에 지정한 리소스 RUID와 동일한 순서대로 반환합니다.

<a id="member-void-preloadtilesetasync-string-tilesetid-func-preloadresultstatus-completecallb-0006-3e066454"></a>
### `void PreloadTileSetAsync(string tileSetId, func<PreloadResultStatus> completeCallback)`
- 종류: `Methods`
- 배지: 없음
- 설명: 타일 셋에 속한 모든 Sprite 리소스들을 미리 로드합니다. tileSetId는 TileDataSet 엔트리의 Id입니다. 비동기로 실행되며, 작업이 완료되면 completeCallback으로 전달된 함수가 호출되고 로드 결과를 반환합니다.

<a id="member-void-removecaches-list-string-ruidlist-0007-9448f318"></a>
### `void RemoveCaches(List<string> ruidList)`
- 종류: `Methods`
- 배지: 없음
- 설명: 불러온 리소스를 캐시에서 제거합니다. ruidList는 제거할 리소스들의 RUID입니다. 리소스를 메모리에서 해제하려면 이 함수로 캐시를 먼저 제거한 후 UnloadUnusedResources 함수를 사용하세요.

<a id="member-void-requestspriteuploadasync-rawimage-rawimage-func-resourceuploaderror-string--0008-7ee5ac79"></a>
### `void RequestSpriteUploadAsync(RawImage rawImage, func<ResourceUploadError, string> callbackFunction)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: RawImage를 스프라이트로 변환해 서버에 업로드하고 RUID를 발급받습니다. callbackFunction의 첫 번째 매개 변수는 에러 코드, 두 번째는 발급된 RUID입니다.

<a id="member-void-setspriteuploadvalidationcallback-func-string-boolean-callbackfunction-0009-1b9d5810"></a>
### `void SetSpriteUploadValidationCallback(func<string> -> boolean callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 클라이언트에서 리소스 업로드를 요청했을 때 이를 허용할지 여부를 결정하는 함수를 등록합니다. 요청을 허가하려면 true를 반환하고, 아닌 경우 false를 반환합니다.

<a id="member-void-unloadunusedresources-float-pendingtimeseconds-0010-36a4a746"></a>
### `void UnloadUnusedResources(float pendingTimeSeconds)`
- 종류: `Methods`
- 배지: 없음
- 설명: 메모리에서 리소스를 해제합니다. 해제 대상인 리소스는 pendingTimeSeconds 동안 사용되지 않았으며, 캐시에서 제거된 모든 리소스입니다. 시간 단위는 초입니다.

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

<a id="member-resourceuploadevent-0016-76c204aa"></a>
### `ResourceUploadEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 월드 플레이 중 생성된 리소스 업로드에 성공했을 때 ResourceService에서 발생하는 이벤트입니다. 이 이벤트는 리소스가 업로드된 월드의 모든 서버에서 발생합니다.

<!-- OFFICIAL_CONTENT_START postId=644 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

리소스와 관련된 기능을 제공하는 서비스입니다.
# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">ClearCaches</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">불러온 모든 리소스를 캐시에서 제거합니다. 리소스를 메모리에서 해제하려면 ClearCaches() 함수로 캐시를 먼저 제거한 후 UnloadUnusedResources() 함수를 사용합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p888--resourcetype.md>ResourceType</a></span></span> <span style="font-weight:bold">GetTypeAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">RUID</span>) <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">RUID의 리소스 타입을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p669--animationclip.md>AnimationClip</a></span></span> <span style="font-weight:bold">LoadAnimationClipAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">RUID</span>) <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">애니메이션 클립 리소스를 불러옵니다. 불러온 리소스는 캐싱되어 메모리에서 해제되지 않고, 필요 시 재사용됩니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p466--sprite.md>Sprite</a></span></span> <span style="font-weight:bold">LoadSpriteAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">RUID</span>) <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스프라이트 리소스를 불러옵니다. 불러온 리소스는 캐싱되어 메모리에서 해제되지 않고, 필요 시 재사용됩니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">PreloadAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1012--list-1.md>List&lt;string&gt;</a></span></span> <span style="font-weight:normal">ruidList</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;table&lt;PreloadResultStatus&gt;&gt;</span></span> <span style="font-weight:normal">completeCallback</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">ruidList에 지정된 RUID들을 미리 불러옵니다. 불러온 리소스는 캐싱되어 메모리에서 해제되지 않고 필요 시 재사용됩니다. 비동기로 실행되며, 작업이 완료되면 completeCallback으로 전달된 함수가 호출되고 로드 결과를 ruidList에 지정한 리소스 RUID와 동일한 순서대로 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">PreloadTileSetAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">tileSetId</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;PreloadResultStatus&gt;</span></span> <span style="font-weight:normal">completeCallback</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타일 셋에 속한 모든 Sprite 리소스들을 미리 로드합니다. tileSetId는 TileDataSet 엔트리의 Id입니다. 비동기로 실행되며, 작업이 완료되면 completeCallback으로 전달된 함수가 호출되고 로드 결과를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">RemoveCaches</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1012--list-1.md>List&lt;string&gt;</a></span></span> <span style="font-weight:normal">ruidList</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">불러온 리소스를 캐시에서 제거합니다. ruidList는 제거할 리소스들의 RUID입니다. 리소스를 메모리에서 해제하려면 이 함수로 캐시를 먼저 제거한 후 UnloadUnusedResources 함수를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">RequestSpriteUploadAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1023--rawimage.md>RawImage</a></span></span> <span style="font-weight:normal">rawImage</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;ResourceUploadError, string&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">RawImage를 스프라이트로 변환해 서버에 업로드하고 RUID를 발급받습니다. callbackFunction의 첫 번째 매개 변수는 에러 코드, 두 번째는 발급된 RUID입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetSpriteUploadValidationCallback</span>(<span style="color:#3167ad"><span style="color:#3167ad">func&lt;string&gt; -&gt; boolean</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">클라이언트에서 리소스 업로드를 요청했을 때 이를 허용할지 여부를 결정하는 함수를 등록합니다. 요청을 허가하려면 true를 반환하고, 아닌 경우 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">UnloadUnusedResources</span>(<span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">pendingTimeSeconds</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">메모리에서 리소스를 해제합니다. 해제 대상인 리소스는 pendingTimeSeconds 동안 사용되지 않았으며, 캐시에서 제거된 모든 리소스입니다.  시간 단위는 초입니다. </td> </tr> </tbody> </table>

##### inherited from Service:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>

# Events
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p914--resourceuploadevent.md>ResourceUploadEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">월드 플레이 중 생성된 리소스 업로드에 성공했을 때 ResourceService에서 발생하는 이벤트입니다. 이 이벤트는 리소스가 업로드된 월드의 모든 서버에서 발생합니다. </td> </tr> </tbody> </table>

# Examples

#### PreloadAsync
`PreloadAsync()` 함수를 이용하여 리소스 목록을 로드하고, 리소스 로드 중에는 로딩 화면을 보여주는 예제입니다.
`ShowLoadingScreen()`,`HideLoadingScreen()` 함수 정의는 생략되었습니다.

```lua
Method:
[client only]
void ResourceLoadWithLoadingScreen()
{
	-- 유저에게 로딩 화면을 보여줍니다. 
	self:ShowLoadingScreen()
	  
	-- 로드할 리소스 목록입니다.
	local ruids = {
		"6d1a308b27164b02921d812b05c78cba",
		 "0516d7594a394561893e04de713cfb6a",
		 "ce55606c96d94c059227f2956a1ae786",
		 "b64e41d2e3774276aa7db7bdb74410b9",
		 "df9ce4abd6e24a619e72e6f592a28ce7"
	}
	  
	-- 리소스 목록 로드를 시작합니다. 로드가 완료되면 로딩 화면을 숨기는 콜백이 실행됩니다.
	_ResourceService:PreloadAsync(ruids, function()
	
	 -- 로딩 화면을 숨깁니다. 
	 	self:HideLoadingScreen()
	end)
}
```

#### SetSpriteUploadValidationCallback

`ResourceService`를 이용해 스크린샷을 스프라이트 리소스로 만들어 업로드하는 예제입니다.
유저가 스크린샷을 업로드 했을 때 업로드를 허용하는 함수를 먼저 만들어야 합니다. 업로드 허용 결정 함수는 월드가 생성될 때 등록되고 계속해서 유지되어야 하므로 Logic의 함수로 작성하는 것을 권장합니다. 한 업로드 허용 판단은 서버에서 진행되므로 함수 등록도 서버에서 수행되어야 합니다.
이 예제는 업로드 허가를 받은 유저인지 확인하고 허용 여부를 결정합니다.

```lua
[server only]
void OnBeginPlay()
{
	-- 스프라이트 업로드 허용 여부 결정 콜백을 등록합니다.
	_ResourceService:SetSpriteUploadValidationCallback(self.ValidateSpriteUpload)
}

[server only]
boolean ValidateSpriteUpload(string userId)
{
	if self:IsAuthorizedUser(userId) == false then
		-- 스프라이트 업로드를 막습니다.
		return false
	end
	  
	-- 스프라이트 업로드를 허용합니다.
	return true
}
```

클라이언트는 `ScreenshotService`를 이용해 스크린샷을 찍어 데이터화 하고, 이를 `ResourceService`를 통해 업로드해 스프라이트 리소스로 만듭니다.

```lua
[client only]
void CaptureScreenshotAndUpload()
{
	-- 스크린샷을 찍어 데이터화합니다.
	local screenshotError, pixelData = _ScreenshotService:CaptureFullScreenAsPixelDataAndWait()
	 
	-- 스크린샷을 찍는 과정에서 오류가 발생했는지 확인합니다.
		if screenshotError ~= ScreenshotError.Success then
		log_error("Failed to capture screenshot. error: " .. tostring(screenshotError))
		return
	end
	 
	-- 스크린샷 데이터를 업로드하여 스프라이트 리소스로 만듭니다.
	-- 업로드가 완료되면 콜백으로 지정한 OnScreenshotUploaded 함수가 호출됩니다.
	_ResourceService:RequestSpriteUploadAsync(pixelData, self.OnScreenshotUploaded)
}


[client only]
void OnScreenshotUploaded(any resourceUploadError,string ruid)
{
	-- 스크린샷 업로드 과정에서 오류가 발생했는지 확인합니다.
	if resourceUploadError ~= ResourceUploadError.Success then
	 	log_error("Failed to upload screenshot. error: " .. tostring(resourceUploadError))
		return
	end
	 
	-- 업로드에 성공했다면 스크린샷으로 만들어진 스프라이트 리소스의 RUID를 전달받습니다.
	-- 전달받은 RUID를 SpriteRendererComponent 에 지정하여 스프라이트를 확인합니다.
	self.Entity.SpriteRendererComponent.SpriteRUID = ruid
}
```

리소스 업로드에 성공했을 때 `ResourceService`에서 `ResourceUploadEvent`가 발생합니다.
`ResourceUploadEvent`를 이용하여 리소스 업로드 시 서버에서 할 일을 지정할 수 있습니다. `ResourceUploadEvent`는 리소스가 업로드된 월드의 모든 서버에서 발생한다는 점 주의 바랍니다.
이 예제에서는 업로드된 리소스의 RUID와 업로드한 유저의 ID를 기록, 이후 플레이에서도 사용할 수 있도록 합니다.
예제와 같은 상황에서는 `UserId`에 해당하는 유저가 이 서버에 접속해 있는지 확인해 여러 서버에서 중복으로 기록되지 않도록 해야 합니다.

```lua
Event Handler:
[server only] 
[service: ResourceService]
HandleResourceUploadEvent
{
	-- Parameters
	local RUID = event.RUID
	local UserId = event.UserId
	--------------------------------------------------------
	  
	-- 리소스 업로드에 성공했을 때 서버에서 발생하는 이벤트입니다.
	local userEntity = _UserService:GetUserEntityByUserId(UserId)
	 
	if _EntityService:IsValid(userEntity) then
		self:RecordUploadedResource(RUID, UserId)
	end
}
```

#### GetTypeAndWait
리소스 타입을 확인하는 예제입니다.
```lua
Method:
void OnBeginPlay()
{
	-- sprite
	local type = _ResourceService:GetTypeAndWait('f55cd1b715c14593a97caff8b147d544')
	log(type)
	 
	-- animationclip
	local type2 = _ResourceService:GetTypeAndWait('235ede11f6a24ecb85f6271833d06ba0')
	log(type2)
}

```

#### RemoveCaches
이전 리소스를 제거하고, 필요한 리소스를 불러오는 예제입니다.
```lua
Method:
[client only]
void UpgradeSkill(string id)
{
	-- 스킬의 제거 및 추가를 담당하는 함수들을 호출합니다.
	self:RemoveSkill(self.currentId)
	self.currentId = id
	self:AddSkill(self.currentId)
	     
	 
	local oldRuids = self.currentRuids
	-- 이전 스킬에서 사용하던 리소스들을 캐시에서 해제합니다.
	_ResourceService:RemoveCaches(oldRuids)
	 
	-- 캐싱 되지 않고 사용하지도 않는 리소스들을 메모리에서 해제합니다.
	_ResourceService:UnloadUnusedResources(0)
	 
	-- 로드 할 리소스 목록을 가지고 옵니다.
	local newRuids = self:GetRuids(id)
	   
	self.currentRuids = newRuids
	self.currentId = id
	 
	-- 리소스 목록 로드를 시작합니다. 로드가 완료되면 이후 동작을 담당하는 함수를 호출합니다.
	_ResourceService:PreloadAsync(newRuids, function()
		self:AfterLoadSkillResource()
	end)
}
 
[client only]
table GetRuids(string id)
{
	-- ruids 정보가 초기화되지 않은 경우 초기화합니다.
	if self.cachedRuidsById == nil then
		self:InitializeRuids()
	end

	local ruids = self.cachedRuidsById[id]
	return ruids
}
```

#### ClearCaches
로비 맵으로 이동할 때 캐싱된 모든 리소스를 캐시에서 비우는 예제입니다.
```lua
Method:
[client only]
void BeforeMoveLobbyMap()
{
	-- 캐싱된 모든 리소스를 캐시에서 해제합니다.
	_ResourceService:ClearCaches()
	     
	-- 맵 이동 시 UnloadUnusedResources()는 내부적으로 자동 호출됩니다.
	-- _ResourceService:UnloadUnusedResources(0)
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=../components/p385--spriterenderercomponent.md>SpriteRendererComponent</a></span>
* <span style="color:#3167ad"><a href=p309--datastorageservice.md>DataStorageService</a></span>
* <span style="color:#3167ad"><a href=p807--screenshotservice.md>ScreenshotService</a></span>
* [스크린샷과 동적 스프라이트](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p829.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=644 -->
