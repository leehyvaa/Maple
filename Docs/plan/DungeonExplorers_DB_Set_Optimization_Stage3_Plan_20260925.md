# DungeonExplorers DB SET 최적화 3차 계획서
## v4.1 — 수동·자동 모두 Ephemeral, 같은 접속에서만 자동→수동 전환

- 최초 작성일: 2026-09-25 (KST). 개정일: **2026-09-26 (KST)**.
- 버전: **4.1**. v4.0의 Ephemeral 정책을 유지하고, 같은 접속에서의 자동→수동 전환을 §8의 단일 구현안으로 구체화했다. 본문·검증·상태·실행 프롬프트가 모두 이 버전의 기준이다.
- 작업공간: `C:\DungeonExplorers`.
- 개정 시 확인 HEAD: `63a07fb473e3b0aa2ada357ac7de4144e241d7f2`. 다수 미커밋·병행 변경이 있으므로 HEAD만으로 현재 구현을 대표하지 않는다.
- 사용자 확정 정책: **“수동 중 강제종료 = 0보상, 자동 중 강제종료 = 0보상, 튕기지 않고 계속 접속 중일 때 자동→수동 전환 가능”**. 기존 **입장비 반환 없음·재접속 이어하기 없음**도 유지한다. Frozen Recipe·오프라인 자동 진행은 선택하지 않았다.
- 현재 상태: **Stage3 로컬 구현·focused host 회귀·문서 반영 완료 / writer 기본 OFF / native·게시 과금 검증 미실행**.
- 실행 범위 갱신: 계획 작성 당시에는 문서 한 파일만 수정했으나, 사용자의 후속 명시 지시로 §11의 EP-P1~P6 제품 코드·신규 focused 회귀·UI·문서를 실행했다. 공용 legacy probe 원본과 과거 evidence는 소급 수정하지 않는다.
- 개정 전 v4.0 SHA-256: `725bfcdc27ea06097193502ebd1c8164bed7bb5cb011b4c31286584c05034a9f`. 수정 전 v4.0은 대화의 첨부 원본과 별도 작업 사본으로 보존했다. 호스트 TEMP 백업의 생성 여부를 검증된 사실로 기록하지 않는다.
- 이전 v3.1 SHA-256: `10eb04e7728a13c2e9b1f0d6c74865a4dbd2fe762d68775f2f1a59c664c23b41`. 원문은 `%TEMP%/de-stage3-ephemeral-plan-20260926/stage3-v3.1-before-ephemeral.md`에 보존한다. 원문 파일이 없어도 아래 인수표와 선행 증거를 우선하며 성공을 재실행으로 꾸미지 않는다.

> **실행 우선순위:** 수동·live 자동의 무중간저장과 **같은 접속의 메모리 인계**를 하나의 제품 계약으로 구현·계측한다. Frozen Recipe, 시간으로 진행도를 계산하는 오프라인 자동, 재접속 후 수동 전환, 30% salvage, 가방·XP 요약 저장은 제외한다. RH/BL은 후속이고 J3·재시뮬레이션 복구는 대체됐다.
>
> **설명 정정:** 앞선 대화의 “전환 때 전체 ActiveRun을 한 번 저장해야 한다”는 설명은 이 정책에 필수적이지 않다. **현재 위치·HP·가방·XP·보스·RNG는 RAM에서 인계하고, DB에는 작은 전환 헤더·필요한 참가 제한·감사만 원자 확정한다.** 이는 수명주기 전환 저장이며, 재접속 복원용 전체 상태 저장이 아니다. 한 번의 저장 호출을 1 SET 크레딧이라고 부르지 않는다.

## 0. 확정 정책과 범위

### 0.1 기본 흐름

```text
입장 준비와 서버 검증
  → 입장 비용·입장 요청 처리·작은 출정 표식 원자 확정
  → 입장 성공 응답 및 서버 메모리의 던전 진행
  → 이동/전투/아이템/XP/일반 전투 ACK: 해당 세션 진행 저장 0
  → [선택] 같은 접속에서 자동→수동: 메모리 인계 + 작은 헤더 원자 이동
  → 전환 후 수동 진행도 저장 0, 입장비 재차감 없음
  → 정상 클리어·정상 탈출·게임 규칙상 패배: 최종 정산을 즉시 확정
  → 정산 완료 응답, 런타임 메모리 해제

진행 중 포기·클라이언트 종료·플랫폼이 확정한 접속 종료·메모리 소실 후 재접속
  → 같은 판 이어하기 없음
  → 해당 판의 미정산 보상 0, 입장 비용 반환 없음
  → 작은 출정 표식과 해당 판의 참가 제한만 안전하게 정리
```

**‘정상 종료’는 승리만 뜻하지 않는다.** 게임 안에서 확정한 패배·강제퇴각도 기존 보상/부상/손실 규칙으로 정산한다. 0보상은 아직 최종 정산 권리가 영속 확정되지 않은 진행 중 판을 포기한 경우다. 기존 계정 재화·아이템·경험치 전체를 초기화하는 처리가 아니다.

### 0.2 상황별 결과와 우선순위

| 상황 | 결과 | 저장·보상 처리 |
|---|---|---|
| 입장 검증 실패 또는 입장 원자 저장이 확실히 미적용 | 입장하지 않음 | 비용 소비 없음, 런타임 공개 없음 |
| 입장 확정 후 첫 행동 전 포기·종료 | 포기 | **0보상, 입장비 반환 없음**. 기존 첫 행동 전 환불 분기를 신형 판에 적용하지 않음 |
| 수동·live 자동 진행 중 클라이언트 강제종료·진짜 접속 종료 | 포기 | 모두 0보상·미환불, 가방·XP salvage와 자동 오프라인 진행 없음 |
| 같은 접속의 live 자동 중 수동 전환 | 같은 판의 조작 모드 변경 | §8의 안전 경계에서 RAM 인계. 작은 헤더만 원자 이동, 새 입장·중간 지급 없음 |
| 전환 성공 뒤 수동 진행 중 접속 종료 | 포기 | 자동 때 얻은 분량을 포함한 해당 판의 미정산 보상 전부 0, 입장비 미환불 |
| 재접속 후 옛 자동 판으로 전환 요청 | 허용하지 않음 | recipe/seed 재계산·옛 서버 RAM 재사용 없음. 확정 완료/정산 대기는 별도 보호 |
| 서버 메모리가 사라진 뒤 새 접속에서 유효한 ACTIVE 출정 표식만 확인 | 포기 | 재시뮬레이션/복구 없음, 보상 없음, 출정 종료와 제한 해제 |
| 게임 안에서 정상 클리어·탈출·패배 | 정상 정산 | 기존 실제 획득·손실·부상·XP 및 원자 지급 유지 |
| 정상 정산이 DB에 확정됐으나 응답만 유실 | 이미 완료 | 기존 결과 재전송. **0보상으로 덮어쓰거나 다시 지급하지 않음** |
| 정상 종료 뒤 별도로 영속 확정된 정산 대기 결과가 존재 | 정산 재처리 | 확정된 지급 입력만 적용. 던전을 이어하는 것이 아님 |
| 필수 도메인·표식·영수증 읽기 실패/손상 또는 저장 결과 불명 | 안전 차단 | 포기로 추정하지 않음. 먼저 기존 저장 상태 확인 |
| 화면 닫기·결과창 새로고침·동일 접속의 AUTO_LOAD | 접속 종료 아님 | 존재하는 런타임의 상태 조회. nil 캐시 한 번으로 포기 처리 금지 |

처리 우선순위는 **확정된 완료 > 영속 정산 대기 > 확인된 ACTIVE 포기 > 미확인/손상 차단**이다. 유저가 전달한 `finished`, reward, seed, 종료 사유는 이 순서를 결정하는 권위가 아니다.

### 0.3 적용 대상

- 목표 대상은 **접속 상태에서 진행하는 일반 수동 던전과 live 자동 던전**이다. **두 모드 모두 연결 종료 시 포기**하며, 자동→수동은 플랫폼이 유지 중인 동일 플레이어 엔티티의 서버 런타임에 한해서 같은 판으로 전환한다.
- live 자동의 현재 STEP/전투 시청/ACK 진행 규칙은 유지한다. 벽시계로 오프라인 진행량을 계산하거나 시청과 시뮬레이션을 새로 분리하지 않는다. 화면을 잠시 닫았다 같은 접속에서 다시 보는 것은 재접속이 아니다.
- 실제 오프라인 예약 작업, 리그/챔피언십의 별도 경기·공유 결과 등은 이름에 ‘자동’이 있다고 일괄 변환하지 않는다. 호출 경로를 분류하고, 일관된 종료·경기 처리까지 검증된 모드만 전환한다. 미전환 모드와 비용은 별도 표기한다.
- 처음부터 제한적 모드 전환은 가능하지만, 일반 수동을 빼고 자동만 성공한 것을 전체 완료로 보고하지 않는다. mode별 writer 활성화와 완료 상태를 남긴다.
- 기존 계정 자동저장, 시설 작업, 우편·결제·시장·운영자 조치는 계속 저장한다. **‘던전 진행 쓰기 0’과 ‘플레이 중 발생하는 모든 DB 요청 0’은 다른 목표**다.

## 1. 인수한 근거와 현재 차이

| 항목 | 기존 확인 결과 | 이번 처리 |
|---|---|---|
| J2 | 고정 호스트 자동 사이클 65→64 SET, 진행 18→17, Delete 5→4 | 비교 기준과 구형 reader로 유지. 신형 진행에서 writer를 호출하지 않음 |
| J2 긴 입력 | 92→91 SET, Delete 13→12 | 인위적 rebase 스트레스 근거. 실제 플레이 시간 아님 |
| B / M | lifecycle·수동 정산 FactOutbox의 원 UoW 통합 | 그대로 재사용. 해당 영역이 바뀔 때만 선택 회귀 |
| R | 수동 replay 전용 Packed8191, tier가 줄 때만 선택 | 정상 완료 기록 저장에 유지 |
| H | scoped tagged helper 정상화; 전역 장식 2,167 SET 무효 | 기존 해결 재사용. 전역 storage handle 장식 재도입 금지 |
| A2 / C2 / D2 | 각각 통합 복잡도, 최종 compaction 역전, cold 비용 증가로 미채택 | 닫힌 상태 유지. 이번 정책 선택을 같은 후보 재실행 허가로 해석하지 않음 |
| 미완료 | 성장 후속 선택 대기·M+R 수동 전체 trace·native/billing | 신형 경로 검증과 연결해 수행. 구형 전체를 먼저 끝내는 선행 조건은 아님 |

근거: [후속 연구 상태][P1], [후속 결과 README][P2], [DB 연구 요약][P3]. 기존 9개 파일 해시 일치는 v3.0 작성 당시 사실이다. **이번 개정에서 9개가 다시 모두 일치했다고 주장하지 않는다.** 현재는 수동 시작·상태·네트워크 코드에도 병행 변경이 있으므로 EP-C02에서 실제 관련 의존성을 고정한다.

기존 3차 `Docs/Operations/ReviewEvidence/2026-09-25/db-set-stage3/experiment-state.json`은 이번 조회 시 존재하지 않았다. 따라서 구형 51개 사례의 실행 완료를 가정하지 않는다. 나중에 실제 state가 발견되면 읽기 전용으로 인수하고, 실행 여부·원문·해시를 대조한다.

**13.08 SET/min은 진행 구간 17 SET / 호스트 78초의 지표**다. 전체 출정→정산→다음 출정 비용이나 목표와의 간격으로 사용하지 않는다. 64 SET도 특정 고정 입력이며 현재 작업트리 모든 경로의 보장값이 아니다. [P1][C10]

## 2. 바뀌는 계약과 유지하는 계약

### 2.1 사용자 결정으로 교체하는 것

신형 Ephemeral 판은 30초 전체 세션 저장, 가방/경험치 salvage 저장, 체크포인트·저널·출발 복구 기준본, 재접속 이어하기, 출발 시드로 재생성하는 복구를 사용하지 않는다. 연결 종료 후 30% 지급안을 다시 비교할 필요도 없다. 선택은 이미 끝났다.

입장이 영속 확정된 이후에는 첫 행동 전이라도 사용자 취소·강제종료를 **무료 진입 취소**로 처리하지 않는다. 기존 `CANCEL_RUN` / `CancelBeforeFirstAction` / 자동 취소의 환불 경로는 구형 판 또는 실제 미진입 실패에만 남긴다. 입장 저장 응답 불명은 미진입 실패가 아니다. [C1]

### 2.2 반드시 유지하는 것

서버 권위·요청자/판/버전 검증, 계정 업무 직렬화, 필수 로드 실패와 불확실 저장 뒤 차단, 입장 비용의 원자 차감, 정상 지급·영수증·감사 원자성, 이미 소유한 계정 자산의 보존, 공유 데이터 경쟁 제어, 정상 완료 기록의 기존 보관·조회 계약을 유지한다. [P4][W3]

`UserLeaveEvent` 경로는 제거하지 않는다. 다만 신형 판의 진행을 저장하는 대신 포기 확정·작은 표식 정리와 다른 계정 dirty 저장을 수행한다. 호출 완료와 저장 성공은 다르며, 종료 처리 시간 초과/예외도 재접속 복구 규칙에 넣는다. `OnEndPlay`의 뒤늦은 비동기 저장에 의존하지 않는다. [P4][W2]

계정 lease/TTL, 자체 접속 소유권 토큰, 서버 장애 판정·잠금 탈취·강제 인계·운영자 수동 잠금 해제를 추가하지 않는다. 아래 출정 표식과 캐릭터 참가 제한은 **게임 업무 상태**이지 플랫폼 접속 소유권 잠금이 아니다.

### 2.3 부상·소모·보상 경계의 기본안

0보상은 해당 판의 미정산 아이템·골드·XP·완료 보상 등을 주지 않는다는 뜻이다. 입장 전 부상, 이미 계정에 확정된 소모·강화·유료 구매·운영 회수는 취소하거나 과거 값으로 돌리지 않는다.

**진행 중 부상까지 모든 장애에서 정확히 보존한다는 새 약속은 하지 않는다.** 던전 안에서만 발생해 RAM에 있는 손실·부상은 진행 데이터와 함께 복원하지 않는다. 포기에 새로운 랜덤 부상·추가 과금을 임의 도입하지 않으며, 기존 포기 정책과 맞춘다. 정상 패배 결과가 영속 최종화된 뒤에는 종료를 이유로 그 부상·손실을 피할 수 없다. 이 구분과 ‘패배 확정 전 포기’의 전략적 효과를 EP-X03에서 명시적으로 비교한다. ‘보상 0이므로 악용 0’이라고 단정하지 않는다.

계정 보유 소모품을 던전 중 사용하는 기능이 있다면 소비를 RAM에만 두고 재접속 시 되돌리지 않는다. 기존 원자 소비를 유지하거나 별도 승인된 입장 시 선차감 구조가 필요하다. 전자는 **경제 업무 예외 비용**으로 남긴다. 물약 소비 때문에 모든 몬스터 보상을 저장하는 쪽으로 되돌리지 않는다.

## 3. 영속 데이터와 서버 런타임의 분리

### 3.1 남길 최소 영속 데이터

현재 물리 루트를 최대한 재사용한다. 자동은 PendingJobs의 해당 job, 수동은 ActiveRun의 얇은 헤더를 우선 검토한다. 동일 run의 권위 상태를 두 루트에서 독립 갱신하지 않는다. 공통 기능은 저장 도메인을 새로 합치는 대신 작은 수명주기 어댑터로 묶는다.

| 데이터 | 저장 목적 | 반복 변경 여부 |
|---|---|---|
| 형식·정책 버전, runId, 입장 operationId, 계정/분대/대원 결합 | 신형 판 식별·권한·재요청 방지 | 입장·전환·최종 경계에서만 |
| ACTIVE/SETTLING/SETTLED/ABANDONED 의미의 표식 | 재접속 시 완료와 포기 구분 | 종료 업무에서만 |
| 입장비·티켓 등 소비 영수증 또는 기존 권위 영수증 참조 | 무료 재입장·이중 차감 방지 | 입장 시 확정 |
| settlementId 및 확정 결과/최종 대기 결과의 참조 | 중복 지급 방지·응답 유실 복구 | 실제 정산 경계에서만 |
| 필요한 참가 제한과 해제 근거 | 한 캐릭터 중복 출전·영구 잠김 방지 | 입장·인계·종료에서만 |
| originMode/currentMode, 전환 operationId·헤더 revision | 같은 판의 인계 완료·중복 요청 판별 | 실제 인계 때 한 번. STEP·전환 예약마다 갱신하지 않음 |

`EPHEMERAL_RUN_V1`은 **제안 형식 식별자**이며 현재 등록된 제품 형식이 아니다. 식별자는 서버가 선택한다. mode/format 누락을 신형으로 간주하지 않는다. 작은 헤더도 실제 최종 코덱·다분대·영수증을 포함해 크기와 비용을 잰다. 최대 크기 상향이나 영수증 임의 삭제로 1티어를 맞추지 않는다.

### 3.2 영속 저장에서 제외할 것

맵·노드·몬스터·파티 위치, 진행용 RNG·turn·version/최근 STEP ID, 전투 중 상태·임시 리플레이, 진행 중 탐험가방·획득 재화·XP, live journal·inline tail·복구용 frozen input은 **서버 런타임에만 둔다**. 로깅·진단·다른 키·별도 DB·외부 서버로 몰래 옮겨 보존하는 것도 중간 저장 제거로 인정하지 않는다.

정상 완료 후 보관하는 최종 상세·리플레이는 별도다. 정상 완료 시 현재 서버 메모리로 독립 기록을 한 번 만들 수 있다. 신형 기록이 사라진 live 청크를 참조해서는 안 된다. 그 비용을 삭제했다고 계산하지 않는다.

### 3.3 단순 dirty 해제만으로는 불충분

현재 ActiveRun은 `PayloadJson`에 전체 run을 담으며 validator도 `run.manual`을 요구한다. PendingJobs 저장 전에는 buffered 세션을 본문화하고, 조정자는 다른 업무의 저장에 dirty exploration을 합친다. 따라서 타이머만 끄거나 `MarkDirty`만 생략하면 다른 저장에서 세션이 다시 쓰이거나 정상 계정 변경까지 누락될 수 있다. [C2][C3][C4]

구현은 아래 경계를 명시해야 한다.

- 게임 로직·UI가 읽는 런타임 DTO와 serializer/backup이 읽는 영속 DTO를 분리한다. `GetData()`의 의미를 전역에서 슬쩍 바꾸지 않고 호출자를 대응시킨다.
- 런타임 명령 버전·중복 처리와 계정 영속 generation은 별도다. STEP마다 영속 `dataVersion`을 올려 다시 쓰는 우회 경로를 만들지 않는다.
- 새 헤더는 명시적 형식 분기로 검증한다. 기존 validator의 `manual` 검사 등을 전역 삭제해서 통과시키지 않는다.
- 게임 명령 실패의 런타임 rollback과 실제 계정 저장 실패의 UoW rollback을 각각 보존한다. RAM 실패가 반쯤 적용된 가방·난수 상태를 남기면 안 된다.
- 다른 업무의 저장·퇴장·backup이 신형 RAM을 serialize하지 않는 음성 검사를 둔다. 구형 job 및 정상 dirty 도메인까지 제외하지 않는다.
- 활성 런타임은 단순 TTL/LRU 만료로 축출하지 않는다. 용량·대원/분대 상한은 기존 정책 안에서 관리하며, 임의의 캐시 miss를 정상 포기 판정 근거로 삼지 않는다.

## 4. 입장: 비용 확정 후에만 판 공개

1. 서버에서 소유자·던전·분대·입장 자격·재화·중복 요청을 검증한다. 기존 잔류 표식/영수증 정리가 필요한 경우 새 비용을 차감하기 전에 완료한다.
2. 공개할 런타임 초기 입력을 메모리에서 준비할 수는 있지만, 비용 확정 전에는 맵·상대·드롭·seed 등 유리한 재시도 정보를 클라이언트에 공개하지 않는다.
3. **입장 차감 + 중복 처리 기록 + 작은 ACTIVE 표식 + 필요한 참가 제한 + 감사**를 기존 계정 원자 저장으로 확정한다. 비용과 표식을 따로 저장해 반만 성공하는 구조는 금지한다.
4. 성공이 확인된 경우에만 런타임을 활성화하고 입장 성공 응답을 보낸다. 출발 복구 기준본·초기 checkpoint는 신형에서 만들지 않는다.
5. 입장 저장이 확실히 실패했다면 rollback하고 입장하지 않는다. 제출 뒤 응답 유실·예외·모순 ACK이면 후속 진행·새 입장·환불을 막고 기존 native 결과/영수증을 확인한다.
6. 같은 접속에 살아 있는 동일 run의 재요청은 같은 결과를 돌려준다. 새 접속에서는 입장이 확정됐지만 ACTIVE만 남은 판을 포기로 닫는다. 같은 요청 ID로 무료 새 판을 생성하거나 재차 차감하지 않는다.
7. 신형 `CANCEL_RUN`, 자동 취소, UI 뒤로가기 등 입장 후 종료는 같은 0보상·미환불 규칙으로 수렴한다. 실제 입장 전 UI 닫기는 이 규칙과 다르다.

서버 내부 초기화 오류의 임의 자동 환불 정책은 이 변경에 추가하지 않는다. 차감 전 검증을 우선하고, 차감 후 심각한 제품 오류는 기존 지원/운영 절차로 분류한다. ‘입장비 반환 없음’을 실제 차감하지 않은 실패까지 강제 과금하라는 뜻으로 해석하지 않는다.

## 5. 던전 진행: 세션 쓰기 0의 실제 범위

신형 판의 이동, 채집, 몬스터 처치, 드롭 반영, XP 누적, 미니게임, 전투 재생 ACK, 자동 STEP·일반 조회는 기존 서버 규칙으로 진행하되 DB 진행 기록을 쓰지 않는다. ACK·가방·대원 상태를 클라이언트가 권위 데이터로 제출하도록 바꾸지 않는다.

신형 경로에서 아래 호출을 제거/분기한다.

- `SaveExplorationCheckpoint`의 신형 runtime 수집.
- `IncludeBufferedExploration`에서 신형 진행 때문에 추가되는 강제 수집.
- `PrepareInlineCheckpointsForPersistence`, `PrepareSettledInline`, `PrepareInlineOverflow`의 신형 진행 본문화.
- 수동 `_ExplorationBattleReplayPersistenceLogic:Prepare/FlushPending`과 자동 `Initialize/SaveSessionForJob`에서 재접속용 본문 쓰기.
- 주기 저장·일반 dirty 저장·운영 조회·보상과 무관한 설정 저장의 간접 serialize.

조정자 전체 자동저장나 위 함수를 전역 no-op으로 만들지 않는다. 구형 런, 시설 job, 정상 계정 dirty 및 실제 최종 정산은 원래 필요한 저장을 수행해야 한다.

**0쓰기 합격 기준:** 신형 입장 확정 이후부터 정상 terminal finalization 또는 포기 처리 시작 전까지, 일반 던전 진행이 원인인 SET/Update/Batch/Transact·Delete 호출이 0이다. §8의 실제 AUTO→MANUAL 헤더 이동은 별도 `HANDOFF` 경계로 측정하며, 그 안에서도 **전체 세션·가방·XP·리플레이 진행 본문 쓰기는 0**이어야 한다. 전환 예약은 일반 진행과 같이 0쓰기다. 관련 GET으로 매 행동마다 상태를 재조회하는 대체도 금지한다. 결제·소모·다른 분대 출정·운영 회수·공유 업무·배경 관측의 비용은 별도로 측정하며 전체 예산에서 빼지 않는다.

## 6. 정상 종료: 진행 저장 제거와 정산 복구를 혼동하지 않는다

### 6.1 기본 빠른 경로

서버가 기존 게임 규칙과 마지막 필수 전투 ACK에 따라 종료를 확인한 후, 현재 메모리의 실제 결과로 정산한다. session missing을 구형 batch simulation 호출로 보완하지 않는다. 드롭·아이템 옵션·XP·보존율을 다시 추첨하지 않는다.

```text
서버 terminal 검증 및 명령 잠금
  → 같은 runId/settlementId의 확정 정산 확인
  → 현재 결과로 보상·부상·독립 archive 준비
  → 기존 정책상 필요한 archive 저장·검증
  → 계정 효과 + 종료 상태 + 영수증 + 감사 + M/B 사실 처리 원자 확정
  → 성공 응답 및 결과 표시
  → 참조·런타임 정리
```

정산을 다음 출정·5분 저장까지 RAM에 남겨두지 않는다. 게임 내 실제 패배는 원래 패배 정산이고, 완료된 정상 정산은 재접속해도 0보상으로 바뀌지 않는다. 현재 수동 archive 실패의 best-effort 처리와 자동 archive 필수 처리 등은 그대로 분류해 인수하며, 이번 절감 때문에 보관 계약을 임의 강화·약화하지 않는다. [C5][C6]

### 6.2 인벤토리 부족·성장 선택·저장 장애

기본 경로에서 즉시 지급할 수 있으면 새 정산 대기 쓰기를 무조건 추가하지 않는다. 그러나 기존 제품이 보장하는 **종료 후 정산 대기**를 유지해야 하는 경우에는, 그 경계에서만 작은 최종 지급 의무를 영속 확정하는 방식을 사용한다.

대기 정보에는 같은 판의 종료 원인·확정 아이템 인스턴스/수량·XP 배분 입력·부상 결과·규칙 버전·settlementId 등 재추첨 없이 지급하는 데 필요한 최종 값만 담는다. 맵·전투 이어하기·진행 로그를 담지 않는다. 전체 계정 after-image를 저장해 후속 구매·우편을 덮어쓰지 않는다.

- 최종 대기 결과는 **판이 실제로 끝났을 때만** 준비한다. 몬스터/드롭마다 이 포장을 쓰면 실패다.
- 필요한 본문 저장 성공 후 owner의 SETTLING 표식과 참조를 확정한다. 본문만 남은 orphan을 지급 영수증으로 승격하지 않는다.
- 최종 대기 상태가 영속 확정됐으면 연결이 끊겨도 지급 의무는 유지한다. 이것은 이어하기가 아니라 이미 끝난 결과의 저장 재시도다.
- 본문/표식/정산 어느 것도 영속 확정되지 않은 ACTIVE에서 RAM이 소실되면 정책대로 포기다. 화면에 지급 완료를 먼저 표시하지 않는다.
- 결과 불명 상태에서는 cold 읽기로 SETTLED/SETTLING/ACTIVE를 확인하기 전 0보상 종료를 쓰지 않는다. 읽기 실패는 계속 차단한다.
- 새 대기 경계가 필요한 실제 경로를 EP-C03에서 고정하고 그 비용을 EP-E01/02에 포함한다. 모든 판에 무조건 1회 더 쓰는 편법이나 ‘나중에 저장하므로 공짜’ 계산은 금지한다.

### 6.3 마지막 전투와 연결 종료의 경합

마지막 전투가 화면에 보였다는 사실만으로 정상 지급 완료를 판단하지 않는다. 서버 terminal 판정·필수 ACK·정산의 실제 상태를 같은 업무 직렬화 안에서 확인한다. 정상 정산을 제출했거나 영속 대기 상태인 판은 결과 확인/복구가 먼저다. 아직 ACTIVE 상태의 포기 요청이 먼저 처리됐다면 이후 늦은 전투/Claim 요청은 그 판을 되살릴 수 없다.

배틀 결과가 이미 서버에서 확정된 뒤 클라이언트 ACK 지연만으로 더 유리한 종료 원인을 고르게 하지 않는다. 필요한 terminal 처리 시점은 기존 ACK/전투 연출 계약과 함께 정의하고, 같은 결과가 정상/포기 양쪽으로 지급되지 않는 것을 검증한다. 인위적 고정 지연을 넣어 경합을 숨기지 않는다.

## 7. 포기·퇴장·재접속

### 7.1 살아 있는 서버에서 포기/퇴장

`UserLeaveEvent` 또는 명시 포기 진입점에서 새 명령을 막고 진행 중인 계정 작업을 기존 방식으로 정리한다. 완료·정산 대기가 이미 확정됐다면 그 상태를 유지한다. ACTIVE 신형 판만 작은 ABANDONED/종료 표식과 참가 제한 해제 대상으로 잡는다.

**포기 보상 빌더는 항목별 명시적 0을 사용한다.** 단순히 `winner=DEFEAT`로 바꿔 기존 패배 빌더를 호출하지 않는다. 기존 기본 골드·경험치·아이템·업적·원정대 XP 경로가 의도치 않게 지급할 수 있기 때문이다. 완료 보상 fact도 만들지 않으며, 출정·포기 횟수 등 기존 별도 통계와 지급성 fact를 구분한다. [C7]

0보상 종료·필요한 영수증/감사·참가 제한 해제는 하나의 계정 확정 경계로 묶는다. 별도 ‘종료 전 세션 저장’을 먼저 호출하지 않는다. 다른 계정 dirty 저장은 계속 수행한다. 비용이 꼭 필요하면 가격을 포함하며 **강제종료 경로 총 SET=0을 약속하지 않는다**.

### 7.2 퇴장 정리 전에 서버 RAM이 사라진 경우

1. MSW가 제공한 새 계정 로드 절차에서 필수 도메인·신형 marker·영수증을 검증한다.
2. SETTLED는 기존 결과 유지, SETTLING은 확정된 지급 의무 처리, 확인된 ACTIVE 신형 판만 포기 대상으로 분류한다.
3. 동일 run에 묶인 참가 제한만 해제하고 잔류 표식을 원자적으로 종료한다. 다른 분대·시설·정산 대기의 제한은 해제하지 않는다.
4. 정리가 성공하기 전 신규 출정과 해당 대원 재사용을 허용하지 않는다. 실패하면 재시도 가능한 차단 상태로 남긴다. 0보상을 위해 추가 보상 지갑 저장을 만들지 않는다.
5. 정리가 끝난 뒤 동일 접속 내 일반 UI 조회는 DB를 다시 고치지 않는다. 같은 포기 정리를 매 로그인/매 폴링마다 반복하지 않는다.

가능하면 기존 bootstrap/계정 정리 저장에 포함하되, 논리와 원자성이 맞을 때만 합친다. 필요한 1회 정리를 숨겨 41 SET 등의 가정치를 맞추지 않는다. 입장 흔적 자체를 없애 환불/무료 재추첨으로 만드는 것은 금지한다.

### 7.3 캐시 miss·재전송·오류

같은 접속의 캐시 miss는 세션 종료의 증거가 아니다. 진행을 임의로 초기화하거나 old persisted full run으로 fallback하지 않는다. 런타임 관리 결함/읽기 실패를 분류하고 안전하게 요청을 막는다. 의도적으로 끝난 접속/명시 포기와 내부 오류를 로그에서 구분한다.

일반 네트워크 지연이나 화면 전환에 새 강제 포기 타이머를 만들지 않는다. 플랫폼의 접속 수명주기를 사용한다. 종료 뒤 도착한 옛 `runId`, `expectedVersion`, `clientActionId`는 현재 판에 적용되지 않는다.

## 8. 같은 접속의 자동→수동 전환 — 구현 기준

### 8.1 선택한 구조와 현재 코드의 차이

**구현안은 하나로 고정한다: 서버 메모리 상태 인계 + PendingJobs의 작은 자동 헤더를 ActiveRun의 작은 수동 헤더로 원자 이동.** v4.0의 ‘원 owner 유지’와 ‘owner 이동’ 두 비교안 중, 현재 `TakeOver()`의 UoW·수동 정산 진입점을 재사용하기 쉬운 owner 이동을 기본안으로 선택한다. 새 공통 계정 루트·범용 세션 복구 서비스는 만들지 않는다.

현재 `LiveAutoExplorationApplicationLogic.TakeOver()`는 `session.run.autoMode/liveAuto`를 변경하고 `BuildRun()` 결과를 `runState:EncodeData()`에 넣은 뒤, PendingJobs/ActiveRun/Characters 및 필요한 League를 커밋한다. 이후 구 체크포인트를 삭제한다. [C8] 이 흐름 전체를 신형에도 그대로 호출하면 큰 수동 세션이 다시 영속화된다. **신형은 같은 검증·정산 identity를 재사용하되, 전환의 런타임 준비와 영속 헤더 준비를 분리한다. 구형 분기는 그대로 유지한다.**

전환은 입장이 아니고 정산도 아니다. 입장 비용·runId·원래 settlement identity·획득물·XP를 그대로 보존한다. 자동 구간과 수동 구간을 각각 보상으로 지급하지 않는다. 수동→자동 재전환과 오프라인 자동 실행은 추가하지 않는다.

### 8.2 허용 조건과 ‘같은 접속’ 판단

서버는 다음 순서로 검사한다.

1. 기존 bridge의 engine caller 검증, 계정 준비 상태, 명령 payload/runId/squadId 검증을 통과해야 한다. 클라이언트가 `connected=true`, seed, 세션 DTO를 제출해 자격을 만드는 기능은 없다.
2. **현재 플레이어 Entity가 유효하고 Closing이 아니며, 그 Entity에 소유된 신형 런타임 레코드가 존재해야 한다.** 같은 계정 ID라도 새 UserEnter로 생성/초기화된 엔티티에 옛 런타임을 붙이지 않는다. 기존 엔진 엔티티 생명주기·로컬 object identity만 사용하며 영속 sessionToken·lease·heartbeat를 추가하지 않는다.
3. runId, 분대, 대원 목록, 입장 영수증, `EPHEMERAL_RUN_V1` 정책, 현재 AUTO 모드가 일치해야 한다. 진행 버전은 RAM의 `commandVersion`으로 검사하고 DB의 헤더 revision을 매 STEP 올리지 않는다.
4. 전환 가능한 미완료 판이어야 한다. 이미 정상 terminal/SETTLING/SETTLED면 기존 최종화·정산 결과를 반환한다. 정상 종료를 무시하고 수동 상태를 새로 만들지 않는다.
5. 기존 수동 판·정산 대기 등 수동 슬롯 제약과 대원 사용 제한을 검사한다. 전투 중 예약했다면 **실제 인계 직전에도 재검사**한다. 예약만으로 수동 슬롯을 별도 DB 잠금으로 선점하지 않는다.
6. 같은 판이 이미 MANUAL로 인계된 중복 요청은 현재 엔티티에 살아 있는 해당 수동 런타임에서 현재 상태를 반환한다. 이 검사는 소유자·판 결합을 확인한 뒤 stale expectedVersion 검사보다 앞서 처리할 수 있다. 새 판이나 다른 소유자에는 적용하지 않는다.

화면 재진입·일반 요청 timeout·전환 응답 유실은 접속 종료가 아니다. 반대로 실제 재접속은 미완료 판의 포기다. 같은 접속의 예상치 못한 런타임 누락은 제품 오류로 차단하며 DB 전체 세션이나 Frozen Recipe로 되살리지 않는다. [C9][C11]

### 8.3 런타임 단일 원본과 저장 헤더

기본 런타임 저장 위치는 기존 `PlayerRunStateComponent`가 소유한 **서버 전용 `_T.ephemeralRuns[runId]` 한 곳**으로 제안한다. 자동·수동 facade는 이를 조회하고, `manualRunId`와 분대별 auto 인덱스는 ID만 가진다. 활성 전체 run을 PendingJobs와 ActiveRun의 두 메모리 테이블에 각각 갱신하는 구조는 금지한다. 이름은 제안 인터페이스이지 이미 존재하는 제품 멤버가 아니다.

| 런타임에만 둘 값 | 인계 시 규칙 |
|---|---|
| 현재 run/파티·위치·HP·보급·가방·누적 XP·부상·보스/기믹·RNG | 인계 직전 동일한 authoritative 상태에서 복사 또는 소유권 이전. 재시뮬레이션/재추첨 없음 |
| runtime mode, commandVersion, 최근 명령 결과 | 성공한 모드 전환을 한 번 반영. 중복 요청은 상태를 되돌리지 않음 |
| pendingBattle/배틀 ACK, 전환 예약, 전환 준비 레코드 | 완료 경계에서 처리. 예약 자체를 영속 저장하지 않음 |
| 현재 엔티티/런타임 참조와 in-flight generation | yield 후 같은 대상인지 재검사. 다른 접속으로 운반·저장하지 않음 |
| 정상 완료용 누적 리플레이·기록 | 기존 reader가 표시할 수 있도록 끝까지 보존. 자동 큐만 없애다 이미 관측한 기록까지 잃지 않음 |

영속 인계 after-image는 다음과 같다. 실제 JSON은 §3의 신형 validator와 맞추되, 대안 형식을 동시에 만들지 않는다.

```text
이전: PendingJobs.jobs[autoKey] = 작은 AUTO 출정 헤더
      ActiveRun = 비활성 또는 기존에 정상 정리 가능한 완료 헤더

이후: PendingJobs.jobs[autoKey] 제거 (다른 jobs·영수증은 보존)
      ActiveRun = 작은 MANUAL 출정 헤더
        storageModel = EPHEMERAL_RUN_V1
        runId / entryOperationId / settlementId / squadId / memberIds 동일
        originMode = LIVE_AUTO, currentMode = MANUAL
        transferredFromAuto = true
        transferOperationId / headerRevision = 이번 성공 전환 기록
      필요한 Characters 참가 제한 = 같은 runId로 유지/전환
      기존 감사 기록 = AUTO_TAKEOVER
```

**이 헤더에는 `manual`, `session`, 현재 가방·XP·맵·RNG·replay·frozenSnapshot을 넣지 않는다.** `originMode`는 추적 정보이고 현재 명령·최종 지급 권위는 MANUAL이다. settlementId는 현재 제품의 판별 규칙을 그대로 승계하며 `claim:` 등 새 접두사를 임의 가정하지 않는다.

`GetData/CreateWorkingCopy/RestorePayload`의 기존 영속 의미는 유지한다. `GetRuntimeRun`, `PrepareRuntimeTakeover`, `PublishRuntimeTakeover`, `DiscardRuntimeTakeover` 같은 명시적인 서버 내부 어댑터를 제안한다. 호출 목록을 좁혀 적용하며 새 RPC를 만들지 않는다. 특히 `RestorePayload()`/UoW rollback이 영속 JSON 캐시를 초기화할 때 **관련 없는 활성 `_T.ephemeralRuns`까지 지우지 않도록** 분리 검증한다. [C2][C4]

### 8.4 전투 중 전환 예약과 실제 인계 시점

기존 자동 STEP/시청/ACK 리듬을 유지한다. 버튼을 눌렀다는 이유로 시뮬레이션을 현재 시각까지 앞당기거나 완료 전투 결과를 바꾸지 않는다.

| 현재 상태 | 요청 처리 | DB |
|---|---|---|
| AUTO 진행, pending battle 없음, 수동 슬롯 사용 가능 | 같은 계정 작업 내부에서 즉시 인계 준비 | 실제 인계 헤더 원자 저장만 |
| AUTO 전투 재생/필수 ACK 대기 | RAM에 `takeoverRequested`와 최초 요청 identity·대기 battleId 기록, ‘전환 예약’ 반환 | 0쓰기 |
| 같은 전투에서 동일/새 actionId로 반복 전환 예약 | 기존 예약 상태 반환, 새 예약·새 영수증 쌓지 않음 | 0쓰기 |
| 예약된 전투의 올바른 ACK 도착, 판 미완료 | ACK를 한 번 반영한 상태에서 자격 재검사 후 인계. 다음 AUTO_STEP보다 우선 | 실제 인계 헤더 저장만 |
| 예약된 마지막 전투 ACK 뒤 정상 종료가 확정됨 | 수동 전환하지 않고 원래 정상 정산 | 기존 최종 정산 비용 |
| 실제 인계 때 수동 슬롯이 다른 판에 점유됨 | 전환 거절·예약 정리, 자동 상태는 유효하게 유지 | 전환 쓰기 없음 |
| 예약/인계 전 연결 종료 | 포기 처리, 재접속 후 예약 되살림 없음 | 필요한 포기 정리만 |

공유 보스의 현재 라운드·handoff 정보도 기존 안전 경계와 함께 보존한다. 단순히 `pendingBattle=nil`이라는 이유로 아직 원자 처리 중인 보스/전투 상태를 자르지 않는다. 구현은 현 `DescribeHandoff/BuildRun` 등 필요한 도메인 변환을 재사용하고, 저장 제거와 전투 규칙 변경을 섞지 않는다. 현재 UI의 `DeferredTakeover/DeferredAcknowledgement`는 같은 접속의 요청 조율에 계속 사용할 수 있다. [C8][C11]

### 8.5 실제 인계의 순서 — prepare / commit / publish

**기존 계정 업무 직렬화 한 번 안에서 수행한다. 중첩 RunAccountOperation이나 별도 분산 잠금은 추가하지 않는다.**

1. §8.2 자격을 확인하고 source 런타임의 object identity·commandVersion 및 현재 영속 헤더 세대를 캡처한다. 전환 중에는 같은 판의 AUTO_STEP·수동 명령·Claim이 병행 변경되지 않도록 기존 직렬화와 로컬 준비 상태로 차단한다.
2. 기존 자동 원본을 먼저 수정하지 말고, detached 메모리 draft로 수동 wrapper와 필요한 변환을 준비한다. `autoMode/liveAuto`, pending action·미니게임·보스, 기록 보관 연결을 검증한다. 가방·XP·RNG를 새 생성/정산 함수로 다시 만들지 않는다.
3. 별도로 작은 영속 after-image를 만든다. PendingJobs의 대상 job 제거, ActiveRun 헤더 생성, 필요한 Characters 참가 제한, 기존 감사와 전환 identity를 하나의 기존 UoW에 포함한다. **Resources 차감·아이템/XP 지급은 인계 때문에 추가하지 않는다.**
4. 저장 직전 같은 엔티티/세대·Closing·수동 슬롯을 재검사한다. serialize 결과가 §8.3 허용 헤더인지 확인하고, 신형 session/checkpoint/replay 본문이 한 개라도 제출되면 실패시킨다. 구형·다른 job의 필요한 저장은 별도 이유로 분리한다.
5. 기존 native 원자 저장 경로로 한 번 제출한다. 예약→준비 같은 별도 중간 상태를 DB에 순서대로 쓰지 않는다. 성공 코드와 필요한 모든 성공 키를 기존 규칙으로 확인한다. 하나의 호출에는 여러 키와 감사 비용이 포함된다. [W3]
6. 성공 뒤 **추가 yield 없는 짧은 publish 구간**에서 runtime mode/수동 인덱스를 변경하고 자동 진행 인덱스를 제거한다. 기존 runId·입장비·누적 경제 상태는 동일하다. 런타임 이전이 확정되기 전 원본을 폐기하거나 old cache 제거 helper를 호출하지 않는다.
7. 지금 상태의 client-safe 수동 DTO를 반환한다. `liveAuto=false`, 동일 runId, 갱신된 명령 버전·현재 상태를 사용한다. durable marker만으로 수동 플레이 가능한 것처럼 응답하지 않는다. 이후 늦은 AUTO 요청은 새로운 step을 실행하지 않는다.
8. 실제 엔티티가 닫히는 중이면 수동 화면 활성화보다 §7 퇴장 처리로 넘긴다. 헤더 인계가 끝난 뒤 끊겼더라도 새 접속에서는 진행 판을 포기한다. 이미 확정된 정상 정산/최종 대기 결과는 예외로 보호한다.

**중요한 rollback 기준:** pending battle ACK가 이미 정상 처리된 뒤 인계를 준비했다면, 인계 거절로 ACK 이전 전투를 다시 실행하지 않는다. rollback 대상은 ‘인계 준비 직전 상태’이며, 정상 완료한 ACK와 실패한 인계를 서로 다른 결과로 기록한다.

### 8.6 실패·응답 유실·접속 종료 전이

| 실패 지점 | 서버 상태와 다음 처리 |
|---|---|
| 검증/메모리 변환/인계 헤더 준비 실패, native 미제출 | 영속 UoW와 인계 draft만 rollback. 원 자동 세션과 이미 적용된 ACK는 유지. 같은 접속에서 재시도 가능 |
| 저장이 확실히 적용되지 않은 거절 | 동일한 rollback. DB와 runtime을 자동 상태에 맞추며 새 입장·환불·부분 수동 전환 없음 |
| 제출 후 timeout/예외/nil·모순 ACK, 결과 불명 | 원본/draft를 안전하게 보유하고 기존 UnsafeSession 차단 유지. 임의로 자동 재개·수동 성공·포기 쓰기를 하지 않음. 기존 상태 확인 경로로 먼저 실제 헤더/영수증 확인 |
| 인계 저장 성공, publish 중 로컬 예외 | DB가 자동으로 되돌아간다고 가정하지 않음. 후속 게임 명령 차단. 같은 엔티티의 검증된 draft가 남으면 제한된 재publish만 검토; 없으면 진단 후 실제 종료/새 로드에서 포기. 전체 세션 재생성 금지 |
| publish 성공, 클라이언트 응답만 유실 | 동일 접속 재요청은 **현재 수동 runtime**을 반환. 전환 Transact 반복·입장 재차감·과거 응답으로 상태 회귀 없음 |
| native 제출 전 leave가 먼저 확정됨 | 인계 취소 후 원 AUTO 판을 0보상 포기 |
| native 제출 중 leave가 시작됨 | 기존 drain/Closing 순서를 유지. 확정 여부 확인 후 올바른 헤더의 판을 정리. 불명 결과를 보상 0이라는 이유로 덮어쓰지 않음 |
| 인계 성공 직후 또는 수동 진행 뒤 실제 재접속 | 새 플레이어 엔티티에 runtime 없음. MANUAL 헤더도 포기 처리, 0보상·입장비 미환불. 자동으로 돌리거나 recipe로 복구하지 않음 |

같은/다른 actionId의 전환 재시도, 늦은 AUTO_STEP/ACK/Claim, 먼저 끝난 수동 판의 옛 요청은 모두 같은 판 identity와 현재 mode/terminal 영수증으로 분기한다. 완료 후에는 완료 결과를 반환하거나 기존 종료 오류를 반환하며 게임 진행을 재개하지 않는다. 현재 수동 판에서 한 행동을 오래된 전환 응답으로 rollback하지 않는다.

### 8.7 파일·메서드별 구체 수정표

다음은 **향후 구현 대상**이며 이번 문서 개정에서 제품 코드를 바꾸지 않았다. 새 메서드 이름은 제안이며, 현존 메서드의 호출자를 명시적으로 연결한 뒤 도입한다.

| 파일·현존 지점 | 신형 분기의 수정 내용 | 유지·금지 조건 |
|---|---|---|
| `LiveAutoExplorationApplicationLogic.Execute` | `AUTO_LOAD/STEP/ACK/TAKEOVER`가 신형 runtime을 읽도록 분기. 전환 예약은 RAM에만; 대상 job이 없어졌으면 같은 접속의 수동 runtime/완료 결과로 중복 분기 | 신형에서 LoadSession/cold checkpoint/RecoverDeferredCargo 저장 호출 금지. 구형 분기는 유지 |
| 같은 파일 `TakeOver/BuildRun/MaterializeTakeoverProgression` | 신형의 prepare/헤더 commit/publish를 분리. 변환은 detached draft, 이미 획득한 가방/XP 보존. originMode와 실제 mode 구분 | 전체 `EncodeData(active)`를 영속 PayloadJson에 넣지 않음. 구형 호환 materializer를 신형 재추첨 수단으로 사용 금지 |
| `PlayerRunStateComponent`의 `GetData/CreateWorkingCopy/RestorePayload`, runtime 접근부 | 영속 얇은 헤더와 `_T.ephemeralRuns`를 분리. 실제 수동 명령·projection·claim은 서버 runtime 어댑터를 명시 호출 | 일반 RestorePayload의 캐시 초기화가 활성 run을 지우지 않음. validator 전체 완화 금지 |
| `PendingJobComponent`의 job 조회·Publish/InvalidateCheckpointSession | 신형 auto 인덱스는 runtime ID로만 관리; 성공 인계 때 대상 job/header만 이동 | 새 수동 runtime이 같은 원본을 사용하는데 기존 cache 삭제가 이를 지우면 안 됨. 다른 분대 보존 |
| `PlayerSaveCoordinatorComponent.IncludeBufferedExploration/PrepareInlineCheckpoints` | AUTO_TAKEOVER에서도 신형 전체 세션 강제 flush 제외. 작은 헤더/감사/필요한 Characters만 수집 | `CanUseSingleKeyBatch` 확대나 audit 제거로 원자성 우회 금지. 실제 키 수·bytes 계측 |
| `PersistenceUnitOfWorkLogic` 및 인계 application | 기존 영속 rollback은 재사용. 별도 인계 draft rollback/publish를 application에 집중 | 모든 UoW의 의미를 범용 ‘RAM transaction’으로 바꾸지 않음 |
| `ManualExplorationApplicationLogic`, `ExplorationSettlementApplicationLogic` | 전환된 동일 run의 runtime에서 수동 명령/최종 결과 사용. origin AUTO라도 현재 MANUAL 정산을 1회 수행 | auto Claim과 manual Claim으로 두 번 지급 금지. M/B/R 및 기존 정상 기록 계약 유지 |
| `GameRequestBridgeExplorationLogic.RequestManualCommand` | 기존 caller/run/version 경계 안에 mode 분기·옛 AUTO 재요청의 현재 수동 DTO 반환을 연결 | 새 원격 API·client-supplied 세션/보상·owner 우회 금지 [C12] |
| `LiveAutoExplorationUILogic.Send/Poll/HandleResult/RenderControls` | 요청 중/배틀 대기/전환 성공/종료를 구분. success 수신 후에만 AUTO 폴링 종료·수동 입력 활성화 | 예약 응답에서 수동으로 바꾸지 않음. 응답 유실은 같은 접속 조회; 늦은 응답의 version 회귀 거절 |
| 같은 UI `ResumeCommittedBattle`, bootstrap projection | 신형 재접속에는 옛 자동 화면 자동열기와 이어하기를 적용하지 않음. 구형 및 영속 최종 결과만 기존 분기 | 동일 접속의 화면 재진입과 새 접속 복구를 혼동하지 않음 |
| `PlayerBootstrapLogic.OnUserLeave`, `FlushOnLeave`, 신규 로드 정리 | AUTO/MANUAL을 같은 포기 정책으로 종료. in-flight 인계 outcome을 확인하고 해당 marker/대원 제한만 정리 | 같은 userId의 새 엔티티에 옛 callback/runtime를 적용하지 않음. 계정 일반 저장은 유지 |

### 8.8 전환 뒤 보존할 정상 기능

수동 전환은 현재 위치·체력·보급·가방·XP·부상·기믹/보스·RNG를 이어받고, 원래 허용된 다음 수동 입력부터 진행한다. 자동 구간의 이미 확인한 전투를 재생산하거나 중복 지급하지 않는다. 정상 완료 상세에는 필요한 자동 구간과 수동 구간의 실제 기록이 연결돼야 한다. 구형 자동 `autoBattleReplays=nil` 정리가 신형의 유일한 메모리 기록까지 없애면 안 된다.

기존 수동 제한이 있는 동안은 인계할 수 없고, 원 자동 분대의 대원을 인계 순간 다른 탐험이나 시설에 중복 투입할 수 없어야 한다. 인계 이후 auto 슬롯이 해제돼도 참가 중인 대원은 해당 runId로 계속 제한된다. 같은 접속의 다른 화면·우편·설정 등은 기존 정책으로 동작하되 진행 본문을 저장하지 않는다.

리그·대회는 원래 참가권·경기 결과·공유 데이터의 추가 요구를 분류한다. 신형을 검증한 일반 수동/live 자동만 먼저 적용하며, 구형 리그 판을 신형 수동으로 절반만 변환하지 않는다. 미지원 경로는 기존 경로를 통째로 유지하거나 서버에서 명시 거절하고 UI에도 이유를 표시한다. 그 비용을 신형 0쓰기 성과에 넣지 않는다.

### 8.9 전환 비용의 판정

단위는 **한 판의 실제 성공 전환당 하나의 헤더 인계 원자 커밋**이다. 재요청마다 커밋하는 구조는 실패다. 실패 시도·포기 정리·기존 완료 기록 보존 때문에 추가된 I/O는 숨기지 않는다.

```text
수동 계속 / 자동 계속: 일반 진행 SET = 0
자동 전환 예약:        SET = 0
실제 AUTO→MANUAL:      작은 헤더 이동 + 필요한 참가 제한 + 기존 감사
수동 전환 뒤 계속:     일반 진행 SET = 0
정상 종료 또는 포기:   해당 최종 업무의 실제 저장 비용
```

`HANDOFF_SET = 실제 배수 × Σ c(최종 PendingJobs/ActiveRun/필요한 Characters/감사 물리값)`으로 계산한다. 기존 layout에 합쳐지는 키는 실제 물리 값 기준으로 계산하고, 다른 분대/이력으로 큰 PendingJobs도 포함한다. **‘전환 1회’는 ‘1크레딧’도 ‘전체 세션을 한 번 저장’도 아니다.** 인계 전 과거 완료 기록 보존 helper가 쓰기를 발생시키면 그 출처와 비용도 별도 계상한다.

### 8.10 구현 완료 기준

일반 수동 시작·자동 끝까지 진행·자동→수동 뒤 정상 완료·각 단계의 실제 접속 종료를 모두 검증한다. 전환 버튼만 생기거나 정상 1회만 되는 상태는 완료가 아니다. 최소 보호 범위는 §12.4의 실패/ACK/재접속/경합과, 전환 전후 일반 진행 및 전환 페이로드에 full session 쓰기가 없다는 증거다. Frozen Recipe나 30초 checkpoint를 다시 넣어 실패를 해결하면 이 정책의 구현으로 인정하지 않는다.

## 9. 정상 기록과 기존 데이터의 수명

### 9.1 완료 기록 유지

정상 완료의 기존 요약·상세·리플레이 보관·조회와 R 압축은 유지한다. 이 개편은 ‘모든 기록 삭제’ 또는 ‘과거 상세를 seed로 재생성’하는 E/SD-REP 승인이 아니다. 완료 상세의 최종 snapshot은 메모리에서 만들며 J2/live prefix가 없어도 독립적으로 읽혀야 한다.

포기 판은 현재 존재하는 출정·포기 메타데이터와 감사만 남기는 기본안이다. 없는 가방/XP를 0% 적용했다며 가짜 전체 상세를 만들어 저장하지 않는다. 화면에는 `중도 종료 / 획득 보상 없음 / 입장 비용 미반환`을 명확히 표시한다. 이미 있던 과거 완료 상세는 소급 삭제하지 않는다.

### 9.2 reader-first 및 기존 판 보호

| 저장된 판 | 처리 |
|---|---|
| 구형 resumable 판 | 구형 reader·writer·복구/정산 계약 유지. 판이 끝날 때까지 적용 정책을 바꾸지 않음 |
| 신형 ACTIVE marker | 런타임이 있는 같은 접속에서만 진행. 새 접속에서는 검증 후 포기 |
| 신형 SETTLING/SETTLED | 완료 결과 복구만 허용, 던전 재개 금지 |
| 손상·알 수 없는 미래 형식 | fail-closed. 구형/새 판으로 추측하여 환불·지급·포기하지 않음 |

배포 순서: **신형 reader/validator/운영·backup/복구 지원 → writer off 상태 검증 → 지원 reader가 없는 구 서버가 신형 계정을 덮어쓰지 않는 전개 보장 → 검증된 모드의 신규 입장만 writer 활성화**. 신규 입장 플래그를 꺼도 기존 신형 판을 resumable로 바꾸거나 지원 reader를 제거하지 않는다.

이전 스키마로 binary rollback해서 신형 필드를 소실시키는 것을 롤백 성공으로 보지 않는다. 기존 구형 판·backup·불확실 참조·retention이 모두 해소됐다는 근거 전에는 J2/저널 reader나 물리 키를 일괄 삭제하지 않는다. 단순 나이·prefix 전수 삭제와 라이브 계정 전체 스캔을 새로 만들지 않는다.

## 10. 비용·성능 판정

### 10.1 기대 범위와 계산식

이전 고정 자동 표본은 J2 기준 64 SET / 진행 17 SET이었다. 기존 구간표의 출발 기준본은 6 SET이었다. **17+6=23 SET은 제거를 조사할 영역**이지 새 구현의 측정 절감이 아니다. [P1][P3]

```text
참고 산술: 64 - 17 - 6 = 41 SET  (약 35.94% 감소 영역)
새 실제 비용 = 같은 입력의 기준 비용
             - 실제로 사라진 진행·기준본 비용
             + 입장 marker/인계 헤더/정산 대기/포기 정리/호환 처리의 순증감
             + 기타 실제 변경 비용
```

> **정정 (2026-09-26, IC-01).** 위 `64 - 17 - 6 = 41`은 **조건부 참고 산술**이며 보장된 상한·최소 절감·assertion이 아니다. [Stage3 미완료 통합 검증 보완 계획서](DungeonExplorers_DB_Set_Stage3_Integration_Completion_Plan_20260926.md) §4.2에 따라, 스텁 기반 5대 흐름 수치(19→16 등)를 포함한 모든 이전 비용표는 허용 증거에서 제외되었다. 위 원문 수치는 역사적 기록으로만 보존하며, 실제 성공 경로를 연결한 뒤의 결과로만 갱신한다.

‘41 달성’을 테스트 assertion으로 고정하지 않는다. 이전 표본에 없는 수동·계정 성장·리그·재접속 비용을 같은 숫자로 예측하지 않는다. 정상 완료 상세 12 SET, 공유 출정 게시, 계정 Transact가 자동으로 모두 사라지는 것은 아니다. J2 절감과 새 진행 제거를 중복 차감하지 않는다.

SET은 최종 UTF-8 물리 값별 `max(1, ceil(bytes/4000))`에 실제 native 메서드 배수를 적용한다. Batch는 키별 합계, 필요한 Transact는 기존 2배 모델을 유지한다. 청크·marker·감사·영수증·후속 정리·실패 시도를 포함한다. GET/Delete/List/ListSorted는 별도로 기록한다. [W1][W3][W4]

### 10.2 비교할 실행

비교군은 **현재 실제 J2+B+M+R 상태 vs Ephemeral 후보** 두 개다. 30% salvage 또는 간격 60/90초 후보를 다시 끼워 넣지 않는다. 최신 작업트리와 과거 캡처의 차이는 분리하고 필요한 경로만 새로운 같은 입력으로 쌍 비교한다.

정상 완료에서는 같은 입력·명령·콘텐츠·RNG·보상/부상·공개 결과·완료 기록을 비교한다. 물리 저장, 이어하기 가능 표시, runtime/영속 version, lifecycle 표식 차이는 명시적 allowlist로 분리하며 13도메인 물리 JSON이 무조건 같아야 한다고 요구하지 않는다. 포기/재접속은 **정책상 달라져야 할 결과**를 새 oracle로 검증한다. 광범위 필드 제외로 손실을 숨기지 않는다.

정상 연속 3회, 성장 선택 뒤 다음 출정, 이력 교체 2회, 다분대, 긴 세션 및 반복 포기의 비용을 최소 대표 입력으로 확인한다. 자동만 완료한 경로와 자동→수동→완료 경로를 별도 trace로 가격 계산하며, 인계 비용을 자동만 진행한 표본의 절감에서 임의 누락하지 않는다. 긴 인위 입력은 메모리 상한·쓰기 누출 검사이며 정상 SET/min 분모로 사용하지 않는다.

### 10.3 합격 기준

| 구분 | 기준 |
|---|---|
| 정책 | 신형 진행 종료 시 0보상·입장비 미환불, 정상 정산은 원래 규칙, 재접속 이어하기 없음 |
| 진행 저장 | 일반 진행·인계 예약 SET/Update/Batch/Transact·Delete 0, 30초/5분/다른 업무를 통한 누출 0 |
| 인계 | 동일 접속만 허용, 성공 인계 헤더 커밋 1경계, 전체 세션·가방·XP 본문 쓰기 0. 중복은 추가 인계 커밋 0 |
| 안전성 | 이중 지급·무료 재입장·불확실 결과 덮어쓰기·확정 보상 손실·대원 영구 잠김·권한 우회 0 |
| 경제성 | 같은 정상 완료 입력의 전체 수명 비용 순감소. 감소량/예외 비용을 각각 공개하고 41을 강제하지 않음 |
| 응답성 | 인위적 대기 없음. 같은 환경 p95 증가 `max(기준 5%, 20ms)` 이내를 제안 기준으로 유지. 반복되는 추가 100ms 정지 없음 |
| 표본 한계 | 30개 미만 지연 표본은 LOW_SAMPLE. 강한 p95 일반화 금지 |
| 최종 목표 | 실제 정상 최속 반복 `<10 SET/user/min`은 독립 billing 검증 필요. 호스트 성공과 별도 |

입장/정산 비용이 집중돼 전체 목표가 남아도 진행 저장 제거의 효과를 무효로 만들지 않는다. 정책·구현·예산 목표 완료 상태를 각각 보고한다. 목표 미달이면 실제 잔여 병목에 한해 RH/BL을 후속 검토하며 자동으로 30초 저장을 되살리지 않는다.

## 11. 구현 단계와 변경 경계

**이번 요청은 계획서 개편이다.** 이후 사용자가 이 계획의 실행/구현을 지시하면 아래 관련 코드의 최소 변경과 선택 검증을 이어간다. 이미 확정된 0보상·미환불 정책을 다시 승인받지 않는다. 게시·실계정 쓰기·파괴적 시험은 별도 허용 없이 하지 않는다.

| 단계 | 구체 작업 | 주요 경계 |
|---|---|---|
| EP-C 계약·기준 | 실제 경로/형식/동결 상태 분류, terminal·소모·리그 예외 매핑 | 선행 state·현재 source manifest |
| EP-P1 입장·runtime 분리 | 신형 헤더·validator·입장 원자 저장·첫 행동 전 취소 정책·독립 runtime access | ManualExplorationApplicationLogic, PlayerRunStateComponent/Support, FacilityJobApplicationLogic, PendingJobComponent |
| EP-P2 진행 무저장 | 수동/자동 STEP·ACK, replay prepare, 30초/5분·다른 업무 수집 분기 | LiveAutoExplorationApplicationLogic, LiveExplorationCheckpointStorageLogic, ExplorationBattleReplayPersistenceLogic, PlayerSaveCoordinatorComponent, PersistenceUnitOfWorkLogic |
| EP-P3 정상 종료 | 런타임에서 정산, M/B 유지, 독립 archive, 필요 시 최종 대기 결과 | ExplorationSettlementApplicationLogic, SettlementLogic, AutoSnapshotRetentionLogic, RunHistory 경계 |
| EP-P4 포기·재접속 | 0지급 전용 종료, 동기 leave, 잔류 marker·참가 제한 정리, 늦은 요청 차단 | PlayerBootstrapLogic, 조정자, run-state/pending, 캐릭터 제한 조정 |
| EP-P5a 접속 중 인계 | §8.2~8.6의 runtime 단일 원본·배틀 예약·detached prepare·작은 헤더 commit·publish·실패 전이 | Execute/TakeOver, PlayerRunStateComponent, PendingJobs, 조정자/UoW |
| EP-P5b UI·호환 | 같은 접속 조회·성공 후 수동 입력 전환·재접속 이어하기 제거·legacy 공존 | bridge/projection, LiveAutoExplorationUILogic, 기존 UI builder, inspection/backup |
| EP-P6 계측·후속 | 같은 입력 전체 비용·실제 정상 UI/billing, 필요한 잔여 최적화만 선별 | 기존 scoped helper와 진단 로그 |

저장 경계의 분기는 공통 어댑터/정책에 집중한다. 콘텐츠마다 `if ephemeral then`을 퍼뜨리거나 전투 계산을 새로 복제하지 않는다. 미커밋 병행 파일은 내용·해시를 대조하고 상대 변경을 덮어쓰지 않는다. 구현을 바꾼 시점에만 GDD/Architecture/DB Table/StateMachine/UI 문구를 함께 고친다.

## 12. 선택 검증 사례

**아래 48개 고유 ID(기존 36개 + 전환 전용 12개)는 실행 계획이며 현재 PASS가 아니다.** 계약·문서 확인과 테스트를 구분한다. 하나 실행 → 결과 기록 → 실제 결함 최소 수정 → 그 사례 재확인 → 다음 순서다. 전체/core/그룹/무인수 릴리스 감사 반복은 금지한다. 상속·setUpClass·subprocess의 숨은 전체 실행도 점검한다.

### 12.1 계약과 비용: 7개

| ID | 입력·절차 | 완료 기준 |
|---|---|---|
| EP-C01 | 이번 사용자 정책을 모드·접속·terminal 상태표와 연결 | 승인 재요청 없음. 진행 종료/정산 대기/확정 완료 차이 명세 |
| EP-C02 | 현재 HEAD·관련 dirty·기존 증거·포트·loader/fixture 해시 고정 | J2/B/M/R 포함, 병행 변경 분리. 없는 3차 state/PASS를 만들지 않음 |
| EP-C03 | 수동·live 자동·첫 행동 전 취소·소모·성장대기·리그·인계 호출 추적 | 전체 write/read/권위 필드·terminal 대기 필요 경계·비대상 목록 |
| EP-C04 | 신형 헤더의 저장/런타임 DTO·validator·dirty/rollback 설계 검토 | 하나의 판 권위, 자료형/미래 형식 fail-closed, legacy와 신형 분기 명확 |
| EP-E01 | 같은 정상 자동 BOSS 입력의 baseline/candidate 전체 trace | 입장/진행/정산/archive/ACK/정리 전부 가격 계산. 순절감과 진행쓰기 0 |
| EP-E02 | 수동 전체·정상 연속·성장 선택·다분대·긴 입력 | M/R 포함 실제 합계, 이력 교체/메모리 상한·terminal 대기 비용. 숨은 재실행 없음 |
| EP-E03 | 입장 직후/중간/종료 경계 포기와 반복 재접속 | 입장비 소비·추가 정리 비용·보상 0, reconnect 무제한 쓰기/보상 재생 없음 |

### 12.2 핵심 보호: 19개

| ID | 최소 재현 절차 | 필수 결과 |
|---|---|---|
| EP-S01 | 입장 저장 전 validation/초기화 실패와 확정 거절 | 비용/헤더/대원 상태 전부 이전 상태, seed/맵 공개 없음 |
| EP-S02 | 입장 저장 성공 후 응답 유실, 같은 요청·새 요청·cold login | 이중 차감/무료 새 판 없음, 확인된 ACTIVE cold는 0보상 포기 |
| EP-S03 | 첫 행동 전 CANCEL_RUN/자동 취소/뒤로가기/종료 | 입장 확정 뒤 미환불. 실제 미진입 UI 취소는 과금하지 않음 |
| EP-S04 | 수동 이동·미니게임·드롭·XP·배틀 ACK를 30초 경계 너머 실행 | DB 쓰기 0, RAM version/중복·실패 rollback 및 서버 권한 유지 |
| EP-S05 | live 자동 STEP·배틀 ACK·대기/일반 조회, 긴 실행 | 초기/중간 checkpoint·journal/rebase 쓰기 0, 기존 게임 결과 동일 |
| EP-S06 | 진행 중 30초·5분 저장, 설정·우편·결제·운영 회수 | 자기 업무는 원자 저장, 신형 전체 상태/가방/XP serialize 0, 비선택 dirty 유지 |
| EP-S07 | 같은 접속 자동→수동, 여러 분대·기존 manual 동시 제한 | §12.4 EP-T02/T05/T12의 동일 입력 증거를 재사용. 같은 판/경제 상태·대원 제한·헤더 이동만 계상 |
| EP-S08 | ACTIVE 포기/퇴장 후 새 접속, 현재 RAM이 서버에 남은 경우 포함 | 재접속 세션 재사용 금지, 0보상·미환불·정확한 참가 제한 해제 |
| EP-S09 | 퇴장 호출 없이 RAM 폐기 후 bootstrap, 반복 bootstrap/UI 조회 | 유효 ACTIVE만 1회 정리, 정상 완료/다른 job 보호, 재정리 루프 없음 |
| EP-S10 | 마지막 전투/ACK/Claim/포기/leave 순서를 각각 교차 | 한 terminal outcome, 확정 패배/정산을 유리한 포기로 재분류하지 않음 |
| EP-S11 | 정상 정산 성공 후 ACK 유실·동일/다른 요청 ID·다음 판 후 옛 Claim | 원래 보상/부상/완료 결과 1회, 0보상 덮어쓰기 없음 |
| EP-S12 | 정산 submit 전 거절/후 예외·partial/nil/모순 ACK·1000005 | 확실한 거절 rollback, 불명은 차단·cold 확인. 재추첨/복수 grant 없음 |
| EP-S13 | 정상 종료 뒤 인벤토리 부족·성장 선택·영속 정산 대기 재접속 | 필요한 확정 최종 입력만 복구, 게임 이어하기 없음. 대기를 ACTIVE 포기로 삭제하지 않음 |
| EP-S14 | archive body만 성공·owner 실패·삭제 실패·응답 유실 | orphan은 보상 근거 아님, 참조 확정 전 삭제 없음, 독립 기록 retention 유지 |
| EP-S15 | marker/영수증/필수 도메인 읽기 실패·손상·미지원 버전 | 기본값 포기/환불/지급 금지, 제한 임의 해제 없음 |
| EP-S16 | 참가 제한 해제 저장 실패·응답 유실·다른 분대/시설 제한 동반 | 같은 run 제한만 원자 해제, 실패 중 새 출정 차단·재시도 후 정상 사용 |
| EP-S17 | 사용한 계정 소모품·유료 효과·기존 부상/운영 회수 후 포기 | 확정 비용/손실을 유지, 미정산 드롭 0, 추가 부상 임의 생성 없음 |
| EP-S18 | 같은 접속 캐시 miss·화면 재진입·가짜 종료/가짜 seed·옛 version 요청 | nil을 곧바로 포기로 처리하지 않음, 권한/속도/identity 검사 유지 |
| EP-S19 | leave 진행 중 계정 write/초기 로드·예외·기존 drain timeout | 새 명령 차단, 신형 진행 dump 없음, 다른 dirty 보존, 다음 load에서 상태별 안전 처리 |

### 12.3 정상 의미·호환·운영: 10개

| ID | 절차 | 판정 |
|---|---|---|
| EP-X01 | 정상 승리/탈출/패배 각각 baseline와 동일 입력·명령 비교 | 정상 보상·XP·부상·완료 기록·공개 결과 동일; 허용된 물리/수명주기 차이만 분리 |
| EP-X02 | 선택한 후보 하나의 자동·수동·다분대 연결 및 실제 허용 모드 | 전체 trace와 terminal 후속 의무 포함. 리그/오프라인 미전환 구분 |
| EP-X03 | 초반 획득→포기 반복, 부상 발생 전후 포기, 특수손실 뒤 종료 | 아이템/XP/무료 입장 이득 없음. 시간 절약·미정산 부상 소실 등 승인 정책의 전략적 차이는 기록 |
| EP-L01 | 구형 V1/V2/J2·기존 수동 기록 + 신형 ACTIVE/SETTLING 혼합 | 구형 판 원래 계약 유지, 신형은 분기된 reader, 손상은 fail-closed |
| EP-L02 | writer off·reader-first·구 서버 접근·자동→수동 후 재접속 | 신형 정책 고정, 구 reader overwrite 금지, resume fallback 없음 |
| EP-L03 | 정상 archive 조회·이력 교체·backup/inspection·retention | R 및 기존 기록 보존, 신형 진행 없음 표시, 무참조가 증명된 구 자료만 정리 |
| EP-N01 | 격리 Maker에서 정상 입장/진행/종료/퇴장/재접속 | 실제 로그·native 결과. 정상 UI Navigate 경로 사용, 모형을 native로 부르지 않음 |
| EP-N02 | 정상 조작의 입장·진행·전투 ACK·정산·메모리 peak 비교 | 인위 지연 없음, §10 응답성·표본 한계 표기 |
| EP-N03 | 게시 격리 계정에서 완전 사이클 ≥5회·연속 ≥10분의 billing | 실제 <10 목표와 모델을 분리. 같은 구간 user-minute/이동60초·집중도/배경 비용 포함 |
| EP-DOC01 | 구현 diff가 영향을 준 GDD·DB Table·상태표·UI·운영·재개문구 검토 | 신형 0보상/미환불/이어하기 없음과 구형 예외 일치. 완료하지 않은 배포·성능 미표시 |

### 12.4 접속 중 자동→수동 전환 전용: 12개

각 행은 독립 재개 단위다. 행 안의 실패 주입 셀은 원문/결과를 따로 남기고 실패한 셀만 재실행한다. EP-S07/S08/S10/S12/S18 등과 입력·의존 해시가 같으면 같은 실행 증거를 연결하며 테스트 개수를 부풀리지 않는다.

| ID | 구체 재현·주입 | 반드시 확인할 값/결과 |
|---|---|---|
| EP-T01 | 같은 엔티티 화면 재진입·요청 timeout과 실제 UserLeave→새 UserEnter를 각각 실행; 옛 callback을 새 엔티티에 전달 | 전자는 runtime 조회·전환 가능, 후자는 0보상·미환불·전환 불가. userId만 같다고 RAM 인계 없음 |
| EP-T02 | pending battle 없는 자동 중 인계→수동 1행동→정상 정산 | run/입장/정산 ID·HP·가방·XP·RNG·보스 상태 보존, 모드/버전만 허용 변경. 작은 헤더 1커밋·입장 추가0·단일 지급 |
| EP-T03 | 전투 시청 중 동일·다른 actionId 전환 요청 반복→옳은 ACK→늦은 중복 ACK | 예약 쓰기0, 배틀/XP/드롭 반영1회, 다음 AUTO_STEP 전에 한 번 인계. 예약 목록·영수증 무한 성장 없음 |
| EP-T04 | 전환 예약 후 마지막 전투가 정상 terminal로 끝남; 끝난 판에 TAKEOVER/Claim 경합 | 수동 판 생성0, 기존 정상 최종화/정산1회. 서버가 확정한 패배를 포기나 새 수동 상태로 덮지 않음 |
| EP-T05 | 수동 슬롯 점유 상태의 즉시 요청 및 전투 예약 후 다른 분대가 수동 슬롯 점유 | 인계 직전 재검사·거절, 원 자동 상태 정상 유지. 다른 판/시설 제한 해제0 |
| EP-T06 | detached 변환·헤더 생성·validator·세대 확인에 각각 예외; native 미제출 | 원 자동 run의 autoMode·가방·XP·RNG 불변, draft만 제거. RestorePayload가 활성 runtime를 삭제하지 않음 |
| EP-T07 | 마지막 ACK 처리 후 실제 인계 저장을 확실히 미적용 거절→같은 접속 재시도 | ACK 이전으로 rollback하지 않음. 자동 상태 유지·전투 재실행0·확정 인계1회, 실패 시도 비용 별도 |
| EP-T08 | 인계 submit 후 timeout/예외/nil·모순 ACK와 저장 old/new 상태 조합, post-commit publish 예외 | 불명 동안 자동·수동·추가 저장 차단. 실제 헤더/영수증 우선. full-session fallback·환불·보상0 |
| EP-T09 | 인계 commit/publish 성공 응답만 유실→같은/다른 actionId 재요청→수동 진행 뒤 늦은 AUTO_STEP/ACK/Claim | 현재 수동 runtime 반환, 추가 인계 커밋0, runtime version 회귀0, 자동 이중 진행/이중 정산0 |
| EP-T10 | leave를 인계 전/submit 중/commit 직후/publish 직후/수동 획득 뒤에 삽입, 이후 재접속 | 확정 완료·대기 제외 ACTIVE는 모두0보상·미환불. 해당 표식/대원 제한만 정리, 자동/수동 이어하기0 |
| EP-T11 | 가방/XP/맵/replay에 검출용 값 넣고 인계→30초/5분→설정/우편/다른 job 저장→backup | HANDOFF 모든 최종 물리값을 실제 decode해 헤더 허용 필드 검사. 진행 본문0·간접 serialize0·다른 dirty 정상 |
| EP-T12 | 긴 자동→수동 진행·이력 교체·성장 다음 출정, legacy/league 혼합·수동 슬롯 제한·writer off | 정상 기록에 자동·수동 구간 보존, 인계 이후 진행 쓰기0, 구형 계약 유지. 정상+전환+정리 총비용/메모리 peak 계측 |

위 ‘0건’은 관측한 테스트 범위의 합격 기준이지 모든 미래 공격이 불가능하다는 보증이 아니다. 금융·결제 보호를 이름만 남기고 통과시키지 않는다. 실제 포트에서 불가능한 partial Transact 등은 **호스트 반환 계약 교란 시험**으로 표기하며 플랫폼 원자성 결함을 관측했다고 주장하지 않는다.

## 13. 기존 계획 항목의 승계·중단

| 기존 항목 | v4.1 판정 | 처리 |
|---|---|---|
| CONT-01/02/03 | REUSE_OR_MERGE | EP-C02·계측 기준으로 승계. 기존 성공 원문 재사용 |
| CONT-04 J2 admission 추가 조사 | LEGACY_ONLY | 구형 지원을 실제 변경하는 경우만 필요 사례 실행. 신형 개발의 선행 조건 아님 |
| CONT-05/06 성장·수동 trace | MERGED | EP-E02/X01/X02로 미완료 이어가기 |
| CONT-07/08·SD-M | RETAINED | EP-C02/E/N/L로 계측 해석·전개 호환 승계 |
| RH / BL | DEFERRED_POST_EPHEMERAL | 정상 계정/이력 병목이 남을 때 후속. 기존 결과가 있다면 보존, 이번에 먼저 확대하지 않음 |
| J3 및 SD-REC 재시뮬레이션 복구 | SUPERSEDED_POLICY | 신형 세션 저장/이어하기 전제가 없어 중단. 경제성 실패로 쓰지 않음 |
| SD-T 종료 통합 | MERGED_TERMINAL | §6에 흡수. 기존 중간 세션 영속 응답을 유지하려는 추가 비용 실험은 실행하지 않음 |
| SD-K 전체 replay 결정성 | NOT_A_PREREQUISITE | 재생성 복구를 하지 않으므로 전면 결정성 사업을 차단 조건으로 만들지 않음. 정상 결과 동일성 검증은 유지 |
| 자동 Frozen Recipe·시간기반 오프라인·재접속 takeover | NOT_SELECTED_BY_USER | 두 모드 모두 Ephemeral 선택으로 제외. 같은 접속의 현재 RAM 인계만 구현 |
| v4.0 인계 owner 유지/이동의 비교 | RESOLVED_DESIGN | §8의 작은 헤더 원자 이동 한 가지 구현으로 고정, 전체 수동 세션 저장은 하지 않음 |
| SD-REP 상세 재생성 | OUT_OF_SCOPE | 정상 기록 유지. 별도 사용자 승인 없는 상세 폐기/seed 재생성 금지 |
| SD-ACK, SD-P, SD-G, SD-MAIL | DEFERRED_INDEPENDENT | 감사 생략·공개갱신·매칭·우편 정책을 이번 변경에 묶어 활성화하지 않음 |
| A2 감사 캡슐 / C2 / D2 / SD-D / 5분 계정 일괄 | CLOSED_INHERITED | 기존 판정 보존, RAM 정산 성공·다음 출정까지 지급 지연 없음 |

이번 정책으로 더는 필요 없는 검사를 성공이나 삭제로 처리하지 않는다. `SUPERSEDED_POLICY`와 이유·기존 ID를 남긴다. 구형 reader/영수증/retention 안전성 성공은 의존 파일/입력/해시가 유효한 범위에서 재사용한다.

## 14. 실행 도구와 실패 처리

기존 `credit_storage_prototype_capture.py`, `credit_tagged_storage_ports.py`와 해당 저장/정산 회귀를 우선 재사용한다. 새 형식 때문에 필요한 native API 연결은 격리 사본에서만 최소 보완하고 차이를 기록한다. 공용 포트 원본을 즉석 수정하거나 실제 정산을 성공 stub으로 바꾸지 않는다. 새로운 runner·EP 선택자는 현재 존재한다고 가정하지 않는다.

임시 runner가 필요하면 **제안 인터페이스**는 다음과 같다.

```text
ephemeral_case.py --root <frozen-root> --manifest <input.json>
                  --case <단일 EP-ID> --output <새 결과.json>
```

실제 선택자·설치법은 구현 시 `--help`/기존 도구 소스로 확인한다. 입력 해시 불일치·미정의 ID·출력 덮어쓰기·검사 0개를 거절해야 한다. native port가 0쓰기를 감시할 때는 기존 scoped 관측 경계에서 actual 요청을 센다. 전역 handle 재장식·중첩 계측·누적 dump 합산 금지.

실패는 PRODUCT_DEFECT, PROTOTYPE_DEFECT, HARNESS_CONTRACT, INPUT_DRIFT, ENV_UNAVAILABLE, POLICY_EXPECTED_DIFFERENCE로 분류한다. 정상 포기 시 구형보다 보상이 줄어든 것은 새 정책의 기대 차이지 하네스 실패가 아니다. 반대로 정상 완료 보상 차이는 바로 중단할 결함이다.

실환경 접근이 없으면 해당 native/billing 단계만 `BLOCKED_ENV`로 남기고 가능한 호스트 구현·선택 검증을 끝낸다. 실제 실행 환경이 필요한 때 제공된 connector/공식 MSW skill 경로를 먼저 확인한다. 도구가 보안상 차단한 요청을 다른 셸·wrapper·인코딩으로 우회하지 않는다.

Git commit/push/stash/reset/clean, unrelated dirty 삭제, 실계정 재화 주입, 공유 CSV/시뮬레이터 core/test/scenario 동결 위반, 마지막 전면 감사는 금지한다. 구현 승인 범위의 새 회귀는 필요한 파일만 tests/fixtures에 남기고 일회성 소스·반복 로그는 TEMP에 둔다.

## 15. 기록 위치와 증분 재개

후속 실행의 기본 상태 파일은 기존 목적지를 재사용한다.

`Docs/Operations/ReviewEvidence/2026-09-25/db-set-stage3/experiment-state.json`

날짜 폴더는 원 계획의 연속성 때문에 유지하며 실제 개정/실행 시각은 상태에 기록한다. **이번 문서 개편으로 위 상태 파일·테스트 결과를 생성한 것은 아니다.** 선행 두 실험 상태는 덮어쓰지 않는다. 구형 Stage3 상태가 발견되면 원본을 보존하고 version 승계 이력을 남긴 뒤 EP 큐로 전환한다.

대형 로그·캡처·사본: `%TEMP%/de-ephemeral-run-<unique-id>/`. 최종 요약·실제 재사용하는 근거만 ReviewEvidence에 선별한다. 새 날짜별 대형 폴더·_tmp probe를 프로젝트에 늘리지 않는다.

```json
{
  "schemaVersion": 2,
  "planVersion": "4.1",
  "planPath": "Docs/plan/DungeonExplorers_DB_Set_Optimization_Stage3_Plan_20260925.md",
  "policy": {
    "model": "EPHEMERAL_RUN",
    "status": "APPROVED_BY_USER",
    "approvedDateKst": "2026-09-26",
    "resume": false,
    "progressPersistence": false,
    "salvagePersistence": false,
    "disconnectRewardBp": 0,
    "refundAfterCommittedEntry": false,
    "normalSettlementRulesUnchanged": true,
    "committedSettlementPreserved": true,
    "manualDisconnectRewardBp": 0,
    "liveAutoDisconnectRewardBp": 0,
    "frozenRecipe": false,
    "offlineAutoProgress": false,
    "takeover": {
      "allowed": true,
      "continuousConnectionOnly": true,
      "afterReconnect": false,
      "runtimeTransfer": "CURRENT_MEMORY_NO_RESIMULATION",
      "durableTransfer": "SMALL_HEADER_ATOMIC_MOVE",
      "fullSessionPersistence": false,
      "battleBoundary": "AFTER_REQUIRED_ACK_IF_NONTERMINAL"
    }
  },
  "priorStateReadOnly": [
    "Docs/Operations/ReviewEvidence/2026-09-25/db-set-next-research/experiment-state.json",
    "Docs/Operations/ReviewEvidence/2026-09-25/db-set-optimization-experiment/experiment-state.json"
  ],
  "baseline": {"head": null, "overlayManifest": null, "capturePath": null, "captureSha256": null},
  "currentCaseId": "EP-C01",
  "cases": {},
  "legacyCases": {},
  "tracks": {
    "Ephemeral": "NOT_STARTED",
    "OnlineTakeover": "NOT_STARTED",
    "FrozenRecipe": "NOT_SELECTED_BY_USER",
    "RH": "DEFERRED_POST_EPHEMERAL",
    "BL": "DEFERRED_POST_EPHEMERAL",
    "J3": "SUPERSEDED_POLICY",
    "salvage30": "NOT_SELECTED",
    "SD-D": "CLOSED_INHERITED"
  },
  "modeCoverage": {"manual": "NOT_STARTED", "liveAuto": "NOT_STARTED", "onlineAutoToManual": "NOT_STARTED", "reconnectTakeover": "NOT_ALLOWED", "league": "CLASSIFY_FIRST", "offline": "OUT_OF_SCOPE"},
  "progressWriteProof": {"measured": false, "ordinaryProgressSet": null, "handoffReservationSet": null, "handoffFullSessionWrites": null, "handoffHeaderSet": null, "duplicateHandoffCommits": null},
  "deployment": {"productImplemented": false, "nativeIOVerified": false, "publishedBillingMeasured": false, "published": false},
  "budgetGoal": "UNMEASURED",
  "nextActions": ["EP-C01", "EP-C02", "EP-C03", "EP-C04"],
  "history": []
}
```

각 사례에는 source/fixture/flag 의존 해시, 실제 command/selector, process/session ID, submitted, 시작/종료, exitCode, 실제 assertion 수, stdout/stderr·로그 경로/해시, 비용 그룹, terminal state, equality allowlist, 미완료 정리 의무를 남긴다.

상태는 `PASS_REUSED`, `PASS_NEW`, `DESIGN_REVIEWED`, `NOT_RUN`, `RUNNING`, `NEEDS_RECHECK`, `FAIL_OPEN`, `BLOCKED_INPUT/ENV/CONCURRENT_EDIT`, `SUPERSEDED_POLICY`, `DEFERRED_POST_EPHEMERAL`을 구분한다. 정책 승인·문서 검증은 테스트 PASS로 합산하지 않는다. RUNNING이면 기존 프로세스와 출력부터 확인하고 무조건 재실행하지 않는다.

## 16. UI·문서 반영

신규 입장과 포기 안내의 기본 문구:

> 수동·자동 탐험 모두 진행은 저장되지 않으며 재접속으로 이어할 수 없습니다. 진행 중 포기하거나 접속이 종료되면 해당 탐험의 미정산 보상을 받지 못하며, 사용한 입장 에너지·티켓은 반환되지 않습니다. 자동 탐험 중 접속을 유지하고 있으면 수동으로 전환할 수 있습니다. 이미 정산이 확정된 결과는 유지됩니다.

신형 ACTIVE에 재접속 ‘이어하기 가능’·‘최근 체크포인트 복구’ 버튼을 표시하지 않는다. 같은 접속에서는 `수동 전환` → `현재 전투 종료 후 전환 예정` → `전환 처리 중` → `수동 조작` 상태를 구분한다. 예약 중 새 수동 입력을 열지 않고 성공 응답 이후에만 자동 폴링을 종료한다. 동일 접속의 화면 재진입은 유지하며, 실제 재접속에서는 `이전 탐험 종료 / 보상 없음 / 입장 비용 미반환`을 표시하고 옛 자동 job으로 전환 버튼을 다시 만들지 않는다. 이미 끝난 정산 대기와 포기를 다른 화면/메시지로 표시한다. 접속 종료를 무조건 사용자 고의라고 표현하지 않는다.

실제 구현을 수행할 때 아래 문서의 관련 식별자·행동 설명만 최신화한다.

- `Docs/GameDesignDocument.md`, `Docs/Architecture_Guide.md`, `Docs/StateMachine_Matrix.md`.
- `Docs/GDD_Appendices/02_DB_Table_Spec.md`, `10_Dungeon_Exploration_Details.md`, `17_Runtime_Implementation_Contract.md`, `18_Technical_Design_Document.md`의 현재 존재하는 대응 절.
- `Docs/Operations/DB_Optimization_Summary.md`의 **최신 결정/새 실행 결과만** 추가. 과거 J/J2 수치·실패 이유를 소급 수정하지 않음.

이번 계획서 작성만으로 현재 제품이 이미 0쓰기로 동작한다고 GDD를 고치지 않는다. MSW 책임 경계는 여전히 유지한다. 원 구조 개편안은 당시 제안의 근거로 보존하며, 본 문서의 명시적 새 사용자 결정이 신형 판 실행 정책의 우선 기준이다.

## 17. 실행 순서·완료 보고·다음 실행자 프롬프트

```text
EP-C01~04: 정책 인수·기준 고정·writer/reader/terminal 지도
  → EP-P1/P2: 입장·runtime 분리 및 신형 진행 무저장
  → EP-P5a: §8의 같은 접속 인계 / 작은 헤더 commit·RAM publish
  → EP-P3/P4: 정상 정산·포기·재접속 보호
  → EP-E01 및 영향을 받은 EP-S/EP-T 사례를 하나씩 실행/수정
  → EP-P5b + EP-E02/E03: 수동/자동/전환 UI·성장·반복 포기
  → EP-X01~03, EP-L01~03: 정상 결과·구형 공존·기록
  → 가능한 EP-N01~03 + EP-DOC01
  → 남은 비용을 보고 RH/BL의 재개 필요성만 선별
```

작성 시 상태: 정책 APPROVED_BY_USER, v4.1 문서 개편 완료, 제품·EP/EP-T 실험·native·billing 미실행. 48개 정의를 전부 재실행하는 체크리스트가 아니라 영향과 이미 있는 근거에 따라 실행하는 큐다. 안전성 때문에 반드시 필요한 새 경계의 검사는 생략하지 않는다.

완료 보고는 정책/격리 검증/제품 반영/일반 수동·live 자동·같은 접속 전환 적용 범위/구형 지원/native/billing/실제 배포를 별도로 표시한다. ‘호스트 진행쓰기 0’을 전체 계정 비용 0 또는 <10 달성이라고 쓰지 않는다. 제품 변경과 결과물의 실제 파일 목록을 명시하고 Git commit은 하지 않는다.

### 그대로 전달할 실행 프롬프트

```text
C:\DungeonExplorers에서
Docs/plan/DungeonExplorers_DB_Set_Optimization_Stage3_Plan_20260925.md v4.1을 기준으로 작업해라.

사용자는 수동/자동 모두 강제종료=포기(0보상, 입장비 반환 없음),
접속이 끊기지 않은 동안만 자동→수동 전환 가능을 확정했다.
재접속 이어하기/재접속 전환/자동 오프라인 진행/Frozen Recipe는 만들지 마라.
정책을 다시 질문하거나 30% salvage/주기 요약 저장을 주안으로 복원하지 마라.
이 프롬프트를 실제 구현 지시로 전달받았으면 이 계획의 관련 코드 최소 구현과 선택 검증을 진행한다.
문서만 수정하라는 요청이면 제품 구현을 시작하지 않는다.

먼저 §15 state, §17 진행표와 이전 db-set-next-research의 실제 증거를 읽어라.
J2/B/M/R과 병행 dirty 변경이 포함된 실제 기준을 고정하고, 없는 state/PASS를 만들지 마라.
기존 scoped tagged helper와 영향 없는 성공은 재사용하며 전역 handle 장식은 하지 마라.

목표는 일반 수동·live 자동의 신형 판에서 입장 확정 후 일반 진행의 DB 쓰기 0이다.
계정 dirty/우편/결제/소모/시설·리그의 필요한 저장까지 끄지 마라.
타이머만 끄거나 dirty를 버리지 말고 ActiveRun/PendingJobs의 영속 헤더와 runtime DTO를 분리해라.
입장 차감/marker/영수증은 원자 확정하고, 입장 후 첫 행동 전 취소도 미환불로 처리해라.

정상 승리·탈출·패배는 실제 서버 결과로 즉시 정산하고 M/B/R을 유지해라.
이미 확정된 지급과 영속 정산 대기는 연결 종료로 지우지 마라.
ACTIVE 신형만 새 접속에서 포기한다. 필수 로드 실패나 ACK 불명은 포기로 추정하지 마라.
가방/XP/전투를 새로 추첨하거나 seed로 이어하기를 재생성하지 마라.
완료 archive는 독립 저장을 유지하고, 없어질 live 참조를 남기지 마라.

UserLeaveEvent의 계정 저장은 유지하되 신형 진행 snapshot은 쓰지 마라.
대원 제한과 잔류 표식은 같은 run만 안전하게 정리하고, 실패 중 새 출정을 막아라.
자동→수동은 §8의 단일 수정안대로 같은 엔티티 수명·같은 판·같은 입장비를 유지해라.
전투 중에는 RAM 예약만 하고 올바른 ACK 후 미완료일 때 인계한다. terminal이면 원래 정산한다.
원 자동 상태를 먼저 수정/폐기하지 말고 detached draft와 작은 헤더 after-image를 준비해라.
PendingJobs→ActiveRun 헤더와 필요한 Characters/감사를 원자 커밋한 뒤 RAM mode를 publish해라.
전체 세션/가방/XP/replay를 전환 시 1회라도 DB에 저장하지 마라. 전환 호출 1회는 1크레딧이 아니다.
명백한 미적용 실패는 인계 직전으로 rollback하되 이미 처리한 전투 ACK를 되돌리지 마라.
불명 ACK는 차단·확인하고, 성공 응답 유실은 같은 접속의 현재 수동 상태를 반환해라.
늦은 AUTO_STEP/Claim과 새 접속으로 온 옛 요청은 판을 되살리거나 중복 정산하지 못하게 해라.
실제 접속 종료 뒤 MANUAL 표식이 남아도 포기이며, recipe/옛 메모리 복구는 금지다.
EP-T01~12와 EP-S의 중복 입력은 같은 증거를 재사용하고 전환 전후 쓰기 누출을 계측해라.
구형 저장 판은 원래 계약대로 끝내고 새 형식은 reader-first, writer-off rollback으로 보호해라.

실제 정상/포기 전체 비용과 예외 비용을 측정해라. 64→41은 참고 산술일 뿐 assertion이 아니다.
13.08 진행 지표를 전체 SET/min로 쓰지 마라. native/billing이 막혀도 가능한 호스트 작업은 완료해라.
RH/BL은 후속, J3/재시뮬레이션 복구는 정책 대체다. 구형 51개 감사를 모두 돌리지 마라.

한 사례씩 실행→기록→실패 분류→최소 수정→같은 사례 재검증 순으로 진행한다.
unrelated dirty·공용 증거·시뮬레이터 core/test/scenario·무관 CSV/UI는 건드리지 마라.
필요한 게임 UI/문서는 관련 구현과 같은 작업에서만 갱신하고 UI builder 규칙을 따른다.
Git commit/push/stash/reset/clean, 실계정 변경·게시·파괴적 시험은 하지 마라.
마지막 전체/core/그룹/릴리스 감사도 하지 마라.

종료 보고에는 실제 수정 파일, 새 PASS/재사용/정책 대체/차단/미실행, 일반 진행쓰기 0 증거,
전체 비용·native/billing 여부·모드별 적용 범위·reader-first 전개 상태를 구분해라.
```

## 18. 근거와 확인 한계

줄 번호는 이번 또는 선행 조회의 탐색 위치다. 실제 구현 전 현재 메서드와 의존 해시로 다시 대응한다. 과거 코드의 주석을 native 성공 증거로 삼지 않는다.

- [P1]: [후속 연구 상태](../Operations/ReviewEvidence/2026-09-25/db-set-next-research/experiment-state.json). J2-E01/E02, M/R, X-01~03.
- [P2]: [후속 결과 README](../Operations/ReviewEvidence/2026-09-25/db-set-next-research/README.md).
- [P3]: [DB 연구 요약](../Operations/DB_Optimization_Summary.md). §8의 65 SET 구간표와 후속 판정은 시간·범위를 구분한다.
- [P4]: [MSW 책임 경계](../Operations/MSW_Responsibility_Boundary.md).
- [C1]: [ManualExplorationApplicationLogic](../../RootDesk/MyDesk/Exploration/Application/ManualExplorationApplicationLogic.mlua). StartRun 44–149, ManualCommand의 CANCEL_RUN 229–244.
- [C2]: [PlayerRunStateComponent](../../RootDesk/MyDesk/Exploration/State/PlayerRunStateComponent.mlua). Hydrate/GetData/ValidatePayload 10–132, EncodeData/BuildClientData. 신형 헤더가 현재 validator에 바로 맞는다고 가정 금지.
- [C3]: [PlayerSaveCoordinatorComponent](../../RootDesk/MyDesk/Shared/Persistence/PlayerSaveCoordinatorComponent.mlua). SaveExplorationCheckpoint, IncludeBufferedExploration, FlushOnLeave, RunSerializedSave 285–305, PrepareInlineCheckpoints 330–365.
- [C4]: [PendingJobComponent](../../RootDesk/MyDesk/Exploration/State/PendingJobComponent.mlua). PrepareInlineCheckpointsForPersistence, PrepareSettledInline, PrepareInlineOverflow. [PersistenceUnitOfWorkLogic](../../RootDesk/MyDesk/Shared/Persistence/PersistenceUnitOfWorkLogic.mlua). CanBufferExploration/Commit 및 rollback.
- [C5]: [ExplorationSettlementApplicationLogic](../../RootDesk/MyDesk/Exploration/Application/ExplorationSettlementApplicationLogic.mlua). ClaimManual 201–335, ClaimAuto·ClaimAutoFinalizeResponse, archive/receipt 분기.
- [C6]: [AutoSnapshotRetentionLogic](../../RootDesk/MyDesk/Shared/Storage/AutoSnapshotRetentionLogic.mlua). SaveArchive/LoadArchive/DeleteArchive의 독립 기록과 기존 retention.
- [C7]: [SettlementLogic](../../RootDesk/MyDesk/Settlement/SettlementLogic.mlua), [DungeonExperienceLogic](../../RootDesk/MyDesk/Exploration/Domain/DungeonExperienceLogic.mlua). 0보상에서 정상 패배/기본 보상을 잘못 호출하지 않기 위한 조사 지점.
- [C8]: [LiveAutoExplorationApplicationLogic](../../RootDesk/MyDesk/Exploration/Application/LiveAutoExplorationApplicationLogic.mlua), [LiveExplorationCheckpointStorageLogic](../../RootDesk/MyDesk/Shared/Storage/LiveExplorationCheckpointStorageLogic.mlua). Initialize/Execute/TakeOver와 저장 전략.
- [C9]: [PlayerBootstrapLogic](../../RootDesk/MyDesk/Player/Application/PlayerBootstrapLogic.mlua). OnUserLeave 40–51. [FacilityJobApplicationLogic](../../RootDesk/MyDesk/Facility/Application/FacilityJobApplicationLogic.mlua). StartAutoExplorationMode·취소·ACK.
- [C10]: [credit_journal_lifecycle_probe.py](../../tools/msw/probes/credit_journal_lifecycle_probe.py). 75–80의 cycle/active/logicalSeconds 분리. [scoped tagged helper](../../tools/msw/probes/credit_tagged_storage_ports.py).
- [C11]: [LiveAutoExplorationUILogic](../../RootDesk/MyDesk/Exploration/Auto/UI/LiveAutoExplorationUILogic.mlua). ResumeCommittedBattle 47–72, Send/Poll/HandleResult 120–234의 기존 예약·ACK·화면 전환.
- [C12]: [GameRequestBridgeExplorationLogic](../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeExplorationLogic.mlua). RequestManualCommand 68–113의 caller/권한 검사와 AUTO_ 명령 분기.
- [P5]: [1차 계획](DungeonExplorers_DB_Set_Optimization_Experiment_Plan_20260925.md), [후속 계획](DungeonExplorers_DB_Set_Optimization_Next_Research_Plan_20260925.md), [구조 개편안 원본](DungeonExplorers_DB_Credit_Structural_Redesign_Plan_20260925.md). 과거 결론·다른 후보의 기록이며 본 v4.1 실행 큐를 대체하지 않는다.
- [W1]: [MSW 공식 Credit·용량 안내](https://maplestoryworlds-creators.nexon.com/ko/docs/?postId=1045). 2026-09-26 검색 본문에서 값별 4,000B·최소 1·UTF-8·공급표 확인. 직접 열기에는 본문이 일부 노출되지 않았으므로 확인한 검색 본문 범위와 기존 비용 모델을 구분한다.
- [W2]: [효과적으로 DataStorage 사용하기](https://maplestoryworlds-creators.nexon.com/ko/docs?postId=1073). 같은 날 검색 본문에서 UserLeaveEvent·재접속 순서·중첩 async 예외·긴 handler 한계 확인.
- [W3]: [GlobalDataStorage 공식 API](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/GlobalDataStorage), [UserDataStorage 공식 API](https://maplestoryworlds-creators.nexon.com/ko/apiReference/?postId=716). 검색 본문에서 공통 Transact 원자성·최대 20키 확인. 구현에서는 실제 UserDataStorage 계약/환경을 별도로 대조한다. 이 개정의 native 실행 근거는 아님.
- [W4]: [FunctionGroup 안내](https://maplestoryworlds-creators.nexon.com/ko/docs?postId=1044). 같은 날 검색 본문에서 Update/ByInfo/Batch/Transact 그룹 확인. Transact 2배는 선행 연구의 비용 규칙을 인수하며 실행 전 현재 공식 상세와 다시 맞춘다.
- **v4.1 공식 재확인 범위:** 2026-09-26 UserDataStorage 검색 본문에서 TransactSetByInfoAndWait의 결과·최대 20키·전체 성공/실패 계약을 확인했다. p1073/p1045 직접 열기에는 본문이 노출되지 않아 이번의 재검증 성공으로 세지 않고 v4.0 출처 기록을 보존한다. native 실행·현재 billing 검증은 수행하지 않았다.

**v4.1 실행 결론(2026-09-26):** 일반 정규 수동과 live 자동의 `EPHEMERAL_RUN_V1` thin header + same-connection RAM 모델을 로컬 구현했다. 일반 진행 저장과 auto 초기 checkpoint/archive writer는 focused host regression에서 0회였고, 같은 접속 AUTO→MANUAL은 전체 session 본문 없이 작은 header/Characters 원자 commit 1경계로 구현했다. ACTIVE 접속 종료는 0보상·미환불이며 cold login에서 진행을 복원하지 않고, 이미 terminal인 지급권만 exact settlement draft/완료 상태로 보존한다. writer flag는 reader-first를 위해 기본 OFF, 리그는 legacy 유지다. focused Stage3 회귀 12/12, 기존 takeover 4/4, settlement evidence 10/10, archive retry 12/12 PASS. J2 BOSS 64 SET 기준에서 직접 제거가 확인된 initial checkpoint 6 + live progress 17만 차감한 보수적 상한은 **≤41 SET/cycle**이며 integrated Stage3 full-flow/native billing 값으로 주장하지 않는다. 실제 `<10 SET/user/min`은 여전히 미측정이다. Frozen Recipe·벽시계 자동 진행·재접속 takeover·전체 세션 전환 저장은 제외 유지하며 RH/BL은 잔여 정산 병목의 다음 단계 후보로만 남긴다.
