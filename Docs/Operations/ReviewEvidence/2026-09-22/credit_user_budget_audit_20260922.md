# 크레딧 사용량 점검 — 2026-09-22

현재 코드와 Maker MCP로 가져온 기존 테스트 로그를 확인했다. **기본 제공분을 제외하고 동시접속자 1명당 증가분만 사용하는 안정성은 확보됐다고 볼 수 없다.** 탐험 행동별 큰 저장 요청이 확인된다.

## 공식 기준

[DataStorage 사용량 제한 활용하기](https://maplestoryworlds-creators.nexon.com/ko/docs/?postId=1045), [함수 그룹과 적용 범위](https://maplestoryworlds-creators.nexon.com/ko/docs/?postId=1044)를 온라인 검색 및 공식 MSW document retriever로 확인했다.

- Get과 Set은 **각각** 월드 전체에서 분당 `100 + 10 × 동시접속자`. 유저당 증가분만 보면 각각 10이다.
- Delete/ListSorted/List/ListDataStorage/DeleteDataStorage의 유저당 증가분은 각각 분당 2이다.
- 그룹별 예산은 독립적이다. 인스턴스마다 기본분을 더하지 않는다.
- Get/Set은 최종 값의 UTF-8 바이트를 키별로 `max(1, ceil(bytes / 4000))` 계산한다. Batch도 키별 합산이며 Transact Set은 2배다.
- 최대 2분 지급량까지 누적되지만 지속적인 초과 사용을 해결하지 못한다.

## 기존 Maker 테스트 로그의 요청 비용

새 플레이를 실행하지 않고 `maker_logs(kind="normal")`로 기존 기록을 읽었다. 아래는 2026-09-22 05:40~05:42로 표시된 테스트 기록이다. 로그 시간대·당시 소스 SHA·계정 대표성은 확인하지 못했다. 실제 운영 평균이나 플랫폼 차감 잔액이 아니다.

| 작업 | 기록된 요청당 Set 추정치 | 범위 |
|---|---:|---|
| 자동 탐험 진행 | 8 | PendingJobs 30,690~30,692B만 계산. 별도 checkpoint 저장·삭제 제외 |
| 수동 탐험 행동 | 66~84 | ActiveRun과 opsjournal의 트랜잭션 |
| 자동→수동 인계 | 108 | 참여 도메인과 journal |
| 정산 ACK | 158 | 참여 도메인과 journal |
| 정산 뒤 목표 반영 | 14 | FACT_OUTBOX_DRAIN 별도 저장 |

수동 행동의 05:40:52~05:41:51 구간은 요청 13회, Set 추정치 946이다. 전체 표본에는 저장 시도 31회와 저장 성공 로그 31회가 있다. 계측 밖 DB 호출은 이 숫자에 포함하지 않았다.

## 현재 코드에서 확인한 원인

- `PersistenceRuntimePolicyData.csv`: 변경 항목만 저장하는 자동저장 주기는 300초.
- `LiveAutoExplorationApplicationLogic.mlua`: `InlineSessionWritesEnabled=false`이며, 정상 AUTO_STEP마다 외부 checkpoint 본문을 새로 저장하고 PendingJobs를 확정한 뒤 이전 본문을 정리한다.
- `ExplorationCheckpointStorageLogic.mlua`: checkpoint 본문은 BatchSet으로 실제 저장된다.
- `PlayerSaveCoordinatorComponent.mlua`: AUTO_STEP 단일 키 Batch 예외는 이미 적용돼 있다. Batch 호출 1회가 1크레딧이라는 뜻은 아니다.
- `PersistencePayloadCodecLogic.mlua`: v5 및 Packed8191 writer는 기본 비활성. 미활성 후보의 절감치를 현재 비용으로 적용하지 않았다.
- 클라이언트 자동 진행은 응답 후 1.25초 대기, 서버는 다음 step까지 1초 gate다. 실제 처리속도 측정값은 아니다.

작은 값만 있는 유효한 외부 checkpoint 경로도 본문과 PendingJobs 저장에 최소 Set 2가 든다. 분당 10회 진행이라는 가정이면 이것만 Set 20이며, 기본분을 제외한 10을 초과한다. 기존 테스트의 PendingJobs 크기라면 동일 가정에서 PendingJobs만 Set 80이다. 활동률이 낮으면 월드 평균은 낮아질 수 있으므로 정확한 최대 동접 수는 이 자료로 계산하지 않는다.

## 검증 한계와 다음 조치

현재 전체 계정 흐름 probe를 실행했지만 bootstrap loader에 최근 카탈로그 `_MonsterSkillCatalogLogic`가 없어 시작 단계에서 실패했다. 새 전체 흐름 비용을 얻었다고 주장하지 않는다. Maker 기존 빌드 로그는 Error 0이지만 이는 용량 검증과 무관하다.

개선 우선순위는 행동마다 반복 저장하는 탐험 상태의 크기·횟수와 checkpoint 생성/정리 비용이다. 보상·결제·거래의 원자성, 영수증 중복 방지와 로드 실패 후 저장 차단은 유지한다. 먼저 현재 비용 도구의 의존성을 맞추고, 대표 계정의 자동/수동/정산별 실제 정상 사용 경로를 계측해 Get/Set/Delete를 독립 검증한다. 최종 안정성은 활동 빈도와 전체 동접 수를 함께 넣어 판단한다.

제품 코드·설정·기획문서는 변경하지 않았다. 기획문서 영향 없음. 세부 계산과 원본 저장 로그는 [JSON 증거](credit_user_budget_audit_20260922.json)에 보존했다.
