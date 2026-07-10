# 부록 16. UI 구현 상세 명세

> 관련 본문: 화면 목록, 신규 유저·탐험·정산 플로우
> 밸런스/마스터 버전: BALANCE_0.1.0

이 문서는 MVP 화면별 상태, 버튼, 모달, 오류 처리와 API 연결을 정의합니다. 상위 화면 흐름은 부록 07을 함께 참조합니다.

---
## 1. UI 구현 고정 명세

### 1.1 공통 화면 상태

모든 화면은 아래 상태를 명시적으로 가집니다.

```text
idle → loading → ready | empty | error
ready → submitting → ready | success | error
```

- 최초 요청 후 300ms 안에 응답하면 스켈레톤을 표시하지 않습니다. 300ms를 넘기면 스켈레톤을 표시하고, 한 번 표시된 스켈레톤은 깜빡임 방지를 위해 최소 300ms 유지합니다.
- 자원 소비·보상 수령·레벨업 확정·장비 장착은 optimistic update를 하지 않습니다.
- mutation 버튼은 응답 전까지 비활성화하고 동일 요청에 같은 `Idempotency-Key`를 사용합니다.
- 수동 탐험 화면은 `runVersion`을 표시하지는 않지만 모든 행동 요청에 `expectedVersion`을 보냅니다.
- 네트워크 재시도는 GET만 자동 2회, POST/PATCH는 사용자 재시도 버튼을 제공합니다.
- 오류 메시지는 개발용 코드와 사용자용 문구를 분리합니다.

### 1.2 화면별 버튼·모달·상태·API

| 화면 | 주요 버튼 | 필수 모달 | 로딩/빈/오류 상태 | API 연결 |
| --- | --- | --- | --- | --- |
| UI-01 탐험대 홈 | 탐험 시작, 진행 중 탐험 열기, 보상 수령, 캐릭터/소대/스카우트/치료소 진입 | 완료 탐험 수령 확인, 장기 미접속 보상 안내 | 카드 스켈레톤 / 진행 탐험 없음이면 추천 던전 CTA / 일부 API 실패 시 카드별 재시도 | GET `/api/me`, `/api/resources`, `/api/dungeon-runs?status=active,claimable`, `/api/scout/requests` |
| UI-02 캐릭터 목록 | 정렬, 필터, 상세, 치료 시작, 소대 편성으로 이동 | 중상/치료 중/파견 중 제한 사유 | 목록 스켈레톤 / 0명은 튜토리얼 영입 CTA / 필터 결과 0은 필터 초기화 | GET `/api/characters`; POST 신규 `/api/characters/{id}/treat` |
| UI-03 캐릭터 상세 | 성장방침, 장비, 스킬, 교관, 승급, 은퇴, 치료 | 승급 요구량, 은퇴/교관 전환, 장비 해제, 스킬 파편화 | 섹션별 스켈레톤 / 장비·스킬 없음 안내 / 파견 중 변경 불가 오류 | GET `/api/characters/{id}`; 기존 character/equipment/skill/coach API |
| UI-04 스카우트 영입 | 빈 슬롯 시작, 즉시완료, 결과 수령, 선호 설정 | 뽑기권 소비, 즉시완료권 소비, 보유 한도 초과 | 슬롯 스켈레톤 / 빈 슬롯 CTA / 요청 실패 시 티켓 미차감 확인 | GET facility/requests; POST requests, complete-now, claim; PATCH preference |
| UI-05 성장방침 설정 | 프리셋 선택, 커스텀 분류, 저장, 초기화 | 미저장 이탈 확인 | 확률표 계산 중 스켈레톤 / 유효하지 않은 분류 인라인 오류 | PATCH `/api/characters/{id}/growth-policy`; 로컬 확률 미리보기 후 서버 검증값 표시 |
| UI-06 소대 편성 | 캐릭터 추가/제거/순서 변경, 지침 선택, 저장 | 파견 중 캐릭터 교체 확인 불가 안내 | 3칸 스켈레톤 / 편성 가능 캐릭터 없음 / 중복·중상·치료 중 오류 | GET/POST/PATCH squads; PUT members; GET combat-power |
| UI-07 장비 관리 | 장착, 교체, 해제, 각인, 필터 | 장비 교체 비교, 각인 덮어쓰기, 비용 확인 | 인벤토리 스켈레톤 / 해당 슬롯 장비 없음 / 스냅샷 잠금 오류 | GET `/api/equipment`; POST equip/unequip(추가); POST engrave |
| UI-08 교관 관리 | 배정, 해제, 은퇴 캐릭터 전환 | 전승 스킬 선택, 최고 스탯 동률 성향 선택, 교관 전환 최종 확인 | 목록 스켈레톤 / 교관 없음 CTA / 동일 교관 중복 배정 오류 | GET coaches; POST assign/unassign; POST convert-coach |
| UI-09 던전 선택 | 등급/테마 필터, 상세, 자동/수동 선택 | 입장 위험·권장 전투력·보상 상세 | 카드 스켈레톤 / 해금 던전 없음 / 마스터 버전 불일치 | GET `/api/dungeons`, `/api/dungeons/{id}` |
| UI-10 자동 탐험 파견 | 소대/던전/지침 선택, 예상 시간 확인, 파견 | 보급·부상·잠금 경고, 파견 확정 | 예상치 계산 스켈레톤 / 사용 가능한 소대 없음 / 스냅샷 생성 실패 | POST `/api/dungeon-runs/auto/start`; GET combat-power/dungeon detail |
| UI-11 자동 탐험 대기/완료 | 완료 버튼, 가속권, 취소(시뮬레이션 전만), 결과 열기 | 가속권 소비, 취소 환불 규칙 | 상태 폴링 / 진행 없음 / 완료 중 서버 시뮬레이션 오류 재시도 | GET run; POST auto/complete; 신규 POST `/auto/cancel`, `/auto/speed-up` |
| UI-12 수동 탐험 노드맵 | 이동, 정찰, 휴식, 대기, 흔적 제거, 노드 기능 수행, 탈출 | 이동 경로/보급 비용, 비상 탈출 손실, 폐쇄 경고 | 맵 스켈레톤 후 스냅샷 복구 / 선택 가능 행동 없음은 강제 상태 설명 / STALE_VERSION 자동 새로고침 | GET run; POST `/action` with expectedVersion |
| UI-13 조우 모달 | 공격, 협력, 후퇴 | 정찰 정보 상세, 후퇴 예상 성공/비용 | 상대 정보 로딩 / 정보 불명 상태 정상 표시 / 재접속 시 미선택 조우 상태 복구 | POST `/encounter/choice`; 응답에 combatResultId 또는 alliance state |
| UI-14 전투·미니게임 | 전투 재생은 일시정지/배속/로그, 미니게임 제출/자동 처리 | 미니게임 포기·자동 처리 확인 | 서버가 확정한 전투 이벤트 로그 재생 또는 로딩 / 리플레이 없음 / submit 검증 실패 시 서버 상태 재조회 | POST `/minigame/submit`; GET 신규 `/combat-results/{id}` 또는 run action 응답 |
| UI-15 정산·레벨업 | 보상 수령, 캐릭터별 레벨업 처리, 일반 스킬 선택, 전승 스킬 처리, 교체/파편화, 완료 | 다중 레벨업 순서, 스킬 교체, Lv10 overflow 안내 | 정산 스켈레톤 / 레벨업 없음은 보상만 표시 / 중간 확정 실패 시 미처리 캐릭터부터 재개 | GET report; POST `/level-up/resolve`; POST skills/equip/reject |
| UI-16 결과 리포트 | 요약/타임라인/개선 힌트, 리플레이, 다시 파견 | 상세 판정 로그, 보상 원천 설명 | 리포트 스켈레톤 / 상세 로그 보관 만료 안내 / replay unavailable | GET report/replay; POST auto start shortcut |
| UI-17 치료소 | 치료 대상 선택, 치료 시작, 완료 수령, 즉시 회복 아이템 | 비용·시간, 취소 환불, 아이템 소비 | 슬롯 스켈레톤 / 치료 중 없음 / 자원 부족·캐릭터 잠금 오류 | 신규 GET `/api/treatments`; POST start/cancel/complete-now/claim |


### 1.3 공통 오류 코드

| 오류 코드 | HTTP | 사용자 문구 | 클라이언트 처리 |
| --- | --- | --- | --- |
| `INSUFFICIENT_RESOURCE` | 409 | 필요한 재화가 부족합니다. | 최신 자원 재조회 |
| `CHARACTER_BUSY` | 409 | 해당 캐릭터가 탐험·치료·승급 중입니다. | 상태 배지 갱신 |
| `CHARACTER_MAJOR_INJURY` | 409 | 중상 캐릭터는 신규 탐험에 참여할 수 없습니다. | 편성에서 제거 유도 |
| `SLOT_FULL` | 409 | 사용 가능한 슬롯이 없습니다. | 교체/확장 화면 이동 |
| `INVALID_SKILL_REQUIREMENT` | 422 | 스킬 요구 조건을 충족하지 않습니다. | 요구 스탯/무기 강조 |
| `RUN_NOT_READY` | 409 | 아직 탐험 완료 가능 시간이 아닙니다. | 서버 시간으로 타이머 보정 |
| `STALE_RUN_VERSION` | 409 | 다른 행동이 먼저 반영되었습니다. | run 재조회 후 선택 복원 |
| `DUNGEON_CLOSED` | 410 | 던전이 폐쇄되어 정산되었습니다. | 결과 화면 이동 |
| `PORT_ALREADY_USED` | 409 | 다른 소대가 탈출 포트를 사용했습니다. | 비상 탈출/다른 경로 제시 |
| `BOSS_PARTY_LIMIT` | 409 | 보스 공략 인원이 가득 찼습니다. | 기존 노드 유지 상태 표시 |
| `MASTER_DATA_VERSION_MISMATCH` | 426 | 게임 데이터가 갱신되었습니다. | 마스터 데이터 재다운로드 |
| `IDEMPOTENCY_REPLAY` | 200 | 이미 처리된 요청입니다. | 기존 응답 재사용 |


### 1.4 정산 화면의 원자성

- 보상 인벤토리 반영은 탐험 결과 생성과 같은 DB 트랜잭션에서 한 번만 수행합니다.
- 레벨업 스탯/스킬 선택은 캐릭터별 단계 저장이 가능해야 합니다. 앱 종료 후 마지막 미확정 캐릭터부터 재개합니다.
- 일반 스킬 후보 2개와 랜덤 시드는 후보 생성 시 저장하며 재접속으로 리롤되지 않습니다.
- 모든 정산이 끝나기 전에도 이미 확정한 캐릭터 결과는 되돌리지 않습니다.
- 전투 화면의 일시정지와 배속은 서버 전투 엔진을 제어하지 않고, 확정된 전투 이벤트 로그의 클라이언트 재생 속도만 변경합니다.

---
