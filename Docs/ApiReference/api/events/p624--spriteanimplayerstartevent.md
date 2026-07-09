---
id: 624
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/SpriteAnimPlayerStartEvent"
content_sha256: a0dba0a07da97d4fb84d1c583406f859a29e0e77cdfbe30a1cd4b3d31eb2055b
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 4
html_tables: 4
type_badges: []
full_official_content: true
---

# SpriteAnimPlayerStartEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `SpriteAnimPlayerStartEvent`
- 분류: `Events / SpriteAnimPlayerStartEvent`
- 페이지 ID: `624`
- 멤버 행: `4`
- 원문 HTML 표: `4`
- 상속 출처: `SpriteAnimPlayerEvent`
- 섹션별 멤버: `Properties` 3, `Constructors` 1
- 배지: `ReadOnly` 3

## 소스

[원본 API JSON](../../_source/api/p624.json) · [원본 content](../../_source/pages/p624.md) · [원본 info](../../_source/info/p624.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/SpriteAnimPlayerStartEvent)

## 멤버 빠른 찾기

<a id="member-float-clipplayrate-0001-f12e2f4e"></a>
### `float ClipPlayRate`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 클립 재생 속도입니다.

<a id="member-spriteanimclipplaytype-clipplaytype-0002-3a3d2910"></a>
### `SpriteAnimClipPlayType ClipPlayType`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 클립을 재생하는 방식입니다.

<a id="member-iembeddedspriteanimplayer-animplayer-0003-5ef468e2"></a>
### `IEmbeddedSpriteAnimPlayer AnimPlayer`
- 종류: `Properties` · 상속: `SpriteAnimPlayerEvent`
- 배지: `ReadOnly`
- 설명: 애니메이션 플레이어입니다.

<a id="member-spriteanimplayerstartevent-iembeddedspriteanimplayer-animplayer-nil-spriteanimcl-0004-0d356f2c"></a>
### `SpriteAnimPlayerStartEvent(IEmbeddedSpriteAnimPlayer animPlayer = nil, SpriteAnimClipPlayType clipPlayType = SpriteAnimClipPlayType.Onetime, float clipPlayRate = 1)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 SpriteAnimPlayerStartEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=624 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

스프라이트 애니메이션 재생이 시작될 때 발생하는 이벤트입니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* ClimbableSpriteRendererComponent <img src="../../assets/media/b15c992f60e54717-Client.svg" alt="Space:Client" title="Client에서 이벤트가 발생합니다." data-nodeid="4">
* SpriteRendererComponent <img src="../../assets/media/b15c992f60e54717-Client.svg" alt="Space:Client" title="Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">ClipPlayRate</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">클립 재생 속도입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p895--spriteanimclipplaytype.md>SpriteAnimClipPlayType</a></span> <span style="font-weight:bold">ClipPlayType</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">클립을 재생하는 방식입니다. </td> </tr> </tbody> </table>

##### inherited from SpriteAnimPlayerEvent:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">IEmbeddedSpriteAnimPlayer</span> <span style="font-weight:bold">AnimPlayer</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">애니메이션 플레이어입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">SpriteAnimPlayerStartEvent</span>(<span style="color:#3167ad">IEmbeddedSpriteAnimPlayer</span> <span style="font-weight:normal">animPlayer</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">SpriteAnimClipPlayType</span> <span style="font-weight:normal">clipPlayType</span> = <span style="font-weight:normal">SpriteAnimClipPlayType.Onetime</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">clipPlayRate</span> = <span style="font-weight:normal">1</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 SpriteAnimPlayerStartEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=624 -->
