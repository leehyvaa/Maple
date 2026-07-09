---
id: 669
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/AnimationClip"
content_sha256: 2fd447ceeadb39ba8dda05be3ef7888eec852167f35fa2948a8480f8f3f7e7b4
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 5
html_tables: 5
type_badges: []
full_official_content: true
---

# AnimationClip

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `AnimationClip`
- 분류: `Misc / AnimationClip`
- 페이지 ID: `669`
- 멤버 행: `5`
- 원문 HTML 표: `5`
- 상속 출처: `ResourceObject`
- 섹션별 멤버: `Properties` 5
- 배지: `ReadOnly` 5

## 소스

[원본 API JSON](../../_source/api/p669.json) · [원본 content](../../_source/pages/p669.md) · [원본 info](../../_source/info/p669.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/AnimationClip)

## 멤버 빠른 찾기

<a id="member-readonlylist-frame-frames-0001-f41eb32d"></a>
### `ReadOnlyList<Frame> Frames`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 각 프레임을 담고 있는 리스트입니다.

<a id="member-float-playrate-0002-5dea5235"></a>
### `float PlayRate`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 재생 속도입니다. 1일 경우 1배속입니다.

<a id="member-boolean-isloadcomplete-0003-3253e9f3"></a>
### `boolean IsLoadComplete`
- 종류: `Properties` · 상속: `ResourceObject`
- 배지: `ReadOnly`
- 설명: 리소스가 정상적으로 로드가 완료됐는지를 확인하는 플래그입니다. MSW 내 모든 리소스는 로드가 완료되어야 사용이 가능합니다.

<a id="member-string-ruid-0004-a10b3e06"></a>
### `string RUID`
- 종류: `Properties` · 상속: `ResourceObject`
- 배지: `ReadOnly`
- 설명: 리소스의 RUID입니다.

<a id="member-resourcetype-type-0005-0f1cc6bb"></a>
### `ResourceType Type`
- 종류: `Properties` · 상속: `ResourceObject`
- 배지: `ReadOnly`
- 설명: 이 리소스의 타입입니다.

<!-- OFFICIAL_CONTENT_START postId=669 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

MSW의 애니메이션 출력을 위한 메타 정보와 Sprite를 포함하고 있는 클래스입니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1024--readonlylist-1.md>ReadOnlyList&lt;Frame&gt;</a></span> <span style="font-weight:bold">Frames</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">각 프레임을 담고 있는 리스트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">PlayRate</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">재생 속도입니다. 1일 경우 1배속입니다. </td> </tr> </tbody> </table>

##### inherited from ResourceObject:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">IsLoadComplete</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">리소스가 정상적으로 로드가 완료됐는지를 확인하는 플래그입니다. MSW 내 모든 리소스는 로드가 완료되어야 사용이 가능합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">RUID</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">리소스의 RUID입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p888--resourcetype.md>ResourceType</a></span> <span style="font-weight:bold">Type</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 리소스의 타입입니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=669 -->
