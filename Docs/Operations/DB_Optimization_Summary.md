# MSW DataStorage 최적화 시도 총정리

작성 기준: **2026-09-26**. 2026-09-19부터 이어진 구현·검토 보고서, 고정 입력 비교, 후속 시제품과 현재 코드의 저장 플래그를 대조한 통합 문서다. 09-25까지의 J2/B/M/R 기록은 역사적 기준으로 보존하고, 09-26 Stage3 `EPHEMERAL_RUN_V1` 로컬 구현·선택 회귀 결과를 최신 상태로 덧붙인다. native Maker 과금 측정은 여전히 별도다.

빠른 참조: [주요 전후 수치](#3-주요-구현-단계와-전후-수치) · [적용한 최적화](#4-적용한-최적화의-내용) · [미채택 후보](#5-채택하지-않았거나-보류한-후보) · [검증 범위](#6-검증으로-확인한-것과-남은-것) · [남은 목표](#8-분당-10-set까지-남은-거리)

## 1. 현재 결론

- **목표:** 월드 기본 제공량에 의존하지 않고, **가장 빠른 정상 플레이의 출정 → 탐험 → 정산 → 확인 → 다음 출정 반복**에서 사용자당 Set 10크레딧/분 이하를 지향한다. 최초 요청의 10 미만 판정도 아직 통과하지 못했다. Get과 다른 비용 그룹은 각각 판정한다.
- **30초 체크포인트는 legacy/J2 경로에서 유지한다.** 60초 시험의 전체 Set 절감은 같은 반복 빈도에서 약 6~7%였고 Get 절감은 없어 간격 연장은 채택하지 않았다. Stage3 일반 정규 탐험은 별도 정책으로 ACTIVE 진행 자체를 영속화하지 않는다.
- **이미 적용한 주요 변경:** 서버 메모리 진행과 주기 체크포인트, 불변 입력·기록 분리, 무손실 압축, 정산과 사실 처리의 원자 저장 통합, live 저널, 작은 계정 도메인 두 묶음, 완료 상세의 태그 조회다.
- **J2 기준 BOSS 연결 표본:** 최종 J2 candidate는 **Set 64 / Get 62 / Delete 4 / ListSorted 3 / List 1**이고 live 진행은 Set 17이었다. Stage3 focused host regression은 초기 checkpoint/archive writer와 일반 `AUTO_STEP/ACK` 저장을 각각 0회로 확인했다. 기존 기준본의 초기 checkpoint 6 SET + live 진행 17 SET을 제거하고 나머지 비용을 모두 그대로 둔 보수적 합성 상한은 **64 - 6 - 17 = 41 SET/사이클**이다. 이는 새 integrated full-flow 실측값이 아니다.
- **분당 목표 달성은 미입증이다.** 위 합계는 호스트 비용 모델이다. 실제 최속 반복의 전체 시간과 플랫폼 과금 카운터를 함께 측정한 결과가 없다.
- 최신 Set 집중 연구에서는 계정 저장 교체와 전체 저널 공유를 더 시험했지만 **추가 제품 Set 절감은 0**이었다. 정상 입력에서의 잠재 절감보다 cold 조회 지연·성장·마이그레이션·복구 구현의 부담이 컸다.

여기서 *cold 조회*는 서버 메모리 캐시 없이 저장소에서 다시 읽는 조회다. *저널*은 저장된 기준본과 후속 변경 기록으로 상태를 복원하는 형식이며, 게임 행동을 다시 시뮬레이션하는 방식이 아니다.

### 유지하는 계약

게임성·보상·진행 속도·조작 반응·기록 내용을 줄이거나, 분당 수치를 맞추려고 대기 시간을 늘리지 않는다. 다음 보호를 유지한다.

- 서버 권위 검증, 계정 업무 직렬화, 필요한 원자 저장, 영수증·업무 ID 중복 지급 방지.
- 필수 데이터 로드 실패와 불확실한 저장 결과 이후의 저장 차단.
- Stage3 일반 정규 탐험은 서버 메모리 소실/접속 종료 후 같은 판을 이어하지 않는다. ACTIVE 판은 미정산 보상 0·입장비 미환불로 종료하고, 이미 terminal인 지급권만 exact settlement draft/완료 상태로 보존한다. legacy/J2 저장본·writer-off·리그는 마지막 성공 checkpoint 복구를 유지한다.
- 정상 퇴장은 `UserLeaveEvent`에서 terminal fence → 정상 정산 시도 → 남은 ACTIVE Ephemeral cleanup → 기존 dirty flush 순으로 처리한다.
- 구 저장 형식 읽기, 마이그레이션 원본, 감사 기록, 결제 영수증 보관.

서버·인스턴스·접속 소유권은 MSW에 맡긴다. 과거 보고서의 자체 계정 lease/TTL·세션 잠금 또는 플랫폼 내부 장애 재현 요구는 [2026-09-20 책임 경계](MSW_Responsibility_Boundary.md)가 우선한다. 해당 접근은 제거됐으며 다시 최적화 후보로 사용하지 않는다.

## 2. 수치를 읽는 기준

### 비용 모델

기존 비교는 [공식 크레딧 안내](https://maplestoryworlds-creators.nexon.com/ko/docs/?postId=1045)에 따라 다음을 구분했다. 이 문서 작성 자체에서 플랫폼 과금을 새로 측정하지 않았다.

| 항목 | 비교에 사용한 규칙 |
|---|---|
| Set / Get | 각각 별도 그룹. 분당 제공량 `100 + 동시 접속자 수 × 10` |
| Delete / ListSorted | 각각 별도 그룹. 분당 제공량 `50 + 동시 접속자 수 × 2` |
| List | 별도 그룹. 분당 제공량 `10 + 동시 접속자 수 × 2` |
| 값 크기 | Set/Get은 최종 UTF-8 값별 `max(1, ceil(bytes / 4000))`. 키·태그·버전 길이를 값 과금과 혼동하지 않음 |
| Batch | 여러 요청을 합쳐도 키별 비용이 사라지지 않음. 페이지·누락 키 조회 비용도 고려 |
| Transact | 해당 키들의 Batch 비용에 2배 적용. 필요한 원자성을 유지 |
| Delete | 최신 검토에서 공식 표의 요청당 1 규칙을 사용. 값 크기 비례라고 적힌 오래된 설명을 재사용하지 않음 |

**호출 횟수, 키 수, 크레딧은 서로 다르다.** 예를 들어 최신 완료 상세는 manifest와 본문 두 키를 쓰지만 12 Set다. 본문을 태그로 읽으면 호출 수가 같아도 Get 그룹 비용이 달라진다. 누적 크레딧 버퍼가 있어도 장기 사용량 목표 충족을 대신하지 않는다.

### 비교 범위

1. **호스트 회귀:** mLua 로직과 저장 포트에서 값·분기·실패 처리를 검사한 결과.
2. **호스트 비용 모델:** 실제 수집한 저장 값·키·호출에 공식 비용 규칙을 적용한 값.
3. **Maker 실행:** MSW의 실제 API·저장·게임 경로를 실행하고 로그로 확인한 범위.
4. **플랫폼 과금 측정:** 게시 환경 등의 실제 크레딧 사용량. 현재 분당 목표를 입증할 측정은 없다.

아래 전후 수치는 **각 행 안에서만 동일 조건 비교**다. 단계마다 코드·계정·명령 수·조회 범위가 달라, 서로 다른 행을 이어 누적 절감률을 만들면 안 된다. 특히 다음을 구분한다.

- 96 STEP·5 ACK의 124.8초 모형과, 60 STEP·6 ACK의 78초 모형은 다른 입력이다.
- 이 시간들은 출정부터 다음 출정까지의 실제 전체 시간이 아니다. `65 ÷ 78초`를 실제 분당 비용으로 사용하지 않는다.
- 실행 도구가 끝나는 데 걸린 호스트 벽시계 시간도 게임 시간으로 사용하지 않는다.
- 압축 바이트·물리 해시가 달라도 확정 논리 데이터는 같을 수 있다. 비교 대상은 계정·보상·기록·공개 응답·명령과 행동 시각이다.

## 3. 주요 구현 단계와 전후 수치

| 시점·변경 | 같은 입력에서 확인한 전후 | 측정 범위·주의 |
|---|---|---|
| 09-19 v4 별칭·제한된 단일 키 Batch | frozen 값 9,286→7,990 B, 3→2 Set. 허용된 4,000 B 이하 단일 키 확정 2→1 Set | 값 하나 또는 일부 저장 경계. 전체 사이클 절감률 아님 |
| 09-19 리플레이 불변 구간·중복 본문 제거 | 큰 동결 세션 387→127 Set, 205→159 Get. 작은 입력은 23→23 Set | 탐험 저장 부분집합. 출정 비용·계정 보상·사실 처리 제외 |
| 09-23 30초 체크포인트·고정 입력 분리 | 진행 **1,180→56 Set**, 연결 전체 **1,309→203 Set**, Get 164→162 | 96 STEP·5 ACK. 양쪽 모두 당시 현재 reader·출정·아카이브를 사용. 과거 Git 버전 전체 비교 아님 |
| 09-23 진행 기록 분리·정산 통합 | 진행 **56→44 Set**, 정산·사실 처리 **64→46 Set**, 최초 로그인 포함 **203→173 Set**, Get 162 유지, Delete 3→9 | 동일 96 STEP·5 ACK. 기록 분리의 정리 비용 증가도 포함 |
| 09-24 비용 도구 설정 정정 | 전체 **173→165**, 최초 로그인 제외 **136→128 Set** | 출정 압축 설정 누락을 고친 **측정 정정**. 제품 절감으로 계산하지 않음 |
| 09-24 계정·기록 코덱 | 진행 **44→38 Set**, 정산 **46→38 Set**, 반복 범위 **128→114 Set / 107→99 Get**, 최초 로그인 포함 **165→146 Set** | 같은 96 STEP·5 ACK 입력. Delete 9·ListSorted 3 유지 |
| 09-24 live 저널·독립 완료 패킷 | 진행 **37→18 Set**, 연결 **114→73 Set / 99→73 Get**, 완료 상세 cold **19→12 Get** | 이 단계는 60 STEP·6 ACK 입력. 위 행의 114와 같은 입력이라고 연결하지 않음 |
| 09-24 계정 두 묶음·PendingJobs 압축 | 계정 경계 **34→26 Set**, 연결 **73→65 Set**, Get 73 유지 | 계정 경계 -23.53%, 연결 표본 -10.96%. Delete 5·ListSorted 3 유지 |
| 09-25 완료 상세 태그 조회 | 연결 **65→65 Set / 73→62 Get**, List **0→1** | cold 상세는 **12 Get→1 Get+1 List**. Set 절감 없음 |
| 09-25 Set 집중 후속 연구 | 최종 고정본 **65 Set / 62 Get / 5 Delete / 3 ListSorted / 1 List** 재확인 | 추가 제품 저장 변경 없음. 후보의 잠재 절감을 실제 적용 수치에 넣지 않음 |

원본: [초기 구현][r01], [체크포인트][r07], [기록 분리][r08], [측정 정정][r09], [코덱][r11], [저널][r13], [계정 묶음][r16], [최신 후속 검토][r18].

## 4. 적용한 최적화의 내용

### 4.1 관측·불필요한 요청·공유 읽기

| 변경 | 적용 내용과 효과 | 보호·한계 |
|---|---|---|
| 저장 I/O 계측 | 값별 최종 바이트, 비용 그룹, Transact 배수, 시도·완료·실패·재시도·지연과 계정 활동을 수집 | 관측 때문에 DB 쓰기를 추가하지 않음. 누적 dump 중복 합산 방지. 실제 과금과 별도 |
| 소진 재시도 억제 | `1000005 ResourceExhausted`를 하위·상위에서 무의미하게 다시 호출하지 않음 | 일반 일시 장애·충돌의 제한된 재시도와 불확실한 저장 차단은 유지 |
| dirty/generation·확정된 무변경 처리 | 변경 도메인만 수집하고 빈 저장은 건너뜀. 성공한 키와 해당 저장 세대가 일치할 때만 dirty 해제 | 부분 성공·저장 중 새 변경을 잃지 않음. 이미 있는 no-op을 새 절감으로 세지 않음 |
| 개인 우편 조회 | 정상 빈 큐는 5초→30초. 알려진 배송 기한·처리 대기는 5초. 알림·우편함 조회 합치기, 같은 서버 신규 확정 배송 즉시 반영 | 60초 예시의 초기 조회 이후 반복 read 12→2. 전체 Get 감소율 아님. 실제 인스턴스 간 알림 유실·표시 지연은 별도 검증 범위 |
| 조회 시계 분리 | 조회 간격은 monotonic elapsed time, 예약·만료는 서버 UTC 사용 | UTC 급변으로 조회가 폭증·정지하던 문제 보완. stale 값을 지급 권위로 사용하지 않음 |
| LiveOps 조회 합치기 | 기존 5초 polling을 변경 알림 + 0.1초 병합 + 30초 보완 조회로 대체. 같은 revision 재구성 생략 | 알림은 권위 본문이 아님. 조회 실패·명시 Reload·실행 중 후속 알림 계약 유지. 전체 비용의 단독 절감률 미산출 |
| 제한된 단일 키 Batch | 영수증·감사 변경이 없고 허용된 한 키 업무에만 Transact 대신 Batch | Resources 설정, PendingJobs의 지정된 진행·설정·인계 사유만 대상. 다중 키·재화 지급 원자성은 유지 |
| 비용·고아 후보 조사 도구 | 오프라인 비용 용량 계산과 참조 inventory 제공 | 자동 삭제 권한이나 런타임 대기·진입 제한을 만들지 않음. 준비·불확실·읽기 중 참조를 보호 |

근거: [초기 구현][r01], [후보 결정][r03], [현재 구조 안내](../Architecture_Guide.md). 계정 기본 자동저장 **300초 dirty-only**와 탐험 체크포인트 **30초**는 별개다.

### 4.2 30초 메모리 진행·고정 입력·기록 분리

- 일반 수동 명령과 자동 STEP·전투 확인은 서버 메모리에서 처리하고 즉시 응답한다. 변경된 탐험을 30초마다 저장 시도한다.
- 출정 비용·종료·수동 전환·정산·영수증 확정은 필요한 시점에 저장한다. 다른 업무의 원자 저장에도 미저장 탐험 상태를 포함한다.
- 자동 탐험의 고정 입력을 별도 불변 본문으로 보관한다. 정확히 같은 필드만 생략하고, 변경 필드는 현재 상태에 남긴다. 최신 CSV나 시드로 재계산하지 않는다.
- 전투 리플레이·의사결정 기록·완료된 파티 전투를 불변 구간과 현재 꼬리로 나눈다. 작은 시작 기록은 inline에 남겨 새 키의 최소 비용을 피한다.
- 동일한 마지막 전투 본문은 재사용하되 복원 객체의 변경이 다른 기록으로 퍼지지 않게 독립 복원한다. 수동 전투 ACK만으로 이전 확정 체크포인트의 기록을 삭제하지 않는다.
- `LIVE_INLINE_V1/V2/V3`와 물리 참조를 함께 읽는다. 전체 PendingJobs의 다른 작업·영수증·JSON escape·Transact 배수까지 비교하여 inline 또는 외부 본문을 선택한다.
- 여러 inline 작업이 한도를 넘는 경우 필요한 큰 본문부터 외부화하는 partial-spill을 적용했다. 모든 inline 본문을 먼저 검증하고, 전체 owner 비용이 유리하다는 조건을 만족할 때만 일부를 inline에 남긴다. 패딩 입력의 절감률을 실제 플레이 평균으로 사용하지 않는다.
- 새 본문 준비 → 소유 데이터 확정 → 이전 본문 정리 순서를 유지한다. 제한된 청크 수를 넘기기 전에 새 기준본으로 정리한다.

초기 리플레이 분리 부분집합에서 큰 입력은 939→181 Set까지 줄었지만 작은 입력은 절감이 없었다. 30초 버퍼를 함께 도입한 별도 비교에서는 진행 Set 약 **95.3%**, 연결 경로 Set 약 **84.5%**가 감소했다. 서로 다른 실험의 감소량을 더하지 않는다. [초기 구현][r01] · [체크포인트][r07] · [기록 분리][r08]

### 4.3 무손실 코덱과 정산 저장 통합

- ActiveRun v4의 254개 필드 별칭을 사용한다. 기존 v2/v3 사전과 지문은 바꾸지 않는다. v5는 reader가 준비되어 있지만 **writer는 꺼져 있다**.
- ActiveRun·계정·기록에 기존 Packed8191 압축 엔진을 사용한다. 더 작은 바이트 수만으로 선택하지 않고, 실제 크레딧 구간이 낮아질 때 새 포장을 쓴다.
- 계정 압축 대상은 Inventory·Characters·AchievementProgress·PendingJobs다. JSON 필드·숫자 토큰·빈 객체/배열·알 수 없는 미래 필드의 보존 계약을 유지한다.
- 기록에는 반복 객체 모양과 문자열 사전을 사용하는 표현을 적용했다. 압축으로 본문이 작아진 뒤에도 구간 분리가 유효하도록 리플레이 기준을 16,000→12,000 B로 조정했다.
- 자동 정산과 퀘스트·업적 사실 처리를 같은 UoW 및 감사 경계에서 확정한다. 별도 `FACT_OUTBOX_DRAIN` 저장을 없애되 보상·사실·중복 방지는 유지한다.

Maker의 당시 값 예시는 Inventory 11,447→3,288 B, Characters 5,232→3,261 B, AchievementProgress 7,023→1,083 B였다. 기록 인코딩에는 약 154~189 ms가 관측돼 압축을 CPU 비용이 없는 작업으로 취급하지 않았다. [코덱 구현][r11] · [기록 분리][r08]

### 4.4 live 저널과 독립 완료 패킷

- 출발 동결 입력과 최초 세션을 한 기준본에 묶는다.
- 이후의 변경된 값과 새 기록을 사전에 등록해 확정한다. 삭제·배열 변경을 포함한 정확한 상태를 복원하며 재전투·재추첨하지 않는다.
- 진행 저널의 part/chunk는 최대 8 범위로 관리하고 한계 전에 새 기준본을 만든다. 용량 제한 때문에 기존 writer로 전환할 때도 출발 입력을 보존한다. 읽기·쓰기 실패를 성공 fallback으로 바꾸지 않는다.
- 완료 상세는 **독립 사전 패킷**으로 보관한다. live 저널의 전체 의존성을 장기 보관하는 후보는 적용하지 않았다.
- writer를 꺼도 이미 만들어진 저널과 구 형식 reader는 유지한다. 백업은 의존 그래프를 포함한다.

378초의 긴 진행 스트레스 입력에서는 진행 99→50 Set, 연결 176→105 Set였다. 이는 재정리 비용을 드러내려고 STEP 간격을 늘린 **시험 입력**이며, 제품 속도를 늦춘 결과나 최속 플레이의 분당 목표 통과 근거가 아니다. [저널 구현][r13]

### 4.5 계정 저장: 13 논리 도메인 → 10 물리 루트

| 물리 저장 위치 | 함께 담는 논리 도메인 |
|---|---|
| PlayerCore | PlayerCore + Resources |
| QuestProgress | QuestProgress + AchievementProgress + GameplayFactOutbox |
| 나머지 8개 | PendingJobs, ActiveRun, Inventory, Characters, RunHistory, League, GeneralMail, Squads 각각 유지 |

- 도메인 API·논리 schema·dirty generation은 유지한다. 선택되지 않은 묶음 구성원은 현재의 미확정 메모리가 아니라 **마지막 확정 원문**으로 합친다.
- ACK는 실제 저장한 논리 도메인·세대에만 적용한다. 손상된 묶음을 옛 독립 키나 기본값으로 대체하지 않는다.
- 이전 계정은 `account-bundle-20260924` 원본 보관을 먼저 수행한 뒤 두 루트를 원자 저장한다. writer 중단 시에도 묶음 reader를 유지한다.
- 로그인은 구 키 호환을 포함한 13개 주소를 조회한다. 물리 루트 10개라는 이유로 로그인 Get이 13→10으로 줄었다고 계산하지 않는다.

고정 표본의 계정 출정/정산/확인은 **6/24/4→6/16/4 Set**, 합계 **34→26**이었다. 이후에도 계정 경계가 가장 큰 비용이다. [계정 설계][r15] · [계정 구현][r16]

### 4.6 완료 상세 태그 조회

4,000 B를 넘는 새 압축 상세의 청크에 새 prefix를 native Tag로 기록한다. 값·키·빈 Version·게시 순서를 유지한다. manifest의 `taggedDetail=true`도 과금 구간을 높이지 않을 때만 넣는다.

- 정상 cold 조회: manifest Get + 해당 Tag의 List 한 페이지. 첫 표본 **12 Get→1 Get+1 List**.
- 저장은 **12 Set 유지**, 만료 정리도 **1 Get+2 Delete 유지**. 기존 상세를 소급 재작성하지 않는다.
- List 오류·불완전 인덱스·추가 페이지에는 같은 참조의 기존 Get 경로로 한 번 대체한다. 실패 시에는 List 시도 비용이 추가될 수 있다.
- 키·태그·버전·기록 신원을 검증한다. 손상·누락·중복 행에서 부분 상태를 정상 복원으로 받아들이지 않는다.

List의 사용자 증가분은 별도 **2/분**이다. Get 절감을 Set 절감으로 세거나 List를 무료로 세지 않는다. [후속 검토][r18]

### 4.7 비용 연구 중 함께 고친 안전성·검증 문제

이 항목들은 연구를 가능하게 하거나 기존 계약을 지킨 수정이며, 별도 Set 절감으로 집계하지 않는다.

- 자동 탐험 96단계 한계에서 마지막 완료·ACK 후 CLAIMABLE 전환을 막던 문제 수정. 단계 상한·RNG·보상은 유지.
- 완료 ACK 이후 상세 정리 참조가 사라지던 문제 수정. `AUTO_DETAIL_REF_V1`을 같은 ACK 저장에 넣고 원래 7일 만료 기한 유지. 참조 크기의 비용도 포함.
- 저널 표현 변경이 테이블 순회 순서에 영향을 줘도 부상 정산 보고서가 같도록 순서를 고정했다. 부상 결과와 적용 완료 표식은 유지.
- 실제 13도메인 로그인·정산·퇴장·cold 복원 하네스 연결, 이동된 코드의 로더 의존성 보완.
- 요청한 저장 주기가 실제 실행됐는지 확인하는 검사, 후속 탐험의 공통 시작 계정·RNG/GUID 고정, 누락된 List 집계 보완.
- Maker 검증을 막던 호출 인자·문법의 최소 호환 보정. 병행 중인 다른 콘텐츠 변경은 DB 절감 성과로 세지 않음.

근거: [Resume4][r04], [Resume5][r05], [후속 검토][r18].

## 5. 채택하지 않았거나 보류한 후보

### 5.1 계정 묶음·변경분·저장 위치 교체

| 후보 | 실제 확인한 범위·수치 | 판정과 재개 조건 |
|---|---|---|
| 계정 전체를 한 값으로 합침 | 작은 표본에서도 출정 6→10 Set, 확인 4→10 Set | 자주 바뀌는 작은 도메인이 큰 전체 계정을 다시 쓰므로 미채택 |
| 재화·Characters·Inventory를 큰 묶음으로 저장 | 출정 묶음 8,817 B, 출정 6→10 Set | 작은 업무의 쓰기 증폭으로 미채택 |
| PlayerCore·Resources·PendingJobs | 초기 첫 사이클 73→61 Set 가능. 후속 두 탐험·치료의 계정 경계는 81→75 | 보관 참조 12개에서 묶음 4,012 B/2 Set vs 별도 압축 PendingJobs 2,649 B/1 Set. 100개에서도 역전. 성장 반례 때문에 미채택 |
| RunHistory를 Core 또는 Quest 묶음에 추가 | 후속 Quest 묶음은 계정 경계 81→79 Set | 2 Set 이득에 비해 누적 이력 재저장·호환 부담이 큼 |
| 추가 묶음 조합 | Characters+Inventory 85, Characters+Squads 89, 두 기존 묶음 통합 83 Set; 기준 81 | 다른 조합은 81로 절감 없음. 값의 합계와 반복 저장 횟수를 함께 보면 이득 없음 |
| 계정 기준본 + 업무별 변경분 체인 | 두 탐험·정상 치료의 19개 경계: 기존 **81 Set**. 교체형 8 KB/16확정은 **88+최종 재정리 6=94**, 16/32 KB는 **114**. append형은 **87+14=101** | 변경분 자체만 작음. 반복 참조·기준본 재정리·삭제를 합치면 증가. cold Get도 증가. 경제성 단계에서 탈락 |
| 유리한 때만 전체 기준본, 나머지는 고정 키 덮어쓰기 | 예비 **81→71 Set** | 필수 덮어쓰기 키 누락을 오래된 기준본으로 받아들이는 반례. 참조를 매번 확정하면 90, 고정 슬롯을 먼저 만들면 최소 91 Set. 원본 백업은 별도여서 미채택 |
| 위 고정 키 구조에 Tag 세대 사용 | 합성 미래 필드 PendingJobs **8,000→8,014 B**, checkpoint **2→3 Set** | Tag 조회만으로 필수 참조·형식 메타데이터 비용을 없앨 수 없음. 성장·복구 전체 입증 필요 |
| **완전한 현재 참조 + 변경 도메인의 불변 전체 본문** | 기존 81→개별 본문 67, 같은 업무 본문 묶음 **65**, Core도 inline이면 69 Set. 추가 Delete 각각 9/5/3 | 변경분 체인의 강제 재정리 비용을 피한 다른 설계. 그러나 새 어댑터·마이그레이션·불확실 저장·영수증·정리 복구 미통합. 약 10% 전체 잠재 절감에 비해 공통 저장 교체 부담이 커 미채택 |

마지막 후보의 별도 재생 시계 입력은 18개 계정 경계에서 **80→64 Set**, 추가 Delete 5였다. cold Get은 상태에 따라 기존 10~11, 후보 9~11이며 두 번째 진행 중에는 **10→11**이었다. 참조를 먼저 읽고 본문을 읽는 의존 단계도 생긴다.

전체 두 표본 162에서 계정 절감 16을 빼는 **146 Set(-9.88%)는 산술 추정**이다. 제품 통합 실행값이 아니며 초기 마이그레이션 원본·참조 게시 비용도 완성하지 않았다. 합성 성장 입력을 실제 장기 육성 계정으로 부르지 않는다. [계정 설계][r15] · [변경분 시제품][r17] · [후속 검토][r18]

### 5.2 진행 기록과 완료 상세 공유

| 후보 | 비용·성능 결과 | 미채택 이유 |
|---|---|---|
| 진행 중 기록을 더 분리하여 완료 상세와 공유 | 기존 관련 **36 Set**, cold **12 Get**. 후보별 **36/15**, **36/21**, **37/14**의 Set/Get | 정산 때 줄인 쓰기만큼 진행 중 쓰기·의존 조회가 생김. Set 이득 없이 Get 증가 |
| 기존 **전체 live 저널**을 완료 상세에서 참조하고 Tag로 조회 | 완료 쓰기 **12→3 Set**, 두 번째 **14→3**. 만료 Get **1→3**. 진행+완료 Delete **7→6**, **8→7** | 진행 추가 쓰기는 피했지만 보관량 **42,047→80,236 B**, **48,564→115,269 B**. cold CPU **1,083→1,222 ms**, **596→2,006 ms**로 증가 |
| 전체 공유의 읽기 전용 사전 | Maker CPU의 유효한 한 쌍: 독립 **536 ms**, 기존 공유 3,422 ms, 개선 공유 **1,035 ms** | 공유 내부 비용은 줄었지만 독립 본문보다 느림. 보관량·참조 소유권·정리 문제도 남음 |
| 전체 공유의 인코딩 노드를 보관하고 마지막 값만 복원 | Maker CPU: 독립 **568 ms**, 후보 **1,442 ms** | 값은 같았지만 속도 이득 없음. 저장 I/O·어댑터 통합 없이 중단 |
| 완료 본문을 manifest 없이 완료 키에 직접 저장 | 낙관적 모델 **12→11 Set**, cold **12→11 Get**, Delete **2→1** | 정리 때 본문 신원·의존성을 읽어야 하므로 만료 Get **1→11**. cold+만료 합계 **13→22 Get**로 증가 |

전체 저널 공유의 cold `12/14 Get→3 Get+1 List`는 태그 도입 전 독립 상세와의 비교였다. **현재 적용한 독립 태그 조회와 비교하면 `1 Get+1 List→3 Get+1 List`로 증가**한다. 조회 개선을 두 번 계산하지 않는다.

첫 공유 후보의 압축 패킷 142개 왕복·반복 비교, 후속 읽기 전용 디코더의 6개 패킷 동등성은 **표현 검증**이다. 제품 저장·ACK 소유권 이전·부분 저장·재접속 안전성을 통합 검증한 것이 아니다. 모든 공유 설계가 불가능하다고 일반화하지 않는다. [변경분·공유 시제품][r17] · [후속 검토][r18]

### 5.3 압축·표현·기준본 후보

| 후보 | 확인한 결과 | 판정 |
|---|---|---|
| ActiveRun v5 별칭 | 갱신된 injury 입력에서 v4 8,110 B→v5 7,891 B, 3→2 Set | reader 준비, writer off. 전체 계정 연결·native 적용 근거를 단일 값 감소로 대체하지 않음 |
| 초기 LZSS 4,095/8,191 window 시제품 | v4 별칭 이후 별도로 표현·복원 가능성 검토 | 당시 canonical/schema·복원·복잡도에 비해 근거가 부족해 미채택. 이후 검증해 적용한 bounded Packed8191 전체를 불가능하다고 판정한 기록이 아님 |
| 출발 frozen 참조 재사용 초기안 | 작은 입력에서 owner 비용 감소 가능, cold 추가 Get 1 | 당시 참조 수명·백업·hotfix 정확 복원 미해결로 보류. 이후 적용된 고정 입력 분리·출발 기준본 통합과 구분 |
| 행 afterimage·actor template·바이너리 트리 | 250개 표현 왕복. JSON shape+기존 압축의 기록 22→16 Set에 비해 binary는 14 Set | JSON shape는 후속 채택. binary의 추가 2 Set는 새 decoder·CPU·확장 부담 대비 작아 미채택 |
| 매번 리플레이 tail 분리 | 일부 본문 5→3 또는 3→2 Set | 참조·cold·최대 청크·재정리 전체 비용을 포함한 일반적 이득 미입증 |
| 이전 checkpoint patch·초기 기준본 누적 | patch 본문+기록만 25 Set, 초기 기준본 누적은 32 또는 29 Set | owner·기준본·재정리를 빼도 목표에 부족. 해당 표현 미채택; 이후 bounded 저널은 별도 구현·비교 |
| 반감 구조의 여러 아이디어 합산 | 당시 가상 전체 **114→59 Set** | 출발 입력 통합·저널·공유 완료·계정 묶음의 부분 추정을 합친 수치. 통합 실행·실제 달성값 아님 |
| 행 차이·열 배치·정수 가변 길이·사전 임계값·짧은 참조·숫자 템플릿 | 초기 8개 패킷에서 일부 바이트 감소. 후속 사전 임계값 후보는 관련 31 Set→31 또는 32 | 내부 payload 감소와 전체 과금을 구분. 참조·확장 한도·CPU 부담까지 유리한 조합을 입증하지 못함 |
| LZ 검색 후보 확대·다른 해시 | 검색 4→16 등에서 바이트 감소. 큰 탐색은 비교 연산 상한에 도달해 비압축 fallback | 상한을 올려 억지로 압축률을 얻지 않음. 기존 bounded Packed8191 채택과 이후 탐색 확대의 미채택은 별개 |
| 4바이트 접두사·해시 251 | 첫 연결 표본 **65→64 Set / 73→72 Get** | 성장 확장 Characters **3,949→4,049 B**, 1→2 Set. Transact이면 2→4. 작은 첫 입력만 유리해 미채택 |
| 완료 기록 열 방향 압축 | 본문 **42,047→39,563 B**, 11→10 Set | 진행 비용 동일. 1 Set 이득에 비해 새 표식·형식·decoder·한도·배포 호환 부담이 큼 |
| **새 bounded LZ/Huffman + 기존 압축 중 선택** | 첫 **65→58 Set**, 후속 탐험·치료 **97→86**, 두 표본 **162→144(-11.11%)** | 두 압축 계산, native CPU·저장 지연, 새 형식 유지보수 부담. 조작·저장 쾌적함을 유지하는 통합안 미입증 |
| 작은 마지막 ACK만 inline 저장 | 당시 본문 438 B와 PendingJobs 2,459 B 조합의 1 Set 가능성 | 분석 수준. 전체 선택 규칙·실패 복구 시제품 없이 적용하지 않음 |

작은 native codec 시험의 성공을 큰 입력 성공으로 확대하지 않았다. 초기 14,835 B 시험은 시작 로그만 있고 encode 완료가 없어 통과로 세지 않았다. 새 LZ/Huffman의 실제 패킷 28개, 경계·Unicode·확장 29개, 손상 237개 검사는 새 저장 프로토콜의 native 안전성 통과가 아니다. [재설계 가능성][r09] · [다음 최적화][r10] · [반감 구조][r12] · [10 미만 후속][r14] · [최신 검토][r18]

### 5.4 저장 간격 30·45·60·90초

아래는 **태그 조회 적용 전** 같은 입력의 호스트 비교다. 두 번째 표본은 공통 완료 계정에서 정상 중상 치료 2건을 거친다. 두 표본은 cold 조회 범위가 달라 회당 비용을 서로 비교하지 않는다.

| 주기 | 첫 BOSS Set / Get / Delete / ListSorted | 그중 진행 Set | 후속 탐험·치료 Set / Get / Delete / ListSorted |
|---|---|---:|---|
| **30초, 제품 유지** | **65 / 73 / 5 / 3** | **18** | **97 / 29 / 6 / 3** |
| 45초 시험 | 63 / 73 / 4 / 3 | 16 | 91 / 29 / 4 / 3 |
| 60초 시험 | 61 / 73 / 4 / 3 | 14 | 90 / 29 / 4 / 3 |
| 90초 시험 | 59 / 73 / 3 / 3 | 12 | 87 / 29 / 3 / 3 |

60초 재시험에서는 타이머 위상과 후속 응답·행동 시각까지 비교했다.

| 같은 반복 빈도에서 30→60초 | 전체 Set 감소율 |
|---|---:|
| 첫 BOSS, 출정 시 타이머 경과 0초: 65→61 | 6.15% |
| 첫 BOSS, 경과 15초: 67→63 | 5.97% |
| 공통 완료 상태 이후 정상 치료·두 번째 BOSS: 97→90 | 7.22% |
| 첫 0초 표본+두 번째 표본 각 1회: 162→151 | **6.79%** |

전체 시간 T가 같다는 조건에서 상대 절감률 `1 - C60/C30`을 계산한 것이다. 절대 분당 과금을 측정한 것은 아니다. 진행 저장만 보면 약 20~25% 감소하지만, 첫 15초 위상에서는 가장 비싼 연속 60초 구간이 **15→16 Set**로 증가했다. 출정·정산·기록 비용이 남기 때문에 주기를 두 배로 늘려도 전체 비용이 반감되지 않는다.

**최종 결정은 30초 유지다.** 사용자가 효과에 따른 변경 판단을 위임한 뒤 내려진 결정이며, 추가 승인 대기 상태가 아니다. 90초 진행 구간만의 9.23 Set/분을 전체 목표 통과로 사용하지 않는다. [후속 검토][r18]

### 5.5 계약상 선택하지 않은 방향

- 클라이언트에 보상·재화 권위 이전, 기록 축소, 서버 장애 시 탐험 자체 소실.
- 자체 계정 lease/TTL·접속 토큰·서버 장애 판정·강제 인계·수동 잠금 해제.
- 감사·영수증 생략, 필요한 Transact 제거, 필수 데이터 실패를 기본값으로 대체.
- 알 수 없는 고아를 나이만 보고 자동 삭제, 무제한 캐시, stale 값을 지급 권위로 인정.
- 크레딧 조정기로 정상 행동을 늦추거나 강제 대기·입장 제한을 걸어 분당 수치를 낮추는 방법.

이 항목들은 경제성 실험 실패와 구분한다. 현재 게임·안전 계약의 변경이므로 기존 허용 범위에서 적용할 최적화가 아니다.

## 6. 검증으로 확인한 것과 남은 것

### 확인한 근거의 범위

| 단계 | 호스트에서 확인한 대표 범위 | Maker에서 당시 확인한 범위 |
|---|---|---|
| 30초 체크포인트 | 무저장 일반 진행, 중복 요청, 메모리 폐기 후 이어하기, ACK, 실패·불확실성, 다른 업무 저장, 인계·정리 참조 | 실제 AUTO 출정·진행·주기 저장·종료·정산·확인, 다음 Play 13도메인 로드, 압축 아카이브 저장/조회/삭제 |
| 기록·정산 통합 | 관련 163개 검사 기록, 확정 논리 값·공개 응답·행동 시각 동등성 | 같은 job의 재시작 진행, 정산·사실 통합 로그, 중복 요청, JSON 저장 계약에 맞춘 cold 복원 |
| 계정·기록 코덱 | 관련 58개 검사 기록, 구 형식·손상·논리 동등성 | 실제 값의 압축·decode, 임시 체크포인트 저장/조회/삭제 |
| live 저널 | 저널·코덱·버퍼·아카이브 신원·순서 회귀, 긴 입력의 재정리 비용 | 실제 초기화/진행/저장/cold 복원 및 독립 완료 상세 저장/조회/삭제. 임시 키 사용 |
| 계정 묶음 | 신규 18개 검사, 관련 137개 중 135개 통과·2개 실패 기록 | 원본 29키 보관, 두 루트 원자 마이그레이션, 13도메인 로드, 운영 조회·압축된 native Transact |
| 태그 조회 | 해당 저장 회귀 34개. 부분 성공·거짓 성공 키·응답 유실·누락·손상·중복 행·삭제 실패 재시도 | 고정 BOSS 상세의 별도 키에서 실제 SaveArchive→LoadArchive→DeleteArchive, 값 일치와 그룹별 관측 |
| 최신 계정 참조·공유 decoder | 정상 입력의 비용·표현 왕복과 제한된 동등성 | 공유 decoder CPU·값 동등성. 새 계정 저장 어댑터의 native 안전성 검증은 없음 |

과거 검사의 개수를 합쳐 현재 전체 PASS 수로 만들지 않는다. 마지막 태그 조회 시간 표본 858→783 ms도 한 번의 native 관측이며 일반적인 지연 보장이 아니다.

### 실패·미완료를 보존한 항목

- 초기 전체 검사 104/105 또는 108/109, 체크포인트 단계 169/205, 코덱 단계 후속 176/209 등의 기록이 있다. 시점·목록·입력이 달라 **현재 전체 회귀 통과로 승격하지 않는다**. 일부 실행은 입력 변경·시간 제한·하네스 의존성 누락이 있었고, 모두 기존 문제라고 확정하지 않았다.
- 태그 단계의 `credit_connected_settlement_regression.py`는 고정본의 writer off/on 양쪽 모두 subset cold 입력의 `appliedOps` 필드 유무 차이로 setup에서 중단됐다(각 0 tests). 정상 BOSS 연결 비교·어댑터 회귀·Maker 상세 저장 경로와 별도다.
- 60초를 요청했지만 준비 순서 오류로 실제 30초를 실행한 108→108·116→116, GUID 소비가 다음 탐험 입력을 바꾼 후속 86/86/73 결과는 제외했다. 요청 주기와 공통 시작 입력 검사를 추가했다.
- 전체 저널 공유의 JSON 정규화 누락으로 불일치한 최초 입력은 제외했다. native 한 콜백의 반복 시험이 10초 제한으로 중단된 결과도 반복 통과로 세지 않았다.
- `execute_script`의 `ok`, 오래된 build/runtime Error 0, 단순 압축 왕복은 이번 저장 후보의 정상 게임 실행 증거가 아니다.
- 플랫폼 내부 서버 장애를 강제 재현하지 않았다. 프로젝트의 메모리 소실·저장 실패·복원 경로 시험과 MSW의 수명주기 보장을 구분한다. 플랫폼 내부 장애 재현을 모든 변경의 추가 출시 필수조건으로 두지 않는다.

## 7. 현재 코드에서 확인한 적용 상태

2026-09-25 문서 정리 시 확인한 **소스 기본값**이다. 실행 중 override나 모든 계정의 마이그레이션 완료를 뜻하지 않는다. 이후 코드가 바뀌면 코드가 우선한다.

| 소유 코드 | 설정 |
|---|---|
| [PlayerSaveCoordinatorComponent](../../RootDesk/MyDesk/Shared/Persistence/PlayerSaveCoordinatorComponent.mlua) | `BufferExplorationEnabled=true`, `ExplorationCheckpointIntervalSeconds=30` |
| ~~LiveExplorationCheckpointStorageLogic~~ (제거됨) | 실시간 자동 checkpoint/journal/inline/segment writer는 삭제되었다. 모든 탐험이 `EPHEMERAL_RUN_V1` 작은 헤더만 durable하게 남기고 진행은 Player Entity RAM이 권위. `ExplorationJournalStorageLogic`/codec은 정상 완료 아카이브 압축(AutoSnapshotRetentionLogic)에만 남는다 |
| [PersistencePayloadCodecLogic](../../RootDesk/MyDesk/Shared/Persistence/PersistencePayloadCodecLogic.mlua) | v4 writer true, **v5 writer false**, ActiveRun/Account Packed8191 및 RecordShape writer true |
| [PersistenceAccountLayoutLogic](../../RootDesk/MyDesk/Shared/Persistence/PersistenceAccountLayoutLogic.mlua) | `EnableBundleMigrations=true`, `ACCOUNT_BUNDLE_1` |
| [AutoSnapshotRetentionLogic](../../RootDesk/MyDesk/Shared/Storage/AutoSnapshotRetentionLogic.mlua) | `ArchivePacketWritesEnabled`, `TaggedArchiveWritesEnabled`, `CompressArchiveWritesEnabled` 모두 true |

09-20 문서의 일반 inline writer off·초기 압축 후보 미채택은 당시 상태다. 이후 inline·bounded Packed8191·live 저널의 실제 채택과 구분한다. 반대로 **live 저널 채택이 계정 변경분 체인이나 진행/완료 공유의 채택을 뜻하지 않는다.** 예전 문서에서 `LiveAutoExplorationApplicationLogic`에 있던 저장 설정은 현재 `LiveExplorationCheckpointStorageLogic`에 있다.

## 8. 분당 10 Set까지 남은 거리

### 마지막 고정 BOSS 표본의 Set 구성

| 구간 | Set | 전체 65에서 비중 |
|---|---:|---:|
| 출정·정산·확인의 계정 저장 | 26 | 40.0% |
| 탐험 진행 저장 | 18 | 27.7% |
| 완료 상세 보관 | 12 | 18.5% |
| 출발 탐험 기준본 | 6 | 9.2% |
| 출정 공유 저장 | 3 | 4.6% |
| **합계** | **65** | **100%** |

진행 18은 본문 14와 PendingJobs 확정 4로 구성된다. 가장 큰 세 항목은 **56 Set, 약 86.2%**다. 최초 로그인, 마이그레이션, 실패 재시도, 치료 등 다른 콘텐츠의 비용을 여기에 숨기지 않는다. 정상 퇴장 경로가 호출되어도 이미 clean이면 추가 쓰기 0일 수 있으며, 이는 퇴장 저장을 제거했다는 뜻이 아니다.

### 최속 반복 조사에서 확인한 한계

live 자동 탐험은 응답 후 1.25초와 0.1초 poll, 실제 전투 재생 완료를 거친다. 기록 화면의 4배속 조작은 live 반복에 연결되어 있지 않다. 임의의 내부 메서드로 재생을 건너뛰는 시험은 정상 최속 플레이가 아니다.

전투 cue·도입·종료를 반영한 후속 **탐색용 시간 모델**은 첫 진행 약 114.062초, 진행 21 Set, 연결 68 Set / 62 Get / 6 Delete / 3 ListSorted / 1 List였다. 78초 모형보다 시간이 늘면서 30초 체크포인트 수도 바뀌었다. 이 결과는 최적화 전후 비교가 아니며, `68 ÷ 114.062초` 역시 전체 분당 비용이 아니다.

아직 완성하지 못한 측정은 다음과 같다.

- 실제 정상 UI 경로의 출정부터 다음 출정까지 최속 반복 시간·분당 집중도.
- 에셋 준비·타격/사망 연출·전환·출정 로딩·성장 선택·RPC/DB/CPU·poll 위상 포함.
- 성장 계정·여러 분대·누적 이력 교체·수동 탐험·재접속·조회 빈도·만료 정리·재시도.
- 최초 로그인·마이그레이션·공유 월드 비용의 올바른 귀속과 실제 플랫폼 과금.

따라서 현 상태는 **목표 달성도, 달성 불가능도 입증하지 않은 상태**다. 이미 확인한 정상 표본의 절감은 유효하지만 이를 전체 운영의 사용자당 분당 비용으로 확대하지 않는다.

### 다음에 검토할 가치가 있는 방향

1. 먼저 실제 최속 정상 반복의 전체 시간을 측정하고 같은 구간의 Set/Get/Delete/List를 수집한다. 기존 진행 시각만 늘려 분모를 고치지 말고 체크포인트를 함께 실행한다.
2. 계정 26 Set에서 더 줄이려면, 완전한 참조+불변 본문 후보의 **성장·다분대 경제성, 최초 원본 보관, cold 의존 조회, 실패 복구·정리**를 포함해 공통 저장 교체의 이득을 입증해야 한다.
3. 진행·완료 표현은 독립 상세의 decode 속도를 유지하면서 중복 바이트를 줄일 수 있을 때 재검토한다. 전체 저널 공유의 저장량·cold 지연 증가를 먼저 해소해야 한다.
4. 이미 탈락한 후보를 재개할 때는 이전 실패 원인을 해결한 설계 차이와 전체 비용을 먼저 제시한다. 작은 입력 한 번의 이득이나 나중으로 미룬 재정리 비용으로 채택하지 않는다.

### 2026-09-25 후속 실행 결과

- **B lifecycle FactOutbox 통합은 유지**한다. 선행 `c1e8dbcf` 구현과 선택 6 PASS를 재사용했다.
- **M 수동 정산 FactOutbox 통합을 로컬 적용 상태로 유지**한다. 기존 수동 완료는 source commit 뒤 별도 Drain을 호출했으나, 현재는 QuestProgress·AchievementProgress·GameplayFactOutbox를 source UoW에 포함해 `PrepareDrain()` 후 한 번에 확정한다. account-layout에서 세 도메인은 한 QuestProgress 물리 bundle이므로 fact-bearing 수동 완료의 모델 절감 하한은 **4 SET**이다. 중복/PRACTICE/Stage·Prepare 실패·예외/필수 participant 누락과 archive retry를 선택 검증했다.
- **R 수동 replay Packed8191 재사용을 로컬 적용 상태로 유지**한다. 동일 key·reader 계약을 유지하고 최종 4KB tier가 실제로 낮아질 때만 압축한다. 25-row는 plain 1 SET 유지, 100-row는 **3→1**, 400-row는 **11→2**, 1000-row는 **26→3 SET**이었다. reader·손상·runId·삭제 backlog 회귀를 통과했다.
- **J inline journal tail은 미채택**이다. 초기 438B tail은 1 SET을 줄였지만 다음 실제 continuation의 1398B tail은 owner tier 상승으로 절감 0이어서 새 포맷·복구 복잡도를 정당화하지 못했다.
- **A2 audit capsule은 경제성은 통과했으나 미채택**이다. ACK 4→1 SET, 의무 spill 포함 4→2 SET 모델이었지만 안전한 구현이 coordinator만이 아니라 bootstrap/inspection/recovery 및 감사 조회 합집합까지 확장된다.
- **C2는 30→24처럼 보이는 run 중 절감이 final compaction 포함 30→38로 역전**, **D2는 current 36 대비 하한 37 또는 36에 cold GET·삭제 증가**라 각각 미채택했다.
- tagged host 포트 차단은 기존 scoped helper 설치로 해소했고 frozen HEAD의 고정 BOSS 표본 `62 GET / 65 SET / 5 Delete / 3 ListSorted / 1 List`를 다시 얻었다. 모든 handle을 전역 장식해 나온 2167 SET 표본은 비교 불가능한 계측 오염으로 폐기했다.
- 실제 정상 UI와 플랫폼 과금 카운터를 이용한 `<10 SET/user/min` 검증은 아직 수행하지 않았으므로 **UNMEASURED** 상태를 유지한다.

### 2026-09-26 Stage3 Ephemeral 실행 결과

- 일반 정규 수동·live 자동에 `EPHEMERAL_RUN_V1` thin header + same-connection Player Entity RAM 모델을 로컬 구현했다. (이후 갱신: `EPHEMERAL_EXPLORATION_WRITER` 플래그는 삭제되었고 reader-first 전환·`squad-league` legacy 예외 없이 리그를 포함한 모든 탐험이 항상 Ephemeral 경로를 쓴다. legacy writer는 제거되고 pre-ephemeral 저장본은 로그인 시 `LEGACY_RUN_DISCARD`로 폐기한다.)
- 수동 일반 명령/replay ACK, auto `AUTO_STEP/AUTO_ACK_REPLAY/AUTO_LOAD`, takeover 예약은 Ephemeral 판에서 진행 DataStorage UoW를 열지 않는다. 출정은 entry 비용과 작은 header만 확정하며 initial frozen checkpoint/archive writer 호출 0을 focused regression으로 확인했다.
- 같은 접속 AUTO→MANUAL은 current RAM → detached draft → PendingJobs header 제거 + ActiveRun header + Characters 제한을 **원자 commit 1경계**로 옮기고 성공 ACK 뒤에만 RAM 소유 모드를 바꾼다. 전체 session/가방/XP 본문 쓰기는 0이다. 재접속 후 takeover/resume은 지원하지 않는다.
- 접속 종료/cold login은 terminal 지급권을 먼저 `manual-settlement-draft:<runId>` / `auto-settlement-draft:<jobId>`로 fence하고 정상 정산을 시도한 뒤, 남은 ACTIVE 판만 0보상·미환불로 정리한다. 로그인에서 active runtime을 재생성하지 않는다. 정리 표식은 private 진행을 노출하지 않고 UI의 1회 안내에만 사용한다.
- Stage3 focused regression **12/12 PASS**, legacy takeover/cancel **4/4 PASS**, settlement evidence **10/10 PASS**, manual archive retry **12/12 PASS**. 기존 일부 대형 회귀는 현재 병행 변경으로 테스트 fixture의 `_PresentationCopyCatalogLogic` / `_LeagueApplicationSupportLogic` 의존이 빠져 `INPUT_DRIFT`로 차단되었다. Stage3 integrated 기존 lifecycle probe는 durable `liveCheckpoint`가 항상 존재한다고 가정해 `HARNESS_CONTRACT`로 중단되어 공용 probe를 소급 변경하지 않았다.
- 경제성은 유효 J2 BOSS 기준 **64 SET/cycle**에서 Stage3가 직접 제거한 기존 initial checkpoint **6 SET**과 live progress **17 SET**만 차감해 **≤41 SET/cycle**의 보수적 host 상한을 얻는다(최소 23 SET, 약 35.94% 감소 영역). Stage3 dispatch small-header tier·terminal 정산의 추가 절감/증가는 이 숫자에 유리하게 끼워 넣지 않았다.
- 따라서 Stage3는 “효과 없음” 후보가 아니며 유지 가치가 확인됐다. 다만 잔여 비용은 정산/계정 원자 저장이 지배하므로 RH/BL은 **다음 단계에서 잔여 병목만 대상으로 재검토할 가치가 있음**으로 분류한다. 이번 Stage3에서 바로 구조 확대하지 않는다.
- 실제 정상 UI 시간과 native billing counter의 `<10 SET/user/min`은 여전히 **UNMEASURED / NOT PROVEN**이다.

## 9. 근거와 재개 위치

### 사람이 읽는 원본 보고서

| 시점 | 문서 | 역할 |
|---|---|---|
| 09-19 | [DB 크레딧 v2 구현][r01] | 계측·소진 재시도·우편·v4·단일 키 Batch·리플레이 구간 |
| 09-19 | [Play 검증 인계][r02] | 당시 미검증 경계. 플랫폼 책임 관련 요구는 현재 책임 경계로 해석 |
| 09-20 | [v3 후보 결정][r03], [Resume4][r04], [Resume5][r05], [플랫폼 계약 장부][r06] | 초기 후보 판정·연결 하네스·완료/정리 결함 수정 |
| 09-23 | [체크포인트 최적화][r07], [기록 최적화][r08] | 30초 메모리 진행·고정 입력·기록 분리·정산 통합 |
| 09-24 | [재설계 가능성][r09], [다음 최적화][r10] | 측정 정정·표현 후보·참조 포함 비용 |
| 09-24 | [코덱 구현][r11], [반감 구조 검토][r12], [저널 구현][r13], [10 미만 후속][r14] | 압축·저널 채택과 작은 codec 실험 |
| 09-24 | [계정 설계][r15], [계정 구현][r16] | 묶음 선택·마이그레이션·성장 반례 |
| 09-24 | [변경분·기록 공유 시제품][r17] | 81→94 이상, 관련 Set 36 유지·cold Get 증가 |
| 09-24~25 | [다음 저장 검토][r18] | 추가 묶음·주기·태그·새 압축·전체 공유·최신 Set 연구 |

### 고정 입력·선별 증거

- 변경분·공유 초기 실험: [snapshot_location.json](ReviewEvidence/2026-09-24/delta_shared_prototype/snapshot_location.json), [final_comparison.json](ReviewEvidence/2026-09-24/delta_shared_prototype/final_comparison.json), [validation.json](ReviewEvidence/2026-09-24/delta_shared_prototype/validation.json).
- 추가 압축·현재 코드 비교: [credit_followup_comparison.json](ReviewEvidence/2026-09-24/credit_followup_comparison.json).
- 묶음·저장 주기와 60초 최종 판단: [credit_bundle_interval_comparison.json](ReviewEvidence/2026-09-24/credit_bundle_interval_comparison.json)의 `minuteDecision` 포함.
- 태그 적용·새 압축·전체 공유: [credit_tag_archive_comparison.json](ReviewEvidence/2026-09-24/credit_tag_archive_comparison.json).
- 최신 계정 참조·읽기 전용 공유·시간 조사: [credit_set_budget_research.json](ReviewEvidence/2026-09-24/credit_set_budget_research.json).
- 09-25 후속 J/M/R/A2/C2/D2 선별과 실행 상태: [db-set-next-research/README.md](ReviewEvidence/2026-09-25/db-set-next-research/README.md), [experiment-state.json](ReviewEvidence/2026-09-25/db-set-next-research/experiment-state.json).

재사용 도구는 [credit_storage_prototype_capture.py](../../tools/msw/probes/credit_storage_prototype_capture.py), [credit_storage_layout_prototype.py](../../tools/msw/probes/credit_storage_layout_prototype.py), [probe 안내](../../tools/msw/probes/README.md), [회귀 목록](../../tools/msw/tests/README.md)에 있다. 실행 전에 현재 코드·카탈로그·로더·플래그 소유자와 입력 해시를 다시 확인한다.

전체 원본·반복 로그·소스 복사본·일회성 시제품은 시스템 임시 폴더에 있고 위 JSON이 위치·해시를 기록한다. 임시 파일은 사라질 수 있으므로 재현 전에 존재·해시를 확인한다. 정리된 과거 근거의 복구 방법은 [ReviewEvidence 보관 안내](ReviewEvidence/README.md)를 따른다. Archive/와 .ai-bridge/의 당시 기록은 소급 수정하지 않는다.

### 기획·구조 문서 반영 이력

30초 체크포인트 단계의 문서는 역사적 J2/legacy 계약으로 보존한다. 2026-09-26 Stage3에서는 GameDesignDocument·Architecture_Guide·StateMachine_Matrix와 부록 02/10/17/18을 `EPHEMERAL_RUN_V1` 최신 정책에 맞춰 갱신하고, 기존 journal/inline/checkpoint 설명은 legacy reader/writer 호환으로 명시했다. 이번 실행 근거는 `db-set-stage3` evidence에 추가한다.

[r01]: ../../Archive/Operations/20261008/Reviews/2026-09-19/DB_Credit_Optimization_Implementation.md
[r02]: ../../Archive/Operations/20261008/Reviews/2026-09-19/DB_Credit_Play_Validation_Handoff.md
[r03]: ../../Archive/Operations/20261008/Reviews/2026-09-20/DB_Credit_v3_Candidate_Decisions.md
[r04]: ../../Archive/Operations/20261008/Reviews/2026-09-20/DB_Credit_v3_Resume4_Implementation.md
[r05]: ../../Archive/Operations/20261008/Reviews/2026-09-20/DB_Credit_v3_Resume5_Implementation.md
[r06]: ../../Archive/Operations/20261008/Reviews/2026-09-20/DB_Credit_v3_Platform_Contract_Ledger.md
[r07]: ../../Archive/Operations/20261008/Reviews/2026-09-23/Exploration_Checkpoint_Optimization.md
[r08]: ../../Archive/Operations/20261008/Reviews/2026-09-23/Exploration_Record_Optimization.md
[r09]: ../../Archive/Operations/20261008/Reviews/2026-09-24/Credit_Persistence_Redesign_Feasibility.md
[r10]: ../../Archive/Operations/20261008/Reviews/2026-09-24/Credit_Next_Optimization_Review.md
[r11]: ../../Archive/Operations/20261008/Reviews/2026-09-24/Credit_Codec_Optimization_Implementation.md
[r12]: ../../Archive/Operations/20261008/Reviews/2026-09-24/Credit_Halving_Structural_Review.md
[r13]: ../../Archive/Operations/20261008/Reviews/2026-09-24/Credit_Journal_Implementation.md
[r14]: ../../Archive/Operations/20261008/Reviews/2026-09-24/Credit_Below_Ten_Followup.md
[r15]: ../../Archive/Operations/20261008/Reviews/2026-09-24/Credit_Account_Storage_Design.md
[r16]: ../../Archive/Operations/20261008/Reviews/2026-09-24/Credit_Account_Storage_Implementation.md
[r17]: ../../Archive/Operations/20261008/Reviews/2026-09-24/Credit_Delta_Shared_Record_Prototype.md
[r18]: ../../Archive/Operations/20261008/Reviews/2026-09-24/Credit_Next_Storage_Review.md
