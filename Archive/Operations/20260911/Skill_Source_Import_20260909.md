> 2026-09-11 보관: 날짜별 작업·검증 기록을 현행 지침에서 분리했다. **지시문 재실행 금지.** 아래 구현·수치·완료 여부는 작성 당시 기록이며 현재 계약은 [현행 정본](../../../Docs/Asset_Management_Guide.md)을 따른다. 보관 자체는 남은 문제의 해결을 뜻하지 않는다. 미결 검증은 [Private Release 매트릭스](../../../Docs/Operations/Private_Release_Verification.md), 구조·감사 미결은 [아키텍처 감사 보고서](../../../Docs/Architecture_Audit_Report.md)에서 관리한다.

# 스킬 원본 테이블 수집 결과 — 2026-09-09

출처: [메이플랜드 스킬트리](https://xn--o80b01o9mlw3kdzc.com/skill). 페이지가 사용하는 `/api/skills_tree/{직업군}`에서 5개 직업군 전체를 읽었다. 전사 102, 도적 56, 궁수 56, 마법사 85, 해적 58행이다. 공통 스킬도 직업 분기별 행을 유지했다.



## 원본 스킬트리 카탈로그 (2026-09-09)

- `SkillSourceData.csv`: 전사·도적·궁수·마법사·해적 12개 직업 분기, 스킬트리 357행. 원본 이름·ID·최대 레벨·레벨별 수치를 보존한다. 숫자 ID가 없는 원본 5행은 빈 ID와 안정적인 로컬 키를 사용한다.
- `SkillSourceVisualData.csv`: 스킬별 리소스 패키지·아이콘 RUID·이름/ID 일치 상태·애니메이션 확보 상태 357행.
- `SkillSourceAnimationData.csv`: 찾은 패키지의 모든 animationclip 역할/변형 694행, 고유 RUID 501개.
- `SkillSourceCatalogLogic`이 세 테이블의 PK/FK와 상태를 검사하고 `Get`, `GetAll`, `GetAnimations`로 복사본을 반환한다. `ProjectReadinessLogic`에서 로드를 확인한다. 서버·클라이언트 조회가 가능하다.
- 기존 전투용 `SkillCatalogData` 57행과 분리된 참고 카탈로그다. 이름 또는 ID가 다른 리소스 후보는 자동으로 전투 스킬에 연결하지 않는다. 미확인 140행, 패키지 내 클립 없음 41행을 명시한다.
- 상세 결과와 재검토 대상: `Archive/Operations/20260911/Skill_Source_Import_20260909.md`. 데이터 회귀 검증: `node tools/msw/audit_skill_sources.cjs`.

### 리소스 판정

동일 숫자 ID와 이름 일치 45행, 동일 ID지만 이름 변경 45행, 이름 일치지만 ID가 다른 후보 127행, 미확인 140행이다. MSW 리소스는 현재 버전일 수 있으므로 원본 구버전 스킬과 같은 동작이라는 보장은 없다. 원본 숫자 ID가 없는 새크리파이스·씰(두 분기)·아이스데몬·스내치는 임의 ID를 만들지 않았다. 원본 레벨 수치의 누락도 보정하지 않았다. 설명 본문은 복제하지 않고 레벨별 사실 수치를 저장했다.

### 검증

Maker 빌드 오류 0건. 서버 조회 357행/5직업군/12분기와 복사본 격리를 확인했다. 클라이언트 `LoadAnimationClipAndWait`로 고유 클립 501개를 전수 로드: 실패 0개 (`SKILL_ANIMATION_LOAD_PASS uniqueClips=501 references=694`). RUID 참조를 저장한 것이며 바이너리 애니메이션 파일을 별도로 내려받은 것은 아니다.

### 재검토 대상

| 키 | 스킬 | 리소스 판정 | 애니메이션 상태 | 패키지 |
|---|---|---|---|---|
| dark_knight:1000000 | HP회복량향상 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| dark_knight:1000001 | HP증가량향상 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| dark_knight:1000002 | 인듀어 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/111.img/skill/1110011 |
| dark_knight:1001003 | 아이언바디 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/100.img/skill/1000003 |
| dark_knight:1001004 | 파워스트라이크 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/800033.img/skill/80003316 |
| dark_knight:1300000 | 스피어 마스터리 | ID_MATCH_NAME_CHANGED | NO_ANIMATION_IN_PACK | skill/130.img/skill/1300000 |
| dark_knight:1300001 | 폴암 마스터리 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| dark_knight:1301004 | 스피어 부스터 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/130.img/skill/1301004 |
| dark_knight:1301005 | 폴암 부스터 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| dark_knight:1300002 | 파이널어택:창 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/130.img/skill/1300002 |
| dark_knight:1300003 | 파이널어택:폴암 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| dark_knight:1301006 | 아이언 월 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/130.img/skill/1301006 |
| dark_knight:1301007 | 하이퍼 바디 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/000.img/skill/0008003 |
| dark_knight:1310000 | 엘리먼트레지스턴스 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| dark_knight:1311001 | 스피어 버스터 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/800032.img/skill/80003291 |
| dark_knight:1311002 | 폴암 버스터 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| dark_knight:1311003 | 드래곤 쓰레셔:창 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| dark_knight:1311004 | 드래곤 쓰레셔:폴암 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| dark_knight:1311006 | 드래곤 로어 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/800032.img/skill/80003289 |
| dark_knight:ref_d0ff86758941 | 새크리파이스 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| dark_knight:1311007 | 파워 크래쉬 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| dark_knight:1311008 | 드래곤 블러드 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| dark_knight:1321000 | 메이플 용사 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/3112.img/skill/31121004 |
| dark_knight:1321010 | 용사의 의지 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/2312.img/skill/23121008 |
| dark_knight:1321001 | 몬스터 마그넷 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| dark_knight:1321002 | 스탠스 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/120.img/skill/1200016 |
| dark_knight:1320005 | 아킬레스 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/121.img/skill/1210015 |
| dark_knight:1321003 | 돌진 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/800035.img/skill/80003532 |
| dark_knight:1320006 | 버서크 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| dark_knight:1321007 | 비홀더 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/130.img/skill/1301013 |
| dark_knight:1320008 | 비홀더스 힐링 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| dark_knight:1320009 | 비홀더스 버프 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/131.img/skill/1310016 |
| paladin:1000000 | HP회복량향상 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| paladin:1000001 | HP증가량향상 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| paladin:1000002 | 인듀어 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/111.img/skill/1110011 |
| paladin:1001003 | 아이언바디 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/100.img/skill/1000003 |
| paladin:1001004 | 파워스트라이크 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/800033.img/skill/80003316 |
| paladin:1200000 | 소드 마스터리 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/1110.img/skill/11100025 |
| paladin:1200001 | 메이스 마스터리 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| paladin:1200002 | 파이널어택:검 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/120.img/skill/1200002 |
| paladin:1200003 | 파이널어택:둔기 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| paladin:1201004 | 소드 부스터 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| paladin:1201005 | 메이스 부스터 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| paladin:1201006 | 위협 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| paladin:1201007 | 파워가드 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/800033.img/skill/80003317 |
| paladin:1210000 | MP회복력향상팔라딘 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| paladin:1210001 | 쉴드 마스터리 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/121.img/skill/1210001 |
| paladin:1211002 | 차지 블로우 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| paladin:1211003 | 플레임 차지:검 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| paladin:1211004 | 파이어 차지:둔기 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| paladin:1211005 | 블리자드 차지:검 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| paladin:1211006 | 아이스 차지:둔기 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| paladin:1211007 | 선더 차지:검 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| paladin:1211008 | 라이트닝 차지:둔기 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/121.img/skill/1211008 |
| paladin:1211009 | 매직 크래쉬 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/1111.img/skill/11111008 |
| paladin:1221000 | 메이플 용사 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/3112.img/skill/31121004 |
| paladin:1221012 | 용사의 의지 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/2312.img/skill/23121008 |
| paladin:1221001 | 몬스터 마그넷 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| paladin:1221002 | 스탠스 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/120.img/skill/1200016 |
| paladin:1220005 | 아킬레스 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/121.img/skill/1210015 |
| paladin:1221007 | 돌진 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/800035.img/skill/80003532 |
| paladin:1220006 | 블로킹 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| paladin:1221003 | 홀리 차지:검 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| paladin:1221004 | 디바인 차지:둔기 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/122.img/skill/1221004 |
| paladin:1220010 | 어드밴스드 차지 | ID_MATCH_NAME_CHANGED | NO_ANIMATION_IN_PACK | skill/122.img/skill/1220010 |
| hero:1000000 | HP회복량향상 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| hero:1000001 | HP증가량향상 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| hero:1000002 | 인듀어 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/111.img/skill/1110011 |
| hero:1001003 | 아이언바디 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/100.img/skill/1000003 |
| hero:1001004 | 파워스트라이크 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/800033.img/skill/80003316 |
| hero:1100000 | 소드 마스터리 | ID_MATCH_NAME_CHANGED | NO_ANIMATION_IN_PACK | skill/110.img/skill/1100000 |
| hero:1100001 | 엑스 마스터리 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| hero:1100002 | 파이널어택:검 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/110.img/skill/1100002 |
| hero:1100003 | 파이널어택:도끼 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| hero:1101004 | 소드 부스터 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/110.img/skill/1101004 |
| hero:1101005 | 엑스 부스터 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| hero:1101006 | 분노 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/110.img/skill/1101006 |
| hero:1101007 | 파워가드 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/800033.img/skill/80003317 |
| hero:1110000 | MP회복력향상 | ID_MATCH_NAME_CHANGED | NO_ANIMATION_IN_PACK | skill/111.img/skill/1110000 |
| hero:1110001 | 쉴드 마스터리 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/121.img/skill/1210001 |
| hero:1111002 | 콤보 어택 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/1111.img/skill/11111001 |
| hero:1111003 | 패닉:검 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/111.img/skill/1111003 |
| hero:1111004 | 패닉:도끼 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| hero:1111005 | 코마:검 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| hero:1111006 | 코마:도끼 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| hero:1111007 | 아머 크래쉬 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| hero:1111008 | 샤우트 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/111.img/skill/1111008 |
| hero:1121001 | 몬스터 마그넷 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| hero:1121002 | 스탠스 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/112.img/skill/1120014 |
| hero:1120004 | 아킬레스 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/121.img/skill/1210015 |
| hero:1121006 | 돌진 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/800035.img/skill/80003532 |
| hero:1120005 | 블로킹 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| hero:1121008 | 브랜디쉬 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/112.img/skill/1121008 |
| night_lord:4000000 | 님블 바디 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| night_lord:4000001 | 킨 아이즈 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| night_lord:4001002 | 디스오더 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| night_lord:4001003 | 다크 사이트 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/424.img/skill/4241005 |
| night_lord:4001334 | 더블 스텝 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/400.img/skill/4001334 |
| night_lord:4100000 | 자벨린 마스터리 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/1410.img/skill/14100000 |
| night_lord:4100001 | 크리티컬 스로우 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/1300.img/skill/13000000 |
| night_lord:4100002 | 인듀어 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/111.img/skill/1110011 |
| night_lord:4101003 | 자벨린 부스터 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/410.img/skill/4101003 |
| night_lord:4101004 | 헤이스트 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/000.img/skill/0008000 |
| night_lord:4101005 | 드레인 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/2110.img/skill/21101005 |
| night_lord:4110000 | 알케미스트 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| night_lord:4111001 | 메소 업 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| night_lord:4111003 | 쉐도우 웹 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| night_lord:4111004 | 쉐도우 메소 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| night_lord:4111005 | 어벤져 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/800033.img/skill/80003327 |
| night_lord:4111006 | 플래시 점프 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/400.img/skill/4001014 |
| night_lord:4121000 | 메이플 용사 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/3112.img/skill/31121004 |
| night_lord:4121009 | 용사의 의지 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/2312.img/skill/23121008 |
| night_lord:4121003 | 쇼다운 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| night_lord:4121004 | 닌자 앰부쉬 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| night_lord:4120005 | 베놈 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/421.img/skill/4210010 |
| night_lord:4121006 | 스피릿 자벨린 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| night_lord:4121007 | 트리플 스로우 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/1410.img/skill/14101021 |
| night_lord:4121008 | 닌자 스톰 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| shadower:4000000 | 님블 바디 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| shadower:4000001 | 킨 아이즈 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| shadower:4001002 | 디스오더 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| shadower:4001003 | 다크 사이트 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/424.img/skill/4241005 |
| shadower:4001334 | 더블 스텝 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/400.img/skill/4001334 |
| shadower:4200000 | 대거 마스터리 | ID_MATCH_NAME_CHANGED | NO_ANIMATION_IN_PACK | skill/420.img/skill/4200000 |
| shadower:4200001 | 인듀어 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/111.img/skill/1110011 |
| shadower:4201002 | 대거 부스터 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/420.img/skill/4201002 |
| shadower:4201003 | 헤이스트 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/000.img/skill/0008000 |
| shadower:4201005 | 새비지 블로우 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/40000.img/skill/400004108 |
| shadower:4201004 | 스틸 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/420.img/skill/4201017 |
| shadower:4210000 | 쉴드 마스터리 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/121.img/skill/1210001 |
| shadower:4211001 | 챠크라 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| shadower:4211002 | 어썰터 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| shadower:4211003 | 픽파킷 | EXACT_ID | NO_ANIMATION_IN_PACK | skill/421.img/skill/4211003 |
| shadower:4211004 | 시브즈 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| shadower:4211005 | 메소 가드 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| shadower:4211006 | 메소 익스플로전 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| shadower:4221000 | 메이플 용사 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/3112.img/skill/31121004 |
| shadower:4221008 | 용사의 의지 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/2312.img/skill/23121008 |
| shadower:4220002 | 페이크 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/412.img/skill/4120002 |
| shadower:4221003 | 쇼다운 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| shadower:4221004 | 닌자 앰부쉬 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| shadower:4220005 | 베놈 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/421.img/skill/4210010 |
| shadower:4221001 | 암살 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/422.img/skill/4221016 |
| shadower:4221007 | 부메랑 스텝 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| bowmaster:3000000 | 아마존의 축복 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| bowmaster:3000001 | 크리티컬 샷 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/1300.img/skill/13000000 |
| bowmaster:3000002 | 아마존의 눈 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| bowmaster:3001003 | 포커스 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| bowmaster:3001005 | 더블 샷 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/3300.img/skill/33001105 |
| bowmaster:3100000 | 보우 마스터리 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/1310.img/skill/13100000 |
| bowmaster:3101003 | 파워 넉백 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| bowmaster:3101004 | 소울 에로우:활 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/310.img/skill/3101004 |
| bowmaster:3101002 | 보우 부스터 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| bowmaster:3101005 | 에로우 봄 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/310.img/skill/3101005 |
| bowmaster:3110000 | 쓰러스트 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| bowmaster:3110001 | 모탈 블로우 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/800033.img/skill/80003301 |
| bowmaster:3111002 | 퍼펫 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| bowmaster:3111006 | 스트레이프 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/800032.img/skill/80003299 |
| bowmaster:3111004 | 에로우 레인 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/800033.img/skill/80003326 |
| bowmaster:3111003 | 파이어 샷 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/311.img/skill/3111003 |
| bowmaster:3111005 | 실버 호크 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/311.img/skill/3111005 |
| bowmaster:3121000 | 메이플 용사 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/3112.img/skill/31121004 |
| bowmaster:3121009 | 용사의 의지 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/2312.img/skill/23121008 |
| bowmaster:3120005 | 보우 엑스퍼트 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/1311.img/skill/13110003 |
| bowmaster:3121003 | 드래곤 펄스 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| bowmaster:3121002 | 샤프 아이즈 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/1312.img/skill/13121005 |
| bowmaster:3121006 | 피닉스 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/311.img/skill/3111005 |
| bowmaster:3121004 | 폭풍의 시 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/1311.img/skill/13111002 |
| bowmaster:3121008 | 집중 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| bowmaster:3121007 | 햄스트링 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| marksman:3000000 | 아마존의 축복 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| marksman:3000001 | 크리티컬 샷 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/1300.img/skill/13000000 |
| marksman:3000002 | 아마존의 눈 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| marksman:3001003 | 포커스 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| marksman:3001005 | 더블 샷 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/3300.img/skill/33001105 |
| marksman:3200000 | 크로스보우 마스터리 | EXACT_ID | NO_ANIMATION_IN_PACK | skill/320.img/skill/3200000 |
| marksman:3201003 | 파워 넉백 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| marksman:3201004 | 소울 에로우:석궁 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/310.img/skill/3100011 |
| marksman:3201002 | 크로스보우 부스터 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/320.img/skill/3201002 |
| marksman:3201005 | 아이언 에로우 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/320.img/skill/3201005 |
| marksman:3210000 | 쓰러스트 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| marksman:3210001 | 모탈 블로우 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/800033.img/skill/80003301 |
| marksman:3211002 | 퍼펫 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| marksman:3211006 | 스트레이프 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/800032.img/skill/80003299 |
| marksman:3211004 | 에로우 이럽션 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| marksman:3211003 | 아이스 샷 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| marksman:3211005 | 골든 이글 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/321.img/skill/3211005 |
| marksman:3221000 | 메이플 용사 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/3112.img/skill/31121004 |
| marksman:3221008 | 용사의 의지 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/2312.img/skill/23121008 |
| marksman:3220004 | 크로스보우 엑스퍼트 | EXACT_ID | NO_ANIMATION_IN_PACK | skill/322.img/skill/3220004 |
| marksman:3221003 | 드래곤 펄스 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| marksman:3221002 | 샤프 아이즈 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/1312.img/skill/13121005 |
| marksman:3221005 | 프리져 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/321.img/skill/3211005 |
| marksman:3221001 | 피어싱 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/320.img/skill/3201011 |
| marksman:3221006 | 블라인드 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| bishop:2000000 | MP회복량향상 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| bishop:2000001 | MP증가량향상 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| bishop:2001003 | 매직 아머 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/200.img/skill/2000010 |
| bishop:2001004 | 에너지 볼트 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/200.img/skill/2001008 |
| bishop:2001005 | 매직 클로 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/800032.img/skill/80003294 |
| bishop:2300000 | MP 이터 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/210.img/skill/2100000 |
| bishop:2301003 | 인빈서블 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/230.img/skill/2300003 |
| bishop:2301001 | 텔레포트 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/2200.img/skill/22001011 |
| bishop:2310000 | 엘리먼트 레지스턴스 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| bishop:2311005 | 둠 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/800032.img/skill/80003297 |
| bishop:2311006 | 서먼 드래곤 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| bishop:2321000 | 메이플 용사 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/3112.img/skill/31121004 |
| bishop:2321009 | 용사의 의지 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/2312.img/skill/23121008 |
| bishop:2321002 | 마나 리플렉션 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| bishop:2321004 | 인피니티 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/212.img/skill/2121004 |
| bishop:2321005 | 홀리실드 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/232.img/skill/2321005 |
| bishop:2321006 | 리저렉션 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/232.img/skill/2321006 |
| bishop:2321007 | 엔젤레이 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/232.img/skill/2321007 |
| fire_poison:2000000 | MP회복량향상 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| fire_poison:2000001 | MP증가량향상 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| fire_poison:2001003 | 매직 아머 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/200.img/skill/2000010 |
| fire_poison:2001004 | 에너지 볼트 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/200.img/skill/2001008 |
| fire_poison:2001005 | 매직 클로 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/800032.img/skill/80003294 |
| fire_poison:2101002 | 텔레포트 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/2200.img/skill/22001011 |
| fire_poison:2101003 | 슬로우 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/800010.img/skill/80001091 |
| fire_poison:2101004 | 파이어 애로우 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/210.img/skill/2101004 |
| fire_poison:2110000 | 파셜 레지스턴스 | ID_MATCH_NAME_CHANGED | NO_ANIMATION_IN_PACK | skill/211.img/skill/2110000 |
| fire_poison:2110001 | 엘리먼트엠플리피케이션 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| fire_poison:ref_abe13c0719fc | 씰 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| fire_poison:2111005 | 매직 부스터 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| fire_poison:2111006 | 매직 컴포지션 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| fire_poison:2121000 | 메이플 용사 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/3112.img/skill/31121004 |
| fire_poison:2121008 | 용사의 의지 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/2312.img/skill/23121008 |
| fire_poison:2121001 | 빅뱅 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/232.img/skill/2321001 |
| fire_poison:2121002 | 마나 리플렉션 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| fire_poison:2121003 | 파이어 데몬 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/212.img/skill/2121003 |
| fire_poison:2121005 | 엘퀴네스 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/212.img/skill/2121005 |
| fire_poison:2121006 | 페럴라이즈 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/212.img/skill/2121006 |
| ice_lightning:2000000 | MP회복량향상 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| ice_lightning:2000001 | MP증가량향상 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| ice_lightning:2001003 | 매직 아머 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/200.img/skill/2000010 |
| ice_lightning:2001004 | 에너지 볼트 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/200.img/skill/2001008 |
| ice_lightning:2001005 | 매직 클로 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/800032.img/skill/80003294 |
| ice_lightning:2200000 | MP 이터 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/210.img/skill/2100000 |
| ice_lightning:2201002 | 텔레포트 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/2200.img/skill/22001011 |
| ice_lightning:2201003 | 슬로우 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/800010.img/skill/80001091 |
| ice_lightning:2201004 | 콜드 빔 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/220.img/skill/2201008 |
| ice_lightning:2201005 | 선더 볼트 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/220.img/skill/2201005 |
| ice_lightning:2210000 | 파셜 레지스턴스 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/221.img/skill/2210000 |
| ice_lightning:2210001 | 엘리먼트엠플리피케이션 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| ice_lightning:ref_ca64e82a1401 | 씰 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| ice_lightning:2211005 | 매직 부스터 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| ice_lightning:2211003 | 썬더 스피어 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/221.img/skill/2211011 |
| ice_lightning:2211006 | 매직 컴포지션 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| ice_lightning:2221000 | 메이플 용사 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/3112.img/skill/31121004 |
| ice_lightning:2221008 | 용사의 의지 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/2312.img/skill/23121008 |
| ice_lightning:2221001 | 빅뱅 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/232.img/skill/2321001 |
| ice_lightning:2221002 | 마나 리플렉션 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| ice_lightning:2221004 | 인피니티 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/212.img/skill/2121004 |
| ice_lightning:ref_affd1be1c168 | 아이스 데몬 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/800033.img/skill/80003322 |
| ice_lightning:2221005 | 이프리트 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/222.img/skill/2221005 |
| ice_lightning:2221006 | 체인 라이트닝 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/222.img/skill/2221006 |
| ice_lightning:2221007 | 블리자드 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/222.img/skill/2221007 |
| buccaneer:5000000 | 퀵모션 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| buccaneer:5001001 | 스트레이트 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| buccaneer:5001002 | 써머솔트 킥 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/40000.img/skill/400004134 |
| buccaneer:5001003 | 더블 파이어 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/40000.img/skill/400004135 |
| buccaneer:5001005 | 대쉬 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/1500.img/skill/15001003 |
| buccaneer:5100000 | HP증가량 향상 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| buccaneer:5100001 | 너클 마스터리 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/1510.img/skill/15100001 |
| buccaneer:5101006 | 너클 부스터 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/510.img/skill/5101006 |
| buccaneer:5101002 | 백스핀 블로우 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| buccaneer:5101003 | 더블 어퍼 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| buccaneer:5101004 | 스크류 펀치 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/40000.img/skill/400004139 |
| buccaneer:5101005 | MP 리커버리 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| buccaneer:5101007 | 오크통 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| buccaneer:5110000 | 스턴 마스터리 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| buccaneer:5110001 | 에너지 차지 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| buccaneer:5111002 | 에너지 버스터 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| buccaneer:5111004 | 에너지 드레인 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| buccaneer:5111005 | 트랜스폼 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| buccaneer:5111006 | 쇼크웨이브 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/1510.img/skill/15101010 |
| buccaneer:5121000 | 메이플 용사 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/3112.img/skill/31121004 |
| buccaneer:5121008 | 용사의 의지 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/2312.img/skill/23121008 |
| buccaneer:5121001 | 드래곤 스트라이크 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| buccaneer:5121007 | 피스트 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| buccaneer:5121002 | 에너지 오브 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| buccaneer:5121003 | 슈퍼 트랜스폼 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| buccaneer:5121004 | 데몰리션 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/15112.img/skill/151120009 |
| buccaneer:ref_643a997fe4ee | 스내치 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| buccaneer:5121009 | 윈드 부스터 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/000.img/skill/0008006 |
| buccaneer:5121010 | 타임 리프 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/512.img/skill/5121010 |
| corsair:5000000 | 퀵모션 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| corsair:5001001 | 스트레이트 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| corsair:5001002 | 써머솔트 킥 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/40000.img/skill/400004134 |
| corsair:5001003 | 더블 파이어 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/40000.img/skill/400004135 |
| corsair:5001005 | 대쉬 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/1500.img/skill/15001003 |
| corsair:5200000 | 건 마스터리 | NAME_MATCH_DIFFERENT_ID | NO_ANIMATION_IN_PACK | skill/3510.img/skill/35100000 |
| corsair:5201003 | 건 부스터 | ID_MATCH_NAME_CHANGED | AVAILABLE | skill/520.img/skill/5201003 |
| corsair:5201001 | 인비지블샷 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| corsair:5201002 | 스로잉 봄 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| corsair:5201004 | 페이크 샷 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| corsair:5201006 | 백스텝샷 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/40000.img/skill/400004147 |
| corsair:5210000 | 트리플 파이어 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| corsair:5211001 | 옥토퍼스 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| corsair:5211002 | 가비오타 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| corsair:5211004 | 파이어 버너 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| corsair:5211005 | 쿨링 이펙트 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| corsair:5211006 | 호밍 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| corsair:5221000 | 메이플 용사 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/3112.img/skill/31121004 |
| corsair:5221010 | 용사의 의지 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/2312.img/skill/23121008 |
| corsair:5220001 | 속성강화 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| corsair:5220011 | 어드밴스드 호밍 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| corsair:5220002 | 서포트 옥토퍼스 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| corsair:5221003 | 에어 스트라이크 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| corsair:5221004 | 래피드 파이어 | NAME_MATCH_DIFFERENT_ID | AVAILABLE | skill/40000.img/skill/400004153 |
| corsair:5221009 | 마인드 컨트롤 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| corsair:5221006 | 배틀쉽 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| corsair:5221007 | 배틀쉽 캐논 | NOT_FOUND | RESOURCE_NOT_FOUND | — |
| corsair:5221008 | 배틀쉽 토르페도 | NOT_FOUND | RESOURCE_NOT_FOUND | — |

### 최종 회귀 확인

- 서버·클라이언트 모두 SKILL_SOURCE_FINAL_PASS rows=357 animations=694 detachedCopy=true 확인. 공통 RUID 검증 함수 재사용 후 양측 SKILL_SOURCE_SHARED_VALIDATOR_PASS 확인.
- audit_skill_sources.cjs 통과. 수집한 패키지 원본과 대조하여 694개 역할/변형 참조 누락 없음.
- 전체 audit_release.cjs는 기존 실패 270건으로 실패 상태이나 작업 전후 추가 실패는 0건이다. 기준치를 완화하지 않았다. Maker 최종 빌드 오류 0건, 런타임 오류 0건.
