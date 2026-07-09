---
id: 466
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/Sprite"
content_sha256: 835397f5066be4e103039cfacb68dfe1c7787aa42942430acfbddf235b7c7086
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 15
html_tables: 15
type_badges: []
full_official_content: true
---

# Sprite

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `Sprite`
- 분류: `Misc / Sprite`
- 페이지 ID: `466`
- 멤버 행: `15`
- 원문 HTML 표: `15`
- 상속 출처: `ResourceObject`
- 섹션별 멤버: `Properties` 12, `Methods` 3
- 배지: `ReadOnly` 12, `Deprecated` 3, `Yield` 1, `Static` 2

## 소스

[원본 API JSON](../../_source/api/p466.json) · [원본 content](../../_source/pages/p466.md) · [원본 info](../../_source/info/p466.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/Sprite)

## 멤버 빠른 찾기

<a id="member-vector4-border-0001-2be9ee89"></a>
### `Vector4 Border`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: UI에서 Sprite를 Sliced 방식으로 렌더링할 때 사용하는 경곗값입니다.

<a id="member-rectoffset-collision-0002-018df2f0"></a>
### `RectOffset Collision`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 충돌 범위를 표현하는 aabb 박스입니다.

<a id="member-readonlylist-readonlylist-vector2int-footholds-0003-97862e2b"></a>
### `ReadOnlyList<ReadOnlyList<Vector2Int>> Footholds`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 엔티티가 올라설 수 있는 발판을 구성하는 컨벡스 정보입니다.

<a id="member-int32-height-0004-d83a83ed"></a>
### `int32 Height`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 스프라이트의 높이입니다.

<a id="member-vector2int-offsetintexture-0005-e6855bf0"></a>
### `Vector2Int OffsetInTexture`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 아틀라스에 포함된 스프라이트의 경우, 아틀라스 텍스쳐의 위치와 크기를 기록한 값입니다.

<a id="member-vector2-pivot-0006-22654053"></a>
### `Vector2 Pivot`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 스프라이트를 월드에 배치시킬 때 중심점입니다.

<a id="member-vector2int-pivotpixel-0007-675a7df9"></a>
### `Vector2Int PivotPixel`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 스프라이트를 월드에 배치시킬 때 중심점입니다. Pivot을 픽셀 단위로 표현한 값입니다.

<a id="member-float-pixelperunit-0008-a43e244d"></a>
### `float PixelPerUnit`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: Grid 눈금 1 Unit에 해당하는 픽셀 크기입니다.

<a id="member-int32-width-0009-48cfb997"></a>
### `int32 Width`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 스프라이트의 너비입니다.

<a id="member-boolean-isloadcomplete-0010-3253e9f3"></a>
### `boolean IsLoadComplete`
- 종류: `Properties` · 상속: `ResourceObject`
- 배지: `ReadOnly`
- 설명: 리소스가 정상적으로 로드가 완료됐는지를 확인하는 플래그입니다. MSW 내 모든 리소스는 로드가 완료되어야 사용이 가능합니다.

<a id="member-string-ruid-0011-a10b3e06"></a>
### `string RUID`
- 종류: `Properties` · 상속: `ResourceObject`
- 배지: `ReadOnly`
- 설명: 리소스의 RUID입니다.

<a id="member-resourcetype-type-0012-0f1cc6bb"></a>
### `ResourceType Type`
- 종류: `Properties` · 상속: `ResourceObject`
- 배지: `ReadOnly`
- 설명: 이 리소스의 타입입니다.

<a id="member-sprite-loadandwait-0013-bd6364d6"></a>
### `Sprite LoadAndWait()`
- 종류: `Methods`
- 배지: `Deprecated`, `Yield`
- 설명: 더는 사용하지 않는 함수입니다.ResourceService의 LoadSpriteAndWait(string) 함수를 사용하세요.

<a id="member-sprite-get-string-ruid-0014-547950a6"></a>
### `Sprite Get(string RUID)`
- 종류: `Methods`
- 배지: `Deprecated`, `Static`
- 설명: 더는 사용하지 않는 함수입니다. ResourceService의 LoadSpriteAndWait(string) 함수를 사용하세요.

<a id="member-void-loadasync-string-ruid-func-boolean-sprite-loadcompletecallback-0015-02f008f2"></a>
### `void LoadAsync(string RUID, func<boolean, Sprite> loadCompleteCallback)`
- 종류: `Methods`
- 배지: `Deprecated`, `Static`
- 설명: 더는 사용하지 않는 함수입니다. ResourceService의 LoadSpriteAndWait(string) 함수를 사용하세요

<!-- OFFICIAL_CONTENT_START postId=466 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

MSW의 이미지를 표현하기 위한 메타 정보(피벗, 보더 등)와 이미지의 텍스쳐 바이너리를 담고 있는 클래스입니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1022--vector4.md>Vector4</a></span> <span style="font-weight:bold">Border</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">UI에서 Sprite를 Sliced 방식으로 렌더링할 때 사용하는 경곗값입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1016--rectoffset.md>RectOffset</a></span> <span style="font-weight:bold">Collision</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">충돌 범위를 표현하는 aabb 박스입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1024--readonlylist-1.md>ReadOnlyList&lt;ReadOnlyList&lt;Vector2Int&gt;&gt;</a></span> <span style="font-weight:bold">Footholds</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티가 올라설 수 있는 발판을 구성하는 컨벡스 정보입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">Height</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스프라이트의 높이입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1020--vector2int.md>Vector2Int</a></span> <span style="font-weight:bold">OffsetInTexture</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">아틀라스에 포함된 스프라이트의 경우, 아틀라스 텍스쳐의 위치와 크기를 기록한 값입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">Pivot</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스프라이트를 월드에 배치시킬 때 중심점입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1020--vector2int.md>Vector2Int</a></span> <span style="font-weight:bold">PivotPixel</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스프라이트를 월드에 배치시킬 때 중심점입니다. Pivot을 픽셀 단위로 표현한 값입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">PixelPerUnit</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Grid 눈금 1 Unit에 해당하는 픽셀 크기입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">Width</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스프라이트의 너비입니다. </td> </tr> </tbody> </table>

##### inherited from ResourceObject:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">IsLoadComplete</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">리소스가 정상적으로 로드가 완료됐는지를 확인하는 플래그입니다. MSW 내 모든 리소스는 로드가 완료되어야 사용이 가능합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">RUID</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">리소스의 RUID입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p888--resourcetype.md>ResourceType</a></span> <span style="font-weight:bold">Type</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 리소스의 타입입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Sprite</span></span> <span style="font-weight:bold">LoadAndWait</span>() <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다.ResourceService의 LoadSpriteAndWait(string) 함수를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Sprite</span></span> <span style="font-weight:bold">Get</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">RUID</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. ResourceService의 LoadSpriteAndWait(string) 함수를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">LoadAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">RUID</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;boolean, Sprite&gt;</span></span> <span style="font-weight:normal">loadCompleteCallback</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. ResourceService의 LoadSpriteAndWait(string) 함수를 사용하세요  </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=466 -->
