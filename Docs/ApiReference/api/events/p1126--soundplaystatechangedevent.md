---
id: 1126
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/SoundPlayStateChangedEvent"
content_sha256: c5f45dd1e9e6f64b3e06d4bb233cb7aa1c1879b3f09c10b5b175ce5b9e4b6921
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 2
html_tables: 2
type_badges: []
full_official_content: true
---

# SoundPlayStateChangedEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `SoundPlayStateChangedEvent`
- 분류: `Events / SoundPlayStateChangedEvent`
- 페이지 ID: `1126`
- 멤버 행: `2`
- 원문 HTML 표: `2`
- 섹션별 멤버: `Properties` 1, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p1126.json) · [원본 content](../../_source/pages/p1126.md) · [원본 info](../../_source/info/p1126.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/SoundPlayStateChangedEvent)

## 멤버 빠른 찾기

<a id="member-soundplaystate-state-0001-aad81371"></a>
### `SoundPlayState State`
- 종류: `Properties`
- 배지: 없음
- 설명: 변경된 사운드의 재생 상태입니다.

<a id="member-soundplaystatechangedevent-soundplaystate-state-soundplaystate.stop-0002-de86a8c0"></a>
### `SoundPlayStateChangedEvent(SoundPlayState state = SoundPlayState.Stop)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 SoundPlayStateChangedEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=1126 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

SoundService의 BGM, SoundComponent의 효과음 재생 상태가 변경될 때 발생하는 이벤트입니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* SoundComponent <img src="../../assets/media/b15c992f60e54717-Client.svg" alt="Space:Client" title="Client에서 이벤트가 발생합니다." data-nodeid="4">
* SoundService <img src="../../assets/media/b15c992f60e54717-Client.svg" alt="Space:Client" title="Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p1125--soundplaystate.md>SoundPlayState</a></span> <span style="font-weight:bold">State</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">변경된 사운드의 재생 상태입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">SoundPlayStateChangedEvent</span>(<span style="color:#3167ad">SoundPlayState</span> <span style="font-weight:normal">state</span> = <span style="font-weight:normal">SoundPlayState.Stop</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 SoundPlayStateChangedEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1126 -->
