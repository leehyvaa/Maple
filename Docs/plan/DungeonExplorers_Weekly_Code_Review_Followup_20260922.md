# DungeonExplorers 추가 주간 코드리뷰 및 상세 수정 계획

- 작성일: 2026-09-22 (KST)
- 상태: **리뷰·재현 완료 / 제품 수정 미적용**
- 검토 저장소: `C:\DungeonExplorers`, `feature/ui4`
- 기준 HEAD: `81da504c7e499596b5e5660f2467eaa3243ead9f`
- Git 범위: `2026-09-15T00:00:00+09:00` 이후 기준 HEAD에 포함되는 114개 커밋. 병합 포함.
- 범위 해석: 최근 1주 변경 목록에서 위험도가 높은 실행 경로를 선정한 추가 검토다. 114개 커밋의 모든 파일·플레이 상황에 대해 무결함을 보증하는 전수 검증은 아니다.
- 이전 지적 3건은 제외했다. 몬스터 시간 이벤트 스케줄링, 전승 방벽 방지 피해 회계, 분석기 대원 배열 ID 조회 오류는 이번 수정 목록에 포함하지 않는다.

## 1. 결론

| ID | 우선순위 | 새로 확인한 결함 | 직접적인 영향 |
|---|---|---|---|
| AR-01 | P1 | 자기 보상 금지 검사가 대상 계정 확정 전에 실행됨 | 자기 보상을 금지해도 허가된 운영자의 일반 우편 명령으로 자기 계정 보상우편이 큐에 등록되고 우편 생성 단계까지 진행된다. |
| AR-02 | P1 | 발송 ID 중복을 새 작업 ID의 성공으로 오인 | 기존 우편만 큐에 남는데 새 보상 작업이 `QUEUE_CONFIRMED`로 반환·감사 기록된다. 실제 전달할 보상과 작업 기록이 어긋난다. |
| AR-03 | P2 | 대원 상세의 실제 화면 ID와 고유스킬 교체 허용 조건이 불일치 | 정상적으로 해금했고 활동 중이 아닌 대원도 상세 화면에서 고유스킬 변경 버튼이 비활성화된다. |

P1은 해당 운영 기능을 사용하기 전에 먼저 수정할 업무 권한·감사 정합성 문제, P2는 실제 사용자 동선의 기능 차단 문제로 분류했다. 일반 사용자가 운영 권한을 획득한다거나 재화를 중복 지급받는 문제가 재현됐다는 뜻은 아니다.

**권장 순서: AR-01 → AR-02 → AR-03.** 앞의 두 건은 같은 보상우편 상위 함수에 걸려 있으므로 동일 작업자가 순서대로 처리하되, 재현과 회귀 기준은 분리한다.

## 2. 증거와 검증 한계

### 2.1 이번에 생성한 저장소 증거

다음 파일은 이번 리뷰를 위해 새로 생성했다. 제품 소스나 기존 공용 테스트 파일을 수정한 것이 아니다.

```text
Docs/Operations/ReviewEvidence/2026-09-22/weekly-review-followup01/prime/
  review_snapshot.json
  probe_additional_findings.py
  additional_findings_probe.json
  final_source_recheck.json
```

`probe_additional_findings.py`는 현재 결함을 재현하는 **읽기 전용 리뷰용 실행기**다. 미래의 수정 완료 테스트가 아니다. 수정 후 이 실행기의 결함 기대값을 바꿔 과거 증거를 덮어쓰지 말고, 별도 회귀 테스트를 작성한다.

실행 명령:

```powershell
cd C:\DungeonExplorers
$env:PYTHONDONTWRITEBYTECODE='1'
python -B Docs/Operations/ReviewEvidence/2026-09-22/weekly-review-followup01/prime/probe_additional_findings.py
```

재현 실행은 2026-09-22 03:23:41–03:23:43 KST, 종료 코드 0이었다. 실행 전후 HEAD가 같았고, 관련 소스·CSV·하네스 9개 파일의 SHA-256이 일치했다. 결과 표식은 `CURRENT_DEFECTS_REPRODUCED`이며, **수정 완료를 의미하지 않는다.**

### 2.2 실제 실행한 코드와 대체한 경계

보상우편은 실제 `QueueFromCommand → SnapshotTemplate → QueueFrozen → StorePayload → OperatorOperationStorageLogic.WriteNew → PersonalMailQueueStorageLogic.QueueFrozen`을 연결했다. 큐가 가리키는 payload를 실제 `StageFrozen`과 실제 `OperatorOperationReceiptLogic.Build`로 해석하는 단계도 실행했다. 하위 큐의 `ALREADY_QUEUED` 성공만 임의 반환하도록 대체한 재현이 아니다.

MSW 저장 API, 서버 권한/운영자 신원 공급, 감사 저장, 온라인 엔티티 조회는 명시적인 메모리 테스트 포트다. 감사 이벤트는 메모리에서 관찰했으며 실제 운영자 DB에 기록하지 않았다. 우편 테스트의 10/20 골드 payload와 계정 ID는 비교를 위한 합성 입력이다. 게임의 실제 보상표·밸런스 수치나 실제 유저 기록으로 해석하면 안 된다. 우편 수령에 따른 실제 지갑 증가까지 실행한 것도 아니다.

고유스킬은 실제 `UniqueSkillEvolutionData.csv`로 카탈로그를 로드하고 실제 `ValidateSelection`, `HasActiveJob`, `CanChange`를 실행했다. 버튼의 실제 경로와 화면 ID는 제품 코드 및 UI 빌더를 대조했다. 이번에 Maker에서 직접 버튼을 클릭한 것은 아니다.

### 2.3 기존 지정 회귀

| 실행 주체 | 기존 테스트 파일/케이스 | 통과 수 |
|---|---|---:|
| 주 검토 | `tools/msw/tests/storage/liveops_durable_regression.py` | 10 |
| 주 검토 | `tools/msw/tests/storage/support_case_transport_regression.py` | 8 |
| 주 검토 | `tools/msw/tests/ui/transition_presentation_regression.py` | 7 |
| 분담 검토 | `tools/msw/tests/unique_selection_inheritance_regression.py` | 8 |
| 분담 검토 | `tools/msw/tests/lifecycle/retirement_auto_occupancy_regression.py` | 5 |
| 분담 검토 | `tools/msw/tests/lifecycle/retirement_claim_retry_regression.py` | 8 |
| 분담 검토 | `tools/msw/tests/lifecycle/facility_upgrade_retry_regression.py` | 8 |
| 분담 검토 | `PersonalMailAckRegression.test_queue_disabled_template_preserves_existing_idempotent_retries` | 1 |
| 합계 | 지정한 기존 테스트만의 합계 | **55** |

주 검토 25개는 터미널 26627의 실제 결과를 회수했고, 나머지 30개는 분담 검토의 완료 보고를 수령했다. 위 합계와 별도로 리뷰용 재현 실행기에 5개 통제 사례가 있다. 5개를 기존 회귀 55개에 섞어 ‘수정 후 60개 통과’라고 보고하지 않는다.

전체 회귀, 장기 성장 시뮬레이션, Maker 통합 플레이, 게시 환경의 실제 DB·우편 발송은 실행하지 않았다. 기존 회귀 통과는 아래 결함의 부재를 증명하지 않는다.

최종 소스 대조 시각은 2026-09-22 03:29:25 KST다. HEAD는 기준과 동일했고 재현에 사용한 9개 파일은 해시가 같았으며, 해당 파일의 HEAD 대비 작업 트리 차이도 없었다. 다른 작업의 미커밋 변경은 별도로 남아 있으므로 저장소 전체가 clean이라는 뜻은 아니다.

## 3. AR-01 — 자기 보상 금지 플래그를 일반 명령에서 우회

### 3.1 도입과 발생 조건

도입 커밋은 `e7ede5f46b87b633ad4825e82df913425173ea77`(2026-09-22 02:56:39 KST), 운영자 플레이어 관리·감사 원장·보상 우편 구현이다.

발생 조건은 운영 명령 실행 권한과 `GENERAL_MAIL_WRITE`가 있고, 우편/운영자 보상 기능은 켠 상태에서 `OPERATOR_SELF_COMPENSATION_ENABLED=false`로 자기 보상만 금지한 경우다. 모든 기능을 기본값으로 꺼둔 상태에서 누구나 보낼 수 있다는 주장은 아니다.

### 3.2 정확한 원인과 호출 경로

게임 경로는 `RootDesk/MyDesk/` 기준이다.

| 근거 | 확인 내용 |
|---|---|
| `Data/Catalogs/OperationalFlagData.csv:10,15` | 운영자 보상 플래그와 자기 보상 플래그가 분리돼 있으며 자기 보상 기본값은 false다. |
| `Data/Catalogs/CommandDefinitionData.csv:9` | `mailuser`는 `GENERAL_MAIL_WRITE` 권한이 필요한 실제 등록 명령이다. |
| `Operator/Application/OperatorCommandLogic.mlua:135,272–296` | 명령 권한·감사 경계를 거쳐 보상우편 애플리케이션을 호출한다. |
| `Operator/Application/OperatorCompensationMailLogic.mlua:62–73` | `QueueFromCommand`는 수신 UserId를 넘기되 `targetProfileCode`는 빈 문자열로 전달한다. |
| 같은 파일 `:31–35` | 자기 보상 검사는 이 시점의 `targetProfileCode`가 운영자 ProfileCode와 같은 경우에만 실행한다. 빈 문자열이면 검사 분기에 들어가지 않는다. |
| 같은 파일 `:37–42` | 그 뒤 수신 UserId에서 실제 ProfileCode를 구한다. 이때 자신의 ProfileCode로 확정돼도 자기 보상 검사를 다시 하지 않는다. |
| 같은 파일 `:43–58` | 새로운 의도·payload·큐·성공 기록을 만든다. |

`OperatorBulkMailLogic.mlua:92–95`도 빈 ProfileCode로 같은 함수를 호출한다. 결함의 수정 위치는 명령 UI 한 곳이 아니라 공통 `QueueFrozen`이어야 한다. 이번 동적 재현은 개별 `mailuser` 호출을 사용했다.

### 3.3 재현 결과

| 통제 입력 | 기대 | 실제 |
|---|---|---|
| 자기 보상=false, 수신 UserId=운영자, 수신 ProfileCode도 명시 | 거절 | `OPERATOR_FORBIDDEN`, 보상 INTENT/RESULT 0건, 큐 저장 0회 |
| 자기 보상=false, 동일 수신 UserId, 정상 `QueueFromCommand` 경로 | 같은 이유로 거절 | `QUEUE_CONFIRMED`, 자기 보상 플래그 조회 0회, 보상 INTENT/RESULT 2건, 큐 저장 1회 |

두 번째 사례의 최종 큐 `targetProfileCode`는 `operator-profile`이었다. 실제 `StageFrozen`도 자기 우편 생성 초안과 배달 영수증을 만들었다. 단순 경고 표시 누락이 아니라 공통 업무 제한 조건을 통과하지 않고 상태를 만든 것이다.

### 3.4 최소 수정

기본 수정 파일은 `OperatorCompensationMailLogic.mlua`다. 기존 플래그 기본값, 운영 역할, 우편 보상 수치는 변경하지 않는다.

1. **신원 확정을 먼저 한다.** 권한·기능·입력 형식 확인과 `ResolveActor` 이후에 수신 UserId와 명시 ProfileCode, 온라인 엔티티의 실제 ProfileCode를 대조해 `resolvedTargetProfileCode`를 만든다. 기존 `TARGET_IDENTITY_MISMATCH` 검사는 그대로 유지한다.
2. **자기 자신 여부는 두 식별자로 판정한다.** `recipientUserId == operatorUserId`이면 ProfileCode가 비어도 자기 보상이다. 확인된 수신 ProfileCode가 actor의 ProfileCode와 같은 경우도 자기 보상이다. 두 조건은 OR다. 입력으로 들어온 ProfileCode 하나만 신뢰하지 않는다.
3. **확정 신원으로 제한을 적용한다.** 자기 보상이고 플래그가 꺼졌으면 기존 `OPERATOR_FORBIDDEN` 또는 동등한 명시 거절로 종료한다. 새로운 보상 `operationId`에 대한 INTENT, payload 저장, 큐 등록, `QUEUE_CONFIRMED`를 만들지 않는다. 상위 명령의 `COMMAND_ATTEMPT`나 거절 감사 자체를 없애라는 뜻은 아니다.
4. 실제 부작용을 시작하기 전 공통 권한·기능 조건을 확인한다. 신원 확인 과정의 대기 때문에 앞서 확인한 값을 무조건 유효하다고 가정하지 않는다. 별도 계정 세션 잠금이나 플랫폼 소유권 체계는 만들지 않는다.
5. 개별 명령과 일괄 명령 모두 같은 공통 판정을 사용한다. 플래그를 true로 바꾸거나 UI만 숨겨서 통과시키지 않는다.

권장 조건의 개념형은 다음과 같다. 이것은 새로 적용할 변경안이며 현재 구현이 아니다.

```text
actor = ResolveActor(authenticatedOperatorUserId)
resolvedTargetProfile = ResolveAndValidateRecipient(recipientUserId, suppliedProfile)
isSelf = recipientUserId == authenticatedOperatorUserId
      OR (resolvedTargetProfile is known AND resolvedTargetProfile == actor.profileCode)
if isSelf AND NOT FeatureOn(OPERATOR_SELF_COMPENSATION_ENABLED): reject
then create intent / freeze payload / queue
```

### 3.5 신규 회귀와 인수 기준

| 신규 사례 | 필수 결과 |
|---|---|
| 자기 보상=false, 명시 ProfileCode 자기 자신 | 거절, 보상 부작용 없음 |
| 자기 보상=false, ProfileCode 빈 정상 개별 명령 | 위와 동일하게 거절 |
| 자기 보상=false, 온라인 조회가 자기 ProfileCode를 반환 | 확정 이후 거절 |
| 자기 보상=false, 다른 정상 수신자 | 기존 권한·기능 조건을 만족하면 정상 1회 큐 등록 |
| 자기 보상=true, 자기 자신 | 명시적으로 허용한 경우에만 정상 1회 큐 등록 |
| UserId와 명시 ProfileCode 불일치 | `TARGET_IDENTITY_MISMATCH`, 큐 등록 없음 |
| 개별/일괄 호출에서 자기 수신자 포함 | 동일 공통 판정, 실제 적용되지 않은 대상을 `QUEUED`로 표시하지 않음 |

기존에 이미 승인·생성된 우편을 이 패치가 소급 회수하거나 삭제해서는 안 된다. 새 작업의 권한 검사와 이미 확정된 우편의 상태 조회/재시도는 구분한다.

## 4. AR-02 — 기존 발송 ID를 새 작업의 큐 성공으로 기록

### 4.1 도입과 문제 정의

도입 커밋은 AR-01과 같은 `e7ede5f46b87b633ad4825e82df913425173ea77`이다. 문제는 **발송 ID 중복을 막는 것 자체가 아니다.** 그 동작은 유지해야 한다. 문제는 이미 등록된 이전 작업의 중복 응답을 받아서, 새 payload를 가진 새로운 작업까지 성공한 것처럼 기록하는 데 있다.

### 4.2 정확한 원인

| 근거 | 확인 내용 |
|---|---|
| `Operator/Application/OperatorCompensationMailLogic.mlua:43–50` | 호출마다 새 `operationId`와 그 작업의 frozen payload를 만든다. |
| `Mail/Storage/PersonalMailQueueStorageLogic.mlua:39–40` | 동일 `deliveryId`의 수령 영수증이나 대기 항목만 있으면 `ALREADY_DELIVERED`/`ALREADY_QUEUED`를 성공으로 반환한다. 요청 `operationId`와 기존 항목의 작업 ID를 대조하지 않는다. |
| `Operator/Application/OperatorCompensationMailLogic.mlua:51–58` | `queued.ok`만 확인해 새 작업의 `RESULT/QUEUE_CONFIRMED`를 기록하고 성공 응답한다. |
| 같은 파일 `:77–101` | 실제 우편 생성은 큐 항목의 `delivery.operationId`에 연결된 payload를 읽는다. 새로 생성됐지만 큐에 없는 작업의 payload는 사용하지 않는다. |

따라서 운영자 응답·감사 원장의 작업 ID와 실제 큐·우편이 사용하는 작업 ID가 서로 다르다.

### 4.3 전체 연결 재현

테스트용으로 두 개의 템플릿 A/B를 두고, 같은 수신자와 같은 발송 ID로 A 다음 B를 요청했다. A/B는 실제 보상표가 아니라 차이를 식별하기 위한 10/20 골드 JSON이다.

| 항목 | 관찰값 |
|---|---|
| 첫 요청 응답 | `QUEUE_CONFIRMED`, `review-operation-1` |
| 두 번째 요청 응답 | `QUEUE_CONFIRMED`, `review-operation-2` |
| 실제 큐 항목 수 / 큐 저장 횟수 | 1개 / 1회 |
| 실제 큐가 가리키는 작업 | `review-operation-1` |
| 두 번째 작업 저장 payload | `{"gold":20}` |
| 큐로부터 `StageFrozen`이 생성한 우편 payload | `{"gold":10}` |
| 두 번째 작업의 감사 RESULT | `QUEUE_CONFIRMED` |

동일한 A 명령을 한 번 더 재시도해도 새 `review-operation-3`을 성공으로 반환했지만, 큐는 여전히 첫 항목 1개뿐이었다. 즉 다른 보상을 같은 ID로 잘못 재사용할 때뿐 아니라, **동일 명령 재시도도 원래 작업 ID로 수렴하지 않는다.**

이 재현으로 확정한 것은 잘못된 큐 성공 확인과 작업·payload 불일치다. 중복 재화 지급을 재현한 것은 아니다. 실제 우편 수령이나 지갑 변경까지 실행한 것도 아니다.

### 4.4 수정 계약

발송 키의 의미를 다음으로 고정한다.

```text
(recipientUserId, deliveryId) → 하나의 확인된 frozen 보상 작업
```

동일 키 + 동일 승인 내용의 재시도는 **기존 operationId와 기존 상태**를 반환해야 한다. 동일 키 + 다른 수신 대상/운영자/보상 내용은 충돌이며, 기존 큐를 바꾸거나 새 작업 성공으로 반환하지 않는다. 발송 ID가 이전에 사용됐지만 원래 작업 결합을 증명할 수 없으면 ‘확인 불가/충돌’이지 새 성공이 아니다.

### 4.5 최소 구현 순서

**A. 저수준 frozen 큐 결과에 확인한 작업 결합을 포함한다.**

`PersonalMailQueueStorageLogic.QueueFrozen`의 기존 대기 항목 검사에서 `payloadKind`, `operationId`, 수신 ProfileCode 결합을 확인한다. 요청 작업과 기존 작업이 같으면 확인된 기존 상태를 반환하고, 작업이 다르면 `DELIVERY_ID_CONFLICT` 등 명시 충돌을 반환한다. 성공 응답에는 실제 확인한 `operationId`, `deliveryId`와 상태를 포함시켜 상위가 검증할 수 있게 한다. 실제 CAS 충돌 뒤 재조회하는 반복에서도 같은 조건을 적용한다.

일반 템플릿 우편의 `Queue`는 별도 메서드다. 그 기존 멱등성 계약을 이 수정에 맞추려고 일괄 변경하지 않는다. TEMPLATE 항목과 FROZEN 요청이 동일 발송 ID로 충돌하는 경우는 새 frozen 작업의 성공으로 해석하지 않는다.

**B. 상위에서 새 작업을 만들기 전에 기존 요청인지 확인한다.**

`OperatorCompensationMailLogic.QueueFrozen`에서 권한·신원을 확인한 뒤 기존 대기 항목이 있는지 확인한다. FROZEN 항목이면 그 `operationId`의 기존 payload를 `OperatorOperationStorageLogic.Read(MailKey(...))`로 읽는다. 기존 저장 구조를 재사용하며 별도 전수 스캔이나 플랫폼 세션 관리 체계를 만들지 않는다.

비교할 승인 내용은 수신 UserId, 확인된 수신 ProfileCode, actor ProfileCode, title/message/sender, 보상 JSON의 실제 값, retentionDays, sourceTemplateId다. 생성 시각, 새 GUID, 저장 시 자동 주입된 메타데이터 때문에 같은 요청을 다르다고 판정하지 않도록 승인 내용만 비교한다. JSON 객체 키 순서는 동일성의 근거가 아니므로 디코딩한 구조로 비교한다. 원본 보상 JSON을 새롭게 덮어쓰지는 않는다.

같은 승인 내용이면 기존 operationId로 응답한다. 새 INTENT·새 payload·새 `QUEUE_CONFIRMED RESULT`를 추가하지 않는다. 다른 내용이면 기존 내용을 그대로 두고 충돌을 반환한다. 다른 actor의 작업을 임의로 자신의 재시도로 편입하지 않는다.

**C. 확인 불가능한 과거 수령 영수증은 안전하게 처리한다.**

현재 저수준 `receipts[deliveryId]`는 시각 숫자이므로, 그 존재만으로 어느 frozen 작업이 전달됐는지 증명할 수 없다. 최소 패치에서는 원래 작업을 확인할 수 없는 `ALREADY_DELIVERED`를 새 `QUEUE_CONFIRMED`로 승격하지 않는다. 예를 들어 `DELIVERY_BINDING_UNVERIFIED`로 명시 종료하고, 해당 ID로 신규 보상을 발송하지 않는다.

이 최소 수정 때문에 기존 영수증 숫자를 객체로 바꾸거나 전 계정 마이그레이션을 수행할 필요는 없다. 특히 `PersonalMailDeliveryLogic.CompactReceipts:136–141`은 숫자 시각을 정렬하므로 자료형만 바꾸면 새 장애를 만든다. 이미 확인 가능한 원래 작업/배달 영수증이 있을 때만 그 작업의 기존 결과로 반환한다. 원래 작업을 모르는 과거 자료를 새로 발송해 ‘복구’하지 않는다.

**D. 큐 응답 확인과 감사 결과를 실제 효과에 묶는다.**

상위는 `queued.ok`에 더해 실제 확인된 작업 ID와 요청의 관계를 검사한다. 새 작업의 실제 삽입 성공이 확인된 경우에만 그 새 작업의 `QUEUE_CONFIRMED`를 기록한다. 기존 작업의 검증된 재시도면 기존 작업 ID를 반환한다. 큐 충돌·미확인 상태에서 생성돼 버린 새 INTENT가 있다면 실패/미확정 사실을 남길 수 있지만 성공 RESULT를 남겨서는 안 된다.

사전 조회와 실제 큐 CAS 사이의 경합은 CAS 결과로 다시 판단한다. 사전 조회만으로 발송 키를 예약했다고 가정하지 않는다. 동일 키로 경쟁한 두 작업이 모두 신규 성공으로 보이지 않도록 한다.

### 4.6 신규 회귀와 인수 기준

| 신규 사례 | 필수 결과 |
|---|---|
| 새 수신자/발송 ID | 정확한 payload를 가리키는 큐 1개, 작업 ID와 성공 RESULT 일치 |
| 같은 수신자/ID/actor/승인 내용 재시도 | 원래 operationId로 수렴, 새 payload·새 성공 작업 없음 |
| 같은 수신자/ID지만 다른 보상 | 명시 충돌, 큐·기존 우편·기존 payload 불변 |
| 같은 ID, 다른 actor 또는 TEMPLATE/FROZEN 혼합 | 다른 작업의 성공으로 승격하지 않음 |
| CAS가 충돌한 뒤 다른 작업의 동일 ID가 나타남 | 명시 충돌 또는 검증된 원래 작업 반환, 새 성공 없음 |
| 과거 delivered 영수증만 있고 작업 결합 미확인 | 확인 불가/충돌, 신규 발송·신규 성공 RESULT 없음 |
| 기존 작업의 payload 읽기 실패 | 성공으로 간주하지 않음, 기존 자료 덮어쓰기 없음 |
| 큐 저장은 확정됐지만 응답 유실 | 재시도에서 실제 기존 작업을 찾아 같은 ID로 응답 |
| 정상 배달 완료 뒤 상태 조회 | QUEUED/DELIVERED/CLAIMED를 섞지 않고 확인한 단계만 표시 |

하위 큐 하나만 호출하거나 상위에 `ALREADY_QUEUED`를 무조건 반환하는 테스트만으로 끝내지 않는다. 적어도 정상·동일 재시도·다른 payload 충돌은 상위 명령부터 실제 큐·실제 StageFrozen까지 연결해 검증한다.

### 4.7 기존 기록 처리

기존 감사 원장을 삭제하거나 과거 `QUEUE_CONFIRMED`를 모두 실패로 일괄 변경하지 않는다. 실제 큐 항목, frozen payload의 operationId, 대상의 `MAIL_DELIVERED` 영수증을 대조해 의심 작업을 확인한다. 이번 리뷰만으로 이미 피해를 본 실제 계정이나 보상 규모를 단정할 수 없다.

자료를 조사하려고 자동 보상·자동 회수·전 계정 순회 수정을 새로 추가하지 않는다. 기존 운영 조회로 확인된 개별 사례에 대해 정정 기록을 추가하는 방식으로 다룬다.

## 5. AR-03 — 대원 상세에서 고유스킬 변경 차단

### 5.1 도입과 사용자 동선

도입 커밋: `87894f1de7e158bb447fd79e6a8a67d7af55e9ae`(2026-09-21 23:18:27 KST), 정비 고유 슬롯 교체·은퇴 전승 UI 구현.

문제가 생기는 정상 동선은 다음과 같다.

```text
본부 정비 → 대원 상세 OVERVIEW → 스킬 관리/변경 버튼
→ 고유 슬롯 → 해금된 다른 고유스킬 선택 → 변경 확인
```

캐릭터나 고유스킬 자체의 서버 검증이 실패한 것이 아니다. 화면 이름 검사 때문에 서버 요청을 보내기 전에 막힌다.

### 5.2 실제 경로 근거

| 근거 | 확인 내용 |
|---|---|
| `Expedition/UI/MaintenanceDetailLayoutLogic.mlua:381–397` | 대원 상세는 `OpenExclusive("MEMBER_DETAIL")`로 연다. |
| 같은 파일 `:443–458` | OVERVIEW에서 CharacterTab을 활성화한다. |
| `tools/msw/builders/patch_member_detail_blue_soft_volume.cjs:9–10,42–58` | `CharacterTab/AvatarPanel/SkillLoadoutButton`을 실제 상세 OVERVIEW에 배치한다. |
| `Skill/UI/SkillLoadoutUILogic.mlua:4,53–57` | 그 ManagementButton(`e8d4cdbb-2cd1-4502-8b4f-690746372c0e`)을 `OPEN_CHARACTER_SKILLS`에 바인딩한다. |
| 같은 파일 `:62–80` | `MEMBER_DETAIL` 진입을 허용하고 실제 화면 값을 `ParentScreen`으로 저장한다. |
| 같은 파일 `:186–194` | 고유 슬롯만 `ParentScreen == "MANAGEMENT"`를 추가 요구한다. |
| 같은 파일 `:226–227,249,254–256` | 잘못된 활동 제한 안내를 붙이고 변경 버튼 비활성 및 Apply 조기 종료로 이어진다. |

버튼 UUID의 현재 UI 경로도 분담 검토에서 일치 확인했다. 갤러리 MANAGEMENT와 상세 MEMBER_DETAIL은 서로 다른 화면 상태다. 스킬 팝업이 열렸다는 이유로 ParentScreen이 MANAGEMENT로 바뀌지 않는다.

### 5.3 CSV 기반 실제 조건 재현

`unique_v2_vitality` 3단계까지 해금된, 은퇴하지 않았고 runLock·시설 작업이 없는 테스트 대원에서 `unique_v2_vitality_s1`을 선택했다.

| 검사 | 실제 결과 |
|---|---|
| 실제 카탈로그 `ValidateSelection` | `OK` |
| 같은 대원·같은 선택, ParentScreen=MANAGEMENT | `CanChange=true` |
| 같은 대원·같은 선택, ParentScreen=MEMBER_DETAIL | **`CanChange=false`** |
| 같은 대원·같은 선택, ParentScreen=NODE | `CanChange=false` |

이 입력은 실제 CSV를 사용했다. UI의 parent screen만 달라졌는데 정상 본부 상세에서 교체가 차단되는 것을 확인했다.

### 5.4 최소 수정

제품 수정 기본 범위는 `Skill/UI/SkillLoadoutUILogic.mlua` 한 파일이다.

`CanChange`의 고유 슬롯 허용 화면을 `MANAGEMENT or MEMBER_DETAIL`로 맞춘다. `Render`의 226행 안내 조건도 같은 판정으로 맞춘다. 두 곳의 조건이 다시 어긋나지 않도록 작고 읽기 전용인 `IsHeadquartersSkillEditParent()` 같은 공통 predicate를 두는 정도는 허용한다. 이는 제안 메서드명이며 현재 존재하는 메서드가 아니다.

반드시 유지할 조건:

- `Character` 존재, `retired ~= true`, 빈 runLock, 슬롯 잠금 해제.
- 실제 `ValidateSelection(Character, SelectedSkillId, HasActiveJob()) == "OK"`.
- NODE/탐험 준비 경로의 고유 변경 제한.
- 일반 슬롯의 기존 스킬석 소모·중복 전환·버전 검증.
- `RequestEquipUniqueSkill`의 `characterDataVersion`, 기존 요청 ID 상관관계 및 서버 권한 재검증.

글로벌 CurrentScreen을 MANAGEMENT로 속이거나 MEMBER_DETAIL을 제거하지 않는다. 서버 활동 잠금이나 ValidateSelection을 삭제하지 않는다. 카탈로그·해금 단계·스킬 수치·UI 레이아웃 재디자인은 필요 없다.

### 5.5 신규 회귀와 인수 기준

| 신규 사례 | 필수 결과 |
|---|---|
| 실제 MEMBER_DETAIL 진입, 정상 대원·해금 스킬 | 후보 선택 후 Apply 활성, 확인 뒤 versioned RPC 1회 |
| 같은 조건 MANAGEMENT | 기존 허용 유지 |
| 같은 조건 NODE | 고유 변경 계속 차단 |
| MEMBER_DETAIL이지만 runLock/활성 시설 작업/은퇴 | 계속 차단 |
| 다른 계열 또는 미해금 단계 | 계속 차단 |
| 로드 결과 수신 중/변경 요청 진행 중 | 중복 요청 없음 |
| 일반 슬롯 선택 | 기존 스킬석 변경·소모 규칙 유지 |
| 다른 대원으로 이동 후 늦게 도착한 응답 | 현재 선택을 덮어쓰지 않음 |

단순 CanChange 단위 테스트 외에 `OpenRoute`로 ParentScreen을 설정한 후 `Render → Apply`를 실행해 버튼 상태와 실제 RPC 전달 값을 확인한다. 네이티브 UI 확인은 Maker에서 이 정상 동선을 1회 수행하고, NODE 고유 변경 제한도 함께 확인한다. 실행기에서 카탈로그가 OK인 입력을 새 승인 기준 없이 강제로 허용한 것으로 바꾸지 않는다.

## 6. 변경 허용 범위와 검증 순서

| 작업 | 제품 파일 기본 범위 | 회귀 파일 권장 범위 |
|---|---|---|
| AR-01 | `OperatorCompensationMailLogic.mlua` | 새 frozen compensation 권한 경계 테스트 |
| AR-02 | `OperatorCompensationMailLogic.mlua`, `PersonalMailQueueStorageLogic.mlua` | 새 상위 명령→큐→우편 생성 연결 테스트, 기존 personal mail ACK 테스트 |
| AR-03 | `SkillLoadoutUILogic.mlua` | 새 실제 parent-screen UI 회귀, 기존 unique selection 테스트 |

새 테스트는 예를 들어 `tools/msw/tests/storage/operator_compensation_contract_regression.py`, `tools/msw/tests/ui/unique_skill_edit_parent_regression.py`로 분리할 수 있다. 이는 **작성할 파일명 제안**이지 이미 존재하거나 통과한 테스트가 아니다. 현재 동시에 수정 중인 `operator_player_management_regression.py`를 덮어쓰지 않는다.

실행 순서:

1. 구현 시작 직전에 HEAD·dirty·관련 파일 해시를 다시 확인한다. 타 세션에서 이미 고친 조건은 다시 수정하지 않는다.
2. 각 결함의 올바른 기대 결과로 신규 회귀를 먼저 작성한다. 수정 전의 실패가 하네스 누락이나 잘못된 fixture 때문이 아니라 위 호출 연결에서 발생하는지 확인한다.
3. AR-01, AR-02, AR-03의 최소 패치를 순서대로 적용한다. 기존 제품 보상·카탈로그·공용 저장 계약을 바꾸지 않는다.
4. 신규 회귀와 기존 관련 지정 회귀를 실행한다. 로그의 성공 상태와 실제 큐·작업·payload·우편 상태를 함께 대조한다.
5. 프로젝트의 기존 정적 검사/등록 검사와 필요한 범위의 전체 회귀를 실행한다. 이번 리뷰의 55개 통과 결과를 미래 패치의 회귀 결과로 재사용하지 않는다.
6. Maker에서 실제 상세 화면 고유 교체 동선과 운영 우편 권한 조건을 확인한다. 운영 테스트는 분리된 테스트 계정·환경·명시적 테스트 템플릿으로 수행하고, 실제 유저에게 시험 우편을 보내지 않는다.
7. 수정 후 별도의 before/after 보고서에 변경 파일·실행 명령·테스트 수·실패 수·관측 환경을 기록한다. Git 커밋 여부는 작업 시 사용자의 지시를 따른다. 이번 리뷰에서는 커밋하지 않았다.

## 7. 이번에 지적하지 않은 범위

은퇴 교관·시설 포인트의 비용/취소, 전승 선택·서버 버전 검증, 기존 운영자 회수의 actor/대상 결합, 문의 내보내기 재시도, 화면 전환의 지정 회귀를 검토했다. 이 범위에서 위 3건 외에 확정할 실질적 결함을 더 찾았다고 주장하지 않는다.

예를 들어 구형 RETIRE 자동 취소에 환불이 없다는 후보는 당시 RETIRE의 실제 비용이 0인 것을 대조해 제외했다. 정상 실패 보류, 미확인 상태 유지, 기존 중복 방지는 그 자체로 결함이 아니다. 현재 동시 작업에서 수정 중인 회수·감사·체크포인트 변경을 이 리뷰의 수정 성과로 포함하지 않았다.

## 8. 최종 인수 요약

AR-01은 자기 보상=false일 때 ProfileCode 전달 방식과 무관하게 새 자기 보상 큐가 만들어지지 않아야 한다. AR-02는 성공한 작업 ID와 큐·frozen payload·우편의 작업 ID가 같아야 하며, 같은 키의 다른 요청이 신규 성공으로 기록되면 안 된다. AR-03은 정상 본부 상세에서 해금된 고유스킬을 실제로 교체할 수 있어야 하고 기존 활동·탐험 잠금은 유지돼야 한다.

**이번 결과는 새 결함 3건의 코드리뷰·재현과 수정 계획이다. 제품 코드 수정, 실제 유저 데이터 변경, 수정 완료 판정은 수행하지 않았다.**
