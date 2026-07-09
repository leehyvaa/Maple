---
id: 444
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/TextInputEndEditEvent"
content_sha256: 6fdd92fe8abba6d9405618b4b77ed5adc67d627249045711e41bac12f75e8328
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 2
html_tables: 2
type_badges: []
full_official_content: true
---

# TextInputEndEditEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `TextInputEndEditEvent`
- 분류: `Events / TextInputEndEditEvent`
- 페이지 ID: `444`
- 멤버 행: `2`
- 원문 HTML 표: `2`
- 섹션별 멤버: `Properties` 1, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p444.json) · [원본 content](../../_source/pages/p444.md) · [원본 info](../../_source/info/p444.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/TextInputEndEditEvent)

## 멤버 빠른 찾기

<a id="member-string-text-0001-a0c7c72c"></a>
### `string text`
- 종류: `Properties`
- 배지: 없음
- 설명: 변경 완료된 텍스트입니다.

<a id="member-textinputendeditevent-string-text-nil-0002-fb70f9cc"></a>
### `TextInputEndEditEvent(string text = nil)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 TextInputEndEditEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=444 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

InputField의 값 변경이 완료되었을 때 발생하는 이벤트입니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* TextGUIRendererInputComponent <img src="../../assets/media/b15c992f60e54717-Client.svg" alt="Space:Client" title="Client에서 이벤트가 발생합니다." data-nodeid="4">
* TextInputComponent <img src="../../assets/media/b15c992f60e54717-Client.svg" alt="Space:Client" title="Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">text</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">변경 완료된 텍스트입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">TextInputEndEditEvent</span>(<span style="color:#3167ad">string</span> <span style="font-weight:normal">text</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 TextInputEndEditEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=444 -->
