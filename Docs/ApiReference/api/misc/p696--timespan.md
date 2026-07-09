---
id: 696
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/TimeSpan"
content_sha256: 02550c81acc70e6fcd5e267398d99841a2c6b91cd24aa4f3d573132972a8caad
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 39
html_tables: 39
type_badges: []
full_official_content: true
---

# TimeSpan

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `TimeSpan`
- 분류: `Misc / TimeSpan`
- 페이지 ID: `696`
- 멤버 행: `39`
- 원문 HTML 표: `39`
- 섹션별 멤버: `Properties` 14, `Constructors` 7, `Methods` 9, `Operators` 9
- 배지: `ReadOnly` 8, `Static` 17

## 소스

[원본 API JSON](../../_source/api/p696.json) · [원본 content](../../_source/pages/p696.md) · [원본 info](../../_source/info/p696.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/TimeSpan)

## 멤버 빠른 찾기

<a id="member-int32-days-0001-7f67780c"></a>
### `int32 Days`
- 종류: `Properties`
- 배지: 없음
- 설명: TimeSpan의 일 구성 요소입니다.

<a id="member-integer-elapsed-0002-f7a4beb6"></a>
### `integer Elapsed`
- 종류: `Properties`
- 배지: 없음
- 설명: TimeSpan을 구성하는 밀리초 단위의 정수입니다.

<a id="member-int32-hours-0003-ed230e40"></a>
### `int32 Hours`
- 종류: `Properties`
- 배지: 없음
- 설명: TimeSpan의 시간 구성 요소입니다.

<a id="member-int32-milliseconds-0004-9e744978"></a>
### `int32 Milliseconds`
- 종류: `Properties`
- 배지: 없음
- 설명: TimeSpan의 밀리초 구성 요소입니다.

<a id="member-int32-minutes-0005-68cae7e5"></a>
### `int32 Minutes`
- 종류: `Properties`
- 배지: 없음
- 설명: TimeSpan의 분 구성 요소입니다.

<a id="member-int32-seconds-0006-ad7df2c3"></a>
### `int32 Seconds`
- 종류: `Properties`
- 배지: 없음
- 설명: TimeSpan의 초 구성 요소입니다.

<a id="member-number-totaldays-0007-5f8b13d0"></a>
### `number TotalDays`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: TimeSpan의 총 일을 나타냅니다.

<a id="member-number-totalhours-0008-b99b791b"></a>
### `number TotalHours`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: TimeSpan의 총 시간을 나타냅니다.

<a id="member-integer-totalmilliseconds-0009-2fd62afb"></a>
### `integer TotalMilliseconds`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: TimeSpan의 총 밀리초를 나타냅니다.

<a id="member-number-totalminutes-0010-783993a6"></a>
### `number TotalMinutes`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: TimeSpan의 총 분을 나타냅니다.

<a id="member-number-totalseconds-0011-d4996680"></a>
### `number TotalSeconds`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: TimeSpan의 총 초를 나타냅니다.

<a id="member-timespan-maxvalue-0012-3e7c73c6"></a>
### `TimeSpan MaxValue`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`
- 설명: 최대 TimeSpan 값을 나타냅니다.

<a id="member-timespan-minvalue-0013-24edafd7"></a>
### `TimeSpan MinValue`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`
- 설명: 최소 TimeSpan 값을 나타냅니다.

<a id="member-timespan-zero-0014-83d2802e"></a>
### `TimeSpan Zero`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`
- 설명: 00:00:00 값을 가지는 TimeSpan 값을 나타냅니다.

<a id="member-timespan-int32-hours-int32-minutes-int32-seconds-0015-0a3a3401"></a>
### `TimeSpan(int32 hours, int32 minutes, int32 seconds)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정된 시간, 분, 초로 초기화합니다.

<a id="member-timespan-int32-days-int32-hours-int32-minutes-int32-seconds-0016-2813c4b2"></a>
### `TimeSpan(int32 days, int32 hours, int32 minutes, int32 seconds)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정된 일, 시간, 분, 초로 초기화합니다.

<a id="member-timespan-int32-days-int32-hours-int32-minutes-int32-seconds-int32-milliseconds-0017-2ccf1262"></a>
### `TimeSpan(int32 days, int32 hours, int32 minutes, int32 seconds, int32 milliseconds)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정된 일, 시간, 분, 초, 밀리초로 초기화합니다.

<a id="member-timespan-integer-elapsed-0018-a2a33867"></a>
### `TimeSpan(integer elapsed)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 밀리초 단위의 정수로 초기화합니다

<a id="member-timespan-string-timespanstring-0019-20c5efbd"></a>
### `TimeSpan(string timeSpanString)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정된 시간에 대한 문자열로 초기화합니다.

<a id="member-timespan-string-timespanstring-string-format-0020-5db658c6"></a>
### `TimeSpan(string timeSpanString, string format)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정된 시간에 대한 문자열로 초기화합니다. 문자열의 형식은 지정된 형식과 정확하게 일치해야 합니다. format에는 TimeSpan 서식 지정자가 포함될 수 있습니다.

<a id="member-timespan-string-timespanstring-string-format-string-culturename-0021-5a7e2e28"></a>
### `TimeSpan(string timeSpanString, string format, string cultureName)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정된 시간에 대한 문자열로 초기화합니다. 문자열의 형식은 지정된 형식과 정확하게 일치해야 합니다. format에는 TimeSpan 서식 지정자가 포함될 수 있습니다.

<a id="member-timespan-duration-0022-9f995995"></a>
### `TimeSpan Duration()`
- 종류: `Methods`
- 배지: 없음
- 설명: 개체의 절댓값으로 TimeSpan을 생성해 반환합니다.

<a id="member-timespan-negate-0023-76f72afd"></a>
### `TimeSpan Negate()`
- 종류: `Methods`
- 배지: 없음
- 설명: 개체의 부정값으로 TimeSpan을 생성해 반환합니다.

<a id="member-string-toformattedstring-string-format-0024-66df98d0"></a>
### `string ToFormattedString(string format)`
- 종류: `Methods`
- 배지: 없음
- 설명: TimeSpan을 문자열로 변환해 반환합니다. format에는 표준 TimeSpan 서식 지정자 및 사용자 지정 TimeSpan 서식 지정자가 포함될 수 있습니다.

<a id="member-string-toformattedstring-string-format-string-culturename-0025-24db41c8"></a>
### `string ToFormattedString(string format, string cultureName)`
- 종류: `Methods`
- 배지: 없음
- 설명: TimeSpan을 문자열로 변환해 반환합니다. format에는 표준 TimeSpan 서식 지정자 및 사용자 지정 TimeSpan 서식 지정자가 포함될 수 있습니다. cultureName은 문화권 이름이며 BCP 47에 정의된 표준을 따릅니다.

<a id="member-timespan-fromdays-number-value-0026-e80a4266"></a>
### `TimeSpan FromDays(number value)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 지정된 일 수를 나타내는 TimeSpan을 생성해 반환합니다. 지정된 값은 밀리초 단위로 반올림됩니다.

<a id="member-timespan-fromhours-number-value-0027-843c0867"></a>
### `TimeSpan FromHours(number value)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 지정된 시간을 나타내는 TimeSpan을 생성해 반환합니다. 지정된 값은 밀리초 단위로 반올림됩니다.

<a id="member-timespan-frommilliseconds-integer-value-0028-8013eb69"></a>
### `TimeSpan FromMilliseconds(integer value)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 지정한 밀리초를 나타내는 TimeSpan을 생성해 반환합니다.

<a id="member-timespan-fromminutes-number-value-0029-97e03f31"></a>
### `TimeSpan FromMinutes(number value)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 지정된 분을 나타내는 TimeSpan을 생성해 반환합니다. 지정된 값은 밀리초 단위로 반올림됩니다.

<a id="member-timespan-fromseconds-number-value-0030-791866a8"></a>
### `TimeSpan FromSeconds(number value)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 지정된 초를 나타내는 TimeSpan을 생성해 반환합니다. 지정된 값은 밀리초 단위로 반올림됩니다.

<a id="member-timespan-addition-timespan-left-timespan-right-0031-303b115b"></a>
### `TimeSpan Addition(TimeSpan left, TimeSpan right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 지정된 두 값을 더해 새로운 TimeSpan 값을 반환합니다.

<a id="member-boolean-equality-timespan-left-timespan-right-0032-5ceff732"></a>
### `boolean Equality(TimeSpan left, TimeSpan right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 지정된 두 값이 같은지 확인합니다.

<a id="member-boolean-greaterthan-timespan-left-timespan-right-0033-d82c7780"></a>
### `boolean GreaterThan(TimeSpan left, TimeSpan right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 지정된 left 값이 right 값보다 큰지를 확인합니다.

<a id="member-boolean-greaterthanorequal-timespan-left-timespan-right-0034-f4c14514"></a>
### `boolean GreaterThanOrEqual(TimeSpan left, TimeSpan right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 지정된 left 값이 right 값보다 같거나 큰지를 확인합니다.

<a id="member-boolean-inequality-timespan-left-timespan-right-0035-3770eeef"></a>
### `boolean Inequality(TimeSpan left, TimeSpan right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 지정된 두 값이 다른지 확인합니다.

<a id="member-boolean-lessthan-timespan-left-timespan-right-0036-24d0cb3d"></a>
### `boolean LessThan(TimeSpan left, TimeSpan right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 지정된 left 값이 right 값보다 작은지를 확인합니다.

<a id="member-boolean-lessthanorequal-timespan-left-timespan-right-0037-660f87d4"></a>
### `boolean LessThanOrEqual(TimeSpan left, TimeSpan right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 지정된 left 값이 right 값보다 같거나 작은지를 확인합니다.

<a id="member-timespan-subtraction-timespan-left-timespan-right-0038-b105b0f9"></a>
### `TimeSpan Subtraction(TimeSpan left, TimeSpan right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 지정된 left 값에서 right 값을 뺀 새로운 TimeSpan 값을 반환합니다.

<a id="member-timespan-unarynegation-timespan-value-0039-4c2cc778"></a>
### `TimeSpan UnaryNegation(TimeSpan value)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 지정된 value 값의 부정 값인 새로운 TimeSpan 값을 반환합니다.

<!-- OFFICIAL_CONTENT_START postId=696 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

시간 간격을 나타냅니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">Days</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">TimeSpan의 일 구성 요소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">integer</span> <span style="font-weight:bold">Elapsed</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">TimeSpan을 구성하는 밀리초 단위의 정수입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">Hours</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">TimeSpan의 시간 구성 요소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">Milliseconds</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">TimeSpan의 밀리초 구성 요소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">Minutes</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">TimeSpan의 분 구성 요소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">Seconds</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">TimeSpan의 초 구성 요소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">number</span> <span style="font-weight:bold">TotalDays</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">TimeSpan의 총 일을 나타냅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">number</span> <span style="font-weight:bold">TotalHours</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">TimeSpan의 총 시간을 나타냅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">integer</span> <span style="font-weight:bold">TotalMilliseconds</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">TimeSpan의 총 밀리초를 나타냅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">number</span> <span style="font-weight:bold">TotalMinutes</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">TimeSpan의 총 분을 나타냅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">number</span> <span style="font-weight:bold">TotalSeconds</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">TimeSpan의 총 초를 나타냅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">TimeSpan</span> <span style="font-weight:bold">MaxValue</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">최대 TimeSpan 값을 나타냅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">TimeSpan</span> <span style="font-weight:bold">MinValue</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">최소 TimeSpan 값을 나타냅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">TimeSpan</span> <span style="font-weight:bold">Zero</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">00:00:00 값을 가지는 TimeSpan 값을 나타냅니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">TimeSpan</span>(<span style="color:#3167ad">int32</span> <span style="font-weight:normal">hours</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">minutes</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">seconds</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 시간, 분, 초로 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">TimeSpan</span>(<span style="color:#3167ad">int32</span> <span style="font-weight:normal">days</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">hours</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">minutes</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">seconds</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 일, 시간, 분, 초로 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">TimeSpan</span>(<span style="color:#3167ad">int32</span> <span style="font-weight:normal">days</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">hours</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">minutes</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">seconds</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">milliseconds</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 일, 시간, 분, 초, 밀리초로 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">TimeSpan</span>(<span style="color:#3167ad">integer</span> <span style="font-weight:normal">elapsed</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">밀리초 단위의 정수로 초기화합니다 </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">TimeSpan</span>(<span style="color:#3167ad">string</span> <span style="font-weight:normal">timeSpanString</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 시간에 대한 문자열로 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">TimeSpan</span>(<span style="color:#3167ad">string</span> <span style="font-weight:normal">timeSpanString</span>, <span style="color:#3167ad">string</span> <span style="font-weight:normal">format</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 시간에 대한 문자열로 초기화합니다. 문자열의 형식은 지정된 형식과 정확하게 일치해야 합니다. format에는 TimeSpan 서식 지정자가 포함될 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">TimeSpan</span>(<span style="color:#3167ad">string</span> <span style="font-weight:normal">timeSpanString</span>, <span style="color:#3167ad">string</span> <span style="font-weight:normal">format</span>, <span style="color:#3167ad">string</span> <span style="font-weight:normal">cultureName</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 시간에 대한 문자열로 초기화합니다. 문자열의 형식은 지정된 형식과 정확하게 일치해야 합니다. format에는 TimeSpan 서식 지정자가 포함될 수 있습니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:bold">Duration</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">개체의 절댓값으로 TimeSpan을 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:bold">Negate</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">개체의 부정값으로 TimeSpan을 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">ToFormattedString</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">format</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">TimeSpan을 문자열로 변환해 반환합니다. format에는 표준 TimeSpan 서식 지정자 및 사용자 지정 TimeSpan 서식 지정자가 포함될 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">ToFormattedString</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">format</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">cultureName</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">TimeSpan을 문자열로 변환해 반환합니다. format에는 표준 TimeSpan 서식 지정자 및 사용자 지정 TimeSpan 서식 지정자가 포함될 수 있습니다. cultureName은 문화권 이름이며 BCP 47에 정의된 표준을 따릅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:bold">FromDays</span>(<span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 일 수를 나타내는 TimeSpan을 생성해 반환합니다. 지정된 값은 밀리초 단위로 반올림됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:bold">FromHours</span>(<span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 시간을 나타내는 TimeSpan을 생성해 반환합니다. 지정된 값은 밀리초 단위로 반올림됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:bold">FromMilliseconds</span>(<span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 밀리초를 나타내는 TimeSpan을 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:bold">FromMinutes</span>(<span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 분을 나타내는 TimeSpan을 생성해 반환합니다. 지정된 값은 밀리초 단위로 반올림됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:bold">FromSeconds</span>(<span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 초를 나타내는 TimeSpan을 생성해 반환합니다. 지정된 값은 밀리초 단위로 반올림됩니다. </td> </tr> </tbody> </table>

# Operators
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:bold">Addition</span>(<span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 두 값을 더해 새로운 TimeSpan 값을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">Equality</span>(<span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 두 값이 같은지 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">GreaterThan</span>(<span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 left 값이 right 값보다 큰지를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">GreaterThanOrEqual</span>(<span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 left 값이 right 값보다 같거나 큰지를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">Inequality</span>(<span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 두 값이 다른지 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">LessThan</span>(<span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 left 값이 right 값보다 작은지를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">LessThanOrEqual</span>(<span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 left 값이 right 값보다 같거나 작은지를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:bold">Subtraction</span>(<span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 left 값에서 right 값을 뺀 새로운 TimeSpan 값을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:bold">UnaryNegation</span>(<span style="color:#3167ad"><span style="color:#3167ad">TimeSpan</span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 value 값의 부정 값인 새로운 TimeSpan 값을 반환합니다. </td> </tr> </tbody> </table>

# SeeAlso
* [TimeSpan으로 시간 표현하기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p689.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=696 -->
