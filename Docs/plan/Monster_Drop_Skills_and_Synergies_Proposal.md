# 몬스터 사용 스킬 → 스킬북 드롭 → 습득·연계 시너지 기획

> 2026-09-18 후속 시각 기획: [몬스터 스킬 106종 전용 이펙트 기획](Monster_Skill_Unique_VFX_Plan.md). 이름·현재 효과에 맞춘 비중복 연출을 설계했으며, 리소스 선정·제작·코드 적용은 미착수다. 현재 대체 연출의 구현 상태와 구분한다.

작성일: 2026-09-18 · 사용자 의도 정정 반영 · **드롭 연결 구현 / 공유 실행·연계 통합 및 Maker 검증 미완료**

이 문서가 목표 기획의 기준이다. [구현 기록](Monster_Skill_Implementation.md)은 현재 만들어진 소스와 검증 결과를 설명한다. 현재의 플레이어용 106종 소스와 대체 연출만으로 아래 전체 흐름이 구현되었다고 판단하지 않는다.

## 1. 핵심 방향 — 상대가 쓰던 능력을 얻어 조합한다

**몬스터가 실제로 사용하는 대표 스킬을 처치 보상 스킬북으로 획득하고, 사용자는 그 스킬북을 통해 같은 스킬을 습득·장착한다. 획득한 여러 스킬의 효과와 발동 조건을 연계해 자신만의 시너지 조합을 만든다.**

진행 흐름은 **조우 → 몬스터의 스킬 경험 → 처치 → 해당 스킬북 드롭 → 습득·장착 → 다른 획득 스킬과 연계 → 필요한 스킬을 가진 몬스터 사냥**이다. 기존 자동 전투에서는 사용자가 장착·편성으로 조합을 설계하고, 전투 AI가 조건과 사용 우선순위에 따라 실행한다.

### 1.1 반드시 유지할 동일성

- 몬스터 대표 스킬, 드롭 스킬북의 습득 대상, 플레이어가 장착하는 스킬은 **같은 skillId와 공통 효과 정의**를 참조한다. 몬스터 외형에서 영감만 받은 별개 플레이어 스킬로 대체하지 않는다.
- 공격/패시브 유형, 속성, 타격 방식, 핵심 상태이상과 발동 조건을 공유한다. 같은 스킬을 사용했음을 알아볼 수 있도록 이름·아이콘·주요 이펙트도 연결한다.
- 시전자 스탯·레벨·숙련도에 따라 실제 피해량이 다른 것은 허용한다. 몬스터 난이도·보스 보정과 플레이어 성장 보정은 명시적으로 분리하되, 한쪽만 전혀 다른 효과를 쓰는 근거로 삼지 않는다.
- 현재 기준 106개 monsterId마다 획득 가능한 대표 스킬 1종과 그 스킬북 1종을 대응한다. 보스가 다른 공격 패턴까지 모두 잃는다는 뜻은 아니다. 여러 패턴 중 실제 사용하는 대표 스킬 하나가 드롭 대상이다.
- 패시브 스킬북도 가능하다. 단, 해당 몬스터가 같은 패시브를 실제 전투에서 발동해야 하며 방어막·회복·반격 등으로 관찰할 수 있어야 한다.
- 현재 특수 패턴이 없는 29개는 대표 스킬을 **몬스터에게도 구현한 뒤** 같은 스킬을 습득 가능하게 만든다. 외형 모티프만 설명하고 플레이어에게만 주는 방식은 완성 기준을 충족하지 않는다.

### 1.2 스킬북과 습득

플레이어에게 보이는 명칭은 **스킬북**으로 통일한다. 기존 내부 `SKILL_STONE` / `skill_stone.*` 식별자를 재사용할지는 저장 호환성을 검토해 구현에서 정한다. 문서의 명칭 수정만으로 아이템 ID·기존 보유분을 변경하지 않는다.

스킬북에는 스킬명, 출처 몬스터, 액티브/패시브/궁극, 기본 효과, 발동 조건, 연계할 수 있는 스킬을 표시한다. 스킬북 사용은 선택한 대원이 그 스킬을 습득·장착하는 기존 흐름과 연결하되 해금 슬롯·소유권·소모 검증을 서버에서 처리한다. 중복 습득·교체 환급은 기존 규칙과 정합성을 맞춘다.

몬스터당 스킬 종류 1개는 **매 처치 100% 드롭**이라는 뜻이 아니다. 드롭 확률·수량·보상 대상은 §8 및 구현 기록의 기존 보상 규칙을 따른다. 해당 전투에서 1회 이상 시전해야만 드롭 가능하게 할지는 미확정이다. 어떤 획득 조건을 선택하더라도 **해당 몬스터가 실제로 쓰는 대표 스킬과 책의 스킬은 반드시 일치**한다.

### 1.3 기존 해석을 정정하는 범위

이전 문서의 중심이었던 ‘몬스터 모티프의 플레이어 전용 스킬’과 ‘능력치 + 스킬 보너스’ 해석을 수정한다. **드롭 스킬끼리의 연계가 핵심**, 기존 고유 10계열과 체력·방어·민첩 등의 능력치는 이를 강화하는 보조 축이다. 공유 실행·스킬북 획득·연계는 선택적인 확장 기능이 아니라 본 시스템의 필수 완성 범위다. 의도 정정 후 후속 요청으로 스킬북 드롭 코드와 데이터도 반영했다.

## 2. 현재 데이터에서 확인한 범위

| 항목 | 확인 결과 | 해석 |
|---|---:|---|
| MonsterFullData | 106개 고유 monsterId | 본 제안의 1:1 배정 기준 |
| 종류 | 일반 59 / 정예 32 / 보스 15 | 합계 106 |
| 지역 | 숲 21 / 용암 28 / 유적 25 / 설원 17 / 협곡 15 | 합계 106 |
| 이름의 공백을 제거한 표시명 종류 | 85개 | 동일 외형·이름의 지역/등급 변형이 존재. 생물학적 종 수를 뜻하지 않음 |
| MonsterVisualData | 106행 | 외형 대응은 존재. 개별 스킬 VFX 확보와는 다름 |
| 특수 패턴 보유 | 77개 | patternsJson에 특수 공격/버프가 있음 |
| 특수 패턴 없음 | 29개 | 공유 대표 스킬을 몬스터에도 추가해야 함 |
| MonsterDropData | 106개 몬스터, 720개 드롭 행 | 전체 보상 데이터 |
| 현재 SKILL_STONE 보상 | 106개 몬스터, 121개 행 | BASE/HIDDEN 복수 행 포함. 책 종류는 106종 |
| DungeonMonsterPoolData | 105행 / 70개 몬스터 ID | 중복 던전 편성 포함 |
| 위 풀 + MonsterEncounterPoolData | 합집합 71개 ID | 나머지 35개가 미구현이라는 판정은 아님. 침략자/보스 등 별도 생성 경로 점검 필요 |
| 고유 진화 | 10계열 × 4단계 = 40행 | 한 캐릭터가 보유하는 기본 고유는 1계열의 현재 단계 1개 |

따라서 여기서 “현재 총 몬스터 수”는 **카탈로그에 등록된 106개 ID**다. 106개 모두 실제 플레이에서 조우 가능한지 이번 문서 작업으로 검증한 것은 아니다.

현재 데이터의 효과를 기준으로 삼는다. 예를 들어 자쿰에는 냉기·감속·피해 감소 패턴이, 와일드 카고에는 냉기 감속 패턴이 등록되어 있다. 원작 이미지에 맞춘다고 이를 임의로 불속성·물리 공격으로 바꾸지 않는다.

### 기존 일반 슬롯과의 관계

- 기존 39종과 기존 보유 스킬/아이템은 보존한다. 신규 106종은 공유 대표 스킬로 정합성을 맞추고 그 스킬북을 드롭에 연결한다.
- 일반 액티브는 1·3·5번, 패시브는 모든 일반 슬롯, 궁극은 5번 슬롯 규칙을 기준으로 한다. 스킬북을 얻어도 슬롯 해금 조건을 무시하지 않는다.
- 동일 monsterId의 BASE/HIDDEN에서 대표 스킬북이 나오면 같은 skillId를 가리키는 설계로 통일한다. BASE 확률은 부록 12, HIDDEN 확률·수량·등급 제한은 기존 행을 유지하여 전환했다.
- 현재 일반 액티브 78·패시브 13·궁극 15라는 분류는 플레이어용 선행 구현의 상태다. 몬스터가 실제로 쓰는 공통 효과와 대조하기 전 최종 유형·수치 확정으로 취급하지 않는다.

## 3. 시너지의 중심 — 획득한 스킬끼리 조건을 이어 준다

### 3.1 스킬 간 연계: 먼저 만든 조건을 다음 스킬이 활용

스킬 A가 감속·취약·화상·보호막 등의 조건을 만들고, 스킬 B가 그 조건을 활용하며, 필요하면 스킬 C가 생존이나 마무리를 맡는다. **두 스킬을 같이 넣었을 때 언제·왜 효과가 달라지는지** 설명할 수 있어야 한다. 단순히 같은 속성 스킬을 나열하거나 보유만으로 세트 보너스를 주는 설계가 아니다.

연계는 두 수준으로 구분한다.

- **기본 효과의 자연스러운 연계**: 취약을 준 뒤 강타하거나, 감속을 준 뒤 감속 대상 기본 공격에 반응하는 패시브를 쓰는 조합. 별도의 추가 피해 보너스가 없어도 성립한다.
- **명시적인 조건부 연계**: ‘이미 화상인 적에게 적중하면 잔불 폭발’ 같은 추가 작동. 선행 상태·후속 적중·보너스·상한·내부 간격을 공유 스킬 또는 시너지 규칙에 명시한 뒤 구현한다. 이름이 어울린다는 이유로 현재 효과가 있다고 가정하지 않는다.

자동 전투에서는 쿨다운만 맞으면 순서 없이 사용되는 문제를 해결해야 한다. 선행 상태가 유지되는 대상에 후속 스킬을 우선 선택하고, 조건이 없으면 기본 효과를 사용하거나 다른 행동을 하도록 정의한다. 무한 대기하지 않는다. 아래 예시의 화살표는 **원하는 전투 조건의 순서**이며, 현재 슬롯 번호가 그 실행 순서를 보장한다는 뜻은 아니다.

기본 설계는 한 대원 안의 연계부터 지원한다. 파티 연계는 아군이 남긴 대상 상태도 활용하는 방향을 추천하되, 자신이 받은 보호막·저장 피해 등 시전자 소유 상태는 공유하지 않는다. 상태 소유자 허용 범위와 보너스 발생 주체는 규칙마다 기록하고 검증한다.

### 3.2 능력치 시너지: 조합을 강화하는 보조 축

`체력 + 드롭킥`은 유지한다. 체력 투자로 충돌 계수를 강화하고 방어/회복 스킬로 전열을 유지하는 빌드처럼 **습득한 스킬 조합의 성격을 보강**한다. §4의 S01~S14는 보조 후보이며, 스킬 간 연계 설계를 대신하지 않는다. 수치와 적용 여부는 별도 밸런스 확정 대상이다.

### 3.3 고유 스킬 시너지: 기존 10계열의 장점을 살리는 일반 스킬 선택

| 문서 약칭 | 현재 계열 ID | 단계 1 → 단계 4 | 드롭 스킬 선택 기준 |
|---|---|---|---|
| 생명 | vitality | 자가 회복 → 생명 순환 | 최대 HP 기반 공격, 생존 후 반격, 보호막 |
| 철벽 | bulwark | 강철 피부 → 불굴의 성채 | 전열 유지, 방어 태세, 근접 범위 타격 |
| 연격 | flurry | 가속 → 폭풍의 분신 | 기본 공격 기회를 늘리는 이동/패시브 |
| 점화 | ignition | 불씨 → 불사조의 낙인 | 화상 대상 추격, 지역 압박 |
| 서리 | frost | 서리 → 혹한의 영역 | 감속 대상 집중 공격, 접근 차단 |
| 전격 | lightning | 전격 → 뇌신의 회로 | 적 밀집 활용, 연쇄 공격 |
| 맹독 | venom | 독니 → 독의 수확 | 독 지속 중 생존, 약화, 전투 지속 |
| 그림자 | shadow | 은신 → 밤의 처형자 | 표식 후 직접 피해, 처치 마무리 |
| 중력 | gravity | 인력 → 붕괴핵 | 모인 적에 광역 피해, 영역 체류 활용 |
| 공명 | resonance | 메아리 → 운명의 재연 | 적격 직접 피해 스킬의 안정적 사용 |

표의 추천 계열은 **장착 궁합**이다. 예를 들어 기존 독이 기본 공격으로 쌓인다고 해서 아래 다단 스킬이 자동으로 독을 여러 번 쌓는 것은 아니다. 고유의 발동 조건은 보존한다. 고유 단계가 낮으면 아직 해금되지 않은 효과를 전제로 시너지를 지급하지 않는다.

## 4. 보조 능력치 시너지 후보 — S01~S14

아래 S번호는 각 몬스터 표의 보조 궁합 열에서 참조한다. 핵심 드롭 스킬 간 연계는 §6의 C번호를 따른다. 수치는 밸런스 확정값이 아니라 테스트 시작점이다. **새로운 조건부 효과는 모두 추가 구현 대상**이다.

| 코드 | 조합 / 표시명 | 추가 작동 제안 | 제한 |
|---|---|---|---|
| S01 | 최대 HP + 충돌 = 묵직한 한 방 | 해당 스킬의 첫 주대상 타격에 시전자 최대 HP의 3% 추가 피해 | 시전자 물리 공격력 60% 상한. 광역 주변에는 절반. 대상 HP 비례 아님 |
| S02 | 방어 + 타격 = 철갑 반격 | 시전 시 물리·마법 피해 감소율 평균을 기준으로 첫 타격 강화 | 추가 피해는 물리 공격력 30% 상한. 이 효과가 자신을 재발동하지 않음 |
| S03 | 민첩 + 연타 = 속도 압박 | 민첩으로 해당 스킬 재사용 간격을 완만하게 단축 | 최대 15%, 전역 쿨다운/MP 규칙 무시 불가 |
| S04 | 감각 + 정밀 = 약점 포착 | 감각에 따라 해당 스킬 명중 보너스 증가 | 최대 +10%p, 필중 아님 |
| S05 | 지능 + 범위 = 응축 폭발 | 지능에 따라 해당 범위 공격의 중심 주대상 피해 강화 | 마법 공격력 30% 추가 상한, 범위 무한 확장 없음 |
| S06 | 지능 + 봉인 = 마력 차단 | 이미 봉인된 대상 또는 해당 스킬로 봉인에 성공한 대상의 직접 피해 강화 | 직접 피해 +15% 상한. 봉인 시간을 늘려 영구 봉인하지 않음 |
| S07 | 최대 HP + 보호 = 생존 순환 | 해당 방어/회복 스킬에 최대 HP 기반 소량 보호막 부가 | H의 5%, 4초, 중첩 합산 대신 갱신. 피해 반사와 재귀 금지 |
| S08 | 힘 + 취약 = 파쇄 추격 | 취약 대상에 해당 스킬 첫 타격이 힘 비례 추가 물리 피해 | 물리 공격력 30% 상한, 대상당 시전 1회 |
| S09 | 민첩 + 감속 = 냉기 사냥 | 감속 대상에게 해당 공격 적중 후 다음 기본 공격의 준비 시간을 일부 단축 | 행동당 1회, 최대 15%, 추가 기본 공격을 즉시 생성하지 않음 |
| S10 | 지능 + 화상 = 잔불 폭발 | 이미 화상인 대상에게 해당 스킬이 마법 추가 피해 | 마법 공격력 25% 상한, 행동당 주대상 1회, 화상 틱으로 발동 불가 |
| S11 | 지능 + 약화/독 = 부패 유지 | 해당 약화 스킬이 독 대상에게 적중하면 그 스킬의 약화 지속시간 연장 | +1초 상한, 독 중첩이나 수확 조건은 변경하지 않음 |
| S12 | 감각 + 처형 = 끝맺음 | HP 30% 이하 대상에 해당 직접 타격 강화 | +15% 상한, 처치 확정/보스 즉사 아님 |
| S13 | 지능 + 연쇄 = 전류 집중 | 연쇄 마지막 대상에 소량 추가 피해 | 마법 공격력 25% 상한, 추가 전이·고유 전격 재호출 금지 |
| S14 | 운 + 지원 = 행운의 여유 | 해당 지원 스킬 사용 시 운에 따라 자신에게 작은 보호막 확률 | 확률 20%, H의 3%, 내부 간격 6초. 드롭률 증가는 없음 |

H는 시전 시점의 시전자 최대 HP다. 피해 감소율 기반 보너스는 피해 감소 중첩 규칙을 먼저 적용한 실효값으로 계산한다. 추가 피해의 상한은 해당 행동 시작 때 고정하고, 추가 피해를 다시 증폭 입력으로 사용하지 않는다.

### 대표 흐름: 주황버섯이 쓰는 드롭킥을 획득

- **습득 흐름**: 주황버섯이 전투에서 버섯 드롭킥을 사용한다 → 처치 보상에서 버섯 드롭킥 스킬북을 얻는다 → 대원이 같은 skillId의 버섯 드롭킥을 습득·장착한다. 드롭·책 소모·장착은 연결했으며 몬스터의 공통 정의 사용과 Maker 검증은 남아 있다.
- **스킬 연계**: 크라피의 단단한 껍질 스킬북을 함께 습득해 첫 피격을 버티고 드롭킥을 사용한다. 생존 연계와 별도로 체력 비례 추가 피해는 아래 S01 구현이 필요하다.
- **공유 기본 효과 후보**: 근접 적 1명에게 도약 타격. 물리 공격력 110%, 기본 재사용 8초를 테스트 시작점으로 한다. 도약은 시각 연출이며 실제 이동은 유효 착지칸 검증 후에만 한다.
- **능력치 시너지**: S01. H=1,000, 물리 공격력=100이면 추가 피해는 min(30, 60)=30. H=4,000이면 min(120, 60)=60. 체력만 올려 무제한 공격 성능을 얻지는 않는다.
- **생명 고유와 조합**: 생명 계열의 해당 단계에서 최대 HP 버프가 활성화될 때 충돌 보너스도 증가한다. 낮은 단계에 최대 HP 증가가 있다고 가정하지 않는다.
- **철벽 고유와 조합**: 전열 유지 능력으로 도약 후의 위험을 견딘다. 철벽 저장 피해를 드롭킥에 자동 소비하는 새 규칙은 넣지 않는다.
- **판정**: 명중/방어 처리 전 계산한 기본+추가 피해를 정상 피해 경로로 전달. 보스 이동 면역이면 밀치기만 제외한다.
- **연출**: 주황버섯 도약 동작을 참고한 주황 잔상, 착지 원형 충격파. 독립 충격파 클립은 확보 후 연결한다.

## 5. 몬스터별 1:1 추천 목록

각 행은 **몬스터 사용 ↔ 스킬북 ↔ 플레이어 습득이 같은 skillId를 공유해야 하는 대표 스킬 후보**다. 현재 ID `skill_monster_<monsterId>`를 추적 키로 사용한다. 이름·효과 후보를 유지하되, 106개 모두 몬스터의 실제 사용/패시브 발동과 대조·연결해야 한다. A=일반 액티브, P=패시브, U=5번 슬롯 궁극 액티브. **보조 궁합 열은 S코드/기존 고유 계열**이며 핵심 연계는 §6을 따른다.

“몬스터에도 신규 구현 필요”는 현재 특수 패턴이 없는 경우다. 나머지 행도 기존 patternId를 참고한 후보일 뿐 공통 스킬로 연결되었다는 뜻은 아니다. 원래 몬스터 패턴과 선행 플레이어 구현이 다르면 공통 효과를 다시 결정하고 양쪽에 반영한다. 특히 액티브 방어 패턴을 플레이어 전용 패시브로 바꿔 둔 경우는 동일성 재검토 대상이다. 현재 패턴 원문은 §9에 보존한다.

### 5.1 숲 — 21종

| monsterId | 몬스터 | 전용 스킬 · 유형 | 공유 대표 효과 후보 | 보조 궁합 | 연출 방향 |
|---|---|---|---|---|---|
| mon_slime | 슬라임 | 말랑한 완충 · P | 몬스터에도 신규 구현 필요: 큰 직접 피해를 받은 후 짧은 완충 보호막 | S07 / 생명·철벽 | 녹색 몸통 압축 잔상 |
| mon_orange_mushroom | 주황버섯 | 버섯 드롭킥 · A | leap: 도약 후 단일 충돌 | S01 / 생명·철벽 | 주황 도약·착지 고리 |
| mon_green_mushroom | 초록버섯 | 쇠약 포자 · A | weakening_cloud: 작은 범위 피해와 공격 약화 | S11 / 맹독·중력 | 녹색 포자 구름 |
| mon_horned_mushroom | 뿔버섯 | 뿔 조준탄 · A | aimed_shot: 명중 보너스를 가진 단일 탄 | S04 / 공명·그림자 | 짧은 뿔 탄도·점 타격 |
| mon_stump | 스텀프 | 뿌리 매복 · A | ambush: 단일 강타 후 취약 | S08 / 그림자 | 바닥 뿌리 솟음 |
| mon_dark_stump | 다크스텀프 | 암흑 뿌리장 · A | shadow_root: 전방 좁은 범위 타격 | S05 / 중력 | 검은 뿌리 띠 |
| boss_mix_golem | 믹스골렘 | 대지의 철권 · U | golem_slam: 광역 강타, 주대상 짧은 기절 | S02 / 철벽·중력 | 암석 주먹·균열 |
| boss_dimensional_forest | 차원 침략자 · 하급(숲) | 균열 압쇄 · U | dimensional_slam/bind: 광역 파동 뒤 주대상 구속 타격 | S01 / 생명·중력 | 녹색 균열 고리 |
| mon_forest_evil_eye_elite | 이블아이 정예 | 포식자의 분쇄 · A | crush: 단일 고위력, 낮은 HP 대상 마무리 특화 | S12 / 그림자 | 큰 턱 잔상 |
| mon_forest_evil_eye | 이블아이 일반 | 포식 돌진 · A | crush: 짧은 접근 후 단일 타격 | S01 / 생명 | 작은 턱·전진 잔상 |
| mon_forest_curse_eye_elite | 커즈아이 정예 | 저주의 응시 · A | 몬스터에도 신규 구현 필요: 단일 피해와 짧은 취약 | S08 / 그림자·맹독 | 눈 표식·검은 파문 |
| mon_forest_curse_eye | 커즈아이 일반 | 저주 비늘 · P | 몬스터에도 신규 구현 필요: 직접 피격 시 공격자에게 짧은 약화, 내부 간격 있음 | S07 / 철벽·맹독 | 비늘막·희미한 눈 |
| mon_forest_mix_golem_elite | 믹스골렘 정예 | 암석 봉쇄 · A | earth_bind: 주대상 타격과 짧은 기절 | S02 / 철벽 | 바닥 암석 손 |
| mon_forest_mix_golem | 믹스골렘 일반 | 혼합 암석피부 · P | stone_skin 모티프: 전투 시작 후 제한 시간 피해 감소 | S07 / 철벽·생명 | 두 색 암석막 |
| mon_forest_copper_drake_elite | 카파 드레이크 정예 | 구리 송곳니 · A | 몬스터에도 신규 구현 필요: 방어형 적을 겨냥한 물리 강타 | S08 / 그림자 | 구릿빛 송곳니 |
| mon_forest_copper_drake | 카파 드레이크 일반 | 구리 비늘 · P | 몬스터에도 신규 구현 필요: 근접 직접 피해를 줄이는 짧은 방어 발동 | S07 / 철벽 | 구릿빛 비늘막 |
| mon_forest_wild_kargo_elite | 와일드 카고 | 서리 사냥꾼의 포효 · A | freeze_omen: 냉기 범위 피해·감속 | S09 / 서리 | 푸른 포효 파문 |
| mon_forest_jr_balrog_elite | 주니어 발록 정예 | 잿빛 날개 · A | ash_veil: 자신에게 짧은 양 피해 감소 | S07 / 철벽·생명 | 회색 날개 장막 |
| invader_g1_scout | 균열 정찰자 | 균열 탐지파 · A | pattern_1: 범위 피해·약화 | S11 / 맹독·중력 | 얇은 녹색 탐지 고리 |
| invader_g1_raider | 균열 약탈자 | 약탈자의 조준 · A | pattern_1: 단일 명중 강화 타격 | S04 / 연격·공명 | 균열 조준선 |
| invader_g1_elite | 균열 집행자 | 집행 낙인 · A | pattern_1: 단일 강타·취약 | S08 / 그림자 | 균열 십자 표식 |

### 5.2 용암 — 28종

| monsterId | 몬스터 | 전용 스킬 · 유형 | 공유 대표 효과 후보 | 보조 궁합 | 연출 방향 |
|---|---|---|---|---|---|
| mon_red_drake | 레드드레이크(기존) | 발화 표식 · A | ignite: 공격력 높은 적에 화염 피해·취약 | S10 / 점화·그림자 | 붉은 표식·불꽃 |
| mon_dark_drake | 다크드레이크 | 암흑 충각 · A | charge: 단일 충돌 강타 | S01 / 생명·철벽 | 검은 돌진 궤적 |
| mon_red_centaur | 붉은켄타우로스 | 열풍 창격 · A | heat_wave: 전방 화염 피해·약화 | S05 / 점화·중력 | 붉은 열풍 띠 |
| mon_manon | 마뇽 | 용의 과열 · A | overheat: 자신에게 짧은 피해 증가 버프 | S14 / 연격·공명 | 용의 숨·붉은 오라 |
| boss_crimson_balrog | 크림슨발록 | 지옥 분화 · U | eruption: 지정 범위에 3회 화염 타격 | S10 / 점화·중력 | 3단 화염 기둥 |
| mon_fire_pyrope | 파이어파이로프 | 꺼지지 않는 심지 · P | rekindle: 전투당 1회 저체력 자가 회복 | S07 / 생명 | 재점화 불씨 |
| mon_wild_boar | 와일드보어 | 멧돼지 박치기 · A | 몬스터에도 신규 구현 필요: 전열 단일 충돌·짧은 밀치기 | S01 / 생명 | 흙먼지 돌진 |
| mon_fire_boar | 파이어보어 | 불타는 엄니 · A | 몬스터에도 신규 구현 필요: 근접 타격 후 짧은 화상 | S10 / 점화 | 화염 엄니 궤적 |
| mon_drake | 드레이크 | 비룡 발톱 · A | 몬스터에도 신규 구현 필요: 동일 대상 2회 물리 타격 | S03 / 연격·그림자 | 발톱 2연 잔상 |
| mon_iron_mutt | 아이언뮤테 | 철갑 축전 · P | 몬스터에도 신규 구현 필요: 직접 피격으로 제한량 저장, 다음 기본 공격에 방출 | S02 / 철벽 | 금속 코어 점등 |
| mon_fallen_imp | 타락임프 | 잿불 폭발 · A | ember_burst: 작은 범위 피해·화상 | S10 / 점화·중력 | 보랏빛 잿불 |
| boss_jr_balrog | 주니어발록 | 마그마 파동 · U | magma_wave: 전방 넓은 범위 타격 | S05 / 중력·점화 | 지면 용암 파동 |
| boss_dimensional_lava | 차원 침략자 · 상급 | 차원 분화 · U | dimensional_eruption: 예고 후 지정 범위 강타 | S05 / 중력 | 주황 균열 폭발 |
| mon_lava_fire_stone_ball | 파이어스톤볼 | 작열 핵탄 · A | ignite: 단일 화염 피해·취약 | S10 / 점화 | 붉은 돌핵 탄도 |
| mon_lava_red_drake_elite | 레드 드레이크 정예 | 용염 낙인 · A | ignite: 고위협 대상의 취약 창을 여는 화염 타격 | S08 / 그림자·점화 | 큰 불꽃 낙인 |
| mon_lava_red_drake | 레드 드레이크 일반 | 작은 불숨 · A | ignite: 짧은 주기의 단일 화염·약한 취약 | S03 / 점화·공명 | 짧은 화염 숨결 |
| mon_lava_fire_bomb_elite | 파이어봄 정예 | 응축 화염폭탄 · A | ember_burst: 좁은 범위 고집중 피해·화상 | S05 / 점화·중력 | 압축 후 큰 폭발 |
| mon_lava_fire_bomb | 파이어봄 일반 | 불씨 수류탄 · A | ember_burst: 소형 범위 피해·화상 | S10 / 점화 | 작은 포물선 불씨 |
| mon_lava_pirate_elite | 파이렛 정예 | 해적의 철벽 룬 · A | defense_rune: 강한 단기 물리 피해 감소 | S07 / 철벽 | 큰 방어 룬 |
| mon_lava_pirate | 파이렛 일반 | 해적의 경계 · P | defense_rune 모티프: 전투 시작 시 약한 물리 피해 감소 | S07 / 생명·철벽 | 작은 방어 룬 |
| mon_lava_deep_buffoon_elite | 딥 버푼 정예 | 심층 마력 교란 · A | mana_disruption: 스킬 많은 적에 피해·봉인 | S06 / 공명 | 보라색 마력 파열 |
| mon_lava_deep_buffoon | 딥 버푼 일반 | 마력 찌르기 · A | mana_disruption: 단일 피해·짧은 봉인 | S04 / 공명·그림자 | 가는 보라 타격선 |
| mon_lava_fire_dog_elite | 파이어독 | 화염견 충돌 · A | charge: 단일 물리 돌진. 화염은 외형, 기본 화상 없음 | S01 / 생명·연격 | 불꽃 꼬리 잔상 |
| mon_lava_pianus_elite | 피아누스 | 심해 압력포 · A | deep_pressure: 범위 피해·약화 | S05 / 중력·맹독 | 푸른 압력 포탄 |
| invader_g2_scout | 공허 추적자 | 공허 추적 낙인 · A | pattern_1: 고위협 적에 화염 피해·취약 | S08 / 그림자·점화 | 주황 공허 표식 |
| invader_g2_raider | 공허 사수 | 공허 관통사격 · A | pattern_1의 단일 강타를 원거리 사격으로 재구성 | S04 / 공명 | 일직선 공허 탄 |
| invader_g2_elite | 공허 지휘관 | 침공 명령 · A | pattern_2: 자신의 짧은 피해 증가 | S14 / 연격·공명 | 공허 문장 오라 |
| invader_g4_scout | 심연 포식자 | 심연의 재생 · P | pattern_1: 전투당 1회 저체력 회복, 짧은 보호막에 특화 | S07 / 생명 | 검은 심장 맥동 |

### 5.3 유적 — 25종

| monsterId | 몬스터 | 전용 스킬 · 유형 | 공유 대표 효과 후보 | 보조 궁합 | 연출 방향 |
|---|---|---|---|---|---|
| mon_stige | 스티지 | 수호 룬 · A | defense_rune: 자신 물리 피해 감소 | S07 / 철벽 | 작은 회색 룬 |
| mon_dark_stone_golem | 다크스톤골렘 | 마력 분쇄권 · A | mana_disruption: 단일 피해·봉인 | S06 / 철벽·공명 | 검은 주먹·봉인 조각 |
| mon_evil_eye | 이블아이(유적) | 압쇄 이빨 · A | crush: 무거운 단일 타격 | S08 / 그림자 | 압축되는 턱 잔상 |
| mon_jr_wraith | 주니어레이스 | 망령의 봉인 · A | mana_seal: 스킬 많은 적에 피해·봉인 | S06 / 공명 | 보라 족쇄 |
| boss_skelegon | 스켈레곤 | 망각의 파동 · U | record_delete: 범위 피해·장시간 약화 | S11 / 맹독·중력 | 뼛조각 파문 |
| mon_thanatos | 타나토스 | 봉마 참격 · A | seal_slash: 단일 참격·봉인 | S06 / 그림자 | 검은 낫·봉인 문양 |
| boss_papulatus | 파풀라투스 | 시간의 함몰 · U | gravity_well: 범위 피해·감속. 실제 시간 정지 효과 아님 | S05 / 중력·서리 | 시계 고리·함몰 |
| mon_curse_eye | 커즈아이(유적) | 악의의 시선 · A | 몬스터에도 신규 구현 필요: 적 공격력 약화와 소량 피해 | S11 / 맹독 | 녹색 눈 파문 |
| mon_lupin | 루팡 | 바나나 투척 · A | 몬스터에도 신규 구현 필요: 빠른 단일 투사체, 명중 특화 | S04 / 연격·공명 | 바나나 포물선 |
| mon_zombie_lupin | 좀비루팡 | 부패 바나나 · A | 몬스터에도 신규 구현 필요: 단일 피해·짧은 약화·회복 억제 | S11 / 맹독 | 보라 바나나·부패 점 |
| mon_stone_golem | 스톤골렘 | 돌주먹 · A | 몬스터에도 신규 구현 필요: 방어 투자와 어울리는 근접 강타 | S02 / 철벽 | 회색 주먹 충격 |
| mon_cold_eye | 콜드아이 | 냉안 파동 · A | seal_pulse: 범위 피해. 이름만으로 봉인/빙결 추가하지 않음 | S05 / 중력·공명 | 푸른 눈 고리 |
| boss_dimensional_ruins | 차원 침략자 · 최상급 | 차원 왜곡 · U | dimensional_distortion: 넓은 범위 강타 | S05 / 중력 | 보라 균열 렌즈 |
| mon_ruins_stone_ball | 스톤볼 | 암석 탄환 · A | 몬스터에도 신규 구현 필요: 원거리 단일 물리 피해 | S04 / 공명 | 작은 돌 탄환 |
| mon_ruins_dark_leatty | 다크 리티 | 어둠의 온기 · P | 몬스터에도 신규 구현 필요: HP가 낮을 때 한시적 피해 감소 | S07 / 생명 | 검은 털 오라 |
| mon_ruins_samiho_elite | 삼미호 정예 | 여우불 삼연격 · A | 몬스터에도 신규 구현 필요: 동일 대상 3회 마법 타격 | S03 / 그림자·공명 | 여우불 3개 |
| mon_ruins_samiho | 삼미호 일반 | 여우불 · A | 몬스터에도 신규 구현 필요: 단일 유도 마법 타격 | S04 / 공명 | 작은 여우불 |
| mon_ruins_blin_elite | 깨비 정예 | 도깨비 방망이 · A | 몬스터에도 신규 구현 필요: 근접 강타·짧은 기절 | S01 / 생명·철벽 | 방망이 충격 고리 |
| mon_ruins_blin | 깨비 일반 | 도깨비 재주 · P | 몬스터에도 신규 구현 필요: 자신의 지원 스킬 사용 뒤 작은 보호막, 내부 간격 있음 | S14 / 생명 | 도깨비 불꽃 부적 |
| mon_ruins_coolie_zombie_elite | 쿨리 좀비 정예 | 죽음의 숨결 · A | 몬스터에도 신규 구현 필요: 전방 약화·회복 억제 | S11 / 맹독·중력 | 탁한 녹색 숨결 |
| mon_ruins_coolie_zombie | 쿨리 좀비 일반 | 썩은 손아귀 · A | 몬스터에도 신규 구현 필요: 근접 피해·짧은 약화 | S11 / 맹독 | 부패 손자국 |
| mon_ruins_eliza_elite | 엘리쟈 정예 | 봉인 룬 폭쇄 · A | rune_explosion: 넓은 범위 타격, 봉인된 적 우선 | S06 / 공명·중력 | 겹치는 룬 폭발 |
| mon_ruins_eliza | 엘리쟈 일반 | 엘리쟈의 봉인 · A | mana_seal: 단일 피해·봉인 | S06 / 공명 | 얇은 봉인 룬 |
| mon_ruins_crimson_balrog_elite | 크림슨 발록 정예 | 악마의 꼬리 · A | tail_sweep: 단일 물리 타격·짧은 기절 | S01 / 생명·그림자 | 붉은 꼬리 반원 |
| mon_ruins_thanatos_elite | 타나토스 정예 | 사신의 봉마검 · A | seal_slash: 봉인 공격, 저체력 적 마무리 특화 | S12 / 그림자 | 큰 검은 참격 |

### 5.4 설원 — 17종

| monsterId | 몬스터 | 전용 스킬 · 유형 | 공유 대표 효과 후보 | 보조 궁합 | 연출 방향 |
|---|---|---|---|---|---|
| mon_dark_pepe | 다크페페 | 빙판 돌진 · A | rush: 단일 돌진 타격·감속 | S09 / 서리·연격 | 검은 얼음 궤적 |
| mon_yeti_pepe | 예티와페페 | 합동 급강하 · A | dive: 명중 강화 단일 급강하 | S04 / 생명·공명 | 큰/작은 2중 잔상 |
| mon_hector | 헥터 | 혹한의 예고 · A | freeze_omen: 범위 냉기 피해·감속 | S05 / 서리·중력 | 서리 예고 고리 |
| mon_dark_yeti | 다크예티 | 빙벽 강타 · A | icewall_slam: 광역 냉기 강타 | S01 / 생명·중력 | 검푸른 빙벽 파쇄 |
| boss_zakum | 자쿰 | 절대 빙벽 · U | absolute_icewall: 자신 양 피해 감소, 종료 시 공격 효과는 추가하지 않음 | S07 / 철벽·생명 | 거대한 얼음 장막 |
| mon_blue_centaur | 푸른켄타우로스 | 영도의 물결 · A | zero_wave: 범위 냉기 피해·감속 | S09 / 서리 | 수평 냉기 물결 |
| mon_white_fang | 화이트팽 | 설원의 추격 · P | 몬스터에도 신규 구현 필요: 감속 적을 기본 공격한 뒤 다음 이동/접근 보조 | S09 / 서리·연격 | 흰 송곳니 잔상 |
| mon_coolie_zombie | 쿨리좀비(설원) | 얼어붙은 집념 · P | 몬스터에도 신규 구현 필요: 저체력에서 감속 지속시간 감소 | S07 / 생명·철벽 | 성에 낀 녹색 오라 |
| mon_jr_yeti | 주니어예티 | 눈뭉치 드롭 · A | 몬스터에도 신규 구현 필요: 짧은 도약 단일 충돌 | S01 / 생명 | 작은 눈뭉치 착지 |
| mon_ice_drake | 아이스드레이크 | 서리 이빨 · A | 몬스터에도 신규 구현 필요: 근접 냉기 타격·감속 | S09 / 서리 | 얼음 송곳니 |
| mon_yeti | 예티 | 서리 돌풍 · A | frost_gust: 범위 피해·감속 | S05 / 서리·중력 | 흰 냉기 부채꼴 |
| boss_snowman | 스노우맨 | 눈사태 포효 · U | blizzard_howl: 광역 타격, 주대상 짧은 기절 | S01 / 생명·중력 | 눈사태 고리 |
| boss_dimensional_snow | 차원 침략자 · 중급 | 차원 눈보라 · U | dimensional_blizzard: 예고 후 광역 타격. 냉기 속성 추가는 별도 결정 | S05 / 중력 | 청색 균열 폭풍 |
| invader_g3_scout | 침식 감시자 | 침식 추격 · A | pattern_1: 단일 피해·감속 | S09 / 서리·연격 | 어두운 서리 발자국 |
| invader_g3_raider | 침식 파괴병 | 침식 냉기포 · A | pattern_1: 범위 냉기 피해·감속 | S05 / 서리·중력 | 푸른 공허 포탄 |
| invader_g3_elite | 침식 감독관 | 감독관의 위압 · A | pattern_2: 범위 공격 약화 | S11 / 맹독·철벽 | 어두운 위압 고리 |
| invader_g4_elite | 심연 기사 | 심연 빙참 · A | pattern_1: 광역 냉기 강타 | S02 / 철벽·중력 | 검은 얼음 참격 |

### 5.5 협곡/수중 계열 — 15종

| monsterId | 몬스터 | 전용 스킬 · 유형 | 공유 대표 효과 후보 | 보조 궁합 | 연출 방향 |
|---|---|---|---|---|---|
| boss_horntail | 혼테일 | 삼두 용성 · U | dragon_nova: 3회 광역 화염 피해 | S10 / 점화·중력 | 세 방향 용염 폭발 |
| mon_bonefish | 본피쉬 | 뼈갑옷 · A | shell_guard: 자신 물리 피해 감소 | S07 / 철벽 | 뼈 비늘 방어막 |
| mon_shark | 샤크 | 해류 연쇄 · A | current_jump: 최대 3명 연쇄 바람 피해 | S13 / 전격·공명 | 푸른 연결 해류 |
| mon_blood_harp | 블러드하프 | 침묵의 날갯짓 · A | silence_wave: 범위 피해·짧은 마나 봉인 | S06 / 중력·공명 | 붉은 음파 고리 |
| mon_krilla | 크릴라 | 갑각 돌진 · A | shield_charge: 단일 충돌·기절 | S02 / 철벽·생명 | 갑각 충격선 |
| boss_leviathan | 레비아탄 | 심해 포식 · U | devour: 저체력 적 단일 강타. 즉사·체력 흡수는 기본에 없음 | S12 / 그림자 | 거대한 심해 턱 |
| mon_cyti | 사이티 | 사각 찌르기 · A | backstab: 단일 물리 강타 | S12 / 그림자 | 후방 방향 참격 잔상 |
| mon_octopus | 옥토퍼스 | 촉수 연타 · A | 몬스터에도 신규 구현 필요: 주대상에 3회 소규모 물리 타격 | S03 / 연격·그림자 | 촉수 3연 타격 |
| mon_krapi | 크라피 | 단단한 껍질 · P | 몬스터에도 신규 구현 필요: 첫 직접 피격을 줄이고 잠깐 보호막 | S07 / 철벽·생명 | 둥근 껍질막 |
| mon_cickle | 씨클 | 집게 끊기 · A | 몬스터에도 신규 구현 필요: 단일 타격·취약 | S08 / 그림자 | 집게 교차 궤적 |
| mon_martian | 마티안 | 외계 광선 · A | 몬스터에도 신규 구현 필요: 원거리 단일 마법 타격 | S04 / 공명 | 가는 광선 |
| mon_kappa | 캇파 | 역류 · A | undertow: 범위 피해·감속 | S09 / 서리·중력 | 낮게 퍼지는 물결 |
| boss_water_spirit | 물의정령 | 소용돌이 결박 · U | whirl_bind: 주대상 피해·짧은 기절, 주변은 낮은 피해 | S05 / 중력 | 물 회오리 구속 |
| boss_dimensional_underwater | 차원 침략자 · 하급(수중) | 차원 해일 · U | dimensional_tsunami: 전방 넓은 범위 타격 | S05 / 중력 | 청록 균열 해일 |
| invader_g4_raider | 심연 비룡 | 심연 급습 · A | pattern_1: 단일 강타·접근 연출 | S12 / 그림자·연격 | 어두운 비룡 궤적 |

## 6. 드롭 스킬끼리의 연계 조합 추천

다음은 **각 출처 몬스터가 해당 스킬을 실제 사용하고 같은 스킬북을 드롭하도록 연결한다는 목표 설계**다. 일부 개별 효과는 플레이어용 소스에 있지만, 몬스터 사용→획득→조합의 전체 경로와 자동 사용 순서는 아직 검증되지 않았다. ‘자연 연계’에도 플레이어 측 개별 효과 테스트만으로 전체 완료 표시를 하지 않는다.

### 6.1 무엇을 잡아 어떤 조합을 만드는가

| 코드 / 조합 | 획득 경로: 몬스터 → 스킬북 | 연계 흐름·이점 | 구현 시 구분할 사항 |
|---|---|---|---|
| C01 취약 후 강타 | 씨클(`mon_cickle`) → 집게 끊기 + 스톤골렘(`mon_stone_golem`) → 돌주먹 | 집게 끊기로 취약 부여 → 취약 유지 중 돌주먹 적중 | 자연 연계. 별도 세트 피해 보너스 없이 취약 규칙을 사용. 다른 직접 타격 스킬도 후속 후보 |
| C02 감속 사냥 | 다크페페(`mon_dark_pepe`) → 빙판 돌진 + 화이트팽(`mon_white_fang`) → 설원의 추격 | 감속 부여 → 같은 적 기본 공격 → 추격 패시브로 다음 접근 보조 | 자연 연계. 드롭킥/연타 스킬 사용 자체를 기본 공격으로 세지 않음. 감속 종료 후에는 조건 미충족 |
| C03 잔불 폭발 | 파이어보어(`mon_fire_boar`) → 불타는 엄니 + 파이어봄 일반(`mon_lava_fire_bomb`) → 불씨 수류탄 | 불타는 엄니로 화상 선행 → 화상 대상에 수류탄 적중 시 추가 잔불 폭발 | **추가 연계 규칙 제안/미구현**. 수류탄이 방금 만든 화상을 소급해 조건 충족으로 보지 않음. 보너스는 직접 적중·대상당 시전 1회, 계수 미확정 |
| C04 수호 룬과 부적 | 스티지(`mon_stige`) → 수호 룬 + 깨비 일반(`mon_ruins_blin`) → 도깨비 재주 | 수호 룬으로 자신 방어 → 지원 스킬 사용에 반응해 작은 보호막 획득 | 자연 연계. 단순히 같이 보유한 것만으로 상시 보호막을 주지 않음. 내부 간격·보호막 합계 상한 적용 |
| C05 방어 후 축전 반격 | 믹스골렘 일반(`mon_forest_mix_golem`) → 혼합 암석피부 + 아이언뮤테(`mon_iron_mutt`) → 철갑 축전 | 방어로 생존 유지 → 실제 직접 피해의 일부 저장 → 다음 기본 공격에 방출 | 자연 연계. 감소/보호막으로 받지 않은 피해까지 저장하지 않음. 돌주먹·드롭킥이 저장량을 소비한다고 가정하지 않음 |
| C06 봉인 후 룬 폭쇄 | 엘리쟈 일반(`mon_ruins_eliza`) → 엘리쟈의 봉인 + 엘리쟈 정예(`mon_ruins_eliza_elite`) → 봉인 룬 폭쇄 | 봉인 부여 → 봉인된 적을 우선 겨냥하는 범위 타격 | 자연 연계는 **타깃 선택**. 봉인 대상 추가 피해까지 넣으려면 별도 명시 규칙이 필요. 보스 면역이면 연계 제어는 불발 |
| C07 보호 후 드롭킥 | 크라피(`mon_krapi`) → 단단한 껍질 + 주황버섯(`mon_orange_mushroom`) → 버섯 드롭킥 | 첫 피격 감소·보호막으로 전열 생존 → 도약 타격을 안정적으로 사용 | 생존 궁합. 보호막 소모 폭발은 없음. ‘체력 + 드롭킥’의 추가 피해는 보조 S01 후보로 분리 |
| C08 취약 후 마무리 | 균열 집행자(`invader_g1_elite`) → 집행 낙인 + 레비아탄(`boss_leviathan`) → 심해 포식 | 취약 유지 → 저체력 대상에 포식 집중 | 자연 연계. 저체력·취약·사거리 모두 실제 판정. 궁극은 5번 슬롯, 보스 즉사 효과 없음 |

### 6.2 슬롯 조합 예시

5개 슬롯을 해금한 대원 기준이다. 두 패시브 전용 슬롯을 지키며, 1·3·5번 액티브의 실제 발동 우선순위는 연계 조건에 맞춰 구현한다. 낮은 승급에서는 두 스킬 조합부터 시작한다.

| 빌드 | 슬롯 1 | 슬롯 2(P) | 슬롯 3 | 슬롯 4(P) | 슬롯 5 | 핵심 연계 / 보조 고유 |
|---|---|---|---|---|---|---|
| 감속 추격 | 빙판 돌진 | 설원의 추격 | 서리 이빨 | 단단한 껍질 | 영도의 물결 | C02, 감속 유지와 접근 / 서리·연격 |
| 취약 마무리 | 집행 낙인 | 저주 비늘 | 포식자의 분쇄 | 단단한 껍질 | 심해 포식 | C01·C08, 취약과 저체력 집중 / 그림자 |
| 방어 드롭킥 | 수호 룬 | 도깨비 재주 | 버섯 드롭킥 | 단단한 껍질 | 대지의 철권 | C04·C07, 방어→보호막→전열 타격 / 생명·철벽 |
| 화상 연계 | 불타는 엄니 | 꺼지지 않는 심지 | 불씨 수류탄 | 말랑한 완충 | 지옥 분화 | C03 추가 규칙 구현 필요 / 점화 |

동일 속성 스킬을 여럿 장착해도 자동 세트 보너스는 없다. 상태 중첩·갱신 규칙, 대상 선택, 타격 간격, 생존 유지 때문에 조합 가치가 생기도록 설계한다. 기존 고유 10계열은 여기에 추가적인 선택지를 주되, 고유 스킬이 없어도 기본 드롭 스킬 연계가 성립해야 한다.

### 6.3 연계 판정 공통 규칙

- 후속 스킬의 조건 검사 시점을 명시한다. 기본은 **적중 직전 대상의 유효 상태**이며, 자신의 같은 타격이 방금 만든 상태를 선행 조건으로 소급 사용하지 않는다.
- 조건은 대상별로 검사한다. A 적에게 화상이 있다고 B 적에게도 보너스를 주지 않는다. 빗나감·사망·사거리 밖·상태 만료 시 연계 보너스가 발생하지 않는다.
- 자연 연계에는 임의의 별도 수치 보너스를 더하지 않는다. 추가 보너스가 필요한 C03 등은 수치·상한·시전당 횟수·내부 간격을 별도 정의한다.
- 추가타·화상 틱·반사·공명 재연이 다시 같은 연계 추가타를 발생시키지 않도록 원 행동 ID와 피해 출처를 구분한다.
- 유닛별 조건, 상태 소유자 허용 범위, 보호막·저장 피해의 소유권, 제어 면역을 유지한다. 단일 대원 조합을 먼저 검증한 뒤 파티 교차 연계를 검증한다.

## 7. 이펙트 연결 원칙

### 확인된 것과 추가 확보할 것

`MonsterVisualData`에는 stand/move/hit/die, modelId, 공격/피격/사망 SFX 항목이 있다. **hitRuid는 몬스터가 맞는 외형 애니메이션이므로 플레이어 공격의 타격 VFX라고 취급하면 안 된다.** 이 표만으로 몬스터 전용 스킬 VFX가 모두 준비되었다고 판단할 수 없다.

현재 `SkillSourceAnimationData` 694행, `SkillSourceVisualData` 357행은 기존 스킬 원본 연출 후보를 찾는 출발점이다. 리소스가 없는 행도 있으므로 숫자만으로 사용할 수 있는 독립 VFX 개수를 보장하지 않는다.

1. 원본 몬스터의 실제 공격·효과 클립이 있으면 같은 시각 언어를 우선 재사용한다.
2. 몬스터 몸체와 이펙트가 한 클립에 합쳐져 있으면 플레이어 몸에 그대로 붙이지 않는다. 짧은 소환 잔상으로 쓰거나 독립 효과를 찾는다.
3. 독립 클립이 없으면 기존 스킬 이펙트 중 형태가 맞는 것을 찾고 색·크기·시간을 조절한다. 원본 일치라고 표기하지 않는다.
4. 실제 RUID와 재생 결과를 확인하기 전까지 §5의 연출은 콘셉트다. 임의 RUID를 만들지 않는다.
5. 공격 시전/발사/적중/지속 영역/소리의 연결을 구분한다. 피해 판정 시점과 적중 이펙트가 일치해야 한다.

**몬스터와 플레이어의 양방향 시연이 필수다.** 같은 skillId를 몬스터가 쓰는 장면과 플레이어가 쓰는 장면에서 비교하고, 이름·속성·핵심 효과·주요 VFX의 일치를 확인한다. 체형 차이에 따른 앵커/크기 보정은 허용한다. 현재 106개 대체 클립과 공통 시전 모션은 참고 자료이며 원본 동일성 검증을 통과한 상태가 아니다. 무패턴 29종의 몬스터 측 액티브/패시브 구현도 선택사항이 아닌 완료 조건이다.

## 8. 수정된 구현 계획 및 완료 기준

### 8.1 확정 방향과 남은 밸런스 결정

**확정 방향:** 몬스터가 쓰는 대표 스킬을 같은 skillId의 스킬북으로 획득하고 사용한다. 1개 monsterId당 대표 스킬북 1종을 대응한다. 획득 스킬 간 연계가 주요 빌드 요소다. 공유 실행·드롭·습득·조합은 필수 구현 범위다.

**확정된 드롭 설정:** BASE는 부록 12의 종류·출처 등급별 4~80%, 성공 시 1권이다. 침공 17종도 같은 기준을 적용한다. HIDDEN은 기존 행별 확률·수량·등급 제한을 유지하며 같은 책을 지급한다. 구체 경로는 [구현 기록](Monster_Skill_Implementation.md#스킬북-드롭-연결--2026-09-18)을 따른다.

**미확정 세부값:** 해당 전투 내 실제 시전 이력을 드롭 조건으로 요구할지, 추가 연계 보너스 수치, 기존 스킬석의 스킬북 표시/내부 ID 이행 방식. 확정되지 않은 값은 임의로 100% 지급이나 전역 ID 교체로 구현하지 않는다. 기존 보유분은 보존한다.

### 8.2 공통 정의를 기준으로 연결할 데이터

다음은 목표 구조다. 현재 파일에 아래 필드가 모두 존재한다는 뜻은 아니다.

| 역할 | 현재 접점 | 목표 연결 |
|---|---|---|
| 공통 스킬 정본 | `master/monster_skills.json` / `MonsterSkillData` | skillId, 활성/패시브 유형, 공통 효과·발동 조건, 태그, VFX. 몬스터와 플레이어가 같은 규칙 참조 |
| 몬스터 사용 | `MonsterFullData.patternsJson` 및 몬스터 전투 로더 | monsterId → 대표 skillId; 기존 patternId와의 대응; AI 발동 조건. 보스의 나머지 패턴 보존 |
| 스킬북 보상 | `MonsterDropData` 및 아이템 카탈로그 | monsterId → 대표 스킬북 → taughtSkillId. 사용 skillId와 taughtSkillId 일치 검증 |
| 습득·장착 | 기존 소유 아이템/스킬 장착 흐름 | 책 소모와 대상 대원의 스킬 습득을 같은 서버 변경으로 처리; 중복 요청·슬롯·잠금 검증 |
| 연계 규칙 | 공통 스킬 조건 또는 시너지 규칙 데이터 후보 | 선행 상태/태그, 후속 스킬/태그, 소유자 범위, 검사 시점, 추가 효과, 횟수·상한·내부 간격 |
| 자동 사용 | 기존 전투 행동 선택 | 선행 효과 유지 중 후속 스킬/대상을 우선 선택; 조건 없는 상황의 기본 행동 보장 |
| 시연·설명 | 기존 스킬 시연/Presentation | 몬스터 사용 ↔ 플레이어 사용 비교; 출처·책·효과 표시; 조합의 선행/후속 및 성공·불발 설명 |

### 8.3 필수 작업 목록 — 현재 목표에 대한 상태

기존 106종 소스의 존재와 개별 로컬 테스트는 재사용 기반이다. 아래 end-to-end 작업은 완료되지 않았으므로 ‘새 스킬 106종 완성’으로 집계하지 않는다.

| 작업 | 상태 | 완료 기준 |
|---|---|---|
| 공통 대표 스킬 정의 정합성 | ⬜ | 106개 후보를 실제 몬스터 패턴과 대조. 유형·속성·핵심 효과 불일치 해소 및 하나의 정본 확립 |
| 몬스터 실제 사용 연결 | ⬜ | 패턴 보유 77종 대응 + 무패턴 29종 신규 구현. 액티브/패시브 모두 전투에서 관찰 가능 |
| 스킬북 드롭·습득 연결 | 🟡 데이터·코드 연결 및 로컬 검증, Maker 미검증 | 같은 몬스터의 사용 skillId = 책의 taughtSkillId = 습득 후 장착 skillId. 소모/지급 중복 방지 |
| 드롭 스킬 간 연계·자동 행동 | ⬜ | C01/C02/C04 등 자연 연계와 C03 추가 규칙을 구분해 검증. 조건부 타깃/우선순위 및 불발 시 기본 행동 |
| 몬스터/플레이어/연계 시연 | ⬜ | 현재 플레이어 대체 클립 시연을 확장해 양쪽 동일성과 선행→후속 조건을 비교 |
| 전체 경로 및 밸런스 검증 | ⬜ | 실제 조우→몬스터 사용→처치→스킬북→습득→장착→동일 효과→연계 성공을 Maker에서 재현 |

### 8.4 검증 시나리오

- 106개 monsterId에 대표 스킬과 책이 누락/중복 없이 연결된다. 특수 패턴 없는 몬스터도 능력을 실제 발동한다.
- 조우 풀에서 확인되지 않은 35개는 침략자/보스 등 실제 생성·획득 경로를 확인한다. ‘플레이어 전용 드롭 후보만 있음’을 출시 완료로 보지 않는다.
- 주황버섯이 드롭킥을 쓴 뒤 처치 보상에서 같은 스킬북을 얻고, 선택 대원이 책을 소모해 같은 스킬을 장착·사용한다. 드롭 확률 검증과 지급 성공 검증은 구분한다.
- 씨클의 집게 끊기와 스톤골렘의 돌주먹을 각각 획득한 뒤 취약이 있는/없는 대상의 피해 차이를 비교한다. 추가 세트 보너스는 없어야 한다.
- 감속→기본 공격→추격, 지원 행동→보호막, 봉인→우선 타깃이 조건 충족/실패 양쪽에서 작동한다. 자동 전투가 필요한 순서를 실제로 만든다.
- C03은 선행 화상 유무·다른 대상·빗나감·화상 틱·재연을 나눠 검사한다. 수류탄 자신의 화상으로 같은 타격의 추가 폭발이 재귀 발생하지 않는다.
- 보스 면역, 사거리 밖, 대상 사망, 상태 만료, 보호막에만 적중, 이동 가능 칸 없음, 아군이 건 상태 등 경계를 확인한다.
- 기존 고유 10계열, 슬롯 해금, 숙련도·교체 환급·중복 처리·탐험 잠금과 충돌하지 않는다.
- 시연은 `_UIScreenStateLogic:Navigate("OPEN_SKILL_SHOWCASE", "")`로 진입한다. Refresh/build logs/Play/normal logs 및 실제 효과 재생을 확인하기 전 런타임 검증 완료로 표시하지 않는다.

후속 드롭 요청으로 코드·CSV의 106종 대표 책 연결을 반영했다. 전체 흐름의 Maker 런타임 검증은 아직 수행하지 않았다.

## 9. 근거 파일 및 몬스터별 현재 패턴 대조

프로젝트 루트 기준 경로다. 몬스터 패턴·드롭은 현행 데이터, §3의 계열 설명은 고유 진화 표, 슬롯/숙련 정책은 기존 부록을 근거로 했다.

- `RootDesk/MyDesk/Data/Catalogs/MonsterFullData.csv`
- `RootDesk/MyDesk/Data/Catalogs/MonsterVisualData.csv`
- `RootDesk/MyDesk/Data/Catalogs/MonsterDropData.csv`
- `RootDesk/MyDesk/Data/Catalogs/DungeonMonsterPoolData.csv`
- `RootDesk/MyDesk/Data/Catalogs/MonsterEncounterPoolData.csv`
- `RootDesk/MyDesk/Data/Catalogs/UniqueSkillEvolutionData.csv`
- `RootDesk/MyDesk/Data/Catalogs/SkillCatalogData.csv`
- `RootDesk/MyDesk/Data/Catalogs/SkillSlotUnlockData.csv`
- `RootDesk/MyDesk/Data/Catalogs/SkillSourceVisualData.csv`
- `RootDesk/MyDesk/Data/Catalogs/SkillSourceAnimationData.csv`
- `Docs/GDD_Appendices/13_Skill_Equipment_Master_Data.md`
- `Docs/plan/Unique_Skill_Evolution_Development_Spec.md`

아래 표는 현행 데이터에서 추출한 추적용 목록이다. “풀”은 DungeonMonsterPoolData/MonsterEncounterPoolData 중 하나에서 확인했다는 뜻이며, “별도 확인”은 미구현 판정이 아니다. 현재 스킬석은 여러 컨텍스트의 itemTemplateId를 중복 제거한 값이다.

| monsterId | 현재 패턴 ID | 풀 확인 | 현재 스킬석 itemTemplateId |
|---|---|---|---|
| mon_slime | 없음 — 기본/외형 제안 | 풀 | skill_stone.skill_monster_mon_slime |
| mon_orange_mushroom | leap | 풀 | skill_stone.skill_monster_mon_orange_mushroom |
| mon_green_mushroom | weakening_cloud | 풀 | skill_stone.skill_monster_mon_green_mushroom |
| mon_horned_mushroom | aimed_shot | 풀 | skill_stone.skill_monster_mon_horned_mushroom |
| mon_stump | ambush, thorn_flurry | 풀 | skill_stone.skill_monster_mon_stump |
| boss_horntail | dragon_roar, meteor, life_drain, dragon_nova | 풀 | skill_stone.skill_monster_boss_horntail |
| mon_red_drake | ignite | 풀 | skill_stone.skill_monster_mon_red_drake |
| mon_dark_drake | charge | 풀 | skill_stone.skill_monster_mon_dark_drake |
| mon_red_centaur | heat_wave | 별도 확인 | skill_stone.skill_monster_mon_red_centaur |
| mon_manon | ground_slam, overheat | 풀 | skill_stone.skill_monster_mon_manon |
| boss_crimson_balrog | fire_breath, tail_sweep, eruption | 풀 | skill_stone.skill_monster_boss_crimson_balrog |
| mon_stige | defense_rune | 풀 | skill_stone.skill_monster_mon_stige |
| mon_dark_stone_golem | mana_disruption | 풀 | skill_stone.skill_monster_mon_dark_stone_golem |
| mon_evil_eye | crush | 풀 | skill_stone.skill_monster_mon_evil_eye |
| mon_jr_wraith | mana_seal, rune_explosion | 풀 | skill_stone.skill_monster_mon_jr_wraith |
| boss_skelegon | record_delete, seal_barrier | 풀 | skill_stone.skill_monster_boss_skelegon |
| mon_dark_pepe | rush | 풀 | skill_stone.skill_monster_mon_dark_pepe |
| mon_yeti_pepe | dive | 풀 | skill_stone.skill_monster_mon_yeti_pepe |
| mon_hector | freeze_omen | 풀 | skill_stone.skill_monster_mon_hector |
| mon_dark_yeti | icewall_slam, roar | 풀 | skill_stone.skill_monster_mon_dark_yeti |
| boss_zakum | frost_breath, tail_storm, absolute_icewall | 풀 | skill_stone.skill_monster_boss_zakum |
| mon_bonefish | shell_guard | 별도 확인 | skill_stone.skill_monster_mon_bonefish |
| mon_shark | current_jump | 별도 확인 | skill_stone.skill_monster_mon_shark |
| mon_blood_harp | silence_wave | 풀 | skill_stone.skill_monster_mon_blood_harp |
| mon_krilla | shield_charge, guard_stance | 풀 | skill_stone.skill_monster_mon_krilla |
| boss_leviathan | tidal_wave, deep_pressure, devour | 풀 | skill_stone.skill_monster_boss_leviathan |
| mon_fire_pyrope | rekindle | 풀 | skill_stone.skill_monster_mon_fire_pyrope |
| mon_thanatos | seal_slash | 풀 | skill_stone.skill_monster_mon_thanatos |
| mon_blue_centaur | zero_wave | 풀 | skill_stone.skill_monster_mon_blue_centaur |
| mon_cyti | backstab | 별도 확인 | skill_stone.skill_monster_mon_cyti |
| mon_dark_stump | dark_strike, shadow_root | 풀 | skill_stone.skill_monster_mon_dark_stump |
| boss_papulatus | dimensional_wave, gravity_well, void_seal, collapse | 풀 | skill_stone.skill_monster_boss_papulatus |
| mon_curse_eye | 없음 — 기본/외형 제안 | 별도 확인 | skill_stone.skill_monster_mon_curse_eye |
| mon_lupin | 없음 — 기본/외형 제안 | 별도 확인 | skill_stone.skill_monster_mon_lupin |
| mon_zombie_lupin | 없음 — 기본/외형 제안 | 별도 확인 | skill_stone.skill_monster_mon_zombie_lupin |
| mon_stone_golem | 없음 — 기본/외형 제안 | 별도 확인 | skill_stone.skill_monster_mon_stone_golem |
| mon_cold_eye | seal_pulse | 별도 확인 | skill_stone.skill_monster_mon_cold_eye |
| boss_mix_golem | golem_slam, earth_bind, stone_skin | 풀 | skill_stone.skill_monster_boss_mix_golem |
| mon_white_fang | 없음 — 기본/외형 제안 | 풀 | skill_stone.skill_monster_mon_white_fang |
| mon_coolie_zombie | 없음 — 기본/외형 제안 | 풀 | skill_stone.skill_monster_mon_coolie_zombie |
| mon_jr_yeti | 없음 — 기본/외형 제안 | 풀 | skill_stone.skill_monster_mon_jr_yeti |
| mon_ice_drake | 없음 — 기본/외형 제안 | 풀 | skill_stone.skill_monster_mon_ice_drake |
| mon_yeti | frost_gust | 풀 | skill_stone.skill_monster_mon_yeti |
| boss_snowman | blizzard_howl, ice_shackle | 풀 | skill_stone.skill_monster_boss_snowman |
| mon_wild_boar | 없음 — 기본/외형 제안 | 별도 확인 | skill_stone.skill_monster_mon_wild_boar |
| mon_fire_boar | 없음 — 기본/외형 제안 | 풀 | skill_stone.skill_monster_mon_fire_boar |
| mon_drake | 없음 — 기본/외형 제안 | 풀 | skill_stone.skill_monster_mon_drake |
| mon_iron_mutt | 없음 — 기본/외형 제안 | 별도 확인 | skill_stone.skill_monster_mon_iron_mutt |
| mon_fallen_imp | ember_burst | 별도 확인 | skill_stone.skill_monster_mon_fallen_imp |
| boss_jr_balrog | magma_wave, ash_veil | 풀 | skill_stone.skill_monster_boss_jr_balrog |
| mon_octopus | 없음 — 기본/외형 제안 | 별도 확인 | skill_stone.skill_monster_mon_octopus |
| mon_krapi | 없음 — 기본/외형 제안 | 별도 확인 | skill_stone.skill_monster_mon_krapi |
| mon_cickle | 없음 — 기본/외형 제안 | 별도 확인 | skill_stone.skill_monster_mon_cickle |
| mon_martian | 없음 — 기본/외형 제안 | 별도 확인 | skill_stone.skill_monster_mon_martian |
| mon_kappa | undertow | 별도 확인 | skill_stone.skill_monster_mon_kappa |
| boss_water_spirit | tide_crush, whirl_bind | 별도 확인 | skill_stone.skill_monster_boss_water_spirit |
| boss_dimensional_forest | dimensional_slam, dimensional_bind | 별도 확인 | skill_stone.skill_monster_boss_dimensional_forest |
| boss_dimensional_ruins | dimensional_distortion | 별도 확인 | skill_stone.skill_monster_boss_dimensional_ruins |
| boss_dimensional_snow | dimensional_blizzard | 별도 확인 | skill_stone.skill_monster_boss_dimensional_snow |
| boss_dimensional_lava | dimensional_eruption | 별도 확인 | skill_stone.skill_monster_boss_dimensional_lava |
| boss_dimensional_underwater | dimensional_tsunami | 별도 확인 | skill_stone.skill_monster_boss_dimensional_underwater |
| mon_forest_evil_eye_elite | crush | 풀 | skill_stone.skill_monster_mon_forest_evil_eye_elite |
| mon_forest_evil_eye | crush | 풀 | skill_stone.skill_monster_mon_forest_evil_eye |
| mon_forest_curse_eye_elite | 없음 — 기본/외형 제안 | 풀 | skill_stone.skill_monster_mon_forest_curse_eye_elite |
| mon_forest_curse_eye | 없음 — 기본/외형 제안 | 풀 | skill_stone.skill_monster_mon_forest_curse_eye |
| mon_forest_mix_golem_elite | golem_slam, earth_bind, stone_skin | 풀 | skill_stone.skill_monster_mon_forest_mix_golem_elite |
| mon_forest_mix_golem | golem_slam, earth_bind, stone_skin | 풀 | skill_stone.skill_monster_mon_forest_mix_golem |
| mon_forest_copper_drake_elite | 없음 — 기본/외형 제안 | 풀 | skill_stone.skill_monster_mon_forest_copper_drake_elite |
| mon_forest_copper_drake | 없음 — 기본/외형 제안 | 풀 | skill_stone.skill_monster_mon_forest_copper_drake |
| mon_forest_wild_kargo_elite | freeze_omen | 풀 | skill_stone.skill_monster_mon_forest_wild_kargo_elite |
| mon_forest_jr_balrog_elite | magma_wave, ash_veil | 풀 | skill_stone.skill_monster_mon_forest_jr_balrog_elite |
| mon_lava_fire_stone_ball | ignite | 풀 | skill_stone.skill_monster_mon_lava_fire_stone_ball |
| mon_lava_red_drake_elite | ignite | 풀 | skill_stone.skill_monster_mon_lava_red_drake_elite |
| mon_lava_red_drake | ignite | 풀 | skill_stone.skill_monster_mon_lava_red_drake |
| mon_lava_fire_bomb_elite | ember_burst | 풀 | skill_stone.skill_monster_mon_lava_fire_bomb_elite |
| mon_lava_fire_bomb | ember_burst | 풀 | skill_stone.skill_monster_mon_lava_fire_bomb |
| mon_lava_pirate_elite | defense_rune | 풀 | skill_stone.skill_monster_mon_lava_pirate_elite |
| mon_lava_pirate | defense_rune | 풀 | skill_stone.skill_monster_mon_lava_pirate |
| mon_lava_deep_buffoon_elite | mana_disruption | 풀 | skill_stone.skill_monster_mon_lava_deep_buffoon_elite |
| mon_lava_deep_buffoon | mana_disruption | 풀 | skill_stone.skill_monster_mon_lava_deep_buffoon |
| mon_lava_fire_dog_elite | charge | 풀 | skill_stone.skill_monster_mon_lava_fire_dog_elite |
| mon_lava_pianus_elite | tidal_wave, deep_pressure, devour | 풀 | skill_stone.skill_monster_mon_lava_pianus_elite |
| mon_ruins_stone_ball | 없음 — 기본/외형 제안 | 풀 | skill_stone.skill_monster_mon_ruins_stone_ball |
| mon_ruins_dark_leatty | 없음 — 기본/외형 제안 | 풀 | skill_stone.skill_monster_mon_ruins_dark_leatty |
| mon_ruins_samiho_elite | 없음 — 기본/외형 제안 | 풀 | skill_stone.skill_monster_mon_ruins_samiho_elite |
| mon_ruins_samiho | 없음 — 기본/외형 제안 | 풀 | skill_stone.skill_monster_mon_ruins_samiho |
| mon_ruins_blin_elite | 없음 — 기본/외형 제안 | 풀 | skill_stone.skill_monster_mon_ruins_blin_elite |
| mon_ruins_blin | 없음 — 기본/외형 제안 | 풀 | skill_stone.skill_monster_mon_ruins_blin |
| mon_ruins_coolie_zombie_elite | 없음 — 기본/외형 제안 | 풀 | skill_stone.skill_monster_mon_ruins_coolie_zombie_elite |
| mon_ruins_coolie_zombie | 없음 — 기본/외형 제안 | 풀 | skill_stone.skill_monster_mon_ruins_coolie_zombie |
| mon_ruins_eliza_elite | mana_seal, rune_explosion | 풀 | skill_stone.skill_monster_mon_ruins_eliza_elite |
| mon_ruins_eliza | mana_seal, rune_explosion | 풀 | skill_stone.skill_monster_mon_ruins_eliza |
| mon_ruins_crimson_balrog_elite | fire_breath, tail_sweep, eruption | 풀 | skill_stone.skill_monster_mon_ruins_crimson_balrog_elite |
| mon_ruins_thanatos_elite | seal_slash | 풀 | skill_stone.skill_monster_mon_ruins_thanatos_elite |
| invader_g1_scout | invader_g1_scout_pattern_1 | 별도 확인 | skill_stone.skill_monster_invader_g1_scout |
| invader_g1_raider | invader_g1_raider_pattern_1 | 별도 확인 | skill_stone.skill_monster_invader_g1_raider |
| invader_g1_elite | invader_g1_elite_pattern_1, invader_g1_elite_pattern_2 | 별도 확인 | skill_stone.skill_monster_invader_g1_elite |
| invader_g2_scout | invader_g2_scout_pattern_1 | 별도 확인 | skill_stone.skill_monster_invader_g2_scout |
| invader_g2_raider | invader_g2_raider_pattern_1 | 별도 확인 | skill_stone.skill_monster_invader_g2_raider |
| invader_g2_elite | invader_g2_elite_pattern_1, invader_g2_elite_pattern_2 | 별도 확인 | skill_stone.skill_monster_invader_g2_elite |
| invader_g3_scout | invader_g3_scout_pattern_1 | 별도 확인 | skill_stone.skill_monster_invader_g3_scout |
| invader_g3_raider | invader_g3_raider_pattern_1 | 별도 확인 | skill_stone.skill_monster_invader_g3_raider |
| invader_g3_elite | invader_g3_elite_pattern_1, invader_g3_elite_pattern_2 | 별도 확인 | skill_stone.skill_monster_invader_g3_elite |
| invader_g4_scout | invader_g4_scout_pattern_1 | 별도 확인 | skill_stone.skill_monster_invader_g4_scout |
| invader_g4_raider | invader_g4_raider_pattern_1 | 별도 확인 | skill_stone.skill_monster_invader_g4_raider |
| invader_g4_elite | invader_g4_elite_pattern_1, invader_g4_elite_pattern_2 | 별도 확인 | skill_stone.skill_monster_invader_g4_elite |

## 10. 기획 변경 이력

| 일자 | 유형 | 변경 이유 | 변경 내용·영향 |
|---|---|---|---|
| 2026-09-18 | 사용자 의도 정정 | 기존 문서가 몬스터 모티프의 플레이어용 스킬과 능력치 보너스를 중심으로 해석함 | 몬스터 실제 사용→같은 스킬북→같은 스킬 습득→드롭 스킬 간 연계를 핵심으로 확정. 기존 106종 소스는 공유 정의 대조/몬스터 연결이 필요한 기반으로 분류. 드롭·연계·양방향 시연을 필수 작업으로 기록. 이번 변경은 문서만 적용 |

2026-09-18 드롭 후속 반영: 106종 대표 책을 BASE에 연결하고 HIDDEN도 같은 책으로 통일했다. 현재 `MonsterDropData`는 720행, 스킬북 121행·106종이다. 몬스터가 같은 정의를 사용하는 작업과 Maker 검증은 남아 있다.
