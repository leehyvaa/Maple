# Archive — 종결 문서 보관소

여기 있는 문서는 **수명이 끝난 기록**이다. 실행 지시서로 읽지 말고, "왜 그렇게 바꿨는지"를
추적할 때만 참조한다. 현행 정본은 항상 `Docs/`에 있다.

보관 규칙은 [`Docs/Operations/Release_Runbook.md`](../Docs/Operations/Release_Runbook.md)
「문서 보관 규칙」 절이 소유한다. 파일명에 보관 기준 날짜(`_YYYYMMDD`)를 붙인다.

2026-09-11에 이관한 Operations 기록·이전 검증 회차와 이 색인은 Git 추적 대상이다. 기존 로컬 보관물 전체를 새로 등록하지는 않았으므로, 아래 예전 기록 중 로컬에만 존재하는 자료는 다른 checkout에 없을 수 있다.

## 현행 정본 (Docs/)

| 목적 | 문서 |
|---|---|
| 구조·확장 규칙 | [`Docs/Architecture_Guide.md`](../Docs/Architecture_Guide.md) |
| 최신 실측 감사·미결 항목 | [`Docs/Architecture_Audit_Report.md`](../Docs/Architecture_Audit_Report.md) |
| 하드코딩 예외 등록 | [`Docs/Hardcode_Tuning_Exceptions.md`](../Docs/Hardcode_Tuning_Exceptions.md) |
| 콘텐츠·에셋 교체 절차 | [`Docs/Asset_Management_Guide.md`](../Docs/Asset_Management_Guide.md) |
| 게임 기획 | [`Docs/GameDesignDocument.md`](../Docs/GameDesignDocument.md) + `Docs/GDD_Appendices/` |
| 배포·복구·완료 판정 | [`Docs/Operations/Release_Runbook.md`](../Docs/Operations/Release_Runbook.md) |

## 보관 문서

## 2026-10-08 Operations 정리

과거 상위 문서 17개와 날짜별 리뷰 보고 40개를 [Operations/20261008](Operations/20261008/README.md)로 이관했다. 현재 운영 지침과 간결한 검토 원칙·재개 안내는 [Docs/Operations](../Docs/Operations/README.md)에 남긴다. 이관은 미해결 항목의 해결이나 검증 통과를 뜻하지 않는다.


### 구조 개선 계획서 (집행 완료)

| 문서 | 범위 | 보관 사유 |
|---|---|---|
| [`Architecture_Improvement_Plan_20260726.md`](Architecture_Improvement_Plan_20260726.md) | 3~4차 | 5차 계획서로 대체 |
| [`Architecture_Improvement_Plan_5th_20260728.md`](Architecture_Improvement_Plan_5th_20260728.md) | 5차 F1~F15 + Phase 0~5 + Phase R | F1~F15 전 항목 집행 완료 |
| [`Architecture_Remaining_Work_Plan_20260728.md`](Architecture_Remaining_Work_Plan_20260728.md) | W1~W15 | 전 항목 종결. 보관 시점 `audit_release.cjs` ok=true / failures=0 |
| [`Architecture_Improvement_Plan_6th_20260728.md`](Architecture_Improvement_Plan_6th_20260728.md) | 6차 B/C/S/V/U/G 전 항목 | 2026-07-29 집행 종결. 결과는 `Docs/Architecture_Audit_Report.md` §「2026-07-29 실측」에 이관. **S-3~S-5는 실측 기각**(현재 콘텐츠 규모 조건부, G-6이 재평가 트리거) / **C-1은 영구 포기**(개선 전 수치 미기록) |
| [`Architecture_Improvement_Plan_7th_20260730.md`](Architecture_Improvement_Plan_7th_20260730.md) | 7차 A/P/T/D 전 항목 | 2026-07-30 집행 종결. 결과는 `Docs/Architecture_Audit_Report.md` §「2026-07-30 실측」에 이관. P-4 동일 상태 렌더 63.1% 감소, D-4 저장 write 예산 7 fixture 추가, augmented 경고 3건은 관찰 유지 |

### 단건 집행·복구 계획서 (종료)

| 문서 | 사건 | 종료 상태 |
|---|---|---|
| [`Codec_Sunset_Execution_Plan_20260728.md`](Codec_Sunset_Execution_Plan_20260728.md) | 레거시 persistence 코덱 sunset (F15 / W13) | 2026-07-28 집행. 레거시 디코더 3파일 물리 제거, `LEGACY_CODEC_SUNSET_ENABLED=1` |
| [`Boot_Failure_Recovery_Plan_20260726.md`](Boot_Failure_Recovery_Plan_20260726.md) | `52b312e` 일괄 정규식 치환이 유발한 부팅 차단 | D1~D6 복구 완료. `FatalError` 0건 |
| [`DungeonExplorers-Energy-Auto-Revision.md`](DungeonExplorers-Energy-Auto-Revision.md) | 에너지·자동탐험 리비전 | 반영 완료 |

### 2026-09-11 Operations 정리

`Docs/Operations`의 작업·검증 보고 32개를 `Operations/20260911/`로 옮겼다. 문서의 보관은 기록의 수명이 끝났다는 뜻이며 **실결제·다중 사용자 검증이나 감사 실패가 해결됐다는 뜻이 아니다.** 당시 본문과 출처·성공/실패 기록을 보존하고 상대 링크만 새 위치에 맞췄다.

| 기록 | 내용 | 현행 기준 |
|---|---|---|
| [Architecture_Improvement_Verification_20260908.md](Operations/20260911/Architecture_Improvement_Verification_20260908.md) | 객체 구조 개선 및 검증 기록 — 2026-09-08 | [정본](../Docs/Architecture_Guide.md) |
| [Architecture_Review_20260910.md](Operations/20260911/Architecture_Review_20260910.md) | 전반 구조·유지보수·성능 검토 — 2026-09-10 | [정본](../Docs/Architecture_Guide.md) |
| [Canyon_Legacy_Audit_20260910.md](Operations/20260911/Canyon_Legacy_Audit_20260910.md) | 협곡 전환 잔재 점검 — 2026-09-10 | [정본](../Docs/GameDesignDocument.md) |
| [Code_Review_20260907.md](Operations/20260911/Code_Review_20260907.md) | 2026-09-07 문서 정합성 점검 및 코드 리뷰 | [정본](../Docs/GDD_Appendices/18_Technical_Design_Document.md) |
| [Develop_UI_Merge_Verification_20260911.md](Operations/20260911/Develop_UI_Merge_Verification_20260911.md) | develop 전투 시스템과 UI 브랜치 병합 검증 | [정본](../Docs/GDD_Appendices/18_Technical_Design_Document.md) |
| [Diagnostic_Log_Reduction_20260910.md](Operations/20260911/Diagnostic_Log_Reduction_20260910.md) | 정상 반복 로그 정리 — 2026-09-10 | [정본](../Docs/Architecture_Guide.md) |
| [Dungeon_Theme_Weakness_20260910.md](Operations/20260911/Dungeon_Theme_Weakness_20260910.md) | 던전 테마 약점 적용 및 검증 (2026-09-10) | [정본](../Docs/GameDesignDocument.md) |
| [Expedition_Header_Verification_20260910.md](Operations/20260911/Expedition_Header_Verification_20260910.md) | 메인 메뉴 원정대 헤더 검증 — 2026-09-10 | [정본](../Docs/GameDesignDocument.md) |
| [Expedition_Level_Energy_20260910.md](Operations/20260911/Expedition_Level_Energy_20260910.md) | 원정대 레벨업 에너지 검증 | [정본](../Docs/GameDesignDocument.md) |
| [Exploration_Resource_Delta_Verification_20260910.md](Operations/20260911/Exploration_Resource_Delta_Verification_20260910.md) | 탐험 보급품·기동력 증감 검증 | [정본](../Docs/GameDesignDocument.md) |
| [Four_Element_Canyon_Rework_20260910.md](Operations/20260911/Four_Element_Canyon_Rework_20260910.md) | 4속성 및 협곡 테마 변경 — 2026-09-10 | [정본](../Docs/GameDesignDocument.md) |
| [Game_Reset_Schedule_20260910.md](Operations/20260911/Game_Reset_Schedule_20260910.md) | 게임 초기화 시각 통일 — 2026-09-10 | [정본](../Docs/GameDesignDocument.md) |
| [Illustrated_Loading_Verification_20260910.md](Operations/20260911/Illustrated_Loading_Verification_20260910.md) | 최초 실행·탐험 일러스트 로딩 검증 | [정본](../Docs/GameDesignDocument.md) |
| [Legacy_Design_Audit_20260910.md](Operations/20260911/Legacy_Design_Audit_20260910.md) | 폐지 기능 및 레거시 기획 점검 — 2026-09-10 | [정본](../Docs/GameDesignDocument.md) |
| [Legacy_Element_Affinity_Removal_20260910.md](Operations/20260911/Legacy_Element_Affinity_Removal_20260910.md) | 레거시 속성 상성 제거 (2026-09-10) | [정본](../Docs/GameDesignDocument.md) |
| [Merge_Documentation_Audit_20260911.md](Operations/20260911/Merge_Documentation_Audit_20260911.md) | 전투·UI 병합 후 문서 동기화 — 2026-09-11 | [정본](../Docs/GameDesignDocument.md) |
| [Merge_Review_20260907.md](Operations/20260911/Merge_Review_20260907.md) | 2026-09-07 병합 충돌 해결 | [정본](../Docs/GameDesignDocument.md) |
| [Missions_Achievements_Verification_20260910.md](Operations/20260911/Missions_Achievements_Verification_20260910.md) | 임무와 업적 구현·검증 (2026-09-10) | [정본](../Docs/GameDesignDocument.md) |
| [Monthly_Pass_Rework_20260910.md](Operations/20260911/Monthly_Pass_Rework_20260910.md) | 월정액 개편 검증 (2026-09-10) | [정본](../Docs/GameDesignDocument.md) |
| [Optimization_Verification_20260908.md](Operations/20260911/Optimization_Verification_20260908.md) | 최적화 변경 및 검증 기록 — 2026-09-08 | [정본](../Docs/Architecture_Guide.md) |
| [Persistence_Evolution_20260911.md](Operations/20260911/Persistence_Evolution_20260911.md) | 저장 구조 확장과 향후 소프트 리셋 준비 | [정본](../Docs/GDD_Appendices/02_DB_Table_Spec.md) |
| [Prelaunch_Security_Defense_Plan_20260908.md](Operations/20260911/Prelaunch_Security_Defense_Plan_20260908.md) | 출시 전 보안 방어 계획 — DungeonExplorers | [정본](../Docs/Operations/Release_Runbook.md) |
| [Security_Hardening_20260908.md](Operations/20260911/Security_Hardening_20260908.md) | 출시 보안 보완 구현·검증 기록 | [정본](../Docs/Operations/Release_Runbook.md) |
| [Skill_Source_Import_20260909.md](Operations/20260911/Skill_Source_Import_20260909.md) | 스킬 원본 테이블 수집 결과 — 2026-09-09 | [정본](../Docs/Asset_Management_Guide.md) |
| [Test_Audit_Cleanup_20260910.md](Operations/20260911/Test_Audit_Cleanup_20260910.md) | 테스트 감사 정리 — 2026-09-10 | [정본](../Docs/Architecture_Guide.md) |
| [Tutorial_Help_Verification_20260911.md](Operations/20260911/Tutorial_Help_Verification_20260911.md) | 튜토리얼·도움말 점검 (2026-09-08) | [정본](../Docs/GameDesignDocument.md) |
| [UI_Branch_Documentation_Audit_20260910.md](Operations/20260911/UI_Branch_Documentation_Audit_20260910.md) | UI 브랜치 기획·구현 문서 대조 — 2026-09-10 | [정본](../Docs/GameDesignDocument.md) |
| [UI_Branch_Merge_Verification_20260908.md](Operations/20260911/UI_Branch_Merge_Verification_20260908.md) | UI 브랜치 통합 코드 리뷰 및 검증 — 2026-09-08 | [정본](../Docs/GameDesignDocument.md) |
| [UI_Review_Fixes_20260910.md](Operations/20260911/UI_Review_Fixes_20260910.md) | UI 리뷰 판정 및 수정 검증 — 2026-09-10 | [정본](../Docs/Architecture_Guide.md) |
| [UI_ScreenRoot_Visibility_Modification_Plan_20260911.md](Operations/20260911/UI_ScreenRoot_Visibility_Modification_Plan_20260911.md) | UI ScreenRoot 표시 상태 보강 방안 | [정본](../Docs/Operations/Runtime_UI_Verification.md) |
| [UI_ScreenRoot_Visibility_Runtime_Test_20260911.md](Operations/20260911/UI_ScreenRoot_Visibility_Runtime_Test_20260911.md) | UI ScreenRoot 표시 상태 변경 전후 런타임 테스트 | [정본](../Docs/Operations/Runtime_UI_Verification.md) |
| [Weapon_Source_Import_20260909.md](Operations/20260911/Weapon_Source_Import_20260909.md) | 무기 원본 수집 결과 — 2026-09-09 | [정본](../Docs/Asset_Management_Guide.md) |

기존 Private Release 문서의 7월 평지 전투 4~12차와 그 안의 8월 후속 기록은 [이전 검증 회차](Verification/Private_Release_Verification_History_20260911.md)에 분리했다. 최근 2회차 요약과 여전히 유효한 미결 항목은 [현행 매트릭스](../Docs/Operations/Private_Release_Verification.md)에 남겼다.

### 기타

| 문서·폴더 | 내용 |
|---|---|
| [`As-built.md`](As-built.md) | 초기 as-built 기록 |
| `QA/` | 회차 QA 스크린샷 |
| `Verification/` | 회차 검증 증거 (마일스톤별 스크린샷 + 요약) |
| `Tools/` | 일회성 마이그레이션 스크립트 (재실행 금지 — 멱등성 없음) |

## 살아남은 규칙이 어디로 갔는가

보관 문서에서 **여전히 유효한 작업 규칙**은 정본으로 이관했다. 아카이브를 뒤지지 않아도 된다.

| 원본 | 규칙 | 이관 위치 |
|---|---|---|
| Remaining_Work_Plan §0.2 | 게이트 초록불 ≠ 완료 (사고 3종) | Release_Runbook 「완료의 정의」 |
| Remaining_Work_Plan §0.3 | 검증 1단위 5단계 + 면제 조건 | Release_Runbook 「검증 1단위」 |
| Remaining_Work_Plan §0.4 | 절대 하지 말 것 8개 | Architecture_Guide §9 |
| Remaining_Work_Plan §0.5 | 셸·도구 주의 | Release_Runbook 「작업 환경 주의」 |
| Boot_Failure_Recovery_Plan §7 | 일괄 치환 사고에서 얻은 규칙 6개 | Architecture_Guide §9 |
| 7차 P-2·P-4 | UI entity 캐시와 raw dirty-signature 부분 렌더 | Architecture_Guide §3 「Manual Presentation Boundary」 |
| 7차 D-4 | 로그인·dirty autosave storage write 상한 | Architecture_Guide §3 「Persistence Policy」 + Release_Runbook 「저장 장애」 |
| 7차 D-6 | 필러 주석은 연 파일에서만 점진 정리 | Architecture_Guide §9 리팩터링 체크리스트 |
| Persistence_Evolution | 영구 영수증·이관·실패 격리·도메인 생명주기와 미구현 리셋 범위 | [부록 02 §4.3~4.7](../Docs/GDD_Appendices/02_DB_Table_Spec.md#43-영구-결제-증거와-저장-확장) |
| Security_Hardening / Prelaunch_Security_Defense_Plan | 불확실한 저장·시장 DEBITED/ACK/outbox 복구, 실제 게시 검증 | [런북](../Docs/Operations/Release_Runbook.md#저장-장애), [Private Release](../Docs/Operations/Private_Release_Verification.md) |
| Weapon_Source_Import / Skill_Source_Import | 참고 카탈로그와 실제 출시 데이터 분리, 미확인 리소스 처리 | [에셋 관리 지침](../Docs/Asset_Management_Guide.md#원본-무기스킬-수집-자료의-사용-경계), 부록 02·13과 DATA/ASSET_EDIT_HERE |
| Diagnostic_Log_Reduction / Test_Audit_Cleanup / UI_Review_Fixes / Architecture_Review | 진단 스위치·실제 메서드 회귀·계정 직렬화·요청 수명 | [Architecture_Guide](../Docs/Architecture_Guide.md), [런북 QA](../Docs/Operations/Release_Runbook.md#정상-부팅과-명시-qa) |
| UI_ScreenRoot_Visibility 계획·실행 기록 | Navigate·전환 완료·화면 소유권 검증 | [Runtime_UI_Verification](../Docs/Operations/Runtime_UI_Verification.md) |
| Private Release 이전 회차 | 구형 전투 수치는 이력 보존, 현재 전투·UI·장시간 실기 미결은 유지 | [현행 검증 매트릭스](../Docs/Operations/Private_Release_Verification.md#현행-탐험ui의-남은-검증) |
| 병합·테마·로딩·레벨·에너지·임무·월정액·폐기 기능 보고 | 구현 계약은 GDD와 담당 부록에 통합, 회차 증거와 분리 | [GDD](../Docs/GameDesignDocument.md), [부록](../Docs/GDD_Appendices/17_Runtime_Implementation_Contract.md) |
