---
id: 411
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/KeyHoldEvent"
content_sha256: ab9dc48e8215e5e34f46c6a618d7207a0706d26aeecaaec21be99c9dbee61449
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 3
html_tables: 3
type_badges: []
full_official_content: true
---

# KeyHoldEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `KeyHoldEvent`
- 분류: `Events / KeyHoldEvent`
- 페이지 ID: `411`
- 멤버 행: `3`
- 원문 HTML 표: `3`
- 섹션별 멤버: `Properties` 2, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p411.json) · [원본 content](../../_source/pages/p411.md) · [원본 info](../../_source/info/p411.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/KeyHoldEvent)

## 멤버 빠른 찾기

<a id="member-float-inputvalue-0001-702dd66e"></a>
### `float inputValue`
- 종류: `Properties`
- 배지: 없음
- 설명: 입력 이벤트의 입력 강도 나타냅니다. 키보드 입력 값은 1.0입니다. JoystickComponent를 통한 입력에서는 1.0 이하의 값을 가질 수 있습니다.

<a id="member-keyboardkey-key-0002-ba6aec6e"></a>
### `KeyboardKey key`
- 종류: `Properties`
- 배지: 없음
- 설명: 누르고 있는 Key입니다.

<a id="member-keyholdevent-keyboardkey-key-keyboardkey.none-0003-27782b7e"></a>
### `KeyHoldEvent(KeyboardKey key = KeyboardKey.None)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 KeyHoldEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=411 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

Key를 누르는 동안 발생합니다. 짧게 누르면 발생하지 않습니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* InputService <img src="../../assets/media/b15c992f60e54717-Client.svg" alt="Space:Client" title="Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">inputValue</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력 이벤트의 입력 강도 나타냅니다. 키보드 입력 값은 1.0입니다. JoystickComponent를 통한 입력에서는 1.0 이하의 값을 가질 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p875--keyboardkey.md>KeyboardKey</a></span> <span style="font-weight:bold">key</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">누르고 있는 Key입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">KeyHoldEvent</span>(<span style="color:#3167ad">KeyboardKey</span> <span style="font-weight:normal">key</span> = <span style="font-weight:normal">KeyboardKey.None</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 KeyHoldEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=411 -->
