# 주간 코드리뷰: 거래 잔액의 도착 순서 의존성 수정

## 기준과 범위

- 검토 기간: 2026-09-15 00:00 KST부터 2026-09-22 작업 시점까지의 Git 변경.
- 시작 branch: `feature/post-ui4-followup`.
- 시작 HEAD: `c782783d6884de68f7d28fa88c455de5597dda92`.
- 시작 작업 트리는 clean이었다. 이전 리뷰 수정인 `dde48d81`, `80fd28da`, `6262cb91`을 현재 구현과 구분했다.
- 커밋·스테이징·원본 운영 DB 변경은 수행하지 않는다. 검증은 합성 문서와 임시 SQLite를 사용한다.

## 확정 결함과 최소 수정

`tools/msw/liveops/analytics_store.py`의 `Importer._gross`는 같은 scope·거래·재화의 두 번째 이후 항목에서 net만 누적하고 잔액은 갱신하지 않았다. 먼저 도착한 항목에 잔액이 없으면 뒤늦게 도착한 `opening`/`closing`을 버렸고, 실제로 검산 가능한 거래가 미상으로 남았다.

재현 예: 기존 잔액 100, 유입 100, 유출 30, 종료 잔액 170인 거래에서 잔액 없는 유출 항목을 먼저 가져오면 `(opening, closing)=(None, None)`이었다. 종료 잔액이 171인 불일치 사례에서도 잔액이 없어 검산 자체가 생략되었다.

수정은 기존 UPSERT에 두 개의 `COALESCE` 할당을 추가하여 아직 비어 있는 시작/종료 잔액만 보완한다. 이미 알려진 잔액, scope·거래·재화 경계, 입출금 합계, 재전송 중복 제거, 스키마는 유지한다. 원본에 없는 잔액을 만들지 않는다.

신규 `test_analytics_economy_order_regression.py`는 실제 `import_documents` → SQLite → `calculate(..., 'economy')`를 실행한다. 같은 배치/다른 배치의 역순 도착, 양끝 잔액의 분리 관측, 실제 잔액 불일치, 두 반출 profile, 정상 순서, 미상 잔액과 재전송을 검사한다.

## 실행 증거

아래 세션 번호는 이 작업의 터미널 결과이며, 다른 리뷰의 통과 수를 재사용하지 않았다.

| 단계 | 명령 | 결과 | 세션 |
|---|---|---|---|
| 기존 관련 검사, 수정 전 | `python -B -m unittest tests.test_analytics_import_regression tests.test_analytics_collection_economy_regression test_collector` | 33개 통과, exit 0 | 84348 |
| 신규 검사, 제품 수정 전 | `python -B -m unittest -v tests.test_analytics_economy_order_regression` | 8개 중 5개 실패·3개 통과, exit 1 | 30085 |
| 같은 신규 검사, 수정 후 | 위와 동일 | 8개 통과, exit 0 | 21407 |
| 신규 검사 등록 후 통합 | `python -B tools/msw/liveops/verify_analytics.py --suite core` | 143개 통과, exit 0 | 57123 |
| 최종 코드 통합 재확인 | 위와 동일 | 143개 통과, exit 0 | 96797 |

unittest 직접 명령의 작업 디렉터리는 `tools/msw/liveops`, 통합 명령의 작업 디렉터리는 저장소 루트다. 핵심 통합 검사에는 미닫힌 loopback 소켓의 `ResourceWarning` 한 건이 출력되었으나 테스트 실패는 없었다. 이 경고를 이번 제품 결함의 증거로 세거나 관련 없는 코드를 수정하지 않았다.

`analytics_store.py`, `verify_analytics.py`, 신규 회귀 파일의 Python AST 구문 검사를 통과했다. 관련 추적 파일의 `git diff --check`도 통과했으며, 제품 diff는 SQL 할당 두 줄 추가다(세션 79765, exit 0). 위 통합 검사 재실행은 같은 검사들의 재확인이며 별개의 커버리지 수로 더하지 않는다.

## 게임 성장 경계의 병행 검토

고유 스킬 선택·전승, 은퇴→교관, 치료소 침상 선택/즉시 완료, 정산 후 성장 처리의 실제 UI·요청·서버·저장 경계를 읽기 전용으로 검토했다. 이 범위의 신규 확정 기능결함은 0건이며 제품/회귀 파일을 변경하지 않았다.

기존 회귀 실행 세션 19232는 exit 0이었다: `unique_selection_inheritance_regression.py` 8개, `retirement_auto_occupancy_regression.py` 5개, `retirement_claim_retry_regression.py` 8개, `clinic_instant_regression.py` 18개, `level_up_monster_skill_regression.py` 9개, `growth_facility_presentation_regression.py` 7개로 총 55개 통과했다. 치료소 검사 수에는 상속된 시설 부상 회귀가 포함된다. 이전 리뷰에서 수정된 틱 시간/고유 스킬 부모 화면/승급 fixture 문제를 신규 발견으로 세지 않았다.

저장소 루트에서 실행한 정확한 명령은 다음과 같다.

```text
python tools/msw/tests/lifecycle/unique_selection_inheritance_regression.py
python tools/msw/tests/lifecycle/retirement_auto_occupancy_regression.py
python tools/msw/tests/lifecycle/retirement_claim_retry_regression.py
python tools/msw/tests/lifecycle/clinic_instant_regression.py
python tools/msw/tests/lifecycle/level_up_monster_skill_regression.py
python tools/msw/tests/ui/growth_facility_presentation_regression.py
```

## 운영·저장 경계의 병행 검토

회수 복구·개별 계정 관리·작업 inbox·감사 그룹 조회·우편 ACK·Discord 문의 기록·문의 저장의 선택 경계를 읽기 전용으로 검토했다. 다음은 세션 61734의 정확한 명령이며 각각 exit 0이다.

| 명령 (저장소 루트) | 결과 |
|---|---|
| `python tools/msw/tests/storage/operator_reclaim_recovery_regression.py` | 10개 통과 |
| `python tools/msw/tests/storage/operator_player_management_regression.py` | 18개 통과 |
| `python tools/msw/tests/storage/operator_operation_inbox_regression.py` | standalone PASS |
| `python tools/msw/tests/storage/operator_audit_grouping_regression.py` | 11개 통과 |
| `python tools/msw/tests/economy/personal_mail_ack_regression.py` | 42개 통과 |
| `python tools/msw/tests/storage/support_discord_discovery_regression.py` | standalone PASS |
| `python tools/msw/tests/storage/support_inquiry_regression.py` | 24개 통과 |

합계는 unittest 105개와 standalone 검사 2개 통과다. 이들은 검토 시점의 기존 회귀이며 이후 다른 작업에서 생긴 변경 전체에 대한 검증을 뜻하지 않는다.

초기 장착 회수 권한 후보는 최종 결함에서 **제외**했다. `git show daddf741`에서 2026-09-22 04:37:09 KST의 변경이 `RequireReclaim`의 `allowEquipped` 인자·`ASSET_RECLAIM_EQUIPPED` 검사와 별도 장비 기능 플래그, `Evaluate`의 장착/잠금 거절을 명시적으로 제거한 것을 확인했다. 같은 커밋은 장착·잠금·탐험 상태를 회수 거절 사유로 사용하지 않는 정책을 설명하며, `Docs/plan/DungeonExplorers_Operator_UI_UX_Renewal_Plan_20260922.md` §6.4도 이전 거절 정책으로 되돌리지 말라고 명시한다. 카탈로그에 남은 태그만으로 제한을 복원할 근거가 없으므로 제품 수정이나 거절을 기대하는 신규 회귀를 만들지 않았다. 최종 운영·저장 확정 결함은 0건이다.

## 독립 재검토 및 Git 확인

별도 읽기 전용 검토에서 `_gross`의 두 줄과 신규 회귀의 실제 import/SQL 경계를 확인했으며 추가 명백 결함은 0건이었다. 기존 알려진 잔액 보존과 `_project` 이전의 동일 사건 재전송 제거도 확인했다.

세션 78040에서 전체 `git diff --check`는 exit 0, `git diff --cached --quiet`도 exit 0이었다. HEAD는 시작과 같은 `c782783d6884de68f7d28fa88c455de5597dda92`였다. 줄바꿈 정규화 안내는 있었지만 diff 검사 실패는 없었다. 동시 작업으로 바뀐 운영 UI/명령·요청 연결 및 밸런스 도구 파일은 이번 수정으로 세거나 되돌리지 않았다.

## 문서 및 호환성

`tools/msw/liveops/README.md`와 `Docs/Architecture_Guide.md`에 늦은 잔액의 보완 경계를 반영했다. 신규 검사는 `verify_analytics.py` 핵심 검사에 등록했다.

이미 생성된 분석 SQLite는 자동 변경하지 않는다. 해당 파일에 잔액이 누락되어 있다면 원본 자료를 다시 가져오거나 새 패키지를 만들어야 복구된다. 게임 재화와 실제 계정 저장을 수정한 것은 아니다.

## 확인 한계

이 기록은 로컬 코드·합성 데이터 회귀 검증이다. MSW Maker 실행, 게시 월드, 실제 운영 HTTPS/인증 설정, 운영 계정 또는 대용량 성능을 검증했다는 뜻은 아니다. 작업 도중 별도로 변경된 밸런스 도구 파일은 이번 수정에 포함하거나 되돌리지 않는다.
