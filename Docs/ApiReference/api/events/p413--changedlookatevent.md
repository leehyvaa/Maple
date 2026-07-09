---
id: 413
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/ChangedLookAtEvent"
content_sha256: 6f3b14e6cea4a2604708950357a7056b958df244f3570641a63723338a15730d
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 2
html_tables: 2
type_badges: []
full_official_content: true
---

# ChangedLookAtEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `ChangedLookAtEvent`
- 분류: `Events / ChangedLookAtEvent`
- 페이지 ID: `413`
- 멤버 행: `2`
- 원문 HTML 표: `2`
- 섹션별 멤버: `Properties` 1, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p413.json) · [원본 content](../../_source/pages/p413.md) · [원본 info](../../_source/info/p413.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/ChangedLookAtEvent)

## 멤버 빠른 찾기

<a id="member-float-lookatx-0001-19be7531"></a>
### `float LookAtX`
- 종류: `Properties`
- 배지: 없음
- 설명: 음수일 경우 왼쪽, 양수일 경우 오른쪽입니다.

<a id="member-changedlookatevent-float-lookatx-0-0002-9e38c6f0"></a>
### `ChangedLookAtEvent(float lookAtX = 0)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 ChangedLookAtEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=413 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

PlayerControllerComponent에서 캐릭터가 바라보는 방향이 변경될 때 발생합니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* PlayerControllerComponent <img src="../../assets/media/b8260c5e5a7c6586-Server,Client.svg" alt="Space:Server,Client" title="Server, Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">LookAtX</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">음수일 경우 왼쪽, 양수일 경우 오른쪽입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">ChangedLookAtEvent</span>(<span style="color:#3167ad">float</span> <span style="font-weight:normal">lookAtX</span> = <span style="font-weight:normal">0</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 ChangedLookAtEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=413 -->
