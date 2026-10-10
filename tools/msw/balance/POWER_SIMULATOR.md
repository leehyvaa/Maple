# 전투력 시뮬레이터

현재 권장 도구는 [단독 70%·시너지 고점 30% 평가](POWER_VALUE.md)이다.
[다중 조합 평균 방법](POWER_STUDY.md)은 지원하는 비교 분석 도구다. 예전 실행 결과는 작업 폴더에서 제거했다.
여러 성장·분배·장착 조건의 평균, 여러 스킬 순서, 시너지, 반복 이상치와 수치 후보 재대전을 지원한다.
아래는 첫 버전의 **단일 조건 진단** 설명이다. 첫 버전은 모든 조합의 평균이 아니며,
전체 장착 적법성 검사는 새 `power_study`에서 추가되었다. 과거 수치 후보를 운영 확정값으로 사용하지 않는다.

첫 버전의 단일 조건 결과는 2026-10-07 정리 복구본과 Git 이력에 보관한다. 현행 결과는 [단독·시너지 평가](../../../SimulationReports/combat-power-value/index.html)에서 확인한다.
성장 연구실 `SimulationReports/index.html`에서도 들어갈 수 있다.
`SimulationReports/전투력_시뮬레이터.cmd`는 power_value 평가를 프로젝트 밖 작업 폴더에서 실행한다.
새 실험은 시스템 임시 폴더에 보관하고 기존 보고서는 덮어쓰지 않는다.

## 실행

```powershell
python -B -X utf8 -m tools.msw.balance.power_simulator --out SimulationReports/power-new --seeds 20
python -B -X utf8 -m tools.msw.balance.power_simulator --out SimulationReports/power-stat25 --seeds 20 --stat 25
python -B -X utf8 -m tools.msw.balance.power_simulator --out "$env:TEMP/power-quick" --quick --seeds 2 --duel-only
```

의존성은 기존 호스트 시뮬레이터와 같은 `lupa`이다. 필요하면
`python -m pip install -r tools/msw/security_test_requirements.txt`를 실행한다.
실행 중 처리 구성 수와 대전 수를 출력한다. 출력은 새 폴더만 허용하며 중간 실패를 정상 결과로 게시하지 않는다.

기본 비교는 각 스탯 10, 레벨 20, 승급 4, 부상 없음, 성격 없음, 각인 없음의 통제 캐릭터다.
성장으로 자연 획득한 계정 분포가 아닌 요소별 실험이다. 물리 검·마법 지팡이의 두 기준에서 다음을 비교한다.

- 6개 스탯 각각 +5. 결과의 단위 점수 후보는 등가 전투력 변화 / 5.
- 실제 드롭 무기 20종, 장비 레벨 1~10. 무기 레벨을 스킬 희귀도와 섞지 않는다.
- 현재 획득 가능한 `MonsterSkillData`의 슬롯 스킬 106종. 과거 `SkillCatalogData` 슬롯은 현재 캐릭터 정규화에서 몬스터 스킬책으로 교체되므로 비교 입력으로 쓰지 않는다.
- 진화 고유 스킬 10계열 × 5단계. 단계별 점수는 기본 생명 계열 1단계 대비 변화이며 절대 슬롯 점수가 아니다.
- 1~5개의 누적 슬롯 체인. 등급별 첫 스킬을 순서대로 더하는 한 가지 구성으로, 구체 ID를 결과에 기록한다.

현재 전체 기본 행렬은 376개 구성이다. `--quick`은 대표 스킬·무기만 고르는 실행 확인용이며 등급 평균의 대표성을 보장하지 않는다.
`suite.json`을 복사해 `build.character.stats`, `skillSlots`, `uniqueSkillId`, `equipment.weapon` 등을 바꾸고
`--suite <경로>`로 비교할 수 있다. 각 행의 `baseline`은 같은 파일에 있는 기준 행의 `id`를 가리켜야 한다.
고유한 `id`를 사용하고 슬롯 해금에 맞는 승급을 지정한다. 요청한 슬롯이 원본 정규화로 바뀌면 실행을 거부한다.
사용자 구성은 장착 상태의 통제 입력이며 획득 비용·계정 진행·장비 장착 신청의 합법성 검증을 대신하지 않는다.

## 전투 경계

`power_host.py`는 기존 `mlua_test_harness`의 문법 변환을 재사용한다. 현재 소스의
`EquipmentCatalogLogic.BuildInventoryItem`, `PlayerInventoryComponent` 장비 집계,
`CharacterDataSupportLogic.BuildCombatantSnapshot`, `HeadlessCombatUnitTargetLogic.BuildUnits`,
`HeadlessCombatLogic.InitializeBattleState/RunBattleTickLoop`를 실행한다.
CSV 접근·JSON·서버 실행공간 조회·로그만 호스트 포트이며 전투 승패를 점수로 합성하지 않는다.

양 진영을 모두 캐릭터 생성 경로로 만든 후 오른쪽의 진영·ID·배치를 바꾸고 `isRivalCharacter=true`를 유지한다. 일반 몬스터 전용 `EXECUTE`·`INTERRUPT`가 캐릭터 상대에 적용되지 않도록 실제 라이벌 분류를 전달한다. 2026-10-03 이전에 이 분류가 없던 측정은 해당 효과의 현행 검증으로 재사용하지 않는다.
원본의 PARTY 전용 캐릭터 능력 조건 7곳(MP 초기화/획득/시전, 진화 고유 스킬, 원거리 후퇴/타깃 유지)을
**분석 메모리에서만** 양쪽에 허용한다. 구체 스크립트·메서드·교체 수는 `report.json.host_adaptations`에 기록한다.
원본 mLua·CSV는 수정하지 않는다. 이 대전은 제품의 기존 라이벌→몬스터 변환 경로와 같다고 주장하지 않으며,
Maker/게시 MSW와의 네이티브 동등성 인증도 아니다.

1v1과 3v3를 별도 집계한다. 3v3는 양쪽에 동일한 물리 기준 동료 2명을 두고 첫 대원만 교체한다.
진영을 바꾸어 같은 seed로 한 번씩 대전한다. 원본 시간 초과의 MONSTER 우대 판정은 원장에 남기되,
양쪽 생존 또는 동시 전멸을 분석 득점에서 0.5로 처리한다. 대전 수와 독립 seed 수는 다르다.

## 산정과 해석

기준 상대는 검·지팡이 각각에 모든 스탯을 4/7/10/14/20/32/64로 둔 14개다.
같은 단계의 진영 교대·두 공격방식 득점률을 평균하고, 단계별 감소 곡선을 isotonic 회귀로 만든다.
득점률 50% 교차 지점을 단계별 현재 점수 사이에서 선형 보간한 것이 **등가 전투력**이다.
사다리 밖은 `BELOW_ANCHORS/ABOVE_ANCHORS`로 남기고 외삽하지 않는다.
이는 기준 사다리 단위의 비교 지표이며 절대적인 전투력 정답이 아니다. 좁은 효과는 승패를 바꾸지 않아
점수 차이가 0으로 측정될 수 있다. 원장의 피해량·치유·잔여 HP·시전 수와 다른 스탯 기준도 함께 본다.

신뢰구간은 모든 상대·양 진영을 묶은 seed 블록을 200번 재표집한다. 95% 이상이 사다리에 들어올 때만
산정 구간을 표시한다. 20시드 미만은 `PRELIMINARY`다. 시드 표본 구간은 상대 풀·모델 정확성·모든 상성을 보장하지 않는다.

등급 요약은 대전 조건·요소·등급·기준 공격방식별 추가 가치의 평균/중앙값/MAD를 낸다.
이상치는 같은 묶음에 산정 가능한 표본 5개 이상일 때 중앙값에서
`max(3 × 1.4826 × MAD, 현재 전투력 × 10%)`를 벗어난 경우다. 상향/하향 ±5%는 다음 실험의 가설이며,
그 변경이 평균에 가까워졌다는 검증 결과가 아니다. 무기 레벨별 2종은 표본 부족으로 판정을 보류한다.
탐험·경제 효과, 획득 난이도, 다른 동료 조합의 가치는 이 대전 지표만으로 깎지 않는다.

## 수치 후보 재대전

기존 `capture` → `overlay`를 사용해 게임 파일을 건드리지 않는 후보 스냅샷을 만든다.
같은 suite·seed·stat·mode로 기준과 후보를 각각 새 폴더에 실행한다.

```powershell
python -B -m tools.msw.balance capture --out <기준_스냅샷>
python -B -m tools.msw.balance overlay --snapshot <기준_스냅샷> --changes <변경안.json> --out <후보_스냅샷>
python -B -m tools.msw.balance.power_simulator --snapshot <기준_스냅샷> --suite <suite.json> --out <기준_결과> --seeds 20
python -B -m tools.msw.balance.power_simulator --snapshot <후보_스냅샷> --suite <suite.json> --out <후보_결과> --seeds 20
```

화면의 배분 초안 JSON은 검토용 스탯 가중치이며 자동 적용 overlay가 아니다.
기존 게임에 없는 스탯별 점수 열을 만들어 운영 데이터에 넣지 않는다.

## 산출물과 재현

`index.html`은 외부 서버·라이브러리 없이 열린다. 필터·정렬·상세·CSV 저장·스탯 점수 초안 내보내기를 제공한다.
`report.json`에 구성·전투 스냅샷·사다리·소스 및 도구 해시·분석 전용 변경·한계를 보존한다.
`matches.csv`는 전투별 상대/seed/진영/승패/피해량/치유/HP/시전 수 원장이다.
`contributions.csv`, `grades.csv`는 판단 자료, `suite.json`, `scenario.json`은 재실행 입력이다.
사용한 원본은 `input_sources.zip`에 보관한다. 새 임시 폴더에 풀고
`--source-root <압축푼폴더> --suite <suite.json>` 및 같은 seed/mode/stat로 재실행할 수 있다.
분석 코드 변경 시에는 저장된 도구 해시를 비교하고 기준/후보 모두 재실행한다.

```powershell
python -B -X utf8 -m unittest tools.msw.balance.tests.test_power_simulator -v
```

## 과거 제공 결과의 검증 기록

`SimulationReports/combat-power/`의 과거 결과는 기준 스탯 10, seed 1701~1704, 1v1/3v3의
376개 구성·752개 조건행·84,224전 예비 결과다. 사용 원본 95개 파일의 보관 해시를 확인했고,
보관 입력을 별도 호스트에 복원하여 기준·스탯·고유 스킬 5개 구성의 1,120전을 재실행한 원장이 모두 일치했다.
회귀 11개가 통과했으며 최종 HTML의 필터·상세·초안 다운로드와 모바일 가로 넘침 없음·JavaScript 오류 없음도
헤드리스 Chromium에서 확인했다. 이는 호스트 검증이며 Maker 플레이 검증 결과가 아니다.
모든 조건행은 기준 사다리 안에서 산정됐고, 이상치 플래그는 조건행 기준 HIGH 9 / LOW 30이다.
4시드 결과를 운영 점수 확정값으로 사용하지 말고 표본 확대·다른 스탯 기준·다른 조합으로 재검증한다.
