> 2026-09-11 보관: 날짜별 작업·검증 기록을 현행 지침에서 분리했다. **지시문 재실행 금지.** 아래 구현·수치·완료 여부는 작성 당시 기록이며 현재 계약은 [현행 정본](../../../Docs/Architecture_Guide.md)을 따른다. 보관 자체는 남은 문제의 해결을 뜻하지 않는다. 미결 검증은 [Private Release 매트릭스](../../../Docs/Operations/Private_Release_Verification.md), 구조·감사 미결은 [아키텍처 감사 보고서](../../../Docs/Architecture_Audit_Report.md)에서 관리한다.

# UI 리뷰 판정 및 수정 검증 — 2026-09-10

## 검토 기준

- 저장소: `C:/DungeonExplorers`, 시작 브랜치: `feature/ui`.
- 수정 시작 HEAD: `43e9c21c9f8f80db4c7f78a0283d93baf602bf8e`. 시작 시 작업 트리는 깨끗했다. 아래 검증은 이 커밋에 이번 미커밋 변경을 적용한 로컬 작업 트리 기준이다.
- 제공된 리뷰는 `ba3aa88f`를 대상으로 했으며 접근 실패·미실행 핸드오프도 함께 들어 있었다. 그 보고의 실행 주장에 의존하지 않고 현재 구현과 호출부를 확인했다.
- 탐험 에너지·온라인 출석은 이미 통합되어 있으므로 중복 구현하지 않았다. 커밋·푸시는 수행하지 않았다.
- 마지막 확인 시 공유 작업 폴더가 외부 작업에 의해 `feature/dungeon-theme-affinity`로 전환되었다. HEAD는 동일한 `43e9c21c`이며 테마 속성 관련 코드·CSV·기획서 변경이 추가되었다. 이 작업은 브랜치를 전환하지 않았으며 해당 변경을 수정/되돌리지 않았다. 후반 Maker 검증은 이 병행 변경도 있는 작업 트리에서 수행되었으므로 UI 수정만 분리한 커밋의 통합 검증으로 해석하지 않는다.

## 반영한 사항

| 항목 | 현재 구현 및 수정 |
| --- | --- |
| 정산·월정액·구매 경합 | RPC 작업, 월정액·출석 타이머, 실제 구매 콜백이 `RunAccountOperation`을 공유한다. 점유는 외부 저장 대기·롤백까지 유지한다. 자동 저장은 점유 중 또는 로그인 훅 완료 전에 실행하지 않는다. |
| 접속 종료 저장 | `Closing`으로 신규 작업 차단 → 최대 30초 작업·저장·bootstrap 배출 → 남은 dirty 도메인 재수집·최종 저장. 실패/시간 초과는 오류 로그를 남긴다. |
| 로드 준비 상태 | 내부 hydrate/복구용 LoadComplete와 외부 요청용 RequestReady를 분리했다. 로그인 훅 실패·불확실 저장 시 요청도 차단한다. |
| 출정 응답 혼선 | 매 조회의 고유 ID와 개요/대원 범위를 저장하고 일치하는 응답만 적용한다. 재방문·종료 시 이전 소유권을 비운다. |
| 각인 무응답 | 공통 요청 세션에 12초 만료와 복구 상태를 추가했다. 만료 후 조회만 재시도하고, 정상 스냅샷 적용 전 변경 입력은 막는다. 변경 명령의 자동 재전송은 없다. |
| 필터형 업적 | 전체 누적값 재투영/초기 시드는 단일·비반복·무필터 AT_LEAST 조건에 한정한다. 다른 조건의 이벤트 진행도를 보존한다. |
| 도움말 초기화 | 등록 순서가 늦어도 재바인딩을 시도하고 이미 연결한 컨텍스트는 건너뛴다. |
| FX·그리드 | 파괴된 일반 FX 기록을 프레임 목록에서 제거하고 등장 연출은 보이는 셀의 인덱스만 수집·정렬한다. |
| 거래소 누적 | DELETED SYSTEM_DAILY 중 입찰액/입찰자/판매자/개별 영수증이 없는 행만 제거한다. 사용자 매물과 낙찰·처리 증거는 유지한다. |
| 바인더 | 생성기에 단일 화면 선택 옵션을 추가하고 출정 바인더를 재생성해 Dungeon4/5를 포함했다. UI JSON 직접 변경은 없다. |
| 보안 회귀검사 | CommerceApplicationLogic 및 헤더 보조 메서드 로더를 갱신했다. RPC 고정 개수 대신 제한 규칙의 엔드포인트 집합과 실제 검사 집합을 비교하며 중복·누락을 검사한다. |

## 후속 요청으로 추가 반영한 개선

- `ClaimAll`은 개별 보상 검증과 실패 항목 롤백을 유지하며 성공분만 단일 UoW로 저장한다. 최종 저장 실패 시 성공분도 전부 롤백하고 수령 0건을 반환한다. 이미 수령한 업적은 재시도에서 중복 지급하지 않는다.
- 전체 Load 캐시는 operation 허용 목록 대신 `BuildSnapshotDomainStamp`를 비교한다. 실제 투영 대상 7개 도메인 세대와 LoadAttempt를 응답에 동봉한다. 목표 진행도만 바뀌면 유지하고 자원 등 투영 대상이 바뀌면 폐기한다. 타이머 변경의 무응답 구간은 5초 TTL로 제한한다.
- 각인·임무/업적·출정 조회/편성 저장은 공통 세션의 ID 매칭·12초 만료·조회 복구를 사용한다. 출정은 투영 범위도 검증한다. 변경 명령을 자동 재전송하지 않는다. 모든 기존 화면의 RPC를 새 파사드로 교체한 것은 아니다.
- UI 감사의 작은 버튼 및 전체 실패 건수: 실제 신규 결함으로 확정되지 않았고 작은 프로필 설정 버튼은 사용자 디자인 요구가 있다. 전역 기준 완화나 일괄 확대는 하지 않았다.
- 리플레이 덮어쓰기는 미사용 조각을 manifest와 같은 원자 트랜잭션에서 빈 문자열로 대체한다. 지연 삭제가 새 저장을 훼손하지 않는다. 최대 20개 키 쓰기 비용이 있으며 빈 키 자체는 최종 삭제 시 제거된다. 과거 조각 payload는 남기지 않는다.
- 거래소는 이미 저장된 종료 매물 중 미수령 환불/획득권·미확인 입찰이 없는 기록만 분리 보관한다. 전역 listing 증거와 판매자별 전체 operation ID 영수증을 먼저 저장한 뒤 live CAS 집합에서 제거한다. 보관 실패 시 삭제하지 않으며 CAS 충돌은 재조회한다. 새로 계산한 종료 상태는 해당 CAS 성공 다음 요청부터 정리한다. 미수령 권리는 만료시키지 않고 수령 완료 권리·기간 지난 알림만 제거한다.
- 월정액 worldProductId 공란: 의도된 판매 차단을 유지했다. 실제 결제 연결/통합 시험은 수행하지 않았다.

## 검사 결과

Python의 기존 고정 테스트 의존성 `lupa==2.6`은 무시되는 `.builder-work/ui-review-deps`에만 설치했다. 전역 환경·게임 의존성 변경은 없다.

```powershell
$env:PYTHONPATH = "$PWD/.builder-work/ui-review-deps"
python tools/msw/ui_review_regression.py
python tools/msw/optimization_regression.py
node tools/msw/architecture_contract_regression.cjs
node tools/msw/audit_self_call_resolution.cjs
node tools/msw/audit_security_hardening.cjs
git diff --check
```

- 보안 회귀: 172개 시나리오, RPC 경계 372개 통과. 실제 Server RPC/제한 규칙은 각각 124개.
- 추가 회귀: 47개 검사 통과. 정산 성공/실패 중 타이머 차단·구매 대기, 종료 배출, bootstrap 자동 저장 차단, 예외 격리, 각인 복구, 과거 출정 ID/잘못된 범위, 필터형 업적, FX 기록, 안전한 시스템 매물 정리를 포함한다.
- 최적화 회귀: 18개 통과. 대표 아카이브 289,970 → 229,007바이트는 테스트 데이터의 측정값이다.
- 구조 계약·self-call·보안 정적 감사와 diff 공백 검사 통과. 구조 검사는 531개 스크립트 기준.
- Lua 검사는 원본 mLua 메서드 본문에 저장소·타이머·엔진 대역을 연결한다. 실제 유료 결제나 운영 서버 경합을 재현했다는 의미는 아니다.

## Maker에서 관찰한 사실

- refresh 후 build: 오류 0, 경고 15. 전체 경고가 해소되었다고 주장하지 않는다.
- play에서 초기 프로필 로드 및 OPEN_PRODUCT_HOME 전환 완료 확인.
- 실제 계정의 읽기 전용 작업에서 `ready=true held=true nested=ACCOUNT_BUSY autosave=false`, 이후 `ok=true released=true` 확인. 실제 보상 지급이나 구매는 수행하지 않았다.
- Navigate(OPEN_DUNGEON_EXPEDITION) 완료 후 `layer=MODAL screen=DUNGEON_EXPEDITION phase=IDLE overview=true pending=` 확인.
- 같은 화면에서 실제 버튼 핸들러가 연결한 SelectDungeon(1) → ConfirmCurrentStep 경로를 실행했다. 응답 후 `step=MEMBERS phase=IDLE overview=false inventory=true pending=`를 확인했다. 편성 저장·탐험 출발은 실행하지 않았다. 문맥 도움말의 연결 엔트리는 2개였다.
- Navigate(OPEN_MAGIC_ENGRAVING) 전환 완료 확인 후, 실제 화면 세션에 전송하지 않은 읽기 요청을 기록하고 만료 시간을 짧게 설정했다. `ENGRAVING_REQUEST_TIMEOUT recovery=snapshot` → 실제 GetEngravingData 성공 → `recovering=false pending= canRequest=true`를 로그로 확인했다. 사용자 재화·각인 변경은 수행하지 않았다.
- 각 execute_script 뒤 normal 로그를 확인했다. 관찰한 런타임 오류는 0개다. timeout 경고는 의도적으로 주입한 시나리오의 결과다.
- 접속 종료 경합·구매와 정산 실패 경합은 Lua 하네스 검증이며 실제 플랫폼 강제 종료/실결제 통합 검증은 아니다.
- 검증 도중 공유 Maker에서 다른 테마 검증 실행도 확인되어 최종 세션을 임의로 중단하지 않았다. 앞선 세션들은 END_PLAY 로그를 확인했으며 종료 시점의 사용권을 단독 소유한 것으로 가정하지 않는다.

## 문서 동기화

`Architecture_Guide.md`, `StateMachine_Matrix.md`, 카탈로그 `DATA_EDIT_HERE.md`에 계정 경계·복구·조건 재계산 규칙을 반영했다. `Monthly_Pass_Rework_20260910.md`에는 과거 기록을 지우지 않고 현재 통합 상태와 본 검증 기록을 추가했다. 게임 보상량·일일 초기화 시각·수령 정책은 변경하지 않았다.

## 후속 개선 검증

- 작업 중 다른 작업에서 HEAD가 `a9e378c1`로 갱신되었다. 후속 검증은 `feature/dungeon-theme-affinity`의 이 HEAD와 UI 리뷰 미커밋 변경이 있는 공유 작업 트리 기준이다. 이 작업에서는 브랜치 전환·커밋·푸시를 하지 않았다.
- 원본 메서드 Lua 회귀: 보안 172개 시나리오/372개 RPC 경계, UI 리뷰 72개 검사, 최적화 18개 통과. 단일 일괄 저장·부분 실패·최종 저장 실패·재시도, 변경 도메인 stamp, 거래소 보관 실패/CAS 충돌/미수령 권리 보존을 포함한다. 리플레이 덮어쓰기 검사는 이전 조각 payload가 빈 값으로 교체되는지도 검증한다.
- Maker refresh/build 오류 0, 경고 15. Play 후 Navigate(OPEN_OBJECTIVES) 전환 완료 및 일일 임무 7행 로드 확인. 보내지 않은 조회 ID를 세션에 넣어 만료시킨 후 실제 GetObjectives 복구 응답과 `pending= recovering=false canRequest=true`를 확인했다. 실제 보상을 지급하지 않았다.
- Navigate(OPEN_DUNGEON_EXPEDITION) 완료 후 조회 만료를 주입하고 새 GetDispatchData 응답 및 `phase=IDLE pending= recovering=false`를 확인했다. 각 execute_script 뒤 normal 로그를 확인했고 마지막에 stop했다.
- 공유 콘솔에는 앞선 다른 검증 세션의 CombatFormulaData 오류 등이 남아 있으므로 전체 누적 오류 수를 이번 실행 오류 수로 해석하지 않는다. 실제 배포 서버 저장 제한·실결제·강제 접속 종료 통합 시험은 미실시다.

## UI 브랜치 커밋 전 검증

사용자 요청으로 feature/ui의 43e9c21c에서 별도 작업 트리를 만들고 리뷰 수정 패치만 적용했다. 테마 브랜치의 후속 커밋은 포함하지 않았다. 이 상태에서 보안 172개 시나리오와 372개 RPC 경계, UI 리뷰 72개 검사, 최적화 18개, 구조 계약 및 staged diff 공백 검사를 다시 통과했다. Maker 검증은 위에 기록한 공유 작업 트리에서 수행한 결과이며, 이 별도 작업 트리에서 Maker를 실행하지는 않았다.
