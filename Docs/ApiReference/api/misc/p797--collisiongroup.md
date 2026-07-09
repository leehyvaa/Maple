---
id: 797
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/CollisionGroup"
content_sha256: b4481a4239a320916a8f656f2b6ee997a6b8c7433f472219eaf87d41557b6e1b
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 2
html_tables: 2
type_badges: []
full_official_content: true
---

# CollisionGroup

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `CollisionGroup`
- 분류: `Misc / CollisionGroup`
- 페이지 ID: `797`
- 멤버 행: `2`
- 원문 HTML 표: `2`
- 섹션별 멤버: `Properties` 1, `Methods` 1
- 배지: `ReadOnly` 1

## 소스

[원본 API JSON](../../_source/api/p797.json) · [원본 content](../../_source/pages/p797.md) · [원본 info](../../_source/info/p797.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/CollisionGroup)

## 멤버 빠른 찾기

<a id="member-string-id-0001-235956cb"></a>
### `string Id`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 이 충돌 그룹의 식별자입니다.

<a id="member-table-collisiongroup-getcollidegroups-0002-058c6fa3"></a>
### `table<CollisionGroup> GetCollideGroups()`
- 종류: `Methods`
- 배지: 없음
- 설명: 이 충돌 그룹과 충돌하는 충돌 그룹들을 테이블로 얻어옵니다.

<!-- OFFICIAL_CONTENT_START postId=797 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

충돌 그룹을 나타냅니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Id</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 충돌 그룹의 식별자입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;CollisionGroup&gt;</a></span></span> <span style="font-weight:bold">GetCollideGroups</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 충돌 그룹과 충돌하는 충돌 그룹들을 테이블로 얻어옵니다. </td> </tr> </tbody> </table>

# Examples
충돌 그룹을 다루는 예제입니다.

```lua
local trigger = self.Entity.TriggerComponent
local group = trigger.CollisionGroup
 
log (group)            -- 'collisiongroup/식별자'
log (group.Id)         -- 식별자
log (tostring(group))  -- 'collisiongroup/식별자'
 
-- 충돌 그룹 변경. CollisionGroups를 통해 기본 충돌 그룹 및 크리에이터가 만든 충돌 그룹에 접근할 수 있습니다.
trigger.CollisionGroup = CollisionGroups.Default
```


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=797 -->
