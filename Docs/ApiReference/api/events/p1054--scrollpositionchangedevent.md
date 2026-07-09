---
id: 1054
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/ScrollPositionChangedEvent"
content_sha256: d8df42e87ee1331aaa672b54dc0b8f27458c0cd907d81866cb68a2819e5f632f
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 2
html_tables: 2
type_badges: []
full_official_content: true
---

# ScrollPositionChangedEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `ScrollPositionChangedEvent`
- 분류: `Events / ScrollPositionChangedEvent`
- 페이지 ID: `1054`
- 멤버 행: `2`
- 원문 HTML 표: `2`
- 섹션별 멤버: `Properties` 1, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p1054.json) · [원본 content](../../_source/pages/p1054.md) · [원본 info](../../_source/info/p1054.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/ScrollPositionChangedEvent)

## 멤버 빠른 찾기

<a id="member-vector2-normalizedposition-0001-6d61fe48"></a>
### `Vector2 NormalizedPosition`
- 종류: `Properties`
- 배지: 없음
- 설명: 스크롤바의 정규화된 위치입니다.

<a id="member-scrollpositionchangedevent-vector2-normalizedposition-vector2-0-0-0002-4533c23d"></a>
### `ScrollPositionChangedEvent(Vector2 normalizedPosition = Vector2(0, 0))`
- 종류: `Constructors`
- 배지: 없음
- 설명: _원문 설명 없음_

<!-- OFFICIAL_CONTENT_START postId=1054 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

스크롤이 가능한 UI Entity에서 스크롤 위치가 변경될 때 발생하는 이벤트입니다. UI Entity에 ScrollLayoutGroupComponent 또는 GridViewComponent가 있어야 이벤트가 발생합니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* GridViewComponent <img src="../../assets/media/b15c992f60e54717-Client.svg" alt="Space:Client" title="Client에서 이벤트가 발생합니다." data-nodeid="4">
* ScrollLayoutGroupComponent <img src="../../assets/media/b15c992f60e54717-Client.svg" alt="Space:Client" title="Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">NormalizedPosition</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스크롤바의 정규화된 위치입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">ScrollPositionChangedEvent</span>(<span style="color:#3167ad">Vector2</span> <span style="font-weight:normal">normalizedPosition</span> = <span style="font-weight:normal">Vector2(0, 0)</span>)  </th> </tr> </thead> <tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1054 -->
