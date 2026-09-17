# 고유 스킬 진화 구현 검증

2026-09-17 · 전투 버전 `placement-hex-56-evolution-v8`

## 구현 범위

10계열 × 최초 포함 4단계 = 40개. 고유 Lv1~4와 단계가 일대일 대응한다. 신규 지급은 10계열 동일 가중치 seed 선택, 기존 ID는 보존하고 과거 고유 Lv5는 Lv4로 정규화한다. 승급·점수·은퇴 환산·저장 codec·현재 단계 설명·시연·전투 cue를 연결했다.

**전체 완료 상태는 아니다.** 기본 고유 슬롯은 구현·기능 검증을 통과했다. 일반 슬롯으로 계승한 고유 스킬의 발동 및 MP 정책은 사용자 답변 대기이며 아직 연결하지 않았다. 전체 릴리스 게이트도 실패 상태다.

## 실제 실행 결과

| 검사 | 결과 |
|---|---|
| Maker Refresh 및 build logs | Error 0, Warning 17, Info 736 |
| 최신 Play normal logs | Error 0, Info 996 |
| 40단계 전체 전투 | 각 2회, 동일 결과·cue 예산 통과 |
| 경계 검사 | 64개 통과 |
| 기존 29종 Lv1~4 전투 | 437개 통과 |
| 기존 패시브 | 실패 0 |
| 신규 지급·누락 ID 보완 | 10종 풀·시작 대원 3명·스카우트 통과 |
| 저장 codec | 앞선 Play `SCOUT_PERSISTENCE valid=true` |
| 기존 전투 6개 시나리오 | 각 2회, 전체 cue 반복 일치·계약 통과 |
| `node tools/msw/combat_regression.cjs` | PASS |
| `node tools/msw/audit_skill_sources.cjs` | PASS |
| Navigate 시연 | 고유 진화 40단계 재생 시작/종료 로그 확인 |
| 네이티브 리소스 | 서로 다른 AnimationClip 52종 로드 통과 |
| `git diff --check` | PASS |
| `node tools/msw/audit_release.cjs` | FAIL — 1183개 진단 |

최신 실행의 주요 증거:

```text
DE-TEST EVOLUTION_EDGE_PASS checks=64
DE-TEST EVOLUTION_BATTLES_PASS count=40 repeat=2
DE-TEST UNIQUE_COMBAT checks=437 failed=0
DE-TEST FIRST_JOB_UNIQUE failed=0 pool=10 starters=3 scout=true
DE-COMBAT-FIXTURE SUMMARY ok=true scenarios=6
DE-TEST EVOLUTION_NATIVE_CLIPS_PASS count=52
DE-TEST EVOLUTION_SHOWCASE_ALL_COMPLETE
```

원문에서 추출한 로그와 릴리스 실패 목록은 [검증 증거 JSON](Unique_Skill_Evolution_Verification.json)에 보존한다. 기존 전투 기대값은 현재 Maker 실행에서 추출해 `tools/msw/fixtures/combat_expected_fingerprints.json`과 `combat_determinism_runtime.log`에 기록했다. 이전 기대 파일은 v5였으며 현재 값과 같다고 주장하지 않는다. Maker는 검증 후 edit mode로 종료했다.

## 경계 검증 내용

최대 HP 증가/만료 후 HP 상한, 초과 회복 보호막 상한, 연격 누적·만료, DoT 시전 스탯 고정, 빙결·재빙결 면역·보스 면역·소유자 사망 정리, 반사 재귀 방지, 방어 감소분 저장, 직접/파생 동일 행동의 피격 MP 중복 차단, 장판/번개 연결의 회차별 피격 MP, 공명 행동별 1회 충전·회복 제외·원본 수치 40% 재연·재귀 방지·원본 연출 ID, 보스 이동 면역, 사망 시 영역 폭발 취소를 검사한다.

## 남은 작업

- 일반 슬롯 계승 정책 확정 및 구현: 제안은 계승 Lv의 1~3차 효과를 적용하고 액티브가 기본 고유 스킬과 MP3을 공유하는 방식이다. 아직 확정 규칙이 아니다.
- 릴리스 게이트 해소: 새 전투 Logic과 피해/마나 Logic의 순환 참조, 클래스/메서드 크기 제한, 코드 내 UI 문구 등이 포함된다. 기존 프로젝트 전반의 보안·UI·로케일·데이터 감사 실패도 있으나 이번 작업 전후 전체 기준 비교는 하지 않았으므로 전부 기존 실패라고 분류하지 않는다. 통과를 위해 기준치를 완화하지 않았다.
- 시각 품질: 클립의 존재·실행·종료는 확인했다. 7개 대체 이펙트의 미적 적합성, 다중 대상 표현·좌우 방향·크기·밸런스에 대한 최종 품질 확인은 남아 있다.

## 문서 동기화

`GameDesignDocument`, `Architecture_Guide`, 부록 04/05/08/09/13/17, 데이터 편집/자산 편집 안내와 개발 명세를 갱신했다. `StateMachine_Matrix`에는 이번 변경과 충돌하는 해당 식별자 서술이 없어 문서 영향 없음. Archive 및 .ai-bridge는 수정하지 않았다.
