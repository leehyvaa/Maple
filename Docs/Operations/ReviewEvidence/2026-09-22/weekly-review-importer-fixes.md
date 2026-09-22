# 최근 1주 코드리뷰 — 분석 가져오기 결함 수정

검토 범위: 2026-09-15 KST 이후 구현 중 전투·탐험, 성장·은퇴·시설, LiveOps 분석 가져오기 주요 경로.
최초 HEAD: `a499cc0e5a9ac73461afc1793c8cc5c0d62d0e8b`.
중단 전 마지막 Git 확인 시 HEAD: `e732810e433c18c6e82f1c1259c1953c90019e11`.
재개 후 최종 통합 검사 전후 HEAD: `a9fa163662c89cf66ca292af39dfde6b4633a6c0`.

## 확정하여 수정한 제품 결함

### 1. 기본 ANALYTICS 반출에 식별자와 계정 저장 원문 포함

- 도입: `8586f35c`, 2026-09-22 04:37:47 KST.
- 원인: `analytics_store.Importer.subject()`는 사용자 키를 가명화하지만 `add_raw()`는 원문 문서를 그대로 SQLite에 저장했다. 사건·거래·실행·대원 참조에도 원문 식별자가 남았다.
- 영향: `ANALYTICS`로 만든 ZIP의 `data/analytics.sqlite`에도 ProfileCode, 닉네임 및 계정 domains 전체가 포함될 수 있었다. UI에서 이름을 숨기는 것으로 해결되지 않는 반출 경계 결함이다.
- 기존 계약: 통합 계획서 §11.5와 §17.1은 ANALYTICS의 원문 ProfileCode·닉네임·전체 계정 저장 제외와 타입별 허용 필드 구성을 요구한다. 원본 수집 DB와 OWNER_INSPECTION은 별도 제한 운영 자료다.
- 수정: SQLite 기록 전에 새 사건은 검증된 카탈로그 필드, 구 문서는 종류별 허용 필드로 재구성한다. 원천 표에도 전체 domains를 복사하지 않는다. 사용자 HMAC은 유지하고 관련 참조는 별도 `reference-v1` namespace의 64자 HMAC으로 변환한다. 관련 사건·원장·컬렉션 연결과 숫자 투영은 유지한다.
- 표식: metadata `identity_policy_version=HMAC_SCOPE_V1`.
- 보존: 원본 입력 객체·수집 DB·명시적 OWNER_INSPECTION 원문 상세는 수정하지 않는다.
- 검증: 합성 계정 표식을 사용해 최종 SQLite 파일 바이트와 실제 ZIP 내부 SQLite에서 원문 표식 부재를 확인한다. 6개 문서 종류, 사건 카탈로그 재검증, 사용자·실행·대원 참조 연결, 재화 합계·진단 수치, OWNER 원문 보존, 패키지 검증 및 원본 수집 DB 해시 불변을 검사한다.

이전 반출 파일은 자동으로 정화되지 않는다. 해당 파일을 일반 공유 자료로 간주하지 말고 원본 자료에서 수정된 도구로 재생성해야 한다. 이 작업은 기존 파일을 삭제·회수하지 않았다.

### 2. 종료·정산 기록보다 늦게 도착한 입장 정보 소실

- 도입: `8586f35c`, 2026-09-22 04:37:47 KST.
- 원인: 종료나 정산 기록이 먼저 `runs` 행을 만들면, 이후 입장 기록은 `ON CONFLICT DO NOTHING` 때문에 버려졌다. 패키지 입력은 수집 순서로 읽으므로 사건 발생 순서와 같다고 보장할 수 없다.
- 영향: 실제 입장 기록이 있어도 시작 시각·던전·버전·모드가 미상으로 남아 던전 필터와 성패 집계가 달라졌다.
- 수정: 입장 upsert는 누락된 입장 정보만 보완한다. 이미 관측한 종료 결과·종료 시각·정산 시각은 보존한다. 실제 입장 기록이 없으면 정보를 만들지 않는다.
- 검증: 입장·종료·정산 6개 도착 순서 모두 같은 입장·종료·정산 시각 및 던전별 집계로 복원한다. 정산 없는 종료+입장에서는 정산 시각을 생성하지 않고, 입장 없는 종료에서는 시작 시각·던전을 미상으로 유지한다.

### 3. 사건 공통 필드에서 분석 테이블로 넘어갈 때 연결 정보 소실

- 최종 연결 검사에서 추가 재현했다. 기존 `Importer._from_batch_event`가 사건 공통 필드의 `run_id`, `connection_id`, `operation_id`, `producer_seq`, `build_id`, `level_at_event`, `play_mode`를 전달하지 않고 사건별 `producer_boot_id`도 배치 값으로 덮었다.
- 영향: 원천 기록에 연결 ID가 있어도 사건·성장·활동창 테이블에서 실행·접속·작업을 연결할 수 없었다. ANALYTICS와 OWNER_INSPECTION 모두 같은 누락이 있었다.
- 수정: 기존 등록 필드만 profile 변환 후 전달한다. 성장 사실의 실행 ID도 사건 공통 필드에서 보완한다. 사건별 발생기 ID가 없을 때만 배치 값을 사용하며 기존 payload의 실행 ID 우선순위는 유지한다. 새 수집 항목이나 테이블은 추가하지 않았다.
- 검증: 같은 원본으로 두 profile을 검사한다. HMAC 기대값을 표준 라이브러리로 독립 계산하고 원천→사건→성장/활동창 연결, 원문 입력 불변, 0인 순번·레벨 보존, 부재 연결 ID의 NULL 유지를 검사한다. 보완 전 단일 테스트의 하위 검사 10개 실패(터미널 55489, exit 1), 수정 후 통과(터미널 11081, exit 0).

## 테스트 보완 — 제품 결함과 구분

`combat_outcome_presentation_regression.py`의 제한 메서드 로드에 실제 제품 메서드 `ReleasePassiveEffects`가 빠져 있었다. 2026-09-21 `46bfcdc6` 이후 `BeginOutro`가 이를 호출하여 2개 사례가 nil method로 중단됐다.

제품 전투 코드는 변경하지 않았다. 테스트 로드 목록에 기존 실제 메서드만 추가했고 기존 assertion은 유지했다. 재실행에서 11개 모두 통과했다.

경제 회귀는 원문 거래 ID를 기대하던 assertion만 독립적인 HMAC 계산에 맞췄다. 거래 잔액 항등식·전송 보존·순변화 전용 원장 검사는 유지했다. 새 가져오기 회귀를 기존 `verify_analytics.py --suite core` 실행 목록에 등록했다.

## 실행 결과

| 실행 | 결과 | 종료 코드 |
|---|---|---|
| 수정 전 신규 가져오기 회귀, 터미널 37660 | 6개 테스트 메서드 실행, 하위 검사를 포함한 실패 항목 12개 | 1 |
| 최초 통합 검사, 터미널 5037 | 37개 중 거래 ID 기대값 1개 실패; 신규 6개는 통과 | 1 |
| 중단 전 `python -B tools/msw/liveops/verify_analytics.py --suite core`, 터미널 8881 | 37/37 PASS | 0 |
| 재개 후 최종 동일 핵심 검사, 터미널 43351 | 38/38 PASS; 소스 15개 검사 전후 해시 동일 | 0 |
| `python -B tools/msw/tests/exploration/combat_outcome_presentation_regression.py`, 터미널 88310 | 11/11 PASS | 0 |
| 분담 검사 `python -B tools/msw/tests/ui/combat_effect_lifetime_regression.py` | 7/7 PASS | 0 |
| 분담 검사 `python -B tools/msw/tests/ui/passive_presentation_regression.py` | 6/6 PASS | 0 |
| `git diff --check` | 공백 오류 없음; 기존 LF/CRLF 안내만 출력 | 0 |

최종 분석 핵심 38개에는 신규 가져오기 회귀 7개가 포함된다. 전투 종료 11개·이펙트 수명 7개·패시브 표현 6개를 합쳐 관련 회귀 62개가 통과했다. 재시도·수정 전 실행을 중복 합산하지 않았다. 이 숫자는 프로젝트 전체 회귀 통과를 의미하지 않는다.

최종 실행의 정확한 명령·stdout/stderr·소스 15개 실행 전후 SHA-256·HEAD·Git 상태는 같은 폴더의 `weekly-review-importer-final-verification.json`에 보관했다. 분석 핵심 검사 exit 0, 소스 변경 없음, `git diff --check` exit 0, 검사 전후 HEAD 동일, index 변경 없음이다. 실행 증거 생성 자체와 후속 보고서 편집은 소스 해시 대상이 아니다.

전투·탐험 추가 확정 제품 결함은 0건이었다. 성장·은퇴 교관 통합·시설 포인트·고유스킬의 서버 검증, 비용 차감, 정산, 화면 복귀 연결도 정적으로 추적했으며 추가 확정 결함은 0건이다. 성장 쪽 신규 실행 테스트는 0개이므로 실행 검증으로 표시하지 않는다.

검증에는 임시 SQLite, 합성 입력, 로컬 HTTP 및 기존 호스트 하네스를 사용했다. 실제 게시 게임, Maker 엔진, 실계정 저장, 운영 HTTPS, 장기 시뮬레이션, 대용량 성능 및 프로젝트 전체 회귀는 실행하지 않았다.

## 수정 파일

- `tools/msw/liveops/analytics_store.py`: 위 제품 결함 3건.
- `tools/msw/liveops/tests/test_analytics_import_regression.py`: 실패 재현 및 회귀.
- `tools/msw/liveops/tests/test_analytics_contract.py`: 가명 거래 ID의 독립 기대값.
- `tools/msw/liveops/verify_analytics.py`: 신규 회귀 등록.
- `tools/msw/tests/exploration/combat_outcome_presentation_regression.py`: 기존 제품 메서드 로드 누락 보완.
- `tools/msw/liveops/README.md`, `Docs/Architecture_Guide.md`: 실제 가져오기 계약과 구 반출물 주의사항.

기존/동시 수정인 운영 UI·시뮬레이터·HTTP 보고서·ZIP 앱 파일 구성 수정은 이 리뷰의 성과로 산입하지 않았다. 게임 밸런스 숫자와 기존 전투·성장 제품 코드는 수정하지 않았다.

## Git과 동시 작업

본 세션 및 분담 작업은 git commit/add/reset/revert 명령을 실행하지 않았다. 다만 작업 중 외부 명령에 의해 HEAD가 바뀌었으며 `84de296b`, `ba71b1a8`, `e732810e` 등에 본 세션에서 만든 테스트 또는 importer 수정 일부까지 포함된 것이 관측됐다. 따라서 이 결과를 "전부 미커밋"이라고 보고하지 않는다. 외부 커밋이나 기존 작업을 되돌리지 않았다. 마지막 확인에서 index 변경은 없었고, 후속 수정과 외부 시뮬레이터 변경은 워킹 트리에 남아 있었다.

재개 후 HEAD는 `a9fa1636`으로 이동해 있었다. 최종 통합 검사 동안에는 HEAD와 분석 소스가 바뀌지 않았다. 사건 공통 필드 연결 보완 및 64자 참조 후속 수정 등은 최종 확인 시 워킹 트리에 남아 있었다.

## 재개 후 최종 변경 파일 SHA-256

```text
tools/msw/liveops/analytics_store.py
e770389d0cd397209b937ee46bbeed395158cbff26d9b7ae751265139c705d3f
tools/msw/liveops/tests/test_analytics_import_regression.py
3a4bf698f93e6fd859a9058b8e9f566cac31784dfc71c2b8037f32660950cb7a
```

그 외 분석 소스·카탈로그·테스트 해시는 최종 검증 JSON을 기준으로 한다. 아래 중단 전 해시는 당시 결과를 설명하는 이력이며 위 최신 값과 혼용하지 않는다.

## 중단 전 검사 후 파일 SHA-256

```text
analytics_store.py
63f38d200d647f51f9fcd167565118df02baf5da431b1111a1ed8ddd9d7539cc
tests/test_analytics_import_regression.py
6712516cb71cba3fafb6605b39ba9b8916d73964f5a4c1630a0089302cfb4ce9
tests/test_analytics_contract.py
9531c2f22c8893d0b19668dd879f76ac6f63c19119b4cafbcee25b3c29b4222d
verify_analytics.py
db6dea4f38cf2c5d1a49e80bc6d3c4d78b4f70d9e55b9e5d99b108bdf1c0a6ba
tools/msw/tests/exploration/combat_outcome_presentation_regression.py
4cd6f75fd71b2a3cf58b522107f45227a556e952061f57f744ecf082d342ddda
```
