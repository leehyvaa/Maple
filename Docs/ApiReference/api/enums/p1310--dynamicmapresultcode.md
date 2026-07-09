---
id: 1310
category: "Enums"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Enums/DynamicMapResultCode"
content_sha256: d7515acaa638e7c53f4b9db15f1c3eb19ba02c2cb65acf0fdce330af9a9af376
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 12
html_tables: 3
type_badges: []
full_official_content: true
---

# DynamicMapResultCode

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `DynamicMapResultCode`
- 분류: `Enums / DynamicMapResultCode`
- 페이지 ID: `1310`
- 멤버 행: `12`
- 원문 HTML 표: `3`
- 섹션별 멤버: `Members` 10, `Methods` 2
- 배지: `Static` 2

## 소스

[원본 API JSON](../../_source/api/p1310.json) · [원본 content](../../_source/pages/p1310.md) · [원본 info](../../_source/info/p1310.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Enums/DynamicMapResultCode)

## 멤버 빠른 찾기

<a id="member-internalerror-0001-1d77d7be"></a>
### `InternalError`
- 종류: `Members`
- 배지: 없음
- 설명: 내부 오류가 발생했습니다.
- 값: -1

<a id="member-success-0002-42a8f651"></a>
### `Success`
- 종류: `Members`
- 배지: 없음
- 설명: 동적 맵을 성공적으로 생성 또는 파괴했습니다.
- 값: 0

<a id="member-invalidmapname-0003-1f79469d"></a>
### `InvalidMapName`
- 종류: `Members`
- 배지: 없음
- 설명: 유효하지 않은 맵 이름입니다. 원본 맵과 동적 맵 이름으로 사용할 수 없는 문자를 사용했습니다. \, /, :, *, ?, ", <, >, |, #, &, =는 사용할 수 없습니다.
- 값: 1

<a id="member-duplicatemapname-0004-10cde30b"></a>
### `DuplicateMapName`
- 종류: `Members`
- 배지: 없음
- 설명: 중복된 맵 이름입니다. newMapName과 중복되지 않는 이름을 사용해야 합니다.
- 값: 2

<a id="member-sourcemapnotfound-0005-f0adb3e5"></a>
### `SourceMapNotFound`
- 종류: `Members`
- 배지: 없음
- 설명: 해당 원본 맵이 존재하지 않습니다. sourceMapName에 해당하는 원본 맵이 존재하는지 확인해야 합니다.
- 값: 3

<a id="member-dynamicmapnotfound-0006-863b34a4"></a>
### `DynamicMapNotFound`
- 종류: `Members`
- 배지: 없음
- 설명: 파괴할 맵 이름을 가진 동적 맵이 존재하지 않습니다.
- 값: 4

<a id="member-roomandsourcemaptypemismatch-0007-15c6c1b8"></a>
### `RoomAndSourceMapTypeMismatch`
- 종류: `Members`
- 배지: 없음
- 설명: 해당 룸에서 원본 맵으로 사용할 수 없는 맵입니다. 정적 룸에서는 정적 맵, 인스턴스 룸에서는 인스턴스 맵만 원본 맵으로 사용할 수 있습니다.
- 값: 5

<a id="member-sourcemapnotloadable-0008-46f5bc6d"></a>
### `SourceMapNotLoadable`
- 종류: `Members`
- 배지: 없음
- 설명: 원본 맵이 인스턴스 룸에 포함된 맵이 아닙니다. 인스턴스 룸에 인스턴스 맵이 있는지 확인해야 합니다.
- 값: 6

<a id="member-userexistsindynamicmap-0009-6b776883"></a>
### `UserExistsInDynamicMap`
- 종류: `Members`
- 배지: 없음
- 설명: 동적 맵에 입장한 유저가 있습니다. UserService의 GetUsersByMapName() 또는 GetUsersByMapComponent() 함수를 통해 맵에 존재하는 User Entity들을 확인할 수 있습니다.
- 값: 7

<a id="member-dynamicmapnotallowedassourcemap-0010-ffeb4679"></a>
### `DynamicMapNotAllowedAsSourceMap`
- 종류: `Members`
- 배지: 없음
- 설명: 동적으로 생성된 맵을 원본 맵으로 사용할 수 없습니다.
- 값: 8

<a id="member-dynamicmapresultcode-castfrom-number-value-0011-60c1989c"></a>
### `DynamicMapResultCode CastFrom(number value)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 숫자를 해당 타입으로 변환합니다.

<a id="member-dynamicmapresultcode-castfrom-string-value-0012-67c170f7"></a>
### `DynamicMapResultCode CastFrom(string value)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 문자열을 해당 타입으로 변환합니다.

<!-- OFFICIAL_CONTENT_START postId=1310 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

동적 맵 관련 요청 처리 결과를 나타내는 코드입니다.
# Members
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px"> <thead> <tr> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">이름</span></th> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">값</span></th> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">설명</span></th> </tr> </thead> <tbody><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">InternalError</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">-1</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">내부 오류가 발생했습니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Success</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">0</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">동적 맵을 성공적으로 생성 또는 파괴했습니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">InvalidMapName</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">1</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">유효하지 않은 맵 이름입니다. 원본 맵과 동적 맵 이름으로 사용할 수 없는 문자를 사용했습니다.  \, /,  :,  *, ?, ", <, >, |, #, &, =는 사용할 수 없습니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">DuplicateMapName</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">2</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">중복된 맵 이름입니다. newMapName과 중복되지 않는 이름을 사용해야 합니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">SourceMapNotFound</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">3</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">해당 원본 맵이 존재하지 않습니다. sourceMapName에 해당하는 원본 맵이 존재하는지 확인해야 합니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">DynamicMapNotFound</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">4</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">파괴할 맵 이름을 가진 동적 맵이 존재하지 않습니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">RoomAndSourceMapTypeMismatch</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">5</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">해당 룸에서 원본 맵으로 사용할 수 없는 맵입니다. 정적 룸에서는 정적 맵, 인스턴스 룸에서는 인스턴스 맵만 원본 맵으로 사용할 수 있습니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">SourceMapNotLoadable</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">6</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">원본 맵이 인스턴스 룸에 포함된 맵이 아닙니다. 인스턴스 룸에 인스턴스 맵이 있는지 확인해야 합니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">UserExistsInDynamicMap</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">7</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">동적 맵에 입장한 유저가 있습니다. UserService의 GetUsersByMapName() 또는 GetUsersByMapComponent() 함수를 통해 맵에 존재하는 User Entity들을 확인할 수 있습니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">DynamicMapNotAllowedAsSourceMap</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">8</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">동적으로 생성된 맵을 원본 맵으로 사용할 수 없습니다.</td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">DynamicMapResultCode</span></span> <span style="font-weight:bold">CastFrom</span>(<span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">숫자를 해당 타입으로 변환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">DynamicMapResultCode</span></span> <span style="font-weight:bold">CastFrom</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">문자열을 해당 타입으로 변환합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1310 -->
