---
id: 619
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/SpriteAnimPlayerChangeFrameEvent"
content_sha256: 12752cdf1312f8f1354a538d29a8b1258db1fefe98980cf8da49a31995b03fd4
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 5
html_tables: 5
type_badges: []
full_official_content: true
---

# SpriteAnimPlayerChangeFrameEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `SpriteAnimPlayerChangeFrameEvent`
- 분류: `Events / SpriteAnimPlayerChangeFrameEvent`
- 페이지 ID: `619`
- 멤버 행: `5`
- 원문 HTML 표: `5`
- 상속 출처: `SpriteAnimPlayerEvent`
- 섹션별 멤버: `Properties` 4, `Constructors` 1
- 배지: `ReadOnly` 4

## 소스

[원본 API JSON](../../_source/api/p619.json) · [원본 content](../../_source/pages/p619.md) · [원본 info](../../_source/info/p619.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/SpriteAnimPlayerChangeFrameEvent)

## 멤버 빠른 찾기

<a id="member-int32-frameindex-0001-6b42e66d"></a>
### `int32 FrameIndex`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 갱신된 프레임 번호입니다.

<a id="member-boolean-reverseplaying-0002-e58e16e5"></a>
### `boolean ReversePlaying`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 역 재생 여부를 나타냅니다.

<a id="member-int32-totalframecount-0003-a2d5aaef"></a>
### `int32 TotalFrameCount`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 스프라이트 애니메이션을 구성하는 총 프레임 수입니다.

<a id="member-iembeddedspriteanimplayer-animplayer-0004-5ef468e2"></a>
### `IEmbeddedSpriteAnimPlayer AnimPlayer`
- 종류: `Properties` · 상속: `SpriteAnimPlayerEvent`
- 배지: `ReadOnly`
- 설명: 애니메이션 플레이어입니다.

<a id="member-spriteanimplayerchangeframeevent-iembeddedspriteanimplayer-animplayer-nil-int32--0005-a63ac753"></a>
### `SpriteAnimPlayerChangeFrameEvent(IEmbeddedSpriteAnimPlayer animPlayer = nil, int32 frameIndex = -1, boolean reversePlaying = false, int32 totalFrameCount = 0)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 SpriteAnimPlayerChangeFrameEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=619 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

스프라이트 애니메이션의 프레임이 바뀔 때 발생하는 이벤트입니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* ClimbableSpriteRendererComponent <img src="../../assets/media/b15c992f60e54717-Client.svg" alt="Space:Client" title="Client에서 이벤트가 발생합니다." data-nodeid="4">
* SpriteRendererComponent <img src="../../assets/media/b15c992f60e54717-Client.svg" alt="Space:Client" title="Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">FrameIndex</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">갱신된 프레임 번호입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">ReversePlaying</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">역 재생 여부를 나타냅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">TotalFrameCount</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스프라이트 애니메이션을 구성하는 총 프레임 수입니다. </td> </tr> </tbody> </table>

##### inherited from SpriteAnimPlayerEvent:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">IEmbeddedSpriteAnimPlayer</span> <span style="font-weight:bold">AnimPlayer</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">애니메이션 플레이어입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">SpriteAnimPlayerChangeFrameEvent</span>(<span style="color:#3167ad">IEmbeddedSpriteAnimPlayer</span> <span style="font-weight:normal">animPlayer</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">frameIndex</span> = <span style="font-weight:normal">-1</span>, <span style="color:#3167ad">boolean</span> <span style="font-weight:normal">reversePlaying</span> = <span style="font-weight:normal">false</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">totalFrameCount</span> = <span style="font-weight:normal">0</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 SpriteAnimPlayerChangeFrameEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=619 -->
