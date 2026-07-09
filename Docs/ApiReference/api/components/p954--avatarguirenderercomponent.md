---
id: 954
category: "Components"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/AvatarGUIRendererComponent"
content_sha256: caa746e074f2f6944f06ba86f6a89b11b880db780373880953c52355a0f70da0
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 18
html_tables: 18
type_badges: []
full_official_content: true
---

# AvatarGUIRendererComponent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `AvatarGUIRendererComponent`
- 분류: `Components / AvatarGUIRendererComponent`
- 페이지 ID: `954`
- 멤버 행: `18`
- 원문 HTML 표: `18`
- 상속 출처: `Component`
- 섹션별 멤버: `Properties` 10, `Methods` 8
- 배지: `Sync` 2, `ReadOnly` 2, `HideFromInspector` 1, `ClientOnly` 5

## 소스

[원본 API JSON](../../_source/api/p954.json) · [원본 content](../../_source/pages/p954.md) · [원본 info](../../_source/info/p954.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/AvatarGUIRendererComponent)

## 멤버 빠른 찾기

<a id="member-color-color-0001-840b984e"></a>
### `Color Color`
- 종류: `Properties`
- 배지: 없음
- 설명: 아바타 전체 색을 지정한 색상 값으로 변경합니다.

<a id="member-boolean-flipx-0002-2469c3bc"></a>
### `boolean FlipX`
- 종류: `Properties`
- 배지: 없음
- 설명: X축을 기준으로 반전 여부를 결정합니다.

<a id="member-boolean-flipy-0003-78e3ccfe"></a>
### `boolean FlipY`
- 종류: `Properties`
- 배지: 없음
- 설명: Y축을 기준으로 반전 여부를 결정합니다.

<a id="member-string-materialid-0004-badcc73f"></a>
### `string MaterialId`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 렌더러에 적용할 머티리얼 Id를 지정합니다.

<a id="member-float-playrate-0005-5dea5235"></a>
### `float PlayRate`
- 종류: `Properties`
- 배지: 없음
- 설명: 아바타 애니메이션 재생 속도를 지정할 수 있습니다. 0 이상의 값을 지원하며 숫자가 클수록 속도가 빨라집니다.

<a id="member-preservespritetype-preserveavatar-0006-24c393c9"></a>
### `PreserveSpriteType PreserveAvatar`
- 종류: `Properties`
- 배지: 없음
- 설명: 이미지의 비율, 크기, 피봇 보존 방식을 정의합니다.

<a id="member-boolean-raycasttarget-0007-9a3f0431"></a>
### `boolean RaycastTarget`
- 종류: `Properties`
- 배지: 없음
- 설명: true로 설정할 경우 화면 터치 또는 마우스 클릭 대상이 됩니다. 아바타 뒤에 가려진 UI는 화면 터치와 마우스 클릭 입력을 받지 못합니다.

<a id="member-boolean-enable-0008-7f254d42"></a>
### `boolean Enable`
- 종류: `Properties` · 상속: `Component`
- 배지: `Sync`
- 설명: 컴포넌트 활성화 여부를 확인합니다.

<a id="member-boolean-enableinhierarchy-0009-b7b4cf30"></a>
### `boolean EnableInHierarchy`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`, `HideFromInspector`
- 설명: 계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다.

<a id="member-entity-entity-0010-45466671"></a>
### `Entity Entity`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`
- 설명: 이 컴포넌트를 소유한 엔티티입니다.

<a id="member-void-changematerial-string-materialid-0011-be9aa434"></a>
### `void ChangeMaterial(string materialId)`
- 종류: `Methods`
- 배지: 없음
- 설명: 렌더러에 적용할 머티리얼을 교체합니다.

<a id="member-entity-getavatarrootentity-0012-ef6d3541"></a>
### `Entity GetAvatarRootEntity()`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 아바타를 구성하는 최상위 엔티티인 AvatarRoot 엔티티를 가져옵니다.

<a id="member-entity-getbodyentity-0013-442eeaa7"></a>
### `Entity GetBodyEntity()`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 아바타를 구성하는 Body 엔티티를 가져옵니다.

<a id="member-entity-getfaceentity-0014-12c32a14"></a>
### `Entity GetFaceEntity()`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 아바타를 구성하는 Face 엔티티를 가져옵니다.

<a id="member-void-playemotion-emotionaltype-emotionaltype-float-duration-0015-1c36f36d"></a>
### `void PlayEmotion(EmotionalType emotionalType, float duration)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 감정 표현을 재생합니다.

<a id="member-void-setavatarpartcolor-mapleavataritemcategory-category-float-r-float-g-float-b-0016-e4d1faaf"></a>
### `void SetAvatarPartColor(MapleAvatarItemCategory category, float r, float g, float b, float a)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 아바타의 category에 해당하는 파츠의 Color 값을 설정합니다. RGB 값을 사용합니다.

<a id="member-boolean-isclient-0017-1a2ed48b"></a>
### `boolean IsClient()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다.

<a id="member-boolean-isserver-0018-824d5918"></a>
### `boolean IsServer()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다.

<!-- OFFICIAL_CONTENT_START postId=954 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

아바타 형태의 엔티티를 UI에 렌더링합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1014--color.md>Color</a></span> <span style="font-weight:bold">Color</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">아바타 전체 색을 지정한 색상 값으로 변경합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">FlipX</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">X축을 기준으로 반전 여부를 결정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">FlipY</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Y축을 기준으로 반전 여부를 결정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">MaterialId</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">렌더러에 적용할 머티리얼 Id를 지정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">PlayRate</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">아바타 애니메이션 재생 속도를 지정할 수 있습니다. 0 이상의 값을 지원하며 숫자가 클수록 속도가 빨라집니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p887--preservespritetype.md>PreserveSpriteType</a></span> <span style="font-weight:bold">PreserveAvatar</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이미지의 비율, 크기, 피봇 보존 방식을 정의합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">RaycastTarget</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">true로 설정할 경우 화면 터치 또는 마우스 클릭 대상이 됩니다. 아바타 뒤에 가려진 UI는 화면 터치와 마우스 클릭 입력을 받지 못합니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Enable</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">컴포넌트 활성화 여부를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableInHierarchy</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 컴포넌트를 소유한 엔티티입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">ChangeMaterial</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">materialId</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">렌더러에 적용할 머티리얼을 교체합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:bold">GetAvatarRootEntity</span>() <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">아바타를 구성하는 최상위 엔티티인 AvatarRoot 엔티티를 가져옵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:bold">GetBodyEntity</span>() <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">아바타를 구성하는 Body 엔티티를 가져옵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:bold">GetFaceEntity</span>() <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">아바타를 구성하는 Face 엔티티를 가져옵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">PlayEmotion</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p861--emotionaltype.md>EmotionalType</a></span></span> <span style="font-weight:normal">emotionalType</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">duration</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">감정 표현을 재생합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetAvatarPartColor</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p880--mapleavataritemcategory.md>MapleAvatarItemCategory</a></span></span> <span style="font-weight:normal">category</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">r</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">g</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">b</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">a</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">아바타의 category에 해당하는 파츠의 Color 값을 설정합니다. RGB 값을 사용합니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsClient</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsServer</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>

# Examples

#### PlayEmotion
F1부터 F5 키를 눌러 감정 표현을 변경합니다.

```lua
Method:
[client only]
void ChangeEmotion (number emotionNumber)
{
	if emotionNumber == 1 then
	    self.Entity.AvatarGUIRendererComponent:PlayEmotion(EmotionalType.Vomit, 5)
	elseif emotionNumber == 2 then
	    self.Entity.AvatarGUIRendererComponent:PlayEmotion(EmotionalType.Glitter, 5)
	elseif emotionNumber == 3 then
	    self.Entity.AvatarGUIRendererComponent:PlayEmotion(EmotionalType.Hum, 5)
	elseif emotionNumber == 4 then
	    self.Entity.AvatarGUIRendererComponent:PlayEmotion(EmotionalType.Love, 5)
	elseif emotionNumber == 5 then
	    self.Entity.AvatarGUIRendererComponent:PlayEmotion(EmotionalType.Shine, 5)
	end
}

Event Handler:
[client only] [service: InputService]
HandleKeyDownEvent (KeyDownEvent event)
{
	-- Parameters
	local key = event.key
	--------------------------------------------------------
	if key == KeyboardKey.F1 then
		self:ChangeEmotion(1)
	elseif key == KeyboardKey.F2 then
		self:ChangeEmotion(2)
	elseif key == KeyboardKey.F3 then
		self:ChangeEmotion(3)
	elseif key == KeyboardKey.F4 then
		self:ChangeEmotion(4)
	elseif key == KeyboardKey.F5 then
		self:ChangeEmotion(5)
	end
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=../enums/p875--keyboardkey.md>KeyboardKey</a></span>
* <span style="color:#3167ad"><a href=../events/p440--keydownevent.md>KeyDownEvent</a></span>
* <span style="color:#3167ad"><a href=../services/p306--inputservice.md>InputService</a></span>
* [아바타를 UI에서 표현하기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p953.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=954 -->
