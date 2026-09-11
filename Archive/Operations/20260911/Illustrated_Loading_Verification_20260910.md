> 2026-09-11 보관: 날짜별 작업·검증 기록을 현행 지침에서 분리했다. **지시문 재실행 금지.** 아래 구현·수치·완료 여부는 작성 당시 기록이며 현재 계약은 [현행 정본](../../../Docs/GameDesignDocument.md)을 따른다. 보관 자체는 남은 문제의 해결을 뜻하지 않는다. 미결 검증은 [Private Release 매트릭스](../../../Docs/Operations/Private_Release_Verification.md), 구조·감사 미결은 [아키텍처 감사 보고서](../../../Docs/Architecture_Audit_Report.md)에서 관리한다.

# 최초 실행·탐험 일러스트 로딩 검증

> 아래 이미지 생성·UNDERWATER 로그와 시간 측정은 최초 검증 기록이다. 현재 5개 테마는 FOREST/LAVA/SNOW/RUINS/CANYON이며 협곡 그림은 후속 교체된 LoadingScreenData.csv의 RUID를 사용한다. 시작마다 팁 하나를 테마/COMMON 풀에서 50:50으로 고르고, 탐험만 이미지 준비 후 최소 4초 기다린다. 현재 계약은 [UI 명세](../../../Docs/GDD_Appendices/16_UI_Implementation_Spec.md)를 따른다.

- 테마 5장과 로딩바 1개를 내장 image_gen으로 생성하고 월드 그룹 D3vBO에 등록했다. 원본·RUID·프롬프트 설명: `Assets/Loading/`.
- 최초 실행: FOREST/LAVA/SNOW/UNDERWATER 선택 로그, 이미지 preload와 본부 데이터 완료 후 종료를 확인했다. 전체 5개 리소스 preload 성공도 별도 확인했다.
- 수동 탐험: Navigate로 던전 선택창 진입 → 기존 버튼 핸들러의 소대/던전/인원 선택·확정 → 서버 StartRun 성공 → 이미지 표시 4.0135초 후 REVEAL. 최종 MANUAL_DUNGEON/IDLE 확인.
- 자동 탐험: Navigate로 전략창 진입 → SubmitAutoDispatch 버튼 핸들러 → 서버 성공 → 최소 대기 후 OPEN_AUTO_REPLAY. 최종 화산 테마의 REVEAL은 4.6105초이며 그 뒤 재생이 진행됐다. 전략창을 여는 동안 일러스트는 비활성이다.
- 일반 정비·던전 선택·임무/업적 화면의 TRANSITION_DONE과 검은 오버레이 비활성을 확인했다.
- 팁: 모든 테마에 대해 poolRoll 0.49는 테마 전용, 0.5는 COMMON. VOLCANO/GLACIER 별칭과 오래된 완료 티켓 거부를 확인했다.
- 최종 UI: 로딩바/배경 바의 y·pivot 일치, 그림과 바 alpha=1, 종료 후 Root 비활성 및 전환 유휴 상태를 로그로 확인했다. 스크린샷은 화산 전체 그림과 하단 UI의 대분류 배치 확인에만 사용했다.
- 테스트 계정의 13개 영구 상태를 저장해 두고 수동/자동 테스트 뒤 Hydrate 및 SaveEveryDomainAtomicAndWait로 복원했다.

## 체크 결과

Maker 최종 빌드 Error 0, 기존 Warning 15. 최종 실행에서 이 변경에 해당하는 런타임 오류 없음. architecture_contract_regression, audit_phase10_data, audit_security_hardening, audit_self_call_resolution, git diff --check 통과.

전체 audit_localization은 기존 dimension_crystal 번역 소유 파일 불일치, 기존 화면 하드코딩, 기존 생성 UI 고아 키 때문에 미통과다. 추가한 ui.loading.* 네임스페이스는 Adventure 분할 계약에 등록했고 신규 키 오류는 없다. UIBuilder 구조 검증은 오류 0이며 PNG의 투명 여백을 포함한 로딩바 사각형이 하단을 넘어가는 배치 관련 lint 경고는 남아 있다.

증거 로그: `tools/msw/fixtures/illustrated_loading_runtime_20260910.json`.
동기화한 문서: GameDesignDocument, 부록 10, Architecture_Guide, StateMachine_Matrix, Runtime_UI_Verification, DATA_EDIT_HERE, ASSET_EDIT_HERE.
