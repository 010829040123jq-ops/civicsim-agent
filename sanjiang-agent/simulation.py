from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from agents import ChildMonitorAgent, ElderAgent, ResidentAgent


BASE_DIR = Path(__file__).resolve().parent
RESIDENTS_PATH = "data/residents.json"
WELL_PATH = "data/well.json"
PROPOSALS_PATH = "data/proposals.json"
SIMULATION_LOG_PATH = "data/simulation_log.json"
THREE_SCENARIOS_PATH = "data/three_scenarios.json"
DEFAULT_PROPOSAL_ID = "cover_filter"


def _resolve_path(path: str) -> Path:
    return BASE_DIR / path


def load_json(path: str) -> Any:
    file_path = _resolve_path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"JSON 文件不存在: {file_path}")

    try:
        with file_path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON 文件格式错误: {file_path}，位置 line {exc.lineno}, column {exc.colno}") from exc


def load_three_scenarios() -> list[dict[str, Any]]:
    scenarios = load_json(THREE_SCENARIOS_PATH)
    if not isinstance(scenarios, list):
        raise ValueError(f"{THREE_SCENARIOS_PATH} 必须是 JSON 数组。")
    if not all(isinstance(scenario, dict) for scenario in scenarios):
        raise ValueError(f"{THREE_SCENARIOS_PATH} 中的每个方案都必须是 JSON 对象。")
    return scenarios


def get_scenario_result(scenario_id: str) -> dict[str, Any]:
    scenarios = load_three_scenarios()
    scenario = next((item for item in scenarios if item.get("id") == scenario_id), None)
    if scenario is None:
        available_ids = ", ".join(str(item.get("id", "unknown")) for item in scenarios)
        raise ValueError(f"未找到三方案看板场景 scenario_id={scenario_id}。可用场景: {available_ids}")

    agents = scenario.get("agents", [])
    if not isinstance(agents, list):
        raise ValueError(f"场景 {scenario_id} 的 agents 必须是 JSON 数组。")

    supports = []
    for agent in agents:
        if not isinstance(agent, dict):
            raise ValueError(f"场景 {scenario_id} 的每个 agent 都必须是 JSON 对象。")
        try:
            supports.append(float(agent.get("support", 0.0)))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"场景 {scenario_id} 中 agent={agent.get('id', 'unknown')} 的 support 必须是数字。") from exc

    avg_support = round(sum(supports) / len(supports), 2) if supports else 0.0
    summary = {
        "avg_support": avg_support,
        "support_count": sum(1 for support in supports if support >= 0.6),
        "neutral_count": sum(1 for support in supports if 0.4 <= support < 0.6),
        "oppose_count": sum(1 for support in supports if support < 0.4),
    }

    return {
        "id": scenario.get("id", ""),
        "name": scenario.get("name", "未命名方案"),
        "short_name": scenario.get("short_name", ""),
        "leader": scenario.get("leader", ""),
        "core_interest": scenario.get("core_interest", ""),
        "measures": scenario.get("measures", ""),
        "funding": scenario.get("funding", ""),
        "culture_attitude": scenario.get("culture_attitude", ""),
        "period": scenario.get("period", ""),
        "sentiment": scenario.get("sentiment", ""),
        "keywords": scenario.get("keywords", []),
        "agents": agents,
        "summary": summary,
    }


def list_scenario_options() -> dict[str, str]:
    return {
        str(scenario.get("name") or scenario.get("id") or "未命名方案"): str(scenario.get("id", ""))
        for scenario in load_three_scenarios()
    }


def compare_scenarios() -> list[dict[str, Any]]:
    rows = []
    for scenario in load_three_scenarios():
        result = get_scenario_result(str(scenario.get("id", "")))
        summary = result["summary"]
        rows.append(
            {
                "方案": result["name"],
                "平均支持率": summary["avg_support"],
                "支持人数": summary["support_count"],
                "中立人数": summary["neutral_count"],
                "反对人数": summary["oppose_count"],
                "情感倾向": result["sentiment"],
                "关键词": "、".join(str(keyword) for keyword in result["keywords"]),
            }
        )
    return rows


def save_json(path: str, data: Any) -> None:
    file_path = _resolve_path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with file_path.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")


def append_simulation_log(result: Dict[str, Any]) -> None:
    log_path = _resolve_path(SIMULATION_LOG_PATH)
    if log_path.exists():
        log_data = load_json(SIMULATION_LOG_PATH)
        if not isinstance(log_data, list):
            log_data = []
    else:
        log_data = []

    elder = result.get("elder_evaluation", {})
    proposal = result.get("proposal", {})
    children = result.get("children_report", {})
    log_data.append(
        {
            "timestamp": result.get("timestamp"),
            "proposal_id": proposal.get("id"),
            "proposal_name": proposal.get("name"),
            "intervention": result.get("intervention", "none"),
            "intervention_label": result.get("intervention_label", "未干预"),
            "avg_support": elder.get("avg_support", 0.0),
            "support_count": elder.get("support_count", 0),
            "neutral_count": elder.get("neutral_count", 0),
            "oppose_count": elder.get("oppose_count", 0),
            "decision": elder.get("decision", ""),
            "water_status": children.get("status", ""),
        }
    )
    save_json(SIMULATION_LOG_PATH, log_data)


def _as_float(value: Any, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _normalize_resident(raw: Dict[str, Any], index: int) -> Dict[str, Any]:
    return {
        "id": str(raw.get("id") or f"resident_{index + 1:03d}"),
        "name": str(raw.get("name") or f"居民{index + 1}"),
        "role": str(raw.get("role") or "村民代表"),
        "culture_concern": _as_float(raw.get("culture_concern"), 0.5),
        "distance_m": _as_float(raw.get("distance_m"), 50.0),
        "diarrhea_rate": _as_float(raw.get("diarrhea_rate"), 0.2),
        "trust_government": _as_float(raw.get("trust_government"), 0.5),
        "conformity": _as_float(raw.get("conformity"), 0.5),
    }


def _normalize_proposal(raw: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": str(raw.get("id") or "unknown"),
        "name": str(raw.get("name") or "未命名方案"),
        "description": str(raw.get("description") or "暂无方案说明。"),
        "cost_level": _as_float(raw.get("cost_level"), 0.5),
        "cultural_sensitivity": _as_float(raw.get("cultural_sensitivity"), 0.5),
        "health_effect": _as_float(raw.get("health_effect"), 0.0),
        "convenience_effect": _as_float(raw.get("convenience_effect"), 0.0),
    }


def _normalize_well(raw: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "location": str(raw.get("location") or "广西三江侗寨古井"),
        "history": str(raw.get("history") or "暂无历史说明。"),
        "turbidity": int(_as_float(raw.get("turbidity"), 3)),
        "rainy_season_risk": _as_float(raw.get("rainy_season_risk"), 0.5),
        "dry_season_risk": _as_float(raw.get("dry_season_risk"), 0.3),
        "historical_diarrhea_rate": _as_float(raw.get("historical_diarrhea_rate"), 0.2),
        "cultural_value": _as_float(raw.get("cultural_value"), 0.8),
    }


def _find_proposal(proposals: List[Dict[str, Any]], proposal_id: str) -> Dict[str, Any]:
    for proposal in proposals:
        if proposal.get("id") == proposal_id:
            return proposal
    available_ids = ", ".join(str(item.get("id", "unknown")) for item in proposals)
    raise ValueError(f"未找到方案 proposal_id={proposal_id}。可用方案: {available_ids}")


def _average_support(results: List[Dict[str, Any]]) -> float:
    if not results:
        return 0.5
    return round(sum(float(result.get("support", 0.0)) for result in results) / len(results), 2)


def _clamp(value: float, lower: float = 0.0, upper: float = 1.0) -> float:
    return max(lower, min(upper, value))


def _attitude(support: float) -> str:
    if support >= 0.65:
        return "支持"
    if support >= 0.45:
        return "观望"
    return "反对"


def _intervention_label(intervention: str | None) -> str:
    labels = {
        "none": "未干预",
        "village_meeting": "召开鼓楼议事会",
        "blessing_ritual": "增加传统祈福仪式",
        "woman_leader_explanation": "妇女主任带头解释",
        "pilot_first": "先做小范围试点",
    }
    return labels.get(intervention or "none", "未干预")


def _apply_intervention_to_inputs(
    residents: List[Dict[str, Any]],
    proposal: Dict[str, Any],
    intervention: str | None,
) -> tuple[List[Dict[str, Any]], Dict[str, Any]]:
    adjusted_residents = [resident.copy() for resident in residents]
    adjusted_proposal = proposal.copy()

    if intervention == "village_meeting":
        for resident in adjusted_residents:
            resident["trust_government"] = _clamp(float(resident.get("trust_government", 0.5)) + 0.1)
    elif intervention == "blessing_ritual":
        for resident in adjusted_residents:
            concern = float(resident.get("culture_concern", 0.5))
            if concern >= 0.65:
                resident["culture_concern"] = _clamp(concern - 0.15)
    elif intervention == "pilot_first":
        adjusted_proposal["cost_level"] = _clamp(float(adjusted_proposal.get("cost_level", 0.5)) * 0.65)
        adjusted_proposal["cultural_sensitivity"] = _clamp(float(adjusted_proposal.get("cultural_sensitivity", 0.5)) * 0.65)

    return adjusted_residents, adjusted_proposal


def _apply_intervention_to_results(
    results: List[Dict[str, Any]],
    intervention: str | None,
) -> List[Dict[str, Any]]:
    if intervention != "woman_leader_explanation":
        return results

    adjusted_results = []
    for result in results:
        item = result.copy()
        if item.get("attitude") == "观望":
            new_support = round(_clamp(float(item.get("support", 0.0)) + 0.1), 2)
            item["support"] = new_support
            item["attitude"] = _attitude(new_support)
            item["reason"] = item.get("reason", "") + " 妇女主任带头解释后，观望居民对卫生收益和维护安排更清楚，支持度有所提升。"
        adjusted_results.append(item)
    return adjusted_results


def run_simulation(proposal_id: str = DEFAULT_PROPOSAL_ID, intervention: str | None = None) -> Dict[str, Any]:
    intervention = intervention or "none"
    residents_data = load_json(RESIDENTS_PATH)
    proposals_data = load_json(PROPOSALS_PATH)
    well_data = load_json(WELL_PATH)

    if not isinstance(residents_data, list):
        residents_data = []
    if not isinstance(proposals_data, list) or not proposals_data:
        raise ValueError("data/proposals.json 必须是非空数组，至少包含一个改造方案。")
    if not isinstance(well_data, dict):
        well_data = {}

    residents = [_normalize_resident(item if isinstance(item, dict) else {}, index) for index, item in enumerate(residents_data)]
    proposals = [_normalize_proposal(item if isinstance(item, dict) else {}) for item in proposals_data]
    well = _normalize_well(well_data)
    proposal = _find_proposal(proposals, proposal_id)
    adjusted_residents, adjusted_proposal = _apply_intervention_to_inputs(residents, proposal, intervention)

    agents = [ResidentAgent(resident) for resident in adjusted_residents]

    first_round = [agent.decide(adjusted_proposal, avg_previous_support=0.5) for agent in agents]
    first_round_avg_support = _average_support(first_round)

    second_round = [
        agent.decide(adjusted_proposal, avg_previous_support=first_round_avg_support)
        for agent in agents
    ]
    second_round = _apply_intervention_to_results(second_round, intervention)

    children_report = ChildMonitorAgent().report(well)
    elder_evaluation = ElderAgent().evaluate(second_round, adjusted_proposal)

    result = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "intervention": intervention,
        "intervention_label": _intervention_label(intervention),
        "proposal": {
            "id": proposal.get("id", "unknown"),
            "name": proposal.get("name", "未命名方案"),
            "description": proposal.get("description", "暂无方案说明。"),
        },
        "residents": second_round,
        "children_report": children_report,
        "elder_evaluation": elder_evaluation,
    }

    append_simulation_log(result)
    return result
