---
id: 1303
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/SpriteGUIAnimPlayerEndFrameEvent"
content_sha256: f9a3f961ecd13564dc331c0ba2c1c5673e54a93da74b9233a0203db9c14eb886
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 5
html_tables: 5
type_badges: []
full_official_content: true
---

# SpriteGUIAnimPlayerEndFrameEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `SpriteGUIAnimPlayerEndFrameEvent`
- 분류: `Events / SpriteGUIAnimPlayerEndFrameEvent`
- 페이지 ID: `1303`
- 멤버 행: `5`
- 원문 HTML 표: `5`
- 섹션별 멤버: `Properties` 4, `Constructors` 1
- 배지: `ReadOnly` 3

## 소스

[원본 API JSON](../../_source/api/p1303.json) · [원본 content](../../_source/pages/p1303.md) · [원본 info](../../_source/info/p1303.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/SpriteGUIAnimPlayerEndFrameEvent)

## 멤버 빠른 찾기

<a id="member-entity-entity-0001-45466671"></a>
### `Entity Entity`
- 종류: `Properties`
- 배지: 없음
- 설명: 이벤트가 발생한 엔티티입니다.

<a id="member-int32-frameindex-0002-6b42e66d"></a>
### `int32 FrameIndex`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 프레임 번호입니다.

<a id="member-boolean-reverseplaying-0003-e58e16e5"></a>
### `boolean ReversePlaying`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 역 재생 여부를 나타냅니다.

<a id="member-int32-totalframecount-0004-a2d5aaef"></a>
### `int32 TotalFrameCount`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 스프라이트 애니메이션을 구성하는 총 프레임 수입니다.

<a id="member-spriteguianimplayerendframeevent-entity-entity-nil-int32-frameindex-1-boolean-re-0005-7a984676"></a>
### `SpriteGUIAnimPlayerEndFrameEvent(Entity entity = nil, int32 frameIndex = -1, boolean reversePlaying = false, int32 totalFrameCount = 0)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 SpriteGUIAnimPlayerEndFrameEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=1303 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

지정한 값으로 SpriteAnimPlayerEndEvent를 초기화합니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* SpriteGUIRendererComponent <img src="../../assets/media/b15c992f60e54717-Client.svg" alt="Space:Client" title="Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트가 발생한 엔티티입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">FrameIndex</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">프레임 번호입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">ReversePlaying</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">역 재생 여부를 나타냅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">TotalFrameCount</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스프라이트 애니메이션을 구성하는 총 프레임 수입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">SpriteGUIAnimPlayerEndFrameEvent</span>(<span style="color:#3167ad">Entity</span> <span style="font-weight:normal">entity</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">frameIndex</span> = <span style="font-weight:normal">-1</span>, <span style="color:#3167ad">boolean</span> <span style="font-weight:normal">reversePlaying</span> = <span style="font-weight:normal">false</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">totalFrameCount</span> = <span style="font-weight:normal">0</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 SpriteGUIAnimPlayerEndFrameEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1303 -->
