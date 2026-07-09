---
id: 621
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/SpriteAnimPlayerEndEvent"
content_sha256: eb62d638575e9726a2dca0fad28e185137a3087d4ad442969cf5d652751fe7e9
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 2
html_tables: 2
type_badges: []
full_official_content: true
---

# SpriteAnimPlayerEndEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `SpriteAnimPlayerEndEvent`
- 분류: `Events / SpriteAnimPlayerEndEvent`
- 페이지 ID: `621`
- 멤버 행: `2`
- 원문 HTML 표: `2`
- 상속 출처: `SpriteAnimPlayerEvent`
- 섹션별 멤버: `Properties` 1, `Constructors` 1
- 배지: `ReadOnly` 1

## 소스

[원본 API JSON](../../_source/api/p621.json) · [원본 content](../../_source/pages/p621.md) · [원본 info](../../_source/info/p621.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/SpriteAnimPlayerEndEvent)

## 멤버 빠른 찾기

<a id="member-iembeddedspriteanimplayer-animplayer-0001-5ef468e2"></a>
### `IEmbeddedSpriteAnimPlayer AnimPlayer`
- 종류: `Properties` · 상속: `SpriteAnimPlayerEvent`
- 배지: `ReadOnly`
- 설명: 애니메이션 플레이어입니다.

<a id="member-spriteanimplayerendevent-iembeddedspriteanimplayer-animplayer-nil-0002-589a3611"></a>
### `SpriteAnimPlayerEndEvent(IEmbeddedSpriteAnimPlayer animPlayer = nil)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 SpriteAnimPlayerEndEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=621 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

스프라이트 애니메이션 재생이 끝날 때 발생하는 이벤트입니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* ClimbableSpriteRendererComponent <img src="../../assets/media/b15c992f60e54717-Client.svg" alt="Space:Client" title="Client에서 이벤트가 발생합니다." data-nodeid="4">
* SpriteRendererComponent <img src="../../assets/media/b15c992f60e54717-Client.svg" alt="Space:Client" title="Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties

##### inherited from SpriteAnimPlayerEvent:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">IEmbeddedSpriteAnimPlayer</span> <span style="font-weight:bold">AnimPlayer</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">애니메이션 플레이어입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">SpriteAnimPlayerEndEvent</span>(<span style="color:#3167ad">IEmbeddedSpriteAnimPlayer</span> <span style="font-weight:normal">animPlayer</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 SpriteAnimPlayerEndEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=621 -->
