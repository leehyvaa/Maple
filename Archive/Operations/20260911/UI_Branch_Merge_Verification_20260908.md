> 2026-09-11 보관: 날짜별 작업·검증 기록을 현행 지침에서 분리했다. **지시문 재실행 금지.** 아래 구현·수치·완료 여부는 작성 당시 기록이며 현재 계약은 [현행 정본](../../../Docs/GameDesignDocument.md)을 따른다. 보관 자체는 남은 문제의 해결을 뜻하지 않는다. 미결 검증은 [Private Release 매트릭스](../../../Docs/Operations/Private_Release_Verification.md), 구조·감사 미결은 [아키텍처 감사 보고서](../../../Docs/Architecture_Audit_Report.md)에서 관리한다.

# UI 브랜치 통합 코드 리뷰 및 검증 — 2026-09-08

## 결과와 병합 이력

최근 UI 구조 개선을 검토하고 발견한 결함을 수정한 뒤, 두 파생 브랜치를 로컬 `feature/ui`에 병합했다. 원격 push는 하지 않았다.

| 단계 | 커밋 | 내용 |
|---|---|---|
| 기존 UI 작업 보존 및 소유권 수정 | `8e15d1d8` | 병합 전 미커밋 UI·구조 개선 작업 보존, 자원 작업 사본 적용 |
| 최적화 브랜치 병합 | `3091bf69` | `feature/optimization-audit`의 `ced05126720b9e4bf6d01b1f9dba72ee2d94ac1f` 포함 |
| 보안 브랜치 병합 | `8f963729` | `feature/security-hardening`의 `902b2a6f8b2931918f712b920c18ad700aa60733` 포함, 충돌 해결 및 추가 결함 수정 |
| 최종 검증 보완 | 이 문서를 포함한 후속 커밋 | 요청 코덱 분리, 체크섬 계산 개선, 실제 Maker 검증 증거 |

두 파생 브랜치의 공통 기준은 `df9bdf0c734f471cd15c1cb0f9460e24f399fb2d`다. 원본 브랜치와 별도 worktree는 유지했다. 작업 전 140개 변경·미추적 파일, staged/unstaged patch, 원래 index blob과 SHA-256은 `C:/Users/k05n1/AppData/Local/Temp/dungeon-review-merge-1788827480384`에 보관했다.

작업과 무관하게 이미 staged 상태였던 `Docs/Operations/ChatGPT_Oracle_Routing.md`는 커밋 대상에서 제외하고 원래 내용과 staging을 복원했다. `Archive/`와 `.ai-bridge/`는 수정하지 않았다.

## 리뷰에서 수정한 문제

### 자원 변경 실패가 읽기 캐시를 오염시키는 문제

`PlayerResourceComponent`의 변경 메서드들이 `GetData()`의 공유 table을 지원 로직에 넘겼다. 지원 로직이 수정 후 실패하거나 예외를 던지면, 영속 JSON은 그대로인데 이후 읽기는 변경된 캐시를 볼 수 있었다.

기존 20개 변경 경로와 보안 브랜치에서 추가한 입찰·확인 4개 경로를 `CreateWorkingCopy()`로 전환했다. 성공 payload만 소유자의 `RestorePayload()` 경계를 통해 반영한다. 실제 컴포넌트와 캐시 메서드 본문을 사용해 거부·예외·성공 및 이전 읽기 참조의 격리를 검증했다.

### 중복 지급 방지 기록이 최신 작업부터 사라지는 문제

`PlayerResourceSupportLogic.SupportIndexAppliedOperation`과 `SupportNormalizeAppliedLedger`가 오래된 기록을 남기고 신규 기록을 제거할 수 있었다. 보존 한도에 도달하면 방금 처리한 작업의 재시도 방어가 사라지는 문제다.

일반 기록은 오래된 순서로 제거하고, 신뢰된 구매 권리·미확인 시장 입찰·명시적 보호 기록은 유지한다. 중복 순서, 누락된 순서, 보조 차감·환불 기록도 함께 정리한다. 신규 기록 유지, 반복 정규화의 안정성, legacy 순서 복구를 회귀 시험에 추가했다. Maker에서도 한도 64 경계의 최신 기록 유지와 재정규화 안정성을 확인했다.

### 보안 병합이 상위 로직에 Bridge 의존을 추가하는 문제

Endgame Application이 JSON 검증 때문에 Bridge 지원 로직을 참조했다. 길이·깊이·노드 수 검증을 `RequestPayloadCodecLogic`에 모으고 Application과 Bridge가 같은 하위 코덱을 사용하게 했다. Bridge의 기존 메서드는 호환 위임을 유지한다.

`CoreSchemaLogic`은 일반 값·정수·배열 검증을 담당한다. 통합 중 270줄로 커졌던 클래스는 211줄로 분리해 새 크기 초과도 해소했다. 코덱은 CODEC 역할로 등록했으며 계층 허용 규칙은 완화하지 않았다.

로그아웃의 요청 대기열·제한 상태 정리는 플레이어의 `GameRequestBridgeComponent.ReleaseRequestState()`를 통해 수행하고, 기존 저장 전에 호출하도록 했다. 이미 실행 중인 작업을 취소했다고 잘못 처리하지 않는다.

### 대용량 아카이브 체크섬의 연산 비용

새 분할 저장 경로가 매 바이트마다 공용 해시를 계산해 Maker 시험에서 긴 지연이 확인됐다. 아카이브 전용 `ComputeArchiveChecksum()`이 기존 `HashV1(7919, bytes)`를 세 바이트씩 접어 계산하게 했다. 중간값은 2^53 미만이며 체크섬 값·manifest·분할 키·구버전 읽기 형식은 같다. 전투 난수와 공용 해시는 수정하지 않았다.

- 동일 4,200바이트의 Maker 비교: 기존 6.531초 → 세 바이트 계산 3.434초, 체크섬 동일.
- 동일 구조의 42,639바이트/2개 조각 시험: 수정 전 저장 약 76초·재조회 약 70초 → 수정 후 저장 44.349초·재조회 38.039초.
- 이는 해당 Maker 세션의 경과 시간이다. 여전히 비용이 큰 경로이며 실제 서비스의 지연이나 FPS 개선율로 해석하지 않는다.

### 병합 충돌과 검증 도구

충돌한 5개 파일은 양쪽 계약을 함께 보존했다. 시장의 영속 입찰 의도·용량 방어·outbox 복구는 보안 구현을 유지하고, UI의 항상 원자적인 Unit of Work에 맞춰 오래된 `saveAll` 선택지만 제거했다. 불확실한 활성화 뒤 예전 rollback을 되살리지 않았다.

`audit_release.cjs`에는 구조 계약 검사와 보안 검사를 모두 연결했다. 보안 시험 대역에는 새 소유권 복원 포트를 반영했다. LiveOps 이벤트의 역할 계약을 명시하고 새 이벤트와 요청 코덱의 `.codeblock`은 Maker Refresh로 생성했다. Storage 초기화의 `UpdateAndWait` 반환값 개수도 네이티브 선언에 맞췄다.

## 검증 결과

| 검사 | 결과 |
|---|---|
| 최종 Maker 빌드 | 748개 진단 중 **Error 0, Warning 15**. 경고 수는 기존 기준과 동일 |
| 보안 회귀 | **172개 시나리오 + 381개 RPC 경계 검사 PASS**, 실제 mLua 메서드 본문 537개. 네이티브·저장소는 명시적 시험 대역 |
| 최적화 회귀 | **18개 PASS**, Lua 5.3에서 실제 mLua 본문 사용. UTF-8·false·legacy checksum·경합·저장 실패·캐시 격리 포함 |
| 구조 계약 | **527개 스크립트, 13개 payload 소유자, 30개 화면, 70개 support 계약 PASS** |
| 보안 정적 검사 | **127개 Server RPC / 127개 제한 정책 행 PASS** |
| 전투 | Maker에서 **6개 시나리오 × 2회**, 모든 중첩 cue 비교 일치, **28개 계약 true**, 누락 cue 0 |
| Git | 충돌 항목 없음, diff whitespace 검사 통과. 두 원본 head가 UI의 조상인지 확인 |

전투 실행은 09:53:39–09:59:13 KST에 완료됐다. 기존 UI 구조 개선 시점의 6개 fingerprint와 모두 같으며, 통합 코드 의존성의 pin은 `752cddc6006d309bdec768a4484a8df2a96f24cddff397f1e2999d4af50962cf`다. 후속 아카이브 계산 및 요청 코덱은 이 62개 전투 의존 스크립트 밖에 있으며, 후속 수정 후에도 gate가 같은 pin으로 통과했다.

Maker의 긍정 증거:

- 실제 플레이어의 13개 데이터 소유자: 동일 JSON 복원 시 캐시 폐기, 작업 사본 격리, 반영·복원 확인. fixture의 저장 호출 0.
- 요청 세션 8개 조건 PASS. 로그인 callback 6개 순서·교체 확인 후 실제 registry 복원.
- 마법각인: Navigate 완료, `MODAL/MAGIC_ENGRAVING`, snapshot 존재, 서버 응답 OK.
- 거래소: Navigate 완료, `MODAL/TRANSFER_MARKET`, 조회 응답 OK.
- 정비: Navigate 완료 후 실제 버튼 핸들러와 같은 `SelectTab("EQUIPMENT")` 호출. slots=5, visible=5, bindings=5, callback=true. 홈 복귀 후 binding·callback·timer 정리 true.
- 아카이브: 캐시 제거 후 200개 cue·한글·false 복원, 읽기 사본 격리, 삭제 후 없음 확인. Maker 메모리 저장 대역을 사용하며 네이티브 JSON encoder/decoder는 실제 호출.
- 최종 요청 코덱: 정상 JSON 및 false 보존, Bridge 위임, 깊이 초과와 순환 table 거부 확인.

초기 탐색 세션에는 검증 코드가 빈 table을 포함한 fixture 결과 전체를 JSONEncode하여 `LuaTableToJsonType.UnknownType` 오류를 낸 1건이 있었다. 게임 수정의 성공으로 숨기지 않았다. 이후 scalar 로그로 고쳐 검증했고, 최종 구조·UI·전투 세션(종료 포함 589로그), 아카이브 확인 세션, 최종 코덱 세션(종료 포함 379로그)에서는 Error 0이었다. 완료되지 않은 초기 전투 실행은 통과 증거에서 제외했다.

## 전체 릴리스 게이트와 검증 한계

`node tools/msw/audit_release.cjs`는 **372개 실패 항목으로 FAIL**이다. 이전 UI 구조 개선 기록의 376개 대비 직접 RPC 인증 등록 3건, 이전 wrapper 1건, 메서드 크기 1건이 줄었고 SCC 항목 수는 1개 늘었다. 기존 59개 클래스의 큰 순환 묶음이 36개와 14개 묶음으로 분리된 결과다. 단순히 SCC 개수 증가를 새 순환 도입으로 판정하지 않았다.

잔여 항목에는 역할 간 의존, 순환 참조, 클래스·메서드 크기, 문자열·로컬라이제이션, UI 예산 및 하위 UI/콘텐츠 감사가 포함된다. 이번 통합에서 발견한 Application→Bridge 참조와 CoreSchema 크기 초과는 수정했지만, 프로젝트 전체의 구조적 부채가 해결됐거나 출시 준비가 끝났다고 판정하지 않는다. gate 기준·기대값을 낮추어 통과시키지 않았다.

Published 다중 인스턴스의 LiveOps 방송·복구, 실제 DataStorage 원자 분할 저장과 서버 재시작, 외부 결제·우편 지급은 이 Maker 검증으로 증명하지 않았다. 초기 우편함 조회는 현재 설정의 `FEATURE_DISABLED`였으며 우편 데이터 조회 성공으로 세지 않는다. 대용량 리플레이의 실제 서비스 성능 검증도 남아 있다.

## 증거와 문서

- `tools/msw/fixtures/ui_merge_build_20260908.json`
- `tools/msw/fixtures/ui_merge_audit_20260908.json` — 전체 잔여 실패 목록과 집계
- `tools/msw/fixtures/ui_merge_runtime_20260908.log`
- `tools/msw/fixtures/ui_merge_archive_runtime_20260908.log`
- `tools/msw/fixtures/ui_merge_codec_runtime_20260908.log`
- `tools/msw/fixtures/ui_merge_initial_runtime_20260908.log` — 초기 검증 오류 포함
- `tools/msw/fixtures/combat_determinism_runtime.log` 및 `combat_expected_fingerprints.json`

`Docs/Architecture_Guide.md`, `Docs/GDD_Appendices/18_Technical_Design_Document.md`를 현재 소유권·코덱·체크섬 구현과 맞췄다. 병합 과정에서는 StateMachine Matrix와 양쪽 브랜치의 기존 GDD·기술 문서 변경을 함께 보존했다. 최적화·보안 검증 문서와 기존 구조 개선 검증 기록에는 이 통합 결과 링크를 추가했다. 게임 기획 의도 자체는 바꾸지 않았다.
