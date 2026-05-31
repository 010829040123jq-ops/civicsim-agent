from __future__ import annotations

from html import escape
from typing import Any, Dict, List

import streamlit as st

try:
    import plotly.graph_objects as go
except ImportError:  # pragma: no cover
    go = None

from simulation import (
    DEFAULT_PROPOSAL_ID,
    PROPOSALS_PATH,
    RESIDENTS_PATH,
    SIMULATION_LOG_PATH,
    THREE_SCENARIOS_PATH,
    WELL_PATH,
    compare_scenarios,
    get_scenario_result,
    list_scenario_options,
    load_json,
    load_three_scenarios,
    run_simulation,
)


PRIMARY_COLOR = "#1B4F6B"
GREEN = "#15803D"
ORANGE = "#D97706"
RED = "#DC2626"


st.set_page_config(
    page_title="三江古井公共卫生治理 AI Agent 决策模拟器",
    page_icon="🏞️",
    layout="wide",
)


st.markdown(
    f"""
    <style>
        .stApp {{ background: linear-gradient(180deg, #F4FAFC 0%, #FFFFFF 58%); }}
        .main .block-container {{ padding-top: 1.5rem; padding-bottom: 3rem; }}
        .hero {{
            background: linear-gradient(135deg, {PRIMARY_COLOR} 0%, #2F7C8A 100%);
            color: #FFFFFF;
            border-radius: 10px;
            padding: 1.35rem 1.5rem;
            margin-bottom: 1.25rem;
            box-shadow: 0 12px 30px rgba(27, 79, 107, 0.18);
        }}
        .hero h1 {{ font-size: 2rem; line-height: 1.25; margin: 0 0 0.45rem 0; }}
        .hero p {{ color: #E6F4F7; font-size: 1.08rem; margin: 0; }}
        .panel {{
            background: #FFFFFF;
            border: 1px solid #D8E6ED;
            border-radius: 10px;
            padding: 1rem 1.1rem;
            margin-bottom: 1rem;
            box-shadow: 0 8px 22px rgba(15, 23, 42, 0.05);
        }}
        .panel-title {{ color: {PRIMARY_COLOR}; font-weight: 800; font-size: 1.06rem; margin-bottom: 0.45rem; }}
        .muted {{ color: #64748B; font-size: 0.92rem; }}
        .resident-card {{
            background: #FFFFFF;
            border: 1px solid #D8E6ED;
            border-left: 6px solid var(--attitude-color);
            border-radius: 10px;
            padding: 1rem;
            margin-bottom: 0.85rem;
            box-shadow: 0 7px 20px rgba(15, 23, 42, 0.05);
        }}
        .resident-head {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 0.8rem; }}
        .resident-name {{ color: {PRIMARY_COLOR}; font-size: 1.12rem; font-weight: 800; }}
        .tag {{
            background: var(--tag-bg);
            color: var(--attitude-color);
            border: 1px solid var(--tag-border);
            border-radius: 999px;
            padding: 0.2rem 0.65rem;
            font-weight: 800;
            white-space: nowrap;
        }}
        .support-line {{ color: #334155; font-weight: 700; margin: 0.55rem 0 0.25rem 0; }}
        .reason {{ color: #334155; line-height: 1.65; margin-top: 0.55rem; }}
        .decision-card {{
            background: #FFFFFF;
            border: 1px solid #CFE2EA;
            border-left: 6px solid {PRIMARY_COLOR};
            border-radius: 10px;
            padding: 1rem 1.15rem;
            box-shadow: 0 8px 22px rgba(27, 79, 107, 0.08);
        }}
        .child-card {{
            background: #F8FCFD;
            border: 1px solid #D8E6ED;
            border-left: 6px solid #0E7490;
            border-radius: 10px;
            padding: 1rem 1.15rem;
        }}
        .scenario-overview {{
            background: #FFFFFF;
            border: 1px solid #CFE2EA;
            border-left: 6px solid {PRIMARY_COLOR};
            border-radius: 10px;
            padding: 1rem 1.15rem;
            box-shadow: 0 8px 22px rgba(27, 79, 107, 0.08);
        }}
        .scenario-overview h2 {{ color: {PRIMARY_COLOR}; font-size: 1.45rem; margin: 0 0 0.7rem 0; }}
        .detail-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.65rem 1.1rem; }}
        .detail-item {{ color: #334155; line-height: 1.55; }}
        .detail-item strong {{ color: {PRIMARY_COLOR}; }}
        .keyword-wrap {{ display: flex; flex-wrap: wrap; gap: 0.55rem; margin: 0.65rem 0 1rem; }}
        .keyword-chip {{
            background: #E6F4F7;
            border: 1px solid #B8DDE4;
            border-radius: 999px;
            color: {PRIMARY_COLOR};
            font-weight: 700;
            padding: 0.28rem 0.72rem;
        }}
        .quote {{ color: #334155; line-height: 1.7; margin-top: 0.65rem; }}
        .insight-card {{
            background: #FFFFFF;
            border: 1px solid #CFE2EA;
            border-left: 6px solid {PRIMARY_COLOR};
            border-radius: 10px;
            padding: 1rem 1.15rem;
            margin: 0.65rem 0 1rem;
            box-shadow: 0 8px 22px rgba(27, 79, 107, 0.08);
        }}
        .insight-card.recommend {{ border-left-color: {GREEN}; background: #F7FCF8; }}
        .insight-card.conflict {{ border-left-color: {ORANGE}; background: #FFFCF7; }}
        .insight-title {{ color: {PRIMARY_COLOR}; font-size: 1.08rem; font-weight: 800; margin-bottom: 0.45rem; }}
        .insight-line {{ color: #334155; line-height: 1.65; margin-top: 0.25rem; }}
        .section-kicker {{ color: {PRIMARY_COLOR}; font-weight: 800; letter-spacing: 0; margin-top: 0.4rem; }}
    </style>
    """,
    unsafe_allow_html=True,
)


def safe_load_json(path: str, fallback: Any) -> Any:
    try:
        return load_json(path)
    except (FileNotFoundError, ValueError) as exc:
        st.error(str(exc))
        return fallback


def proposal_options(proposals: List[Dict[str, Any]]) -> Dict[str, str]:
    return {proposal.get("name", proposal.get("id", "未命名方案")): proposal.get("id", "") for proposal in proposals}


def attitude_color(attitude: str) -> str:
    if "支持" in attitude:
        return GREEN
    if "中立" in attitude or attitude == "观望":
        return ORANGE
    return RED


def attitude_bg(attitude: str) -> str:
    color = attitude_color(attitude)
    if color == GREEN:
        return "#ECFDF3"
    if color == ORANGE:
        return "#FFF7ED"
    return "#FEF2F2"


def render_top() -> None:
    st.markdown(
        """
        <div class="hero">
            <h1>三江古井公共卫生治理 AI Agent 决策模拟器</h1>
            <p>用多角色 Agent 模拟文化顾虑、公共卫生风险与居民参与之间的治理平衡</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_panel(title: str, body: str) -> None:
    st.markdown(
        f"""
        <div class="panel">
            <div class="panel-title">{escape(title)}</div>
            <div class="muted">{escape(body)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_well_scene(well: Dict[str, Any], selected_proposal: Dict[str, Any]) -> None:
    st.markdown('<div class="section-kicker">古井场景与治理方案</div>', unsafe_allow_html=True)
    render_panel(
        "场景简述",
        "广西三江侗寨古井既是公共用水点，也是寨内文化记忆空间。改造方案需要同时回应卫生风险、老人顾虑和日常取水便利。",
    )
    render_panel(
        "当前古井状态",
        f"{well.get('location', '广西三江侗寨古井')}。水清澈度 {well.get('turbidity', 3)}/5，雨季风险 {float(well.get('rainy_season_risk', 0)) * 100:.0f}%，文化价值 {float(well.get('cultural_value', 0)) * 100:.0f}%。",
    )
    render_panel(
        f"当前方案：{selected_proposal.get('name', '未选择方案')}",
        selected_proposal.get("description", "请在左侧选择一个改造方案。"),
    )


def render_metric_grid(result: Dict[str, Any] | None, well: Dict[str, Any]) -> None:
    if result:
        elder = result["elder_evaluation"]
        children = result["children_report"]
        metrics = [
            ("平均支持率", f"{elder['avg_support'] * 100:.0f}%"),
            ("支持 / 观望 / 反对", f"{elder['support_count']} / {elder['neutral_count']} / {elder['oppose_count']}"),
            ("治理判断", elder["decision"]),
            ("儿童水质状态", children["status"]),
        ]
    else:
        metrics = [
            ("居民 Agent", "5 户"),
            ("水清澈度", f"{well.get('turbidity', 3)}/5"),
            ("雨季风险", f"{float(well.get('rainy_season_risk', 0)) * 100:.0f}%"),
            ("文化价值", f"{float(well.get('cultural_value', 0)) * 100:.0f}%"),
        ]

    st.markdown("### 核心指标")
    columns = st.columns(4)
    for column, (label, value) in zip(columns, metrics):
        with column:
            st.metric(label, value)


def render_resident_baseline(residents: List[Dict[str, Any]]) -> None:
    st.markdown('<div class="section-kicker">居民基础画像</div>', unsafe_allow_html=True)
    table_rows = [
        {
            "姓名": item.get("name", "居民"),
            "角色": item.get("role", "村民代表"),
            "文化顾虑": item.get("culture_concern", 0.5),
            "距离古井(米)": item.get("distance_m", 0),
            "腹泻记录": item.get("diarrhea_rate", 0.0),
            "信任度": item.get("trust_government", 0.5),
            "从众倾向": item.get("conformity", 0.5),
        }
        for item in residents
    ]
    st.dataframe(table_rows, width="stretch", hide_index=True)


def render_resident_cards(residents: List[Dict[str, Any]]) -> None:
    st.markdown('<div class="section-kicker">居民 Agent 决策卡片</div>', unsafe_allow_html=True)
    for resident in residents:
        attitude = resident["attitude"]
        color = attitude_color(attitude)
        bg = attitude_bg(attitude)
        support_pct = resident["support"] * 100
        st.markdown(
            f"""
            <div class="resident-card" style="--attitude-color:{color};--tag-bg:{bg};--tag-border:{color}33;">
                <div class="resident-head">
                    <div>
                        <div class="resident-name">{escape(resident['name'])}</div>
                        <div class="muted">{escape(resident['role'])}</div>
                    </div>
                    <div class="tag">{escape(attitude)}</div>
                </div>
                <div class="support-line">支持度 {support_pct:.0f}%</div>
                <div class="reason">{escape(resident['reason'])}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.progress(float(resident["support"]))


def render_decision_card(elder: Dict[str, Any]) -> None:
    color = GREEN if elder["avg_support"] >= 0.7 else ORANGE if elder["avg_support"] >= 0.5 else RED
    st.markdown('<div class="section-kicker">寨老/居委会决策建议卡片</div>', unsafe_allow_html=True)
    st.markdown(
        f"""
        <div class="decision-card" style="border-left-color:{color};">
            <div class="panel-title">{escape(elder['decision'])}</div>
            <div class="reason">{escape(elder['suggestion'])}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_child_card(children: Dict[str, Any]) -> None:
    st.markdown('<div class="section-kicker">儿童监测：低成本持续监督卡片</div>', unsafe_allow_html=True)
    st.markdown(
        f"""
        <div class="child-card">
            <div class="panel-title">水清澈度 {children['clarity_score']}/5 · {escape(children['status'])}</div>
            <div class="reason">{escape(children['report'])}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


INTERVENTION_OPTIONS = {
    "召开鼓楼议事会": "village_meeting",
    "增加传统祈福仪式": "blessing_ritual",
    "让妇女主任带头解释": "woman_leader_explanation",
    "先做小范围试点": "pilot_first",
}


def recommended_intervention(result: Dict[str, Any]) -> str:
    avg_support = result["elder_evaluation"]["avg_support"]
    if avg_support < 0.5:
        return "召开鼓楼议事会"
    if avg_support < 0.7:
        return "增加传统祈福仪式"
    return "先做小范围试点"


def render_intervention_controls(result: Dict[str, Any], proposal_id: str) -> None:
    st.markdown('<div class="section-kicker">采纳寨老建议后重新模拟</div>', unsafe_allow_html=True)
    default_label = recommended_intervention(result)
    labels = list(INTERVENTION_OPTIONS.keys())
    selected_label = st.selectbox(
        "选择采纳方式",
        labels,
        index=labels.index(default_label) if default_label in labels else 0,
        help="规则模拟：改变信任度、文化顾虑、观望者支持度，或降低试点阶段的成本/文化冲突。",
    )
    if st.button("采纳建议，重新模拟", type="secondary", width="stretch"):
        try:
            st.session_state["intervention_result"] = run_simulation(
                proposal_id,
                intervention=INTERVENTION_OPTIONS[selected_label],
            )
        except (FileNotFoundError, ValueError) as exc:
            st.error(str(exc))


def render_intervention_comparison(before: Dict[str, Any], after: Dict[str, Any]) -> None:
    before_avg = before["elder_evaluation"]["avg_support"]
    after_avg = after["elder_evaluation"]["avg_support"]
    lift = after_avg - before_avg
    intervention_label = after.get("intervention_label", "采纳建议")

    st.markdown('<div class="section-kicker">闭环对比：采纳建议前后</div>', unsafe_allow_html=True)
    cols = st.columns(3)
    cols[0].metric("干预前平均支持率", f"{before_avg * 100:.0f}%")
    cols[1].metric("干预后平均支持率", f"{after_avg * 100:.0f}%")
    cols[2].metric("支持率提升", f"{lift * 100:+.0f}%")

    before_by_id = {item["id"]: item for item in before["residents"]}
    rows = []
    for item in after["residents"]:
        old = before_by_id.get(item["id"], {})
        rows.append(
            {
                "居民": item["name"],
                "干预前态度": old.get("attitude", "-"),
                "干预后态度": item.get("attitude", "-"),
                "支持度变化": f"{(item.get('support', 0) - old.get('support', 0)) * 100:+.0f}%",
            }
        )
    st.dataframe(rows, width="stretch", hide_index=True)

    st.success(
        f"通过{intervention_label}嵌入，方案接受度由 {before_avg * 100:.0f}% 提升至 {after_avg * 100:.0f}%。"
    )


def render_charts(result: Dict[str, Any]) -> None:
    st.markdown('<div class="section-kicker">演示图表：居民支持度与群体态度分布</div>', unsafe_allow_html=True)
    if go is None:
        st.warning("当前环境未安装 plotly。请运行 `pip install -r requirements.txt` 后查看图表。")
        return

    residents = result["residents"]
    elder = result["elder_evaluation"]
    cols = st.columns(2)

    bar = go.Figure(
        data=[
            go.Bar(
                x=[item["name"] for item in residents],
                y=[item["support"] * 100 for item in residents],
                marker_color=[attitude_color(item["attitude"]) for item in residents],
                text=[f"{item['support'] * 100:.0f}%" for item in residents],
                textposition="outside",
            )
        ]
    )
    bar.update_layout(
        title="图 1：五户居民对当前方案的支持度",
        yaxis_title="支持度(%)",
        xaxis_title="居民 Agent",
        yaxis=dict(range=[0, 100]),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=30, r=20, t=55, b=35),
    )
    cols[0].plotly_chart(bar, width="stretch")

    pie = go.Figure(
        data=[
            go.Pie(
                labels=["支持", "观望", "反对"],
                values=[elder["support_count"], elder["neutral_count"], elder["oppose_count"]],
                marker=dict(colors=[GREEN, ORANGE, RED]),
                hole=0.45,
            )
        ]
    )
    pie.update_layout(
        title="图 2：支持、观望、反对人数分布",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=20, r=20, t=55, b=25),
    )
    cols[1].plotly_chart(pie, width="stretch")


SCENARIO_RISK_REMINDERS = {
    "scenario_community": "执行持续性和义务劳动分配可能成为后续风险",
    "scenario_official": "标准化改造可能引发传统形态争议",
    "scenario_tourism": "商业化、游客扰民和文化亵渎风险较高",
}

AGENT_CONCERNS = {
    "scenario_official": {
        "resident_001": "担心标准化井盖破坏传统形态",
        "elder_001": "担心外部管理削弱寨内传统话语权",
        "child_001": "希望井盖更贴近村寨审美",
    },
    "scenario_tourism": {
        "resident_001": "担心灯光装饰和游客垃圾破坏古井用途",
        "resident_004": "担心游客扰民和用水卫生",
        "resident_005": "担心打卡开发淡化古井文化意义",
        "elder_001": "反对把古井商业化",
    },
    "scenario_community": {
        "resident_002": "担心自治维护难以长期坚持",
        "resident_003": "担心义务劳动排班增加负担",
        "child_001": "需要明确儿童参与方式",
    },
}


def recommend_scenario() -> Dict[str, Any]:
    scenarios = [get_scenario_result(str(item.get("id", ""))) for item in load_three_scenarios()]
    if not scenarios:
        raise ValueError(f"{THREE_SCENARIOS_PATH} 至少需要包含一个场景。")
    return min(
        scenarios,
        key=lambda item: (
            -float(item["summary"]["avg_support"]),
            int(item["summary"]["oppose_count"]),
            -int(item["summary"]["support_count"]),
        ),
    )


def scenario_conflict_explanation(scenario: Dict[str, Any]) -> str:
    summary = scenario["summary"]
    lowest_agents = sorted(scenario["agents"], key=lambda item: float(item.get("support", 0.0)))[:2]
    concerns = AGENT_CONCERNS.get(str(scenario.get("id", "")), {})
    agent_notes = []
    for agent in lowest_agents:
        concern = concerns.get(str(agent.get("id", "")), "仍有具体执行顾虑")
        agent_notes.append(f"{agent.get('name', '该 Agent')}（{agent.get('role', '村民代表')}）{concern}")
    named_concerns = "；".join(agent_notes)

    if int(summary["support_count"]) >= 5:
        opening = "当前方案总体接受度较高，但仍需关注中立 Agent 的执行顾虑。"
    elif int(summary["oppose_count"]) >= 3:
        opening = "当前方案存在明显冲突，主要阻力来自低支持度 Agent。"
    elif int(summary["neutral_count"]) >= 2:
        opening = "当前方案仍需要进一步沟通，观望者可能受到成本、传统或执行压力影响。"
    else:
        opening = "当前方案已有一定共识，但仍应回应关键 Agent 的具体顾虑。"
    return f"{opening}{named_concerns}。后续沟通应优先回应这些问题，再决定推进节奏。"


def render_scenario_recommendation() -> None:
    recommended = recommend_scenario()
    summary = recommended["summary"]
    scenario_name = str(recommended["name"]).split("：", 1)[-1]
    keywords = "、".join(str(keyword) for keyword in recommended["keywords"][:3])
    min_oppose_count = min(
        int(get_scenario_result(str(item.get("id", "")))["summary"]["oppose_count"])
        for item in load_three_scenarios()
    )
    oppose_reason = "反对人数最低" if int(summary["oppose_count"]) == min_oppose_count else "反对人数相对可控"
    risk = SCENARIO_RISK_REMINDERS.get(str(recommended.get("id", "")), "仍需持续跟踪执行风险")
    st.markdown(
        f"""
        <div class="insight-card recommend">
            <div class="insight-title">推荐方案：{escape(scenario_name)}</div>
            <div class="insight-line"><strong>推荐理由：</strong>平均支持率最高（{summary['avg_support'] * 100:.0f}%），{oppose_reason}（{summary['oppose_count']} 人）；关键词“{escape(keywords)}”体现了主要治理优势。</div>
            <div class="insight-line"><strong>风险提醒：</strong>{escape(risk)}。</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_scenario_conflict_card(scenario: Dict[str, Any]) -> None:
    explanation = scenario_conflict_explanation(scenario)
    st.markdown(
        f"""
        <div class="insight-card conflict">
            <div class="insight-title">当前方案冲突解释</div>
            <div class="insight-line">{escape(explanation)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_scenario_charts(scenario: Dict[str, Any]) -> None:
    st.markdown('<div class="section-kicker">Agent 支持度与群体态度分布</div>', unsafe_allow_html=True)
    if go is None:
        st.warning("当前环境未安装 plotly。请运行 `pip install -r requirements.txt` 后查看图表。")
        return

    agents = scenario["agents"]
    summary = scenario["summary"]
    cols = st.columns(2)

    bar = go.Figure(
        data=[
            go.Bar(
                x=[item["name"] for item in agents],
                y=[float(item["support"]) * 100 for item in agents],
                marker_color=[attitude_color(item.get("attitude", "")) for item in agents],
                text=[f"{float(item['support']) * 100:.0f}%" for item in agents],
                textposition="outside",
            )
        ]
    )
    bar.update_layout(
        title="图 1：七位 Agent 对当前方案的支持度",
        yaxis_title="支持度(%)",
        xaxis_title="Agent",
        yaxis=dict(range=[0, 100]),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=30, r=20, t=55, b=35),
    )
    cols[0].plotly_chart(bar, width="stretch")

    pie = go.Figure(
        data=[
            go.Pie(
                labels=["支持", "中立", "反对"],
                values=[summary["support_count"], summary["neutral_count"], summary["oppose_count"]],
                marker=dict(colors=[GREEN, ORANGE, RED]),
                hole=0.45,
            )
        ]
    )
    pie.update_layout(
        title="图 2：支持、中立、反对人数分布",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=20, r=20, t=55, b=25),
    )
    cols[1].plotly_chart(pie, width="stretch")


def render_scenario_dashboard(scenario: Dict[str, Any]) -> None:
    summary = scenario["summary"]
    st.markdown(
        f"""
        <div class="scenario-overview">
            <h2>{escape(scenario['name'])}</h2>
            <div class="detail-grid">
                <div class="detail-item"><strong>主导方：</strong>{escape(scenario['leader'])}</div>
                <div class="detail-item"><strong>实施周期：</strong>{escape(scenario['period'])}</div>
                <div class="detail-item"><strong>核心利益：</strong>{escape(scenario['core_interest'])}</div>
                <div class="detail-item"><strong>资金来源：</strong>{escape(scenario['funding'])}</div>
                <div class="detail-item"><strong>主要措施：</strong>{escape(scenario['measures'])}</div>
                <div class="detail-item"><strong>文化态度：</strong>{escape(scenario['culture_attitude'])}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    avg_support_pct = f"{summary['avg_support'] * 100:.0f}%"
    support_text = f"{summary['support_count']} / {summary['neutral_count']} / {summary['oppose_count']}"
    sentiment_text = scenario.get("sentiment", "未知")
    keyword_text = f"{len(scenario.get('keywords', []))} 个"

    st.markdown("### 方案核心指标")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("平均支持率", avg_support_pct)
    with col2:
        st.metric("支持 / 中立 / 反对", support_text)
    with col3:
        st.metric("情感倾向", sentiment_text)
    with col4:
        st.metric("关键词", keyword_text)

    render_scenario_conflict_card(scenario)

    st.markdown('<div class="section-kicker">治理关键词</div>', unsafe_allow_html=True)
    chips = "".join(f'<span class="keyword-chip">{escape(str(keyword))}</span>' for keyword in scenario["keywords"])
    st.markdown(f'<div class="keyword-wrap">{chips}</div>', unsafe_allow_html=True)

    st.markdown('<div class="section-kicker">Agent 原话与态度</div>', unsafe_allow_html=True)
    for agent in scenario["agents"]:
        attitude = str(agent.get("attitude", ""))
        color = attitude_color(attitude)
        bg = attitude_bg(attitude)
        support = float(agent.get("support", 0.0))
        st.markdown(
            f"""
            <div class="resident-card" style="--attitude-color:{color};--tag-bg:{bg};--tag-border:{color}33;">
                <div class="resident-head">
                    <div>
                        <div class="resident-name">{escape(str(agent.get('name', '未命名 Agent')))}</div>
                        <div class="muted">{escape(str(agent.get('role', '')))}</div>
                    </div>
                    <div class="tag">{escape(attitude)}</div>
                </div>
                <div class="support-line">支持度 {support * 100:.0f}%</div>
                <div class="quote">“{escape(str(agent.get('quote', '')))}”</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.progress(max(0.0, min(1.0, support)))

    st.divider()
    render_scenario_charts(scenario)

    st.markdown('<div class="section-kicker">三方案横向对比与推荐</div>', unsafe_allow_html=True)
    try:
        render_scenario_recommendation()
        rows = compare_scenarios()
    except (FileNotFoundError, ValueError) as exc:
        st.error(str(exc))
        return
    for row in rows:
        row["平均支持率"] = f"{float(row['平均支持率']) * 100:.0f}%"
    st.dataframe(rows, width="stretch", hide_index=True)


def render_history(show_history: bool) -> None:
    if not show_history:
        return
    st.markdown('<div class="section-kicker">历史模拟日志</div>', unsafe_allow_html=True)
    history = safe_load_json(SIMULATION_LOG_PATH, [])
    if not history:
        st.caption("暂无历史模拟记录。")
        return
    st.dataframe(history, width="stretch", hide_index=True)


def render_view_hint(view_mode: str) -> None:
    hints = {
        "寨老/居委会视角": "当前视角强调平均支持率、分歧人数和分阶段治理建议。",
        "居民视角": "当前视角强调每户居民的文化顾虑、健康风险和从众效应。",
        "儿童监测视角": "当前视角强调低成本持续观察、水清澈度和上报状态。",
    }
    st.caption(hints.get(view_mode, ""))


def find_selected_proposal(proposals: List[Dict[str, Any]], proposal_id: str) -> Dict[str, Any]:
    for proposal in proposals:
        if proposal.get("id") == proposal_id:
            return proposal
    return proposals[0] if proposals else {}


def render_original_rule_simulation() -> None:
    proposals = safe_load_json(PROPOSALS_PATH, [])
    residents = safe_load_json(RESIDENTS_PATH, [])
    well = safe_load_json(WELL_PATH, {})

    if not isinstance(proposals, list):
        proposals = []
    if not isinstance(residents, list):
        residents = []
    if not isinstance(well, dict):
        well = {}

    with st.sidebar:
        view_mode = st.radio("视角选择", ["寨老/居委会视角", "居民视角", "儿童监测视角"])

        options = proposal_options(proposals)
        default_name = next(
            (name for name, item_id in options.items() if item_id == DEFAULT_PROPOSAL_ID),
            next(iter(options), ""),
        )
        if options:
            names = list(options.keys())
            selected_name = st.selectbox(
                "方案选择",
                names,
                index=names.index(default_name) if default_name in names else 0,
            )
            selected_proposal_id = options.get(selected_name, DEFAULT_PROPOSAL_ID)
        else:
            st.warning("未读取到可用改造方案。")
            selected_proposal_id = DEFAULT_PROPOSAL_ID

        run_clicked = st.button("运行模拟", type="primary", width="stretch", disabled=not options)
        show_history = st.checkbox("查看历史日志")

    render_view_hint(view_mode)

    if run_clicked:
        try:
            st.session_state["simulation_result"] = run_simulation(selected_proposal_id)
            st.session_state["intervention_result"] = None
            st.session_state["selected_proposal_id"] = selected_proposal_id
        except (FileNotFoundError, ValueError) as exc:
            st.error(str(exc))

    result = st.session_state.get("simulation_result")
    active_proposal_id = st.session_state.get("selected_proposal_id", selected_proposal_id)
    selected_proposal = find_selected_proposal(proposals, active_proposal_id)

    left, right = st.columns([1.35, 1], gap="large")
    with left:
        render_well_scene(well, selected_proposal)
    with right:
        render_metric_grid(result, well)

    if not result:
        render_resident_baseline(residents)
        render_history(show_history)
        return

    st.divider()
    render_resident_cards(result["residents"])

    lower_left, lower_right = st.columns([1, 1], gap="large")
    with lower_left:
        render_decision_card(result["elder_evaluation"])
        render_intervention_controls(result, active_proposal_id)
    with lower_right:
        render_child_card(result["children_report"])

    intervention_result = st.session_state.get("intervention_result")
    if intervention_result:
        render_intervention_comparison(result, intervention_result)

    st.divider()
    render_charts(intervention_result or result)
    render_history(show_history)


def main() -> None:
    render_top()

    with st.sidebar:
        st.header("Agent 模拟控制台")
        mode = st.radio("展示模式", ["三方案决策看板", "原规则模拟"])

    if mode == "原规则模拟":
        render_original_rule_simulation()
        return

    with st.sidebar:
        st.caption(f"数据源：{THREE_SCENARIOS_PATH}")
        try:
            load_three_scenarios()
            options = list_scenario_options()
        except (FileNotFoundError, ValueError) as exc:
            st.error(str(exc))
            options = {}

        if not options:
            st.warning("未读取到可用的三方案场景。")
            return

        names = list(options.keys())
        default_name = next(
            (name for name, item_id in options.items() if item_id == "scenario_official"),
            names[0],
        )
        selected_name = st.selectbox("三方案选择", names, index=names.index(default_name))
        scenario_id = options[selected_name]

    try:
        scenario = get_scenario_result(scenario_id)
    except (FileNotFoundError, ValueError) as exc:
        st.error(str(exc))
        return
    render_scenario_dashboard(scenario)


if __name__ == "__main__":
    main()
