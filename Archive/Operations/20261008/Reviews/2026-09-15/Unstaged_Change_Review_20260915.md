# 미커밋 변경 검토 — 2026-09-15

검토 결과: **게임 코드의 네 가지 수정은 의도와 구현이 타당해 유지한다. 롤백할 변경은 발견하지 못했다. 기존 스카우트 회귀의 메서드 로딩 누락 한 곳을 보완했다.** 전체 프로젝트 또는 엔진 검증 통과 판정은 아니다.

사용자가 Loop를 중단했다고 확인한 상태에서 검토했다. 기준은 feature/ui3, HEAD 6b92b8ca396dfda2e19f8cf47a29e220da0a47d0 및 시작 시 tracked 12개·untracked 8개다. 다섯 게임 스크립트, 세 설계 문서, 검토 기록, 테스트 네 개와 등록 내용을 대조했다. 원문과 binary diff는 시스템 임시 폴더 C:/Users/k05n1/AppData/Local/Temp/DungeonExplorers-loop-audit-o9Hr15에 보존했다.

| 변경 | 의도·근거 | 판정 |
|---|---|---|
| 성격 선택 재전송 | CharacterMetaApplicationLogic:709의 완료 operation 조회. 이전 승급의 선택 요청이 다음 승급의 새 PENDING 후보를 소비하던 문제를 막는다. 기존 메타 원장을 재사용하며 새 요청·저장 실패 복원·현재 응답 경로를 보존한다. | 유지 |
| 자동 정산 표식 정리 | CharacterMetaDomainLogic:302와 ExplorationSettlementApplicationLogic:77. ACK는 PendingJobs에서 job을 제거하지만 Characters의 job별 표식은 계속 누적됐다. 실제 저장 codec/262144바이트 제한으로 다음 저장 거절을 재현했다. 현재 전체 PendingJobs의 jobId 및 legacy 슬롯 키는 남기고 기존 정산 UoW에서만 정리한다. | 유지 |
| 자동 인계 직후 취소 | PlayerRunStateSupportLogic:590. 실제 초기 자동 run은 turn/commandIndex가 0이므로 즉시 수동 인계 후 일반 취소 가드를 통과했다. 기존 GDD10:172·GDD12:270·GDD17:29가 live 자동의 시작 비용 환불·출전 전 복원을 금지한다. 정상 수동 취소와 layoutRecoveryRequired 예외는 유지한다. | 유지 |
| 구형 이벤트 배열 정규화 | PlayerGameplayFactOutboxComponent:27/92. GetData/ValidatePayload가 이미 수용하던 배열을 CreateWorkingCopy도 정규화한다. 이전에는 Stage가 문자열 키로 추가한 새 fact를 CopyJsonSafe가 버렸다. 같은 원문과 읽기 캐시는 보존하며 분리된 명령 복사본에만 변환을 적용한다. | 유지 |

새 테스트 네 파일의 16개 unittest는 통과했다. 같은 테스트를 수정 전 HEAD의 다섯 게임 소스로 실행하면 네 항목 모두 해당 동작 오류로 실패했다. 원래 작업 파일은 되돌리지 않고 Python 파일 읽기에만 HEAD 소스를 주입했다. 자동 기록의 근거뿐 아니라 호출자·실제 저장 순서·정규화·실패 복원·기존 기획을 직접 확인했다.

추가 발견 및 보완: 새 NormalizeData를 호출하는 GetData/CreateWorkingCopy를 기존 scout_instant_deadline_regression.py가 선택적으로 불러오면서 NormalizeData 자체는 누락했다. 이를 공유하는 scout_instant_job_binding_regression.py도 nil method로 실패했다. **scout_instant_deadline_regression.py:31에 실제 NormalizeData 로딩 한 항목만 추가했다.** assertion이나 게임 코드는 바꾸지 않았다. 두 파일은 HEAD에서는 통과, 검토 시작 상태에서는 실패, 보완 후 총 8개 unittest 통과다. 게임 기획·설계의 추가 문서 영향은 없다.

핵심 회귀 실행은 node tools/msw/tests/run_architecture_review.cjs --suite core다. 첫 실행 45개 파일/289개 unittest 중 파일 기준 41개 통과, 위 보완 뒤 두 파일의 재실행 통과로 **43/45개 파일 통과 확인**이다. 다른 41개 결과는 재사용했다. 전체 suite를 통과했다고 표시하지 않는다. 남은 실패는 HEAD 비교에서도 동일하다.

- review2_request_lifecycle_regression.py:115 — 접속 종료 중 예외 문자열 숨김 assertion 실패. 이번 다섯 게임 변경과 무관한 기존 실패이며 실제 개인정보 노출을 재현했다는 뜻은 아니다.
- promotion_accelerator_deadline_regression.py — 이미 폐지한 승급 가속 기능의 과거 동작을 기대한다. 실제 FacilityJobApplicationLogic:437은 FEATURE_DISABLED를 반환하며 GDD 본문:481·부록12:435와 일치한다. 테스트를 통과시키기 위해 폐지 기능을 복구하지 않았다.

Maker는 stop(이미 edit) → 기존 로그 보존 → clear_logs → refresh → build/normal 로그를 확인했다. Build Error 0, Warning 16이며 경고 내용·위치는 이전 로그와 같다. 그러나 **RootDesk/MyDesk/monthly-support-contract.sprite에서 LEA-3021, ContentProto.Json.Id InvalidValue**가 발생했다. 이 파일은 HEAD와 동일하고 이번 diff에 포함되지 않는다(최근 변경 commit 946018f6). 가져오기 오류를 남긴 상태에서 Play·엔진 동작·native 저장/재접속의 성공을 주장하지 않는다. Maker는 edit 상태다.

설계 문서 검토: DB 부록의 표식 수명/UoW 책임, 성장 부록의 보존된 완료 요청 처리 설명은 구현과 일치한다. StateMachine_Matrix:49의 v7 월정액 메소 설명도 기존 SettlementLogic:48–75의 보존율·성격 보너스 → 마나석 환전 → 동결 월정액 배수 순서와 일치한다. 테스트 등록은 실제 경로/분류와 일치한다. 예전 증거의 일부 지문 차이는 이후 helper·문서·등록 변경이며 상세 비교는 증거에 보존했다.

게임 코드 추가 수정 0, 롤백 0. 검토 기록을 제외한 시작 20개 파일의 원문은 보존했고, 테스트 설정 1줄 및 본 보고서/증거만 추가했다. commit·staging·branch 전환·reset·clean·Archive/.ai-bridge·엔진 메타데이터 수정은 수행하지 않았다.

자세한 명령 결과·지문·전후 비교·한계: [검증 증거](../../../../../Docs/Operations/ReviewEvidence/2026-09-15/unstaged_change_review_20260915.json).
