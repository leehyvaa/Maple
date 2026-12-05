# DungeonExplorers Private Release 검증 매트릭스

> 탐험 진행·저장의 최신 확인 범위는 [2026-09-14 전투 확정·재접속·수동 전환 검증](../../Archive/Operations/20261008/Exploration_Battle_Commit_Verification.md), 보드 전투의 선행 확인은 [2026-09-11 전투·UI 병합 검증](../../Archive/Operations/20260911/Develop_UI_Merge_Verification_20260911.md)을 따른다. 연결된 실행 결과는 각 검증 당시 이력이며 현재 코드의 새 실행 근거로 사용하지 않는다. Private Release 미실행 항목은 여전히 별도 검증 대상이다.

## 환경 경계

- Maker Play의 저장소는 Release와 분리된다.
- Private Release의 공개 소대, 이적시장, 연맹, 챔피언십은 GlobalDataStorage를 사용한다.
- 공개 payload에는 UserId, ProfileCode 원문, DataStorage key, 전투 seed를 포함하지 않는다.
- 다중 사용자 합격은 같은 Private Release에 서로 다른 계정 2개 이상이 동시에 접속해야 확정한다.

## 자동·로그 검증

| 항목 | 합격 조건 |
|---|---|
| 환경 감지 | durable shared storage가 Release에서 활성화됨 |
| 2인 이상 접속 | connected=2 이상, multi-user ready |
| 소대 공개 | 두 계정 모두 snapshot 게시 성공 |
| 상대 조회 | 각 계정이 자기 snapshot을 제외한 상대 snapshot을 1개 이상 조회 |
| 개인정보 제거 | privateUserId와 storageKey가 빈 문자열 |
| 연맹 CAS | 동시 기여 후 금고 합계 유실 없음, 제한된 재시도 안에 성공 |
| 챔피언십 중복 등록 | 같은 operation ID 재전송 시 duplicate 처리 |
| 이적시장 경쟁 | 동시 입찰의 listing version 직렬화, outbid 환불과 낙찰 인계 멱등 적용 |
| Maker/Release 격리 | Maker의 공유 상태가 Release 조회에 나타나지 않음 |

## 게시 환경 추가 필수 검증 (미실행)

아래는 실제 게시 환경에서 수행할 항목이며 완료 기록이 아니다. Maker 통합 검증의 거래소 조회 OK와 우편함 `FEATURE_DISABLED`, 아카이브 메모리 대역 결과는 [통합 기록](../../Archive/Operations/20260911/UI_Branch_Merge_Verification_20260908.md)을 따른다.

| 영역 | 합격 조건 |
|---|---|
| 시장 재시도·용량 | 같은 action ID의 매물/금액 변경 거부, 분할 저장의 원본·미수령 권리 보존, 부분 실패·응답 유실·재접속의 단일 COMMITTED/COMPENSATED 종결 |
| 시장 ACK·방출 | 전역 결정→로컬 저장→ACK 단계별 중단 후 중복 환불 없음. 2026-10-21부터 방출은 매물을 만들지 않으므로 방출 응답 유실·재접속 재시도의 단일 지급, 구형 outbox 행의 게시 없는 ACK, 구형 RELEASE_PENDING·무입찰 유저 매물의 권리 없는 종료와 입찰 중 구형 경매의 정상 낙찰을 확인 |
| 유료 영수증 | 실제 플랫폼 콜백 재전달·응답 유실·재접속에서 Resources/PlayerCore/영수증 3-key 일관성, 중복 지급 없음 |
| 챔피언십 아카이브 | 실제 DataStorage manifest+조각 원자 저장, 다른 인스턴스 조회·재시작 복원, 누락/경합/손상 거부 및 실제 용량·지연 측정 |
| 탐험 확정 전투 | 수동·자동 전투 중 반복 종료·재접속 시 같은 battleId·전체 cue·결과 복원, 최종 전투 ACK 전 정산 차단, 중복 ACK의 피해·보상 재적용 없음 |
| 자동→수동 인계 | 전투 중 예약·ACK/인계 응답 유실·재접속, 다른 ActiveRun 거절, 동일 run·대원 잠금 및 리그 모드 일관성, 비용 재소모 없음 |
| 자동 진행·정산 저장 | 별도 전투 이력 참조 재사용, 큰 정산 manifest 복원·삭제, 누락 청크·저장 실패·크기 초과 처리 및 실제 동시 RPC·저장 크레딧·지연 측정 |
| LiveOps | 인스턴스 간 revision 방송, 알림 병합, 알림 유실 뒤 30초 재조회 복구, 실패 시 마지막 정상값 유지 |
| 운영 권한 | 일반 계정의 운영 명령·타인 Bridge 요청 거부, 실제 Room의 Logic별/총량 rate limit과 재접속 상태 정리 |
| 첫 시장 key와 서버 간 경합 | 서로 다른 계정 2개·서버 2개에서 빈 key 동시 생성과 실제 CAS 충돌을 확인. 기존 key를 정상 조회한 결과로 대체하지 않음 |
| 결제 상품·이행 | 월정액 상품 ID `H7TIPAQXX` 연결 완료. 실제 테스트 구매 후 판매 종료·동일 영수증 재전달·저장 실패 재전달 시 단일 이행, 이미 성립한 구매 정의 보존 |
| 저장 종료·동시 지급 | 정산 저장 대기 중 월정액/구매 지급과 이탈을 교차 실행. 저장 성공·실패, 30초 종료 대기 소진과 재접속 복구를 구분해 확인 |
| 정상 요청량·저장 크레딧 | UI 요청 burst·queue 거절/재시도·시장 payload·저장 Credit 및 장시간 누적을 실제 서버에서 측정 |
| 시장·우편 화면 | 빈 우편함 직렬화, 방출 견적 확인·취소·재조회와 늦은 응답을 실제 활성 기능에서 확인. `FEATURE_DISABLED` 응답을 조회 성공으로 집계하지 않음 |

## 이적시장 수정 — 2026-10-13, 호스트 코드 검증 완료

> 현재 상태(2026-10-21~): 아래 2026-10-13 세 절의 방출 매물 정책(첫 입찰 전 7일·첫 입찰 후 24시간, `PublishRelease`·타인 REFRESH의 outbox 공개 복구, 최초 공개의 `publishedAtUtcMs`)은 당시 기록이다. 지금 방출은 매물을 만들지 않는 계정 단독 저장이고, 구형 outbox 행은 게시 없이 로컬 ACK만 한다. 시장 REFRESH의 `RetireLegacyUserListings`가 구형 예약·무입찰 유저 매물을 닫으며, 입찰이 성립한 구형 경매만 마감까지 정산한다.

심층 리뷰에서 발견한 다섯 결함을 수정했다. 사용자가 확정한 정책은 **첫 입찰 없이 최대 7일 대기, 첫 입찰 후 고정 24시간 경매**다. 이후 입찰로 마감을 연장하지 않으며 성립한 입찰의 사용자 취소 경로는 없다. 같은 최고 입찰자의 증액은 차액만 차감한다. 사용자 지시로 이번 수정 후에는 Maker를 호출하지 않았다.

| 수정 전 결함 | 반영한 수정 | 호스트 회귀 근거 |
|---|---|---|
| 환불이 우편 없이 잔액에 자동 합산됨 | 경쟁 입찰 환불권을 MARKET 우편의 메소 첨부로 표시하고 [받기]/[모두 받기]에서만 지급한다. 기존 지급 영수증은 재지급 없이 ACK를 복구한다 | 신규·구형 긴 환불 ID, 타인 권리 거절, 단일 지급, 저장 실패 롤백, ACK 실패 후 재접속, 구형 boolean 영수증 |
| 공개 24개 상한 밖의 매물이 숨겨지고 입찰도 불가 | 서버 페이지 조회와 전체/내 최고 입찰 필터를 추가하고 저장 상태에서 입찰 대상을 검증한다. 현행 UI는 페이지당 6행이다 | 61개 매물 전체 접근, 상한 밖 매물 입찰, 페이지 선택·탭 전환·늦은 응답·입찰 후 현재 페이지 갱신 |
| 누적 미수령 권리로 단일 Update 용량이 차서 전체 거래 중단 | 기존 주소와 논리 schema 1을 유지하고 큰 상태만 MARKET_PARTS_1 불변 조각과 작은 CAS head로 저장한다 | 900개 오프라인 환불권을 유지한 상태에서 입찰·방출 지속, 원본 보관, UTF-8 경계, 부분 ACK·CAS 경합·불확실 응답·조각 누락/손상·다음 페이지 실패 |
| 무관한 우편/다른 매물 변경이 준비한 입찰을 거절 | 새 의도에 listingVersion을 추가하고 해당 매물 변경을 비교한다. 전역 버전 역행 차단과 기존 결정 우선 조회는 유지한다 | 다른 유저 READ_MAIL 뒤 입찰 성공, 같은 매물 변경 거절, listingVersion 없는 구형 의도의 종전 전역 비교 |
| 무입찰 만료를 한 건씩 처리하며 낙찰 우편이 지연 | 유료 경매부터 정렬하여 마감된 모든 매물을 한 REFRESH에서 정산한다 | 무입찰 만료 적체와 유료 경매 혼합, 낙찰권 누락/중복 없음, 7일·24시간 경계 |

검증한 실행:

- `python -X utf8 -m unittest discover -s tools/msw/tests/economy -p 'market_*regression.py'`: **82개 통과**. 신규 `market_review_fixes_regression.py` 24개를 포함한다.
- `market_request_state_regression.py`: **20개 통과**. `mailbox_request_state_regression.py`: **14개 통과**. 환불 첨부의 단일 보상 연출, 대원 연출 중복 방지, 응답 유실 뒤 조회 복구도 포함한다.
- `python -X utf8 tools/msw/security_hardening_regression.py`: **180개 시나리오·506개 RPC 경계 통과**, 실제 mLua 메서드 본문 1,498개를 호스트 Lua 5.4에서 로드했다.
- `audit_self_call_resolution.cjs`: **836개 스크립트 통과**. `git diff --check`: 통과.
- `audit_security_hardening.cjs`: **기존 오류 10개 유지**. 지원 문의 RPC 3개의 직렬화 순서, `SkillShowcasePresetBridgeLogic:Request`의 rate/소유권/envelope/직렬화/integer 경계 및 그에 따른 manifest 개수 불일치다. 이번 수정 파일만 HEAD 내용으로 읽게 하는 읽기 전용 baseline 비교에서도 같은 10개 오류였다. 새 페이지 RPC의 rate 행과 manifest는 169행으로 함께 갱신했다. 검사 기준을 낮추거나 이 실패를 통과로 처리하지 않았다.

저장 호환성 범위:

- 기존 v1/헤더 생략 저장 형식의 **합성 fixture**로 읽기→변경→저장→재로드를 확인했다. 기존 매물·미수령 환불/낙찰권·미완료 입찰/방출 기록·영수증·알 수 없는 확장 필드와 빈 테이블을 보존한다. 실제 운영 유저 데이터 사본으로 확인한 것은 아니다.
- 분할 전환 직전 원본 문자열을 바이트 그대로 별도 백업한다. 백업과 모든 새 조각의 저장 확인 뒤에만 동일 `market:v1` head를 CAS로 교체한다. 부분 실패·미지원 코덱/버전·현재 head의 누락/손상은 저장 차단이며 빈 시장으로 초기화하지 않는다. 확정 CAS 뒤 교체된 조각만 정리하고 원본 백업은 보존한다.
- 작은 문서는 기존 flat v1을 유지한다. 물리 schema 2로 전환되면 구형 writer는 이를 거절하므로 구·신 빌드 혼재 시 구형 시장 요청은 실패할 수 있다. **분할 후 롤백에도 새 reader와 수동 우편 수령 경로를 유지해야 한다.** 원본 백업은 복구 조사용이며 이후 성립한 거래를 버리고 과거 원장으로 자동 복원하지 않는다.
- 새 listingVersion은 선택 필드다. 출시된 미완료 의도와 영수증을 지우거나 다른 거래로 해석하지 않으며 구형 의도는 기존 규칙으로 종결한다.

미확인 범위와 재개 조건: 수정 후 Maker 빌드·실기, 실제 게시 월드의 계정/인스턴스 간 방출 조회·경쟁 입찰·오프라인 환불 우편·재접속/중복 수령, 운영 사본 호환성, 실제 저장 크레딧·지연·누적 부하는 미검증이다. 논리 상태 전체의 조회·CAS 경합은 여전히 있으므로 분할 저장의 호스트 통과를 처리량 보장으로 해석하지 않는다. Maker는 사용자의 별도 지시 이후에 수행한다. 데이터/DB 업데이트 준비 완료나 전체 릴리스 게이트 통과로 보고하지 않는다.

수정 전 리뷰에서 수행한 Maker 분리 테이블 검사는 원래 결함의 근거이며 수정 후 증거가 아니다. 일회성 원본·baseline 비교 도구는 `C:/Users/k05n1/AppData/Local/Temp/de-market-review-trdvkdpp/`에 두었다. 재현 가능한 입력과 검사는 위 회귀 파일로 남겼고, 기획·DB·아키텍처·UI·상태 전이·데이터 편집 안내와 복구 런북을 현재 구현에 맞췄다.

## 이적시장 후속 수정 — 2026-10-13, 코드 검증 완료·Maker 미실행

후속 리뷰에서 재현한 네 결함과 중복 조회·직렬화·회귀 대역의 개선을 반영했다. 첫 입찰 전 최대 7일, 첫 입찰 후 고정 24시간, 성립한 입찰의 임의 취소 금지는 유지한다. 새 저장 schema·영구 key·영수증 ID를 추가하거나 기존 거래를 초기화하지 않았다. 앞 절의 분할 reader 롤백 경계는 그대로 적용된다.

| 수정 전 결함과 재현 | 현행 수정 | 확인한 회귀 |
|---|---|---|
| 공용 lastActionId 재사용으로 원본 대원 유지·매물 2개·메소 1,000→5,500 | `CharacterDataComponent.RemoveForMarket`의 공용 lastActionId 중복 성공을 제거했다. 실제 버전·잠금·정원 검사를 거쳐 제거하며 `ReleaseCharacter_CommitLocal`도 mutated와 명단 부재를 확인한다. 기존 전역 releaseFingerprint/outbox/종료 영수증으로 재시도를 판정한다 | 실제 SetGrowthPolicy→RemoveForMarket 연결, 교차 작업 ID·잘못된 버전·제거 없는 성공 거절·정상 중복 방출·기존 outbox 복구 |
| 환불 200건 [모두 받기]가 44,559 bytes로 Resources 30,720-byte 상한을 넘어 전부 실패 | `SyncEntitlementsClaiming`이 실제 AddGoldOnce 직렬화와 기존 warnBytes/maxBytes로 묶음을 정하고 `SyncEntitlementBatch`마다 지급 저장→공유 ACK한다. ACK 불확실 시 다음 묶음을 중단한다. 뒤 묶음 실패는 앞서 지급한 분량을 보존한 일부 성공으로 응답한다 | 200건 전부 수령 후 601,000메소·미수령 0건, 각 저장 상한 준수, 두 번째 묶음 저장 실패·공유 ACK 실패·로컬 pin 해제 실패 후 재접속 무중복, 정원 초과 대원 우편 보존, 단건 공간 부족의 무지급 |
| 큰 합성 원장에서 확정 CAS 충돌 5회 뒤 미참조 조각 100개·361,085 bytes 잔류 | `DiscardUnpublishedParts(plan.values)`가 명시적 충돌 시 해당 시도가 새로 쓴 미게시 키만 회수한다. 결과 불확실 시도·재사용 중인 조각·원본 백업은 유지한다 | 같은 5회 충돌 뒤 미참조 조각 0개, 정상 head/원본 백업 재로드, 실제로 커밋됐지만 응답이 불확실한 경우 조각 보존, 정리 API 실패 시 충돌 결과·승자 데이터 보존 |
| 결과 알림 읽기 후 REFRESH 실패 시 환불 우편이 성공 응답에서 빠짐 | `MarkMailRead`가 READ_MAIL의 확인된 state에서 환불·낙찰권을 합쳐 전체 목록을 응답한다. 불필요한 후속 읽기를 제거했다 | 알림 읽음 변경과 환불 첨부 동시 유지, 후속 REFRESH 미호출, 원래 미수령 권리·잔액 보존 |

추가 개선:

- `ProjectAfterEntitlements`는 확인한 snapshot에서 이번 지급 ID만 제외한다. 로컬 영수증이 정상 보존 한도로 정리되어도 이미 받은 우편을 다시 만들지 않는다. 변경 없는 시장/우편 조회는 전역 head/조각 읽기 **3회→2회**이며 필요한 방출 복구와 REFRESH는 유지한다.
- 이미 분할된 상태의 `BuildStoragePlan`은 사용하지 않는 전체 aggregate 직렬화와 전체 깊은 복사를 생략하고 필드별 직렬화만 한다. 원문 바이트 비교에 의한 재사용·체크섬 검증은 유지한다. 호출 없는 `FutureSettlementGrowthBytes`와 `CanStoreBidState`의 미사용 reservedBytes 인자를 제거했다.
- `market_outbox_credit_regression.py`의 방출 제거 대역을 실제 `RemoveForMarket`·`CreateWorkingCopy`·최소 정원·작업 잠금 코드로 바꿨다. 새 `market_followup_fixes_regression.py` 15개와 함께 교차 작업 ID를 실제 본문으로 검증한다. 기존 조회 JSON 검사 3개는 제거된 두 번째 읽기를 전제하므로 첫 확정 snapshot의 빈 목록·낙찰·읽기 실패 검사로 갱신했다.

최종 코드 검증:

- `python -X utf8 -m unittest discover -s tools/msw/tests/economy -p 'market_*regression.py'`: **97개 통과**(139.309초).
- 시장 UI **20개**, 우편함 UI **14개**, `clinic_instant_regression.py` **20개**, `injury_facility_completion_regression.py` **6개** 통과. 위 시장 검사와 합쳐 **157개 회귀 통과**다.
- `security_hardening_regression.py`: 실제 mLua 본문 **1,500개**, **180개 시나리오·506개 RPC 경계 통과**. `audit_self_call_resolution.cjs`: **836개 스크립트 통과**. test_catalog JSON·`git diff --check` 통과.
- 정적 `audit_security_hardening.cjs`는 앞 절의 **기존 오류 10개가 동일하게 남는다**. 전체 보안 감사 통과로 보고하지 않는다.

호환성·남은 경계: 위 검사는 출시 형식의 합성 입력과 명시적 native 저장/시계 대역을 사용했다. 기존 미수령 환불·낙찰권·미완료 방출·입찰 영수증·구형 boolean 기록·원본 v1 백업을 유지하는 로드/저장/재로드 검사를 포함하며 실제 운영 계정 사본 검증은 아니다. 삭제 API 자체가 실패하면 `UNPUBLISHED_PARTS_PENDING` 경고와 미회수 조각이 남을 수 있으며, 이를 정리하려고 현재 참조나 원본 백업을 삭제하지 않는다. 논리 aggregate 전체 조회·CAS 경합과 큰 일괄 수령의 실제 지연/크레딧은 게시 환경에서 확인해야 한다. 사용자 지시로 Maker refresh/build/play·라이브 DB 접근을 하지 않았고 배포 준비 완료로 판정하지 않는다.

수정 전 분리 재현은 `C:/Users/k05n1/AppData/Local/Temp/de-market-second-review-9d1i6vod/review_probes.py`·`results.json`에 당시 결과로 보존했다. 수정 후 재현 입력과 검사는 위 회귀 파일에 있다. 기획·DB·아키텍처·UI·상태 전이·데이터 편집 안내와 복구 런북을 현재 구현에 맞춰 갱신했다.

## 이적시장 거래 경계 정리 — 2026-10-13, Maker 미실행

추가 리뷰의 네 결함을 수정하면서 거래 규칙의 소유권과 검증 연결도 정리했다. 기존에도 domain/application/storage 구분은 있었지만, 입찰 이력의 개수·바이트 정리와 환불 예측·실제 저장 준비가 다른 기준을 사용했고, 공개 복구·운영자 초기화도 미완료 거래를 서로 다르게 처리했다. 상태·영수증·저장 증거의 공통 규칙을 아래 함수로 모았다. 기능별 실패 분기를 늘리는 것만으로 완료 처리하지 않는다.

| 수정 전 재현 | 반영한 구조와 수정 | 회귀 확인 |
|---|---|---|
| 완료 입찰 48건 이후 49번째 DEBIT가 31,092 bytes로 Resources 상한 30,720을 초과하여 재시도도 실패 | `SupportCanEvictFinancialReceipt`로 개수/바이트 정리의 terminal·ACK 조건 통일. `PreparePersistenceDraft`로 환불 예측과 저장 준비의 소유자 pin·정리 규칙 공유. 신규 차감은 warnBytes 안에서만 시작해 결정/ACK 여유 확보 | 기존 완료 이력 위에서 실제 PlaceBid 추가 76회·중복 요청·저장 후 재로드, 장부 pin·미지원 상태·알 수 없는 확장 필드 보존, 큰 구형 지갑의 환불 예측/실제 지급 일치 |
| 제거·보상·outbox 저장 후 활성화 실패; 판매자가 7일 뒤 복구하면 공개 없이 만료 | 저장된 PendingJobs outbox를 다른 유저의 REFRESH도 읽어 공개 복구. `PublishRelease`가 직접/자기 복구/타인 복구의 유일한 공개 전환이며 최초 공개 후 7일 설정 | 판매자 재접속 없이 8일 지난 미공개 예약 복구, 이미 공개된 매물 재시도의 기간/버전 불변, 첫 입찰 24시간·후속 입찰 무연장, 메모리만의 outbox·손상·미지원 버전·잘못된 ID 거절 |
| MARKET 초기화의 공유 입찰 수가 0인데 차감만 저장된 옛 의도가 재접속 후 500메소 입찰로 확정 | `PendingBids`를 신규 차단·복구·초기화에서 공유. 현재 권한 → 미완료 입찰 정산 → 최종 백업 → 초기화 → 공유 purge. `ApplyAccount`도 미완료 의도가 있으면 거절 | 실제 Execute 순서, 권한 거절 시 복구/효과 없음, 불확실한 성공 복구 후 초기화, MARKET 단독 초기화의 환불 보존, 정산 실패 시 원본 유지 |
| 부분 staging 성공 10키씩 5회에 미참조 조각 50개·199,955 bytes 잔류 | head 미제출 실패의 확인된 성공 키를 확정 CAS 충돌과 같은 `DiscardUnpublishedParts` 경로로 회수 | 같은 5회 실패 뒤 미참조 0개·head CAS 0회·원래 head/원본 백업 유지. ACK 없는 불확실한 staging 결과는 추측 삭제하지 않음 |

검증은 일회성 사례를 넘어 거래 순서를 연결했다. 두 입찰자가 40회 경쟁하는 동안 전역 성공 응답 유실·로컬 결정 저장 실패·환불 수령/중복 요청·재로드·마감을 섞어 **잔액 + 예치금/낙찰금 + 미수령 환불 합계 불변**과 낙찰권 1회 생성을 확인했다. `market_transaction_invariants_regression.py`의 신규 17개가 실제 application/domain/UoW/Resources 준비/저장 코덱을 연결하며, 네이티브 저장소·시계 및 주변 대원/장비 컴포넌트는 명시적 합성 대역이다. 기존 테스트의 빈 PendingJobs/작업 actor/미로딩 도메인 대역은 새 호출 계약에 맞춰 보완했다. 기존 검사의 assertion을 삭제하거나 한도를 올려 통과시키지 않았다.

최종 코드 검증:

- 시장 회귀 **114개 통과**(170.589초, 신규 거래 경계 검사 17개 포함). 아래 unittest를 합쳐 **195개 회귀 통과**다.
- 시장 UI 20개, 우편함 UI 15개, 운영자 초기화 unittest 23개 및 별도 두 스크립트 PASS, financial ledger 6개, Resources schema 9개, recovered Resources migration 8개 통과.
- `security_hardening_regression.py`: 실제 메서드 본문 1,515개, 180개 시나리오·509개 RPC 경계 통과. `audit_self_call_resolution.cjs`: 836개 스크립트 통과. test_catalog JSON·`git diff --check` 통과.
- 정적 `audit_security_hardening.cjs`는 기존 지원 문의·SkillShowcase·manifest 오류 10개가 남는다. 전체 보안 감사 통과로 보고하지 않는다.

성능·구조 경계: 실제 BID/RESERVE 쓰기의 중복 전체 직렬화는 제거해 분할 입찰의 전체 직렬화를 2회→사전 검사 1회로 줄였다. 타인 공개 증거 조회는 요청당 최대 8명·같은 서버의 판매자 재확인 30초 간격이며 CAS 재시도에서 다시 읽지 않는다. 계정 세션 소유권/lease나 서버 장애 판정은 추가하지 않았다. 논리 시장 전체 조회/CAS 경합, 많은 환불을 한 RPC에서 이어 받는 총 처리 시간은 남은 성능 검증 대상이다. 원장 자체의 분산 분할이나 새 수령 UI 프로토콜로 이번 작업 범위를 확대하지 않았다.

호환성: 기존 논리 스키마·영구 키·ID·미완료 거래·미수령 권리와 원본 v1 백업을 유지한다. 새 `publishedAtUtcMs`는 최초 공개 때만 넣는 선택 필드이며 이미 공개된 구형 매물의 기한/가격/입찰을 소급 변경하지 않는다. PendingJobs 평문/압축 형식 읽기와 원문 무변경을 검사했다. 읽기 실패·미지원 데이터로 빈 값을 만들거나 운영 계정/DB를 수정하지 않았다. 구형 시장 writer/reader 혼재·분할 후 롤백 제약은 앞 절 그대로다.

수정 전 수치와 일회성 도구는 `C:/Users/k05n1/AppData/Local/Temp/de-market-third-review-sg5d3_98/`, 이번 중간 결과·문서 도구는 `C:/Users/k05n1/AppData/Local/Temp/de-market-structure-repair-3tmfq45x/`에 있다. 최종 재현은 저장소의 회귀 파일을 기준으로 한다. 기획 부록 02/11/18, 아키텍처, 상태 전이, 데이터 편집 안내, 초기화 운영 계약과 릴리스 런북을 갱신했다. 메인 GDD의 가격/보상 의도에는 변경이 없다.

사용자 지시대로 Maker refresh/build/play를 호출하지 않았다. 실제 운영 계정 사본·게시 환경의 교차 계정/인스턴스·실제 저장 지연/크레딧은 미검증이다. 호스트 통과를 무결함 또는 배포 준비 완료로 해석하지 않는다.

## 시스템 이적시장 대원 스킬 구성 — 2026-10-13, Maker 미실행

신규 `SYSTEM_DAILY` 대원은 일반스킬을 생성하지 않고 `skillSlots.slot1~5`를 빈 문자열로 저장한다. 생성 후 삭제하는 보정 대신 `BuildMarketNpcSkillSlots` 경로를 제거했다. `BuildDailyCharacter`는 이전 승급 상한 +1부터 현재 상한까지 레벨을 뽑고 `promotion + 1`차까지 고유스킬을 차수마다 하나씩 독립 추첨한다. 최초 차수도 공통 `RollGeneralUniqueSkill`을 사용하며 구형 `uniqueLevelByPromotionJson` 값으로 추가 차수를 지급하지 않는다. Lv11은 1~2차, Lv40은 1~4차이며 현재 데이터의 생성 범위 Lv4~30은 유지한다. 후보가 없거나 레벨 범위 교집합이 비면 기존 일일 매물을 교체하지 않는다.

유저 방출은 기존 스냅샷 이전 경로를 유지한다. `market_system_skill_policy_regression.py` 신규 8개는 실제 mLua/CSV를 사용해 1~50레벨×12개 seed, 현행 100일×5명 생성, 각 차수 후보 도달·독립 추첨·동일 매물 재시도 안정성, 생성 중지 후보 제외, 일반스킬 0개와 영입 후 재로드를 검사한다. 방출 당시 고유스킬 목록·장착 선택·빈 슬롯 위치·숙련도·전승·5번 슬롯 고유스킬·확장 필드가 예약→공개→낙찰권→영입→재로드 및 중복 영입 후에도 유지되는지 확인한다. 구형 Lv30/승급3/4차 보유와 입찰 중 시스템 매물의 스킬·입찰가·입찰자를 소급 변경하지 않는 검사도 포함한다.

코드 검증: 전체 시장 회귀 **122개 통과**(178.947초, 신규 8개 포함), 고유스킬 획득·승급·구형 보유 이관 회귀 **14개 통과**(18.992초), 합계 **136개 통과**. `audit_self_call_resolution.cjs` 836개 스크립트, test_catalog JSON·3개 archetype의 일반스킬 개수 0·수정 범위 `git diff --check`도 통과했다. 네이티브 저장·외형 생성은 명시적 대역이며 운영 데이터 사본을 사용한 검증은 아니다. 데이터 스키마·영구 키·ID·기존 보유권에 변경이 없고 운영 DB를 읽거나 수정하지 않았다. 사용자 지시로 Maker refresh/build/play를 실행하지 않았다.

기획 부록 11/12/13, 아키텍처, 상태 전이와 데이터 편집 안내를 갱신했다. 메인 GDD의 가격·보상 정책은 유지한다. 원본 및 중간 근거는 시스템 임시 폴더 `de-market-skill-policy-l93p_m2j`에 두며 재현 검사는 위 회귀 파일로 관리한다.

## 각성 스탯 지급·성장 연출 재사용 — 2026-10-13, Maker 미실행

새 각성 사용은 레벨과 관계없이 잠재력 +1과 기본 스탯 하나/어빌 +1을 함께 지급한다. 성장방침과 장착 교관을 유지한 상한 없는 가상 성장의 기대값(주력 균등 상승 + 추가 성장 확률 + 교관 보너스)을 가중치로 사용하고, 실제 25인 스탯만 제외한 뒤 서버 난수로 한 축을 선택한다. 기존 성장방침·물리/마법/회복형 판정·커스텀 주력/보조·교관 등급 CSV를 재사용하며 별도 확률표나 100회 시뮬레이션을 만들지 않았다. 기존 80/90/100 잠재력 구간도 유지한다.

Inventory/Characters의 기존 UoW에 스탯·어빌 증가를 포함했다. 영구 스키마·키·아이템 ID·요청 grade·영수증 형식은 그대로다. 구형 잠재력 전용 사용 영수증은 완료로 인정하며 과거 사용분을 재지급하지 않는다. 성공한 새 응답에만 `awakeningResult`를 붙이고 저장 데이터·캐시 스냅샷에 남기지 않는다. 현재 방문의 요청 소유권이 확인된 응답은 기존 `OPEN_LEVEL_UP_SUMMARY` 경로·SkillChoiceUI 패널·CharacterGrowthPresentationLogic의 육각형 보간을 재사용한다. 제목은 각성 완료이며 레벨은 유지하고 확인 후 정비로 돌아간다. 실패·중복·지난 방문의 응답은 연출하지 않는다.

검증: 각성 서버/구간 **18개**, 각성 UI **4개** 모두 통과(신규 서버 13·UI 4). 물리 공격+힘 교관 40%의 힘 68.75% 등 정확한 분포, 무교관·등급별 보너스·마법/회복/커스텀, 25인 축 제외, 1레벨/50레벨 한 스탯만 증가, 금지 구간/잔고/버전 거절, 저장 실패 전체 복구→재시도→재로드→중복 방지, 구형 사용 영수증 무재지급, 응답 전용 이전/이후 스탯, 기존 패널/고정 눈금 그래프 보간/레벨 유지/정비 복귀를 실제 mLua 메서드로 검사했다.

확장 검사 포함 **69개 중 68개 통과, 기존 실패 1개**. 각성 18/18, 성장 UI 21/22(각성 UI 4개 포함), 성장 서버 15/15, 독립 레벨업 스킬 14/14다. 실패는 `growth_facility_presentation_regression.py::test_clinic_dispatch_owns_action_before_inline_response_for_every_mutation`의 치료소 UI `_EntityService` 대역 누락이다. 이번 작업 전 8개 mLua 사본을 읽는 소스 오버레이에서도 같은 위치/오류를 재현했으며 이 작업의 수정 대상에서 제외했다. 전체 통과로 보고하지 않는다. `audit_self_call_resolution.cjs` 836개 스크립트, 수정 범위 diff, 중복 없는 test_catalog/로케일 키, 6개 언어의 변경 행/추가 키 범위도 확인했다.

호환성은 기존 `level_up_skill_choice_legacy.json` 저장 형식 회귀 입력의 대원 수치를 각성 경계로 구성해 `CHARACTERS_TEXT_KEYS_2/3` 읽기→각성→현행 저장→재로드에서 진행 중 선택·미수령 권리·완료 기록·사용 영수증·확장 필드가 보존되는지 검사했다. 운영 계정의 실제 사본이나 라이브 DB를 사용한 검증은 아니다. 필드/코덱을 바꾸지 않았으므로 롤백 코드는 기존 스탯/어빌/잠재력/영수증을 그대로 읽지만, 구버전 서버의 새 사용은 종전의 잠재력 전용 효과다. 혼합 버전 실행의 효과 일치와 네이티브 저장/실제 렌더링은 별도 게시 환경 확인 범위이며 이번 코드 검사로 확인했다고 주장하지 않는다. 사용자 지시대로 Maker refresh/build/play는 실행하지 않았다.

기획 부록 02/09/16·아키텍처·상태 전이·DATA_EDIT_HERE와 아이템/확인창/연출 문구를 갱신했다. `.ui`나 `.codeblock`은 이번 작업에서 수정하지 않았다. 원본과 기존 실패 재현 로그는 시스템 임시 폴더 `de-awakening-stat-qa7n_udw`에 보관하며 반복 가능한 검사는 `awakening_stat_gain_regression.py`와 `awakening_growth_presentation_regression.py`로 관리한다.

## 리그 순위 각성석 보상·사용 구간 — 2026-10-13, Maker 미실행

`LeagueSeasonRewardData`의 기존 52행은 그대로 두고 골드·플래티넘·다이아 × 5개 순위 구간에 `awakening_stone_low`(표시 등급 영웅) 1개씩 15행을 추가했다. 정규 시즌 30경기 종료 보상이며 매 경기 선택 상자·승격 업적에는 추가하지 않는다. 이미 확정된 outbox의 items/operationId와 지급 영수증은 유지한다. 신규 지급은 기존 League·Resources·Inventory 원자 저장과 품목별 중복 지급 방지를 그대로 사용한다.

각성석 사용은 `SkillGradeEconomyData.awakeningPotentialMin` 포함·`awakeningPotentialCap` 미만으로 제한한다. 영웅 <80, 전설 80~89, 궁극 90~99이며 잠재력 100은 모두 거절한다. 서버 소모와 클라이언트 자동 선택·슬롯 활성화는 `SkillEconomyCatalogLogic.IsAwakeningPotentialInRange`를 공유한다. DTO `potentialMin`을 추가하고 범위 안내를 6개 언어로 등록했다. 기존 아이템 ID·요청 grade 키·수량·영수증은 바꾸지 않으며, 범위가 없는 구형 DTO는 상위 돌 사용을 추측 허용하지 않는다.

추가 보상으로 최대 4종이 되어 보상표·결산 미리보기·수령창의 슬롯도 4개로 확장했다. UIBuilder로 기존 엔티티 ID를 전부 유지했고 보상 영역 밖 의미 변경은 없다. 생성 원본은 `league_reward_card_ui.cjs`, 기존 화면 갱신은 `patch_league_season_reward_capacity.cjs`다. 여러 미수령 시즌의 동일 아이템은 표시 수량만 합산하고 서버 지급 내역을 수정하지 않는다. 구형 권리의 아이템 종류가 4개를 넘으면 기존 전체 목록 안내로 넘긴다.

코드 검증: **신규 12개 시나리오 모두 통과**(각성석 5·리그 지급 3·4종 표시 4). 잠재력 0~100 × 3등급, 79/80·89/90·99/100 경계, 금지 구간 데이터 무변경, 경계 도달 후 중복 사용과 구형 영수증 재로드, 5등급 × 1~12위 보상, 골드 지급 저장 실패→재시도→재로드→중복 ACK, 구형 3종 outbox 내용 보존, 4번째 아이콘/수량과 슬롯 재사용·배치 경계·빌더 재실행 불변을 검사했다.

확장 검사 총 180개 중 **178개 통과**, 2개 실패: 리그 99개 중 97개 통과, 리그 UI 51개·각인 20개·등급 카탈로그 5개·각성석 5개 통과. 실패는 기존 `league_ack_persistence_regression.py`의 `test_credit_rejection_for_other_business_save_keeps_existing_protection`와 `test_season_reward_credit_rejection_rolls_back_all_participants`다. 이번에 수정한 6개 mLua를 작업 전 사본으로 읽는 호스트 소스 오버레이에서도 같은 위치에서 실패했다. 새 변경의 실패로 숨기거나 전체 회귀 통과로 보고하지 않는다. 이 작업에서는 공용 크레딧 거절/계정 차단 정책을 변경하지 않았다.

`audit_self_call_resolution.cjs` 836개 스크립트 통과. 기존 52개 보상 행 불변·신규 15행·로케일 placeholder·test_catalog·수정 범위 diff 검사를 통과했다. UI lint 오류 0이며 기존 경고는 보상표 14개, 결산 화면 18→12개(비어 있던 동적 아이콘의 저작 기본값 보완)다. 실제 Maker 렌더링·게시 환경·운영 계정 사본을 검증한 것은 아니다. 저장 스키마/영구 키 변경과 라이브 DB 접근은 없으며, 사용자 지시로 Maker refresh/build/play를 실행하지 않았다.

기획 부록 02/09/11/12/16, 아키텍처·상태 전이·데이터 편집 안내를 갱신했다. 원본·일회성 데이터/문서 도구·기존 실패 대조는 시스템 임시 폴더 `de-league-awakening-f_2prl89`에 보관한다. 재현 검사는 `awakening_potential_band_regression.py`, `league_season_reward_outbox_rollover_regression.py`, `league_season_reward_capacity_regression.py`다.

## 수동 실행 순서

1. Private Release를 만들고 계정 A와 B로 접속한다.
2. 두 계정이 탐험을 시작해 서로의 공개 소대가 경쟁 소대로 보이는지 확인한다.
3. 계정 A가 연맹을 창설하고 A와 B가 동시에 기여·채팅·공동 던전 행동을 실행한다.
4. 두 계정이 메이저/마이너 챔피언십에 등록해 예선부터 결승까지 대진과 보상이 일관적인지 확인한다.
5. 같은 이적시장 매물에 동시에 입찰하고 환불·낙찰·우편 알림을 확인한다.
6. 서버 로그에 원문 ProfileCode, UserId, 전체 저장 JSON이 없는지 확인한다.
7. 30분 이상 유지 후 runtime Error 0과 timer/event leak 0을 확인한다.

Maker MCP 단일 Play Test는 실제 서로 다른 계정 두 개를 만들 수 없다. 단일 계정 경로와 생성 상대 fallback은 Maker에서 확인하고, 공유 저장 교차 조회·동시성은 Private Release에서 최종 확정한다.

## 현행 탐험·UI의 남은 검증

- 게시 환경에서는 실제 계정의 탐험 선택 → 에너지 소비 → 준비 배치 → 전투 → 탐험 종료·전체 정산을 이어서 확인한다. 2026-09-14 Maker에서는 자동 탐험 완료·정산, 전투 기록 141개 cue의 재접속 전후 일치, 수동 인계 뒤 명령 진행, 별도 대형 저장 키의 저장·복원·정리를 확인했다. 수동 전투의 반복 재접속과 리그 인계의 상세 실패 분기는 로컬 회귀 범위이며, 이 결과로 게시 환경 전체를 완료 처리하지 않는다.
- 현행 56칸 배치 전투의 긴 전투, 일시정지·배속 변경, 이동 종료·점유 및 피해·사망·드롭 시점을 관찰한다. 과거 횡스크롤 순찰·궁수 후퇴·대치 좌표를 현재 합격 조건으로 강제하지 않는다. 재생 큐 유실 및 오류·예산 초과는 현재 코드의 진단 계약으로 확인한다.
- 본부 ↔ 정비·우편함·스카우트 재방문과 지연 응답·중복 응답·타임아웃을 확인한다. 진입·소유권은 [Navigate 검증 규칙](Runtime_UI_Verification.md)을 따른다. 2026-09-10 기록에 있던 배지 `LOAD_NOT_READY`와 CanvasGroup 페이드 경고는 관련 화면에서 별도 재확인하며, 일부 경로의 성공만으로 모든 연출이 해결됐다고 판정하지 않는다.
- 모바일 실기기의 가독성·SafeArea·입력·성능, PC와 모바일의 장시간 실행·종료 후 타이머/이벤트 정리를 확인한다. 호스트 계산량 감소를 실기기 FPS 개선률로 바꾸지 않는다.
- 최신 릴리스 감사의 구조·번역·UI 미결은 [아키텍처 감사 보고서](../Architecture_Audit_Report.md)가 관리한다. 기록을 보관했다는 이유로 실패를 완료 처리하거나 기준치를 완화하지 않는다.

## 관련 검증 회차 요약

다음은 기존 기록의 요약이며 이번 문서 정리에서 새로 실행한 검증이 아니다. 결과를 재사용할 때 해당 커밋과 현재 변경 범위를 대조한다.

| 회차·대상 | 확인한 범위 | 한계·상세 기록 |
|---|---|---|
| 2026-09-14 · 전투 확정·live 자동 탐험 작업 트리 | 호스트 회귀 78개, Maker 자동 완료·정산·재접속 전투 비교·수동 인계, 대형 정산·전투 이력 저장 복원 및 정리 | 게시 환경·동시 부하·고아 임시 기록 자동 청소 미검증/미구현. [전투 확정 검증 기록](../../Archive/Operations/20261008/Exploration_Battle_Commit_Verification.md) |
| 2026-09-11 · `df0e6d48` + `15732ffc` 병합 작업 트리 | 호스트·Maker 전투 반복, 출시 무기·테마 조우, Navigate 준비/배치·MP·드롭·종료 확인 | 실제 계정 전체 정산·게시 환경·모바일 미검증. [병합 검증 기록](../../Archive/Operations/20260911/Develop_UI_Merge_Verification_20260911.md) |
| 2026-09-10 · `7fee356a`의 미커밋 변경 독립 재검토 | 실제 소스 호스트 회귀 및 보관 전투 로그 대조 | 후속 재시도/UI 수정의 Maker 실행은 당시 Maker 미실행으로 확인하지 못함. 이전 에이전트의 Play와 구분. [구조 검토 후속 기록](../../Archive/Operations/20260911/Architecture_Review_20260910.md#미커밋-변경-독립-재검토--2026-09-10) |

7월 평지 전투 4~12차 및 그 안의 8월 후속 결과는 [이전 회차 원문](../../Archive/Verification/Private_Release_Verification_History_20260911.md)에 보관한다. 구형 전투 버전·소스 핀·기대값·조작 지시를 현행 전투에 다시 적용하지 않는다.
