---
id: 407
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/StateChangeEvent"
content_sha256: 758b4d7cfc12eef42962fb01deddd3317edc1ef0966bb10e12d5abea3018defc
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 3
html_tables: 3
type_badges: []
full_official_content: true
---

# StateChangeEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `StateChangeEvent`
- 분류: `Events / StateChangeEvent`
- 페이지 ID: `407`
- 멤버 행: `3`
- 원문 HTML 표: `3`
- 섹션별 멤버: `Properties` 2, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p407.json) · [원본 content](../../_source/pages/p407.md) · [원본 info](../../_source/info/p407.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/StateChangeEvent)

## 멤버 빠른 찾기

<a id="member-string-currentstatename-0001-40aacf08"></a>
### `string CurrentStateName`
- 종류: `Properties`
- 배지: 없음
- 설명: 변경 이후 상태입니다.

<a id="member-string-prevstatename-0002-0d16487f"></a>
### `string PrevStateName`
- 종류: `Properties`
- 배지: 없음
- 설명: 변경 이전 상태입니다.

<a id="member-statechangeevent-string-currentstatename-nil-string-prevstatename-nil-0003-3d76392e"></a>
### `StateChangeEvent(string currentStateName = nil, string prevStateName = nil)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 기본값으로 StateChangeEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=407 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

상태가 변경될 때 발생하는 이벤트입니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* StateComponent <img src="../../assets/media/b8260c5e5a7c6586-Server,Client.svg" alt="Space:Server,Client" title="Server, Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">CurrentStateName</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">변경 이후 상태입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">PrevStateName</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">변경 이전 상태입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">StateChangeEvent</span>(<span style="color:#3167ad">string</span> <span style="font-weight:normal">currentStateName</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">string</span> <span style="font-weight:normal">prevStateName</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">기본값으로 StateChangeEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=407 -->
