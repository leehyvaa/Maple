---
id: 1352
category: "Enums"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Enums/LitMode"
content_sha256: 77cdb980b142b4991844f69bd7c93a4291c1ea8904e333d42a15a8e52a5780af
info_sha256: 9e43efa15161f91956c47f368971b70e976116f226487753d047273ed53a68ab
member_rows: 5
html_tables: 3
type_badges: ["Preview"]
full_official_content: true
---

# LitMode

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `LitMode`
- 분류: `Enums / LitMode`
- 페이지 ID: `1352`
- 멤버 행: `5`
- 원문 HTML 표: `3`
- 타입 배지: `Preview`
- 섹션별 멤버: `Members` 3, `Methods` 2
- 배지: `Static` 2

## 소스

[원본 API JSON](../../_source/api/p1352.json) · [원본 content](../../_source/pages/p1352.md) · [원본 info](../../_source/info/p1352.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Enums/LitMode)

## 멤버 빠른 찾기

<a id="member-default-0001-808d7dca"></a>
### `Default`
- 종류: `Members`
- 배지: 없음
- 설명: WorldConfig에 지정된 렌더링 방식을 그대로 따릅니다. 개별적으로 설정을 변경하지 않고, 여러 오브젝트의 Lit/Unlit 상태를 한 번에 제어하고 싶을 때 유용합니다.
- 값: 0

<a id="member-unlit-0002-11bda724"></a>
### `Unlit`
- 종류: `Members`
- 배지: 없음
- 설명: 광원의 영향을 받지 않습니다. 이 모드는 광원의 색상, 강도, 위치와 관계없이 항상 머티리얼의 원본 색상과 텍스처 그대로, 최대 밝기로 렌더링됩니다. UI나 특별히 강조되어야 하는 일부 배경 요소에 적합합니다.
- 값: 1

<a id="member-lit-0003-7c730a29"></a>
### `Lit`
- 종류: `Members`
- 배지: 없음
- 설명: 광원의 영향을 받습니다. 이 모드는 배치된 광원의 영향을 직접 받습니다. 광원에 따라 오브젝트의 색상과 밝기가 동적으로 변합니다.
- 값: 2

<a id="member-litmode-castfrom-number-value-0004-9ef887da"></a>
### `LitMode CastFrom(number value)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 숫자를 해당 타입으로 변환합니다.

<a id="member-litmode-castfrom-string-value-0005-03789fd4"></a>
### `LitMode CastFrom(string value)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 문자열을 해당 타입으로 변환합니다.

<!-- OFFICIAL_CONTENT_START postId=1352 -->

<!-- OFFICIAL_INFO_START -->
<img src="../../assets/media/716c739197f39c25-Preview.svg" alt="Preview" title="크리에이터에게 선공개된 Preview API입니다. 추후 정식 배포될 API와 다를 수 있습니다." data-nodeid="4">
<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

머티리얼 또는 오브젝트가 광원의 영향을 받을지 여부를 결정하는 렌더링 방식을 선택합니다.
# Members
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px"> <thead> <tr> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">이름</span></th> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">값</span></th> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">설명</span></th> </tr> </thead> <tbody><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Default</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">0</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">WorldConfig에 지정된 렌더링 방식을 그대로 따릅니다. 개별적으로 설정을 변경하지 않고, 여러 오브젝트의 Lit/Unlit 상태를 한 번에 제어하고 싶을 때 유용합니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Unlit</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">1</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">광원의 영향을 받지 않습니다. 이 모드는 광원의 색상, 강도, 위치와 관계없이 항상 머티리얼의 원본 색상과 텍스처 그대로, 최대 밝기로 렌더링됩니다. UI나 특별히 강조되어야 하는 일부 배경 요소에 적합합니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Lit</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">2</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">광원의 영향을 받습니다. 이 모드는 배치된 광원의 영향을 직접 받습니다. 광원에 따라 오브젝트의 색상과 밝기가 동적으로 변합니다.</td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">LitMode</span></span> <span style="font-weight:bold">CastFrom</span>(<span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">숫자를 해당 타입으로 변환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">LitMode</span></span> <span style="font-weight:bold">CastFrom</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">문자열을 해당 타입으로 변환합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1352 -->
