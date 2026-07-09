---
id: 616
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/KinematicbodyJumpEvent"
content_sha256: 5cd75ebd948c47e94d9f1f363e70190a3402c47712b78f5b75c397534b1f2090
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 3
html_tables: 3
type_badges: []
full_official_content: true
---

# KinematicbodyJumpEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `KinematicbodyJumpEvent`
- 분류: `Events / KinematicbodyJumpEvent`
- 페이지 ID: `616`
- 멤버 행: `3`
- 원문 HTML 표: `3`
- 섹션별 멤버: `Properties` 2, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p616.json) · [원본 content](../../_source/pages/p616.md) · [원본 info](../../_source/info/p616.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/KinematicbodyJumpEvent)

## 멤버 빠른 찾기

<a id="member-boolean-isjumping-0001-240be4fd"></a>
### `boolean IsJumping`
- 종류: `Properties`
- 배지: 없음
- 설명: 점프 중인지의 여부를 확인합니다.

<a id="member-kinematicbodycomponent-kinematicbody-0002-9f473dae"></a>
### `KinematicbodyComponent Kinematicbody`
- 종류: `Properties`
- 배지: 없음
- 설명: 이벤트가 발생한 KinematicbodyComponent입니다.

<a id="member-kinematicbodyjumpevent-boolean-isjumping-false-kinematicbodycomponent-kinematicb-0003-8ced82a4"></a>
### `KinematicbodyJumpEvent(boolean isJumping = false, KinematicbodyComponent kinematicbody = nil)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 KinematicbodyJumpEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=616 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

점프 상태가 변경될 때 발생하는 이벤트입니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* KinematicbodyComponent <img src="../../assets/media/b8260c5e5a7c6586-Server,Client.svg" alt="Space:Server,Client" title="Server, Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">IsJumping</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">점프 중인지의 여부를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../components/p598--kinematicbodycomponent.md>KinematicbodyComponent</a></span> <span style="font-weight:bold">Kinematicbody</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트가 발생한 KinematicbodyComponent입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">KinematicbodyJumpEvent</span>(<span style="color:#3167ad">boolean</span> <span style="font-weight:normal">isJumping</span> = <span style="font-weight:normal">false</span>, <span style="color:#3167ad">KinematicbodyComponent</span> <span style="font-weight:normal">kinematicbody</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 KinematicbodyJumpEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=616 -->
