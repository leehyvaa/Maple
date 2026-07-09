---
id: 439
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/HitEvent"
content_sha256: 53bb7cacf7a27bfd6d3911a648ddafe8b262e293ec3edf1606c16cbf79225f55
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 8
html_tables: 8
type_badges: []
full_official_content: true
---

# HitEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `HitEvent`
- 분류: `Events / HitEvent`
- 페이지 ID: `439`
- 멤버 행: `8`
- 원문 HTML 표: `8`
- 섹션별 멤버: `Properties` 7, `Constructors` 1
- 배지: `Deprecated` 1

## 소스

[원본 API JSON](../../_source/api/p439.json) · [원본 content](../../_source/pages/p439.md) · [원본 info](../../_source/info/p439.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/HitEvent)

## 멤버 빠른 찾기

<a id="member-vector2-attackcenter-0001-e4c9c8d6"></a>
### `Vector2 AttackCenter`
- 종류: `Properties`
- 배지: 없음
- 설명: 공격이 이루어진 중점입니다.

<a id="member-entity-attackerentity-0002-037f336e"></a>
### `Entity AttackerEntity`
- 종류: `Properties`
- 배지: 없음
- 설명: 공격자 엔티티입니다. nil일 수도 있습니다.

<a id="member-list-integer-damages-0003-54706e82"></a>
### `List<integer> Damages`
- 종류: `Properties`
- 배지: 없음
- 설명: 분할 표시될 대미지 리스트입니다.

<a id="member-any-extra-0004-d74b223c"></a>
### `any Extra`
- 종류: `Properties`
- 배지: 없음
- 설명: 기타 공격 정보입니다.

<a id="member-hitfeedbackaction-feedbackaction-0005-981c5509"></a>
### `HitFeedbackAction FeedbackAction`
- 종류: `Properties`
- 배지: `Deprecated`
- 설명: 더는 사용하지 않는 프로퍼티입니다.

<a id="member-boolean-iscritical-0006-26a5b9ba"></a>
### `boolean IsCritical`
- 종류: `Properties`
- 배지: 없음
- 설명: 해당 공격이 크리티컬인지 확인합니다.

<a id="member-integer-totaldamage-0007-0dbe5b39"></a>
### `integer TotalDamage`
- 종류: `Properties`
- 배지: 없음
- 설명: 총 대미지입니다.

<a id="member-hitevent-vector2-attackcenter-vector2-0-0-entity-attackerentity-nil-list-integer-0008-7a42e6ec"></a>
### `HitEvent(Vector2 attackCenter = Vector2(0, 0), Entity attackerEntity = nil, List<integer> damages = nil, any extra = nil, HitFeedbackAction feedbackAction = HitFeedbackAction.Default, boolean isCritical = false, integer totalDamage = 0)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 HitEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=439 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

엔티티가 피격되었을 때 발생하는 이벤트입니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* HitComponent <img src="../../assets/media/b8260c5e5a7c6586-Server,Client.svg" alt="Space:Server,Client" title="Server, Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">AttackCenter</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">공격이 이루어진 중점입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">AttackerEntity</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">공격자 엔티티입니다. nil일 수도 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1012--list-1.md>List&lt;integer&gt;</a></span> <span style="font-weight:bold">Damages</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">분할 표시될 대미지 리스트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">any</span> <span style="font-weight:bold">Extra</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">기타 공격 정보입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p868--hitfeedbackaction.md>HitFeedbackAction</a></span> <span style="font-weight:bold">FeedbackAction</span> <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 프로퍼티입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">IsCritical</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">해당 공격이 크리티컬인지 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">integer</span> <span style="font-weight:bold">TotalDamage</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">총 대미지입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">HitEvent</span>(<span style="color:#3167ad">Vector2</span> <span style="font-weight:normal">attackCenter</span> = <span style="font-weight:normal">Vector2(0, 0)</span>, <span style="color:#3167ad">Entity</span> <span style="font-weight:normal">attackerEntity</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">List&lt;integer&gt;</span> <span style="font-weight:normal">damages</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">any</span> <span style="font-weight:normal">extra</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">HitFeedbackAction</span> <span style="font-weight:normal">feedbackAction</span> = <span style="font-weight:normal">HitFeedbackAction.Default</span>, <span style="color:#3167ad">boolean</span> <span style="font-weight:normal">isCritical</span> = <span style="font-weight:normal">false</span>, <span style="color:#3167ad">integer</span> <span style="font-weight:normal">totalDamage</span> = <span style="font-weight:normal">0</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 HitEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=439 -->
