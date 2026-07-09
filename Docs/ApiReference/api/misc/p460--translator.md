---
id: 460
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/Translator"
content_sha256: af93bcb275c0090642ba2c458d2c6cf60ddb268e3bcde1ce3d65d7ffc664f6aa
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 3
html_tables: 3
type_badges: []
full_official_content: true
---

# Translator

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `Translator`
- 분류: `Misc / Translator`
- 페이지 ID: `460`
- 멤버 행: `3`
- 원문 HTML 표: `3`
- 섹션별 멤버: `Properties` 1, `Methods` 2
- 배지: `ReadOnly` 1, `ClientOnly` 2

## 소스

[원본 API JSON](../../_source/api/p460.json) · [원본 content](../../_source/pages/p460.md) · [원본 info](../../_source/info/p460.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/Translator)

## 멤버 빠른 찾기

<a id="member-string-localeid-0001-8665bc9a"></a>
### `string LocaleId`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 언어 코드입니다. LocaleDataSet에서 번역 문자열을 찾을 때 사용합니다.

<a id="member-string-gettext-string-key-0002-cf37ba2f"></a>
### `string GetText(string key)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 번역 테이블에서 key행 LocaleId열 텍스트를 찾아 반환합니다.

<a id="member-string-gettextformat-string-key-any...-args-0003-a499fb36"></a>
### `string GetTextFormat(string key, any... args)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 번역 테이블에서 key행 LocaleId열 텍스트를 찾아 args로 전달한 값들을 형식에 맞게 채워넣은 결과를 반환합니다.

<!-- OFFICIAL_CONTENT_START postId=460 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

LocaleDataSet에서 번역 문자열을 조회하는 기능을 제공합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">LocaleId</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">언어 코드입니다. LocaleDataSet에서 번역 문자열을 찾을 때 사용합니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">GetText</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">번역 테이블에서 key행 LocaleId열 텍스트를 찾아 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">GetTextFormat</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">any...</span></span> <span style="font-weight:normal">args</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">번역 테이블에서 key행 LocaleId열 텍스트를 찾아 args로 전달한 값들을 형식에 맞게 채워넣은 결과를 반환합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=460 -->
