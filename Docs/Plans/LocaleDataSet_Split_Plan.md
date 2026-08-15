# LocaleDataSet 분할 운영 검토 계획서

작성일: 2026-08-15
대상: `RootDesk/MyDesk/Data/Catalogs/LocaleData.{csv,localedataset}`
발단: MSW 공식 RPG 샘플(`C:\ref2\RootDesk`)의 도메인별 로케일 5분할 방식 검토

---

## 0. 결론 요약 (먼저 읽을 것)

**권고: 지금 분할하지 않는다. 대신 "논리적 분할"(§5)을 먼저 도입한다.**

물리 분할은 기술적으로 가능하지만, 실측 결과 **런타임 조회 경로가 파일 분할과
무관한 전역 키 공간**으로 동작하고 있어 분할의 실익이 예상보다 작다. 반면
파일명을 하드코딩한 도구가 최소 6개 확인되어 비용은 예상보다 크다.

| 항목 | 실측값 |
|---|---|
| `LocaleData.csv` 크기 | 283 KB / **1,997행** (헤더 포함) |
| 키 네임스페이스 | 21개 (최상위 세그먼트 기준) |
| `ui.*` 편중도 | **1,590 / 1,996 = 79.7%** |
| `LocaleData` 파일명 하드코딩 도구 | **6개** (§3.2) |
| 런타임 조회 방식 | 파일 무관 전역 키 (`translator:GetText`) |
| 현재 감사 상태 | `ok: false` / 실패 **265건** (분할 착수 전 정리 필요) |

---

## 1. 현황 실측

### 1.1 파일 구성

```
RootDesk/MyDesk/Data/Catalogs/LocaleData.csv          283 KB, 1997행
RootDesk/MyDesk/Data/Catalogs/LocaleData.localedataset  UUID e59b72a2-…, CoreVersion 26.7.0.0
```

CSV 스키마: `Key,Source,Note,ko,en`

프로젝트 전체에서 `.localedataset`는 **이 1개뿐**이다. 반면 `.userdataset`는
100개 이상으로 분할되어 있다 — 이 비대칭이 검토의 출발점이었다.

### 1.2 키 네임스페이스 분포 (최상위 세그먼트)

| 네임스페이스 | 행수 | 비중 |
|---|---:|---:|
| `ui` | 1,590 | 79.7% |
| `shop` | 97 | 4.9% |
| `skill` | 57 | 2.9% |
| `equipment` | 52 | 2.6% |
| `event` | 42 | 2.1% |
| `monster` | 32 | 1.6% |
| `status` | 24 | 1.2% |
| `dungeon` | 20 | 1.0% |
| `champions` | 16 | 0.8% |
| `entitlement` | 14 | 0.7% |
| `command` | 12 | 0.6% |
| 기타 10종 | 40 | 2.0% |

**핵심 관찰: 최상위 세그먼트로 나누면 의미가 없다.** `ui` 하나가 80%를
차지하므로 "UIStringData 1590행 + 잡다한 파일 20개"가 될 뿐이다.

### 1.3 `ui.*` 2차 세그먼트 분포 (실제 도메인 경계)

| 2차 세그먼트 | 행수 | | 2차 세그먼트 | 행수 |
|---|---:|---|---|---:|
| `asset` | 341 | | `p2` | 58 |
| `manual` | 196 | | `growthitem` | 56 |
| `maintenance` | 139 | | `shop` | 48 |
| `headquarters` | 118 | | `season` | 42 |
| `facility` | 113 | | `coordinator` | 34 |
| `character` | 85 | | `expedition` | 31 |
| `auto` | 85 | | `market` | 28 |
| `dispatch` | 84 | | `mailbox` | 18 |
| `skillchoice` | 65 | | 기타 7종 | 49 |

**여기서는 경계가 뚜렷하다.** `ui.manual.*`(수동탐사), `ui.auto.*`(자동탐사),
`ui.headquarters.*`(본부), `ui.facility.*`(시설) 등은 `RootDesk/MyDesk/` 하위
디렉터리 구조와 거의 1:1로 대응한다. 분할한다면 **2차 세그먼트 기준**이어야 한다.

---

## 2. 런타임 동작 실측 — 분할 실익을 좌우하는 사실

`PresentationCopyCatalogLogic.mlua:40`:

```lua
local translator = _LocalizationService:GetTranslatorForLocale(resolvedLocaleId)
local localized = translator ~= nil and translator:GetText(localeKey) or ""
```

**조회에 데이터셋 이름이 등장하지 않는다.** UserDataSet은
`_DataService:GetTable("SkillData")`처럼 테이블명을 명시하지만, LocaleDataSet은
`Translator`가 전 로케일셋을 통합한 **전역 키 공간**으로 조회한다.

### 이것이 의미하는 바

| | 파일 분할 시 |
|---|---|
| `.mlua` 호출부 수정 | **불필요** (0곳) |
| 키 이름 변경 | **불필요** |
| 런타임 조회 성능 | 변화 없음 |
| 키 중복 위험 | **오히려 증가** — 파일이 갈라져도 키 공간은 하나이므로, 파일 간 중복을 사람이 못 잡음 |

즉 **분할의 이득은 순수하게 "저작 편의 + 병합 충돌 감소"에 한정**되고,
런타임·코드 측 이득은 0이다. 동시에 §1.2의 키 중복 검사는 현재
`audit_release.cjs`가 *파일 단위*로 `keys` Set을 만들어 검사하므로
(`LOCALE_KEY_DUPLICATE:${label}`), 분할 후에는 **파일 간 중복을 놓치게 된다.**
이는 분할 시 반드시 메워야 할 구멍이다.

---

## 3. 분할을 가로막는 제약

### 3.1 감사 계약 (`audit_release.cjs`)

`.localedataset` 자체는 이미 **범용 루프**로 검사한다(`localeDatasets` 배열
순회). 파일이 늘어도 다음은 자동 적용된다:

- `LOCALE_DATASET_PAIR` — `.csv` 짝 존재
- `LOCALE_DATASET_META` — `EntryKey` ↔ `id` 일치, UUID 형식
- `LOCALE_DATASET_CONTRACT` — `ContentType` / `CoreVersion` / `serveronly`
- `LOCALE_DATASET_NAME` — 선언명 == 파일명
- `LOCALE_DATASET_DECLARED_NAME_DUPLICATE`, `DATASET_UUID_DUPLICATE`
- `LOCALE_DATASET_COLUMNS` — `Key,Source,Note,+1` 이상
- 행 단위: `LOCALE_KEY_EMPTY` / `LOCALE_METADATA_EMPTY` / `LOCALE_VALUE_EMPTY` / `LOCALE_KEY_DUPLICATE`

> ⚠️ **CoreVersion 불일치 — 실측 확증됨.** 감사는 `CoreVersion !== "26.5.0.0"`을
> 실패로 판정하는데, 현재 `LocaleData.localedataset`는 **`26.7.0.0`**이다.
> `node tools/msw/audit_release.cjs` 실행 결과 실제로 실패 목록에 존재한다:
>
> ```
> LOCALE_DATASET_CONTRACT:RootDesk\MyDesk\Data\Catalogs\LocaleData.localedataset
> ```
>
> 동일 원인으로 `DATASET_CONTRACT`가 **29건** 발생 중이다(`.userdataset` 156개 중
> 29개가 `26.7.0.0`, 127개가 `26.5.0.0`). 즉 이것은 로케일 단독 문제가 아니라
> **감사 기대값이 엔진 CoreVersion 상승을 따라가지 못한 것**으로 보인다.
> 신규 파일을 어느 값으로 만들지 결정하려면 이 문제를 먼저 정리해야 한다.
> (§6 선행과제 P0)

### 3.2 파일명 하드코딩 지점 — 분할 시 전부 수정 필요

| 파일 | 지점 | 성격 |
|---|---|---|
| `tools/msw/audit_release.cjs:298` | `csv.find(… === "LocaleData.csv")` | 단수 전제 |
| `tools/msw/audit_release.cjs:339` | 스킵 목록 `name === "LocaleData.csv"` | 단수 전제 |
| `tools/msw/audit_localization.cjs:57` | `objects(readCsv("LocaleData.csv"))` | 단수 전제 |
| `tools/msw/builders/sync_ui_copy_catalog.cjs:17,91,94,162` | `LOCALE_PATH` 상수 + 검증 | **생성기** |
| `tools/msw/builders/generate_localized_ui_bindings.cjs:34` | `objects(…/"LocaleData.csv")` | **생성기** |
| `tools/msw/builders/generate_content_datasets.cjs:435-437` | 헤더 검증 + 인덱싱 | **생성기** |
| `tools/msw/builders/generate_phase10_locale_visual_data.cjs:34,44,191,277` | 테이블 등록 + 재작성 | **생성기** |
| `tools/msw/inventory/data_inventory.cjs:51-56` | 범용 순회 | 수정 불요 |

**생성기 4종이 걸린다는 점이 가장 무겁다.** 이들은 `LocaleData.csv`를 읽는 데
그치지 않고 **다시 쓴다**. 분할하면 "어느 파일에 써야 하는가"라는 라우팅 규칙을
생성기마다 새로 설계해야 한다.

### 3.3 키 계약 (`ContentLocaleKeys.csv`)

`audit_release.cjs:302-320` / `audit_localization.cjs:73-80`이 양방향 검사를 한다:

- `LOCALE_CONTRACT_MISSING` — 계약에 있으나 로케일에 없음
- `LOCALE_CONTRACT_UNREGISTERED` / `LOCALE_KEY_UNREGISTERED` — 로케일에 있으나 계약에 없음
- `LOCALE_KEY_ORPHAN` — 계약에 있으나 로케일에 없음

`ContentLocaleKeys`는 manifest에 `minRows 1211 / MINIMUM`으로 등록되어 있다.
**이 계약이 이미 "키 소유권 추적"의 단일 창구 역할을 하고 있다** — 분할의 동기
중 "키 소유권 추적"은 상당 부분 이미 해결된 상태다.

### 3.4 manifest 정합성

`DataSetManifestData.csv`에는 `LocaleData` 행이 **없다**(grep 확인). 로케일셋은
manifest 관리 대상이 아니다. → **분할해도 manifest 수정은 불필요.**
이는 유일하게 비용이 낮은 항목이다.

---

## 4. 비용·편익 판정

### 편익
- 병합 충돌 감소 (1,997행 단일 파일 → 도메인별)
- 저작 시 탐색성 향상
- UserDataSet 운영 방식과 일관성

### 비용
- 생성기 4종의 출력 라우팅 재설계 (**가장 큼**)
- 감사 2종의 단수 전제 해체
- 파일 간 키 중복 검사 신규 구현 (§2 — 분할이 만드는 **새 구멍**)
- 신규 `.localedataset` 6~8개 UUID 발급 + Maker 등록
- CoreVersion 불일치 선결

### 판정

**편익이 저작 편의에 국한되는 반면, 비용은 빌드 파이프라인 전반에 걸친다.**
게다가 §2에서 확인했듯 분할은 키 중복 방어를 약화시킨다. 현 시점에서 물리
분할은 **투자 대비 회수가 맞지 않는다.**

단, 1,997행은 이미 작지 않고 `ui.asset`(341) + `ui.manual`(196)만으로 27%를
차지한다. **성장 곡선상 언젠가는 필요해진다.** 따라서 "안 한다"가 아니라
"지금은 논리적 분할, 임계 도달 시 물리 분할"로 단계화한다.

---

## 5. 권고안 — 3단계

### Phase A (즉시, 저비용) — 논리적 분할

파일은 그대로 두고 **정렬 규약과 소유권 주석**만 도입한다.

1. `LocaleData.csv`를 `Key` 사전순으로 강제 정렬.
   → 병합 충돌의 대부분은 "행 추가 위치가 제각각"이라 발생한다. 정렬만으로
   충돌률이 크게 떨어지고, 같은 도메인 키가 물리적으로 인접해 탐색성도 오른다.
2. `audit_localization.cjs`에 **정렬 검사** 추가 (`LOCALE_KEY_UNSORTED`).
3. `Note` 열에 소유 도메인 명시 규약화 (이미 일부 존재 — 전 행으로 확대).
4. 네임스페이스 → 소유 디렉터리 매핑표를 `Docs/`에 등재.

**비용: 낮음. 생성기 수정 불필요**(정렬은 생성기 출력 단계에 한 줄 추가).

### Phase B (조건부) — 물리 분할 트리거 설정

다음 중 하나라도 충족되면 Phase C 착수:

- `LocaleData.csv`가 **3,000행 초과**
- 3개 언어 이상 추가되어 열이 6개 초과 (현재 `ko,en` 2개)
- 로케일 관련 병합 충돌이 **월 3회 이상** 발생

트리거 계측은 `audit_localization.cjs`가 행수를 리포트하도록 해서 관측한다.

### Phase C (트리거 시) — 물리 분할

분할 단위는 §1.3에 근거해 **2차 세그먼트 묶음**으로 6분할:

| 신규 파일 | 담을 네임스페이스 | 예상 행수 |
|---|---|---:|
| `LocaleUIAssetData` | `ui.asset` | 341 |
| `LocaleExplorationData` | `ui.manual`, `ui.auto`, `ui.expedition`, `ui.dispatch`, `dungeon`, `monster`, `trap` | ~450 |
| `LocaleHeadquartersData` | `ui.headquarters`, `ui.facility`, `ui.maintenance`, `ui.growthqueue` | ~376 |
| `LocaleCharacterData` | `ui.character`, `ui.skillchoice`, `ui.growthitem`, `skill`, `equipment`, `status`, `role` | ~342 |
| `LocaleCommerceData` | `ui.shop`, `ui.season`, `ui.market`, `ui.mailbox`, `shop`, `entitlement` | ~250 |
| `LocaleSystemData` | 나머지 (`ui.p2`, `ui.coordinator`, `ui.settings`, `command`, `error`, `liveops`, `event`, …) | ~240 |

**필수 동반 작업 (누락 시 회귀):**

- `audit_release.cjs` — 전역 키 중복 검사 신설 (`LOCALE_KEY_DUPLICATE_CROSS_FILE`).
  현재는 파일 내 중복만 잡으므로 §2의 구멍을 반드시 메운다.
- 생성기 4종 — 키 → 대상 파일 라우팅 함수를 **공용 모듈 1개**로 추출해 공유.
  생성기마다 규칙을 복제하면 즉시 어긋난다.
- `ContentLocaleKeys.csv`에 `ownerFile` 열 추가 → 라우팅의 단일 진실 공급원.

---

## 6. 선행 과제

| # | 과제 | 우선도 |
|---|---|---|
| P0 | **CoreVersion 계약 불일치 해소.** 감사 기대값 `26.5.0.0` 고정 vs 실제 파일 `26.7.0.0` 혼재(29/156). 엔진 버전을 따라 기대값을 올릴지, 파일을 내릴지 결정 필요. 결정 전에는 신규 `.localedataset` 생성 금지 — 어느 값을 써도 실패가 늘거나 잘못된 값이 굳는다. | **높음** — 분할의 전제 조건 |
| P1 | Phase A 정렬 도입 | 중 |
| P2 | 행수 계측 리포트 추가 (Phase B 트리거 관측) | 중 |

### P0 상세 — 실측 근거

```
$ node tools/msw/audit_release.cjs
ok: false, localeDataSets: 1, userDataSets: 156

LOCALE_DATASET_CONTRACT  1건  ← LocaleData.localedataset
DATASET_CONTRACT        29건  ← 26.7.0.0인 .userdataset 전부
```

`.userdataset` CoreVersion 분포: `26.5.0.0` 127건 / `26.7.0.0` 29건.
감사(`audit_release.cjs:259,278`)는 양쪽 모두 `26.5.0.0`만 허용한다.

---

## 7. 검증 규약

> ⚠️ **기준선 주의.** 현재 `audit_release.cjs`는 이미 `ok: false`이며 실패
> **265건**을 보고한다(상위: `PRESENTATION_COPY_ORPHAN` 90, `METHOD_LINE_BUDGET` 48,
> `DATASET_CONTRACT` 29). 따라서 **"감사 통과"를 통과 기준으로 삼을 수 없다.**
> 반드시 변경 전후의 **실패 항목 집합 차집합**을 비교해, 로케일 작업이
> 신규 항목을 만들지 않았음을 보인다.

1. 변경 전 `node tools/msw/audit_release.cjs` / `audit_localization.cjs`의
   **실패 문자열 전체를 파일로 덤프**해 기록.
2. 변경 후 재실행 → `diff`로 **신규 발생 항목만** 추출 (AGENTS.md의 빌드
   델타 실측 원칙과 동일). 총개수 비교는 금지 — 상쇄되어 회귀를 가린다.
3. Maker `refresh` → `logs(kind="build")` → `play` → `logs(kind="normal")`로
   런타임 문구 표시를 확인. 로그 없이 "정상 표시된다"고 주장하지 않는다.
4. 로케일 누락은 `DE-UI COPY_MISSING key=… locale=…` 로그로 드러나므로
   (`PresentationCopyCatalogLogic.mlua:42`) 이 로그 0건을 통과 기준으로 삼는다.

---

## 부록: 참조 샘플과의 차이

MSW 샘플은 5분할(`UIStringData`/`ItemStringData`/`QuestStringData`/
`DialogueLocalizeData`/`CharaterNameStringData`)이지만, 전체 문구량이 수십 행
규모다. **분할 자체가 목적이 아니라 교육용 구조 예시**에 가깝다.

본 프로젝트는 이미 `ContentLocaleKeys` 계약 + `PresentationCopyCatalogLogic`
캐시 + 감사 자동화라는, 샘플에 없는 통제 장치를 갖추고 있다. 샘플의 분할
방식을 그대로 이식할 근거는 없으며, 위 Phase A→C 단계화가 본 프로젝트 규모에
맞는 경로다.
