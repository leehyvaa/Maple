# 탐험 크레딧 추가 최적화 — 수동 전투 재조회 캐시

2026-09-22. 게임성·응답 계약·데이터 보호를 유지하면서 확인된 중복 읽기 한 곳을 제거했다. 이번 단계는 여기서 마무리한다. 유저당 분당 제공량만으로 전체 게임이 운영 가능한지는 아직 입증하지 않았다.

## 변경과 보호 조건

- `ExplorationBattleReplayPersistenceLogic.Load`는 서버가 저장소에서 읽고 기존 검증을 통과시킨 수동 전투 재생 기록 한 개를 플레이어의 `PlayerRunStateComponent._T.pendingBattleReplay`에 보관한다.
- 캐시 적중에는 비어 있지 않은 ProfileCode와 runId·battleId·storageKey의 일치가 모두 필요하다. 저장소 키는 기존대로 서버의 authoritative run에서 얻는다. 클라이언트가 캐시 본문이나 키를 지정하는 경로는 추가하지 않았다.
- 최초 읽기와 재조회 모두 독립된 복사본을 반환한다. 응답 가공이 다음 응답의 재생 기록을 변형하지 않는다.
- 조회 실패와 schemaVersion·runId·battleId·replay 검증 실패는 캐시에 남기지 않는다. 다음 요청에서 재조회한다.
- `RestorePayload`는 동일한 JSON으로 복원해도 캐시를 비운다. ACK, 재수화, 롤백 뒤의 다음 요청은 다시 읽는다. 진행 중인 읽기가 뒤늦게 끝나도 제거된 캐시를 다시 게시하지 않는다.
- 기존 저장 빈도, 기록 선행 저장 → ActiveRun commit → 공개 순서, ACK commit 이후 삭제, 보상 확정·중복 지급 방지, 로드/저장 불확실성 차단은 변경하지 않았다.

플레이어마다 한 항목만 보관하며 공용 캐시·TTL·새 저장 스키마는 없다. 기존 재생 기록의 저장 한도는 290000바이트이며, 디코딩한 Lua 테이블과 응답 복사본의 실제 메모리는 이 저장 바이트보다 클 수 있다. 동시 최초 조회는 각각 저장소를 읽을 수 있다. 별도 대기열이나 요청 병합까지 추가하지 않았다.

## 검증 결과

| 검사 | 결과 |
|---|---|
| `manual_command_response_regression.py` | 20개 통과 |
| `checkpoint_decode_failure_regression.py` | 4개 통과 |
| Maker Refresh 후 실제 Play/서버 저장소 시험 | 아래 조건 통과 |
| Maker 최종 build 로그 | Error 0, Warning 43; 변경한 두 스크립트를 지목하는 Warning 없음 |
| Maker 최종 normal 로그 | Error 0; 별도 시작 smoke 시간 경고 1건(`ok=true`, `replayMatch=true`, `worstRunMs=756.0`) |

수동 명령 회귀 검사에서는 실제 상세 투영 5회와 중복 명령 5회가 같은 재생 기록을 반환하면서 저장소 읽기 1회, 상태 저장 1회, 보상 확정 1회를 유지했다. 추가 검사는 응답 복사본 오염, 사용자/실행/전투/키 불일치, 조회 실패 재시도, 잘못된 기록, 같은 JSON 복원, 읽기 중 복원, ACK 저장 실패와 재시도·중복 ACK를 포함한다.

기존 테스트의 cargo fixture는 현재 `BuildOrderedBagRows` 의존성과 공개 가방 행 필드를 반영했다. 제품의 보안 검사를 완화하지 않았으며, 캐시 변경 전 원래 12개 테스트가 통과하는 것을 먼저 확인했다.

추가로 실행한 `minigame_persistence_regression.py` 6개는 테스트 초기화 단계에서 `_LiveOpsJournalStorageLogic` 누락으로 오류가 났다. 변경한 `Load`와 `RestorePayload`를 메모리 안에서 HEAD의 변경 전 본문으로 대체해도 동일한 6개 오류가 발생했다. 이 묶음은 통과로 세지 않았으며, 관련 없는 테스트 환경 수정을 이번 캐시 변경에 섞지 않았다.

## Maker 실측 범위

실제 서버의 `RunAccountOperation` 안에서 새 GUID의 시험 키만 만들고, 동일한 8318바이트 재생 기록을 조회했다. 기존 `LoadUserJson`과 검증 경로를 10회 실행한 기준선과 새 `Load`를 10회 실행한 결과다.

| 동일 기록 10회 조회 | 캐시 없는 기준선 | 새 경로 |
|---|---:|---:|
| 실제 GetAndWait 호출 | 10 | 1 |
| 기존 진단기의 Get 모델 크레딧 | 30 | 3 |

반환된 이벤트와 boolean을 매번 수정해도 다음 조회의 값이 보존됐다. 동일한 `PayloadJson`으로 `RestorePayload`한 뒤에는 실제 읽기 1회가 다시 발생했다. 다른 battleId는 `BATTLE_REPLAY_INVALID`로 거절됐고 올바른 요청의 재시도는 성공했다. 시험 전후 계정 PayloadJson과 DataGeneration이 같았고, 원래 임시 캐시·계측 설정을 복원한 뒤 시험 키 삭제 성공을 확인했다.

```text
DE-CREDIT REPLAY_CACHE_VERIFY {"detachedCopies":true,"ok":true,"uncachedModelCredits":30,"cleaned":true,"cachedModelCredits":3,"coldReads":1,"tested":true,"accountUnchanged":true,"uncachedReads":10,"recordBytes":8318,"cachedReads":1,"mismatchRejected":true}
DE-CREDIT REPLAY_CACHE_DONE ok=true code=
```

이는 Maker 실제 저장소에서 시험용 재생 본문으로 확인한 결과다. 실제 전투 시작부터 UI 재생·ACK·재접속까지의 전체 플레이를 네이티브에서 재현했다는 뜻은 아니다. ACK·롤백·응답 투영의 회귀 검사는 호스트에서 실행했다. 모델 크레딧은 프로젝트 진단기의 바이트 기준 추정값이며 실제 플랫폼 잔액 측정값이 아니다. 10→1은 캐시가 유지되는 동안 동일한 기록을 반복 조회한 경우에만 적용되며 전체 게임 크레딧 90% 절감으로 해석하지 않는다.

## 여기서 마무리하는 이유

검토한 자동 탐험 경로는 이미 메모리 상태와 변화 없는 요청 생략을 사용한다. 앞선 작업의 저장 크기 축소·인라인 조건·복원기 개선도 유지했다. 추가로 행동 저장을 미루면 미저장 구간과 복구 계약을 다시 설계해야 한다. 재화가 함께 움직이는 다중 키 원자 저장과 영수증 검사는 비용만으로 제거할 수 없다.

고정 원본/차분을 더 분리하면 새 참조·호환성·복원·정리·롤백 규칙이 늘어난다. 이번 검토에서 그 유지보수 부담을 정당화할 추가 실측 이득은 확보하지 못했으므로 도입하지 않았다. 단순히 저장 한도를 키우거나 저장 확인을 생략하는 변경도 하지 않았다. 이후 비용 판단에는 대표 플레이 속도·동시 이용 조건에서 실제 분당 함수 그룹별 사용량을 측정하는 편이 우선이다.

## 문서와 근거

- [Architecture_Guide.md](../../../Architecture_Guide.md): 수동 재생 캐시의 수명·일치 조건·독립 응답을 반영했다.
- [02_DB_Table_Spec.md](../../../GDD_Appendices/02_DB_Table_Spec.md): 비영속 캐시와 기존 저장/ACK 계약을 반영했다.
- [원시 근거 JSON](credit_optimization_replay_cache_native.json): 변경 소스 SHA-256, 실행 스크립트, 실제 로그, 테스트 결과와 기존 오류 대조.
- [앞선 최적화 기록](credit_optimization_followup_20260922.md): 이전 저장·코덱 최적화의 별도 측정과 한계.

