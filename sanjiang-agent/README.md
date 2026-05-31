# Sanjiang Ancient Well AI Agent Simulator

## 项目简介

这是一个面向广西三江侗寨古井公共卫生治理的 AI Agent 决策模拟工具。系统通过 5 个居民 Agent、1 个寨老 Agent 和 1 个儿童监测 Agent，对不同治理路径的社会接受度、文化冲突和执行风险进行可视化展示。

项目聚焦一个真实治理难题：古井长期敞开，可能受到落叶、雨水倒灌、游客杂物等污染影响；但古井同时具有文化记忆和公共生活价值，改造不能只看卫生指标，也要考虑村民接受度。

当前 MVP 不依赖真实地图、真实传感器或真实 LLM API，适合 hackathon 现场稳定演示。

## 核心功能

- 三方案治理场景切换：官方管理、景区经营、社区自治
- 7 个 Agent 的支持度、态度与原话展示
- 平均支持率 / 支持人数 / 中立人数 / 反对人数统计
- 情感倾向与关键词展示
- 三方案横向对比
- 自动推荐治理方案，并提示后续风险
- 当前方案冲突解释，点名关键低支持度 Agent
- 保留原规则模拟作为扩展模式

## 技术栈

- Python
- Streamlit
- Pandas
- Plotly
- JSON

## 运行方式

```bash
pip install -r requirements.txt
streamlit run app.py
```

启动后在浏览器中打开 Streamlit 提供的本地地址，例如：

```text
http://localhost:8501
```

## 项目结构说明

```text
sanjiang-agent/
├── app.py                       # Streamlit 页面、三方案看板与原规则模拟入口
├── agents.py                    # ResidentAgent、ElderAgent、ChildMonitorAgent
├── simulation.py                # 三方案统计接口、两轮规则模拟、干预规则与日志追加
├── utils.py                     # 通用 JSON 工具函数
├── data/
│   ├── three_scenarios.json     # 三方案预计算场景数据
│   ├── residents.json           # Agent 基础画像
│   ├── well.json                # 古井状态与风险数据
│   ├── proposals.json           # 原规则模拟的改造方案配置
│   └── simulation_log.json      # 精简模拟历史日志
├── requirements.txt             # Python 依赖
├── README.md                    # 项目说明
└── DEMO_SCRIPT.md               # 中文演示讲稿
```

## 演示路径

1. 打开页面后默认进入“三方案决策看板”。
2. 在左侧切换官方管理 / 景区经营 / 社区自治三个方案。
3. 观察平均支持率、情感倾向、关键词和 Agent 原话变化。
4. 查看三方案对比表、自动推荐方案和风险提醒。
5. 切换到“原规则模拟”，查看底层规则模拟与干预后重新计算能力。

## 黑客松 MVP 亮点

- 三种治理主体形成清晰对比
- Agent 原话让分歧可解释、可演示
- 自动推荐与冲突解释直接服务决策讨论
- 不依赖数据库和外部 API
- 保留底层规则模拟，便于继续扩展

## 后续扩展

- 每口井一个 Agent 节点
- 接入真实水质传感器
- 增加村民反馈采集入口
- 将日志扩展为村寨治理评估报告
