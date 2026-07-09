---
id: 911
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/MouseMoveEvent"
content_sha256: b9761e9b188c4754a0e1e2894ed9f1cd22d49c971dd4cb3ce0bd43525ad196fe
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 2
html_tables: 2
type_badges: []
full_official_content: true
---

# MouseMoveEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `MouseMoveEvent`
- 분류: `Events / MouseMoveEvent`
- 페이지 ID: `911`
- 멤버 행: `2`
- 원문 HTML 표: `2`
- 섹션별 멤버: `Properties` 1, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p911.json) · [원본 content](../../_source/pages/p911.md) · [원본 info](../../_source/info/p911.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/MouseMoveEvent)

## 멤버 빠른 찾기

<a id="member-vector2-mousedelta-0001-9d493df6"></a>
### `Vector2 MouseDelta`
- 종류: `Properties`
- 배지: 없음
- 설명: 마우스의 수평, 수직 이동량을 나타냅니다. 오른쪽, 위쪽으로 이동하면 양수이고, 왼쪽, 아래쪽으로 이동하면 음수입니다.

<a id="member-mousemoveevent-vector2-mousedelta-vector2-0-0-0002-7cc6b0f5"></a>
### `MouseMoveEvent(Vector2 mouseDelta = Vector2(0, 0))`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 MouseMoveEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=911 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

마우스가 움직일 때 InputService에서 발생하는 이벤트입니다. <br/><br/>이 Event는 아래 API에 의해 발생합니다.
* InputService <img src="../../assets/media/b15c992f60e54717-Client.svg" alt="Space:Client" title="Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">MouseDelta</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">마우스의 수평, 수직 이동량을 나타냅니다. 오른쪽, 위쪽으로 이동하면 양수이고, 왼쪽, 아래쪽으로 이동하면 음수입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">MouseMoveEvent</span>(<span style="color:#3167ad">Vector2</span> <span style="font-weight:normal">mouseDelta</span> = <span style="font-weight:normal">Vector2(0, 0)</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 MouseMoveEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=911 -->
