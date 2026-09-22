# 주간 코드 리뷰 — 분석 전송 큐·상점 응답 소유권

## 범위와 저장소 보존

- 기준: 2026-09-15 08:34 KST 이후 최근 1주 커밋 및 현재 작업본.
- 시작 HEAD: `a9fa163662c89cf66ca292af39dfde6b4633a6c0`, 브랜치 `feature/post-ui4-followup`.
- 주간 커밋 목록과 변경 경로를 확인하고, 분석 이벤트 생산자→수집기, 시장 가격/방출 outbox/재화·대원 경계, 일반 게임 UI의 창고·스킬 장착·상점 요청 경로를 집중 검토했다. 전체 저장소의 무결함이나 모든 주간 기능의 실전 검증을 주장하지 않는다.
- 시작 시 기존 미커밋 변경이 다수 존재했다. 제품 수정은 시작 시 clean이던 아래 두 파일에만 적용했다. 공용 하네스·CSV·기존 우편/운영자/분석기 구현 변경을 덮어쓰지 않았다. 기존 변경이 있던 문서·테스트 등록 파일에는 이번 항목만 추가했다.
- Git commit/stage/reset/stash를 실행하지 않았다. 최종 확인에서 HEAD는 시작 값과 같고 `git diff --cached --name-only` 출력은 비어 있었다.

## 확정 수정 1 — 분할 분석 배치의 ID 충돌

`RootDesk/MyDesk/LiveOps/Application/LiveOpsAnalyticsLogic.mlua`

기존 Flush는 배치 ID에 가장 최근 사건의 순번을 사용했다. 새 사건 없이 129건을 128+1건으로 나누면 서로 다른 본문에 같은 배치 ID가 붙었다. 실제 `collector.Archive`는 첫 128건을 저장한 후 두 번째 전송을 `Identity collision`으로 거부했다.

사건 순번과 별개인 배치 순번을 추가했다. ACK 전에는 배치 ID·본문·포함 사건 ID를 고정해 재시도하고, ACK 후 다음 묶음에는 새 ID를 발급한다. 재시도 중 새 사건이 들어와도 기존 본문에 섞지 않는다. TTL로 포함 사건이 만료되어 본문이 달라져야 할 때도 새 배치 ID를 사용한다.

## 확정 수정 2 — HTTP 응답 대기 중 추가된 사건 유실

같은 파일의 기존 성공 경로는 HTTP 전송 전에 만든 나머지 큐로 현재 큐를 교체했다. 전송 대기 중 실제 `RecordCommitted`를 호출하는 명시적 HTTP 포트로 사건을 추가하면, 성공 후 아직 전송하지 않은 새 사건이 1건이 아니라 0건으로 사라졌다.

전송 성공 후 최신 큐를 다시 순회하여 ACK된 사건 ID만 제거한다. 실패/예외/다른 ACK에서는 큐와 고정 재시도 문서를 보존한다. 기존 재진입 차단과 분당 8회 시도 한도를 유지한다. 만료 사건 제거 시 바이트 집계도 함께 회수하여 유령 점유가 남지 않도록 수정했다.

## 확정 수정 3 — 전체 전송 문서의 크기 제한 미적용

기존 분할은 payload 크기만 합산하고, 사건 공통 필드와 외부 JSON 봉투를 제외했다. 실제 카탈로그가 허용하는 `settlement_committed` 식별자 길이를 사용한 128건은 수집기에 `BATCH_TOO_LARGE`로 세 차례 연속 거부됐다.

최대 128건에 더해 실제 직렬화한 전체 JSON의 UTF-8 65,536바이트 경계를 적용했다. 넘는 꼬리 사건은 다음 배치에 남기며, 수집기에 이미 존재하던 단일 사건 예외는 유지한다. 수집기 검증을 완화하거나 수집·게임 저장 계약을 바꾸지 않았다.

초기 크기 재현 입력은 한도 이내여서 잘못된 분할 기대만 실패했다. 이를 제품 결함 근거로 사용하지 않았고, 허용된 최대 길이의 정산 식별자 입력으로 보정한 뒤 실제 수집기 거부를 별도로 확인했다.

## 확정 수정 4 — 상점의 이전 응답이 현재 구매·잔액을 덮음

`RootDesk/MyDesk/Season/UI/ShopUILogic.mlua`

구매 A → 닫기 → 재진입 → 구매 B → A의 늦은 응답 순서에서 이전 응답이 현재 구매의 대기 상태와 선택을 해제했다. 조회 또한 이전 방문의 응답을 반영했고, 같은 방문에서 구매 완료 후 도착한 이전 조회가 최신 잔액·상품 스냅샷을 덮을 수 있었다. 별도로 도착한 WorldShop 결제 알림도 일반 구매를 완료 처리했다.

GetShop/PurchaseShop의 요청 ID를 dispatch 전에 보관하고, 일치한 응답만 한 번 반영한다. 화면 닫기·재진입·ResetSession은 UI의 응답 소유권만 폐기하며 서버에 이미 전달된 구매를 취소하지 않는다. 일반 구매 전송 및 구매/WorldShop/무기 수령 스냅샷 적용 시 이전 조회도 무효화한다. WorldShop·ClaimStarterWeapon 알림은 일반 구매 ID로 거절하지 않으며, WorldShop 알림이 일반 구매의 pending ID·대기 상태·선택을 해제하지 않게 분리했다.

## 회귀 결과

모두 호스트 검사이며, 아래 최종 실행들은 exit 0이다.

| 명령 | 결과 |
|---|---:|
| `python -B tools/msw/tests/storage/liveops_analytics_queue_regression.py -v` | 신규 10/10 PASS |
| `python -B tools/msw/tests/ui/shop_request_ownership_regression.py` | 신규 6/6 PASS |
| `python -B tools/msw/liveops/verify_analytics.py --suite core` | 76/76 PASS |
| `python -B tools/msw/tests/storage/liveops_expansion_regression.py` | 20/20 PASS |
| `python -B tools/msw/tests/storage/liveops_durable_regression.py` | 10/10 PASS |
| `python -B tools/msw/tests/ui/ui_request_ownership_regression.py -v` | 7/7 PASS |
| `python -B tools/msw/tests/economy/market_pricing_regression.py` | 3/3 PASS（read-only worker） |
| `python -B tools/msw/tests/economy/market_outbox_credit_regression.py` | 9/9 PASS（read-only worker） |
| `python -B tools/msw/tests/ui/unique_skill_edit_parent_regression.py` | 5/5 PASS（read-only worker） |

위 표의 고유 검사 합계는 146건이다. 앞서 단독 실행한 수집기 12건은 분석기 core의 76건에 포함되므로 중복 합산하지 않는다.

상점 최초 4개 검사는 수정 전 3 FAIL → 수정 후 4 PASS였다. 동일 방문의 조회 역전 검사를 추가한 6개 버전은 보강 전 2 FAIL → 보강 후 6 PASS였다. 분석 큐의 수정 전 전체 실행은 5 FAIL/1 ERROR였고, 크기 입력 보정 후 개별 검사에서 실제 `BATCH_TOO_LARGE`를 확인했다. 수정 후 10개 모두 통과했다.

기존 UI 요청 검사에서 누락되어 있던 ReleaseCancelButton, 연출 취소 포트, 실제 진단 BeginRequest 로더를 테스트 준비부에만 보완했다. 기존 assertion·시나리오·제품 동작을 통과시키기 위해 바꾸지 않았다. 연출 재생·진단 수집 자체는 이 요청 소유권 검사의 검증 대상이 아니다.

분석기 core 실행에는 기존 테스트 소켓 정리 관련 ResourceWarning이 한 차례 출력됐으나 76건 모두 통과했다. 이를 신규 제품 결함으로 확대하지 않았다.

## 독립 검토와 문서

별도 read-only 검토자가 분석 큐의 배치 생성·재시도·만료·최신 큐 ACK 제거 및 신규 회귀를 대조했으며 추가 명백 오류는 확인하지 못했다. 시장의 주간 변경에서도 확정 수정 항목은 없었다. 7월 도입된 시장 CAS 재시도 시각 경계 후보는 주간 변경과 구분하여 이번 수정 범위에 포함하지 않았다.

새 검사는 `tools/msw/tests/test_catalog.json`과 `tools/msw/tests/README.md`에 등록했다. `Docs/Architecture_Guide.md`에는 분석 큐 전송 계약을, `Docs/GDD_Appendices/16_UI_Implementation_Spec.md`에는 상점 응답 소유권을 반영했다. 게임 디자인 본문과 상태 머신의 보상·진행 계약 변경은 없다.

## 검증 한계

실제 mLua 메서드/상점 핸들러와 실제 Python 수집기·분석기를 사용했다. Native HTTP·시계·UI·저장 포트의 장애/순서를 호스트에서 제어했다. 외부 서버, 실제 결제, 운영 계정·DB에 접근하지 않았다. MSW Maker 도구를 사용할 수 없어 Maker 빌드·인게임 조작·게시 환경 검증은 실행하지 않았다. 호스트 PASS를 그 검증으로 대체 주장하지 않는다.
