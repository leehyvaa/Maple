---
id: 467
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/AttackEvent"
content_sha256: 4c448109134ef3de4e3757df00a2928cf8f42687b791cac3e94da666c26407df
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 2
html_tables: 2
type_badges: []
full_official_content: true
---

# AttackEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `AttackEvent`
- 분류: `Events / AttackEvent`
- 페이지 ID: `467`
- 멤버 행: `2`
- 원문 HTML 표: `2`
- 섹션별 멤버: `Properties` 1, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p467.json) · [원본 content](../../_source/pages/p467.md) · [원본 info](../../_source/info/p467.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/AttackEvent)

## 멤버 빠른 찾기

<a id="member-entity-defenderentity-0001-7cd23450"></a>
### `Entity DefenderEntity`
- 종류: `Properties`
- 배지: 없음
- 설명: 피격자 엔티티입니다.

<a id="member-attackevent-entity-defenderentity-nil-0002-2f59e320"></a>
### `AttackEvent(Entity defenderEntity = nil)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 AttackEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=467 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

엔티티가 공격할 때 발생하는 이벤트입니다. AttackComponent에서 발생합니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* AttackComponent <img src="../../assets/media/b8260c5e5a7c6586-Server,Client.svg" alt="Space:Server,Client" title="Server, Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">DefenderEntity</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">피격자 엔티티입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">AttackEvent</span>(<span style="color:#3167ad">Entity</span> <span style="font-weight:normal">defenderEntity</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 AttackEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=467 -->
