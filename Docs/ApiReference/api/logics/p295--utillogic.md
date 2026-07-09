---
id: 295
category: "Logics"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Logics/UtilLogic"
content_sha256: 5cf587b68ef25a766727e49c1e1b2a6f9f8c9c15ca159fb0fc39a3fcb197d81e
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 32
html_tables: 32
type_badges: []
full_official_content: true
---

# UtilLogic

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `UtilLogic`
- 분류: `Logics / UtilLogic`
- 페이지 ID: `295`
- 멤버 행: `32`
- 원문 HTML 표: `32`
- 상속 출처: `Logic`
- 섹션별 멤버: `Properties` 2, `Methods` 30
- 배지: `ClientOnly` 3, `Yield` 1, `Deprecated` 1

## 소스

[원본 API JSON](../../_source/api/p295.json) · [원본 content](../../_source/pages/p295.md) · [원본 info](../../_source/info/p295.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Logics/UtilLogic)

## 멤버 빠른 찾기

<a id="member-number-elapsedseconds-0001-59c37b86"></a>
### `number ElapsedSeconds`
- 종류: `Properties`
- 배지: 없음
- 설명: 현재 월드가 초기화된 이후 흐른 시간을 초 단위로 반환합니다. 서버는 월드가 생성된 시점 이후, 클라이언트는 접속한 시점 이후를 기준으로 시간이 흐른 값입니다.

<a id="member-number-serverelapsedseconds-0002-7e445fd2"></a>
### `number ServerElapsedSeconds`
- 종류: `Properties`
- 배지: 없음
- 설명: 서버에서 월드가 생성된 시점 이후 시간이 흐른 값입니다.

<a id="member-table-vector2-concavehull-table-vector2-points-float-concavity-float-samplingwei-0003-011da06f"></a>
### `table<Vector2> ConcaveHull(table<Vector2> points, float concavity, float samplingWeight)`
- 종류: `Methods`
- 배지: 없음
- 설명: points 전체를 감싸는 오목 다각형을 구한 뒤, 다각형을 구성하는 점들을 반환합니다. 반환되는 점들은 연결 순서에 따라 정렬되어 있습니다. concavity는 다각형의 오목한 정도를 나타내며, 0부터 1 사이의 값을 사용할 수 있습니다. samplingWeight는 값이 클수록 더 많은 점들이 선택되어 다각형이 만들어집니다. 0 이상의 값을 사용할 수 있으며, 일반적으로 1에서 1.2 사이의 값을 권장합니다.

<a id="member-boolean-contains-string-origin-string-targetstring-0004-05bef548"></a>
### `boolean Contains(string origin, string targetString)`
- 종류: `Methods`
- 배지: 없음
- 설명: origin 문장에 targetString이 포함되어 있는지 확인합니다.

<a id="member-table-vector2-convexhull-table-vector2-points-0005-084a29bf"></a>
### `table<Vector2> ConvexHull(table<Vector2> points)`
- 종류: `Methods`
- 배지: 없음
- 설명: points 전체를 감싸는 볼록 다각형을 구한 뒤, 다각형을 구성하는 점들을 반환합니다. 반환되는 점들은 연결 순서에 따라 정렬되어 있습니다.

<a id="member-datetime-getlocaltimefrom-datetime-datetime-0006-4eeb3f34"></a>
### `DateTime GetLocalTimeFrom(DateTime dateTime)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: dateTime을 바탕으로 LocalDateTime을 생성해 반환합니다.

<a id="member-table-table-vector2-getspriteedgepoints-sprite-sprite-0007-d9c8a56d"></a>
### `table<table<Vector2>> GetSpriteEdgePoints(Sprite sprite)`
- 종류: `Methods`
- 배지: `ClientOnly`, `Yield`
- 설명: 스프라이트의 테두리를 구한 뒤, 테두리를 구성하는 점들을 반환합니다. 반환되는 점들은 연결 순서에 따라 정렬되어 있습니다. 테두리는 한 개 또는 여러 개가 될 수 있습니다.

<a id="member-string-getutcnow-0008-8f521fdc"></a>
### `string GetUTCNow()`
- 종류: `Methods`
- 배지: `Deprecated`
- 설명: 더는 사용하지 않는 함수입니다. DateTime의 UtcNow 프로퍼티를 사용하세요.

<a id="member-string-insert-string-origin-int32-insertindex-string-otherstring-0009-bc9adf1a"></a>
### `string Insert(string origin, int32 insertIndex, string otherString)`
- 종류: `Methods`
- 배지: 없음
- 설명: origin 문장의 insertIndex 위치에 otherString을 추가합니다.

<a id="member-boolean-isniloremptystring-string-origin-0010-0f44a833"></a>
### `boolean IsNilorEmptyString(string origin)`
- 종류: `Methods`
- 배지: 없음
- 설명: origin 문자열이 nil이거나 빈 문자열인지를 판단합니다.

<a id="member-string-newguid-0011-a82439dc"></a>
### `string NewGuid()`
- 종류: `Methods`
- 배지: 없음
- 설명: 새로운 GUID를 생성해 반환합니다. GUID는 하이픈이 없는 32자리 16진수 문자열로 생성됩니다.

<a id="member-number-randomdouble-0012-a78840df"></a>
### `number RandomDouble()`
- 종류: `Methods`
- 배지: 없음
- 설명: 0.0부터 1.0 전까지의 임의의 실수를 반환합니다. 1.0은 포함되지 않습니다.

<a id="member-int32-randominteger-0013-adc662f7"></a>
### `int32 RandomInteger()`
- 종류: `Methods`
- 배지: 없음
- 설명: 음수가 아닌 임의의 정수를 반환합니다. 2147483647 전까지의 정수를 사용합니다.

<a id="member-int32-randomintegerrange-int32-min-int32-max-0014-ef7ac3c1"></a>
### `int32 RandomIntegerRange(int32 min, int32 max)`
- 종류: `Methods`
- 배지: 없음
- 설명: 범위 내의 임의의 정수를 반환합니다. min 값과 max 값이 범위에 포함됩니다.

<a id="member-string-remove-string-origin-string-targetstring-0015-b62f47a5"></a>
### `string Remove(string origin, string targetString)`
- 종류: `Methods`
- 배지: 없음
- 설명: origin 문장에서 targetString을 찾아서 가장 먼저 발견한 대상을 삭제합니다.

<a id="member-string-replace-string-origin-string-targetstring-string-newstring-0016-12eb8fc9"></a>
### `string Replace(string origin, string targetString, string newString)`
- 종류: `Methods`
- 배지: 없음
- 설명: origin 문장에서 targetString을 찾아서 newString으로 교체합니다.

<a id="member-void-setclienttimescale-float-timescale-0017-4807e018"></a>
### `void SetClientTimeScale(float timeScale)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 클라이언트의 게임 시간이 흘러가는 속도를 조절합니다.기본값은 1입니다. 0 이상, 100이하의 값을 설정할 수 있습니다. 룸을 이동할 경우 기본값으로 초기화됩니다.timeScale은 OnUpdate()를 통해 전달되는 deltaTime 값을 변경합니다. 클라이언트의 실제 실행 속도를 변경하거나, 영향을 주지 않습니다. 예를 들어, timeSclae의 값이 2라면 게임 시간이 두 배 빠르게 흐르고, 값이 0.5라면 두 배 느리게 흐릅니다. 만약 값이 0이면 월드 시간이 멈춥니다.

<a id="member-table-string-split-string-origin-string-separator-boolean-useseparatorasone-true-0018-824404a4"></a>
### `table<string> Split(string origin, string separator = "", boolean useSeparatorAsOne = true)`
- 종류: `Methods`
- 배지: 없음
- 설명: origin 문장을 separator를 기준으로 분할합니다.

<a id="member-table-stringtotable-string-str-0019-474ad893"></a>
### `table StringToTable(string str)`
- 종류: `Methods`
- 배지: 없음
- 설명: string을 Table 형식으로 변환합니다.

<a id="member-void-stringtotable-table-table-string-str-0020-bd604a80"></a>
### `void StringToTable(table table, string str)`
- 종류: `Methods`
- 배지: 없음
- 설명: string을 Table 형식으로 변환합니다.

<a id="member-string-substring-string-origin-int32-startindex-int32-length-0-0021-3fee3a56"></a>
### `string SubString(string origin, int32 startIndex, int32 length = 0)`
- 종류: `Methods`
- 배지: 없음
- 설명: origin 문장의 startIndex부터 반환합니다.

<a id="member-string-tabletostring-table-table-0022-d3d15489"></a>
### `string TableToString(table table)`
- 종류: `Methods`
- 배지: 없음
- 설명: Table을 string 형식으로 변환합니다.

<a id="member-string-trim-string-origin-string-trimstring-0023-882e4180"></a>
### `string Trim(string origin, string trimString = "")`
- 종류: `Methods`
- 배지: 없음
- 설명: trimString에 포함된 문자를 앞/뒤에서 제거합니다.

<a id="member-string-trimend-string-origin-string-trimstring-0024-76ab93bc"></a>
### `string TrimEnd(string origin, string trimString = "")`
- 종류: `Methods`
- 배지: 없음
- 설명: trimString에 포함된 문자를 뒤에서 제거합니다.

<a id="member-string-trimstart-string-origin-string-trimstring-0025-9d0ec8f0"></a>
### `string TrimStart(string origin, string trimString = "")`
- 종류: `Methods`
- 배지: 없음
- 설명: trimString에 포함된 문자를 앞에서 제거합니다.

<a id="member-eventhandlerbase-connectevent-string-key-iscriptfunction-eventhandler-0026-296e59cf"></a>
### `EventHandlerBase ConnectEvent(string key, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Logic`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-eventhandlerbase-connectevent-type-eventtype-iscriptfunction-eventhandler-0027-ac25a2d8"></a>
### `EventHandlerBase ConnectEvent(Type eventType, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Logic`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-boolean-disconnectevent-string-key-eventhandlerbase-eventhandler-0028-cfe55f87"></a>
### `boolean DisconnectEvent(string key, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Logic`
- 배지: 없음
- 설명: 타입의 이름이 key인 이벤트와 핸들러와의 연결을 끊습니다.

<a id="member-boolean-disconnectevent-type-eventtype-eventhandlerbase-eventhandler-0029-288624ca"></a>
### `boolean DisconnectEvent(Type eventType, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Logic`
- 배지: 없음
- 설명: 타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다.

<a id="member-boolean-isclient-0030-1a2ed48b"></a>
### `boolean IsClient()`
- 종류: `Methods` · 상속: `Logic`
- 배지: 없음
- 설명: 현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다.

<a id="member-boolean-isserver-0031-824d5918"></a>
### `boolean IsServer()`
- 종류: `Methods` · 상속: `Logic`
- 배지: 없음
- 설명: 현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다.

<a id="member-void-sendevent-eventtype-sendevent-0032-6c400833"></a>
### `void SendEvent(EventType sendEvent)`
- 종류: `Methods` · 상속: `Logic`
- 배지: 없음
- 설명: 이벤트를 발생시킵니다.

<!-- OFFICIAL_CONTENT_START postId=295 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

다양한 유틸리티를 제공합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">number</span> <span style="font-weight:bold">ElapsedSeconds</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 월드가 초기화된 이후 흐른 시간을 초 단위로 반환합니다. 서버는 월드가 생성된 시점 이후, 클라이언트는 접속한 시점 이후를 기준으로 시간이 흐른 값입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">number</span> <span style="font-weight:bold">ServerElapsedSeconds</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">서버에서 월드가 생성된 시점 이후 시간이 흐른 값입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;Vector2&gt;</a></span></span> <span style="font-weight:bold">ConcaveHull</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;Vector2&gt;</a></span></span> <span style="font-weight:normal">points</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">concavity</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">samplingWeight</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">points 전체를 감싸는 오목 다각형을 구한 뒤, 다각형을 구성하는 점들을 반환합니다. 반환되는 점들은 연결 순서에 따라 정렬되어 있습니다. concavity는 다각형의 오목한 정도를 나타내며, 0부터 1 사이의 값을 사용할 수 있습니다. samplingWeight는 값이 클수록 더 많은 점들이 선택되어 다각형이 만들어집니다. 0 이상의 값을 사용할 수 있으며, 일반적으로 1에서 1.2 사이의 값을 권장합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">Contains</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">origin</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">targetString</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">origin 문장에 targetString이 포함되어 있는지 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;Vector2&gt;</a></span></span> <span style="font-weight:bold">ConvexHull</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;Vector2&gt;</a></span></span> <span style="font-weight:normal">points</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">points 전체를 감싸는 볼록 다각형을 구한 뒤, 다각형을 구성하는 점들을 반환합니다. 반환되는 점들은 연결 순서에 따라 정렬되어 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p695--datetime.md>DateTime</a></span></span> <span style="font-weight:bold">GetLocalTimeFrom</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p695--datetime.md>DateTime</a></span></span> <span style="font-weight:normal">dateTime</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">dateTime을 바탕으로 LocalDateTime을 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;table&lt;Vector2&gt;&gt;</a></span></span> <span style="font-weight:bold">GetSpriteEdgePoints</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p466--sprite.md>Sprite</a></span></span> <span style="font-weight:normal">sprite</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스프라이트의 테두리를 구한 뒤, 테두리를 구성하는 점들을 반환합니다. 반환되는 점들은 연결 순서에 따라 정렬되어 있습니다. 테두리는 한 개 또는 여러 개가 될 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">GetUTCNow</span>() <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. DateTime의 UtcNow 프로퍼티를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">Insert</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">origin</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">insertIndex</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">otherString</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">origin 문장의 insertIndex 위치에 otherString을 추가합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsNilorEmptyString</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">origin</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">origin 문자열이 nil이거나 빈 문자열인지를 판단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">NewGuid</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">새로운 GUID를 생성해 반환합니다. GUID는 하이픈이 없는 32자리 16진수 문자열로 생성됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:bold">RandomDouble</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">0.0부터 1.0 전까지의 임의의 실수를 반환합니다. 1.0은 포함되지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">RandomInteger</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">음수가 아닌 임의의 정수를 반환합니다. 2147483647 전까지의 정수를 사용합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">RandomIntegerRange</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">min</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">max</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">범위 내의 임의의 정수를 반환합니다. min 값과 max 값이 범위에 포함됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">Remove</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">origin</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">targetString</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">origin 문장에서 targetString을 찾아서 가장 먼저 발견한 대상을 삭제합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">Replace</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">origin</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">targetString</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">newString</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">origin 문장에서 targetString을 찾아서 newString으로 교체합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetClientTimeScale</span>(<span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">timeScale</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">클라이언트의 게임 시간이 흘러가는 속도를 조절합니다.<br/>기본값은 1입니다. 0 이상, 100이하의 값을 설정할 수 있습니다. 룸을 이동할 경우 기본값으로 초기화됩니다.<br/>timeScale은 OnUpdate()를 통해 전달되는 deltaTime 값을 변경합니다. 클라이언트의 실제 실행 속도를 변경하거나, 영향을 주지 않습니다. 예를 들어, timeSclae의 값이 2라면 게임 시간이 두 배 빠르게 흐르고, 값이 0.5라면 두 배 느리게 흐릅니다. 만약 값이 0이면 월드 시간이 멈춥니다.  </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;string&gt;</a></span></span> <span style="font-weight:bold">Split</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">origin</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">separator</span> = <span style="font-weight:normal">""</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">useSeparatorAsOne</span> = <span style="font-weight:normal">true</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">origin 문장을 separator를 기준으로 분할합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span></span> <span style="font-weight:bold">StringToTable</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">str</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">string을 Table 형식으로 변환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">StringToTable</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span></span> <span style="font-weight:normal">table</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">str</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">string을 Table 형식으로 변환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">SubString</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">origin</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">startIndex</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">length</span> = <span style="font-weight:normal">0</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">origin 문장의 startIndex부터 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">TableToString</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span></span> <span style="font-weight:normal">table</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Table을 string 형식으로 변환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">Trim</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">origin</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">trimString</span> = <span style="font-weight:normal">""</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">trimString에 포함된 문자를 앞/뒤에서 제거합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">TrimEnd</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">origin</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">trimString</span> = <span style="font-weight:normal">""</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">trimString에 포함된 문자를 뒤에서 제거합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">TrimStart</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">origin</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">trimString</span> = <span style="font-weight:normal">""</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">trimString에 포함된 문자를 앞에서 제거합니다. </td> </tr> </tbody> </table>

##### inherited from Logic:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsClient</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsServer</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>

# Examples

다음 예시 코드는 각 함수의 반환 값을 보여줍니다.

```lua
Method:
[client only]
void OnBeginPlay ()
{
	local utc = _UtilLogic:GetUTCNow()
	log("GetUTCNow : " .. tostring(utc))                                   -- MM/dd/yyyy HH:mm:ss.fff
	 
	local randomInteger = _UtilLogic:RandomInteger()
	log("RandomInteger : " .. tostring(randomInteger))                     -- 0 ~ 2147483646
	  
	local randomIntegerRange = _UtilLogic:RandomIntegerRange(1, 5)
	log("RandomIntegerRange : " .. tostring(randomIntegerRange))           -- 1 ~ 5
	  
	local randomDouble = _UtilLogic:RandomDouble()
	log("RandomDouble : " ..  tostring(randomDouble))                      -- 0.0 ~ 1.0
	  
	local empty = _UtilLogic:IsNilorEmptyString("")
	log("IsNilorEmptyString : " .. tostring(empty))                        -- true
	 
	local trim = _UtilLogic:Trim("[testString]", "[]")
	log("Trim : " .. tostring(trim))                                       -- testString
	  
	local trimStart = _UtilLogic:TrimStart("[testString]", "[]")
	log("TrimStart : " .. tostring(trimStart))                             -- testString]
	  
	local trimEnd = _UtilLogic:TrimEnd("[testString]", "[]")
	log("TrimEnd : " .. tostring(trimEnd))                                 -- [testString
	  
	local replace = _UtilLogic:Replace("@!testString@!", "@!", "*")
	log("Replace : " .. tostring(replace))                                 -- *testString*
	  
	local contains = _UtilLogic:Contains("abcdefg", "bcd")
	log("Contains : " .. tostring(contains))                               -- true
	  
	local split = _UtilLogic:Split("1,2,3,4,5", ",")
	log("#Split : " .. tostring(#split))                                   -- 5
	  
	local subString = _UtilLogic:SubString("abcdefg", 1, 3)
	log("SubString : " .. tostring(subString))                             -- abc
	  
	local insert = _UtilLogic:Insert("abcde", 2, "123")
	log("Insert : " .. tostring(insert))                                   -- a123bcde
	 
	local table1 = { "first", "second" }
	local tableToString = _UtilLogic:TableToString(table1)
	log("TableToString : " .. tostring(tableToString))                    
	--[[ Int64    1    String    first
	     Int64    2    String    second --]]
	 
	local table2 = _UtilLogic:StringToTable(tableToString)
	for i = 1, #table2 do
		log(table2[i])
	end
	-- first
	-- second
}
```

기본 제공 스크립트인 PlayerAttack 스크립트는 RandomDouble() 함수를 사용해 일정 확률로 크리티컬 공격을 발동시킵니다.

```lua
Method:
boolean CalcCritical (Entity attacker, Entity defender, string attackInfo)
{
	return _UtilLogic:RandomDouble() < 0.3
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=../lua/p917--global.md>global</a></span>

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=295 -->
