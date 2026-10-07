# 연속 검토 상태

## 2026-10-07 — 프로젝트 보관·검사 실행 체계 정리

- 2026-10-08: 사용자 요청으로 캐시·정리 복구본을 C:/DE/로 이동하고 프로젝트 연결과 Windows 기본 저장 위치를 갱신했다. 과거 경로는 연결만 유지한다. 테스트·감사·Maker·시뮬레이션은 실행하지 않았다.

- 과거 연구·중간 결과·재생성 캐시 10,410개(약 1.31GiB)를 제거했다. 필요한 과거 자료 8,551개는 프로젝트 밖 약 144MiB ZIP에 보관했다. 공식 문서 첨부 약 1.4GiB는 PC 공용 캐시에 이동하고 기존 상대경로를 유지했다. 복구 위치는 ReviewEvidence/README.md에 기록했다.
- 분야별 최신 보고서, 게임 설계가 인용하는 최종 반영 기록, 재사용 고정 입력을 유지했다. 과거 전투력 입력은 fixtures/public_power_reference.json으로 옮기고 호출 경로를 바꿨다. 게임 코드·저장 데이터·라이브 차단 설정은 변경하지 않았다.
- 인자 없는 테스트/감사 실행은 안내만 출력한다. live 15개 보호 파일·기능별·개별·전체 실행을 명시적으로 선택한다. gate_report는 저장된 JSON만 읽는다. 기존 기능 회귀와 전체 감사 규칙은 유지하고 README의 날짜별 중복 목록을 정리했다.
- 성장 계산기의 새 스냅샷 기본 위치를 외부 simulation-runs로 바꿨다. 끊긴 9월 입력 포인터와 오래된 결과 링크를 제거했다. 이번 작업에서 데이터를 갱신하거나 연구를 다시 실행하지 않았다.
- **사용자 지시에 따라 테스트·감사·Maker·시뮬레이션 미실행.** 이전 통과 기록을 이번 도구 변경의 검증 결과로 취급하지 않는다.

## 2026-10-07 — develop 라이브 긴급 수정 병합

- 대상은 `origin/develop@273167e9`의 미병합 14개 커밋이며 기준 브랜치는 `feature/live1@a5fa26e5`다. 17개 충돌 파일을 기능 의도별로 통합했다. 리그 상자 정수 검증·닫기 자동 선택·저장 성공 후 진행, 결과/순위 화면 전이, 획득 연출 예외 격리, 중복 ACK의 불필요한 저장 제거와 명시적 크레딧 거절 복구를 보존했다.
- 이미 반영됐던 긴급 수정과 현재 브랜치의 보완을 함께 유지한다. 미지급 시즌 보상 outbox가 없는 ACK만 저장 없는 중복 응답을 반환하고, outbox가 있으면 기존 보상 UoW를 재시도한다. 상자/ACK 재시도는 기존 선택·요청 ID를 보존한다. 획득 연출은 기존 bound View 정리와 다음 표시 큐를 유지하면서 develop의 실패 단계·오류 타입 진단을 통합했다.
- 탐험 리포트의 10초 대기 제한·명시 재시도·오른쪽 위 닫기를 반영하고, 기존 실패 지속 시 본부 복귀·늦은 응답 격리 및 composition의 claim 해제 포트를 보존했다. 대기 시간은 `PendingSettlementRemaining` 하나로 통일했다. 새 닫기 UUID·제목 480×60·바인딩을 UIBuilder/기존 생성기에 반영했다. 리그 상자 닫기 번역 바인딩도 `ui.profile.015`와 일치시켰다. 번역 키는 CSV 레코드 기준으로 1개 추가했고 기존 다중 행 번역 셀을 보존했다.
- 원정대 레벨 2부터 리그 입장·편성 등록·진행권 충전을 허용하는 develop의 공통 정책을 그대로 통합했다. 기존 리그 회귀 입력에는 실제 성장 정책과 해제된 계정 정보를 추가했다. 정산 영수증 회귀의 비결정적인 JSON 객체 키 순서 비교는 전체 값 비교로 바꿨으며, 중복 지급·저장 횟수·잔액 검사는 그대로 유지했다.
- 호스트 회귀 **35개 파일 / 318테스트 통과**(영향 파일 재검사 포함), 번역 계약 **14테스트 통과**, 정산 UI 임시 사본의 생성기 2회 실행에서 닫기 UUID·숨김 상태·바인딩·제목 여백·엔티티 수 보존을 확인했다. 변경 스크립트 12개의 중복 method/handler 선언 없음, Git diffcheck 통과. 전용 localization 감사는 기존 LocaleDataSet wrapper 8개의 CoreVersion 불일치만 남는다. 기존 전역 UI 순서/접근성 및 구조 예산 부채의 전체 해소를 주장하지 않는다.
- 이 병합으로 저장 키·스키마·영수증 형식을 바꾸지 않았다. Resources v1~4, recoveredResources 무버전/v1→v2, SHOP_ACK 및 League 저장/재로드·실패 원복은 합성 호스트 fixture로 검증했다. 실제 출시 계정 사본, 신구 native writer 동시 사용·롤백·게시 환경 재접속은 미검증이다. 라이브 접근 차단을 유지하며 Maker·게임 실행·라이브 DB·push·배포는 수행하지 않았다.
- develop의 Maker 26.10 관리 산출물을 가져오고, 병합 전 존재하던 Environment 21개 파일은 내용과 바이트 해시가 그대로임을 확인했다. 원본과 검사 로그는 프로젝트 밖 시스템 임시 폴더 `DungeonExplorers-develop-merge-1791380889115`에 보관한다.

## 2026-10-07 — 라이브 선택·정산·재접속 진행 복구

- 현재 feature/live1에는 origin/develop의 친구 수정 일부가 빠져 있었다. a1acd033/618863ed/39c792af/770a479b/b18bc6e1의 의도와 실제 본문을 대조해 필요한 .mlua 경계만 반영했다. .ui 스타일/새 버튼/차단 설정은 가져오지 않았다. 현재 브랜치 변경과 기존 미커밋 작업을 유지한다.
- 수정15클래스: 리그 상자 미존재 정수 검증 호출 및 결산/재화 툴팁 속성 ExecSpace 주석을 수정했다. 닫기는 진행 중 선택 유지/미선택 1번 선택 후 저장 응답을 기다린다. 팝업 누락·표시 실패도 같은 경로로 복구한다. 상자/ACK 응답 유실은 최초 ID/선택으로 5초마다 자동2회, 상한 뒤 명시 재시도다. 반복 조회/무확인 ACK/자동 보상 삭제는 하지 않는다.
- 서버 중복 ACK는 Store/commit/시즌 보상을 반복하지 않는다. League 단독 ACK는 기존 검토된 single-value Batch 조건에 합류하고, 시즌 보상 등 복수 참여자는 Transact다. 영수증 없는 ACK의 1000005+빈 successKeys 명시 거절만 UoW 원복 후 입력을 유지한다. 시간 초과/모순/불완전 성공과 다른 저장은 불확실 저장 차단을 유지한다. 저장 스키마·키·콘텐츠 ID·영수증 형식 변경 없음.
- 공통 획득 표시의 카드/프레임/입력/정리 오류는 가림과 active를 해제하고 다른 큐를 보존한다. ACK 후 연출 완료는 once/flow 소유권을 검사하고 후속 콜백 오류·완료 뒤 결산 화면10초 잔류는 본부로 복귀한다. 정상 성장 선택 화면은 보존한다. 승급 비용 이름의 미존재/ServerOnly 카탈로그 호출도 제거했다.
- 탐험 ClaimResult의 성공/거절 모두 clientActionId를 전달한다. 성공 route 안에서 claim을 시작하고 화면 자체의10초 대기 상한→재시도 입력→실패10초 지속 시 본부 복귀를 둔다. 서버 미수령 run/영수증은 유지하고 늦은 응답은 닫힌 화면을 다시 열지 않는다. 최종 완료/획득 콜백 오류도 복귀를 막지 않는다.
- 자동 리그 확인 후 SHOW_AUTO_SETTLEMENT 직후에 오래된 화면의 ReturnToSquad를 부르던 순서 오류를 수정했다. 비동기 진입이 기존 job을 복원한 뒤 continueAfterLeagueAck로 job ACK를 한 번 시작한다. 수정 전 원본 본문을 메모리에 로드해 같은 host 입력의 실패를 확인했고 수정 후 통과했다. payload 표식은 클라이언트 전환용이며 DB에 추가하지 않았다.
- 호스트 회귀: 상자11·결산 전환10·ACK 저장7·공통 획득/승급6·수동 정산11(합계45) 통과. 기존 정산 표시8·콘텐츠 복구 예산16도 통과. 확대 저장30은 업무29통과/계측 coverage1실패다. 초기 fixture의 구형 부적합 상자/season 입력·클래스 global 포트·ReleasePendingSettlementClaim 누락을 보완했다. 확대 저장 첫 실행의 다수 실패는 최신 단독 고정 본문 비교에서 재현되지 않았고, 최신 전체 재실행은 계측 실패만 남았다.
- 계측 미해결: SharedStorageBatchLogic 2 native 호출은 일부 호출자가 계측하는 새 위임 경계이며, OperatorConnectionStorageLogic 4곳은 raw secret을 관측기로 넘기지 않는 정책이다. ChampionsSeasonPartStorageLogic의 read/reset3곳도 기존 source guard에 미관측으로 남는다. 이 검사는 진행 성공/실패를 바꾸는 제품 경로의 증거가 아니다. 중복 계측/비밀 전달을 피하려고 이번 진행 수정으로 이 별도 어댑터를 변경하거나 검사를 우회하지 않았다. 전체 회귀/계측 PASS로 보고하지 않는다.
- 정적: 전역807개 사용자 클래스의 직접 메서드 연결/속성 ExecSpace 주석과 리터럴 화면 Navigate 등록을 검사했다. 최종 수정15클래스의 self/중복/전역 호출·diffcheck와 회귀 등록을 확인했다. CoreVersion/LaunchFeatureGate/LeagueRule/LeagueTier 시작 SHA 동일. 본 작업의 .ui/.map/.model/.codeblock/Environment/Archive 쓰기 및 stage/commit/push 없음.
- 호환성 범위: schema1 합성 리그 원문→ACK/거절 원복→저장 재로드에서 기존 영수증/unknown 필드를 보존했다. 실제 출시 유저 사본·엔진 타입/렌더·실제 운영 DB/게시 환경 재접속·배포/롤백은 미검증이며 업데이트 준비 완료 판정이 아니다. Maker는 사용자 지시에 따라 NOT_RUN이다.
- 문서: Architecture_Guide·부록03/16·StateMachine_Matrix·회귀 README/catalog 최신화. GDD 본문과 DATA_EDIT_HERE/ASSET_EDIT_HERE의 저장/데이터 규칙 변경 없음. 추가로 재현되는 진행 정체 후보를 찾지 못해 이번 호스트 리뷰를 종료한다. 새 재현 입력/관련 수정/엔진 검증 요청 때 재개한다.
- 원본/중간 근거는 C:/Users/k05n1/AppData/Local/Temp/de-blocking-recovery-20261007-uZOb0N에 보관했다.


## 2026-10-07 — 전체 콘텐츠 사용자 진행 경계 검토·수정

- 프론트 요청 대기/복구와 저장·카탈로그 검증 종료 조건을 전역 검색하고 콘텐츠별 소유권을 대조했다. 리그·챔피언십/플레이오프의 기존 검토에 이어 프로필·에너지·우편·각인·임무·편성·자동 탐험·상점·시설·대화·성장 정산을 집중 실행했다. 의도된 챔피언십·플레이오프·은퇴 차단과 Maker 제외/26.10은 유지한다. 최종 재검토에서 추가로 재현되는 후보를 찾지 못해 이번 호스트 검토를 종료한다. 모든 엔진/운영 유저 경로의 무결함 판정은 아니다.
- 수정16클래스: 프로필/에너지 유실은 원래 ID와 이름·마크/수량을 유지하는 명시 재확인으로 버튼을 복구한다. 미확정 유료 요청은 닫기/재진입에도 유지하며 숨은 정상 응답은 소유권을 정리한다. 복구 조회는 공통 예산2회(우편은1회)에서 멈추며 변경 입력은 정상 권위 확인 전 잠근다. 자동 탐험은 새로고침, 상점·진료실·스카우트는 원요청 재확인, 리그 충전은 조회 확인을 사용한다. 대화는 기존 취소/닫기 경로로 돌아간다. 성장 실패는 완료/ACK 없이 방문 콜백을 취소하며, 대원 목록 없는 성공 payload도 빈 성장 큐로 완료하지 않는다. 각인·임무의 무효 성공 payload도 권위 확인으로 인정하지 않는다.
- 추가 데이터 순환: SkillEconomyCatalogLogic은 lowerGrade의 자기/다중 순환을 로드 전에 거부한다. SettlementRewardPolicyLogic의 정산 스킬 폴백도 등급 방문 집합으로 끝내며 순환 진단을 남긴다. 실제 현재 SkillGradeEconomyData.csv는 새 파서를 통과했다. CSV/저장 구조·기존 동결 cargo는 변경하지 않았다.
- 원본 재현: 수정 전 프로필/에너지의 영구 버튼 잠금과 6개 조회 루프를 동일 호스트 입력으로 확인했다(100회 tick에 조회100/101회). 수정 후 조회 상한/명시 재확인 통과. 원본 등급 파서는 순환을 수용하고 정산 선택은 테스트 안전 상한20에 도달했다; 수정 후 순환 거부/방문2회 종료. 원본 소스를 메모리에서 로드했으며 작업 트리 교체·DB 호출을 하지 않았다.
- 호스트 회귀: 유료 popup8·콘텐츠 복구16·우편11·대화11·상점7·성장 응답8·리그 입장7·프로필 변경권8·에너지 거래6/팝업2·등급 순환/현행 CSV5·기존 정산 보존8 통과. 공통 진입23 최초 실행은18 통과/5 포트 누락 오류였고, 실제 스냅샷 부품 로드·UI/저널 포트를 보완해 해당5를 재실행 통과했다. 초기 신규 popup fixture의 문자열 UUID/Entity 포트 누락, 성장 toast·에너지 정책 포트 누락도 보완했다. 상점 기존 fixture는 현행 미확정 주문의 같은-ID 재진입과 locale-key 표시를 검사하도록 갱신했다. 통과 수를 전체 제품/Maker PASS로 합산하지 않는다.
- 정적: 수정16클래스560메서드 중복/미해결 self 호출 없음, Lua 호스트 클래스 로드16·Python AST9·회귀3 등록·한정 diffcheck 통과. 기존 대화 UTF-8 도우미의 inline elseif 복합 대입은 호스트 변환기 한계라 회귀와 동일한 별도 lowering을 사용했다. Maker 타입 검사로 해석하지 않는다.
- 데이터: 새 DB 호출/스키마/키/ID/계정 lease 없음. 합성 거래·기존 동결 V1 cargo와 미수령 기록 보존 회귀를 실행했으며 실제 출시 export·구버전 롤백·네이티브 DB/재접속은 미검증이다. .ui/.map/.model·.codeblock·Environment·Archive에 본 작업의 쓰기 없음.
- 문서: Architecture_Guide·부록03/16/18·StateMachine_Matrix·카탈로그 DATA_EDIT_HERE·회귀 README/catalog 최신화. GDD 본문·ASSET_EDIT_HERE에 충돌하는 서술 없음. Contract는 새 사용자 범위만 기록했다.
- 보호: LaunchFeatureGate·LeagueRule/LeagueTier·26.10 config의 시작 SHA 동일. HEAD e0ebbb7c 유지; 시작 미커밋175개와 별도 세션의 스크립트12개 변경을 보존한다. 본 에이전트 stage/commit/push/reset 없음. 원본/중간 근거는 C:/Users/k05n1/AppData/Local/Temp/de-content-progress-review-20261007-k5pXxH에 두었다.
- 재개 조건: 실제 막힘 입력/로그, 관련 코드/기획 변경, Maker/게시 기능 검증의 새 요청. 기존 차단은 별도 지시 없이 해제하지 않는다.


## 최종 통합 문서 확인 — 2026-10-07, root 인계

- 모든 외부 세션 종료와 정확한 경로 보호 해제 뒤 최신 외부 문서 변경을 대조·보존했다. 최종 문서는 현재 settlement-v9/지원 XP 장부, 공유 SHOP_ACK 영수증 pin/해제, 튜토리얼/notice 단일 완료 소유권, 일반·리그 RAM 진행, 기존 Entity REPLAY_TRANSPORT와 presentation 검증, League 단독 ACK 저장 및 신규 지갑의 지원 header 계약을 반영한다. 저장 스키마·키·ID·영수증·기능 차단을 문서 작업에서 변경하지 않았다.
- 삭제된 TransitionGroup/전환 지원 클래스와 round ID 오기, 손상·중복 문구를 현행 코드의 책임으로 정리했다. 외부 세션의 상자·정산·유료 요청 복구 설명과 이전 실측 기록은 유지한다. 근거 없는 과거 Maker 성공 문구는 복원하지 않는다.
- 초기 전체 호스트 실행은 owner5의 관찰 결과 541개 중 446통과/95실패다. session6은 실패95개 각각의 원인·소유자·기존 후속 로그·미확인 범위를 임시 failure-disposition-6.json에 연결했다. 그때 확인한 후속 성공 로그20개를 현재 전체 통과로 합산하지 않는다. 이후 각 소유자의 수정·개별 재실행과 root 최종 결론은 별도 결과이며, 이 문서는 전체 호스트/Maker PASS를 주장하지 않는다.
- 현행 좁은 인계: 각인 생성·검증은 기존 `dt_normal_*`/`dt_elite_*` 원본 예산으로 일치시키고 제품 드롭 678행의 값·키·확률·수량은 보존했다(owner2 `refine-contract-resolved-2.json`). 부록12에는 일반 설계 표와 이 호환 동작을 구분했다. UI 둘러보기는 현행 생성 카탈로그 43그룹·185방문 및 모든 제목 키 등록을 확인해 부록16을 수정했고, Guide의 툴팁 설명은 최종 공용 스킨 구현에 맞춰 아래 결과와 함께 갱신했다.
- owner5의 당시 후속 근거: 그 시점 중앙 카탈로그와 보관된 canonical `--suite all --list`는 모두 568항목이며 이전 등록 누락 3경로도 각각 1회 등록되어 있다. 목록 일치는 568개 실행 통과를 뜻하지 않는다. 진단은 동일 계정/VM의 실제 `EPHEMERAL_RUN_V1` 출정·조회와 정상 flush의 최초 접속 사실·영수증과 13도메인 상태을 관측한다. owner5의 mature 회귀 13건 기록은 이 범위·독립 보존 불변식·폐기된 두 런/상한 후 continuation의 조기 거절이며, 외부/인라인 비교·전체 mature/정산/재접속·21런·네이티브 비용 동등성은 확인한 것으로 표현하지 않는다. 하네스는 무인자 `Install*` 본문의 실제 서비스 `Register*Port` 호출로 설치자를 찾고, 진단 JSON 전송 필드 정리는 분류/장부 판정을 바꾸지 않는다.
- 최종 구조 인계: 본부 오류 formatter는 facade context, 운영 자산 timeout은 actionId를 보존하는 LocalPlayer 이벤트, 수동 복구/정산 해제는 클라이언트 조합 root의 좁은 포트로 연결한다. 전투 `ChannelFields`·순수 `Peek`는 Semantics, 초기화·쓰기·만료는 Status가 소유한다. 초기화 미리보기의13개 읽기 허용 도메인은 필드 카탈로그로 분리하고 일반8개 조회·원본/영수증 보존을 유지한다. 서버 정책 완료→대상 클라이언트 통지의 sole SERVER_COMPOSITION 계약과 특정 스크롤 위젯 UISHELL 분류를 현재 CSV와 대조했다. 직접 참조·전체 소유자 전달·등록 콜백 확장 그래프는 별도 근거로 구분하며 전체 무순환/전체 감사 통과를 추론하지 않는다. 이전 전체 실행 및 당시 실패 목록은 역사 기록이고, 이미 완료된 개별 수정을 현재 실패로 재인용하지 않는다.
- 최종 확인: root의 `final-verification-summary.json`에 기록된 안정 전체 실행은 **562명령 중 550통과/12실패**(1551.844초, sourceStable=true)다. 수정 후 15개 집중 실행(9통과/6실패)과 같은 180초 상한의 완료된 단독 재실행을 합친 **최신 파일별 결과는 556통과/6실패**다. 이는 전체 562명령을 다시 실행한 결과가 아니다. 아래 실패와 code-only 진단이 남아 **전체 PASS·출시 준비 완료로 판정하지 않는다**. 이전 failure-disposition/final-verification-ledger와 위 초기 실행은 당시의 역사 기록이다.
- 최종 수정 사실: 새 직접 참조 순환 3개를 해소했고, RunState의 DBManager 역참조는 기존 `SaveCoordinatorState` 콜백이 매번 읽는 `requestReady` 값으로 연결했다. 권위는 기존 `PlayerDBManagerComponent.RequestReady`이며 새 캐시·DB 필드·수명 규칙은 없다. 목표 게이지의 비활성 Sprite 동반자는 SOLID_RUID로 통일하고 기존 Pixel track/fill·2px inset·왼쪽 pivot·폭·93 UUID를 보존한다. 6개 스킬 툴팁은 `applyInfoTooltipSkin`의 동일 패널/프레임을 사용하며 정비 저작 진입점도 위임한다. 가역 테마 생성은 공용 카드 제외와 기존 179행/10그룹을 일치시킨다.
- 최종 데이터·오디오 근거: 활성 언어의 빈 번역 104셀·로케일 정렬 오류 6곳·키 색인 역전 5곳을 수정하고 투어 제목 26행, `OPERATOR_ASSET_TIMEOUT`/`REPLAY_TRANSPORT` 주제 및 기존 readiness 포트 출처를 실제 경계와 맞췄다. 기존 키·비어 있지 않은 번역·관리 wrapper는 보존한다. Native Entity.SendEvent의 REPLAY_TRANSPORT publisher 추출 경고는 별도로 남는다. sound-showcase 회귀는 239스킬(몬스터189/고유50)의 CAST/HIT/PROC **717키 전체**를 검사하며 기존 공통60·목적6·비ambient 조건도 유지한다. 전체 실행의 `game_audio_integration_regression.py`도 통과했으나 네이티브 청음 결과는 아니다.
- 시간 초과 재검증: scanner의 두 후행 공백 정규식은 의미를 유지하는 `trimEnd()`로 교체했다. 최종 단독 architecture-extract/dataset-allowlist **33케이스가 24.588초**에 통과했다. 수동 replay 보관 회귀는 테스트 내부의 제한된 문자열 JSON 포트만 보완하여 원래 **400 claim 입력**과 저장/오류/ACK 검사를 유지했고 **4테스트가 90.871초**에 통과했다. 두 실행 모두 180초 상한이며 제품 codec·스키마·입력 수·검사 조건을 완화하지 않았다. 호스트 시간은 게임 네이티브 성능 측정이 아니다.

최신 실패 파일 6개는 다음과 같다(`post-correction-checks/results.json`).

| 경로 | 남은 실패 범위 |
|---|---|
| `tools/msw/audit_phase10_data.cjs` | 관리 LocaleDataSet wrapper 8개의 CoreVersion 불일치 |
| `tools/msw/tests/tooling/content_generation_extensibility.test.cjs` | 같은 wrapper 8개의 버전 게이트 |
| `tools/msw/tests/tooling/rule_codex_data.test.cjs` | 같은 wrapper 8개의 버전 게이트 |
| `tools/msw/tests/tooling/dependency_cycle_ratchet.test.cjs` | 직접/전체 소유자 그래프·SCC/상호 의존·역할 계약·DataStorage 요청 지점 색인 ratchet |
| `tools/msw/tests/tooling/ui_touch_hit_area.test.cjs` | AccountResetOverlayUI/MakerSystemOverlayUI의 PopupGroup groupOrder/displayOrder 전역 OVERLAY_ORDER 4건 |
| `tools/msw/tests/tooling/ui_touch_target_repair.test.cjs` | 같은 전역 OVERLAY_ORDER 4건 |

최종 code-only 감사는 **sourceStable=true, ok=false, 실패 진단 564개**다. 크기 예산330건(메서드 줄209/클래스 줄95/메서드 수26), 직접 상호 의존4/SCC5, 역할 의존5/폴더2, hot-path 조회1, tuning1, 직접 generator 쓰기2 및 generator/하위 감사 실패가 기존 부채로 남는다. 요청 지점 IO 색인 ratchet은 유지한다. 별도 최종 대조에서 PortStatusBadge의 STATIC 불일치는 오늘 시계 표시 변경 때 발생한 것으로 확인해 LocalizedUIBindingData.csv의 해당 textMode 한 칸을 DYNAMIC으로 바로잡았다. 기존 번역 키·1428행·UUID·UI 배치·실행 코드를 보존했고, 번역 계약 14건과 틱 시계 4건이 통과했다. 독립 localization 감사에는 관리 wrapper 버전 8건만 남는다. 별도로 **202 UserDataSet 계약·8 LocaleDataSet CoreVersion wrapper**는 Maker 관리 경계다. 최종 작업 중 별도로 생성된 ObjectiveProgressPayloadPolicyLogic.codeblock과 Policy.directory는 내용을 수정하지 않고 소스 이름·기존 Logic 타입·고유 UUID·26.10.0.0 버전·EntryKey 일치를 확인해 통합한다. 마지막 감사의 누락 pair 진단은 해소됐지만 Maker 빌드·등록 실행은 검증하지 않았다. 프로젝트 CoreVersion **26.10.0.0**을 유지하고 wrapper를 손으로 낮추거나 등록 metadata를 만들어 게이트를 우회하지 않는다. 안정 해시는 통과 판정과 다르다.

호환성의 실제 통과 범위는 전체 실행의 다음 **호스트 합성 대표 fixture**다.

| 테스트 경로 | 검증한 스키마·보존 경로 |
|---|---|
| `tools/msw/tests/storage/resource_schema_migration_regression.py` (9테스트) | `Resources.schemaVersion` 1·2·3·4→4, 기존 잔액과 `appliedOpOrder`/`financialOpOrder` 보존, 저장 후 재로드; 미래/알 수 없는/잘못된 header는 변경·기본값 게시 전에 거절하고 원문을 보존 |
| `tools/msw/tests/storage/recovered_resource_migration_regression.py` (8테스트) | `run.manual.parties[*].recoveredResources` 무버전/v1→v2, 원본·기존/unknown 자원 필드·영수증 보존, 저장/재로드 및 재시도 멱등성; 무효 map/header는 전체 변경을 차단 |
| `tools/msw/tests/economy/shop_ack_delivery_receipt_regression.py` (10테스트) | 구형 missing-marker SHOP_ACK pending 영수증의 pin 보강·trim/냉재시도 보존, 공유 DELIVERED 확인 뒤 해제, 중복 지급 방지와 unsupported receipt header의 원문 보존 |

위 검증은 실제 출시 계정 export나 네이티브 MSW DataStorage의 검증이 아니다. **실제 출시 snapshot, 구신 native writer 동시 운영·배포·롤백·게시 환경 재접속, Maker 타입/렌더와 네이티브 오디오**는 미검증이다. 저장 불확실 차단·영수증 보호·라이브 기능 및 출시 게이트를 유지한다. root는 최종 소스 2786해시 불변·작업 경로416개 검토·git diffcheck PASS를 확인했다. 이 문서와 정확한 경로별 해시는 root 통합 커밋의 근거이며 실제 커밋 여부는 root가 제공하는 커밋 해시로 확인한다. session6의 한정 문서 작업은 **REVIEW_COMPLETE_NO_MEANINGFUL_WORK**로 종료한다.
- 정적 문서/소스/CSV 일치·UTF-8·변경 문서 diff 검사는 최종 result-6.json에 명령·로그·현재 해시와 함께 남긴다. root가 code-only 감사를, owner5가 호스트 전체 실행과 등록을 소유한다. session6은 중복 bulk suite를 실행하거나 assertion·제품 소스·중앙 harness/catalog/README를 변경하지 않는다.
- 실제 출시 데이터 사본·native DB/재접속·Maker 타입/렌더·신구 writer/롤백 전체 호환성은 미확인이다. 과거 소실된 거래 영수증을 RESERVED만으로 재구성하지 않으며 저장 불확실 차단·필수 영수증 보호·모든 기능/출시 게이트를 유지한다. 최종 stage/commit은 root만 수행하고 Maker·liveDB·push·deploy는 하지 않는다. 근거·원본·임시 diff는 프로젝트 밖 DungeonExplorers-cli-review/final-integration에 보관한다.

## 사용자 진행 막힘 검토 — 2026-10-07 코드 검토 종료

- 화면 전환의 준비/프레임·게이트/진단 예외, 모션 정리 실패와 새 화면의 준비 취소 실패가 입력 잠금 또는 알파0를 남기는 경계를 재현했다. UITransitionLogic이 예외 경계와 독립 진단으로 복구하며, 권한 게이트 실패를 완료로 간주하지 않고 등록된 복구 화면으로 이동한다. 즉시 전리품/탐험 복귀도 ImmediatePresentation을 정리하고, 이미 실행한 route를 다시 실행하지 않는다. 정상적인 읽기 대기·중립 셸·이전 세대·감소 모션은 유지한다.
- PlayerDBManagerComponent의 저장소 핸들 준비/hydrate/성공 후처리 예외로 IsLoading/RequestReady가 종결되지 않던 경계와, 종료할 검증이 재시도 카탈로그 검증에 다시 의존하는 경계를 재현·수정했다. 전체 LoadBootstrapAttempt를 기존 BOOTSTRAP_EXCEPTION/UnsafeSession 종료로 연결해 부분 계정의 저장·게임 요청을 열지 않으며 게시 환경은 기존 종료 호출을 사용한다. 원본/오류 객체를 로그 문자열로 변환하지 않는다. 정상 일시 읽기/카탈로그 재시도 상한은 그대로다.
- 집중 호스트 결과: 전환18·읽기/접속 실패9·저장 주소/코덱8·요청 수명15·수동 정산/복귀7·성장 복귀1 통과. 최초 전체 접속17 실행의 신규3입력 실패는 게시 종료 port의 KickReason 누락으로, enum과 종료 사유 assertion을 넣고 해당 사례 및 읽기 클래스9를 재실행 통과했다. 과거 결과를 현재 전체 제품 PASS로 합산하지 않는다. 화면·타이머·퇴장/저장 일부는 명시된 호스트 포트다.
- 기존 합성 계정 입력의 UserId 원문·ProfileCode 단일 이관·RunHistory/미수령 보상·영수증, 저장 후 재로드·불완전 ACK·부분 계정 무혼합·실패 후 새 로드/저장 차단을 확인했다. 이번 작업에 영구 필드/스키마/ID 변경이나 DB 호출 추가는 없다. 실제 출시 유저 export·구버전 롤백·네이티브 저장/재접속·Maker/게시 UI/RPC는 미검증이며 기능 완성/배포 준비 완료 판정이 아니다.
- 수정2클래스71메서드 호스트 로딩/self 호출·Python AST2·대상 diffcheck·회귀 등록 확인. 새 클래스 의존 없음. Architecture_Guide·부록16/17/18·StateMachine_Matrix·회귀 README/catalog을 갱신했고, 남아 있던 이전 스타일/TransitionGroup 설명도 현행 단일 순차 교체로 맞췄다. GDD 본문/데이터·에셋 편집 안내에는 해당 변경과 충돌 없음.
- 버전/차단4파일 SHA 불변: CoreVersion26.10·LaunchFeatureGate·LeagueRule/LeagueTier를 유지했다. .ui/.map/.model·.codeblock·Environment·Archive·운영 DB/Maker 미수정/미실행. 별도 작업의 스크립트 변경17개와 기존 staged/미커밋 변경도 보존했으며 본 작업으로 귀속하지 않는다. 직접 stage/commit/push하지 않았다.
- 원본·한정 근거·중간 조사/todo는 C:/Users/k05n1/AppData/Local/Temp/de-progression-review-20261007-BevWdv에 보관한다. 추가 재현 결함을 찾지 못한 마지막 검토 뒤 이번 작업을 종료했다. 새 실패 입력/로그 또는 실제 점검 요청 시 해당 경로를 재개한다.

## 리그 플레이오프 검토·공통화 — 2026-10-07 코드 검토 종료

- 구형 동결 참가자 인덱스 누락의 빈 순위/잘못된 잔류, 손상 명단·누락/비정수/무한 합산 점수의 승격, 누적 오버플로의 부분 반영, 구형 플레이어 헤더 누락의 AI 채점·자기 팀 상대 주입을 재현·수정했다. LeagueSchedule의 동결 명단/플레이어 식별과 LeagueMatch의 검증된 합산 점수를 경기·상대 주입·최종 순위가 함께 사용하며 원본을 조회 중 보충 저장하지 않는다.
- 참가자별 확정 보스 승리 판정을 SharedBossCombatPolicyLogic.ResolveCommittedPartyWins로 공통화했다. 챔피언십은 기존 진입점에서 위임하고, 수동 리그는 신뢰한 비공개 Run, 자동은 같은 정책의 DungeonResultReport 완료 결과를 읽는다. 다른 AI 팀 처치를 내 보너스 점수로 인정하는 경계를 재현해 수정했다. 전리품 자격과 참여 승리, 구형 판정·이미 저장한 보고서/아카이브는 유지한다. UI는 기존 탐험/재생·공용 카드 경로를 공유하고 서로 다른 전용 편성/시즌 화면을 유지한다.
- 플레이오프 홈/결과 투영의 잘못된 커서 예외를 차단했고, 진출 안내·첫 경기의 정규 시드는 유지하면서 후속 경기의 동점 순위를 실제 팀 ID 판정에 맞췄다. UIBuilder 실제 참조24개·컴포넌트와 등록된 Navigate 진입/정산/복귀 경로를 정적으로 확인했다.
- 영향 호스트 회귀: 진행/홈9·참가자6·정산/순위5·성과/수동정산6·보고서2·챔피언십7·정산/ACK13·진입복구7·보상 outbox3·기존 공유 피해4·카탈로그7·HOME5 통과. 현재 구매 확인창을 누락한 HOME 기대와 새 정책/기존 저장 검증 함수를 누락한 fixture만 보완했다. 제품 구매 규칙·저장 검증·회귀 assertion을 우회하지 않았다. 테스트 결과는 경로별 호스트 실행이며 전체 제품/Maker PASS를 뜻하지 않는다.
- 기존 schema 1 합성 사본에서 누락 인덱스/헤더/커서·숫자 문자열 점수·추가 저장 키·보상·영수증을 보존하고 변경/저장/재로드·완료 재전송과 손상 입력의 무변경 거절을 확인했다. 새 영구 스키마·키·ID·데이터 기본값 덮어쓰기·별도 DB 호출은 없다. 실제 출시 유저 export·네이티브 저장·구버전 롤백 실행·실제 재접속은 미검증이다.
- 수정11클래스 전체158메서드 호스트 로딩/self 호출·Python AST9·대상 diffcheck 통과. 새4개 의존에 역방향 호출 경로 없음. 부록02/11/18·Architecture_Guide·StateMachine_Matrix·기존 회귀 README/catalog을 갱신했다. GDD 본문·부록17·데이터/에셋 편집 안내에는 충돌 없음. PLAYOFF_ENABLED=0·등급 규칙·LaunchFeatureGate의 시작 SHA3개는 불변이며 접근 차단을 해제하지 않았다.
- 원본·일회성 근거는 %TEMP%/de-playoff-review-20261007-gQVPMq에 보관. 외부 HEAD 이동과 staged/미커밋 변경을 보존하며 직접 stage/commit/push하지 않았다. 마지막 검토에서 추가 재현 결함이 없어 이번 반복을 종료한다. Maker·게시/UI/RPC·운영 DB 미실행이며 기능 완성·출시/차단 해제 준비 완료 판정은 아니다. 새 재현 또는 기능 점검 요청 시 재개한다.

## 은퇴·교관 반복 검토 — 2026-10-07 코드 검토 종료

- 개별 작업·교관 레코드와 성향 후보의 미지원 버전, 손상된 교관/후보 형식이 ValidatePayload를 통과하던 실패를 호스트에서 재현했다. FacilityStatePolicyLogic.GetValidationCode가 정규화·명령·저장 전 거절하여 원문을 보존하도록 수정했다. 영구 스키마·키·교관/전승 ID·지급 규칙을 바꾸지 않았다.
- 시설 저장 회귀16 통과: 전체 상태의 구형 무표기/0~5, 개별 무표기/0/1, 저장 후 재로드·재실행·전승 ID/등급·배정·작업/영수증 보존 및 미지원 형식의 실제 레지스트리 인코딩 차단. 모든 입력은 합성 사본이며 실제 출시 유저 저장본/운영 DB 호환 검증은 아니다.
- 은퇴 수령/롤백/중복13, 자동 점유5, 정확한 전승8, 슬롯 이관5, 성장/정산10, 교관 배정/해제 롤백·재시도2 통과. 자동 점유 fixture의 누락된 몬스터 카탈로그 읽기 포트를 보완했고 제품의 점유 검사나 assertion은 완화하지 않았다. 수정 정책10메서드 호스트 로딩·Python AST·대상 diffcheck 통과.
- 교관 갤러리·선택 팝업·은퇴 후보/확정 대상과 메타 기록 조회/응답 소유권 연결을 코드/UIBuilder에서 대조했다. 은퇴 진입 차단 관련4파일 SHA는 시작값과 동일하다. Maker/게시 UI·실제 재접속·운영 저장을 수행하지 않았으며 차단 해제 또는 기능 완성/출시 준비 완료를 주장하지 않는다.
- 부록09의 후보6개 설명을 해금한 고유·슬롯 후보 최대10개 표시/1~4등급 선택 계약으로 맞췄다. Architecture_Guide·TDD18·StateMachine_Matrix·회귀 README에 저장 실패 보존과 현재 차단을 반영했다. DATA_EDIT_HERE/ASSET_EDIT_HERE와 본문 GDD는 해당 구현 변경과 충돌하는 서술이 없어 수정하지 않았다.
- 관련 원본·diff·일회성 근거는 %TEMP%/de-retirement-review-20261007-Gao31t에 보관. 공유 트리의 외부 HEAD 이동은 보존하며 직접 stage/commit/push하지 않았다. 마지막 검토에서 추가 재현 결함이 없어 반복 중지. 새 실패 입력·기능 점검 요청 시 해당 경로를 재개한다.


## 챔피언십 반복 검토 — 2026-10-07 코드 검토 종료

- 미래 경기/편성 버전이 CAS에 들어가던 경계, compact 경기 ID 덮어쓰기, 생성 실패의 대기열 손실·오류 전파, 등록 로스터 누락 예외를 재현·수정했다. 공유 보스의 점수·다음 라운드 버프를 확정 영수증의 참가자별 처치 사실에 연결하고, 클라이언트 리플레이의 bossEncounters 내부 상태 노출을 제거했다. 기존 아카이브·구형 전투 판정·저장 키와 영수증은 보존한다.
- 영향 호스트 회귀: 합성 구형 시즌/실패 보존17, 점수·리플레이7 통과. 공유 작업 트리에서 함께 변경된 GUID 아카이브와 보상 claim 선확인도 보존했고 현재 소스로6인 CAS/충돌 패배 아카이브2·보상4 통과를 확인했다. 로스터5·카탈로그4·공유 인스턴스20의 이전 집중 실행도 통과했으나 실행 시점이 다르므로 현재 전체 PASS로 합산하지 않는다.
- UI의 실제18개 UUID/컴포넌트와9칸 동적 명단/버튼 호출 연결을 정적으로 대조했다. 진입 차단4파일 SHA 불변, HEAD/branch 유지. 수정4클래스의 호스트 로딩·self 호출, Python AST와 대상 diffcheck 통과. 운영 DB·Archive·stage/commit/push 미실행. 임시 사본·diff는 %TEMP%/de-champions-review-20261007-7SQTJi에 있다.
- 사용자 답변대로 매월1일 한국시간05:00 시작·12일 월간을 기획서에 반영했다. 기능 점검 미완료에 따른 프론트 차단을 그대로 둔다. GDD, 부록01/11/18, Architecture_Guide, StateMachine_Matrix, DATA_EDIT_HERE, 회귀 README를 갱신했다.
- 코드·호스트 범위의 마지막 검토에서 추가 재현 결함이 없어 반복 종료. Maker/게시 다중 계정/실제 출시 저장본·운영 데이터 전체 주기는 미검증이며, 런타임 완성·출시·차단 해제 준비 완료 판정은 아니다. 새 재현 증거 또는 기능 점검 요청이 있을 때 재개한다.


## 보스 반복 검토 — 2026-10-07 코드 검토 종료

- 사용자 범위: 보스 기획·UI 접근·공유 세션·전투·보상·저장 호환성·책임 분리. Maker 제외, CoreVersion 26.10 유지 승인. 수정 후 마지막 코드·호스트 경계 검토에서 추가 재현 결함을 찾지 못해 요청한 중지 조건에 따라 이번 반복을 종료했다. 실제 엔진과 라이브 저장까지 완성·출시 준비 완료라는 판정은 아니다.
- `BOSS-DEFEAT-ROLLBACK-20261007`: 전멸 detach가 후퇴/부상/강제퇴장의 실패 반환을 무시하고, 실패한 terminal 마감도 다시 처리하지 않는 경계를 재현·수정. HP·슬롯·유닛·기여도·영수증의 객체 참조를 유지하는 RAM 원복을 공통 소유자에 두고 시계가 재사용한다. 새 실패·재시도·체크포인트 JSON 회귀 6개 통과. 구형 표식 누락과 새 선택 표식 포함 상태를 모두 읽는다. 기존 DB 키·버전·영구 ID 유지, 운영 DB 조작 없음.
- `BOSS-SAVED-LIVE-READY-20261007`: 기존 전체 저장 Run 형식의 LIVE 보스 준비 확인이 ephemeral 조회에서 끝나 수신되지 않는 문제를 재현·수정. 동일 Run/보스/전투 ID 검증·구형 GetData 캐시를 사용하고 소실된 ephemeral RAM은 헤더로 대체하지 않는다. 새 구형 JSON 입력·잘못된 ID·중복 준비·큐 cursor 검사와 기존 소유자/FIFO 준비 검사 2개 통과. 실제 출시 유저 사본·네이티브 저장·재접속·Maker UI는 미검증.
- `BOSS-JOIN-FAILURE-20261007`: 잘못된 HP를 무시하거나 실제 초기화의 invalid 결과를 fallback 전투로 진행하는 입력 2개를 재현·수정. 늦은 소대 생성 실패까지 typed 오류로 전파하고 거절 시 기존 참가자·역사적 장부·HP·RNG·큐를 원복. 세 집중 회귀와 정상 입장·난입을 포함한 증분 전체 33개 재실행 통과.
- `BOSS-FRAME-CLOCK-20261007`: 60프레임이 960ms로 줄어드는 경계와 실제 계정 작업 callback 중의 전투 변경을 재현·수정. STEP_MS 단위로 소수 프레임과 같은 Run의 대기 시간을 모으고 기존 계정/쓰기 직렬화 경계를 따른다. 퇴장·저장 차단·Run 교체에는 이월하지 않는다. 경계 실패 전 성공 단계·재시도 부채를 다음 요청 사본에 발행한다. 새 집중 5개·원래 시계 9개 통과. 계정 FIFO/사본 발행은 실제 코드, 프레임 전달·일부 전투 진행은 명시 포트다.
- `BOSS-WIPE-ORDER-20261007`: 동시 전멸이 테이블 해시 순서로 후퇴 노드 점유를 결정하는 경계를 실제 패배/후퇴 코드로 재현·수정. 저장된 partyOrder 우선·목록 밖 참가자 ID 정렬을 사용한다. 실패 원복·terminal 재시도·JSON·동시 전멸 7개 통과. 보스 복귀12·LIVE6·소대 상태4도 추가 실패 없이 통과했다.
- 기존 호스트 결과: 소대 효과 격리 4, 시계 9, 증분 30(참가 오류 수정 전), 준비 10(구형 준비 수정 전)+준비2, 후퇴5+신규6, 영수증5, 런타임 JSON/원복8, 실측 피해4, 공간 점유4, 히든충돌13, 차원진행7, 보스 스킬확장12 통과. 보상17개 중 기존13개는 구 입력에서 통과했고 HP 원장·이벤트 의존성을 보완한 실패4개 및 실패주입1개는 재실행 통과. 서로 다른 수정 시점·입력을 합산한 전체 PASS가 아니다.
- 최종 추가 실행: 준비 전체11·보상 전체17·공통 피해6·회복 생존3 통과. 공통 피해의 초기 6실패는 분리된 MonsterSkillPassiveLogic 미로딩으로, 실제 패시브 소유자를 연결해 해결했다. 테스트 결함도 보완: 패배 영수증의 자동 참가/보스 노드 의존성, 보상 fixture의 exact-ID HP 원장과 이벤트 의존성, 히든/차원 fixture 공용 카탈로그 포트, 변경된 1칸 BACKSTEP 기대와 구형 0.5칸 회귀. 게임 밸런스·카탈로그 값은 변경하지 않았다.
- UI 빌더로 제단·전투 개시·토벌·전투 리포트 41개 참조를 확인했다. UIMotionComponent는 native가 아닌 script 타입임을 재확인해 누락 가설을 기각했다. 개시 버튼→StartPreparedBattle→START_COMBAT과 Navigate 준비 경로를 코드로 추적했다. 클릭·렌더·RPC의 실제 엔진 동작 증거는 아니다.
- 문서: 부록17, Architecture_Guide, StateMachine_Matrix와 테스트 README 최신화. 시작 미커밋 변경 보존. 같은 보스 파일에 별도로 들어온 이동 노드/처치 상태 보존 변경도 유지했고 본 작업 결과로 귀속하지 않는다. 기준 사본 `%TEMP%/de-boss-review-20261007-wbnw1lx4`. 긴 로그·중간 사본을 Docs에 생성하지 않는다.
- 구조/최종 검사: self 호출 감사 812개에서 미해결0, 수정 mLua 4개 추출·Python 9개 AST·대상 diffcheck 통과. 시작 사본 대비 추가 클래스 의존성은 Clock→MasterDataValue, RunState→DBManager/CombatRuntimeCatalog다. MasterDataValue는 하위 의존성 없고, DBManager는 기존 Save 경유 경로에 이미 있으며, Catalog 도달 6개에서 RunState 역참조가 없어 새 순환을 만들지 않는다. 전체 프로젝트 구조 감사는 범위 밖 LeagueZonePresentationLogic/BackgroundShowcaseUILogic/MakerSystemOverlayLogic의 미등록 역할과 OperatorPresenceEvent 지원 계약 오류로 실패했다. 전체 의존성 그래프에는 5개 순환 영역이 남으므로 프로젝트 전체 구조 PASS는 아니다. 이 범위 밖 파일/등록은 수정하지 않았다.
- 재개 조건: 새 보스 재현 입력·기획 변경·관련 코드 변경 또는 사용자의 엔진 검증 요청. 실제 출시 유저 사본의 읽기→저장→재로드와 Maker 빌드/UI/RPC는 미검증이다. 기존 영구 키·버전·ID 변경과 운영 DB 조작 없음. Maker·commit/push·하위 에이전트 실행 없음.

## 에너지 아이콘·리그 편성 표시 갱신 — 2026-10-06

- 에너지 충전창 교환 비율과 현재/구매 후 에너지·차원결정 사용/보유량은 기존 등록 아이콘과 숫자로 표시하도록 UIBuilder로 변경했다. 교환 비율의 DescText/GainText 바인딩을 함께 주입하고 비용/에너지의 여섯 언어 CSV 및 네 언어 번역 원본에서 재화 이름을 제거했다. 구매 규칙·차감·보유 상한은 변경하지 않았다.
- 사용자 지정 기준인 일반 던전 편성 RefreshMemberSelectionState(false)를 확인하고 같은 공용 ApplyRosterCard를 사용했다. 리그 선택/해제/초기화는 캐시와 바뀐 표시 셀만 갱신하며 SetTotalCount·아바타 재적용을 하지 않는다. 전체 편성 갱신은 서버 데이터 적용·언어 변경 때만 한다. 같은 상세 아바타의 중복 적용도 줄였다.
- 호스트 UI/번역 회귀 5건, 기존 리그 진입/복구 7건·다이아 등록 UI 선택 사례 1건, 데이터셋/로케일 카탈로그 각 9건과 호출 해석 감사 통과. UIBuilder 쓰기 오류 없으며 아이콘의 실제 바인딩·기존 RUID·비율 유지·입력 통과·반복 적용 시 UUID 보존을 재읽기로 확인했다.
- Maker Refresh는 다른 Play Test 실행 중이라 unavailable이었다. 사용자 답변 ‘지금은 코드 검증까지만 진행’에 따라 Stop/Play·최신 Maker 빌드·화면 실측은 하지 않았다. 코드/저작 UI 검증을 실제 화면 확인으로 보고하지 않는다. 다음 편집 모드 Refresh 후 표시를 확인할 수 있다.
- Architecture_Guide, UI 구현 부록, DATA_EDIT_HERE, ASSET_EDIT_HERE, 회귀 README를 갱신했다. 관련 없는 공유 작업과 Git index는 보존했고 커밋·출시는 수행하지 않았다.

## 운영 계정 접속 조회 연결 — 2026-10-06

- `RequestOperatorPlayerPresence`와 `OperatorPlayerPresenceLogic`을 연결했다. MSW의 현재 유저·인스턴스 페이지·인스턴스 간 이벤트를 사용하고 현재 보이는 다섯 행을 응답 후 30초마다 관측한다. 계정 DB 재스캔·접속 상태 저장·lease/TTL·세션 소유권 구현을 추가하지 않았다. 확인된 양성은 ONLINE, 전체 조회/전송/응답이 확인된 음성만 OFFLINE, 실패/누락은 UNCONFIRMED다.
- 호스트 접속 회귀 9건, 운영 정책 회귀 5건, 보안 시나리오 177건/RPC 경계 494건 통과. 호출 해석·RPC/호출 제한 감사, 데이터셋 직렬화 9건·로케일 카탈로그 9건도 통과했다. 신규 애플리케이션과 이벤트의 클래스 역할을 등록했다. 기존 조회 시간초과 회귀는 5건 통과 후 대체 요청 fixture 한 건을 현재 재클릭 coalescing 계약에 맞게 실제 RequestDirectory 교체 경로로 수정하여 선택 재실행을 통과했다. 기능과 회수/보상 재전송 정책은 바꾸지 않았다.
- Maker Refresh와 자동 코드 메타데이터 생성 확인, 21:06 KST 빌드 로그 1,358건 중 Error 0/Warning 85. 기존 코드 검증 범위를 유지하여 Play 조작과 실제 게시 다중 인스턴스 검증은 수행하지 않았다. 라이브 API 연결을 게시 환경 실측 완료로 보고하지 않는다.
- 병행 작업의 미등록 launch_feature_gate_regression.py 때문에 전체 테스트 목록 감사가 중단되었고, 전체 번역 감사에는 배경/스카우트 소리 시연 화면의 소유 분류·동적 갱신 지적이 남아 있다. 접속 회귀 등록과 신규 접속 로케일 두 키에는 해당 지적이 없다. 병합 충돌은 다른 작업에서 처리했고 이 작업은 충돌 해결·커밋·출시를 수행하지 않았다.
- Architecture_Guide, UI/Technical 부록, Account_Inspection, DATA_EDIT_HERE, 테스트 README를 갱신했다. 재개 시 게시 운영자 명부 권한으로 서로 다른 MSW 인스턴스의 테스트 계정을 표에서 관측해 통합 확인한다.

## 최근 24시간 커밋 검토 — 2026-10-06

- 범위: 요청 시작 시점 기준 2026-10-05 17:48~10-06 17:48 KST, `6d07e817` 이후 `ec7b0ac1`까지 비병합 29개 커밋. 공유 작업 트리의 기존 변경과 Git index는 보존하며 커밋·출시는 하지 않았다.
- 수정: 번역 수입으로 바뀐 스킬 이름·초 단위 쿨타임 표기를 복원했다. 상점 주문/재화 부족·대원 방출·스킬 장착/습득·성장 선택 안내는 이름·수량을 포맷 인수로 전달해 중복 문구와 선택 개수 괄호 누락을 막았다. 실제 호출부와 6개 언어 CSV 회귀를 추가했다.
- 연결된 기존 결함: `a6922cad3`에서 도입된 보스 리플레이 준비 요청은 검토 기간 이전부터 공통 호출 제한·입력 예산·계정 FIFO 경로를 우회했다. Bridge RPC와 ServerOnly 상태 기록으로 분리하고 대기 후 run/보스/전투 ID를 재검증하며 중복 준비를 무시한다. 전투 결과·피해·보상·서버 시계는 변경하지 않았다.
- 검증 도구: 카탈로그에 누락된 회귀 96개를 등록하고 공용 import 전용 모듈 2개는 실행·통과 수에서 제외하도록 명시했다. 루트 던전 테마 회귀는 exploration 폴더로 이동했다. 오래된 테스트 호출·데이터·숫자 예제를 현재 계약과 통제된 수치 fixture에 맞췄다. 등록 96개를 이번에 모두 실행했다고 주장하지 않는다.
- 추가 수정: 치료소 실행/취소 간격 12px를 기존 문서의 16px 계약으로 복원했다. 이적시장 touch-only 재생성이 평점 띠 아래의 140px 스크롤 영역을 168px로 키워 입찰 안내를 침범하던 생성기 오류를 수정했다. UUID·스크롤 콘텐츠·거래/치료 동작은 유지한다.
- 호스트 검증: 주요 수정 경로 95건 단일 재실행, 실행기/배치 검사 28건, 보안 시나리오 177건·RPC 경계 491건 통과. 이동한 테마 회귀는 10건 통과 후 오래된 배경 대상 fixture 1건을 현재 BackgroundClip/Artwork 경로로 수정해 선택 재실행을 통과했다. 스크립트 호출·보안·데이터·6개 언어 로컬라이제이션 감사와 전체 테스트 목록 조회도 통과했다. 실행 로그·일회성 스크립트는 시스템 임시 폴더에 둔다.
- 문서: Architecture_Guide, UI/Technical 부록, DATA_EDIT_HERE 및 테스트 README를 실제 계약에 맞춰 갱신했다. Maker는 Refresh와 빌드 로그만 확인했고 Play/실계정 RPC/비공개 출시 화면 재현은 실행하지 않았다. 새로운 실패나 출시 재현이 있을 때 해당 경로를 재검증하며 과거 PASS를 전체 월드의 현재 런타임 보증으로 사용하지 않는다.
- 마지막 Maker 빌드 로그: 2026-10-06 18:56:48 KST, 1357건 중 Error 0·Warning 85. 공유 작업 중 추가된 미커밋 기능은 이 29개 커밋 검토 범위에 포함하지 않으며, 기존 staged 파일과 다른 작업의 변경을 되돌리지 않았다.

## DB-CREDIT-V2-IMPLEMENTATION-20260919 — 후속 비플레이 구현

사용자의 실제 플레이 외 작업 전부 진행 지시에 따라 bounded replay(리플레이 합계8청크/배치 재접속), 동일 player 마지막 전투 본문 재사용·독립 복원, reader-first v3 writer/v4 reader 모드, 삭제의 전체 ACK/참조 bytes/소유 세션 실패 보호를 추가했다. 오프라인 inventory는 준비/불확실/read pin과 보조 manifest를 보호하고 어떤 출력도 삭제 권한을 부여하지 않는다. 에너지/시설 UTC·시장·지속 예산 도구 및 기존 게임 결과/정산 경계 회귀를 유지한다.

직전 전체108/109의 유일한 실제 장비 grid 잘림은 기존8열112 계약을 UIBuilder로 복원했다. 기존 assertion·UUID/skin/비대상entity·22px우측 간격을 보존하고 단독 검사 통과를 확인했다. 최종 전체 실행·SHA·인계 경계는 [DB 구현 보고서 §8](Reviews/2026-09-19/DB_Credit_Optimization_Implementation.md#8-후속-비플레이-구현-및-최종-검증)에 기록한다. 다른 작업의 Control/Contract·Git index·브랜치는 변경하지 않는다. 실제 Maker/다중 인스턴스/운영 부하·배포·결제·DB 정리는 미실행이며 실행 담당의 관문이다.

현재 판정과 다음 행동은 [Control](Continuous_Review_Control.md)을 따른다. 이 파일은 누적 이력이므로 필요한 문제 ID의 절만 읽는다. 문서 위치·기록 기준은 [운영 문서 안내](../../../Docs/Operations/README.md)에 있다.

## DB-CREDIT-V2-IMPLEMENTATION-20260919

사용자 별도 요청의 DB 크레딧 계획 v2를 이어서, 채택한 저위험 변경의 로컬 구현·검증을 종결했다. 기존 계측/소진 재시도·우편·v4 코덱·단일 값 Batch를 보존하고 우편 조회 시계 분리, 히스토그램/카운터 검증, native 비용과 분리된 계정·로그인·캐시 관측, 시장 복구 회귀를 추가했다. [구현·검증 기록](Reviews/2026-09-19/DB_Credit_Optimization_Implementation.md)에 P0–P7 및 S01–S24의 실제 범위와 보류 조건을 정리했다.

직전 전체 호스트 결과는 104/105(당시 core 부분집합 76/76), 유일한 실패는 별도 UI `equipment_motion_hierarchy` viewport 검사다. 최종 영향 검사 13/13·감시 입력 1502개 변화 0은 [증거 JSON](../../../Docs/Operations/ReviewEvidence/2026-09-19/db_credit_completion_verification.json)에 보존했고, 계측 통합은 별도 19/19·우편 시계 회귀는 33/33이다. 신규 시장 등록 후 host 106개 전부를 새로 통과했다고 주장하지 않는다. 실제 Maker/운영 DataStorage/다중 서버·큰 계정 전체 주기 비용/배포는 미검증이며, 25명×10단계 가정의 Set/Delete 용량 하한도 남아 있다. 다른 작업의 UI·Control·Contract를 바꾸거나 stage/commit하지 않았다. DB 후속 행동은 승인된 실제 환경의 전체 탐험·로그인·복구·정리 계측 수집이며, 기존 Control의 무관한 다음 행동은 교체하지 않는다.

## GAMEPLAY-CONTRACT-UNIFICATION-20260917

후속 사용자 명시 요구로 승급 popup 종료/강제종료의 이전 성격 확정, 첫 정상 탈출 보상의 임무 업적 이전, 코스메틱의 성격 불변, 수동·자동 공통 획득 가방·약탈을 구현했다. 기존 선택 보류·첫 탈출 삭제 여부의 미확정 판정은 대체됐으며 과거 검토 원문은 이력으로 보존한다.

집중 회귀는 승급 popup 18, 로그인 복구 5, 캐릭터 메타/코스메틱 6, 성격 재시도 4, 첫 탈출 업적 9, 실제 가방 약탈 9, live 가방 10개가 통과했다. 전체 호스트 첫 실행 74/78의 네 실패는 구형 Run에 대한 새 화물 의존성 경계 두 곳과 부분 로딩 테스트 두 곳에서 발생했다. 구형 Run의 기존 처리와 actual 메서드 로딩을 보완한 뒤 단일 전체 재실행에서 **78/78 PASS, 실패 0, 종료 코드 0**을 확인했다. `host-final-2.log`, 실행 세션 `48911`, 완료 출력 `71c9dd`; [계약 통일 보고서](Reviews/2026-09-17/gameplay_contract_unification.md)에 확정했다. `git diff --check` 통과, HEAD와 빈 index 유지. 실제 Maker 전용 5개·운영 저장소·기기 강제종료는 별도 미검증이다.

백업·실행 로그는 시스템 임시 `de-contract-unification-20260917-rlgj65b8`에 보존한다. 커밋·스테이징은 하지 않았고 별도 세션의 탐험 기록/배치 변경은 되돌리지 않았다.

## 초기 종결 요약 — 2026-09-13 (누적 이력)

**`MAIL-CAMPAIGN-REVOKE-20260913`: 코드·로컬 검증 종결, 엔진 검증 대기. 전역 철회 후 계정 저장 실패·재접속 조회 장애를 거치면 철회 우편이 25 gold를 지급하는 반례를 재현했다. 최신 조회 실패를 필수 로그인 훅 실패로 전달하도록 최소 수정했다. 캠페인 11개 고유 사례·기존 로그인 11개 통과. 상세 전후 실행과 다음 행동은 아래 동명 절·Control을 따른다.**

**`MAIL-PERSONAL-ACK-20260913`: 코드·로컬 검증 종결, 엔진 검증 대기. 로컬 배송 저장 후 전역 ACK 실패 사이에 템플릿이 비활성화·제거되면 큐가 정리되지 않는 결함을 재현하고 영수증 검사 순서를 최소 수정했다. 새 회귀 8개·기존 우편 회귀 7개 통과. 최신 근거는 아래 동명 절과 Control을 따른다.**

**`MAIL-WORKING-COPY-NORMALIZATION-20260913`: 코드·로컬 검증 종결, 엔진 검증 대기. 우편 조회와 명령 사본의 구버전 정규화 차이를 최소 수정하고 전후 회귀 7개를 확인했다. 최신 근거와 다음 행동은 Control 및 아래 동명 문제 절을 따른다.**

**`UNSTAGED-REVIEW-20260913`: 완료(DONE). 시작 시 미스테이지/미추적 39개 파일의 변경을 검토하고 타당한 수정을 유지했다. 새 일반 탐험이 리그 정산 복구 근거를 덮는 누락을 보완하고 로컬 회귀 61개·Maker 서버 검사 10개를 확인했다. [최종 검토 보고서](Reviews/2026-09-13/Unstaged_Change_Review_20260913.md)의 저장 경계와 검증 범위를 따른다. stage·commit은 하지 않았다. 아래 과거 “다음 조사”를 동일 작업 재개 지시로 사용하지 않는다.**

**`NPC-CMD-NORMALIZATION-20260913`: 완료(DONE). NPC 명령 정규화 결함의 수정·로컬 회귀·Maker 서버 검증·문서 갱신을 마쳤다. 다음 루프의 진행 중 작업으로 이월하지 않는다.**

- 먼저 [현재 검토 제어 기록](Continuous_Review_Control.md)을 읽는다. 상세 근거는 [완료 보고서](Reviews/2026-09-13/NPC_Command_Normalization_Review_20260913.md)에 있다.
- 아래 2026-09-12의 환경 차단·NPC “미확정”·“다음 조사” 문구는 당시 이력이다. 이번 완료 범위의 현재 차단 사유나 재개 명령으로 사용하지 않는다.
- 목표 캐시 활성화는 별도 보류 최적화다. 명령 정규화 완료를 이유로 pending NONE 차단을 해제하거나 캐시 조사를 다음 필수 작업으로 자동 이월하지 않는다.
- 새 회귀 실패, 관련 명령 계약을 바꾼 코드 변경, 사용자의 구체적 재현이 있을 때만 해당 근거를 기록하고 이 항목을 다시 연다. 채팅·루트 변경이나 문맥 축약 자체는 재검토 사유가 아니다.

## 원래 목표와 작업 제약

- 대상: `C:\DungeonExplorers`. 사용자가 명시적으로 중단할 때까지 실제 결함과 유지보수 비용을 줄이는 검토를 이어간다. 검토 완료를 선언하기 위한 수정은 만들지 않는다.
- 범위: 책임 분리, 상태 소유권, 의존 관계와 결합도, 유지보수·확장성의 실질적 문제, 반복 계산·조회·할당, 캐시 오류, 자원·타이머 누수, 경계 조건, 중복 요청, 오래된 콜백, 실패 복구, 서버·클라이언트 상태 불일치, 구현과 현재 문서의 충돌 및 같은 프로젝트의 명백한 결함.
- 제외: UI 최적화와 외관·배치의 미세 조정, 취향에 따른 이름·형식 변경, 사소한 파일 분리, 불필요한 추상화·계층·패턴, 미래를 가정한 범용화, 측정 근거 없는 최적화, 임의의 새 기능·기획 의도·게임 밸런스 변경.
- 수정 전 반드시 문제 발생 상황, 코드 경로·재현·측정 근거, 개선되는 동작이나 유지보수 문제, 변경 범위와 검증 방법을 구체화한다. 부족한 후보는 가설로만 기록하고 분석·검증한다.
- 근거가 충분한 수정은 기존 승인 범위에서 진행한다. 기획 변경이나 새 승인이 필요한 후보는 보류하고 독립적인 검토를 계속한다. 이미 잘 구현된 부분은 새 근거 없이 다시 수정하지 않는다.
- `AGENTS.md`와 필요한 MSW Skills를 먼저 따른다. MSW 런타임 결과는 Maker MCP 호출과 실제 로그로 검증하고, 호스트 대역 시험·과거 로그·현재 런타임 결과를 구분한다.
- 구현 변경으로 충돌하는 현재 기획서·구조 문서·데이터 편집 문서를 같은 작업에서 최신화한다. `Archive/`와 `.ai-bridge/`는 변경하지 않는다.
- 기존 작업 트리 변경을 보존한다. `git commit`, `amend`, `push` 금지. 임의의 되돌리기·삭제 금지.

## 초기 상태 — 2026-09-12 (당시 기록)

**선행 환경 확인 후 대기. 코드 검토·수정·런타임 검증 완료 상태가 아니다.**

- 이번 기록 작성 전 브랜치: `feature/ui2`, 추적 브랜치보다 2개 커밋 앞섬.
- 기준 HEAD: `2c3c667075d8e500de66adf7736f255ee0de9846`.
- 시작 시 `git status --porcelain=v1` 출력 없음: 작업 트리 깨끗함.
- 이 파일은 시작 시 존재하지 않았다. 과거 보고서와 세션의 확인된 사실을 인계용으로 정리해 신규 생성한다.
- 루트 `AGENTS.md` 417행을 확인했다. `Docs/AGENTS.md`, `Docs/Operations/AGENTS.md`는 존재하지 않는다.
- 이 회차의 게임 코드·테스트·기획서 변경: 없음. 사용자 지정 작업 기록만 생성한다.

## 선행 조건과 차단 사유

`AGENTS.md`의 PROJECT CONTEXT는 분석·계획·검색·편집 전에 `msw-general`, `msw-ui-system` 및 Foundation 참조 `platform.md`, `workspace.md`, `entity.md`, `authoring.md`를 로드하도록 요구한다. Skill은 `Skill` 도구로 로드하며 로컬 경로를 추측해 읽는 대체 방식은 금지한다. 실제 조사 영역의 추가 domain Skill도 필요하다.

이번 대화에서 확인한 결과:

- 제공된 executor Skills 전체 페이지와 orchestrator Skills 목록에 필요한 MSW 패키지가 없다.
- 기존 `.builder-work/full-review-maker.cjs`를 읽었으며, `.codex/scripts/start-msw-maker-mcp.cjs`를 통해 MCP `initialize`, `tools/list`, `tools/call`을 수행하는 래퍼임을 확인했다. 이번 회차에서 이 래퍼를 실행하거나 Maker 연결·런타임 상태를 확인하지는 않았다. 따라서 Maker 서버 자체가 없거나 사용할 수 없다고 단정하지 않는다.
- 현재 막힌 선행 조건은 공식 MSW Skills의 로딩 경로이다. 설치 실패나 권한 거부가 확인된 것은 아니다. 지침 우회, 임의 설치, 설정·권한 변경을 하지 않았다.

## 확인한 이전 작업과 근거

아래는 **과거 기록을 읽어 확인한 내용**이다. 이번 HEAD의 코드·테스트·런타임을 재검증한 결과로 취급하지 않는다.

| 근거 | 확인한 내용 | 재개 시 주의점 |
|---|---|---|
| 세션 `2026-09-12-2c0503d3` | 당시 Core 신원 확인 실패로 저장소 접근과 실제 검토를 시작하지 못함 | 이번 회차에서는 접근 성공. 당시 실패를 현재 상태로 보고하지 않음 |
| 세션 `2026-09-11-963235e3` 및 `Meaningful_Code_Review_Followup_20260911.md` | Bridge 종료 경계, 강제 이동의 활동 상태 검사, 리그 정산 대상 검사와 저장 경계 등 후속 작업을 보고함 | 이후 롤백 기록이 존재하므로 이 세션의 최종 답변만으로 현재 동작을 판단하지 않음 |
| [Unstaged_Change_Review_20260912.md](Reviews/2026-09-12/Unstaged_Change_Review_20260912.md) | 수동 보상 수령 후 별도 League UoW 저장 실패 시 `CLAIMED` run과 열린 경기의 조합으로 `LEAGUE_MATCH_ALREADY_OPEN`이 발생하는 회귀를 재현했고, `ApplyMatchSettlement`를 당시 HEAD와 동일하게 복원했다고 기록함 | 실패 뒤 상태 복원만 검사한 시험은 실제 재진입 가능성을 증명하지 못함. 재수정 시 claim → 정산 → 재진입 → ACK 전체 계약을 확인해야 함 |
| 같은 롤백 보고서 | 대상 일치 검사, ACK 저장·재시도, 충전 중복 방지는 유지. 최종 Maker 빌드 오류 0·경고 15, 호스트 검사 22묶음 중 21통과. 단일 호출 종합 진단은 시간 초과였고 후속 검사를 별도로 실행함 | 과거 측정이며 이번 HEAD의 빌드 성공이나 전체 검증 통과로 표기하지 않음 |
| [Exploration_Minigame_Review_20260912.md](Reviews/2026-09-12/Exploration_Minigame_Review_20260912.md) | 미니게임 입력 연결·한국어 문구 결함 수정, 중복 입력·오래된 콜백·화면 이탈 후 타이머 정리 등의 검증을 기록함 | 임시 클라이언트 활동으로 시험하고 서버 점수 전송 전에 차단했으므로 실제 계정의 보상 지급·저장까지 이어지는 종단 검증은 미수행 |
| `git log -4` | `7d01a941` 제목에 던전 붕괴 기획 취소·차원 침략 기획 추가·미니게임 4종 개선이 명시됨. 이후 `c541f1c0`, `2c3c6670` 존재 | 커밋 제목은 변경 단서일 뿐 현재 구현 증거가 아님. 과거 붕괴 강제 이동 후보를 현재 미해결 결함으로 그대로 이월하지 않음 |

## 발견한 문제·수정·이번 회차 검증

- 새로 확정한 게임 결함: 없음. 필수 Skills를 로드하지 못해 현재 구현에 대한 분석·재현은 시작하지 않았다.
- 판정: **수정할 근거 없음 — 코드가 정상임을 검증했다는 뜻이 아니라, 이번 회차에 수정 조건을 충족하는 근거를 확보하지 못했다는 뜻이다.**
- 수행: 프로젝트 지침, Git 상태와 HEAD, 과거 세션, 기존 검토 보고서, 기존 Maker 호출 래퍼 확인 및 이 기록 생성.
- 미수행: 현재 코드의 결함 재현, 테스트 실행, 빌드, Maker refresh/play/execute_script/logs, 실제 저장·재접속 시험.
- 문서 영향: 게임 구현 변경이 없어 기획서·구조 문서·데이터 편집 문서 수정 없음. 기존 보고서를 소급 수정하지 않는다.

## 보류 후보와 이유

| 후보 | 보류 이유 |
|---|---|
| 탐험 보상과 리그 진행 사이의 저장·재접속 복구 공백 | 과거 보고서상 잔여 위험. 현재 HEAD에서 재현하지 않았으며 앞선 UoW 변경은 오히려 재진입 회귀를 만들었음 |
| 미니게임 결과 제출부터 보상·저장까지의 중복·지연·실패 경계 | 최근 보고서는 클라이언트 입력·생명주기를 검증했으나 서버 제출과 저장을 포함한 종단 경로는 검증하지 않았음 |
| 자동 탐험 성능 경고 | 과거 보고서의 worst 596ms는 통제된 현재 HEAD 전후 비교가 아님. 현행 경로와 측정 조건 확인 전 최적화 근거로 사용하지 않음 |
| 붕괴 강제 이동 후 도착 처리 | 최근 커밋 제목에 붕괴 기획 취소가 있음. 현재 적용 여부부터 확인해야 하며 폐기된 기능을 복원하지 않음 |
| 과거 NPC_PROXY·공용 전투 엔진 서술 충돌 | 현재 코드·기획과의 대조가 필요함. 게임 규칙 변경으로 해결하지 않음 |

## 미검토 영역과 재개 순서

1. 정식 MSW Skill 제공 경로가 확보되면 Foundation과 필요한 domain Skills·참조를 로드한다. Git 상태와 이 기록 이후의 변경을 확인하고, 실제 Maker 호출 도구 또는 기존 래퍼의 현재 사용 가능성을 확인한다.
2. 첫 조사 대상은 최근 미니게임의 **결과 제출 → 서버 활동 식별·중복 처리 → 보상 확정·저장 → 응답 → 재접속/재요청** 경계다. 과거 검증에서 제외했던 종단 경로에 집중하고, 이미 검증한 입력·외관을 새 근거 없이 다시 수정하지 않는다. 정확한 호출부와 현재 저장 소유권을 읽은 뒤 검증 가능한 한 경계부터 조사한다.
3. 리그 claim·정산·ACK의 실제 재진입과 저장 실패 복구를 현재 구현에서 확인한다. 순서상 앞뒤 저장 결과와 클라이언트 성공 응답을 함께 추적한다. 기존 승인으로 가능한 버그 수정과 새 복구 정책이 필요한 후보를 구분한다.
4. 현재 차원 침략의 상태 소유권, 종료·이탈 뒤 콜백, 탐험과의 상호작용을 조사한다. 붕괴 관련 과거 후보는 현재 코드·기획에 남은 경우에만 다시 평가한다.
5. 자동 탐험은 현재 조건에서 병목을 측정한 뒤 반복 계산·캐시·자원 수명 문제를 판단한다. 그 뒤 다른 시스템 간 상호작용과 미확인 경계로 계속 확장한다.

각 회차는 확인 근거·수정 조건·변경 범위·검증 결과·미수정 이유·다음 대상을 이 문서에 남긴다. 선행 조건 차단을 전체 검토 완료로 표시하지 않는다.

## 웹 환경 예외 적용 후 실제 코드 검토 — 2026-09-12

- 위 선행 기록은 당시 확인 내용으로 보존한다. 현재 상태는 **로컬 지침 로딩 완료, 저장·복원 및 종료·재접속 경계 검토 진행 중**이다. 위의 Skill 연결 대기와 Maker 래퍼 확인 절차는 이번 사용자 지시로 대체되었으며 현재 재개 조건이 아니다.
- 연속 작업 시작 시각: 선행 기록에 정확한 시각이 없어 임의로 생성하거나 재설정하지 않는다. 이번 실제 코드 검토의 진행 확인 시각은 `2026-09-12 09:43:02 UTC`이다. 종료 조건은 사용자의 명시적 중단이며 종료 시각은 아직 없다.
- 기준 상태 재확인: 브랜치 `feature/ui2`, HEAD `2c3c667075d8e500de66adf7736f255ee0de9846`. 시작 시 기존 변경은 미추적 `Docs/Operations/Continuous_Review_Status.md` 하나이며 그 내용을 보존한다. 브랜치 전환·commit·amend·push·되돌리기는 수행하지 않는다.
- 필수 자료: 루트 AGENTS, msw-general·msw-ui-system SKILL, platform·workspace·entity·authoring, msw-scripting SKILL·datastorage·verify-checklist, Any_Parameter_Migration을 읽었다. map 확인용 builder-protocol·builder-protocol-map 및 platform-maple도 읽었다. `Environment/config`의 CoreVersion은 `26.7.0.0`; MapBuilder 읽기 API로 확인한 `map/map01.map`의 TileMapMode는 `0`이다. 구조 파일 변경은 없다.

### 검토 영역과 현재 근거

| 영역 | 현재 검토 상태·근거 |
|---|---|
| 상태 소유권·의존 관계 | PlayerBootstrapLogic가 플레이어별 도메인·저장 관리자·Bridge를 준비한다. PlayerDBManagerComponent는 load/hydrate/로그인 후처리, PlayerSaveCoordinatorComponent는 dirty 세대·쓰기·계정 작업 잠금을 소유한다. |
| 저장·복원·실패 복구 | ProfileCode 저장소와 UserId 구주소 이관, bootstrap 원자 커밋, 도메인별 hydrate, atomic/batch 완료 처리 및 로그인 훅을 추적 중이다. 과거 완료 판정을 현재 코드 검증으로 대신하지 않는다. |
| 서버·클라이언트 상태 | RequestLoad 및 ValidateCaller가 LoadComplete·LoadSucceeded·RequestReady를 확인한 뒤 서버 스냅샷을 전달하는 경로를 읽었다. 실제 네트워크 동기화는 미검증이다. |
| 요청·콜백·종료 수명 | OnUserLeave → ReleaseRequestState → FlushOnLeave와 Request queue 소유권, retry/autosave 타이머 정리를 읽었다. 실제 Maker 종료 순서는 미검증이다. |
| 비 UI 성능·자원 | 이번에는 저장 잠금·dirty 수집·저장 횟수 경계만 조사한다. 자동 탐험 등 다른 비 UI 성능은 미검토이다. |
| 구현·문서 일치 | Architecture_Guide의 저장·로그인·종료 계약을 관련 코드와 대조 중이다. |
| 연결된 미검토 영역 | 탐험·리그 claim/ACK, 미니게임 결과 제출·보상 저장, 차원 침략 종료 및 상호작용은 이후 조사 대상으로 유지한다. |

이 절 아래에 확정한 문제, 재현·검증 결과, 변경 파일, 미수정 후보와 다음 조사 대상을 추가한다. 이 단계에서는 게임 코드 수정과 Maker 런타임 검증을 완료했다고 주장하지 않는다.

### 문맥 재개 후 완료한 검토 묶음 — 2026-09-12

- 재개 직후 Git 직접 확인: `feature/ui2`, HEAD `2c3c667075d8e500de66adf7736f255ee0de9846`, 기존 미추적 파일은 이 기록 하나였다. 이전 작업자는 현재 협업 목록에 없었고 인계문에서 위임했던 코드·테스트 변경도 실제 작업 트리에 없었다. 위임 사실을 완료로 계산하지 않고 아래 재현·구현을 수행했다.
- AGENTS → msw-general → msw-ui-system → platform → workspace → entity → authoring 순서로 원문 문맥을 복원했다. msw-scripting·datastorage·verify-checklist, Any_Parameter_Migration 및 platform-maple도 전문을 읽었다. 큰 scripting 출력은 잘림을 확인하고 충분한 출력량으로 전문을 다시 받았다. CoreVersion `26.7.0.0` 재확인. map 값은 위 회차의 MapBuilder 확인 근거를 이어받았으며 이번 재개에서는 map을 새로 읽거나 변경하지 않았다.
- 원래 시작 시각·종료 조건은 위 기록 그대로다. 이번 묶음 완료를 프로젝트 전체 검토 완료나 사용자 중단으로 취급하지 않는다.

#### 확정 결함 1: 로그인 훅의 저장 실패 뒤 성공 처리 재개

1. 발생 상황: 출석 `LOGIN_FACT` 저장의 `TransactSetAndWait`가 실패하거나 전체 성공 key를 반환하지 않으면 coordinator가 `BlockUnsafeSaves("ATOMIC_COMMIT_UNCERTAIN")`를 호출한다. 기존 Registry는 callback 예외만 검사하므로 뒤 로그인 훅을 계속 실행했고, Finalize는 autosave를 등록하고 `RequestReady=true` 및 `LOAD_OK`로 진행했다.
2. 근거: 실제 authored `SupportFinalizeBootstrapSuccess → RunLogin → GameplayFactOutboxLogic.OnAccountLogin → Append → Stage → PlayerGameplayFactOutboxComponent.Store → SaveDomainsAtomicAndWait → PlayerSaveCoordinatorComponent` 경로를 실행하고 native storage를 `1000001,nil`로 대역했다. 새 11개 회귀 중 7개가 Lua assertion 실패(`FAILED (errors=7)`)로 종료했다. 핵심 실패는 `terminal login reopened RequestReady`였다. 나머지 정상·필수 훅 누락·일반 예외·기존 fixture 경로는 통과했다.
3. 개선: 최초 terminal 실패 이유와 로드 실패 상태를 유지하며 뒤 훅, autosave 재등록, 모순된 성공 로그를 중단한다. 이 결함만으로 실제 계정 데이터 유실이나 외부 요청 gate 전체 우회를 증명한 것은 아니다. 외부 요청은 별도로 `LoadComplete`·`LoadSucceeded`도 검사한다.
4. 변경·검증 범위: `RunLogin(owner, canContinue)`에 필수 계속 실행 조건을 전달하고 처음 실행 전 및 각 훅 완료 뒤 확인한다. DBManager가 owner/manager 유효성과 `LoadComplete`·`LoadSucceeded` 판정을 소유한다. 정상 bootstrap의 `RequestReady=false`는 실패 조건이 아니다. Finalize는 이미 실패/무효화된 상태를 새 `LOGIN_HOOK_FAILED`로 덮지 않는다. 실제 두 번째 caller인 `ArchitectureContractFixtureLogic.VerifyLoginHooks` 한 줄도 같은 계약에 맞췄다.

직접 Registry에서 DBManager를 조회하는 안은 `tools/msw/role_dependencies.csv`의 REGISTRY→COMPONENT 금지에 맞지 않아 적용하지 않았다. caller의 조건 callback만 전달하여 역할 허용 목록과 Registry의 Component/Application 비의존성을 유지했다. 새 `any canContinue`는 기존 callback 관례에 따른 인수이며 구체 타입 이관 작업이 아니다.

`login_hook_failure_regression.py` 수정 후 11/11 통과. 첫 출석 atomic 실패, 불완전 ACK, 정상 순서·readiness, 마지막 훅 실패, 일반 예외, terminal 뒤 예외의 원래 이유 보존, 필수 훅 누락, 조건 callback 누락/false, owner/manager 무효화, 기존 fixture의 정렬·등록 교체·복원을 검사했다. 후속 메일 3개는 부작용 카운터 대역이며 실제 메일 통합 검증은 아니다.

#### 확정 결함 2: 구 UserId 저장소 읽기만 재시도에서 누락

1. 발생 상황: ProfileCode 주소에 계정이 없어 UserId 구주소를 조회하는 동안 최초 일괄 조회나 다음 페이지 조회가 일시 실패하면 즉시 terminal 처리됐다. 같은 native 오류가 현재 주소에서 발생하면 재시도가 예약됐다.
2. 근거: 실제 `LoadAndBootstrap → LoadBootstrapStoragePayloads → PersistenceBootstrapWriteBatchLogic → MasterDataValueLogic.ReadStoragePages → FailLoad`를 실행했다. leaf는 `LEGACY_BATCH_GET_*`를 반환하지만 `FailLoad`는 `BATCH_GET_*`만 허용했다. native `UserDataStorage`·`DataStorageItemPages` 정의와 datastorage 참조의 `1000004=TimedOut`, `1000005=ResourceExhausted`를 확인했다. 새 6개 테스트 메서드(20개 입력 조합)의 수정 전 실행은 legacy 최초/페이지 timeout·타이머 예약 실패·retry callback 조합 4개가 실패했다.
3. 개선: 기존 `PersistenceRuntimePolicyData`의 저장소 읽기 재시도를 현재 주소와 구주소에 동일하게 적용한다. 정책 CSV의 총 시도 3회·기본 대기 2초·jitter와 크레딧 소진 예외를 변경하지 않는다.
4. 변경·검증 범위: `FailLoad.retryable`에 `LEGACY_BATCH_GET_` prefix 한 줄만 추가했다. 새 회귀는 실제 현재 13개 domain key와 legacy 5개 key를 CSV에서 읽는다. legacy key는 `PlayerCore`, `Characters`, `Squads`, `ActiveRun`, `Resources`다. 크레딧 소진, 시도 상한, 대기 0, 타이머 예약 실패, 부분 계정/해석/저장 오류의 비재시도와 callback의 ID clear·실제 bootstrap 재진입을 검증했다.

`bootstrap_load_retry_regression.py` 수정 후 6/6 통과(20개 입력 조합). 타이머·storage/page·backoff 경계는 명시적 대역이며 실제 서비스 장애나 엔진 스케줄링 결과가 아니다.

#### 로컬 검증 결과 및 테스트 환경 보완

| 명령 | 결과·근거 |
|---|---|
| `python -B tools/msw/tests/storage/login_hook_failure_regression.py` | 작업자 실행: 수정 전 11개 중 7개 assertion 오류로 exit 1 → 수정 후 11/11, exit 0. root가 최종 source·새 회귀 전문과 diff를 검토했다. |
| `python -B tools/msw/tests/storage/bootstrap_load_retry_regression.py` | root 실행: 수정 전 legacy 입력 4개 실패, exit 1 → 수정 후 6/6, 20개 입력 조합, exit 0. |
| `python -B tools/msw/tests/storage/review2_request_lifecycle_regression.py` | root 실행: 종료 뒤 대기 요청·FIFO·불확실 상태 격리 4/4, exit 0. |
| `node tools/msw/architecture_contract_regression.cjs` | 작업자 실행: exit 0, `ok=true`, scripts 542 / payloadOwners 13 / registeredScreens 30 / supportContracts 70, failures 없음. 전체 출시 게이트나 Maker 빌드 통과를 뜻하지 않는다. |
| `python -B tools/msw/tests/storage/persistence_architecture_regression.py` | 최초 root 실행: 10개 중 2개가 테스트 대역의 `Environment:IsMakerPlay()` 누락으로 중단. 작업자가 동일 오류 재현 후 fixture 2행만 보완하여 10/10, exit 0. |

기존 저장 회귀 중단의 네 조건: 성공 Load 응답을 처리하는 기존 두 테스트가 assertion 도달 전에 nil native method로 중단했고, 미변경 `GameRequestBridgeSupportLogic.ApplyResult`의 Maker 진단 분기 및 실제 `Environment.d.mlua` 선언과 대역의 누락을 대조했다. 해당 테스트의 `_prepare_load_bridge`에 Maker 진단 밖의 환경임을 명시하는 주석과 `Environment.IsMakerPlay = function() return false end`를 추가하여 원래 Load retry 소유권 assertion을 실행하도록 보완했다. 공통 harness와 게임 구현은 그대로이며 assertion을 약화하지 않았다. 이 실패는 이번 bootstrap 변경으로 생긴 게임 회귀가 아닌 기존 대역 누락이다.

#### 변경 파일·문서 영향

- 게임 코드: `RootDesk/MyDesk/Player/AccountLoginHookRegistryLogic.mlua`, `RootDesk/MyDesk/Shared/Persistence/PlayerDBManagerComponent.mlua`.
- 기존 진단 fixture: `RootDesk/MyDesk/Testing/ArchitectureContractFixtureLogic.mlua`의 실제 caller 한 줄.
- 새 회귀: `tools/msw/tests/storage/login_hook_failure_regression.py`, `tools/msw/tests/storage/bootstrap_load_retry_regression.py`.
- 기존 회귀의 native 대역 보완: `tools/msw/tests/storage/persistence_architecture_regression.py`.
- 현재 구현 계약 최신화: `Docs/Architecture_Guide.md`, `Docs/GDD_Appendices/17_Runtime_Implementation_Contract.md`, `Docs/GDD_Appendices/18_Technical_Design_Document.md`, `Docs/StateMachine_Matrix.md`, `Docs/Operations/Release_Runbook.md`.
- 수정 식별자로 `GameDesignDocument.md`, 전체 `GDD_Appendices/*.md`, Architecture/StateMachine 및 실제 데이터 편집 문서 2개를 검색했다. 부록 02/03의 일반 gate 서술은 현재 구현과 충돌하지 않아 유지했다. GameDesignDocument·DATA_EDIT_HERE·ASSET_EDIT_HERE에는 추가 문서 영향 없음. 미구현 계획, `Archive/`, `.ai-bridge/`, AGENTS, 구조 파일, 자동 생성 메타데이터는 변경하지 않는다.

#### 보류한 경계·런타임 한계

| 후보 | 확인 사실과 미수정 이유 |
|---|---|
| retry 대기 중 퇴장 | actual `FailLoad → FlushOnLeave` 대역에서 Closing=true, 대기 0회, false 반환, retry ID 유지. 이어 actual `OnEndPlay`를 호출하면 대역 timer가 제거되고 ID 0. pending retry가 drain 조건에 없다는 사실만으로 실제 퇴장 순서의 결함을 확정하지 않는다. |
| timer callback/AndWait의 파괴 뒤 재개 | 작업자의 stdin `python -B -` 조건부 시험은 exit 0. ClearTimer 전에 이미 dequeue된 callback이 파괴 뒤 실행한다고 가정하면 `DEAD_WRITE:LoadRetryTimerId`; BatchGetAndWait가 파괴 뒤 재개한다고 가정하면 `DEAD_READ:FailLoad`. Lua coroutine은 host 스케줄링 대역에서만 사용했다. native 문서는 이 순서의 발생·취소를 보장하지 않아 추가 production 수정은 보류했다. |
| batch 저장 실패와 atomic 불확실 결과 정책 차이 | atomic 실패는 계정 차단, dirty batch는 성공 keys/세대 ACK 후 미완료 dirty 유지. native timeout의 late commit 순서 및 실제 데이터 손실 재현이 없어 정책을 통째로 바꾸지 않았다. |
| disconnect/reconnect 이벤트 | native UserDisconnectEvent·UserReconnectEvent는 별도로 존재하지만 프로젝트 handler 없음 자체는 결함이 아니다. 일시 연결 끊김과 완전 UserLeave를 같은 사건으로 단정하지 않는다. |

런타임 확인 필요: Maker refresh/typecheck/build, 실제 storage timeout·late completion, published kick 후 continuation, UserLeave와 entity 제거 순서, timer 취소·진행 중 callback, 실제 최초 접속·재접속 및 메일 후처리 통합. 사용자가 금지한 Maker/MSW MCP·호스트 프록시는 탐색·실행하지 않았다. 계정 잠금·쓰기 잠금·세대 ACK의 기존 방어는 새 근거 없이 변경하지 않았다.

#### 다음 구체적 조사 대상

다음은 서버 미니게임 **TRAP → SITE 활동 token 교체 또는 SITE 보상 반영 → MANUAL_COMMAND 저장 실패 → 재접속/재전송** 경계다. 작업자가 아래 실제 경로까지 식별했으며 아직 이 실패 경계를 재현하거나 결함으로 확정하지 않았다.

- 진입: `GameRequestBridgeExplorationLogic.RequestManualCommand` → `ManualExplorationApplicationLogic.ManualCommand`의 ActiveRun UoW → `PlayerRunStateSupportLogic.SupportApplyManualCommand` → `ManualExplorationCommandDomainLogic.ExecuteMiniGameCommand` → `ManualExplorationActivityDomainLogic.ResolveMiniGameActivity` / 보물상자의 `TreasureChestUnlockSupportLogic.ResolveMiniGame`.
- 확인할 값: `activityToken`, `phase`, party 보상, `lastActionId`, `version`. TRAP 성공은 token을 교체하고 SITE 성공은 party 보상을 반영한다. 저장 실패 시 이 값들이 같은 이전 snapshot으로 복원되는지, 저장 성공 뒤 응답만 잃은 재전송이 추가 보상 없이 같은 상태로 수렴하는지부터 검사한다.
- `ManualCommand`는 commit 실패 시 SAVE_FAILED로 바꾸고 성공 데이터·보상 요약을 비우며, 성공 후에만 `FinalizeImmediateCandidate`를 호출한다. 이 기존 방어를 읽고 실제 효과부터 확인한다.
- 이후 미검토: 리그 claim→정산→재진입→ACK, 차원 침략 종료·탐험 상호작용, 자동 탐험의 현재 조건 병목 측정. UI 최적화·외관은 계속 제외한다.

### 다음 문맥의 재개 확인 — 2026-09-12

- 직전 묶음의 마지막 root `git diff --check`는 exit 0이었다. 이번 재개에서도 직접 재확인하여 exit 0이며, LF→CRLF 안내만 있었다. 브랜치 `feature/ui2`와 HEAD `2c3c667075d8e500de66adf7736f255ee0de9846`는 동일하고 기존 tracked 수정 9개·untracked 기록 및 새 회귀 2개, 총 12개 경로를 보존했다.
- AGENTS와 지정 Foundation 원문·scripting·verify-checklist·datastorage·Any·platform-maple을 복구했다. 처음 AGENTS와 General 합산 출력의 잘림은 충분한 출력량으로 전문 재취득했다. `Environment/config`의 CoreVersion `26.7.0.0` 확인. 시작 시각을 재설정하지 않았으며 이전 31개 통과 회귀를 문맥 변경만으로 재실행하지 않았다.
- 현재 조사: 서버 미니게임 저장 실패 rollback 및 성공 저장 후 응답 유실·재전송. 직전 bootstrap 묶음은 구현·로컬 검증·문서 최신화 완료 상태이며, 아래에는 이번 새 근거만 추가한다.

### 미니게임 저장·응답·공개 activity 검토 완료 — 2026-09-12

- 재개 기준 직접 확인: `feature/ui2`, HEAD `2c3c667075d8e500de66adf7736f255ee0de9846`, tracked 수정 11개와 untracked 6개, 총 17개 경로. 이전 bootstrap 12개 경로와 미니게임 source 2개·새 회귀 3개를 보존했다. 원래 시작 시각·종료 조건은 재설정하지 않는다.
- 지정 순서의 Foundation 원문과 scripting·verify-checklist·datastorage·Any·platform-maple을 다시 로딩했다. entity 합산 출력의 누락 177–201행은 별도로 읽었다. CoreVersion은 `26.7.0.0`; map은 새로 읽거나 수정하지 않았다. 이전 작업자는 협업 목록에 없으므로 현재 파일로 작업을 회수했다.
- 이전 projection 작업의 미종료 Core session `11405`는 재개 첫 원문 읽기에서 terminal 결과가 자동 반환됐다. `minigame_projection_regression.py` 6/6, 9.911초, exit 0이며 미수신 결과를 추정하지 않고 회수했다. source diff, 최종 production 2개 파일과 새 테스트 3개 전문을 root가 확인했다.

#### 확정 결함과 최소 수정의 네 조건

| 결함 | 발생 상황·근거 | 개선과 변경·검증 범위 |
|---|---|---|
| 전체 ActiveRun 저장 문자열의 응답 노출 | `SupportBuildManualCommandResult`가 만든 `domainResult.payloadJson`을 Component가 상태 반영에 사용한 뒤 Application `Result()`의 JSON-safe copy에도 남겼다. primitive string 내부의 ownerProfileCode·seed·상대 snapshot·숨겨진 지도·trace는 projection을 거치지 않았고 `SAVE_FAILED`에서도 남을 수 있었다. 수정 전 response 회귀 6개 중 4개 메서드의 입력에서 총 5개 assertion failure 발생. | `ManualExplorationApplicationLogic.Result()`의 응답용 복사본에 `safe.payloadJson = nil`만 추가했다(주석 포함 2행). 내부 result와 저장 bytes, 바깥 response `payloadJson` 및 정상 공개 DTO를 유지하면서 성공·실패 응답의 private 저장 문자열을 제거한다. 정상/실패/legacy ChooseNode/false 보존/encode fallback 6개 회귀로 검증. |
| 보물상자 활동 token 누락 | `TreasureChestDomainLogic.CreateUnlockActivity`는 token을 생성하지만 `ProjectClientPendingActivity`는 FARMING token만 전달했다. 실제 creation→projection→parser 대역에서 원본 token은 성공하고 공개 token은 빈 값으로 거절됐다. | 공개 token 허용 종류에 TREASURE_CHEST를 포함했다. actual creator→JSON projection→client Complete→server parser 회귀가 정상 token 제출과 empty/stale token 거절을 확인한다. EVENT/NONE/UNKNOWN의 기존 공개 범위는 유지한다. |
| 미니게임 점수 단위·감각 보정 누락 | FARMING/TREASURE_CHEST의 creator는 `displayUnits`와 `senseModifierBp`를 만들지만 projection이 누락했다. 실제 timing/Complete 대역에서 scoreMax=0, FARMING speed=1, 입력 83의 제출은 `token:MINING:0` 또는 `:LOCKPICK:0`이었다. | 같은 projection 메서드에서 `senseModifierBp`와 `displayUnits.basisPointsPerPercent`·`minigameScoreMax`만 새 table로 전달한다. 정상 83점·상하한 clamp·감각 속도 보정·private field 차단·원본 table 비별칭을 검증한다. 소비처 없는 requiredStat/senseValue와 claimToken·함정 정의·원본 판정 입력은 공개하지 않는다. 밸런스/CSV/UI 외관 변경 없음. |

Projection 회귀의 수정 전 결과는 6개 중 Lua assertion 오류 5개, 무관 activity 범위 보존 1개 통과였다. 수정 후 6개 모두 통과했다. 두 projection 결함은 같은 기존 메서드의 diff 7행 추가·1행 제거(6행 순증) 범위로 처리했으며 새 계층·API·구조 파일을 만들지 않았다.

#### 기존 저장·중복 방어 확인 — production 변경 근거 없음

`RequestManualCommand → ManualCommand → ApplyManualCommand → SupportApplyManualCommand → ResolveMiniGameActivity → UoW → PlayerSaveCoordinatorComponent`를 추적했다. 새 `minigame_persistence_regression.py`는 actual command/token 검증, TRAP→SITE token 교체, SITE 상태 반영, detached working copy, canonical payload 교체, UoW rollback, atomic ACK·dirty 세대 처리, 독립 새 Component hydrate 후 같은 action 재전송을 실행한다.

- timeout·불완전 ACK·native exception 대역에서 canonical payload의 이전 bytes를 정확히 복원하고 캐시를 폐기했다. atomic 불확실 결과는 후속 저장/요청을 차단하고 account/write lock을 해제했다.
- 저장 전 codec 실패는 native write 0회였으며 준비 상태를 유지해 같은 action을 안전하게 재시도했다.
- 저장은 반영됐지만 ACK를 잃은 대역에서는 메모리가 rollback되더라도 저장된 새 bytes를 독립 Component에 hydrate한 뒤 같은 action이 추가 저장·해소·지급 없이 중복 처리됐다. TRAP/SITE 모두 검사했다.
- SITE 성공 뒤 응답 유실 재전송도 보상을 다시 적용하지 않았다. 같은 action의 duplicate 검사가 version conflict보다 먼저 실행되며, 새 action의 이전 version과 오래된 token은 각각 거절했다.

보상 크기 60·bundle, schema codec, native JSON/storage, graph/world·NPC/combat advance, 일부 projection/summary 및 freeze/claim/cooldown port는 명시적 대역이다. 실제 밸런스 산식 전체, 실제 DataStorage 장애·재접속·게임 화면을 검증했다는 뜻이 아니다. 위 시험 범위에서 기존 rollback·duplicate·token 순서를 바꿀 근거는 없었다.

#### 최종 소스 조합 로컬 검증

| 검사 | 결과 |
|---|---|
| `python -B tools/msw/tests/exploration/minigame_projection_regression.py` | 이전 session terminal 회수: 6/6, exit 0. 회수 뒤 source 변경 없음. |
| `python -B tools/msw/tests/exploration/minigame_persistence_regression.py` | 두 production 수정이 함께 적용된 상태에서 root 재실행: 6/6, 1.800초, exit 0. 6개 메서드 내 9개 입력 조합. |
| `python -B tools/msw/tests/exploration/manual_command_response_regression.py` | 같은 최종 소스 조합 root 재실행: 6/6, 1.669초, exit 0. |
| `node tools/msw/architecture_contract_regression.cjs` | root 실행: `ok=true`, scripts 542 / payloadOwners 13 / registeredScreens 30 / supportContracts 70, failures 없음, exit 0. |

새 Python 테스트는 합계 18개 메서드가 통과했다. 이전 bootstrap 관련 31개 통과 검증은 보존하며 문맥 변경만으로 반복하지 않았다. targeted architecture 통과는 전체 출시 게이트나 Maker 빌드 통과가 아니다.

테스트 작성 중 두 실패는 게임 결함과 구분한다. 첫 persistence 실행의 0개 테스트/setUpClass 실패는 common harness의 multiline compound assignment 변환 한계였다. 보상 크기 산식만 명시적 fixture로 경계화하고 production/common harness는 변경하지 않았다. 이어진 캐시 검사 7개 오류는 Lua table 재인코딩의 JSON key 순서를 bytes로 비교한 시험 오탐이었다. 캐시 내용만 의미적 JSON equality로 고쳤으며 canonical rollback bytes의 정확한 동일성 검사는 유지했다.

#### 문서와 보존 범위

- 이번 문서 보강: `17_Runtime_Implementation_Contract.md`의 public activity·private response, `03_API_List.md`의 내부/바깥 payloadJson 구분, `16_UI_Implementation_Spec.md`의 token·점수·감각 소비, `RootDesk/MyDesk/Data/Catalogs/DATA_EDIT_HERE.md`의 서버 DTO 소유권.
- `GameDesignDocument.md`, 전체 GDD appendices, Architecture/StateMachine, DATA_EDIT_HERE/ASSET_EDIT_HERE를 변경 식별자와 소비 필드로 대조했다. Architecture의 privacy·DTO 소유권, TDD §12.8, StateMachine의 token·bounded submit은 기존 계약과 일치해 추가 수정하지 않았다. GDD 본문·그 밖의 부록·ASSET_EDIT_HERE는 추가 영향 없음.
- League의 바깥 `StartRun payloadJson.run` 해석은 그대로다. 기존 bootstrap 문서·source·test hunk와 untracked 기록을 보존했다. Archive/.ai-bridge·AGENTS·Environment·구조 파일·자동 생성 메타데이터는 변경하지 않았다. commit/amend/push·branch 전환·stash/reset/clean 없음.

#### 런타임 한계와 다음 경계

Maker refresh/typecheck/build/play/logs, 실제 미니게임 입력·보상·저장·재접속, 실제 storage timeout·late commit·ACK 유실은 런타임 확인 필요다. 사용자가 금지한 Maker/MSW MCP·호스트 proxy/wrapper를 탐색하거나 호출하지 않았다.

다음 조사 대상은 수동 탐험 `ClaimManual → GameplayFactOutbox.Drain → League SettleMatch/ApplyMatchSettlement → ACK → load/reentry`다. `ClaimManual`의 7domain UoW에 League가 없고 `PlayerLeagueComponent.Store`가 payload 교체·dirty 표시만 한다는 현재 코드를 확인 중이다. 이 사실만으로 유실을 확정하지 않으며, `CLAIMED` + 저장된 pendingMatch의 재진입·중복 claim 및 ACK 복구를 함께 검증한다. 과거 별도 League UoW가 만든 재진입 회귀를 그대로 재도입하지 않는다. 이후 차원 침략의 종료·탐험 상호작용과 자동 탐험의 현재 병목 측정을 이어간다.

미니게임 묶음 문서 반영 뒤 `git diff --check`는 exit 0이었다(LF→CRLF 안내만). tracked 수정 14개·untracked 6개, 총 20개 경로이며 새 source 변경은 앞서 확인한 두 파일뿐이다. 이 시점 검증 명령 묶음은 모두 terminal exit 0으로 끝났다. 이어지는 League 조사는 아래에 별도 기록한다.

### 수동 League 정산·저장본 입장 복구 검토 — 2026-09-12

- 직전 문맥에서 아래 League 구현·회귀와 관련 문서 6개 patch까지 완료했고, 이 연속 기록 추가와 문서 최종 diff 확인은 남아 있었다. 이번 재개에서 실제 Git 상태를 확인했다: `feature/ui2`, HEAD `2c3c667075d8e500de66adf7736f255ee0de9846`, tracked 수정 17개·untracked 8개, 총 25개 경로(`db9c77`, exit 0). 인계의 예상 집계와 일치하며 기존 bootstrap·미니게임·League 변경을 모두 보존했다.
- 지정 순서로 AGENTS와 Foundation 원문을 읽고 scripting·verify-checklist·datastorage·Any·platform-maple을 로딩했다. General 합산 출력의 174–241행과 datastorage 394–399행 누락은 별도 read로 보완했다. CoreVersion `26.7.0.0`; 구조 파일은 읽거나 변경하지 않았다. 시작 시각·종료 조건은 위 기록 그대로 유지한다.
- 이전 agent는 현재 협업 목록에 없었다. Core 기록 `2026-09-12-3eb177ff`에서 직전 실행의 terminal 결과를 회수했으며, 문맥 변경을 이유로 성공한 suite를 반복하지 않았다. 이 세션 메타데이터의 시작 시각을 원래 연속 작업 시작 시각으로 대체하지 않는다.

#### 확정 결함 1: 축약된 중복 claim 응답에 의한 성과 점수 누락

1. 발생 상황: 수동 탐험의 claim 원자저장은 완료됐지만 League pendingMatch가 열린 상태에서 claim을 재요청하면, 실제 `ClaimManual` duplicate 분기는 공개 run·gold·reportFacts를 반환하면서 cargo는 생략한다. 기존 `SettleMatch`는 이 응답을 그대로 `BuildRunSummary`에 넘겨 자원·토큰 성과를 0으로 계산했다.
2. 근거: 실제 `ClaimManual → ResumeAll → CommitRunClaim → UoW commit → 저장 bytes → 독립 Component Hydrate → duplicate ClaimManual → SettleMatch` 회귀를 구성했다. 현재 CSV의 자원 계수 120·토큰 계수 200에서 자원 60·토큰 3의 성과 성분 7,200·600이 중복 경로에서 0·0으로 바뀌었다. 이는 두 성분의 누락이며 실제 전체 점수·게임 순위 측정은 아니다. 수정 전 5개 메서드의 입력에서 Lua assertion 오류 7개(`0111bb`, exit 1)가 발생했다.
3. 개선: 최초 claim, 같은/새 action의 중복 claim, 저장본 입장 복구가 동일한 완료 cargo로 채점된다. claim DTO가 nil이거나 임의 cargo를 포함해도 canonical 점수는 바뀌지 않는다. public duplicate 응답에 cargo를 새로 추가하지 않는다.
4. 변경·검증 범위: `LeagueApplicationLogic.SettleMatch`에 outer/inner CLAIMED와 COMPLETE settlement·cargo table 조건을 추가하고, 기존 `BuildClientRun(run)` 투영과 `run.settlement.cargo`로 요약 입력을 만든다. 기존 owner/runId·소대·던전·최초 시작 action·대원 순서 검증은 유지한다. raw run을 직접 전달하지 않아 기존 공개 combat에 없던 rivalDefeatCount 성분을 임의로 추가하지 않는다. 새 actual-method 회귀 5개가 통과했다.

#### 확정 결함 2: claim 저장 후 League 반영 유실 시 명시적 입장 복구 누락

1. 발생 상황: `ClaimManual`의 7domain 원자저장에는 League가 없으며 `PlayerLeagueComponent.Store`는 payload 교체·dirty 표시만 한다. 따라서 claim 저장 성공 뒤 League dirty 상태를 저장하기 전에 종료되면, 저장본에는 열린 MANUAL pendingMatch와 CLAIMED run이 함께 남을 수 있다.
2. 근거: 실제 이전 League bytes와 완료 ActiveRun bytes를 독립 Component에 hydrate한 probe에서 `BeginMatch`는 `LEAGUE_MATCH_ALREADY_OPEN`, ACK는 `LEAGUE_SETTLEMENT_NOT_PENDING`을 반환했다(`d87383`, exit 0). 기존 entry 응답은 열린 경기를 다시 시작하려고 하므로 완료 정산으로 연결되지 않았다. canonical 점수 수정 후 입장 복구 수정 전의 새 회귀는 7개 메서드에서 Lua assertion 오류 14개(`832618`, exit 1)를 확인했다.
3. 개선: 명시적 리그 입장 조회가 정확히 같은 저장된 완료 run을 기존 pendingSettlement로 재구성하여 기존 정산 화면과 ACK로 이어진다. 진행권 0장에서도 가능하며 보상 지급·진행권 소비·run 생성은 반복하지 않는다. 저장 전 응답 유실로 다시 hydrate해도 동일 settlement ID·점수를 재구성하고 최종 라운드 반영은 한 번이다.
4. 변경·검증 범위: `LeagueApplicationLogic.GetEntryOptions`에서 active MANUAL pendingMatch와 CLAIMED run을 확인하고 `EnsureSeason` 전에 같은 `SettleMatch`를 호출하는 10행만 추가했다. 실패를 그대로 반환하고 성공 뒤 League data를 다시 읽는다. 실제 entry bridge·account operation·공개 projection·기존 UI 분기와 Navigate·ACK/UoW를 결합한 새 7개 회귀(18개 입력 조합)로 검증했다. 별도 즉시 League 저장이나 보상+League 단일 트랜잭션은 추가하지 않았다.

기존 HOME `GetSnapshot`은 복구를 실행하지 않는다. 직접 보낸 오래된 Start 요청은 복구 전 `LEAGUE_MATCH_ALREADY_OPEN`, 복구 후 ACK 전 `LEAGUE_SETTLEMENT_PENDING`을 유지하며 ticket/run을 바꾸지 않는다. 다시 명시적으로 entry를 조회하면 정산으로 연결된다. 다른 run·미완료 cargo를 현재 편성이나 history로 추측 복구하거나 UI 자동 갱신을 새로 만드는 변경은 하지 않았다.

#### 로컬 회귀 결과와 fixture 보완

| 검사 | 수정 전·수정 후와 확인 범위 |
|---|---|
| `python -B tools/msw/tests/league/manual_claim_recovery_regression.py` | 5개 메서드·입력별 오류 7개 → 5/5, 1.705초, exit 0(`abd174`). 현재 CSV 점수, 최초/중복·same/new action, nil/forged DTO, incomplete settlement, owner/경기 식별, 기존 공개 범위를 검사했다. |
| `python -B tools/msw/tests/league/league_entry_recovery_regression.py` | 7개 메서드·오류 14개 → 7/7(18개 입력), 1.826초, exit 0(`928081`). 진행권 0, 기존 정산 Navigate, ACK 저장 실패의 exact rollback·재시도·저장본 hydrate·같은 ACK, 응답 유실 재구성, COMPLETE season의 ACK 전 rollover 보류, ACTIVE/AUTO/기존 pending/legacy MANUAL, 불일치 8종과 stale Start를 검사했다. |
| `python -B tools/msw/tests/league/review2_league_match_integrity.py` | 기존 10/10 → canonical guard 적용 뒤 fixture 부족 2개 오류 → fixture 보완 후 10/10, 1.657초, exit 0(`b0ed9d`). 기존 assertion은 유지했다. |
| `node tools/msw/architecture_contract_regression.cjs` | 두 production 메서드 수정 후 `ok=true`, scripts 542 / payloadOwners 13 / registeredScreens 30 / supportContracts 70, failures 없음, exit 0(`c39e37`). |

새 League 회귀는 12개 메서드이고 기존 관련 회귀는 10개다. 미니게임 새 18개와 합치면 두 묶음의 새 회귀는 30개이며, 전체 프로젝트 테스트 통과를 뜻하지 않는다. 위 네 실행은 이번 재개에서 Core 기록의 T2KR/T2LK/T2LF/T2LN으로 원래 terminal 출력까지 회수했다. 현재 source diff는 당시 검증된 두 메서드와 동일하다.

기존 `review2_league_match_integrity.py`의 수동 fixture 2곳은 실제 ResumeAll처럼 `run.settlement`에 동일 COMPLETE table을 붙이지 않고 별도 settlementResult만 CommitRunClaim에 넘겼으며, runState 대역에 BuildClientRun port도 없었다. 동일 table과 최소 projection port를 fixture에 보완하여 실제 preceding 단계 계약을 맞췄다. guard를 약화하거나 assertion을 삭제하지 않았다. 새 actual projection·점수 회귀는 별도로 유지한다. 새 manual 회귀의 첫 0개 테스트/setUpClass 실패는 CSV 컬럼을 ruleId로 잘못 읽은 fixture 오류였고 실제 ruleKey로 수정했다. 이 둘은 production 결함으로 계산하지 않는다.

#### 변경 파일·문서와 검증의 한계

- League production 변경은 `RootDesk/MyDesk/League/Application/LeagueApplicationLogic.mlua` 한 파일의 `SettleMatch`·`GetEntryOptions`뿐이다(현재 757행). 새 회귀는 `manual_claim_recovery_regression.py`·`league_entry_recovery_regression.py`, 기존 fixture 보완은 `review2_league_match_integrity.py`다.
- 현재 설명을 맞춘 문서는 Architecture_Guide, StateMachine_Matrix, 부록 03_API_List·11_Social_Endgame_Details·16_UI_Implementation_Spec·18_Technical_Design_Document의 6개다. 이번 재개에서 최종 diff와 실제 경계를 대조했고, TDD의 RequestClaimResult 한 행은 CLAIMED duplicate 수용과 canonical 점수 입력을 명시하도록 추가 보완했다. 이전 bootstrap·미니게임 hunk는 보존했다.
- 변경 식별자 검색에서 GDD 본문, 부록 01·02·07·17, DATA_EDIT_HERE의 League catalog/계수 정책, ASSET_EDIT_HERE는 추가 변경이 필요하지 않았다. 스키마·점수 계수·RUID·balance는 바꾸지 않았다. Archive/.ai-bridge·과거 검토 보고서도 그대로다.
- native JSON/storage, deterministic 단일 reward 단계·지급 크기, catalog 접근, character meta·outbox delivery, manual graph projection, season round math/다음 시즌 생성, auth/FIFO admission·UI entity 등은 각 suite의 명시적 대역이다. account operation과 UoW·실제 선택된 authored 메서드를 실행했지만 실제 네이티브 서비스 장애·전체 게임 UI·접속 종료를 재현한 것은 아니다.
- 런타임 확인 필요: Maker refresh/typecheck/build/play/logs, 실제 claim·League 입장·ACK·프로세스 종료/재접속, native DataStorage timeout·late commit, 불확실 ACK 뒤 published kick과 continuation 순서. entry suite의 boolean save 실패는 실제 불확실 ACK 검증으로 표시하지 않는다.

#### 다음 독립 조사

성공한 `ClaimManual`의 `SETTLEMENT_ACK → GameplayFactOutbox.Drain`에서 Quest/Achievement/Outbox 저장이 실패하거나 ACK가 불확실해 manager를 차단한 뒤, 같은 요청의 League 정산·snapshot·성공 응답이 어떤 상태를 전달하는지 확인한다. 이전 agent의 마지막 기록 T2M0–T2M2는 관련 source와 기존 fixture의 읽기/검색만 하고 중단됐으며 새 probe 결과는 없었다. 해당 미완료 조사를 현재 읽기 전용 작업자에게 회수했다. 이미 저장된 CLAIMED·COMPLETE cargo와 명시적 entry 복구가 이 경계도 수렴시키는지부터 검증하며, void Drain 뒤 성공 반환이라는 source 형태만으로 데이터 손실을 단정하지 않는다. 이후 차원 침략 수명·종료·탐험 상호작용과 현재 자동 탐험 병목을 이어간다.

League 문서·이 기록 추가 후 전체 `git diff --check`, branch/HEAD/status/stat 직접 확인은 모두 exit 0(`2da8cb`)이다. tracked 17개·untracked 8개, 총 25개 경로와 동일 HEAD를 확인했다. tracked diffstat은 87행 추가·28행 제거이며 untracked 기록·회귀 파일은 별도 status로 확인했다. 두 Python 파일의 LF→CRLF 안내는 오류가 아니며 줄바꿈 정규화는 하지 않았다.

### Claim 저장 성공 뒤 objective Drain 실패 경계 — 2026-09-12

**판정: 추가 production 수정 근거 없음.** 발생 상황과 후속 성공 응답은 확인했지만, 아래 모델에서 잘못된 지급·objective 중복·League 점수 손실을 재현하지 못했다. 이미 저장된 claim을 실패로 바꾸거나 readiness가 내려간 뒤 응답을 일괄 생략하는 변경의 이득도 입증되지 않았다.

- `ClaimManual`의 source fact는 ActiveRun/보상과 같은 UoW에 저장된다. `GameplayFactOutboxLogic.Drain`은 Quest·Achievement 진행과 Outbox pending 제거·receipt 추가를 별도 한 UoW로 저장한다. 실패하면 이 세 participant를 원래 bytes로 rollback한다.
- timeout/불완전 ACK는 `ATOMIC_COMMIT_UNCERTAIN`, native 예외는 `SAVE_EXCEPTION`으로 manager의 load/readiness를 내린다. 후속 `ValidateCaller`는 `LOAD_NOT_READY`, 직접 새 `RunAccountOperation`은 `PROFILE_NOT_LOADED`이며 autosave는 추가 저장하지 않는다. 저장 전 codec 실패는 readiness를 유지한다.
- 같은 `RequestClaimResult`의 이미 저장된 claim은 성공으로 남고 League 메모리 반영·snapshot 생성이 이어진다. source의 실제 전체 snapshot DTO에는 Quest·Achievement·Outbox가 포함되지 않는다. 이 사실과 이미 저장된 claim 값만 확인했으며 전체 snapshot 내용을 통합 검증했다고 해석하지 않는다.

읽기 전용 작업자가 기존 manual claim fixture를 확장한 197행 `python -B -` probe를 실행했다. Core `T3BW`, chunk `be2b6e`, 2.3731초, exit 0이며 root가 정확한 명령과 끝까지의 terminal 출력을 회수했다. 영구 테스트나 source를 새로 쓰지 않았다.

| Drain 실패 대역 | claim 포함 최초 native 시도 수 | Drain 후 readiness | 독립 hydrate 뒤 추가 Drain 저장 | 최종 objective count |
|---|---:|---|---:|---:|
| native 호출 전 codec 실패 | 1 | true | 1 | 1 |
| timeout, 이전 objective 저장본 | 2 | false | 1 | 1 |
| 저장 완료 후 ACK 유실 | 2 | false | 0 | 1 |
| 성공 code지만 ACK key 누락, 이전 저장본 | 2 | false | 1 | 1 |
| native 예외, 이전 저장본 | 2 | false | 1 | 1 |

5개 모두 최초 보상 지급 1회(gold 20→25), 저장된 CLAIMED 유지, objective exact rollback, 반복 Drain·중복 claim의 추가 지급/저장 없음, request/account/write 소유권 해제를 확인했다. 독립 hydrate 후 old League pendingMatch를 entry에서 복구하여 동일 settlement ID, resource 7,200·token 600, round 2로 수렴했고 별도 즉시 League 저장은 없었다. 불확실한 4개 변형에서는 차단 상태의 추가 Drain/account operation/autosave가 native write를 늘리지 않았다.

actual 실행 범위는 claim bridge·auth/gate·account operation·claim/commit·Stage/Drain·ApplyFactRecord·objective 3개 Component·UoW·manager/coordinator·League 정산/entry와 기존 공개 run·점수 계산이다. native JSON/DataStorage, caller identity/FIFO admission, 지급 크기·replay archive·character meta, 일부 catalog·season round math·objective cycle/milestone는 대역이다. objective catalog는 빈 목록이며 DUNGEON_CLEAR fact 증가를 검사했다. snapshot은 실제 delegation/cache/signature 뒤의 BuildJson을 gold/activeRun 대역으로 제한했다. 재hydrate 뒤 readiness는 시험에서 true로 설정했으므로 실제 bootstrap/login 전체 검증이 아니다. 저장 완료+ACK 유실 모델도 실제 late commit이나 published KickUser 뒤 entity 제거 순서를 증명하지 않는다. Maker·실제 서비스 장애·재접속 확인은 계속 보류한다. implementation 변경이 없어 기획문서 추가 영향은 없으며 이 기록만 갱신한다.

### 차원 침략 수명·전투 정지·종료 경계 1차 확인 — 2026-09-12

현재 `DimensionalInvasionDomainLogic`, 이동/충돌·node battle 해소, dungeon tick/gauge, closure timeout·강제 퇴장·정산 손실 경로와 문서를 대조했다. 상주 timer/callback을 추가로 소유하는 구조가 아니라 run의 elapsedTicks와 encounter 상태가 진행을 소유한다. 기존 `dimensional_invasion_review_regression.py`는 보상·교환 관련 8개 메서드이며, 이번에 필요한 수명 경계를 추가로 검사하기 위해 root가 별도 stdin probe를 실행했다.

`python -B -`, Core `T3CN`, chunk `6f715f`, 2.0640초, exit 0: 아래 5개 시나리오 그룹이 모두 통과했다.

1. 침식은 진행 중 FARMING activity와 deferred choice를 해제하면서 이미 시작된 MONSTER battle·그 claim token과 frozen graph를 보존한다. 같은 노드 중복 침식은 revision을 다시 늘리지 않는다.
2. 실제 `PrepareActionGauge → AdvanceDungeonTick → Advance → ApplyMoveAndResolveCollision → SupportHandleDimensionalBossNode`에서 첫 침략 전투가 열린 tick 1에 즉시 중단한다. 같은 gauge 준비를 반복해도 추가 tick이나 pending battle 교체가 없다.
3. 실제 node/boss 승리 해소는 차원 결정 1개만 기록하고 pending battle을 해제한다. 같은 해소 재호출은 중복 지급하지 않는다. 보스 사망 후에도 침식은 계속되며 한 번의 interval에서 새 노드가 다시 연쇄 확산하지 않는다.
4. 이동해 온 침략자는 이미 진행 중인 일반 battle이나 rival encounter를 덮어쓰지 않는다.
5. closure를 먼저 처리하여 침식 지점의 강제 패주만 보존율 0으로 표시하고 일반 지점의 기존 보존율은 유지한다. TIMEOUT 뒤에는 침식을 더 진행하지 않는다.

probe는 위 authored 도메인 메서드를 실행했으며 native JSON, catalog 접근, graph lookup, battle key, boss session clock/HP/replay, 보상 wallet 쓰기·보스 기여도 포기·schema 보완 일부는 명시적 port다. 실제 전투 시뮬레이터·전체 command→save 또는 Maker 화면·재접속 검증이 아니다. 이 범위에서 추가 production 수정 근거는 없었다.

경험치 계약도 별도로 읽었다. 부록05·12는 최종 회수 자원/아이템 경험치와 보스 처치 경험치를 별도 항으로 정의하고, 침략 손실은 지갑·장비·아이템 보존율 0%로 명시한다. 부록10의 침략자 보스 경험치는 기존 티어 규칙을 유지한다. 따라서 invasionCargoLost만으로 보스 경험치나 별도 COMPLETE 정산당 원정대 XP를 모두 0으로 바꾸는 변경은 근거 부족으로 하지 않는다.

다음 구체적 후보는 **보스 처치 후 ABANDON_RUN 탐험 포기 → 신규 cargo의 캐릭터 경험치**다. 부록10의 포기 계약은 경험치 0%를 명시하지만 ComputeCargoExperience의 별도 보스 경험치 항에는 포기 검사 없이 처치·기여도를 읽는 경로가 있다. 실제 포기 전이가 기여도/처치 소유권을 소거하는지부터 authored-method probe로 확인 중이며 아직 결함 확정이나 source 변경을 하지 않았다. 일반 침략 실패·정상 탈출·원정대 XP로 범위를 확대하지 않는다.

### 탐험 포기 후 보스 캐릭터 경험치 잔존 수정 — 2026-09-12

- 위 후보 기록 이후 실제 재현·최소 source 수정·회귀 검증·문서 4개 반영까지 완료했다. 다음 문맥에서 이를 회수하고 현재 source·새 회귀 전문과 문서 diff를 확인했다. 재개 Git은 `feature/ui2`, HEAD `2c3c667075d8e500de66adf7736f255ee0de9846`, tracked 21개·untracked 9개, 총 30개 경로였다(`1b1e21`, exit 0). 이전 변경과 미추적 파일은 모두 보존한다.
- 새 문맥의 지정 원문은 AGENTS → general → UI → platform → workspace → entity → authoring 순서로 읽고 scripting·verify-checklist·datastorage·Any·platform-maple을 로딩했다. scripting 출력의 347–499행 누락은 별도 read로 보완했으며 CoreVersion은 `26.7.0.0`이다. 원래 연속 검토 시작 시각과 종료 조건을 재설정하지 않는다.

#### 확정 결함과 수정의 네 조건

1. 발생 상황: 보스를 처치한 소대가 `ABANDON_RUN`으로 탐험을 포기하면 자원은 0이지만 일반·히든·자기 소대가 처치한 차원 보스의 캐릭터 경험치는 남았다. 부록10의 탈출 표와 탐험 포기 안내는 획득 자원 0%·경험치 0%를 명시한다.
2. 근거: 실제 `ManualExplorationCommandDomainLogic.ApplyCommand → ExecuteApplyCommandAction → BossContributionDomainLogic.ForfeitBossContributionOnExit → DimensionalInvasionDomainLogic.ApplyFailureLoss → SettlementLogic.BuildRewardCargo/BuildRecoveredWallet → ComputeCargoExperience`를 실행했다. 포기 전이는 `FINISHED_ESCAPE`, `exitCause=ABANDON_RUN`, `retainedRewardBp=0`을 기록하지만 이미 죽은 보스의 기여도와 차원 보스 처치 소유권은 보존한다. 기존 XP 산식에는 별도 보스 항의 포기 제외가 없었다. 현재 하급 CSV 기준 수정 전 일반 180·히든 420·차원 1,200(미침식/침식 각 1개)이 남는 assertion 오류 4개를 확인했다.
3. 개선: 신규 cargo를 만들 때 탐험 포기의 캐릭터 탐험 경험치를 보스 처치분까지 0으로 확정하여 기존 포기 계약과 실제 계산을 일치시킨다. 전투 기여도·처치 소유권 자체를 지우지 않는다.
4. 변경·검증 범위: `SettlementLogic.ComputeCargoExperience` 시작에 `party ~= nil and party.exitCause == "ABANDON_RUN"`이면 0을 반환하는 guard 한 줄과 설명 주석만 반영했다(diff 2행 추가·1행 제거). 새 actual-method 회귀의 포기 5사례·다른 종료 3사례·기존 cargo 보존 1사례로 검증했다. UI·계수·CSV·스키마·SettlementRuleVersion과 공통 기여도 포기 규칙은 변경하지 않았다.

#### 로컬 검증과 범위

| 검사 | 결과와 근거 |
|---|---|
| `python -B tools/msw/tests/exploration/abandon_run_experience_regression.py` 수정 전 | 5개 메서드·9개 사례 중 의도한 XP assertion 오류 4개, 8.273초, exit 1(`e86eae`, Core T3DX). 나머지 대조 사례는 통과했으며 setup 오류가 아니다. |
| 동일 새 회귀 수정 후 | 5/5 메서드·9개 사례 모두 통과, 8.274초, exit 0(`08d40b`, Core T3E5). baseline 뒤 테스트 변경 없이 production guard만 적용했다. |
| 새 회귀 파일 형식·최소 source diff | 225행·12,979bytes, AST/후행 공백/EOF 정상, scoped source diffcheck exit 0(T3E5). root가 최종 303행 source와 225행 회귀를 읽고 당시 검증된 diff와 대조했다. |
| `python -B tools/msw/tests/exploration/dimensional_invasion_review_regression.py` | 기존 8/8, 11.728초, exit 0. T3E6의 session 72981은 T3E7의 background terminal 출력으로 종료됐으며 재poll하지 않았다. |
| `node tools/msw/architecture_contract_regression.cjs` | guard 적용 뒤 `ok=true`, scripts 542 / payloadOwners 13 / registeredScreens 30 / supportContracts 70, failures 없음, exit 0(`ccf92d`, Core T3E7). |

이번 재개에서는 Core T3DX/T3E5/T3E6/T3E7의 원래 출력과 terminal 결과를 직접 회수했다. 문맥 변경이나 문서 추가만을 이유로 이미 통과한 코드를 재시험하지 않았다. 전체 프로젝트 suite·출시 게이트·Maker 빌드 통과를 의미하지 않는다.

- 정상 중앙 게이트는 광석 경험치 70+일반 보스 180=250, 비상 탈출은 광석 35+일반 보스 180=215를 유지했다. 침식 지점 ROUTED 소대의 자기 차원 보스 1,200도 유지하여 모든 보존율 0 또는 `invasionCargoLost`에 포기 XP 규칙을 확대하지 않았음을 확인했다.
- 실제 `EnsureSettlement`는 기존 settlement/cargo 객체·JSON·COMPLETE 상태·적용 단계 기록을 그대로 반환했다. 이는 같은 객체에 기존 envelope를 구성한 로컬 불변성 시험이며 실제 저장본 재접속 시험이 아니다. 이미 생성된 cargo는 소급 재계산하지 않는다.
- 별도 `ExpeditionProgressionDomainLogic.ApplySettlement`의 COMPLETE 정산당 계정 원정대 XP는 이번 캐릭터 XP guard와 독립이다. 기존 지급 정책을 변경하거나 포기 전체에 새 계정 XP 정책을 만들지 않았다. legacy `injuryCause`만 있는 입력까지 범위를 넓히지 않았다.
- 실제 command 검증·copy/commit·trace, 공통 기여도 포기, 침략 손실, wallet/마나 교환 receipt, XP 산식·기여도 band와 EnsureSettlement를 실행했다. 보스 처치 상태는 fixture이며 전투 자체를 재생하지 않았다. native JSON, catalog 접근, graph/schema·environment update, 소대 식별, 무관한 progression item 추첨과 personality bonus는 명시적 port다.

#### 문서 반영과 다음 조사

- 부록05 `Formulas`와 부록09 `Character_Growth_Details`의 경험치 공식에 탐험 포기 예외를 명시했다. 부록12 `Progression_Economy_Master_Data`에는 포기 시 모든 보스 처치분을 포함한 캐릭터 XP 0을 명시하고, 기존 일반·강화·히든 보스 기여도 band와 차원 보스 실제 처치 소대의 100% 적용을 구분했다. 후자는 기존 구현 설명의 명확화이며 이번에 추가한 보상이나 밸런스 변경이 아니다. `Architecture_Guide`에는 신규 cargo 경계·전투 사실 보존·기존 cargo 불변성·계정 XP 독립성을 기록했다.
- 앞선 식별자 검색·문서 대조에서 GDD 본문, 부록10·16의 이미 올바른 포기 안내, StateMachine_Matrix, DATA_EDIT_HERE·ASSET_EDIT_HERE는 추가 변경이 필요하지 않았다. Archive/.ai-bridge와 과거 기록은 보존했다. 구조 파일·Environment·자동 생성 메타데이터 변경은 없다.
- 런타임 확인 필요: Maker refresh/typecheck/build/play/logs, 실제 보스 전투·포기 UI 입력·전체 캐릭터 지급·native 저장·재접속. 로컬 대역 통과를 실제 게임 또는 서비스 장애 검증으로 표시하지 않는다.
- 다음 독립 영역은 자동 탐험 경로 탐색·후보 평가의 반복 비용과 cache 수명이다. 이전 agent 기록은 caller 조사까지였고 완료 probe가 없어 현재 읽기 전용 작업자가 이어받았다. `ChooseNextNode`와 `TickStrategyPlan → FinishBtTick`의 cache 정리 차이만으로 결함을 확정하지 않고, 이후 encounter가 현재 소대·위치와 다른 route cache를 소비하는지 actual caller/probe로 확인한다.

탐험 포기 문서·source·회귀의 독립 최종 QA는 추가 수정이 필요한 문제 없이 끝났다(`4a61f4`, 읽기 전용; 재시험 없음). 기록 반영 후 전체 `git diff --check`, branch/HEAD/status/stat은 모두 exit 0(`0a4145`의 명령 1–5)이며 21 tracked·9 untracked, 98행 추가·30행 제거다. 같은 묶음의 기록 검사만 한국어 제목을 PowerShell stdin에 직접 넣은 비교에서 실패했고, 파일을 변경하지 않고 동일 제목을 Unicode escape로 전달한 검사는 350행·62,399bytes, 후행 공백·EOF·절 중복 없음으로 통과했다(`fc0c72`, exit 0). 파일 내용이나 게임 코드 실패가 아니며 전체 묶음을 모두 성공했다고 표시하지 않는다. commit/amend/push·staging·branch 전환·줄바꿈 정규화는 수행하지 않았다.

### 자동 탐험 판단 캐시 수명 수정 — 2026-09-12

- 재개 기준은 같은 `feature/ui2` / HEAD `2c3c667075d8e500de66adf7736f255ee0de9846`다. 직접 Git 확인은 tracked 21개·untracked 10개, 총 31개 경로와 tracked 98행 추가·30행 제거였다(`6f86f1`, exit 0). 이전 source·문서·회귀를 보존했다. 지정 Foundation 원문과 scripting·verify·datastorage·Any·platform-maple을 로드했고 CoreVersion `26.7.0.0`을 확인했다. 원래 시작 시각·종료 조건은 그대로다.
- 이전 작업자는 현재 협업 목록에 없었다. 기존 새 회귀는 실제 196행·3 methods였고 production은 미수정이었다. Core T49D의 기존 baseline과 T48H의 지진 probe를 회수한 뒤, 미완성 네 번째 회귀만 새 작업자에게 이어 맡겼다.

#### 확정 결함과 수정의 네 조건

1. 발생 상황: `TickStrategyPlan → FinishBtTick`이 이전 소대·출발점의 `cachedOwnRoutes`와 당시 열린 통로의 `cachedEdgeIndex`를 남겼다. 이동 후 다음 조우, 도착 시 상대 소대 조우 선택과 지진 뒤 목표 경로 재조회가 오래된 값을 읽었다.
2. 근거: 현재 CSV의 `GRAPH_39_LOWER`에서 N17(보스까지 3 edge) → N34(2 edge) 이동 뒤에도 3으로 판정했다. actual-method probe T48B/`a6e9d8`에서는 TREASURE 행동이 ATTACK이었고 기존 ClearDecisionCaches만 개입하면 COOPERATE로 바뀌었다. 최종 회귀는 실제 `PrepareSquadEncounter`의 상대 선택도 같은 오류로 확인했다. T48H/`618548`의 5-node 지진 대조에서는 통로 닫힘 뒤 첫걸음 B 대신 C, 복원 뒤 C 대신 B가 맞지만 잔류 index는 이전 값을 반환했다.
3. 개선: 다음 경로·조우 조회가 현재 소대 위치·상태·통로를 반영한다. 한 번의 판단 안에서 경로 테이블을 공유하는 기존 최적화와 전략 목표 `currentObjectiveNodeId`는 유지한다. AI 점수·보스 근접 기준·밸런스·데이터는 바꾸지 않는다.
4. 변경·검증 범위: `AutoExplorationDecisionLogic.FinishBtTick`의 `run.legalPathParty = nil` 뒤에 기존 `self:ClearDecisionCaches(run)` 호출과 이유 주석 2행만 추가했다. 새 회귀는 이동 소대·상대 조우, WAIT 종료와 판단 중 공유, 지진 통로 닫힘·복원을 검증한다. cache owner/generation 계층·새 native API·production coroutine을 추가하지 않았다.

#### 로컬 검증 결과

| 검사 | 결과·근거 |
|---|---|
| 기존 3 methods baseline 회수 | T49D / `02f542`: 의도한 assertion 오류 3개, tests 5.317초, exit 1. |
| 최종 4 methods / 5 cases baseline | T51O / `f8667d`: 기존 3개와 통로 닫힘·복원 2개의 의도한 assertion 오류, tests 8.604초, exit 1. root가 정확한 terminal 결과를 회수했다. |
| 동일 파일 수정 후 | T528 / `39108c`: 4/4 methods·5 cases 모두 통과, tests 8.725초, exit 0. 최종 baseline 이후 테스트를 변경하지 않았으며 root가 terminal 결과를 회수했다. |
| 아키텍처 계약 | root 실행 `036149`: scripts 542 / payloadOwners 13 / registeredScreens 30 / supportContracts 70, failures 없음, exit 0. |
| 새 회귀 파일 형식 | 작업자 T523 / `e1cb93`: 268행·18,997 bytes·4 methods, AST/후행 공백/EOF 정상, exit 0. 최종 SHA-256 `c70cc7bc11451e2352ec129e513385b6713378843f94d3b90b73a394f089a67f`(T52B / `ba6c01`). |

- 이동 뒤 실제 조우는 보스 거리 2, `ATTACK=0 / COOPERATE=20 / RETREAT=15`, 행동 COOPERATE이며 상대의 `rivalChoice`도 COOPERATE다. WAIT 판단 안에서는 `ownRouteTables=1`, `perCandidateFullSearch=0`을 유지하고, 종료 뒤 5개 임시 캐시를 비운다. 지진 두 사례는 전략 목표 E를 유지하면서 첫걸음 C/B를 현재 통로에서 구한다.
- 중간 T51K / `b15221`의 dynamic 사전 대조 2개 오류는 fixture 문제였다. 발견 정보가 없는 최소 NPC의 `legalPathParty`를 사전 경로 대조 전에 설정해 경로를 막았다. T51M에서 실제 Finish 직전으로 옮겼고 최종 baseline은 두 경우 모두 예상한 stale-index assertion에서 실패했다. 이 중간 오류를 production 결함으로 세지 않는다.
- 39-node 회귀는 총 4소대 구조 중 P/R 두 소대만 ACTIVE다. 전체 4소대 성능 실측이 아니다. 지진 회귀는 synthetic 5-node·nil pending fixture다. 선택된 authored tick/finish·weighted pathfinding·simulation step·move/relocation·encounter preparation/score와 지진/목표 재사용을 실행한다. scheduler admission, 전략 leaf 한 개, native catalog/JSON, command 바깥 검증·gauge debit, sensing/appearance/trace projection, encounter 적용은 명시적 port다. 전체 BT leaf 선택·전투·저장·재접속·native CPU 성능 검증은 아니다.

#### 문서와 다음 조사

- 부록06 `Auto_Exploration_AI` 경로 비용 절에 현재 소대 위치·통로 기준과 이전 판단 route의 다음 조우 재사용 금지를 명시했다. 부록18 `Technical_Design_Document` §13.2에는 한 판단 동안 공유, Finish에서 폐기, 전략 목표 유지와 다음 이동 재계산을 기록했다. 기존 TDD의 bootstrap·League hunk는 보존했다.
- 수정 식별자와 관련 경로·캐시 설명을 GDD 본문/appendices·Architecture·StateMachine·DATA_EDIT_HERE/ASSET_EDIT_HERE에서 대조했다. 위 두 문서 외 추가 영향 없음. state/RPC/UI·데이터 값·스키마·priority queue 선택·구조 파일은 변경하지 않았고 Archive/.ai-bridge도 그대로다.
- 런타임 확인 필요: Maker refresh/typecheck/build/play/logs, 실제 전체 전략·게임 진행·전투·native 성능·저장/재접속. 사용자가 제외한 Maker/MSW MCP·proxy/wrapper를 탐색하거나 실행하지 않았다.
- 별도 다음 후보는 `SupportTryReuseNpcStrategyObjective`의 pending presence 검사다. 초기화와 schema가 남기는 `{kind="NONE"}`도 차단하여 정상 목표 재사용을 막는지 조사 중이다. 작업자 T52A / `685128`의 39-node·active NPC 1개·3명령 대조는 같은 경로에서 전략 tick 3회/ownRouteTables 3회와 idle NONE만 무시한 대조의 1회/1회를 확인했다. source 수정은 아직 하지 않았으며, 이 재사용을 활성화할 때 미발견 경유지와 생존 조건을 보존하는지 추가 검증한다.

자동 탐험 캐시 수정의 독립 읽기 전용 QA는 추가 수정이 필요한 문제 없이 끝났다(작업자 보고; source/docs diff `34498f`, cache 소비 검색 `de0142`·`61b969`, 테스트 재실행 없음). 명령·진단 확정 뒤 run의 임시 cache 참조만 폐기하고 전략 목표는 유지한다. AttachDecisionContext의 이동 전 진단 시점 보존은 source 대조 결과이며 새 회귀의 trace port를 실제 trace 실행 검증으로 표시하지 않는다.

직전 root 최종 검사 T53S / `b34190`은 전체 6개 명령이 모두 exit 0이었다. branch/HEAD는 동일하고 tracked 23개·untracked 10개, 총 33개 경로 및 tracked 104행 추가·30행 제거다. 새 자동 탐험 회귀 268행·18,997bytes·4 methods의 AST/후행 공백/EOF와 위 SHA-256 일치를 확인했고, 당시 이 기록은 385행·69,567bytes였다. 이번 재개에서도 정확한 원래 명령과 terminal 출력을 회수했으며 Git 6명령(`663dc9`)에서 같은 상태와 diffcheck 성공, 루트 AGENTS만 존재함을 재확인했다. 성공한 auto/architecture suite는 문맥 변경만으로 재실행하지 않았다.

### NPC 목표 재사용 안전 조건 후속 조사 — 2026-09-12

- 지정 원문 Foundation과 scripting·verify·datastorage·Any·platform-maple을 복원했다. CoreVersion은 `26.7.0.0`이며 원래 시작 시각·종료 조건은 유지한다. 이전 작업자는 현재 협업 목록에 없고 기록상 후속 조사는 읽기·검색 뒤 중단되어, 미완료 생존 판단 및 명령 정규화 조사를 서로 다른 읽기 전용 작업자에게 이어 맡겼다.
- root가 T52A / `685128`의 정확한 script와 terminal 결과를 회수했다. actual 초기 생성·schema는 pendingEncounter/pendingActivity에 NONE을 유지하고 실제 command copy/commit 뒤에도 유지됐다. 현재 39-node·active NPC 1개·3명령의 경로 N34→N42→N21은 동일하되 current는 Tick/ownRouteTables 3/3, idle NONE만 일시 무시한 대조는 1/1이었다. 선택 전략 leaf 한 개와 native·주변 도메인 port를 사용한 논리 호출수이며 실제 CPU 개선율이 아니다.
- T539 / `6fe18d`의 정확한 script와 terminal도 회수했다(2.4055초, exit 0). synthetic 6-node에서 첫 이동 후 N34의 목표 N21에 대해 current full Tick은 알려진 경로 N02를 선택하지만 idle NONE만 허용한 재사용은 미방문 N01을 경유했다. 같은 실제 DijkstraFirstStepForRun에 legalPathParty를 지정하면 N02, 지정하지 않으면 N01이었다. 정상 NONE 상태에서 이미 발생한 게임 오류로 확대하지 않으며, 재사용 활성화만으로 잠재 오류가 드러나는 근거다.
- 판정: NONE presence 검사만 바꾸는 production 수정은 하지 않는다. fog 관찰자와 실제 forced-survival 판단을 보존하는 최소 범위를 확인한다. 별도로 현재 NPC command normalization이 도달 가능한 탈출 등 BT 명령을 MOVE/WAIT로 바꾸는지는 아직 미확정이며 actual caller→판단→명령 적용 재현을 진행한다. 이 절 시점 NPC source·영구 회귀 변경 없음.

### NPC 명령 정규화 종결 — 2026-09-13

위 후속 조사에서 미확정이던 명령 정규화는 **NPC-CMD-NORMALIZATION-20260913 / DONE**으로 종결했다. 수정 후 로컬 NPC 회귀 5개와 Maker 서버 사례 13개가 통과했고 빌드 Error 0을 확인했다. [완료 보고서](Reviews/2026-09-13/NPC_Command_Normalization_Review_20260913.md)와 [제어 기록](Continuous_Review_Control.md)에 검증 범위·원문 지문·재검토 조건을 남겼다. 새 실패나 관련 계약 변경 없이 이 조사를 재개하지 않는다. 목표 캐시 활성화는 별도 보류 최적화로 구분했다.

### 우편 명령 사본 정규화 — MAIL-WORKING-COPY-NORMALIZATION-20260913 (2026-09-13 KST)

- 재개 Git은 `feature/ui2` / `2e885139870ca20ec8d9404ab6ffeb6e1a1aae58`, tracked/untracked 변경 0이었다. 기존 DONE 항목은 새 실패 근거 없이 반복하지 않았다. 누락 Contract는 현재 사용자 원문을 녹화 `2026-09-12-ff7f1ce9`에서 추출해 보존했다.
- 발생 조건: GeneralMail 저장본에 구 MSW epoch 밀리초, 배열형 mails 또는 생략된 delivered/claimed 원장이 남아 있다. 기존 Hydrate는 원문을 유지하고 ValidatePayload는 GetData 캐시만 정규화하므로 정상 로드 검사 뒤에도 raw 명령 사본이 남을 수 있다.
- 근거: `PlayerGeneralMailComponent.GetData/CreateWorkingCopy`, `GeneralMailLogic.DeliverTemplate/Read/Claim/ClaimAll`, `UtcSchedulePolicyLogic.NormalizePersistedUtcMs`를 대조했다. AccountMigrationLogic의 6개 이관 도메인에 우편이 없고 Registry의 Hydrate→Validate→Collect도 캐시 정규화 값을 원문에 게시하지 않음을 확인했다. 독립 읽기 검증 `/root/mail_contract_check`도 같은 경계를 확인했다.
- 수정 전 실제 authored-method 실행에서 만료 우편 Read/Claim 허용, 일괄 수령의 만료 경계 포함, 만료 legacy 우편 100개로 신규 배송 차단, 배열 인덱스를 영수증 키로 기록, 명령 사본의 배열 유지, 누락 claimed nil 접근을 확인했다. 초 단위 변환 가설은 정책 원문 확인 뒤 기각했다. 실제 정책은 offset `62135596800000`을 빼는 MSW epoch ms→Unix ms 변환이다.
- 최소 수정: 우편 Component의 기존 정규화 본문을 `NormalizeData(table resolved)`로 공유하고 GetData와 raw JSONDecode 기반 CreateWorkingCopy 양쪽에서 호출한다(소스 7행 추가·1행 교체). 조회와 명령의 해석을 맞추며 원문·읽기 캐시·독립 사본의 소유권과 기존 rollback은 유지한다. 만료 비교식·보상량·보존 기간·기획·엔진 API·데이터 값은 바꾸지 않았다.
- 검증: `python -B tools/msw/tests/economy/mail_working_copy_regression.py` baseline T38/`2f0882`는 7 methods 중 6에서 총 7 errors, 11.036s, exit 1. 수정 후 동일 테스트는 T3O의 background 37621 완료 결과에서 **7/7**, 11.080s, exit 0. 원문 rollback method는 baseline도 통과한 기존 보장 유지 검사다. native JSON 혼합 키의 실제 유실까지는 주장하지 않는다.
- 같은 T3O 묶음에서 architecture contract는 scripts 542 / payloadOwners 13 / registeredScreens 30 / supportContracts 70 / failures 0, diffcheck도 exit 0. 완료 결과가 독립 작업자의 read 결과에 먼저 전달돼 root poll은 unavailable이었고, root가 세션 T3O 및 continuation으로 terminal 전체를 회수했다. 재시험하지 않았다.
- 회귀는 실제 우편 application·aggregate, UTC, resource ledger 분류·gold writer/receipt, UoW를 실행한다. 만료/경계/미만료/철회/기수령, 한도, 사본 격리, 정상 25 gold 1회 지급, 저장본 재hydrate·중복 요청, 저장 거절의 원문 복구·재시도를 확인했다. JSON·Entity 조회·clock·feature flag·template/catalog 준비·원자 저장 응답은 명시적 로컬 port다.
- 문서: Architecture_Guide의 현행 저장 소유권 계약에 우편 정규화를 명시했다. GDD 본문·부록·StateMachine·관련 DATA_EDIT_HERE/ASSET_EDIT_HERE를 식별자로 검색·대조했고 추가 충돌 없음. 그 외 문서 영향 없음. 하위 에이전트의 diff/회귀 QA는 추가 결함 없이 완료했으며 파일 변경·테스트 독립 재실행은 없었다.
- 판정: **종결(코드·로컬 검증), 엔진 검증 대기**. Maker refresh/typecheck/build/play/logs, native DataStorage/JSON, 실제 네트워크·재접속, 장비/stackable 지급은 확인하지 않았다. 사용자의 환경 예외에 따라 Maker 대체 조작을 탐색하지 않았다.
- 전후 실행·관련 SHA-256·입력/환경·port·제외 범위: [검증 증거](../../../Docs/Operations/ReviewEvidence/2026-09-13/mail_working_copy_review_20260913.json). 재현은 [회귀](../../../tools/msw/tests/economy/mail_working_copy_regression.py). 동일 소스/의존성/입력/환경이면 재사용하고 새 반례·관련 변경이 있을 때만 다시 연다.
- 다음 행동은 PersonalMailDeliveryLogic.Ingest의 로컬 우편 저장 성공 뒤 전역 ACK CAS 실패·재진입 경계 확인이다. 해당 경계는 이번 회귀에 포함되지 않는다. 연속 정체 0.

### 개인 우편 ACK 복구 — MAIL-PERSONAL-ACK-20260913 (2026-09-13 KST)

- 재개: `feature/ui2` / `2e885139870ca20ec8d9404ab6ffeb6e1a1aae58`, 기존 미커밋 7개 파일을 인수·보존했다. 지침 12개 해시는 Control과 동일했으며 Foundation은 사용자 재개 예외로 복원, scripting/datastorage/verify/packages/any 원문을 필요한 범위로 로드했다. Contract §8·§9는 이번 실제 사용자 원문과 달라 해당 부분만 최신화했다.
- 정상 경계 확인: `Ingest`는 로컬 우편·배송 영수증 저장을 완료한 뒤 전역 CAS를 수행한다. 기존 영수증이 capacity 검사보다 앞서므로 일반 ACK 실패·재진입, 우편함 포화, 동시 pending 추가 자체로 중복 생성·유실이 생긴다는 가설은 코드와 로컬 실행 범위에서 배제했다. 로컬 영수증은 전역 256개 receipts 압축과 별개이며 삭제 경로를 찾지 못했다(압축 실행은 미검증).
- 확정 조건: 로컬 저장 성공 → ACK 3회 실패 → 템플릿 비활성화/제거/카탈로그 조회 불가 → 재진입. 기존 `GeneralMailLogic.DeliverTemplate`의 템플릿 검사가 영수증보다 먼저 실패해 이미 전달된 우편도 pending에 남고 64개 큐 한도에 계속 포함된다. `MailCatalogLogic.BuildCandidate`는 disabled를 정상 데이터로 허용한다. 중복 지급·우편 유실로 판정한 문제가 아니라 ACK 복구와 큐 용량 점유 결함이다.
- 최소 수정: `GeneralMailLogic.DeliverTemplate`의 로컬 영수증 확인을 템플릿 조회 앞으로 이동했다. 기존 feature/component/ID gate 및 신규 배송의 template/capacity 검사는 유지하고, 사본이 없는 경우 false를 반환한다. 영수증 확인은 새 우편 생성·내용 덮어쓰기·추가 계정 저장 없이 true를 반환하므로 `Ingest`가 기존 ACK를 완료한다. 환영 우편과 캠페인 호출자는 반환값을 사용하지 않으며 캠페인 철회는 별도 경로다.
- 전후 실행: `python -B tools/msw/tests/economy/personal_mail_ack_regression.py` baseline `25361`/`be9280`는 8 methods 중 retired-template의 disabled/removed/catalog_unavailable 3 subcases에서 assertion error, 21.689s, exit 1. 나머지 7 methods는 통과했다. 수정 후 동일 파일은 `8940`/`77f5be`에서 **8/8**, 21.985s, exit 0. GeneralMail 실제 변경 때문에 기존 `mail_working_copy_regression.py`도 **7/7**, 11.386s로 재검증했다. 같은 묶음의 architecture contract failures 0, diffcheck exit 0.
- 새 회귀는 authored Ingest·DeliverTemplate·Component·UoW·SharedStorage를 실행한다. 실제 CAS 실패 주입과 exact raw 비교 저장 port, 성공 ACK 응답 유실, 동시 추가 결과, full mailbox, 저장 거절 rollback, 신규 비활성 템플릿 차단을 확인했다. JSON·Entity·clock·catalog·account atomic save·global storage·retry wait는 로컬 대체다. 동시 Queue 호출 자체, 실제 reconnect/login, 엔진 스케줄링·write lock·불확실한 local commit은 검증하지 않았다.
- 문서: `Architecture_Guide.md`에 영수증 우선 ACK 복구 계약을 추가했다. GDD 본문·부록·StateMachine·관련 DATA_EDIT_HERE/ASSET_EDIT_HERE 식별자 검색에서 추가 충돌은 없었다. 그 외 문서 영향 없음. 기존 정규화 코드·테스트·증거 JSON은 바꾸지 않았다.
- 독립 읽기 QA `/root/mail_ack_contract`는 합법적인 템플릿 퇴역, 영수증/호출자 계약 및 수정·회귀 포트의 비순환성을 확인했다. 파일 변경·테스트 재실행 없음. 원본 분석은 세션의 agent 결과이며 핵심과 검증 한계는 [검증 JSON](../../../Docs/Operations/ReviewEvidence/2026-09-13/personal_mail_ack_review_20260913.json)에 인수했다.
- 판정: **종결(코드·로컬 검증), 엔진 검증 대기**. Maker refresh/typecheck/build/play/logs·native 저장·실제 재접속은 미실행. 마지막 새 실행 결과 `77f5be`, 상태 지문 확인 `2026-09-12T18:58:10Z`. 관련 31개 파일 SHA-256과 전체 542 mlua 집합 지문은 위 JSON에 있다. 지문 차이는 관련 diff를 확인할 단서이며 무관한 변경만으로 완료 항목을 다시 열지 않는다.
- 다음 행동 하나: `GlobalMailCampaignLogic.Revoke → ReconcileCampaigns → SaveOnlineMail`에서 전역 철회 CAS 성공 후 온라인 계정 저장 실패·재요청/재접속 경계를 대조한다. 후보 ID `MAIL-CAMPAIGN-REVOKE-20260913`, 분석 전이며 결함으로 확정하지 않았다. 연속 정체 0.

### 전역 우편 철회 재접속 복구 — MAIL-CAMPAIGN-REVOKE-20260913 (2026-09-13 KST)

- 재개: `feature/ui2` / `2e885139870ca20ec8d9404ab6ffeb6e1a1aae58`, 기존 미커밋 10개를 보존했다. Control의 다음 행동에서 시작했고 지침 12개 SHA-256은 `a58ec9`에서 동일 확인했다. Contract는 현재 실제 원문과 같아 변경하지 않았다. Foundation은 재개 예외로 복원하고 scripting/datastorage/verify/packages/any 원문을 로드했다.
- 정상 경계: 전역 CAS 실패는 온라인 우편을 바꾸지 않는다. 온라인 저장 busy는 철회 상태를 dirty로 유지하고, 실제 transaction 실패는 `BlockUnsafeSaves`로 기존 세션을 닫는다. 전역 조회가 정상인 재접속은 미수령 우편을 철회하고 dirty로 남긴다. 기수령 보상·영수증은 유지한다. 이 경계 자체를 새 결함으로 취급하지 않았다.
- 확정 조건: 전역 철회 CAS 성공 → 온라인 계정 저장 noncommit → 구 우편 bytes 재hydrate → 전역 조회 실패/오래된 캐시/손상 스키마. `LoadCampaigns`가 실패를 빈 레지스트리로 바꾸거나 `LoadCampaignState`가 stale 표시를 버려 필수 훅이 성공했다. 실제 `RunLogin → SupportFinalizeBootstrapSuccess`가 RequestReady를 열었고 실제 Claim이 25 gold를 지급했다. 새 회귀 baseline `89059`/`d55dc5`에서 10개 중 4개가 동일 지급 반례로 실패(17.639s, exit 1), 나머지 6개는 통과했다.
- 최소 수정: `GlobalMailCampaignLogic`의 정상/빈 결과에 stale을 보존하고 `DeliverActiveCampaigns`에서 상태 조회 결과를 직접 확인한다. 실패·stale은 원인 로그 후 예외로 기존 GLOBAL_MAIL hook pcall/LOGIN_HOOK_FAILED에 연결한다. 정상 NotFound와 기능 off는 기존처럼 허용한다. Register/Revoke/운영 목록 조회 계약은 바꾸지 않았다. 전역 조회 장애 시 해당 로그인 시도는 종료되며 자동 재시도를 새로 만들지 않는다.
- 전후 검증: 동일 10개 테스트 파일 SHA-256 `7a8b7157d71304c57b14861b300b102e106fdd1287fe9d62474f1a55d279aeaf`로 수정 후 10/10 통과(17.766s). 묶음 `89765`/`abbd78`에서 기존 login_hook_failure 11/11(1.654s), architecture 542 scripts / failures 0, diffcheck exit 0도 확인했다. terminal은 후속 Core patch 응답의 Background command results에 전달됐다.
- 독립 QA `/root/campaign_revoke_contract`가 제안한 stale 빈 캐시와 정확한 실패 코드 assertion을 보강했다. 변경된 기존 4개 + 신규 1개만 `7274`/`bb0739`로 재검증하여 5/5(9.016s). 나머지 6개 test method/setup과 production은 동일해 결과를 재사용한다. 최종 **11개 고유 캠페인 사례 모두 통과**이며 새 전체 11개 일괄 실행으로 표현하지 않는다.
- 실행 범위: authored Revoke/Get/CAS, GeneralMail·gold ledger·UoW, save coordinator의 dirty/atomic failure, 실제 GLOBAL_MAIL 등록·registry·DB 최종화. JSON/Entity/clock/template/catalog hydration/codec 수집/native 저장·timer는 명시적 로컬 port다. account transaction은 실제 noncommit 입력만 모델링했고, 나머지 로그인 hook은 no-op으로 격리했다. 전체 bootstrap/RPC/실제 재접속·published kick·MSW 예외 전파·native 동시 실행은 미검증이다.
- 문서: Architecture_Guide와 TDD 부록18에 최신 캠페인 조회 실패 전달·로그인 종료·정상 재접속 dirty 복구 계약을 추가했다. GDD 본문/나머지 부록/StateMachine 및 Data Markdown 식별자 검색에서 추가 충돌 없음. 기획·보상 정책 변경 없음.
- 지문: `e42ef9` / `2026-09-12T19:32:41Z`, 관련 37개 파일 및 전체 542 mlua 지문은 [검증 JSON](../../../Docs/Operations/ReviewEvidence/2026-09-13/campaign_revoke_review_20260913.json). 이전 ACK 지문에서 달라진 관련 파일은 이번 수정한 GlobalMail/Architecture뿐이며, 완료된 ACK·우편 정규화 회귀를 불필요하게 반복하지 않았다.
- 판정: **종결(코드·로컬 검증), 엔진 검증 대기**. 연속 정체 0. 다음 행동 하나는 `ObjectiveProgressLogic.ApplyClaim/ClaimAll`의 `ApplyCycleReset` 및 보상 저장 실패·재시도 경계를 대조하는 것이다(후보 `OBJECTIVE-CLAIM-CYCLE-20260913`, 분석 전). 기존 완료된 fact Drain/정산 전달 경계는 새 반례 없이 재개하지 않는다.

### 도메인별 주기와 보상 수령 — OBJECTIVE-CLAIM-CYCLE-20260913 (2026-09-13 KST)

- 재개: `feature/ui2` / `2e885139870ca20ec8d9404ab6ffeb6e1a1aae58`, 기존 변경 14개 보존. `/dungeonexplorers` = `C:\DungeonExplorers` 확인. Control의 다음 행동에서 시작했고 지침 12개 SHA-256 동일(`b83332`), Contract는 현재 원문과 같아 보존했다.
- 정상 계약: Claim/ClaimAll은 보상·영수증·진행 상태를 UoW로 함께 저장한다. 저장 전 실패는 bytes·캐시 복구 후 재시도 가능하며, 실제 transaction 응답 불확실성은 SaveCoordinator가 readiness를 내려 차단한다. 후자는 읽기 전용 계약 확인이다. 일반 dirty 저장은 `PlayerSaveCoordinatorComponent.WriteDirtyAndWait`의 BatchSetAndWait 및 성공 key별 acknowledge라 주기 marker의 동일성을 보장하지 않는다. `UserDataStorage.d.mlua`의 Batch/Transact 반환 계약도 대조했다.
- 확정 입력·결과: QuestProgress의 주기는 현재, DAILY_REWARD_40은 CLAIMED, activity facts는 현재 게임일 50점이며 AchievementProgress.DAY만 이전인 유효 payload. 기존 ApplyCycleReset의 OR 조건이 현재 퀘스트까지 삭제하고 RefreshMilestones가 수령 가능 상태를 다시 만들어 500 gold를 재지급했다. Claim/ClaimAll × Unix/engine epoch에서 같은 반례를 얻었다. 불일치 상태를 직접 Hydrate했으며 native 부분 저장→재접속 전체를 재현했다고 주장하지 않는다.
- 수정: `ObjectiveProgressLogic.ApplyCycleReset`의 각 cycle에 resetQuests/resetAchievements를 계산하여 해당 도메인의 rows 삭제와 marker 갱신만 허용한다. 현재/미래 marker와 현재 수령 상태를 보존하며 정상 DAY/WEEK 경계·보상·카탈로그·스키마는 유지한다. 신규 API·저장 호출·게임 기획 변경 없음.
- 실행: 최초 harness 전체 method 로드의 ApplyConditionValue 변환 오류는 테스트 범위 문제로 처리하여 실제 사용하는 claim/projection method만 로드했다. baseline `52703`/`058d0f`에서 정상 3 methods 통과 및 재지급 4 subcases 실패(6.687s); 도메인 독립 method 추가 후 해당 method만 `84256`/`2c8e34`에서 4 subcases 실패(1.739s). 수정 후 최종 전체 `91925`/`30b6f2`: **5 methods / subtest 포함 12 scenarios 통과**, 8.258s. `44235`/`ae0874`: architecture 542 scripts / failures 0, diffcheck exit 0.
- 검증 범위: authored catalog CSV 로더·reset/projection/claim·ledger·payload·UoW 실행. 단건/모두 받기, 2 epoch, 반복 snapshot, 경계 직전/정각/새 날 보상, exact rollback·캐시 폐기·재시도·hydrate 후 중복 차단 확인. JSON/Entity/clock/catalog hydration/atomic save는 로컬 port. saveFails는 저장 전 거절이며 불확실 ACK는 실행하지 않았다. WEEK 및 주기형 업적은 합성 입력, 새 날 earned facts는 직접 공급했다. outbox 전달·native DataStorage·RPC·Maker refresh/typecheck/build/play/logs는 미검증.
- 문서: DB 명세 부록02에 도메인별 cycle marker 소유권을 추가하고 StateMachine_Matrix의 일일 초기화 조건을 구체화했다. GDD·Architecture·TDD·보상 부록·관련 DATA_EDIT_HERE/ASSET_EDIT_HERE의 식별자 검색에서 추가 충돌은 없었다. 그 외 문서 영향 없음.
- 독립 읽기 QA `/root/objective_claim_contract`: UoW rollback·불확실 ACK 차단·Batch 부분성공과 수정 guard의 적용 범위, 테스트가 guard를 재구현하지 않음을 확인했다. 파일 변경/실행 없음. 결과는 [검증 JSON](../../../Docs/Operations/ReviewEvidence/2026-09-13/objective_claim_cycle_review_20260913.json)에 저장했다. 이 JSON에 47개 관련 파일·전체 542 mlua 지문 및 실행/대체 경계가 있다(`2026-09-12T20:02:26Z`). 이전 캠페인 검증의 37개 파일은 모두 동일하여 기존 완료 회귀는 재사용했다.
- 판정: **종결(코드·로컬 검증), 엔진 검증 대기**. 연속 정체 0. 다음 행동은 ApplyClaim 자격 검사 전 공유 캐시 변경이 조기 반환 뒤 BuildSnapshot·저장에 미치는 영향의 추적이다. 이는 미확정 후보이며 이번에 수정한 도메인별 reset·완료된 rollback을 새 근거 없이 다시 조사하지 않는다.

### 거절된 수령의 캐시 계산 경계 — OBJECTIVE-CLAIM-CACHE-20260913 (2026-09-13 KST)

- 사용자가 앱의 도구 상세 포함 설정을 끈 뒤 지시한 Control의 다음 단위에서 재개했다. branch/HEAD 동일, 기존 19개 미커밋 변경 보존. 완료된 주기 reset·수령 rollback 회귀는 반복하지 않았다.
- 새 코드 근거: ApplyClaim은 공유 GetData→ApplyCycleReset→RefreshMilestones 뒤 OBJECTIVE_NOT_COMPLETABLE 등으로 Begin 전에 반환할 수 있다. 출석 처리 완료·pending 없음이면 GetObjectives의 OnAccountLogin/Drain도 게시하지 않고, 후속 BuildSnapshot은 이미 계산된 캐시에서 reset/refreshed=false로 Store를 생략한다. 이 경계는 UoW rollback으로 보호되는 것이 아니다.
- 판정: **선정한 진행 유실·오지급 가설 기각**. 조기 반환 전 변경은 기존 facts·진행 rows·core와 주기로 재구성되는 계산이다. 실제 수령 상태·보상 변경은 Begin 이후이며 두 progress Store와 Commit을 거친다. 새 fact의 정상 적용·기존 출석 receipt 보정에도 명시적 Store가 있다는 소스 계약을 대조했다. 모든 입력·저장 실패가 안전하다는 일반 증명으로 확대하지 않는다.
- 새 실행: `python -B tools/msw/tests/economy/objective_claim_cache_regression.py`, `95202`/`8d368c`, **3/3**, 5.735s, exit 0. 캐시에만 row가 생긴 미완료 거절→실제 OnAccountLogin/빈 Drain/BuildSnapshot의 Store 생략을 확인한 뒤 원본 재hydrate의 공개 snapshot과 비교했다. 후속 유효 수령·저장본의 facts/CLAIMED·재수령 차단, 새 날 자동 포인트 거절의 reset 재계산, legacy 출석+기존 receipt의 warm skip/cold UoW 보정도 확인했다.
- 테스트 범위: 기존 cycle 테스트의 setUp만 재사용하고 그 완료된 테스트들은 실행하지 않았다. production/harness 변경 없음. JSON·Entity·시각·catalog hydration·atomic save는 명시적 local port. snapshot 동등성은 모든 내부 필드·dirty 세대 동등성을 뜻하지 않는다. receipt 없는 신규 로그인·새 fact 전달·RPC/codec/native 저장·Maker refresh/typecheck/build/play/logs·실제 재접속은 미실행이다.
- 확인된 문서 불일치 수정: Architecture_Guide, 부록17 Runtime_Implementation_Contract, 부록18 TDD에 사본 API 제공과 전체 호출자 전환 완료를 구분하고 현재 ObjectiveProgressLogic의 파생 캐시/Store/UoW 경계를 적었다. 현재 구현 사실의 정정이며 기획 의도·코드 변경은 없다. GDD 본문·다른 부록·StateMachine·Data Markdown 검색에서 추가 충돌 없음.
- 독립 QA `/root/objective_claim_contract`는 캐시만 바뀐 실제 경로 및 테스트의 실제 메서드 실행을 확인했고 판정 범위를 공개 snapshot·선정된 facts/수령 상태로 제한했다. 작업자 파일 변경/실행 없음. 상태 지문과 한계는 [검증 JSON](../../../Docs/Operations/ReviewEvidence/2026-09-13/objective_claim_cache_review_20260913.json)에 인수했다. 기존 47개 지문 중 45개 동일, 달라진 2개는 이번 문서이며 전체 542 mlua 지문은 동일하다. 첫 집계의 문자열 정렬 차이는 WindowsPath 정렬로 대조해 소스 변경이 아님을 확인했다.
- 연속 정체 0. 재개 조건은 durable 데이터에서 복원 불가능한 구체 입력 또는 파생 캐시만 소비하고 progress 게시를 생략하는 새 fact/보상 경로다. 다음 행동은 `SkillEquipmentApplicationLogic.DismantleEquipment → PlayerInventoryComponent.DismantleEquipment`의 장착/버전 검사·보상/저장 실패 경계 대조이며, 후보 `INVENTORY-DISMANTLE-COMMIT-20260913`는 아직 분석 전이다.
- 최종 확인: `df2ca6` diffcheck exit 0, `dc0ef5` 관련 53개 지문 일치·542 mlua 동일·Control 72행·총 22개 변경·staged 없음.

### 장비 분해 거절·복원·재시도 — INVENTORY-DISMANTLE-COMMIT-20260913 (2026-09-13 KST)

- Control의 다음 단위를 후속 지시로 수행했다. branch/HEAD 동일, 직전 미커밋 22개 보존. any 규정 전문을 먼저 재조회했으며 타입 변경 없음. 기존 캐시/주기 완료 검사는 반복하지 않았다.
- 정상 경계의 새 근거: RequestDismantleEquipment(BridgeCharacter 362–373)는 caller/envelope/integer 검사 뒤 직렬화·인가 경로로 진입한다. Inventory 287–321의 분리된 사본에서 duplicate/action 일치 → version → 존재/귀속/잠금/장착 검사 후 330–343에서만 삭제·영수증을 게시한다. 슬롯 참조 또는 boundCharacterId 하나만 장착을 나타내도 거절한다. UoW 시작 이후여도 이 거절은 사본을 버리므로 참가 payload가 바뀌지 않는다.
- 보상·저장 실패: Application 529–555는 Inventory/Resources를 함께 UoW에 넣고, 지급 실패는 Rollback, Commit 실패는 UoW 98–102의 원문 복원을 거친다. SaveCoordinator 305–310의 native 오류/불완전 ACK는 DBManager 557–565로 readiness를 닫는다. 저장 전 확정 거절의 재시도는 실행했고, 불확실 native 저장 후 차단·실제 재접속은 소스 계약만 확인했다.
- 확정 결함: 정상 분해 원자 저장 후 다른 일반 재화 작업 64건이 분해 지급 receipt를 FIFO에서 제거한다(정책 CSV). Inventory는 최근 분해 50건 기준이라 같은 요청의 분해 receipt가 남는다. Inventory duplicate 응답의 rewards를 Application이 다시 AddWalletOnce에 전달해 추가 보상을 지급·저장했다. 동일 item/action의 version 검사가 duplicate 뒤인 것도 확인했다. 실제 AddGoldOnce로 eviction을 유발했으며 receipt를 직접 삭제해 만든 반례가 아니다.
- 최소 수정: SkillEquipmentApplicationLogic.DismantleEquipment의 거절 반환 조건에 `result.duplicate == true`를 추가(설명 주석 포함 +3/−1). 완료 분해는 기존 성공 결과만 반환한다. 최초 삭제·보상/영수증 원자 저장·실패 복원·금액·기획은 유지한다.
- 실행: 최초 fixture 준비의 정책 CSV 컬럼명 오류(`35841`/`425587`)는 앱 실행 전 오류로 구분해 실제 policyKey/numberValue로 고쳤다. 수정 전 `31427`/`aa56b3`: 5 methods 중 정상 4개 통과, eviction warm/reload 2 subcases가 재지급으로 실패, 7.456s. 동일 test SHA-256 `f5ffc8e1f6496bee5c09cfed610bf362d4b40b6099f5b1096d7bcbcff56e7e83`로 수정 후 `9023`: **5 methods/11 scenarios 통과**, 7.481s. 결과는 작업자 read `TAE`의 background 출력으로 먼저 전달돼 같은 기록의 continuation에서 회수했다. unavailable write_stdin 때문에 테스트를 재시작하지 않았다.
- 대조: stale version·슬롯 장착·bound 장착·잠금·각인 대기·귀속 거절 6사례, 같은 action/다른 장비 거절, wallet 범위 오류 후 장비 복원·재시도, 저장 전 실패의 양쪽 exact bytes/캐시 폐기·저장본 보존·재시도, eviction 후 warm/reload 재전송을 확인했다. `18643`/`f71b03` architecture 542 scripts/13 payloadOwners/30 screens/70 supportContracts/failures 0 및 diffcheck exit 0.
- 검증 한계: actual Application/Inventory/Resource writer/Support/UoW 본문을 실행했다. CSV 기반 catalog hydration·Entity·JSON·client snapshot·atomic storage는 local port이며 catalog loader 검증·full character payload는 제외했다. 64회 AddGoldOnce 후 Resources 1회 저장이며 64개 native transaction이 아니다. Maker refresh/typecheck/build/play/logs·RPC scheduling·native timeout/late commit/실제 재접속은 미실행이다.
- 문서: 경제 부록12 분해 규칙과 Architecture_Guide의 저장 계약에 완료 분해 재지급 차단을 반영했다. GDD 본문·다른 부록·StateMachine·관련 DATA_EDIT_HERE/ASSET_EDIT_HERE 식별자 검색에서 추가 충돌 없음. 기존 문서 hunk와 다른 미커밋 변경을 보존했다.
- 읽기 QA `/root/objective_claim_contract`: 수정/test의 필수 누락 없음, 별도 비원자 legacy 복구 계약 없음. 확인한 도입 버전 d3bd1f80도 saveAll 원자 저장이며 전체 과거 운영 데이터 검증으로 확대하지 않는다. 파일 변경/실행 없음. 전후 실행·한계·29개 관련 해시·전체 mlua 지문은 [검증 JSON](../../../Docs/Operations/ReviewEvidence/2026-09-13/inventory_dismantle_review_20260913.json), 지문 시각 `2026-09-12T20:48:48Z`.
- 판정: **코드·로컬 검증 종결, 엔진 검증 대기**. 연속 정체 0. 다음 행동은 보호 정제 `ApplyEngravingRefine`의 비용 선차감·inventory duplicate·저장 실패 재시도 경계 확인(`ENGRAVING-REFINE-RETRY-20260913`, 분석 전). 새 관련 변경·반례 없이 이번 분해와 앞서 완료한 항목을 재개하지 않는다.
- 후속 최종 확인 `1c1567`: 관련 29개 해시 일치, 테스트는 baseline/수정 후 동일, 전체 542 mlua 중 직전 캐시 단위 이후 변경은 이번 SkillEquipmentApplicationLogic 하나뿐이다. 5개/11사례 결과를 재사용했다. Control 73행, 총 미커밋 26개, staged 없음, diffcheck exit 0. 완료 분해/영수증 식별자로 live GDD·Architecture·StateMachine·Data Markdown을 다시 좁게 대조했다. StateMachine의 공간 확보 후 정산 재개, starter 분해 금지, TDD 요청 guard, Data의 WALLET/보존 정책은 현재 구현과 일치해 추가 문서 영향 없음. 미래 계획·과거 기록은 변경하지 않았다.

### 보호 정제 완료 요청의 비용 재차감 — ENGRAVING-REFINE-RETRY-20260913 (2026-09-13 KST)

- Control의 다음 대상을 이어갔다. `/dungeonexplorers` = `C:\DungeonExplorers`, branch `feature/ui2`, HEAD `2e885139870ca20ec8d9404ab6ffeb6e1a1aae58`, 시작 미커밋 26개 보존. 지침 12개 해시를 `9bf136`으로 대조했고 동일 Foundation은 사용자 재개 예외로 복원했다. any 원문 선조회, 타입 변경 없음.
- 확정 조건: 보호 정제 완료 뒤 다른 일반 재화 작업 64건이 Resources의 `refine-protect:<action>`을 정리해도 Inventory의 완료 기록은 남는다. Application의 선차감→Inventory 중복 반환→goldResult.mutated 저장 순서 때문에 추가 10,000 메소와 대원 장비 버전이 반영될 수 있었다. 잔액 부족이면 완료 요청에 GOLD_LOW를 반환했다. 같은 ID의 비보호→보호 재전송도 정제 없이 비용을 차감했다.
- 근거: BridgeCharacter `RequestApplyEngravingRefine`→Support `RunRequest`/`DispatchMutation`→`ValidateCaller`는 소유권·입력·직렬화·속도만 검사해 완료 ID 재진입이 가능하다. InventorySupport `BuildApplyEngravingRefine`는 appliedOps를 버전보다 먼저 확인한다. ResourceSupport `SupportIndexAppliedOperation`과 정책 CSV는 일반 영수증 64개를 유지하고 해당 비용은 pin 대상이 아니다. UoW→DBManager→Coordinator→`UserDataStorage.TransactSetAndWait` 계약상 최초 정제/비용은 원자 저장이다.
- 최소 수정: `SkillEquipmentApplicationLogic.ApplyEngravingRefine`에서 Inventory 결과를 비용 앞에서 확인하고, 성공하되 mutated=false이면 즉시 반환한다. 신규 정제 비용 부족은 UoW rollback으로 Inventory도 복원한다. 기존 저장 실패 복원·정제석·보호 티어/금액은 유지했다. 기존 분해 hunk는 그대로 보존했다.
- 수정 전 실행 `33832`/`86d818`: 정상 3 methods 통과, 영수증 정리 warm/reload×충분/부족 잔액 4사례와 보호 옵션 변경 1사례가 실제 Lua assertion에서 실패, 7.786s. 앞선 `1019`는 fixture CSV 컬럼명 오류로 앱 동작을 실행하지 못한 준비 실패이며 결함 재현으로 세지 않는다.
- 수정 후 동일 test SHA-256 `10a142777582916a049b1eb828bbdc9d9c28ff8fc68ce0185590f8943bd31aeb`, `25332`: **5 methods/18 scenarios 통과**, 7.806s. 완료 출력은 세션 `2026-09-12-a6dc5efe`의 `T2Y` read background에 전달되어 session.read continuation으로 회수했다. 같은 배치 architecture는 542 scripts/13 payloadOwners/30 screens/70 supportContracts/failures 0, diffcheck exit 0. 완료된 이전 회귀는 반복하지 않았다.
- 검증 범위: 정상 보호/비보호·즉시 중복, 저장 전 실패와 모든 참여 payload exact bytes/저장본 보존·재시도, stale/잠금/각인대기/빈 소켓/정제석 부족/잘못된 소켓/없는 장비/골드 부족/저장 중 거절, 실제 AddGoldOnce 64회 뒤 재전송을 확인했다. 골드·정제석·각인 옵션/티어·장비 버전·저장/추첨 횟수를 대조했다.
- 관찰 가능한 순서 차이: 새 요청의 골드 부족은 Inventory 검사/추첨 뒤 복원되고, Inventory 오류가 함께 있으면 해당 오류가 먼저 반환된다. 완료 요청은 추첨하지 않는다. 상태/비용/정제 규칙 변경은 없다. local JSON/Entity/client snapshot/catalog hydration/atomic save와 결정적 RNG 입력을 사용했으며, 실제 native ACK·RPC·Maker refresh/typecheck/build/play/logs·재접속은 미실행이다. 64회 재화 메서드 후 Resources 1회 저장이며 native 거래 64회가 아니다.
- 문서: 성장 부록09·경제 부록12·Architecture_Guide에 원자 저장/완료 비용 차단/실패 복원을 반영했다. 다른 GDD·StateMachine·DATA_EDIT_HERE/ASSET_EDIT_HERE는 식별자 검색상 추가 충돌 없음. 기획·CSV·과거 기록 변경 없음. 독립 읽기 QA `/root/refine_contract_check`는 호출 도달/원자 저장 계약과 수정/회귀의 중대한 누락 없음을 확인했다. 파일 변경·테스트 실행은 주 에이전트만 수행했다.
- [검증 JSON](../../../Docs/Operations/ReviewEvidence/2026-09-13/engraving_refine_review_20260913.json), 지문 시각 `2026-09-12T21:21:01Z`, 관련 38개 SHA-256과 전체 542 mlua 지문 기록. 직전 완료 지문을 복원 대조해 실제 source 변경은 Application 하나임을 확인했다. 정체 0. 코드·로컬 검증 종결/엔진 대기이며, 재개 조건은 관련 변경·새 반례·검증 결함이다. 다음 독립 후보는 `ExchangeSkillFragments` 비용/중복/저장 실패 경계(`SKILL-FRAGMENT-EXCHANGE-20260913`, 분석 전).
- 최종 대조 `778edb`: 관련 38개 지문 일치, 전체 542 mlua 동일, 전후 test 동일, 총 미커밋 29개 모두 미스테이지, diffcheck exit 0, Control 74행.

### 스킬 파편 교환 실패 경계 검토 — SKILL-FRAGMENT-EXCHANGE-20260913 (2026-09-13 KST)

- 기존 Control의 다음 대상을 이어갔다. 시작 branch `feature/ui2`, HEAD `2e885139870ca20ec8d9404ab6ffeb6e1a1aae58`, 미커밋 29개 보존. `50523d` 지침 12개, `abbc25` 직전 관련 38개 및 전체 542 mlua 지문 동일. 게임 코드 수정 없음.
- 새 코드 근거: Application 107~144행→Inventory 366~406행은 완료 receipt를 버전/잔액보다 먼저 확인하고, 검증 후 인벤토리 작업 사본에 비용·스킬석·receipt를 함께 게시한다. UoW 70~104행은 실패 시 모든 참여 payload를 RestorePayload로 복원한다. Bridge FIFO는 완료 ID를 제거하지 않아 재전송이 실제 Application에 도달할 수 있다.
- 새 실행 `python -B tools/msw/tests/economy/skill_fragment_exchange_regression.py`, `6406`/`07cc81`: **4 methods/25 scenarios PASS, 6.188s**. 등급×정식/별칭 8, 거절 11, 저장 전 실패 복원/재시도 4, 완료 중복 즉시/재수화 2. 비용·지급·영수증·payload·held cache·저장 횟수로 가설을 기각했다. 실제 authored 본문을 실행하며 CSV hydration/JSON/Entity/snapshot/atomic save는 local port. native 불확실 ACK·RPC·coordinator dirty 재처리·Maker·실제 재접속 미실행. 중복 응답 code/version은 실행 assertion 밖이다.
- 문서 수정 전 근거: SkillGradeEconomyData.csv 2~6행, 경제 부록12 217·540~549행, 부록13 207행이 일반/희귀/영웅/전설 6/8/10/12 교환을 확정한다. 성장 부록09 453·1285행 두 곳만 일반~전설로 정정했다. 현재 동작 설명이며 기획·미래 계획·과거 기록은 변경하지 않았다. 역치환 검증 `3146e1`이 시작 SHA-256과 일치해 기존 정제 문구를 포함한 나머지 내용 보존을 확인했다.
- [검증 JSON](../../../Docs/Operations/ReviewEvidence/2026-09-13/skill_fragment_exchange_review_20260913.json), `2026-09-12T22:41:41Z`/`c76582`: 관련 44개 해시, 542 mlua 지문과 시험 원문 동일성, 시작 변경 보존 기록. 25사례 실행을 재사용하고 전체 architecture/과거 회귀를 반복하지 않았다. 독립 읽기 QA `/root/fragment_contract_check`가 요청 도달·시험 판정 범위를 확인했으며 파일 수정/실행 없음.
- 판정: **코드 가설 기각, 문서 정정 종결**. 은퇴/출정 상태의 계정 교환 허용 여부는 명시 계약이 없어 임의 제한하지 않았다. 정체 0. 다음 독립 경계는 `UseMasteryStones`의 spends 입력·부분 실패이며, 이번 항목은 관련 변경·새 반례·검증 결함만 재개한다.
- 최종 정합성 `85f064`/`2026-09-12T22:44:03Z`: 관련 44개 지문 일치, 시험 입력/하네스 변경 없음, Status 기존 내용의 prefix SHA-256 일치, 미커밋 31개·staged 없음·diffcheck 0·Control 75행. 후속 검사를 새로 실행하지 않고 동일 25사례 결과를 재사용했다.

### 숙련석 배치 소비의 후반 거절 — SKILL-MASTERY-SPEND-20260913 (2026-09-13 KST)

- 후속 지시로 Control의 다음 경계를 조사했다. 관련 diff `5512a2`는 기존 정제/분해 변경뿐이며 시작 미커밋 31개를 보존한다. 앞 교환/문서 항목의 시험·해시 검사를 반복하지 않았다.
- 가설: 첫 spend는 유효하고 뒤 spend가 잘못되면 앞 숙련도/돌 소비가 원본에 남는가. `PlanStoneSpend` 150~194는 모든 항목을 읽기 검증한 뒤 로컬 plan만 반환한다. `CoreSchemaLogic` 183~210은 비유한/소수 count와 sparse/object 목록을 막고, Policy는 합계·중복 슬롯·알 수 없는 key·빈/최대 슬롯을 적용 전에 거절한다.
- 호출/소유권 근거: UI Confirm 489~499→BridgeCharacter 199~210→Application 425~467→Inventory 463~502. Application의 character는 CreateWorkingCopy에서 온 분리된 초안이다. Policy ApplyStoneSpendPlan은 입력 table을 직접 변경하며 자체 rollback이 없지만, 유일한 Inventory 호출자는 전체 plan/잔액을 먼저 확인하고 적용 성공 뒤에만 차감·receipt·payload를 게시한다. Character 게시도 ok && mutated 아래에 있어 가정상의 후반 적용 실패가 원본에 남지 않는다. 참조 검색 `f9ae69`, 독립 검증 `d04feb`.
- 저장 실패/재전송은 UoW 47~104의 참여 payload 복원과 Inventory 473~475의 선행 완료 receipt로 판단했다. native 불확실 ACK는 Coordinator 305~310의 BlockUnsafeSaves 대상이며 일반 즉시 재시도로 간주하지 않는다. 이번 판정은 **코드·계약 분석만**이며 신규 Lua·회귀·Maker·엔진·실제 재접속 실행 없음. 앞 교환25사례를 숙련석 증거로 사용하지 않았다.
- **가설 기각, 코드·테스트 수정 없음, 문서 영향 없음**. 부록13 36~74·부록08 123~126·DATA_EDIT_HERE 26의 기존 숙련도 계약과 일치한다. 임의 plan/shared character를 넘기는 새 호출자·성공 전 게시 변경·새 반례/검증 결함이 재개 조건이다. catalog 초기 로드·native scheduling은 미확인이다.
- [코드 검토 JSON](../../../Docs/Operations/ReviewEvidence/2026-09-13/skill_mastery_spend_review_20260913.json), `180056`/`2026-09-12T22:49:36Z`, 관련 18개 SHA-256과 한계를 저장했다. 독립 읽기 담당 `/root/fragment_contract_check`도 같은 범위의 기각 근거를 확인했으며 파일 변경/실행 없음. 정체0.

### 회복제 비용·부상 저장과 재전송 — INJURY-REMEDY-RETRY-20260913 (2026-09-13 KST)

- HELD 후속 지시의 숙련석 저장 false/예외 경계는 직전 JSON의 UoW·Coordinator 근거를 재사용했다. 다음 회복제 경계로 이동했으며 시작 미커밋 32개 보존, 게임 코드·테스트·GDD 변경 없음.
- Application 471~524는 Resources 완료 receipt를 비용/부상 검사보다 먼저 확인한다. Resources Support 517~546은 전체 비용/잔액을 검증한 뒤에만 차감·receipt·payload를 생성한다. Application은 Resources/Characters의 기존 payload를 UoW로 잡은 뒤 약품 1개 차감·부상 NONE 게시·두 도메인 저장을 수행한다. 알려진 저장 거절은 비용·부상·receipt를 함께 복원한다. 보존 receipt 재전송과 알려진 실패 손실 가설은 **코드 근거로 기각**.
- 새 보존 경계: Resources Support 16~56/73~75/95~184, Component 29~101에서 일반 receipt는 FIFO 상한64 및 byte watermark로 정리된다. 회복제에는 별도 pin이 없고, 64는 최소 보존 보장이 아니다. 정리 후 새 동일 부상+약품 잔액이 있으면 오래된 요청도 새 치료로 처리될 수 있다. 현재 일반 이력 계약을 넘어서는 영구 멱등성 요구는 찾지 못했다.
- **정리 후 정책 보류**: 부족한 근거는 회복제 action ID에 요구되는 장기 보존 범위다. 대안은 일반 제한 보존 유지 또는 요구 확정 후 부상 세대 결합/완료 이력 보존이다. 영구 pin·스키마 추가는 기획/운영 정책 변화이므로 구현하지 않았다. 더 강한 계약, 보존 중 재차감 반례 또는 관련 코드 변경 시 재개한다.
- 문서 영향 없음: 경제 부록12 425~430은 경상/중상 각각 소형/대형 회복제 1개로 즉시 정상 상태가 되는 현재 구현과 일치한다. Architecture 720의 일반 FIFO/pin 설명은 과거 기록 그대로 유지했다. 새 Lua·회귀·Maker·native 저장·실제 재접속 실행 없음. 불확실 ACK는 Coordinator의 unsafe-save 차단 대상이며 로컬 복원이 실제 저장 결과를 확정하지 않는다.
- [코드 검토 JSON](../../../Docs/Operations/ReviewEvidence/2026-09-13/injury_remedy_review_20260913.json), `1f3ddf`/`2026-09-12T22:55:49Z`, 관련 14개 SHA-256·조건·한계 저장. `/root/fragment_contract_check` 독립 읽기도 같은 일반 보존 정책을 확인했으며 파일 변경/실행 없음. 정체0. 다음은 `FacilityJobDomainLogic`의 이전 치료 작업 완료가 이후 부상을 변경할 수 있는지 확인한다.

#### 같은 문제 후속 — 요청 수명과 명시 보장 범위

- 새 caller 근거 `b17202`/`285372`: 유일한 authored 치료 RPC 호출은 MaintenanceActionController 125~141/200~201에서 매 동작 새 GUID를 생성한다. 회복제 ID를 pending에 보관하거나 재전송하는 호출자는 없다. 결과 처리 MaintenanceUI 1115~1167은 실패 표시 또는 새 Load 조회만 수행한다. Bridge의 자동 재시도는 Load/LOAD_NOT_READY 한정이며 LastClientActionId는 선언/대입 외 읽는 곳이 없다. 서버 FIFO는 처리/로그아웃 때 대기 closure를 제거하지만 만료 ID 증거를 저장하지 않는다. native 전송 수명은 미검증이다.
- 서버 수락 범위: 본인 Bridge·envelope·rate/queue·계정 준비·ID 길이8~80/제어문자 제외를 통과하고 receipt가 없으며, 소유 캐릭터가 존재·비은퇴·비출정이고 현재 부상과 약품 종류가 일치·잔액1개·UoW 준비 조건을 만족해야 새 처리가 가능하다. 성공 확정에는 commit도 필요하다. 요청 시각/부상 세대/expectedVersion 인수나 검사는 없다. 새 부상이라는 사실만으로 실패를 확정하지 않았다.
- 새 계약 근거: GDD03 25~34와 TDD18 390~402/1340은 동일 ID의 기존 결과/no-op을 명시한다. GDD02 195~196과 같은 상위 TDD18 2036은 일반 이력 정리를 명시한다. 따라서 앞 “영구 보장 요구 미확정”은 **중복 계약 부재가 아니라 정리 후 처리와 보장 범위를 연결한 규정의 부재**로 한정한다. GDD03 237~239의 자동 mutation 반복 금지·12초 화면 소유권은 서버 ID 만료 기간을 정하지 않는다.
- 판정: 보존 receipt 재전송은 명시 보장 안에서 무변경 처리한다. 정리 후 현재 부상 불일치는 거절한다. 정리 후 모든 현재 조건이 맞는 재처리는 보존된 증거 범위 밖이지만 일반 no-op 문구의 명시 예외도 아니다. 무조건 준수/위반 또는 무기한 보장으로 확정하지 않고 **계약 공백 보류**. 필요한 결정은 보장 경계와 경계 밖 stale 거절/재조회/새 처리 여부, 치료의 부상 세대 결합 필요성이다. 정책 확정·보존 중 반례·authored 장기 재시도 경로·관련 변경이 재개 조건이다.
- 동일 JSON `REQUEST_LIFETIME_CONTRACT`, `55cb88`/`2026-09-12T23:03:57Z`에 후속15개 SHA-256 및 독립 문서 검토를 저장했다. 코드·테스트·GDD 수정/새 실행 없음. 정체0. 저장 실패와 보존 중 재전송의 기존 근거는 재사용했고 다음 독립 시설 완료 경계로 이동한다.

### 이전 시설 치료와 뒤늦은 자동 정산 — INJURY-FACILITY-COMPLETION-20260913 (2026-09-13 KST)

- 앞 회복제 보존 계약은 보류하고 재독하지 않았다. `2fd156`에서 직전 JSON 유효·Control77행·미커밋33개·staged없음·문서 diffcheck0 확인. 시설/캐릭터 코드는 시작 diff없음. 관련 Skill Application에는 기존 정제/분해 변경만 있다.
- 요청 순서의 정상 시작 조건: 회복제로 injury가 NONE이 되어도 시설 job의 RUNNING/READY는 남는다. PendingJobComponent 230~263→CharacterData.GetEligibility→CharacterDomain 308~329가 이를 CHARACTER_JOB_LOCKED로 판정한다. 수동/자동 신규 출정의 preflight와 실제 시작 모두 이 검사를 사용한다. 취소된 옛 job은 ClaimJob에서 JOB_NOT_READY, 이미 수령한 job은 duplicate로 반환되어 이후 부상을 지우지 않는다.
- 새 반례: 먼저 출정한 자동 탐험이 즉시 정산 실패로 CLAIMABLE에 남은 상태다. auto는 snapshot.memberIds로 점유하고 runLockId를 설정하지 않는다. BridgeComponent 190~211·SettlementApplication 282~337은 archive 조회/시뮬레이션 실패 시 CLAIMABLE을 남길 수 있다. 수정 전 치료 시작의 Support→Domain은 runLockId와 lifecycle.jobs만 검사해 해당 대원에게 비용을 받고 치료 작업을 만들었다. 이후 회복제→자동 재정산의 부상 적용→READY 치료 claim은 characterId만으로 현재 부상을 지울 수 있다. 실제 native 실패/재정산 전체 실행은 하지 않았으며 이 연결은 조건부 코드 근거다.
- 수정 전 계약: GDD02 158~159는 탐험·치료의 충돌 mutation 금지와 PendingJobs/ActiveRun 점유 판정을 명시한다. GDD12 441은 치료 중 신규 탐험 금지, TDD18 667~677은 작업 잠금 및 claim 시 효과 적용을 규정한다. 독립 문서 검토도 같은 근거를 확인했다.
- 최소 수정: `PendingJobSupportLogic.SupportStartLifecycleJob`에 7행 추가. HEAL_LIGHT/HEAL_HEAVY이며 완료 lifecycle.appliedOps가 없는 요청에 기존 HasActiveJobForCharacter 검사를 적용해 비용/작업 생성 전에 기존 CHARACTER_BUSY로 거절한다. 완료 시작 ID는 기존 duplicate 경로를 유지한다. 다른 생애주기 종류·회복제 정책·job 형식·비용·시간은 변경하지 않았다.
- 실제 authored 회귀 `python -B tools/msw/tests/lifecycle/injury_facility_completion_regression.py`: 수정 전 `d04341`, 6 methods/20 scenarios 중 active-auto10사례가 `accepted: OK` assertion으로 실패, 나머지10통과(12.308s). 수정 후 root `34e3b7`/session59339 **20사례 전부 PASS,12.238s,exit0,lua_errors[]**. 완료 출력1366bytes는 `/root/fragment_contract_check`의 Support280~355/회귀파일 독립 read 끝에 전달됐고 원 JSON을 인수했다. 완료 chunk/정확한 호출 시각은 미제공. 결과가 root write_stdin에 없다는 이유로 재실행하지 않았다.
- 검증 범위: 경상/중상×active auto5상태 거절10, 정상·같은 시작 ID2, 타 대원/종료 auto4, 저장 전 실패 복원·재시도1, 회복제 결과 이후 시설 잠금1, 취소/완료 옛 job의 이후 부상 보존2. 실제 Application·PendingSupport·Domain·점유·원장·payload·UoW 본문을 실행했다. JSON/Entity/시간·CSV hydration·일부 미사용 catalog 준비 필드·snapshot·atomic save는 local port다. 하네스 의존성/CSV 읽기 초기 오류는 비교 전에 해결했고 게임 결함 증거로 세지 않았다.
- 문서 확인: GDD02 Characters에 현재 치료 점유 검사와 완료 시작 ID 재전송 설명1항목 추가. GDD 본문·09/12/18·Architecture·StateMachine·DATA/ASSET_EDIT_HERE 관련 서술은 추가 변경 필요 없음. 과거 기록/미래 계획을 소급 수정하지 않았다. Maker refresh/typecheck/build/play/logs·native archive/저장·RPC·실제 재접속 미실행.
- [검토 JSON](../../../Docs/Operations/ReviewEvidence/2026-09-13/injury_facility_completion_review_20260913.json) `4bad49`/`2026-09-12T23:20:22Z`: 소스·하네스·CSV·문서49개 SHA-256, 전후 동일 시험 SHA `50fc306d…aba5d`, 기존 비대상25개 지문 일치. 독립 QA는 새 가드의 범위·완료 재전송·실제 본문 assertions를 확인했고 별도 실행/파일 변경 없음. 신규 시작 차단은 수정 완료, 엔진 검증 대기.
- **보류**: 이미 저장된 auto+치료 공존 상태의 취소·환불·완료 순서와 부상 세대 이관은 명시 복구 정책/실제 영향 데이터가 부족하다. 자동 데이터 정리는 하지 않았다. 실제 공존 저장본·복구 정책·새 우회 호출·native 반례·관련 변경 시 재개한다. 정체0. 다음 행동 하나는 SupportAcceleratePromotionJob의 job 결합·비용·저장 실패/완료 재전송 검토다.
- 최종 확인 `834093`/`2026-09-12T23:23:53Z`: Support7행·GDD02 한 항목을 역치환한 해시가 각각 시작 상태와 일치, 시험 원문 동일, Control80행·변경36개·staged없음·diffcheck0. 뒤늦게 도착한 “수정 후 실행 중 검사 마무리” 후속 지시는 이미 전달된 session59339 완료 결과로 충족했다. 동일 회귀를 반복하지 않았으며 최종 판정·출력 위치를 Control에 정합시켰다.

## RELEASE-AUTO-OCCUPANCY-20260913 — 방출 진입점의 자동 미정산 점유 가설 기각

- `GameRequestBridgeMarketLogic.RequestReleaseCharacter` 한 진입점을 추적했다. Application180~220/302~329는 실제 PendingJobs를 GetEligibility에 전달해 예약 전에 검사하고, 예약 후에도 재검사한다. PendingJobs230~263의 CLAIMABLE/snapshot.memberIds 점유는 runLockId가 비어도 true다. 기존 치료20사례를 재실행하거나 방출 실행 증거로 사용하지 않았다.
- 하위 `CharacterData.RemoveForMarket`254~299는 버전·최소 로스터·runLockId·PendingJobs 점유를 제거 전에 검사한다. `PendingJobs.ReleaseCharacterLinks`267~293도 점유를 연결 변경 전에 검사한다. 신규 방출 대상의 제거/보상 경로는 차단된다. 단, 진입부 ReconcileReleaseOutbox는 과거 작업을 복구할 수 있으므로 진입 전체가 무변경이라는 주장은 하지 않는다.
- GDD09 1306의 탐험·치료 등 잠금 대원 방출 금지 및 GDD02 점유 계약과 일치한다. GDD07 279~285의 확정 후 연결 정리는 금지의 예외가 아니다. 독립 문서 검토도 같은 계약을 확인했다. **코드·계약 근거로 기각**, 새 가드·테스트·게임/GDD 변경 없음. native CAS·RPC·Maker 및 로컬 방출 실행은 미실행.
- [검토 JSON](../../../Docs/Operations/ReviewEvidence/2026-09-13/release_auto_occupancy_review_20260913.json), `209444`/`2026-09-12T23:28:31Z`, 관련11개 SHA. 새 우회 호출·관련 변경·구체적 점유 대원 방출 반례만 재개한다. 정체0.
- 후속 사용자 지시로 다음 행동은 시장 예약 성공 후 재검사/로스터 제거 거절의 예약·대원 상태와 취소/복구/재시도 경계다. `22ba5c`에서 기존 Status에 같은 실패 경계의 종결 기록이 없음을 확인했다. 성장 정책 변경 및 승급 가속은 미검토로 남긴다.

## RELEASE-RESERVATION-FAILURE-20260913 — 예약 후 로스터 제거 거절과 복구

- `22ba5c`의 Status 검색에는 같은 pre-commit 거절의 종결 기록이 없었다. 이후 security_hardening_cases332~401과 과거 Security_Hardening117~118에서 인접한 로컬 저장 실패·고아 예약/미확정 ACK 복구 근거를 찾았다. 이를 재사용했으며 기존 전체 시험을 반복하지 않았다. 그 시험은 실제 RemoveForMarket의 버전 거절을 실행하지 않는다.
- 구체적 도달 입력: 다른 자격은 유효하고 action ID는 새 값이지만 expectedVersion만 오래된 요청이다. Application180~220은 버전을 받지 않으므로 313~320의 예약이 성공할 수 있고, 실제 CharacterData254~265가 VERSION_CONFLICT로 거절한다. Application260~264는 UoW payload를 복원하고 CANCEL_RELEASE를 시도한 뒤 원래 거절 코드를 반환한다. outbox 생성272/보상278/Commit284에는 도달하지 않는다.
- 예약 후 점유 재검사 거절321~325도 추적했지만, 같은 계정 RPC는 RunRequest FIFO·RunAccountOperation이 yield 전체를 직렬화한다. 일반적인 두 RPC의 점유 경합을 재현했다고 주장하지 않는다. 이번 확정 실패 조건은 stale version이다.
- 취소 성공은 실제 `DELETED` 상태와 character=nil이다(MarketLogic542~556). CANCELLED라는 상태는 이 경로에 없다. 취소 I/O/CAS 미확정이면 PENDING 또는 이미 DELETED일 수 있다. 두 상태 모두 시장 조회445~468·입찰503~507·만료 처리334~355에서 거래 대상이 아니므로 방출 미확정 대원이 활성화되지 않는다.
- 다음 안전한 owner reconciliation은 committed outbox에 없는 자기 PENDING만 지우고 listingOrder/appliedOps도 제거한다(700~734). 계정 로드 실패·쓰기 중에는 실행하지 않으며, 확정 outbox가 있으면 활성화한다. 로컬 Commit 응답 미확정286~288에서 임의로 취소하지 않는 기존 분기는 유지한다.
- **자산 일관성 가설 기각/소스·계약 근거**. StateMachine344~347, GDD02 241·GDD18 1927~1928, ReleaseRunbook173~176과 일치하며 게임·GDD 변경 없음. native CAS/RPC/재접속·Maker 및 이번 로컬 회귀는 미실행. 저장 장애 동안의 무조건적인 복구 완료는 주장하지 않는다.
- **정책 보류**: 취소 확정 ID는 live DELETED일 때 OPERATION_FINGERPRINT_CONFLICT, 퇴역 기록 후 OPERATION_ALREADY_TERMINAL이다. 미확정 취소의 고아 정리는 operation 인덱스도 지워 ID 재사용이 가능하다. 기존 문서가 실패 action의 재사용·응답 통일 방식을 정하지 않으므로 어느 쪽으로도 임의 변경하지 않았다. 명시 정책이나 구체적인 재시도 장애가 재개 조건이다.
- [검토 JSON](../../../Docs/Operations/ReviewEvidence/2026-09-13/release_reservation_failure_review_20260913.json) `e16919`/`2026-09-12T23:37:18Z`: 최초16개 지문 및 GDD03 정확 경로 보완. 독립 문서 확인 결과 인수, 실행 테스트0·새 테스트0·게임 변경0. 기존 치료20사례와 방출 점유 기각은 보존했다. 정체0. 다음 행동 하나는 RequestSetGrowthPolicy의 CLAIMABLE snapshot/live 정산 계약 확인이다.

- 마감 확인 `9b13f5`/`2026-09-12T23:39:29Z`: Control83행·관련17개 지문·미커밋38개·staged없음·diffcheck0·기존 Status prefix 보존. 후속 저장 후 활성화 실패 요청은 같은 Application/Domain/회귀 소스17개 지문 일치 및 과거 보안 기록118/현재 cases220·227~228·373~401로 재사용했다. 실패 시 확정 로스터 제거·보상·outbox를 유지하고, 같은 listing ID의 PENDING→LISTED 또는 이미 LISTED를 ACK한다. 복구는 새 예약·보상·대원 복원을 호출하지 않는다. 신규/반복 실행 없음; native CAS·재접속 한계 유지. 세부는 같은 JSON의 COMMITTED_RELEASE_ACTIVATION_RECOVERY_REUSE. 지시대로 다음 미검토 성장 정책 경계로 이동했다.

## GROWTH-POLICY-AUTO-20260913 — 미정산 자동 대원의 성장 정책 설정

- 저장 후 방출 활성화 실패는 앞 재사용 기록으로 충족하고, Control의 미검토 preset 설정 한 진입점을 조사했다. BridgeCharacter92~104→GrowthApplication385~412→CharacterData424~453. 새로운 유효 action·현재 dataVersion·catalog preset·빈 runLockId이면 CLAIMABLE 점유에도 저장 가능하다. PendingJobs 검사 없음은 코드 사실이며 실제 RPC 실행은 하지 않았다.
- 이 setter는 growthPolicy·dataVersion·lastActionId만 바꾸고 현재 stats·offers·frozen dispatch는 변경하지 않는다. ClaimAuto316~337은 dispatchStorageKey의 frozen combatants로 기존 탐험을 계산한다. SettlementRewardSupport347~378/525~539와 RewardPolicy394~446의 XP 처리는 현재 roster에 XP·레벨·PENDING offer를 적용하며 growthPolicy로 스탯을 뽑지 않는다.
- 스탯 성장은 별도 RequestResolveLevelUp124~134→GrowthApplication125~170/175~233→GrowthLogic258~292에서 해당 요청의 policyKind와 현재 character/장비 context를 사용한다. MaintenanceGrowthPolicy301~345의 현재 caller도 character.growthPolicy.kind를 넘긴다. 기확정 offer는 기존 duplicate 분기로 처리된다. 해당 호출 추적 외 UI 변경/최적화는 없다.
- **소급 전투/XP 변경 가설은 기각**한다. preset 설정만으로 이전 frozen 전투나 XP 계산이 바뀐다는 근거는 없다. **CLAIMABLE 설정 허용·적용 시점은 정책 보류**: GDD09 981~1009·1045~1057·1073~1074는 성장 방침과 정산 전 선택을 설명하지만 CLAIMABLE 허용/금지나 출정 시 방침 고정을 직접 정하지 않는다. GDD03 130의 lock 문구는 소대 저장 규칙이며 성장 setter 계약으로 확장하지 않았다.
- 기존 동작 유지, 새 가드·snapshot 필드·게임/GDD·테스트 변경 없음. 독립 문서 확인도 직접 규정 부재를 확인했다. 명시된 성장 설정 수명/점유 정책, 기존 snapshot·stats 소급 변경 반례 또는 관련 소비원 변경 시 재개한다. custom/booster/skill-choice 전체 진입점 검토로 확대하지 않는다.
- [검토 JSON](../../../Docs/Operations/ReviewEvidence/2026-09-13/growth_policy_auto_review_20260913.json), `1a54d9`/`2026-09-12T23:43:51Z`, 관련18개 지문. 소스·계약 분석만 수행, 신규/실행 테스트0. Maker/native 저장·RPC·재접속·전체 자동 시뮬레이션 미실행. 정체0. 다음 행동 하나는 SupportAcceleratePromotionJob의 job/영수증 결합과 저장 실패/완료 재전송 확인이다.

## AUTO-LEVELUP-REPLAY-20260913 — 실제 레벨업 후 자동 경험치 재처리

- 이전 성장 설정 단위 최종 확인 `127f66`/`2026-09-12T23:45:52Z`: Control84행·두 JSON유효·변경39개·staged없음·diffcheck0·기존 Status prefix 보존. `bc59c3`에서 이번 실제 레벨업/checkpoint 순서의 기존 종결·회귀는 없었으므로 새 경계만 추적했다.
- 새 출정은 기존 pending offer를 거절한다(CharacterDomain317~318, PendingSupport206). 하지만 첫 STANDARD auto 정산에서 XP로 PENDING offer를 만들고 스킬5칸이 차 있으면 BLOCKED_USER_CHOICE가 발생한다. AutoApplication300~302는 job을 CLAIMABLE로 되돌리고 mutated=true를 반환하며, FinalizeResponse414~428은 이 변경을 commit한다. 저장 성공 시 XP·현재레벨·offer·experience receipt와 CLAIMABLE job이 함께 남는 분기다.
- 일반 RequestResolveLevelUp은 유효한 최저 PENDING offer를 실제 처리할 수 있다. GrowthApplication125~170/175~233·GrowthLogic146~174/258~292는 현재 캐릭터 사본으로 stats/ability/offer.result를 저장한다. RESOLVED는 pending count감소, SKILL_CHOICE는 계속 대기하며, 기존 RESOLVED/SKILL_CHOICE 요청은 추가 스탯 전에 duplicate 반환한다. 레벨 숫자는 이미 XP 단계에서 올린 상태다.
- 재정산은 frozen combatants에서 전투를 다시 계산할 수 있지만 현재 Characters를 그 사본으로 교체하지 않는다. 같은 job.runId→settlementId→experience ID를 사용하고, SupportGrantExperience355~374가 저장된 receipt를 확인해 XP·offer 재생성 전에 반환한다. 현재 레벨·stats·XP·남은 offers가 유지된다. 선택지가 남으면 다시 정산 대기, 해소되면 후속 단계를 진행한다. 다음 claim의 rollback snapshot도 레벨업 후 현재 payload다.
- 독립 원장 확인: CharacterPersistencePolicy root operation FIFO64와 resolved offer FIFO8은 별개다. 일반 레벨업은 NormalizeResolvedOffers만 수행하고 root operation을 추가하지 않으므로 이 순서만으로 XP receipt가 밀려나지 않는다. active-auto XP pin은 없으며 많은 별도 신규 mutation을 섞은 순서는 별도 실제 입력 근거가 필요하다.
- **선정 순서의 덮어쓰기·경험치/offer 중복 가설 기각**, TDD18 1114~1121/1143~1165 계약과 일치, 문서 영향 없음. 게임·테스트 변경0/실행0. 기존 growth_settlement_review_regression62~66의 Policy 대역은 실제 receipt 검증 근거에서 제외했다. Maker/native 저장·RPC·재접속·전체 auto 미실행; 로컬 저장 성공을 실제 측정으로 표현하지 않는다.
- [검토 JSON](../../../Docs/Operations/ReviewEvidence/2026-09-13/auto_levelup_replay_review_20260913.json), `ab4869`/`2026-09-12T23:50:06Z`, 관련17개 지문. 재개 조건은 실제 지원 mutation 순서의 XP receipt 소실, frozen 캐릭터 덮어쓰기 변경, native/저장 반례다. 정체0. 다음 행동 하나는 SupportAcceleratePromotionJob의 job/영수증 결합·실패/완료 재전송이다.

## LEVELUP-COMMIT-RETRY-20260913 — 표준 레벨업 저장 실패·동일 offer 재전송

- 이전 AUTO-LEVELUP-REPLAY는 `046f92`/`2026-09-12T23:52:10Z`에서 Control85행·JSON유효·변경40개·staged없음·diffcheck0·Status prefix 보존을 확인해 종결했다. `b59ffa`의 관련 diff없음 및 기존 기록에서 이번 저장 실패 경계는 별도임을 확인했다.
- GrowthApplication175~233은 현재 Characters 분리 사본을 얻고, 필요한 lifecycle 정규화는 별도 PendingJobs UoW로 먼저 처리한다. 성장 UoW 포착 뒤 GrowthLogic이 stats/ability/offer.result·state/count를 바꾸며, NormalizeResolvedOffers의 과거 완료 offer 삭제까지 같은 Characters 사본에 포함해 ReplaceData한다(126~170). level/XP는 이전 auto checkpoint에서 이미 적용한 값이다.
- 저장 호출은 UoW70~104→DBManager451~456→Coordinator209~239/243~319다. 저장 전 codec/크기 실패는 native 호출 전에 false를 반환한다. false 반환 시 UoW47~55가 성장 전 전체 Characters payload를 복원하고 RestorePayload480~484가 캐시를 무효화하므로 stats·ability·level/XP·offer 상태/count·삭제했던 완료 offer도 함께 돌아온다.
- native 오류/불완전 ACK는 ATOMIC_COMMIT_UNCERTAIN, Coordinator pcall 내부 저장 예외는 SAVE_EXCEPTION으로 manager readiness를 내리고 false를 반환한다. 정상 unwind는 같은 rollback에 도달한다. **메모리 복원을 영속 복원으로 간주하지 않는다**: 이미 저장됐을 가능성이 있어 후속 mutation/자동저장을 막고 새 로드가 필요하다. 엔진 terminal 처리/예외 후 continuation은 실행하지 않았고 무조건 정상 반환한다고 보장하지 않는다.
- 성공 후 동일 offer는 GrowthLogic146~174에서 RESOLVED/SKILL_CHOICE를 추가 stat gain 전에 duplicate로 반환한다. Application은 duplicate에서 게시/Commit하지 않는다. 표준 API의 중복 기준은 Growth로 전달되는 characterId+offerId이며 clientActionId 자체는 전달되지 않는다. 완료 offer가 보존 한도 뒤 정리된 경우 NOT_FOUND로 거절하므로 추가 성장/재소비하지 않는다.
- **검토한 정상 false 반환·성공 replay의 부분복원/중복 가설 기각**, native 불확실 결과와 재로드는 미검증 한계다. 게임·GDD·테스트 변경0/실행0, 문서 영향 없음. 기존 shared-save Status293~308은 인접 과거 근거로만 재사용했다. 독립 검토에서 growth_settlement_review_regression25~114는 ResolveSkillChoice와 Character/UoW 대역이며 Commit 항상성공/Rollback횟수만 확인하므로 이번 실제 payload 복원·예외 증거에서 제외했다.
- [검토 JSON](../../../Docs/Operations/ReviewEvidence/2026-09-13/levelup_commit_retry_review_20260913.json), `a0c875`/`2026-09-12T23:57:03Z`, 관련11개 지문. read-only rg 묶음1회는 HTTP504로 결과가 없었고 재실행/성공판정하지 않았다. 파일 저장은 정상 완료했다. 재개 조건은 실제 false반환 뒤 복원 누락, 완료 offer 추가상승, 관련 guard/저장 변경, native 재접속 반례다. 정체0. 다음 행동 하나는 SupportAcceleratePromotionJob의 job/영수증 결합·실패/완료 재전송이다.

### LEVELUP-COMMIT-RETRY-20260913 — NATIVE_RELOAD_CONTRACT 후속

- 직전 `f5607f`/`2026-09-12T23:59:16Z`는 Control86행·JSON유효·변경41개·staged없음·diffcheck0·Status prefix 보존. 저장 전 실패/메모리 복원은 종결 상태로 두고, 동일 문제의 영속 단위·차단해제·재로드만 추가 조사했다.
- PersistenceDomainData3행은 Characters→CharacterDataComponent/CHARACTERS_TEXT_KEYS_3이다. 레벨·stats·선택지 상태/result/count가 같은 PayloadJson에 포함되고, TextKeyCodec25~121은 하나의 wrapper 문자열만 만든다. Registry294~319가 이 문자열 하나를 values[Characters]로 수집해 Coordinator의 단일 TransactSetAndWait에 넣는다.
- **부분 저장 가설 기각의 새 원문 근거**: 로컬 공식 `Docs/MapleStoryWorldsOfficialDocs/docs/01-basic/p692.md`718~720은 Transact가 모두 성공하지 않으면 모두 실패 처리하고 “요청 이전의 데이터를 유지”한다고 규정한다. `Environment/NativeScripts/Misc/UserDataStorage.d.mlua`100~103과 로컬 API p716도 Dictionary<string,string>/모든 요청 성공 계약에 일치한다. 같은 호출의 일부 key 또는 JSON 내부 stats/offer만 새 값으로 저장되는 모델을 이 계약에 적용하지 않는다.
- 실제 차단/해제: DBManager557~566의 세 flag false와600~606의 published KickUser 요청, Bridge ValidateCaller232~255의 requireLoad 검사. RequestLoad는 flag를 켜거나 bootstrap을 호출하지 않는다. 새 컴포넌트 OnBeginPlay→LoadAndBootstrap179~250/254~350에서 저장을 읽고 codec/migration/Hydrate·검증·필요 저장·run-lock repair·login hooks 후에만 RequestReady=true가 된다.
- 새로 읽은 완료 Characters 값의 RESOLVED/SKILL_CHOICE offer는 기존 pre-stat duplicate, 정리된 완료 offer는 NOT_FOUND로 추가 상승을 막는다. 미저장 이전 값이면 원래 stats와 PENDING이 한 값으로 남아 이후 정상 요청에서 한 번 적용된다. CharacterData.Hydrate10~13/480~497가 저장값과 캐시를 교체하며, current schema migration이 GrowthLogic을 다시 실행하지 않는다. 이 두 분기는 온전한 해당 값이 로드됐다는 조건의 코드 판정이다.
- **native 종단간 순서는 보류**: p692471~486은 TimedOut이 오래 걸린 요청의 오류라는 설명까지만 제공한다. commit취소·완료·반환 뒤 지연 commit과 재접속 read의 선후 관계는 확인한 원문에 없다. 따라서 timeout=무조건미저장 또는 지연commit이 실제MSW에서관측됨으로 쓰지 않는다. 앱의 보수적인 불확정 처리와 공식 보장을 구분한다.
- 재개 조건은 공식 timeout완료/read순서 규정 또는 허용된 native 장애·ACK유실·지연완료/재접속 실행 증거다. 전체 Characters와 동일offer 처리가 요구 조건을 만족하는지 그때 확인한다. 같은 코드 재독으로 이를 해소하지 않는다. 코드/GDD/시험 변경·실행0, Maker/native/KickUser/재접속 미실행, 문서 영향 없음.
- `3d61f6`/`2026-09-13T00:04:45Z`: 기존 JSON followup NATIVE_RELOAD_CONTRACT에 새 관련14개 지문·기존11개 소스 지문 일치와 공식 원문 SHA 인수. 독립 확인 `1f731d` 포함. 정체0. 다음 행동 하나는 승급 가속의 job/영수증 결합·실패/완료 재전송이다.

## 2026-09-13 KST — AUTO-SETTLEMENT-FINAL-RETRY-20260913 최종 저장 후 재전송

- 새 근거 `708620`/`2026-09-13T00:14:16Z`: [검토 JSON](../../../Docs/Operations/ReviewEvidence/2026-09-13/auto_settlement_final_retry_review_20260913.json)에 실제 소스·저장 카탈로그·문서18개 SHA를 저장했다. 앞선 레벨업 native 후속 최종 확인은 `8cc01b`이며, 그 보류를 다시 조사하지 않았다.
- **REJECTED / 선택한 코드·계약 조건**: 최종 자동 정산은 PendingJobs 완료 마커와 보상·XP·fact의 변경된 참여 key를 함께 원자 저장한다. replay archive는 앞선 별도 저장이다. commit 이후 Drain/응답 처리의 실패는 주 정산 UoW를 되돌리지 않으며, 같은 current job 재요청은 SETTLEMENT/COMPLETE 분기에서 주 보상·XP 적용을 건너뛴다.
- 재로드 및 Refresh/Normalize/retention은 current COMPLETE를 보존한다. legacy BLOCKED/DISPATCHED 수리만 CLAIMABLE로 전이한다. 목적 슬롯 충돌 없는 일반 입력에 대한 판정이며, migration179~184의 legacy jobs.AUTO/current AUTO:<squad> 혼합 충돌은 실제 저장본·생성 경로가 확인될 때 재개한다. 이 입력이 현행 경로에서 생긴다고 단정하지 않는다.
- 중복 진입의 meta 정규화·archive 조회·리그 후속까지 모두 무변경이라고 확대하지 않았다. 선택한 주 보상 재지급/완료 마커 소실 가설만 기각했다. native timeout 완료와 재접속 읽기 순서는 기존 보류 유지.
- 게임·테스트·GDD 수정/테스트 실행0. 문서 영향 없음. Maker refresh/typecheck/build/play/logs 및 native 저장·응답 유실·예외·재접속 미실행. 독립 에이전트의 완료 상태 보존 경로 확인을 인수했고 변경·남은 행동은 없다.
- 다음: 후속 지시 우선, 없으면 SupportAcceleratePromotionJob의 job/영수증·비용·실패 재시도 경계. 같은 완료 조건의 반복 분석/재시험은 하지 않는다.


### AUTO-SETTLEMENT-FINAL-RETRY-20260913 — MIXED_LEGACY_JOB_INPUT 후속

- 실제 코드/역사 근거와 corrected probe `54964f`(worker session `2026-09-13-5a4b62b2` T1U), 2026-09-13T00:45:33Z, root검토 `b66243`를 기존 [auto 검토 JSON](../../../Docs/Operations/ReviewEvidence/2026-09-13/auto_settlement_final_retry_review_20260913.json)의 followup에 보존했다. [5입력 probe](../../../Docs/Operations/ReviewEvidence/2026-09-13/auto_mixed_job_migration_probe_20260913.json) SHA `643eab156580efdb4c2536c99c29c6a48a502ebacf7eeecbb9c6c7ec34c093cb`.
- canonical 목적지 충돌은 ID·완료상태 비교 없이 legacy우선. 같은ID current COMPLETE의 job내 XP receipt 소실, 반대방향 legacy COMPLETE 유지, 서로 다른unfinished ID는 currentjob 소실/legacy CLAIMABLE. root Pending receipt는 유지한다.
- jobs.AUTO의 prototype snapshot+canonical 입력은 SQUAD_ID_MIGRATION_CONFLICT/changed=false로 원본 보존/정규화 미실행. legacyonly 대조 정상. 다섯 입력 예외0; Resources/Characters는 실제 Hydrate 후 PayloadJson 전후 관측. facility포트 대체·synthetic XP표식은 명시하고 지급/bootstrap/native 실행으로 확대하지 않았다.
- 2038ca2f는 per-squad writer·legacy삭제 migration·로그인호출/저장을 함께 도입했다. 현재 writer/wholepayload bootstrap에서도 정상forward 혼합생성 경로를 찾지 못했다. 해독 가능한 신형payload를 구버전이 읽는 역행은 조건부 가능하나 실제 배포/피해본 미확인.
- **DEFERRED / 도달성·복구정책**: 실제 mixed저장본+버전/codec/배포경로와 job/보상/archive 보존정책이 재개 조건. 임의winner/병합/환불/archive복원 무수정. 옛 inlinejob은 dispatch archive가 없어 claim실패 가능하나 CLAIMABLE 취소 가능. nestedreceipt소실만으로 중복XP/영구취소불가를 입증하지 않았다.
- 혼합 단위 게임/GDD 수정 없음, 정상완료 재시도/기존 native순서 보류 유지. 초기probe의 다른4번입력/상수flag/실행설명은 실제입력·관측·원문실행으로 정정한 후 인수했다.

## 2026-09-13 KST — PROMOTION-ACCELERATOR-DEADLINE-20260913

- **확정 조건**: 실제 StartJob은 RUNNING+절대완료시각을 저장한다. READY반영은 GetLifecycle/RefreshJob의 별도경로인데 가속RPC·직렬화큐·Application은 선행 refresh하지 않는다. 완료시각과 같거나 지난 fresh요청도 이전 Support는 1장을 차감한 뒤 completeAt을 현재로 바꿨다.
- root 실제 Application/Pending/시설정규화·catalog/Resources/UoW probe `753ef3`에서 deadline offset -1/0은 ticket3→2·uses1·두key저장1회였다. 미래 대조 정상단축. [보고서](../../../Docs/Operations/ReviewEvidence/2026-09-13/promotion_accelerator_deadline_review_20260913.json)에 입력·출력·inline script·소스해시 보존.
- 최소 수정은 PendingJobSupportLogic 차감 전 UTC/완료시각 검사. reacheddeadline은 기존 JOB_NOT_ACCELERATABLE로 거절, 적용된 요청의 job-ID결합/duplicate는 먼저 처리, 정상단축도 같은 admission시각 사용. 기존 치료7행·다른 미커밋 보존.
- [동일 회귀](../../../tools/msw/tests/lifecycle/promotion_accelerator_deadline_regression.py) 수정전 `e234e6` 5methods/11scenarios 중 해당2조건만 실패8.758초 → 수정후 `69accd`/session40170 전체통과8.307초. 미래3경계+각성공재전송, 다른jobID, 저장false 뒤 두payload복원/1회소비, terminal3종/잔액부족 포함. 초기 하네스 Count누락은 fixture수정 후 결함증거에서 제외.
- GDD12 622행에 완료시각 이후 미소비와 영수증 보존 중 동일요청 미소비 명시. GDD본문/관련부록/Architecture/StateMachine/DATA_EDIT_HERE/ASSET_EDIT_HERE 확인, 다른충돌 없음. JSON/entity/clock/catalog/storage/snapshot은 로컬포트. Maker/native/실제RPC시간흐름 미실행.
- **DONE / 엔진 대기**, 정체0. 새코드/계약/반례 없이 같은 회귀 반복하지 않는다. 다음은 scout_instant_ticket 실제 소비경로와 늦은READY/비용경계, 후속지시 우선.

- 최종 무결성 `a90354`: 현재 보고서 source41개/probe12개 SHA 일치, 관련없는 시작dirty37개 보존, Support·GDD12 이번수정의 계산상 역적용으로 시작해시 일치, 기존 auto보고서 본문 bytes 보존, staged없음·diffcheck0·45개 미커밋 확인. 게임 회귀는 통과 이후 재실행하지 않았다.

## 2026-09-13 KST — SCOUT-INSTANT-DEADLINE-20260913

- **발생 조건**: StartJob이 저장한 RUNNING 스카우트의 완료시각이 지났지만 GetLifecycle이 아직 READY를 게시하지 않은 상태. 즉시완료 RPC·인증·요청 큐는 선행 refresh하지 않고 HandleInstantScout는 상태만 보고 티켓을 차감했다. 기존 ClaimJob은 그 뒤 RefreshJob에서 같은 만료 작업을 정상 수령한다. root와 worker-1이 도달 경로·시간만 단축 계약을 확인했다.
- [실제 본문 회귀](../../../tools/msw/tests/lifecycle/scout_instant_deadline_regression.py) 수정전 `89682f`/13184 → `fb9e62`: 4methods/11scenarios 중 deadline -1/0×ticket0/3의4조건 실패7.931초. 잔액이 있으면 불필요한 차감, 없으면 RESOURCE_LOW_scout_instant_ticket로 수령 거절. 처음 실행의 대조군 오류코드 기대값 오기는 정정하고 전후 같은 테스트로 다시 확인했다.
- 최소 수정은 CharacterMetaApplicationLogic.HandleInstantScout의 차감 전 now<completeAt 검사와 동일시각 사용. 만료 작업은 티켓을 쓰지 않고 기존 수령 흐름으로 진행. CLAIMED·READY·용량검사·영수증·UoW 구조는 유지했다.
- 수정후 `a8a7dc`/13001 전체11사례 통과7.613초. 만료4조건은 Resources bytes 그대로 정상 수령/원래 deadline 유지. 미래1ms/1h·READY, 동일작업 성공재전송, 저장false 후6payload복원/재시도, 무기실패·로스터가득참·잔액부족 포함. 통과 이후 재실행 없음.
- App/Pending/Facility claim·refresh/Resources/Characters·Inventory payload/Outbox/UoW는 실제 본문. scout 캐릭터 생성·무기 생성 및 native/entity/JSON/clock/catalog/response/storage 포트는 대역으로 명시. Maker/native/실제RPC큐/확률·아이템 생성 검증은 미실행.
- GDD09 874행만 미소비/기존 수령을 명시. GDD본문·관련부록·Architecture_Guide·StateMachine_Matrix·DATA_EDIT_HERE·ASSET_EDIT_HERE의 관련 서술을 확인했고 다른 충돌 없음. 기존 GDD09 fragment 정정 및 기존 게임 변경 보존.
- [보고서](../../../Docs/Operations/ReviewEvidence/2026-09-13/scout_instant_deadline_review_20260913.json)에 source50 SHA·실행·대역·시작45dirty 기준 저장. **DONE / 엔진 대기**, 정체0. 승급 PASS·혼합 DEFERRED·정상 current auto 재시도 종결은 유지. 다음은 다른 SCOUT job의 동일 operationId 재사용과 비용/receipt 결합 경계(미판정).
- 최종 보존 `ba8303`(2026-09-13T01:14:02Z): source50 SHA 일치, 비대상 시작파일42개·Status 기존 접두 보존, App/GDD09 이번변경만 계산상 역적용해 시작해시 일치. Control93행·미커밋48개·staged없음·diffcheck0·branch/HEAD 유지. 통과한 회귀 재실행 없음.

## 2026-09-13 KST — SCOUT-INSTANT-JOB-BINDING-20260913

- **확정 조건**: 미래 RUNNING 스카우트 A를 즉시완료한 뒤 같은 operationId로 B를 요청. wallet once는 기존 차감 영수증 때문에 OK/mutatedfalse인데 App이 B의 대기를 종료하고 수령까지 저장했다. 전역 요청ID 검사는 형식만, claim 영수증은 각 job 소유다.
- 실제 lv4 카탈로그2슬롯·5시간 입력의 [회귀](../../../tools/msw/tests/lifecycle/scout_instant_job_binding_regression.py) 수정전 `73cd33`/57115에서 4methods/5scenarios 중 tickets1/3의2재사용조건 실패7.587초. 최초 lv1 두job probe의 slot0 상태는 도달성 근거에서 제외, 올바른 슬롯 입력으로 재현했다.
- 최소 수정은 HandleInstantScout의 성공 cost 결과가 mutatedtrue가 아니면 OPERATION_ID_REUSED로 기존rollback 분기에 전달하는3행. 새ledger/schema/migration 없이 기존receipt를 활용. 같은CLAIMED job은 선행반환, 만료/READY 무료수령은 비용블록을 건너뛴다.
- 수정후 `474d8d`/79322 동일5사례 전체통과7.496초. 다른job 거절 때6payload/대기시각/생성수/저장횟수 유지 및 원래job retry; 별도action 각각차감; B무기실패 복원 후재시도; B자연완료무료수령 확인. 기존 시간회귀는 setup/teardown만 사용했고 testmethods 재실행 없음.
- worker-1은 계약 및 제안한 최소가드의 정상경로 호환성을 독립읽기로 확인했다. 같은job 성공은CLAIMED, 정상실패는UoW복원하므로 지원되는 retry를 막는 반례 없음. 정상반환 밖 application예외·native불확실복구·receipt정리 뒤globalID영구성은 검증/보장하지 않는다.
- GDD09 875행에 retainedreceipt의 다른 대기작업 거절, 같은완료재전송/자연완료 보존 명시. 직전 GDD/Architecture/StateMachine/DATA/ASSET의 좁은 문서검토와 unchangedhash를 재사용, 다른충돌없음. 확률·무기생성/네이티브 포트는 대역, Maker/native/실제RPC 미실행.
- [보고서](../../../Docs/Operations/ReviewEvidence/2026-09-13/scout_instant_job_binding_review_20260913.json)에 source52 SHA·전후실행·지원입력·보존기준 기록. **DONE / 엔진 대기**, 정체0. 기존 시간11PASS·승급PASS·혼합DEFERRED·auto종결 유지. 다음은 시설취소환불의 job/receipt/실패재시도 경계(미검토).
- 최종 보존 `888e06`(2026-09-13T01:30:48Z): source52 SHA 일치, 비대상45파일·Status 기존 접두 보존, 새가드3행/GDD09 한 항목만 계산상 역적용해 직전해시 일치. Control95행·미커밋50개·staged없음·diffcheck0·branch/HEAD 유지. 기존 PASS 재실행 없음.

## 2026-09-13 KST — LIFECYCLE-CANCEL-REFUND-BINDING-20260913

- **확정 조건**: 같은clientActionId로서로다른job취소 시 per-job Cancel은성공하지만 action기반refund store key가겹쳐 두번째환불을no-op로만듦. Support는refunded.ok이면CANCELLED를저장한다. worker도wallet전체/gold·stack일부지급누락의소스경로를독립확인.
- 정상lv4 2슬롯SCOUT·환불1ticket의 [동일회귀](../../../tools/msw/tests/lifecycle/lifecycle_cancel_refund_regression.py) 최종5methods/5scenarios: 수정전 `2f5d3b`/13901 → `651700` 재사용/구형receipt경계2실패8.489초, 수정후 `29eb9d`/75836 전체통과8.503초. 처음4사례 뒤 옛clientID=새jobID 호환성대조1사례를추가하고게임수정전5사례재현했다.
- 수정은 SupportCancelLifecycleJob Grant의key1행을 lifecycle-job-refund:<server jobId>로변경. 새접두사는옛클라이언트입력namespace와분리. 같은CANCELLED작업은Grant전에반환하므로이전취소를재지급하지않는다. 취소별환불률/금액·승인정책·스키마변경없음.
- 통과범위: 서로다른2job환불, 같은job의같은/다른request미재지급, savefalse3payload복원/같은ID retry, 구형완료job+옛receipt/다른job환불, 옛clientID JOB_1000과새JOB_1000 충돌방지. 실제 FacilityApp/Pending/CancelJob/Ledger/Resources/UoW, native/entity/JSON/CSV/storage/snapshot대역. gold/stack실지급·Maker/native 미실행.
- GDD02 job별환불/terminal/원자저장항목과 Architecture관련문단을현재계약으로수정. 기존치료GDD02·Architecture다른수정보존. GDD09/12·본문·기술부록·StateMachine·DATA/ASSET 좁은확인/unchangedhash재사용, 다른영향없음.
- [보고서](../../../Docs/Operations/ReviewEvidence/2026-09-13/lifecycle_cancel_refund_review_20260913.json) source39 SHA·전후실행·baseline보존. **DONE / 엔진대기**, 정체0. 과거이미환불누락된CANCELLED저장본복구는실제피해자료/중복없는보상정책필요로DEFERRED; receipt정리로미지급을추정해자동지급하지않음.
- 기존치료·승급·2scout회귀재실행없음, 혼합복구보류/정상auto종결/native순서보류유지. 다음은시설시작요청의다른kind/character와같은action 비용/outerreceipt순서(미검토).
- 최종 보존 `cf7f90`(2026-09-13T01:42:24Z): source39 SHA 일치, 비대상45파일·Status 기존 접두 보존. Support 환불key1행과 문서 두 곳의 이번 변경만 계산상 역적용해 직전해시 일치. 전후 test 동일, Control96행·dirty52개·staged없음·diffcheck0·branch/HEAD 유지, 통과 회귀 재실행 없음.

## 2026-09-13 KST — LIFECYCLE-START-RETAINED-RETRY-20260913

- **기각 / 소스·계약**: 정규화 후 보존된 lifecycle.appliedOps[clientActionId]가 true인 시설 시작 요청은 kind/character를 바꿔도 새 job이나 추가 비용을 만들지 않는다. 유효 규칙은 StartJob의155-156 duplicate → Support318-319 반환이며, job 생성과 비용 처리는 그 뒤다.
- 선행 CharacterMap은 detached copy를 읽고, 규칙 조회는 카탈로그/전달 lifecycle만 다룬다. invalid kind/없는 PROMOTE 대원은 JOB_KIND_INVALID로 먼저 거절될 수 있지만 비용은 없다. EnsureLifecycle의 구형 schema 정규화 저장은 가능하므로 전체 entry 무변경/동일응답 보장으로 확대하지 않는다.
- worker-1도 같은 경로와 선행 side effect를 읽기 전용 확인했다. [보고서](../../../Docs/Operations/ReviewEvidence/2026-09-13/lifecycle_start_retained_retry_review_20260913.json), `a4dbbd` source15 SHA. 게임·테스트·GDD 수정 및 새 테스트 실행 없음, 문서 영향 없음. 기존 치료 회귀를 새 changed-kind 실행 결과로 주장하지 않는다.
- **종결**, 정체0. 다음은 실제 mutation으로 lifecycle 시작 영수증이 정리되고 Resources 비용 영수증은 남는 지원 경로의 도달성/최소 입력. 한도 크기만으로 버그 단정하지 않는다. Maker/native 및 기존 보류·종결 경계 유지.
- 최종 무결성 `7d8e99`(2026-09-13T01:47:51Z): 현재 source15·직전 취소 source39 동일, 이전 Status 접두 보존, Control94행, dirty53/staged없음/diff-check0/branch·HEAD 동일. 재개 `fc4596`에서도 상태53경로와 diff-check0 확인; 테스트 재실행 없음.

재전달된 `SCOUT-INSTANT-DEADLINE-20260913` 지시의 완료 여부만 대조했다. `4b8e11`/`085566`에서 test·harness 동일, 후속 App 요청결합3행을 메모리에서 제거하면 당시 수정 후 SHA가 정확히 재현되고 Support 차이는 취소 환불키1행뿐임을 확인했다. 현재 만료 RUNNING은 차감 블록을 건너뛰며 기존 claim으로 진입한다. 원 보고서의 동일11입력 실행(전 `89682f`4실패/7통과, 후 `a8a7dc`11PASS7.613s)과 대원수령/티켓보존·정상대기·재전송·실패복원 증거를 재사용하며 보고서를 다시 쓰거나 테스트를 반복하지 않았다. GDD09 완료시각 규정과 후속 요청결합 규정 유지, 새 게임·문서 변경 없음. 이는 완료상태 동기화이며 새 코드 검토 진척으로 세지 않는다. 다음 미검토 행동은 Control의 실제 분리 원장 영수증 정리 순서로 유지한다.

## 2026-09-13 KST — LIFECYCLE-START-RETAINED-RETRY-20260913 / EVICTED_START_RECEIPT

- **새 실제 도달성·비용 누락 확인**: 스카우트 시작(뽑기권3→2) 후 실제 교관 배정/해제64회와 같은 시작ID 요청은 JOB_2를 저장하면서 뽑기권2개를 유지했다. 64회 직후 보존된 외부 시작 receipt는 재시도 정규화에서 지워진다. 65회 뒤에는 저장된 lifecycle에서도 사라져 같은 결과가 발생한다.
- 생산자는 UI의 새 GUID 배정/해제→Bridge→App(PendingJobs/Characters UoW)다. 실제 반복 중 Resources bytes 불변을 확인했다. receipt를 직접 삭제하거나 크기만으로 도달성을 추정하지 않았다. ResourceLedger Spend는 잔액을 먼저 검사한 뒤 예전 lifecycle-cost:<action>:wallet receipt의 무차감 성공을 받고, Support가 신규 job을 게시한다.
- 당시 실행 `python -B tools/msw/tests/lifecycle_start_receipt_eviction_probe_20260913.py` (현재 [조사 도구](../../../tools/msw/probes/README.md)): `832cb6`/session13955→`cf3e5e`, 5입력, exit0/Lua오류없음. 다른 대조는 반복0회 기존job/no-save, 65회+새ID 신규job/티켓2→1, 65회+잔액0은 RESOURCE_LOW_scout_ticket/신규job없음. 이것은 결함 관측 실행이며 수정 후 PASS가 아니다.
- probe JSON SHA `0f66ab22dbd38f57c722596c263e11e9a76cf7b81c3acd7bb9953b09ce644f98`; 본문·하네스·입력74 SHA와 5개 actual output 보존. `bc2be9`2026-09-13T02:03:08Z 모두 동일. 실제 App/Pending/Facility/Character정규화/Resources/Ledger/UoW, JSON/entity/CSV/clock/snapshot/native저장 대역. 기존 교관·대원을 전제하며 교관 생성·실제RPC·스카우트 결과 지급은 미실행.
- worker-1은 동일 생산자와 65번째 게시 정리를 독립 소스 확인했다. 파일/테스트 변경 없음, sleeping. 선택적 마지막 git-status 요청은 tool-blocked였고 재시도하지 않아 그 검사 성공으로 기록하지 않는다.
- 기존 보고서에 후속 `EVICTED_START_RECEIPT`를 추가(`184822`), 원래 정규화 후 보존된 영수증 경계의 기각 결론은 유지한다. 게임/GDD 변경 없음; GDD09 신규 스카우트당 뽑기권1개 규정과 현재 결과 충돌. 다음 하나는 서버 jobId 비용결합의 기존저장 호환성·보존중duplicate·저장실패 복원 검토 및 최소 수정/동일입력 검증. 수정 미적용, 정체0.

### 같은 후속의 비용결합 수정·검증 완료

- **최소 수정**: PendingJobSupportLogic 비용 action1행을 `lifecycle-job-cost:<result.job.jobId>`로 변경하고 관련 설명주석을 정정했다. 보존된 lifecycle 시작receipt는 여전히 새job/비용 전에 반환한다. 정리 후 실제 새job을 만드는 기존 경로는 유지하되 각 job의 frozen cost가 고유한 영수증으로 차감된다. 이전 `lifecycle-cost:<action>:<store>`와 새 namespace가 겹치지 않는다.
- 독립 worker 소스 확인: 정상 nextSequence 단조증가, 비용실패/저장실패에서 job·sequence·참여receipt 동시복원, 비용0 RETIRE와 다중store 분류 유지. 실제 새 runtime 검증은 SCOUT에 한정하며 다른 종류를 실행PASS로 확대하지 않는다.
- 같은 `lifecycle_start_cost_binding_regression.py` SHA `d7535b2ada4a6df23df9fee420c75020b552f6ff1ede180668dc1ac07a0230ea`, harness `e599ff4f2b5bf18bc0b6c4a5c429e057c49fc27809ee816c75526e83405b516f`. 전 `2b3855`/4863→`e437b0`: 5methods/7scenarios중 의도4실패(64/65 무차감·실패후retry·legacyreceipt),3통과. 후 `d8f911`/19476, `d5002e`자동완료출력: **7/7PASS**, runner0.238s(하네스초기화 제외). 같은파일로 전후 실행했고 예상 savefalse 로그 외 Lua오류 없음.
- 회귀는 신규job1차감, 보존시duplicate무변경/no-save, 새ID정상차감, 잔액0 tentativejob복원, 저장false때4payload·영수증과 durable대역 복원/재시도1차감, 옛receipt보존을 확인했다. 자연64/65호출 입력은 영수증을 조작하지 않으며 별도legacy 호환fixture만 옛저장형식을 명시한다.
- GDD02 PendingJobs 및 Architecture ledger 설명 각1항목 갱신. `d5002e`의 GDD본문/09/12/17/18·StateMachine·DATA/ASSET 검색에서 추가 현재서술 충돌 없음. 게임기획·비용수치·UI·API/schema 변경 없음. 기존 치료/스카우트/승급/취소 변경·회귀는 보존, 불필요한 재실행 없음.
- 기존 보고서 implementation에 현재86 SHA(`3bccf4`02:11:37Z)·전후 결과·대역·한계 추가, `5aa51b` 저장. 원 probe는 pre 증거로 유지. 처음 worker가 선택적status 차단을 보고했으나 후속에서는 원문 근거를 확인하지 못해 그 주장을 검증에서 제외한다; root의 실제 Git 검사와 구분한다.
- **DONE / 로컬 검증 / 엔진 대기**. 과거 무차감job의 소급정산은 하지 않았으며 실제영향 저장본·복구정책이 있어야 별도재개한다. 다음 하나는 미검토 `SupportUpgradeLifecycleFacility` 비용처리/완료중복 순서. Maker/native/RPC 미실행, 정체0.
- 최종 `989648`02:15:35Z: source86·동일test·비대상49파일·원retained보고서·pre probe·Status접두 보존, dirty57/staged없음/diff-check0/branch·HEAD 동일, Control96행. 소스2개는 의도한 비용키/주석 변경만 역으로 제거하면 이전SHA 일치. 문서 추가전용 hunk를 빈줄로 역변환한 검증기 오류는 `16cd88`에서 수정해 두 문서의 이전SHA 일치를 확인했으며 실제 문서는 재수정하지 않았다.

## 2026-09-13 KST — FACILITY-UPGRADE-RETRY-20260913

- **확정 재현**: 실제 scout1→2(U), SCOUT Start/Cancel32쌍으로 Resources의 U비용receipt가 정리되고 lifecycle U는남는 입력에서 같은U의scout/clinic 재요청이 비용을다시차감하고level을유지했다. 반대입력인 실제교관배정/해제65회 뒤에는 lifecycle U만정리되고비용receipt는남아 다음레벨이무차감상승했다. 원장에직접넘침/삭제를주입하지 않았다. 시작/취소는서버RPC지원이며현재SCOUT UI의취소버튼을가정하지 않는다.
- **최소 수정**: 기존시설·최대레벨검사를유지한뒤 보존된lifecycle U를비용전에반환, 새비용은 `facility-upgrade-cost:<facility>:<current+1>`로구분. 기존원자저장/비용계산/레벨증가본체/API/schema 유지.
- 같은 회귀 SHA `69d3cddb023f34003fdb47da024ffdce6877245b93e0f59d11a9854414f029bd`, 하네스 `e599ff4f2b5bf18bc0b6c4a5c429e057c49fc27809ee816c75526e83405b516f`. 전 `1ee0d6`/session42456→`f221c9`:7methods/8scenarios중의도3실패/5통과. 후 `33130d`/55953→`6cac63`자동완료: **8/8PASS**, runner0.215s(초기화제외). 정상시설별비용·신규단계·잔액부족·잘못된시설·savefalse복원/retry1차감·최대레벨FACILITY_MAX유지 확인.
- 최초 `ce2ce1`/33323→`ad3100`은 CharacterLifecycle 카탈로그대역의 미사용readiness필드누락으로비용검증전에실패해 결함근거에서제외했다. 실제CSV probabilityScale과미사용branch대역을완성했다. 초기최대레벨OK기대는기존FACILITY_MAX보존으로좁혔고, 그 뒤 최종동일회귀 전후쌍만판정에썼다.
- 실제App/Pending/Facility/Character정규화/ResourceLedger/Resources/UoW 실행, JSON/entity/clock/snapshot/CSV/native저장대역 명시. worker-1 독립소스검토는양방향경로와목표레벨키호환성을확인하고기존max검사유지를권고했으며반영했다. 파일·시험변경없이sleeping.
- GDD02 및 Architecture 관련규정각1추가, `6cac63` GDD본문/09/12/17/18/StateMachine/DATA/ASSET 검색추가충돌없음. 테스트·소스·입력89SHA `c3f23b`02:24:49Z를 `facility_upgrade_retry_review_20260913.json`에기록. 기존미커밋/이전회귀보존, UI·비용수치·기획변경없음.
- **DONE / 로컬 검증 / 엔진 대기**. 과거피해복구는실제저장본과정책필요, 소급차감·환불하지않음. 다음하나는은퇴시작의자동미정산대원점유검사. Maker/native/실제RPC 미실행, 정상auto종결/혼합보류유지, 정체0.
- 최종 `6fbaf8`02:29:17Z: 현재source89/동일test/비대상53파일/Status접두 보존, 코드·문서2개 역검증 모두이전SHA일치, Control98행, dirty59/staged없음/diff-check0/branch·HEAD 동일. 새 검사 실패나 추가 회귀 실행 없음.

## 2026-09-13 KST — RETIREMENT-AUTO-OCCUPANCY-20260913 자동 탐험 대원 은퇴 시작

- 조건: 최대레벨·미해결성장없음·runLock빈 대원이 AUTO CLAIMABLE snapshot에 있을 때, 은퇴의 공통 시작 경로가 HEAL 전용 점유검사를 우회했다. GDD02:158 충돌 mutation 금지와 불일치. Claim/PrepareRetirementSnapshot에도 늦은 자동점유검사 없음은 source로 확인했다.
- 최소 수정: PendingJobSupportLogic299-304의 기존 guard에 RETIRE 추가 및 comment1행 수정. 보존 중 lifecycle.appliedOps 재전송 우회, 기존 치료 조건·비용·UoW는 유지했다.
- 같은 회귀5methods/10scenarios: 전 `0bcb7d`/24513→`1bd56a`에서 CURRENCY/FACILITY/RECORD/generic RETIRE의 4의도실패(`auto member retirement accepted: OK`), 나머지6통과. 후 `754836`/84154→`c13613` 자동출력은10/10PASS, runner0.007s(모듈준비제외). test SHA `2ab93518174cca0a031cfc2fc4bec2d46ccb352653cd33d36e4da8b8d36b35fc`.
- 점유 거절 payload4개불변/저장0회, 정상·다른대원·완료auto의 은퇴시작/보존중재전송, savefalse전체복원후1job, 기존수동잠금/최대레벨거절을 확인. 실제 App/Pending/Facility/Character/Resources/Ledger/UoW 및 실제CSV 최대레벨10을 사용했다.
- native JSON/entity/clock/catalogdelivery/snapshot/save는 로컬대역. 최소auto필드는 점유입력이며 전체bootstrap/simulation을 재현하지 않는다. 실제은퇴claim·대원삭제·보상·INSTRUCTOR생성/Maker/native는 미실행.
- worker-1 source독립확인: 유효INSTRUCTOR 및 선행검증통과한 retained시작은 새guard와양립. 기존 FindCharacter/reward/candidate가 duplicate보다 먼저이므로 claim뒤원래시작요청의 CHARACTER_NOT_FOUND 등은 그대로이며 전체entry무조건duplicate를 보장하지 않는다.
- GDD02:159만 치료·은퇴 점유/retained우회로갱신. GDD본문/09/12/17/18/Architecture/StateMachine/DATA/ASSET 관련검색 추가충돌없음. UI/API/schema/밸런스 변경없음.
- [검증 보고서](../../../Docs/Operations/ReviewEvidence/2026-09-13/retirement_auto_occupancy_review_20260913.json): 소스90SHA `cfdffe`02:43:19Z, 보존기준 `180f6d`02:41:27Z. 과거auto+retire공존복구는 실제저장자료·정책확보까지DEFERRED. 다음 별도 미검토 경계는 은퇴claim cleanup/reward receipt/실패복원.
- 최종 `5dd285`02:46:11Z: 소스90/동일test/비대상56파일/Status접두 보존, Support와GDD02의 이번수정만역제거해 이전SHA일치. Control98행, dirty61/staged없음/diffcheck0/HEAD·branch동일. 보고서 SHA `164a2e2fc7615bb0f6fd065271c51dd1a2892fceadcf4dc6b75088ac396d765f`. 추가회귀 재실행없음.

## 2026-09-13 KST — RETIREMENT-CLAIM-RETRY-20260913 완료 은퇴 보상 재지급

- 실제 CURRENCY 은퇴시작/최초수령 후 SCOUT 시작·취소32쌍으로 일반 재화receipt64개를 추가하자 은퇴reward영수증은정리되고 CLAIMED job은보존됐다. 같은job의 같은/새action 재수령이 wallet을다시늘렸다. 직접receipt삭제없는 실제현재경로이며,32는깨끗한fixture기준/서버RPC지원이고 SCOUT UI 취소버튼은없다.
- 최소 수정: SupportClaimLifecycleJob에서 기존duplicate판정을 내부cleanup helper의 boolean grantWalletReward로전달. 완료중복은 wallet만생략하고 기존소대/장비unlink는유지했다. 최초CLAIMED와돈은6domain UoW로저장되며 정상savefalse·Stagefalse는원래READY로복원되어 첫수령재시도가가능하다. 기존comment의 중복지급을통한저장실패복구 설명도현재계약에맞췄다.
- 동일5methods/6scenarios: 전 `6b7ceb`/3201→`ad20e8`의 의도3실패/3통과가 후 `c1e557`/35572→`1e8d7e`자동완료에서6PASS. runner0.332s(준비제외), test SHA `41b080f065acb86a5aa9e92497ee75dab7b348a1e7f9a118b945b3305e197ff8`. 초기022871/95400a의 실제메서드선택누락은 결함증거에서제외했다.
- 즉시중복, 실제영수증정리후중복2종, 최초저장false/사실적재false의6payload복원후1지급, 명시적으로재도입한옛일반소대/장비링크정리유지를검증했다. 옛링크fixture는복구호환대조이며 정상발생경로의증거가아니다.
- 실제 App/Pending/Facility reward/Resources ledger/일반Squad·Inventory/UoW 수행. native JSON/entity/clock/catalogdelivery/storage 및 career NormalizeMeta/Reconcile, 빈specialformation, fact Stage/Drain은명시대역. 전체경력·특수편성·업적통합/Maker/native/RPC실행은미검증. worker-1은 job보존/원자실패복원/수정호환을source로독립확인했고시험·파일변경없음.
- GDD02·Architecture의수령원자성/중복재화억제설명추가. GDD본문/09/17/18/StateMachine/DATA/ASSET 관련검색추가충돌없음. 공개RPC/저장schema/밸런스/UI변경없음.
- [검증 보고서](../../../Docs/Operations/ReviewEvidence/2026-09-13/retirement_claim_retry_review_20260913.json): 소스94SHA `39fab0`02:56:21Z,보존기준 `417a85`02:54:11Z. 과거중복지급또는비정상CLAIMED미지급복구는실제자료·정책필요DEFERRED; bounded영수증부재만으로미지급추론/재지급하지않음. 다음미검토는 승급시작 자동점유/성장상태 경계.

## 2026-09-13 KST — 네트워크 중단 후 호스트 재개·종결 확인

- 사용자 사진은 스카우트 즉시완료 조사 시작 시점이었다. 실제 저장 기록에는 `SCOUT-INSTANT-DEADLINE-20260913`의 로컬 11사례, `SCOUT-INSTANT-JOB-BINDING-20260913`의 로컬 5사례 통과 및 후속 작업이 이미 남아 있다. 현재 `HandleInstantScout`의 남은 시간 검사와 비용 영수증 재사용 거절 분기를 확인했다. 완료 시각이 지난 RUNNING/READY 작업은 티켓 소비 없이 기존 수령 경로를 사용한다.
- 실제 마지막 단위는 `RETIREMENT-CLAIM-RETRY-20260913`이다. 기존 로컬 6사례 통과 뒤 루프 최종 도구 `fba765`가 02:59:25Z에 소스 94개, 비대상 변경 57개, 동일 시험, 기존 Status 접두, 최소 변경 역검증 3개를 확인했다. 보고서의 `final_integrity_pending`도 이미 false였다. Control에 남은 “최종 보존 확인 대기”만 뒤처진 상태였다.
- 호스트에서 03:06:49Z에 보고서의 소스 94개 SHA-256과 현재 파일을 대조해 모두 일치, 비대상 변경 57개도 모두 일치했다. 시험 파일 해시와 기존 Status 접두 보존을 확인했고, branch `feature/ui2` 및 HEAD `2e885139870ca20ec8d9404ab6ffeb6e1a1aae58`, staged 없음, `git diff --check` 통과도 확인했다.
- 이번 호스트 재개에서는 게임 코드·시험을 다시 수정하거나 통과한 시험을 반복하지 않았다. Control의 대기 문구를 완료로 고치고 이 종결 기록을 추가했다. 기획문서에 새 구현 영향은 없다.
- 판정은 **구현·로컬 검증·문서 종결 완료 / 엔진 검증 대기**다. 기존 회귀의 명시적 대역, native 저장·실제 RPC·재접속 및 전체 통합 미검증 범위를 그대로 유지한다. 이번 재개에서 Maker play/실제 저장 검증은 수행하지 않았다.
- 다음 루프는 사진이나 낡은 인계문의 대기 표현만으로 위 스카우트·은퇴 단위를 다시 시작하지 않는다. 새로운 반례 또는 관련 계약 변경이 있을 때만 재개한다. 기존 다음 조사 후보인 승급 시작 자동 점유/성장 상태 경계는 아직 미검토이며, 이번 중단 작업 마무리에서 새로 착수하지 않았다. commit/amend/push/staging/기존 변경 되돌리기 없음.


## 2026-09-13 KST — UNSTAGED-REVIEW-20260913 / LOOP-BATCH-2 사용자 요청 검토 완료

- 시작 시 미스테이지/미추적 63개(게임 소스 8, 기존 문서 9, 작업 계약 1, Python 18, JSON 27)의 의도·현재 구현·기존 재현 근거를 검토했다. branch `feature/ui2`, HEAD `2e885139870ca20ec8d9404ab6ffeb6e1a1aae58`, staged 없음이 기준이다. 앞선 39개 변경 검토와 별개다.
- 게임 동작 15건은 중복 비용·보상, 영수증 정리 후 요청 재사용, 자동 탐험 점유, 완료 시각, 우편/주기 정규화의 결함 수정으로 유지했다. 게임 소스 8개는 시작 원문과 같다. 전역 우편 조회 실패 시 로그인을 막는 운영 영향은 기존 필수 로그인 훅 계약과 일치하며 보고서에 명시했다.
- P2 보완: 조사 probe가 과거 수정 전 JSON을 덮어쓰지 않도록 기본 stdout, 명시적 새 파일 출력, 기존 경로 거절로 변경했다. 실제 CLI 3분기와 역사적 JSON 원문 보존을 확인했다. P3 보완: auto levelup 검토 기록의 resolved-offer FIFO를 대원별이 아니라 모든 대원이 공유하는 루트 `resolvedOfferOrder`로 정정했다. 원래 기각 결론은 유지한다.
- 관련 로컬 회귀 18개 스위트/105 unittest methods 모두 통과. Maker MCP refresh/build/play/logs에서 빌드 Error 0/Warning 15/Info 703, normal Error 0. 실제 주기 초기화 2그룹·우편 정규화 1그룹·은퇴 cleanup 분기 1그룹 통과. 마지막 그룹은 table 대역 3개를 사용했다. 15개 빌드 경고는 이번에 변경되지 않은 5개 소스에 있으며 시작 smoke에는 325ms 성능 경고 1개가 있었다. Maker는 stop 후 편집 모드로 복귀했다.
- 실제 로그의 accountPayloadUnchanged/storageCalls=0은 검증 probe의 범위이며 일반 Play 시작의 IO까지 없었다는 뜻이 아니다. 모든 수정의 실제 RPC·저장 장애·늦은 완료·재접속·다중 계정 경쟁·과거 손상 복구는 미검증이다. 이전 단위의 엔진 대기 전체를 완료로 바꾸지 않는다.
- [완료 보고서](Reviews/2026-09-13/Loop_Unstaged_Change_Review_20260913.md)와 [파일별 판정·실행 증거](../../../Docs/Operations/ReviewEvidence/2026-09-13/loop_unstaged_review_20260913.json)에 상세 근거를 기록했다. 새 게임 변경이 없으므로 기획문서 추가 영향 없음. commit/amend/push/staging/branch 전환/기존 게임 변경 롤백 없음.
- 같은 63개 변경은 새 세션이라는 이유로 다시 검토하지 않는다. 새 관련 diff·구체적인 반례·판정을 뒤집는 실행 근거가 있을 때 해당 부분만 재개한다. 기존 다음 후보인 승급 시작 점유/성장 상태 경계는 이번 사용자 검토에서 착수하지 않았다.

## 2026-09-13 KST — 회귀 테스트·조사 도구·증거 위치 정리 완료

- 사용자 요청으로 이전 커밋의 자료까지 분류했다. 과거 증거 49개(기존 커밋 21개, 미커밋 28개)는 [ReviewEvidence](../../../Docs/Operations/ReviewEvidence/README.md)의 날짜별 폴더로, 관측 Python 1개는 [tools/msw/probes](../../../tools/msw/probes/README.md)로 이동했다. 증거·도구의 이동 전후 원문 SHA-256은 모두 같다. 원본 JSON 내부의 과거 경로·해시·실행 결과는 수정하지 않았으며 색인에서 옛 경로를 현재 위치로 연결한다.
- 테스트 폴더의 검증 코드·실행기·Maker 스니펫 60개와 남은 fixture 12개는 원문·경로를 보존했다. 직접 읽는 전투 로그·기대값과 기존 인벤토리 도구의 관리 스냅샷을 역사적 결과와 구분했다. 관련 문서 7개의 참조를 새 위치로 연결하고 tests/probes 사용 안내를 추가했다. 과거 Status의 실제 실행 명령은 당시 경로라고 표시하고 현재 도구 링크를 덧붙였다.
- 이동한 도구는 프로젝트 밖 작업 디렉터리에서도 5개 관측 입력을 실행했고, 기존 증거 경로 출력은 거절했다. 관련 시설 시작 비용 회귀 5개와 전투 fixture 회귀 통과, 변경한 문서 링크 94개 확인. RootDesk 아래 1,627개 파일의 시작 SHA-256과 현재 값 일치를 확인했다. 전체 회귀 및 Maker를 재실행한 결과로 확대하지 않는다.
- 게임 구현·테스트 판정·과거 검토 결론 변경 없음, 기획문서 영향 없음. 경로 이동이나 이 문서의 링크 갱신에 따른 해시 차이만으로 완료한 검토를 재개하지 않는다. commit/amend/push/staging 없음.

## 2026-09-13 — Operations 보고서 위치 정리

날짜별 보고서 8개를 `Reviews/`로 이동하고 [운영 문서 안내](../../../Docs/Operations/README.md)에 상시 문서·재개 파일·과거 기록의 위치와 중복 기록 방지 기준을 연결했다. 본문 사실과 판정은 유지하며 상대 링크만 정정했다. 이 Status의 누적 내용은 보존하고 오래된 상단 요약을 현재 지시로 오인하지 않게 표시했다. 게임 구현 변경 없음, 기획문서는 부록 18의 보고서 링크만 갱신했다.

## 2026-09-13 — 사용자 지정 Loop 기록 경로 제한

Operations 상위 쓰기를 Contract·Control·Status 세 파일로 제한하는 사용자 지시를 Contract 상단에 추가하고 Control에 연결했다. 추가 산출물은 지정된 Reviews/ReviewEvidence/probes/tests 및 시스템 임시 폴더로 구분한다. Contract는 사용자 지시 변경 시에만 갱신하며, 매 턴 세 문서를 모두 수정하거나 새 보고서를 만들지 않는다. 기존 사용자 원문과 누적 기록을 보존했다. 이 변경은 문서상 작업 규칙이며 앱의 파일 접근 권한을 기술적으로 차단한 것은 아니다.


## 2026-09-13 사용자 요청: 테스트 기능별 폴더 정리 완료

58개 테스트·Maker 스니펫을 tests 아래 8개 기능 폴더로 이동했다. 경로 계산·교차 import·공통 도구 내부 호출·실행 목록·현재 문서 링크를 수정했다. 이동 전후 본문은 경로/import 수정 외 동일하며 Maker 5개는 바이트 동일하다. 전체 호스트 재실행 57/57, 외부 작업 폴더 도구 7/7, 데이터 생성 검사 8개(192 CSV), 이동 파일 문서 링크 67개 확인. 원본 증거·Archive·.ai-bridge는 유지하고 옛 경로는 [테스트 안내](../../../tools/msw/tests/README.md)의 같은 파일명에서 찾는다. Maker 실전 재검증과 게임 소스 변경은 없다. 경로·해시 변경만으로 기존 DONE 판정을 다시 열지 않는다.

재검토: 이동 58개 본문 보존·현재 링크 67개·실행 목록 62개와 모든 선택 모드를 다시 확인했다. 목록에 등록하면 상위/다른 기능 폴더 배치를 허용하던 실행기 검증을 보완했다. 잘못된 폴더·누락·중복·실패 전파·Maker 제외 격리 시험과 도구 7/7 재실행 통과. 직전 전체 호스트 57/57 이후 게임 코드·회귀 본문 변경은 없으며 이번에는 전체 호스트를 다시 반복 실행하지 않았다.

### 2026-09-14 후속 기능 폐지에 따른 해석

위 2026-09-13 승급 가속 회귀와 다음 행동 기록은 당시 소스의 이력이다. 현재는 사용자 요청으로 승급 가속권 사용·판매를 폐지했고 `FacilityJobApplicationLogic.AcceleratePromotionJob`은 `FEATURE_DISABLED`를 반환한다. 예전 가속 경로를 다시 활성화하거나 당시 엔진 대기를 현행 기능의 미완료 구현으로 해석하지 않는다. 스카우트 즉시완료권은 별개로 유지한다.

## 2026-09-14 KST — PROMOTION-AUTO-OCCUPANCY-20260914 승급 시작 점유

- 조건·근거: 만렙/승급 가능·runLockId 빈 대원이 미정산 자동 snapshot에 포함되어도, SupportStartLifecycleJob 가드가 치료·은퇴만 포함해 승급 시작·비용 소비를 허용했다. 상위 RPC/계정 직렬화에는 별도 대원 점유 검사가 없고, 하위 StartJob은 lifecycle.jobs만 검사한다. GDD02 §5.1의 충돌 mutation 금지와 어긋난다.
- 최소 수정: PendingJobSupportLogic의 기존 guard에 PROMOTE 한 조건 추가. 같은 appliedOps 시작 ID 재전송은 기존 예외를 유지한다. 점유 중 비용/작업 생성 거절로 탐험과 승급의 동시 진행을 차단한다. 비용·밸런스·API·any 타입·schema·UI 변경 없음.
- 동일 신규 회귀 SHA `cff12d25992eaf20d5d031ff7ad1176e55004e2134ed44e8e038c49503f50a72`: 전 `97cfe7`은 5개 자동 상태에서 `occupied auto member promotion accepted: OK` 의도 실패, 기타9사례 통과. 후 `f380fb`은 **5methods/14scenarios 통과**. 정상/타 대원/SETTLEMENT·보존된 시작 재전송·저장false 복원 후1차감·기존 성장/수동 잠금·재화 부족 확인.
- 기존 은퇴 점유 회귀5methods/10scenarios도 통과. 치료 회귀는 현행 ClinicSlotPolicyLogic 로드 누락으로 정상 경로10사례가 중단되어, 실제 FirstFree/BuildSlots 로드1행 보완 후6methods/20scenarios 통과(`0d857b`, recording `2026-09-14-d30930c5` T3X·T3Y). assertion 약화·치료 production 변경 없음.
- 목록 검증을 막던 engraving_inheritance 회귀는 시작 HEAD에도 존재한 단독 미등록 파일(`313a93`)이었다. 파일 본문은 유지하고 test_catalog/README에 등록했다. 신규 승급 회귀도 등록; lifecycle --list 정상 종료(13항목). 전체 lifecycle/economy 실행이나 각인 기능 재검증 판정은 아니다.
- 소스/입력78개 전후 SHA는 support1개만 다름(10:16:47Z). [실행·지문 증거](../../../Docs/Operations/ReviewEvidence/2026-09-14/promotion_auto_occupancy_20260914.json)에 환경, 전후 결과, 대역, 원인, 범위, 재개 조건 보존. 초기 fixture의 GOLD 색인/미처리 offer 누락(`850679`)은 수정 전후 근거에서 제외했다.
- 문서: GDD02 §5.1의 점유 설명에 승급 추가. GDD본문·부록·Architecture·StateMachine·Data Markdown 식별자 검색 추가 충돌 없음. Contract는 실제 지시와 같아 유지. Control은 현재 HEAD·결과·다음 행동으로 갱신.
- 한계: 실제 메서드를 Lua5.4로 실행했으며 JSON/Entity/clock/카탈로그 hydration/atomic 저장은 명시 대역이다. **이번 웹 단위의 Maker refresh/build/play/logs·엔진·실제 저장·재접속·전체 live auto/승급 수령 통합은 미실행**. 과거 공존 저장본 복구는 실제 자료·복구 정책 필요로 보류.
- **DONE / 엔진 대기**, 정체0. 독립 검증 `/root/promotion_guard_check`는 상위 가드 부재와 live auto 저장 경계 확인 후 종료, 파일 수정 없음. 다음 하나는 승급 완료의 현재 성장상태/overflowExp 계약·소비 경계 대조이며 시작 점유 재검토는 새 반례·관련 변경만 허용한다. 시작 작업 트리 깨끗함; commit/amend/push/staging/branch 전환/reset/clean 없음.

## 2026-09-14 KST — PROMOTION-OVERFLOW-CLAIM-20260914 승급 초과 XP 이월

- 근거: GDD12:90은 Lv10 초과 XP를 다음 승급 Lv1→2 필요량까지 보관해 승급 직후 적용한다. 실제 SettlementRewardPolicyLogic:394–446이 보관하지만 기존 FacilityJobDomainLogic:278–279가 수령 시 지웠다. 0→1승급 부분139 XP→0, 상한140 XP→Lv1 재현; 나머지3구간도 동일.
- 최소 수정: ClaimJob_HandlePromote에서 overflow를 새 exp로 옮기고, 신규XP0으로 기존 레벨업 변환기를 호출한다. 이미 정산한 슬롯 숙련도를 재지급하지 않으며 승급job namespace로 이전 정산/승급의 Lv2 offer와 분리한다. 기존 CLAIMED 중복 방어와 Characters/PendingJobs UoW 유지. 비용·밸런스·schema·UI 변경 없음.
- 같은 최종 회귀 SHA `e49cc6b62191cdabe161447a6a206c8545babc71d43d3034dabb0507247ec467` 전 `455bed/43eb44`: 이월17실패/기타5통과 → 후 `616f33/0b1e09`: **6methods/22scenarios 통과**. 실제 XP/슬롯숙련도 생산, 4승급×0/부분/상한/상한초과, 같은/다른 claim ID, 저장false/Stagefalse 복원·retry, 미완료 거절, 과거 RESOLVED offer 보존 확인.
- 91개 소스/입력 전후 SHA는 승급 수령 소스1개만 다름(10:37:10Z). [실행·지문 증거](../../../Docs/Operations/ReviewEvidence/2026-09-14/promotion_overflow_claim_20260914.json). 최초 fixture의 미정규화 skillSlots와 JSON 키순서 의존 비교는 수정한 뒤 동일 최종 테스트로 전후 재확인했으며 결함 근거에서 제외했다.
- 문서: GDD 본문·09의 레벨 초기화 요약에 후속 이월을 명시, GDD12에 부분 XP/성장 선택/숙련도 미재지급 설명. Architecture·StateMachine·Data/Asset 편집 안내 추가 영향 없음. tests/lifecycle에 신규 회귀·catalog/README 등록, lifecycle --list 14항목 통과. 기존 공유 start/retire/heal 메서드와 입력은 바뀌지 않아 앞선 결과 재사용.
- 대역/한계: 실제 domain start로 job을 만들고 실제 Application claim/UoW/XP/mastery를 실행했다. 비용 차감은 직전 회귀 범위이며 여기서 재시험하지 않았다. CSV hydration·JSON·Entity·clock·personality 선택·outbox 저장/Drain·atomic 저장은 로컬 대역, 과거 RESOLVED offer는 명시 fixture다. **Maker/엔진/native 저장/재접속/성장 선택 전체 실행은 미검증**.
- **DONE / 엔진 대기**, 정체0. 독립 검증 `/root/promotion_guard_check`는 0XP·offer 소비/보존 호환 확인 완료, 파일 변경 없음. 과거 손실분 복구는 정확한 값과 복구정책 확보 전 보류. 다음 하나: 승급 성격 선택과 성장 선택의 저장 경계. 이전 단위 변경 유지, 금지 Git 작업 없음.

## 2026-09-14 KST — PROMOTION-CHOICE-STATE-20260914 성격 선택 재전송 종결

- 현재 `feature/ui3`/`6b92b8ca396dfda2e19f8cf47a29e220da0a47d0`, 시작 작업 트리 깨끗함(`b5d9df`). 기존 승급 수정은 현재 HEAD에 포함되어 보존. Foundation·scripting·verify·datastorage·Any 11개 기록 해시 일치(`572a63`), 관련 원문만 다시 확인했다.
- 순차 저장 덮어쓰기 가설은 기각: 표준 성격/성장 RPC가 동일 계정 FIFO·RunAccountOperation 아래 현재 Characters 복사본을 변이하고 UoW로 저장한다. 새 근거 없이 이전 LEVELUP-COMMIT 검토를 다시 열거나 정상 성장 코드를 바꾸지 않았다.
- 같은 ID의 확정 결함: 성격 선택 완료 ID O를 `characterMeta.appliedOps`에 저장하지만 HandleResolvePersonality는 조회하지 않았다. 다음 승급은 새 PENDING 후보를 만들고 메타 영수증을 보존하므로 O 재전송이 새 후보를 적용하거나 폐기했다. 같은 Application의 이름/외형 변경은 이미 영수증을 조회한다.
- 최소 수정: 대원 존재 확인 뒤 동일 appliedOps 확인 **3행**을 추가해 선택 변이를 생략한다. 응답은 기존 BuildResponse 경로 유지. 실제 수정 전후 소스·입력96지문 및 상세 한계는 [검증 증거](../../../Docs/Operations/ReviewEvidence/2026-09-14/promotion_choice_state_20260914.json)에만 보존한다.
- 같은 회귀 SHA `4a56ef58a19de858e360545486853b4ecfe470b60b7f19ae8199fc8b31aad829`: 전 `fbc586` 재전송4조합에서 `retained request consumed next promotion choice` 의도한 Lua assertion 실패/기타6통과 → 최종 후 `84bc65` **4methods/10scenarios 통과**. 실제 2회 승급·과거ID 재전송 뒤 새 후보 보존·새ID 정상선택, 즉시중복, 저장false 시 전체 payload/영수증 복원 후 재시도, 이전 성장 상태 보존을 확인했다. 중간 diff에서 발견한 부수 들여쓰기는 원복 후 최종 소스로 재실행했다.
- 문서: GDD09 성격 재정렬 절에 보존 중 완료 요청 재전송 범위1문장 추가. GDD본문·나머지부록·Architecture·StateMachine·관련 DATA_EDIT_HERE/ASSET_EDIT_HERE 추가 충돌 없음. 신규 lifecycle 회귀·catalog/README 등록, lifecycle --list 15항목 정상(전체 suite 실행 아님). Contract 범위 변경 없음.
- 대역/한계: Lua5.4/Python에서 실제 Application·메타 원장·승급 start/claim·UoW·payload 복원을 실행했다. CSV hydration·JSON·Entity/identity/clock·외형 정규화·응답 projection·사실/atomic 저장은 명시 대역. 승급 사이 Lv10 및 이전 성장 결과는 명시 저장 상태 fixture이며 실제 레벨업 전체 실행으로 계산하지 않는다. **Maker refresh/build/play/logs·엔진·native 저장·실제 재접속·응답 snapshot 갱신 미실행**.
- BuildResponse가 별도 RefreshOwner 저장을 할 수 있으므로 효과는 "새 성격 후보를 소비하지 않는다"로 한정한다. 독립 읽기 검증 `/root/personality_boundary_check`가 원인·현재값 보존·실패 복원 및 이 응답 한계를 확인했으며 파일 변경 없음.
- **DONE / 로컬 종결 / 엔진 미검증**, 정체0. 영수증 소실 후 또는 미완료 과거 요청의 세대 결합·과거 성격 복구는 실제 입력/식별·만료 계약/정책 확보 전 보류. 다음 하나는 성격 선택 commit 이후 응답 snapshot 갱신 실패와 재요청 경계 분석. commit/amend/push/staging/branch 전환/reset/clean 미수행, Archive/.ai-bridge·엔진 정의·자동 메타데이터·스킬/설정 변경 없음.
- 최종 보존 검사 `921f25`: 소스·입력96지문 일치, 게임 소스는3행 추가만, Status 이전 본문 보존, 예상8파일만 변경, index 비어 있음, HEAD/branch 유지, diff --check 통과. 독립 최종 읽기에서도 실제 후속 승급 생성·새 요청·실패 복원 회귀 범위가 결함과 일치함을 확인했다(추가 시험 실행 없음).

## 2026-09-14 KST — CHARACTER-META-RESPONSE-REFRESH-20260914 응답 갱신 실패

- 후속 지시대로 Control의 다음 경계만 조사했다. 기존 PROMOTION-CHOICE-STATE는 완료 유지, 현재8파일 변경 보존(`d29c8d`). 새 질문은 성격 선택 저장 성공 뒤 응답용 RefreshOwner 실패가 선택을 되돌리거나 재요청에서 재소비하는지다.
- 새 코드 근거: CharacterMetaApplicationLogic의 HandleResolvePersonality:698–720에서 선택을 저장한 뒤 BuildResponse:396–411→BuildSnapshot:345–350→RefreshOwner:196–239가 별도 UoW를 연다. RefreshOwnerBeginTransaction:122–141은 이미 선택 완료된 현재 Characters/Resources/PendingJobs/ActiveRun을 복사한다. 따라서 두 번째 Commit의 false 복원 기준도 선택 완료 후 payload이며 첫 선택 전 상태가 아니다. BuildResponse는 snapshot 실패를 false/빈 payload로 전달한다.
- 새 실행 `f61f64`(Python stdin, Lua5.4): 실제 BuildResponse·BuildSnapshot·RefreshOwner·현재 선택 Application·승급/UoW를 기존 harness에 연결했다. `appearance_token` 보정으로 두 번째 저장을 실제 발생시킨 뒤 그 저장만 false로 반환했다. 유지/적용 **2사례 모두** 선택1회 저장·응답 SAVE_FAILED·선택/영수증 보존·실패 재요청 시 선택 추가저장 없음·응답 갱신 복구 후 원래 완료 선택 반환을 확인했다. 이전10사례 회귀를 재실행한 것이 아니라 이전 응답 대역 경계를 확장한 별도 관측이다.
- 관측 한계: 실제 JSON/Entity/clock/native 저장, 외형 정규화, ActiveRun 포트와 표시용 DTO/상점·외형 카탈로그 leaf는 대역이다. 두 번째 저장의 확실한 false만 주입했으며 native timeout/불확실 ACK·실제 재접속·RPC scheduling·UI를 실행하지 않았다. 초기 `0f9f4b`는 누락된 표시용 Commerce 포트에서 중단된 관측 준비 오류로 결함/통과 근거에서 제외했다.
- 수신 경로 독립 확인: CharacterMetaLogic:14–21,88–93은 결과를 그대로 bus에 전달한다. CharacterDetailUILogic:718–720은 오류 안내 후 기존 snapshot을 유지하며 자동 성격 재전송/로컬 복원은 없다. 재클릭은 :444–457의 새 GUID 요청이고 동일 서버 RESOLVED 후보를 재소비하지 않는다. 성공(:730–746) 또는 재진입 조회 후 갱신한다. `_GameRequestBridgeComponent`의 메타 응답 수신은 성공 여부와 무관하게 일반 snapshot 캐시를 폐기한다. worker `/root/personality_boundary_check` 읽기만 완료, 변경 없음.
- **REJECTED / 코드·로컬 관측 종결**: 위 실패 경로의 선택 유실·재소비 근거 없음. 실패 안내/이전 후보 표시가 일시적으로 남는다는 사실은 데이터 손실로 확대하지 않는다. 새 코드·테스트 파일·보고서 생성 없음, **문서 영향 없음**. 소스/입력 기준은 기존 [96지문](../../../Docs/Operations/ReviewEvidence/2026-09-14/promotion_choice_state_20260914.json)의 해당 메서드 파일과 현재 HEAD+성격guard3행이다. 다음 재개는 새 false복원/재소비 반례·관련 코드 변경·관측 결함 때만. native 저장/timeout/재접속은 엔진 근거 확보 전 미검증 유지.
- 정체0. 다음 하나: RefreshOwnerProcessExpeditions의 수동/자동 완료 사실을 processedRuns·lastClaimedManualRunId·lastSettledAutoRunIds와 대조해, 저장된 완료 run이 다시 노출될 때 경력/충성도가 재적용되는지 코드·계약으로 판정한다. Status에서 이 경계의 선행 종결 근거는 검색되지 않았다(`dbcfa8`). 금지 Git/Maker 작업 없음.

## 2026-09-14 KST — EXPEDITION-META-REEXPOSURE-20260914 완료 탐험 사실 재노출

- Contract·Control·현행8파일 변경(`504639`)에서 다음 경계를 이어갔다. 수동/자동 완료 저장→메타 반영→응답/조회 재노출을 추적했다. 기존 두 완료 항목을 다시 열지 않았으며 Any 규정·scripting/verify 원문과 기록된 Foundation 제약을 적용했다.
- 생산 근거: ExplorationSettlementApplicationLogic.ApplyManualCharacterMeta:33–46은 lastClaimedManualRunId, ApplyAutoCharacterMeta:77–90은 lastSettledAutoRunIds[job.jobId]를 Characters에 반영한다. ClaimManual:198–205,254–268과 ClaimAuto:472–479,429–443은 보상·메타·완료상태의 참여 도메인을 같은 UoW로 저장한다. 같은 완료 claim은 :213–218/:494–495에서 ResumeAll을 건너뛴다. 이 보상 사슬은 코드 확인이며 이번 실행에서 보상 생성·전체 claim을 재현하지 않았다.
- 처음에는 자동 생산의 jobId 표식과 RefreshOwnerProcessExpeditions:166–170의 AUTO:squad 슬롯 표식 차이를 의심했다. 완료 A를 남기고 B를64회 처리하면 bounded processedRuns에서 A가 빠지고, inline replay를 유지한 합성 입력에서 경력/충성도65→66이 관측됐다(`dab199`). 기존 harness를 확장한 후보 회귀는 전1실패/7통과(`b46706`), 후보guard 후8통과(`edfdb8`)였으나 **아래 최종 저장 단계가 누락되어 현행 결함 증거에서 제외했다**. 준비 단계 누락 오류(b5f1ce/2ce4d2) 역시 판정에 쓰지 않았다.
- 독립 검토의 결정적 정정: 실제 ClaimAutoFinalizeResponse:400–415는 CopyJsonSafe로 응답 job을 복사한 뒤 **저장본 result.replay를 nil로 제거**한다. BuildAutoFacts:339–340은 replay 없는 job에서 nil을 반환한다. SETTLEMENT job/report가 ACK 전 남는다는 사실만으로 경력 사실의 재소비를 주장할 수 없다. 조회 응답에 replay를 붙이는 :403–405도 복사본이며, 현행 소스 검색에서 이를 PendingJobs에 다시 저장하는 경로를 찾지 못했다(`e37fb6`).
- 수정 후보를 제거한 원래 source로 새 관측 **bf956c / 로컬4사례 PASS**: 실제 metadata producer→자동 ClaimAutoFinalizeResponse→UoW→저장 payload 재로드→RefreshOwner2회. 수동/자동 각각 즉시재조회1→1, 최근64이력소실 후65→65로 경력·승리·처치·충성도가 유지되고 추가저장도 없었다. 자동 응답에는 replay가 남고 저장 PendingJobs에는 없음을 함께 단언했다. 수동은 저장된 lastClaimedManualRunId가 같은 완료 사실을 억제한다.
- 범위/대역: 완성된 탐험 입력 fixture이며 start·ACK·시뮬레이션·보상 생성·전체 Claim은 실행하지 않았다. 실제 메타/최근원장·응답 복사/정리·RefreshOwner·UoW를 실행했고 JSON/Entity/clock·이름/외형 정규화·ActiveRun payload·fact 저장/atomic ACK는 명시 대역이다. 수정된 probe의 첫 stdin import 경로 누락(38af97)은 준비 오류이며 bf956c만 최종 실행 근거다. **Maker refresh/build/play/logs·native 저장·RPC·실제 재접속 미실행**.
- **REJECTED / 현행 정상 완료 저장본**, 정체0. inline replay가 포함된 실제 지원 저장본·재부착 저장 경로를 확보하면 같은 ID로 키 불일치를 재개한다. 도달성 근거 없는 guard는 남기지 않았고 이번 신규 테스트파일도 제거했다. 기존 personality guard3행 및8파일 변경 보존. 게임/GDD 최종 추가 변경 없음, **문서 영향 없음**: GDD본문·부록02/09/10/18·Architecture·StateMachine·Data/Asset의 완료당1회/+1 계약과 현행 정상 경로 일치.
- 소스 기준은 이전 [96지문](../../../Docs/Operations/ReviewEvidence/2026-09-14/promotion_choice_state_20260914.json)과 추가6소스 SHA의 bce274이며, 이번 정정 포함 독립 읽기 검증 `/root/personality_boundary_check`는 변경 없이 완료했다. 다음 하나는 자동 완료 ACK 뒤 lastSettledAutoRunIds의 jobId 표식 수명·Characters 저장 크기를 저장제한/실측으로 평가하는 것. 금지 Git 작업과 Archive/.ai-bridge/지침/스킬/설정 변경 없음.

## 2026-09-14 KST — AUTO-META-RECEIPT-LIFETIME-20260914 자동 완료 표식 수명

- 기존8파일·Contract/Control에서 예고한 자동 완료 ACK 경계를 이어갔다. 이전 정상 완료 재노출 기각은 유지한다. FacilityJobApplicationLogic.AcknowledgeAutoExploration은 PendingJobs만 UoW에 넣고, PendingJobComponent는 완료 job을 제거하지만 Characters의 lastSettledAutoRunIds[jobId]를 제거하는 경로는 없었다. 일반 처리 원장의64개 보존과 별개로 표식이 누적된다.
- 새 실행63bf5f: 실제 ApplyAutoCharacterMeta→ClaimAutoFinalizeResponse→UoW→ACK를100회 거친 완성 입력 fixture에서100표식·경력100·충성도100, 논리 Characters는1회1273B→100회15872B. ACK 저장false의 전체payload 복원·retry·duplicate 추가저장 없음도 관측했다.
- 크기근거6b5d22: 한도를 강제하지 않은 저장 응답 대역으로3000회 입력을 누적했을 때 실제 codec storedJson270864B(논리271076B), 실제 BuildByteReport가 Characters 상한262144B로 거절했다. 임의GUID 표식 key/value는 text-key codec 압축 대상이 아니며 WriteAtomicKeysAndWait는 초과값을 native Transact 전에 차단한다. **native에서3000회 성공했거나 첫 실패가3000회라는 뜻은 아니다.**
- 최소수정: CharacterMetaDomainLogic.PruneSettledAutoRunIds25행 + ExplorationSettlementApplicationLogic.ApplyAutoCharacterMeta3행. 현재 PendingJobs의 jobId·legacy 슬롯·schemaVersion은 보존하고, 다음 자동 메타 처리에서 관련 없는 표식만 기존 Characters UoW로 정리한다. 경력·충성도·다른 완료job을 유지하며 ACK에 별도 저장을 추가하지 않는다.
- 신규 lifecycle/auto_meta_receipt_lifetime_regression.py: **전270125 4개 실패 → 후0e4239 4/4 PASS**. 실제 finalize가 replay를 제거한 저장 경로로100회/중복ACK, 다른 소대·legacy 보존, false저장 복원·retry, 실제codec 한도 직전의 유효한 과거 표식 입력을 검사한다. 중간29521은 잘못된 선언 들여쓰기 때문에 ProcessExpedition 로딩 실패; worker가 기존 background 결과를 전달했고 들여쓰기 복원 뒤 최종 통과했다. 터미널 복구만을 위한 동일 작업 재실행은 하지 않았다.
- 독립 읽기 검토 /root/personality_boundary_check는 정리 범위·실제 finalize 포함·UoW 복원·한도 입력의 타당성을 확인했다. 실제codec/BuildByteReport는 실행하지만 atomic 응답/fact 저장·JSON/Entity/clock·일부 정규화/CSV hydration은 대역이다. 전체 WriteAtomicKeysAndWait/native 저장·Maker refresh/build/play/logs·실제 재접속·RPC·전체 시뮬레이션/보상 생성은 미실행.
- **DONE / 로컬 검증 종결·엔진 미검증**, 정체0. 부록02_DB_Table_Spec의 표식 수명과 호출 Application별 UoW 책임을 최신화하고 README/catalog에 등록했다. bd0680의 lifecycle16개 목록은 전체suite 실행이 아니다. 최종e9bb8b에서105지문·기존Status201896B·Control104행·13파일·HEAD/branch·빈index 보존 및 diff --check 통과. 종전96지문 중 이번 helper가 추가된 Domain 한 파일만 의도대로 변경됐다. [실행 근거·105개 source/input/test 지문](../../../Docs/Operations/ReviewEvidence/2026-09-14/auto_meta_receipt_lifetime_20260914.json)에 전후결과·대역·재개조건을 기록했다.
- 다음 하나: 자동 완료 ACK 저장 성공 후 live session 삭제 실패·응답 재시도에서 상태와 고아 세션이 수렴하는지 호출자부터 추적한다. 현재 pending job 삭제/재삽입 계약의 새 변경·실패 저장본·회귀 결함이 없으면 완료 표식 문제를 다시 열지 않는다. 기존8파일 변경과 모든 선행 기록 보존, 금지 Git 작업·Archive/.ai-bridge/지침/스킬/설정 변경 없음.

## 2026-09-14 KST — AUTO-ACK-SESSION-CLEANUP-20260914 ACK 뒤 세션 정리 실패

- Contract·Control·관련diff와 기존13파일을 확인(0b34e1)한 뒤 완료 ACK 저장→live checkpoint 삭제→cache 해제→동일 ACK/후속 요청을 추적했다. 이 단위의 게임 코드·테스트·GDD 변경은 없다.
- **183aa4 / 로컬6사례 PASS**: 정상, Delete false, 첫 청크군만 삭제 실패, cache miss 뒤 Load false, Delete 예외, 삭제 중 재요청 callback. 실제 RequestAcknowledgeAutoExploration→RunRequest FIFO→RunAccountOperation→Application/UoW→DeleteSession→Checkpoint Delete를 실행했다. 모두 PendingJobs 슬롯 삭제가 저장된 뒤 청소에 진입하며 Characters 전체payload·완료표식·경력1이 보존됐다.
- 일반 false는 ACK 성공/cache 해제/2청크 잔존, 부분실패·Loadfalse는1청크 잔존. 같은 ACK는 추가 저장·삭제 없이 성공하고 GetAuto는NONE, 후속 AUTO_LOAD는JOB_NOT_FOUND였다. 삭제 지연 중 들어온 ACK·후속 요청은 실제 FIFO에 머물렀다가 첫 작업 종료 후 실행되어 ACK 저장 횟수1을 유지했다.
- 예외는 실제 coordinator의 ACCOUNT_OPERATION_EXCEPTION→BlockUnsafeSaves로 readiness를 내리고, ACK 응답과 cache 해제를 건너뛰었다. 같은 ACK는LOAD_NOT_READY이며 이미 저장된 PendingJobs/Characters는 유지됐다. 명시적 fresh-load fixture(저장payload복원·cache초기화·readiness복구) 후 같은ACK는중복성공/추가저장없음, 후속AUTO_LOAD는JOB_NOT_FOUND였다. 이것을 실제 재접속·강퇴 검증으로 표시하지 않는다.
- 차단 근거: LiveAuto Execute157–170과 ClaimAuto는 현재 PendingJobs slot/jobId 검증 뒤 LoadSession을 호출한다. 남은cache/checkpoint에서 job을 등록하는 caller는 없다. ACK 재시도에서는 before가없어 삭제를 재시도하지 않으며, 청크 정리 자체가 수렴한 것은 아니다. DB부록02:414의 참조없는checkpoint 자동청소 미구현/복원미사용, 부록18:1322·Architecture153/760의 업무예외 차단 규칙과 일치한다.
- **REJECTED / 게임 상태 재노출·중복 가설**, 정체0. 청소실패 뒤 영속청크 잔존은 기존 미구현 한계로 보존한다. pcall로 cleanup예외만 격리하는 후보나 영속정리queue는 실제장애/복구정책 근거 없이 도입하지 않았다. 재개조건은 canonical job없이 cache를 사용하는 새 caller, 저장/Characters 변동 반례, 실제native cleanup예외 장애 또는 명시적청소·예외복구정책이다. **문서 영향 없음**.
- 범위: 실제 authored 메서드와 완료정산 fixture를 사용했다. 메모리cache/reference·청크삭제대상key, BatchGet/Delete 반환/예외/지연callback, JSON/Entity/clock·catalog admission·응답수집·atomic저장응답·terminal handler는 대역이다. Maker refresh/build/play/logs·native 저장·실제 재접속/RPC scheduling·전체탐험/보상 생성은 미실행. 준비오류b2208d의 RetentionLogic 미로드를 보완한183aa4만 판정 근거다.
- source/input은 이전 [105지문](../../../Docs/Operations/ReviewEvidence/2026-09-14/auto_meta_receipt_lifetime_20260914.json) 및 추가6원문의 SHA-256 실행3cc413, 실행코드는183aa4의 inline기록이다. 최종c3d5c8(12:37UTC)에서105+추가6원문·지침12해시·기존Status205736B·13파일·HEAD/branch·빈index 보존과Control106행·diff --check 통과. 독립 읽기 검증 /root/personality_boundary_check는 cache 소비와 재시도참조 부재를 확인했고 파일 변경 없음. 별도 보고서/테스트를 만들지 않았다. 다음 하나는 자동 탐험 취소의 job제거·입장에너지 환불·live checkpoint 정리와 실패/재시도 경계이며 선행 종결은918fe0에서 검색되지 않았다.

## 2026-09-14 KST — AUTO-SETTLEMENT-ATOMIC-BOUNDARY-20260914 자동 정산 저장 경계

- 사용자 후속에 따라 ACK cleanup의 로컬6사례 기각을 유지하고, PendingJobs와 Characters를 함께 변경하는 ClaimAuto를 선택했다. 시작/취소 Application은 PendingJobs·Resources UoW이며 Characters 직접변경이 없어 이번 대상으로 삼지 않았다. 시작13파일은0e185f에서 보존 확인했다.
- ClaimAuto460–483은 PendingJobs·Resources·Inventory·Characters·RunHistory·GameplayFactOutbox·PlayerCore를 Begin에 등록한다. ResumeAll 하위writer는draft/ReplaceData/RestorePayload만 수행한다. 별도 영속저장은 정산archive의 SetAndWait/큰본문checkpoint이며 정산aggregate 개별저장이 아니다. 이어 Core XP·Pending완료·메타·Outbox Stage 후 UoW.Commit→DBManager→Coordinator가변경키를한 TransactSetAndWait에전달한다.
- **094607 / 로컬5사례 PASS**: archive false, fact Stage false, Transact거절, 전체반영후successKeys부족, 정상완료후중복. 실제 ClaimAuto·ResumeAll/stages·Inventory/Resources/대원XP/부상/이력·메타·UoW·DBManager/SaveCoordinator를 실행했다. 공급한입력에서7키모두같은Transact호출에포함되었고 최종재시도후gold+7·대원XP1·경력1·완료slot/이력이일치했다.
- archive/fact실패는aggregate저장호출0회·전payload복원, Transact명시거절은1회시도후메모리/영속시작값보존. 전체저장+불완전ACK는메모리만시작값으로복원하고영속값은완료상태를유지하며 ATOMIC_COMMIT_UNCERTAIN으로계정을차단했다. fresh-load fixture후같은정산은추가Transact/재보상없이성공했다. 메모리rollback을native저장취소로판정하지않았다.
- **REJECTED / 해당 aggregate 부분저장 가설**, 정체0. UserDataStorage.d.mlua100–103(ae7a59)의서명/성공키계약과현재단일호출을확인했으며 native원자성·timeout·실제재접속은미검증이다. 임의부분반영mock을실제엔진의허용실패로가정하지않았다. BLOCKED_USER_CHOICE의의도적중간저장과성공후Outbox Drain의별도Quest/Achievement/Outbox UoW는이5사례범위밖이다.
- 대역/입력: Claimable job·완료시뮬레이션/cargo양, archive IO, Core XP양,시간refresh,rawpayload수집/codec·PrepareForPersistence,nativeTransact응답,fact Stage/Drain·terminal handler,JSON/Entity/clock·일부catalog. Maker refresh/build/play/logs·전도메인codec·실제저장/재접속·전체시뮬레이션은실행하지않았다. 준비오류1447a7/e36eac의미로드delegate/policy를보완한094607만최종근거다.
- **문서 영향 없음**, 코드·회귀·GDD 수정 없음. 이전105지문과80a2c1의 추가7원문/CSV/API 해시로 기준을 식별한다. 최종631355(12:49UTC)에서105+7지문·지침12해시·기존Status209557B·13파일·HEAD/branch·빈index 보존과Control107행·diff --check 통과. 독립검증 /root/personality_boundary_check는7참여자·별도archive·후행Drain·중간저장 예외를 확인했고 파일 변경 없음. 새 반례/관련 호출 변경/검증 결함만 같은ID 재개 조건이다. 다음 하나는 자동취소 환불 거절/저장 실패 시 slot·에너지·환불영수증 복원과 같은ID 재시도 검증이다.

## 2026-09-14 KST — AUTO-CANCEL-REFUND-BOUNDARY-20260914 자동 취소 환불 경계

- Contract·Control·관련 미커밋 변경을 확인하고 자동 취소를 검토했다. 기존 ACK cleanup/정산 저장 경계 종결은 유지한다. 신규 생성은 Initialize가 liveAuto=true로 바꾼 뒤 job을 등록하며 취소는 AUTO_TAKEOVER_REQUIRED다. GDD10:172–173/TDD18:1496에 명시된 기존 비-live CLAIMABLE·DISPATCHED 호환 입력으로 환불을 시험했다.
- **f54dcd / 로컬6사례 PASS**: 현행 LIVE 거절, 실제 환불 직후 false 주입, Transact 거절, 두 키 저장 후 successKeys 부족, 정상, 이전 DISPATCHED. 실제 ConsumeEnergy가 에너지100→90·소비 영수증을 만들었다. 실제 RPC/FIFO/계정 직렬화→Application/Pending/Refund→UoW→DBManager/SaveCoordinator와 Resources.PrepareForPersistence를 실행했으며 PendingJobs·Resources 두 키가 같은 Transact 호출에 포함됨을 확인했다.
- 환불 후 거절 주입은 slot·에너지·소비/환불/취소 영수증의 시작 payload를 모두 복원하고 저장0회였다. native 거절은1회 시도 후 메모리/영속 시작값을 유지하며 ATOMIC_COMMIT_UNCERTAIN으로 readiness를 차단했다. 두 키는 저장됐지만 응답 키가 부족한 경우 메모리만 복원하고 영속 취소 상태는 유지하면서 같은 차단으로 종료했다.
- 저장본을 다시 읽는 fixture 후 같은 cancel-action 재시도는 slot 없음·energy100·소비 ID에 결합된 환불 매핑·취소 영수증이 일치했다. 성공/불완전ACK 뒤 추가 저장·환불은0회였고, 정상 재시도 뒤 추가 중복도 불변이었다. LIVE는 최초/재로드 후 모두 환불·삭제·저장0회, energy90을 보존했다.
- **REJECTED / 시험 범위의 부분 복원·중복 환불 가설**, 정체0. 환불 거절은 실제 Refund 후 실패를 반환하도록 주입한 스트레스 입력이며 native 오류의 재현이 아니다. JSON/Entity/clock/readiness·CSV catalog 조회, raw payload 수집/codec, native Transact 응답, terminal handler·클라이언트 응답, fresh-load는 대역이다. Maker refresh/build/play/logs·native 원자성/timeout/재접속·실제 codec/byte 한도는 미검증이다.
- 동일 cancel-action 재전송만 시험했다. ORIGINAL_ENERGY_NOT_FOUND를 허용하는 별도 호환 분기, 다른 취소 ID, 오래된 원장 제거는 이번 판정 밖이다. **문서 영향 없음**, 코드·회귀·GDD 변경 없음. 독립 검증 /root/personality_boundary_check는 지원 입력 도달성과 소스/검증 주장의 일치를 확인했으며 파일 변경·별도 시험 없음.
- 기준은 기존105지문과048a88의 추가6개 원문/CSV/API 지문이며 inline 실행 f54dcd를 참조한다. 048a88에서 지침12해시 일치, 기록 갱신 전 Status212895B SHA9654a5c3b4bd2c5bb83e09f024dd7dd7fc37ccf3b765bfc4c80fadf9bc8059c9 확인. 최종 dae67e(13:01UTC)에서105+6지문·지침12해시·Status212895B·13파일·HEAD/branch·빈index 보존, Control108행·diff --check 통과. 다음 하나는 자동 시작의 snapshot 저장/live 초기화 실패 시 소비·job 복원과 같은 시작 ID 재시도 경계다.

## 2026-09-14 KST — AUTO-START-COMMIT-BOUNDARY-20260914 자동 시작 저장 경계

- Contract·Control·관련 소스 diff를 확인했다(e61831, 변경 없음). 취소의 6사례 기각은 bdcf04에서 기록 반영/최종 diff 확인 후 종결 유지했다. 이번 대상은 STANDARD 자동 시작의 소비 성공 이후 실패와 같은 요청의 재로드 재시도다.
- 실제 순서: SupportStart가 새 GUID jobId와 auto-energy:<action> 소비op를 만들고 실제 ConsumeEnergy 호출 → frozen SaveUserJson → Live.Initialize/SaveSession → Pending slot·action bool영수증 반영 → Facility의 PendingJobs·Resources UoW → 공개 PublishSnapshot. Preflight647–648 및 SupportStart114–115의 중복검사는 소비/새job보다 앞이며, 영수증이 없어도 현재slot이 있으면 거절한다.
- **d3d396 / 로컬7사례 PASS**: frozen 저장 false, session 생성 false, checkpoint 저장 false, 최종 Transact 거절, 두 키 저장+successKeys 부족, 공개발행 false, 정상. 실제 RPC/FIFO/계정 직렬화·preflight·시작/등록·Consume/Refund·Live.Initialize/SaveSession/LoadSession·UoW·DBManager/Coordinator·Resources.PrepareForPersistence를 실행했다. 두 변경키가 한 Transact에 포함되고 저장 후 job의 checkpoint/runId 참조가 일치함을 단언했다.
- 선행3실패는 aggregate 저장0회와 두 payload 소비 전 복원, 최종 거절은1회 시도 후 메모리/영속 시작값 보존과 ATOMIC_COMMIT_UNCERTAIN 차단이었다. fresh-load 후 같은 요청은 새 jobId로 성공해 최종 energy90·소비액10·소비/시작 영수증·live RUNNING slot이 일치했다. 소비 메서드가 두 번 실행된 실패/재시도에서도 첫 소비는 복원되어 최종 차감은10이다.
- 두 키 저장+불완전ACK는 영속 시작 상태를 보존하고 메모리만 복원·계정 차단했다. 재로드한 같은 요청에서는 새 GUID/소비/dispatch 저장/live 생성/aggregate 저장이 없었다. 공개발행 false도 이미 확정한 시작을 유지하며 같은 요청에서 재발행하지 않았다. 이후 추가 중복은 모든 시험에서 동일 payload·소비횟수·aggregate 저장횟수를 유지했다.
- **REJECTED / 시험 범위의 중복 소비·slot/영수증 불일치 가설**, 정체0. 게임 입력 생성/자격/전투snapshot·라이벌/맵/frozen/session 생성, catalog·clock/GUID/Entity/JSON/readiness, 빈 archive Cleanup·침공test override, SaveUserJson/checkpoint IO·Query/Publish, raw payload 수집/codec·native Transact 응답·terminal/client 응답·fresh-load는 대역이다. core publicOwnerId는 이미 존재하는 입력이다. Maker refresh/build/play/logs·native 원자성/timeout/실제 재접속·codec/byte 한도·전체 게임 생성은 미검증이다.
- 같은 action/대상과 현재job·시작영수증 보존 조건의 판정이다. 시작 영수증은 jobId가 아닌 bool이며 다른 대상 재사용·장기 소실·PRACTICE·공개발행 예외는 이번 범위 밖이다. duplicate 전 Cleanup이 실행되므로 모든 부수IO가 없다고 일반화하지 않는다. 선행 외부 조각의 잔존은 기존 청소 미구현 한계로 유지한다.
- **문서 영향 없음**, GDD10:122의 에너지10과 TDD18:2016의 dispatch 변경도메인 원자저장에 부합한다. 코드·회귀·GDD 변경 없음. 독립 검증 /root/personality_boundary_check는 식별자·중복가드·IO순서/발행경계를 확인했으며 파일 변경·별도 시험 없음. 준비 오류6276d5/7822fa는 retention 대역 누락으로, 명시적으로 보완한 d3d396만 최종 근거다.
- source/input은 기존105지문·d6253e 추가7지문·8cace7의 ExplorationNumericRuleData 지문으로 식별한다. 기록 전 Status216119B SHA4b3a9c58262b50ec81121969951c19fec74496b998d4e1206e149060ac96bcb4 및 지침12해시 일치를 확인했다. 최종919f52(13:09UTC)에서105+8지문·지침12해시·Status216119B·13파일·HEAD/branch·빈index 보존, Control112행·diff --check 통과. 다음 하나는 live 수동 인계의 PendingJobs·ActiveRun·Characters·League 소유권 저장/재시도다(d10d3c에서 이전 종결 없음).

## 2026-09-14 KST — AUTO-TAKEOVER-COMMIT-BOUNDARY-20260914 live 수동 인계 저장 경계

- Contract·Control·관련diff를 확인(beee27), 시작 결과 기록/최종diff는339ad0으로 종결 유지했다. 현재ActiveRun=NONE이고 미종료 자동run인 일반/리그의 즉시 인계 및 예약 후 마지막전투ACK를 좁혀 검증했다. 기존 시작·정산·취소·ACK는 새 반례 없이 재개하지 않았다.
- **e8463c 즉시12 + 366e5d 예약/ACK12 = 로컬24사례 PASS**. 일반/리그 각각 로드거절·선행보존false·실제Lock후false주입·최종저장거절·모든키저장후응답키부족·정상, 예약저장의거절/불완전ACK/정상, 마지막ACK의Lock/저장거절/불완전ACK를 시험했다.
- 실제 RPC/FIFO/계정직렬화→ManualCommand→Execute/TakeOver/LoadSession/BuildRun/PendingBattle, SetRunLock·ActiveRun.EncodeData/ValidatePayload·UoW·DBManager/Coordinator를 실행했다. 즉시/최종인계의 PendingJobs·ActiveRun·Characters(리그는League추가) 변경키가한Transact에포함됐다. 실패는소유payload복원·확정cache의자동상태보존·checkpoint삭제0회였고, 불확실ACK는기존 ATOMIC_COMMIT_UNCERTAIN 차단으로종료했다.
- 예약은PendingJobs1키만저장하고checkpoint저장은0회다. 실제SaveSession의분리형battlearchive형태입력에서 마지막ACK는추가session저장없이TakeOver로간다. 인계실패뒤예약version2·ack0·미확인전투가보존됐고같은ACK를재시도할수있었다. private session이CopyValue로분리되어공유cache를먼저진행시키지않았다.
- fresh-load후최종상태는자동slot없음·같은runId/squad/owner의transferredFromAuto ActiveRun·대원3명잠금일치, HP31/보급17/cargo gold7·exp3/gauge43/tick12보존이다. Resources/Inventory bytes·진행권4는불변이고추가보상은없다. 리그모드MANUAL/startActionId연결도같이저장됐다. 같은요청복구뒤추가lock/저장/삭제는0회다.
- **REJECTED / 시험범위의부분소유권·중복적용가설**, 정체0. 인계후복구는action영수증이아닌Execute159–166의ActiveRun runId/squad/transferredFromAuto/owner검사다. 정상commit뒤만checkpoint를삭제하며, 불완전ACK의잔존조각은기존청소미구현한계로둔다. 메모리rollback을실제저장취소로해석하지않았다.
- 대역: 시뮬레이션/session/리그입력, checkpoint IO, raw payload수집/codec·nativeTransact응답, JSON/Entity/clock/readiness/버전catalog·clientprojection·terminal/client응답·fresh-load. PRESERVE는실제NONE분기후false, LOCK은실제잠금변경후false주입한스트레스입력이다. Maker refresh/build/play/logs·native원자성/timeout/실제재접속·codec/byte한도·실제전투/리그시즌계산은미검증이다. 실제SaveSession호출은이사례에서0회이며그파일형식만fixture에사용했다.
- 기존CLAIMED의미확인리그결과는PreserveClaimedRunBeforeDispatch553–583에서League단독선행저장이가능하다. 이번NONE입력의인계3/4키를전체항상1회저장으로일반화하지않는다. CLAIMED보존IO·삭제예외·finished자동정산전이는시험밖이며기존선행보존수정을재개하지않았다.
- **문서 영향 없음**, GDD10:170–172·TDD18:1307/1374·Architecture897·StateMachine458–460과일치. 코드·회귀·GDD변경없음. 독립검증 /root/personality_boundary_check는참여자/예약ACK/캐시/Active복구와선행·후행IO를확인했고파일변경·별도시험없음.
- source/input은기존105지문+52ba72추가12지문, 실행은e8463c/366e5d를참조한다. 기록전Status220327B SHAb5e9ff3e6e64a8b21d1124315d6e101245edf553be4666a18759378da783a02f·지침12해시일치확인. 최종0bacfd(13:19UTC)에서105+12지문·지침12해시·Status220327B·13파일·HEAD/branch·빈index 보존, Control114행·diff --check 통과. 다음하나는인계된run의CANCEL_RUN 자격/시작에너지환불경계다. efb92c에기존종결없고이미완료한ABANDON_RUN 보스XP수정은재개하지않는다.

## 2026-09-14 KST — AUTO-TAKEOVER-CANCEL-BOUNDARY-20260914 인계 run의 최초출정 취소 우회

- **DONE / 최소 수정·로컬 검증, 엔진 미실행**. 새 live 자동 출정 직후 수동 인계한 turn0·commandIndex0·trace1·pending NONE run이 CANCEL_RUN의 첫행동 조건을 통과했다. ManualExplorationRunDomainLogic122–154/198–217→CreateFrozenSession718–794→Initialize/즉시TakeOver가 이 입력을 만든다. 인계는 entryEnergyOperationId를 entryChargeOperationId로 옮기므로 실제 자동 입장비가 환불된다.
- 수정 전 d01a44의 실제 RPC→ManualCommand→Cancel→에너지원장/UoW 실행에서 OK·에너지90→100·ActiveRun NONE·잠금3개 해제를 확인했다. GDD10:168–175·12:267–273·17:26–32가 요구하는 신규live의 취소금지와 충돌한다. 리그 진행권 환불 호출은 없으며 회귀에서 해당 payload를 보존했다.
- PlayerRunStateSupportLogic.SupportCancelBeforeFirstAction의 기존 not recoveryDiscard 거절조건에 transferredFromAuto=true를 추가했다. 오류코드 FIRST_ACTION_ALREADY_TAKEN, 최초수동취소, 명시적 layoutRecoveryRequired 복구폐기는 유지했다. 전체 저장흐름·스키마·기획 변경 없음.
- 동일 `tools/msw/tests/exploration/takeover_cancel_regression.py`(SHA8e4785c13bfa20784e10958bd6c59c49520df189d042d5dc7ce0c2d9991257cd)는 a1ec5b에서 정상인계6사례 실패·나머지10통과, 60a8a1에서 **4methods/16사례 PASS**. 실제소스의 RPC/FIFO/직렬화·인계/잠금·취소/환불·UoW/DBManager/Coordinator를 실행한다.
- 정상일반/리그인계×3저장설정은 환불·저장 전에 거절되어 IO에 도달하지 않는다. 최초수동취소3, MANUAL/AUTO의 명시복구6에서는 정상/저장거절/모든키저장후ACK키부족과 fresh-load·같은요청재시도를 확인했다. 환불1회·실패복원·불확실ACK 차단을 유지하며 turn1 수동취소도 거절한다. 허용 duplicate취소는 requiresSave로 3도메인을 다시확인하므로 저장0회를 주장하지 않는다.
- 기존 manual_command_response/live_auto_checkpoint 회귀는 e2380d에서 각 suite를 한 번씩 선택해 **23tests PASS**. exploration catalog 15항목에 신규 core등록을 확인했다(--list는 전체실행 아님). 독립작업자 /root/personality_boundary_check는 최소변경과 실제실패조건·예외보존을 읽기전용 확인했고 파일수정/별도시험은 없다.
- 대역은 JSON/Entity/clock/catalog/readiness/projection·frozen session입력·checkpoint IO·raw payload수집/codec·nativeTransact응답·client응답·fresh-load다. 최초수동은생산자기반fixture로 full Start 미실행; 명시복구시험은turn0입력이다. **Maker refresh/build/play/logs·엔진동작·native원자성/timeout/실제재접속·codec/byte한도는미검증**이다.
- **문서 영향 없음**, 현행 GDD10/12/17이 이미 수정후 동작을 요구한다. 912e55에서 GDD본문/부록·Architecture·StateMachine·관련DATA/ASSET안내의 식별자를 확인했고 충돌 서술이 없어 GDD는 변경하지 않았다. README/catalog에는 회귀 등록만 추가했다.
- [재현·수정전후 결과·132지문](../../../Docs/Operations/ReviewEvidence/2026-09-14/auto_takeover_cancel_20260914.json)에 입력/대역/한계와 원본 실행번호를 저장했다. a8488d에서 기존105지문·Contract를 확인했다. 최종3d8837(13:35UTC)에서 132지문·기존105지문·지침12해시·Contract·기존Status224423B·16파일·HEAD/branch·빈index 보존, Control114행·diff --check 통과. 정체0.
- 다음 하나는 PRACTICE 탐험 정산의 GameplayFactOutbox 생성 경계다. 1f8ada의 기존Status검색에 이 경계종결이 없음을 확인했다. 기존 인계저장·시작·정산·ACK·ABANDON XP 완료는 새 반례 없이 재개하지 않는다.

## 2026-09-14 KST — PRACTICE-SETTLEMENT-FACTS-20260914 연습 정산의 진행도 기록

- **REJECTED / 시험범위 보상 누출·중복 반영 가설**, 코드수정없음. Contract/Control과직전취소변경을확인하고 dfc932의기록후diff를통과했다. 965042 **로컬7사례**, ebc73c **추가필드비교2사례**가새실행근거다.
- 실제 ClaimAuto→SupportSimulateAutoSettleJob→ResumeAll/BuildRewardCargo→인벤토리/재화/대원XP/History→원정대XP→대원메타→Stage/UoW/DBManager/Coordinator→Drain/ApplyFactRecord 실행. 동일완결live session(seed1·보스없음·일반탈출·보존율10000·처치2·광석1)로 STANDARD/PRACTICE를비교했다.
- STANDARD: 메소10000→10100·광석0→1·MAT_SLIME_GEL0→2·대원XP0→7·원정대XP0→10·첫탈출선택생성·오늘/평생탐험fact0→1. PRACTICE: 이경제/XP/선택/fact보상은전부0증가. 양쪽 RunHistory0→1·경력0→1·충성도0→1·처치기록0→2, summary.rewardMode보존이다. 보스없는입력의승리경력 일반1/연습0은실측이며기획이그세부차이를요구한다고주장하지않는다.
- 문서판정: GDD16:584는연습탐험기록표시, GDD09:794–795는활동기록및완료정산마다충성도+1·동일탐험중복제외를명시한다. GDD08:318–329의보상0%상수는경력/충성도제외범위를정의하지않아이기록을임의로제거하지않았다. GDD12:37/271·본문375·StateMachine376의경제/목표/원정대XP제외는각producer가충족한다.
- 두모드×정상/최종저장거절/모든키저장후ACK키부족을시험했다. 거절은메모리/영속시작값보존, 불완전ACK는메모리복원과ATOMIC_COMMIT_UNCERTAIN차단후fresh-load로확정상태복구. 실제로그인 OnAccountLogin→Drain후같은정산재요청과추가중복요청에서자산·기록·경력·충성도·목표는한번만반영되고마지막요청의추가저장은0회다.
- 일반정산7도메인/후행목표3도메인과 빈outbox연습정산5도메인(Characters·Inventory·PendingJobs·Resources·RunHistory)을확인했다. 기존STANDARD fact1건이있는PRACTICE사례에서는해당이전fact만목표0→1·receipt로전환하고이번연습의Stage는0회다. 연습성공후Drain이있으므로목표payload가항상불변이라고일반화하지않는다.
- ebc73c 추가비교: 에너지90및회복시각유지, 연습wallet전체잔액·아이템·Core/Quest/Achievement보존. 정산영수증/dataVersion·누락키의0값·성장빈컨테이너정규화는보상증가가아니다. 초기0b2422/301d32의동일dict단언실패를키별실측으로해석해수정했으며제품결함으로기록하지않았다.
- 실행대역: 완결session/BuildFrozenSimulationResult·replay archive IO·JSON/Entity/clock·catalog hydration·추가랜덤drop없음/성격보너스0·raw payload수집/codec·nativeTransact응답·fresh-load/로그인접속. 실제전투·출정·전체bootstrap/RPC·Maker refresh/build/play/logs·native원자성/timeout/실제재접속·codec/byte한도는미검증이다. e66f77의하네스중첩end복합대입은메모리동등변환, a513cb의fixture catalog alias누락은보완했다; 하네스파일변경없음.
- 독립작업자 /root/personality_boundary_check의읽기검증은1b1926/f16c70/b581d2의history/fact계약과ab0934의경력/충성도문맥을확인했다. **문서 영향 없음**, 코드·회귀·GDD변경없음, 정체0. 최종d7ed48(13:47UTC): 기존132+추가27지문·지침12해시·Contract·기존Status228294B·16파일·HEAD/branch·빈index보존, Control117행·diff --check통과.
- 다음하나는 BLOCKED_INVENTORY 정산의공간확보후재개/원본cargo·영수증·저장실패경계다. 519ee9의기존Status검색에이정산재개경계종결없으며기존분해완료수정은다시열지않는다.

## 2026-09-14 KST — INVENTORY-BLOCKED-SETTLEMENT-20260914 자동 공간부족 정산

- **자동 시험범위 부분·중복 지급 가설 기각 / 로컬8사례 PASS(0e9b11)**. 실제 ClaimAuto→SupportSimulateAutoSettleJob→ResumeAll/BuildRewardCargo→Inventory/Resources/XP/History→CoreXP/메타→Stage/Commit→로그인 Drain을 사용했다. STANDARD5와 꽉 찬 PRACTICE3을 비교했으며 게임 코드·시험 파일 변경 없음.
- 실제 용량 검사 입력은 정원1·기존갑옷1·신규갑옷1이다. 첫/반복 INVENTORY_FULL에서 정규 CLAIMABLE job의9payload 바이트 동일·저장0회, 자산·대원/원정대XP·이력·경력·충성도·영수증 신규반영0이었다. Application303–313이 실패 시도를 rollback하므로 자동은 BLOCKED_INVENTORY를 저장하지 않고 CLAIMABLE/settlement 없음으로 돌아간다.
- 공간 확보는 기존갑옷을 제거한 working copy에 실제 Inventory ReplaceData/UoW Commit을 적용한 대역이며 실제 분해 명령/보상은 실행하지 않았다. 같은 job/settlement ID 재요청은 cargo를 재계산한다. 정상/공간저장거절/공간저장ACK부족/최종저장거절/최종저장ACK부족5사례에서 고정 입력·규칙·선택포트의 cargo JSON 동일을 확인했다.
- 저장거절은 공간 저장 전 또는 정산 전 payload로 복원됐다. 전키 저장후 ACK키 부족은 메모리복원·ATOMIC_COMMIT_UNCERTAIN 차단, durable fresh-load와 실제 OnAccountLogin→Drain 후 재요청으로 복구됐다. 최종 STANDARD는 메소+100·low_ore+1·MAT_SLIME_GEL+2·새갑옷1·대원XP37·원정대XP10·history/경력/충성도 각1·처치2·퀘스트/업적 각1·첫탈출선택, Inventory/경험치/meta/claim receipt 확인. 마지막 동일요청은9payload 동일·추가저장0회.
- PRACTICE 정상/거절/ACK부족3사례는 꽉 찬 기존 Inventory를 유지한 채 완료한다. 신규 경제/아이템/XP/fact 증가0, history/경력/충성도 각1이며 재로드·중복 안전을 확인했다. 에너지는 이번 관측 대상이 아니고 직전 ebc73c를 재사용한다.
- 실제 EquipmentCatalog CSV 파싱·BuildInventoryItem/옵션·AppendEquipmentDrop·RetainDiscreteDrop을 실행하되 선택포트는 ar_recruit_mail(Lv1 ARMOR) 고정이다. StableRewardRoll26–35의 runId/seed/salt 결정성은 별도 코드근거이며 실제 random selector 실행이나 규칙 변경을 사이에 둔 cargo 불변성까지 검증하지 않았다.
- 기존 session/BuildFrozenSimulationResult·archive IO·JSON/Entity/clock·catalog hydration·raw payload/codec·nativeTransact응답·fresh-load 대역을 유지했다. c3bd28 첫 실패는 Pending receipt 위치를 잘못 읽은 probe 오류로 a279cb의 실제 appliedOps.entries 경로에 맞춰 수정했으며 제품 결함이 아니다. Maker refresh/build/play/logs·native 원자성/timeout/실제 재접속·전체bootstrap/RPC·codec/byte한도 미검증.
- **문서 정정**: Docs/StateMachine_Matrix.md49의 낡은 settlement-v6-personality-gold-bonus 설명을 실제 SettlementLogic4/59–75의 settlement-v7-monthly-meso 및 보존율/성격→마나석환전→동결 월정액 메소배수 순서로 최신화했다. 51행은 수동 절의 정확한 cargo 보존/GRANT_INVENTORY 재개 설명이므로 유지했다. e82aa0 diff --check 통과, bbdc48에서 역치환 원본 SHA 일치 및 다른158지문 보존; Matrix 새 SHA af74eeac6466b56a4028be16dad238b927dec4d72a64c8598c257e9c83617d9a.
- source/input은 기존132지문(인계취소 증거JSON)+683938 추가27+bbdc48 Equipment2 지문으로 식별한다. Contract 불변, Status 기존232169B(SHA f7f272ac6570112ed5c51cccc644bba9e9906c9bb91f382e78011400bc94e7ec)를 보존하고 덧붙였다. 독립작업자 /root/personality_boundary_check는 ae6b51/6a6ffc와 원문에서 수동/자동 차이·receipt 선검사를 확인했으며 쓰기/별도 실행 없음. 정체0, 최종 보존 확인 중.
- 다음은 **같은 ID의 수동 저장 중단 분기**다. ClaimManual236–268은 실패한 BLOCKED payload도 commit하므로 저장성공→재로드→공간확보→동일정산의 cargo/version 보존과 GRANT_INVENTORY 재개, 중단/최종 저장 실패·중복1회를 확인한다. 자동 Refresh의 다른 정리 입력까지 저장0회로 일반화하지 않는다.

## 2026-09-14 KST — INVENTORY-BLOCKED-SETTLEMENT-20260914 수동 저장 중단 분기

- **같은 ID 후속 종결 / 부분·중복 지급 가설 기각**, 311a2f에서 실제 ClaimManual로 BLOCKED_INVENTORY 저장본을 생성하고 **52596a 로컬10사례 PASS**. 자동8사례는 재실행하지 않았다. 자동 단위 최종822e51은 17파일·HEAD/branch·빈index·지침12해시·Status232169B 보존 및 diff --check 통과다.
- STANDARD7은 정상·중단저장 거절/ACK부족·공간저장 거절/ACK부족·최종정산 거절/ACK부족이다. 실제 PrepareRunClaim/ResumeAll/CommitRunClaim·잠금/메타·보상/이력·UoW/DBManager/Coordinator·fact Stage/로그인 Drain을 사용했다. 세 명 참가와 FINISHED_ESCAPE 입력, 중단/완료 상태는 실제 ValidatePayload를 통과했다.
- 최초 중단은 ActiveRun만 저장하며 FINISHED_UNCLAIMED·outer/run version7·lastActionId=manual-finish·대원3명 runLockId와 settlement:manual-blocked/cargo를 보존한다. 다른9payload 바이트 동일, 자산/XP/이력/메타/목표 신규반영0. 같은 중단 저장본을 fresh-load한 뒤 재요청했고, 공간확보 후 실제 stage가 GRANT_INVENTORY에서 재개됨을 확인했다.
- 저장된 cargo가 생긴 뒤 BuildRewardCargo를 호출하면 실패하는 감시를 걸어 이후 호출0회를 확인했다. 중단저장 거절 사례만 미저장 cargo를 두 번 만들었고, 다른6 STANDARD 사례는 총1회였다. 공간확보 대역은 기존갑옷 제거 후 실제 Inventory/UoW 저장이며, 실제 분해 명령이나 분해 보상은 실행하지 않았다.
- 거절 시10payload와 durable을 각 저장 직전 값에 비교했다. 전키 저장후 ACK키 부족은 메모리복원·ATOMIC_COMMIT_UNCERTAIN 차단, durable 확인→fresh-load→동일 run/action/expectedVersion7 재요청으로 복구했다. 공간 저장은 Inventory1개, 최종정산7개, 후행목표 Drain3개 도메인으로 분리됐다.
- 최종 일반: 메소+100·low_ore+1·MAT_SLIME_GEL+2·신규갑옷1·원정대XP10·이력1·퀘스트/업적 각1. 대원3명 각각 XP37·경력1·충성도1·처치2 및 잠금해제; ActiveRun/run CLAIMED·version7→8·lastActionId=manual-claim. Inventory/XP/lastClaimedManualRunId/fact receipt를 확인했다. 마지막 동일요청은 version8·duplicate=true·mutated=false·최상위cargo 없음,10payload 바이트 동일·추가저장0회다. 모든 비정상 잔여상태의 duplicate 저장0회로 확대하지 않는다.
- PRACTICE 꽉 찬 인벤토리의 정상/최종저장거절/ACK부족3대조에서도 원래갑옷·경제/XP/목표 증가0을 보존했다. 대원3명의 경력/충성도 각1·이력1·CLAIMED8·잠금해제는 현재 연습 계약이며 재로드/중복에 안전했다.
- 표현 차이는 별도 확인했다. 2a77a7 단언을 좁힌 1a8465는 blocked 재요청에서 JSON 필드 순서만 변화, 내용 차이0을 보였다. 99df10을 좁힌 6c14dc는 완료cargo의 빈 manaSettlement.rows가 없어지는1곳뿐이며 cargo 생성1회다. 실제 EncodeData135–148→CopyJsonSafe16–55의 빈 optional branch 생략 및 소비자1b8c75와 일치한다. 최종 비교는 JSON 순서와 이 빈 rows만 정규화하고 나머지 보상 값/아이템/ID/버전 전체를 비교했다. 키순서 포트 관측을 native 추가저장 결함으로 판단하지 않는다.
- 환경 Python3.13.14/lupa2.6/Lua5.4. 대역은 완결 수동탐험입력/2명 복제 roster·archive IO·JSON/Entity/clock·catalog hydration·ar_recruit_mail 고정 선택·클라이언트 공개투영·공간제거 명령·raw payload/codec·nativeTransact응답·fresh-load다. 실제 출정/전투/분해·Maker refresh/build/play/logs·native원자성/timeout/실제접속·전체bootstrap/RPC·codec/byte한도는 미검증. 실행 명령 길이로 ENAMETOOLONG이 난 호출은 프로그램 실행 전 실패했으며, 사용하지 않는 자동 fixture 정의를 제거한 같은 수동 검증으로 진행했다. f41644의 CSV 이름도 실제 ExplorationNumericRuleData.csv로 정정했다.
- **게임 코드·회귀 변경 없음 / 문서 영향 없음**. 1b8c75와 독립작업자412d13/de10e2/8bf080은 Matrix51의 수동 재개·version·잠금·메타 계약 일치를 확인했다. 직전 Matrix49 사실 정정은 유지한다. source/input 지문3af64e: 기존161 동일 + ExplorationRunQueryLogic.mlua SHA ab4b20bb7d4b3f343bab6cb9d4bb964f409824115ee8f314a5062feb3a394f05; 최종1a03e4(14:11UTC): 총162지문·지침12해시·Contract·기존Status236524B(SHA 7fd6307b1f73b66a3c8670e1295ad9db640a2f43d67c008857aa52b3390f6443)·17파일·HEAD/branch·빈index 보존, Control117행·diff --check 통과. 작업자 쓰기/별도실행 없음, 정체0.
- 다음 하나는 수동 정산의 보상 적용 이후 fact Stage 거절 경계다. 실제 거절 조건을 먼저 확인해 도달 가능한 경우 전체 복원/재요청1회, 불가능하면 코드근거로 판단한다. 062e16에서 해당 종결 기록 없음; 이번 자동8·수동10은 새 반례 없이 재실행하지 않는다.

## 2026-09-14 KST — ACTIVE-RUN-SERIALIZATION-IDENTITY-20260914 표현 차이와 판정

- **조사 범위 false conflict·중복 지급·재개 실패 가설 기각 / e84ca2 로컬4사례 PASS**. 직전 수동10사례 기록·보존 검사는1a03e4/a6161e로 완료됐고 재실행하지 않았다. 기존311a2f의 실제 중단 저장 JSON에 동일bytes/객체키역순/빈 manaSettlement.rows 생략3형태를 적용하고, 표현변경 저장거절1을 추가했다.
- bytes 비교 위치는 UoW.ChangedEntries62와 PayloadCache.Resolve28이다(76ae26/7e4d59). 동일bytes는 cache hit2/miss1·changed0·표현저장0, 키순서/빈rows변형은 각각 hit1/miss2·changed1·표현저장1. 저장대상 선택·memo 재사용의 보수적인 차이는 존재하지만 충돌/중복/재개 판정을 원시문자열에 맡기지는 않았다.
- 실제 ActiveRun CollectPayloadsResult→PayloadCodec/TextKeyCodec→DecodePayloads→HydrateLogical→Hydrate/ValidatePayload를 실행했다. 세형태 모두 current codec cleanCount1·aliasFingerprint1628085858, owner/run/expectedVersion7의 Prepare 성공·version6의 VERSION_CONFLICT였다. 별칭 지문은 AliasCatalog156–175가 별칭순번/이름으로 생성하며 payload지문이 아니다.
- 각형태의 저장된 blocked를 공간확보 후 실제 ClaimManual로 완료하고 codec 재로드/로그인 Drain→같은 요청을 실행했다. 최종관측은 모두 CLAIMED/version8·메소10100·광석1·젤2·신규갑옷1·원정대XP10·이력/퀘스트/업적 각1, 대원3명 각각 XP37·경력1·충성도1·처치2·잠금해제다. 저장된 cargo 재계산0·마지막duplicate 추가저장0, 각형태의10도메인 메모리/저장 일치와 형태간 최종 보상/상태 관측 동일을 확인했다.
- 네 번째 표현저장 거절은 SAVE_FAILED·ATOMIC_COMMIT_UNCERTAIN 계정차단, 시작 raw bytes의 정확한 메모리복원·기존durable 의미보존, 재로드 후version7 준비요청 재수용을 확인했다. 저장거절을 직렬화에 의한 false version conflict로 기록하지 않는다.
- Coordinator17–39는 실행중 플래그와 readiness로 계정을 직렬화한다. 각형태의 실제 RunAccountOperation 내부 비대기 중첩요청은 ACCOUNT_BUSY·callback0회, 해제후 정상진행이었다. 저장 ACK는 SnapshotGenerations/AcknowledgeSaved133–156의 변경세대 비교다. 실제 yield/RPC 경쟁은 이 국소 재진입 시험이 검증하지 않는다.
- 독립작업자 a731d2/207485/ecca41/f31738/4a5085/6e0b01은 서버 시작/명령/취소/정산/전투ACK의 owner/run/action/version/state/battleId 비교를 추적했다. 시작은version→action, 일반명령은action→version, 정산은완료duplicate→version으로 순서가 다르다. layoutFingerprint는 DungeonExplorationRulesSupport479–490의 metadata·startOrder/nodeOrder·노드 의미필드를 정해진 순서로 해시하며 JSON 객체키순서를 사용하지 않는다(MigrateToCurrent267–305).
- 추가 호출부2ff7ca/410000: BridgeComponent.BuildSnapshotDomainStamp87–98은 LoadAttempt+7도메인 변경세대, SessionLogic99–147은 이 stamp로 조회캐시를 무효화한다. 표현저장의 세대증가가 추가 무효화를 유발할 수 있으나 원시bytes 기반의 서버 충돌/중복 판정은 아니다. UI 최적화는 하지 않았다.
- 범위 한계: 이번 빈 manaSettlement.rows 생략은 CopyJsonSafe 및 소비자의 nil/empty 처리로 확인한 특정 사례다. 모든 빈 table 제거·배열 순서·숫자표현 변화에 일반화하지 않는다. codec/replay 크기한도는 bytes를 사용하며 의미동등성만으로 한도통과를 보장하지 않는다. Python3.13.14/lupa2.6/Lua5.4; 입력/JSON/Entity/clock·archive/공간제거/공개투영·catalog hydration·고정장비선택·nativeTransact는 대역, 다른도메인 수집은raw port. **Maker·native원자성/timeout/실제접속·전체bootstrap migration/RPC/yield경쟁·한도경계 미검증**. a99955는 하네스에서 registry 실제메서드 로드 후 빠진 GetStorageKeys/GetDescriptor 대역을 복원한 설정 오류이며 제품수정없음.
- **게임 코드·회귀 변경 없음 / 문서 영향 없음**. 1e142b에서 Architecture138/243/790이 정규화·세대stamp 동작과 일치함을 확인했다. 최종7b12f6(14:21UTC): 기존162+조사소스6=168지문·지침12해시·Contract·Status 기존241631B(SHA197bb2f5a0f0cd6b4fc85acc5840e35f515a819d9989e1b5f476d1974a1217c5)·17파일·HEAD/branch·빈index 보존, Control117행·diff --check 통과. 작업자는 읽기만 수행했고 새산출물 없음, 정체0.
- 다음 미검토 하나는 수동 보상적용 후 fact Stage 거절 경계다. 실제 거절 조건과 전체복원/재요청1회 또는 도달 불가 근거를 확인한다. 이번 표현4사례와 자동8/수동10 완료경계는 새 반례·관련 변경·fixture결함 없이 반복하지 않는다.

### MANUAL-SETTLEMENT-FACT-FAILURE-20260914 — pending 배열 등록 소실 수정 / 수동·자동 검증 완료 (2026-09-14 14:43 UTC)

- 현재 지원 입력의 확정 결함이다. outbox schema1의 pending 배열을 GetData/ValidatePayload는 factId map으로 보정하지만 CreateWorkingCopy는 raw 배열로 읽었다. Stage가 새 문자열 키를 추가한 뒤 Store→CopyJsonSafe가 숫자키 배열만 복사해 새 fact를 버리고도 true를 반환했다. e852a1 실제 ClaimManual은 CLAIMED8·보상/경력완료, 새 manual-clear receipt 없음·goals1(기존 fact만), 재로드duplicate 복구없음을 재현했다.
- 기존 pending이 로그인 전에 모두 처리되면 배열이 치유될 수 있다. 재현은 OBJECTIVES_ENABLED=false의 정상 미처리 분기를 거친 뒤 true로 되돌렸다. Registry HydrateLogical283–284/Collect309–313은 cache검사/raw저장이고 AccountMigration1–75에outbox는없어 강제변환이 보장되지 않는다(작업자316925/446039). 과거 writer·운영 데이터 규모를 가정하지 않는다.
- PlayerGameplayFactOutboxComponent에서 기존 블록을 NormalizeData(table)로 추출해 GetData와 새로JSONDecode한 CreateWorkingCopy에같이적용했다(+7/-1). sharedcache/draft분리·원본bytes·일반map·receipt·기존 중복factId 정책 유지. Stage/Drain·CopyJsonSafe 자체는변경없음. 독립검토0f66c9에서반례없음.
- 새 economy/fact_outbox_working_copy_regression.py는 기존cyclefixture를재사용하며 실제 Stage/Drain/목표계산·UoW/CopyJsonSafe를실행한다. 수정전8b6f3f는4tests중배열관련5Lua assertion errors·맵warm/cold통과; assertBothPending은 이후 기존fact의배열존재를읽기정규화로판정하도록 메시지를정확화했다. 수정후b1477e 및후속요청2191c1에서 **4tests/7조합 PASS**: 배열/맵×warm/cold, source/drain거절·재로드/retry, flagoff로그인, 캐시분리/누락collection.
- 수정전 a8a586 및수정후 **69218a 실패7사례 PASS**: 사전outbox부재, 보상/경력/잠금해제 뒤Stage lookup거절, source저장거절/저장후ACK누락, 후행Drain거절/저장후ACK누락, PRACTICE Stage미호출. 실제 Stage거절은 잠시GetComponent lookup을숨긴대역이며 정상컴포넌트가자연히사라졌다는관측은아니다.
- 후속지시의 인접경계는 **실제 ClaimManual12사례 1e5df8·ClaimAuto12사례81239a PASS**로확인했다. 배열/맵 각각정상·Stage거절·source거절/ACK누락·Drain거절/ACK누락. source거절은모든참여메모리/기존durable복원, source ACK누락은durable완료상태+old/new pending후재로드; Drain거절은정산완료유지+목표미적용/pending유지, Drain ACK누락은durable receipt/목표완료후재로드했다.
- 수동/자동 최종 goals2와 old/new receipt가모두남고, 수동CLAIMED8·자동SETTLEMENT, gold10100/low_ore1/MAT_SLIME_GEL2/갑옷1/CoreXP10/history1, 대원당XP37/경력1/충성도1/처치2다. 수동은대원3명잠금해제, 자동은기존완료fixture대원1명이다. 최종같은요청은추가보상/fact/저장0·메모리/durable일치. source실패후로그인Drain이이전fact를먼저적용하는것은새정산fact중복이아니다.
- 추가수동407a76은 배열직접Claim과flagoff로그인후Claim2경로에서동일보존을확인했다. 관련기존 objective_claim_cache_regression3tests 및 economy --list등록검사도2191c1/session37002 최종exit0. 기존 README/catalog 변경에이번항목한개씩만추가했음을기존bytes해시복원검사로확인했다.
- 실행근거·172소스/입력/검증지문은 [manual_fact_outbox_20260914.json](../../../Docs/Operations/ReviewEvidence/2026-09-14/manual_fact_outbox_20260914.json). Python3.13.14/lupa2.6/Lua5.4. JSON/Entity/clock/catalog hydration·raw도메인수집·nativeTransact응답/durable메모리·재로드·완료수동/liveauto/frozen결과·archive/공간제거/공개투영·고정장비선택은대역이다. **Maker refresh/build/play/logs·native저장원자성/timeout/실제재접속·전체bootstrap/RPC는미실행**이며로컬PASS를엔진PASS로쓰지않는다.
- 문서 영향 없음: d86ffb/21acc8에서 GDD본문/부록02·18/Architecture740·851/StateMachine/관련DATA_EDIT_HERE·ASSET_EDIT_HERE의충돌서술없음. 기존설계의동일저장단위fact·중복제외를복원한수정이다. 과거소실fact의일괄보상은원자료/정책없이추가하지않았다.
- 8efcf1(14:43UTC):172지문·지침12해시·Contract·Status기존246604B SHA c74c7cd6266dca6b6a983caeb3e3d5a67adf309fb4c57f429d122965c2dd830e·기존17변경/현재20파일·HEAD/branch/빈index·diff --check보존확인. 786842의보존검사첫실패는PowerShell stdin의한글비교문자손실이었고Unicode escape로비교식만보정해통과; 파일내용추가변경없음. 기록저장후999c59에서도동일보존·Control117행·Status1002행·diff --check를확인했다.
- 검증도구오류는제품결함과분리했다. 긴cmds일괄호출ENAMETOOLONG은실행전거절되어단독69218a로완료했고, 자동probe07194c는문자열결합개행누락을고친뒤81239a에서완료했다. 명령복구를위한프로젝트임시파일이나Maker대체경로는만들지않았다.
- 이문제 **종결 / 엔진미검증**, 정체0. 작업자는읽기검토만수행·산출물/남은행동없음. 재개조건은관련코드변경·새반례·fixture검증결함. 다음미검토경계는일부fact처리불가상태의Drain순서·영수증/재시도이며이번수동/자동배열검증을반복하지않는다.

### FACT-OUTBOX-DRAIN-SET-BOUNDARY-20260914 — ACK·부분 제거·receipt 정리 비교 / 추가 수정 없음 (2026-09-14 14:50 UTC)

- 직전 Stage 배열 소실은 종결 상태로 유지했다. 작업자3719ee/f0f80f/99c716의 직접쓰기·호출자 검색에서 outbox Store는 Stage26·Drain82 두 곳뿐이었다. ACK와 pending 제거(Drain63–70), receipt256개 정리(74–80), 3도메인 후행 저장(82–86)은 모두 Drain에 모여 있고 Append/StageLifecycle은 Stage에 위임한다. 별도 cleanup/압축 handler는 찾지 못했다.
- **7b2951 실제 Drain 로컬4사례 PASS**: 배열/맵×기존receipt260개 유/무. 과거/현재/미래2개 fact의 입력순서를 바꿔도 발생시각 순 적용목록과 모든 단계의 전체 pending/receipt 집합이 일치했다. 첫 저장거절에서 Quest·Achievement·Outbox의 raw bytes 및 durable 원본 복원, 재로드 재시도에서 과거/현재만 ACK·제거하고 미래2개는 보존했다.
- 같은 시각 재호출은 목표 증가 없이 미래2개 유지, +1500ms에1개·추가1000ms에0개로 줄었다. 오늘/평생 누적은3/3→4/6→7/9→11/13, 각 fact의 추가 성공은 한 번씩이었다. 마지막 empty pending 호출은 저장/적용0. 기존 receipt260개는 새 ACK2개를 포함해 오래된6개 제거·최근256개 보존이며 후속 ACK도256개를 유지했다. timestamp 동률에 대한 특정ID 보존 정책은 현재 정렬에 없어 시험 주장에 포함하지 않았다.
- **d1392e 로컬2사례 PASS**: 오늘 이미 반영된 LOGIN은 ApplyFactRecord206의 true 조기반환으로 출석1을 유지하면서 outbox receipt/제거만 처리했고, 미래 DUNGEON_CLEAR는 남겼다가 시각진행 후3→4로 적용했다. 배열/맵 및 저장거절→원본복원→재로드 결과가 동일했다.
- 경계 확인: pending이 비어 있는 receipt-only262개 입력은 Drain45–47에서 저장/압축 없이 반환했다. pending과receipt 동일ID 중첩은65행에서 적용만 건너뛰고 pending을 즉시 삭제하지 않는다. 현행 Stage·성공한 원자 Drain이 이런 입력을 새로 만드는 경로는 찾지 못했으므로 임의 입력의 잔존을 실제 결함으로 단정하거나 cleanup을 추가하지 않았다.
- 기존 fact_outbox_working_copy_regression의 setup만 재사용했으며 완료된 회귀 suite는 다시 실행하지 않았다. authored outbox/CopyJsonSafe/UoW/목표 계산 실행, JSON·Entity·clock/catalog hydration·원자저장·재로드는 로컬 대역이다. **Maker refresh/build/play/logs·native 저장원자성/실제접속/RPC·전체 bootstrap은 미실행**. 두 입력의 전체 집합은 Python에서 비교하고 stdout에는 집합 개수/범위만 축약했다.
- **코드·새 테스트·별도 보고서/증거파일 변경 없음 / 문서 영향 없음**. edb4bf에서 기존172지문과 증거JSON SHA580589a2a796a62382ac8abf10a6b04d912ef03a546946428bede62d7fe03c79가 그대로임을 확인했다. Status 기존252206B SHA d09ea5c238f3b070d3a3b0d5ac82781282cbc40dc1ece55772c70441db4a84d8를 보존 기준으로 사용한다. 최종 fc7a31(14:52UTC)에서 지문172·지침12·Contract/증거/Status 원문·기존20파일·HEAD/branch·빈index·diff --check 보존과 Control116행을 확인했다.
- 이번 조사 경계는 **기각/종결**, 정체0. 작업자는 읽기 검증만 완료했고 산출물·남은행동 없다. 다음 하나는 pending/receipt 동일ID 중첩 또는 receipt-only 초과 입력의 현행 로드·복구 도달성이다. 구체 생성 경로나 실제 저장본 없이 정상 producer에 추측성 정리를 추가하지 않는다.

### FACT-OUTBOX-DRAIN-SET-BOUNDARY-20260914 / INPUT_REACHABILITY — 정상 생성·복구 병합 가설 기각 (2026-09-14 14:57 UTC)

- 후속 메시지가 미완료로 지칭한 출석ACK·빈pending·저장거절/재로드는 직전 d1392e에서 배열/맵 각각 확인된 경계다. fa2875의 관련172지문 동일 확인으로 그 결과를 재사용했으며 같은 시험이나 직전 Stage 결함을 다시 재현하지 않았다. 이번 새 진척은 Control에 있던 중첩·receipt-only 초과 입력의 생성/복구 도달성 추적이다.
- 정상 입력에서 Stage12–13은 pending 또는 receipt에 이미 있는 ID를 추가하지 않고, Drain67–68은 같은 working payload 안에 receipt를 넣으며 pending을 지운다. receipt 정리는 개수를 줄인다. UoW.Begin37–40/rollback49–52는 전체 PayloadJson을 캡처·복원하므로 각 집합을 서로 다른 시점에서 따로 가져오지 않는다. 이 애플리케이션 불변조건은 native 저장의 snapshot 일관성 판정이 아니다.
- generic 경로의 새 근거7cef88/1d22bc: MasterDataValue.ReadStoragePages93은 저장키별 value 전체 대입, BootstrapWriteBatch.LoadBootstrapStoragePayloads95–120은 현재 소유자 요청키가 모두 없을 때만 legacy payload map 전체 선택, batch.Stage48–60은 같은키 최신value 전체교체다. DBManager155–169의 expansion은 누락키만 추가하고 기존outbox는 합성하지 않는다.
- Registry.HydrateLogical267–284/Collect309–317은 선택된 outbox JSON 전체를 전달한다. PASS_THROUGH codec Encode70–72/Decode95–109는 raw문자열을 그대로 사용하고 비호환 wrapper145–146은 거절한다. AccountMigration7–28/46–72는 다른6domain만 처리, DBManager211–220 재시도는 새batch·새조회이며 pending/receipt 부분 재사용 없음.
- root의 fc1fb3/a1acd8 및 OperatorCommandLogic118–140/255–278 원문 확인에서 운영 명령은 허용된 ServerHandlers만 실행하고 outbox 직접편집 handler가 없었다. AccountInitialization54–57/83도 빈 기본payload 생성이다. 335771의 잘못 추정한 Operations/SharedOperations 검색경로는 실제 노출된 Operator로 바로잡았으며 이 도구오류를 접근 제한이나 제품결함으로 취급하지 않았다.
- 판정: **현재 정상 producer·generic 복구가 pending/receipt 중첩이나 receipt-only256개 초과를 새로 만드는 가설 기각**. 이미 존재하는 비정상 저장본을 validator가 받아들일 가능성은 별개다. 실제 저장본·생성 버전/출처·지원 복구 정책이 확보될 때만 같은 ID에서 재개하며, 임의 fixture만으로 cleanup이나 과거보상을 추가하지 않는다.
- fa2875의 추가3 SHA-256: Operator/Application/OperatorCommandLogic.mlua `843b3c5d27705bdeeaf8c60a41efb291439a2436d3bc23bd87b4dcf4512ba301`; Operator/Catalog/OperatorCatalogLogic.mlua `06c199b15402c843cf8b90852e47bd8d4a438b76d10a69744296675d93afaa18`; Player/Application/AccountInitializationLogic.mlua `267b34f112e5e3c75ee9d4d54d718c2d2bab2bf2c9ee4f4e142c6e2f87f78423` (모두 RootDesk/MyDesk 기준). 존재하지 않는 PersistenceBootstrapLoadLogic 이름은 지문에 포함하지 않으며 실제 메서드 소유자는 기존 BootstrapWriteBatchLogic이다.
- **코드·테스트·별도 산출물 변경 없음 / 문서 영향 없음**. Status 기존255880B SHA edd7920a9ae773e0a4fc4d7423301445288e5ef116f1b4fadb56b1643e944f99 보존 기준. 작업자는 읽기만 수행·산출물/남은행동 없음, 정체0. Maker refresh/build/play/logs·native저장/실제접속/동시RPC는 미실행이다. 최종4ee5ac에서175지문·지침12·Contract/증거/기존Status·20파일·HEAD/branch·빈index·diff --check를 확인했고 Control은116행이다.
- 다음 하나는 독립 Append 저장거절 뒤 로그인 hook/목표조회 호출자의 실패 전달·readiness 유지다. 완료한 source UoW·배열/맵·ACK/receipt정리 결과는 새 반례나 관련 변경 없이는 재실행하지 않는다.


## 2026-09-15 KST — UNSTAGED-REVIEW-20260915 사용자 요청에 따른 Loop 변경 감사

- Loop 중단 확인. feature/ui3 / 6b92b8ca396dfda2e19f8cf47a29e220da0a47d0 및 기존20파일을 보존해 검토했다. 게임4수정의 필요성·호출/저장경계·설계 일치를 확인해 유지, 롤백0.
- 보완1건: scout_instant_deadline_regression.py의 선택 로딩에 실제 outbox.NormalizeData를 추가. 이를 공유하는 스카우트2파일은 HEAD 통과 → 기존변경에서 nil method 실패 → 보완 후8tests 통과. assertion·게임동작 변경 없음.
- 신규4파일16tests 통과, HEAD 대조 시 네 결함 재현. core 최초41/45파일(289tests), 관련2파일 수정후 재실행 통과로 최종43/45 확인. HEAD에도 동일한 요청예외문자열 숨김/폐지된 승급가속 기대 실패2파일은 이번회귀와 구분했다.
- Maker refresh Build Error0·기존과동일한 Warning16. normal에 이번diff밖의 monthly-support-contract.sprite LEA-3021이 발생해 Play/native저장/실제재접속 검증은 완료하지 않았다.
- [검토 보고서](Reviews/2026-09-15/Unstaged_Change_Review_20260915.md) · [근거](../../../Docs/Operations/ReviewEvidence/2026-09-15/unstaged_change_review_20260915.json). 감사 종결, Loop는 꺼진 상태. 이전 완료·기각 기록과 Contract는 보존한다. 게임 기획/설계 추가 문서 영향 없음.

### FACT-APPEND-CALLER-READINESS-20260915 — 출석 저장 차단 뒤 목표 조회의 성공 응답 수정 (2026-09-15 11:56 UTC)

- 재개 기준: feature/ui3 / `586f9cafd76a47c711dec1e42595803102bd21b6`, 시작 tracked/untracked 변경0·빈index(`abb833`). Contract와 Control의 기존 다음 후보를 인수했으며 완료된 outbox 배열/Drain 집합·복구 생성 경계는 재실행하지 않았다. AGENTS·Foundation·scripting/verify/datastorage·Any 11개 해시는 기존 Control과 동일했다. 사용자 재개 예외로 Foundation을 복원하고 수정에 필요한 scripting/Any/검증 규칙 및 Entity.d.mlua:GetComponent 원문을 확인했다.
- 발생 조건: GetObjectives의 최초 인증 이후 OnAccountLogin→Append 저장 오류/불완전ACK/저장예외로 BlockUnsafeSaves가 계정을 차단했는데, 같은 조회는 BuildSnapshot을 계속 호출하고 OK를 만들었다. DispatchRead는 최초 인증만 확인하고 결과를 그대로 전달한다. 이후 RPC·DB저장은 기존 readiness 보호로 차단되므로 데이터 손실·추가 영속쓰기를 이 결함의 결과로 단정하지 않는다.
- `59ee0d`: 변경 전 같은 신규4회귀에서 native 오류/불완전ACK/예외의 실패응답 assertion3개 재현, 정상조회1 통과. `ba8dc7`: GetObjectives에 출석 처리 후 기존 LoadComplete/LoadSucceeded/RequestReady 가드6행 추가 후 신규4+기존로그인11 = **15tests PASS**. 차단 시 LOAD_NOT_READY, payload {}, version2·snapshot호출0, 후속조회 저장0추가; 정상 OK·FEATURE_DISABLED 유지.
- 수정 파일은 objective bridge와 기존 `tools/msw/tests/storage/login_hook_failure_regression.py`; 신규 테스트 파일·카탈로그 등록 없음. 테스트 README 범위 설명 및 GDD 부록03_API_List의 실패응답 명세 갱신. GDD 본문·다른 관련 부록·Architecture·StateMachine·DATA/ASSET_EDIT_HERE 검색에서 이번 변경과 추가 충돌 없음.
- 실제 authored Stage/Append/OnAccountLogin/DB/coordinator/DispatchRead/ValidateCaller를 Lua5.4에서 실행했다. native 저장·타이머·clock·Entity·catalog/codec·RPC전달은 대역이며 목표 projection은 호출횟수 관측 포트다. 전체 목표행 계산·엔진 타입검사·Maker refresh/build/play/logs·실제 저장/강퇴/재접속/RPC 전달은 미실행이다. readiness 유지 codec/size 사전거절은 이 가드의 해결 범위가 아니다.
- 독립 읽기 `/root/objective_readiness_check`는 dispatcher와 QuestAchievementUILogic298–308의 requestId·실패 envelope 호환을 확인했다. UI 변경·파일쓰기·시험실행 없음, 남은행동 없음. 판정 **DONE / 엔진 검증 대기**, 정체0.
- 최종 지문(`807826`, SHA-256): bridge `7c0107af5db08557f37aa600ffa02bc39c1fdca38ddee59ba435fb0c3f89ce02`; 회귀 `a5db17bbf462b1b2b4b00f94be9ddf52ef0953fe8175ae8f88ec755eb4c54970`; harness `e599ff4f2b5bf18bc0b6c4a5c429e057c49fc27809ee816c75526e83405b516f`; PersistenceDomainData.csv `214585d0e954bebcd23190c557a53903015020c3953437187a3e1a174f5fb2b5`. 나머지 관련 소스는 위 HEAD 그대로다. Contract SHA `acc55ba9a1ec8382812b04a2faff183a1637046c2a74eee353db9c3d0216dc1e` 보존. diff --check 통과; 후속 지시대로 다음 독립 경계인 codec/size 사전거절의 입력 도달성·재시도 보존으로 이동한다.

### FACT-APPEND-CALLER-READINESS-20260915 / PREFLIGHT_REJECTION — 용량 사전거절·재시도 경계 측정 (2026-09-15 12:02 UTC)

- 후속 지시에 따라 위15검사는 반복하지 않고 저장 사전거절을 조사했다. coordinator268–287은 codec/누락값/한도 실패에서 false만 반환하고 readiness를 유지한다. outbox는 CSV의 PASS_THROUGH·warn24576/max30720이며, 독립 Append 호출자는 OnAccountLogin172 한 곳이다. OBJECTIVES_ENABLED=false이면 ApplyFactRecord189가 반영을 거절하되 날짜별 로그인 Append는 계속된다.
- `bff003` stdout probe: 기존 로그인 harness의 설정을 재사용하고 실제 Stage/Append/OnAccountLogin/Drain/UoW/세 state component/저장 coordinator 및 ApplyFactRecord를 실행했다. 빈 outbox에서 기능 비활성·날짜 전진으로 생산한 86개 로그인 pending의 저장본은30719B였고 87번째에31076B가 되어 한도30720B를 초과했다. 저장172회 후 readiness=true·attendance=-1이었다. 저장횟수는 이 fixture의 JSON직렬화/Drain경로 수치이며 운영 예산 측정이 아니다.
- 기능 재활성 뒤 같은 세션 재호출은 raw불변·저장0추가·attendance=-1; 세 도메인의 마지막 성공payload를 Hydrate하고 coordinator.Initialize한 로컬 reload에서도30719→31076B·저장0추가·readiness=true였다. Append거절 뒤 Drain에 진입하지 못하는 현재 순서와 일치한다. 이 후속 입력에는 게임 수정·새 파일·영구 probe를 추가하지 않았다.
- 대역은 JSON/Entity/native Transact·clock(정수일 경계)·descriptor 전달 및 빈 ObjectiveCatalog이다. 목표 비활성 분기와 재활성 후 Append거절까지 authored body를 실행했고 실서비스87일·엔진JSON byte동일성·전체 카탈로그·실제 재접속은 검증하지 않았다. 입력·실행코드는 `bff003`에 있으며 현재 HEAD와 위 harness/CSV 지문이 기준이다.
- 후속 단계 **분석 / 복구 순서 검증 대기**, 정체0. 다음 행동 하나는 성공 저장된 pending을 먼저 Drain한 뒤 오늘 로그인 Append를 처리하는 순서가 용량경계·정상/중복·저장실패/불확실ACK·bootstrap readiness를 함께 보존하는지 수정 전 코드/로컬 회귀로 확인하는 것이다. 이전 readiness상실 응답 수정은 종결 상태이며 새 반례 없이 반복하지 않는다.

### FACT-APPEND-CALLER-READINESS-20260915 / PREFLIGHT_REJECTION — 새 출석 추가 전 pending 처리로 복구 (2026-09-15 12:10 UTC)

- `GameplayFactOutboxLogic.OnAccountLogin`의 마지막 Append 바로 전에만 Drain·owner유효성·LoadComplete/LoadSucceeded 검사를6행 추가했다. 오늘완료/오늘receipt보정의 기존 순서를 유지한다. bootstrap은 RequestReady=false가 정상이므로 이 위치에서 RequestReady를 요구하지 않는다. 기존 pending에 오늘 LOGIN이 있으면 Stage의receipt중복가드가 추가 적립을 막지만 Append자체의 저장은 한 번 더 가능하다.
- `2e3661` 수정전 신규4methods에서 용량복구3subcase와 새 순서의 실패중단3subcase가 실패, receipt보정1은 통과했다. `a1aeb9`는 최종 동일 assertion을 원본 GameplayFactOutboxLogic(HEAD)을 메모리로만 로드해 같은6실패/receipt통과를 재확인했다. 실패중단3개는 별도 과거결함3건이라는 뜻이 아니라 선행Drain 순서의 보호조건이다.
- `dff730`: 기존15+추가4 = **19tests PASS**. 실제producer로 채운 용량경계의 같은세션·저장본reload·bootstrap 복구, 출석87일과오늘1회/각receipt 보존, 같은날 재호출 추가저장·중복적립 없음. 선행저장 error/불완전ACK/exception은3payload복원·새오늘fact추가없음, fresh-load fixture 후 출석2회·오늘1회·각receipt복구 및 중복없음. receipt보정 입력의 기존 lifetime1 유지도 통과했다.
- `da5adc`: 관련 기존 fact_outbox_working_copy_regression **4tests PASS**. 선처리 의존성이 바뀌었기 때문에 정상/disabled·legacy 배열/맵·실패복원 회귀만 한 번 재확인했다. 위19검사를 변경 없이 다시 실행하지 않는다.
- 원자저장 결과/JSON/clock/Entity/catalog 전달 및 빈목표카탈로그는 대역이다. authored OnAccountLogin/Stage/Append/Drain/UoW·3state/목표facts계산/저장조정자를 실행했으나 실제 MSW JSON byte·native원자성·접속/강퇴/RPC·Maker refresh/build/play/logs·typecheck는 미실행이다. 과거 미저장 출석을 추측해 소급 보상하지 않는다.
- Architecture_Guide의 outbox/출석 단락과 테스트README를 갱신했다. 기존 GDD부록03의 조회오류명세는 유지하고 다른 관련 GDD본문·부록·Matrix·DATA/ASSET_EDIT_HERE와 추가충돌 없음. 독립 `/root/objective_readiness_check`는 마지막Append직전 대안과 오늘receipt/중복/초기로드/실패호환을 읽기로 확인, 파일·시험변경 없음.
- 변경 소스·시험 SHA-256(`89ac5d`): GameplayFactOutboxLogic `84875664e2c8e11256a52efe98aa0772cc0ff7fefffc6c40bfdbc4e60ca27866`; objective bridge `7c0107af5db08557f37aa600ffa02bc39c1fdca38ddee59ba435fb0c3f89ce02`; login회귀 `9e050bee20954555583f2bed98327eb74e992f41917c142a9c2c73213a7a66f2`. 나머지 관련원문은 현재HEAD 및 위 harness/CSV지문 유지. **이 복구 경계 DONE / 엔진 대기**, 정체0. 다음 사용자 지시에 따라 다른 소비자 하나인 온라인60초 출석타이머의 비terminal사전거절 반환/재시도 경계로 이동한다.

### FACT-APPEND-CALLER-READINESS-20260915 / ONLINE_ATTENDANCE_CALLER — 성공 발행·같은날 재시도 소실 가설 기각 (2026-09-15 12:14 UTC)

- 조회·pending선처리 완료 경계는 다시 조사하지 않았다. 다른 소비자 하나인 GameplayFactOutboxLogic.CheckOnlineAttendance117–136과등록105–107, coordinator.RunAccountOperation17–39를 확인했다. closure의 {ok=true}를 타이머와coordinator호출자가 모두 버리며 event/RPC·완료marker로 발행하지 않는다. 다음회차는 lastAttendanceDay와현재loadflags로 새로판정한다. ID는login접두/유저/날짜, factType LOGIN, amount1 고정이므로 빈ID/type·비양수의Stage 입력거절은 정상producer근거없다.
- `af6c32` 실제CheckOnlineAttendance·RunAccountOperation 추가국소실행: 용량사전거절2회차는 native추가쓰기0·pending31076B/기존저장본·readiness유지. operation busy 및RequestReady=false 각각invoke0. 조건복구/목표재활성후다음회차는 출석87/오늘1·pending비움, 완료후회차는operation/저장0추가. 관측된반환 true,true,ACCOUNT_BUSY,PROFILE_NOT_LOADED,true는외부노출없이폐기됐다.
- **REJECTED / 이 소비자의 같은날 재시도상실·외부성공발행 가설**, 코드/시험/추가문서변경0·문서영향없음, 정체0. 기존19+4회귀는반복하지않고설정만재사용했다. 새반환소비자·실패후marker전진·재시도타이머해제·LOGIN입력계약변경이 재개조건이다. 장기간비활성의날짜변경/미저장pending 영구보존정책 전체를보장하는판정은아니다.
- native저장·clock/타이머실제스케줄·JSON·Entity/서비스열거·catalog는대역이며 Maker/실제접속/RPC미검증. 독립 `/root/objective_readiness_check`도 동일반환소비와timer수명·고정입력을읽기확인, 파일/시험변경없음·완료. 입력/소스는위89ac5d지문과af6c32코드기록이다.
- `8f00e7`에서 예상8파일변경·branch·diff --check확인. 다음미검토하나는 CommerceApplicationLogic.GrantMonthlyDaily의 지급실패/동일날재시도다. 해당소비자는별도결과반환/성공RPC가있으며 Status의MONTHLY/SUBSCRIPTION/월정액검색에서선행검토종결없음을확인했다.

### FACT-APPEND-CALLER-READINESS-20260915 / MONTHLY_DAILY_RETRY — 같은날 실패·재시도·중복 가설 기각 (2026-09-15 12:24 UTC)

- CommerceApplicationLogic34–63·CommerceEntitlementDomainLogic6–22: 차원결정+2/lastDailyGrantDay/dataVersion은 같은 Resources draft/UoW로 저장하며, 성공RPC는 Commit 성공 뒤에만 실행된다. 전용 월정액 pending은 없다. 실제 OnBeginPlay의60초 callback과 coordinator.RunAccountOperation도 확인했다. 기존 monthly_pass_server_checks.lua는 순수state 검사이므로 저장경계검증으로 재사용하지 않았다.
- `0f7f7b` 실제 application/domain/Resource PrepareForPersistence/UoW/manager/coordinator를 실행한 **로컬15사례 PASS**. codec명시거절, native오류·예외의미반영/반영, 저장반영+ACK부족6사례는 실패응답·Resources byte복원·관련없는 PendingJob fixture 보존·실패성공RPC0을 확인했다. codec거절은readiness유지/같은세션재시도, 불확실결과는3flag차단/현재세션재호출저장0; durable 재로드fixture 후 지급은최종10→12·marker오늘·version2 한 번만. 이미반영된3사례는재로드후추가저장/RPC0이다.
- timer의operation busy/write busy/RequestReady=false/load2flag/Closing6사례는지급없음, 유효상태로명시복구한후다음회차지급1·동일날중복없음. Closing의자동복구를주장하지않는다. bootstrap의RequestReady=false 직접지급1, catalog거절·잘못된잔액2사례도draft미게시/원인제거후지급1을확인했다. 기존19+4회귀는반복하지않고fixture만재사용했다.
- **REJECTED / 위저장실패·같은날재시도경계**, 게임코드·시험추가0, 문서영향없음. GDD부록12:579–580 및Architecture750/762와일치. 날짜변경/만료까지장애가이어진날의보상채무는현재문서에명시없음: 임의소급지급보류, 실제정책·지원저장본확보시만재개한다. 해당정책부재를같은날복구결함으로확대하지않는다. 새marker/통화불일치·실패성공RPC·타이머제거·저장계약변경이재개조건. 정체0.
- JSON/Entity/clock값/timer스케줄/catalog초기화·codec/native저장/RPC는명시대역이다. actual Resources descriptor max30720/warn24576와CommerceRule의지급량2,RESOURCE_OPERATION_HISTORY_MAX64를사용했으나전체카탈로그/전체저장schema유효성·엔진byte·실제native원자성/재접속은검증하지않았다. Maker refresh/build/play/logs미실행. 독립 `/root/objective_readiness_check`는같은날eligibility·반환소비·문서경계를읽기검증완료, 산출물결과메시지/이항목, 쓰기·시험없음.
- 재사용입력은 `0f7f7b` inline명령, 기존fixture/harness/descriptor의앞선지문과 `2f8091` SHA목록. application `8b1a3b1a030cedf6d534613c9f22a581565329c1b3bdfb0befdeed331f3394cb`, commerce domain `95bff4e8d30677283b63a33784b274cd68dcd755a03a6f8be0b16df668e50847`, coordinator `a69621b61edb0009e8011c37f00ba71af74af55d1e3f4a487c9dee96cd3afec2`; 남은관련소스/CSV는현재HEAD와동일. `33712b`에서다음소비자 ClaimFirstEscapeReward의기존완료검토없음확인(기존정산기록은offer생성만). 다음단위는이수령의Resources/Inventory실패·재시도다.

### FIRST-ESCAPE-CLAIM-RETRY-20260915 — 실패·재수령 가설 기각 / 저장경로 문서정정 / 등급정책 보류 (2026-09-15 12:31 UTC)

- 실제 Season RPC42–53→RunRequest/DispatchMutation→CommerceApplication303–332/Result220–229→CommerceEntitlementDomain329–394를추적했다. Resources/Inventory draft와두영수증을같은UoW로저장한다. SettlementRewardSupport11–41의실제producer·RewardChoiceData2–4로offer를생성하고현재canonical세선택을사용했다. 성공후 account rewardClaims가action영수증정리뒤에도추가지급을막는다.
- `aad455` **로컬16사례 PASS**: codec명시거절·native오류/예외의미반영/전키반영·전키반영후ACK부족6모드×동일요청/새요청다른선택2 =12. 실제Resources PrepareForPersistence/UoW/manager/coordinator·RPC인증/계정경계·Result/firstEscape snapshot까지실행했다. 실패는두payload byte복원·PENDING선택권/관련없는PendingJobs유지·SAVE_FAILED/ok=false응답. native불확실은3flag차단·현재세션재요청LOAD_NOT_READY/추가저장0이다.
- durable재로드fixture에서미반영이면다음유효선택1개만확정, 이미반영이면원래선택보존·추가저장0. 응답불확실을새선택으로덮지않는다. 나머지4사례는동일action의다른선택거절/새action duplicate/실제65회receipt indexing후원action영수증소실에서도계정중복차단1, readiness3flag각차단후재시도3. 최초스킬석3→4(다른선택이면그스킬만0→1),관련없는재료7유지·수령/인벤토리표식·version각일치. 같은조건재시험없음·정체0.
- **REJECTED / 정상2도메인원자결과의선택권소실·중복지급·거짓성공 가설**. 혼합부분저장본을정상경로로가정하지않았다. 실제부분저장/rollback실패·계정표식삭제경로·alias선택도입·관련계약변경이면재개. native원자성/실제재접속/엔진예외전파·Maker refresh/build/play/logs미검증. JSON/Entity/시간값/카탈로그초기화/codec/storage/RPC전송은대역, 무관auto/roster/modifier투영은명시대체했으며전체projection·native인증을검증했다고확대하지않는다.
- 문서정정: GDD부록12:478의pending_settlements/reward_claims를실제 `Resources.pendingRewards.firstNormalEscape`/`Resources.rewardClaims.FIRST_NORMAL_ESCAPE` 및Inventory원자확정으로한행교체했다(`23dbe3`diff). 다른기획·코드·새시험변경없음. 독립 `/root/objective_readiness_check`는producer·영수증·canonical·문서를읽기검증완료, 산출물결과메시지/이항목·남은행동없음.
- **GRADE_POLICY 보류**: 부록12:475·부록04:40은희귀1개선택,현재SkillCatalogData:5의skill_guard는COMMON이고나머지두선택은RARE(a59129/원문). 선택ID와스킬등급은현재구현그대로유지한다. 대안은기획확정후①등급혼합선택이라는문서정정②희귀방어스킬로선택교체③방어태세등급변경(성장/공급전체영향검토)이며이번저장재시도수정으로결정하지않는다. 명시적의도/밸런스승인과영향범위확보시만재개.
- 실행입력은aad455 inline명령. `23dbe3`의27개관련source/CSV/공유fixture SHA목록묶음 `4f8318f239809cf21d4e2f0a7376364841b5b9b328ef98a8afb9d1c17effc9e3`; 로그인fixture는기존지문동일,나머지는현HEAD원문동일확인. 기존8변경보존에부록12한파일만추가되어총9변경. 다음인접후보는ApplyTrustedEntitlement:정적호출검색에서정의1개만나와실제지원호출계약부터좁게확인한다.

### TRUSTED-ENTITLEMENT-CALLER-20260915 / EXPEDITION_EMBLEM — 순차 지급 실패·재시도 기각 (2026-09-15 12:38 UTC)

- 정적일반호출자/RPC는없지만 DATA_EDIT_HERE125·TDD685·Architecture92·Matrix302가명시한서버지급API로범위를확정했다. CommerceApplication340–390→actual entitlement domain398–456→Core.GetExpeditionProfile/GrantEmblem·OwnsEmblem→UoW/manager/coordinator를실행했다. actual LeagueEmblemCatalog.ParseRows/EnsureLoaded/IsEventOnlyEmblem에현CSV전체를제공,정상event-only EMB_ACHIEVE/GLORY/HOFM과ID8..120계약확인.
- `5b5114` **로컬19사례 PASS**: 신규/이미보유2×codec거절·native오류/예외의미반영/전키반영·전키반영ACK부족6 =12. 실패는3참여payload exact복원·실패응답,불확실은3flag차단/현재세션추가저장0,재로드fixture후receipt/소유권정확히1회. 신규전달은Resources+PlayerCore,이미보유는Resources만저장하여Characters와이름·선택마크·기존소유권은유지했다.
- 나머지7사례: 기본개방/비활성/미지마크거절후정상재시도3,새entitlement로동일마크전달시receipt만추가·actual일반receipt65개indexing후trusted pin유지1,load2flag/writebusy거절후재시도3. 이API는RPC를발행하지않으며반환ok/saveOk로성공판정한다. 실패때coreMutated는시도한값일수있으므로외부성공근거로쓰지않는다.
- **REJECTED / 검증한순차API의저장복원·중복소유/거짓성공 가설**, 코드·시험·문서추가변경0/문서영향없음. 외부실제호출자/자동재시도·동시점유계약은없는코드로꾸미지않고미검증보류. 실제caller추가·부분저장/소유삭제·혼합저장본·entitlement ID재사용의다른정책이확인될때재개한다. 기각은모든권리종류/장래catalog에서선택가능성을보장하지않는다.
- JSON/Entity/clock/Monetization catalog초기화·codec/native저장/재로드는대역이다. Maker refresh/build/play/logs·native원자성·실제운영전달/접속미검증. 독립 `/root/objective_readiness_check`는소유권/receipt·지원입력·문서일치읽기완료, 결과메시지/이항목이산출물·쓰기/시험없음. 정체0.
- `90d390` 관련24source/CSV/fixture지문묶음 `029e5cb32bccdcb486045346d0f541c10262ac18ec51c1b101d8ee420b0c497e`; 로그인fixture는기존지문동일,나머지는현재HEAD와동일. 입력·실행명령은5b5114. 다음미검토는실제RPC가있는EndgameApplication.ClaimAllianceWar320–359(0ef448에서선행종결기록없음),공유WAR_CLAIM후개인지급실패/재시도경계다.

### ALLIANCE-WAR-CLAIM-RETRY-20260915 — 현재주 지급 영수증 정리 뒤 중복 지급 수정 / 엔진 대기 (2026-09-15 12:53 UTC)

- 조건/근거: actual RequestClaimAllianceWar→EndgameApplication.ClaimAllianceWar320–359→ExecuteAllianceCommand→AllianceWarDomain.ClaimWarResult335–375에서공유personalClaims는개인저장복구를위해동일/새action에도기존reward를반환한다. 개인AddWalletOnce영수증만일반64개정리대상이어서,95ac48에서최초보상10(100→110)·일반재화64건후현재주receipt소실·새RPC로174→184재지급을확인했다. 공유claim저장은1회그대로였다. 저장된서버점수200/실제divisor20입력이며전투점수산정검증은아니다.
- 최소수정: PlayerResourceSupportLogic.SupportIsPinnedReceipt에6행추가. alliance-war:접두이며현재게임주의:W<week>suffix인receipt를intrinsic pin으로판정해count/byte두정리에서보호한다. app와같은DateTime.UtcNow.Elapsed→UtcSchedulePolicy.GetGameWeekIndex를사용한다. 지난주는현재RPC로지정불가이므로다시일반정리대상이며영구pin/schema추가없다. 공유duplicate일때무조건지급생략하면개인실패복구가깨지므로그방식은적용하지않았다.
- `49568c` 수정전새회귀6methods중count·실제Resources warn24576 byte경계2실패,나머지4통과. fixture class의전역alias때문에기존로그인19개도unittest가뜻하지않게수집/통과했으며새진척으로세지않는다. module경유로고쳐자동수집을막았다. `f483ef` 수정후새6methods/16scenario PASS. 기존64개처리와byte압력→개인저장→재로드→공유duplicate재청구는추가재화/저장없음. byte압력은길이제한내cosmetic키를채운국소fixture이며모든꾸미기획득경로의도달성검증은아니다.
- 개인codec명시거절·native오류/예외의미반영/전키반영·전키반영ACK부족6모드는Resources exact복원·PARTIAL_SAVE/실패응답/공유claim보존,불확실3flag차단·재로드후최종지급110/중복없음. 공유CASport오류·예외의미반영/반영4모드는개인지급0·오류반환또는계정차단/응답없음,명시재로드/재요청에서한번지급. readiness3flag도공유/개인쓰기전에거절했다. 명시CASport는actualSharedEndgameStorage 반환계약(code0/2000000/ALLIANCE_UPDATE_*)에근거하며실제global 저장·CAS내부전체검증을주장하지않는다.
- `5631b2` 추가주경계1method PASS: app가oldwar를선택한뒤공유로드대기중다음주로이동해도기존receipt검사가정리보다먼저여서추가지급0; 이후새일반작업에서oldreceipt정리가능. **합계새7methods/17scenario 유효**이며기존6은body변경없이재사용했다. 같은실행의security_hardening_regression은172scenario·RPC입력경계383건PASS,시장환불미ACK pin·재전달무재지급·ACK후pin해제와일반FIFO정규화의호환을포함한다(기존cases193–216/559–579).
- 문서/등록: Architecture_Guide의현행경계에현재주연맹보상복구/receipt수명설명추가,새economy회귀를test_catalog.core와README에등록. 22b76c economy --list12개등록정상·diff --check통과. GDD본문/부록11·02,Matrix,DATA_EDIT_HERE의관련서술과추가충돌없음; UI·asset변경없음. 2026-09-08등과거기록은소급수정하지않았다.
- **DONE / 로컬수정검증·엔진대기**,정체0. 외부새war선택API·주계산/receipt키·count/byte정리변경·새부분저장반례때만재개. 과거이미소실된개인receipt는공유claim만으로지급여부를복원할수없으며임의보상/환수보류(실제개인저장/거래근거필요). 개인실패가다음주까지지속된과거war복구는WAR_RETAINED1·현재주만선택하는계약과별도정책이므로명시복구요구/retention변경시재개. 보존기간은현재주이며같은주연맹수까지상수라고주장하지않는다.
- 실제실행은Lua5.4 authored RPC/account/application/sharedcommand/claim/개인UoW/영수증정리이며JSON/Entity/clock값/catalog초기화/개인native/globalCAS/RPC전송은대역이다. 무관승계·활동touch·공유DTO는분리포트다. Maker refresh/build/play/logs·native원자성/엔진epoch실증·실제접속미검증. 독립 `/root/objective_readiness_check`는sharedduplicate·currentweek/epoch·주경계·두정리연결을읽기검증완료,메시지/이항목이산출물·쓰기/시험없음.
- `e32af2` 11tracked변경+새회귀1untracked·branch/HEAD/index빈상태·Contract와앞선수정지문·Status원본보존·Control112행확인. source변경은정확히6행뿐임을역치환HEAD대조했다. 최종SHA: ResourceSupport `90f22128a485bad757be8b53f73c6c6dea4014a10e76ed1afc52efbaf0e40e64`; 새회귀 `c129105063780413c39b3db886a7b3f72e0eea33787f8ac47abf033699b2df96`;catalog `8ab7f59b2c73ab7cb495afddfadee8d59853d49191fec793d1a5e759bd22c64d`. 관련나머지지문은e32af2/앞선목록. 이번추가분기는alliance-war:만대상이라월정액·첫탈출·trusted완료판정은다시열지않는다. 다음미검토는EndgameApplicationSupportLogic.SupportTryGrantChampionsReward296이하의개인보상저장/상위성공소비경계다.

### CHAMPIONS-PERSONAL-REWARD-RETRY-20260915 — 현재·직전 시즌 개인 보상 재시도 기각 (2026-09-15 13:07 UTC)

- `6f6081` actual RequestGetSeason→GetSeason/LoadAndAdvanceSeason→SupportTryGrantChampionsReward→ChampionsRewardDomain→Resources UoW/coordinator 로컬14사례 PASS. 현재·직전 시즌 각각 codec 거절, native 오류/예외의 미반영·반영, 반영 후 ACK 부족6모드에서 Resources exact 복원, 차단 여부, fresh load 뒤 토큰200·외형2·칭호·claim의1회 지급을 확인했다. 불확실 저장 뒤 추가 RPC는 LOAD_NOT_READY이며 이미 반영된 저장본은 재로드 후 추가 쓰기 없이 중복 반환한다.
- 일반 AddWalletOnce65건→저장/재로드 후에도 별도 champions.claims가 유지돼 재지급하지 않았다. 실제 BuildEvent/BuildWeek로2026년1~9월을 진행한 결과9회 지급·claim8개·1월 claim 정리,9월 재조회는 현재9월/직전8월만 로드하고 추가 지급0이었다. 현재 RPC는 임의 seasonId를 받지 않아 정리된 오래된 claim을 재청구하지 않는다. 일반 appliedOps와 별도인 시즌 claim을 연맹전 영수증과 동일하게 취급하지 않는다.
- 직전 시즌 저장 실패는 GetSeason503/527–530에서 현재 RESULTS_PENDING(codec) 또는 CHAMPIONS_REWARD_DOMAIN_MISSING(계정 차단)으로 가려지고 조회 자체는 OK다. actual RPC 실행과 HeadquartersUILogic704–763/843–850, BridgeSupport146–155 읽기로 확인했다. 소비자는 personalReward를 읽거나 지급 완료를 표시하지 않는다. 사용자 후속 지시에 따라 이 정보 소실만으로 조회 성공 규약을 바꾸지 않고 현재 지급 중복/소실 가설을 **REJECTED**로 종결한다. 새 지급 성공 소비 계약/반례가 있어야 재개한다.
- 문서 영향 없음: GDD부록01:129–130의 단계·등수 보상/결승1위 칭호와 일치하며 부록11의 구형 초안은 소급 수정하지 않는다. 직전월을 지난 실패 보상의 소급 지급은 명시 정책 없음으로 보류한다. 대안은 수령 기간 명문화 또는 과거 보상 복구 정책이며 임의 구현하지 않는다. 지원 시즌 확대·기간 밖 서버 지급 호출·claim 한도 축소(현재8)·새 저장 반례가 재개 조건이다.
- JSON/Entity/개인 native/RPC 전송·catalog 초기화·엔진 DateTime은 대역이다. DateTime 대역은 year1 epoch의 Python datetime으로 실제 월 정책에 입력했다. 공유 저장은 완료된 시즌 fixture, AdvanceSchedule은 무변경 포트이며 실제 대진 정산·scheduler/CAS/리플레이·동시성은 미검증이다. Maker refresh/build/play/logs·native 원자성·실제 재접속은 미실행. 새 게임 코드·테스트·보고서 파일은 만들지 않았다.
- `98e1bf` 명시된 관련 디렉터리/CSV/로그인 fixture71개 지문 묶음 `f87d2978109630c3df44ab0e7886f0aa910677407f8f65b089a66242116bdfdd`; 범위와 계산 명령은 해당 Core 실행에 있다. 공용 harness는 기존 지문/결과를 재사용한다. Endgame/Season/Champions 소스는 HEAD와 동일, 기존12개 미커밋·빈 index·Contract 해시 보존. 최초 지문 명령의 cp949 디코딩 오류는 utf-8 지정으로 복구했다. 기록 저장의 PowerShell 파이프 한글 치환은 이번 추가분만 Unicode escape 입력으로 바로잡았다. 게임 코드/시험 변경이나 반복 실행은 아니다.
- 독립 `/root/objective_readiness_check`는 reward domain/월 범위/실제 소비자/정본을 읽기 검증 완료했다. 산출물은 메시지와 본 항목, 파일 변경·시험 없음. 정체0. 다음 미검토는 SupportPurchaseAllianceShop의 공유 구매 예약→개인 지급→ACK/복구 경계이며 `272782`의 Status 검색에서 선행 종결 기록은 없었다.

### ALLIANCE-SHOP-PURCHASE-RETRY-20260915 — 현재 빈 카탈로그 거절 확인 / 비활성 지급 경계 보류 (2026-09-15 13:16 UTC)

- 현재 AllianceShopData.csv는 헤더뿐이며 GDD부록11:27, DATA_EDIT_HERE255, manifest8(minRows0)이 판매 항목 부재와 폐지 상품 재생성 금지를 명시한다. AllianceCatalog439–503/572–582는 이 데이터만 로드하며 다른 공급 경로는 없다. Command198–216은 상품 정의를 공유 claim 조회보다 먼저 검사하므로 과거 RESERVED/DELIVERED가 있어도 현재 상품 정의를 우회하지 않는다.
- `4bc0dd` actual LoadAllianceShop/GetShopDefinition→RequestPurchaseAllianceShop→Application/Support→ExecuteAllianceCommand 로컬4사례/5RPC PASS. 실제 CSV0행과 현재 WALLET20키를 입력했다. 없는 상품·위조 상품, client cost0/999999/1, 재로드 뒤 동일/새 action 모두 ALLIANCE_SHOP_ITEM_NOT_FOUND이며 공유 읽기/쓰기·개인 GrantWalletOperation/쓰기 각각0, Resources exact/계정3flag 보존. 상품 없는 현재 경로는 **REJECTED / 정상 거절 확인**이다.
- 최초 실행 도구가 HTTP504로 결과를 주지 않아 성공 근거로 사용하지 않았다. `6f75ba`에서 실행 중 python 없음·작업트리12개 보존과 실제 facade 직접 의존성을 확인한 뒤, 누락된 Economy.GetShopDefinition 로더를 포함해 미확인 검증만1회 수행했다. 후속 사용자가 요청한504 복구 완료 기준은4bc0dd로 충족하므로 같은 검사를 재실행하지 않는다.
- 상품 재도입 시 후보 **DEFERRED**: (1) SupportGrantWalletOperation700–737은 별도 financialOps.GRANTED를 사용하며 일반 appliedOps와 다르다. NormalizeFinancialLedger218–256은64개 정리에서 DEBITED/marketAckPending만 보호하는 반면 공유shopClaims/지문은 유지된다. DELIVERED/RESERVED에 frozen grant를 재반환하는 Economy56–67과 Support394–411의 조합은 개인 금융 영수증 정리 뒤 다시 검증해야 한다. (2) Support405–407/Command250–259는 개인 저장 실패의 확실성을 구분하지 않고 SHOP_CANCEL하여, 실제 반영 후 ACK/오류 불확실성이 공헌도 환급과 결합하는지 확인해야 한다. 두 후보는 현재 활성 상품 없는 코드 경로 분석이며 실행 재현으로 주장하지 않는다.
- 재개 조건: 승인된 판매 상품 도입, 실제 과거 미해결 예약 저장본 발견, 별도 복구 호출 추가. 과거 예약은 폐지 정책과 복구 대안을 먼저 확인하며 상품/재화를 임의 활성화하지 않는다. 문서 영향 없음, 게임 코드·회귀·보고서 파일 변경 없음. 정체0(504 복구로 새 실행 근거 확보). 독립 작업자는 카탈로그/공유예약·financialOps/호출·문서 읽기 완료, 산출물 메시지와 본 요약·쓰기/시험 없음.
- JSON/Entity/RPC 전송·전체 catalog 초기화는 대역이며 실제 shop loader의 결과를 사용했다. 공유/개인 저장은 진입 감시 포트로0호출을 검증했으므로 native 저장 실패·CAS·구매 성공의 안전성을 검증한 결과가 아니다. Maker refresh/build/play/logs·실제 재접속은 미실행. `8f29ee` 실제 존재하는 관련21개 소스/입력 지문 묶음 `ca4ca3a06d4a6b99e4ca3476d8e3ab7beb52ab593ddbe66eb184a37474adf267`; CSV SHA `9932a0a33eff35f0a1ccbccfa6dd2a0aa518df9cc5a4f8dd156d8150f5ecdb43`. 지문 선택에서 존재하지 않는 manager/coordinator 이름2개는 제외됐으며 전체 저장 의존성 검증으로 주장하지 않는다. Endgame/Alliance/상품CSV는 HEAD와 동일, ResourceSupport/harness 기존 지문 동일.
- 다음 미검토: actual RequestDonateAlliance→SupportDonateAlliance11이하의 개인 차감→공유 반영→개인 확정/보상. `609427` Status 검색에서 선행 종결 기록 없음. 기존 완료 항목은 새 반례 없이 다시 열지 않는다.

### ALLIANCE-DONATION-RETRY-20260915 — 완료 기부 재차감 수정 종결 / 공유 오류 확실성 보류 (2026-09-15 13:39 UTC)

- 재개 시 Control은 상점 종결/기부 미착수였지만 작업 트리에는 기부 수정·회귀·문서가 있었다. 종료된 세션 `2026-09-15-1e415584`의 TLI·TLQ·TLR·TLS·TLZ·TM0을 인수했다. 현재 시작 변경15개(13tracked+2untracked), branch `feature/ui3`/HEAD `586f9cafd76a47c711dec1e42595803102bd21b6`; 기존 작업을 되돌리거나 처음부터 반복하지 않았다.
- 확정 재현 TLI/`584b60`: 실제 DonateAlliance RPC로 최초10+후속1씩64기부 후 개인 완료 financialOps 영수증은 정리되고 shared 지문은 보존됐다. 같은 요청 재전송에서 wallet26→16, contribution104/treasury1074 유지, 개인 저장130→132로 추가 차감됐다. shared 지문과 개인 terminal 영수증의 보존 기간 차이가 원인이다.
- 기존 최소수정 TLR: EndgameApplicationSupportLogic.SupportDonateAlliance36–49에14행. 개인 영수증 부재+shared 지문 일치이면 추가 차감 전 중복 성공, 지문 불일치는 충돌 거절. retained DEBITED는 원래 공유 중복 확인→개인 COMMITTED 저장 경로를 유지한다. RPC/API/schema/밸런스 변경 없음.
- 동일 회귀 [alliance_donation_regression.py](../../../tools/msw/tests/economy/alliance_donation_regression.py): TLQ/`1514fd` 수정전5methods 중 영수증 정리1실패 → TLS/`7cb522` 수정후5methods/24scenario PASS(2.112s). 개인 차감·확정·보상의 CODEC/오류/불완전ACK/예외 및 반영 여부별 재로드, 공유 확실한 오류/CAS충돌·예외·성공코드+nil 반환을 다룬다. 시작 시 소스/시험은 해당 수정·전후 실행 기록과 동일하여 같은5개를 반복하지 않았다.
- 이번 새 실행 `57b12c`: CODEC 사전거절 뒤 재접속 없는 즉시 재시도3사례 PASS. 차감·확정 단계 최종 wallet90/contribution40/treasury1010/COMMITTED, 공유 CAS 거절 후 보상 단계 wallet100/contribution30/treasury1000/COMPENSATED. 계정 준비 상태/두 작업 잠금 보존. 기존 회귀는 fresh_load 재시도였으므로 이 결과와 구분한다.
- 최종 관련 보안 회귀 `64ad7c`: 지정된 `.builder-work/ui-review-deps` 경로를 사용하는 기존 실행 방식에서 Lua551methods/172scenario 및 RPC입력383검사 PASS. 최초 직접 실행 `abae32`는 해당 의존성 경로 없이 _CommerceEntitlementDomainLogic 로드에 실패해 성공 근거에서 제외했다. 도구/게임 수정 없이 기존 TG0 실행 방식으로 해결. PowerShell5.1의 Get-Date -AsUTC 실패도 검증 결과에 포함하지 않았다.
- 독립 읽기 `/root/donation_guard_check`: NormalizeFinancialLedger는 정상 DEBITED를 정리하지 않고, retained 개인 지문 충돌/COMPENSATED/멤버 부재/해산 거절도 유지됨을 확인. Begin UoW는 snapshot만 만들며 이 조기 반환 자체의 저장/상태 변경 없음은 주 에이전트가 원문으로 확인했다. 정상 원장 상태에서 가드의 추가 반례 없음. 작업자는 파일 수정·시험 실행 없이 메시지로 인계 완료.
- **별도 DEFERRED: shared 저장 반영 후 오류코드 반환**. .d.mlua GlobalDataStorage120–123 및 API 미러 `api/misc/p708--globaldatastorage.md` 원문286/547–548은 성공 반환과 expectedValue 불일치의 UpdateApiFailed(2000000)를 설명한다. 공식가이드 `docs/01-basic/p692.md`472–486은 InternalError/TimedOut/Unknown을 나열하고 p1073:302–305는 조회 실패 처리만 설명한다. 이 원문에서 오류 응답 시 이미 반영됐거나 나중에 반영될 수 있는지, 반드시 미반영인지의 명시 보장을 찾지 못했다. 해당 미러는2026-07-09 캡처이며 현행 서비스 실측이 아니다.
- CompareAndSwapAlliance404–411은 nonzero를 실패로 전달하고 Support66–68/99–123은 보상한다. 과거 TLD/01a871의 ERROR_COMMITTED 대역은 wallet100/contribution40을 만들지만 이 조합의 엔진 도달성을 입증하지 않는다. 실제 결함 확정/보상정책 변경 근거로 쓰지 않고 회귀에서도 제외했다. 부족한 근거는 UpdateAndWait 오류별 commit/visibility 계약 또는 동일 요청의 실제 저장 반영·오류·후속 읽기 증거다. 이를 확보할 때만 같은 ID로 재개; 임의 환급/재차감/새 영구원장 도입 보류.
- 문서: 이전 TLZ에서 GDD부록11:26·Architecture:137에 완료 기부 중복 가드를 반영하고 시험 README/catalog 등록을 완료했다(TM0 목록). 이번 `e0b228`로 GDD본문/전체부록·Architecture·StateMachine 및 DATA_EDIT_HERE/ASSET_EDIT_HERE를 식별자로 대조해 추가 충돌 없음. 기존 문서 수정 유지, 이번 새 문서 영향 없음.
- 식별 기준 `149cbb`: Support SHA `b94ef3b25024d554be9dcc207898e11c57caccb039ca76768e0ea40fb1619741`, test `b6b9e08efe61c9bb760cc68b3a33c7e74eabc12a806ffa05ad02c798d2a66830`, 공통 ResourceSupport `90f22128a485bad757be8b53f73c6c6dea4014a10e76ed1afc52efbaf0e40e64`, login fixture `9e050bee20954555583f2bed98327eb74e992f41917c142a9c2c73213a7a66f2`. 새 실행 로드58소스 정렬지문 `3f03d97312d170f6cdf71e25967cb9054909941a39aa5637b96df50462c8a9a9`; 실제 CSV AllianceRule/ResourceLedger/PersistenceRuntimePolicy 입력 사용.
- **구현·로컬검증 종결 / 엔진 대기**, 정체0. JSON/Entity/개인·공유 native저장/카탈로그 전달/승계·활동·projection은 명시 대역이다. Maker refresh/build/play/logs·native 저장·실제RPC·재접속/동시서버 검증 없음. 과거 피해복구는 정확한 기록과 정책이 필요하다. 다음 미검토는 CASH_MONTHLY_PASS의 PurchaseShopProduct→권리 적용 진입 도달성; 실제 후속 지시 우선. Contract 변경 없음.
- 최종 무결성 `90306c`/13:42 UTC: Control·Status 외 시작13파일 SHA 일치, Status 원래1130행 접두 바이트 보존, Control112행, 변경 집합13tracked+2untracked 유지, 빈index·동일HEAD/branch·git diff --check0. 상태 기록만 갱신했으며 새로운 게임 변경·검사 반복 없음.

### MONTHLY-PURCHASE-RETRY-20260915 — 실제 월정액 콜백의 저장 실패·재전달 가설 기각 (2026-09-15 13:52 UTC)

- 현재 CASH_MONTHLY_PASS는 world_coin800/30일/MONTHLY, worldProductId H7TIPAQXX다. 일반 PurchaseShopProductState266–268은 WORLD_SHOP_REQUIRED, RegisterShopProduct440–449의 별도 paid 인덱스와 WorldShopCrystalDomain34–36은 실제 월정액 지급을 허용한다. adapter의 과거 설명만 보고 비활성으로 단정하지 않았다. WorldShopService/WorldShopPurchaseInfo .d.mlua로 callback boolean 및 실제 입력 필드를 확인했다.
- `5690ea` actual ProcessPurchase→ApplyWorldShopCrystalPurchase/AndWait→월정액Domain→Resources/Core→UoW→SavePaidCrystalAndWait/Coordinator 로컬9사례 PASS. CODEC 사전거절, 저장 전 오류/예외, 반영 후 오류/예외, receipt ACK누락, 영구receipt 조회 오류/예외/JSON손상을 분리했다. 실패 시 callback false·구매성공로그/RPC0·두 로컬payload복원(조회실패는 원본 유지), 불확실 저장은 계정 차단. 재로드 후 최초/동일 구매 재전달에서 만료 now+2592000000ms·결정10→12·당일표식1회만 반영됐다.
- `93088b` 추가4사례 PASS: Resources 또는 PlayerCore ACK누락도 성공 거절, 세키 전체가 반영된 대역 저장본 재로드 후 동일 구매는 추가저장0. 최초+65재구매는 영구receipt66개/저장66회/만료66기간이며 같은날 결정지급1회. 재로드 및 전기간 만료 뒤 최초ID 재전달은 저장·기간·결정 증가0. 동일 구매ID의 다른SKU는 충돌 거절. 이전9개를 반복하지 않고 이 누락 범위만 실행했다.
- 독립 읽기 `/root/donation_guard_check` 확인: 월정액 schemaVersion2 receipt는 transient Resources 원장이 아닌 PaidCrystalV1:<두해시>:<ID길이> 키에 저장된다. Coordinator294–313은 Resources/PlayerCore 정확히2도메인·owner일치 후 receipt를 추가해 TransactSetAndWait1회, expected3키 전부 ACK인 경우만 성공. receipt조회/전체ID·owner·SKU 검증/prior 중복반환이 월정액 재연장보다 앞선다. 작업자 코드/시험변경·실행 없음.
- 게임 결함과 준비 실패 분리: 최초probe의 CSV grantQuantity 오기(실제quantity), 문자열JSON순서로 고정ledger를 비교한 오류, 누락된 runtime policy 포트, Python 문자열인용 오류를 메모리의 실행문에서 수정했다. 이 실패들은 결함증거가 아니며 프로젝트 소스·테스트 파일을 고치지 않았다. 최종 validator 포트는 검토한 sentinel-only 정상 NewLedger의 구조와 정확히 같은 입력만 허용한다. 실제 ValidateLedger 전체·손상원장 마이그레이션 검증으로 확대하지 않는다.
- 입력은 실제 ShopProduct/CommerceRule/EntitlementPolicy/PersistenceRuntimePolicy CSV. JSON·Entity·native저장/카탈로그 전달·정상ledger 검증·shop DTO projection은 대역이며, 실제 Resources/Core/receipt 상태변경과 저장조정/반환bool은 원문 메서드다. 전부 반영 또는 전부 미반영인 transactional 저장 결과를 주입했다. partial ACK는 실제 부분저장을 재현했다는 뜻이 아니며 engine 자체 원자성/결제/재전송/동시서버·재접속은 미검증이다.
- GDD부록12:578–580·DATA_EDIT_HERE266–268의 월드코인 경로/기간연장/일일1회/영구receipt 원자저장 설명과 일치한다. GameDesignDocument318–324·Architecture의 계정직렬화/월정액 설명·StateMachine도 관련 식별자로 확인했다. 구현 수정 없음, 문서 영향 없음. adapter의 crystal 전용 주석은 현재 호출 도메인 범위를 설명하지 못하지만 동작 결함은 아니므로 이번 단위에서 정리하지 않았다.
- 관련9개 SHA는 `93088b`, 월정액Domain `95bff4e8d30677283b63a33784b274cd68dcd755a03a6f8be0b16df668e50847`, Application `8b1a3b1a030cedf6d534613c9f22a581565329c1b3bdfb0befdeed331f3394cb`, Coordinator `a69621b61edb0009e8011c37f00ba71af74af55d1e3f4a487c9dee96cd3afec2`, ShopProduct `1b1b6a168a059b4f21bdc58559fc3fc716d0e8135a32ab08006b1c665f1c8ec3`. `41bb05`에서 이 단위 관련 게임 소스 diff없음 확인. 원래15개 미커밋변경 보존.
- **REJECTED / 검증한 순차 콜백·정상ledger/원자저장 대역 범위**, 정체0. 새 관련 변경/실제반례/검증결함만 재개한다. Maker refresh/build/play/logs 미실행. 다음은 RequestClaimStarterWeapon의 Inventory/PlayerCore 수령 실패·재시도이며 기존 engraving_inheritance_regression의 관련사례를 먼저 인수하고 누락 경계만 확인한다. 새 후속 지시의 월정액 완료조건은 위13사례로 충족되어 같은 검사 반복 없음.
- 최종 `e18567`/13:54 UTC: 시작 코드·시험·기획13파일 SHA 동일, Control112행/현재ID일치, 기존15변경·빈index·HEAD보존·diffcheck0. 상태 두 문서만 이번 실행/기각 근거로 갱신했다.

### STARTER-WEAPON-CLAIM-RETRY-20260915 — 무기 수령 실패·응답 유실 뒤 중복 가설 기각 (2026-09-15 14:05 UTC)

- 기존 engraving_inheritance_regression.py:70–95의 단순 manager-save-false 사례를 인수하고 미검증 실제 RPC→Claim→Inventory/Core UoW/Coordinator를 연결했다. ShopProductData의 CASH_STARTER_WEAPON은 worldProductId 공란이다. GDD부록12:605의 판매 준비 상태를 유지하며 synthetic 미수령 권한의 소비를 검증했을 뿐 현재 실제 구매/영수증 발급을 입증하지 않는다.
- `073648` 로컬11사례 PASS: codec 거절·저장 전 오류/예외·두키 반영 후 오류/예외·Inventory/Core ACK누락7경우에 성공응답0·로컬payload exact복원. 불확실 저장은 계정 차단/추가저장0, 저장본 재로드 후 재수령·중복요청은 무기1개/완료flag/양쪽version2가 함께 남았다. 실제 CSV의 wp_shadow_twinblade·wp_guardian_blade·wp_sword_1302011·wp_staff_1382006 생성4경우는 각각 계정귀속·분해불가·Lv7·빈각인3칸·저장1회를 확인했다.
- `72c525` 추가6사례 PASS: 권한없음/잘못된선택/가득찬창고/고정item충돌/완료후다른선택은 불필요한 저장이나 기존물건/권한 변경이 없었다. 잘못된선택을 바로잡거나 공간을 확보하면 동일 권한으로1회 수령했다. 저장 후 shop projection 예외는 계정 차단되지만 완료 저장본이 유지되고 재로드/재시도 후 추가지급·저장0이다.
- `a953a2` 실제 SendApplicationResult→SendLegacyResult 이후 전달 포트의 예외/무응답2사례 PASS. 전달예외는 fresh-load 후, 무응답 유실은 현재 준비세션에서 같은 요청 재전송 후 성공하며 각각 무기1개/지급저장1회를 유지했다. 전11·6사례는 재실행하지 않았다. **합계19사례**는 Lua5.4의 순차 요청 및 전키반영/미반영 대역 결과다. ACK부족은 실제 부분저장 도달성 증거가 아니며 native원자성·RPC전달·동시서버·실제재접속은 미검증이다.
- 원문 Claim/ClaimState/WeaponChoices·EquipmentCatalog.BuildInventoryItem/ApplyOption·각인생성·요청인증/계정직렬화·UoW/manager/Coordinator를 실행했다. JSON·Entity/신원 준비·rate admission·native저장/응답·CSV전달·domain직렬화·shop projection은 명시 대역이다. 독립 읽기 /root/donation_guard_check는 실제4종·accountBound/3칸·중복/충돌 거절과 GDD 일치를 확인(6e5e82), 파일 수정/시험 실행 없음.
- GDD본문322·부록12:603–605·Architecture724·StateMachine414–419·DATA_EDIT_HERE363의 평생1회/창고부족보존/동일선택중복/Inventory+Core 원자저장과 일치한다. 구현 수정 없음, 문서 영향 없음. `d6b470` 관련20파일SHA 및 시작비기록13파일 동일: StarterPackage `f91a9150352f4e241102e6f3f513ffa9cb170efed23eb3d954f6fc1711298cbd`, EquipmentCSV `d300fe1a6d151578d848104dc291c385b483c53be20ffb168044b5ba881b6775`. 06950a의git검사는15변경/빈index/동일HEAD·branch/diffcheck0(앞선 검색 no-match와 구분)이다.
- **REJECTED / 로컬19사례 범위, 정체0**. 새 관련변경/실제반례/검증결함만 재개. Contract 원문·추가제약 보존, Maker refresh/build/play/logs 미실행. 다음 미검토는 일반상점 PurchaseShopProduct의 활성상품/주문수량·지갑·아이템 지급 경계다. 월정액·스타터·첫탈출 수령은 반복하지 않는다.

### GENERAL-SHOP-PURCHASE-RETRY-20260915 — 일반 상점의 차감·창고 지급 저장/재전송 가설 기각 (2026-09-15 14:12 UTC)

- 실제 활성 CASH_ENGRAVING_CHAOS는 ShopProductData:7의 결정2/주문서1/주문최대10이며 ResourceLedgerData:70은 STACKABLE이다. RequestPurchaseShopProduct26–37→App248–299→Domain253–316/Support→ledger→Resources+Inventory 저장으로 추적했다. Characters는 UoW에 참여하나 이 상품에서 변경/저장되지 않는다. 영수증은 Resources.appliedOps의 shop-purchase:<actionId> 지문이며 WorldShop 영구키와 구분한다.
- `1b06e1` 로컬14사례 PASS: CODEC·저장전오류/예외·두키반영후오류/예외·각키ACK누락7모드×동일/변경수량 재시도. 실패는3참여payload exact복원/실패응답이며 native불확실은 계정차단·후속저장0이다. 미반영 후재로드는 수량3 또는 변경4로1회구매(결정100→94/92, 주문서4→7/8), 이미반영된 주문은 변경수량을 OPERATION_ID_REUSED로 거절하고 원래수량재시도에 추가차감/지급/저장0이다. 실제 Resources.PrepareForPersistence와 요청인증·계정직렬화·UoW/DBManager/Coordinator를 실행했다.
- `a2c274` 추가6사례 PASS: 주문0/11·재화부족·stackables누락은 저장/상태변경0, 실제최대10은 결정20차감/주문서10추가/중복저장0, 같은ID 다른상품은충돌거절. `e48e84` 응답전달유실/예외2사례 PASS: 이미성공한 저장은 유지되고 현재세션 또는 fresh-load 후동일요청에서 최종결정94/주문서7/지급저장1회. 앞선14/6은반복하지 않았다. **합계22사례**에서 선정한 현재주문 실패·재시도 가설을 기각한다.
- 독립읽기 /root/donation_guard_check(ecf617/432e14): 실제상품·원장목적지·수량/가격 문서일치. 기존tests의숫자분류검사, security_hardening_cases430–456의유료callback stub, fixtures의로그메타데이터는 이번일반상점 저장경계검증이 아님을 확인했다. 기존harness/login fixture를 재사용해 부족한경계만 실행했으며 작업자는 파일변경/시험실행없음.
- GDD본문324·부록12:403/553·Architecture의ledger/UoW·DATA_EDIT_HERE101/120–124와 현재동작일치. StateMachine/ASSET_EDIT 식별자 조회에서 변경할 관련서술을 찾지 못했다. 구현수정없음, 문서영향없음. `228124` 관련11SHA: ShopSupport `6d5f60d59fc4889f4be11977fb728aaa22f9fdd24991efe4a7764c05e5c88e08`, LedgerDomain `894df1c07bef9c947f499fcffe7163c1100f28951dc473fea1c5a79c01c6738e`; 공통 저장/fixture지문은d6b470. 원래15변경을보존하며 이번코드/시험파일변경없음.
- **REJECTED / 순차요청·현재주문영수증 보유범위, 정체0**. JSON·Entity/신원준비·rate admission·CSV전달·domain codec·shop projection·native저장/응답은대역이다. 전키반영/미반영을주입했으며 ACK부족은실제부분저장증거가아니다. Maker refresh/build/play/logs·실제RPC/재접속·native동시성미검증. 영수증정리이후장기재전송/누적보유량최대경계까지종결하지않는다. 새관련변경/실제반례/검증결함만재개; 다음은 CASH_ROSTER_SLOT 마지막정원확장의 Resources/Characters 경계다.

### GENERAL-SHOP-PURCHASE-RETRY-20260915 / ROSTER_SLOT — 마지막 정원 확장·정원 소비 경계 기각 (2026-09-15 15:17 UTC)

- 동일 일반상점 ID의 인접상품으로 이어갔다. 실제 CASH_ROSTER_SLOT는 결정12/슬롯1/활성, CharacterGenerationRule은 base15/maxExtra15이다. 정상 초기화extra0에서 구매로extra14/정원29가 도달 가능하며 마지막주문1은30으로확장한다. 혼돈상품22사례는 반복하지 않았다.
- `f32f12` 로컬7사례 PASS: CODEC·저장전오류/예외·Resources/Characters 전키반영후오류/예외·각키ACK누락에서 실패3참여payload exact복원, native불확실은계정차단/추가쓰기0. fresh-load 후같은주문은결정100→88·extra14→15·두version2·영수증1회이며 Inventory무변경이다. 정원30에서 보존된동일주문은추가저장없이성공, 새ID주문은 ROSTER_CAPACITY_MAX다.
- `9f6c3f` 추가4사례 PASS: 남은슬롯1에서수량2거절·CODEC뒤현재세션즉시재시도·응답유실후재로드최대정원중복/수량변경충돌을 확인했다. 실제 CharacterData.ValidateRosterCapacity와 CharacterMetaDomain.ValidateRosterCapacityData는 현역29/은퇴1의최소인원fixture에서 확장전incoming1거절/확장후허용/현역30후추가1거절이일치했다. 인원판정용필드만공급했으며 전체대원hydration·실제시장Import/스카우트영입실행증거로확대하지않는다. **정원합계11사례**다.
- 독립읽기 /root/donation_guard_check(2c8a00): 정상meta초기화/실제소비자·중복선행판정·GDD본문320/부록12:558과일치, 기존scout_instant_deadline의인위적base0 및스카우트실패검사는이번정원구매를검증하지않는다. StateMachine/DATA_EDIT/ASSET_EDIT 관련조회도추가충돌없음. 구현수정없음, 문서영향없음. 작업자파일변경/시험실행없음.
- `6773ff` 관련7SHA·시작비기록13파일/전체15변경·동일branch/HEAD·빈index보존확인. CharacterData `b817abffaaac3efb374bd06301d63819d5b0398b279b12888ad9889280d38883`, GenerationRule `b208647839d7cb3ed6a817bbec626bf55e1a2584bc1f2bc77bf265d731a086ff`; 공통App/Domain/Support는228124와동일. **REJECTED / 정상base15·보존영수증·순차로컬범위, 정체0**. JSON/Entity/카탈로그전달/codec/projection/native저장·응답은대역이며 전키반영/미반영을주입했다. Maker refresh/build/play/logs·native동시성·실제재접속/영입미검증. 다음은같은ID의 ordinary영수증정리후장기재전송 계약확인으로, 임의영구pin/기획변경없이근거가부족하면정책보류한다.

### GENERAL-SHOP-PURCHASE-RETRY-20260915 / RECEIPT_LIFETIME — 정리 이후 주문 ID 수명 정책 보류 (2026-09-15)

- `e5c4db` 신규 로컬1시퀀스: 실제 일반상점 구매/Resources 정규화/UoW 경로에서 처음 결정1000·주문서4로 원래 주문1건+후속64건을 완료했다. ordinary64개가 남고 원래 영수증은 사라졌다. 저장본 재로드 후 원래 ID 제출은 duplicate=false로 결정870→868·주문서69→70·쓰기65→66이다. 차감에는 상품 지급이 동반된다. 입력 시계 간격만 부여했으며 rate admission/native전달은 대역이므로 실제 엔진 지연 중복 발생 증거는 아니다. 기존 혼돈22·정원11사례는 재실행하지 않았다.
- 현재 RuntimePolicy CSV의 RESOURCE_OPERATION_HISTORY_MAX=64와 PlayerResourceSupport141–190은 ordinary FIFO 상한을 구현한다. Support16–56의 byte watermark도 오래된 unpinned 영수증을 제거하므로 **64는 최소 보존량이나 기간 보장이 아니다**. 일반상점은 WorldShop 영구키와 구분한다. 서버 envelope/IsOperationId/owner/readiness/rate/FIFO는 요청 나이·세대를 검사하지 않는다. 독립 읽기2960d2의 실제 경로 Season26–38→Support283–328/111–118→Component232–255→App248–299와 일치한다.
- 현재 ShopUI714–752와 외형권 caller312–331은 호출마다 새 GUID를 생성하며 이전 구매 ID의 정상 재전송을 찾지 못했다. Load 자동 재시도와 Session 5초 조회 cache는 구매 만료 보장이 아니다. 독립 작업자 /root/donation_guard_check는 읽기만 완료, 파일변경/시험 없음. 관련10SHA는2960d2, 공통 저장/원장 지문은228124/d6b470/6773ff이며 새 소스 변경 없음.
- GDD부록12:50의 일반 중복 방지 문구·부록02의 bounded 기록/영구 유료 영수증 구분·Architecture217–219 및 DATA_EDIT 관련 서술에서 일반상점 ID의 무제한 보존/명시 만료 계약은 찾지 못했다. Architecture의 과거 이력은 현재 정책으로 소급 수정하지 않는다. 구현수정 없음, 문서영향 없음. **보존 중 중복 가설 기각 유지 / 정리 뒤 더 강한 보장 정책 DEFERRED, 정체0**. 재개 조건은 명시 수명 요구, 실제 장기 중복 RPC 증거, 정상 caller의 과거 ID 재전송 추가, 또는 보존 중 반례다. 대안은 현 유한 보존 범위 명시나 요구 확정 후 만료/세대·지속 증거 설계이며, 임의 영구 pin/schema 변경은 하지 않는다. Maker refresh/build/play/logs·실제RPC/재접속 미검증. 다음은 미검토 누적 stackable 상한 경계다.

### GENERAL-SHOP-PURCHASE-RETRY-20260915 / STACKABLE_LIMIT — 저장 스키마 수량 상한 가정 기각 (2026-09-15 15:30 UTC)

- 주 에이전트는 Ledger.Classify134–138/ApplyToPayloads211–215, 실제 Inventory.ValidatePayload170–177, Registry.CollectPayloadsResult294–319, Codec.EncodePayload65–73를 대조했다. 지급량 유한정수 검사는 있으나 누적 stackable 수량 상한/부분지급은 없다. 실제 Inventory 검사도 schema·필수필드 존재이며 PASS_THROUGH 저장이다. 따라서 초기의 '저장 스키마 보유량 상한 초과 구매' 전제는 성립하지 않는다. 임의 한도나 극단값 fixture를 만들어 수정 근거로 삼지 않았다.
- ShopProduct CSV7·GDD12:403/553의10은 주문당 수량, InventoryBootstrap의60은 장비칸, PersistenceDomain CSV7의131072는 저장bytes다. ResourceLedger CSV에는 누적한도 필드가 없고 GDD02:201의 비음수integer 이외에 일반상점 누적 최대/초과시 처리 계약을 찾지 못했다. 독립읽기65489e도 일치하며 기존 단일 지급량 정수검사와 누적합산 검증을 구분했다. 파일변경/새시험 없음, 문서영향 없음.
- `caf5db` 관련7SHA·`65489e` 독립6SHA, `c9f1ba` 시작비기록13파일/전체15변경/동일HEAD·branch/빈index보존. **REJECTED / 초기 상한 가정, 정체0**이며 극단 합산 입력 전체의 안전성 종결은 아니다. 명시 보유량 상한·실제 누적자료·도달 가능한 정밀도손실 반례가 생기면 같은ID로 재개한다. Maker/native실행 없음. 다음 미검토는 EQUIPMENT-SWAP-OWNERSHIP-20260915의 두 대원 장착 소유/점유·실패 경계다.

### EQUIPMENT-SWAP-OWNERSHIP-20260915 — 두 대원 장착 참조·저장 실패 가설 기각 / 자동 스냅샷 후속 (2026-09-15 15:37 UTC)

- 실제 RequestSwapEquipment60–73→App635–666→Inventory893–910→Support208–285를 실행했다. 소유자는 슬롯 참조에서 해석하며 두 장비의 boundCharacterId/두 슬롯과 양쪽 equipmentVersion을 함께 변경한다. CharacterData457–469의 호출 두 번은 최신 payload를 각각 읽어 이전 대원의 증가를 보존한다.
- `5c33ca` 로컬7사례 PASS: CODEC·저장전오류/예외·Inventory/Characters 두키반영후오류/예외·각키ACK누락. 거절은 양쪽payload exact복원·성공응답0, 불확실저장은계정차단/후속쓰기0이다. 저장본재로드/동일요청재시도 후 두slot/두bound참조가교체되고 Inventory version7→8·Characters3→5·대원equipmentVersion2/4→3/5가1회만남는다. 보존된현재요청의중복은추가쓰기0이다.
- `5b8766` 추가6사례 PASS: 받는/원소유대원의 retired 및 runLock 네경우는쓰기/변경0, 받는칸이비어있으면 원소유칸을비우고 양쪽버전1회증가, 응답유실/재로드재전송도쓰기1회를유지했다. 중간4b350e는연속fixture의 last_result 초기화누락 assertion이며 실제코드결함이아니다. **합계13사례**는 실제 method 경계용 최소대원/장비fixture이며 전체대원hydration·장비생성검증은아니다. JSON/Entity/신원·rate/native저장/RPC·codec은대역, 실제부분commit/동시성증거로확대하지않는다.
- 독립읽기 작업자가 발견한 인접 후보: 자동시작은 PendingJobs+Resources만저장하며 일반RUNNING/CLAIMABLE에서대원runLockId가비어있을수있다. swap은pending job을조회하지않고, 새자동/수동출정은선택대원의eligibility와현재장비snapshot을읽는다. 기존자동frozen장비와대조하는guard는확인되지않았다. GDD13:343의탐험완료전다른소대중복장착금지와충돌가능성이있어 **같은ID/AUTO_SNAPSHOT 분석중**으로남긴다. GDD10:166의파견후장비변경에도기존결과불변과구분하며 시설포함일괄점유금지로확대하지않는다.
- `aea9af` 관련9SHA를확인했고 게임/시험/기획변경없음. 이번13사례소유/실패복원가설은 **REJECTED / 엔진미검증, 정체0**. 문서영향없음; 자동장비재사용후속은다음실제snapshot/eligibility 재현에서판정한다. Maker refresh/build/play/logs·native저장/실제재접속은미실행이다.

#### AUTO_SNAPSHOT — 같은 장비의 다른 소대 재사용과 최소 수정 범위 (2026-09-15)

- `2c0b8f` 새로컬2사례: 자동RUNNING/CLAIMABLE의 원소유자beta는실제HasActiveJobForCharacter/GetEligibility에서JOB_LOCKED이나runLockId는빈값이다. 실제swap RPC/UoW로wp_scout_dagger에대응하는장비b를다른소대alpha에게이전/저장하면 원래frozen장비공격15가유지되고 새auto/manual squad검사도통과하며장비공격15를생성한다. 지급된장비수가복제된것이아니라같은인스턴스효과가두탐험입력에중복된다. 앞선13사례는반복하지않았다.
- 실제실행: swap·Inventory장비집계/ProjectCombatSnapshot·active-job/대원eligibility와정규화·두squad검사. combatant wrapper는비장비계산을제외하고실제Inventory projection을호출한다. job등록/frozen보존은해당원문형태를입력한포트이며전체auto시작/두번째출정commit/native실행증거는아니다. 스킬규칙/카탈로그준비·JSON/Entity/codec/native저장·RPC대역한계유지. 3f2fca는JSON키순서동일성assertion오류이며2c0b8f에서내용/원래projection불변으로수정한뒤통과했다.
- GDD13:343의완료전다른소대중복장착금지와코드상반례가충돌한다. GDD10:166의파견후변경에도기존결과불변을보존하려면 원본장비ID를파견시보존하고Equip의새item·Swap양방향이동을검사해야한다. 현재boundCharacterId/대원점유만차단하면Unequip→다른대원Equip우회가남거나기존자동중장비변경전체를축소한다. 독립읽기4809f4/f889d8의점유표·8674b1의수정범위와일치한다.
- **수정 DEFERRED / 부족한 예약수명·기존작업정책, 정체0.** 현재job.snapshot은squadId/memberIds,장비스냅샷은slot/level·합산값뿐이라기존원본인스턴스를정확히복구할수없다. TakeOver273–295는Pending job을삭제하고ActiveRun으로이전하므로예약도원자이전/조회가필요하다. ClaimFinalize415–418은snapshot을archive참조로축소한다. 재개조건은필드없는기존작업의처리(기존수명종료까지한계유지또는명시제한),예약해제시점(CLAIMABLE/정산확정),같은소대내이동범위의정책확보다. 신규예약도입·인계/취소/정산실패복원까지한변경으로검증하는대안을보류목록에남기며부분guard/추측backfill/전체점유금지를구현하지않는다. 게임코드·기획문서변경없음; Maker/native미검증. 다음은에너지자연회복시계경계다.

### ENERGY-RECHARGE-CLOCK-20260915 — 자연회복·초과 소비 시계 가설 기각 (2026-09-15 15:49 UTC)

- 실제 PlayerResourceRule CSV2–4의자연회복상한100·360000ms/1·STANDARD비용10은GDD12:261–267/587 및본문303과일치한다. 100은보유상한이아니며원정대레벨업100추가/초과보존·100미만소비시점부터회복재개가계약이다. 독립bf72c2/9dd078에서같은규칙과기존fixture를확인했다.
- 기존 tools/msw/fixtures/expedition_level_energy_checks.lua는Maker server_main용이고과거실행근거는찾지못했다. `05fde6`은그원문의27–41행만로컬Lua54에서재사용하여130→120→110→100/대기시누적없음/소비90부터새일정/직전90·정각91/장기100·시각0을확인했다. 전체fixture의레벨업·마이그레이션·환불검사를실행했다고확대하지않는다.
- 같은실행의신규5경계 PASS: 시계역행시payload불변,부족량의빈일정은현재+1간격게시,105→95소비후직전95/정각96,진행중추가소비가다음시각을밀지않음,serialize/restore후같은소비ID재전송이차감/시각재설정/게시없음. 실제ResourceComponent/Support/cache를호출했으며JSON/카탈로그전달·시계입력은포트다. 앞선83d493은CSV열명을value로쓴준비오류로사례실행전중단,제품결함아니다. 신규script/test파일생성없음.
- `595f6e` 관련7SHA, fixture `fb27f752d9333bf62259090f9e5f4508be0e62e80e7cdcf6735e4b43f3a91b15`; 기존persistence_architecture의시각정리/version검사·취소/환불종결은반복하지않았다. **REJECTED / 기존시계1시퀀스+신규5경계, 정체0**, 게임구현변경없음·문서영향없음. Maker refresh/build/play/logs·전체server_main/native저장/재접속/레벨업정산은미실행. 다음은같은일반상점ID의COSMETIC영구소유경계다.

### GENERAL-SHOP-PURCHASE-RETRY-20260915 / COSMETIC — 영구 소유·저장 실패·영수증 정리 후 재구매 가설 기각 (2026-09-17 04:06 UTC)

- 재개 `0ec5fd`에서 실제 root C:/DungeonExplorers, branch feature/ui4, HEAD df611da6660e0135847a915916de15da0ebb17e6, index 비어 있음과 지침12개 해시 동일을 확인했다. 시작은 12 tracked 변경+SourceAssets/UI_Redesign/이며 이전 Control의 feature/ui3/15항목과 구분한다. `1979b1`에서 기록3개를 포함한36파일의 해시를 시스템 임시 baseline.json에 저장했고 `217d8e`에서 모두 동일했다. 중간에 나타난 SourceAssets/UI_Redesign_v2/는 이 단위가 생성하지 않았으며 보존한다.
- 현재 ShopProductData.csv:13의 CASH_WING_AURORA는 결정16·COSMETIC·WING_AURORA_ANGEL·수량/주문상한1이다. Catalog:221–224가 복수 외형 지급 정의를 거절한다. Domain:253–316 → ShopSupport:67–68/120–121은 보유권을 차감 전에 확인하고, 차감/소유권/구매 영수증은 같은 Resources 초안에 기록한다. Application:248–299의 UoW는 실제 변경 도메인만 저장한다. 소유 소비자는 CharacterMetaApplicationLogic:321–341/588–595에서 같은 convenience.cosmetics를 조회한다.
- `b9b264` 로컬7사례 PASS: 정상, codec거절, 저장 전 오류/예외, 저장 반영 후 오류/예외, Resources ACK누락. 실제 Application·Resource Component·UoW·Coordinator를 기존 login fixture/harness에 연결했다. 실패 응답은 SAVE_FAILED·메모리 원본 복원, 불확실 저장은 요청 readiness 차단이었다. 저장본을 다시 주입한 뒤 재시도/동일ID/새ID를 확인하여 결정100→84와 소유권/영수증1개를 보존했고 중복·기보유 거절 시 추가 저장0회, Characters/Inventory 원본 불변을 확인했다.
- `cb2e88` 별도 도메인5사례 PASS: 주문수량0/2, 잔액15, 보존된 action의 수량 변경, 최초 날개 구매 뒤 실제 혼돈 주문서 도메인 구매64건. 마지막 사례는 최초 영수증 소실을 먼저 확인하고 실제 Resource PrepareForPersistence·직렬화/복원을 거쳤다. 결정1000→856·주문서64·날개 소유권true를 유지하며 원래ID/새ID 모두 SHOP_ALREADY_OWNED·mutated=false·추가 차감 없음이었다. 이64건은 도메인 호출이며 저장 IO 65회를 실행했다는 뜻이 아니다.
- Python3.13.14/Lua5.4. JSON·Entity·선택 CSV의 전달·codec 수집·화면 projection·native IO는 명시적 포트다. 불확실 저장의 반영 여부를 각각 주입한 결과이며 실제 서비스의 오류 반환 계약을 단정하지 않는다. 첫 실행은 AccountOperation으로 Application을 감쌌고 RPC는 실행하지 않았다. 두 번째는 도메인/정리 경계다. Maker refresh/build/play/logs·실제 저장/재접속·아바타 렌더링은 미실행이다. 검색 batch2개는 보안 상태 판정 실패로 차단됐으나 직접 읽기·단일 검색·실제 검증 명령은 성공했다.
- `217d8e`에 소스/CSV/fixture19개의 SHA 목록과 집합 지문 6d93f654ab0879e3953d8eae925901f6ad27ba1e60c62dcc2bd3c041e74e8c4a, Lua 모듈 지문이 있다. 실행 입력/명령은 b9b264·cb2e88에서 확인한다. **REJECTED / 로컬12사례 범위, 정체0. 게임/회귀 파일 변경 없음·문서 영향 없음**: GDD부록12:557의 가격/영구권리와 DATA_EDIT_HERE:125의 권리형 정의가 현재 구현과 일치한다. 새 관련 변경·실제 반례·검증 결함에서만 재개한다. 다음은 HandleCustomizeParts의 토큰/외형 저장 경계이며 db138c에서 기존 응답 검토가 이 명령의 검증은 아님을 확인했다.

### CHARACTER-META-WALLET-REPLAY-20260917 — 이름·외형 재적용 차단 및 호스트 검사 복구 (2026-09-17)

- 기존 미등록 `character_meta_wallet_receipt_regression.py`를 수정 없이 실행해 Customize/Rename × 동일/변경 payload 네 재전송 반례를 재현했다. 무료 성격 선택도 메타 FIFO를 사용해 캐릭터 영수증이 지갑 영수증보다 먼저 사라질 수 있고, 기존 Application은 `SpendWalletOnce`의 `ok=true, mutated=false`를 새 변경으로 오해했다. `CharacterMetaApplicationLogic`의 두 변경 경로에 `spent.mutated == true` 조건만 추가하여 기존 영수증 재시도는 해당 변경/commit을 하지 않게 했다.
- 변경 후 메타 회귀 4/4 메서드·24개 하위 사례 통과와 독립 읽기/재실행을 확인했다. 정상 비용 1회, 즉시 중복, 메타 이력 정리/재로드 후 동일·변경 입력, codec 거절, 저장 전후 오류·예외·ACK 누락, 실패 복원·재시도, 잘못된 입력·점유·잔액 부족을 포함한다. 저장·정규화·응답 projection 일부는 명시적 포트이며 실제 RPC/native 저장/재접속 검증은 아니다. 응답의 기존 별도 스냅샷 갱신을 무조건 무저장으로 주장하지 않는다.
- 메타 회귀를 lifecycle/core와 README에 등록했다. 별도 기존 검사 보완은 타이밍/게임 구조의 실제 Logic preload 두 줄과 승급 가속의 호환용 하위 경계/현행 FEATURE_DISABLED 검사 분리다. 기존 행동 assertion은 보존하고 현재 비활성 Application의 무차감·무저장 검사를 추가했다. 세 파일 수정으로 네 영향 묶음이 승급 6/6·타이밍 10/10·투영 6/6·게임 구조 9/9, 합계31/31 통과했다. 투영 테스트 자체는 수정하지 않았다.
- 전체 호스트 71개 파일 묶음을 실행한 결과 fixture 보완 전61/71 통과였다. 해당 네 파일 및 소비자의 전체 실행 종료 후 보완하고 네 파일을 다시 실행한 합산은65/71이다. 남은6은 loading_resolution/ui_architecture/ui_entry_loading/ui_request_ownership와 equipment_motion_hierarchy/architecture_contract이며 통과 판정을 완화하지 않았다. 두 번째 전체 실행이나 release gate 재실행으로 기록하지 않는다.
- 시작 HEAD df611da6660e0135847a915916de15da0ebb17e6와 빈 index를 유지했다. 선행 전투·우편·저장 수정/회귀는 보존했고 이번 게임 수정은 CharacterMeta 한 파일이다. Guide·TDD·Audit 및 실행 목록을 현재 계약에 맞췄다. 시작 해시/전체 로그는 시스템 임시 `de-review-20260917-9g7q86_d`, 네 재실행 로그는 `de-worker2-regressions-20260917`에 있다. 별도 UI 시안의 외부 변경에는 손대지 않았다.
- **DONE / 엔진 미검증·이번 요청 종료.** 객체 소유권·작업 사본·UoW 복원·원자 저장은 유지한다. 독립 시장 검토에서 정상 성공 로드의 도달성이 입증되지 않은 rollback 후보는 수정하지 않았다. 기존 보관/예약 정책 미결은 유지하며 추가 고가치 근거가 없어 클래스 분할·새 최적화·반복 탐색을 하지 않는다. Maker refresh/build/play·다중 서버·native 저장/RPC/실제 재접속과 UI 최적화·커밋·스테이징은 미실행이다.

### HOST-REGRESSION-71-20260917 — 전체 71/71 최종 확인 (2026-09-17)

- 사용자 요청에 따른 후속 보완으로 남은 로딩/UI 세션·이력 대역, 호스트 continue 변환, 역할 등록/생성기 및 창고 뷰포트 계약을 복구했다. 현재 상태 확인에서는 이 변경을 추가 수정하지 않고 `node tools/msw/tests/run_architecture_review.cjs`를 전량 실행했다. 세션91456 최종 출력3d3dfb는 **ok=true, suite=all, passed=71, total=71, exit_code=0**이다. 이전65/71 합산이나 작업자 개별 통과 보고를 새 전체 실행으로 대체하지 않았다.
- 그룹별 결과: storage7/7, economy13/13, lifecycle17/17, league5/5, exploration15/15, ui7/7, tooling7/7. 기존 여섯 실패 모두 포함한다. 아키텍처 계약은572 scripts/13 payloadOwners/35 screens/70 supportContracts/failures=[]다. 테스트를 제외하거나 실행 목록을 줄이지 않았다. 오래된 배치/Cascade 기대값의 현행 계약 대조와 실제 창고 폭 보정은 감사 보고서 최종 절에 구분했다.
- [최종 출력 선택 필드와 그룹 집계](../../../Docs/Operations/ReviewEvidence/2026-09-17/host_71_verification_91456.json)에 실행 명령·세션/출력 식별자·종료값·Git 확인·제외 범위를 보존했다. 전체 원시 로그나 소스 해시 스냅샷은 아니며, 이 확인에서 별도 입력 지문을 새로 만들지 않았다. Git 확인626bd2에서 diffcheck0·빈index·feature/ui4·HEAD df611da6660e0135847a915916de15da0ebb17e6를 확인했다. 커밋/스테이징 없음.
- **DONE / 호스트 회귀 전체 통과 / 엔진 미검증.** Maker 전용5개는 makerNotRun으로 별도 미실행이다. Maker 빌드·플레이·native 저장/RPC/실제 재접속·다중 서버·별도 release gate 통과와 프로젝트 전체 버그 부재를 주장하지 않는다. 이번 확인의 추가 파일 변경은 결과 요약과 현재 문서 기록뿐이다.

### COMBAT-EVOLUTION-HOST-DEPENDENCIES-20260918 — 전투 회복 회귀의 실제 의존성 누락 보완 (2026-09-18 KST)

- 시작 `8a7cf9`: root C:/DungeonExplorers, feature/ui4, HEAD d9a26eb63f7a630a2eeff9912c876cd410d002ea, tracked/untracked 변경과 staged 변경 없음. 직전 전술·변이 보고서의 미해결 전역 실패 중 회복과 이를 공유하는 전투 경계 두 스위트만 현재 트리에서 실행했다. 과거 78/78을 현재 결과로 재사용하지 않았다.
- 수정 전 재현 `3b89ab`/`fd63d4`, 세션76281: healing 3개 중 1개 메서드(단일/광역 두 하위 사례), combat range 7개 중 3개 메서드(다섯 하위 사례)가 `_UniqueSkillEvolutionCombatLogic` nil로 중단됐다. `HeadlessCombatDamageResolutionLogic:ResolveDamageEffect` 93행과 `HeadlessCombatEffectLogic:AdvanceTick` 11행은 진화 상태 없는 일반 유닛에도 새 Logic을 호출한다. 공통 fixture setup의 로드 목록에는 해당 클래스가 없었다.
- 상태·입력 근거: 회복 fixture는 실제 스킬 CSV를 변환하고 아군 공격자 → 피해 라이벌 → 회복 라이벌 순서의 대기 행동을 입력한다. HP는 유닛 테이블에 있으며 `ApplyHealKindEffect` 251행은 alive/HP를 함께 검사하고, 실제 `StepUnits`와 `EvaluateWinner`가 같은 틱의 행동·사망을 처리한다. 실패는 이 계약의 assertion 전 의존성 오류였다. `UniqueSkillEvolutionCombatLogic`의 ModifyDamage/AfterHit/Tick 실제 본문을 확인한 뒤 `gameplay_domain_review_combat_range_regression.py` setup에 해당 클래스를 로드했다. 게임 코드나 임의 성공 대역, 기존 행동 assertion은 변경하지 않았다.
- 수정 후 `63548c`, 세션49360: **healing3/3 + combat range7/7 = 두 스위트10/10**, 각각 종료0. 정상 회복량·초과 회복 보호막, 사망 대기/확정 대상 회복 차단, 같은 틱 사망의 행동 금지·승패 확정, 사거리와 동시 전멸 정책을 통과했다. [원시 실행 출력·환경·입력 지문](../../../Docs/Operations/ReviewEvidence/2026-09-18/combat_evolution_host_dependencies.json)에 Python3.13.14/Lupa2.6/Lua54, 실행 시각2026-09-17T16:34:37Z 및 입력773개 해시·실행 중 변경0을 저장했다. 해시 수는 커버리지가 아니며 수정 전 원문은 위 도구 실행 기록을 가리킨다.
- **DONE / 문서 영향 없음 / 정체0.** GDD17:126 및 GDD18:951–969의 DEAD terminal·같은 틱 종료 계약과 일치한다. GDD 본문·부록·Guide·Matrix·DATA/ASSET 편집 지침 관련 검색에서 이번 fixture 보완으로 바뀌는 게임 계약은 없다. 카탈로그/README 등록 및 fixture 소비자 두 스위트를 확인했다. 전체 호스트·release audit·Maker refresh/build/play/logs·실제 엔진 저장/RPC는 실행하지 않았다. 기존 미해결 전역 실패를 해결했다고 확대하지 않는다. 다음은 고유 스킬의 예약 시각과 틱 스케줄러 연결 가설이며, 이번 완료 항목은 새 반례/관련 변경 없이는 다시 열지 않는다.
- 최종 `37cf5a`: diffcheck 통과, HEAD/feature/ui4/빈 index 유지. fixture·Control·Status와 새 증거 JSON만 변경됐다. 입력773개 지문 동일, 기존 테스트 메서드7개의 AST 동일, Status 원문 보존·추가만 확인, Control120행, 지침13개 해시 일치. 이 확인에서 테스트를 재실행하지 않았다.

### COMBAT-EVOLUTION-DEADLINE-WAKE-20260918 — 진화 고유 효과의 예약 시각 누락 수정 (2026-09-18 KST)

- 새 근거 `3922b1`/`dbca85`, 2026-09-17T17:05:45Z: 실제 50행 CSV와 vitality Lv2 Cast가 20틱 회복을 예약했지만, 행동 없는 구간에서 `FindNextRelevantBattleTick`은30틱으로 건너뛰었다. 29틱 관찰 구간의 HP는560으로 남고, 같은 authored AdvanceTick을 정수 틱마다 호출하면20틱에10 회복해570이 된다. 진화 초기화가 기존 `nextPassiveHealTick` 경로를 대체했는데 새 유닛별 `evolution` 예약은 scheduler 후보에 없었다. 직전 fixture 수정은 그대로 보존하고 별도 실제 제품 결함으로 확정했다.
- 신규 `combat_evolution_deadline_regression.py` 수정 전7개 메서드에서 **16하위 사례 실패**를 확인했다. 실제 시전/피해가 생성한 DOT·메아리·재연·표식·영역·연결·재생·상태 만료를 정수 틱 실행과 대조했다. 타격이 없는 구간을 분리하기 위한 기절 checkpoint, 동결 교체를 막는 제어 면역 상대, 관찰 상한은 입력이다. 피해/회복 공식이나 실행 결과를 성공 대역으로 바꾸지 않았다.
- 최소 구현은 `UniqueSkillEvolutionCombatLogic:FindNextRelevantTick`(상태 소유자의 읽기 전용 시각 조회)과 `HeadlessCombatLogic:FindNextRelevantBattleTick`의 연결이다. 활성 예약·자연 만료만 포함하며 완료/무효 일정 때문에 매 틱 순회하지 않는다. 효과 공식·수치·순서·RNG 소비 로직은 유지한다. 결과 시각이 달라지므로 규칙은 `placement-hex-56-evolution-v9`; `ExpeditionCombatSessionOrchestratorLogic`의 구버전 결과 전용 gate와 `UniqueSkillEvolutionFixtureLogic`의 기대 버전을 함께 갱신했다. 저장 보상 재정산과 옛 기록 재시뮬레이션은 추가하지 않았다.
- 최종 세션85959, `3516cb` 후속 결과, 2026-09-17T17:21:54Z: **예약8/8 + 기존 회복3/3 + 전투7/7 = Python18/18**, architecture PASS(578 scripts, failures0), 네 명령 모두 종료0. [재현·실패 원문·최종 원문·환경·입력 지문](../../../Docs/Operations/ReviewEvidence/2026-09-18/combat_evolution_deadline_verification.json)에 보존한다. 입력796개는 실행 중 변화0이며 이전 증거 SHA와 변경 지문만 저장해 전체 목록을 중복하지 않았다. 수정 중 새 메서드 선언 들여쓰기의 로드 오류는 본인 패치에서 바로잡았고 공통 하네스 규칙을 완화하지 않았다.
- 관찰 결과: vitality Lv2의 회복은20/40/60/80/100틱에10씩 총5회, 메아리는4/8틱, 재연은12틱이다. 재시전은 새 예약으로 대체하고 사망은 대기 타격을 취소한다. 완료 후129틱 구간의 실제 실행 틱은1/20/40/60/80/100뿐이며, 주기 효과가 없는 Lv1은1틱만 실행한다. 10계열의 선택된 단계·입력 검증이며 전부50단계의 실제 Maker 전투를 실행한 결과로 확대하지 않는다. 재생 gate는 실제 메서드, 렌더링/타이머는 포트이고 생산자 버전은 정적 확인이다.
- 문서: Architecture Guide 및 GDD09·17·18의 현재 버전·효과 순서·시각 소유권을 갱신했다. GDD 본문/13의 고유 스킬 계약, StateMachine_Matrix, DATA_EDIT_HERE·ASSET_EDIT_HERE에는 새 충돌이 없어 유지했다. 현재 수치·기획은 보존하며 과거 Maker 로그/source pin/expected fingerprints는 고치지 않았다. 새 회귀는 exploration/core와 README에 등록했다.
- **DONE / 엔진 미검증 / 정체0.** 최종9f379f에서796개 지문, 할당 밖 메서드 본문, HEAD/빈 index, diffcheck, 등록1회, Control120행, 이전 Status 원문 보존을 확인했다. Maker refresh/build/play/logs·native RPC/저장·실제 재접속·전체 호스트·release audit 미실행. 다음은 후속 지시대로 최신 Control의 `SKILL-FRAGMENT-EXCHANGE-20260913` 현행 회귀 실패 검증이며, 이 전투 문제는 새 관련 변경/반례 없이는 재개하지 않는다.

### SKILL-FRAGMENT-EXCHANGE-20260913 — 진화 카탈로그 추가 이후 회귀 의존성 보완 (2026-09-18 KST)

- 후속 지시의 조건을 최신 Contract·Control·관련 변경으로 확인하고, 현재 다음 행동인 교환 회귀를 수행했다. 과거 히든 보스 격리 패치 인계는 현재 Control의 미완료 항목이 아니므로 별도 소스에 적용하지 않았다. 기존 전투 및 기록16개 변경을 보존했다.
- 수정 전 세션71378/6cd8d9: **4메서드에서20하위 오류, 6.570초, 종료1**. 같은 `_UniqueSkillEvolutionCatalogLogic` nil이 실제 `SkillDefinitionCatalogLogic:EnsureLoaded`158행→CanonicalSkillId→GetSkill→Inventory380행에서 발생했다. 현재 제품 로더는 SLOT 카탈로그 준비 여부보다 먼저 진화 데이터의 완전성을 검사하지만, 기존 교환 fixture에는 해당 Logic이 없었다. 재전송·잔액 계산의 기존 제품 결함 가설을 다시 확정한 것이 아니다.
- 최소 보완은 `tools/msw/tests/economy/skill_fragment_exchange_regression.py`의 setup이다. 실제 `UniqueSkillEvolutionCatalogLogic`을 로드하고 원본50행 CSV 전체를 native table 포트에 전달했다. 사전 검증을 생략하거나 성공 대역으로 바꾸지 않았으며, 기존 SLOT/economy hydration·저장 전 실패 포트는 유지했다. 제품 소스와 기존4개 테스트 본문/행동 assertion은 변경하지 않았다.
- 수정 후 세션29114/d34e94, 2026-09-17T17:30:01Z: **4/4메서드·25사례 PASS, 6.698초, 종료0**. 등급·별칭8, 거절11, 저장 실패 복원/재시도4, 완료 중복/재수화2사례가 실제 비용·지급·payload·held cache·저장 횟수를 검사했다. [원시 결과·실패 참조·환경·지문](../../../Docs/Operations/ReviewEvidence/2026-09-18/skill_fragment_exchange_dependencies.json)에 저장했다. 테스트4개 AST 동일, 입력798개 실행 중 변화0. 전투796개 지문이 그대로여서 직전18/18와 architecture 결과를 재사용했고 완료 검사를 반복하지 않았다.
- **DONE / 문서 영향 없음 / 정체0.** GDD12:491–500·GDD13:222 및 SkillGradeEconomyData의 비용6/8/10/12·스킬석1개 계약과 일치한다. 본문·09·Guide·Matrix·DATA/ASSET 관련 서술도 이번 test 보완의 영향을 받지 않는다. 기존 회귀 등록을 유지했으며 새 테스트는 만들지 않았다. native 불확실 ACK/RPC/실제 재접속·Maker·전체 호스트·release audit 미실행. 다음은 기존 캐릭터 메타 영수증 회귀의 현행 실패 원인 확인이며, 이 항목은 새 관련 변경·반례·검증 결함 없이는 다시 열지 않는다.
- 최종71c7bd: 입력798개·지침14개 SHA 동일, HEAD/branch/빈 index 보존, diffcheck PASS, 교환 테스트4개 AST 동일, Status 추가만·Control120행 확인. 전체 변경은 tracked14개와 새 파일4개이며 보호/무관 파일의 변경은 없다. 이 확인은 테스트 재실행 없이 기존 결과의 유효성을 검증했다.

### CHARACTER-META-WALLET-REPLAY-20260917 — 외형/성격 회귀의 JSON 비교 정정 (2026-09-18 KST)

- 기존 재개 대상으로 현재 `character_meta_wallet_receipt_regression.py`를 실행한 세션63681/df76ce에서6메서드 중 성격 보존 검사만 PENDING/RESOLVED 두 하위 오류가 발생했다. 지갑 영수증 보존·최초 소비·원자 저장 실패 복원·거절 검사는 통과했다. 이전 지갑 중복 처리 제품 수정을 다시 변경할 근거로 해석하지 않았다.
- 분리 입력은 성격과 선택 상태를 보존했으나 해당 실행에서는 문자열도 같아 순서 차이를 재현하지 못했다. 추적/메모리 내 진단 실행 요청 세 건은 보안 상태 판정 불가로 실행되지 않았다. 기존 비교 조건을 그대로 둔 채 오류 메시지에 실제 피연산자를 추가한 세션51409/7b185c에서 **operationId/appliedCandidate/currentTag의 순서만 다르고 모든 값·자료형이 같음**을 확인했다. 공통 harness150행은 Lua map 순회 순서로 JSON을 만들고, CharacterDataComponent488–497행은 작업 초안을 인코딩/디코딩한다. 성격 계약은 키 순서 보존을 요구하지 않는다.
- 최소 보완은 해당 성격 투영 assertion에서만 `json.loads` 후 키 정렬한 JSON을 비교하는 것이다. 모든 필드·값·JSON 자료형과 불일치 진단 메시지를 유지한다. 공통 JSON 포트·게임 로직·기존 저장 바이트 equality 검사는 변경하지 않았다. 다른5메서드의 AST도 동일하다. 외형 동작 자체가 성격을 바꾸는 결함으로 잘못 보고하거나 게임 소스에 보정 코드를 추가하지 않았다.
- 세션61765/29d9fe, 2026-09-17T17:48:44Z: **기존6/6 PASS, 2.754초, 종료0**. 원래 클래스의6메서드 전부를 unittest 기본 로더로 실행했다. 실행 후 실제 비교 함수에 순서 변경은 허용하고 태그·선택 상태·boolean→number·필드 누락/추가·number→string은 거절되는지 확인했다. 이7개 비교 대조군은 게임 테스트 수에 합산하지 않는다. [원시 실패·진단 피연산자·성공·환경·입력 지문](../../../Docs/Operations/ReviewEvidence/2026-09-18/character_meta_personality_comparison.json). 800개 입력이 실행 중 같았고, 앞선 전투/교환798개 지문을 확인해 성공 결과를 재사용했다.
- **DONE / 문서 영향 없음 / 정체0.** GDD본문391·부록09:808·부록18:654·Architecture Guide416의 외형/성격 독립과 일치한다. Matrix 및 DATA_EDIT_HERE·ASSET_EDIT_HERE 관련 서술에 추가 변경은 없다. 실제 RPC 본문·Application·지갑·UoW·coordinator는 Lua54 실행이며 normalization/선행 성격 선택/snapshot/native Entity·JSON·IO·요청 타이밍은 기존 포트다. Maker·실제 저장/재접속·전체 호스트·release audit 미실행. 다음은 시설 업그레이드 재시도 회귀의 현재 실패 원인 확인이다.
- 최종dab241: 입력800개·지침14개 SHA 동일, 진단 피연산자는 실제로 문자열만 다르고 키 정렬 후 일치, 다른5개 메타 테스트 AST 동일을 확인했다. HEAD/feature/ui4/빈 index·diffcheck·보호 파일 보존, Control120행·Status 원문 보존도 통과했다. 현재 tracked15개·새 파일5개 변경이며 이 확인에서 테스트를 재실행하지 않았다.

### FACILITY-UPGRADE-RETRY-20260913 — 스킬 상한 정규화 추가 이후 회귀 의존성 보완 (2026-09-18 KST)

- 수정 전 세션22251/07c53a→87f6cd: 기존7메서드 중6개 통과, 교관 배치로 lifecycle 영수증을 정리하는1개가 `GetMaximumPowerScoreLevel` 누락으로 중단됐다(0.201초·종료1). `CharacterDomainLogic:BackfillCharacterSkills`89행의 새 소비자는 actual SkillGrowthRuleCatalog getter를 호출하지만 fixture의 부분 메서드 목록과 PowerScores에는 해당 의존성이 없었다. 기존 비용 이중 차감/누락 결함이 재발했다고 해석하지 않았다.
- 최소 보완은 `facility_upgrade_retry_regression.py`에 실제 getter 및 `ParseSkillPowerScoreData` 로드를 추가하고 기존 dataset 포트로 전체15행 CSV를 전달하는 것이다. 레벨 상수를 대입하거나 캐릭터 정규화를 생략하지 않았다. 기존7메서드 AST와 행동 assertion은 동일하고 게임 코드·비용·최대레벨 오류·저장 계약은 변경하지 않았다.
- 세션57799/795df0, 2026-09-17T18:00:47Z: **7/7메서드·8사례 PASS, 0.225초, 종료0**. SCOUT 시작/취소32쌍 및 교관 배치/해제65회가 실제 서로 다른 영수증을 정리한 뒤 올바른 비용을 확인했다. 신규 시설/단계 비용, 최대레벨 FACILITY_MAX, 잔액 부족·잘못된 시설·저장 실패 복원 및 재시도1차감도 통과했다. [실패 참조·원시 실행·환경·입력 지문](../../../Docs/Operations/ReviewEvidence/2026-09-18/facility_upgrade_dependencies.json). 입력801개 변화0, 이전800개 지문이 그대로여서 완료 결과는 재사용했다.
- **DONE / 문서 영향 없음 / 정체0.** GDD02:195·Guide262와 실제 Application408–423의 비용/레벨 원자 저장 계약을 대조했다. 본문·GDD09/12/17/18·Matrix·DATA/ASSET의 관련 서술에 새 영향이 없다. native table/JSON/Entity/시각/snapshot/원자 IO는 기존 포트다. 교관 UI의 복구나 실제 RPC 제공을 주장하지 않으며 Maker·실제 저장/재접속·전체 호스트·release audit는 미실행이다. 다음은 치료 완료·자동 탐험 점유 회귀의 현행 실패 원인 확인이다.
- 최종cf6b8c: 입력801개·지침14개 SHA 동일, 기존7메서드 AST 동일, HEAD/branch/빈 index·diffcheck·보호 파일 보존을 확인했다. 현재 tracked16개·새 파일6개이며 Control120행·Status 원문 보존도 통과했다. 이 확인에서 완료 검사는 재실행하지 않았다.

### INJURY-FACILITY-COMPLETION-20260913 — 치료 회귀의 스킬 상한 의존성 보완 (2026-09-18 KST)

- 수정 전 세션77757/70c68c 및 후속 전체 출력: 자동 탐험 점유10사례는 통과했으나 치료 시작 후10사례가 `GetMaximumPowerScoreLevel` 누락으로 중단됐다(6메서드·11.737초·종료1). 실제 FacilityJobDomain69–92→CharacterDomain89의 정규화 경로와 대조해, 직전 시설 회귀와 같은 스킬 상한 의존성 누락을 확인했다. 이전 점유 가드가 재발한 것으로 판정하지 않았다.
- 기존 `injury_facility_completion_regression.py`의 setup에 실제 getter·`ParseSkillPowerScoreData` 및 전체15행 CSV를 연결했다. 게임 코드·기존6개 테스트 본문/행동 assertion·CLAIMABLE 입력·비용/저장 포트를 변경하지 않았다.
- 세션9785/87d98e, 2026-09-17T18:05:43Z: **6/6메서드·20사례 PASS, 11.855초·종료0**. 점유10·정상/중복2·다른대원/종결auto4·저장실패1·회복제 이후 치료 잠금1·옛작업 종결재전송2를 검증했다. [원시 결과·실패 참조·환경·입력 지문](../../../Docs/Operations/ReviewEvidence/2026-09-18/injury_facility_dependencies.json). 입력802개 변화0, 이전801개도 동일하므로 완료 검사는 반복하지 않았다.
- **DONE / 문서 영향 없음 / 정체0.** GDD02:160–162와 SupportStartLifecycleJob322–327의 점유/중복 계약 및 본문·Guide·Matrix 치료소 경계를 확인했다. 이미 저장된 auto+치료 공존의 취소·환불·부상 세대 이관 정책 보류는 유지한다. native archive 실패/RPC 스케줄링·실제 저장/재접속·Maker·전체 호스트·release audit 미실행. 다음은 job별 시작 비용과 영수증 정리 회귀다.
- 최종b5e47a: 입력802개·지침14개 지문 및 기존6개 test AST 동일, HEAD/branch/빈 index·diffcheck·보호 파일·Status 원문 보존을 확인했다. Control120행, tracked17개·새 파일7개다. 완료 테스트 재실행 없음.

### LIFECYCLE-START-RETAINED-RETRY-20260913 / EVICTED_START_RECEIPT — 현행 회귀 의존성 보완 (2026-09-18 KST)

- 세션99241/a9eec7에서5메서드·6하위 오류(0.013초·종료1)를 재현했다. 원인은 교관64/65회 배치 경로의 스킬 상한 getter 미로딩이며, 직전 시설/치료와 같은 의존성 누락이다. 기존 `lifecycle_start_cost_binding_regression.py`에 실제 getter·`ParseSkillPowerScoreData`와15행 CSV만 연결했고5개 test AST와 모든 행동 assertion은 그대로다.
- 세션80599/51301f, 2026-09-17T18:09:51Z: **5/5·7사례 PASS, 0.262초·종료0**. 자연 영수증 정리 후 새 job 차감, 보존된 중복·새 action, 잔액 부족 및 저장 실패 복원/재시도, 구 비용 영수증 호환을 확인했다. [전후 원시 실행·입력803개 지문](../../../Docs/Operations/ReviewEvidence/2026-09-18/lifecycle_start_cost_dependencies.json). 이전802개가 그대로여서 완료 결과는 재사용했다.
- **DONE / 문서 영향 없음 / 정체0.** GDD02:194·Guide261 및 Support344–353의 job별 비용 결합과 일치한다. 제품 수정·신규 테스트·등록 변경은 없으며 과거 무차감 job 소급 정산 보류를 유지한다. 실제 시나리오는 SCOUT·교관 입력이고 native 저장/RPC/Maker·전체 호스트·release audit 검증은 아니다. 다음은 승급 시작 자동 탐험 점유 회귀다.
- 최종82726e:803개 입력·14개 지침·기존5개 test AST 및 HEAD/branch/빈 index 동일, diffcheck·보호 파일·Status 원문 보존 통과. Control120행, tracked18개·새 파일8개이며 완료 테스트 재실행 없음.

### PROMOTION-AUTO-OCCUPANCY-20260914 — 승급 시작 회귀의 스킬 상한 의존성 보완 (2026-09-18 KST)

- 수정 전 세션1124/08c91d: 자동 점유5사례·승급 상한 거절은 통과하고 나머지8사례가 스킬 상한 getter 미로딩으로 중단됐다(5메서드·0.015초·종료1). 독립 setup이므로 앞선 fixture 수정이 전파되지 않았다. 기존 `promotion_auto_occupancy_regression.py`에 actual getter/CSV parser와15행 데이터를 연결했고5개 테스트 본문·assertion·제품 규칙은 유지했다.
- 세션73079/921189, 2026-09-17T18:13:55Z: **5/5·14사례 PASS, 0.011초·종료0**. 미정산 자동5상태 거절, 정상/타대원/종결auto3, 기존 성장·수동 잠금4, 잔액 부족1, 저장 실패 복원/재시도1을 확인했다. [전후 원시 결과·입력804개 지문](../../../Docs/Operations/ReviewEvidence/2026-09-18/promotion_occupancy_dependencies.json), 이전803개 결과를 지문 확인 후 재사용했다.
- **DONE / 문서 영향 없음 / 정체0.** GDD02:160–162·Support322–327의 승급 시작 점유 및 보존된 시작 ID 계약과 일치한다. 이번 검증은 시작 경계이며 승급 완료·성격 선택 UI, native RPC/저장·Maker·전체 호스트·release audit는 실행하지 않았다. 다음은 은퇴 시작의 자동 탐험 점유 회귀다.
- 최종b75d5c:804개 입력·14개 지침·기존5개 test AST 및 HEAD/branch/빈 index 동일, diffcheck·보호 파일·Status 원문 보존 통과. Control120행, tracked19개·새 파일9개이며 완료 테스트 재실행 없음.

### RETIREMENT-AUTO-OCCUPANCY-20260913 — 은퇴 시작 회귀의 스킬 상한 의존성 보완 (2026-09-18 KST)

- 세션58670/63725f에서 점유4사례는 통과, 나머지6사례는 actual CharacterDomain 상한 getter 미로딩으로 중단됐다(5메서드·0.012초·종료1). 기존 `retirement_auto_occupancy_regression.py`에 getter·실제 CSV parser 및15행 PowerScores를 연결했다. 기존5개 test AST·assertion과 제품 시작 규칙은 변경하지 않았다.
- 세션94239/cdcb9c, 2026-09-17T18:19:44Z: **5/5·10사례 PASS, 0.007초·종료0**. 세 보상 방식/일반 시작의 점유 거절, 정상·타대원·종결auto와 보존된 재전송, 수동 잠금·미달 레벨 거절 및 저장 실패 후1job 복원을 확인했다. [전후 원시 실행·입력805개 지문](../../../Docs/Operations/ReviewEvidence/2026-09-18/retirement_occupancy_dependencies.json), 이전804개가 같아 완료 결과를 재사용했다.
- **DONE / 문서 영향 없음 / 정체0.** GDD02:160–162·Support322–327 및395–407의 점유·중복 처리·보상 방식 기록과 일치한다. 실제 보상 claim·대원 제거·INSTRUCTOR 생성 및 native RPC/저장/Maker·전체 호스트·release audit는 이번 범위 밖이다. 과거 auto+retire 공존 복구의 정책 보류를 유지하며 다음은 은퇴 보상 claim 재시도다.
- 최종e95be6:805개 입력·14개 지침·기존5개 test AST 및 HEAD/branch/빈 index 동일, diffcheck·보호 파일·Status 원문 보존 통과. Control120행, tracked20개·새 파일10개이며 완료 테스트 재실행 없음.

### RETIREMENT-CLAIM-RETRY-20260913 — 보상 수령 회귀의 스킬 상한 의존성 보완 (2026-09-18 KST)

- 수정 전 세션13496/f24811에서5메서드·6사례가 작업 생성 단계의 상한 getter 누락으로 중단됐다(0.011초·종료1). 기존 `retirement_claim_retry_regression.py`에 실제 getter·CSV parser와15행 PowerScores를 연결했으며5개 test AST·제품 수령/보상 코드·모든 assertion은 유지했다.
- 세션42435/9267ce, 2026-09-17T18:26:29Z: **5/5·6사례 PASS, 0.354초·종료0**. 실제 SCOUT32쌍으로 재화 영수증을 정리한 뒤 완료 보상 재지급 차단, 즉시 중복, 저장·사실 staging 실패의6도메인 복원, 옛 연결의 보상 없는 정리를 확인했다. [전후 원시 실행·입력806개 지문](../../../Docs/Operations/ReviewEvidence/2026-09-18/retirement_claim_dependencies.json), 이전805개가 같아 완료 검사를 반복하지 않았다.
- **DONE / 문서 영향 없음 / 정체0.** GDD02:197·Guide910·Support459–470의 CLAIMED 중복 처리와 일치한다. 전체 은퇴 경력·특수 편성·목표 진행·native outbox/Drain은 명시된 기존 포트이며 Maker·실제 RPC/저장/재접속·전체 호스트·release audit는 미실행이다. 과거 중복 지급·불완전 CLAIMED의 자료 없는 소급 복구는 보류한다. 다음은 공통게임 회귀의 현행 실패 확인이다.
- 최종9d00d3:806개 입력·14개 지침·기존5개 test AST 및 HEAD/branch/빈 index 동일, diffcheck·보호 파일·Status 원문 보존 통과. Control120행, tracked21개·새 파일11개이며 완료 테스트 재실행 없음.

### COMBAT-EVOLUTION-HOST-DEPENDENCIES-20260918 — 공통게임 초기화와 준비 전투 실패 전달 (2026-09-18 KST)

- 최신 Contract·Control 및 관련 Git 변경 확인 후 Control의 다음 행동을 수행했다. 히든보스 패치 미완료를 전제로 덮어쓰지 않았다. feature/ui4/HEAD d9a26eb63f7a630a2eeff9912c876cd410d002ea, 시작32개 변경 보존. 수정 전 세션86873/72013d는 공통게임9개 중 초기화1개가 `_UniqueSkillEvolutionCombatLogic` nil로 중단됐다(13.443초·종료1).
- Grid76→Mana13→Evolution57에 실제 초기화·카탈로그 호출이 존재하므로 `gameplay_architecture_regression.py`의 독립 준비 코드에 실제 `Initialize`·`EnsureLoaded`·`Get` 및 전체50행 CSV table 포트를 연결했다. 제품·공통 harness·기존9개 Lua 검사 블록과 다른8개 test AST는 유지했다. 세션17488/0ad22d **9/9 PASS,13.692초·종료0**, 새 테스트/등록 변경 없음.
- 인접 실패 경로 하나: 명시적 준비 전투 checkpoint의 대원 HP=-1과 유효 배치로 실제 `SupportStartPreparedCombat` 및 `ApplyManualCommand`를 실행했다. 세션72903/997fe6, 2026-09-17T18:46:04Z에 `MEMBER_HP_VALUE_INVALID`, draft 확정 표식 false 복구, 같은 요청2회의 version4·저장 bytes·PREPARING·HP·화물 보존을 확인했다. HP Domain84–86→Support705의 전투 전 반환·828의 표식 복구·Component501의 게시 조건과 일치해 **이 오류 전달 누락 가설을 기각**했다. 전투 호출 횟수는 계측하지 않았다.
- [전후 원시 출력·인접 입력/결과·환경·808개 지문](../../../Docs/Operations/ReviewEvidence/2026-09-18/gameplay_architecture_dependencies.json). 7cef2a에서 이전806개 지문과 시작32개 변경이 모두 그대로임을 확인해 완료 테스트는 재실행하지 않았다. 계측용 메서드 교체를 포함한 임시 요청2회는 실행 전 도구 보안 판정으로 차단됐고, 제품 메서드를 교체하지 않은 입력 기반 검증만 근거로 사용했다.
- **DONE / 문서 영향 없음 / 정체0.** GDD17:239–248/252–256·Guide190/877·Matrix388·DATA244와 현재 동작이 일치한다. native table/Entity/JSON·CSV 접근은 포트, 전체 조우 생성·Maker refresh/build/play/logs·실제 RPC/저장/재접속·전체 호스트·release audit는 미실행이다. 다음은 히든보스 조우 호출의 현재 코드와 기존 재현·격리 패치 산출물 대조이며, 이번 완료 문제는 새 관련 변경/반례에서만 재개한다.
- 최종1b7cbf:808개 입력·14개 지침·시작32개 변경 보존, HEAD/branch/빈 index·diffcheck 통과. Control120행·Status 추가만 확인했으며 테스트는 반복 실행하지 않았다.

### HIDDEN-BOSS-COLLISION-COMBAT-20260918 — 히든 보스 NPC 이동 충돌의 전투 누락 (2026-09-18 KST)

- 최신 다음 행동을 수행했다. 과거 인계의 격리21검사·패치 경로와 ID는 찾지 못해 해당 통과를 재사용하지 않았다. feature/ui4/HEAD d9a26eb63f7a630a2eeff9912c876cd410d002ea, 시작34개 변경은 시스템 임시 `de-hidden-collision-review-273coe0m/baseline.json`에 기록했다.
- 현재 원인: HiddenBoss 충돌의 NPC 분기는 pendingNodeBattle를 생성하지 않고 전투력 생존 boolean만 ResolveNodeBattle에 넘겼다. Node327–329는 pending=nil을 처리 없음으로 반환하고, 바깥 충돌 코드가 약한 NPC를 DEFEATED로 바꿨다. 세션12276/4a174e에서 전투 호출0·HP100%·보스HP1000을 실제 재현했으며 유효한7개 회귀에서10개 assertion 오류가 발생했다. 최초 CSV열·legacy helper 로드 오류는 준비 단계 실수로 분리했다.
- 제품 수정1파일: 기존 Node.SupportHandleHiddenBossNode로 양방향 조우의 pending/key를 통일하고 NPC는 AutoExplorationCombatLogic의 실제 HP·보스 잔여 HP·보상 결과 경로를 사용한다. 기존 진행 중인 노드 전투·원정대 조우를 덮어쓰지 않고 처치 후 같은 이동의 다음 파티 처리를 중단한다. StepHiddenBoss가 전투 오류를 상위에 전달하며 NPC 종료는 플레이어 탐험 종료로 확대하지 않는다. 이동·추격·전투 공식·카탈로그 수치·엔진 규칙 버전은 변경하지 않았다.
- 동일 시험 SHA로 세션16905/441d04 **7/7 PASS,1.989초**. 반대 방향 노드 진입 실패 검사1개를 추가한 최종 세션35127/9cc098, 2026-09-17T19:07:47Z는 **충돌8/8(1.998초)·기존 히든HP투영1/1(1.545초)·architecture PASS(578scripts)**, 모두 종료0이다. [수정 전/후 원시 출력·환경·813개 입력 지문](../../../Docs/Operations/ReviewEvidence/2026-09-18/hidden_boss_collision_verification.json)에 저장했고 실행 중 변경0이다.
- 인접 경계 조사: NPC가 보스 노드로 진입하는 기존 SupportHandleHiddenBossNode→SupportResolveNpcStopReason→Auto 경로는 잘못된 전투 대원 ID를 `MEMBER_HP_INVALID`/`SIMULATION_ERROR`로 전달했다. 전투 호출1회, HP 적용 거절, 기존 HP·pending·보스HP1000·플레이어 ACTIVE 보존을 확인해 같은 오류 전달 누락 가설을 기각했다. 해당 경로 제품 변경 없음.
- 문서 영향은 GDD10 조우 처리·Matrix 시작/오류 행·Guide 소유권 설명에 반영했다. 회귀는 exploration/core 및 README에 등록했다. GDD본문·DATA_EDIT_HERE·ASSET_EDIT_HERE의 수치/자산/데이터 계약은 유지했다. f59425에서 기존 Guide/테스트 등록에 이번 추가만 메모리에서 제거하면 시작SHA와 일치하고, 시작34개 변경 보존 및 제품입력771개 중 해당Logic1개만 변경임을 확인했다.
- **DONE / 엔진 미검증 / 정체0.** 전투 완료는 지정 winner·대원HP·보스HP 결과를 주는 입력 포트이며 자연 전투/공식 검증이 아니다. 실제 충돌·조우 생성·Auto 조정·HP/보스HP·보상 계산은 저자 코드다. 이동/전투 카탈로그·theme·drop기록·trace는 포트이고 현재 가방 마이그레이션·loot roll·전체 탐험·Maker/native 저장/RPC/재접속·전체 호스트/release audit는 미실행이다. 이미 검증한 공통게임9/9·HP입력 경로와 전투 엔진 검사는 관련 메서드 변경 없이 반복하지 않았다. 다음 미검토 후보는 차원 보스 충돌의 전투 오류 전달이다.
- 최종1189ab:813개 입력·14개 지침, 시작34개 변경 및 순찰 메서드 보존·HEAD/branch/빈 index·diffcheck 통과. Control120행·Status 원문 보존·신규 회귀1회 등록 확인, 현재 변경39경로. 추가 테스트 실행 없음.

### DIMENSIONAL-BOSS-STEP-ERROR-20260918 — 차원 보스 예약 이동의 오류 은폐 (2026-09-18 KST)

- 최신 Control의 다음 행동을 수행했다. `ApplyMoveAndResolveCollision`42행이 Auto 전투 반환값을 버리고 `StepDimensionalBoss`가 항상 성공을 반환했다. 기존 Support393–400 및 AdvanceUntilStop20–23은 실패를 그대로 상위에 전달하므로 누락은 이 두 지점이었다. 시작39개 변경·771개 제품입력·14개 지침 지문은 시스템 임시 `de-dimensional-step-review-yj53a9b6/baseline.json`에 보존했다.
- 수정 전 세션88528/6db3a9: 유효한6개 회귀 중 테마 거절의 충돌/Step/Support/Advance 4경계와 실제 보상 로더의 native table 누락 1경계에서 assertion 오류5개를 확인했다. 테마 오류 뒤 NPC가 HP0·ACTIVE·보스ENGAGED인 작업 사본을 가진 채 상위가 성공 `USER_CHOICE`를 반환했다. 보상 누락도 실제 `SETTLEMENT_GRADE_MISSING`이 Auto에서 반환되지만 상위에서 사라졌다. 현재 배포 데이터가 누락되었다는 주장은 아니다.
- 제품 수정은 `ManualExplorationDimensionalBossDomainLogic.mlua`1파일의 반환 검사 두 곳이다. 기존 정상 전투 stop을 수용하고 다른 오류를 반환하며 Step이 실패 결과를 만든다. 정상 NPC 종료의 파티 한정 범위·플레이어 REPLAY·보스HP·결정1개·침식 손실·기존 조우·이동 규칙과 엔진 규칙 버전은 유지했다.
- 동일 시험 SHA 전후 세션68013/8a6c10 **6/6 PASS,2.119초**. 자동 플레이어 성공/실패 검사1개를 추가한 최종 세션5349/6a4924는 **새7/7(2.113초)·기존 침략8/8(11.641초)·architecture PASS(578scripts)**, 각 종료0. [전후 원시 출력·최종 terminal 참조·환경·지문](../../../Docs/Operations/ReviewEvidence/2026-09-18/dimensional_boss_step_verification.json)에 저장했다. 최종 출력은 Core.read의 TDD18:780–812·Control·Status 읽기 응답에 전부 전달됐으며 로그 재수집을 위한 재실행은 하지 않았다.
- GDD10·Matrix·Guide에 이미 출현한 보스의 예약 이동 오류 경계를 명시하고 새 회귀를 exploration/core·README에 등록했다. GDD본문·TDD12.5 및 DATA/ASSET 관련 검색에 추가 영향은 없었다. **예약 이동 단위 DONE / 정체0 / 엔진 미검증**. actor 선택·이동·조우·HP/보스 결과·보상 오류·상위 진행은 저자 코드이며 전투 완료·theme·렌더링 등은 명시적 포트다. 실패 반환은 Run 사본의 자체 복원을 의미하지 않고 실제 저장/RPC/재접속·Maker·전체 호스트/release audit는 미실행이다.
- 다음은 같은 ID의 `INITIAL_SPAWN_CALLER`: `DimensionalInvasionDomainLogic.Advance`의 최초 출현 직접 충돌 호출과 `AdvanceDungeonTick`·게이지 호출자가 오류를 전달하는지 실제 실행으로 확인한다. 해당 경로는 이번 예약 이동 수정의 완료 범위에 포함하지 않는다. 완료된 공통게임9/9·히든 충돌·`MEMBER_HP_VALUE_INVALID` 경로는 새 변경·반례 없이 반복하지 않았다.
- 최종4db718·83e7cc: 시작39개 변경 보존, 관련 문서/등록은 이번 추가만 제거하면 시작SHA와 일치, Status 접두 보존, 지침14개·HEAD/branch/빈 index 동일, Control120행·현재 변경42경로 및 diffcheck 통과. 제품입력771개 중 변경은 해당Logic1개이며 검증을 반복하지 않았다.

### 같은 ID 후속 — INITIAL_SPAWN_CALLER 및 POST_COMMAND_ENVIRONMENT (2026-09-18 KST)

- 후속 지시의 최초 소환 경계를 이어갔다. `DimensionalInvasionDomainLogic.Advance`가 충돌 반환값을 버렸고 `AdvanceDungeonTick` 및 게이지/배우 선택·명령 처리가 실패를 정상 진행으로 바꿨다. 인접한 명령 후 `UpdateEnvironment`와 facade도 결과를 버렸다. 실제 자동 batch와 live 상위는 step 실패를 이미 반환하므로 배우 선택 실패를 그 경계까지 연결했다.
- 유효한 수정 전 세션72094/b94de9: 7메서드 중 오류 전달 경계의13개 assertion 실패, 정상 소환·반복 지급 억제·NPC 패배·플레이어 재생 대기·미발동/timeout은 통과했다. `COMBAT_END`에만 테마 거절을 주어 후속 일반 명령의 테마 오류와 원인을 분리했다. 최초 준비 검사의 기존 void 성공 반환 기대 차이는 수정 전 결함 수에 포함하지 않았다.
- 제품7파일은 침략/환경/facade의 결과 반환, Run의 틱·게이지, Simulation의3개 선택자/진행, Command의 준비·보스 대기·환경 후처리, Auto step의 선택 오류 판별만 수정했다. 수동 `ApplyCommand`의 기존 copy-on-success 경계가 실패 사본을 게시하지 않는 것을 실제 실행했다. 자동 사본 자체의 되돌리기를 추가하지 않았고 실패를 정상 완료로 삼지 않게 했다. 최초 보스 풀/코너가 없을 때의 기존 skip 정책은 별도 미검토로 유지했다.
- 동일 시험 SHA의 세션28191/c83252는 **7/7 PASS,2.145초**. 자동/live 실패 확인1개를 추가한 최종64330/ebccbe는 **새8/8(2.223초), 기존 자동판단4/4(8.571초), 수동응답12/12(1.688초), 변이 침략 등급1/1(1.841초), architecture PASS578**, 전부 종료0. 원시 전후 출력·최종 terminal 참조·7개 변경 지문은 [기존 증거의 initialSpawn 항목](../../../Docs/Operations/ReviewEvidence/2026-09-18/dimensional_boss_step_verification.json)에 추가했다. 새 보고서나 같은 전체 지문 목록을 만들지 않았다.
- **두 경계 DONE / 엔진 미검증 / 정체0.** 첫 소환의 틱·준비 실패와 명령 후 환경 실패는 원래 오류 코드를 유지하며, 실패한 수동 원본 Run은 JSON·틱·명령 인덱스를 보존했다. live Advance도 실패 시 steps/finished를 확정하지 않았다. 전투 완료·테마·그래프 마이그레이션 입장·전역 시계/날씨/intel은 포트이고 native 저장/RPC/재접속·Maker refresh/typecheck/build/play·전체 호스트/release audit는 미실행이다. `.mlua` 반환 선언은 table로 연결했으며 codeblock 등 자동 메타데이터는 수정하지 않았다.
- GDD10·TDD12.5·Guide·Matrix와 테스트 목록을 갱신했다. DATA/ASSET 및 공개 RPC 기획에는 영향이 없다. 후속 시작42개 변경 기준은 시스템 임시 `de-dimensional-spawn-review-1lmu_w1r/baseline.json`이다. 다음은 발동 조건이 충족됐지만 보스 풀/코너 노드가 없는 `SPAWN_DATA` 경로의 유효 입력 도달성과 skip/실패 계약이며, 판정 전에는 기존 동작을 바꾸지 않는다.
- 최종344f2d·1cfd51: 소스/테스트 지문·HEAD/branch/빈 index·지침14개·Control120행·변경50경로 및 diffcheck 확인. 6dcade의 문서/등록 추가분 역검증·Status 접두·기존42개 변경 보존도 통과했다. 기존 JSON 증거의 혼합 CRLF/LF는 후속 직렬화에서 정규화됐지만, 97240a가 원래 줄바꿈을 복원한 메모리 표현의 시작SHA 일치를 확인해 이전 값 보존을 증명했다. 추가 테스트 재실행 없음.

### 같은 ID 후속 — SPAWN_DATA / RETAINED_DUNGEON_REFERENCE (2026-09-18 KST)

- 최신 지시의 생산→검증→상태 적용을 추적했다. 실제 전체 콘텐츠 loader는 누락 테이블·빈 표·끝 던전 행 누락·미등록/빈 몬스터·등급 불일치·기동력0·중복8종을 전부 거절하고 이전 게시 풀을 보존했다(46766/88ed7f). 원본 복구 뒤20개 던전 풀 조회도 일치했다. 처음 probe의 DynamicStackableSkillId 의존성 로드 누락은 보완 후 검증했으며 제품 결함으로 세지 않았다.
- 실제 동결 지도 검증/적용은 누락 지도·빈 노드·누락 참조·잘못된 인접 노드·누락 encounter·끝 노드의 salt 누락6종에서 Run을 바꾸지 않고 실패했다. 검증된3노드 입력과 현재20개 풀의 소환 노드/몹 일치·침식 반영, 수동 복구의 누락 노드 감지·getter 복사본 독립도 확인했다(12137/4f3c3d). 따라서 새 콘텐츠 검증 누락·검증 전 부분 게시 가설은 이 범위에서 기각했다.
- 별도 재개 반례는 확정했다. GDD17:43의 고정 snapshot 계약 및 CreateRunWithGraph166–190/CreateFrozenSession789–818은 현재 카탈로그를 다시 선택하지 않고 과거 dungeonId를 유지한다. 실제 지도 검증을 통과한 ID가 현재 풀에는 없을 때 Advance/틱/명령은 소환 없이 성공하고 명령 인덱스를 증가시켰다. 새2메서드의 수정 전33950/939124는3하위 실패·정상 현재 풀 소환 통과(2.243초). 이는 현재20개 던전 데이터가 잘못됐거나 실제 사용자 저장본에서 발생했다는 주장이 아니다.
- 제품 수정은 `DimensionalInvasionDomainLogic.Advance`의 기존 빈 풀/빈 소환 노드 분기 반환1행이다. `INVASION_SPAWN_DATA_MISSING`을 반환해 이전 단위의 상위 오류·수동 사본 미게시 경계를 사용한다. 같은 테스트 SHA의60244/6da9d3는 **2/2 PASS,2.267초**, architecture PASS578, 모두 종료0. 기존8메서드는 그대로 두고 새 클래스만 실행했다. [기존 증거 spawnData](../../../Docs/Operations/ReviewEvidence/2026-09-18/dimensional_boss_step_verification.json)에 카탈로그/지도 probe·전후 원문·한계·지문을 추가했다.
- **DONE / 정체0 / 엔진 미검증**. 소환 상태를 만들기 전 실패하여 보스/침식/발동 표식을 남기지 않고, 수동 명령의 원본 Run을 보존한다. 원래 콘텐츠 복구·다른 보스 대체·데이터 스키마·수치 변경은 하지 않았다. GDD10·Guide·Matrix와 기존 테스트 목록에 오류 범위를 반영했고 DATA/ASSET·공개 RPC 계약은 유지했다. full loader와 지도/명령은 저자 코드, native table/JSON·전투/시계 등은 포트다. 지도 적용 메서드는 하네스의 들여쓰기 기반 절단을 피하려고 원문을 다음 annotation까지 추출해 실행했으며 공통 하네스·제품 원문은 고치지 않았다. 실제 Maker/저장/RPC/재접속·전체 호스트 검증은 미실행이다.
- 다음 미검토 경계는 침식으로 활동을 취소할 때의 `pendingActivity`·토큰·전역 노드 기능 점유 장부 소유권이다. 실제 활동 생성과 다른 원정대 재사용까지 추적하며, 기존 전투 보존이나 앞선 오류 전달을 새 변경 없이 재검사하지 않는다.

### DIMENSIONAL-EROSION-ACTIVITY-CLAIM-20260918 — 침식 취소·점유 재사용·지연 제출 경계 (2026-09-18 KST)

- 최신 Control을 따라 실제 Node/Activity 생산자→단계별 activityToken·고정 claimToken→전역 점유→ErodeNode→AdvanceDungeonTick→ApplyCommand까지 추적했다. 완료한 소환 데이터·공통게임9/9·MEMBER_HP_VALUE_INVALID 경로는 재조사하지 않았다. 시작50개 변경을 보존했고 제품·기존 테스트·공통 하네스 수정 없음.
- 세션19766/15925b→26273d, 2026-09-17T21:08:41Z: **로컬11/11·종료0**. 채집·실제 함정→채집 전환·상자 해제·이벤트의 플레이어/NPC8사례에서 생성/점유 뒤29→30틱 침식이 활동·토큰·deferred choice와 점유 식별자를 해제했다. 동결 지도·자원 단계·보상·열쇠는 보존되고, 실제 MONSTER 투영/상태 조회/HandleNode를 거쳐 다른 파티가 재사용했다. 취소된 제출은 재사용 전후 모두 MINIGAME_NOT_PENDING/EVENT_NOT_PENDING이며 명령 원본과 새 점유를 바꾸지 않았다.
- 인접3사례: 같은 소유자의 오래된 claimToken도 새 전투 점유를 해제하지 못했고 현재 토큰 해제는 성공했다. 잘못된 노드·누락 run/environment와 중복 침식은 무변경이었다. 다른 파티의 USE_NODE가 침식/취소/새 전투 점유 후 theme 실패를 받으면 실패 사본에만 변경이 남고 수동 원본의 활동·점유·틱은 그대로였다. 이는 실제 ApplyCommand의 copy-on-success 실행이며 자동 in-place 전체/네이티브 저장 검증은 아니다.
- **가설 기각 / 문서 영향 없음 / 정체0.** GDD10:1673–1675와 본문·Guide·Matrix·DATA/ASSET 관련 식별자를 대조했다. [실행 사례·포트·관련19개 SHA](../../../Docs/Operations/ReviewEvidence/2026-09-18/dimensional_erosion_activity_claim_verification.json)에 보존하며 전체258개 입력 지문은 연결된 시스템 임시 결과에 있다. 8ad8b1에서 실행 입력 및 시작 변경이 그대로임을 확인했다. 첫 probe는 미사용 SupportComputeFarmingStagedReward의 로컬 변환 오류로 사례 실행 전에 멈췄으며 필요한 메서드만 로드해 보완했다. 새 회귀 파일이나 성공 대역의 제품 메서드는 추가하지 않았다.
- 감각/함정 선택·일반 이벤트 표·localization·관련 없는 시계/날씨·도착 위치·native JSON/GUID는 명시적 포트/입력이다. 보상 전부나 전체 지도 생성·이동·Maker/실제 저장/RPC/재접속·릴리스 검증으로 확대하지 않는다. 후속 지시의 취소/재사용/지연 제출 및 중간 실패 조건도 위 실행에 포함돼 재실행하지 않았다. 다음 미검토 경계는 저장·재수화 후 EnsureNodeFunctionCooldownSchema의 활동 고정 토큰·침식 후 새 MONSTER 점유 보존이다.
- 최종 d6dda0(2026-09-17T21:14:53Z): 입력258개·지침14개·HEAD/branch/빈 index·Status 기존1384행·시작50개 변경 보존 및 diffcheck 통과. Control120행, 새 파일은 실행 증거1개뿐이며 제품/테스트 변경0·완료 검사 재실행0이다.

### NODE-CLAIM-REHYDRATION-20260918 — 저장된 준비 표식의 노드 기능 버전 검사 우회 (2026-09-18 KST)

- 직전 완료11사례를 반복하지 않고 Control의 저장/재수화 경계를 이어갔다. 현재 v3의 고정 채집 토큰 및 침식 후 전투 점유는 보존됐으나, 실제 EncodeData/CopyJsonSafe/Hydrate가 `runtimeGraphSchemaReady=true`를 보존하고 EnsureGraphSchema718–720이 규칙 버전 검사 전에 반환하는 결함을 확인했다. 64272/64897e의 같은 명시적 저장 입력에서 ready=false는 v1/v2/빈 값을 v3로 정규화하고 v99를 RECOVERY_REQUIRED로 거절했지만, true는 구버전 정규화를 생략하고 v99의 미니게임을 OK로 실행해 TRAP→SITE를 게시했다. 과거/미지원 표식은 검증용 저장 입력이며 실제 사용자 피해 저장본으로 주장하지 않는다.
- 제품 수정은 RunDomain의 빠른 경로에 현재 `node-function-cooldown-v3` 조건·설명을 추가한 부분뿐이다. 기존 정규화·오류 반환·copy-on-success와 현재 v3의 빠른 경로는 유지했다. 새 회귀 `node_claim_rehydration_regression.py`의 동일 SHA로 전40199/196968은6메서드·27입력 중15 assertion 오류, 후33637/93b14f는 **6/6 PASS,1.954초**다. activity-only 구형 토큰, 누락 phase token의 Hydrate 보충, 오래된 점유의 소유자/위치/활동/토큰/종결 상태를 함께 확인했다.
- 인접 실패도 기각했다. v2의 오래된 점유를 정리한 뒤 잘못된 제출 토큰이 거절되면 실패 사본에는 v3/점유 해제가 남지만 원본 Run·재수화 payload는 기존 버전/점유와 동일했다. 현재 v3의 정상 TRAP→SITE는 고정 점유를 보존하고 추가 backfill 없이 실행됐다. 실제 슬롯·토큰·스키마·명령 본문을 실행하며 관련 없는 환경/대원 backfill·감각/함정 선택·native JSON/GUID는 포트다.
- 기존 미니게임 저장은 **6/6,1.853초** 통과했다. NPC fixture는 이미 정규화된 ready=true 입력에 규칙 버전이 없어12하위 사례가 부분 로드 밖으로 진입해 중단됐고, 실제 신규 Run의143행과 맞춰 현재 버전 필드만 보완했다. 기존5개 test AST·행동 assertion은 그대로다. 최종60304/2921ce의 **NPC5/5,10.093초 + architecture PASS578**까지 관련 Python17메서드 통과, 모든 최종 명령 종료0이다.
- [재현·전후 실행·관련19개 SHA·한계](../../../Docs/Operations/ReviewEvidence/2026-09-18/node_claim_rehydration_verification.json), 기록2026-09-17T21:28:47Z. 최종 검사775입력 변화0, 제품 패치 역검증은 수정 전 SHA와 일치했다. GDD17·Guide에 준비 표식/버전 검사와 실패 사본 미게시를 반영하고 exploration/core·README에 등록했다. 3d2ea5에서 문서·등록 추가분을 제외하면 시작 지문과 일치함을 확인했다. 본문·TDD·Matrix·DATA/ASSET 추가 영향 없음, 새 스키마·밸런스·공개 API 변경 없음.
- **DONE / 정체0 / 엔진 미검증.** 시작51개 변경을 보존하며 Maker·실제 저장/RPC/재접속·전체 호스트/release audit는 실행하지 않았다. 기존 침식11·소환 데이터·공통게임9/9·MEMBER_HP_VALUE_INVALID는 재검토하지 않았다. 다음은 CreateFrozenSession의 생성/동결 적용 뒤 EnsureGraphSchema 실패 반환이 실제로 가능한지와 상위 session 반환 경계다.
- 최종1cf6c2(2026-09-17T21:34:08Z): 입력775개·지침14개·HEAD/branch/빈 index·기존 Status1393행 및 이전 변경 보존, diffcheck·새 회귀1회 등록 통과. Control120행, 현재54개 변경이며 완료 테스트 재실행 없음.

### AUTO-FROZEN-SESSION-SCHEMA-20260918 — 동결 세션의 스키마 거절 전파 (2026-09-18 KST)

- Control의 다음 행동을 이어 실제 레이아웃 생성→dispatch 봉투 생산→JSON 재수화→1차 레이아웃 검증→메타데이터 적용→EnsureGraphSchema→live/batch 반환을 실행했다. 표시 노드·간선 또는 히든 앵커가 없는 nested graph는 1차 검사에는 허용되나 후속 검사에서 거절됐고, 기존 CreateFrozenSession은 ok=true/recoveryRequired=true/ready=nil인 부분 Run을 성공 반환했다. 누락은 명시적 저장 입력 변형이며 실제 사용자 손상 저장본을 확보한 것은 아니다.
- 최소 수정은 `AutoExplorationSimulationLogic.CreateFrozenSession`840–846의 기존 EnsureGraphSchema 반환 검사다. false이면 기존 RECOVERY_REQUIRED를 반환해 live 초기 체크포인트 저장과 batch 첫 행동을 차단한다. 원본 동결 입력을 수정하거나 불완전 Run을 반환하지 않는다. 기존 준비 표식/v3 수정·소환/HP 경로·이전 변경은 보존했고 새 버전·스키마·밸런스는 추가하지 않았다.
- 동일 새6메서드·11입력은 전18712/868c44에서7 assertion 실패, 후20262/0355ab에서6/6(2.154초) 통과했다. 추가 지시의 상위 `SupportPersistAutoJob`에 정상/스키마 거절/체크포인트 실패3입력을 더한 최종94155/990859는 **7/7·14입력,2.282초**다. 기존6개 test AST는 그대로이며 실제 초기 정상 graph와 nodes/edges 복구 모두 저장·로드에 성공했다. 잘못된 E_MONSTER 참조는 FROZEN_ENCOUNTER_INVALID로 메타데이터 적용 전에 거절됐다.
- 인접 체크포인트 쓰기 실패는 전달 job·세션 캐시·입력의 부분 변경을 남기지 않았고, 재시도에서 유효 세션을1개 저장했다. 실제 상위 persist도 실패 때 자동 작업·완료 영수증·도메인 버전을 게시하지 않았다. 다만 준비용 auto-dispatch 데이터는 Initialize보다 먼저 별도 저장한다. 이 선행 데이터의 정리와 상위 출정 에너지 복원은 이번 초기 세션 검증과 구분하여 다음 미검토 경계로 남긴다.
- 기존 live checkpoint 클래스만 선택한42816은 **11/11,1.802초**, architecture는 PASS578로 종료0이다. [전후 원시 결과·관련33개 SHA·환경·범위](../../../Docs/Operations/ReviewEvidence/2026-09-18/frozen_session_schema_verification.json), 기록2026-09-17T22:17:54Z. 최종772입력 및 관련검사774입력 변화0, 제품 추가분을 역적용한 메모리 비교는 시작 소스와 일치했다. 처음 로더가 메타데이터 메서드의 내부 end 들여쓰기를 종료로 오인한 오류와 누락된 IsEroded 의존성은 fixture에서 보완했다. 해당 메서드는 다음 선언까지 원문 그대로 로드하며 공통 하네스와 제품 형식은 변경하지 않았다.
- **DONE / 엔진 미검증 / 정체0.** GDD06·Guide에 생성 성공/실패 게시 경계를 반영하고 새 회귀를 exploration/core·README에 등록했다. 본문·GDD17·Matrix·DATA/ASSET 추가 영향 없음. catalog/JSON/Entity/dispatch·checkpoint IO와 장비/시야/AI 기본값은 포트이며 native 저장/RPC/재접속·Maker·전체 호스트/release audit는 미실행이다. 기존 ready 우회17개·공통게임9/9·MEMBER_HP_VALUE_INVALID를 다시 열지 않았다.
- 최종1d36fb/aa745b: diffcheck 종료0, 제품 한 호출부·GDD06 추가 문구의 실제 diff 및 HEAD/branch/빈 index 확인. Control은120행이다. 선행230d44의772입력·시작 변경 보존·제품 역검증은 통과했다. 추가 문서/등록 역검증은66ef21의 문장 탐색 조건에서 멈췄고 보정본 실행 요청이 두 차례 도구에서 차단되어 통과로 기록하지 않는다. Guide의 선택적 상세 문장 추가도 차단되어 기존 성공 반영 문구를 유지했다. 완료된 테스트 재실행 없음.

### AUTO-START-COMMIT-BOUNDARY-20260914 — 실제 동결 스키마 거절의 상위 출정 복원 (2026-09-18 KST)

- 후속 지시의 최신 Control을 따라 기존 2026-09-14 저장/에너지 결론에서 session 생성이 대체됐던 구간만 실제 CreateFrozenSession·스키마 검사·Initialize로 연결했다. `Facility.StartAutoExplorationMode→Pending.Start→SupportStart/Persist→FinalizeUnitOfWork`와 실제 ConsumeEnergy/영수증/UoW를 실행했다. 제품 코드 추가 수정 없음.
- 신규 `AutoStartSchemaRetryRegression`만 선택 실행한71863/9e3468은 **2메서드·3실패 시나리오 PASS,2.349초·종료0**. 스키마 거절과 체크포인트 실패는 실제 소비100→90 뒤 정확한 PendingJobs/Resources payload 복원 및 aggregate 저장0회를 확인했다. 저장본 재수화 후 같은 action은 새 서버 jobId/dispatch key로 정상 성공하며 최종 에너지90·소비액10·영수증·RUNNING 작업이 일치했다. 완료 재전송에는 추가 쓰기/차감이 없었다.
- 인접 aggregate 저장 거절은 이미 저장된 체크포인트를 남겨도 두 소유 payload를 복원했다. 재수화한 같은 요청은 새 jobId·prefix를 만들고 실제 LoadSession에서 새 ready 세션/steps0을 읽었다. 이전 실패 세션 재사용·순차감 증가·재시도 차단 가설은 이 입력들에서 기각했다. 이전 frozen7개는 새 클래스 추가분을 제거한 바이트 SHA가 같고 관련32개 입력도 동일하여 재실행하지 않았다.
- `AutoSnapshotRetentionLogic.Cleanup`292–336은 요약과 완료 작업 참조만 조회해 미등록 auto-dispatch/체크포인트 조각을 청소하지 않는다. 시험 IO에도 옛 조각이 남았으며 이는 기존 Status의 고아 외부 조각 정리 미구현 한계다. 이번 새 GUID 재시도에는 사용되지 않았고, 임의 삭제/보상 정책은 추가하지 않았다. [새 실행 참조·관련41개 SHA·대역·한계](../../../Docs/Operations/ReviewEvidence/2026-09-18/auto_start_frozen_retry_verification.json), 기록2026-09-17T22:32:31Z.
- **REJECTED / 문서 영향 없음 / 정체0.** GDD10:122 및 TDD2024의 소비/원자 저장 계약과 일치한다. 매칭·자격/장비 snapshot·catalog·응답·native IO는 포트이며 최종 IO 실패는 저장 전 거절이다. 실제 불확실 ACK/동시 IO·RPC/재접속·Maker·전체 호스트/release audit는 미실행이다. 다음 미검토는 LoadSession에서 summary가 불완전한 세션을 조회·캐시·Step으로 전달하는 경계다.
- 최종84f5bf: 새41개 지문·이전771개 입력(추가한 시험 파일 제외) 동일, 신규 파일 재등록 없이 기존 등록1회·README1행·Control120행 확인. HEAD/branch/빈 index·diffcheck 유지, 완료 테스트 추가 실행 없음.

### AUTO-LIVE-SESSION-SCHEMA-20260918 — 저장 세션 집계/진행 메타데이터의 캐시 게시 전 검증 (2026-09-18 KST)

- 최신 Control의 LoadSession 경계를 추적했다. CreateFrozenSession849–853은 스키마1과 필수10집계를 생성하지만 저장소 Load는 JSON table까지만 검사했고, Live LoadSession은 jobId/run 존재 뒤 후보를 캐시했다. 최초17024/2ce2b9의4메서드·13입력에서12 assertion 실패: summary 누락/문자열·bool·필수 값 누락/잘못된 타입·run 형식이 승인됐으며, summary=nil인 실제 Execute/Advance가 시뮬레이터 포트1회 호출과 저장까지 허용했다. 저장 입력 변형의 재현이며 실제 손상 계정을 확보한 것은 아니다.
- 최소 제품 수정은 LiveAutoExplorationApplicationLogic.LoadSession의23행이다. 스키마1·run/summary table 및 필수 집계/steps/ACK 수치의 유한한 비음수 정수 조건을 확인한 뒤 캐시에 게시한다. 실패는 기존 CHECKPOINT_INVALID로 반환하고 기존 job 불일치 코드는 유지한다. ACK 생략은 기존0 처리 그대로이며, 누락된 집계의 재생성·자동 저장본 수리·새 버전/밸런스를 추가하지 않았다.
- 동일4개 초기 시험59816/7b226d 통과 후, 같은 원인의 steps 누락·ACK 문자열은6118/d90c12에서2 assertion 실패를 추가 재현해 보완했다. 최종19168/8689fb는 **신규4+live11+가방10+인계4+동결/출정9=38메서드 전부 PASS**, architecture PASS578·각 명령 종료0이다. 신규4메서드15입력에는 생략 ACK, 정상 재조회·분리 복사본 및 상세 리플레이 조회 실패가 포함된다. [실패/통과 원문·관련48개 SHA·범위](../../../Docs/Operations/ReviewEvidence/2026-09-18/live_auto_session_validation.json), 기록2026-09-17T22:52:21Z. 실행 중777개 지문 변화0, 제품 추가23행을 제거한 메모리 역검증은 최초 소스 SHA와 일치한다.
- 인접 상세 리플레이 job 불일치는 기존 코드가 캐시 게시 전 거절했다. 이전 유효 캐시의 바이트·작업·참조가 보존되고 시험 입력을 정정한 재조회는 새 참조의 세션을 게시했다. 새 결함 없음. 기존 live fixture의 count-only 요약과 인계 fixture의 생략 요약을 실제 생산자 형식으로 보완했다. 가방 fixture는 원래4개 값만 변경하도록 바꿔 기본 필드를 보존했으며 원래 보상/상태/복원 assertion은 변경하지 않았다.
- **DONE / 엔진 미검증 / 정체0.** GDD06·Guide에 스키마/집계/진행 검증과 실패 미게시를 반영, 새 회귀 exploration/core·README 등록. 본문·DB02/GDD17·Matrix·DATA/ASSET 추가 영향 없음. native 저장/JSON/Entity·시뮬레이션 수식·일부 projection은 포트이며 실제 RPC/저장/재접속/불확실 ACK·Maker·전체 호스트/release audit는 미실행이다. 상세 과거 생성 본문 조회2회가 도구에서 차단돼 구 저장 전체 호환을 검증했다고 주장하지 않는다. 이전 ready17·공통게임9/9·HP 경로는 재검토하지 않았다. 다음은 분할 체크포인트 Load의 페이지 전환 실패 계약이다.
- 최종10fea0:777개 실행 입력·48개 증거 지문 동일, 회귀/README 각1회 등록·Control120행·HEAD/branch/빈 index·diffcheck 확인. 현재64개 변경이며 완료 테스트 추가 실행 없음.

### CHECKPOINT-PAGE-LOAD-20260918 — 분할 체크포인트 페이지 실패 전파 확인 (2026-09-18 KST)

- 최신 Control의 페이지 전환 가설을 좁혀 확인했다. DataStorageItemPages.d.mlua15–23은 다음 페이지 로드(int32 오류 반환)와 이동(void)을 구분하며 현재 Checkpoint.Load59–60의 호출 순서가 맞다. 이동 함수의 반환을 검사하지 않는 것을 오류로 해석할 근거가 없어 수정하지 않았다. UserDataStorage13·DataStorageItem 원문도 확인했다.
- 실제 SaveSession→Checkpoint.Save/Load→Live.LoadSession/Execute를 기존 fixture로 실행했다. identity codec·native IO·페이지 객체는 포트이고,641289바이트 입력을 실제 분할 코드가3개 청크로 만든 뒤 역순의3페이지로 전달했다. 정상은 요청 키 순서대로 정확히 복원됐다. 두 번째/세 번째 페이지 로드 실패는 각각 읽기1/2회·이동0/1회에서 CHECKPOINT_LOAD_FAILED로 반환했고 디코더·행동·aggregate 저장은0회였다. 기존 캐시 객체/바이트·PendingJobs payload·참조는 보존됐다.
- 초기 BatchGet 실패와 인접 누락 청크도 각각 CHECKPOINT_LOAD_FAILED/CHECKPOINT_CHUNK_MISSING으로 거절했다.4개 실패 모두 오류를 해제한 같은 참조의 재조회에서 정상 새 세션을 반영했다. **74154/429267의5입력 PASS / 가설 기각**, 기록2026-09-17T22:59:57Z. [구체 관측값·API 원문/소스52개 SHA·한계](../../../Docs/Operations/ReviewEvidence/2026-09-18/checkpoint_page_load_review.json). 기존 페이지 실패 회귀는 bootstrap 대상이어서 그 결과로 이 경로를 대신하지 않았으며, 이전48개 관련 지문이 같아 완료된38메서드/구조 검사는 재실행하지 않았다.
- **REJECTED / 제품·테스트 소스 변경 없음 / 문서 영향 없음 / 정체0.** DB02:420–422의 복원 검증·실패 시 진행 차단과 일치한다. 한 페이지에 한 청크인 시험 분할은 native 페이지 크기나 실제 발생 빈도의 증거가 아니다. 압축 코덱·엔진 커서 이상/예외·실제 저장/RPC/재접속/Maker·전체 호스트/release audit는 미실행이다. 다음은 재조립 이후 실제 코덱·JSON 해석 실패의 상위 반환 경계다.
- 최종7c802f:52개 증거 지문·이전777개 실행 입력 동일, Control120행·HEAD/branch/빈 index·diffcheck 확인. 현재65개 변경이며 이번 추가는 증거/기록뿐이고 완료 검사를 반복하지 않았다.

### CHECKPOINT-DECODE-FAILURE-20260918 — 체크포인트 본문 해석 예외의 조회 실패 변환 (2026-09-18 KST)

- 기록된 다음 코덱 경계를 이어 실제 Payload/TextKey 코드와 전체 CSV 별칭 검증을 연결했다. 유효한 참조·동일 바이트 길이를 가진 문법 오류 입력은 기존 host JSON 파서에서 예외를 발생시켰고, Checkpoint.Load가 이를 보호하지 않아 direct Load·진행 본문·리플레이·상세 기록 호출로 탈출했다. 41237/c6efe5의 신규4메서드12입력 중4 assertion 실패, 정상/current/unwrapped와 명시적 코덱6오류는 유지됐다.
- 최소 수정은 `ExplorationCheckpointStorageLogic.Load`의 재조립 후 본문 해석 구간만 pcall로 보호한 것이다. 예외는 CHECKPOINT_INVALID와 고정 경고로 변환하고 기존 PERSIST_CODEC_JSON/UNSUPPORTED/WRAPPER/ALIAS_CATALOG/ALIAS_TOKEN/SCHEMA 및 성공 결과는 그대로 전달한다. 저장 조회/페이지 이동·청크와 참조 삭제·자동 복구·코덱/스키마 버전은 변경하지 않았다.
- 동일 시험 SHA를 확인한17577/b77bfd는 **4/4·12입력 PASS,4.008초**. 오류 시 진행·쓰기 없이 이전 캐시/Pending payload/참조를 보존했고, 인접 상세 기록 조회도 기존 nil 실패를 반환하며 manifest/청크를 유지했다. 시험 본문을 복원한 재조회는 정상 반환했다.62011/2612c5의 기존 상세6/6(1.626초)·live11/11(1.856초) 및 architecture PASS578를 합쳐 **21메서드 통과**, 각 종료0이다.
- [전후 원문·61개 관련 SHA·조건/포트/한계](../../../Docs/Operations/ReviewEvidence/2026-09-18/checkpoint_decode_failure_verification.json), 기록2026-09-17T23:47:38Z. 실행 중775개 지문 변화0, 수정 보호 블록을 역적용한 메모리 비교는 최초 소스와 동일했다. 실제 별칭 Catalog/코덱은 실행하되 JSON·native 저장은 기존 호스트 포트다. HttpService.d.mlua·공식 미러 p805 및 가이드 p1113/1114/1073은 문법 오류의 반환/예외를 명시하지 않으므로, native 같은 입력의 증상을 재현했다고 주장하지 않는다.
- **DONE / 엔진 미검증 / 정체0.** DB02·Guide에 예외 시 조회 거절과 원문 보존을 반영하고 회귀 storage/core·README에 등록했다. 본문·GDD06·Matrix·DATA/ASSET 추가 영향 없음. 실제 계정 손상본·native 수리·저장/RPC/재접속·Maker·전체 호스트/release audit는 미실행이다. 이전 페이지5입력·ready17·공통게임9/9·HP 경계를 다시 열지 않았다. 다음은 유효 JSON 상세 봉투의 archive 형식·탐험/키 결합 검증이다.
- 최종55186c:61개 증거 지문·775개 실행 입력·14개 지침 동일, 동일 전후 시험 SHA·등록/README 각1회·Control120행 확인. HEAD/branch/빈 index·diffcheck 유지, 현재69개 변경이며 완료 테스트 재실행 없음.

### AUTO-ARCHIVE-DETAIL-BINDING-20260919 — 복원한 자동 정산 상세의 작업 ID·키 결합 (2026-09-19 KST)

- clean `feature/ui4`/HEAD `edfb239fe9e4bf8fffaf7e9bb284eba050442199`에서 기록된 다음 대상을 이어갔다. 서버 jobId/키 생성(PendingJobSupport:169·187)→BuildArchiveRecord:106–118→SaveArchive:219–233→Checkpoint/SharedStorage 복원→ClaimAutoFinalizeResponse를 추적했다. 요청은 키를 직접 받지 않으며 호출자/작업 ID를 검사한다(Bridge:185–203,Support:272–280,Pending:397–399,ClaimAuto:504–513).
- 실제 코덱/CSV와 저장 포트로 분할 archive 형식·ID/키11입력(69c0b1), 공유 저장·교차 참조·출정 호환6입력(4fb6da)을 확인해 기존 하위 가드의 결함 가설은 기각했다. 그러나 분할 봉투 자체의 일치가 현재 정산 작업과의 일치는 아니다. 451e66은 A 키 아래 B 직접 기록, A 작업이 B의 정상 manifest 키를 가리키는 저장 입력에서 실제 A 정산 응답에 B 리플레이가 붙음을 재현했다. 실제 계정 손상이나 클라이언트가 임의 키를 보낼 수 있음을 뜻하지 않는다.
- 최소 수정: `ExplorationSettlementApplicationLogic.ClaimAutoFinalizeResponse:423–428`의 첨부 조건에 현재 jobId와 조회 storageKey 대조를 추가했다. 잘못된 리플레이만 생략하고 완료 상태·요약과 저장 원문/참조는 유지한다. schema1 출정 snapshot을 같은 LoadArchive로 읽는 Settlement:331·League:516 계약 때문에 공통 reader에 결과 스키마 제한을 추가하지 않았다.
- 새 회귀 [auto_archive_detail_binding_regression.py](../../../tools/msw/tests/storage/auto_archive_detail_binding_regression.py)는 실제 IO/코덱·Pending 복원/투영·응답·ChangedEntries를 사용한다. ec28e2의 수정 전6메서드11입력 중 불일치/누락6개 assertion 실패, cd8465의 **수정 후6/6·11입력 PASS(2.024초)**. 정상 직접/분할·기록 없음·live 키 비공개·출정 호환은 유지하고 조회 중 Pending payload·원문·청크·쓰기 수 불변을 확인했다. [전후 출력·23개 SHA·포트 한계](../../../Docs/Operations/ReviewEvidence/2026-09-19/auto_archive_detail_binding_verification.json); 테스트/fixture/코덱/CSV는 동일하며 제품 입력 변화는 Settlement 하나다.
- DB02·Guide에 소비 경계와 형식/원문 보존을 반영하고 회귀 storage/core·README에 등록했다. GDD 본문·부록06/18·Matrix·DATA/ASSET은 추가 영향 없음. 기존 최초 정산/최종 저장 실패 경로2메서드·등록·diff 확인을 남겼다. native JSON/IO·실제 보상 처리/저장/RPC/재접속/Maker·전체 호스트/release audit 미실행, 정체0·하위 에이전트 없음.
- 후속4e931e: 기존 최초 정산/ACK·최종 저장 실패 복원2메서드 통과 및 storage/core 등록 확인. 이어진 사용자 지시의 숫자·불리언 상세 참조는2e3f5d에서17/true/false를 실제 공유 저장 코드로 넣어 새로 대조했다. LoadArchive뿐 아니라 동일 필드를 넘기는 DeleteArchive도 하위 Checkpoint.Load:45/Delete:90에서 reference 필드 접근 예외를 냈다. 정확한 소비 검색(d962e6)은 이 두 호출뿐이다.
- 같은 ID의 최소 보완으로 Retention.LoadArchive:245·DeleteArchive:267–270에서 비테이블 참조를 호출 전에 거절한다. 조회 nil·기존 AUTO_ARCHIVE_CHUNK_DELETE_FAILED를 반환하고 manifest를 보존하며 lower-level API/형식/실제 삭제 범위는 변경하지 않는다. 확장 시험043866의 조회3·삭제3 assertion 실패가7a59a7의 **8/8메서드·17입력 PASS(2.153초)**로 바뀌었다. 실제 메서드에 위임하는 spy로 관측한 잘못된 참조의 호출0·쓰기0, 기존 분할 저장 **6/6(1.609초)** 및 8c6761의 기존 공유 저장 **6사례**도 확인했다.
- 동일 증거 JSON의 reference_types에 확장 시험 전후 원문·23개 SHA를 보존했다. 이 단계에서는 Retention 소스만 바뀌었고 시험/코덱/CSV·기존 ID 보완은 같았다. DB02·Guide·등록 설명에 타입 거절을 추가했다. 현재 table 내부 prefix/count의 잘못된 값까지 안전하다고 확대하지 않으며 다음 미검토 경계로 남긴다. 원문 자동 복구·보상 처리·Maker를 수행한 것은 아니다.
- 최종7c99e9: 검증한23개 소스/시험/입력 지문 동일, 변경10개가 허용 범위와 정확히 일치, HEAD/branch·빈 index·diffcheck·Control120행·등록/README 각1회·Contract 무변경을 확인했다. 증거의 final_checks에 저장하고 ID·키/비테이블 참조 경계는 종결했다. 미검토 table 내부 필드를 안전하다고 포함하지 않으며 완료 검사는 재실행하지 않았다.
- 후속 실제 소스 확인0319a7: 가드는 샌드박스 전용이 아니라 이미 Retention.LoadArchive/DeleteArchive에 반영되어 있었다. 따라서 제품을 중복 수정하지 않았다. 기록된 기존 회귀는8메서드·17입력이므로 숫자·불리언의 실제 정산 응답3조건을 기존 파일에 추가해 미검증 소비 연결만 보완했다. 000d25에서 **9/9메서드·20입력(2.165초), 기존 저장6/6(1.593초)** 통과; 조회·삭제·정산 응답의3입력×3경계에서 예외/추가 쓰기 없이 정해진 실패 또는 완료 응답을 반환했다.
- 증거 actual_source_confirmation에 실행 원문·현재23개 SHA를 보존했다. 이전 타입 검증 이후 바뀐 입력은 회귀 파일뿐이며 제품/코덱/기존 fixture/CSV는 같았다. 22801d의 식별자 한정 문서 대조에서 DB02:428–430·Guide:984–986과 일치해 추가 설계 수정은 없다. 이 경계는 종결하며 다음은 아직 조사하지 않은 table 내부 prefix/count의 삭제 안전성이다. Maker·실제 저장/RPC는 미실행이다.
- 같은 ID의 예정된 table 내부 경계: ba577e는 실제 SaveArchive/Shared IO/DeleteArchive/Checkpoint.Delete를 연결해 count 누락 예외, 외부 접두사의 무관한 키 삭제, count0/1.5의 잔여 청크+manifest 소실을 호스트 저장 포트에서 재현했다. Save:13–39와 Load:45–49가 이미 정한 namespace·1~8 정수 계약이 Delete에만 빠져 있었다. 실제 계정 손상이나 native 빈 키 목록 동작을 관측한 것은 아니다.
- 공통 `ExplorationCheckpointStorageLogic.Delete:89–94`에 같은 필드 검사를6행으로 추가했다. nil의 멱등 성공과 정상 참조의 commit 후 삭제를 유지하며 다른 저장 키로 요청을 보내지 않는다. Retention1곳·LiveAuto7곳 호출(847d84)을 공통 경계에서 보호하되 원래 ID/비테이블 보완은 재작성하지 않았다. `UserDataStorage.d.mlua:140–143`·`DataStorageService.d.mlua:124–127`의 키 목록 삭제 계약을 읽었으며 엔진 파일/API는 변경하지 않았다.
- 고정 확장 시험 b6ceca는12개 잘못된 필드 assertion 실패·nil/1/8 경계 통과, 수정 후5a745f는 **11/11메서드·35입력 PASS(2.784초)**였다. 원문 manifest/청크/무관한 키·쓰기 수 보존과 비정상 참조의 삭제 호출0을 확인했다. 기존 live11개는 Checkpoint를 모의 구현하므로 대신 ebbc50에서 기존 인계 성공/인계 저장 실패/새 전투 commit 실패3본문을 실제 Save/Load/Delete·코덱·CSV에 연결했다. **3본문 PASS**, 삭제 호출3/0/2회이고 실패 commit 뒤 삭제하지 않으며 성공 인계 후 임시 청크는 남지 않았다. 시뮬레이터·native IO·aggregate 저장 ACK는 호스트 포트다.
- 02df2a의 기존 증거 delete_reference_fields에 실행 위치·전후26개 지문·인접 fixture2개를 저장했다. 고정 시험 대비 Checkpoint 소스만 바뀌었다. DB02·Guide·회귀 설명에 내부 필드 계약을 반영했고95eb34의 GDD/Matrix/DATA/ASSET 식별자 대조는 추가 영향 없음이다. 기존 분할 저장6메서드와 최종 지문/등록/diff 확인을 남겼다. Maker·실제 계정/저장/RPC는 미실행이다.
- 재개 검증(2026-09-19 08:19 KST): e61225에서 관련 소스·시험·입력28개 SHA와 Python3.13.14가 동일함을 확인하고, 남았던 기존 분할 저장 시험만 실행했다. **7c9ae5: 6/6 PASS(1.579초)**. 한글 청크 복원·삭제, 대형/구형 상세 복원, 청크 누락, 부분 쓰기, 삭제 실패 후 재시도 통과다. 이6개는 codec·native JSON/IO를 대체하며 앞선 실제 codec/live 연결 결과와 구분한다. 제품·시험 추가 수정 없이 기존11메서드·35입력/live3 검증을 재사용했다.
- 최종 bd0233:28개 SHA 동일, storage 실행기 목록 검증·해당 등록/README 각1회, 변경11개·동일 branch/HEAD·빈 index·diffcheck·Contract 무변경을 확인했다. 기존 증거의 delete_reference_fields.completion에 결과를 보존했다. e61225/cb1068에서 DB02·Guide와 코드가 일치해 추가 문서 영향 없음. 이 ID의 로컬 범위는 종결하며 엔진·실제 저장/RPC는 미검증이다. 다음 행동은 LoadManualReplay의 요청 runId와 저장 archive.runId 결합 추적이며 아직 결함 판정 전이다.

### MANUAL-REPLAY-ID-BINDING-20260919 — 수동 아카이브의 요청 실행 ID 결합 (2026-09-19 KST)

- e8a185에서 Contract·Control과 이전 종결 기록/변경11개·빈 index를 확인한 뒤 기록된 수동 경계를 조사했다. `SaveManualReplayArchive:107–135`는 키와 본문을 같은 runId로 생성하지만 `LoadManualReplay`는 일치를 검사하지 않았다. `ValidateManualReplayArchive:139–166`은 ID 존재·배치만 검사하고 `BuildNodeLayoutFingerprint:479–491`에는 runId가 없다. Bridge:322–339의 호출자 인증 및 SharedStorage:84–97의 사용자별 저장 조회와는 별개의 결합 누락이다.
- 새 회귀 [manual_replay_identity_regression.py](../../../tools/msw/tests/storage/manual_replay_identity_regression.py)는 실제 저장·조회·schema/fingerprint·HashV1·CopyJsonSafe와 숫자 규칙 CSV를 사용한다. 정상 B의 저장 바이트를 같은 사용자 A 키 아래 둔 입력에서 a81f2b는 **5개 중 불일치 게시 조건만 실패**했다(`expected MANUAL_REPLAY_ID_MISMATCH, got ok=true code=OK`). 실제 계정 손상이나 클라이언트의 임의 저장 쓰기를 입증한 것은 아니다.
- 최소 수정은 `LoadManualReplay:185–188`의4행이다. 기존 검사 뒤 본문 runId가 요청과 다르면 MANUAL_REPLAY_ID_MISMATCH를 반환하고 재생 본문을 게시하지 않는다. 수정 후115042의5/5(1.675초), 들여쓰기를 기존 본문과 맞춘 최종 dddc85의 **5/5 PASS(1.664초)**. 정상 사용자별 복원, ID/스키마/배치 오류, 잘못된 요청의 IO0, 저장 오류 후 정상 재시도와 모든 저장 원문 불변을 확인했다.
- [전후 출력·12개 SHA·검증 범위](../../../Docs/Operations/ReviewEvidence/2026-09-19/manual_replay_identity_verification.json)에 근거를 보존했다. 입력11개가 같고 최종 제품은4행 가드만 추가됐음을 제거 후 이전 SHA와 대조했다. 따라서 이전 자동 정산·체크포인트 경로는 그대로이며 완료한 저장6개를 재실행하지 않았다. storage/feature·README 각1회 등록, DB02:416·Guide:974 반영, 9e8184의 나머지 GDD/Matrix/DATA/ASSET 식별자 대조는 추가 영향 없음. 변경13개·빈 index·diffcheck 통과다.
- **종결 / 로컬 검증 완료 / 엔진 미검증 / 정체0.** native JSON·사용자 저장·Entity는 포트이고 실제 RPC·보상·원자 저장·재접속·Maker·전체 호스트/release audit는 미실행이다. 새 반례·관련 변경·검증 결함 때만 다시 연다. 다음은 직접 수동 아카이브의 JSON 해석 실패가 LoadUserJson→LoadManualReplay→RunRequest에서 어떤 실패 응답을 내는지와 원문 보존이며, 아직 결함 여부를 판단하지 않았다.
- 후속 `AUTO_TAKEOVER_ID`(2026-09-19 10:30 KST): 기록된 다음 행동을 수행해 정상 자동→수동 인계의 새 ID 반례를 확보했다. PendingJobSupport:169의 `auto:<guid>`가 TakeOver:316→BuildRun:124에서 runId로 보존되지만 LoadManualReplay는 모든 콜론을 거절했다. 순수 수동 생성은 PlayerRunStateSupport:463의 접두사 없는 GUID이며 Native UtilLogic.d.mlua:49–51의32자리16진 문자열 계약을 확인했다. 기존 요청/본문 ID 결합은 별도로 정상이며 변경하지 않았다.
- 기존 회귀2개를 확장했다. c4613e는 실제 BuildRun→SaveManualReplayArchive→LoadManualReplay에서 일반/리그 소대2입력 모두 저장 성공 뒤 `MANUAL_REPLAY_ID_INVALID`를 재현했고, 실제 ClaimManual의 선행 저장→commit 실패→복원→재시도 쓰기 실패에서 기존 본문이 `replayAvailable=false`로 게시되는 조건도 실패 assertion으로 확인했다. 생성/전체 TakeOver는 코드 근거이며, wrapper 이후 아카이브·정산·UoW·요청/응답과 기록 투영은 실행했다.
- 최소 수정은 LoadManualReplay:179–182의 기존 ID 가드 순증2행이다. 콜론 없는 ID와 `auto:` 뒤 비어 있지 않은 단일 식별자를 허용하며 다른 접두사·빈/중첩 콜론은 거절한다. 고정 전후39입력에서 제품만 변경했다. **8161fa: 수동 ID6메서드 PASS(1.717초), 직접 관련 정산5시나리오/10요청 PASS, 두 명령 exit0.** 인계 ID의 조회·재시도 가용성과 키가 일치하고 기존 조회 실패/손상/다른 실행 거절을 유지했다. reader 변경에 직접 연결된 기존4시나리오를 선택했으며 전체11시나리오/20요청·체크포인트·앞선 퇴거12는 반복하지 않았다.
- 전후 원문·39개 SHA는 호스트 임시 `C:\Users\k05n1\AppData\Local\Temp\de-takeover-replay-id-20260919-75q5xfs_\before.json`·`after.json`에 저장됐다. 이를 기존 ID 증거 JSON에 합치는 요청은 보안 상태 판정 불가로2회 차단됐고, read로 해당 파일이 이전 단계 그대로임을 확인했다. 소스 수정/테스트 실행은 성공한 별도 작업으로 유지한다. d3a24c는 guard만 되돌린 정규화 원문의 직전 원문 일치,39개 검증 입력 동일, 기존 등록/README 각1회·diffcheck 통과를 확인했다.
- **종결 / 로컬 검증 완료 / 엔진 미검증 / 정체0.** DB02:418·Guide:976 및 회귀 설명을 갱신했고 나머지 GDD/Matrix/DATA/ASSET은 추가 영향 없음이다. native GUID/JSON/IO·신원/준비·카탈로그 전달·보상량·화면 기하/전송은 포트이고 전체 자동 출발·인계·전투/렌더링·실제 저장/RPC/재접속/Maker는 미실행이다. 새 ID 형식·반례·관련 변경·검증 결함만 재개 조건이다. 앞선 퇴거 검토 종결을 유지하며 다음은 검증 원본과 JSON-safe 실제 수동 아카이브의 필수 테이블 일치 여부다.
- 후속 최종7565e9(10:36:11+09:00): 검증 입력39개 동일, 이번9개 변경 외 기존7개 파일 보존, 전체 변경16개·동일 branch/HEAD·빈 index·Contract 무변경·Control120행을 확인했다. 39dcb3의 diffcheck도 통과했다. 제품·시험 추가 실행 없이 이 최종 확인만 기록한다.

### MANUAL-REPLAY-RESPONSE-FAILURE-20260919 — 인접 요청·응답 실패 경계 (2026-09-19 KST)

- **구조화된 실패의 성공 변환 가설 기각 / 제품·시험 변경 없음.** BridgeExploration:322–339→LoadManualReplay:170–190→BridgeComponent:102–126→Support.ApplyResult:214–226은 요청 ID와 ok/code를 보존하며 실패 본문은 비운다. Session.ObserveDispatchResult:138에서 ManualReplay는 dispatch 캐시/대기자 재사용 대상이 아니다. 이전 가드와 회귀를 다시 수정하거나 실행하지 않았다.
- **bbc999,08:35:24+09:00: 기존 fixture 준비만 재사용한 새 연결6요청 assertion 통과.** 실제 요청·인증 검사·FIFO·계정 wrapper·저장 reader·버전 응답·ApplyResult를 실행했다. 정상2회, 누락 runId/같은 requestId의 저장 오류/없는 기록 실패3회는 정확한 ID·새 sequence로 이벤트5개를 보냈다. 같은 ID의 실패도 이전 성공 payload를 비웠다. JSON 예외는 이벤트0·ACCOUNT_OPERATION_EXCEPTION 보호1회로 종료했고 이전 결과는 이전 ID/sequence로 남았다. 모든 조회에서 원문을 쓰지 않았으며 동작 잠금·요청 큐가 해제됐다. 수동 ID 증거의12개 SHA는 같고 추가10개 SHA·실행문은 해당 도구 기록에 있다.
- **예외의 화면 영향 보류.** 1fa236/4e1648의 코드·구조 파일 검색에는 보관 ManualReplay의 명시적 화면 요청/전용 소비 참조가 없었다. native HttpService.d.mlua:15–17도 잘못된 JSON의 예외/반환을 보장하지 않는다. 실제 소비 코드 또는 native 오류 근거 확보 시 stale LastResult 오인·timeout 영향을 판정한다. 이번 호스트 JSON 예외를 실제 엔진 장애로 주장하지 않으며 native IO/JSON·Entity/신원/준비·카탈로그 전달·이벤트 전송은 대역이다. 문서 영향 없음·정체0. 다음은 ClaimManual:227–233의 아카이브 저장 거절 및 정산 commit 실패 재시도의 참조 게시 일치 여부다.

### MANUAL-CLAIM-ARCHIVE-RETRY-20260919 — 선행 저장본이 있는 정산 재시도의 가용성 (2026-09-19 KST)

- 시작13개 변경과 Contract·Control을 확인해 지정 경계를 추적했다(dc6bfc/8becac). ClaimManual의 필드 갱신, PrepareRunClaim:577–605의 중복 분기, RewardSupport:508–510의 마지막 기록 작성, UoW:100–102의 전체 복원 및 요청 생성→Bridge→결과 소비를 연결했다. 첫8사례(e4b459)는 오래된 성공 재사용을 배제했으나 실제 본문과 false 표시의 역방향 일치까지 보장하지 않았다.
- 2ba70f·고정 회귀 a004ed: 아카이브 저장 성공→정산 commit 실패→복원→재시도 쓰기 실패 뒤, LoadManualReplay는 성공하지만 BuildRunHistoryJson:358–366은 `replayAvailable=false`·빈 `replayStorageKey`를 게시했다. 저장 시도2회·성공 쓰기1회이며 선행 바이트는 유지됐다. 일반 ClaimResult.run.manual에는 두 필드가 없고 현재 기록 화면의 재생 버튼 장애를 관측한 것은 아니다.
- `SaveManualReplayArchive:134–141`의 실패 분기만 보완했다(순증7행). 같은 runId의 기존 본문을 LoadManualReplay로 확인해 schema/fingerprint/ID 검증 성공 시 키를 반환한다. 확인 실패·JSON 해석 예외·다른 실행이면 원래 저장 오류를 유지한다. 정상 저장·사전 schema 거절·완료 중복에는 추가 조회가 없으며 정산 단계·보상·저장 형식은 유지한다.
- [새 회귀](../../../tools/msw/tests/storage/manual_claim_archive_retry_regression.py)는 기존 정산/아카이브 fixture의 준비만 재사용하고 요청 생성·인증/FIFO·계정 잠금·저장/검증·인벤토리 용량·기록 작성·UoW·응답 소비를 연결한다. **7b5c0a,09:02:47+09:00: 11시나리오·20요청 PASS**(응답19개·저장 예외의 계정 보호1회). 수정 전 실패한 동일 조건이 readable=true/available=true/정확한 키로 바뀌었다. commit 실패 복원·중단 재시도·정상 중복 무쓰기·확인 실패/손상/다른 ID 거절도 통과했다. 기존 체크포인트/수동 ID 회귀 본문은 반복하지 않았다.
- [전후 출력·36개 지문](../../../Docs/Operations/ReviewEvidence/2026-09-19/manual_claim_archive_retry_verification.json)의 입력35개는 동일하고 제품1개만 바뀌었다. 099f95는36개 SHA 동일·재확인 분기를 제거한 소스와 이전 SHA 일치·storage/feature 및 README 각1회·probe 중복 없음·변경15개·빈 index·diffcheck·Contract 무변경을 확인했다. DB02:418·Guide:976을 최신화했으며75a479의 나머지 GDD/Matrix/DATA/ASSET 대조는 추가 영향 없음이다.
- **종결 / 로컬 검증 완료 / 엔진 미검증 / 정체0.** native JSON/IO·신원/준비·카탈로그 전달·보상량/XP/부상·화면 기하/전송은 포트다. PRACTICE 및 저장된 중간 정산 입력이며 STANDARD 보상 전체·실제 렌더링/RPC/원자 저장/재접속/Maker는 미검증이다. 확인할 수 없는 본문은 false를 유지한다. 새 반례·관련 변경·검증 결함만 재개 조건이다. 다음은 RequestGetRunHistory의 pendingReplayDeletes에서 기록 퇴거·실제 삭제·저장 실패 재시도의 순서를 검증한다.

### MANUAL-REPLAY-RETENTION-ORDER-20260919 — 기록 퇴거·삭제 예약과 정산 재시도 (2026-09-19 KST)

- 직전 수정은 568b5e에서 ClaimManual/SaveManualReplayArchive·DB02/Guide·Control/Status와 기존36개 입력 SHA가 일치했다. 가용성 보존 수정의 종결을 유지하고 기록된 다음 행동만 이어갔다. 기존 체크포인트·수동 ID·11시나리오/20요청 검증은 실행하지 않았다.
- `SupportUpdateHistory:344–353`은 퇴거와 pendingReplayDeletes를 같은 사본으로 게시한다. ClaimManual:212–220/276–290·UoW:100–102가 ActiveRun/RunHistory를 같은 정산 commit·실패 복원에 묶는다. 불확실 저장/업무 예외는 실제 Coordinator:313–318·DBManager.BlockUnsafeSaves:557–565가 LoadComplete도 해제하므로 RequestGetRunHistory:273–276이 미확정 예약 삭제를 막는다. 삭제 실패 예약은 SupportProcessPendingReplayDeletes:393–409에 남고, 이미 삭제된 본문은 SharedStorage.DeleteUserJson:101–111에서 멱등 성공한다.
- **e70ddb: 새9시나리오 assertion PASS.** 실제 정산/퇴거 생성·UoW·atomic coordinator·요청/FIFO/계정 잠금·삭제·RunHistory 캐시·HQ 요청 ID/성공 검사와 SetEntries를 연결했다. 실제 CSV 보관 한도20과 정상 아카이브·compact legacy 기록을 입력했다. 저장 반영 전 실패와 업무 예외는 삭제0, 반영 후 불확실 ACK는 재로드 이후에만 삭제했다. 삭제 오류·일부 성공·예약 정리 저장 거절/오류·재로드 시 NotFound 재시도에서 보관 기록과 타 사용자 원문을 보존했다. 최초 프로세스의 터미널 재연결은 EXEC_SESSION_ANONYMOUS로 거절됐으나 저장된9개 결과를 확인했으며 프로세스를 중복 실행하지 않았다.
- 추가 지시의 연속 조합만 **57c58d: 3시나리오 PASS, exit0**로 확인했다. 아카이브 선행 저장→퇴거 예약 후 정산 저장 실패→복원→재시도 쓰기 실패/기존 본문 확인→정산 성공→삭제/예약 정리 저장의 반영 전·후 오류를 연결했다. 반복 정산 저장 실패·삭제 오류 후 성공도 포함한다. 최종 `replayAvailable=true`·정확한 `replayStorageKey`와 실제 `LoadManualReplay`가 일치했고, 미확정 퇴거의 기존 기록은 유지됐다. 기본9시나리오는 이 실행에서 반복하지 않았다.
- [12시나리오 결과·34개 지문·코드 위치·한계](../../../Docs/Operations/ReviewEvidence/2026-09-19/manual_replay_retention_order_verification.json)를 저장했다(f0d70f). 두 probe의34개 입력과 직전36개 입력은 같고 제품 추가 변경은 없다. 삭제 성공 후 payload 수집 거절은 예약 정리의 영구 반영을 다음 저장/재로드까지 미룰 수 있지만, 이미 정당하게 퇴거된 기록의 예약이며 남은 재생 가용성은 바뀌지 않는다. d54a89의 관련 GDD/Architecture/Matrix/DATA/ASSET 대조는 문서 영향 없음이다.
- **기각 / 종결 / 엔진 미검증 / 정체0.** 정상 예약 생성·호스트 장애 입력 범위의 판정이다. JSON/IO·logical payload 수집/codec·신원/준비·카탈로그 전달·보상량·terminal 처리·기하/이벤트 전송은 포트이고 실제 Maker/native 저장·동시 실행·재접속·렌더링을 검증하지 않았다. 보관 중인 실행의 삭제 예약을 만드는 실제 경로·모순 저장본의 출처·native 반례·관련 변경·검증 결함 확보 시만 재개한다. 다음 행동은 자동→수동 인계 runId와 수동 아카이브 저장/조회 ID 규칙의 호환성 추적이다.
- 최종92ba04(09:54:45+09:00): 새34개·직전36개 입력 지문 동일, Control/Status 외 시작13개 파일 보존, 변경16개·동일 branch/HEAD·빈 index·diffcheck·Control120행·Status 항목1회를 확인했다. 추가 검증 실행 없이 메타데이터만 정합화했다.
- 후속 `BACKLOG_CAPACITY`(2026-09-19 11:06 KST): 78ef4b의 제품 검색에서 기존 예약 소비자는 기록 조회1곳뿐이고 RunHistory는 PASS_THROUGH·최대30720바이트였다. 67f0ea는 실제 정산 요청/아카이브/퇴거/UoW/atomic 바이트 검사/응답을 연결해 compact legacy20개 뒤 예약371개·30716바이트까지 저장하고, 다음372번째 정산 후보30756바이트의 SAVE_FAILED를 재현했다. 재시도와 삭제 오류에서도 원문·보관20개는 유지됐으나 정산은 계속 거절됐고, 정상 기록 조회 정리 뒤 같은 요청은 성공했다. 이 횟수는 해당 ASCII/compact fixture 실측이지 실제 플레이의 보편 임계값이 아니다.
- 원인은 기록20개 제한과 별개로 커지는 pendingReplayDeletes가 선택적 기록 화면 조회에만 의존한 것이다. ClaimManual:236–247에12행을 추가해 검증된 비중복 정산에서 이전에 저장된 예약을 새 퇴거 생성 전에 처리한다. 기존 helper의 삭제 실패는 예약을 보존하며 예외는 정리 전 payload를 복원하고 정산을 계속한다. 예약 해제를 현재 UoW commit에 묶으므로 후속 저장 실패의 복원과 NotFound 멱등 재시도를 유지한다. 새 퇴거 예약·보관 중인 기록은 commit 전에 삭제하지 않는다. 기존 아카이브 확인/ID 가드는 유지했다.
- 새 [manual_replay_retention_backlog_regression.py](../../../tools/msw/tests/storage/manual_replay_retention_backlog_regression.py)의 고정5메서드는3879ff에서4실패/1통과, 수정 후3b9e95에서 **5/5 PASS(4.598초)**였다. 실제 CSV/바이트 검사로 초기20개 뒤 추가400정산의 예약최대1·한도 준수, 삭제 실패·삭제 후 예외·정산 commit 실패와 멱등 재시도, 거절/완료 중복 삭제0을 확인했다. 최종 보관20개는 공개 기록 가용성/키와 실제 아카이브 조회가 일치했다. 관련 기존3시나리오/6요청도 먼저 통과했으며 전체11시나리오/20요청·체크포인트·퇴거12·수동 ID 전체는 반복하지 않았다.
- 이미 쌓인 예약의 복구를 위해 실제 archive/eviction producer로 near-limit 저장 입력을 만드는6번째 회귀를 추가하고 **cc899f: 그1개 PASS(3.151초), exit0**를 확인했다. 추가 메서드를 제외한 원문 SHA가 먼저 통과한5개 파일과 일치했다(677b83). [기존 증거](../../../Docs/Operations/ReviewEvidence/2026-09-19/manual_replay_retention_order_verification.json)의 backlog_capacity에 측정/전후 출력·추가 실행·42개 입력 SHA를 연결했다. dd2288은12행 제거 시 직전 제품 원문 일치,6메서드·storage/core/README 등록각1회·diffcheck를 확인했다.
- **수정·로컬 검증 완료 / 장기 삭제 장애 정책 보류 / 엔진 미검증 / 정체0.** DB02:422·Guide:980에 시점/보존/한도를 반영했고 나머지 GDD/Matrix/DATA/ASSET 추가 영향 없음이다. native JSON/저장/신원·카탈로그 전달·logical payload 수집/다른 codec·보상량·화면 전송은 포트다. 영구 삭제 오류는 여전히 예약을 쌓을 수 있으며, 안전한 예약 폐기/보관·복구 정책 없이 임의로 버리거나 한도를 늘리지 않았다. 기존 큰 예약 집합의 실제 native 지연/credit 비용·Maker·실제 RPC/재접속은 미검증이다. 새 trigger를 깨는 반례·정책·관련 변경·검증 결함만 재개한다. 다음은 개별 summary/reportFacts 크기와 보관20개/30720바이트 한도 경계다.
- 후속 최종c768ba(11:09:43+09:00):42개 검증 입력 동일, 시작 변경 중 이번 수정 대상 외8개 파일 보존, 변경17개·동일 branch/HEAD·빈 index·Contract 무변경·diffcheck·Control120행·Status 후속 항목1회를 확인했다. 먼저 실패했던 문서 검사1건은 PowerShell stdin의 비ASCII 문자열 비교였고 ASCII 문제 표식으로 정정했다. 제품/회귀 실패가 아니며 테스트를 반복하지 않았다.

### MANUAL-REPLAY-SERIALIZED-SCHEMA-20260919 — 필수 아카이브 테이블의 JSON-safe 보존 (2026-09-19 KST)

- **현행 생성 경로 가설 기각 / 구형 입력 도달성 보류.** 기록된 다음 행동을 따라 SaveManualReplayArchive:113–133의 원본 검증·CopyJsonSafe 저장과 조회의 필수 graph/frozenNodeLayout/frozenEncounterLayout 계약을 대조했다. CatalogLoader:387–390, RulesSupport:507, ManualRunDomain:294, AutoSimulation:258/286, FrozenLayout:330–334는 문자열 키의 schemaVersion=1을 생성·보존한다. MasterDataValue.CopyJsonSafe:21–22/46–55는 이 숫자 자식을 보존해 테이블 전체를 생략하지 않는다. GraphShape:198–208/Nodes:220–232의 비어 있지 않은 문자열 노드 목록과559cba/5710d1의 후속 대입 검색도 이 결론을 뒷받침한다.
- 표식 없는 완전 빈 구형 테이블은 정규화에서 없어질 수 있지만, 현재 생성부의 출력은 아니다. PlayerRunState의 HasCompleteFrozenManualLayout:233–247·MigrateToCurrent:269–301을 모든 과거 입력의 표식 보장으로 해석하지 않았다. 해당 저장본의 출처·생성 버전·지원 복구 경로를 확보하면 같은 ID로 재개한다. 근거 없이 필수 표식을 복원하거나 아카이브 스키마를 변경하지 않았다.
- 제품·테스트 수정/실행0, 문서 영향 없음. 묶음 SHA 수집 요청2회는 보안 상태 판정 불가로 실행되지 않았다. 대신 cf4db3/bd0ec5의 성공한 Git 확인에서 feature/ui4·HEAD edfb239fe9e4bf8fffaf7e9bb284eba050442199, 변경16개·빈 index·diffcheck 통과, 관련9소스 중 App 외8개가 HEAD와 같음을 확인했다. App의 현재 Git blob은 f3265a628379040f4276b0dca74743802e762e16이며 diff는 앞선 저장 재확인·ID 가드/결합뿐이다. 기존 수정과 검사 결과를 반복하지 않았다.
- **종결 / 코드 근거 / 엔진 미검증 / 정체0.** native JSON/실제 저장·재접속/Maker·전체 호스트 미실행이다. 다음은 지속 삭제 실패로 쌓이는 pendingReplayDeletes와 RunHistory 바이트 한도·정산 실패/재시도 경계다. 새 누적 측정이나 정책 판정은 아직 하지 않았다.

### MANUAL-REPLAY-RETENTION-ORDER-20260919 / HISTORY_PAYLOAD_CAPACITY — 정산 기록 저장 크기 (2026-09-19 14:25 KST)

- 초기42개 입력 SHA·기존 ClaimManual/문서가 직전 검증과 같음을 확인하고 Control의 다음 행동을 수행했다. 실제 BuildRewardCargo→정산5facts→BuildHistorySummary→ClaimManual→UoW→저장 바이트 검사에서 예약0이어도 초과했다. 짧은 이름 입력은17번째32374바이트, 현재 CSV 던전/대원 이름 입력은16번째31243바이트로30720한도를 넘었다. 후자의 직전 성공15건29296바이트·7개 aggregate는 복원되며 동일 요청2회 및 no-op 예약 정리 후 재요청도 SAVE_FAILED였다. 실패분 transaction/삭제0·공개 목록15건, 정상 아카이브 조회 일치(8034c1/165782). 횟수는 완료 탐험을 입력한 호스트 fixture 실측이며 실플레이의 보편 임계값이 아니다.
- 최소 수정은 저장 경계의 `RUN_HISTORY_TEXT_KEYS_1` 등록이다. PayloadCodec·AliasCatalog 및 PersistenceDomain/CodecAlias/Manifest CSV에68개 별칭(지문1320096143)을 추가했고 기존617행/기존 코덱은 보존했다. schema1·최근20건·전체 summary/reportFacts·예약·경고24576/최대30720을 유지한다. 기존 plain JSON은 실제 Registry의 UNWRAPPED 로드/재작성으로 호환한다. worker-1의 독립 검증도 논리 구조와 무관한 저장 형식 변경임을 확인했으며, 다른60개 후보 사전의 추정치는 최종68개 실제 실행값과 구분했다.
- **수정 전후 동일20건의 전체 논리 객체 일치, 저장39031→24781바이트,20회 정산 모두 성공**(199168/0461be). [증거·현재100개 입력 SHA](../../../Docs/Operations/ReviewEvidence/2026-09-19/run_history_capacity_verification.json)에 before/after와 원문 위치를 보존했다. [probe](../../../tools/msw/probes/run_history_capacity_probe.py)는 현재 코덱을 기본 실행하고 `--legacy-pass-through`로 이전 저장 경계를 명시적으로 재현한다. 생성된 기록의 maxEntries도 현재 CSV와 같은20이다(538bcb). native JSON/IO·완료 탐험·보상 적용량/기타 도메인 코덱 등의 포트는 증거와 스크립트에 명시했다.
- 새 [4회귀](../../../tools/msw/tests/storage/run_history_codec_capacity_regression.py) PASS(5d3539,10.795초): 전체 생성 기록20건 저장/무손실 재로드/퇴거, 구형 JSON·미지 필드/특수문자·실제 Registry hydrate/collect/투영, 정산 commit 실패7도메인 복원·동일 요청 재시도/중복, 의도적 초대형 값의 초과 거절. 기존삭제예약6회귀는 실제 코덱 적용으로 갱신 후 PASS(83d3a9,11.487초). 최초6오류는 공유 checkpoint fixture가 ActiveRun 숫자 한도를 문자열로 치환한 연결 오류였고 typed descriptor 보존으로 수정했다. 공용 코덱 영향의 checkpoint4·매니페스트10도 PASS(session10367,3.940/4.434초); 합계24개·4스위트이며 전체 호스트 실행은 아니다.
- DB02:422 이후·Guide:982·DATA_EDIT_HERE에 저장 형식/동결 사전/구형 호환/한도를 반영했다. GDD 본문·UI부록16·기술부록18·StateMachine·ASSET에는 추가 영향 없음(77e9d5). eef750의 기존617별칭/현재100입력 동일·a26424 diffcheck를 확인했다. Contract·기존 ClaimManual/Archive/Checkpoint 수정은 보존했다. **수정·로컬 검증 완료 / 엔진 미검증 / 정체0**이며, Maker/native 저장·RPC·재접속 성공으로 해석하지 않는다.
- 추가 장비/스킬석·레벨업/부상 facts가 있는 모든 보상 조합의 크기 상한은 아직 입증하지 않았다. 다음 행동은 BuildSettlementItems의 생성 수와 현재 카탈로그/탐험 제한으로 실제 풍부한 보상20건을 구성해 저장 크기를 측정하는 것이다. 같은 기본 입력/회귀는 새 변경 없이 반복하지 않으며 장기 삭제 실패 예약 정책의 기존 보류도 유지한다.
- 최종b01ed9/06a958(14:31 KST): 현재100입력·4시험 파일 SHA 동일, Control120행·storage/core 단일 등록·Python AST·diffcheck, 동일 branch/HEAD·빈 index·Contract/직접 대상 외 초기10개 원문 보존을 확인했다. worker-1의 `python -` 2회가 만든 캐시7개는 같은 생성 시각/해시와 실행 기록으로 확인해 전부 시스템 TEMP에 백업하고, 초기 clean tracked1개는 원본 바이트로 복원·이번 untracked6개만 제거했다. 최종 변경26개이며 제품/시험을 다시 실행할 변경은 없다. 생성 헤더를 초기 fixture값100으로 가정한 메타데이터 검사1건은 실제 producer가 이미20으로 바꿈을 확인해 정정했고 제품/회귀 결함으로 취급하지 않았다.
- 후속 바이트 예산 조기 퇴거 검토(2026-09-19 15:32 KST): **정책 보류 / 제품 변경 없음 / 엔진 미검증**. DB02:33·210의 최근20건, :424의 코덱 후 초과 내용 미생략·저장 실패/UoW 복원과 `SettlementRewardSupportLogic.SupportUpdateHistory`:329-353의 count>20에서만 오래된1건 퇴거를 좁게 연결했다. 기술부록18:485의 bounded ring은 개수 한정 근거지만 20건 미만의 바이트 우선 퇴거 허용까지 확정하지 못한다. DB02:128-142의 REVIEW는 향후 리셋 분류이며 이 정책 보류의 근거로 삼지 않았다. 보관 개수가 바이트 예산에 따라 줄어들 수 있다는 정책이 명시되면 같은 ID로 재개한다. 최신 기록·잔존 전체 summary/facts·실패한 삭제 예약·새 예약의 commit 후 소비·초과 시 UoW 복원은 그때도 유지할 조건이다.
- 현재 변경/재현 구분(d2bc34/51c681): 상속받은 `RUN_HISTORY_ROWS_1` 변경은 Domain CSV·PayloadCodec·TextKeyCodec에 있으나 문서(DB02:422-424/Guide:982/DATA:77)와 기존4회귀의 wrapper 기대는 TEXT_KEYS_1이다. 과거24 PASS를 현재 ROWS_1의 검증으로 승계하지 않았다. 요청의17건 성공/18번째 초과는 이번에 재실행·재구성하지 않았다. 확인한 TEMP `de-history-capacity-20260919-ynox8zi_/three_equipment_measurement.json`(SHA `2e68b21e1e1041ae1fe913a83d6561984e8499c019f171d3919f77834db6a792`)은18건29403B 성공/19번째31035B 실패·동일 요청 재실패이며 서로 다른 입력으로 구분한다. 같은 폴더의 full_history는20건32658B 직접 생성 결과로 실제20회 저장 성공은 아니다. 과거 입력 대비 현재 코드/CSV/프로브 변경도 확인했다.
- 검증 한계/다음 경계: 기존 두 논리 입력을 현재 코덱으로 재인코딩·왕복 비교하려던 실행2회는 OpenAI의 요청 보안 상태 판정 실패로 차단돼 실행 결과가 없다. 정상 파일 읽기·hash 명령은 성공했으므로 제품 결함/전역 읽기 전용으로 단정하지 않았다. 이번 수정 후 저장 성공·재시도/개수/순서 회귀는 수행하지 않았고 그런 성공을 주장하지 않는다. 다음 행동은 현행 ROWS_1의 plain/TEXT_KEYS_1 입력→Registry hydrate→현재 codec 왕복→공개 투영의 단일 호환 경계 검증이다. 기존 변경을 보존하며 Control의 현재 상태/다음 행동을 갱신했다. 새로운 조기 퇴거 동작을 문서에 선행 반영하지 않았으며 정체0이다.
- 최종660c2c: 이번 시작 시 존재한28개 변경 파일 중 Control/Status만 달라졌으며 git 변경 집합도 동일하다. SupportUpdateHistory/Contract SHA, branch/HEAD·빈 index·diffcheck·Control120행을 확인했다. 후속 사용자 지시도 동일한 조건부 조기 퇴거 검토 범위이므로 새 허용 정책으로 해석하지 않았고, 이미 확인한 계약·코드 근거를 반복 실행하지 않았다.

### RUN-HISTORY-CODEC-COMPATIBILITY-20260919 / JSON_TABLE_ARGUMENT — 구형 기록 복원·현재 코덱 경계 (2026-09-19 15:52 KST)

- Control의 다음 행동인 plain/TEXT_KEYS_1/ROWS_1 입력→Registry decode/hydrate→encode/decode→공개 투영을 수행했다. HISTORY_PAYLOAD_CAPACITY의 조기 퇴거 정책 보류는 재개하지 않았다. 현재 ROWS 구현의 canonical/복원 크기 계산이 문자열 키·숫자·RAW 값을 `_HttpService:JSONEncode`에 직접 전달하는 결함을 발견했다. `Environment/NativeScripts/Service/HttpService.d.mlua`:19-21 및 공식 미러 `Docs/ApiReference/api/services/p805--httpservice.md`:52-56은 `JSONEncode(table input)`을 선언한다. permissive 호스트 대역의 성공을 이 API 준수 근거로 취급하지 않았다.
- 수정 전 기존4회귀는2PASS/2ERROR(session69073,12.222초); 오류2건은 과거 TEXT_KEYS_1 wrapper 기대였으며 제품 오류로 세지 않았다. 실제 정산3건 입력에 native table 인자 guard를 연결하자 `JSONEncode(table) received string`이 canonical→PackHistoryRows 경로에서 발생했다(50cab3,2.799초). TextKeyCodec에 `EncodeHistoryValue(table holder)`와5개 호출 교체만 적용해 임시 단일 필드 table에서 JSON 값을 얻도록 수정했다. 저장 필드·행 형식·별칭·20건·30720B·삭제 예약은 바꾸지 않았다. 동일 guard 수정 후1PASS(23359a,2.633초).
- 기존 회귀를 확장한6개 모두 PASS(session48333,18.459초): plain UNWRAPPED/기존TEXT CODEC_UPGRADE/현재ROWS NONE의 전체 객체·재작성 집계·공개 투영, rowFormat0/1, JSON table 인자, 손상7종의 bootstrap 조기 거절, 저장 실패 복원·동일 요청 재시도/중복, 정상20건·퇴거 순서·초대형 값 거절. 기본20건은 논리39031B/저장21132B·사전지문1320096143이며 모든 장비 조합이나 보편 플레이 한도를 뜻하지 않는다. shared checkpoint 기존4개도 PASS(session7369,4.188초); 현재 최종10개·2스위트이며 전체 프로젝트/Maker 검증이 아니다.
- 상태 소유권: entrypoint의 JSONDecode가 만든 임시 table만 Pack/Unpack이 수정한다. 실제 CollectPayloadsResult 전후 컴포넌트 PayloadJson과 전체 논리 객체가 같고, 손상 참조·형식·지문·미래 schema·크기·중복 키·없는 entry는 실제 RunBootstrapMigrationStages의 DecodePayloads 단계에서 실패한다. empty write batch·history cache identity/PayloadJson·durable records·transaction/delete 수가 보존되고 정상 원문 재조회가 성공했다. 성공 재작성 배치의 최종 commit 실패/readiness 경계는 이번 검증에 포함하지 않았다.
- DB02:422-424·Guide:982·DATA:77을 상속받은 현행 ROWS_1 형식·구형 호환·상태/JSON 인자 계약과 맞췄으며 README/기존 시험 등록 설명도 갱신했다. GDD 본문·StateMachine·ASSET 영향 없음. [재현·수정·검증·현재196입력 SHA](../../../Docs/Operations/ReviewEvidence/2026-09-19/run_history_codec_compatibility_verification.json)(74d7fa)를 저장했다. 3e9f25에서 초기28개 변경 중 이번 허용9파일만 달라짐·빈 index·AST/단일 시험등록/diffcheck를 확인했다. Contract/CSV/PayloadCodec/ClaimManual/퇴거 구현 등 기존 변경은 보존했다. **수정·로컬 검증 완료 / 엔진 미검증 / 정체0**. native JSON 포맷·빈 table·숫자 표현/IO·Maker/RPC/재접속은 미검증이며 다음 행동은 CODEC_UPGRADE 배치의 저장 실패/불완전 ACK와 재로드 경계다.
- 최종e177f1:196입력 SHA·Control120행·branch/HEAD·빈 index·diffcheck 일치. TextKeyCodec의 helper와5곳 치환만 메모리에서 역변환하면 시작 SHA와 정확히 같아 상속받은 코덱 원문 보존을 확인했다. 최초 상태집합 검사는 별도로 나타난 UI부록16 변경 때문에 실패했으며 이 파일은 내용 검토/수정 없이 보존했다(관찰 SHA는 증거 final_checks). 이번 실제 변경은 기존9파일과 새 실행증거1개다.

### MANUAL-REPLAY-RETENTION-ORDER-20260919 / HISTORY_PAYLOAD_CAPACITY — 기존 장비 반례의 현행 코덱 재검증 (2026-09-19 16:31 KST)

- **해당 반례 검증 완료 / 조기 퇴거 정책 보류 유지 / 제품 수정 없음.** Contract·Control과 관련 변경을 확인했다. DB02:210·422-424/Guide:982의 최근20건·초과 내용 미생략/실패복원, SupportUpdateHistory:329-353의 count>20 퇴거는 그대로다.20건 미만의 바이트 우선 퇴거를 허용하는 새 정책 근거는 없으므로 추가하지 않았다. 단순 재서술 대신 이후 ROWS_1 변경에 과거 장비 반례를 연결했다.
- 399218/session64494/1ee9ca(exit0): 기존 TEMP `three_equipment_measurement.json`(SHA `2e68b21e1e1041ae1fe913a83d6561984e8499c019f171d3919f77834db6a792`)과 samples·장비 seed/rows·전체 실패 후보가 일치했다. 실제 보존된 경계는18건29403B 성공/19번째31035B 실패이며 요청의17/18과 구분한다. 과거 TEXT_KEYS_1로 같은 요청2회 재실패·7개 aggregate 보존·추가 transaction/삭제0을 확인한 뒤, 현행 ROWS_1 선택으로 같은 요청이19건23291B에 성공했다. 실패 후보의 모든 논리 필드와 같고 중복2회는 추가 저장하지 않았다.20건은24331B·순서20..1·퇴거0으로 저장됐다.
- 추가 경계:21번째 정산 commit 실패에서7개 aggregate/저장 원문 복원·readiness 차단, 호스트 재로드 후 같은 요청 성공·중복 무저장을 확인했다.22번째 뒤20건24390B·최신22..3·삭제1/예약1이며 잔존3..20 기록 전체가 앞선 저장과 같다. 실제 LoadManualReplay도 보존된20건 각각의 ID를 확인했다. 최초 실행297664의 후속 검증은20회×장비3개로 창고60칸이 차 INVENTORY_FULL이었다. 최종 실행은20번째까지 원본 입력을 유지하고21/22 경계에서만 호스트 입력의 장비6개를 제거해 공간을 확보했다. 제품 결함 수정이나 실제 장비 처분 검증으로 세지 않는다.
- [실행 증거·276개 입력 SHA](../../../Docs/Operations/ReviewEvidence/2026-09-19/run_history_equipment_retry_verification.json)(61d9f7). 기존 호환 증거196개 입력이 전부 같아 기존6+4회귀는 재사용했다. native JSON/IO·완료 탐험·일부 보상·전송·코덱 전환·readiness 재설정은 포트이며 JSONEncode(table) 인자 guard는 실행했다. Maker/native 포맷·RPC/재접속·모든 보상 조합의 한도는 미검증이다. 문서 영향 없음: DB02/Guide/DATA와 현재 동작이 일치하고 GDD 본문·StateMachine·ASSET도 추가 영향 없다. 조기 퇴거는 바이트 우선 보존 정책이 명시될 때, 용량 검토는 현행 코덱을 넘는 지원 입력이 확보될 때 같은 ID로 재개한다. 다음 미검토 경계는 기존 CODEC_UPGRADE bootstrap 배치의 저장 실패/불완전 ACK·재로드다. 정체0·위임0.
- 최종5352be:276입력·14지침 SHA 동일, Control120행·기존 Status 원문 보존·Contract 무변경·빈 index·동일 branch/HEAD·diffcheck0을 확인했다. 시작103개 변경 파일 중 이번 Control/Status만 달라졌고 증거1개만 추가되어104개 경로다. 제품 수정0이며 기존 UI·소스·시험을 보존했다. 줄바꿈 안내는 검사 실패가 아니며 정규화하지 않았다.

### RUN-HISTORY-CODEC-COMPATIBILITY-20260919 / BOOTSTRAP_COMMIT_ACK — 재작성 저장 실패와 새 로그인 복구 (2026-09-19 16:48 KST)

- **잘못된 준비 상태·중복 재작성 가설 기각 / 회귀 확장 완료 / 제품 수정 없음.** Control의 다음 행동을 실제 LoadAndBootstrap→Registry decode/encode/hydrate→bootstrap Stage/Commit→성공 활성화/FailLoad에 연결했다. Manager:289-301은 검증용 hydrate 후 commit하며, Batch:128-145와 Value:61-75는 code0이어도 기대 ACK 키가 빠지면 BOOTSTRAP_WRITE_0을 반환한다. Manager:233-250/569-605는 이 실패를 terminal 처리하고 읽기 재시도를 예약하지 않는다.
- 기존 [bootstrap 회귀](../../../tools/msw/tests/storage/bootstrap_load_retry_regression.py):169-451에3메서드/11사례 추가, 모두 PASS(7655d3/session23572/b6b75f,26.065초). 정상1, 오류1000004/예외×DB 미반영/전체 반영4, 빈 ACK/nil/PlayerCore만 ACK×미반영/전체 반영6이다. 마지막6은 RunHistory CODEC_UPGRADE와 publicOwnerId 보충의2-key 배치를 사용해 일부 키만 확인된 응답도 거절했다. 실패 동안 hooks/timers0·LoadComplete/LoadSucceeded/RequestReady=false·조회 LOAD_NOT_READY·mutation PROFILE_NOT_LOADED·직접/자동 저장 차단을 확인했다.
- 새 컴포넌트에서 실제 LoadAndBootstrap을 다시 실행하면 구형 저장본은1회 재작성하고 이미 ROWS_1인 저장본은0회 저장한다. readiness를 직접 true로 바꾸지 않았으며 정상 완료 재호출도 추가 읽기/쓰기0이다. history의3개 기록·sequence·summary/reportFacts·미지 필드·한글/false·삭제 예약 전체가 원본과 같고, 이미 저장된 publicOwnerId는 ACK 유실 뒤 재로드에서도 유지했다. bootstrap 실패 시 검증된 논리 상태가 메모리에 남는 것과 그 상태의 요청/저장 소비 차단을 구분하며 UoW 원문 복원이라고 주장하지 않는다.
- 기존6메서드/20사례도 PASS(3c8ee6/session21749/502762,35.761초). 기존 테스트 클래스 AST는 HEAD와 같고 [이전 코덱 호환 증거](../../../Docs/Operations/ReviewEvidence/2026-09-19/run_history_codec_compatibility_verification.json)의196개 입력도 모두 같아 해당6+4회귀는 재사용했다(c120d3). [실행·직접 관련35개 SHA](../../../Docs/Operations/ReviewEvidence/2026-09-19/run_history_bootstrap_commit_verification.json)에 결과를 보존했다. 현재 시험 설명만 README/catalog에 확장했으며 게임 문서 영향 없음: DB02:117-121/424·Guide:831-833/982·Matrix:451과 현재 구현이 일치한다.
- 한계: 합성 저장 프로필이며 플레이/크기 한도 시험이 아니다. 실제 코덱·Registry·RunHistory validator·batch/manager/계정 gate를 실행했지만 native JSON/IO/List ACK·신원·타이머·kick·다른 도메인 의미 검증/변환·빈 확장/lock repair·훅 본문은 포트다. native 저장 결과 순서·실제 RPC/재접속·Maker refresh/build/play/logs·전체 프로젝트 검증 미실행. 기존 JSON_TABLE_ARGUMENT·장비 반례 종결과 조기 퇴거/장기 삭제 장애 정책 보류 유지. 다음은 UserId 구주소 legacyOwnerCopy와 CODEC_UPGRADE가 같은 배치에 들어가는 두 저장소 실패/복구 경계다. 정체0·위임0.
- 마감25db8b(16:49:55 KST):직접35입력·14지침 SHA 일치, 시작104개 변경 중 Control/Status/시험 README/catalog만 변경·기존 bootstrap 회귀 수정과 증거1개를 더해106경로다. 제품 변경0·기존 Status 원문/Contract 보존·Control120행·동일 branch/HEAD·빈 index·Python AST/시험 단일 등록·당시 전체 diffcheck0을 확인했다. 줄바꿈 정규화는 하지 않았다. 이 마감 기록 추가 후 문서 diffcheck/위치 재확인 명령은 요청 보안 상태 판정 불가로2회 차단돼 실행되지 않았다. 앞선 성공한 수정·시험·검사는 보존한다.

### RUN-HISTORY-CODEC-COMPATIBILITY-20260919 / BOOTSTRAP_COMMIT_ACK / LEGACY_OWNER_COPY — 구주소 원본 보존과 목적지 복구 (2026-09-19 17:16 KST)

- **원본 변경·오래된 값 재복사 가설 기각 / 회귀 확장 완료 / 제품 수정0.** 실제 Control의 다음 행동을 수행했다. a862d3에서 직전 Status 마감 후 문서 diffcheck 공백을 종결하고 시작106개 변경·14지침을 보존했다. 기존 직접35입력도 같았다(c5a813). 직전 시험이 공유하던 storage 객체 대신 UserId/ProfileCode의 저장본·조회/쓰기 관측을 분리했다.
- 실제 LoadAndBootstrap→Batch:81-125의 빈 목적지 fallback→legacyOwnerCopy:13→codecRewrite:1/publicOwnerId:1→Manager:292-297의 최종 인코딩/검증→단일13-key commit을 실행했다. 모든 키가 한 번만 들어가며 UserId 원본은 쓰기/삭제 없이 바이트 그대로다. 목적지 재인코딩은 publicOwnerId 보충을 제외한13도메인의 전체 논리값을 보존했고 RunHistory의3기록·sequence·summary/reportFacts·미지 필드·한글/false·삭제 예약 전체도 같다.
- 새4메서드/11사례: 정상1, 오류1000004/예외×미반영/전체 반영4, RunHistory 또는 값이 그대로인 Resources ACK 누락×미반영/전체 반영4, 필수 Resources가 없는 원본/목적지2다.12/13 ACK도 BOOTSTRAP_WRITE_0이며 실패 뒤 조회 LOAD_NOT_READY·mutation PROFILE_NOT_LOADED·일반/자동 저장 차단·hooks/timers0·terminal kick 호출을 확인했다. 목적지가 부분 계정이면 완전한 구주소와 임의 혼합하지 않는다.
- 첫 쓰기가 미반영이면 목적지는 빈 채로 남고 새 컴포넌트의 실제 로드가 구주소를 다시 읽어1회 복사/재작성한다. 이미 전체 반영됐다면 새 로드는 목적지만 읽고 쓰기0이며 저장된 publicOwnerId와 모든 목적지 바이트를 유지한다. 완료된 manager의 중복 로드도 추가 IO0이다. readiness를 직접 true로 열지 않았다.
- 최초 bfbdc6/session25817/ed216b(46.966초,exit1)는 기존3메서드/11사례와 새 부분프로필1메서드/2사례가 PASS, 새3비교는 목적지 Characters JSON의 키 순서 차이로 실패했다. 재인코딩 목적지에 원문 순서를 요구한 시험 오류만 실제 Registry decode의 전체 값 비교로 정정했다. 원본 바이트·저장 후 목적지 바이트 검사는 유지했고 해당3메서드/9사례가 PASS(3cd338/session88256,18.720초,exit0)했다. 통과한 시험/fixture AST 불변을 확인해 고유7메서드/22사례를 인정하며 최종 전체 클래스 단일 실행 PASS로 표현하지 않는다.
- [실행 증거·직접37입력 SHA](../../../Docs/Operations/ReviewEvidence/2026-09-19/run_history_bootstrap_owner_copy_verification.json)(5a59c7). 기존 읽기6메서드/20사례는 클래스/모듈 AST가 보존돼 직전 결과를 재사용했고, 이전 코덱196입력도 같아6+4회귀는 반복하지 않았다. 시험 README/catalog만 갱신했으며 게임 문서 영향 없음: DB02:117-121·Guide:831-833·Runtime17:142-145·Technical18:464-471의 원본 보존·저장 순서·gate와 일치한다.
- 한계: 완전한 합성13-key 프로필·저장기록3건 입력이다. 다른 도메인 의미 검증/변환·빈 확장/lock repair·훅 본문, native JSON/IO/List ACK·타이머·신원·kick은 포트다. 명시적 미반영/전체 반영 주입이며 native 원자성·가시성 순서·실제 재접속/RPC·Maker·전체 프로젝트 검증을 주장하지 않는다. 다음은 구8-key 입력의 실제 BuildExpansionPayloads와 코덱 재작성 결합이며 이번13-key 실패표는 반복하지 않는다. 기존 조기 퇴거/장기 삭제 장애 정책 보류와 이전 종결은 유지. 정체0·위임0.
- 후속 변경 감지(162dec/3f9106/33147b/4f53ee): 최종 해시 검사에서 TextKeyCodec의 외부 EncodeJsonTable 변경을 발견했다. HEAD도17:12:31 KST 외부 커밋 `77cff9732c4984f0be1bec7742d52005cd2dbd86`으로 이동했고, SettlementApplication과 용량회귀에도 외부 변경이 있었다. 본 에이전트는 해당 제품/시험을 편집하거나 Git 상태를 변경하지 않았고 모두 보존했다. 초기106개가 현재도 dirty라는 가정과 기존196입력의 현행 일치 주장을 폐기한다. 당시 확인 결과는 이력으로만 유지한다.
- 현행 재검증(ad9df0/session40418):17:25:29 KST에 bootstrap 클래스7메서드/22사례가 단일 실행44.861초·exit0으로 전부 PASS했다. 실행 전후 직접38입력과 HEAD가 같았다. 현 TextKeyCodec SHA `e1c13425f659e7760d559e25c8b9cb6109168fbd2ef700c4b61306c8a7957fbf`, 시험 SHA `44c7fe0f089b0644dfaf083eaec5bcfc255852bf466bc187b590e1d57fa05748`이며3337ff에서 같은 증거에 실행/해시/외부 변경을 추가했다. 새4/11과 기존3/11을 합한22사례이고 과거 실행을 중복 합산하지 않는다. 새 외부 직렬화 구현의 전체 호환성·용량·native 검증을 대신한 결과는 아니다.
- 마감3eae9a는 직접38입력·14지침·현 HEAD/빈 index·Control120행/다음행동1개·기존 Status 접두부/Contract·Python AST·기존 읽기 클래스·시험 단일 등록/다른 catalog 항목·README1행 변경을 순서대로 확인했다. 이후 시작 파일 변경 집합에 외부 Architecture_Guide/UI부록/나인슬라이스 정책/창고 패치도 포함되어 예상 집합 단정이 실패했다. 해당 파일을 되돌리지 않았다. 후속 전체 입력/문서 차이 조회는 보안 상태 판정으로 원호출과1회 재시도 모두 차단되어 최종 전체 트리 diffcheck/외부 변경 검토까지 완료했다고 주장하지 않는다. 이미 완료한7/22 실행 결과와 확인된 개별 검사 결과는 유지한다.

### RUN-HISTORY-CODEC-COMPATIBILITY-20260919 / LEGACY_OWNER_COPY — 최종 작업 트리 검사 마감 (2026-09-19)

- 사용자 요청에 따라 새8-key 조사 대신 이전 최종 검사 공백을 마감했다. b50d52/fa271a에서 현 HEAD `77cff9732c4984f0be1bec7742d52005cd2dbd86`와 시작14개 staged 변경을 관측했다. 기존 index를 비우거나 staging/commit하지 않았다. TEMP `de-final-tree-20260919-rddm1rw8`에9133개 Git 관리·비무시 파일의 SHA와 기존 기록을 보존했고, 이전106개 파일도94개 동일·12개 알려진 변경·유실0으로 분류했다.
- 실제 결함: 새 `tools/msw/tests/ui/ui_nine_slice_policy_regression.cjs`가 catalog/README에 없어 실행기 --list도 `Unclassified test`로 종료1이었다(218257). 두 목록에 기존파일1건을 ui/feature로 추가했다. 실행기 조건 완화·시험 삭제·제품/UI 변경 없이 전체 catalog 검증과 해당 회귀의 geometry/Scale·창고 재작성2구간이PASS(08ab97), Python2개 AST/JS3개 문법도PASS(f6b023)했다. catalog105건은 실행한 시험 개수가 아니다.
- 현행 외부 코덱 변경은 기록7메서드34.247초·체크포인트4메서드4.029초 모두PASS(e077ed/session92622/3c94f1)로 직접 확인했고220입력이 실행 전후 같았다. 직전 bootstrap7메서드/22사례는38입력 불변으로 재사용했다. 첫 시도27008의 종료 출력은 identity 복구 후 소유권 오류로 읽지 못했으며 Python 프로세스가 모두 종료됐음을1a05f2에서 확인한 뒤 파일 로그를 남기는 실행으로 검증했다. 그 미확인 실행은 통과 수에 포함하지 않는다.
- 마감 검사: staged/unstaged/HEAD diffcheck, index/HEAD 보존,9133파일 재해시, 이전106파일 분류,38입력·14지침·Contract/Status 접두부,Control120행/다음행동1개,AST/기존 읽기 클래스,105개 catalog 및 전체 README 연결을 확인했다. 초기 임시 검사기에서 ignored 지침13개를 Git 목록으로만 찾던 오류와 PowerShell 전달 중 한글 표식 손상을 발견했고, 실제 지침 SHA·Unicode 표식 비교로 고친 뒤25항목PASS(568f64/session43326,17:59:44 KST)했다. 최종 기록 저장 후 결과는 [같은 증거의 final_tree_completion](../../../Docs/Operations/ReviewEvidence/2026-09-19/run_history_bootstrap_owner_copy_verification.json)에 연결한다.
- 이번 직접 변경은 README/catalog·Control/Status·기존 증거이며 게임 문서 영향 없음이다. 원본·외부 제품/UI/시험 변경을 보존했다. 호스트 전체 스위트·Maker/native JSON/저장/RPC/실제 재접속 검증은 미실행이며,11메서드 통과를 전체 프로젝트 검증으로 확대하지 않는다. 다음8-key 확장 경계 및 기존 보존정책 보류는 변경하지 않았다. 정체0·위임0.

## 2026-10-02 — 인계 후보 R029/R037/R082/R089 로컬 재확인

기준 feature/ui5 HEAD `71e45ff44f546d067b8ea855bb78f80f2e377345`, 시작 clean. 네 독립 세션의 persisted turn_context에서 `gpt-6.1-sol / medium`을 확인했다. 기존 웹 100+45 리뷰와 기존 전체 PASS는 재실행하지 않았다.

- **R037: 작성된 메서드의 격리 사슬 재현·최소 수정, Maker gate 미완료.** timeout→Load→DETAIL에서 thin header/cache가 같은 접속 RAM replay를 누락했다. projector 상세를 권위 RAM 조회로 바꾸고 Ephemeral detail cache만 우회했다. 재사용 회귀 `storage/ephemeral_manual_detail_recovery_regression.py` 3건 exit0, 수정 전 메서드 주입에서 핵심 두 실패 재검출. disconnect 복구·영속 replay·재시뮬레이션·보상 변경 없음.
- **R089: 격리 재현·최소 수정, 실제 영속 재로그인 미확정.** 최초 HOME은 기존 draft 복구를 우선하고 draft 없는 미결 성장은 기존 큐로 재개한다. 정상 PERIODIC/LEAVE는 저장 포트 기반, 선택 완료·중복·탐험 제한 해제 및 작성된 최초 Load→HOME→성장 route 사슬을 확인했다. 기존 `ui/post_settlement_growth_response_regression.py`에 핵심 회귀 1건 추가, targeted exit0. 부록16·Architecture 관련 사실 갱신.
- **R082: 이미 해결됨, 수정·문서 영향 없음.** guard 도입 `3fd84bfe87ad230fb2e316b1ea0eaad11849b896`; LOADED/LOCAL_CHANGED loaded=true만 반영한다. 기존 집중 2건과 실제 작성된 correlated 실패 3회 사슬 exit0, readiness/master/sfx·one-shot 출력 포트 보존. 실제 오디오 청취·RPC/저장 장애 주입 결과 아님.
- **R029: 미확정 차단, 제품 쓰기 없음.** 네이티브 A pending→B 확인창 도달·의미 변경 증거가 없다. 독립 세션의 필수 UI 문서 전문 출력이 잘려 최신 기획 대조는 NOT_RUN이다. 월드 조회는 `MCP tool call requires approval, but approval policy is never`로 거절됐고 재시도·우회하지 않았다. 앞선 정적/과거 대역 자료를 현재 제품 결함 또는 UI PASS로 세지 않는다. 이전 거부된 제품 쓰기 조건은 유지한다.

Maker는 root의 Play 호출 없이 edit→play가 관측되어 외부 사용 가능성이 있다. 격리 계정/저장소 및 단독 사용은 미확인이라 Refresh/Play/Stop/쓰기 RPC/실 저장은 실행하지 않았다. 다음 조건은 격리와 Maker 소유권 확보 후 변경분의 build/logs 및 실제 경로 집중 검증이다. R029는 사람이 실제 입력으로 접근성을 먼저 증명하고 기존 쓰기 승인 조건을 해소해야 한다. R095 보류 유지; commit/push/staging/reset/clean/설치/접근 우회 없음.

명령·전후 hash·diff·원시 로그·9항목 보고서·세션 메타데이터는 시스템 임시 `C:/Users/k05n1/AppData/Local/Temp/de-local-review-20261002-NgG4X6`에 보관했다. 재발 검출만 tests에 남기고 test_catalog/README에 등록했다. 기존 증거·Archive는 보존했다. 이 기록은 실제 Maker UI/RPC/영속 저장 전면 PASS나 기존 수정 수치 갱신이 아니다.

테스트 목록 확인은 `node tools/msw/tests/run_architecture_review.cjs --suite storage --list` exit1: 기존 `tools/msw/tests/combat_inspection_regression.py` 미분류에서 중단됐다. 해당 파일은 작업 시작 전 생성·수정됐고 HEAD 카탈로그에도 등록되지 않았다. 이번 새 R037 등록의 단일성·기능 폴더·파일 존재와 R089 목적 변경은 별도 검증 exit0이다. 기존 미분류 파일은 보존하고 목록 전체 PASS로 세지 않는다.

### 날개 판매 보류·수동 조우 협력 메이커 한정 (2026-10-06)

`CASH_WING_AURORA.enabled=false`로 판매 목록과 신규 구매에서 제외했다. 판매 목록을 보유 날개 선택에도 쓰던 연결을 발견해 `MonetizationCatalogLogic.GetShopCosmeticProducts`로 판매 보류 꾸미기 정의를 별도 제공하고 외형 선택을 유지했다. 수동 조우 협력 버튼은 공용 출시 게이트로 메이커에서만 표시하고 출시 선택 핸들러는 창 상태 변경·요청 전송 전에 종료한다. 기본 UI/재생성 빌더도 협력을 비활성으로 보관한다.

호스트 회귀 `shop_wing_encounter_gate_regression.py` 3건, 기존 판매중지 회귀 1건, 데이터 직렬화 9건, self-call 808 스크립트 검사를 통과했다. 기존 판매중지 fixture에 남은 통합 시간가속기 이전 가격·토큰 지급 ID는 현행 카탈로그(결정 2, 토큰 2000, 무료 ID)에 맞춰 정정했다. UIBuilder 쓰기·재읽기로 협력 기본 숨김과 기존 버튼 UUID를 확인했다. Maker Refresh 후 빌드 1359건에서 Error 0·Warning 85를 확인했다. 사용자 선택에 따라 Play와 출시 실행 검증은 수행하지 않았다. 기획·UI·흐름·데이터/자산 문서의 해당 출시 보류 설명을 함께 갱신했다.
