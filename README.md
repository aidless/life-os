# life-os

可审计的个人决策系统。**它不是人生评分器。**

v0.1 只做一件事：把「一个决定」变成可复查的记录——选项、成功判据、显式概率、人工批准、结局回填、校准报告。所有记录追加写入并做哈希链：行内改动、中间删行、重排与重复 `seq` 可检出；**尾部截断无法检出**（见 `ARCHITECTURE.md` 第 7 节）。

## 它是什么 / 不是什么

**是**

- 一个决策日志与校准工具：强迫你把模糊判断写成可证伪的预测。
- 一个反锚定装置：在显示任何建议之前，先记录「没有系统我会怎么选」。
- 一个失败可检出的账本：append-only + SHA-256 链 + 单次 `O_APPEND` 写入。
- 一个方法论仓库：量化准入规则、指标词典、不确定性规则、评测计划。

**不是**

- 不输出「人生总分」「幸福指数」「效率分」。跨域聚合在本项目中被禁止。
- 不自动执行任何决定。v0 的每条建议都必须经人工确认。
- 不替代医疗、法律、财务建议。
- 不声称模型已经被验证有效。**目前没有真实结局数据。**

## 状态

- 阶段：方法基线（`R0`/`Q0`）进行中；可运行切片（`R1`/`M1`）与文献综述（`Q1`）未开始。编号定义见 `ROADMAP.md`。
- 真实决策数：0。真实结局数：0。
- 代码：0 行；测试：0 个。可运行切片尚未实现。
- 评测报告尚未生成；评测口径见 `EVALUATION_PLAN.md`，阶段状态见 `ROADMAP.md`。

## 快速开始

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -e ".[dev]"

lifeos init
lifeos create --file examples/decision.example.json
lifeos show --decision <ID>
lifeos baseline --decision <ID> --option split
lifeos recommend --decision <ID> --option write \
  --confidence 0.72 --success-probability 0.55 \
  --rationale "连续 4 小时块与既有证据一致" --model "manual-v0"
lifeos decide --decision <ID> --option write --by "me" --reason "接受建议"
lifeos resolve --decision <ID> --success yes --notes "周五 17:40 完成 1350 字"
lifeos verify
lifeos report
```

`recommend` 会在以下情况拒绝或降级：没有先记录基线（硬拒绝）、置信度低于 0.70、决定不可逆、风险为 high、缺少个人校准样本（<20）。任何情况下都不会自动执行。

## 仓库地图

| 路径 | 内容 |
|---|---|
| `PROJECT_CHARTER.md` | 目的、公理、范围、完成与终止标准 |
| `QUANTIFICATION_PRINCIPLES.md` | 为什么禁止单一总分，以及量化原则 |
| `QUANTIFICATION_ADMISSION.md` | 指标进入系统的四道准入测试 |
| `RESEARCH_QUESTIONS.md` | 可证伪的研究问题与 kill criteria |
| `EVALUATION_PLAN.md` | 基线、预注册指标、分析口径、停止规则 |
| `GLOSSARY.md` | 决策、概率、校准、域与证据等级的统一定义 |
| `ARCHITECTURE.md` | 组件、信任边界、事件流、状态机 |
| `Q_ONE_BLUEPRINT.md` | Q-One 总体设计、协议、阶段与验收标准 |
| `DECISIONS.md` | 已记录的架构决策（ADR）与待定项 |
| `DATA_GOVERNANCE.md` | 数据分级、威胁模型、保留与删除 |
| `ROADMAP.md` | Q0–Q7 / R0–R1 / M1 的编号、退出条件、停止规则与不承诺 |
| `literature/` | 论文矩阵、BibTeX、arXiv 校验脚本 |
| `ontology/` | 人生本体、指标词典、数据源、不确定性规则 |
| `src/lifeos/` | 决策账本、门控、报告、CLI |
| `schemas/` | 决策输入 JSON Schema |
| `tests/` | 单元与负向测试 |
| `data/` | 本地运行数据，**被 git 忽略** |

## 三条硬规则

1. **没有基线，不给建议。** 先记录「没有系统时我会选什么」，再允许系统建议。
2. **没有人工批准，不产生结果记录。** 建议 ≠ 决定；决定必须署名并给理由。
3. **没有结局，不计算效果。** 校准报告只统计已回填结局的决策，并显示样本量。

## 隐私

`data/`、`*.private.*`、`.env` 均在 `.gitignore` 中。仓库不包含任何个人健康、财务或关系数据。默认数据目录是本机 `./data/`；不要把它指向同步盘或公开仓库。

## 许可

MIT（代码与文档）。见 `LICENSE`。
