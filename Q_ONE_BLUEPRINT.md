# Q-One 总蓝图

> 状态：设计蓝图（v1.0 草案），**不是已验证结论**。
> 日期：2026-10-22。
> 本文解释 Q-One「为什么做、做什么、边界在哪」；阶段门、顺序与停止规则以 `ROADMAP.md` 为唯一权威。

## 0. 文档地位

Q-One 是项目与研究计划的名称；`life-os` 是当前仓库与 v0.1 实现的名称。两者不是两个产品。

| 文档 | 回答的问题 | 权威范围 |
|---|---|---|
| `PROJECT_CHARTER.md` | 为什么做、公理、范围 | 目的与范围冲突时以此为准 |
| `Q_ONE_BLUEPRINT.md` | 总体流程、协议、组件、边界 | 总体设计；不覆盖阶段门 |
| `ROADMAP.md` | 先做什么、何时算完成、何时停 | 阶段顺序、退出条件、停止规则 |
| `ARCHITECTURE.md` | v0.1 如何实现 | 代码契约、事件格式、状态机 |
| `QUANTIFICATION_PRINCIPLES.md` / `QUANTIFICATION_ADMISSION.md` | 什么能量化、如何聚合 | 量化口径 |
| `EVALUATION_PLAN.md` | 如何评测、样本量、停止规则 | 评测口径 |
| `DATA_GOVERNANCE.md` | 数据如何分级与保护 | 隐私与权限 |
| `GLOSSARY.md` | 术语的精确定义 | 术语 |

冲突处理：目的看 Charter，阶段门看 ROADMAP，实现看 ARCHITECTURE，量化看两份 QUANTIFICATION 文档。本文不另立一套。

## 1. 一句话

把人生中**可定义、可观测、与决定相关**的部分，变成有证据、有不确定性、可复核的记录，用来支持结构化决策；**不把人生压缩成一个分数**。

「万事万物皆可量化」的准确含义是：**尽可能把模糊问题写成可检验的命题**，而不是宣称一切都能变成一个可靠数字。可量化 ≠ 已量化 ≠ 单一数字。无法可靠量化时，输出区间、序关系、条件陈述或明确的「拒答」。

## 2. 核心流程

```
人生目标
  → 量化定义（构念、指标、单位、时间窗）
  → 数据采集（来源、频率、缺失机制）
  → 证据管理（等级、编号、可复算）
  → 计算与预测（区间、模型、假设）
  → 结构化决策（选项、概率、基线、拒答）
  → 行动执行（人批准，系统不自动执行）
  → 结果记录（成功判据、结局、偏离）
  → 周期复盘（校准、误差、意外）
  → 更新个人模型（谨慎、可回滚）
  └───────────────↺
```

v0.1 只实现其中一条最小闭环：**决策 → 基线 → 建议 → 人工决定 → 结局 → 校准报告**。其余环节按 `ROADMAP.md` 逐步接入，不提前承诺。

## 3. 设计原则

1. **先定义，再测量。** 没有构念定义与成功判据的指标不得进入系统。
2. **证据优先。** 每个结论都能追到证据编号或明确标为假设。
3. **不制造虚假精确。** 宁可给区间、序关系或拒答，也不给没有依据的小数点。
4. **禁止单一人生总分。** 跨域求和、平均、加权平均、Z-score 相加、雷达图面积均被禁止。
5. **人的最终决定权不可绕过。** 系统只给结构化建议；`auto_eligible` 在 v0 恒为 false。
6. **不确定性是一等公民。** 预测必须带概率或区间；缺失必须显式。
7. **失败可检出。** 账本 append-only + 哈希链；门控必须有非空性反证测试。
8. **先基线，后建议。** 先记录「没有系统我会怎么选」，用于测锚定与选择改变，不用来声称反事实优劣。
9. **可退出。** 用户可停止记录、删除整份本地数据、拒绝任何建议；退出不被视为失败。
10. **证据分级。** `paper-claim`、`re-measured`、`personal`、`synthetic` 不得混写。

## 4. 量化协议

### 4.1 目标（Goal）

```yaml
goal_id: G-2026-001
name: 提升工作日深度工作块
why: 深度工作块与最重要的产出直接相关，且可观测
success_condition: 连续 4 周内，工作日深度工作块中位数 >= 4
measurement:
  metric_id: M-DEEP-WORK-BLOCKS
  source: daily_log
  window: 4w
deadline: 2026-12-31
resources: [每天 4 小时不受打扰的时间块]
constraints: [不牺牲睡眠时长, 不取消既有运动]
priority: 1
reversible: true
review_frequency: weekly
```

要求：`success_condition` 必须可判定；`measurement` 必须指向已登记指标；`constraints` 用于防止指标替代目标。

### 4.2 指标（Metric）

```yaml
metric_id: M-DEEP-WORK-BLOCKS
name: 工作日深度工作块数
construct: 无需即时响应、单一任务、持续 >= 45 分钟的连续工作块
unit: blocks/day
time_window: workday
dimensions: [work]
evidence_required: [daily_log]
uncertainty_required: false
update_frequency: daily
admission: {T1: 2, T2: 2, T3: 2, T4: 2}
status: candidate
```

规则：准入分数与一票否决见 `QUANTIFICATION_ADMISSION.md`；新指标先 `candidate` 使用 2 周再评审；`status` 只能是 `candidate` / `active` / `deprecated`。

### 4.3 量化结果（Measurement）

```json
{
  "metric_id": "M-DEEP-WORK-BLOCKS",
  "value": 3.5,
  "unit": "blocks/day",
  "interval": {"low": 3.0, "high": 4.0, "level": 0.95, "method": "bootstrap"},
  "confidence": {"model": 0.6, "evidence": 0.7, "forecast": 0.4},
  "evidence_ids": ["E-2026-0042"],
  "assumptions": ["日志在同一工作日结束后填写"],
  "unknowns": ["出差日的定义尚未固定"],
  "next_measurement": "2026-10-29"
}
```

要求：`confidence` 三项分开，禁止合成一个「可信度总分」；`interval` 与 `value` 必须同单位；`unknowns` 不得为空时省略。

### 4.4 决策（Decision）

```json
{
  "decision_id": "D-20261030-a1b2c3",
  "question": "下周一上午先写初稿还是先开同步会？",
  "options": [
    {"id": "write", "label": "先写 2 小时初稿", "expected_cost_hours": 2.0, "notes": ""},
    {"id": "meetings", "label": "先开同步会", "expected_cost_hours": 1.5, "notes": ""}
  ],
  "selected": "write",
  "probabilities": {"write": 0.55, "meetings": 0.45},
  "evidence_sufficiency": "partial",
  "human_review_required": true,
  "reason": "上午注意力更完整，但会议可能带来阻塞信息",
  "outcome": null,
  "unknowns": ["会议是否会产生新的阻塞项"]
}
```

v0.1 的 `Decision` 对象另含 `domain`、`success_criterion`、`deadline`、`reversible`、`risk_level`、`status` 等字段，完整契约见 `ARCHITECTURE.md` 与 `schemas/decision.schema.json`。蓝图中的 `probabilities` 是未来多选项分布；v0 只用两个显式字段：`confidence`（该选项最优的概率）与 `success_probability`（成功判据成立的概率）。

### 4.5 决策类型

| 类型 | 含义 | v0 支持 |
|---|---|---|
| `choice` | 从有限选项中选一个 | 是（核心） |
| `score` | 对单个对象按明确定义的维度评分 | 否（Q3+） |
| `noul` | 结构化取舍/效用比较 | 否 |
| `measure` | 决定去测什么、怎么测 | 否 |
| `forecast` | 给出带区间的预测 | 否（仅记录概率） |
| `rank` | 对少量对象排序 | 否 |
| `abstain` | 证据不足，拒绝给建议 | 是（门控结果） |

类型扩展必须先有评测口径，不得先加类型再补定义。

## 5. 系统组件

| 组件 | 职责 | 当前状态 |
|---|---|---|
| 决策账本 | append-only、哈希链、重放、投影 | 设计已定，代码待写 |
| 门控 | 基线、置信度、可逆性、风险、校准样本 | 设计已定，代码待写 |
| 校准报告 | Brier、Wilson 区间、override/deferral | 设计已定，代码待写 |
| 通用 LLM 规划器 | 把目标拆成可测步骤 | 未实现，Q4 |
| 快速决策层 | 结构化 `choice/score/noul` 建议 | 未实测；Laya/Jev 仅候选适配器 |
| 统计/预测模型 | 区间、基线、校准 | 未实现，Q2/Q6 |
| 计算引擎 | 可复算的数值与单位检查 | v0 用标准库；不做符号计算 |
| 证据系统 | 证据编号、等级、复算脚本 | 设计，Q1+ |
| 记忆系统 | 个人历史与偏好，可查看/修改/删除 | 账本是最小雏形，Q4+ |
| 人工控制 | 批准、拒绝、覆盖、退出 | v0 已设计 |

Laya/Jev 的边界：公开资料只支持「README 自述的决策协议」或「商业 API」，**均未实测**。它们只能作为可选适配器返回结构化建议，不能进核心路径，不能直接写账本，不能绕过人工批准。

## 6. 模型组合与路由（候选，未基准测试）

- 开放权重候选：Llama、Qwen、DeepSeek、Mistral/Mixtral、Gemma、Phi、OLMo、GLM、InternLM。
- Agent 方法候选：ReAct、Toolformer、Reflexion、MemGPT。
- 传统模型：Logistic Regression、LightGBM、Encoder、贝叶斯模型、状态空间模型、生存分析、DAG、倾向评分、DiD、因果森林、线性/整数规划、贝叶斯优化。
- 路由原则：简单抽取 → 小型本地模型；常规规划 → 中型；复杂推理 → 大型；快速结构化决策 → 专用/外部适配器；数值计算 → 计算器/统计模块；高风险 → 多模型 + 人工。

任何路由与模型选择必须先在 Q2 基准上比较；未跑基准前，以上只是候选清单，不是推荐。

## 7. 阶段

阶段编号与 `ROADMAP.md` 一致：

| 阶段 | 名称 | 核心产出 |
|---|---|---|
| Q0 | 项目章程与边界 | 公理、非目标、隐私分级 |
| Q1 | 文献与模型综述 | 验号矩阵、证据等级、能力地图 |
| Q2 | 模型基准 | 可复现基准、误差与校准 |
| Q3 | 人生本体 | 10 域、指标词典、算例 |
| Q4 | Agent 原型 | 工具调用、证据引用、拒答 |
| Q5 | 个人决策数据积累 | 真实决策与结局 |
| Q6 | 专用决策模型 | 条件触发，需足够样本 |
| Q7 | 人生系统 v1 | 条件触发，需 Q5/Q6 证据 |

Q4 需要 Q2 + Q3 + M1 同时完成；M1 是单机垂直切片（当前 v0.1）。Q6/Q7 未承诺、未筹资。任何阶段都不得跳过 `ROADMAP.md` 的退出条件。

## 8. 隐私与行动权限

数据分级（详见 `DATA_GOVERNANCE.md`）：

- `P0` 公开；`P1` 普通个人信息；`P2` 敏感个人信息；`P3` 高敏；`P4` 不可自动处理。
- v0 账本默认本地明文 JSONL；无静态加密、无字段级脱敏、无按条删除。
- v0 不应写入 P2 以上的真实数据；P3/P4 禁止进入自动处理链。

行动权限：

- `L0` 只读展示；`L1` 生成建议（需人批准）；`L2` 可逆的本地草稿动作（需人批准）；`L3` 外部副作用（未实现）；`L4` 自主执行（禁止）。
- v0 只到 L0–L1。任何「自动执行」路径都不存在。

## 9. 失败模式

1. **虚假精确**：没有证据却给小数。对策：区间、证据编号、拒答。
2. **指标替代目标**：优化可测指标而损害真实目标。对策：约束条件、周期复盘、指标轮换。
3. **过度自动化**：系统替人做决定。对策：人工批准、`auto_eligible=false`。
4. **记忆污染**：错误历史进入个人模型。对策：证据等级、可删除、可回滚。
5. **目标函数错位**：多目标被压成单分。对策：禁止跨域聚合、并列呈现。
6. **模型漂移**：模型或数据分布变化后校准失效。对策：时间窗评估、重新校准、停止规则。

## 10. 验收标准

系统只有在以下条件全部满足时，才能声称「v1 可用」：

1. 每个结论都有证据编号或显式假设。
2. 每个指标都有构念、单位、时间窗与准入分数。
3. 每个预测都有概率或区间。
4. 数据不足时系统可以拒答，且拒答不被视为失败。
5. 关键计算可复算，脚本与输入落盘。
6. 建议与执行职责清楚，系统不自动执行。
7. Laya/Jev 只做结构化决策适配，不进入核心路径。
8. 高风险或不可逆决定必须人工确认并给理由。
9. 每个决定有不可静默改写的日志。
10. 每个行动有预期结果与成功判据。
11. 现实结果能回填并进入校准。
12. 用户可查看、修改、删除自己的数据。
13. 不使用单一人生总分。
14. 不隐藏真实损失、缺失与不确定性。

当前满足：仅第 13、14 条处于设计中；其余尚无实现证据。**不得声称系统已验收。**

## 11. 目录与文档

v0.1 采用当前扁平结构：根目录方法论文档 + `src/lifeos/` + `schemas/` + `tests/` + `data/`。蓝图中的分目录结构（`charter/`、`literature/`、`ontology/`、`benchmarks/`、`agent/`、`model/`、`life-system/`、`reports/`）是 Q4+ 的目标形态，**当前不重构**；是否迁移由 `DECISIONS.md` 记录并在发布前定稿。

第一批文档的落点：

| 文档 | 状态 |
|---|---|
| `PROJECT_CHARTER.md` | 已落盘 |
| `Q_ONE_BLUEPRINT.md` | 已落盘（本文） |
| `RESEARCH_QUESTIONS.md` | 已落盘 |
| `literature/literature_matrix.csv` | 待生成（验号后） |
| `literature/claim_ledger.md` | 待写 |
| `ontology/life_ontology.yaml` | 待写（Q3） |
| `schemas/decision.schema.json` | 待写（M1） |
| `ARCHITECTURE.md` | 已落盘 |
| `AGENT_PROTOCOL.md` | 待写（Q4） |
| `PRIVACY_POLICY.md` | 由 `DATA_GOVERNANCE.md` 覆盖；不重复建 |
| `NON_GOALS.md` | 由 `PROJECT_CHARTER.md` 覆盖；不重复建 |
| `benchmark_spec.md` | 待写（Q2） |
| `measurement_contract.schema.json` | 待写（Q3） |

## 12. 明确不做

- 不做人生总分、幸福指数、效率分、自律指数。
- 不做医疗、法律、财务诊断或投资建议。
- 不自动执行任何外部动作。
- 不默认上传个人数据到云端。
- 不在 v0 训练或微调模型。
- 不声称 Laya/Jev 已验证，不声称 20 篇候选论文编号正确，不声称系统对人生有效。
- 不把「可量化」当作「必须量化」；不可靠的维度应保留为定性记录或明确未知。
