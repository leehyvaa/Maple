---
id: 1167
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/BodyActionTypeChangeEvent"
content_sha256: b39ab4ca771f836ccadfc4274eba46a830bf57e120d77fb7c4d22eae8aea3548
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 6
html_tables: 6
type_badges: []
full_official_content: true
---

# BodyActionTypeChangeEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `BodyActionTypeChangeEvent`
- 분류: `Events / BodyActionTypeChangeEvent`
- 페이지 ID: `1167`
- 멤버 행: `6`
- 원문 HTML 표: `6`
- 섹션별 멤버: `Properties` 5, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p1167.json) · [원본 content](../../_source/pages/p1167.md) · [원본 info](../../_source/info/p1167.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/BodyActionTypeChangeEvent)

## 멤버 빠른 찾기

<a id="member-string-actiontype-0001-22613dae"></a>
### `string actionType`
- 종류: `Properties`
- 배지: 없음
- 설명: 변경된 bodyAction입니다.

<a id="member-int32-endframeindex-0002-a9198dad"></a>
### `int32 endFrameIndex`
- 종류: `Properties`
- 배지: 없음
- 설명: 재생되는 애니메이션의 끝 프레임을 지정합니다. 애니메이션의 총 프레임 개수를 넘을 수 없습니다.

<a id="member-boolean-needresetaction-0003-41d1cc2d"></a>
### `boolean needResetAction`
- 종류: `Properties`
- 배지: 없음
- 설명: 대상 아바타가 이미 동일한 상태를 재생 중일 때 명시적으로 처음부터 재생하도록 합니다.

<a id="member-float-playrate-0004-191f01e9"></a>
### `float playRate`
- 종류: `Properties`
- 배지: 없음
- 설명: 아바타 애니메이션의 재생 속도입니다.

<a id="member-int32-startframeindex-0005-ab64af75"></a>
### `int32 startFrameIndex`
- 종류: `Properties`
- 배지: 없음
- 설명: 재생되는 애니메이션의 시작 프레임을 지정합니다

<a id="member-bodyactiontypechangeevent-boolean-needresetaction-false-string-actiontype-int32--0006-59742223"></a>
### `BodyActionTypeChangeEvent(boolean needResetAction = false, string actionType = "", int32 startFrameIndex = 0, int32 endFrameIndex = 2147483647, float playRate = 1)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정된 동일 상태 재생 여부, BodyAction 이름, 시작, 종료 프레임, 재생 속도로 초기화 합니다.

<!-- OFFICIAL_CONTENT_START postId=1167 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

BodyAction의 이름을 통해 ActionState를 변경할 때 사용하는 이벤트입니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">actionType</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">변경된 bodyAction입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">endFrameIndex</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">재생되는 애니메이션의 끝 프레임을 지정합니다. 애니메이션의 총 프레임 개수를 넘을 수 없습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">needResetAction</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">대상 아바타가 이미 동일한 상태를 재생 중일 때 명시적으로 처음부터 재생하도록 합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">playRate</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">아바타 애니메이션의 재생 속도입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">startFrameIndex</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">재생되는 애니메이션의 시작 프레임을 지정합니다 </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">BodyActionTypeChangeEvent</span>(<span style="color:#3167ad">boolean</span> <span style="font-weight:normal">needResetAction</span> = <span style="font-weight:normal">false</span>, <span style="color:#3167ad">string</span> <span style="font-weight:normal">actionType</span> = <span style="font-weight:normal">""</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">startFrameIndex</span> = <span style="font-weight:normal">0</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">endFrameIndex</span> = <span style="font-weight:normal">2147483647</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">playRate</span> = <span style="font-weight:normal">1</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 동일 상태 재생 여부, BodyAction 이름, 시작, 종료 프레임, 재생 속도로 초기화 합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1167 -->
