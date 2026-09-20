"""Evidence packets for AI-assisted natural-language level-design iteration."""
from __future__ import annotations

import re
from pathlib import Path
from .catalog_snapshot import InputError, canonical, write_json
from .data_atlas import build_atlas
from .report import write_atlas, write_csv, write_report

INTENT_TOPICS = {
    "energy": {"words": ("에너지", "플레이타임", "접속", "충전", "하루", "오래"),
               "tables": ("PlayerResourceRuleData", "SettlementRuleData", "CommerceRuleData")},
    "promotion": {"words": ("승급", "재료", "정수", "성장", "육성", "레벨"),
                  "tables": ("LifecycleJobData", "LevelGrowthData", "PromotionProgressionData", "MonsterDropData")},
    "skills": {"words": ("스킬", "조합", "빌드", "숙련", "전승"),
               "tables": ("SkillSystemRuleData", "SkillGradeRollData", "SkillMasteryRuleData", "SkillSlotUnlockData", "SkillCatalogData", "MonsterDropData")},
    "equipment": {"words": ("장비", "각인", "계승", "과금", "스펙"),
                  "tables": ("EquipmentCatalogData", "EngravingRuleData", "EngravingOptionPoolData", "ShopProductData", "SkillSystemRuleData")},
    "dungeon": {"words": ("던전", "어려", "쉽", "난이도", "클리어", "돌파", "막히", "보스"),
                "tables": ("DungeonCatalogData", "MonsterData", "MonsterStatData", "CombatFormulaData", "ExplorationNumericRuleData")},
    "league": {"words": ("리그", "다이아", "승격", "진행권"),
               "tables": ("LeagueRuleData", "LeagueTierData", "SnapshotNpcMemberData")},
    "economy": {"words": ("메소", "돈", "재화", "부족", "수익", "보상"),
                "tables": ("SettlementRuleData", "MonsterDropData", "LifecycleJobData", "ShopProductData", "ResourceLedgerData")},
}

AGENT_GUIDE = """# AI 레벨디자인 작업 계약

사용자 의도 원문은 intent.txt가 최상위 요구다. 이 도구는 그 표현을 임의의 숫자로 확정하지 않는다.
intent_contract.json의 matched_topics는 검색 힌트이며 분석 결론·권장 변경량이 아니다.

## 입력을 읽는 순서
1. evidence.json: 실행 범위, UNKNOWN, 유저 시간 가정, 소스/시나리오 해시.
2. summary.json: 전체 표본을 포함한 목표별 달성률과 P10/P50/P90, 재화 순변동, 관측 병목.
3. data/atlas.json 및 knobs.csv: 실제 CSV 행 선택자·열·JSON 포인터·현재값·소스 위치.
4. baseline_report/events.jsonl·characters.csv·skill_slots.csv·resource_flows.csv: 캐릭터별 성장, 숙련도와 시간 순서.
5. baseline_report/resource_reconciliation.csv: 시작 잔액과 실제 순변동, 종료 잔액의 보존 대조. 샘플 평균을 확정 규칙처럼 사용하지 않는다.

## 주관적 의도를 수치화하기
사용자가 "초반은 시원하게, 2차 승급은 너무 지루하지 않게"라고 했다면:
- 어떤 유저 프로필과 접속시간에 관한 말인지 구분한다.
- 초반의 목표 사건, P50/P90 달성 시간, 첫 목표 스킬 조합, 허용 실패율로 분해한다.
- 결정되지 않은 숫자는 목표 제안이라고 명시한다. 기존 통계를 목표와 혼동하지 않는다.
- goals.example.json 형식을 사용해 명시적 목표를 작성하고 rationale에 의도와의 연결을 설명한다.
- 한 번에 원인이 다른 많은 수치를 바꾸지 말고 같은 초기 계정/시드/행동 정책으로 영향도를 비교한다.

## 변경과 검증
overlay.example.json은 형태 예시다. base_snapshot_id, selector, old_value는 반드시 현재 입력에서 가져온다.
overlay는 별도 분석 스냅샷만 생성한다. 게임 원본 CSV를 쓰지 않는다. 코드 계약·ID·폐기 필드·상품 활성화를
숫자 목표를 맞추기 위한 수단으로 바꾸지 않는다. 실제 수치 변경은 사용자 요청 범위 안에서 별도 검토한다.

`python -B -m tools.msw.balance overlay --snapshot <baseline> --changes <overlay.json> --out <candidate_inputs>`
`python -B -m tools.msw.balance run --snapshot <candidate_inputs> --scenario <same_scenario.json> --out <candidate_run>`
`python -B -m tools.msw.balance compare --baseline <baseline_report.json> --candidate <candidate_report.json> --goals <goals.json> --out <comparison>`

현재 첫 전투 bank의 소스 의존성은 전체 스냅샷 해시로 보수적으로 고정한다. source/CSV 변경 후
같은 bank를 강제로 사용하지 않는다. 정확 캐시는 seed를 포함하고, 조건부 분포 셀은 source seed와
분석 추출 seed를 분리한다. 확인되지 않은 부분 무효화를 안전하다고 가정하지 않는다.
unsupported, failed, censored를 서로 다르게 처리한다. UNKNOWN을 목표 달성 또는 느린 유저로 채우지 않는다.
일부 완료자만 평균을 내서 P90이라고 제시하지 않는다. 실제 전투력 하나로 승률을 합성하지 않는다.

HYBRID/BULK_FAST 결과에서는 fidelity_manifest.json과 accuracy_report.json을 먼저 읽는다.
원본 정산 성공은 근사 전투의 정확도 증거가 아니다. PREVIEW 비교의 숫자 개선과 후보 순위는 탐색용이며,
독립 정밀 검증 없이 최종 개선으로 인증하지 않는다. 빠른 사건의 정확 재평가는 과거 근사 승패의 재현이 아니다.

## 최종 제안에 포함할 것
원래 의도 → 명시 목표 → 기존 관측치 → 변경한 정확한 셀 → 동일 시드 비교 → 영향받은 다른 목표 → 검증 한계.
막힘 이유가 재료·경험치·대기·접속시간에 동시에 걸리면 병목 시간을 단순 합산하지 않는다.
무료 결정과 유료 결정, 메소와 다른 재료, 일회성 초기 지급과 반복 공급을 혼동하지 않는다.
원본/후보 전체 데이터와 보고서를 보존하고, 입력 버전이 바뀌면 기존 결과를 최신이라고 부르지 않는다.
"""


def create_pack(snapshot, report: dict, intent: str, output: Path) -> dict:
    if not isinstance(intent, str) or not intent.strip() or len(intent) > 50000:
        raise InputError("Provide 1..50000 characters of original design intent")
    if report.get("snapshot_id") != snapshot.snapshot_id:
        raise InputError("Report and catalog snapshot differ; an agent must not tune stale inputs")
    atlas = build_atlas(snapshot)
    output.mkdir(parents=True, exist_ok=True)
    write_atlas(atlas, output / "data")
    matched = [{"topic": key, "matched_words": [w for w in info["words"] if w in intent],
                "tables": list(info["tables"])} for key, info in INTENT_TOPICS.items() if any(w in intent for w in info["words"])]
    selected_tables = {table for topic in matched for table in topic["tables"]}
    relevant = [knob for knob in atlas["knobs"] if knob["table"] in selected_tables
                and knob["guardrails"]["eligible_for_numeric_overlay"]]
    contract = {"schema_version": 1, "original_intent": intent, "snapshot_id": snapshot.snapshot_id,
                "scenario_hash": report.get("scenario_hash"), "matched_topics": matched,
                "numeric_targets": [], "numeric_targets_status": "AI_TO_PROPOSE_EXPLICITLY_NOT_AUTOINFERRED",
                "prohibited_inferences": ["target averages as actual rewards", "recommended power as win probability",
                                           "CPU time as player time", "unsupported path as slow player"],
                "source_change_policy": "ANALYSIS_OVERLAY_ONLY"}
    write_json(output / "intent_contract.json", contract)
    write_json(output / "evidence.json", {"report_status": report.get("status"), "snapshot_id": snapshot.snapshot_id,
                                         "scenario": report.get("scenario"), "coverage": report.get("coverage"),
                                         "warnings": report.get("warnings"), "execution": report.get("execution"),
                                         "fidelity_manifest": report.get("fidelity_manifest"),
                                         "performance": report.get("performance"),
                                         "model_invalidation": "WHOLE_SOURCE_SNAPSHOT_CONSERVATIVE_NO_PARTIAL_REUSE_CERTIFICATION"})
    write_json(output / "fidelity_manifest.json", report.get("fidelity_manifest", {}))
    write_json(output / "summary.json", report["summary"])
    # Keep the exact observed account/slot/ledger evidence with the intent. A
    # summary-only packet cannot support detailed downstream level design.
    write_report(report, output / "baseline_report")
    write_atlas(atlas, output / "baseline_report" / "data")
    write_csv(output / "intent_related_knobs.csv", relevant)
    (output / "intent.txt").write_text(intent, encoding="utf-8")
    (output / "AGENT_WORKFLOW.md").write_text(AGENT_GUIDE, encoding="utf-8")
    write_json(output / "goals.example.json", {"schema_version": 1, "goals": [{"id": "REPLACE_WITH_EXPLICIT_GOAL",
               "profile_id": report["summary"]["profiles"][0]["profile_id"] if report["summary"]["profiles"] else "PROFILE_ID",
               "target_id": "TARGET_ID_FROM_REPORT", "statistic": "p50_days", "operator": "<=", "value": None,
               "priority": "hard", "rationale": "사용자 의도와 수치 기준의 연결을 작성. null은 미확정이며 실행 시 거절됨."}]})
    write_json(output / "overlay.example.json", {"schema_version": 1, "base_snapshot_id": snapshot.snapshot_id,
               "intent": intent, "changes": [{"table": "TABLE_FROM_ATLAS", "selector": {"ruleId": "EXACT_ROW_ID"},
                "column": "COLUMN_FROM_ATLAS", "old_value": None, "new_value": None,
                "rationale": "형식 예시이며 실행 불가. 실제 출처와 목표를 근거로 셀을 선택."}]})
    result = {"status": "READY_FOR_EVIDENCE_BASED_AGENT_REVIEW", "snapshot_id": snapshot.snapshot_id,
              "detailed_evidence_path": "baseline_report/report.json",
              "tool_source_hashes": report.get("execution", {}).get("tool_source_hashes"),
              "matched_topic_count": len(matched), "relevant_numeric_cells": len(relevant),
              "automatic_balance_changes": False, "numeric_goal_guessing": False}
    write_json(output / "pack_manifest.json", result)
    return result
