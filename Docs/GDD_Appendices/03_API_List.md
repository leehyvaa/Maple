# 부록 03. API 목록

> 관련 본문: `2.1 기본 원칙`, `2.2 유저 데이터 DB 구조`, `5. 캐릭터 획득 · 육성 시스템`, `6. 던전 탐험 시스템`

이 문서는 서버 API 초안입니다. 실제 라우팅 스타일은 프레임워크에 맞춰 변경할 수 있지만, 기능 경계와 요청/응답 책임은 이 문서를 기준으로 합니다.

## 공통 규칙

- 모든 보상/성장/전투/탐험 결과 API는 서버에서 최종 검증합니다.
- 클라이언트가 계산값을 보내더라도 서버는 참고하지 않고, 서버 스냅샷과 마스터 데이터를 기준으로 재계산합니다.
- 응답에는 유저에게 보여줄 요약값과, 필요 시 상세 로그 ID를 함께 반환합니다.

## 탐험대/계정

| Method | Path | 용도 | MVP |
|--------|------|------|-----|
| `GET` | `/api/me` | 내 계정/탐험대 요약 조회 | ✅ |
| `GET` | `/api/resources` | 보유 재화 조회 | ✅ |
| `GET` | `/api/progress` | 튜토리얼/해금 상태 조회 | ✅ |

## 캐릭터/스카우트 영입

| Method | Path | 용도 | MVP |
|--------|------|------|-----|
| `POST` | `/api/recruit/start-tutorial` | 시작 튜토리얼 3인 영입 생성 | ✅ |
| `GET` | `/api/scout/facility` | 스카우트 건물 레벨, 슬롯 수, 성장방침 선호 설정 가능 여부 조회 | ✅ |
| `POST` | `/api/scout/requests` | 스카우트 뽑기권을 사용해 빈 슬롯에 스카우트 요청 시작 | ✅ |
| `GET` | `/api/scout/requests` | 진행 중/완료된 스카우트 요청 목록 조회 | ✅ |
| `POST` | `/api/scout/requests/{requestId}/complete-now` | 즉시완료권으로 스카우트 대기 시간 종료 | ✅ |
| `POST` | `/api/scout/requests/{requestId}/claim` | 완료된 스카우트 결과 수령 및 캐릭터 생성 확정 | ✅ |
| `PATCH` | `/api/scout/facility/preference` | 고레벨 스카우트 건물의 성장방침 선호 설정 변경 | 후순위 |
| `GET` | `/api/characters` | 보유 캐릭터 목록 | ✅ |
| `GET` | `/api/characters/{characterId}` | 캐릭터 상세 | ✅ |
| `PATCH` | `/api/characters/{characterId}/growth-policy` | 프리셋/커스텀 성장방침 변경 | ✅ |
| `POST` | `/api/characters/{characterId}/level-up/resolve` | 정산 화면에서 레벨업 결과 확정 | ✅ |
| `POST` | `/api/characters/{characterId}/promote` | 승급 실행 | ✅ |
| `POST` | `/api/characters/{characterId}/promotion-awakening/choose` | 승급 각성 후보 유지/적용 선택 | ✅ |
| `POST` | `/api/characters/{characterId}/retire` | 캐릭터 은퇴 | ✅ |

## 교관

| Method | Path | 용도 | MVP |
|--------|------|------|-----|
| `POST` | `/api/characters/{characterId}/convert-coach` | 은퇴 캐릭터를 교관으로 전환 | ✅ |
| `GET` | `/api/coaches` | 보유 교관 목록 | ✅ |
| `POST` | `/api/coaches/{coachId}/assign` | 캐릭터에게 교관 배정 | ✅ |
| `POST` | `/api/coaches/{coachId}/unassign` | 교관 배정 해제 | ✅ |

## 소대

| Method | Path | 용도 | MVP |
|--------|------|------|-----|
| `GET` | `/api/squads` | 소대 목록 | ✅ |
| `POST` | `/api/squads` | 소대 생성 | ✅ |
| `PATCH` | `/api/squads/{squadId}` | 소대명/탐험 지침 수정 | ✅ |
| `PUT` | `/api/squads/{squadId}/members` | 3인 소대원 구성 저장 | ✅ |
| `GET` | `/api/squads/{squadId}/combat-power` | 매칭 전투력 미리보기 | ✅ |

## 장비/스킬

| Method | Path | 용도 | MVP |
|--------|------|------|-----|
| `GET` | `/api/equipment` | 보유 장비 목록 | ✅ |
| `POST` | `/api/equipment/{equipmentId}/equip` | 장비 장착 | ✅ |
| `POST` | `/api/equipment/{equipmentId}/engrave` | 마법각인 적용/덮어쓰기 | ✅ |
| `GET` | `/api/skills` | 스킬 마스터/보유 스킬 조회 | ✅ |
| `POST` | `/api/characters/{characterId}/skills/equip` | 슬롯 스킬 장착/교체 | ✅ |
| `POST` | `/api/characters/{characterId}/skills/reject` | 새 스킬 거부 후 파편화 | ✅ |

## 던전/탐험

| Method | Path | 용도 | MVP |
|--------|------|------|-----|
| `GET` | `/api/dungeons` | 입장 가능한 던전 목록 | ✅ |
| `GET` | `/api/dungeons/{dungeonId}` | 던전 상세/테마/보상 정보 | ✅ |
| `POST` | `/api/dungeon-runs/manual/start` | 수동 탐험 시작 및 스냅샷 생성 | ✅ |
| `POST` | `/api/dungeon-runs/auto/start` | 자동 탐험 파견 | ✅ |
| `POST` | `/api/dungeon-runs/{runId}/auto/complete` | 완료 버튼 클릭 시 서버 시뮬레이션 실행 | ✅ |
| `GET` | `/api/dungeon-runs/{runId}` | 탐험 상태 조회 | ✅ |
| `POST` | `/api/dungeon-runs/{runId}/action` | 수동 탐험 행동 수행 | ✅ |
| `POST` | `/api/dungeon-runs/{runId}/encounter/choice` | 조우 선택지 공격/협력/후퇴 처리 | ✅ |
| `POST` | `/api/dungeon-runs/{runId}/minigame/submit` | 미니게임 입력 검증 | △ |
| `GET` | `/api/dungeon-runs/{runId}/report` | 결과 리포트 조회 | ✅ |
| `GET` | `/api/dungeon-runs/{runId}/replay` | 요약 리플레이 조회 | △ |

## 연맹/최종 콘텐츠

| Method | Path | 용도 | MVP |
|--------|------|------|-----|
| `GET` | `/api/alliances` | 연맹 목록 | 후순위 |
| `POST` | `/api/alliances` | 연맹 생성 | 후순위 |
| `POST` | `/api/alliances/{allianceId}/join` | 연맹 가입 | 후순위 |
| `POST` | `/api/alliance-events/{eventId}/dispatch` | 연맹 대항전 파견 | 후순위 |
| `POST` | `/api/champions-league/register` | 챔피언스 리그 등록 | 후순위 |

## 대표 요청/응답 예시

### 자동 탐험 시작

```json
POST /api/dungeon-runs/auto/start
{
  "squadId": "squad_001",
  "dungeonId": "dungeon_forest_01",
  "aiDirective": "safe_escape"
}
```

```json
{
  "runId": "run_001",
  "status": "dispatched",
  "completeAvailableAt": "2026-07-07T15:00:00+09:00",
  "snapshotStored": true
}
```

### 자동 탐험 완료

```json
POST /api/dungeon-runs/run_001/auto/complete
```

```json
{
  "runId": "run_001",
  "status": "completed",
  "resultSummary": {
    "escapeType": "rest_port",
    "resources": { "low_ore": 12, "rare_resource": 1 },
    "injuries": [],
    "expAward": 114
  },
  "reportId": "report_001"
}
```