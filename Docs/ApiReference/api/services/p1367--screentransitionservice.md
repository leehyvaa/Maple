---
id: 1367
category: "Services"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/ScreenTransitionService"
content_sha256: 60c53674ac59289aadf016f0e389d8182f03acf13de8a8568d005eb8f8b271f4
info_sha256: 9e43efa15161f91956c47f368971b70e976116f226487753d047273ed53a68ab
member_rows: 13
html_tables: 13
type_badges: ["Preview"]
full_official_content: true
---

# ScreenTransitionService

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `ScreenTransitionService`
- 분류: `Services / ScreenTransitionService`
- 페이지 ID: `1367`
- 멤버 행: `13`
- 원문 HTML 표: `13`
- 타입 배지: `Preview`
- 상속 출처: `Service`
- 섹션별 멤버: `Methods` 9, `Events` 4
- 배지: `ClientOnly` 4

## 소스

[원본 API JSON](../../_source/api/p1367.json) · [원본 content](../../_source/pages/p1367.md) · [원본 info](../../_source/info/p1367.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/ScreenTransitionService)

## 멤버 빠른 찾기

<a id="member-void-dissolvescreen-float-time-boolean-includeui-boolean-ishighprioritythanfadei-0001-8ad0d346"></a>
### `void DissolveScreen(float time, boolean includeUI, boolean isHighPriorityThanFadeInOut)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: Dissolve 효과를 실행합니다.time은 효과의 지속 시간을 설정합니다. 초 단위이며 0부터 3까지의 값만 설정할 수 있습니다.includeUI는 UI에 디졸브 효과를 적용할지 여부를 설정합니다.isHighPriorityThanFadeInOut이 ture라면 디졸브 효과 실행 중 Fade In/Out 실행이 차단됩니다. false라면 디졸브 효과와 Fade In/Out이 중첩되어 실행됩니다.Fade Out 시작 시, Fade In 시작 전에는 Dissolve를 시작할 수 없습니다.

<a id="member-void-setfadeinoutenable-boolean-isenable-0002-047af19a"></a>
### `void SetFadeInOutEnable(boolean isEnable)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 맵 이동 시 Fade In, Fade Out 효과 활성화 여부를 설정합니다.

<a id="member-void-setfadeintime-float-time-0003-d8678c3b"></a>
### `void SetFadeInTime(float time)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 맵 이동 시 화면이 어두운 상태에서 밝아지기까지 걸리는 시간을 설정합니다. 초 단위이며, 기본값은 1입니다. 0부터 3까지의 값만 설정할 수 있습니다.

<a id="member-void-setfadeouttime-float-time-0004-6553aeed"></a>
### `void SetFadeOutTime(float time)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 맵 이동 시 화면이 밝은 상태에서 어두워지기까지 걸리는 시간을 설정합니다. 초 단위이며, 기본값은 1입니다. 0부터 3까지의 값만 설정할 수 있습니다.

<a id="member-eventhandlerbase-connectevent-string-key-iscriptfunction-eventhandler-0005-296e59cf"></a>
### `EventHandlerBase ConnectEvent(string key, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-eventhandlerbase-connectevent-type-eventtype-iscriptfunction-eventhandler-0006-ac25a2d8"></a>
### `EventHandlerBase ConnectEvent(Type eventType, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-boolean-disconnectevent-string-key-eventhandlerbase-eventhandler-0007-cfe55f87"></a>
### `boolean DisconnectEvent(string key, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다.

<a id="member-boolean-disconnectevent-type-eventtype-eventhandlerbase-eventhandler-0008-288624ca"></a>
### `boolean DisconnectEvent(Type eventType, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다.

<a id="member-void-sendevent-eventtype-sendevent-0009-6c400833"></a>
### `void SendEvent(EventType sendEvent)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 발생시킵니다.

<a id="member-fadeinendevent-0010-e1d1bc1e"></a>
### `FadeInEndEvent`
- 종류: `Events`
- 배지: 없음
- 설명: Fade In 효과가 완료될 때 발생하는 이벤트입니다. Fade In 효과가 중단된 경우 이 이벤트는 발생하지 않습니다.

<a id="member-fadeinstartevent-0011-ce3382f5"></a>
### `FadeInStartEvent`
- 종류: `Events`
- 배지: 없음
- 설명: Fade In 효과가 시작될 때 발생하는 이벤트입니다.

<a id="member-fadeoutendevent-0012-ca2181ad"></a>
### `FadeOutEndEvent`
- 종류: `Events`
- 배지: 없음
- 설명: Fade Out 효과가 완료될 때 발생하는 이벤트입니다.

<a id="member-fadeoutstartevent-0013-b209ef01"></a>
### `FadeOutStartEvent`
- 종류: `Events`
- 배지: 없음
- 설명: Fade Out 효과가 시작될 때 발생하는 이벤트입니다.

<!-- OFFICIAL_CONTENT_START postId=1367 -->

<!-- OFFICIAL_INFO_START -->
<img src="../../assets/media/716c739197f39c25-Preview.svg" alt="Preview" title="크리에이터에게 선공개된 Preview API입니다. 추후 정식 배포될 API와 다를 수 있습니다." data-nodeid="4">
<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

부드러운 화면 전환 효과 기능을 제공합니다.
# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">DissolveScreen</span>(<span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">time</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">includeUI</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">isHighPriorityThanFadeInOut</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Dissolve 효과를 실행합니다.<br/>time은 효과의 지속 시간을 설정합니다. 초 단위이며 0부터 3까지의 값만 설정할 수 있습니다.<br/>includeUI는 UI에 디졸브 효과를 적용할지 여부를 설정합니다.<br/>isHighPriorityThanFadeInOut이 ture라면 디졸브 효과 실행 중 Fade In/Out 실행이 차단됩니다. false라면 디졸브 효과와 Fade In/Out이 중첩되어 실행됩니다.<br/>Fade Out 시작 시, Fade In 시작 전에는 Dissolve를 시작할 수 없습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetFadeInOutEnable</span>(<span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">isEnable</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">맵 이동 시 Fade In, Fade Out 효과 활성화 여부를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetFadeInTime</span>(<span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">time</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">맵 이동 시 화면이 어두운 상태에서 밝아지기까지 걸리는 시간을 설정합니다. 초 단위이며, 기본값은 1입니다. 0부터 3까지의 값만 설정할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetFadeOutTime</span>(<span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">time</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">맵 이동 시 화면이 밝은 상태에서 어두워지기까지 걸리는 시간을 설정합니다. 초 단위이며, 기본값은 1입니다.  0부터 3까지의 값만 설정할 수 있습니다. </td> </tr> </tbody> </table>

##### inherited from Service:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>

# Events
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p1354--fadeinendevent.md>FadeInEndEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Fade In 효과가 완료될 때 발생하는 이벤트입니다. Fade In 효과가 중단된 경우 이 이벤트는 발생하지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p1355--fadeinstartevent.md>FadeInStartEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Fade In 효과가 시작될 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p1356--fadeoutendevent.md>FadeOutEndEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Fade Out 효과가 완료될 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p1357--fadeoutstartevent.md>FadeOutStartEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Fade Out 효과가 시작될 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1367 -->
