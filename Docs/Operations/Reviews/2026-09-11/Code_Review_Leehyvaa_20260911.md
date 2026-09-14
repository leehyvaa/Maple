# leehyvaa 2026-09-11 변경 검토

## 범위와 작업 상태

한국시간 2026-09-11의 leehyvaa 커밋 9개를 `feature/ui`, HEAD `35c68f31`에서 검토했다.
대상은 `59fdece9`, `e3756f1b`, `56f22366`, `d8f6330c`, `dbf9bac4`,
`406150d1`, `56d73e59`, `df188b31`, `35c68f31`이다.
충성도 전환, 탐험일지/발자국, 로딩 에셋과 병합 결과의 연결을 중심으로 추적했다.
다른 작성자의 기존 전투 구현 전체를 재작성하거나 검증 기준을 낮추지는 않았다.

수정은 작업 트리에 남겼으며 커밋·푸시는 하지 않았다.
검토 시작 전에 존재한 `Docs/Operations/ChatGPT_Oracle_Routing.md` 삭제 상태는 보존했다.

## 확인하여 수정한 문제

### 폐기: 은퇴기록의 충성도 보존

이전 리뷰는 은퇴기록에 충성도가 없는 것을 결함으로 판단해 보존 코드를 추가했으나, 사용자 요구와 맞지 않아 폐기했다. **교관은 충성도가 없고 은퇴기록에도 충성도를 남기지 않는다.**

`PreserveRetiredCareer`의 충성도 복사·복구 및 `ResolveCharacterLoyalty`를 제거했다. 단순 복원만으로는 기존 정규화가 은퇴기록에 0점을 재생성하므로, `ClearRetiredLoyalty`로 기존 기록과 은퇴 대기 스냅샷의 `loyalty`·`favorability`를 제거한다. 스냅샷 생성·확정 전 갱신에서도 두 필드를 제외하며 현역 원본은 변경하지 않는다. 은퇴 확정은 원본 충성도를 제거하고 교관/은퇴 보상 상태의 정규화도 남은 필드를 정리한다. 현역의 +1·상한 100 및 공적 기록은 유지한다.

### P1: 발자국 회전값의 네이티브 타입 불일치

`ExplorationJournalPresenterLogic.Marker`는 숫자 각도를 `UITransformComponent.UIRotation`에 대입했다.
저장소의 네이티브 선언은 해당 속성을 `Vector3`로 정의한다.
`Vector3(0, 0, rotation)`으로 변경하고, 생성 및 재사용 시 타입을 강제하는 테스트 더블로 검증했다.
실제 Maker에서 발생한 예외를 관찰한 것은 아니며, 네이티브 선언과의 불일치 및 호스트 재현에 근거한 수정이다.

### P2: 연속 일지 갱신이 대기 중인 스크롤을 덮어씀

일지는 레이아웃 갱신 뒤 스크롤을 지연 적용한다. 그 전에 다음 응답이 도착하면 적용 전의 화면 위치를
읽어 최신 기록 자동 추적을 끊거나, 사용자가 읽던 과거 기록의 위치를 밀어냈다.
대기 중인 목표 위치가 있으면 이를 다음 계산의 기준으로 이어받도록 수정했다.
최신 기록 추적과 과거 기록 열람 두 시나리오 모두 수정 전 실패, 수정 후 통과했다.

### P2: 새 클래스 등록 및 탐험일지 검증 누락

탐험일지 Domain/Presenter/Fixture 세 클래스가 역할 레지스트리에 없어 공용 아키텍처 계약 검사가 실패했다.
세 역할을 명시적으로 등록했다. 존재하던 `ExplorationJournalFixtureLogic.Run`의 19개 검증도 공용
명시적 진단 실행기에 연결했다. 게임 시작 시 자동 실행하도록 바꾸지는 않았다.
새 호스트 회귀 검사와 충성도 회귀 검사를 `run_architecture_review.cjs`에 연결했다.

탐험일지 번역 키 33개가 `ContentLocaleKeys.csv` 끝에 추가되어 정규 생성 결과와 순서가 달랐다.
정규 Phase10 생성기의 dry-run에서 해당 파일만 달라지는 것을 확인한 뒤 그 생성기로 정렬을 반영했다.
키 이름·문구·행 수는 바꾸지 않았으며 `audit_phase10_data.cjs`는 이제 통과한다.

### P2: 로딩 재생성이 무관한 공유 번역 레코드까지 다시 씀

기존 로딩 생성기는 공유 번역 전체와 키 목록을 다시 정렬·직렬화했다.
탐험일지의 앞 공백이 있는 영문 문구 등 무관한 레코드까지 표현과 순서가 바뀌는 것을 재현했다.
생성기가 소유한 `ui.loading.*` 레코드만 갱신하고 다른 번역의 순서·공백·인용부호·여러 줄 셀을
보존하도록 수정했다. 기본 dry-run, 명시적 publish, 출력 계획 후 원자적 반영은 유지했다.
협곡의 테마 ID는 CANYON이지만 기존 로딩 식별자는 의도적으로 UNDERWATER 이름을 유지한다.
기존 `stableId` 호환 규칙을 보존하고 회귀 검사로 고정했으며, 이름만 다른 것을 오류로 취급하지 않았다.

### P3: 보상 이름이 빈 문자열이면 항목 식별자가 표시되지 않음

Lua에서는 빈 문자열도 참이므로 `displayName or templateId`는 빈 이름을 대체하지 못한다.
빈 문자열 여부를 명시적으로 검사하여 보상 이름이 없을 때 `templateId`를 표시하도록 했다.
이름이 있는 항목과 수량 부호는 기존대로 유지한다.

## 재검토에서 추가 수정한 문제

로딩 생성기의 새 원문 보존 처리는 공용 CSV 파서가 허용하는 마지막 빈 줄을 실제 데이터 행으로 세어 `raw/logical CSV row count mismatch` 오류를 발생시켰다. 기존 회귀 입력에 마지막 빈 줄을 추가하여 실패를 재현했다. 빈 레코드를 데이터 행 비교에서 분리하고 원래 끝 빈 줄을 유지하도록 수정했으며 재실행 멱등성도 통과했다.

## 최종 검증 (호스트와 Maker 구분)

- 공용 호스트 검사 `node tools/msw/tests/run_architecture_review.cjs`: 13개 묶음 통과. 이후 추가한 충성도 시나리오는 개별 재실행으로 총 9개 모두 통과했다. 현역 보존, 구형 이관, 기존 은퇴기록 정리, 스냅샷 생성·갱신, 교관 전환과 시설 상태 정규화, 반복 실행을 포함한다.
- 로딩 생성·에셋 검사: 마지막 빈 줄 문제 보완 후 3개 통과. 실제 프로젝트에서 생성기 dry-run의 출력 5개 모두 무변경. 원격 리소스 전체의 접근성과 화면 품질을 보증하는 검사는 아니다.
- `audit_phase10_data.cjs`: 번역/키 2,925개, `ok: true`, `failures: []`. `git diff --check` 통과.
- Maker: CoreVersion 26.7.0.0, map01(TileMapMode 0), Refresh 후 빌드 Error 0 / Warning 15 / Info 666. 경고는 변경 대상 밖의 메서드에 있으며 0건이라고 보고하지 않는다.
- 새 Play에서 서버 fixture 실행: 공적 기록 8개, 충성도 8개, 탐험일지 19개 모두 실패 0.
- 별도 서버 임시 테이블 검사: 현역 42점 유지, 대기 스냅샷·은퇴기록·교관 충성도 nil, 기존 필드 제거 및 재실행 무변경. 실제 사용자 대원을 은퇴시키는 방식으로 검증하지 않았다.
- 클라이언트는 `Navigate("OPEN_MANUAL", "")` 후 `TRANSITION_DONE ... screen=MANUAL_DUNGEON`과 `OWNER_INVARIANT_OK ... modalCount=1`을 확인했다. 해당 화면에서 임시 입력으로 실제 Presenter와 네이티브 컴포넌트를 검사했다. 연속 갱신의 최신 추적 목표 1 및 지연 적용 후 실제 스크롤 위치 1, Marker 생성·재사용의 Vector3 회전 45도, 빈 보상명 fallback을 로그·assert로 확인했다. 자연스러운 사용자 조작 전체나 화면 픽셀 품질을 판정한 것은 아니다.
- 위 새 Play 검사 중 normal 로그 Error/Warning 0. 시작 일러스트의 REVEAL/END도 확인했다. 마지막에는 Play를 종료하여 edit 상태로 돌렸다.

주요 긍정 로그:

```text
DE-REVIEW FIXTURES career=8/0 loyalty=8/0 journal=19/0
DE-REVIEW RETIREMENT_NO_LOYALTY_OK active=42 snapshot=nil archive=nil instructor=nil
DE-REVIEW NATIVE_JOURNAL_FOLLOW_OK target=1.0
DE-REVIEW NATIVE_MARKER_ROTATION_OK z=45.0
DE-REVIEW NATIVE_REWARD_FALLBACK_OK
DE-REVIEW NATIVE_SCROLL_APPLIED_OK position=1.0
```

## 문서 반영과 범위

`GameDesignDocument.md`, 부록 02(DB)·09(캐릭터 성장)·16(UI), `Architecture_Guide.md`, 카탈로그 `DATA_EDIT_HERE.md`에 교관·은퇴기록의 충성도 부재를 명시했다. 공적 기록의 보존과 현역의 충성도 규칙은 유지한다. 로딩 데이터 설명도 마지막 빈 줄 보존 규칙에 맞췄다.

다른 에이전트의 탐험일지 회전·스크롤·보상명 보완, fixture 연결, 역할 등록, 번역 키 정렬, 로딩 에셋 검사 변경은 유지한다. 기존 Oracle 라우팅 문서 삭제 상태는 이전 리뷰 시작 전 변경으로 보고되어 있으며 이번 작업에서 변경하지 않았다. 스테이징·커밋·푸시는 하지 않았다.

기존 리뷰에서 보고한 전체 릴리스 감사 실패 항목(전투 실행 증거 시점, UI/아키텍처 예산, 일부 번역 감사)은 이번 변경 검토의 통과와 별개다. 이번에 전체 릴리스 승인을 내리거나 해당 감사의 실패를 해결했다고 주장하지 않는다.
