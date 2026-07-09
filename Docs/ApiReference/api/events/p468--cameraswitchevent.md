---
id: 468
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/CameraSwitchEvent"
content_sha256: dbae5f6ef9b0cbb416a3a7e5b16deeca282a90707562d14f4fd9c56e226a2c62
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 3
html_tables: 3
type_badges: []
full_official_content: true
---

# CameraSwitchEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `CameraSwitchEvent`
- 분류: `Events / CameraSwitchEvent`
- 페이지 ID: `468`
- 멤버 행: `3`
- 원문 HTML 표: `3`
- 섹션별 멤버: `Properties` 2, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p468.json) · [원본 content](../../_source/pages/p468.md) · [원본 info](../../_source/info/p468.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/CameraSwitchEvent)

## 멤버 빠른 찾기

<a id="member-cameracomponent-previouscomponent-0001-847969db"></a>
### `CameraComponent PreviousComponent`
- 종류: `Properties`
- 배지: 없음
- 설명: 이전에 비추던 대상 CameraComponent입니다. nil일 수 있습니다.

<a id="member-cameracomponent-switchedcomponent-0002-6e9ec4ab"></a>
### `CameraComponent SwitchedComponent`
- 종류: `Properties`
- 배지: 없음
- 설명: 전환된 대상 CameraComponent입니다.

<a id="member-cameraswitchevent-cameracomponent-previouscomponent-nil-cameracomponent-switched-0003-061a596a"></a>
### `CameraSwitchEvent(CameraComponent previousComponent = nil, CameraComponent switchedComponent = nil)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정된 값으로 CameraSwitchEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=468 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

카메라가 비추는 대상이 전환될 때 발생하는 이벤트입니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* CameraService <img src="../../assets/media/b15c992f60e54717-Client.svg" alt="Space:Client" title="Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../components/p351--cameracomponent.md>CameraComponent</a></span> <span style="font-weight:bold">PreviousComponent</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이전에 비추던 대상 CameraComponent입니다. nil일 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../components/p351--cameracomponent.md>CameraComponent</a></span> <span style="font-weight:bold">SwitchedComponent</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">전환된 대상 CameraComponent입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">CameraSwitchEvent</span>(<span style="color:#3167ad">CameraComponent</span> <span style="font-weight:normal">previousComponent</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">CameraComponent</span> <span style="font-weight:normal">switchedComponent</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 값으로 CameraSwitchEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=468 -->
