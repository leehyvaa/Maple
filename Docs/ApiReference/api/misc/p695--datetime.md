---
id: 695
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/DateTime"
content_sha256: f6042a2fe3db597df03118e90a211c1bdbb815a480c81ec0da0944737db4cabc
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 31
html_tables: 31
type_badges: []
full_official_content: true
---

# DateTime

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `DateTime`
- 분류: `Misc / DateTime`
- 페이지 ID: `695`
- 멤버 행: `31`
- 원문 HTML 표: `31`
- 섹션별 멤버: `Properties` 12, `Constructors` 7, `Methods` 3, `Operators` 9
- 배지: `ReadOnly` 4, `Static` 12

## 소스

[원본 API JSON](../../_source/api/p695.json) · [원본 content](../../_source/pages/p695.md) · [원본 info](../../_source/info/p695.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/DateTime)

## 멤버 빠른 찾기

<a id="member-int32-day-0001-14f49c9c"></a>
### `int32 Day`
- 종류: `Properties`
- 배지: 없음
- 설명: DateTime의 일 구성 요소입니다.

<a id="member-dayofweektype-dayofweek-0002-5ce20f3a"></a>
### `DayOfWeekType DayOfWeek`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: DateTime의 요일의 구성 요소입니다.

<a id="member-integer-elapsed-0003-f7a4beb6"></a>
### `integer Elapsed`
- 종류: `Properties`
- 배지: 없음
- 설명: DateTime을 구성하는 밀리초 단위의 정수입니다.

<a id="member-int32-hour-0004-2a412b0d"></a>
### `int32 Hour`
- 종류: `Properties`
- 배지: 없음
- 설명: DateTime의 시간 구성 요소입니다.

<a id="member-int32-millisecond-0005-173fd13b"></a>
### `int32 Millisecond`
- 종류: `Properties`
- 배지: 없음
- 설명: DateTime의 밀리초 구성 요소입니다.

<a id="member-int32-minute-0006-355ca34d"></a>
### `int32 Minute`
- 종류: `Properties`
- 배지: 없음
- 설명: DateTime의 분 구성 요소입니다.

<a id="member-int32-month-0007-83987a7f"></a>
### `int32 Month`
- 종류: `Properties`
- 배지: 없음
- 설명: DateTime의 월 구성 요소입니다.

<a id="member-int32-second-0008-d7991b88"></a>
### `int32 Second`
- 종류: `Properties`
- 배지: 없음
- 설명: DateTime의 초 구성 요소입니다.

<a id="member-int32-year-0009-bbf0ecf5"></a>
### `int32 Year`
- 종류: `Properties`
- 배지: 없음
- 설명: DateTime의 년 구성 요소입니다.

<a id="member-datetime-maxvalue-0010-e37af194"></a>
### `DateTime MaxValue`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`
- 설명: 최대 DateTime 값을 나타냅니다.

<a id="member-datetime-minvalue-0011-229c560f"></a>
### `DateTime MinValue`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`
- 설명: 최소 DateTime 값을 나타냅니다.

<a id="member-datetime-utcnow-0012-bc7cdcce"></a>
### `DateTime UtcNow`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`
- 설명: 협정 세계시 기준 현재 날짜와 시간을 나타내는 DateTime 값을 나타냅니다.

<a id="member-datetime-int32-year-int32-month-int32-day-0013-c3b6873c"></a>
### `DateTime(int32 year, int32 month, int32 day)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정된 년, 월, 일로 초기화합니다.

<a id="member-datetime-int32-year-int32-month-int32-day-int32-hour-int32-minute-int32-second-0014-f50b160f"></a>
### `DateTime(int32 year, int32 month, int32 day, int32 hour, int32 minute, int32 second)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정된 년, 월, 일, 시, 분, 초로 초기화합니다.

<a id="member-datetime-int32-year-int32-month-int32-day-int32-hour-int32-minute-int32-second-i-0015-62f015ef"></a>
### `DateTime(int32 year, int32 month, int32 day, int32 hour, int32 minute, int32 second, int32 millisecond)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정된 년, 월, 일, 시, 분, 초, 밀리초로 초기화합니다.

<a id="member-datetime-integer-elapsed-0016-361427b6"></a>
### `DateTime(integer elapsed)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 밀리초 단위의 정수로 초기화합니다.

<a id="member-datetime-string-datetimestring-0017-4a7e5c96"></a>
### `DateTime(string dateTimeString)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정된 날짜 및 시간에 대한 문자열로 초기화합니다.

<a id="member-datetime-string-datetimestring-string-format-0018-3e73e3f0"></a>
### `DateTime(string dateTimeString, string format)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정된 날짜 및 시간에 대한 문자열로 초기화합니다. 문자열의 형식은 지정된 형식과 정확하게 일치해야 합니다. format에는 DateTime 서식 지정자가 포함될 수 있습니다.

<a id="member-datetime-string-datetimestring-string-format-string-culturename-0019-81040959"></a>
### `DateTime(string dateTimeString, string format, string cultureName)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정된 날짜 및 시간에 대한 문자열로 초기화합니다. 문자열의 형식은 지정된 형식과 정확하게 일치해야 합니다. format에는 DateTime 서식 지정자가 포함될 수 있습니다.

<a id="member-boolean-islocaltime-0020-1dcbdb71"></a>
### `boolean IsLocalTime()`
- 종류: `Methods`
- 배지: 없음
- 설명: DateTime이 LocalDateTime인지 여부를 반환합니다.

<a id="member-string-toformattedstring-string-format-0021-66df98d0"></a>
### `string ToFormattedString(string format)`
- 종류: `Methods`
- 배지: 없음
- 설명: DateTime을 문자열로 변환해 반환합니다. format에는 표준 DateTime 서식 지정자 또는 사용자 지정 DateTime 서식 지정자가 포함될 수 있습니다.

<a id="member-string-toformattedstring-string-format-string-culturename-0022-24db41c8"></a>
### `string ToFormattedString(string format, string cultureName)`
- 종류: `Methods`
- 배지: 없음
- 설명: DateTime을 문자열로 변환해 반환합니다. format에는 표준 DateTime 서식 지정자 또는 사용자 지정 DateTime 서식 지정자가 포함될 수 있습니다. cultureName은 문화권 이름이며 BCP 47에 정의된 표준을 따릅니다.

<a id="member-datetime-addition-datetime-left-timespan-right-0023-6c921273"></a>
### `DateTime Addition(DateTime left, TimeSpan right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 지정된 left 값에 right 값을 더한 새로운 DateTime 값을 반환합니다.

<a id="member-boolean-equality-datetime-left-datetime-right-0024-f10e6ca4"></a>
### `boolean Equality(DateTime left, DateTime right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 지정된 두 값이 같은지 확인합니다.

<a id="member-boolean-greaterthan-datetime-left-datetime-right-0025-e0518a94"></a>
### `boolean GreaterThan(DateTime left, DateTime right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 지정된 left 값이 right 값보다 나중인지 판단합니다.

<a id="member-boolean-greaterthanorequal-datetime-left-datetime-right-0026-3a137ea3"></a>
### `boolean GreaterThanOrEqual(DateTime left, DateTime right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 지정된 left 값이 right 값과 같거나 나중인지 판단합니다.

<a id="member-boolean-inequality-datetime-left-datetime-right-0027-fd552219"></a>
### `boolean Inequality(DateTime left, DateTime right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 지정된 두 값이 다른지 확인합니다.

<a id="member-boolean-lessthan-datetime-left-datetime-right-0028-da734102"></a>
### `boolean LessThan(DateTime left, DateTime right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 지정된 left 값이 right 값보다 이전인지 확인합니다.

<a id="member-boolean-lessthanorequal-datetime-left-datetime-right-0029-aeb4c844"></a>
### `boolean LessThanOrEqual(DateTime left, DateTime right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 지정된 left 값이 right 값과 같거나 이전인지 확인합니다.

<a id="member-timespan-subtraction-datetime-left-datetime-right-0030-62ac38eb"></a>
### `TimeSpan Subtraction(DateTime left, DateTime right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 지정된 left 값에서 right 값을 뺀 새로운 TimeSpan 값을 반환합니다.

<a id="member-datetime-subtraction-datetime-left-timespan-right-0031-3c0ef289"></a>
### `DateTime Subtraction(DateTime left, TimeSpan right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 지정된 left 값에서 right 값을 뺀 새로운 DateTime 값을 반환합니다.

<!-- OFFICIAL_CONTENT_START postId=695 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

날짜와 시간을 나타냅니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">Day</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">DateTime의 일 구성 요소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p1124--dayofweektype.md>DayOfWeekType</a></span> <span style="font-weight:bold">DayOfWeek</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">DateTime의 요일의 구성 요소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">integer</span> <span style="font-weight:bold">Elapsed</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">DateTime을 구성하는 밀리초 단위의 정수입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">Hour</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">DateTime의 시간 구성 요소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">Millisecond</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">DateTime의 밀리초 구성 요소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">Minute</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">DateTime의 분 구성 요소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">Month</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">DateTime의 월 구성 요소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">Second</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">DateTime의 초 구성 요소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">Year</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">DateTime의 년 구성 요소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">DateTime</span> <span style="font-weight:bold">MaxValue</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">최대 DateTime 값을 나타냅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">DateTime</span> <span style="font-weight:bold">MinValue</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">최소 DateTime 값을 나타냅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">DateTime</span> <span style="font-weight:bold">UtcNow</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">협정 세계시 기준 현재 날짜와 시간을 나타내는 DateTime 값을 나타냅니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">DateTime</span>(<span style="color:#3167ad">int32</span> <span style="font-weight:normal">year</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">month</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">day</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 년, 월, 일로 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">DateTime</span>(<span style="color:#3167ad">int32</span> <span style="font-weight:normal">year</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">month</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">day</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">hour</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">minute</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">second</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 년, 월, 일, 시, 분, 초로 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">DateTime</span>(<span style="color:#3167ad">int32</span> <span style="font-weight:normal">year</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">month</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">day</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">hour</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">minute</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">second</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">millisecond</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 년, 월, 일, 시, 분, 초, 밀리초로 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">DateTime</span>(<span style="color:#3167ad">integer</span> <span style="font-weight:normal">elapsed</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">밀리초 단위의 정수로 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">DateTime</span>(<span style="color:#3167ad">string</span> <span style="font-weight:normal">dateTimeString</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 날짜 및 시간에 대한 문자열로 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">DateTime</span>(<span style="color:#3167ad">string</span> <span style="font-weight:normal">dateTimeString</span>, <span style="color:#3167ad">string</span> <span style="font-weight:normal">format</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 날짜 및 시간에 대한 문자열로 초기화합니다. 문자열의 형식은 지정된 형식과 정확하게 일치해야 합니다. format에는 DateTime 서식 지정자가 포함될 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">DateTime</span>(<span style="color:#3167ad">string</span> <span style="font-weight:normal">dateTimeString</span>, <span style="color:#3167ad">string</span> <span style="font-weight:normal">format</span>, <span style="color:#3167ad">string</span> <span style="font-weight:normal">cultureName</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 날짜 및 시간에 대한 문자열로 초기화합니다. 문자열의 형식은 지정된 형식과 정확하게 일치해야 합니다. format에는 DateTime 서식 지정자가 포함될 수 있습니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsLocalTime</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">DateTime이 LocalDateTime인지 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">ToFormattedString</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">format</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">DateTime을 문자열로 변환해 반환합니다. format에는 표준 DateTime 서식 지정자 또는 사용자 지정 DateTime 서식 지정자가 포함될 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">ToFormattedString</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">format</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">cultureName</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">DateTime을 문자열로 변환해 반환합니다. format에는 표준 DateTime 서식 지정자 또는 사용자 지정 DateTime 서식 지정자가 포함될 수 있습니다. cultureName은 문화권 이름이며 BCP 47에 정의된 표준을 따릅니다. </td> </tr> </tbody> </table>

# Operators
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">DateTime</span></span> <span style="font-weight:bold">Addition</span>(<span style="color:#3167ad"><span style="color:#3167ad">DateTime</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p696--timespan.md>TimeSpan</a></span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 left 값에 right 값을 더한 새로운 DateTime 값을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">Equality</span>(<span style="color:#3167ad"><span style="color:#3167ad">DateTime</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">DateTime</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 두 값이 같은지 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">GreaterThan</span>(<span style="color:#3167ad"><span style="color:#3167ad">DateTime</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">DateTime</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 left 값이 right 값보다 나중인지 판단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">GreaterThanOrEqual</span>(<span style="color:#3167ad"><span style="color:#3167ad">DateTime</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">DateTime</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 left 값이 right 값과 같거나 나중인지 판단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">Inequality</span>(<span style="color:#3167ad"><span style="color:#3167ad">DateTime</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">DateTime</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 두 값이 다른지 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">LessThan</span>(<span style="color:#3167ad"><span style="color:#3167ad">DateTime</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">DateTime</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 left 값이 right 값보다 이전인지 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">LessThanOrEqual</span>(<span style="color:#3167ad"><span style="color:#3167ad">DateTime</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">DateTime</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 left 값이 right 값과 같거나 이전인지 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p696--timespan.md>TimeSpan</a></span></span> <span style="font-weight:bold">Subtraction</span>(<span style="color:#3167ad"><span style="color:#3167ad">DateTime</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">DateTime</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 left 값에서 right 값을 뺀 새로운 TimeSpan 값을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">DateTime</span></span> <span style="font-weight:bold">Subtraction</span>(<span style="color:#3167ad"><span style="color:#3167ad">DateTime</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p696--timespan.md>TimeSpan</a></span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 left 값에서 right 값을 뺀 새로운 DateTime 값을 반환합니다. </td> </tr> </tbody> </table>

# SeeAlso
* [날짜와 시간 활용하기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p691.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=695 -->
