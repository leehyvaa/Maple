# 레거시 persistence 코덱 sunset 집행 계획서 (F15 / W13)

> **📦 아카이브 문서 (2026-07-28 보관).** 집행이 끝나 실행 지시서로서의 수명이 종료됐다.
> 현행 정본은 [`Docs/Architecture_Audit_Report.md`](../Docs/Architecture_Audit_Report.md) §9,
> 운영 절차는 [`Docs/Operations/Release_Runbook.md`](../Docs/Operations/Release_Runbook.md)다.
> 이 문서는 **집행 근거·판단 이력**으로만 참조한다. 여기 적힌 지시문을 재실행하지 말 것.

- 작성: 2026-07-28
- 상태: **완료 (2026-07-28)**
- 대상: 5차 계획서 §4 F15 두 번째 항목 = 미착수 작업 지시서 §15 W13
  (둘 다 `Archive/`로 보관됨 — [5차](Architecture_Improvement_Plan_5th_20260728.md) /
  [W1~W15](Architecture_Remaining_Work_Plan_20260728.md))
- 전제 변경: **이 월드는 당사자 외 플레이한 사람이 없다**(사용자 확인, 2026-07-28). 원본 계획서가 요구한
  "2026-Q4 운영 표본 99% + 사용자 확인" 중 사용자 확인이 선행 충족되었고, 표본 조건은 아래 §2로 대체한다.
- 원본 계획서의 `targetWindow = 2026-Q4`는 **출시 후에 남의 데이터를 깨지 않기 위한** 조건이었다.
  플레이어가 0명이면 그 조건이 보호할 대상이 존재하지 않는다. 이 문서는 그 근거로 시점을 당긴다.

---

## 0. 시작 전 필독

### 0.1 이 작업의 유일한 실패 모드

**당신 프로필의 세이브가 아직 레거시 형식인데 디코더를 지우는 것.** 그러면 로드가
`PERSIST_CODEC_LEGACY_SUNSET`으로 실패하고 캐릭터·진행도를 읽을 수 없다. 코드는 git에서 되돌릴 수 있지만
DataStorage는 되돌릴 수 없다.

따라서 **§2 측정을 건너뛰고 §4로 가는 것을 금지한다.** 측정은 Play 1회로 끝난다.

### 0.2 이미 구현되어 있는 것 (착각하지 말 것)

sunset은 "코드를 지우는 것"이 아니라 **2단계**다. 1단계는 이미 코드에 들어 있다.

```
PersistencePayloadCodecLogic.mlua:154, 167
  if not _PersistenceRuntimePolicyCatalogLogic:ShouldRetainLegacyDecoders() then
      return { ok = false, code = "PERSIST_CODEC_LEGACY_SUNSET", ... }
  end
```

즉 정책 CSV의 `LEGACY_CODEC_SUNSET_ENABLED`를 `1`로 바꾸는 것만으로 **코드 변경 없이 런타임 동작이 바뀐다**
(레거시 payload 읽기 거부). 물리 제거는 그 다음이다. 이 구조 덕분에 **플래그 ON을 리허설로 쓸 수 있다** —
§3이 그것이다.

### 0.3 검증 1단위 (이보다 짧게 끝내면 무효)

매 커밋마다 전부 수행하고, 보고에 **빌드 에러 개수를 작업 전/후 숫자로** 적는다.

1. `node tools/msw/audit_release.cjs` → `ok=true`, `failures: []`
2. Maker Stop → Refresh Workspace → `maker_logs(kind="build")` → **Error 개수 기록**
3. Play → `maker_logs(kind="normal")` → Error 0 + `DE-ARCH PROJECT_READY`
4. **`DE-PH3 LOAD_OK`가 나오는지 확인** — 이 작업에서는 이게 핵심 지표다. 세이브가 읽혔다는 증거다.

`audit_release.cjs`는 mlua를 컴파일하지 않는다. 3파일을 지우고 호출부를 안 고쳐도 게이트는 초록일 수 있다.
2번을 생략하면 이 작업은 검증되지 않은 것이다.

---

## 1. 실측 대상 목록 (2026-07-28)

### 1.1 삭제 대상 — 전체가 레거시인 3파일, 697줄

| 파일 | 줄 | 담당 코덱 |
|---|---:|---|
| `Shared/Persistence/LegacyPersistencePackedCodecLogic.mlua` | 224 | `JSON_PACKED_1`, `ACTIVE_RUN_PACKED_1` |
| `Shared/Persistence/PersistenceIterativePackedCodecLogic.mlua` | 384 | `CHARACTERS_PACKED_3` |
| `Shared/Persistence/PersistenceIterativePackedCodecSupportLogic.mlua` | 89 | 위의 Support |

각 파일의 `.codeblock` 쌍도 함께 삭제한다(`git rm` 시 쌍으로). 삭제 후 Refresh로 Maker 등록 해제를 확인한다.

### 1.2 편집 대상 — 레거시 참조 지점 (grep 실측 14곳)

| 파일:행 | 내용 | 조치 |
|---|---|---|
| `PersistencePayloadCodecLogic.mlua:13,15,17` | `CharactersPackedLegacyCodecId` / `CharactersLegacyCodecId` / `ActiveRunLegacyCodecId` property | 제거 |
| `PersistencePayloadCodecLogic.mlua:54` | `IsLegacyCodecForDomain` | 제거 (호출부가 아래 블록 하나뿐) |
| `PersistencePayloadCodecLogic.mlua:152~183` | `DecodePayload`의 레거시 분기 2블록 | 제거 → 미지원 코덱은 기존 말미의 `PERSIST_CODEC_UNSUPPORTED`로 자연 낙하 |
| `PersistencePayloadCodecLogic.mlua:41` | `OnBeginPlay` 로그 `legacy=PACKED_1,PACKED_3` | 문자열에서 legacy 절 제거 |
| `PersistencePayloadCodecLogic.mlua:26,28,31` | `RewriteReasonLegacyCodec` / `RewriteReasonLegacyIterative` / `IsLegacyRewriteReason` | **§1.3 판단 필요** |
| `PersistenceDomainRegistryLogic.mlua:22,24` | `JsonPackedCodecId` / `ActiveRunPackedCodecId` property | 제거 |
| `PersistenceDomainRegistryLogic.mlua:250` | `IsLegacyRewriteReason(decoded.rewriteReason)` 호출 | **§1.3 판단 필요** |
| `PersistenceCodecAliasCatalogLogic.mlua:8` | `CharactersPackedCodecId` property | 제거 |
| `PersistenceCodecAliasCatalogLogic.mlua:190~192` | `GetFingerprint`의 packed→current codecId 치환 | 제거 |
| `PersistenceCodecAliasCatalogLogic.mlua:197~201` | `ShouldRetainLegacyCodecAliases()` | 제거 (§1.4 참조, 호출부 0) |
| `PersistenceRuntimePolicyCatalogLogic.mlua:405,411` | `IsLegacyCodecSunsetEnabled` / `ShouldRetainLegacyDecoders` | **§1.5 판단 필요** |
| `Testing/TestingFixtureRunnerLogic.mlua:479,532,557,559,585` | 레거시 코덱 왕복 fixture | 해당 케이스 제거. `DE-TEST DOMAIN_FIXTURE_OK cases=` 숫자가 줄어드는 것을 **예상 결과로 기록** |
| `Presentation/ExpeditionCombatSessionOrchestratorLogic.mlua:212` | `-- Remove PATROL_STEP with the LEGACY_CODEC_SUNSET window` | 같은 창에서 정리하라고 코드가 지시하고 있다. 별건이므로 §5로 분리 |
| `Data/Catalogs/PersistenceRuntimePolicyData.csv` | `LEGACY_CODEC_SUNSET_ENABLED` 값 | `0` → `1` |

### 1.3 판단이 필요한 것 1 — `rewriteReason` 계약을 남길 것인가

`RewriteReasonLegacyCodec` / `RewriteReasonLegacyIterative`는 W13에서 **의도적으로 신설**된 구분이다
(§20: `needsRewrite`가 "코덱 래퍼 없이 저장됨"과 "레거시 코덱으로 저장됨" 두 의미를 뒤섞고 있던 것을 분리).

- **권장: 두 상수와 `IsLegacyRewriteReason`을 남긴다.** 레거시 분기가 sunset 실패를 반환할 때 그 이유 코드로
  계속 쓰이고(`PersistencePayloadCodecLogic:155,168`), `PersistenceDomainRegistryLogic:250`의 census 집계가
  그것을 읽는다. `RewriteReasonUnwrapped`(래퍼 없는 평문 JSON)는 레거시와 무관하게 계속 발생하므로
  census 자체를 없앨 수 없다.
- 기각안: 전부 제거하고 `needsRewrite` 불리언으로 회귀 — W13이 방금 분리한 것을 되돌리는 것이고,
  `UNWRAPPED`와 `LEGACY`를 다시 섞는다.

### 1.4 판단이 필요한 것 2 — **별칭표는 지울 것이 없다 (선행 설명 정정)**

`codec_sunset_status.cjs`가 `codecAliasCatalogRows = 300`을 보고하고 파일 주석이
"Alias rows for packed/text-key codecs prune with legacy decoder sunset"이라고 적혀 있어서
"별칭 300행 정리"가 작업 항목처럼 보인다. **실측하면 아니다.**

```
RootDesk/MyDesk/Data/Catalogs/PersistenceCodecAliasData.csv
  rows=300
  header: codecId,aliasOrder,propertyName,enabled,maintainerNote
  codecId 분포: CHARACTERS_TEXT_KEYS_2 = 103,  ACTIVE_RUN_TEXT_KEYS_2 = 197
  → PACKED 계열 행 0건
```

300행 전부 **현행** 코덱의 property 별칭이다. 지우면 현행 인코딩/디코딩이 깨진다. 따라서 이 CSV는
**1바이트도 바꾸지 않는다.** 파일 주석만 실제와 맞게 고친다.

### 1.5 판단이 필요한 것 3 — 플래그와 정책 키를 남길 것인가

물리 제거가 끝나면 `ShouldRetainLegacyDecoders()` 호출부가 0이 된다(§1.2에서 두 블록을 지우므로).
그러면 이 메서드와 `IsLegacyCodecSunsetEnabled()`, 정책 키 2개가 죽은 코드가 된다.

- **권장: 정책 키 `LEGACY_CODEC_SUNSET_ENABLED`와 두 메서드를 남긴다.** 이유는 `codec_sunset_status.cjs`가
  이 키를 읽어 "sunset 완료 상태"를 검증하기 때문이다(§4의 완료 판정이 이 값에 의존한다).
  키를 지우면 그 게이트가 `policy.LEGACY_CODEC_SUNSET_ENABLED === 1`을 만족할 수 없어 완료 증명이 사라진다.
  대신 두 메서드에 "sunset 완료 후 상태 표식으로만 남는다"는 주석을 단다.
- `LEGACY_CODEC_REWRITE_COMPLETION_THRESHOLD_BP`도 같은 이유로 남긴다.
- 기각안: 키까지 삭제 — 게이트 스크립트를 동시에 고쳐야 하고, "언젠가 또 코덱을 바꿀 때" 재구축 대상이 된다.

---

## 2. 1단계 — 측정 (코드 변경 0, 되돌릴 것 없음)

목적: **내 프로필이 이미 새 형식인지 숫자로 확정한다.** 여기서 `LEGACY_PENDING`이 나오면 §3으로 가기 전에
재저장을 유도해야 한다.

### 2.1 census 발화 지점 (실측)

```
PlayerDBManagerComponent.mlua:259   self:LogCodecProfileCensus(decodedPayloads, #keys, player.ProfileCode)
PlayerDBManagerComponent.mlua:557   method void LogCodecProfileCensus(...)
  → log("DE-PERSIST CODEC_PROFILE_CENSUS state=" .. profileState .. " profile=" .. ... )
    profileState = legacyCount > 0 and "LEGACY_PENDING" or "REWRITE_COMPLETE"
```

`LoadAndBootstrap` 경로에서 프로필 1회 로드당 1줄 나온다. profile/session은 `HashV1` 가명 토큰이라
원본 ID가 로그에 남지 않는다.

### 2.2 절차

1. Maker Stop → Refresh → **`maker_clear_logs`** (census 줄만 남기기 위해)
2. Play → 부팅 완료까지 대기(20초) → `maker_logs(kind="normal")`
3. `DE-PERSIST CODEC_PROFILE_CENSUS` 줄을 **파일로 저장**한다.
   MCP `maker_logs`는 파일로 쓰지 않으므로, 판독한 줄을 `.builder-work/census.log`에 그대로 옮겨 적는다.
   (도구 제약이다. 줄을 손으로 요약하지 말고 **원문 그대로** 넣는다 — 파서가 토큰을 읽는다.)
4. `node tools/msw/codec_rewrite_completion.cjs --log .builder-work/census.log`

### 2.3 판정

| 결과 | 의미 | 다음 |
|---|---|---|
| `identifiedObservations=0` | census 줄을 못 찾음 | 2.2-3을 다시 한다. `measurement="NO_SAMPLE"`은 **0%가 아니라 미측정**이다 |
| `state=REWRITE_COMPLETE`, `legacyPendingProfiles=0` | 내 세이브는 이미 `TEXT_KEYS_2` | §3으로. **잃을 데이터 없음** |
| `legacyPendingProfiles≥1` | 아직 레거시 형식이 남아 있다 | 한 번 더 Play해서 자동 재저장을 유도하고 재측정. 두 번 해도 남으면 **§3 중단**하고 `legacyKeys=` 목록을 보고한다 |

기본 최소 표본은 `minProfiles=1` / `minSessions=1`이다(플레이어 0명 환경을 위해 이렇게 설계되어 있다).
`--require-ready`는 붙이지 않는다 — 붙이면 다중 프로필을 요구해 지금 환경에서 통과할 수 없다.

---

## 3. 2단계 — 플래그만 ON (리허설, 코드 삭제 없음)

목적: **디코더를 지우기 전에** "레거시 읽기 거부" 상태에서 게임이 정상 동작하는지 확인한다.
여기서 문제가 나면 CSV 한 줄만 되돌리면 끝이다.

### 3.1 ⚠ 먼저 게이트 스크립트 결함을 고쳐야 한다

`tools/msw/codec_sunset_status.cjs`에 지금 이 검사가 있다.

```js
if (sunsetEnabled && aliasRows > 0) {
  result.failures.push("SUNSET_ENABLED_BUT_CODEC_ALIASES_REMAIN");
}
```

`aliasRows`는 `PersistenceCodecAliasData.csv`의 **전체** 행 수(300)다. §1.4에서 확인한 대로 그 300행은 전부
현행 코덱 것이다. 따라서 플래그를 켜는 순간 이 검사가 **게이트를 red로 만들고**, 요구를 그대로 따르면
(별칭 300행 삭제) **게임이 깨진다.** 즉 현재 상태로는 sunset이 구조적으로 불가능하다.

**조치:** 레거시 코덱 행만 세도록 고친다.

```js
// 현행 코덱(TEXT_KEYS_2)의 별칭은 sunset 대상이 아니다. 레거시(PACKED_*) 행만 남아 있으면 실패다.
const legacyAliasRows = aliasData.slice(1).filter(r => /_PACKED_\d+$/.test((r[0] || "").trim())).length;
result.codecAliasCatalogRows = aliasRows;          // 기존 관측값 유지
result.legacyCodecAliasRows = legacyAliasRows;     // 신설
if (sunsetEnabled && legacyAliasRows > 0) {
  result.failures.push("SUNSET_ENABLED_BUT_CODEC_ALIASES_REMAIN");
}
```

현재 `legacyAliasRows = 0`이므로 수정 후 플래그를 켜도 이 검사는 통과한다.

기각안: 검사 자체를 삭제 — 나중에 진짜 레거시 별칭이 추가되면 아무도 못 잡는다. 검사는 남기고 대상만 좁힌다.

### 3.2 절차

1. `codec_sunset_status.cjs` 수정 (§3.1) — 이때는 플래그가 아직 `0`이라 동작 변화 없음. 커밋 A.
2. `PersistenceRuntimePolicyData.csv`의 `LEGACY_CODEC_SUNSET_ENABLED` `0` → `1`. 커밋 B.
3. 검증 1단위(§0.3) 전부. 특히 **`DE-PH3 LOAD_OK`** 확인.
4. `node tools/msw/codec_sunset_status.cjs` 단독 실행 →
   `sunsetEnabled=true`, `legacyDecoderPresent=true`, `failures=[]` 여야 한다.
   `legacyDecoderPresent=true`인데 실패가 아닌 이유: 이 시점은 리허설이고 §4에서 파일을 지운다.
   **단 스크립트에는 `sunsetEnabled && legacyDecoderPresent` → `SUNSET_ENABLED_BUT_LEGACY_DECODER_REMAINS`
   실패가 이미 있다.** 따라서 커밋 B 시점에 게이트가 red가 된다 — 이것은 정상이며 §4가 닫는다.
   즉 **커밋 B와 §4의 삭제 커밋은 같은 세션에서 연속 진행해야 한다.** 중간 상태로 push하지 않는다.

> 위 4번 때문에 §3과 §4를 분리하는 의미가 반감된다. 그래도 분리하는 이유: 3번에서 `LOAD_OK`가 실패하면
> CSV 한 줄만 되돌려 즉시 복구할 수 있고, 그 시점에 코드는 아직 온전하다. 게이트 red는 감수한다.

---

## 4. 3단계 — 물리 제거

커밋 단위를 이렇게 나눈다. 각 커밋 후 검증 1단위를 돌린다. 에러 수가 줄지 않으면 그 커밋에서 멈춘다.

| 커밋 | 내용 | 예상 빌드 에러 |
|---|---|---:|
| C | `PersistencePayloadCodecLogic` 라우팅 2블록 + property 3개 + `IsLegacyCodecForDomain` + 로그 문자열 제거 | 0 |
| D | `PersistenceDomainRegistryLogic` property 2개 제거 / `PersistenceCodecAliasCatalogLogic`의 packed 치환·`ShouldRetainLegacyCodecAliases`·property 제거 + 주석 정정 | 0 |
| E | `TestingFixtureRunnerLogic`의 레거시 fixture 케이스 제거 | 0, `cases=` 감소 |
| F | 3파일 + `.codeblock` 3쌍 `git rm` | 0 |

순서 근거: **참조를 먼저 끊고 파일을 마지막에 지운다.** 반대로 하면 커밋 F에서 대량 `LEA-1102`가 나고
"원래 있던 에러 / 방금 생긴 에러" 구분이 안 된다(§9.4-10과 같은 사고).

커밋 F 후 확인:

```
node tools/msw/codec_sunset_status.cjs
  sunsetEnabled = true
  legacyDecoderPresent = false      ← 파일이 사라져야 false
  legacyCodecAliasRows = 0
  failures = []
```

Maker Refresh 후 `.codeblock` 고아가 없어야 한다(`ORPHAN_CODEBLOCK_OUTSIDE_ROOTDESK` 규칙이 잡는다).

---

## 5. 부수 항목 — `PATROL_STEP` (별건, 선택)

`ExpeditionCombatSessionOrchestratorLogic.mlua:212`가 같은 창에서 정리하라고 지시한다.
persistence와 무관한 전투 표현 항목이므로 **별도 커밋**으로 분리하고, 결정론 지문(`combat_regression.cjs`)
영향 여부를 먼저 확인한다. 영향이 있으면 이 계획에서 제외하고 별건으로 남긴다.

---

## 6. 완료 판정

아래 전부 충족해야 완료다.

1. `node tools/msw/audit_release.cjs` → `ok=true`, `failures: []`
2. `node tools/msw/codec_sunset_status.cjs` → `sunsetEnabled=true`, `legacyDecoderPresent=false`, `failures=[]`
3. Maker Stop → Refresh → `maker_logs(kind="build")` **Error 0** (작업 전 개수와 함께 기록)
4. Play → `maker_logs(kind="normal")` Error 0 + `DE-ARCH PROJECT_READY` + **`DE-PH3 LOAD_OK`**
5. `DE-ARCH PERSISTENCE_CODEC_READY` 로그에 `legacy=` 절이 사라졌을 것
6. `grep`으로 `PACKED_1` / `PACKED_3` / `LegacyPersistencePackedCodecLogic` /
   `PersistenceIterativePackedCodecLogic` 잔존 0건 (§1.5에서 남기기로 한 정책 키 주석은 예외)

4번이 이 작업의 진짜 완료 조건이다. 1·2번만 보고 완료로 판정하는 것이 이 프로젝트에서 세 번 사고를 낸 패턴이다.

---

## 7. 되돌리기

| 시점 | 복구 방법 | 복구 가능성 |
|---|---|---|
| §2 측정 중 | 코드 변경 없음 | 해당 없음 |
| §3 플래그 ON 후 | CSV 한 줄 `1` → `0` | 완전 |
| §4 커밋 C~F 후 | `git revert` 또는 해당 커밋 되돌리기 | 완전 (코드) |
| §4 후 세이브가 읽히지 않는 경우 | **DataStorage는 되돌릴 수 없다.** 코드를 되돌리면 디코더가 부활하므로 읽기는 복구되지만, 그 사이에 새로 저장된 것이 있으면 그것은 남는다 | 부분 |

마지막 행이 §2를 건너뛰지 말아야 하는 이유다.

---

## 8. 문서 갱신 의무

작업 완료 후 아래를 갱신한다. 지금 하지 않는다 — 두 문서 모두 다른 작업자가 편집 중이다.

- `Docs/Architecture_Improvement_Plan.md` §4 F15 표: 레거시 코덱 행을 **완료**로, 근거에 이 문서 링크
- `Docs/Architecture_Remaining_Work_Plan.md` §15 W13: 완료 기록 추가. **다른 에이전트 인계 목록에서 제외**
  (사용자가 2026-07-28에 W13 진행 금지 제약을 해제했다)
- `codec_sunset_status.cjs`의 `targetWindow: "2026-Q4"` 문자열: 실제 집행 시점으로 갱신

---

## 9. 집행 결과

계획의 필수 항목과 §5 부수 항목까지 완료했다.

- census: 고유 1프로필/1세션, `REWRITE_COMPLETE`, `legacy=0`, `completionBp=10000`
- 정책: `LEGACY_CODEC_SUNSET_ENABLED=1`
- 라우팅/registry/alias/fixture 정리 완료
- 레거시 `.mlua` 3파일 삭제, Maker Refresh로 대응 `.codeblock` 등록 제거
- `PATROL_STEP` 제거 후 `combat_regression.cjs` 지문 불변
- `codec_sunset_status.cjs`: `ok=true`, decoder 없음, legacy alias 0, failures 0
- `audit_release.cjs`: `ok=true`, failures 0, mlua/codeblock 269/269
- Maker: build Error 0, Play Error 0, `PROJECT_READY`, `DOMAIN_FIXTURE_OK cases=54`,
  `CODEC_PROFILE_CENSUS legacy=0`, `LOAD_OK`
