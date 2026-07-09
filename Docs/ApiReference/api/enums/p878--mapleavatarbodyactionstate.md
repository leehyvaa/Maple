---
id: 878
category: "Enums"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Enums/MapleAvatarBodyActionState"
content_sha256: b6ff12510004bcde46462498f407c9c2c9d7a73592c9e2d9309dd411e23e7d84
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 17
html_tables: 3
type_badges: []
full_official_content: true
---

# MapleAvatarBodyActionState

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `MapleAvatarBodyActionState`
- 분류: `Enums / MapleAvatarBodyActionState`
- 페이지 ID: `878`
- 멤버 행: `17`
- 원문 HTML 표: `3`
- 섹션별 멤버: `Members` 15, `Methods` 2
- 배지: `Static` 2

## 소스

[원본 API JSON](../../_source/api/p878.json) · [원본 content](../../_source/pages/p878.md) · [원본 info](../../_source/info/p878.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Enums/MapleAvatarBodyActionState)

## 멤버 빠른 찾기

<a id="member-invalid-0001-54e07aad"></a>
### `Invalid`
- 종류: `Members`
- 배지: 없음
- 설명: 기본값입니다. 사용하지 않습니다.
- 값: 0

<a id="member-stand-0002-726cea5b"></a>
### `Stand`
- 종류: `Members`
- 배지: 없음
- 설명: stand 값입니다. 아바타가 서있는 모습을 출력합니다.
- 값: 1

<a id="member-walk-0003-e0c705d1"></a>
### `Walk`
- 종류: `Members`
- 배지: 없음
- 설명: walk 값입니다. 아바타가 걷고 있는 모습을 출력합니다.
- 값: 2

<a id="member-attack-0004-1b81f28b"></a>
### `Attack`
- 종류: `Members`
- 배지: 없음
- 설명: attack 값입니다. 아바타가 공격하는 모습을 출력합니다
- 값: 3

<a id="member-alert-0005-b969680a"></a>
### `Alert`
- 종류: `Members`
- 배지: 없음
- 설명: alert 값입니다. 아바타가 경계하는 모습을 출력합니다.
- 값: 4

<a id="member-crouch-0006-10720c73"></a>
### `Crouch`
- 종류: `Members`
- 배지: 없음
- 설명: crouch 값입니다. 아바타가 엎드린 모습을 출력합니다.
- 값: 5

<a id="member-fall-0007-5c1ae82c"></a>
### `Fall`
- 종류: `Members`
- 배지: 없음
- 설명: fall 값입니다. 아바타가 공중에서 낙하하는 모습을 출력합니다.
- 값: 6

<a id="member-sit-0008-83125c61"></a>
### `Sit`
- 종류: `Members`
- 배지: 없음
- 설명: sit 값입니다. 아바타가 앉은 모습을 출력합니다.
- 값: 7

<a id="member-rope-0009-0f5b85a2"></a>
### `Rope`
- 종류: `Members`
- 배지: 없음
- 설명: rope 값입니다. 아바타가 로프에 매달린 모습을 출력합니다.
- 값: 8

<a id="member-ladder-0010-0bf3d1de"></a>
### `Ladder`
- 종류: `Members`
- 배지: 없음
- 설명: ladder 값입니다. 아바타가 사다리에 매달린 모습을 출력합니다.
- 값: 9

<a id="member-dead-0011-9f8a73ef"></a>
### `Dead`
- 종류: `Members`
- 배지: 없음
- 설명: dead 값입니다. 아바타가 죽은 모습을 출력합니다.
- 값: 10

<a id="member-blink-0012-2e7b5639"></a>
### `Blink`
- 종류: `Members`
- 배지: 없음
- 설명: blink 값입니다. 아바타가 잠깐 사라진 모습을 출력합니다.
- 값: 11

<a id="member-fly-0013-873c7db5"></a>
### `Fly`
- 종류: `Members`
- 배지: 없음
- 설명: fly 값입니다. 아바타가 나는 모습을 출력합니다.
- 값: 12

<a id="member-heal-0014-c1660151"></a>
### `Heal`
- 종류: `Members`
- 배지: 없음
- 설명: heal 값입니다. 아바타가 치유하는 모습을 출력합니다.
- 값: 13

<a id="member-hit-0015-ea490aaa"></a>
### `Hit`
- 종류: `Members`
- 배지: 없음
- 설명: hit 값입니다. 아바타가 피격받은 모습을 출력합니다.
- 값: 14

<a id="member-mapleavatarbodyactionstate-castfrom-number-value-0016-a4179227"></a>
### `MapleAvatarBodyActionState CastFrom(number value)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 숫자를 해당 타입으로 변환합니다.

<a id="member-mapleavatarbodyactionstate-castfrom-string-value-0017-81535a55"></a>
### `MapleAvatarBodyActionState CastFrom(string value)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 문자열을 해당 타입으로 변환합니다.

<!-- OFFICIAL_CONTENT_START postId=878 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

아바타의 특정 애니메이션을 구분합니다. BodyActionStateChangeEvent로 이벤트를 전달받아 아바타 애니메이션을 출력합니다. AvatarStateAnimationComponent의 ActionSheet value와 대응합니다.
# Members
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px"> <thead> <tr> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">이름</span></th> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">값</span></th> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">설명</span></th> </tr> </thead> <tbody><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Invalid</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">0</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">기본값입니다. 사용하지 않습니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Stand</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">1</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">stand 값입니다. 아바타가 서있는 모습을 출력합니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Walk</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">2</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">walk 값입니다. 아바타가 걷고 있는 모습을 출력합니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Attack</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">3</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">attack 값입니다. 아바타가 공격하는 모습을 출력합니다</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Alert</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">4</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">alert 값입니다. 아바타가 경계하는 모습을 출력합니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Crouch</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">5</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">crouch 값입니다. 아바타가 엎드린 모습을 출력합니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Fall</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">6</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">fall 값입니다. 아바타가 공중에서 낙하하는 모습을 출력합니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Sit</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">7</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">sit 값입니다. 아바타가 앉은 모습을 출력합니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Rope</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">8</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">rope 값입니다. 아바타가 로프에 매달린 모습을 출력합니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Ladder</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">9</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">ladder 값입니다. 아바타가 사다리에 매달린 모습을 출력합니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Dead</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">10</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">dead 값입니다. 아바타가 죽은 모습을 출력합니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Blink</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">11</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">blink 값입니다. 아바타가 잠깐 사라진 모습을 출력합니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Fly</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">12</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">fly 값입니다. 아바타가 나는 모습을 출력합니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Heal</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">13</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">heal 값입니다. 아바타가 치유하는 모습을 출력합니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Hit</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">14</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">hit 값입니다. 아바타가 피격받은 모습을 출력합니다.</td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">MapleAvatarBodyActionState</span></span> <span style="font-weight:bold">CastFrom</span>(<span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">숫자를 해당 타입으로 변환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">MapleAvatarBodyActionState</span></span> <span style="font-weight:bold">CastFrom</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">문자열을 해당 타입으로 변환합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=878 -->
