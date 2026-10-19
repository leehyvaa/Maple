# 시뮬레이션 결과

이 폴더에는 현재 채택한 분야별 결과와 성장 계산기만 둔다. 실행 중 자료·중단한 연구·후보 라운드·반복 전투 원장은 프로젝트 밖 작업 폴더에 둔다.

| 분야 | 현재 자료 |
|---|---|
| 콘텐츠 소모 속도 | [content-pacing-current](content-pacing-current/README.md) |
| 몬스터 밸런스 | [최신 정예 피해 보정](monster-balance-current/README.md) · [기존 일반·보스 연구](monster-balance-current/index.html) |
| 장비 조정 | [equipment-current-audit](equipment-current-audit/remeasure.html) |
| 스킬 조정 | [skill-iterative-audit](skill-iterative-audit/index.html) |
| 단독·시너지 전투력 평가 | [combat-power-value](combat-power-value/index.html) |
| 현행 무기 규칙의 반영 근거 | [weapon-rule-parity](weapon-rule-parity/) |

결과의 날짜·입력·측정 한계를 각 보고서에서 확인한다. 폴더 이름의 current는 매 코드 수정마다 자동 재측정된다는 뜻이 아니다.

## 성장 계산기

[index.html](index.html)을 열면 설치 없이 기존 입력 자료로 계산한다. 현재 게임 데이터로 갱신할 때만 새로고침.cmd를 실행한다. 새 스냅샷은 기본적으로 C:/DE/simulation-runs/에 만들어 프로젝트 안에 복제본이 쌓이지 않는다. --work-root로 다른 외부 작업 폴더를 지정할 수 있다.

입력자료.json은 해당 PC의 외부 스냅샷 위치를 기록하는 로컬 파일이며 Git에 넣지 않는다. 파일이 없거나 스냅샷이 삭제됐다면 새로고침으로 다시 만든 뒤 분석 변경안을 적용한다. 정리 시 제거한 9월의 끊긴 경로를 현재 입력으로 사용하지 않는다.

이 계산기는 행동량 가정에 따른 수학적 예상이다. 실제 전투·에너지·입장 조건·부상·장비 파밍 전체를 재현하지 않는다. 장기 성장·실제 탐험 호스트 도구는 [balance 안내](../tools/msw/balance/README.md)를 따른다.

## 결과 보관

- 새 연구는 프로젝트 밖에서 실행한다. 완료 후 채택한 최종 결과와 그 재현에 필요한 입력·시드·설정·반영 영수증만 이 목록에 등록한다.
- 이전 결과의 HTML만 남기고 연결된 CSV·JSON을 지우지 않는다. 대체된 결과 묶음은 복구본 또는 Git 이력으로 함께 옮긴다.
- 기획이 인용하는 과거 최종 반영 기록은 [밸런스 반영 기록](../Archive/Operations/20261008/Balance_Publication_History.md)에 모았다.
- 현재 전투력 검사가 사용하는 고정 입력은 tools/msw/fixtures/public_power_reference.json으로 분리했다.
- 2026-10-07 정리의 복구 위치와 범위는 [검토 자료 보관 안내](../Docs/Operations/ReviewEvidence/README.md)를 따른다. 이번 정리에서 새 시뮬레이션·테스트·감사는 실행하지 않았다.
