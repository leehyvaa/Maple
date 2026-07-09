---
id: 306
category: "Services"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/InputService"
content_sha256: 4f48f9691417364f621556f4bd0b31273ef5db44b5e6eee53b7b219072281851
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 29
html_tables: 29
type_badges: []
full_official_content: true
---

# InputService

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `InputService`
- 분류: `Services / InputService`
- 페이지 ID: `306`
- 멤버 행: `29`
- 원문 HTML 표: `29`
- 상속 출처: `Service`
- 섹션별 멤버: `Methods` 15, `Events` 14
- 배지: `ClientOnly` 10

## 소스

[원본 API JSON](../../_source/api/p306.json) · [원본 content](../../_source/pages/p306.md) · [원본 info](../../_source/info/p306.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/InputService)

## 멤버 빠른 찾기

<a id="member-void-cursorlockmode-cursorlockmode-lockmode-0001-24d617b9"></a>
### `void CursorLockMode(CursorLockMode lockMode)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 마우스 커서 조작 방식을 제어합니다. Windows PC 환경만 지원합니다.

<a id="member-cursorlockmode-getcursorlockmode-0002-29f593fc"></a>
### `CursorLockMode GetCursorLockMode()`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 마우스 커서 제어 방식을 반환합니다. Windows PC 환경만 지원합니다.

<a id="member-vector2-getcursorposition-0003-9e645f8a"></a>
### `Vector2 GetCursorPosition()`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 커서의 현재 위치 정보를 가져옵니다. 모바일 환경에서 동시에 두 곳 이상을 터치했을 경우 중점을 반환합니다.

<a id="member-boolean-isanykeypressed-0004-4ab14c31"></a>
### `boolean IsAnyKeyPressed()`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 현재 어떤 키라도 눌린 상태라면 true를 반환합니다.

<a id="member-boolean-iskeypressed-keyboardkey-key-0005-84d1b28d"></a>
### `boolean IsKeyPressed(KeyboardKey key)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 현재 key가 눌린 상태라면 true를 반환합니다.

<a id="member-boolean-ispointeroverui-0006-723fa1ec"></a>
### `boolean IsPointerOverUI()`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 커서가 UI 위에 있는지 여부를 가져옵니다. RaycastTarget이 false인 UI는 무시됩니다.

<a id="member-boolean-ispointeroverui-int32-pointerid-0007-00e5759d"></a>
### `boolean IsPointerOverUI(int32 pointerId)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: pointerId에 해당하는 커서가 UI 위에 있는지 여부를 반환합니다. RaycastTarget 프로퍼티의 값이 false인 UI Entity는 무시됩니다.마우스 커서의 pointerId는 1이며, 모바일 기기는 터치 입력마다 1, 2, 3, ...과 같이 1부터 순서대로 부여됩니다.

<a id="member-void-resetcursor-0008-db25ea46"></a>
### `void ResetCursor()`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 커서를 기본 모양으로 초기화합니다.

<a id="member-void-setcursor-string-spriteruid-vector2-offset-0009-3066dd4c"></a>
### `void SetCursor(string spriteRUID, Vector2 offset)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 커서의 모양을 변경합니다. spriteRUID는 스프라이트 또는 애니메이션 클립의 RUID입니다. offset은 커서의 상대적인 위치를 픽셀 단위로 나타낸 값으로 offset이 (0, 0)이면 스프라이트의 Pivot이 커서의 위치가 됩니다. 룸을 이동하면 커서 모양이 초기화됩니다.

<a id="member-void-setcursorvisible-boolean-visible-0010-8a5d1dcc"></a>
### `void SetCursorVisible(boolean visible)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 마우스 커서의 표시 여부를 설정합니다.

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

<a id="member-exitpopupclosedevent-0016-a0f34ab2"></a>
### `ExitPopupClosedEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 종료 팝업을 닫을 때 발생하는 이벤트입니다.

<a id="member-exitpopupopenedevent-0017-478c011f"></a>
### `ExitPopupOpenedEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 종료 팝업을 열 때 발생하는 이벤트입니다.

<a id="member-keydownevent-0018-4763b88c"></a>
### `KeyDownEvent`
- 종류: `Events`
- 배지: 없음
- 설명: Key를 눌렀을 때 1회 발생합니다.

<a id="member-keyholdevent-0019-a50cf8c5"></a>
### `KeyHoldEvent`
- 종류: `Events`
- 배지: 없음
- 설명: Key를 누르는 동안 발생합니다. 짧게 누르면 발생하지 않습니다.

<a id="member-keyreleaseevent-0020-c88db076"></a>
### `KeyReleaseEvent`
- 종류: `Events`
- 배지: 없음
- 설명: Key를 눌렀다 뗐을 때 1회 발생합니다. 짧게 누르면 발생하지 않습니다.

<a id="member-keyupevent-0021-fc2d35c1"></a>
### `KeyUpEvent`
- 종류: `Events`
- 배지: 없음
- 설명: Key를 눌렀다 뗐을 때 1회 발생합니다.

<a id="member-menupopupclosedevent-0022-b5a9a902"></a>
### `MenuPopupClosedEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 메뉴 팝업을 닫을 때 발생하는 이벤트입니다.

<a id="member-menupopupopenedevent-0023-de6baf3c"></a>
### `MenuPopupOpenedEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 메뉴 팝업을 열 때 발생하는 이벤트입니다.

<a id="member-mousemoveevent-0024-eb760782"></a>
### `MouseMoveEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 마우스가 움직일 때 InputService에서 발생하는 이벤트입니다.

<a id="member-mousescrollevent-0025-d225d794"></a>
### `MouseScrollEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 마우스 스크롤을 올리거나 내릴 때 InputService에서 발생합니다.

<a id="member-pinchinoutevent-0026-5870bee6"></a>
### `PinchInOutEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 화면의 두 곳을 터치한 채로, 간격을 넓히거나 좁힐 때 InputService에서 발생합니다.

<a id="member-screentouchevent-0027-7172278f"></a>
### `ScreenTouchEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 화면을 터치하거나 클릭했을 때 발생하는 이벤트입니다.

<a id="member-screentouchholdevent-0028-4d2044c8"></a>
### `ScreenTouchHoldEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 화면을 터치하거나 클릭하고 있는 동안 발생하는 이벤트입니다.

<a id="member-screentouchreleaseevent-0029-1069ad07"></a>
### `ScreenTouchReleaseEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 화면을 계속 터치하거나 클릭하고 있다가 뗐을 때 발생하는 이벤트입니다.

<!-- OFFICIAL_CONTENT_START postId=306 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

유저의 입력과 관련된 기능을 제공합니다.
# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">CursorLockMode</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p856--cursorlockmode.md>CursorLockMode</a></span></span> <span style="font-weight:normal">lockMode</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">마우스 커서 조작 방식을 제어합니다. Windows PC 환경만 지원합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p856--cursorlockmode.md>CursorLockMode</a></span></span> <span style="font-weight:bold">GetCursorLockMode</span>() <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">마우스 커서 제어 방식을 반환합니다. Windows PC 환경만 지원합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:bold">GetCursorPosition</span>() <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">커서의 현재 위치 정보를 가져옵니다. 모바일 환경에서 동시에 두 곳 이상을 터치했을 경우 중점을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsAnyKeyPressed</span>() <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 어떤 키라도 눌린 상태라면 true를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsKeyPressed</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p875--keyboardkey.md>KeyboardKey</a></span></span> <span style="font-weight:normal">key</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 key가 눌린 상태라면 true를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsPointerOverUI</span>() <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">커서가 UI 위에 있는지 여부를 가져옵니다. RaycastTarget이 false인 UI는 무시됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsPointerOverUI</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">pointerId</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">pointerId에 해당하는 커서가 UI 위에 있는지 여부를 반환합니다. RaycastTarget 프로퍼티의 값이 false인 UI Entity는 무시됩니다.<br/>마우스 커서의 pointerId는 1이며, 모바일 기기는 터치 입력마다 1, 2, 3, ...과 같이 1부터 순서대로 부여됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">ResetCursor</span>() <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">커서를 기본 모양으로 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetCursor</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">spriteRUID</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">offset</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">커서의 모양을 변경합니다. spriteRUID는 스프라이트 또는 애니메이션 클립의 RUID입니다. offset은 커서의 상대적인 위치를 픽셀 단위로 나타낸 값으로 offset이 (0, 0)이면 스프라이트의 Pivot이 커서의 위치가 됩니다. 룸을 이동하면 커서 모양이 초기화됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetCursorVisible</span>(<span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">visible</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">마우스 커서의 표시 여부를 설정합니다. </td> </tr> </tbody> </table>

##### inherited from Service:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>

# Events
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p1204--exitpopupclosedevent.md>ExitPopupClosedEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">종료 팝업을 닫을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p1200--exitpopupopenedevent.md>ExitPopupOpenedEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">종료 팝업을 열 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p440--keydownevent.md>KeyDownEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Key를 눌렀을 때 1회 발생합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p411--keyholdevent.md>KeyHoldEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Key를 누르는 동안 발생합니다. 짧게 누르면 발생하지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p394--keyreleaseevent.md>KeyReleaseEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Key를 눌렀다 뗐을 때 1회 발생합니다. 짧게 누르면 발생하지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p426--keyupevent.md>KeyUpEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Key를 눌렀다 뗐을 때 1회 발생합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p1199--menupopupclosedevent.md>MenuPopupClosedEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">메뉴 팝업을 닫을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p1203--menupopupopenedevent.md>MenuPopupOpenedEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">메뉴 팝업을 열 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p911--mousemoveevent.md>MouseMoveEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">마우스가 움직일 때 InputService에서 발생하는 이벤트입니다.  </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p434--mousescrollevent.md>MouseScrollEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">마우스 스크롤을 올리거나 내릴 때 InputService에서 발생합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p399--pinchinoutevent.md>PinchInOutEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">화면의 두 곳을 터치한 채로, 간격을 넓히거나 좁힐 때 InputService에서 발생합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p410--screentouchevent.md>ScreenTouchEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">화면을 터치하거나 클릭했을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p429--screentouchholdevent.md>ScreenTouchHoldEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">화면을 터치하거나 클릭하고 있는 동안 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p425--screentouchreleaseevent.md>ScreenTouchReleaseEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">화면을 계속 터치하거나 클릭하고 있다가 뗐을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>

# Examples
#### 키 입력
Z키를 누른 시간만큼 플레이어의 크기가 커지고,  높게 점프하는 컴포넌트를 만드는 예제입니다.  만든 컴포넌트를 **DefaultPlayer**에 추가해야 정상 작동합니다.

먼저 Z키를 눌렀을 때 웅크린 자세로 바꾸기 위해 `KeyDownEvent`를 아래와 같이 작성합니다.  누른 시간을 계산하기 위해서 **KeyDownTime** 프로퍼티를 만들고 현재 시간을 기록합니다.

```lua
Property:
[None]
number KeyDownTime = 0
 
Event Handler:
[service: InputService]
HandleKeyDownEvent (KeyDownEvent event)
{
	--------------- Native Event Sender Info ----------------
	-- Sender: InputService
	-- Space: Client
	---------------------------------------------------------
	
	-- Parameters
	local key = event.key
	---------------------------------------------------------
	if key == KeyboardKey.Z then
		self.Entity.StateComponent:ChangeState("CROUCH")
		self.KeyDownTime = _UtilLogic.ElapsedSeconds
	end
}
```

Z키 입력이 끝나면 점프하도록 `KeyUpEvent`에 아래와 같이 작성합니다. 누른 시간의 10배만큼의 힘으로 점프시킵니다.

```lua
Event Handler:
[service: InputService]
HandleKeyUpEvent (KeyUpEvent event)
{
	--------------- Native Event Sender Info ----------------
	-- Sender: InputService
	-- Space: Client
	---------------------------------------------------------
	
	-- Parameters
	local key = event.key
	---------------------------------------------------------
	if key == KeyboardKey.Z then
	local force = (_UtilLogic.ElapsedSeconds - self.KeyDownTime) * 10
		self.Entity.RigidbodyComponent:SetForce(Vector2(0, force))
		self.Entity.StateComponent:ChangeState("JUMP")
	end
}
```

누른 시간을 시각적으로 표현하기 위해 플레이어의 크기를 시간만큼 커지게 만듭니다. Z키를 누르는 동안 쌓이는 점프력을 표현하기 위해 `KeyHoldEvent`에 아래와 같이 작성합니다. 

```lua
Event Handler:
[service: InputService]
HandleKeyHoldEvent (KeyHoldEvent event)
{
	--------------- Native Event Sender Info ----------------
	-- Sender: InputService
	-- Space: Client
	---------------------------------------------------------
	
	-- Parameters
	local key = event.key
	---------------------------------------------------------
	if key == KeyboardKey.Z then
		local keyHoldTime = _UtilLogic.ElapsedSeconds - self.KeyDownTime
		local scale = 1 + keyHoldTime
		self.Entity.TransformComponent.Scale = Vector3.one * scale
	
	end
}
```

커진 크기가 유지된 채로 다른 행동을 하지 못하도록 `KeyReleaseEvent`에 아래와 같이 작성합니다. 만약 아주 짧게 눌러서 `KeyHoldEvent`가 호출되지 않았다면 `KeyReleaseEvent`도 호출되지 않습니다.

```lua
Event Handler:
[service: InputService]
HandleKeyReleaseEvent (KeyReleaseEvent event)
{
	--------------- Native Event Sender Info ----------------
	-- Sender: InputService
	-- Space: Client
	---------------------------------------------------------
	
	-- Parameters
	 local key = event.key
	---------------------------------------------------------
	if key == KeyboardKey.Z then
		self.Entity.TransformComponent.Scale = Vector3.one
	end
}
```

#### 터치 입력

터치한 위치에 파티클을 보여주는 예제입니다.

```lua
Method:
[server only]
void OnBeginPlay ()
{
	local root = _EntityService:GetEntityByPath(EntityPath)
	for i = 1, #root.Children do
		root.Children[i].Enable = false
	end
}

Event Handler:
[service: InputService]
HandleScreenTouchEvent (ScreenTouchEvent event)
{
	--------------- Native Event Sender Info ----------------
	-- Sender: InputService
	-- Space: Client
	---------------------------------------------------------
	 
	-- Parameters
	local TouchId = event.TouchId
	local TouchPoint = event.TouchPoint
	---------------------------------------------------------
	 
	if TouchId < 1 then
		return
	end
	 
	local root = _EntityService:GetEntityByPath(EntityPath)
	root.Children[TouchId].Enable = true
	root.Children[TouchId].BasicParticleComponent.Color = Color.green
	root.Children[TouchId].TransformComponent.WorldPosition = _UILogic:ScreenToWorldPosition(TouchPoint):ToVector3()
}

[service: InputService]
HandleScreenTouchReleaseEvent (ScreenTouchReleaseEvent event)
{
	--------------- Native Event Sender Info ----------------
	-- Sender: InputService
	-- Space: Client
	---------------------------------------------------------
	 
	-- Parameters
	local TouchId = event.TouchId
	local TouchPoint = event.TouchPoint
	---------------------------------------------------------
	if TouchId < 1 then
		return
	end
	 
	local root = _EntityService:GetEntityByPath(EntityPath)
	root.Children[TouchId].Enable = false
	root.Children[TouchId].BasicParticleComponent.Color = Color.white
}
```
#### 커서 변경
마우스 왼쪽 버튼의 입력 상태에 따라 커서 모양을 변경하는 예제입니다.

```lua
Property:
[None]
string CursorRUID_Normal = "3930c5d2e85b4bff8467aada64fda7f5"
[None]
string CursorRUID_Click = "79819392249746f88952f3b2321f2f17"
[None]
boolean IsClicking = nil
 
Method:
[client only]
void OnUpdate (number delta)
{
	local click = _InputService:IsKeyPressed(KeyboardKey.Mouse0)
	
	if self.IsClicking == click then
		return
	end
	
	if click == true then
		_InputService:SetCursor(self.CursorRUID_Click, Vector2.zero)
	else
		_InputService:SetCursor(self.CursorRUID_Normal, Vector2.zero)
	end
	
	self.IsClicking = click
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=../components/p771--basicparticlecomponent.md>BasicParticleComponent</a></span>
* <span style="color:#3167ad"><a href=../components/p378--rigidbodycomponent.md>RigidbodyComponent</a></span>
* <span style="color:#3167ad"><a href=../components/p363--statecomponent.md>StateComponent</a></span>
* <span style="color:#3167ad"><a href=../components/p463--transformcomponent.md>TransformComponent</a></span>
* <span style="color:#3167ad"><a href=../enums/p875--keyboardkey.md>KeyboardKey</a></span>
* <span style="color:#3167ad"><a href=../events/p440--keydownevent.md>KeyDownEvent</a></span>
* <span style="color:#3167ad"><a href=../events/p411--keyholdevent.md>KeyHoldEvent</a></span>
* <span style="color:#3167ad"><a href=../events/p394--keyreleaseevent.md>KeyReleaseEvent</a></span>
* <span style="color:#3167ad"><a href=../events/p426--keyupevent.md>KeyUpEvent</a></span>
* <span style="color:#3167ad"><a href=../events/p410--screentouchevent.md>ScreenTouchEvent</a></span>
* <span style="color:#3167ad"><a href=../events/p425--screentouchreleaseevent.md>ScreenTouchReleaseEvent</a></span>
* <span style="color:#3167ad"><a href=../logics/p294--uilogic.md>UILogic</a></span>
* <span style="color:#3167ad"><a href=../logics/p295--utillogic.md>UtilLogic</a></span>
* <span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span>
* <span style="color:#3167ad"><a href=p313--entityservice.md>EntityService</a></span>
* [InputService를 활용한 입력과 액션](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p209.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=306 -->
