---
id: 1129
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/WorldInstanceInfoPages"
content_sha256: 3819c8f97c8310f3c0cbc1de0731316362f3ebd5eebc2076191c2c4a8a532c91
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 3
html_tables: 3
type_badges: []
full_official_content: true
---

# WorldInstanceInfoPages

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `WorldInstanceInfoPages`
- 분류: `Misc / WorldInstanceInfoPages`
- 페이지 ID: `1129`
- 멤버 행: `3`
- 원문 HTML 표: `3`
- 섹션별 멤버: `Properties` 1, `Methods` 2
- 배지: `ReadOnly` 1, `ServerOnly` 2, `Yield` 1

## 소스

[원본 API JSON](../../_source/api/p1129.json) · [원본 content](../../_source/pages/p1129.md) · [원본 info](../../_source/info/p1129.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/WorldInstanceInfoPages)

## 멤버 빠른 찾기

<a id="member-boolean-islastpage-0001-4313bb47"></a>
### `boolean IsLastPage`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 현재 페이지가 마지막 페이지인지 확인합니다.

<a id="member-table-worldinstanceinfo-getcurrentpagedatas-0002-f0abf967"></a>
### `table<WorldInstanceInfo> GetCurrentPageDatas()`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 현재 페이지의 WorldInstanceInfo 목록을 가져옵니다.

<a id="member-boolean-movetonextpageandwait-0003-ab3ff977"></a>
### `boolean MoveToNextPageAndWait()`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 다음 페이지로 이동하고 성공 여부를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<!-- OFFICIAL_CONTENT_START postId=1129 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

WorldInstanceService에서 검색한 월드 인스턴스 목록을 페이지 단위로 조회합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">IsLastPage</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 페이지가 마지막 페이지인지 확인합니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;WorldInstanceInfo&gt;</a></span></span> <span style="font-weight:bold">GetCurrentPageDatas</span>() <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 페이지의 WorldInstanceInfo 목록을 가져옵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">MoveToNextPageAndWait</span>() <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">다음 페이지로 이동하고 성공 여부를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>

# Examples

페이지를 순회하는 예제입니다.

```lua
while true do
	local datas = pages:GetCurrentPageData()
	for _, data in pairs(datas) do
		log(data.Id)
	end
	 
	if pages.IsLastPage == true then
		return
	end
	 
	local result = pages:MoveToNextPageAndWait()
	if result == false then
		return
	end
end
```

# SeeAlso
* <span style="color:#3167ad"><a href=../services/p1034--worldinstanceservice.md>WorldInstanceService</a></span>

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1129 -->
