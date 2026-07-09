---
id: 860
category: "Enums"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Enums/EaseType"
content_sha256: d49dd52bde56326904752d2969830aa62d76cf2a935693fd2c9f3487a82e6ee1
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 43
html_tables: 3
type_badges: []
full_official_content: true
---

# EaseType

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `EaseType`
- 분류: `Enums / EaseType`
- 페이지 ID: `860`
- 멤버 행: `43`
- 원문 HTML 표: `3`
- 섹션별 멤버: `Members` 41, `Methods` 2
- 배지: `Static` 2

## 소스

[원본 API JSON](../../_source/api/p860.json) · [원본 content](../../_source/pages/p860.md) · [원본 info](../../_source/info/p860.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Enums/EaseType)

## 멤버 빠른 찾기

<a id="member-linear-0001-af502f2b"></a>
### `Linear`
- 종류: `Members`
- 배지: 없음
- 설명: 선형 그래프입니다. 시간 흐름에 따라 일정한 속도로 움직입니다.
- 값: 0

<a id="member-quadeaseout-0002-a029eb73"></a>
### `QuadEaseOut`
- 종류: `Members`
- 배지: 없음
- 설명: 2차 함수를 이용한 그래프입니다. 시간에 따라 위치 변화가 약간 빠르게 시작해 점차 느려집니다.
- 값: 1

<a id="member-quadeasein-0003-77dbf654"></a>
### `QuadEaseIn`
- 종류: `Members`
- 배지: 없음
- 설명: 2차 함수를 이용한 그래프입니다. 시간에 따라 위치 변화가 약간 느리게 시작해 점차 빨라집니다.
- 값: 2

<a id="member-quadeaseinout-0004-af6901fe"></a>
### `QuadEaseInOut`
- 종류: `Members`
- 배지: 없음
- 설명: 2차 함수를 이용한 그래프입니다. 시간 흐름에 따라 중간 지점까지는 QuadEaseIn으로, 이후는 QuadEaseOut을 따라 움직입니다.
- 값: 3

<a id="member-quadeaseoutin-0005-c33be2ee"></a>
### `QuadEaseOutIn`
- 종류: `Members`
- 배지: 없음
- 설명: 2차 함수를 이용한 그래프입니다. 시간 흐름에 따라 중간 지점까지는 QuadEaseOut으로, 이후는 QuadEaseIn을 따라 움직입니다.
- 값: 4

<a id="member-expoeaseout-0006-ed3f7b6a"></a>
### `ExpoEaseOut`
- 종류: `Members`
- 배지: 없음
- 설명: 지수 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuintEaseOut보다 급격합니다.
- 값: 5

<a id="member-expoeasein-0007-7f1d951c"></a>
### `ExpoEaseIn`
- 종류: `Members`
- 배지: 없음
- 설명: 지수 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuintEaseIn보다 급격합니다.
- 값: 6

<a id="member-expoeaseinout-0008-4bc28c2d"></a>
### `ExpoEaseInOut`
- 종류: `Members`
- 배지: 없음
- 설명: 지수 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuintEaseInOut보다 급격합니다. 위치 변화의 중간 지점까지는 ExpoEaseIn을, 이후는 ExpoEaseOut을 따릅니다.
- 값: 7

<a id="member-expoeaseoutin-0009-494e2f11"></a>
### `ExpoEaseOutIn`
- 종류: `Members`
- 배지: 없음
- 설명: 지수 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuintEaseOutIn보다 급격합니다. 위치 변화의 중간 지점까지는 ExpoEaseOut을, 이후는 ExpoEaseIn을 따릅니다.
- 값: 8

<a id="member-cubiceaseout-0010-a7aadcca"></a>
### `CubicEaseOut`
- 종류: `Members`
- 배지: 없음
- 설명: 3차 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuadEaseOut보다 급격합니다.
- 값: 9

<a id="member-cubiceasein-0011-7c01cf04"></a>
### `CubicEaseIn`
- 종류: `Members`
- 배지: 없음
- 설명: 3차 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuadEaseIn보다 급격합니다.
- 값: 10

<a id="member-cubiceaseinout-0012-0199988e"></a>
### `CubicEaseInOut`
- 종류: `Members`
- 배지: 없음
- 설명: 3차 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuadEaseInOut보다 급격합니다. 위치 변화의 중간 지점까지는 CubicEaseIn을, 이후는 CubicEaseOut을 따릅니다.
- 값: 11

<a id="member-cubiceaseoutin-0013-a0e489a1"></a>
### `CubicEaseOutIn`
- 종류: `Members`
- 배지: 없음
- 설명: 3차 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuadEaseOutIn보다 급격합니다. 위치 변화의 중간 지점까지는 CubicEaseOut을, 이후는 CubicEaseIn을 따릅니다.
- 값: 12

<a id="member-quarteaseout-0014-d212bc99"></a>
### `QuartEaseOut`
- 종류: `Members`
- 배지: 없음
- 설명: 4차 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 CubicEaseOut보다 급격합니다.
- 값: 13

<a id="member-quarteasein-0015-3e967f2d"></a>
### `QuartEaseIn`
- 종류: `Members`
- 배지: 없음
- 설명: 4차 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 CubicEaseIn보다 급격합니다.
- 값: 14

<a id="member-quarteaseinout-0016-7ba5f3ee"></a>
### `QuartEaseInOut`
- 종류: `Members`
- 배지: 없음
- 설명: 4차 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 CubicEaseInOut보다 급격합니다. 위치 변화의 중간 지점까지는 QuartEaseIn을, 이후는 QuartEaseOut을 따릅니다.
- 값: 15

<a id="member-quarteaseoutin-0017-e1aeef86"></a>
### `QuartEaseOutIn`
- 종류: `Members`
- 배지: 없음
- 설명: 4차 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 CubicEaseOutIn보다 급격합니다. 위치 변화의 중간 지점까지는 QuartEaseOut을, 이후는 QuartEaseIn을 따릅니다.
- 값: 16

<a id="member-quinteaseout-0018-3399740a"></a>
### `QuintEaseOut`
- 종류: `Members`
- 배지: 없음
- 설명: 5차 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuartEaseOut보다 급격합니다.
- 값: 17

<a id="member-quinteasein-0019-d468e0fe"></a>
### `QuintEaseIn`
- 종류: `Members`
- 배지: 없음
- 설명: 5차 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuartEaseIn보다 급격합니다.
- 값: 18

<a id="member-quinteaseinout-0020-db0f16dc"></a>
### `QuintEaseInOut`
- 종류: `Members`
- 배지: 없음
- 설명: 5차 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuartEaseInOut보다 급격합니다. 위치 변화가 중간 지점까지는 QuintEaseIn을, 이후는 QuintEaseOut을 따릅니다.
- 값: 19

<a id="member-quinteaseoutin-0021-6086a4fa"></a>
### `QuintEaseOutIn`
- 종류: `Members`
- 배지: 없음
- 설명: 5차 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuartEaseOutIn보다 급격합니다. 위치 변화의 중간 지점까지는 QuintEaseOut을, 이후는 QuintEaseIn을 따릅니다.
- 값: 20

<a id="member-circeaseout-0022-3c434664"></a>
### `CircEaseOut`
- 종류: `Members`
- 배지: 없음
- 설명: 원형 함수를 이용한 그래프입니다. 시간 흐름에 따라 아주 빠르게 가속해, 목적지까지 점차 감속하며 도달합니다.
- 값: 21

<a id="member-circeasein-0023-6b6e97b0"></a>
### `CircEaseIn`
- 종류: `Members`
- 배지: 없음
- 설명: 원형 함수를 이용한 그래프입니다. 시간 흐름에 따라 아주 느리게 가속을 시작해 목적지까지 아주 빠르게 가속하며 도달합니다.
- 값: 22

<a id="member-circeaseinout-0024-37e84ed2"></a>
### `CircEaseInOut`
- 종류: `Members`
- 배지: 없음
- 설명: 원형 함수를 이용한 그래프입니다. 시간 흐름에 따라 중간 지점까지는 EaseIn을, 이후는 EaseOut을 따릅니다.
- 값: 23

<a id="member-circeaseoutin-0025-99fe5889"></a>
### `CircEaseOutIn`
- 종류: `Members`
- 배지: 없음
- 설명: 원형 함수를 이용한 그래프입니다. 시간 흐름에 따라 중간 지점까지는 EaseOut을, 이후는 EaseIn을 따릅니다.
- 값: 24

<a id="member-sineeaseout-0026-c5f5d54f"></a>
### `SineEaseOut`
- 종류: `Members`
- 배지: 없음
- 설명: 사인 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuadEaseOut보다 평탄합니다.
- 값: 25

<a id="member-sineeasein-0027-d3b4d77c"></a>
### `SineEaseIn`
- 종류: `Members`
- 배지: 없음
- 설명: 사인 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuadEaseIn보다 평탄합니다.
- 값: 26

<a id="member-sineeaseinout-0028-f5913bdc"></a>
### `SineEaseInOut`
- 종류: `Members`
- 배지: 없음
- 설명: 사인 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuadEaseInOut보다 평탄합니다. 위치 변화의 중간 지점까지는 SineEaseIn을, 이후는 SineEaseOut을 따릅니다.
- 값: 27

<a id="member-sineeaseoutin-0029-3fd9dd2c"></a>
### `SineEaseOutIn`
- 종류: `Members`
- 배지: 없음
- 설명: 사인 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuadEaseOutIn보다 평탄합니다. 위치 변화의 중간 지점까지는 SineEaseOut을, 이후는 SineEaseIn을 따릅니다.
- 값: 28

<a id="member-elasticeaseout-0030-2ed792ed"></a>
### `ElasticEaseOut`
- 종류: `Members`
- 배지: 없음
- 설명: 멈출 때까지 앞뒤로 움직이는 스프링과 흡사한 모습을 보입니다. 시간 흐름에 따라 크게 왔다 갔다 하다 점차 멈춥니다.
- 값: 29

<a id="member-elasticeasein-0031-611d9ec4"></a>
### `ElasticEaseIn`
- 종류: `Members`
- 배지: 없음
- 설명: 멈출 때까지 앞뒤로 움직이는 스프링과 흡사한 모습을 보입니다. 시간 흐름에 따라 정지된 상태에서 시작해 점차 크게 앞뒤로 움직입니다.
- 값: 30

<a id="member-elasticeaseinout-0032-0e3db3e5"></a>
### `ElasticEaseInOut`
- 종류: `Members`
- 배지: 없음
- 설명: 멈출 때까지 앞뒤로 움직이는 스프링과 흡사한 모습을 보입니다. 시간 흐름에 따라 중간 지점까지는 ElasticEaseIn을, 이후는 ElasticEaseOut을 따릅니다.
- 값: 31

<a id="member-elasticeaseoutin-0033-72792943"></a>
### `ElasticEaseOutIn`
- 종류: `Members`
- 배지: 없음
- 설명: 멈출 때까지 앞뒤로 움직이는 스프링과 흡사한 모습을 보입니다. 시간 흐름에 따라 중간 지점까지는 ElasticEaseOut을, 이후는 ElasticEaseIn을 따릅니다.
- 값: 32

<a id="member-bounceeaseout-0034-ac2481ce"></a>
### `BounceEaseOut`
- 종류: `Members`
- 배지: 없음
- 설명: 탄성이 있는 공이 튀는 모습을 보입니다. 시간 흐름에 따라 높은 곳에서 떨어진 공이 점차 낮게 튀어 오르는 것처럼 움직입니다.
- 값: 33

<a id="member-bounceeasein-0035-1d61ceaf"></a>
### `BounceEaseIn`
- 종류: `Members`
- 배지: 없음
- 설명: 탄성이 있는 공이 튀는 모습을 보입니다. 시간 흐름에 따라 작게 튀어 오르다, 점점 큰 폭으로 튀어 오르며 움직입니다.
- 값: 34

<a id="member-bounceeaseinout-0036-cbd6b8f4"></a>
### `BounceEaseInOut`
- 종류: `Members`
- 배지: 없음
- 설명: 탄성이 있는 공이 튀는 모습을 보입니다. 시간 흐름에 따라 중간 지점까지는 BounceEaseIn을, 이후는 BounceEaseOut을 따릅니다.
- 값: 35

<a id="member-bounceeaseoutin-0037-48429db5"></a>
### `BounceEaseOutIn`
- 종류: `Members`
- 배지: 없음
- 설명: 탄성이 있는 공이 튀는 모습을 보입니다. 시간 흐름에 따라 중간 지점까지는 BounceEaseOut을, 이후는 BounceEaseIn을 따릅니다.
- 값: 36

<a id="member-backeaseout-0038-90c4bd3c"></a>
### `BackEaseOut`
- 종류: `Members`
- 배지: 없음
- 설명: 시간 흐름에 따라 목적지의 반대 방향으로 후진한 후 다시 목적지로 움직입니다.
- 값: 37

<a id="member-backeasein-0039-440ee0c0"></a>
### `BackEaseIn`
- 종류: `Members`
- 배지: 없음
- 설명: 시간 흐름에 따라 목적지를 살짝 지나친 뒤 다시 목적지로 움직입니다.
- 값: 38

<a id="member-backeaseinout-0040-b5005813"></a>
### `BackEaseInOut`
- 종류: `Members`
- 배지: 없음
- 설명: 시간 흐름에 따라 중간 지점까지는 BackEaseIn을, 이후는 BackEaseOut을 따릅니다.
- 값: 39

<a id="member-backeaseoutin-0041-44b251ea"></a>
### `BackEaseOutIn`
- 종류: `Members`
- 배지: 없음
- 설명: 시간 흐름에 따라 중간 지점까지는 BackEaseOut을, 이후는 BackEaseIn을 따릅니다.
- 값: 40

<a id="member-easetype-castfrom-number-value-0042-ada7a959"></a>
### `EaseType CastFrom(number value)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 숫자를 해당 타입으로 변환합니다.

<a id="member-easetype-castfrom-string-value-0043-4e1bc67c"></a>
### `EaseType CastFrom(string value)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 문자열을 해당 타입으로 변환합니다.

<!-- OFFICIAL_CONTENT_START postId=860 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

시간 흐름에 따른 값의 변화를 나타내는 그래프 모양입니다. Expo > Quint > Quart > Cubic > Quad > Sine > Linear 순으로 그래프 모양이 평탄해집니다.
# Members
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px"> <thead> <tr> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">이름</span></th> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">값</span></th> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">설명</span></th> </tr> </thead> <tbody><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Linear</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">0</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">선형 그래프입니다. 시간 흐름에 따라 일정한 속도로 움직입니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">QuadEaseOut</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">1</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">2차 함수를 이용한 그래프입니다. 시간에 따라 위치 변화가 약간 빠르게 시작해 점차 느려집니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">QuadEaseIn</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">2</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">2차 함수를 이용한 그래프입니다. 시간에 따라 위치 변화가 약간 느리게 시작해 점차 빨라집니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">QuadEaseInOut</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">3</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">2차 함수를 이용한 그래프입니다. 시간 흐름에 따라 중간 지점까지는 QuadEaseIn으로, 이후는 QuadEaseOut을 따라 움직입니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">QuadEaseOutIn</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">4</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">2차 함수를 이용한 그래프입니다. 시간 흐름에 따라 중간 지점까지는 QuadEaseOut으로, 이후는 QuadEaseIn을 따라 움직입니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">ExpoEaseOut</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">5</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">지수 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuintEaseOut보다 급격합니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">ExpoEaseIn</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">6</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">지수 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuintEaseIn보다 급격합니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">ExpoEaseInOut</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">7</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">지수 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuintEaseInOut보다 급격합니다. 위치 변화의 중간 지점까지는 ExpoEaseIn을, 이후는 ExpoEaseOut을 따릅니다. </td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">ExpoEaseOutIn</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">8</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">지수 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuintEaseOutIn보다 급격합니다. 위치 변화의 중간 지점까지는 ExpoEaseOut을, 이후는 ExpoEaseIn을 따릅니다. </td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">CubicEaseOut</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">9</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">3차 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuadEaseOut보다 급격합니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">CubicEaseIn</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">10</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">3차 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuadEaseIn보다 급격합니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">CubicEaseInOut</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">11</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">3차 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuadEaseInOut보다 급격합니다. 위치 변화의 중간 지점까지는 CubicEaseIn을, 이후는 CubicEaseOut을 따릅니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">CubicEaseOutIn</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">12</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">3차 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuadEaseOutIn보다 급격합니다. 위치 변화의 중간 지점까지는 CubicEaseOut을, 이후는 CubicEaseIn을 따릅니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">QuartEaseOut</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">13</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">4차 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 CubicEaseOut보다 급격합니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">QuartEaseIn</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">14</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">4차 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 CubicEaseIn보다 급격합니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">QuartEaseInOut</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">15</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">4차 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 CubicEaseInOut보다 급격합니다. 위치 변화의 중간 지점까지는 QuartEaseIn을, 이후는 QuartEaseOut을 따릅니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">QuartEaseOutIn</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">16</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">4차 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 CubicEaseOutIn보다 급격합니다. 위치 변화의 중간 지점까지는 QuartEaseOut을, 이후는 QuartEaseIn을 따릅니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">QuintEaseOut</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">17</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">5차 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuartEaseOut보다 급격합니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">QuintEaseIn</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">18</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">5차 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuartEaseIn보다 급격합니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">QuintEaseInOut</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">19</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">5차 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuartEaseInOut보다 급격합니다. 위치 변화가 중간 지점까지는 QuintEaseIn을, 이후는 QuintEaseOut을 따릅니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">QuintEaseOutIn</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">20</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">5차 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuartEaseOutIn보다 급격합니다. 위치 변화의 중간 지점까지는 QuintEaseOut을, 이후는 QuintEaseIn을 따릅니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">CircEaseOut</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">21</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">원형 함수를 이용한 그래프입니다. 시간 흐름에 따라 아주 빠르게 가속해, 목적지까지 점차 감속하며 도달합니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">CircEaseIn</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">22</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">원형 함수를 이용한 그래프입니다. 시간 흐름에 따라 아주 느리게 가속을 시작해 목적지까지 아주 빠르게 가속하며 도달합니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">CircEaseInOut</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">23</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">원형 함수를 이용한 그래프입니다. 시간 흐름에 따라 중간 지점까지는 EaseIn을, 이후는 EaseOut을 따릅니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">CircEaseOutIn</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">24</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">원형 함수를 이용한 그래프입니다. 시간 흐름에 따라 중간 지점까지는 EaseOut을, 이후는 EaseIn을 따릅니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">SineEaseOut</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">25</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">사인 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuadEaseOut보다 평탄합니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">SineEaseIn</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">26</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">사인 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuadEaseIn보다 평탄합니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">SineEaseInOut</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">27</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">사인 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuadEaseInOut보다 평탄합니다. 위치 변화의 중간 지점까지는 SineEaseIn을, 이후는 SineEaseOut을 따릅니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">SineEaseOutIn</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">28</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">사인 함수를 이용한 그래프입니다. 시간 흐름에 따른 위치 변화가 QuadEaseOutIn보다 평탄합니다. 위치 변화의 중간 지점까지는 SineEaseOut을, 이후는 SineEaseIn을 따릅니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">ElasticEaseOut</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">29</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">멈출 때까지 앞뒤로 움직이는 스프링과 흡사한 모습을 보입니다. 시간 흐름에 따라 크게 왔다 갔다 하다 점차 멈춥니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">ElasticEaseIn</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">30</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">멈출 때까지 앞뒤로 움직이는 스프링과 흡사한 모습을 보입니다. 시간 흐름에 따라 정지된 상태에서 시작해 점차 크게 앞뒤로 움직입니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">ElasticEaseInOut</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">31</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">멈출 때까지 앞뒤로 움직이는 스프링과 흡사한 모습을 보입니다. 시간 흐름에 따라 중간 지점까지는 ElasticEaseIn을, 이후는 ElasticEaseOut을 따릅니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">ElasticEaseOutIn</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">32</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">멈출 때까지 앞뒤로 움직이는 스프링과 흡사한 모습을 보입니다. 시간 흐름에 따라 중간 지점까지는 ElasticEaseOut을, 이후는 ElasticEaseIn을 따릅니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">BounceEaseOut</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">33</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">탄성이 있는 공이 튀는 모습을 보입니다. 시간 흐름에 따라 높은 곳에서 떨어진 공이 점차 낮게 튀어 오르는 것처럼 움직입니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">BounceEaseIn</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">34</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">탄성이 있는 공이 튀는 모습을 보입니다. 시간 흐름에 따라 작게 튀어 오르다, 점점 큰 폭으로 튀어 오르며 움직입니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">BounceEaseInOut</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">35</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">탄성이 있는 공이 튀는 모습을 보입니다. 시간 흐름에 따라 중간 지점까지는 BounceEaseIn을, 이후는 BounceEaseOut을 따릅니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">BounceEaseOutIn</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">36</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">탄성이 있는 공이 튀는 모습을 보입니다. 시간 흐름에 따라 중간 지점까지는 BounceEaseOut을, 이후는 BounceEaseIn을 따릅니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">BackEaseOut</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">37</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">시간 흐름에 따라 목적지의 반대 방향으로 후진한 후 다시 목적지로 움직입니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">BackEaseIn</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">38</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">시간 흐름에 따라 목적지를 살짝 지나친 뒤 다시 목적지로 움직입니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">BackEaseInOut</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">39</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">시간 흐름에 따라 중간 지점까지는 BackEaseIn을, 이후는 BackEaseOut을 따릅니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">BackEaseOutIn</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">40</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">시간 흐름에 따라 중간 지점까지는 BackEaseOut을, 이후는 BackEaseIn을 따릅니다.</td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EaseType</span></span> <span style="font-weight:bold">CastFrom</span>(<span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">숫자를 해당 타입으로 변환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EaseType</span></span> <span style="font-weight:bold">CastFrom</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">문자열을 해당 타입으로 변환합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=860 -->
