---
id: 375
category: "Components"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/YoutubePlayerWorldComponent"
content_sha256: 2c107fcf607ef6b1d5a558bf0422272bca34b5d503a8ff55b33504cb24491810
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 24
html_tables: 24
type_badges: []
full_official_content: true
---

# YoutubePlayerWorldComponent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `YoutubePlayerWorldComponent`
- 분류: `Components / YoutubePlayerWorldComponent`
- 페이지 ID: `375`
- 멤버 행: `24`
- 원문 HTML 표: `24`
- 상속 출처: `Component`, `YoutubePlayerCommonComponent`
- 섹션별 멤버: `Properties` 15, `Methods` 7, `Events` 2
- 배지: `Sync` 3, `ReadOnly` 2, `HideFromInspector` 1, `Client` 5

## 소스

[원본 API JSON](../../_source/api/p375.json) · [원본 content](../../_source/pages/p375.md) · [원본 info](../../_source/info/p375.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/YoutubePlayerWorldComponent)

## 멤버 빠른 찾기

<a id="member-vector2-controllerscale-0001-6179d4ae"></a>
### `Vector2 ControllerScale`
- 종류: `Properties`
- 배지: 없음
- 설명: 영상 제어 UI의 크기를 설정합니다. 0보다 큰 값만 사용할 수 있습니다.

<a id="member-boolean-ignoremaplayercheck-0002-fd6014cd"></a>
### `boolean IgnoreMapLayerCheck`
- 종류: `Properties`
- 배지: 없음
- 설명: SortingLayer에 Map Layer 이름을 지정했을 때 자동 치환을 수행하지 않습니다.

<a id="member-vector2-localscale-0003-4c18179b"></a>
### `Vector2 LocalScale`
- 종류: `Properties`
- 배지: 없음
- 설명: 영상의 크기를 설정합니다. 0보다 큰 값만 사용할 수 있습니다.

<a id="member-int32-orderinlayer-0004-6e358d3f"></a>
### `int32 OrderInLayer`
- 종류: `Properties`
- 배지: 없음
- 설명: 같은 Layer 내의 우선순위를 결정합니다. 수가 클수록 앞에 보입니다.

<a id="member-boolean-showcontroller-0005-3dc7ffb2"></a>
### `boolean ShowController`
- 종류: `Properties`
- 배지: 없음
- 설명: 영상 제어 UI 표시 여부를 설정합니다.

<a id="member-string-sortinglayer-0006-6adc8ef8"></a>
### `string SortingLayer`
- 종류: `Properties`
- 배지: 없음
- 설명: 2개 이상의 엔티티가 겹쳤을 때 Sorting Layer에 따라 보이는 우선순위가 결정됩니다.

<a id="member-boolean-loop-0007-338ddfe4"></a>
### `boolean Loop`
- 종류: `Properties` · 상속: `YoutubePlayerCommonComponent`
- 배지: 없음
- 설명: 영상의 반복 재생 여부를 설정합니다.

<a id="member-boolean-playonawake-0008-5b479a1d"></a>
### `boolean PlayOnAwake`
- 종류: `Properties` · 상속: `YoutubePlayerCommonComponent`
- 배지: 없음
- 설명: 월드 시작 시 영상 재생 여부를 설정합니다.

<a id="member-float-playspeed-0009-c9cfe977"></a>
### `float PlaySpeed`
- 종류: `Properties` · 상속: `YoutubePlayerCommonComponent`
- 배지: `Sync`
- 설명: 영상의 재생 속도를 설정합니다. 0.5부터 3 사이의 값을 사용할 수 있습니다.

<a id="member-boolean-shuffle-0010-a7329475"></a>
### `boolean Shuffle`
- 종류: `Properties` · 상속: `YoutubePlayerCommonComponent`
- 배지: 없음
- 설명: 값이 true일 경우 Urls에 지정한 영상들을 무작위 순서로 재생합니다.

<a id="member-list-string-urls-0011-745ce22f"></a>
### `List<string> Urls`
- 종류: `Properties` · 상속: `YoutubePlayerCommonComponent`
- 배지: 없음
- 설명: 영상 Url들을 지정합니다.

<a id="member-float-volume-0012-b2ba596f"></a>
### `float Volume`
- 종류: `Properties` · 상속: `YoutubePlayerCommonComponent`
- 배지: `Sync`
- 설명: 음량 크기를 설정합니다. 0부터 1 사이의 값을 사용할 수 있습니다.

<a id="member-boolean-enable-0013-7f254d42"></a>
### `boolean Enable`
- 종류: `Properties` · 상속: `Component`
- 배지: `Sync`
- 설명: 컴포넌트 활성화 여부를 확인합니다.

<a id="member-boolean-enableinhierarchy-0014-b7b4cf30"></a>
### `boolean EnableInHierarchy`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`, `HideFromInspector`
- 설명: 계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다.

<a id="member-entity-entity-0015-45466671"></a>
### `Entity Entity`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`
- 설명: 이 컴포넌트를 소유한 엔티티입니다.

<a id="member-void-clearscreen-string-targetuserid-nil-0016-e5adf88d"></a>
### `void ClearScreen(string targetUserId = nil)`
- 종류: `Methods` · 상속: `YoutubePlayerCommonComponent`
- 배지: `Client`
- 설명: 영상 재생을 정지하고, 화면을 지웁니다.

<a id="member-void-jump-int32-timeinseconds-string-targetuserid-nil-0017-1f036dc3"></a>
### `void Jump(int32 timeInSeconds, string targetUserId = nil)`
- 종류: `Methods` · 상속: `YoutubePlayerCommonComponent`
- 배지: `Client`
- 설명: 재생 지점을 특정 시간으로 옮깁니다. 시간 단위는 초 단위 정수입니다.

<a id="member-void-pause-string-targetuserid-nil-0018-48d4697f"></a>
### `void Pause(string targetUserId = nil)`
- 종류: `Methods` · 상속: `YoutubePlayerCommonComponent`
- 배지: `Client`
- 설명: 영상 재생을 일시 정지합니다.

<a id="member-void-play-string-targetuserid-nil-0019-8eada11f"></a>
### `void Play(string targetUserId = nil)`
- 종류: `Methods` · 상속: `YoutubePlayerCommonComponent`
- 배지: `Client`
- 설명: 모든 영상을 처음부터 다시 재생합니다.

<a id="member-void-playpause-string-targetuserid-nil-0020-5b941251"></a>
### `void PlayPause(string targetUserId = nil)`
- 종류: `Methods` · 상속: `YoutubePlayerCommonComponent`
- 배지: `Client`
- 설명: 재생 중인 영상을 정지시키거나 일시 정지된 영상을 재생합니다.

<a id="member-boolean-isclient-0021-1a2ed48b"></a>
### `boolean IsClient()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다.

<a id="member-boolean-isserver-0022-824d5918"></a>
### `boolean IsServer()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다.

<a id="member-orderinlayerchangedevent-0023-491b88a0"></a>
### `OrderInLayerChangedEvent`
- 종류: `Events`
- 배지: 없음
- 설명: Component의 OrderInLayer가 변경되었을 때 발생하는 이벤트입니다.

<a id="member-sortinglayerchangedevent-0024-1416929e"></a>
### `SortingLayerChangedEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 컴포넌트의 SortingLayer가 변경되었을 때 발생하는 이벤트입니다.

<!-- OFFICIAL_CONTENT_START postId=375 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

Youtube 영상을 월드 공간에서 재생하는 기능을 제공합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">ControllerScale</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">영상 제어 UI의 크기를 설정합니다. 0보다 큰 값만 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">IgnoreMapLayerCheck</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">SortingLayer에 Map Layer 이름을 지정했을 때 자동 치환을 수행하지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">LocalScale</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">영상의 크기를 설정합니다. 0보다 큰 값만 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">OrderInLayer</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">같은 Layer 내의 우선순위를 결정합니다. 수가 클수록 앞에 보입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">ShowController</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">영상 제어 UI 표시 여부를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">SortingLayer</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">2개 이상의 엔티티가 겹쳤을 때 Sorting Layer에 따라 보이는 우선순위가 결정됩니다. </td> </tr> </tbody> </table>

##### inherited from YoutubePlayerCommonComponent:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Loop</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">영상의 반복 재생 여부를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">PlayOnAwake</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">월드 시작 시 영상 재생 여부를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">PlaySpeed</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">영상의 재생 속도를 설정합니다. 0.5부터 3 사이의 값을 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Shuffle</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">값이 true일 경우 Urls에 지정한 영상들을 무작위 순서로 재생합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1012--list-1.md>List&lt;string&gt;</a></span> <span style="font-weight:bold">Urls</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">영상 Url들을 지정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">Volume</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">음량 크기를 설정합니다. 0부터 1 사이의 값을 사용할 수 있습니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Enable</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">컴포넌트 활성화 여부를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableInHierarchy</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 컴포넌트를 소유한 엔티티입니다. </td> </tr> </tbody> </table>

# Methods

##### inherited from YoutubePlayerCommonComponent:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">ClearScreen</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">targetUserId</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/033db83db96f1a0f-Client.svg" alt="Client" title="클라이언트에서 실행되는 함수입니다. 서버에서 호출시, 클라이언트들에게 전달해 호출합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">영상 재생을 정지하고, 화면을 지웁니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Jump</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">timeInSeconds</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">targetUserId</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/033db83db96f1a0f-Client.svg" alt="Client" title="클라이언트에서 실행되는 함수입니다. 서버에서 호출시, 클라이언트들에게 전달해 호출합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">재생 지점을 특정 시간으로 옮깁니다. 시간 단위는 초 단위 정수입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Pause</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">targetUserId</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/033db83db96f1a0f-Client.svg" alt="Client" title="클라이언트에서 실행되는 함수입니다. 서버에서 호출시, 클라이언트들에게 전달해 호출합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">영상 재생을 일시 정지합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Play</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">targetUserId</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/033db83db96f1a0f-Client.svg" alt="Client" title="클라이언트에서 실행되는 함수입니다. 서버에서 호출시, 클라이언트들에게 전달해 호출합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">모든 영상을 처음부터 다시 재생합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">PlayPause</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">targetUserId</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/033db83db96f1a0f-Client.svg" alt="Client" title="클라이언트에서 실행되는 함수입니다. 서버에서 호출시, 클라이언트들에게 전달해 호출합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">재생 중인 영상을 정지시키거나 일시 정지된 영상을 재생합니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsClient</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsServer</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>

# Events
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p409--orderinlayerchangedevent.md>OrderInLayerChangedEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Component의 OrderInLayer가 변경되었을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p392--sortinglayerchangedevent.md>SortingLayerChangedEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">컴포넌트의 SortingLayer가 변경되었을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>

# Examples
재생하고 싶은 영상 Youtube 영상의 url을 입력하고, 특정 키를 눌러 영상 재생, 정지를 제어하는 예제입니다.

```lua
Property:
[None]
YoutubePlayerWorldComponent youtubePlayer = nil

Method:
[client only]
void OnBeginPlay ()
{
	self.youtubePlayer = self.Entity.YoutubePlayerWorldComponent
	self.youtubePlayer.Urls = {"Http://WebUrl"}
}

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
	 
	if key == KeyboardKey.Alpha1 then
		self.youtubePlayer:Play()
	elseif key == KeyboardKey.Alpha2 then
		self.youtubePlayer:Pause()
	elseif key == KeyboardKey.Alpha3 then
		self.youtubePlayer:Jump(20)
	elseif key == KeyboardKey.Alpha4 then
		self.youtubePlayer:PlayPause()
	end
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=../events/p440--keydownevent.md>KeyDownEvent</a></span>
* [영상 재생시키기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p539.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=375 -->
