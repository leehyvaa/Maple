# 최근 1주 구현 코드리뷰 — 2026-09-22 11:26 시작

## 요청과 범위

사용자 요청은 최근 1주 구현을 검토하고 실제로 유의미한 결함만 수정하는 것이다. 이미 정상인 코드의 미세 개선이나 취향에 따른 리팩터링은 제외하며, Git 커밋은 하지 않는다.

- 기간: 2026-09-15 00:00 KST부터 검토 시작 시점까지, Git 이력 132개 커밋.
- HEAD: `a9fa163662c89cf66ca292af39dfde6b4633a6c0`.
- 주간 비교 기준: `6b92b8ca396dfda2e19f8cf47a29e220da0a47d0`.
- 브랜치: `feature/post-ui4-followup`.
- 시작 당시 변경·미추적 109개 경로의 상태와 SHA-256, HEAD 및 Git 인덱스를 `baseline.json`에 보존했다.

주간 변경 목록에서 실제 호출·실패·재시도·저장 경로를 선별해 검토했다. 전체 변경 줄의 전수 검증이나 모든 게임 동작의 무결함을 증명한 작업은 아니다. 이전 리뷰에서 수정한 Shop 요청 소유권, 우편/운영 처리, 분석기 가져오기·반출·장비 투영·거래별 검산·scope 분리 등은 이번에 새로 발견하거나 수정한 항목으로 집계하지 않는다.

## 최종 결과

세 검토 범위에서 **새로 확정한 유의미한 제품 결함 0건, 제품 코드 수정 0건, 기존 테스트 수정 0건**이다. 실제로 실행한 회귀는 Python 테스트 41개와 Node 회귀 파일 2개이며 모두 통과했다. 전투·탐험 담당은 읽기 전용 호출 경로 검토만 수행했으므로 그 범위의 별도 테스트를 실행 수에 포함하지 않는다.

## Prime 검토 결과

새로 확정한 유의미한 결함은 0건이며 제품·기존 테스트 수정은 없다.

문의 통합 자료의 서버 내보내기부터 PC 수신·오프라인 열람까지 다음 경계를 확인했다.

| 대상 | 확인 경계 |
|---|---|
| `RootDesk/MyDesk/Support/Application/SupportCaseEvidenceLogic.mlua:65-117` | 권한 재검사, ticket/profile 바인딩, 감사 기록, 캐시 token과 만료, UTF-8 조각 분할 |
| `RootDesk/MyDesk/Support/Storage/SupportCaseDiscordStorageLogic.mlua:36-141` | 전송 대기 상한, 실제 Base64 payload, 권한·설정 재검사, 전송 재시도와 종료 상태 |
| `tools/msw/support_case_receiver.py:87-237` | 발신 webhook·world·manifest 검사, 중복/순서 역전/재시작, 완전성 확인, 저장 실패와 페이지 실패 시 커서 보존 |
| `tools/msw/support_case_html.py:17-95` | 임의 텍스트 비실행, 원본 JSON 보존, 안전한 파일명, 임시 파일에서 완성 파일로 원자적 교체 |
| `tools/msw/support_case_review.py:14-79,112-143` | 조각 재조립과 충돌 거절, 조회 실패를 미지급 확정으로 해석하지 않는 경계, 재현 자료 출력 |
| `tools/msw/support_case_timeline.js:6-48,68-106` 및 `support_case_download.js:6-46` | 시간 미상·겹친 묶음 보존, 필터 자료와 원본 구분, 원본의 다른 근거 보존, 조각 충돌과 불완전 자료 거절 |

관련 주간 추가 근거는 `a578f933` 및 `c7e2f381`이다. 분석기 CLI/계약 파일도 읽었으나 새 결함을 확정하지 않았고 별도 수정이나 분석기 전체 테스트는 하지 않았다.

## 실제 실행한 Prime 검증

아래 결과는 이번 세션의 실행 결과만 집계한다. `prime-validation.json`에도 정확한 명령과 세션을 기록했다.

| 명령 | 결과 |
|---|---|
| `python -B tools/msw/tests/tooling/support_case_review_regression.py` | 5 tests PASS, exit 0 |
| `python -B tools/msw/tests/storage/support_case_transport_regression.py` | 8 tests PASS, exit 0 |
| `python -B tools/msw/tests/storage/support_case_html_regression.py` | 4 tests PASS, exit 0 |
| `node --test tools/msw/tests/storage/support_case_timeline_regression.cjs tools/msw/tests/storage/support_case_download_regression.cjs` | Node test 파일 2개 PASS, exit 0 |
| `node tools/msw/architecture_contract_regression.cjs` | scripts 615, payloadOwners 13, registeredScreens 36, supportContracts 71, failures 0, exit 0 |
| `git diff --check` | exit 0 |

문의 회귀의 terminal session은 `57869`, 구조/diff 검사는 `47270`이다. 문의 회귀는 Python 테스트 메서드 17개와 Node 회귀 파일 2개다. Node 파일 안의 assertion 수를 별도 테스트 수처럼 부풀리지 않는다. 기존 LF/CRLF 변환 경고는 있었지만 diff 오류는 없었으며 개행을 정리하는 수정은 하지 않았다.

## 성장·경제 독립 검토

worker-2의 읽기 전용 검토에서 새로 확정한 제품 결함은 0건이다. 제품·테스트·fixture 수정은 없었다.

주간 핵심 커밋 `6f6b05e`의 고유스킬 단계 해금·장착 선택·전승, `2adb902`의 은퇴 교관 고정·시설 포인트를 Request → Application → Domain → Persistence 경로로 확인했다. 고유스킬 선택의 버전·중복 요청·활성 작업 검사, 은퇴 후보 서버 검증과 claim 재시도, 시설 포인트와 지갑 비용의 동시 차감 및 rollback이 검토 범위다.

| 이번 세션에 실행한 명령 | 결과 |
|---|---|
| `python tools/msw/tests/lifecycle/unique_selection_inheritance_regression.py` | 8 tests PASS, exit 0 |
| `python tools/msw/tests/lifecycle/retirement_claim_retry_regression.py` | 8 tests PASS, exit 0 |
| `python tools/msw/tests/lifecycle/facility_upgrade_retry_regression.py` | 8 tests PASS, exit 0 |

총 24개 테스트가 통과했고 setup 오류는 없었다. 위 명령에는 `-B`를 사용하지 않았으므로 Prime의 `python -B` 실행 명령과 구분해 그대로 기록했다.

## 전투·탐험 독립 검토

worker-1은 전술행동, 획득 가방·약탈·정산, 수동 리플레이 아카이브·RunHistory, 전승 고유스킬 전투 호출 경계를 읽기 전용으로 검토했고 신규 확정 결함 0건을 보고했다. 이전에 수정된 몬스터 DoT 스케줄러와 전승 방벽은 중복 지적하지 않았다.

- 전술 AMBUSH: `ManualExplorationPartyDomainLogic.mlua:88-106`, `ManualExplorationCommandDomainLogic.mlua:204-219`, `ExplorationRunQueryLogic.mlua:5-19`의 노드 제한 효과와 기존 회귀 계약을 확인했다.
- 획득·약탈·정산: `ManualProgressionCargoSupportLogic.mlua:377-467`, `SettlementRewardSupportLogic.mlua:533-545`, `ExplorationSettlementApplicationLogic.mlua:323-405`의 materialize 완료 표시, legacy 약탈 이력 검증, 같은 simulation의 정산 인계를 확인했다.
- 수동 리플레이·기록: `ClaimManual:211-290`의 정산·기록 UoW와 `RunHistoryComponent.mlua:63-103`의 저장 후 삭제 예약, 아카이브 저장·로드의 정확한 runId 바인딩을 확인했다.
- 전승 고유스킬: `UniqueSkillEvolutionCombatLogic.mlua:55-110,257-317`의 단계별 상태·기한·마나 시전 순서와 BeginAction / AfterHit / TryCast 호출 연결을 확인했다.

해당 담당자의 제품·테스트 WRITE는 0이다. 이 범위의 신규 회귀 실행은 없으며 PASS 수를 부여하지 않는다. 읽기 전용 조사 명령의 exit 0은 회귀 통과 수와 별개다.

## 기존 작업 보존

`preservation.json`은 시작 당시 변경·미추적 109개 경로의 SHA-256/부재 상태가 모두 같고, HEAD·Git 인덱스도 그대로이며 staged diff가 비어 있음을 확인한다. 새 경로는 이 `weekly-review-1126/` 증거 폴더 안의 기록뿐이다. 기존 리뷰 수정 및 진행 중 작업을 이번 세션의 변경으로 집계하지 않았다.

## 검증의 한계와 변경 정책

Maker 빌드·Play, 실제 브라우저 화면, 게시 월드, 운영 DB 및 실제 Discord/HTTPS 서비스는 실행하지 않았다. 호스트 테스트에서 실제 mLua 메서드를 실행한 결과도 Maker 런타임 검증으로 확대하지 않는다. 저장 실패 포트와 Discord 응답은 기존 테스트의 격리된 대역이며 실서비스 호출이 아니다.

장기 밸런스 시뮬레이션, 운영 자료 접근, 게임 CSV 수정, 공용 테스트 하네스 수정, 기존 assertion 완화는 하지 않았다. 제품 구현 변화가 없으므로 기획·설계 문서 영향은 없다. 이 리뷰의 증거 폴더 외에는 작성하지 않으며, 커밋·스테이징·reset·checkout·clean은 수행하지 않는다.
