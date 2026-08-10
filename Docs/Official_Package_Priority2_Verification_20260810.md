# Official Package Priority 2 최종 검증 기록

검증일: 2026-08-10

## 결론

`Official_Package_Priority2_Adoption_Plan.md`의 2순위 7개 패키지 도입 범위를 구현했고,
전용 정적 감사와 Maker 빌드·런타임 검증을 통과했다.

## 구현 중 런타임에서 발견해 수정한 문제

1. Priority-2 카탈로그 Logic이 클라이언트에서도 서버 전용 UserDataSet을 읽던 문제
   - `ParseBoolean`, `EnsureLoaded`, `OnBeginPlay`를 `ServerOnly`로 고정했다.
   - 재실행 후 `InvalidExecSpace`와 `CATALOGS_INVALID`가 사라졌다.
2. MSW가 빈 Lua 테이블의 JSON object/array 종류를 추론하지 못하는 문제
   - 퀘스트·업적·일반 우편·팩트 outbox 기본 페이로드를 명시적 JSON으로 변경했다.
   - 영속 컬렉션은 `schemaVersion` sentinel을 가진 map으로 정규화했다.
   - 빈 조회 목록은 `EncodeListPayload`에서 명시적으로 `[]`를 반환한다.
   - 구형 배열 형태의 시험 데이터도 로드 시 map으로 정규화한다.
3. 위 두 회귀를 `audit_priority2_adoption.cjs`의 fail-closed 규칙으로 추가했다.

## 정적 검증

- `node tools/msw/audit_priority2_adoption.cjs`: PASS
  - 공식 패키지 7개 SHA-256 검증
  - 신규/변경 UI 7개 구조 검증
  - persistence domain 12개
  - Server Request 91개와 rate-limit 91개 exact 일치
  - 실패 0
- `node tools/msw/audit_priority1_adoption.cjs`: PASS
  - 1순위 패키지 5개 및 8,470개 행위 사례 유지
  - 실패 0
- `git diff --check`: PASS

## Maker 빌드

- Workspace Refresh 후 Build Console
- Error 0
- Warning 0

## Maker 런타임

서버 초기화:

- `DE-P2 CATALOGS_READY sets=7`
- `DE-PERSIST DOMAIN_REGISTRY_OK domains=12`
- `DE-PH3 PLAYER_COMPONENTS_READY ... domains=12`
- `DE-PH3 ATOMIC_SAVE_OK reason=FACT_OUTBOX_APPEND keys=1`
- `DE-PH3 ATOMIC_SAVE_OK reason=FACT_OUTBOX_DRAIN keys=3`
- `DE-P2 FACTS_DRAINED count=2`
- `DE-PH3 LOAD_OK keys=12`
- 런타임 Error/Exception/InvalidExecSpace/NotSupported 0

정식 `_UIScreenStateLogic:Navigate` 경로:

| Action | 화면 소유권 | 서버 응답 | 결과 |
|---|---|---|---|
| `OPEN_LIVEOPS` | `MODAL/LIVEOPS` | `GetLiveOps OK` | PASS |
| `OPEN_OBJECTIVES` | `MODAL/OBJECTIVES` | `GetObjectives OK` | PASS |
| `OPEN_DIALOG` | `MODAL/DIALOG` | `StartDialog OK` | PASS |
| `OPEN_MAILBOX` | `MODAL/MAILBOX` | `GetGeneralMail OK` | PASS |
| `OPEN_OPERATIONS_ADMIN` | `MODAL/OPERATIONS_ADMIN` | 로컬 운영 셸 | PASS |
| `OPEN_OPERATOR_COMMAND` | `MODAL/OPERATOR_COMMAND` | `GetOperatorCommands OK` | PASS |

렌더 상태 로그:

- LiveOps visible rows: 0 (종료 상태 이벤트만 존재하며 빈 배열 응답 정상)
- Objectives: 전체 5, QUEST 탭 표시 3
- Dialog: `INTRO_1`, 화자 `길드 안내원`, 본문 길이 44
- General mail: 1
- Operator commands: 6
- 영속 상태: quest 1, achievement 1, mail 1, pending facts 0, fact receipts 2

Published Play의 운영 명령 권한은 운영자 roster가 연결되기 전까지 의도적으로 fail-closed다.
