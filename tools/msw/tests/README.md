# MSW 회귀 테스트

`ui/league_chest_close_regression.py`·`ui/league_result_flow_regression.py`·`league/league_ack_persistence_regression.py`는 실제 리그 선택/RPC/ACK/UoW/저장 경계를 실행한다. 표시 실패·동일 선택/ID 제한 재전송·중복/늦은 완료·구형 schema1 재로드/영수증 보존과 명시 거절/불확실 차단을 검사한다. `ui/reward_acquire_recovery_regression.py`는 공통 획득 연출 오류의 가림 해제/다음 큐와 승급 이름 폴백을 검사한다. `ui/manual_settlement_route_regression.py`는 요청 ID 전달·진입 이벤트 누락·대기 상한·본부 복구·늦은 응답·완료 예외도 검사한다. 합성 원문과 UI/네이티브 저장/전송 포트이며 출시 사본·Maker·운영 DB/재접속 검증을 대신하지 않는다.

`exploration/shared_boss_liveness_regression.py`는 실제 시계/서버 프레임/요청/복구 UI 메서드에 영구 오류를 주입해 제한 재시도와 큰 catch-up 중단, 원본 보존, 같은 전투 재시도·단일 지급, 기존 확인 포기의 완료·저장 실패 원복, 잘못된 소유권/version/battle ID·조기 ACK 거부를 검사한다. LIVE 청크/준비 무진행 3초 경계, pause·비LIVE 제외, 긴 무연출 전투의 1초 진행 신호/DB 요청 0회, 중복·역행·다른 전투 신호의 무응답 은폐 방지, 준비 미완료 감시, 콘텐츠 projection 없이 지도 복구 버튼 접근, 늦은/잘못된 END와 초기 재생 오류도 검사한다. UoW/실제 저장·전송·위젯·주변 전투는 명시적 대역이며 Maker 렌더나 운영 크레딧/DB 검증을 뜻하지 않는다. 포기 시 Run 내부 결과 처리는 기존 정책이며 오류만으로 자동 포기하지 않는다.

`ui/transition_presentation_regression.py`는 정상·중복/이전 세대·감소 모션·권한 대기/타임아웃에 더해 준비 전 예외·게이트 시작/조회 예외·진단/모션 취소 실패·즉시 경로 오류가 화면 입력 잠금을 남기지 않고 권한 미확인 화면을 공개하지 않는지 검사한다. `storage/bootstrap_load_retry_regression.py`는 실제 로드 조정자의 저장소 준비/hydrate/성공 후처리 예외와 종료 시 불필요한 재검증을 검사하며, 기존 주소 이관·코덱·보상/영수증 원문 보존·실패 후 새 로드·요청/저장 차단 회귀도 유지한다. 네이티브 타이머/화면/저장/퇴장은 명시적인 호스트 포트이며 Maker·실제 출시 데이터·재접속 검증을 대신하지 않는다.

`ui/combat_impact_pool_regression.py`는 실제 mLua의 보드 이펙트 대여·반환·동시 재생·유휴 32개 상한·변형 복원·일시정지·지연 완료·전투 교체·캐스트 토큰·완료 작업 정리를 검사한다. `exploration/monster_skill_v2_effect_regression.py`는 장판 상태 행·cue 수·이탈·재진입·해제·만료를 함께 확인한다. 네이티브 애니메이션/생성은 명시 포트이며 Maker 화면·실제 FPS 검증을 대체하지 않는다.

`league/league_phase_progress_regression.py`·`league/league_round_membership_regression.py`는 구형 schema 1의 참가자 인덱스/플레이어 헤더 누락을 읽기만 복원하고, 손상된 명단·진행한 경기의 누락/비정수 점수·누적 오버플로가 원문·미수령 보상·영수증을 바꾸지 않는지 검사한다. `league/league_settlement_transition_regression.py`는 승격 전이 실패의 저장 보존과 플레이오프 시작 시드·이후 동점 순위·잘못된 커서의 안전한 결과 투영을 검사한다. `league/league_performance_score_regression.py`·`exploration/dungeon_result_report_boss_fact_regression.py`·`league/champions_replay_review_regression.py`는 공통 보스 정책의 확정 참가자별 점수, 전리품 자격과 처치 참여 구분, 미확정 처치 제외·구형 결과 유지 및 원본/리플레이 격리를 확인한다. 합성 JSON과 명시된 주변 업무 포트를 사용하는 호스트 회귀이며 실제 출시 저장본·Maker·운영 DB 검증은 아니다.

`exploration/shared_boss_transition_boundary_regression.py`는 제품 `ExecuteTransition`과 네 wrapper를 그대로 실행한다. 구조 비교 probe의 fixture/주변 업무 포트만 재사용하고 실험용 guard는 설치하지 않는다. 8종 부분 실패의 원상·참조 보존/재시도/단일 결정·END, 오류 코드·구형 종료 호출, 별칭/순환 그래프, 기존 JSON 보상·영수증, 실제 서버 프레임/시계 경로에서 100회 실패 재시도의 EPHEMERAL 헤더·dirty·DB 호출 보존을 검사한다. JSON 입력은 호스트 fixture이며 실제 출시 저장 사본을 뜻하지 않는다.

같은 회귀는 마지막 참가자 이탈·권리 포기의 중첩 실패, 탈진과 구형 turn/현재 tick 폐쇄의 실패 반환, 실제 권위 시계에서 두 번째 폐쇄 퇴장 실패의 전체 원복·재시도를 검사한다. 권리 포기/강제퇴장 포트와 전투 구성은 명시적인 대역이며 실제 Maker 화면·운영 DB의 증거와 구분한다.

`exploration/shared_boss_return_regression.py`는 공유 전투 ACK의 후퇴 위치·강제퇴각 정산·중복/다른 전투 격리, 다른 소대 교전과 로컬 입력 분리, 배회 재교전 HP/기여도 보존, 처치 상태 유지, 결정 지급 실패의 객체 참조 복구·단일 재지급, 업무 확정 전 로스터/END/커서 보류, 화면 이탈 후 세션 RAM 리플레이 복구·토벌 요약, 다른 소대의 다음 라운드와 이전 END 격리를 실제 mLua 메서드로 검사한다. 화면·전투 구성·저장·스칼라 주변 업무는 명시적인 호스트 포트이며 Maker·운영 DB 검증을 대신하지 않는다.

공유 보스 구조의 대안 비교는 `tools/msw/probes/shared_boss_architecture_comparison.py`를 사용한다. 제품을 수정하지 않고 고정한 본문에서 현재·단순 분리·공통 경계·분리+경계를 실행한다. `--freeze <프로젝트 밖 새 폴더>`로 입력을 보관한 뒤 `--root <고정본>/baseline`에 `--suites`, `--experiments`, `--normal`, `--benchmark`를 각각 사용한다. 결과·해시·반복 로그는 프로젝트 밖에 보관한다. 이 도구는 설계 검증용이며 기본 출시 감사나 Maker 검증에 성공한 것으로 집계하지 않는다. 판단 범위는 Architecture_Guide의 「공유 보스 전이 경계 설계 검증」을 따른다.

공통 경계 도입 후 현재 제품 소스는 기본 `baseline` 실행만 지원한다. `--suites` 또는 `--normal`은 제품 본문을 실행하며, 과거 후보 비교/실패 실험/벤치마크는 반드시 도입 전 고정 소스를 지정한다. 이미 도입한 소스에 실험용 경계를 중첩하지 않는다.

`exploration/carried_bag_query_purity_regression.py`는 가방 조회·비상 선택·정산이 같은 정규화된 사본을 읽고 원본/기존 영수증을 변경하지 않는지, 명시 mutator와 공유 drop 지급이 저장 성공 경계를 지키는지 검사한다. 카탈로그·복사는 호스트 포트이며 Maker·운영 DB 검증과 구분한다. 실행 결과는 해당 탐험 리뷰 담당자의 근거를 따른다. 카탈로그 등록 자체를 통과로 집계하지 않는다.

`ui/reward_icon_lifetime_regression.py`는 보상 icon/row driver의 교체·숨김/삭제·예약 실패·재진입과 retained drop 정리를 검사한다. `ui/shared_overlay_lifetime_regression.py`는 공용 overlay·widget·tooltip·counter의 연결 기록/curve/후속 단계 소유권, 종료·즉시 정착·formatter 재진입을 검사한다. `ui/recycle_scroll_geometry_regression.py`는 행/정렬·양 스크롤 축의 부분 행·소수 길이와 재활용 왕복, 잘못된 크기에서 기존 셀 보존, 렌더러 재진입의 cell-set 소유권을 검사한다. 모두 실제 작성 mLua 실행부를 사용하며 native timer/spawn/vector/tween/이벤트/상속 경계는 명시적인 호스트 포트다. Maker 빌드·화면·성능·라이브 DB 검증을 대신하지 않는다.

`lifecycle/facility_state_schema_regression.py`는 실제 시설 상태 정책·PendingJob·PersistenceDomainRegistry의 로드/저장 검증으로 미지원 생애주기/개별 작업·교관·성향 후보 버전과 손상된 교관 레코드·잘못된 기존 카운터의 원문 보존·인코딩 차단, 기존 표식 없음/0~5의 보충·왕복·재실행, 작업·미수령 보상·영수증·시장 outbox 보존을 검사한다. `GetValidationCode`는 저장된 포인트·은퇴 횟수·작업 순번의 잘못된 값을 반올림하거나 0으로 바꾸지 않으며, 없는 선택적 필드만 보충한다. 네이티브 코덱·저장·카탈로그는 명시된 호스트 포트이며 운영 DB·Maker·실제 재접속 검증과 구분한다.

`lifecycle/character_level_version_regression.py`는 실제 대원 이관·검증·레벨 변환 메서드로 기존 표식 없음/0/1의 연속 레벨 변환과 JSON 저장·재로드·재실행, 현재 표식2 무변경, 미래·잘못된 표식의 원문·미결 보상·영수증 보존을 검사한다. `economy/equipment_optimization_regression.py`의 완료 재전송 사례는 장비에 남은 대상·요청 기록으로 이후 대원 잠금/은퇴/부재에서도 무변경 성공하고 다른 요청·빈 기록은 거절함을 검사한다. 순수 호스트 사본·명시 포트 검증이며 실제 운영 사본·Maker/네이티브 저장·재접속을 검증하지 않는다.

병행 저장 리뷰의 `storage/bootstrap_stored_empty_regression.py`, `storage/uow_receipt_conflict_regression.py`, `storage/misfiled_gold_migration_regression.py`도 core 목록에 등록했다. 실행 결과와 미검증 범위는 각 저장 리뷰 담당자의 근거를 따른다. 등록 자체를 실행 통과로 집계하지 않는다.

저장·경제 구조 리뷰의 `storage/resource_schema_migration_regression.py`, `storage/financial_ledger_unknown_state_regression.py`, `storage/operational_empty_state_regression.py`, `storage/resource_once_receipt_state_regression.py`, `storage/shared_storage_batch_scope_regression.py`, `economy/ledger_payload_credit_plan_regression.py`를 core에 등록했다. 실제 mLua로 구형 자원 필드·영수증·별칭 지급 계획·미지원 상태·부분 변경 방지·운영 revision 대기와 global/user 주소 선택을 검사한다. JSON 저장 후 재로드와 실패 원문 보존은 호스트 사본으로 확인하며, 네이티브 저장·시계·handle 부재는 명시 포트다. Maker·라이브 DB·실제 접속이나 기능 진입 검증을 대신하지 않는다.

`lifecycle/clinic_start_transaction_regression.py`는 실제 시설 시작·생애주기 보충·UoW 메서드로 지정 슬롯 점유/미개방 거절과 로드 준비 실패 시 구형 V4 작업·미수령 작업·영수증 원본 보존, 빈 슬롯 등록·기존 시작 영수증 재전송을 검사한다. `lifecycle/growth_reward_receipt_conflict_regression.py`는 실제 성장 애플리케이션·캐릭터 기록·인벤토리 단건 지급·UoW 메서드로 인벤토리에만 남은 옛 지급 영수증이 다른 미결 선택/거절을 보상 없이 완료하지 못하게 하고, 정상 지급·완료 재전송·저장 실패 후 복구/재시도를 검사한다. 네이티브 JSON·저장·카탈로그와 성장 후보 생성은 명시된 합성 포트이며 실제 운영 DB·Maker·재접속 검증과 구분한다.

`ui/league_selection_render_regression.py`는 일반 던전 편성과 같은 공용 카드 표시기를 사용하는 리그 선택/해제, 인원 제한·잠김·재활용 셀 연결, 선택 시 그리드 재등록/아바타 재적용 방지와 에너지 충전 아이콘의 숫자·여섯 언어 비용 안내를 검사한다. 네이티브 UI는 합성 포트이며 실제 렌더링 실측과 구분한다.

`storage/operator_presence_regression.py`는 실제 접속 조회 로직과 운영 화면 메서드로 MSW 인스턴스 페이지 순회·전체 응답/누락·조회/전송 실패·권한 회수·퇴장·중복/지연 응답, 현재 다섯 행의 30초 갱신과 DB 재스캔 방지를 검사한다. 네이티브 인스턴스·유저·전송은 합성 포트이며 게시 환경의 다중 서버 실측을 대신하지 않는다.

`ui/reward_grid_state_regression.py`는 보상 그리드의 실제 갱신·호버 메서드로 재사용 슬롯의 이전 행·자원 연결 해제, 이전 설명창 종료, 빈 행 및 지연 숨김 콜백 격리를 검사한다. `exploration/monster_roster_79_regression.py`는 5개 테마의 정예→다음 등급 일반 사슬과 79종 로스터·등급·호환·보스 스킬 선택 경로를 검사한다. 두 검사는 네이티브 UI·카탈로그 포트를 사용하는 호스트 회귀이며 Maker 검증과 구분한다.

`exploration/combat_entry_damage_regression.py`는 실제 피해 공식과 공격 스냅샷·방어 투영에서 정예 완성 피해 배율의 물리·마법·고정·치명타·주기 피해 보존을 검사한다. `tooling/maker_system_overlay_builder.test.cjs`는 원본 `SourceAssets`가 없는 분리된 임시 작업 공간에서 실제 UIBuilder로 재생성하고 출시 숨김·입력 통과·D3vBO 리소스를 검사한다.

`ui/scout_confirmation_regression.py`는 실제 시설 UI 메서드와 네이티브 UI·RPC 포트로 확인 전/취소 시 요청 없음, 예 이후 기존 요청 1회, 작업 교체·자연 완료·권 잔액·지역 정책 재검사, 빈 슬롯과 단일 빨간 즉시완료 버튼을 검사한다. 2026-10-04 호스트 4건 통과. 기존 지역 정책 회귀의 countdown 사례 1건과 `tooling/facility_action_touch.test.cjs`의 중앙 대체 버튼·간격·터치·UUID·치료소 가상 목록 보존 사례 1건도 통과했다. Maker에서는 실제 버튼 콜백의 팝업·취소와 격리한 클라이언트 작업의 탐색 표시를 확인했고 실제 계정 권 소비·저장은 실행하지 않았다.

`storage/ephemeral_snapshot_cache_regression.py`는 실제 서버 전체·부트스트랩 JSON 캐시와 RAM 탐험 요약을 연결해 노드·보급·전투 변경, 버전 증가 없는 tick 진행, RAM 제거, 영속 캐시 재사용·무효화와 Ephemeral 진입을 검사한다. native JSON/엔티티 및 비탐험 투영·정적 콘텐츠는 명시적 호스트 포트이며 Python 실행은 NOT_RUN이다. Maker·RPC 전달·저장·재접속 검증을 대신하지 않는다.

2026-10-04 증분 등록: `storage/operator_feature_access_regression.py`는 운영 workspace·console gate와 COMMAND_ATTEMPT 감사 저장 뒤 역할 강등/호출자 퇴장 시 핸들러 차단, READ 유지·권한 복원·감사 기록 보존을 검사한다. roster/storage·전송·위젯·시계는 명시 포트다. 기존 fixture에 추가한 두 메서드는 정적으로 검토했으며 등록은 실행 성공을 뜻하지 않는다.

같은 회차의 `storage/operator_detail_capability_regression.py`는 운영 상세 조회 대기 중 진단 권한 회수·명부 실패·취소와 일반 ACCOUNT_READ 요약·캐시 재사용을 검사한다. `exploration/status_reduction_snapshot_regression.py`는 실제 장비 스냅샷→공개 투영→양팀 전투 초기화→상태 적용에서 감각·장비 지속 감소 합산, 명시 override·구형 필드 부재·패시브·80% 상한을 검사한다. 세 fixture의 Python/호스트 mLua 실행과 Maker 검증은 NOT_RUN이며 정적 독립 검토와 구분한다.

`ui/operator_read_timeout_regression.py`는 운영 조회 응답 유실의 30초 만료·수동 재조회·지연 응답 폐기·감사 화면 이탈 및 변경 요청 보존을 검사한다. `ui/combat_inspection_regression.py`는 전투 상세의 현재 스탯·버프/디버프 색상/화살표·툴팁과 배속 계약을 검사한다. `ui/combat_party_skill_hud_regression.py`는 왼쪽 상단 아군 스킬·실제 쿨타임·PC hover/모바일 설명·공유 전투 페이지·머리 위 아이콘 제거·전투 종료 정리를 검사한다. 이 검사들은 실제 작성 mLua와 호스트 포트를 사용하며 Maker 렌더링/게시 저장 검증을 대신하지 않는다.

`ui/operator_request_recovery_regression.py`는 상세·감사 명시 실패, 권한 상실, 검토별 요청 ID·동일 승인 재확인, 변경 응답 지연과 다른 계정 화면 격리, 미리보기/폼 시간 초과, 조회 중복 합치기·내보내기 이탈과 문의 딥링크 보존을 실제 mLua로 검사한다. `storage/review2_request_lifecycle_regression.py`는 운영 업무 예외의 상관 응답·이미 응답한 요청의 중복 방지·기존 저장 차단까지 검사한다. 전송·UI·DB는 호스트 포트이며 Maker 실행이나 운영 계정 변경 검증이 아니다.

`economy/engraving_catalog_count_regression.py`는 manifest와 현재 각인 행 수의 일치, 연속 rank·추첨 경계, 슬롯별 비어 있지 않은 활성 옵션을 검사한다. `exploration/combat_deployment_catalog_regression.py`는 실제 공개 공간 규칙과 배치 메서드로 기존 20개 칸·누락/중복/진영 오류 거부·캐시 재사용을 검사한다.

`tooling/event_theme_seal_contract.test.cjs`는 병행 콘텐츠 작업의 테마별 봉인 A/B 공유 ID와 던전 참조, 이벤트 KO/EN 문구를 검사한다. 증분 구조 보수에서는 목록 등록만 보완했으며 해당 테스트 본문·데이터를 수정하거나 실행 성공으로 집계하지 않았다.

`storage/operator_export_authorization_regression.py`는 게시 환경 명부 정책과 실제 내보내기 RPC 메서드로 일반 사용자 거절, 운영자·위임 READ 허용, 저장소 조회 중 권한 회수, 캐시 조각 접근 및 명부 실패 차단을 검사한다. 대상 계정과 저장소는 합성 데이터다.

`storage/transient_memory_lifecycle_regression.py`는 실제 mLua 메서드로 공유 응답 캐시 상한·대체 응답, 대화 퇴장, 운영 조회의 만료·완료·종료 회수와 읽기 대기 중 취소를 검사한다. 네이티브 저장소는 테스트 포트이며 Maker 힙 측정은 아니다.

2026-09-26 증분 보수: `tooling/localization_audit_contract.test.cjs`는 개척 패키지의 구매 전후 번역 키와 `support.discord.*` 소유권을 검사한다. `incremental_review_execution.test.cjs`의 `priority2 storage owners`·`engraving coverage` 사례는 분리된 우편 저장/ACK 가드와 침략 전용 드롭 범위를 양성·음성 입력으로 확인한다. 변이 카탈로그 회귀는 제품의 테스트용 fallback 대신 실제 `Mutation*Data.csv`를 주입하며 데이터셋 누락 거절도 검사한다. 병행 Stage3의 기존 `storage/ephemeral_exploration_stage3_regression.py`는 목록 누락만 보완했으며 등록은 실행 성공을 뜻하지 않는다.

연결형 계정 probe는 논리 도메인 13개와 DB Stage3의 물리 anchor 10개를 구분한다. 저장 바이트 비교는 실제 `PersistenceAccountLayoutLogic.Expand`를 거치며, 묶음 멤버 누락을 허용하지 않는다. `personal_mail_ack_regression.py`의 native ACK 포트는 신규 영수증의 선행 영속 저장과 기존 ACK timestamp 불변을 검사한다. `combat_outcome_presentation_regression.py`와 `mutation_gameplay_regression.py`는 서버가 ClientOnly 번역을 호출하지 않고 클라이언트가 이름/변이 문구를 구성하는 경계도 보호한다. 개별 실행 상태와 미검증 항목은 증분 감사 계획 §17.8~17.9 및 canonical state를 참조한다.

연결 계정의 선택 사례는 lazy fixture로 해당 시나리오만 준비한다. authored 탐험 비교는 정본 CSV의 ephemeral writer 기본값을 명시하고, 별도 Stage3 호출의 명시 입력은 보존한다. cold 재접속은 실제 ByInfo 쓰기에서 얻은 태그 메타데이터를 전달하며 raw 값에서 태그를 추정하지 않는다. 논리 비교는 실제 저장 sanitizer와 읽기 계약이 확인된 `run.parties.<id>.mobilityEffects`의 빈 기본값만 정규화한다. 활성 효과·다른 경로·미지 필드 변경은 계속 검출한다.

사용자 승인된 BOSS 계약은 정본 단계 상한 이내 종료와 상한 이후 poll의 추가 쓰기 없음이며, 정산·재접속·중복 방지 검사는 유지한다. ActiveRun 현재 V5 표본은 8209바이트·3크레딧이다. 역사적 바이트 표본과 고정 alias/행 digest는 별도로 그대로 검사한다. 호스트 연결 성공은 Maker/native 저장 합격을 뜻하지 않으며, producer 입력이 병행 변경 중이면 해당 검증은 보류한다.

전투 지문 gate의 현재 기대값은 사용자 승인된 `placement-hex-56-inherited-unique-v11` Maker 실측이다. `fixtures/combat_determinism_runtime.log`의 6개 시나리오별 2회 실행·전체 cue 일치·28개 계약 성공과 실행 전후 동일한 sourcePin을 근거로 갱신했으며, 기대값 변경은 보호 검사나 한도 완화를 뜻하지 않는다.

테스트는 기능별 하위 폴더에 두고 [test_catalog.json](test_catalog.json)에서 기능과 실행 우선순위를 관리한다.

`exploration/shared_boss_preparation_regression.py`는 공유 보스 첫 입장·난입의 배치 대기와 `START_COMBAT` 참가, 기존 HP·위치·RNG 보존, 오른쪽 슬롯 배치·보스 칸 거절, 준비 확인 이후 LIVE 큐·종료·수신 ID 필터, 빈 고유스킬 상태의 RAM 발행·구형 복구를 검사한다. 구형 전체 Run JSON도 같은 ID 검증 후 LIVE 준비 확인을 처리하고, 소실된 ephemeral RAM은 헤더로 대체하지 않는다. 로스터 생산자의 규칙 버전이 현재 재생 분기로 전달되고 준비 DTO는 LIVE가 아니며, 늦은 참가 틱 900을 유지하는지도 검사한다. `boss_node_marker_regression.py`는 직접 인접 관측·처치 후 숨김·실제 이동 연출의 도착 전 비공개를, `boss_retreat_regression.py`는 공유 보스 사망·시간 상한 패배의 두 연결 후퇴·잔여 HP 보존·실패 원복·동시 전멸의 저장된 소대 순서를 검사한다. 서버 시계와 피해 계산은 명시 포트이며 Maker 실계정의 전투 종료 검증을 대체하지 않는다. `shared_boss_clock_integration_regression.py`의 시계 전용 사례는 성공하는 idle NPC 포트를 사용하고 NPC 행동·실패 사례는 해당 포트를 별도로 교체한다. 프레임 사례는 실제 OnUpdate·작업 사본·계정 작업 코드를 연결해 소수 시간, 쓰기 대기, Run 교체/퇴장/저장 차단과 경계 실패 후 사본 보존을 검사한다. 프레임 전달과 해당 사례의 전투 단계는 포트다.
이 목록은 실행기의 기준이다. 새 테스트가 분류에서 빠지거나 등록 파일이 사라지면 실행 전에 실패한다. `tests/` 안의 파일은 등록한 기능 폴더와 실제 위치가 다르거나 상위에 놓여 있어도 실행 전에 실패한다.

```text
tests/
├─ storage/      저장·로그인
├─ economy/      재화·장비·우편·보상
├─ lifecycle/    시설·대원·스카우트
├─ league/       리그·정산
├─ exploration/  탐험·NPC·미니게임·전투
├─ ui/           화면·로딩
├─ tooling/      개발 도구 검사
├─ maker/        Maker 검증 스니펫
├─ README.md
├─ test_catalog.json
└─ run_architecture_review.cjs
```

2026-09-13 폴더 정리로 기존 `tests/<파일명>` 58개를 아래 목록의 기능 폴더로 이동했다.
파일명은 유지하므로 과거 보고서·증거의 옛 경로는 아래 파일명 링크로 현재 위치를 찾는다.
`Archive/`와 원본 증거 JSON·로그의 경로·해시는 당시 기록으로 보존한다.
경로 변경으로 생긴 해시 차이만으로 완료한 기능 검토를 다시 열지 않는다.
기존 `tools/msw/`의 공통 검사 4개는 원래 위치에서 실행 목록에 계속 포함한다.

## 무엇을 언제 실행하나

증분 보수는 `--file <등록된 경로> [--case Class.test_name] --state <JSON>`으로 한 항목만 실행한다. 이전 성공은 재사용하고, 실패 파일 내부의 성공 사례가 있으면 파일 전체 실행을 거절하여 `--case`를 요구한다. Python `unittest.main` 진입부에 한해 사례 선택과 `-f -v`를 사용한다. 지원하지 않는 선택, 미등록 파일, 같은 입력의 실패 재시도, 미검토 중첩 실행은 전체 실행으로 대체하지 않는다. `tooling/incremental_review_execution.test.cjs`는 호스트 선택 실행 경계를, `tooling/incremental_release_audit_execution.test.cjs`는 릴리스 감사의 단일 규칙·subject 선택과 정책 제외·중첩 차단·전역 context fingerprint 경계를 각각 가짜 자식 호출과 임시 파일로 검사한다.

상태표는 계획서 §5의 `schemaVersion=1`, `scope=INCREMENTAL_REPAIR_NOT_FULL_RELEASE`, `checks` 배열을 사용한다. `--report-only --state <JSON>`은 기록 집계만 하며 카탈로그·제품 검사·자식 프로세스를 실행하지 않는다. 과거 입력 동등성이 미확인인 성공은 `PASS_REUSED_HISTORY`로 유지한다. 자동 의존 그래프를 추정하지 않으므로 수정 영향은 `inputFiles`와 `impactReason`에 명시한다. 전체 실행의 기존 CLI는 보존하지만 현재 증분 보수 작업에서는 사용하지 않는다.

| 선택 | 용도 | 실행 시점 |
|---|---|---|
| `core` | 데이터 유실·중복 지급/차감·로그인·정산 보호 | 저장·재화 공통 경로 변경 시, 출시 전 |
| 기능 이름 | 해당 기능의 핵심·기능 검사 모두 | 해당 기능 수정 시 |
| `tooling` | 구조·목록 생성·검사 도구 회귀 | 관련 도구 변경 시 |
| `all` (기본값) | 등록된 호스트 자동 검사 전체 | 폭넓은 변경 후, 출시 전 |
| `maker --list` | 수동 Maker 검증 목록 | 실제 엔진 검증 필요 시 |

`core`는 빠른 맛보기 검사가 아니라 피해가 큰 실패를 우선 확인하는 묶음이다.
기능 검사도 정상 동작을 보호하므로 삭제 대상이 아니다. 중요도와 검증 방식은 별개다.
호스트 검사는 Maker 빌드·실제 저장·재접속 검증을 대신하지 않는다.

계정 묶음은 `storage/account_layout_regression.py`(무손실·크기·ACK), `storage/account_layout_lifecycle_regression.py`(실제 저장 수명·dirty 격리·원본 복구), `storage/account_layout_migration_regression.py`(구형 변환·timeout·재접속)로 검사한다. 긴 bootstrap 검사는 파일별 180초 제한을 지키도록 수명과 변환 사례로 분리한다.

`storage/exploration_journal_codec_regression.py`·`storage/settlement_injury_order_regression.py`는 핵심 저장 검사에 등록되어 있다. 자동 보관 원문의 무손실 코덱과 정산 부상 순서 계약을 검사한다.

## 실행 명령

`storage/retired_monster_skill_replacement_regression.py`는 개발 단계에서 제거한 몬스터 스킬 75종의 현행 교체, 슬롯 중복 방지·숙련도 보존·스킬북 수량 합산·교관/은퇴 선택·미결 레벨업 후보의 재이관 멱등성을 검사한다. 실제 카탈로그와 mLua 메서드를 실행하며 네이티브 서비스는 호스트 포트다.

프로젝트 루트에서 실행한다. 다른 폴더에서 실행기의 절대 경로를 호출해도 프로젝트 루트를 기준으로 실행한다.

```powershell
# 핵심 데이터·재화 검사
node tools/msw/tests/run_architecture_review.cjs --suite core

# 시설·대원·스카우트 검사
node tools/msw/tests/run_architecture_review.cjs --suite lifecycle

# 호스트 자동 검사 전체 (기존 명령 유지, 실행 범위 확대)
node tools/msw/tests/run_architecture_review.cjs

# 실행 없이 대상과 목적 확인
node tools/msw/tests/run_architecture_review.cjs --suite economy --list
node tools/msw/tests/run_architecture_review.cjs --suite maker --list

# 개별 검사
python -B tools/msw/tests/lifecycle/scout_instant_deadline_regression.py
node --test tools/msw/tests/tooling/architecture_extract.test.cjs
```

Python·Node와 기존 Lupa 의존성이 필요하다. Python 실행 파일은 `PYTHON` 환경변수,
별도 의존성 폴더는 기존 `--lua-deps PATH` 옵션으로 지정한다.
공용 Lua 5.4 하네스는 `for`/`while` 안의 mLua `continue`를 지역변수 범위와 `break`/`return`을 유지하는 제어 흐름으로 변환한다. 문자열·주석은 변환하지 않으며, `repeat`의 `continue`나 함수 경계를 넘는 잘못된 사용은 명시적으로 거절한다. 전체 mLua 문법을 지원하는 Maker 컴파일러가 아니며 변환기와 실제 로딩 warmup의 회귀는 `loading_resolution_regression.py`에 포함한다.
파일별 제한 시간은 180초다. 실패해도 다음 검사를 실행하고 마지막에 전체 결과와 실패 종료 코드를 반환한다.
실행기 자체는 결과 파일을 생성하지 않고 표준 출력·오류로 내보낸다. 개별 검사의 임시 자료 처리 방식은 그대로다.
Maker 스니펫은 자동 실행하지 않고 결과의 `makerNotRun`에 표시한다.
`--suite maker` 단독 실행은 성공으로 처리하지 않으며 `--list` 사용을 안내한다.

별도 전투 작업에서 추가된 `exploration/combat_damage_presentation_regression.py`도 전체 검사에 포함한다. 디버그 cue 설정과 실제 피해/완전 흡수 표시 분류를 확인하며, native 화면 렌더 검사로 간주하지 않는다.
`exploration/combat_death_presentation_regression.py`는 같은 기존 작업의 동시 사망·일시정지·skip·중복 종료·화면 종료 수명 회귀를 포함한다. 두 파일의 구현이나 assertion은 DB 도구 등록 과정에서 변경하지 않았다.
`exploration/combat_impact_timing_regression.py`는 충돌 시점과 확정 피해·사망·END의 순서, 배속·일시정지·skip 경계를 검사한다. 기존 테스트 구현은 보존하고 실행 목록만 연결했다.

`exploration/exploration_command_boundary_regression.py`는 수동·자동 탐험 명령/인자 길이 경계와 거절 시 부작용 방지를 검사한다. `ui/operator_state_ownership_regression.py`는 운영 작업 의도가 화면 전환과 지연 응답 뒤에도 같은 요청 ID를 유지하는지 검사한다. 두 검사는 호스트 포트 기반이며 Maker 화면·실계정 저장 검증이 아니다.

## 기능별 목록

`lifecycle/retired_remedy_regression.py`는 병행 작업의 회복제 폐기 계약을 검증한다. 신규 획득/구형 사용 요청과 표시를 막되 과거 저장 잔액은 유지하는 기존 테스트를 실행 목록에 연결했다.

`exploration/combat_intro_presentation_regression.py`는 병행 전투 작업의 기존 시작 연출/준비 경계를 검사한다. 준비 중 pause·배속·취소·중복 ready와 서버 기습 메타데이터의 표시를 검증하며 테스트 구현은 등록 과정에서 수정하지 않았다.

현재 병행 작업의 `exploration/event_stat_probability_regression.py`, `exploration/injury_v3_regression.py`, `lifecycle/clinic_instant_regression.py`도 기존 구현 그대로 기능 검사에 등록했다. 각각 확률 표시/판정, 저장된 부상 규칙/정산, 치료 비용·원자성·대원 수를 검사하며 명시된 native/gameplay fixture가 있으므로 통과를 실제 Maker 판정으로 확대하지 않는다.


`tooling/persistence_candidate_probe_regression.py`는 미채택 저장 표현 조사 도구의 비교 기준을 검사한다. bool과 숫자·키 없음과 null을 구별하고, 배열 변경·250개 결정적 혼합 입력·전투 cue 순서와 미지 필드를 손실 없이 복원하며 입력을 바꾸지 않는지 확인한다. 예약 표식 충돌은 거절한다. 호스트 시제품 5개 검사이며 제품 Writer·장애 복구·Maker 검증을 대신하지 않는다.

**핵심**은 `core`, **기능**은 해당 기능 변경 시, **도구**는 관련 도구 변경 시,
**Maker**는 지정된 Maker MCP 실행 환경에서 검증한다는 뜻이다.


### 저장·로그인·요청 수명 — `storage`

`ephemeral_manual_detail_recovery_regression.py`는 같은 접속에서 timeout→Load→DETAIL→재생 경로, warm/cold 조회의 현재 RAM 반영, replay ID 불일치·RAM 부재의 차단과 legacy signature·응답 복사본을 검사한다. `ui/post_settlement_growth_response_regression.py`의 최초 HOME 사례는 작성된 Load 응답·화면 전환·본부 진입·성장 큐 사슬과 초안 우선·중복 큐 방지를 검사한다. 두 검사에서 native 이벤트·엔티티·저장·렌더링은 명시적 포트이며 실제 Maker UI·RPC·영속 저장 합격을 뜻하지 않는다.

탐험 진행은 서버 메모리 전용 runtime(`EPHEMERAL_RUN_V1`)만 사용한다. 구형 체크포인트·저널·리플레이
세그먼트 writer와 그 회귀는 2026-09-28 제거했고, 신형 헤더·정산 초안·퇴장/로그인 정리는
`ephemeral_exploration_stage3_regression.py`, 자동 보관 원문 재사용은 `auto_archive_replay_reuse_regression.py`가
검증한다. 네이티브 I/O와 명시된 스케줄러/owner ACK는 호스트 포트이므로 Maker 실행 및 게시 크레딧 잔액 관측과 구분한다.

`fact_outbox_working_copy_regression.py`는 원본 재화·퀘스트·업적·outbox의 단일 commit,
실패 시 전체 복원, 재시도 후 중복 적용 방지와 참여자 누락 거절을 함께 검증한다.

| 테스트 | 중요도 | 확인하는 내용 |
|---|---|---|
| [liveops_analytics_queue_regression.py](storage/liveops_analytics_queue_regression.py) | 기능 | 실제 분석 이벤트 생산자·전송 로직→실제 SQLite 수집기의 분할 배치 ID·ACK 유실 재시도·HTTP 대기 중 신규 사건 보존·전체 UTF-8 64KiB 경계·만료 바이트 회수·시도 한도; native HTTP/clock은 명시적 포트이며 외부 전송·Maker 실행 없음 |
| [live_release_safety_regression.py](storage/live_release_safety_regression.py) | 핵심 | 별도 출시 보호 작업의 운영 플래그·미래 schema·누락 도메인·불변 backup graph·session ownership; native 저장은 포트이며 실제 세션 수명 보장은 별도 |
| [account_packed_credit_regression.py](storage/account_packed_credit_regression.py) | 핵심 | 계정 세 도메인의 기존 wire 완전 복원·Writer 중단·도메인/schema/중첩/손상 거부·4K 비용 선택; native JSON/IO는 포트 |
| [record_shape_codec_regression.py](storage/record_shape_codec_regression.py) | 핵심 | 불변 기록의 모든 필드·숫자 표기·빈 배열/객체·null 보존, Writer 중단과 손상 사전/참조/출력 상한 거부; native JSON/IO는 포트 |
| [storage_credit_observation_regression.py](storage/storage_credit_observation_regression.py) | 핵심 | 실제 진단 helper의 키별 UTF-8 바이트·4,000B 경계·Transact 2배·부재 키/페이지 추정, 비식별·128개 버킷 한도·generation 재설정과 계측 예외 격리; native JSON/clock/IO는 포트 |
| [storage_credit_observation_gaps_regression.py](storage/storage_credit_observation_gaps_regression.py) | 핵심 | 문의 quota·분할 조회·실제 삭제 키/메서드, 우편 선출, 운영 목록 다음 페이지·요약·감사·영수증의 관측 누락과 삭제 전 읽기 실패의 가짜 삭제 방지; 계측 예외 시 기존 I/O 결과·호출 수 보존, native IO/clock/page는 포트 |
| [storage_credit_integration_regression.py](storage/storage_credit_integration_regression.py) | 핵심 | 실제 bootstrap의 페이지 호출 수·26키/부재/실패·교차 요청 격리, 유료 영수증 포함 최종 바이트, 검토된 7종 단일 키 Batch/다중·유료 Transact 분리와 불완전 ACK·generation·UoW/불확실 저장 차단, Increase 포함 native I/O 관측 연결; native JSON/IO/entity/catalog는 포트 |
| [storage_credit_exhaustion_regression.py](storage/storage_credit_exhaustion_regression.py) | 핵심 | 공유 Get/Set/CAS·전투력 인덱스의 1000005 재시도 중단과 원래 오류, 일반 timeout/충돌 처리·소모적인 마지막 대기 제거·상위 작업 재시도 경계, 운영 감사 번호 발급/불변 레코드 저장 실패 시 재시도 중단; native IO/clock은 포트 |
| [operator_account_inspection_regression.py](storage/operator_account_inspection_regression.py) | 핵심 | 계정 조회 권한·감사 선행·대상 저장 쓰기 금지, 누락/빈 값/미래 형식/페이지 실패, 표본/필드 제한, 늦은 UI 응답 차단, 감사 번호 재사용 금지·기존 일일 기록 읽기·최근 서버 영수증 표본·구매 ID 대조/권한 철회·ref 식별자 검색 |
| [operator_operation_inbox_regression.py](storage/operator_operation_inbox_regression.py) | 핵심 | 회수 작업 inbox의 취소·완료 참조 정리, 미처리 32건 상한, 연결 누락 재시도, 로그인 1회 적용, 감사·작업 본문 보존; native 저장·권한·엔티티는 포트 |
| [operator_reclaim_recovery_regression.py](storage/operator_reclaim_recovery_regression.py) | 핵심 | 실제 회수·영수증·감사·UoW·로그인 복구의 대상 커밋 후 중단, 실제 잔액/장비 스냅샷, 감사 후 작업 CAS 유실·시각 변경·동일 결과 재사용·오염/조회 실패 보존; native 저장·최종 트랜잭션은 포트 |
| [operator_audit_grouping_regression.py](storage/operator_audit_grouping_regression.py) | 기능 | 실제 감사 목록의 INTENT/BIND/RESULT 순서·분할 페이지 병합, 최종 상태·대상·기간 필터, 25행 결과 페이지·조회 실패 커서 보존·개별 기록 조회 호환; native 저장 페이지/JSON은 포트 |
| [operator_restore_capability_regression.py](storage/operator_restore_capability_regression.py) | 핵심 | 확정 회수 영수증의 자산별 복원 권한·혼합 자산 권한 부족 시 무지급·미리보기 확정 경로·완료 복원의 멱등 재조회; native 저장·계정 실행은 메모리 포트 |
| [operator_restore_time_accelerator_regression.py](storage/operator_restore_time_accelerator_regression.py) | 핵심 | 실제 운영 복원→구형 시간 가속권의 현행 wallet 복구·무료 우선 즉시 승급 가속, 저장 거절 복원·동일 binding 재시도·권한 거절·감사/영수증/유료 수정 출처 보존; native 저장·계정 스케줄·카탈로그는 포트, 하위 PendingJobs 소비만 검증·실행 NOT_RUN |
| [operator_player_management_regression.py](storage/operator_player_management_regression.py) | 기능 | 계정 요약의 누락 재화·범위 필터·정렬 동점, 회수 전 장착·탐험 보존과 감사 기간 필터; native 저장은 포트 |
| [operator_player_read_contract_regression.py](storage/operator_player_read_contract_regression.py) | 기능 | 목록 스캔 중 확정 행을 소비하지 않고 완료 후 정렬 페이지를 중복 없이 반환, 상세 스냅샷은 발급 계정에만 재사용하고 만료는 1회 재조회; 화면 선택·응답 처리와 native 저장은 포트 |
| [operator_directory_input_regression.py](storage/operator_directory_input_regression.py) | 핵심 | 실제 JSON 해석·운영자 계정 목록·요청 큐에서 잘못된 필터를 ARGUMENT_INVALID로 반환하며 예외/저장차단/조회 시작이 없고 정상 필터·조회 흐름은 보존; native JSON·엔티티·저장 페이지는 포트 |
| [support_discord_discovery_regression.py](storage/support_discord_discovery_regression.py) | 핵심 | 저장된 문의 알림 복구가 5분 운영자 커서와 분리되어 뒤쪽 대기 건까지 도달, SENT 재발송 없음, 10초 간격·읽기 실패·힌트 공존·비활성 후 재발견; 외부 HTTP는 포트 |
| [support_inquiry_regression.py](storage/support_inquiry_regression.py) | 기능 | 문의 발신 계정 고정·첨부 선택/허용 목록·재시도 중복 방지·호출 제한·권한/감사 실패·키 100바이트 경계·빈 키/저장 ACK 유실·만료 삭제·계정별 커서·응답 형식/예외 격리·2시간/500묶음·중요 기록 우선·9KB 첨부·위조 필드 제거·요청/오류/시간초과/늦은 응답·당시 상점 금액 요약과 한도 |
| [active_run_integer_boundary_regression.py](storage/active_run_integer_boundary_regression.py) | 핵심 | 탐험 요청 정수 범위 |
| [exploration_checkpoint_archive_regression.py](storage/exploration_checkpoint_archive_regression.py) | 핵심 | 자동 체크포인트·대형 정산 분할 저장과 복구 |
| [tagged_archive_read_regression.py](storage/tagged_archive_read_regression.py) | 핵심 | 완료 기록 태그 저장·cold 조회, 같은 키 Get 대체·부분/불확실 저장·손상·기존 형식·삭제 재시도 |
| [auto_archive_detail_binding_regression.py](storage/auto_archive_detail_binding_regression.py) | 핵심 | 실제 정산 응답의 작업 ID/키 결합, 비테이블 참조와 삭제 접두사/청크 수 검증, 정상·nil 경계·원문/무관한 키 보존·출정 호환; native JSON·IO는 포트 |
| [auto_archive_retention_reference_regression.py](storage/auto_archive_retention_reference_regression.py) | 핵심 | ACK와 같은 UoW의 보존 참조·실패 복원·중복 no-op·원래 만료 전 본문 보존·현재 작업 pin·1건/호출 정리·소진/청크 실패 후 참조 유지·잘못된 manifest 삭제 거절; 실제 Load/Save/Delete 경계로 삭제 후 owner 저장 실패와 `(0,nil)`/`1000002` 부재 재시도, 빈 값·손상·조회 실패 시 참조 보존 검증; 완료된 입력과 native I/O는 명시적 시험 포트 |
| [manual_replay_identity_regression.py](storage/manual_replay_identity_regression.py) | 기능 | 실제 아카이브 저장·조회·배치 지문의 요청 runId 결합, 인계 BuildRun의 auto: ID 호환·잘못된 ID/다른 기록 거절·사용자별 원문 보존; native JSON·IO는 포트 |
| [manual_claim_archive_retry_regression.py](storage/manual_claim_archive_retry_regression.py) | 기능 | 실제 정산 요청·아카이브·기록·UoW·응답 소비 연결, 일반/auto: 인계 ID의 재시도 저장 실패 뒤 검증된 기존 본문 가용성 보존과 조회 실패/손상/다른 실행 거절; native IO·보상량·화면 기하·전송은 포트 |
| [manual_replay_retention_backlog_regression.py](storage/manual_replay_retention_backlog_regression.py) | 핵심 | 기록 조회 없는 400회 추가 정산의 삭제 예약·실제 RunHistory 코덱의 저장 바이트 한도, 이전 퇴거만 삭제·삭제 실패/예외·정산 저장 실패 후 멱등 재시도; native IO/JSON·다른 도메인 코덱은 포트 |
| [run_history_codec_capacity_regression.py](storage/run_history_codec_capacity_regression.py) | 핵심 | 실제 요약/전체 사실 20건의 ROWS_1 무손실 저장·재로드·퇴거, plain/TEXT_KEYS_1/현재 형식의 Registry 로드·재작성·투영, JSONEncode(table) 인자 계약, 손상 행의 부트스트랩 상태/저장 보존, 정산 저장 실패 복원·재시도·초과값 거절; native IO/JSON·종료된 탐험 입력·보상 적용량은 포트 |
| [content_scale_storage_regression.py](storage/content_scale_storage_regression.py) | 핵심 | 출고 원장 N과 메모리 격리 2N의 로드·목록 시간, catalog 조회 수, Inventory/Resources 모델 저장 바이트; 라이브 계정이 아니며 native DataService/JSON은 포트 |
| [run_version_field_codec_regression.py](storage/run_version_field_codec_regression.py) | 핵심 | 현재 ActiveRun codec의 시작 버전·bundle/policy 필드 encode/decode·cold JSON 보존, 저장 바이트와 기존 alias 지문 불변; 모델 run·native JSON 포트 |
| [bootstrap_load_retry_regression.py](storage/bootstrap_load_retry_regression.py) | 핵심 | 읽기 재시도·RunHistory CODEC_UPGRADE의 성공/실패/불완전 ACK, UserId 원본 무변경과 ProfileCode 단일 복사/재작성, 저장 여부별 새 로그인·요청/저장 차단·부분 프로필 혼합 거절; native IO·다른 도메인 의미 검증/변환·로그인 훅 본문은 포트 |
| [content_manifest_startup_regression.py](storage/content_manifest_startup_regression.py) | 핵심 | 실제 ContentValidatorLogic과 전체 CSV로 시작 매니페스트의 행 수·기본 키 계약 검증, 과도한 최소 행 수·행 누락·중복·EXACT 불일치 거절과 선언 수정 후 복구; native DataService는 포트 |
| [login_hook_failure_regression.py](storage/login_hook_failure_regression.py) | 핵심 | 로그인 중 실패 후 처리 중단·출석 저장 장애 뒤 목표 조회 거절·출석 outbox 용량 복구 |
| [persistence_architecture_regression.py](storage/persistence_architecture_regression.py) | 핵심 | 저장 경계와 요청 재시도 |
| [review2_request_lifecycle_regression.py](storage/review2_request_lifecycle_regression.py) | 핵심 | 연결 종료와 대기 요청 정리 |
| [security_hardening_regression.py](../security_hardening_regression.py) | 핵심 | 기존 보안 검사 |

### 재화·장비·우편·목표 보상 — `economy`

| 테스트 | 중요도 | 확인하는 내용 |
|---|---|---|
| [catalog_integer_boundary_regression.py](economy/catalog_integer_boundary_regression.py) | 핵심 | 재화·카탈로그 숫자 범위 |
| [alliance_war_claim_regression.py](economy/alliance_war_claim_regression.py) | 핵심 | 현재 주 연맹전 영수증의 건수·용량 정리 보호, 저장 실패·재로드·주 경계 재시도 |
| [alliance_donation_regression.py](economy/alliance_donation_regression.py) | 핵심 | 완료 기부 영수증 정리 후 동일 요청의 재차감·변경 금액의 충돌을 각각 검증, 개인 차감·확정·보상과 공유 저장 실패·재로드 |
| [campaign_revoke_regression.py](economy/campaign_revoke_regression.py) | 핵심 | 전체 우편 철회와 조회 실패 |
| [engraving_refine_regression.py](economy/engraving_refine_regression.py) | 핵심 | 정제 보호 비용 중복 차감 |
| [random_consumable_origin_regression.py](economy/random_consumable_origin_regression.py) | 핵심 | 무료·유료 소모품 구분, 차감 거절·롤백·중복 재시도와 지급 출처; 호스트 fixture, NOT_RUN |
| [supply_exhaustion_reset_regression.py](exploration/supply_exhaustion_reset_regression.py) | 핵심 | 보급 회복의 고갈 초기화·이벤트/휴식/동맹·실패 복원; 독립 정적 검토 완료, 실행 NOT_RUN·전체 통합 검증 아님 |
| [engraving_inheritance_regression.py](economy/engraving_inheritance_regression.py) | 핵심 | 각인 전승 비용·저장 실패 복원 및 재시도 |
| [inventory_dismantle_regression.py](economy/inventory_dismantle_regression.py) | 핵심 | 분해 보상 중복 지급 |
| [mail_working_copy_regression.py](economy/mail_working_copy_regression.py) | 핵심 | 구형 우편 데이터 처리 |
| [fact_outbox_working_copy_regression.py](economy/fact_outbox_working_copy_regression.py) | 핵심 | 구형 fact 배열의 등록·재시도·중복 처리 보존 |
| [objective_claim_cache_regression.py](economy/objective_claim_cache_regression.py) | 핵심 | 보상 거절 후 상태와 재로딩 일치 |
| [objective_claim_cycle_regression.py](economy/objective_claim_cycle_regression.py) | 핵심 | 일일·주간 목표 보상 초기화 |
| [achievement_currency_rewards_regression.py](economy/achievement_currency_rewards_regression.py) | 핵심 | 업적 54개 메소·토큰 단계/특수 보상 유지와 실제 수령·기수령/중복/저장 왕복·원자 롤백; native 저장·시계는 호스트 포트 |
| [personal_mail_ack_regression.py](economy/personal_mail_ack_regression.py) | 핵심 | 개인 우편 영수증·ACK 재시도, 온라인 계정 작업 소유권·busy/미로드 무조회, 알림 중복/유실/조회 중 도착·30초 빈 큐/기한 polling·5초 조회 합치기, 명시 갱신 실패/stale·cooldown 오류 유지와 durable 후 ACK 지연 구분, UTC 역행·정지·급증에도 경과 시간 조회 간격 및 UTC 배송·만료 판정 보존; native JSON/IO/알림/시계는 포트 |
| [market_outbox_credit_regression.py](economy/market_outbox_credit_regression.py) | 핵심 | 시장 방출 outbox의 1000005 읽기 실패 보존·선택 ACK·계정 ACK 저장 실패 복원·중복 방출과 서버 마감 판정; JSON/저장/일부 계정 지급·시계는 포트 |
| [market_query_json_regression.py](economy/market_query_json_regression.py) | 핵심 | 시장 두 번째 REFRESH의 빈 목록·미동기 수령권·잔액·가격·false·원본 보존; native JSON/저장/계정 효과는 대역, Python/mLua·Maker 실행 NOT_RUN |
| [market_pricing_regression.py](economy/market_pricing_regression.py) | 기능 | 기존 가격·상한·카탈로그 및 과거 확정 예약 금액의 재시도 보존; 전체 실행 누락을 막는 등록이며 경제 수치 변경이 아님 |
| [skill_fragment_exchange_regression.py](economy/skill_fragment_exchange_regression.py) | 핵심 | 스킬 조각 교환 비용·복구 |
| [first_escape_objective_regression.py](economy/first_escape_objective_regression.py) | 핵심 | 첫 탐험 고정 스킬석·메소·토큰 보상, 기존 미수령/기수령 호환, 실제 RPC·원자 지급/재시도·일괄 수령; native 저장·UI·로드 스케줄링은 호스트 포트 |

### 시설·대원·스카우트 — `lifecycle`

| 테스트 | 중요도 | 확인하는 내용 |
|---|---|---|
| [expedition_profile_ticket_regression.py](lifecycle/expedition_profile_ticket_regression.py) | 핵심 | 프로필 변경권 차감·복구 |
| [utc_settlement_credit_regression.py](lifecycle/utc_settlement_credit_regression.py) | 핵심 | 에너지/시설 UTC 역행·장기 미접속·정확한 기한·중복·UoW 실패 재시도와 현재 CSV 주기/상한; clock/IO는 포트 |
| [character_meta_wallet_receipt_regression.py](lifecycle/character_meta_wallet_receipt_regression.py) | 핵심 | 캐릭터 메타 이력 정리 뒤 남은 지갑 영수증으로 이름·외형 재적용 차단, 정상 차감·원자 저장 실패 복원·재시도 |
| [facility_upgrade_retry_regression.py](lifecycle/facility_upgrade_retry_regression.py) | 핵심 | 시설 업그레이드 재시도 비용 |
| [injury_facility_completion_regression.py](lifecycle/injury_facility_completion_regression.py) | 핵심 | 치료·시설 완료와 대원 점유 |
| [lifecycle_cancel_refund_regression.py](lifecycle/lifecycle_cancel_refund_regression.py) | 핵심 | 작업 취소 환불 |
| [lifecycle_start_cost_binding_regression.py](lifecycle/lifecycle_start_cost_binding_regression.py) | 핵심 | 작업별 시작 비용 연결 |
| [promotion_accelerator_deadline_regression.py](lifecycle/promotion_accelerator_deadline_regression.py) | 핵심 | 테스트 전용 UoW로 호환용 하위 로직의 승급 마감·비용·실패 복원을 검증. 별도 검사로 현행 Application의 FEATURE_DISABLED·무차감·무저장을 확인하며 기능은 사용·판매하지 않음 |
| [retirement_auto_occupancy_regression.py](lifecycle/retirement_auto_occupancy_regression.py) | 핵심 | 자동 탐험 중 은퇴 제한 |
| [promotion_auto_occupancy_regression.py](lifecycle/promotion_auto_occupancy_regression.py) | 핵심 | 자동 탐험 대원의 승급 점유·중복 시작·저장 실패 복원 |
| [promotion_overflow_claim_regression.py](lifecycle/promotion_overflow_claim_regression.py) | 핵심 | 승급 초과 XP 이월·레벨업 선택·숙련도 보존·수령 실패 복원 |
| [promotion_personality_retry_regression.py](lifecycle/promotion_personality_retry_regression.py) | 핵심 | 완료 성격 선택 재전송의 후속 승급 후보 보존·선택 실패 복원 |
| [promotion_close_recovery_regression.py](lifecycle/promotion_close_recovery_regression.py) | 핵심 | 강제종료 뒤 로그인에서 미결정 후보를 이전 성격으로 확정, 기존 선택·외형 보존, 원자 저장 실패·ACK 유실·codec 거절 복구 |
| [auto_meta_receipt_lifetime_regression.py](lifecycle/auto_meta_receipt_lifetime_regression.py) | 핵심 | 자동 탐험 ACK 후 메타 표식 수명·실제 codec 저장 한도·실패 복원 |
| [retirement_claim_retry_regression.py](lifecycle/retirement_claim_retry_regression.py) | 핵심 | 은퇴 보상 재수령 |
| [scout_instant_deadline_regression.py](lifecycle/scout_instant_deadline_regression.py) | 핵심 | 스카우트 완료 시점의 티켓 소모 |
| [scout_instant_job_binding_regression.py](lifecycle/scout_instant_job_binding_regression.py) | 핵심 | 즉시완료 요청의 작업별 연결 |
| [scout_regional_policy_regression.py](lifecycle/scout_regional_policy_regression.py) | 핵심 | 스카우트 유료 무작위 정책, 무료·유료 티켓 출처·환불·재시도와 콜백 수명; 정책 단위 호스트 fixture, 성공 저장 통합 증거 아님, 실행 NOT_RUN |
| [character_loyalty_regression.py](lifecycle/character_loyalty_regression.py) | 기능 | 충성도 이전·정리와 탐험 입력 |
| [growth_settlement_review_regression.py](lifecycle/growth_settlement_review_regression.py) | 핵심 | 성장·분대 규칙 |
| [mastery_refund_regression.py](lifecycle/mastery_refund_regression.py) | 핵심 | 숙련도 교체 환급 계산·동일 스킬 보존·성공 응답과 확인 안내; GetEquipped 호스트 대역, Python/mLua·Maker 실행 NOT_RUN |
| [roster_expansion_scout_claim_regression.py](lifecycle/roster_expansion_scout_claim_regression.py) | 기능 | 인원 슬롯 구매→막힌 스카우트 수령, 수량·잔액·상한, 구매/수령 저장 실패 복원과 영수증 재시도; 경제 독립 검토 중, native 결제·영속 저장·재접속·Maker 제외, 실행 NOT_RUN |

### 리그·정산·재생 — `league`

| 테스트 | 중요도 | 확인하는 내용 |
|---|---|---|
| [league_entry_recovery_regression.py](league/league_entry_recovery_regression.py) | 핵심 | 리그 입장 전 정산 복구 |
| [league_transaction_review.py](league/league_transaction_review.py) | 핵심 | 리그 거래·정산 이력 |
| [manual_claim_recovery_regression.py](league/manual_claim_recovery_regression.py) | 핵심 | 수동 탐험 수령·리그 복구 |
| [review2_league_match_integrity.py](league/review2_league_match_integrity.py) | 핵심 | 경기와 정산 대상 일치 |
| [champions_replay_review_regression.py](league/champions_replay_review_regression.py) | 기능 | 지도 정보·공유 보스 영수증 점수·소유자 리플레이 공개 경계 |
| [league_season_reward_outbox_rollover_regression.py](league/league_season_reward_outbox_rollover_regression.py) | 핵심 | 실제 ACK→시즌 rollover·outbox 지급, wallet/stack 부분 실패 영수증·reload 재시도, 3도메인 저장 거절 복원·중복 ACK·이력 축약 뒤 구시즌 보상; 완료/실패 입력·저장/native·투영 포트, fixture 무수정·실행 NOT_RUN |

### 탐험·NPC·미니게임·전투 — `exploration`

| 테스트 | 중요도 | 확인하는 내용 |
|---|---|---|
| [abandon_run_experience_regression.py](exploration/abandon_run_experience_regression.py) | 핵심 | 탐험 포기 시 경험치 제외 |
| [monster_skill_duration_regression.py](exploration/monster_skill_duration_regression.py) | 핵심 | 실제 전투 런타임 CSV의 50ms 시뮬레이션 틱에 맞춘 초 단위 스킬·상태 지속시간과 재제어 간격, 100ms 스킬 투영 기본값과의 구분 |
| [auto_manual_reward_parity_regression.py](exploration/auto_manual_reward_parity_regression.py) | 핵심 | 같은 탐험 run의 수동·자동 정산 보상 동일성·마나석 환전 |
| [mana_settlement_pipeline_regression.py](exploration/mana_settlement_pipeline_regression.py) | 핵심 | 실제 전투·채광 획득→마나 정수 보존·환산→자원 영수증 지급·이력, 원자 저장 거절 복원·reload 재시도·중복 stage; GRANT_RESOURCES 집중, 저장/native 포트·Python/mLua·Maker NOT_RUN |
| [combat_healing_liveness_regression.py](exploration/combat_healing_liveness_regression.py) | 핵심 | 라이벌의 같은 틱 치명타 뒤 단일·광역 회복에 의한 부활 차단, 정상 회복·초과 회복 보호막 보존 |
| [combat_evolution_deadline_regression.py](exploration/combat_evolution_deadline_regression.py) | 핵심 | 실제 CSV·시전·피해와 정수 틱 기준 실행을 대조해 진화 예약·만료 시각, 재시전·사망 취소·빈 틱 건너뛰기와 구버전 결과 보존 검증 |
| [unique_projectile_impact_regression.py](exploration/unique_projectile_impact_regression.py) | 핵심 | CSV 기반 기본 공격 발사→투사체 실제 충돌의 그림자 표식·빙결·방벽 효과; 제한된 호스트 전투 fixture, 전체 전투·저장 통합 증거 아님, 실행 NOT_RUN |
| [projectile_reflection_first_strike_regression.py](exploration/projectile_reflection_first_strike_regression.py) | 핵심 | CSV ARM·BOLD 기반 실제 반사→파생 피해·직접 타격의 첫 공격 보존/기소비 유지, 원 투사체 첫 공격 소비·비BOLD 보존; native·카탈로그는 포트, 전체 발사/비행·스냅샷·전투 루프 제외·실행 NOT_RUN |
| [hidden_boss_collision_regression.py](exploration/hidden_boss_collision_regression.py) | 핵심 | 히든 보스의 NPC 충돌 전투 연결, 입력된 전투 결과의 대원·보스 HP 반영, 기존 조우 보존·처치 후 중단·양방향 오류 전달; 전투 완료는 포트 |
| [dimensional_boss_step_regression.py](exploration/dimensional_boss_step_regression.py) | 핵심 | 차원 보스 예약 이동→전투→상위 진행의 오류 전달, 정상 승패·자동 플레이어·수동 재생 대기·기존 조우 보존; 전투 완료는 포트, 최초 출현은 범위 밖 |
| [dimensional_spawn_failure_regression.py](exploration/dimensional_spawn_failure_regression.py) | 핵심 | 최초 소환 충돌→틱/게이지/행동 선택 및 명령 후 환경 갱신의 오류 전달, 실패 복사본 미게시·자동 step 중단·정상 소환/승패/재생 대기·현재 풀이 없는 동결 던전 참조; 전투 완료·날씨/시계는 포트 |
| [node_claim_rehydration_regression.py](exploration/node_claim_rehydration_regression.py) | 핵심 | 실제 직렬화·재수화 후 준비 표식의 버전 검증, 단계 전환의 고정 토큰·침식 후 전투 점유 보존, 구버전 무효 점유 정리·미지원 버전 거절·실패 사본 미게시 |
| [manual_command_response_regression.py](exploration/manual_command_response_regression.py) | 핵심 | 탐험 명령 응답·확정 전투 저장·재접속/중복 ACK |
| [cargo_plunder_parity_regression.py](exploration/cargo_plunder_parity_regression.py) | 핵심 | 실제 획득 가방에 대한 공통 약탈 계획·이전·수량 보존, 재료·AI/NPC 획득, 실패 복원과 과거 약탈 아이템 재생성 방지, 복구 전후 job/run 식별자·재접속 재시도 불변성 |
| [combat_feedback_regression.py](exploration/combat_feedback_regression.py) | 기능 | 기존 체력 지연 표시·입력 대기·제한된 화면 흔들림 검사 |
| [combat_healing_presentation_regression.py](exploration/combat_healing_presentation_regression.py) | 기능 | 기존 회복 표시의 중첩·수명·피해 표시 정책 보존 검사 |
| [combat_outcome_presentation_regression.py](exploration/combat_outcome_presentation_regression.py) | 기능 | 기존 전투 종료·확정 부상 투영·결과 전달 검사 |
| [auto_decision_cache_regression.py](exploration/auto_decision_cache_regression.py) | 기능 | 이동·판단 캐시 수명 |
| [dimensional_invasion_review_regression.py](exploration/dimensional_invasion_review_regression.py) | 핵심 | 차원 침략 보상·교환 규칙 |
| [exploration_journal_regression.py](exploration/exploration_journal_regression.py) | 기능 | 모든 실제 이동의 출발·도착 흔적, 현재 노드 제거·원본/관측 동기화, 빈 목록 해제, 단일 이미지·복수 설명·스크롤·정보 비공개, 툴팁 빌더 범위·멱등성 |
| [tactical_action_ambush_regression.py](exploration/tactical_action_ambush_regression.py) | 핵심 | 전술행동의 고정 회복·노드 한정 비중첩 강화·이동 시 해제와 변이 휴식 회복 범위 |
| [mutation_gameplay_regression.py](exploration/mutation_gameplay_regression.py) | 핵심 | 선택 등급의 수동·자동 전투 능력치, 함정 피해, 드롭 확률과 수량, 초기 보급·라이벌 강화·정산 재시도 |
| [mutation_entry_contract_regression.py](exploration/mutation_entry_contract_regression.py) | 핵심 | 실제 설정 정책·KST 04시 경계·수동/자동 입장 거절·중복 요청·설정 고정·원자 저장 실패 복구·마이그레이션 |
| [mutation_difficulty_editor_regression.py](ui/mutation_difficulty_editor_regression.py) | 핵심 | 저장 ACK 소유권·실패/지연 응답·권위 설정 교체·팝업 이벤트 해제·ESC·클릭 관통 방지 |
| [exploration_minigame_hazard_regression.py](exploration/exploration_minigame_hazard_regression.py) | 기능 | 미니게임 위험 판정·입력 |
| [exploration_minigame_timing_regression.py](exploration/exploration_minigame_timing_regression.py) | 기능 | 자물쇠·채광 반복 타이밍 |
| [gameplay_architecture_regression.py](exploration/gameplay_architecture_regression.py) | 핵심 | 공통 게임 동작 |
| [gameplay_domain_review_combat_range_regression.py](exploration/gameplay_domain_review_combat_range_regression.py) | 기능 | 장착 무기의 전투 사거리 |
| [gameplay_domain_review_exploration_projection_regression.py](exploration/gameplay_domain_review_exploration_projection_regression.py) | 기능 | 탐험 보스 체력 전달 |
| [event_combat_consumer_regression.py](exploration/event_combat_consumer_regression.py) | 핵심 | 이벤트 실패 상태의 전투 입장 투영·마나 봉인·발신 회복 약화·일반 상태 및 방패 보존; 확률·전체 전투·저장은 제외, Python/mLua·Maker 실행 NOT_RUN |
| [v2_mastery_snapshot_job_regression.py](exploration/v2_mastery_snapshot_job_regression.py) | 핵심 | CSV 숙련도 스냅샷·잠긴 슬롯·V2 예약 값과 원래 메타데이터·중복 소비 보존; 피해 전달은 관측 대역, 전체 전투·저장 제외, Python/mLua·Maker 실행 NOT_RUN |
| [earthquake_shared_clock_expiry_regression.py](exploration/earthquake_shared_clock_expiry_regression.py) | 핵심 | 실제 이벤트 op→공유 시계→지진 만료→이동 조회의 정확·초과 기한, 실패 복원·재시도·timeout 우선순위; 전투 독립 검토 중, Python/mLua·Maker 실행 NOT_RUN |
| [minigame_projection_regression.py](exploration/minigame_projection_regression.py) | 기능 | 미니게임 요청 정보 전달 |
| [npc_command_normalization_regression.py](exploration/npc_command_normalization_regression.py) | 기능 | NPC 명령 의미 유지 |

### 화면 상태·로딩 — `ui`

| 테스트 | 중요도 | 확인하는 내용 |
|---|---|---|
| [operator_tools_navigation_regression.py](ui/operator_tools_navigation_regression.py) | 기능 | 운영 도구의 전체 계정 내보내기 명령 초안, 기존 도구별 동작·이벤트/우편 탐색 보존; native UI/전송은 호스트 포트 |
| [operator_form_payload_regression.py](ui/operator_form_payload_regression.py) | 핵심 | 실제 운영 폼·RPC·명령 카탈로그를 연결해 공백·따옴표 원문, 필수 인자 위치, 사건 수정 값과 권한·감사·기존 콘솔·저장 실패 재시도 보존; native UI/전송/저장은 포트 |
| [shop_request_ownership_regression.py](ui/shop_request_ownership_regression.py) | 핵심 | 실제 상점 요청·응답의 ID 소유권·이전 방문 지연 응답 차단·네이티브 결제 알림과 일반 구매 대기 상태 분리·무기 수령 응답 호환; UI/전송은 포트 |

`StarterWeaponOwnershipRegression`은 상점 전역 객체 없이 선택창의 detached DTO·실제 버튼 콜백·2단계 확인·중복 차단·12초 재조회 의도·화면 이탈 구독 해제를 검증한다. 네트워크는 명시적 포트이며 실제 지급을 실행하지 않는다. `tooling/dataset_param_allowlist.test.cjs`의 정확한 이름 선택은 UserDataSet 예외의 읽기 표면을 확인하고 쓰기·다른 멤버·stale 항목·미등록 객체를 거절한다.
| [operator_workspace_regression.py](ui/operator_workspace_regression.py) | 핵심 | 운영 표의 실제 세 행과 선택·이전/다음 버튼으로 전체 서버 배치·상세·감사·재화·이벤트를 조회, 현재 대상/작성에만 회수·보상·복원 승인 적용, 이탈·늦은 응답·검토 실패·동일 요청 재시도 보호; native UI/저장/전송은 명시적 포트 |
| [loading_resolution_regression.py](ui/loading_resolution_regression.py) | 기능 | 로딩 해상도·공통 배치 소유권·위젯 스타일 계약·출정 배경의 캡처/복원 및 참조 fallback |
| [localized_dynamic_copy_regression.py](ui/localized_dynamic_copy_regression.py) | 핵심 | 실제 UI 호출부와 6개 언어 CSV를 실행해 이름·수량 중복, 성장 선택 괄호, 스킬 이름·초 단위 쿨타임 표기 검증 |
| [dispatch_preview_hover_regression.py](ui/dispatch_preview_hover_regression.py) | 기능 | 실제 Lv10 preview·출정 DTO·툴팁 소비, 보호 정제 비용·카드 경계·등급 문구·hover hide 취소; catalog·장비→전투·native UI 포트, 기존 fixture 무수정·실행 NOT_RUN |
| [live_auto_replay_ui_regression.py](ui/live_auto_replay_ui_regression.py) | 핵심 | 전투 ACK·수동 전환 요청 보존과 실패 복구 |
| [live_auto_bag_ui_regression.py](ui/live_auto_bag_ui_regression.py) | 핵심 | 자동 가방 Response→HandleResult→Render의 실제 행 갱신, 전투 ACK 후 갱신·요청 소유권 |
| [dungeon_ui_skin_regression.py](ui/dungeon_ui_skin_regression.py) | 기능 | 던전 UI 스킨 바인딩의 back/front 순서 고정, 재부모 HUD 대체 경로, 레일·가방 재적용, 미등록 테마 숲 대체, 노드 토큰 크기·캐시 |
| [ui_architecture_regression.py](ui/ui_architecture_regression.py) | 기능 | 화면 수명·상태 초기화 |
| [growth_facility_presentation_regression.py](ui/growth_facility_presentation_regression.py) | 기능 | 계정 데이터를 바꾸지 않는 기존 성장·시설 표시 검사; 성장 시뮬레이터가 아님 |
| [reward_settlement_presentation_regression.py](ui/reward_settlement_presentation_regression.py) | 기능 | 기존 정산 보상 표시의 비동기 콜백·수명·결과 전달 검사 |
| [ui_entry_loading_regression.py](ui/ui_entry_loading_regression.py) | 기능 | 화면 진입·자원 로딩 |
| [ui_nine_slice_policy_regression.cjs](ui/ui_nine_slice_policy_regression.cjs) | 기능 | 9분할 정책의 표시 크기·텍스트·자식 보정·제외 대상·Scale 복구와 실제 창고 빌더의 반복 실행 멱등성; 메모리에서만 실행하며 .ui 파일을 쓰지 않음 |
| [slice_safe_button_regression.cjs](ui/slice_safe_button_regression.cjs) | 기능 | 짧은 사각 블루 버튼의 64×72 안전 축소본 등록·`UI.BLUE_BUTTON_SAFE.*` 행·전환 범위와 전체 `.ui` 전환 완료; 메모리에서만 실행하며 .ui 파일을 쓰지 않음 |
| [promotion_personality_popup_regression.py](ui/promotion_personality_popup_regression.py) | 핵심 | 승급 직후 성격 비교·닫기/ESC/화면 이탈의 기존 유지 확정·숨김 상태 재시도·명시적 선택 요청 보존 |
| [ui_request_ownership_regression.py](ui/ui_request_ownership_regression.py) | 기능 | 화면 변경 전후 응답 소유권 |
| [strategy_plan_payload_regression.py](ui/strategy_plan_payload_regression.py) | 기능 | 실제 전략 encoder의 자동/챔피언 소유자 경계·관계/변이 보존·미선언 필드 접근 거부; native JSON은 포트이며 Maker 직렬화를 대체하지 않음 |
| [ui_review_regression.py](../ui_review_regression.py) | 기능 | 기존 화면 회귀 검사 |

### 구조·검사 도구 — `tooling`

| 테스트 | 중요도 | 확인하는 내용 |
|---|---|---|
| [storage_credit_report.test.cjs](tooling/storage_credit_report.test.cjs) | 도구 | 실제 진단 출력/스냅샷 필드 계약과 누적·인스턴스/세대 중복 제거, 독립 그룹 예산 시나리오, 실패/미완료·누락 관측 표시·안전한 수치/파일 입력; 합성 로그는 파서 단위 시험이며 운영 계측이 아님 |
| [architecture_extract.test.cjs](tooling/architecture_extract.test.cjs) | 도구 | 구조 추출 도구 |
| [dependency_cycle_ratchet.test.cjs](tooling/dependency_cycle_ratchet.test.cjs) | 도구 | 순환 해소 계획 P0 래칫: `fixtures/dependency_cycle_baseline.json`의 강한 SCC·상호 참조 쌍과 `fixtures/data_storage_call_sites.json`의 DataStorage 호출 지점이 현재값과 같고 P0 상한 이하인지 검사. 개선되면 같은 변경에서 `probes/dependency_cycle_snapshot.cjs --write`로 조인다 |
| [appearance_touch_layout.test.cjs](tooling/appearance_touch_layout.test.cjs) | 도구 | 외모 편집19개 버튼·2열 분류·간격·화면 범위·후보 카드/아바타/UUID 보존 |
| [operator_footer_touch.test.cjs](tooling/operator_footer_touch.test.cjs) | 도구 | 운영 하단12개 버튼·부모/본문/가로 간격·작업/UUID 보존·멱등성 |
| [retired_personality_controls.test.cjs](tooling/retired_personality_controls.test.cjs) | 도구 | 상세 구형 성격 버튼 제거·현 승급 선택/툴팁/나머지 UUID 보존 |
| [ui_structure_review.test.cjs](tooling/ui_structure_review.test.cjs) | 도구 | 개수 초과는 참고, UUID/부모/그룹/가상 목록/퇴역 표면 결함은 실패; 정적·런타임 보장 구분 |
| [retired_dispatch_squad_step.test.cjs](tooling/retired_dispatch_squad_step.test.cjs), [dispatch_entry_boundary_regression.py](ui/dispatch_entry_boundary_regression.py) | UI/도구 | 구 소대 표면 제거·UUID/바인딩·진행 탐험 복귀·과거 단계 별칭·선택 보존 |
| [maintenance_radar_geometry.test.cjs](tooling/maintenance_radar_geometry.test.cjs) | 도구 | 레이더 중복 스프라이트256개 제거·도형/축/UUID 보존·멱등성 |
| [operator_filter_touch.test.cjs](tooling/operator_filter_touch.test.cjs), [dispatch_choice_touch.test.cjs](tooling/dispatch_choice_touch.test.cjs) | 도구 | 운영 필터/출정 버튼 크기·간격·목록·배율·UUID 보존 |
| [patch_authored_layout.test.cjs](tooling/patch_authored_layout.test.cjs) | 도구 | 작성 배율/회전/플랫폼 보존·독립 비교본·멱등성 |
| [energy_quantity_touch.test.cjs](tooling/energy_quantity_touch.test.cjs) | 도구 | 에너지 수량 +/-88·숫자/설명 간격·구매/UUID 보존 |
| [growth_radar_activation.test.cjs](tooling/growth_radar_activation.test.cjs) | 도구 | 성장 레이더 엔티티와 renderer 활성 상태 분리·도형/UUID 보존 |
| [gallery_filter_touch.test.cjs](tooling/gallery_filter_touch.test.cjs) | 도구 | 갤러리 필터/정렬13개 터치·간격·스킨 배율·로스터/UUID 보존 |
| [personality_display_boundary_regression.py](ui/personality_display_boundary_regression.py) | UI | snapshot-only 성격 이름/효과·툴팁 화면 소유권·토글/빈 대원/정리 |
| [bgm_growth_route_regression.py](ui/bgm_growth_route_regression.py) | UI | 성장 요약 RESULT 음악 경로·설정 준비 대기·overlay 유지·미등록 경고 |
| [codec_algorithm_numbers.test.cjs](tooling/codec_algorithm_numbers.test.cjs) | 도구 | Base64/Adler 고정 수식·변조 거절·용량/CPU 제한 후보 보존 |
| [retained_number_patterns.test.cjs](tooling/retained_number_patterns.test.cjs) | 도구 | 튜닝 후보 H2 분류(표현·플랫폼 계약·형식·공학 한계): UI의 가격/보상/확률 줄 유지·도메인 Color만 이동·파일명 아닌 역할 기준·운영 상한 유지·H1 원장 대조 |
| [modal_close_scale.test.cjs](tooling/modal_close_scale.test.cjs), [facility_help_position.test.cjs](tooling/facility_help_position.test.cjs), [ui_button_roles.test.cjs](tooling/ui_button_roles.test.cjs) | 도구 | 닫기·도움말의 크기/위치·실제 버튼 역할·음성 분류 입력 |
| [operator_long_text.test.cjs](tooling/operator_long_text.test.cjs), [labeled_action_buttons.test.cjs](tooling/labeled_action_buttons.test.cjs), [operator_navigation_touch.test.cjs](tooling/operator_navigation_touch.test.cjs) | 도구 | 긴 문구·불투명 액션·터치 높이/간격·UUID 보존·멱등성 |
| [retired_maintenance_cards.test.cjs](tooling/retired_maintenance_cards.test.cjs), [facility_action_touch.test.cjs](tooling/facility_action_touch.test.cjs) | 도구 | 정비의 미사용 정적 카드만 제거·가상 목록 보존·시설 동작 크기/간격 |
| [audit_workspace.test.cjs](tooling/audit_workspace.test.cjs) | 도구 | 워크스페이스 검사 도구 |
| [equipment_motion_hierarchy.test.cjs](tooling/equipment_motion_hierarchy.test.cjs) | 도구 | 장비 모션 계층 검사 |
| [loading_artwork_integrity.test.cjs](tooling/loading_artwork_integrity.test.cjs) | 도구 | 로딩 이미지 연결 무결성 |
| [loading_catalog_generation.test.cjs](tooling/loading_catalog_generation.test.cjs) | 도구 | 로딩 목록 생성 |
| [operations_admin_builder.test.cjs](tooling/operations_admin_builder.test.cjs) | 도구 | 운영 화면 동적 라벨의 빈 텍스트·잔존 번역 바인딩 제거, 라벨 한정 수정의 전체 엔티티 구조 보존 및 전체 빌더의 ID·멱등성; 격리 워크스페이스에서 실행 |
| [audit_phase10_data.cjs](../audit_phase10_data.cjs) | 도구 | 실제 번역 카탈로그의 엄격 검증·전체 키 등록과 시각 데이터의 정본 생성 결과 바이트 일치; 호스트 전체 검사에도 포함 |
| [locale_catalog_regression.cjs](../locale_catalog_regression.cjs) | 도구 | 번역 데이터셋 식별자·언어 열·중복·정렬·빈 번역 거절 및 분할 라우팅 |
| [optimization_regression.py](../optimization_regression.py) | 도구 | 기존 최적화 회귀 검사 |
| [credit_capacity_scenario_regression.py](tooling/credit_capacity_scenario_regression.py) | 도구 | 월드 단일·독립 그룹 예산, 지속 수요/버퍼 고갈/정리 적체·별도 안전 여유·고정 부하/초기 burst·미측정 그룹, 다른 입력/불일치 결과/중복 비교의 거절, 전체 실행 원문과 추가/삭제 입력 검증; 순수 모델/증거 처리 시험 |
| [credit_inline_selection_regression.py](tooling/credit_inline_selection_regression.py) | 도구 | 실제 EPHEMERAL 출발/조회 경로의 비식별 관측. 응답·13개 도메인·저장 I/O 동등성, 원본 예외 전파·4096건 상한·관측 실패 격리와 제거된 writer 옵션 거절을 검사한다. 정산·재접속·장기 반복·inline 비용 비교와 native 과금은 증명하지 않는다 |
| [operator_connection_io_observation_regression.py](storage/operator_connection_io_observation_regression.py) | 핵심 | 실제 비공개 연결 설정 저장/관측 로직의 UTF-8 크기 계측·비밀값 비노출·저장→캐시 무효화→읽기 확인 순서, CAS/실패 거절과 관측 실패 격리. native 과금 근거 아님 |
| [shared_snapshot_query_observation_regression.py](storage/shared_snapshot_query_observation_regression.py) | 핵심 | 실제 공용 스냅샷 조회의 페이지/바이트 관측·비공개 값 비노출·원본 반환/호출 수 보존, 읽기/페이지 실패 전파와 비영속 분기의 무 I/O |
| [ui_generator_preservation_contract.test.cjs](tooling/ui_generator_preservation_contract.test.cjs) | 도구 | 실제 UI 생성기의 기존 UUID·반복 안정성·계층 검증·스킨/툴팁·터치 소유권 보존. 메모리 트리에서 검사하며 디스크/바인딩 저장은 차단 |
| [credit_mature_account_regression.py](tooling/credit_mature_account_regression.py) | 도구 | 실제 같은 계정/VM의 EPHEMERAL 출발·조회와 13개 도메인·로그인 영수증 보존, 독립 성장·치료·약탈·history 한계를 검증한다. 제거된 external/inline writer 비교와 장기 반복 측정은 작업 전 명시 거절됨을 검사하며, 현재 정산·재접속·21회 연결 동등성을 주장하지 않는다 |
| [engraving_source_budget_contract.test.cjs](tooling/engraving_source_budget_contract.test.cjs) | 핵심 | 기존 각인 드롭 원천별 확률·수량·등급·ID 계약과 비정상 원천 거절. 실제 생성기를 임시 폴더에 실행해 운영 CSV 불변과 전체 드롭 행 동등성을 검사 |
| [tagged_storage_port_regression.py](tooling/tagged_storage_port_regression.py) | 도구 | 새 cold 핸들·메타데이터 export/restore의 태그 보존, 다른 원문에 태그 생성 금지, List 비용의 단계·사이클 집계 |
| [credit_connected_account_regression.py](tooling/credit_connected_account_regression.py) | 도구 | 실제 readiness·현재 CSV·13도메인 초기화/이관/hydrate·4로그인 hook·퇴장/cold, 명시적 mail 활성 native 입력, 1000005/부분 계정/불확실 초기 커밋 보호 |
| [credit_connected_settlement_regression.py](tooling/credit_connected_settlement_regression.py) | 도구 | 같은 실제 finished/CLAIMABLE job의 지갑·인벤토리·성장·전체 이력·사실 투영·ACK, durable13 불변과 동일 요청 실패/cold retry의 전체 논리 동등성; 정상 실행과 진단 rewind 분리 |
| [credit_checkpoint_inventory_regression.py](tooling/credit_checkpoint_inventory_regression.py) | 도구 | 오프라인 참조 그래프·준비/불확실/읽기 pin·보조 manifest 보존, 누락/부분/잘못된 export와 입력 상한. 명시적 구형 입력을 현재 보존 codec/storage reader로 검증하며 v2/v3/v4·숨은 참조·fingerprint·깊이/청크 거절을 유지한다. 제거된 writer 복원·삭제 실행·권한 부여 없음 |
| [architecture_contract_regression.cjs](../architecture_contract_regression.cjs) | 도구 | 기존 구조 계약 검사 |

### Maker 실전 검증 — `maker`

연결된 계정 비용 보고서는 `python -B tools/msw/probes/credit_full_flow_probe.py --actual-lifecycle --output Docs/Operations/ReviewEvidence/<새 파일>.json`으로 생성한다. 기본 모드의 과거 조각 보고서와 별도이며 기존 증거를 덮어쓰지 않는다. 이 비교는 실제 제품 메서드·현재 CSV를 사용하지만 엔진 JSON/clock/entity/DataStorage는 명시적 호스트 포트다. 자동 탐험 계정 경계가 연결됐다는 결과가 실제 MSW 과금·공유 월드의 모든 작업·운영 부하 합격을 뜻하지 않는다. 소스 변경 중 실행하면 producer hash 검사가 거절하므로 수정 종료 후 실행한다.

| 테스트 | 중요도 | 확인하는 내용 |
|---|---|---|
| [dimensional_invasion_content_runtime.lua](maker/dimensional_invasion_content_runtime.lua) | Maker | 차원 침략 콘텐츠 |
| [dimensional_invasion_core_runtime.lua](maker/dimensional_invasion_core_runtime.lua) | Maker | 차원 침략 핵심 동작 |
| [dimensional_invasion_review_runtime.lua](maker/dimensional_invasion_review_runtime.lua) | Maker | 차원 침략 검토 시나리오 |
| [npc_command_normalization_runtime.lua](maker/npc_command_normalization_runtime.lua) | Maker | NPC 명령 실전 검증 |
| [ui_navigate_regression_runtime.lua](maker/ui_navigate_regression_runtime.lua) | Maker | 순환 해소 계획 Navigate 회귀: `Navigate`만으로 36개 액션을 차례로 열고 전환 완료 뒤 layer/screen을 `DE-NAVREG STEP`으로 기록. 로그 전달 순서가 보장되지 않으므로 정렬 다중집합으로 기준과 비교하고 Error·`DE-UI ROUTE_UNKNOWN`·`OWNER_INVARIANT_FAIL`을 함께 센다 |
| [unstaged_change_review_runtime_20260913.lua](maker/unstaged_change_review_runtime_20260913.lua) | Maker | 2026-09-13 수정 검증 스니펫 |

## 추가·통합 규칙

2026-09-25 증분 감사: 미등록 `exploration/mutation_catalog_boundary_regression.py`와 병행 보스 작업의 `shared_boss_catalog_lifecycle_regression.py`, `shared_boss_clock_integration_regression.py`, `shared_boss_live_replay_regression.py`, `shared_boss_party_condition_regression.py`, `shared_boss_reward_integration_regression.py`, `shared_boss_runtime_persistence_regression.py`를 exploration/core에 등록했다. 보스 검사 본문과 결과는 병행 작업 소유이며 등록만으로 통과 처리하지 않는다. 태그 아카이브·포트의 기존 등록은 보존한다.

증분 기부 회귀 보완: `alliance_donation_regression.py`는 실제 `OperatorRestrictionLogic.Check`를 로드하고, Resources와 opsjournal을 함께 쓰는 현행 `TransactSetByInfoAndWait` KeyInfo/태그/ACK 계약을 대체 저장소에 반영한다. 저장 전후 오류·응답 유실·영수증 퇴거·중복 기부/금액 충돌 판정은 유지한다. 게임 기부·저장 로직은 변경하지 않았다.

증분 소진 회귀 보완: `storage_credit_exhaustion_regression.py`의 개인 우편 ACK 소진 사례는 실제 `PlayerGeneralMailComponent`의 작업 사본과 `GeneralMailLogic`의 수신/영수증 정리를 실행한다. 커밋 I/O는 기존 호스트 포트이며 ACK 소진 뒤 확정된 본문과 영수증까지 보존하는지 검사한다. 소진 시 재시도·대기·롤백·알림 수 판정은 유지한다.

2026-09-22 주간 리뷰: 미등록된 기존 검사 12개를 실행 목록에 연결했다. 루트의 `level_up_monster_skill_regression.py`·`unique_selection_inheritance_regression.py`는 `lifecycle/`, `monster_skill_regression.py`는 `exploration/`, `monster_animation_regression.cjs`는 `tooling/`으로 옮기고 경로 깊이만 보정했다. 나머지는 기존 위치를 유지한다. `storage/operator_compensation_contract_regression.py`는 직접 실행 시 실제 9개 unittest가 실행되도록 진입점을 추가했다. 목록의 기능 폴더 일치·미등록 거절 검사는 완화하지 않는다.

| 추가 등록 검사 | 기능·목적 |
|---|---|
| [inherited_unique_combat_regression.py](exploration/inherited_unique_combat_regression.py), [monster_skill_regression.py](exploration/monster_skill_regression.py) | 전승 단계·공용 마나, 몬스터 스킬·드롭·습득 |
| [level_up_monster_skill_regression.py](lifecycle/level_up_monster_skill_regression.py), [unique_selection_inheritance_regression.py](lifecycle/unique_selection_inheritance_regression.py) | 레벨업 스킬 후보, 고유 선택·승급·은퇴 전승 |
| [operator_compensation_contract_regression.py](storage/operator_compensation_contract_regression.py), [run_history_size_regression.py](storage/run_history_size_regression.py) | 개인 보상 배송 계약, 탐험 기록 저장 크기 |
| [combat_effect_lifetime_regression.py](ui/combat_effect_lifetime_regression.py), [passive_presentation_regression.py](ui/passive_presentation_regression.py), [skill_presentation_coverage_regression.py](ui/skill_presentation_coverage_regression.py), [skill_retirement_regression.py](ui/skill_retirement_regression.py), [unique_skill_edit_parent_regression.py](ui/unique_skill_edit_parent_regression.py) | 이펙트 수명·패시브·스킬 표시·폐기 스킬 이관·대원 상세 변경 |
| [content_identity_compatibility_regression.py](storage/content_identity_compatibility_regression.py), [content_identity_id02_id04_regression.py](storage/content_identity_id02_id04_regression.py), [content_generation_extensibility.test.cjs](tooling/content_generation_extensibility.test.cjs), [content_extensibility_acceptance_regression.py](exploration/content_extensibility_acceptance_regression.py), [dungeon_catalog_extension_regression.py](exploration/dungeon_catalog_extension_regression.py), [unique_behavior_extension_regression.py](exploration/unique_behavior_extension_regression.py), [gimmick_extension_contract_regression.py](exploration/gimmick_extension_contract_regression.py), [content_patch_resume_regression.py](exploration/content_patch_resume_regression.py), [owned_item_catalog_visibility_regression.py](ui/owned_item_catalog_visibility_regression.py), [equipment_option_contract_regression.py](economy/equipment_option_contract_regression.py), [consumable_use_catalog_regression.py](economy/consumable_use_catalog_regression.py) | 소유 ID 미해석·던전/몬스터 확장·10계열 전투 동등성·장비 옵션·소모품 차감·기믹·시작 버전 |
| [shared_boss_incremental_regression.py](exploration/shared_boss_incremental_regression.py), [operator_reward_boundary_regression.py](storage/operator_reward_boundary_regression.py), [mail_initialization_recovery_regression.py](storage/mail_initialization_recovery_regression.py), [storage_credit_observation_gaps_regression.py](storage/storage_credit_observation_gaps_regression.py), [exploration_buffered_checkpoint_regression.py](storage/exploration_buffered_checkpoint_regression.py), [auto_archive_replay_reuse_regression.py](storage/auto_archive_replay_reuse_regression.py), [manual_buffered_replay_regression.py](storage/manual_buffered_replay_regression.py), [post_settlement_growth_response_regression.py](ui/post_settlement_growth_response_regression.py), [support_inbox_return_regression.py](ui/support_inbox_return_regression.py) | 병렬 작업 회귀를 실행 목록에 올려 스위트가 분류 누락으로 멈추지 않게 함 |
| [monster_animation_regression.cjs](tooling/monster_animation_regression.cjs) | 원본 애니메이션·RUID 매핑 |
| [rule_codex_data.test.cjs](tooling/rule_codex_data.test.cjs) | 규칙 도감 게임 데이터 생성물 드리프트·로케일 키 존재·숨김 수치 비노출 |
| [help_overlay_film_regression.py](ui/help_overlay_film_regression.py) | 도움말 필름 동시 강조·필름 타일 구멍 계산·설명 글 배치(40px 간격, 큰 대상 안쪽 필름 띠, 닫기 안내 옆 구석 배치)·다중 대상 합집합·첫 진입 필름 탭 확인/화면 이탈 재노출/3초 건너뜀; native UI는 포트 |
| [home_dock_layout_regression.py](ui/home_dock_layout_regression.py) | 본부 하단 버튼 첫 실행 크기: 고정 전 재배치가 9분할 보정 폭을 원본으로 오인하지 않음, 확정 버튼 재측정 금지, STARTUP TIMEOUT 시 배치 고정 |
| [tutorial_node_guide_regression.py](ui/tutorial_node_guide_regression.py), [tutorial_flow_order_regression.py](ui/tutorial_flow_order_regression.py) | 첫 탐험 온보딩: 하급 숲 던전 선택·노드 이동 메시지·노드 종류별 최초 진입 필름·휴식 노드 2칸 이내 배치, 단계 순서·클릭 완료의 단계/세대 소유권·Skip/reset/End·예약 실패 |
| [dialog_request_ownership_regression.py](ui/dialog_request_ownership_regression.py) | 대화 단일 pending 요청·응답 identity 1회 소비·재입력 차단·native recycler 조회·typewriter 재진입/종료. 이벤트·네트워크·타이머는 명시적 호스트 포트이며 Maker 렌더·실제 저장을 검증하지 않음 |
| [trailer_state_ownership_regression.py](ui/trailer_state_ownership_regression.py) | 트레일러 detached snapshot·시뮬레이션 예외의 context 복원·음원 queue 준비/재진입/종료·촬영 설정 반환·게시/Maker 차단. 시뮬레이션·음원·환경은 호스트 포트이며 실제 촬영·네트워크·DB 검증이 아님 |
| [equipment_owner_presentation_regression.py](ui/equipment_owner_presentation_regression.py) | 장비 최적화 현재/보관 귀속자 이름·빈 이름 ID fallback·legacy metadata 무변경·장신구 문구·재사용 배지 reset. 표시/format/entity는 호스트 포트이며 Maker 렌더를 검증하지 않음 |
| [help_button_anchor_regression.py](ui/help_button_anchor_regression.py), [maintenance_skill_tooltip_hover_regression.py](ui/maintenance_skill_tooltip_hover_regression.py) | 도움말 버튼 즉시 표시·위치, 정비 대원 상세 스킬 툴팁 |
| [rule_codex_sections_regression.py](ui/rule_codex_sections_regression.py) | 규칙 도감 분류 구성·머리줄 접기/펴기·데이터 본문 조합·관련 주제 이동; native UI·데이터셋은 포트 |

기존 `storage/support_case_download_regression.cjs`·`support_case_html_regression.py`·`support_case_timeline_regression.cjs`는 실제 위치에 맞게 `storage`로 분류했다. `combat_death_presentation_regression.py`와 `first_escape_objective_regression.py`는 현재 호출되는 실제 메서드의 누락된 로드 의존성과 명시적 호스트 시계/오류 기록 포트만 보완하며 기존 판정은 유지한다.

`ui/unique_skill_edit_parent_regression.py`도 직접 실행 진입점을 연결해 기존 5개 검사가 실제로 실행되도록 했다. `storage/run_history_size_regression.py`는 현재 `RUN_HISTORY_ROWS_1` 코덱과 실제 별칭 CSV를 로드하고, 압축 전 JSON이 아닌 실제 저장 바이트로 크기를 판정한다. 서로 다른 기록 설명으로 공유 행 압축 이후에도 크기 초과를 재현하며, 30,884바이트 입력·오래된 기록 퇴거·삭제 영수증 보존·단일 초과 기록 보존·실패 시 롤백 검사를 유지한다. 제품 코덱이나 저장 한도는 변경하지 않았다.

2026-09-19 DB 크레딧 후속 검사: `storage_credit_observation_regression.py`는 Activity와 실제 I/O의 분리·stale 대체값·실제 진단 출력의 지연 히스토그램 전달을 검사한다. `storage_credit_integration_regression.py`는 계정 대기/작업·payload 수집·로그인 전체/훅 시간도 실제 orchestration과 명시적 시계 포트로 검증한다. `storage_credit_report.test.cjs`는 카운터/히스토그램 모순 거절, 구형 입력, 인스턴스/세대별 백분위 구간과 Activity의 native 비용 제외를 검사한다. 이 값들은 플랫폼 과금·Maker·클라이언트 종단간 지연을 검증한 것이 아니다.

2026-09-17 약탈 복구 회귀: live 체크포인트는 `Initialize`가 정한 `session.jobId = session.run.runId = job.jobId`와 저장된 seed를 유지한다. 테스트 시나리오 이름(`legacy-safe`·`legacy-ambiguous`)을 별도 job ID로 넘기면 실제 복구가 다른 run ID로 보상 계산을 실행하므로 잘못된 시험 입력이다. 동일한 job/run ID를 사용하고 보상 계산의 식별자 assertion은 유지한다. 정상 복구에서는 두 완료 표식 외 전체 run이 보존되는지, 실제 SaveSession/LoadSession 경로의 재접속 후 재복구는 추가 추첨·변경이 없는지, 영수증 누락 거절은 원본을 전혀 바꾸지 않는지 검사한다. 체크포인트 저장 전송은 호스트 테스트 port이며 실제 DataStorage 검증을 뜻하지 않는다.

2026-09-13 정리: `review2_relocation_activity_regression.py`는 삭제했다.
검사 대상 `CheckCollapseIdleForcedRelocation`과 붕괴 강제 이동은 `7d01a941`에서 기획 폐기와 함께 제거됐다.
이 테스트의 과거 본문은 Git 이력에 보존되며, 실패를 해결하려고 폐기된 게임 기능을 복원하지 않는다.
보스 체력 전달 테스트는 실제 `CopyClientSafe` 의존 메서드를 함께 로드하도록,
로딩 해상도 테스트는 현재 시작 화면의 네이티브 오버레이 대체 객체를 준비하도록 보완했다.
두 테스트의 기존 동작 판정은 유지한다.

- 새 회귀는 기존 검사에 같은 실패 조건이 있는지 먼저 확인한다.
- 별도 파일이 필요하면 해당 기능 하위 폴더에 만들고 `test_catalog.json`에 기능·중요도·목적을 등록한 뒤 이 목록도 갱신한다. 테스트를 `tests/` 바로 아래에 새로 쌓지 않는다.
- 핵심 검사의 중요도를 낮추거나 검사를 제거해 실행을 통과시키지 않는다. 실패 원인을 먼저 확인한다.
- 같은 기능도 재시도·저장 실패·마감 시간처럼 실패 조건이 다르면 유지한다.
- 경로 깊이와 테스트 간 import 의존성이 있으므로 이동·이름 변경 시 참조를 함께 확인한다.
- Maker 스니펫은 각 파일의 전제·실행 측·격리/복구 절차를 읽고 실행한다. 과거 성공 기록은 새 실행 증거가 아니다.

## 자료 보관 위치

`ui/loading_resolution_regression.py`의 `LayoutOwnershipRegression`은 실제 작성된 공통 좌표 계산의 중첩 anchor/scale, 다른 트리 대상 거절, 상위에서 전달한 화면 키와 레이아웃 적용 순서를 검증한다. Entity·UITransform은 명시적 호스트 포트이며 Maker 렌더링 증거가 아니다. 신규 사례는 사례 단위로 선택 실행한다.

`DispatchBackgroundOwnershipRegression`은 뷰 역참조 없는 배경 적용·`RestoreDefaultBackground`·기본 배경 캡처·누락 리소스 경고와 참조 fallback을 검사한다. `exploration/altar_summoning_regression.py`의 `MobilityOwnershipRegression`은 기동력 부여/만료·상하한·파티 조회의 동일 계산과 정확한 delta/sequence를 검사한다. 모두 호스트 검증이며 화면 가시성·Maker 입력 검증을 대신하지 않는다.

`tooling/credit_mature_account_regression.py`의 `MaturePhysicalAccountRegression`은 실제 계정 번들 확장·13개 도메인·누락 루트 거절·원본 보존과 무료 치료/자연 완료를 검증한다. 치료 사례는 전체/HUD 응답의 에너지 계산이 저장 payload와 dirty 세대를 바꾸지 않는지도 확인한다. 성장 사례는 실제 경험치로 생성된 오퍼를 Application의 레벨업·스킬 선택/거절로 해결하고, 저장 동등성과 반복 무작업을 검사한다. 약탈 로더 사례는 실제 정책·이전·중복 방지·변조 재시도 거절을 확인한다. `MatureConnectedAccountRegression`은 현재 같은 계정/VM의 EPHEMERAL 출발·조회와 원본 도메인/로그인 영수증 보존, 관측 보고의 비식별·호스트 한계를 검사한다. 제거된 paired writer에 의존하는 두 번/상한까지 반복 측정은 계정 작업 전에 거절됨을 검사한다. 독립 회귀 성공을 현재 정산·재접속 또는 21회 연결 시나리오 성공으로 간주하지 않는다.

`tooling/incremental_review_execution.test.cjs`의 닫기 검사 회귀와 터치 측정 회귀는 같은 부모의 겹침/순서, 아이콘 누락·중복, stretch 크기·부모 배율, 실제 기본 RGBA의 양성/음성을 검증한다. 신규 이름 필터만 선택 실행하며 전체 UI QA의 통과 여부와 구분한다.

`MethodIndentationRegression`은 호스트 메서드 추출의 탭/공백 들여쓰기·중첩 블록·다중 행 인수를 검증한다. `MaturePhysicalAccountRegression`의 다중 부상 사례는 모든 환자의 실제 자연 치료와 반복 무작업을 검증하며, probe는 환자별 고유 요청 ID와 모든 치료 I/O를 보존한다. `AutoTerminalExitRegression`은 명령 후 이미 종료된 파티의 추가 탈출 방지와 cargo/SETTLEMENT/실제 실패 보존을 검증한다. `CargoVocabularyOwnershipRegression`은 가방 소유 어휘·Summary 위임·반환 테이블 격리·정렬 및 필터 원본 보존을 검사한다.

같은 파일의 `WidgetStyleContractRegression`은 위젯 8개의 실제 setter 본문과 getter/입력 타입 일치, nil 입력 시 무변경을 검사한다. `exploration/monster_skill_regression.py`의 `CatalogFailureDiagnostics`는 정상 로드와 49개 거절 입력의 진단·부분 캐시 미발행을 검증한다. `exploration/combat_intro_presentation_regression.py`의 `DialogTutorialOwnershipRegression`은 실제 DIALOG 발행/수신 코드를 실행하여 숨김 순서·진행 보존·중복 예약 보호를 검사한다. 네이티브 이벤트 전달은 명시적 포트이며 Maker 입력 증거가 아니다.

`exploration/altar_summoning_regression.py`는 병행 이벤트 작업에서 추가한 제단 회귀다. 분류 누락으로 무관한 선택 검사가 막히지 않도록 등록만 보완했으며, 이 등록 자체는 해당 테스트 실행·통과를 뜻하지 않는다.

추가 선택 회귀: `AltarEncounterContractRegression`은 실제 제단 변환 뒤 EVENT 핸들러만 허용하는 연결을 검사한다. `monster_skill_regression.py::StatusTickOrderRegression`은 서로 반대인 해시 열거 순서에서도 실제 상태효과 피해/만료 cue가 완전히 같고 피해·주기·MP 호출·사망 대상 제외가 보존되는지 확인한다. `tooling/incremental_review_execution.test.cjs`의 `shop tabs and clinic actions retain nonoverlapping minimum touch targets`는 builder로 두 UI의 터치 크기·슬롯 내부 배치·간격과 바인딩 재생성 계약을 확인한다.

`CreditAuthoredLogicalSessionRegression`의 이벤트 `appliedOps` 사례는 실제 저장 sanitizer와 실제 이벤트 연산을 실행하며, 계정 영수증·다른 경로·명시 null·비어 있지 않은 연산 목록 차이를 보존한다. 레거시 출발 실패 사례는 레거시 writer 입력을 명시하고 연결형 검증은 현재 CSV writer 입력을 별도로 공급한다. takeover/mature 연결은 물리 계정 번들을 실제 코덱으로 확장한 뒤 13개 도메인을 비교하며 원본 물리 저장 레코드는 재접속 입력에 그대로 전달한다. mature의 도메인별 바이트는 번들 확장 후 encoded member 크기이며, 과금 추정은 실제 I/O 레코드 크기로만 계산한다.

| 자료 | 위치 |
|---|---|
| 실행할 회귀 테스트·실행기·분류 목록 | 이 폴더 |
| 비교 기준·재사용 입력·Maker 입력 스니펫 | `../fixtures/` |
| 원인 조사·관측 도구 | [../probes/](../probes/README.md) |
| 과거 실행 결과·Maker 로그·검토 근거 | [검토 증거 색인](../../../Docs/Operations/ReviewEvidence/README.md) |

조사 결과 JSON·로그는 테스트 입력이 아니면 이 폴더에 추가하지 않는다.
2026-09-13 증거 정리 이전 경로가 필요하면 증거 색인의 이전 경로 대응표를 확인한다.

공통 모션·전환 정리는 `ui/shared_motion_presentation_regression.py`와 `ui/transition_presentation_regression.py`에서 실제 mLua 실행부를 결정적 타이머로 검증한다. UI 입력 구성은 `node tools/msw/audit_ui_motion_input.cjs`로 확인한다. 물리 입력·시각 체감·실제 음향 청취는 별도 실기기 검증이다.

- `storage/settlement_support_evidence_regression.py`: 실제 결산 애플리케이션/UoW/운영 조회의 저장 실패 복원, 응답 유실 후 재시도, 자동 결산 근거 복원, 구형 이력과 재현 메타데이터. 네이티브 저장과 보상 계산은 명시적 포트다.


### LLM 문의 조사 자료 회귀

공용 오버레이의 상대 순서는 `GlobalOverlayOrderRegression`의 실제 표시 메서드 회귀와 Node `global overlays preserve relative priority through normalized ranks and new screens` 사례가 검증한다. 화면 소유권·입력 정책은 보존하며 작성 순서의 정규화/역전/새 화면 추가를 확인한다. 시장 레거시 행 제거는 Node `market retired rows are removed without touching six live slots or pagination`으로 살아 있는 6행 및 페이지 이동 엔티티 보존을 확인한다.

성숙 계정 연속 검증은 기본적으로 현재 `AUTO_MAX_STEPS`의 남은 단계와 실제 생성된 리플레이 ACK 수에서 명령 예산을 산출한다(2026-09-27 사용자 승인). `MatureCommandBudgetRegression`은 예산 산출·재개 경계·ACK 진전 및 자체 예산 증가 금지를 검사한다. 명시적 `--max-commands`는 진단용 제한을 유지하며 이력 상한+1·저장/재접속·중복 지급 보호를 줄이지 않는다. 제품 한도 변경이 아니므로 게임 기획 수치의 영향은 없다.

증분 UI 보수의 선택 회귀는 `ui/loading_resolution_regression.py`의 `WidgetInputOwnershipRegression`(실제 ScrollItem/페이지 발신자, 레거시·현재 텍스트 포트)와 `tooling/incremental_review_execution.test.cjs`의 수동 저널·도움말 터치/상점·이적시장 닫기 작성 순서 사례다. Node는 정확한 `--test-name-pattern`으로 선택하며 크기·간격·UUID·다른 엔티티 보존·멱등성과 음성 입력 재검출을 확인한다. 호스트 검증을 실제 물리 클릭 근거로 확대하지 않는다.

`storage/support_case_evidence_regression.py`: 실제 작성 로직의 ID 연결·9키 일괄 읽기·권한/감사/권한 회수·만료 페이지·접수 근거 한도·MSW 빈 table JSON·아카이브 정체성/청크·공용 시장 읽기 전용 검증. 네이티브 저장/결제/일부 아카이브 검증은 명시적 포트다. `tooling/support_case_review_regression.py`: 분할 JSON의 누락/혼합/충돌 차단, UTF-8 fixture, 미지급 단정 금지. `support_inquiry_regression.py`는 실제 JSON-safe 유틸과 CASE 로직을 로드한다.

- `exploration/combat_tuning_catalog_regression.py`: 전투 이관 19개 값, 필수 키·범위 거부, 피해 마나 획득·상한, 숙련 상한과 캐시 재사용. 실제 카탈로그 로더를 실행하며 Maker 빌드와 구분한다.

- `league/champions_tuning_catalog_regression.py`: 챔피언스 22개 이관 값, 필수 규칙·범위 거부, 생성 명단과 전략 점수·보관, 준비 규칙 누락 시 상태 불변.

- `exploration/exploration_tuning_catalog_regression.py`: 탐험 14개 이관 값·필수 키/범위/상태 경계 거부, 감지·체력 상태·변화 기록 보관 경계와 캐시 재사용.

- `exploration/mana_drop_tuning_regression.py`: 변경 전 실제 함수에서 고정한 528개 확률 경계 입력의 보상·추첨 salt/순서가 동일한지 검사한다. 채광 광석 분배는 명시적 포트이며 마나석 경로를 검증한다.

- `storage/support_policy_catalog_regression.py`: 문의 공개 정책 41개 값·원자 로드·누락/범위/관계 오류·캐시·초기 진단 주기. DataStorage/외부 전송은 실행하지 않는다.

- `storage/operations_policy_catalog_regression.py`: 문의 외 운영 정책 98개 값, 누락·범위·관계 오류의 원자 로드 거부와 캐시 재사용.

- `league/league_tuning_catalog_regression.py`: 리그 4개 이관 값·누락/범위 거부·전투력 계산과 개별 보관 규칙 캐시.

- `economy/tuning_policy_boundary_regression.py`: 보스 추가 등급/계승/치료 가격/침대 가동/비용/환율/에너지/고유 기능의 데이터 소유권과 거부 경계.
- `tooling/tuning_file_ratchet.test.cjs`: 전체 후보 감소가 다른 파일의 증가를 숨기지 않는 경고, 신규 파일 기준 0, 손상된 기준 파일 거부.

`tooling/role_dependency_boundary_regression.py`는 실제 위임·등록·handler 본문으로 정산 API 호환, 조립 시작 순서, 퇴장 transient 해제, 진단 한도 복사와 widget descriptor를 검사한다. 시즌 파트 IO의 누락·부분 성공·Maker 경로, 공용 배치 경계의 global/user 선택과 네이티브 결과 객체 보존, 행동 메타데이터 정책의 우선순위도 보호한다. `dependency_cycle_ratchet.test.cjs`의 effective role 검사는 전체 직접·소유자 전달 간선의 역할 계약을 보호한다. 설치 callback의 실행 간선은 기존 composition port 검사로 별도 추적한다.

2026-10-04 정비·창고 선택 회귀: `ui/owned_item_catalog_visibility_regression.py MaintenanceBrowseSelection`의 4건은 실제 작성 메서드로 최초 미선택·탭 이동·장비 분류 변경·직접 선택 ID 보존·삭제 시 해제·구형 방문 선택 무시를 검사한다. 신규 4건과 Maker 진입/선택/왕복/뒤로가기 상태 검증은 통과했다. 파일 전체의 기존 3건은 테스트 대역 누락으로 HEAD 유지보수 소스 대조에서도 동일하게 실패하므로 전체 통과로 집계하지 않는다.

2026-10-04 등록: exploration/live_trace_age_regression.py는 실제 관측·live age 갱신·AI 불확실성/경쟁 페널티와 과거 일지 보존, 식별키·생성시각 누락 및 만료의 비추정 경계를 검사한다. exploration/core에 1회 등록했다. 독립 전투 검토 중이며 호스트 fixture는 **NOT_RUN**이다. sensing·route·catalog·native 포트를 사용하므로 전체 NPC 턴·Maker·UI·저장 통합 검증을 뜻하지 않는다.

### 실행 카탈로그 등록 누락 보완

기존 회귀 본문은 유지하고 실행 카탈로그에 누락된 항목을 등록했다. 이 목록은 실행 성공을 뜻하지 않는다. 공용 `native_localization_test_support.py`와 `exploration/skill_mechanics_scalar_cases.py`는 `supportFiles`로 명시하며 테스트로 실행하거나 통과 수에 포함하지 않는다. 던전 테마 회귀는 `exploration/dungeon_theme_regression.py`로 이동했고 프로젝트 루트 계산만 맞췄다.

| 테스트 | 기능 | 우선순위 | 검증 대상 |
|---|---|---|---|
| [combat_damage_contract_regression.py](combat/combat_damage_contract_regression.py) | combat | 기능 | Periodic lethal protection and weakening use the authored combat hit contracts. |
| [equipment_rate_projection_regression.py](combat/equipment_rate_projection_regression.py) | combat | 기능 | Equipment CSV rates through actual player/NPC snapshots and combat consumers. |
| [energy_purchase_clock_regression.py](economy/energy_purchase_clock_regression.py) | economy | 기능 | Exercise the production energy purchase, resource and UoW paths with a fixed MSW clock. |
| [engraving_chaos_unification_regression.py](economy/engraving_chaos_unification_regression.py) | economy | 기능 | engraving chaos unification 회귀검사 |
| [event_skill_stone_grade_regression.py](economy/event_skill_stone_grade_regression.py) | economy | 기능 | Event-choice skill stones follow the run dungeon's normal-monster skill grade. |
| [frozen_mail_accelerator_alias_regression.py](economy/frozen_mail_accelerator_alias_regression.py) | economy | 기능 | Connect frozen legacy/canonical accelerator rewards to migration and mail claims. |
| [frozen_mail_read_failure_regression.py](economy/frozen_mail_read_failure_regression.py) | economy | 기능 | Frozen body read failures must remain failures through mailbox refresh throttling. |
| [mailbox_json_response_regression.py](economy/mailbox_json_response_regression.py) | economy | 기능 | Run authored mailbox dispatch against the native empty-table JSON failure. |
| [market_archive_json_regression.py](economy/market_archive_json_regression.py) | economy | 기능 | Terminal market archives must pass the native empty-table JSON boundary. |
| [market_daily_rollover_regression.py](economy/market_daily_rollover_regression.py) | economy | 기능 | Exercise the authored market rollover and settlement bodies with bounded engine ports. |
| [monster_drop_free_identity_regression.py](economy/monster_drop_free_identity_regression.py) | economy | 기능 | Free monster-drop identity and the unchanged legacy grant boundary. |
| [retired_unused_materials_regression.py](economy/retired_unused_materials_regression.py) | economy | 기능 | Unused materials cannot drop, survive in active bags, or reappear from old rewards. |
| [skill_mastery_reward_regression.py](economy/skill_mastery_reward_regression.py) | economy | 기능 | Retired skill fragments: authored rejection rewards and repeat-safe conversion. |
| [auto_rival_dispatch_regression.py](exploration/auto_rival_dispatch_regression.py) | exploration | 기능 | Production dispatch DTOs keep frozen rivals and exact league participant counts. |
| [auto_terminal_cancel_regression.py](exploration/auto_terminal_cancel_regression.py) | exploration | 기능 | Preserve durable auto settlement recovery evidence on cancellation. |
| [boss_retreat_regression.py](exploration/boss_retreat_regression.py) | exploration | 기능 | 보스 후퇴·패배 확정, 잘못된 정책·강제 퇴장 실패·두 번째 소대 마감 실패의 RAM 원복과 terminal 전투 재시도. 전투 진행·저장·Maker는 범위 밖. |
| [combat_fixture_host_runner.py](exploration/combat_fixture_host_runner.py) | exploration | 기능 | Run the authored six-scenario fixture in Lua 5.4 without Maker. |
| [dungeon_theme_regression.py](exploration/dungeon_theme_regression.py) | exploration | 기능 | Actual mLua theme methods with CSV data; native rendering is a test double. |
| [event_connections_regression.py](exploration/event_connections_regression.py) | exploration | 기능 | Event consumers: costs, best-of rewards, targeting, scouting, debt and encounter pools. |
| [event_effect_visibility_regression.py](exploration/event_effect_visibility_regression.py) | exploration | 기능 | Execute authored event effects and fog projection against isolated run tables. |
| [event_illustration_regression.py](exploration/event_illustration_regression.py) | exploration | 기능 | Event choice/result artwork continuity using production presentation methods. |
| [footprint_tick_clock_regression.py](exploration/footprint_tick_clock_regression.py) | exploration | 기능 | Authored tick lifetime, undirected projection, local cleanup and native UI ports. |
| [rival_retreat_notice_regression.py](exploration/rival_retreat_notice_regression.py) | exploration | 기능 | 확정된 상대 도망 알림과 후속 활동 보존·응답 1회 전달. |
| [live_auto_node_presentation_regression.py](exploration/live_auto_node_presentation_regression.py) | exploration | 기능 | Production live-auto capture, projection and journal methods with explicit simulation ports. |
| [monster_attack_presentation_regression.py](exploration/monster_attack_presentation_regression.py) | exploration | 기능 | Authored presentation lifecycle; UI vectors are doubles, not Maker evidence. |
| [next_active_basic_consumption_regression.py](exploration/next_active_basic_consumption_regression.py) | exploration | 기능 | CSV-backed ARM consumption through production mLua; not a Maker result. |
| [placement_grid_visibility_regression.py](exploration/placement_grid_visibility_regression.py) | exploration | 기능 | Placement grid is visible for the whole preparation screen and hidden during the battle replay. |
| [placement_selection_regression.py](exploration/placement_selection_regression.py) | exploration | 기능 | Placement board moves units only by drag: tap opens skills, drop on an ally swaps, cells never place. |
| [remembered_combat_formation_regression.py](exploration/remembered_combat_formation_regression.py) | exploration | 기능 | Remember confirmed starting cells within one dungeon run; execute authored mLua bodies. |
| [rival_battle_hp_regression.py](exploration/rival_battle_hp_regression.py) | exploration | 기능 | Production battle results and both rival replay transactions preserve each side's HP. |
| [shared_boss_measured_damage_regression.py](exploration/shared_boss_measured_damage_regression.py) | exploration | 기능 | Actual hit/formula/shield application -> shared contribution; no Maker/full battle. |
| [shared_boss_spatial_occupancy_regression.py](exploration/shared_boss_spatial_occupancy_regression.py) | exploration | 기능 | Actual CSV PUSH -> BACKSTEP and shared-party occupancy, without Maker/full battle. |
| [shared_skill_architecture_regression.py](exploration/shared_skill_architecture_regression.py) | exploration | 기능 | Shared status lifecycle, capability queries and executable effect registration. |
| [skill_description_contract_regression.py](exploration/skill_description_contract_regression.py) | exploration | 기능 | Skill descriptions exercised through the actual authored combat entry points. |
| [skill_synergy_contract_regression.py](exploration/skill_synergy_contract_regression.py) | exploration | 기능 | Regression coverage for the live 50ms skill clock and combined combat effects. |
| [unique_stage5_design_regression.py](exploration/unique_stage5_design_regression.py) | exploration | 기능 | Stage-five authored effects, not fabricated balance measurements. |
| [champions_roster_repair_identity_regression.py](league/champions_roster_repair_identity_regression.py) | league | 기능 | Verify accepted Champions roster repair preserves frozen source ownership. |
| [home_league_ui_regression.py](league/home_league_ui_regression.py) | league | 기능 | 실제 HOME 리그 행/구간·진행권 + 클릭과 상한/일일/로드 팝업·정상 구매/중복 차단/해제·6개 언어; native UI/RPC는 호스트 포트 |
| [league_token_reward_regression.py](league/league_token_reward_regression.py) | league | 기능 | League token rewards: authored catalogs and production grant/UoW methods. |
| [league_ticket_input_regression.py](lifecycle/league_ticket_input_regression.py) | lifecycle | 기능 | Untrusted ticket boundary retains normalization before typed field access. |
| [mastery_refund_review_regression.py](lifecycle/mastery_refund_review_regression.py) | lifecycle | 기능 | Regression inputs from the additional mastery-refund review. |
| [scout_regional_claim_regression.py](lifecycle/scout_regional_claim_regression.py) | lifecycle | 기능 | Regional permissions on the actual instant-complete entry and natural claim path. |
| [skill_mastery_run_grant_regression.py](lifecycle/skill_mastery_run_grant_regression.py) | lifecycle | 기능 | Run slot mastery is a flat per-slot settlement grant, not a split share of run XP. |
| [rival_defeat_recovery_runtime.lua](maker/rival_defeat_recovery_runtime.lua) | maker | Maker | rival defeat recovery runtime 회귀검사 |
| [abandon_injury_regression.py](storage/abandon_injury_regression.py) | storage | 기능 | Abandon discards run-local injuries atomically and preserves pre-entry character state. |
| [active_run_replay_size_regression.py](storage/active_run_replay_size_regression.py) | storage | 기능 | Manual save size, replay recovery and rollback over authored mLua boundaries. |
| [attendance_deferred_save_contract_regression.py](storage/attendance_deferred_save_contract_regression.py) | storage | 기능 | Deferred attendance through authored bootstrap, bundles, coordinator and claims. |
| [liveops_schedule_regression.py](storage/liveops_schedule_regression.py) | storage | 기능 | OPS-08/09: execute authored schedules with a controlled UTC clock, no Maker IO. |
| [operator_case_result_authorization_regression.py](storage/operator_case_result_authorization_regression.py) | storage | 기능 | Actual case reads across the final audit await; all external ports are synthetic. |
| [operator_connection_regression.py](storage/operator_connection_regression.py) | storage | 기능 | Execute the real connection application against isolated storage/HTTP/auth ports. |
| [operator_custom_mail_assets_regression.py](storage/operator_custom_mail_assets_regression.py) | storage | 기능 | Validate operator-selected identities/quantities with authored catalog and reclaim methods. |
| [operator_reclaim_boundary_regression.py](storage/operator_reclaim_boundary_regression.py) | storage | 기능 | Actual reclaim and UoW code; identity/storage/audit/save ports are isolated in memory. |
| [operator_reset_authorization_boundary_regression.py](storage/operator_reset_authorization_boundary_regression.py) | storage | 기능 | Actual reset execution/authority checkpoints; backup/effect/storage ports are dummy only. |
| [operator_reset_bind_recovery_regression.py](storage/operator_reset_bind_recovery_regression.py) | storage | 기능 | Actual reset Commit/audit/job storage code; all native/identity/preparation ports are memory-only. |
| [operator_restore_regression.py](storage/operator_restore_regression.py) | storage | 기능 | OPS-05/10/11: restore only committed reclaim effects; all storage is in memory. |
| [operator_roster_migration_regression.py](storage/operator_roster_migration_regression.py) | storage | 기능 | Authored operator roster migration and revocation against synthetic CAS storage. |
| [settlement_draft_backup_reference_regression.py](storage/settlement_draft_backup_reference_regression.py) | storage | 기능 | Actual mLua backup/header methods with isolated JSON and user-storage ports. |
| [combat_execution_backend.test.cjs](tooling/combat_execution_backend.test.cjs) | tooling | 기능 | combat execution backend 회귀검사 |
| [dataset_param_allowlist.test.cjs](tooling/dataset_param_allowlist.test.cjs) | tooling | 기능 | dataset param allowlist 회귀검사 |
| [home_recharge_button.test.cjs](tooling/home_recharge_button.test.cjs) | tooling | 기능 | home recharge button 회귀검사 |
| [item_grade_frames.test.cjs](tooling/item_grade_frames.test.cjs) | tooling | 기능 | item grade frames 회귀검사 |
| [mlua_compound_assign_regression.py](tooling/mlua_compound_assign_regression.py) | tooling | 기능 | Execute compound RHS boundaries and the actual objective distinct-count method. |
| [mlua_registry.test.cjs](tooling/mlua_registry.test.cjs) | tooling | 기능 | mlua registry 회귀검사 |
| [objective_progress_bar.test.cjs](tooling/objective_progress_bar.test.cjs) | tooling | 기능 | objective progress bar 회귀검사 |
| [readable_button_skins.test.cjs](tooling/readable_button_skins.test.cjs) | tooling | 기능 | readable button skins 회귀검사 |
| [skill_effect_contract.test.cjs](tooling/skill_effect_contract.test.cjs) | tooling | 기능 | skill effect contract 회귀검사 |
| [skill_effect_schema_contract.test.cjs](tooling/skill_effect_schema_contract.test.cjs) | tooling | 기능 | skill effect schema contract 회귀검사 |
| [ui_modal_film_policy.test.cjs](tooling/ui_modal_film_policy.test.cjs) | tooling | 기능 | ui modal film policy 회귀검사 |
| [ui_progress_policy.test.cjs](tooling/ui_progress_policy.test.cjs) | tooling | 기능 | ui progress policy 회귀검사 |
| [ui_solid_strip_policy.test.cjs](tooling/ui_solid_strip_policy.test.cjs) | tooling | 기능 | ui solid strip policy 회귀검사 |
| [blue_sky_polish_regression.cjs](ui/blue_sky_polish_regression.cjs) | ui | 기능 | blue sky polish 회귀검사 |
| [character_ability_stars_regression.py](ui/character_ability_stars_regression.py) | ui | 기능 | Run authored rating/recycled-card presenters against client entity ports. |
| [combat_inspection_input_speed_regression.py](ui/combat_inspection_input_speed_regression.py) | ui | 기능 | Authored inspection input / preparation and half-speed replay contracts. |
| [combat_status_icon_regression.py](ui/combat_status_icon_regression.py) | ui | 기능 | 실제 상태 아이콘·스택·만료·HUD, 배우 크기·회전·반전·스프라이트 오프셋의 머리 위 정렬과 정지 중 넉백의 아이콘/문구 동기화. native UI는 호스트 포트이며 Maker 검증은 아님. |
| [game_audio_integration_regression.py](ui/game_audio_integration_regression.py) | ui | 기능 | Authored audio adapters/catalogs with native sound, timer and UI event ports. |
| [home_recharge_shape_regression.py](ui/home_recharge_shape_regression.py) | ui | 기능 | Run the production safe-content resizer against a circular recharge button. |
| [item_grade_frame_regression.py](ui/item_grade_frame_regression.py) | ui | 기능 | Execute the shared item border and public equipment-grade projection with native list ports. |
| [mailbox_request_state_regression.py](ui/mailbox_request_state_regression.py) | ui | 기능 | Mailbox view ownership, action concurrency and failure recovery. |
| [manual_terrain_backdrop_regression.py](ui/manual_terrain_backdrop_regression.py) | ui | 기능 | Execute authored terrain methods against explicit native UI ports. |
| [manual_terrain_structure.test.cjs](ui/manual_terrain_structure.test.cjs) | ui | 기능 | manual terrain structure 회귀검사 |
| [map_hud_hp_feedback_regression.py](ui/map_hud_hp_feedback_regression.py) | ui | 기능 | Committed map HP, the existing animated gauge, and combat floating-number ports. |
| [modal_underlay_regression.py](ui/modal_underlay_regression.py) | ui | 기능 | M windows keep the screen they were opened from under their translucent dim. |
| [non_dungeon_blue_sky_regression.cjs](ui/non_dungeon_blue_sky_regression.cjs) | ui | 기능 | non dungeon blue sky 회귀검사 |
| [objective_progress_bar_regression.py](ui/objective_progress_bar_regression.py) | ui | 기능 | Production objective gauges use a plain fill inside the authored track. |
| [operator_authorization_status_regression.py](ui/operator_authorization_status_regression.py) | ui | 기능 | Transient operator reads retain UI; only confirmed denial navigates away. |
| [operator_mail_asset_grid_regression.py](ui/operator_mail_asset_grid_regression.py) | ui | 기능 | Click/recycle/search and review lifetime, using authored workspace methods and isolated UI ports. |
| [random_policy_notice_regression.py](ui/random_policy_notice_regression.py) | ui | 기능 | Actual click handlers explain policy refusals before dispatching a mutation RPC. |
| [reward_icon_coverage_regression.py](ui/reward_icon_coverage_regression.py) | ui | 기능 | Exercise reward icon branches against the current public catalogs. |
| [shop_currency_icon_regression.py](ui/shop_currency_icon_regression.py) | ui | 기능 | Shop prices draw the wallet icon in front of the amount instead of writing the currency name. |
| [skill_showcase_feedback_regression.py](ui/skill_showcase_feedback_regression.py) | ui | 기능 | Actual preview mLua against authored catalogs; native audio/UI ports are test doubles. |
| [skill_stone_icons_regression.py](ui/skill_stone_icons_regression.py) | ui | 기능 | Check actual skill-stone presentation against live catalogs and recycled icons. |
| [sliced_button_presentation_regression.py](ui/sliced_button_presentation_regression.py) | ui | 기능 | Sliced buttons retain screen geometry through compensation, layout writes and repeated routes. |
| [sound_showcase_regression.py](ui/sound_showcase_regression.py) | ui | 기능 | Audition ownership, async playback and search run against authored mLua. |
| [ui_progress_regression.py](ui/ui_progress_regression.py) | ui | 기능 | Execute production progress methods with explicit native UI ports. |
| [ui_tour_runtime_regression.py](ui/ui_tour_runtime_regression.py) | ui | 기능 | Execute the authored tour against detached entity, input and catalog ports. |
| [ui_tour.test.cjs](ui/ui_tour.test.cjs) | ui | 기능 | ui tour 회귀검사 |
| [view_context_contract_regression.py](ui/view_context_contract_regression.py) | ui | 기능 | Execute production context factories: live rebinding, ownership and teardown. |

`ui/shop_wing_encounter_gate_regression.py`는 실제 상점 카탈로그·구매 및 조우 UI 메서드로 날개/전승 보조제 목록 제외·차감 없는 지연 구매 거절·기존 보유 날개 선택 유지·미보유/미등록 날개 제외, 메이커/출시 반복 표시·후퇴 가능 여부·출시 협력 호출의 창/요청 보존을 검사한다. UI·Environment·계정 정규화는 명시적인 호스트 포트이며 Maker 렌더링·출시 실행을 대신하지 않는다.

- `storage/announcement_write_regression.py`: 공지 최초 저장 크레딧 거절·ACK 유실, 저장 후 재조회 실패, stale 읽기, CAS 수정/삭제와 예약 ID를 실제 mLua 메서드로 검증합니다. 실제 라이브 저장이나 공지 전송은 수행하지 않습니다.

- `ui/skill_choice_tooltip_hover_regression.py`: 스킬 습득 카드·장착 슬롯 호버, 공용 설명과 고유 차수, 잠금·빈 슬롯·늦은 이탈, 클릭 제한과 연결 해제를 로컬 mLua로 검증합니다. Maker 화면 검증은 포함하지 않습니다.

`exploration/monster_arrival_ambush_regression.py`는 실제 노드 진입·공용 선점·명령 검증/실행·클라이언트 투영·팝업 메서드로 20% 경계, 조회 재추첨 방지, 강제 확인의 SKIP/명령 우회 차단, 일반 사냥과 같은 전투/비용/행동권 처리, 구버전 선택 및 JSON 왕복 보존과 6개 언어 확인창 복원을 검사한다. 환경·네이티브 UI·비탐험 경계는 명시적 호스트 포트이며 Maker·라이브 DB 검증을 대신하지 않는다.

`ui/shared_skill_tooltip_regression.py`: 정비·전승·기준 스킬 설명의 동일 헤더/효과, 실제 고유 차수·전승 제한·빈/잠긴 슬롯·구형 DTO의 Lv.1 표기와 6개 카드의 UIBuilder 외형/레이캐스트 계약을 검증한다. `combat_party_skill_hud_regression.py`는 공용 카드 아래의 실제 총/잔여 쿨타임·사망·HUD 소유권도 확인한다. 네이티브 입력/레이아웃은 명시 포트이며 Maker 검증이 아니다.

`ui/manual_settlement_route_regression.py`: 실제 수동 종료 라우터·정산 요청·ACK·신형 빈/아이템 정산과 성장 큐, 실패 재시도·중복/지연 응답 격리를 검증한다. UI/RPC/애니메이션은 명시 포트이며 Maker 검증이 아니다.

`economy/daily_attempt_objectives_regression.py`: 실제 GameplayFactOutbox와 ObjectiveProgress를 실행해 출발 횟수·중복·연습 제외·실패 롤백·저장 왕복·구버전 수령 기록·다음 게임일 초기화를 검증한다. native 저장과 시계는 fixture 포트이며 Maker/라이브 DB 통합 검증은 아니다.

- `league/manual_claim_receipt_regression.py`: 실제 수동 claim과 탐험 기록 요약을 사용해 최초/저장 후 재요청의 아이템 영수증, 최소 헤더의 같은 run 기록 복원, 다른 run 기록 거절과 추가 지급·저장 방지를 검증한다. 네이티브 저장과 지급 단계는 명시 포트다.
- `ui/reward_receipt_gold_only_regression.py`: 실제 최종 정산 연출과 메소 포맷터로 보스 아이템 행의 환전 후 유지, 초기/카운트업/스킵/모션 최소화의 메소 전용 HUD를 검증한다. UI·타이머는 명시 포트이며 Maker 검증은 아니다.

`exploration/boss_node_marker_regression.py`는 실제 보스 ID 투영·교전 전 후보 일치·원본 불변·비공개 전투 정보 제외, 가시 범위·그래프 캐시와 일반/히든/차원 정적 이미지 교체·비율 유지·이전 이미지 제거도 검증한다. UI·카탈로그 조회는 호스트 포트이며 Maker 검증은 아니다.

병행 CLI 리뷰의 신규 회귀를 실행 카탈로그에 분류했다. 테스트 본문과 데이터는 변경하지 않았으며, 실행 결과는 각 담당 세션의 근거를 따른다. 이 등록을 실행 통과나 Maker·운영 DB 검증으로 집계하지 않는다.

| 파일 | 분류 |
|---|---|
| [event_choice_failure_regression.py](exploration/event_choice_failure_regression.py) | exploration / core |
| [alliance_schema_preservation_regression.py](league/alliance_schema_preservation_regression.py) | league / core |
| [alliance_shop_commit_outcome_regression.py](league/alliance_shop_commit_outcome_regression.py) | league / core |
| [alliance_war_transition_regression.py](league/alliance_war_transition_regression.py) | league / core |
| [champions_frozen_reward_regression.py](league/champions_frozen_reward_regression.py) | league / core |
| [champions_schema_preservation_regression.py](league/champions_schema_preservation_regression.py) | league / core — 구형 상태 보존·미지원 경기/편성 버전 저장 차단·경기 ID 점유/생성 실패 대기열 보존·로스터 누락 격리 |
| [diamond_query_identity_regression.py](league/diamond_query_identity_regression.py) | league / core |
| [league_emblem_legacy_record_regression.py](league/league_emblem_legacy_record_regression.py) | league / core |
| [league_phase_progress_regression.py](league/league_phase_progress_regression.py) | league / core |
| [league_round_membership_regression.py](league/league_round_membership_regression.py) | league / core |
| [league_settlement_transition_regression.py](league/league_settlement_transition_regression.py) | league / core |
| [league_stored_shape_regression.py](league/league_stored_shape_regression.py) | league / core |
| [operator_archive_request_lifecycle_regression.py](storage/operator_archive_request_lifecycle_regression.py) | storage / core |
| [operator_audit_snapshot_failure_regression.py](storage/operator_audit_snapshot_failure_regression.py) | storage / core |
| [operator_authorization_snapshot_regression.py](storage/operator_authorization_snapshot_regression.py) | storage / core |
| [operator_bulk_payload_transition_regression.py](storage/operator_bulk_payload_transition_regression.py) | storage / core |
| [operator_bulk_result_authorization_regression.py](storage/operator_bulk_result_authorization_regression.py) | storage / core |
| [operator_connection_config_preservation_regression.py](storage/operator_connection_config_preservation_regression.py) | storage / core |
| [operator_inbox_schema_preservation_regression.py](storage/operator_inbox_schema_preservation_regression.py) | storage / core |
| [operator_job_read_authorization_regression.py](storage/operator_job_read_authorization_regression.py) | storage / core |
| [operator_restriction_schema_boundary_regression.py](storage/operator_restriction_schema_boundary_regression.py) | storage / core |
| [operator_roster_schema_boundary_regression.py](storage/operator_roster_schema_boundary_regression.py) | storage / core |
| [operator_summary_storage_boundary_regression.py](storage/operator_summary_storage_boundary_regression.py) | storage / core |
| [recovered_resource_migration_regression.py](storage/recovered_resource_migration_regression.py) | storage / core |
| [settlement_injury_catalog_failure_regression.py](storage/settlement_injury_catalog_failure_regression.py) | storage / core |
| [settlement_missing_reward_regression.py](storage/settlement_missing_reward_regression.py) | storage / core |
| [launch_feature_gate_regression.py](ui/launch_feature_gate_regression.py) | ui / core |
| [manual_activity_landscape_entry_regression.py](ui/manual_activity_landscape_entry_regression.py) | ui / core |
| [rival_combat_hp_regression.py](ui/rival_combat_hp_regression.py) | ui / core |

공용 outbox의 누락과 기존 손상·미지원 버전 구분은 [durable_outbox_branch_regression.py](storage/durable_outbox_branch_regression.py)가 검증한다. reserve/list/ack가 원문을 보존하고 정상 v1·무버전 구형 행의 저장·재로드·중복 처리를 유지하는 호스트 회귀이며 `storage / core`로 등록한다. Maker와 운영 DB 검증은 포함하지 않는다.

[account_migration_pipeline_regression.py](storage/account_migration_pipeline_regression.py)는 전체 hydrate 후 기존 도메인 순서로 migration하며 첫 실패 이후의 호출·저장 후보를 차단하는 호스트 회귀다. 원본과 Resources pin 입력 및 changed-only 수집을 확인하며 storage / core로 등록한다. Maker/운영 DB 검증은 포함하지 않는다.

[mail_stored_state_preservation_regression.py](storage/mail_stored_state_preservation_regression.py)는 개인 배송 큐 v1/v2와 우편함 구형 배열·현재 map의 읽기, 미지원 분기 거절, 미지 필드·기존 ACK·수령 영수증 보존 및 JSON 저장 후 재시도를 검증한다. 실제 mLua의 읽기·코덱·수령 경계를 사용하며 JSON/저장소는 detached 포트다. `storage / core` 회귀이며 Maker/실제 DB 검증은 포함하지 않는다.

[support_delivery_state_preservation_regression.py](storage/support_delivery_state_preservation_regression.py)는 지원 문의 알림의 발견·발송 상태 판정과 저장 원문·미지 필드 보존, 기존 구형 기본값 및 CAS/cold 재시도를 검증한다. 실제 mLua를 실행하지만 HTTP·저장·전송은 메모리 포트이며 외부 메시지는 보내지 않는다. `storage / core` 회귀로 등록한다. Maker/실제 DB 검증은 포함하지 않는다.

[monster_skill_test_support.py](exploration/monster_skill_test_support.py)는 legacy_effect_rows를 제공하는 재사용 helper이며 실행 가능한 테스트 함수·클래스가 없어 supportFiles에 분류한다. 이를 사용하는 실제 몬스터 스킬 회귀는 기존 suite에서 계속 실행한다.

- `storage/snapshot_matching_metadata_regression.py`: shared candidate metadata rejects malformed rows without rewriting stored data; legacy public rows and finite fractional expiry preserved (detached Lua; no Maker/live DB).


| 진행 복구 회귀 | 검증 범위 |
|---|---|
| [paid_popup_timeout_regression.py](ui/paid_popup_timeout_regression.py) | 프로필/에너지 유실·최초 ID/입력 유지·재진입·늦은/무효 응답·명시 재확인 |
| [content_recovery_budget_regression.py](ui/content_recovery_budget_regression.py) | 콘텐츠별 지속 무응답 조회 상한·원요청 재확인·성장 취소/ACK 방지 |

두 회귀는 실제 mLua 몸체와 명시적 UI/RPC 포트를 실행하며 Maker·실제 운영 저장/재접속 결과가 아니다. 우편/대화 회귀는 유실 후 조회 1회/기존 닫기 경로를, 성장 응답 회귀는 실패 시 완료 호출 금지를 함께 확인한다. 상점 소유권 회귀의 표시/보상 포트를 현행 계약에 맞추고 재진입 미확정 주문이 원래 ID로 재확인되는지 검사한다.

[skill_grade_cycle_regression.py](economy/skill_grade_cycle_regression.py)는 등급 카탈로그의 자기/다중 순환 거부와 정산 스킬 폴백의 방문 집합 종료를 실제 파서/선택 몸체로 검사한다. 운영 DB와 기존 동결 보상은 수정하지 않는다.


## 등록 파일 보완

기존 개별 설명을 유지하며 누락된 등록 파일명을 보완한다. 실행 범위와 우선순위의 정본은 `test_catalog.json`이며, 호스트 검증과 Maker·native DB 검증은 구분한다.

| 파일 | 실행 분류 | 보호하는 계약 |
| --- | --- | --- |
| [operator_reset_request_state_regression.py](ui/operator_reset_request_state_regression.py) | ui / core | 초기화 처리 중 입력 동결·요청 중첩 차단·실패/오래된 검토 응답 후 버튼 복원 |
| [operator_reset_pre_disconnect_regression.py](storage/operator_reset_pre_disconnect_regression.py) | storage / core | 초기화 사전 백업·성공 안내·접속 종료 순서와 실패/취소 시 종료 금지·계정 직렬화·프레임 시계 정지·퇴장 저장 경계 |
| [appearance_expansion_regression.py](ui/appearance_expansion_regression.py) | ui / core | 피부·귀·장식 선택 및 색상 그룹·기존 외형/프리셋 호환·compact 저장 왕복·무변경 페이지 검증 |
| [appearance_preset_regression.py](storage/appearance_preset_regression.py) | storage / core | 계정 외형 프리셋 3슬롯·덮어쓰기 경합·공용 외형·저장 왕복·무변경 및 추가 DB 호출 방지 |
| [creation_equipment_regression.py](economy/creation_equipment_regression.py) | economy / core | 생성·영입 Lv1 검/스태프와 공통 방어구 자동 장착·두 칸 조건·부분 지급 차단·저장 재시도 |
| [rival_loadout_matching_regression.py](exploration/rival_loadout_matching_regression.py) | exploration / core | 던전 90/100/110% 실제 AI 장비·스킬 합계와 승급 슬롯 제한·외부 소유자 DB 매칭 |
| [manual_party_projection_json_regression.py](exploration/manual_party_projection_json_regression.py) | exploration / core | 수동 탐험 소대 투영의 빈 함정·공개 노드 맵 생략으로 런 상세 JSON 인코딩 실패(LOAD_TERMINAL) 방지 |
| [rival_roster_v3_regression.py](league/rival_roster_v3_regression.py) | league / core | 리그 고정 대진 실제 소대·다이아 주력 등록 재시도·본인 제외·저장 크기 |
| [general_unique_acquisition_regression.py](lifecycle/general_unique_acquisition_regression.py) | lifecycle / core | 일반 고유스킬 차수별 독립 추첨·단일 차수 후보 확장·획득 내역 이관·장착/전승 소유권·승급 중복 지급 방지 |
| [dispatch_closed_day_regression.py](ui/dispatch_closed_day_regression.py) | ui / core | 비개방 던전 이름·요약 숨김 및 클릭 거부, 개방/일반 던전 재사용과 초기 목록 nil 처리 |
| [dispatch_stat_bar_regression.py](ui/dispatch_stat_bar_regression.py) | ui / core | 출발 편성 실제 RenderSquadPower의 실전 능력치 합계·독립 수치·막대 비율 및 빈 편성 초기화 |
| [ui_visual_recovery.test.cjs](tooling/ui_visual_recovery.test.cjs) | tooling / tool | UI 축소 회귀: 미니게임 그림·안내·표시 순서와 재생성, 상점 등급 띠, 본부 아이콘, 출발 능력치 막대, 동적 번역 71개 보존 |
| [monster_book_effect_delivery_regression.py](exploration/monster_book_effect_delivery_regression.py) | exploration / core | 106종 bookSkillId가 플레이어와 같은 스킬북 정의로 HeadlessCombatEffectLogic에 전달되는지 |
| [support_discord_regression.py](storage/support_discord_regression.py) | storage / core | Direct Discord delivery: consent scope, durable CAS retries, deduplication, native timestamp parsing, bounded diagnostics |
| [operator_account_reset_regression.py](storage/operator_account_reset_regression.py) | storage / core | 운영자 계정 초기화는 선택 영역과 의존 영역만 덮어쓰고 중복 지급 영수증·결제 원장을 보존하며, 프로필 코드 재입력·전용 권한·대기 중복·resetEpoch 경계와 공유 시장 정리를 지킴 |
| [liveops_durable_regression.py](storage/liveops_durable_regression.py) | storage / core | 영구 운영 이력·일별 활동·외부 ACK·재시작 checkpoint·실패 계정 분리·자동 보상 권한과 UNKNOWN 보존 |
| [credit_source_snapshot_regression.py](tooling/credit_source_snapshot_regression.py) | tooling / core | 검증용 복사본의 dirty/untracked 실제 바이트·Git 출처·원본 변경 분리·Lupa 의존성 보존 검사; 운영 DB·제품 소스·원본 index 변경 없음 |
| [liveops_expansion_regression.py](storage/liveops_expansion_regression.py) | storage / core | 운영 계정 탐색·사례/제한·대량 우편의 권한 재검사·민감 결과 폐기, bounded cursor/내보내기, CAS revision, 불확실 전달 비재시도·중복 step 차단·이벤트당 저장 없음 |
| [settlement_time_regression.py](economy/settlement_time_regression.py) | economy / feature | 결산 UTC 고정·일일/주간 경계·자동 중단/재개·사실 지연 전달·기간 임무의 이전 누적 실적 혼입 방지 |
| [active_run_packed_credit_regression.py](storage/active_run_packed_credit_regression.py) | storage / core | 실제 ActiveRun bounded packed 코덱의 원문 바이트 복원·4K 비용 선택·기존 v3/v4/v5 reader/rollback·손상/중첩/다른 도메인 거절·상한 raw fallback·checkpoint cold 복원; synthetic 경계 입력, native 미검증 |
| [checkpoint_decode_failure_regression.py](storage/checkpoint_decode_failure_regression.py) | storage / core | 실제 코덱·별칭 데이터의 체크포인트 해석 실패 반환, 진행/리플레이/상세 기록의 예외 차단·상태 보존·정상 재조회 |
| [manual_replay_retention_failure_regression.py](storage/manual_replay_retention_failure_regression.py) | storage / core | 수동 기록 보존 정리의 정산 commit 실패 복원·기존 한도 근접 backlog 우선 배출·거절/중복 claim 삭제 방지 |
| [champions_cross_instance_regression.py](league/champions_cross_instance_regression.py) | league / core | 1인 인스턴스의 시즌 최초 생성·공유 매칭·동시 제출·결과 조회·자동 갱신 |
| [recruit_reveal_regression.py](ui/recruit_reveal_regression.py) | ui / feature | 새 대원 계약 연출(서류봉투)의 찢기·되닫기 제스처, 열린 정도를 따르는 흰빛→구간색 빛, 보라·영웅 개봉 흔들림·섬광, 4구간(85~90 보라)·영웅 판정, 건너뛰기·대기 조건·늦은 아바타 콜백과 이적 도착 푸시, 아이템 획득 오버레이 카드 병합·정리 |
| [monster_skill_scheduler_regression.py](exploration/monster_skill_scheduler_regression.py) | exploration / core | 몬스터 지속 피해·회복 감소·저체력 패시브가 전투 틱 건너뛰기에서도 같은 시각에 처리되는지 |
| [inherited_bulwark_prevented_regression.py](exploration/inherited_bulwark_prevented_regression.py) | exploration / core | 전승 방벽의 방지 피해를 단계별로 저장하고 단일 방벽·상한·빗나감·반사 계약을 유지 |
| [rival_defeat_recovery_regression.py](exploration/rival_defeat_recovery_regression.py) | exploration / feature | 패배 라이벌의 안전 후퇴·회복 우선 및 재조우 후퇴 |
| [ui_touch_target_repair.test.cjs](tooling/ui_touch_target_repair.test.cjs) | tooling / tool | UI_QA 검토된 터치 보수: 비터치 실패 0·잔여 한도·대상 유효88·기준선 대비 기하만 변경·신규 형제 겹침 0·멱등 |
| [presentation_copy_references.test.cjs](tooling/presentation_copy_references.test.cjs) | tooling / tool | PRESENTATION_COPY_ORPHAN 참조 판정: 문구 헬퍼 접두사의 리터럴·리터럴 선택 인자만 참조로 인정, 계산 인자·카탈로그 미경유 헬퍼는 불인정 |
| [ui_touch_hit_area.test.cjs](tooling/ui_touch_hit_area.test.cjs) | tooling / tool | UI_QA 투명 TouchArea 히트영역: 대상 유효88·디텍터 유사물 거부·TouchArea 추가 외 불변·멱등·다른 컨트롤 탭 가로채기 0·잔여 한도 |
| [squad_approach_facing_regression.py](ui/squad_approach_facing_regression.py) | ui / feature | 라이벌 조우 접근의 양 팀 바라보기·중간 이동·도착 자세·외모 지연 로드 회귀 |
| [notification_badge_cache_regression.py](ui/notification_badge_cache_regression.py) | ui / core | 이벤트·공지 신규/수정/확인 및 우편 저장 후 push, 늦은 응답 거절, 열린 게시판 캐시 갱신, 기존 DB 조회 주기·호출량 보존 |
| [support_case_collect_regression.py](ui/support_case_collect_regression.py) | ui / feature | 문의 자동 조립의 완성본 노출·순서/토큰 혼합·상한·파싱 실패 |
| [support_case_transport_regression.py](storage/support_case_transport_regression.py) | storage / feature | 실제 mLua 전송 코덱과 PC 수신의 권한·재시도·누락/충돌·재시작·커서 회귀 |
| [support_full_logs_regression.py](storage/support_full_logs_regression.py) | storage / feature | 500개 상세 로그 전체 업로드·128개 서버 기록·원자 저장·재시도·누락/충돌 거부 |
| [equipment_reservation_runtime_regression.py](exploration/equipment_reservation_runtime_regression.py) | exploration / feature | 출정 장비 RAM 예약의 캡처·공개·인계·정산 및 포기 후 해제 |
| [equipment_exploration_reservation_regression.py](economy/equipment_exploration_reservation_regression.py) | economy / feature | 탐험 장비 예약 중 장착·교환 양방향 거절과 영수증 재시도 |
| [farming_trap_consumption_regression.py](exploration/farming_trap_consumption_regression.py) | exploration / feature | 채집 함정 발동과 자원 보상·피해 적용의 회귀 검증 |
| [rival_ambush_combat_producer_regression.py](exploration/rival_ambush_combat_producer_regression.py) | exploration / feature | 라이벌 기습 보너스의 스냅샷 전달·재시도·후속 전투 소거 |
| [conditional_skill_effect_regression.py](exploration/conditional_skill_effect_regression.py) | exploration / feature | 조건부 스킬 효과의 공격·방어 적용 범위와 카탈로그 계약 |
| [tuning_line_exceptions.test.cjs](tooling/tuning_line_exceptions.test.cjs) | tooling / tool | 정확한 숫자 위치 예외·원문 변경/미사용 등록 실패·J6~J8 등록 금지·신규 파일 감지 |
| [boss_skill_expansion_regression.py](exploration/boss_skill_expansion_regression.py) | exploration / feature | Merged monster skill v2 and replay compatibility regression |
| [monster_execute_rival_regression.py](exploration/monster_execute_rival_regression.py) | exploration / feature | Verify EXECUTE target classes and fallback damage against combat-produced rival, elite, boss, and party units |
| [monster_skill_v2_mana_regression.py](exploration/monster_skill_v2_mana_regression.py) | exploration / feature | Merged monster skill v2 and replay compatibility regression |
| [basic_attack_projectile_regression.py](exploration/basic_attack_projectile_regression.py) | exploration / feature | Merged monster skill v2 and replay compatibility regression |
| [operator_workspace_result_regression.py](ui/operator_workspace_result_regression.py) | ui / feature | Merged monster skill v2 and replay compatibility regression |
| [skill_showcase_board_regression.py](ui/skill_showcase_board_regression.py) | ui / feature | Merged monster skill v2 and replay compatibility regression |
| [life_spring_regression.py](exploration/life_spring_regression.py) | exploration / core | 생명의 샘 고정 70/30·전원 HP/부상 회복·30% 즉시 피해·50틱 저주·정산 후속 부상 호스트 회귀 |
| [fifth_slot_unique_regression.py](lifecycle/fifth_slot_unique_regression.py) | lifecycle / feature | Owned unique selection in slot five, reset, locks, mixed UI dispatch and atomic refund |
| [ultimate_grade_slot_rule_regression.py](lifecycle/ultimate_grade_slot_rule_regression.py) | lifecycle / feature | 궁극=ULTIMATE 등급(액티브·패시브) 5번 슬롯 전용·전승 불가, 일반~전설 1~4번 종류 규칙·5번 공용, 전승/추가 고유 5번, 최상급 보스 추가 스킬 풀 회귀 |
| [fifth_slot_unique_combat_regression.py](exploration/fifth_slot_unique_combat_regression.py) | exploration / feature | Fifth-stage slot unique effects, shared MP and detached mastery scaling |
| [skill_icons.test.cjs](tooling/skill_icons.test.cjs) | tooling / tool | 애니메이션 미리보기 아이콘 재도입 거부·32px 정적 원본·D3vBO 그룹·PNG 해시 검증 |
| [appearance_async_regression.py](ui/appearance_async_regression.py) | ui / core | 외형 미리보기 지연·유료 중복 차감 방지·고정 거래 재확인·구매 응답 상관관계 |
| [native_localization_regression.py](ui/native_localization_regression.py) | ui / core | MSW 언어 소유권·포맷 인수·정적 키 덮어쓰기 방지 |
| [native_ui_localization.test.cjs](tooling/native_ui_localization.test.cjs) | tooling / core | 네이티브 키·자동번역·입력 안내와 사용자 입력 분리·동적 쓰기 분류 |
| [placement_drag_facing_regression.py](exploration/placement_drag_facing_regression.py) | exploration / feature | 전투배치 적 터치 영역이 보드를 덮지 않고, 아군 우측·상대 좌측 방향으로 생성 |
| [shared_boss_defeat_receipt_regression.py](exploration/shared_boss_defeat_receipt_regression.py) | exploration / core | 공유 보스 참가·격파 영수증의 실제 도메인 호출 경로 |
| [forced_activity_relocation_regression.py](exploration/forced_activity_relocation_regression.py) | exploration / core | 강제 위치 변경 시 대기 활동과 본인 노드 점유만 해제하고 늦은 결과를 거절 |
| [alliance_mission_week_retry_regression.py](economy/alliance_mission_week_retry_regression.py) | economy / core | 동맹 주간 임무 처리의 재시도와 주 경계 영수증 보존 |
| [eroded_port_escape_candidates_regression.py](exploration/eroded_port_escape_candidates_regression.py) | exploration / core | 침식된 포트의 자동 탈출 후보 제외와 NPC 경로 경계 검증 |
| [mana_stone_drop_regression.py](exploration/mana_stone_drop_regression.py) | exploration / core | 마나석 드롭은 몬스터 등급과 엘리트 노드 등급을 구분하고 동일 종의 확률표 및 반복 전투 보정을 지킴 |
| [fact_outbox_payload_boundary_regression.py](economy/fact_outbox_payload_boundary_regression.py) | economy / core | Outbox compatibility must validate before legacy normalization/publication. |
| [market_npc_catalog_regression.py](economy/market_npc_catalog_regression.py) | economy / core | NPC catalog integer admission precedes publication and native generator calls. |
| [market_stored_state_regression.py](economy/market_stored_state_regression.py) | economy / core | Market raw aggregate admission must precede domain repair and any CAS. |
| [objective_progress_payload_boundary_regression.py](economy/objective_progress_payload_boundary_regression.py) | economy / core | Shared quest/achievement compatibility, using synthetic shipped V1 shapes. |
| [paid_random_composition_regression.py](economy/paid_random_composition_regression.py) | economy / core | Actual server composition, policy callback and client notification; native ports only. |
| [shop_ack_delivery_receipt_regression.py](economy/shop_ack_delivery_receipt_regression.py) | economy / core | Current shop application/Resources/UoW/CAS with explicit host storage ports. |
| [frozen_layout_topology_regression.py](exploration/frozen_layout_topology_regression.py) | exploration / core | Authored frozen graph validation and publication preflight; JSON/copy are host ports. |
| [replay_generation_lifetime_regression.py](exploration/replay_generation_lifetime_regression.py) | exploration / core | A suspended cue publisher must never advance a replacement replay. |
| [diamond_marker_shape_regression.py](league/diamond_marker_shape_regression.py) | league / core | Stored Diamond markers share one exact membership shape at every consumer. |
| [league_projection_execspace_regression.py](league/league_projection_execspace_regression.py) | league / core | Keep League score normalization on its server-owned settlement boundary. |
| [league_ticket_cycle_regression.py](league/league_ticket_cycle_regression.py) | league / core | Free-grant cadence must not reset already-current paid recharge history. |
| [diagnostic_bucket_capacity_regression.py](storage/diagnostic_bucket_capacity_regression.py) | storage / core | Authored metric bucket admission/reuse; no native storage or live account access. |
| [inventory_boolean_receipt_preservation_regression.py](storage/inventory_boolean_receipt_preservation_regression.py) | storage / core | Preserve Inventory boolean-once receipts through admission, publication and reload. |
| [operator_asset_mutation_plan_regression.py](storage/operator_asset_mutation_plan_regression.py) | storage / core | Authored detached-copy asset evaluation/apply contract; no account or native storage access. |
| [operator_job_envelope_boundary_regression.py](storage/operator_job_envelope_boundary_regression.py) | storage / core | One supported operation envelope must govern reads, creates and transitions. |
| [operator_presenter_unknown_balance_regression.py](storage/operator_presenter_unknown_balance_regression.py) | storage / core | Actual summary/public-row/text pipeline preserves unknown versus stored zero; no UI runtime. |
| [operator_reclaim_access_snapshot_regression.py](storage/operator_reclaim_access_snapshot_regression.py) | storage / core | One reclaim/restore permission snapshot; authored effects use isolated restore ports. |
| [operator_recovery_inbox_contract_regression.py](storage/operator_recovery_inbox_contract_regression.py) | storage / core | Login/hint recovery must consume the same validated released inbox contract. |
| [operator_reset_scope_input_regression.py](storage/operator_reset_scope_input_regression.py) | storage / core | Authored reset scope normalization and preview rejection; synthetic data, no live IO. |
| [operator_restore_receipt_shape_regression.py](storage/operator_restore_receipt_shape_regression.py) | storage / core | Authored restore receipt consumers; native decoding/storage are explicit synthetic ports. |
| [player_core_revision_regression.py](storage/player_core_revision_regression.py) | storage / core | Core admission/profile publication preserve receipts and exact revisions. |
| [player_settings_preservation_regression.py](storage/player_settings_preservation_regression.py) | storage / core | Settings commands edit owned fields while preserving released extensions. |
| [retired_season_entitlement_preservation_regression.py](storage/retired_season_entitlement_preservation_regression.py) | storage / core | Retired season ownership survives entitlement normalization and Resources I/O. |
| [shared_catalog_load_contract_regression.py](storage/shared_catalog_load_contract_regression.py) | storage / core | Manifest lookup and aggregate reload must report the selected operation. |
| [validation_result_execspace_regression.py](storage/validation_result_execspace_regression.py) | storage / core | Execute authored validation bodies; model ExecSpace suppression, not Maker dispatch. |
| [avatar_motion_contract_regression.test.cjs](tooling/avatar_motion_contract_regression.test.cjs) | tooling / core | Preserve authored avatar cadence delegation and reject five missing-cleanup/source mutations |
| [harness_source_inventory_regression.py](tooling/harness_source_inventory_regression.py) | tooling / core | Exercise authored harness discovery/compiler bodies without world setup or native IO. |
| [ui_execspace_contract.test.cjs](tooling/ui_execspace_contract.test.cjs) | tooling / core | Allow global UI client RPC while rejecting component/server/lifecycle/handler boundaries and lexical spoofing; static host scanner only |
| [engraving_inheritance_confirmation_regression.py](ui/engraving_inheritance_confirmation_regression.py) | ui / core | Authored dialog-to-inheritance version contract; fake RPC/UI, no Maker or live IO. |
| [impact_generation_lifetime_regression.py](ui/impact_generation_lifetime_regression.py) | ui / core | Actual impact methods with explicit native-yield and presentation-output ports. |
| [motion_preset_catalog_boundary_regression.py](ui/motion_preset_catalog_boundary_regression.py) | ui / core | Exercise authored motion CSV loading and override validation without Maker. |
| [presentation_scalar_catalog_boundary_regression.py](ui/presentation_scalar_catalog_boundary_regression.py) | ui / core | Validate presentation scalar publication against actual CSV string cells. |
| [scout_skill_odds_viewport_regression.py](ui/scout_skill_odds_viewport_regression.py) | ui / core | Actual scout-card viewport fit stays within bounds and does not compound scaling. |
| [ui_transition_immediate_cancel_regression.py](ui/ui_transition_immediate_cancel_regression.py) | ui / core | Immediate transition cleanup remains usable when presentation cancellation fails. |

`tooling/ui_widget_role_contract.test.cjs`? ?? ????? recycler?scrollbar? ?? helper? UISHELL ??, ?? ???helper ??? ? ?? COMPONENT??? ?? ?? ??? ????. ??? Component ??? ?? ??? ?? ??? ????. `economy/paid_random_composition_regression.py`? 4? ??? ?? ??? ????? ??? ?? ????? ????? ? callback? ??? ?? composition root? ????? ?? ??? ????. ?? ?? ??? ?? ???? ????, ??? ??? Maker/RPC ????? DB ?? ?? ?? ?? ??? ??? ???.

| [ui_widget_role_contract.test.cjs](tooling/ui_widget_role_contract.test.cjs) | tooling / core | ????? recycler ????? ?????? COMPONENT ? ?? ?? ?? ?? |
