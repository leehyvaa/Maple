---
id: 314
category: "Services"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/CameraService"
content_sha256: 96e6bae8784db52a5795a8bd78954d2864b8585494ada8300585dddec2beddcc
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 20
html_tables: 20
type_badges: []
full_official_content: true
---

# CameraService

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `CameraService`
- 분류: `Services / CameraService`
- 페이지 ID: `314`
- 멤버 행: `20`
- 원문 HTML 표: `20`
- 상속 출처: `Service`
- 섹션별 멤버: `Properties` 3, `Methods` 15, `Events` 2
- 배지: `ReadOnly` 1, `ClientOnly` 1, `Client` 9

## 소스

[원본 API JSON](../../_source/api/p314.json) · [원본 content](../../_source/pages/p314.md) · [원본 info](../../_source/info/p314.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/CameraService)

## 멤버 빠른 찾기

<a id="member-float-currentzoomratio-0001-26585d37"></a>
### `float currentZoomRatio`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 현재 줌 비율입니다.

<a id="member-float-transitionblendtime-0002-705f6125"></a>
### `float TransitionBlendTime`
- 종류: `Properties`
- 배지: 없음
- 설명: 카메라 전환 시 블렌드 시간이 얼마나 걸릴지를 정의합니다.

<a id="member-camerablendtype-transitionblendtype-0003-d4d9fa47"></a>
### `CameraBlendType TransitionBlendType`
- 종류: `Properties`
- 배지: 없음
- 설명: 카메라 전환 시의 애니메이션 블랜드 타입을 정의합니다.

<a id="member-cameracomponent-getcurrentcameracomponent-0004-30d92627"></a>
### `CameraComponent GetCurrentCameraComponent()`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 현재 적용 중인 CameraComponent를 반환합니다.

<a id="member-void-switchcamerato-cameracomponent-cameratoswitch-0005-e1ed1b42"></a>
### `void SwitchCameraTo(CameraComponent cameraToSwitch)`
- 종류: `Methods`
- 배지: `Client`
- 설명: 대상 CameraComponent로 카메라를 전환합니다.

<a id="member-void-switchcamerato-cameracomponent-cameratoswitch-entity-messageownerentity-nil-0006-77e34ecf"></a>
### `void SwitchCameraTo(CameraComponent cameraToSwitch, Entity messageOwnerEntity = nil)`
- 종류: `Methods`
- 배지: `Client`
- 설명: 대상 CameraComponent로 카메라를 전환합니다.

<a id="member-void-switchcamerato-cameracomponent-cameratoswitch-string-targetuserid-nil-0007-cfd38643"></a>
### `void SwitchCameraTo(CameraComponent cameraToSwitch, string targetUserId = nil)`
- 종류: `Methods`
- 배지: `Client`
- 설명: 대상 CameraComponent로 카메라를 전환합니다.

<a id="member-void-zoomreset-0008-b5b9e49a"></a>
### `void ZoomReset()`
- 종류: `Methods`
- 배지: `Client`
- 설명: 카메라 줌을 초기화합니다.

<a id="member-void-zoomreset-entity-messageownerentity-nil-0009-6db32e4f"></a>
### `void ZoomReset(Entity messageOwnerEntity = nil)`
- 종류: `Methods`
- 배지: `Client`
- 설명: 카메라 줌을 초기화합니다.

<a id="member-void-zoomreset-string-targetuserid-nil-0010-82634b43"></a>
### `void ZoomReset(string targetUserId = nil)`
- 종류: `Methods`
- 배지: `Client`
- 설명: 카메라 줌을 초기화합니다.

<a id="member-void-zoomto-float-percent-float-duration-0011-adb1ac82"></a>
### `void ZoomTo(float percent, float duration)`
- 종류: `Methods`
- 배지: `Client`
- 설명: 현재 카메라의 줌을 duration 시간동안 percent 비율까지 확대/축소합니다. percent는 현재 카메라의 ZoomRatioMin 이상, ZoomRatioMax 이하의 값만 사용할 수 있으며 단위는 백분율입니다. duration은 초 단위입니다.

<a id="member-void-zoomto-float-percent-float-duration-entity-messageownerentity-nil-0012-d7057b08"></a>
### `void ZoomTo(float percent, float duration, Entity messageOwnerEntity = nil)`
- 종류: `Methods`
- 배지: `Client`
- 설명: 현재 카메라의 줌을 duration 시간동안 percent 비율까지 확대/축소합니다. percent는 현재 카메라의 ZoomRatioMin 이상, ZoomRatioMax 이하의 값만 사용할 수 있으며 단위는 백분율입니다. duration은 초 단위입니다.

<a id="member-void-zoomto-float-percent-float-duration-string-targetuserid-nil-0013-2e21e874"></a>
### `void ZoomTo(float percent, float duration, string targetUserId = nil)`
- 종류: `Methods`
- 배지: `Client`
- 설명: 현재 카메라의 줌을 duration 시간동안 percent 비율까지 확대/축소합니다. percent는 현재 카메라의 ZoomRatioMin 이상, ZoomRatioMax 이하의 값만 사용할 수 있으며 단위는 백분율입니다. duration은 초 단위입니다.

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

<a id="member-cameraswitchevent-0019-c5657310"></a>
### `CameraSwitchEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 카메라가 비추는 대상이 전환될 때 발생하는 이벤트입니다.

<a id="member-camerazoomendevent-0020-f2928213"></a>
### `CameraZoomEndEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 카메라의 줌 변경이 완료된 후 발생하는 이벤트입니다.

<!-- OFFICIAL_CONTENT_START postId=314 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

카메라 관련 기능을 제공합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">currentZoomRatio</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 줌 비율입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">TransitionBlendTime</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">카메라 전환 시 블렌드 시간이 얼마나 걸릴지를 정의합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p852--camerablendtype.md>CameraBlendType</a></span> <span style="font-weight:bold">TransitionBlendType</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">카메라 전환 시의 애니메이션 블랜드 타입을 정의합니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../components/p351--cameracomponent.md>CameraComponent</a></span></span> <span style="font-weight:bold">GetCurrentCameraComponent</span>() <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 적용 중인 CameraComponent를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SwitchCameraTo</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../components/p351--cameracomponent.md>CameraComponent</a></span></span> <span style="font-weight:normal">cameraToSwitch</span>) <img src="../../assets/media/033db83db96f1a0f-Client.svg" alt="Client" title="클라이언트에서 실행되는 함수입니다. 서버에서 호출시, 클라이언트들에게 전달해 호출합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">대상 CameraComponent로 카메라를 전환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SwitchCameraTo</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../components/p351--cameracomponent.md>CameraComponent</a></span></span> <span style="font-weight:normal">cameraToSwitch</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">messageOwnerEntity</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/033db83db96f1a0f-Client.svg" alt="Client" title="클라이언트에서 실행되는 함수입니다. 서버에서 호출시, 클라이언트들에게 전달해 호출합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">대상 CameraComponent로 카메라를 전환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SwitchCameraTo</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../components/p351--cameracomponent.md>CameraComponent</a></span></span> <span style="font-weight:normal">cameraToSwitch</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">targetUserId</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/033db83db96f1a0f-Client.svg" alt="Client" title="클라이언트에서 실행되는 함수입니다. 서버에서 호출시, 클라이언트들에게 전달해 호출합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">대상 CameraComponent로 카메라를 전환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">ZoomReset</span>() <img src="../../assets/media/033db83db96f1a0f-Client.svg" alt="Client" title="클라이언트에서 실행되는 함수입니다. 서버에서 호출시, 클라이언트들에게 전달해 호출합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">카메라 줌을 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">ZoomReset</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">messageOwnerEntity</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/033db83db96f1a0f-Client.svg" alt="Client" title="클라이언트에서 실행되는 함수입니다. 서버에서 호출시, 클라이언트들에게 전달해 호출합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">카메라 줌을 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">ZoomReset</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">targetUserId</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/033db83db96f1a0f-Client.svg" alt="Client" title="클라이언트에서 실행되는 함수입니다. 서버에서 호출시, 클라이언트들에게 전달해 호출합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">카메라 줌을 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">ZoomTo</span>(<span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">percent</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">duration</span>) <img src="../../assets/media/033db83db96f1a0f-Client.svg" alt="Client" title="클라이언트에서 실행되는 함수입니다. 서버에서 호출시, 클라이언트들에게 전달해 호출합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 카메라의 줌을 duration 시간동안 percent 비율까지 확대/축소합니다. percent는 현재 카메라의 ZoomRatioMin 이상, ZoomRatioMax 이하의 값만 사용할 수 있으며 단위는 백분율입니다. duration은 초 단위입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">ZoomTo</span>(<span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">percent</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">duration</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">messageOwnerEntity</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/033db83db96f1a0f-Client.svg" alt="Client" title="클라이언트에서 실행되는 함수입니다. 서버에서 호출시, 클라이언트들에게 전달해 호출합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 카메라의 줌을 duration 시간동안 percent 비율까지 확대/축소합니다. percent는 현재 카메라의 ZoomRatioMin 이상, ZoomRatioMax 이하의 값만 사용할 수 있으며 단위는 백분율입니다. duration은 초 단위입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">ZoomTo</span>(<span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">percent</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">duration</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">targetUserId</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/033db83db96f1a0f-Client.svg" alt="Client" title="클라이언트에서 실행되는 함수입니다. 서버에서 호출시, 클라이언트들에게 전달해 호출합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 카메라의 줌을 duration 시간동안 percent 비율까지 확대/축소합니다. percent는 현재 카메라의 ZoomRatioMin 이상, ZoomRatioMax 이하의 값만 사용할 수 있으며 단위는 백분율입니다. duration은 초 단위입니다. </td> </tr> </tbody> </table>

##### inherited from Service:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>

# Events
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p468--cameraswitchevent.md>CameraSwitchEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">카메라가 비추는 대상이 전환될 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p601--camerazoomendevent.md>CameraZoomEndEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">카메라의 줌 변경이 완료된 후 발생하는 이벤트입니다. </td> </tr> </tbody> </table>

# Examples
`LeftShift` 키를 누르고 있는 동안 카메라가 `Target Entity`를 2배 확대해 가까이에서 보이도록 만드는 예제입니다.

```lua
Event Handler:
[service: InputService]
HandleKeyDownEvent (KeyDownEvent event)
{
	-- Parameters
	local key = event.key
	--------------------------------------------------------
	 
	if key == KeyboardKey.LeftShift then
		local targetEntity = _EntityService:GetEntityByPath(EntityPath)
		local targetCamera = targetEntity.CameraComponent
	 
		_CameraService:SwitchCameraTo(targetCamera)
		_CameraService:ZoomTo(200, 1.0)
	end
}
 
[service: InputService]
HandleKeyUpEvent (KeyUpEvent event)
{
	-- Parameters
	local key = event.key
	-------------------------------------------------------- 
	if key == KeyboardKey.LeftShift then
		local targetCamera = _UserService.LocalPlayer.CameraComponent
	     
		_CameraService:ZoomReset()
		_CameraService:SwitchCameraTo(targetCamera)
	end
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=../components/p351--cameracomponent.md>CameraComponent</a></span>
* <span style="color:#3167ad"><a href=../enums/p875--keyboardkey.md>KeyboardKey</a></span>
* <span style="color:#3167ad"><a href=../events/p440--keydownevent.md>KeyDownEvent</a></span>
* <span style="color:#3167ad"><a href=../events/p426--keyupevent.md>KeyUpEvent</a></span>
* <span style="color:#3167ad"><a href=p313--entityservice.md>EntityService</a></span>
* <span style="color:#3167ad"><a href=p306--inputservice.md>InputService</a></span>
* <span style="color:#3167ad"><a href=p311--userservice.md>UserService</a></span>
* [플레이어 카메라 제어](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p72.md)
* [CameraService를 활용한 카메라 제어](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p118.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=314 -->
