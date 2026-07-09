---
id: 1333
category: "Enums"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Enums/MaterialAnimationClipFilterMode"
content_sha256: eb9cfc7d9aedad369bbce3a6d915f1556689ee3146d86811ade762f624d3f459
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 4
html_tables: 3
type_badges: []
full_official_content: true
---

# MaterialAnimationClipFilterMode

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `MaterialAnimationClipFilterMode`
- 분류: `Enums / MaterialAnimationClipFilterMode`
- 페이지 ID: `1333`
- 멤버 행: `4`
- 원문 HTML 표: `3`
- 섹션별 멤버: `Members` 2, `Methods` 2
- 배지: `Static` 2

## 소스

[원본 API JSON](../../_source/api/p1333.json) · [원본 content](../../_source/pages/p1333.md) · [원본 info](../../_source/info/p1333.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Enums/MaterialAnimationClipFilterMode)

## 멤버 빠른 찾기

<a id="member-point-0001-f79a2842"></a>
### `Point`
- 종류: `Members`
- 배지: 없음
- 설명: 픽셀 색상을 그대로 사용하여 선명하게 표현합니다. 애니메이션을 확대했을 때 색의 경계가 또렷하게 보입니다.
- 값: 0

<a id="member-bilinear-0002-a8b51aa0"></a>
### `Bilinear`
- 종류: `Members`
- 배지: 없음
- 설명: 인접한 픽셀끼리 색을 섞어 부드럽게 표현합니다. 애니메이션을 확대했을 때 본래의 애니메이션보다 색의 경계가 흐릿하게 보일 수 있습니다.
- 값: 1

<a id="member-materialanimationclipfiltermode-castfrom-number-value-0003-aec3b990"></a>
### `MaterialAnimationClipFilterMode CastFrom(number value)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 숫자를 해당 타입으로 변환합니다.

<a id="member-materialanimationclipfiltermode-castfrom-string-value-0004-1fc1f8c9"></a>
### `MaterialAnimationClipFilterMode CastFrom(string value)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 문자열을 해당 타입으로 변환합니다.

<!-- OFFICIAL_CONTENT_START postId=1333 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

머티리얼의 SpriteRUID에 AnimationClip을 사용했을 때 전체 프레임에 적용되는 필터 모드입니다.
# Members
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px"> <thead> <tr> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">이름</span></th> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">값</span></th> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">설명</span></th> </tr> </thead> <tbody><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Point</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">0</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">픽셀 색상을 그대로 사용하여 선명하게 표현합니다. 애니메이션을 확대했을 때 색의 경계가 또렷하게 보입니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Bilinear</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">1</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">인접한 픽셀끼리 색을 섞어 부드럽게 표현합니다. 애니메이션을 확대했을 때 본래의 애니메이션보다 색의 경계가 흐릿하게 보일 수 있습니다.</td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">MaterialAnimationClipFilterMode</span></span> <span style="font-weight:bold">CastFrom</span>(<span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">숫자를 해당 타입으로 변환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">MaterialAnimationClipFilterMode</span></span> <span style="font-weight:bold">CastFrom</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">문자열을 해당 타입으로 변환합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1333 -->
