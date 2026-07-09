---
id: 1353
category: "Enums"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Enums/LightType"
content_sha256: 28bbe017ad0201feccbdedc7a005105527d0a2b660541c59f66a6bfd4fe666a5
info_sha256: 9e43efa15161f91956c47f368971b70e976116f226487753d047273ed53a68ab
member_rows: 6
html_tables: 3
type_badges: ["Preview"]
full_official_content: true
---

# LightType

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `LightType`
- 분류: `Enums / LightType`
- 페이지 ID: `1353`
- 멤버 행: `6`
- 원문 HTML 표: `3`
- 타입 배지: `Preview`
- 섹션별 멤버: `Members` 4, `Methods` 2
- 배지: `Static` 2

## 소스

[원본 API JSON](../../_source/api/p1353.json) · [원본 content](../../_source/pages/p1353.md) · [원본 info](../../_source/info/p1353.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Enums/LightType)

## 멤버 빠른 찾기

<a id="member-spot-0001-c5c5ba59"></a>
### `Spot`
- 종류: `Members`
- 배지: 없음
- 설명: 원형의 조명이며 피자 조각 모양으로도 구성할 수 있습니다. TransformComponent Scale의 영향을 받지 않습니다.
- 값: 0

<a id="member-freeform-0002-46d64f45"></a>
### `Freeform`
- 종류: `Members`
- 배지: 없음
- 설명: 사용자 정의된 닫힌 다중 점 모양을 기반으로 하는 조명입니다.
- 값: 1

<a id="member-global-0003-5f1184f7"></a>
### `Global`
- 종류: `Members`
- 배지: 없음
- 설명: 전체 화면에 영향을 미치는 형태 없는 조명입니다. 각각의 SortingLayer는 동시에 여러 개의 Global Light로부터 조명 효과를 받을 수 없습니다.
- 값: 2

<a id="member-sprite-0004-b6b52cb4"></a>
### `Sprite`
- 종류: `Members`
- 배지: 없음
- 설명: 스프라이트를 기반으로 하는 조명입니다.
- 값: 3

<a id="member-lighttype-castfrom-number-value-0005-3c959e37"></a>
### `LightType CastFrom(number value)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 숫자를 해당 타입으로 변환합니다.

<a id="member-lighttype-castfrom-string-value-0006-561b9f49"></a>
### `LightType CastFrom(string value)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 문자열을 해당 타입으로 변환합니다.

<!-- OFFICIAL_CONTENT_START postId=1353 -->

<!-- OFFICIAL_INFO_START -->
<img src="../../assets/media/716c739197f39c25-Preview.svg" alt="Preview" title="크리에이터에게 선공개된 Preview API입니다. 추후 정식 배포될 API와 다를 수 있습니다." data-nodeid="4">
<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

LightComponent의 조명 종류입니다.
# Members
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px"> <thead> <tr> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">이름</span></th> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">값</span></th> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">설명</span></th> </tr> </thead> <tbody><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Spot</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">0</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">원형의 조명이며 피자 조각 모양으로도 구성할 수 있습니다. TransformComponent Scale의 영향을 받지 않습니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Freeform</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">1</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">사용자 정의된 닫힌 다중 점 모양을 기반으로 하는 조명입니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Global</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">2</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">전체 화면에 영향을 미치는 형태 없는 조명입니다. 각각의 SortingLayer는 동시에 여러 개의 Global Light로부터 조명 효과를 받을 수 없습니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Sprite</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">3</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">스프라이트를 기반으로 하는 조명입니다.</td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">LightType</span></span> <span style="font-weight:bold">CastFrom</span>(<span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">숫자를 해당 타입으로 변환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">LightType</span></span> <span style="font-weight:bold">CastFrom</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">문자열을 해당 타입으로 변환합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1353 -->
