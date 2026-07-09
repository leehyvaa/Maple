---
id: 399
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/PinchInOutEvent"
content_sha256: 7d4a9a5a6d055fe6afd106d477f51b9ae2d12841b1c4857b3b756bec44dda209
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 3
html_tables: 3
type_badges: []
full_official_content: true
---

# PinchInOutEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `PinchInOutEvent`
- 분류: `Events / PinchInOutEvent`
- 페이지 ID: `399`
- 멤버 행: `3`
- 원문 HTML 표: `3`
- 섹션별 멤버: `Properties` 2, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p399.json) · [원본 content](../../_source/pages/p399.md) · [원본 info](../../_source/info/p399.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/PinchInOutEvent)

## 멤버 빠른 찾기

<a id="member-float-pinchrate-0001-385ab26d"></a>
### `float PinchRate`
- 종류: `Properties`
- 배지: 없음
- 설명: 간격이 넓혀지거나 좁혀진 정도를 나타냅니다. 넓혀지면 양수, 좁혀지면 음수입니다.

<a id="member-vector2-touchpoint-0002-9f6004b1"></a>
### `Vector2 TouchPoint`
- 종류: `Properties`
- 배지: 없음
- 설명: 터치가 발생한 스크린 좌표입니다.

<a id="member-pinchinoutevent-float-pinchrate-0-0003-eda3d3db"></a>
### `PinchInOutEvent(float pinchRate = 0)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 PinchInOutEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=399 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

화면의 두 곳을 터치한 채로, 간격을 넓히거나 좁힐 때 InputService에서 발생합니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* InputService <img src="../../assets/media/b15c992f60e54717-Client.svg" alt="Space:Client" title="Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">PinchRate</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">간격이 넓혀지거나 좁혀진 정도를 나타냅니다. 넓혀지면 양수, 좁혀지면 음수입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">TouchPoint</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">터치가 발생한 스크린 좌표입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">PinchInOutEvent</span>(<span style="color:#3167ad">float</span> <span style="font-weight:normal">pinchRate</span> = <span style="font-weight:normal">0</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 PinchInOutEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=399 -->
