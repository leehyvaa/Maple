> 2026-09-11 보관: 날짜별 작업·검증 기록을 현행 지침에서 분리했다. **지시문 재실행 금지.** 아래 구현·수치·완료 여부는 작성 당시 기록이며 현재 계약은 [현행 정본](../../../Docs/GameDesignDocument.md)을 따른다. 보관 자체는 남은 문제의 해결을 뜻하지 않는다. 미결 검증은 [Private Release 매트릭스](../../../Docs/Operations/Private_Release_Verification.md), 구조·감사 미결은 [아키텍처 감사 보고서](../../../Docs/Architecture_Audit_Report.md)에서 관리한다.

# UI 브랜치 기획·구현 문서 대조 — 2026-09-10

## 대상과 원칙

- 대상: `feature/ui`의 `5f2e88ed`, 비교 기준: `develop`과의 공통 조상 `81df84f3`. 병합을 포함한 35개 커밋의 변경 이력을 확인했다.
- 현재 GDD·부록·아키텍처·상태표·데이터 편집 안내를 변경된 코드/CSV와 대조하고, 관련 운영 기록과 연구 제안의 오래된 현재형 설명을 구분했다.
- 구현이 이미 변경된 사실을 문서에 반영했다. 코드·CSV·UI 파일·게임 밸런스는 바꾸지 않았다. `Archive/`와 `.ai-bridge/`, 공식 문서 미러는 수정하지 않았다.
- 당시 실행한 테스트 수·로그·브랜치 상태는 과거 증거로 보존했다. 후속 정책을 알리는 주석은 과거 테스트를 다시 실행했다는 뜻이 아니다.

## 대조 결과와 문서 반영

| 범위 | 현재 확인한 계약 | 반영 문서 |
| --- | --- | --- |
| 폐지 기능 | 탐험 가속권·개인 거점 장식·시즌패스 제거. 중간 단계의 패스 공란 보상도 현행 상품이 아님 | GDD, 레거시 감사 기록 |
| 월정액·출석 | 800월드코인, 접속일 결정 2개, 일반 탐험 정산 메소 1.5배. 일일 경계 한국시간 04:00. 보급품/자동 슬롯 추가 없음 | 경제 명세 대조, 월정액·임무 기록의 옛 UTC 정책 정정 |
| 자동 탐험 | 시작 시 고정 snapshot과 CLAIMABLE Job 저장, 수령·정산에서 시뮬레이션. 예약 완료 시각·현실 시간 카운트다운 없음 | 부록 01·02·03·17 |
| 임무·업적 | 업적 48개, 일일임무 7개로 120점, 40/60/80/100점 보상. 단계별 보상·순서·일괄 저장 의미 | 부록 07·12·03, 임무 기록 |
| HOME | 레벨 링·마크·이름·설정, RESOURCE_HUD에도 expedition DTO 포함. 배지 메뉴는 4개 | 아키텍처, 부록 16 |
| 전환 | 일반 L/M/S는 로컬 페이드. 일러스트는 최초 실행/탐험 출발만, 탐험만 이미지 준비 후 최소 4초. 팁은 테마/COMMON 풀 50:50 | 부록 02·16·17·18, 데이터 편집 안내 |
| 요청/저장 | RPC·타이머·유료 콜백의 공통 계정 작업 경계, RequestReady와 hydrate 구분, 종료 시 대기 후 dirty 재수집 | 아키텍처, 부록 03·17·18, 저장 문서 |
| 요청 복구 | 방문별 요청 ID, 출정 응답 범위, 공통 만료·재조회. 서버 제한의 무응답 경로도 고려 | 부록 03·16 |
| 속성·테마 | FIRE/ICE/WIND/EARTH, 협곡 대체, 테마별 공격/약점 분리. 구 식별자와 연구 후보는 현재 속성 목록이 아님 | 부록 12, 테마 검증·연구 문서의 후속 상태 |
| 감사/테스트 | RPC/정책 실제 집합 각각 124개. 전투 핀은 도달 코드와 참조 데이터이며 전체 CSV를 무조건 포함하지 않음 | 아키텍처, 부록 03·18·19, 릴리스·데이터 안내 |

확인한 구현 근거는 `PlayerClientSnapshotProjectorLogic`, `PlayerSaveCoordinatorComponent`, `PlayerDBManagerComponent`, `UIScreenRequestSessionLogic`, `ExpeditionDispatchLifecycleSupportLogic`, `IllustratedLoadingLogic`, `PendingJobSupportLogic`, `ExplorationSettlementApplicationLogic`, `ObjectiveProgressLogic` 및 관련 CSV다. 이전 UI 리뷰·로그·테스트 정리 내용은 기존 아키텍처 설명과 대조했다. 호환용 전환 presenter, 구 UNDERWATER 던전 ID, 저장 사전 슬롯을 폐기된 기능과 혼동해 삭제하도록 쓰지 않았다.

## 검증 및 남은 구분

- `node tools/msw/audit_security_hardening.cjs`: 통과, Server RPC 124개/정책 124행, 실패 없음.
- CSV 직접 대조: ObjectiveDefinitionData 63행 중 활성 59행(업적 48, 일일임무 7, 구간 보상 4), 일일 점수 합계 120. ContentThemeData/LoadingScreenData 각각 5개.
- UIBuilder 읽기로 실제 HOME 설정 버튼의 RectSize 56×80 확인. 문서의 72×80을 정정했다. 이것은 최소 터치 영역 88×88 요구 충족이나 실제 기기 조작 검증을 뜻하지 않는다. 그 요구를 낮추거나 구현 완료로 처리하지 않았다.
- `git diff --check` 통과. 기존 문서 21개와 이 점검 기록 1개만 변경했으며 추가한 로컬 Markdown 링크 6개의 대상이 존재함을 확인했다. 업적 48개 보상 공식과 일일 점수 합계도 CSV로 재검사했다.
- 이번 작업은 소스·데이터·저장된 UI 구조 대조다. Maker 빌드·플레이·실결제를 새로 실행하지 않았으며 모든 화면의 시각 품질이나 배포 준비 완료를 보증하지 않는다.
