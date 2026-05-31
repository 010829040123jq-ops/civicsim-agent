from __future__ import annotations

from typing import Any, Dict, List


def _clamp(value: float, lower: float = 0.0, upper: float = 1.0) -> float:
    return max(lower, min(upper, value))


class ResidentAgent:
    """Simulates one resident's support for a well improvement proposal."""

    def __init__(self, profile: Dict[str, Any]):
        self.id: str = profile["id"]
        self.name: str = profile["name"]
        self.role: str = profile["role"]
        self.culture_concern: float = float(profile["culture_concern"])
        self.distance_m: float = float(profile["distance_m"])
        self.diarrhea_rate: float = float(profile["diarrhea_rate"])
        self.trust_government: float = float(profile["trust_government"])
        self.conformity: float = float(profile["conformity"])

    def decide(self, proposal: Dict[str, Any], avg_previous_support: float = 0.5) -> Dict[str, Any]:
        support = (
            0.5
            - self.culture_concern * 0.3
            - (self.distance_m / 100) * 0.2
            + self.trust_government * 0.2
            + self.conformity * avg_previous_support * 0.1
            + self.diarrhea_rate * 0.2
        )

        health_effect = float(proposal.get("health_effect", 0.0))
        cultural_sensitivity = float(proposal.get("cultural_sensitivity", 0.0))
        convenience_effect = float(proposal.get("convenience_effect", 0.0))
        cost_level = float(proposal.get("cost_level", 0.0))

        support += health_effect * 0.28
        support -= cultural_sensitivity * self.culture_concern * 0.25
        support += convenience_effect * 0.18
        support -= cost_level * 0.08

        support = round(_clamp(support), 2)
        attitude = self._attitude(support)

        return {
            "id": self.id,
            "name": self.name,
            "role": self.role,
            "support": support,
            "attitude": attitude,
            "reason": self._reason(proposal, support, attitude),
        }

    @staticmethod
    def _attitude(support: float) -> str:
        if support >= 0.65:
            return "支持"
        if support >= 0.45:
            return "观望"
        return "反对"

    def _reason(self, proposal: Dict[str, Any], support: float, attitude: str) -> str:
        culture_text = "文化顾虑较高" if self.culture_concern >= 0.65 else "文化顾虑较低"
        distance_text = "离古井很近" if self.distance_m <= 40 else "离古井较远"
        health_text = "家中腹泻记录偏高" if self.diarrhea_rate >= 0.3 else "家中近期健康风险记录不高"
        trust_text = "对居委会较信任" if self.trust_government >= 0.65 else "对统一改造仍需要更多说明"

        health_effect = float(proposal.get("health_effect", 0.0))
        cultural_sensitivity = float(proposal.get("cultural_sensitivity", 0.0))
        convenience_effect = float(proposal.get("convenience_effect", 0.0))
        cost_level = float(proposal.get("cost_level", 0.0))

        proposal_notes: List[str] = []
        if health_effect >= 0.7:
            proposal_notes.append("健康改善明显")
        elif health_effect >= 0.35:
            proposal_notes.append("健康改善适中")
        else:
            proposal_notes.append("健康改善有限")

        if cultural_sensitivity >= 0.6:
            proposal_notes.append("但对古井传统形态影响较大")
        elif cultural_sensitivity >= 0.3:
            proposal_notes.append("对传统使用方式有一定影响")
        else:
            proposal_notes.append("对传统外观影响较小")

        if convenience_effect < -0.1:
            proposal_notes.append("取水便利性会下降")
        elif convenience_effect > 0.05:
            proposal_notes.append("取水便利性有所提升")

        if cost_level >= 0.7:
            proposal_notes.append("费用压力较高")

        return (
            f"{self.name}是{self.role}，{culture_text}，{distance_text}，{health_text}，{trust_text}。"
            f"方案“{proposal.get('name', '未知方案')}”{'，'.join(proposal_notes)}，"
            f"因此当前态度为{attitude}，支持度约为{support:.2f}。"
        )


class ElderAgent:
    """Aggregates resident attitudes and gives a village-level suggestion."""

    def evaluate(self, resident_results: List[Dict[str, Any]], proposal: Dict[str, Any]) -> Dict[str, Any]:
        if not resident_results:
            avg_support = 0.0
        else:
            avg_support = round(
                sum(float(result["support"]) for result in resident_results) / len(resident_results),
                2,
            )

        support_count = sum(1 for result in resident_results if result["attitude"] == "支持")
        neutral_count = sum(1 for result in resident_results if result["attitude"] == "观望")
        oppose_count = sum(1 for result in resident_results if result["attitude"] == "反对")

        if avg_support < 0.5:
            decision = "暂缓施工"
            suggestion = (
                f"方案“{proposal.get('name', '未知方案')}”当前支持率不足，建议先开鼓楼议事会，"
                "让老人、妇女代表和近井住户充分说明顾虑，再讨论是否调整方案。"
            )
        elif avg_support < 0.7:
            decision = "沟通后试点"
            suggestion = (
                f"方案“{proposal.get('name', '未知方案')}”已有一定基础，但仍需增加祈福仪式、老人沟通和小范围试点，"
                "先降低文化冲突，再逐步扩大改造。"
            )
        else:
            decision = "分阶段推进"
            suggestion = (
                f"方案“{proposal.get('name', '未知方案')}”获得较高支持，建议按加固井口、改善水质、完善排水的顺序分阶段推进，"
                "并公开维护责任和后续监测结果。"
            )

        return {
            "avg_support": avg_support,
            "support_count": support_count,
            "neutral_count": neutral_count,
            "oppose_count": oppose_count,
            "decision": decision,
            "suggestion": suggestion,
        }


class ChildMonitorAgent:
    """Simulates children's daily observation of well water clarity."""

    def report(self, well_data: Dict[str, Any]) -> Dict[str, Any]:
        clarity_score = int(well_data.get("turbidity", 3))
        clarity_score = int(_clamp(clarity_score, 1, 5))

        if clarity_score >= 4:
            status = "正常"
            report = f"今日水清澈度 {clarity_score}/5，井水看起来较清，建议继续保持井口清扫和日常记录。"
        elif clarity_score >= 3:
            status = "需观察"
            report = f"今日水清澈度 {clarity_score}/5，水体略有浑浊，建议继续观察雨后变化并提醒村民烧开饮用水。"
        else:
            status = "建议上报"
            report = f"今日水清澈度 {clarity_score}/5，浑浊情况明显，建议儿童监测小组记录照片并上报居委会。"

        return {
            "clarity_score": clarity_score,
            "status": status,
            "report": report,
        }
