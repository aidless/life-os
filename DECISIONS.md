# 架构决策记录（ADR）

> 日期：2026-10-22
> 状态：已接受（Accepted），除明确标注“待定”的条目外，均对 v0.1 生效。
> 变更规则：已接受的 ADR 不原地改写结论；需要变更时新增一条 ADR，并在旧条目状态改为“被 ADR-XXX 取代”。

## 状态词

- **已接受**：决定已生效，相关文档与代码必须遵循。
- **待定**：问题已记录，但证据或用户输入不足，禁止据此实现。
- **被取代**：保留历史，不再生效。

## 决策索引

| ADR | 主题 | 状态 |
|---|---|---|
| ADR-001 | 项目与实现命名 | 已接受 |
| ADR-002 | v0 的域集合与“意义”定位 | 已接受（12 域映射待定） |
| ADR-003 | v0.1 仓库目录结构 | 已接受 |
| ADR-004 | `project_value` 的边界与算法 | 已接受（v0 不实现） |
| ADR-005 | `recommended` 状态与重复建议语义 | 已接受 |
| ADR-006 | `confidence` 与 `success_probability` 双字段 | 已接受 |
| ADR-007 | 哈希链能力边界与外部锚点 | 已接受（外部锚点未实现） |
| ADR-008 | 语言、许可、Python 版本与打包 | 已接受 |
| ADR-009 | 文献验号与 BibTeX 生成规则 | 已接受 |
| ADR-010 | 文档权威与冲突处理 | 已接受 |

---

## ADR-001：项目与实现命名

**状态**：已接受

**背景**：Q-One 在研究蓝图里既是项目名，也被用来指代目标系统；仓库名是 `life-os`，Python 包名是 `lifeos`。三者混用会让“文档完成”被误读为“产品完成”。

**决定**：

- `Q-One` 是项目与研究计划的名称。
- `life-os` 是当前仓库名称；`lifeos` 是 v0.1 的 Python 包与 CLI 名称。
- 不把 `Q-One` 当作可执行文件名、包名或数据库名。
- v0 不重命名仓库；如未来更名，新增 ADR 并保留旧名迁移说明。

**后果**：

- 文档标题可以写“Q-One 总蓝图”，代码与命令一律使用 `lifeos`。
- 对外材料必须说明两者是同一项目的不同层面，避免被理解为两个产品。

---

## ADR-002：v0 的域集合与“意义”定位

**状态**：已接受；“Q-One 12 域”的精确名称与映射待定。

**背景**：Q-One 蓝图提到 12 个域，但现有文档没有给出 12 个域的完整、精确清单。若凭记忆补全，会制造无法追溯的“官方分类”。v0 又需要一个可操作、可评测的域集合。

**决定**：

- v0.1 使用以下 10 个可操作域（英文键用于代码与 YAML，中文名用于展示）：

  | 键 | 中文名 |
  |---|---|
  | `physical_health` | 身体健康 |
  | `mental_emotion` | 心理与情绪 |
  | `time_attention` | 时间与注意力 |
  | `finance` | 财务 |
  | `work_career` | 工作与事业 |
  | `learning_skill` | 学习与技能 |
  | `creation_output` | 创造与产出 |
  | `relationships` | 关系 |
  | `environment_order` | 环境与秩序 |
  | `risk_safety` | 风险与安全 |

- “意义”是横切维度，不作为第 11 个域，也不单独打分；它只能通过具体域中的构念、约束与定性记录体现。
- 这 10 个域是 v0 的操作性分类，不是经过验证的本体，不声称互斥或穷尽。
- **待定**：Q-One 12 域的精确清单及其与 10 域的映射表。该表必须在 Q3 退出前由用户确认并落盘；在落盘前，文档与报告不得声称“10 域覆盖 12 域”。
- 域键一经用于账本数据，变更必须新增 ADR；不得静默改名或合并。

**后果**：

- `life_ontology.yaml` 只能使用上述键，或显式引用新增 ADR。
- Q3 的映射表是硬门；缺失时 Q3 不得标记完成。
- 研究问题、指标与决策都必须绑定一个域；跨域决策必须拆成多个域内记录，禁止合并成一个总分。

---

## ADR-003：v0.1 仓库目录结构

**状态**：已接受

**背景**：Q-One 蓝图给出过 `charter/`、`literature/`、`ontology/`、`benchmarks/`、`agent/`、`model/`、`life-system/`、`reports/` 的分目录目标形态；当前仓库已采用扁平根目录。v0.1 的目标是最小可运行切片，不是最终信息架构。

**决定**：

- v0.1 保持扁平结构：

  ```text
  life-os/
  ├── 根目录方法论文档（Charter、Principles、Admission、Questions、Evaluation、
  │   Glossary、Architecture、Governance、Roadmap、Q-One Blueprint、Decisions）
  ├── src/lifeos/
  ├── schemas/
  ├── examples/
  ├── tests/
  ├── scripts/
  ├── literature/      # 仅数据与抓取脚本，不进入核心包
  ├── ontology/        # Q3 产出，不进入 v0.1 运行时
  └── data/            # 本地运行数据，git 忽略
  ```

- `docs/` 不承载规范文档；规范文档留在根目录，避免同一主题两处维护。
- `q-one/` 分目录、`benchmarks/`、`agent/`、`model/`、`life-system/`、`reports/` 均为 Q4+ 目标形态，当前不创建、不迁移。
- 是否迁移由未来 ADR 决定；迁移前必须保证 README、ROADMAP、ARCHITECTURE 的路径引用同步更新。

**后果**：

- 根目录文件较多是 v0.1 的有意取舍，换取单一事实源与低导航成本。
- 文献与本体目录存在，但在对应阶段前保持空或仅含占位说明；不得用空目录暗示功能已完成。

---

## ADR-004：`project_value` 的边界与算法

**状态**：已接受；v0.1 不实现该字段。

**背景**：`project_value` 容易被误解为“人生价值总分”或跨域可比较的效用。若不限定，它会直接违反“禁止单一人生总分”的公理。

**决定**：

- `project_value` 只允许定义为**单个决策内部、可解释的加权效用**，用于在选项之间做条件比较。
- 形式约束：

  ```text
  project_value(option) = Σ_i w_i * u_i(option)
  ```

  - `i` 是该决策显式列出的评价维度，不得来自其他决策或其他域。
  - `w_i >= 0`，`Σ w_i = 1`，权重必须与理由一起记录。
  - `u_i` 必须有明确的 0 与 1 锚点；没有锚点时不得赋值。
  - 所有 `u_i`、`w_i`、来源与假设必须可复算。
- 禁止：

  - 把不同决策的 `project_value` 相加、平均或排序；
  - 把 `project_value` 解释为幸福、意义、成功或人生总分；
  - 在没有共同单位或锚点时强行加权；
  - 用 `project_value` 替代 `success_criterion` 或 `success_probability`。

- 当维度不可通约、权重无法诚实给出、或证据不足时，系统必须输出序关系、支配关系、区间或拒答，不得计算 `project_value`。
- v0.1 的决策 schema 不包含该字段；Q3 若启用，必须先有评测口径与算例，并新增 ADR 明确字段名、类型与校验。

**后果**：

- `project_value` 不能成为跨域聚合的后门。
- 任何报告不得展示跨决策的 `project_value` 总和或排名。

---

## ADR-005：`recommended` 状态与重复建议语义

**状态**：已接受

**背景**：`ARCHITECTURE.md` 原先把 baseline 的前置状态写成“`created` 或 `recommended` 之前的状态”，又写“`recommend` 不改变状态”，与状态图中的 `recommended` 冲突。该矛盾会导致门控与投影实现不一致。

**决定**：

- 状态序列：

  ```text
  created → baseline_recorded → recommended → decided → resolved
  ```

- `baseline`：
  - 只允许从 `created` 进入；
  - 写入后状态为 `baseline_recorded`；
  - 重复 baseline 一律拒绝。
- `recommend`：
  - 只允许在 `baseline_recorded` 或 `recommended` 上调用；
  - 第一次成功调用把状态置为 `recommended`；
  - 在 `recommended` 上可重复调用；每次追加一条新的 `recommendation_made`，状态保持 `recommended`；
  - 投影与报告默认取**最后一次**建议，历史建议全部保留，不得覆盖。
- `decide`：
  - 允许从 `created`、`baseline_recorded`、`recommended` 进入；
  - 若已存在建议，默认使用最后一次建议并计算 `overrode_recommendation`；
  - 若不存在建议，必须显式传 `--no-recommendation`，否则拒绝；
  - 若已存在建议，传 `--no-recommendation` 一律拒绝，防止“假装没看过建议”；
  - `risk_level=high` 或 `reversible=false` 时，`reason` 必须非空。
- `resolve`：
  - 只允许从 `decided` 进入；
  - 每个决策只能 resolve 一次。
- `abandon`：
  - 只允许从 `created`、`baseline_recorded`、`recommended` 进入；
  - 必须给非空 `reason`；
  - 进入 `abandoned` 后不得再 decide/resolve。
- `resolved` 与 `abandoned` 是终态；任何后续事件拒绝。

**后果**：

- `ARCHITECTURE.md` 的状态图、数据流与门控必须按本 ADR 修正。
- 测试必须覆盖：重复 baseline、重复 recommend、在 `recommended` 上重复 recommend 后取最后一条、已有建议时传 `--no-recommendation` 被拒、终态后写入被拒。

---

## ADR-006：`confidence` 与 `success_probability` 双字段

**状态**：已接受

**背景**：把“这个选项最好”的概率与“这个选项会成功”的概率混成一个数，会让门控、校准与报告互相污染；Brier 分数也无法解释。

**决定**：

- `confidence`：在给定成功判据与选项集合下，该选项是**最优选择**的概率，取值 `[0,1]`。用于门控与建议质量描述。
- `success_probability`：若选择该选项，**成功判据成立**的概率，取值 `[0,1]` 或 `null`。用于校准与 Brier。
- 两者独立记录，不自动互相推导，不相加、不平均、不合成“可信度总分”。
- `recommendation_made` 事件必须记录 `confidence`；`success_probability` 可为 `null`，但报告必须把它排除出 Brier 样本并显示排除数。
- 门控阈值使用 `confidence`；`success_probability` 不达标不单独构成门控拒绝，但缺失时必须显式显示。
- 校准只使用 `success_probability`；不得用 `confidence` 代替。
- 未来若增加“选项分布”字段，必须新增 ADR，且不得删除这两个字段。

**后果**：

- CLI 的 `recommend` 同时接受 `--confidence` 与 `--success-probability`。
- 报告必须分别显示“建议置信度分布”和“成功概率校准”，不得合并成一个“准确率”。

---

## ADR-007：哈希链能力边界与外部锚点

**状态**：已接受；外部锚点未实现。

**背景**：append-only + SHA-256 链能检测行内改动、中间删除与重排，但无法检测**尾部截断**：删掉最后 N 行后，剩余链仍然自洽。若不明确，用户会误以为账本“不可篡改”。

**决定**：

- v0.1 的哈希链只承诺检测：
  - 单行内容改动；
  - 中间行删除；
  - 行重排；
  - `seq` 重复或跳号；
  - 未知事件类型。
- v0.1 **不承诺**检测尾部截断，也不承诺抵御能重写整个文件的攻击者。
- 必须把该限制写入 `ARCHITECTURE.md`、`DATA_GOVERNANCE.md`、测试说明与报告页脚。
- 外部锚点（定期把 `(seq, hash)` 写入独立位置）是未来扩展点；v0.1 不实现，不得在文档中暗示已具备。
- 备份与同步盘上的旧版本覆盖属于用户责任；系统不提供自动备份或冲突解决。
- 任何“防篡改”“不可篡改”措辞都必须改为“可检测特定篡改”，不得夸大。

**后果**：

- 篡改测试只验证已承诺的四类，不得声称覆盖尾部截断。
- 报告与 README 必须保留限制声明。

---

## ADR-008：语言、许可、Python 版本与打包

**状态**：已接受

**背景**：项目需要同时面向中文方法论文档与英文代码/CLI，且必须在单机 CPU 上可复现。

**决定**：

- 文档以中文为主；代码、CLI 输出、字段名、事件类型、错误码使用英文。
- 代码注释按需使用中文；公开 API 的 docstring 使用英文。
- 许可：MIT，版权行 `Copyright (c) 2026 life-os contributors`。
- Python：`requires-python >=3.10`；v0.1 在 Python 3.12 上验证。
- 运行时依赖：`jsonschema>=4.20`；开发依赖：`pytest>=8`、`ruff>=0.5`、`pyyaml>=6`。
- 包名 `life-os`，导入名 `lifeos`，CLI 入口 `lifeos = "lifeos.cli:main"`。
- 代码风格：`ruff`，`line-length=100`，`target-version="py310"`。
- 测试：`pytest`，`testpaths=["tests"]`，默认 `-q`。
- 不引入网络、数据库、Web 框架或模型 SDK 作为 v0.1 运行时依赖。

**后果**：

- `pyproject.toml` 是打包与工具配置的唯一来源。
- 新增运行时依赖必须说明必要性与离线可复现性；不得为小功能引入大型框架。

---

## ADR-009：文献验号与 BibTeX 生成规则

**状态**：已接受

**背景**：arXiv ID 凭记忆记录极易出错；本项目已明确要求“号—题一致”验证。手工维护 BibTeX 会引入无法追溯的条目。

**决定**：

- 任何 arXiv ID 在进入 `literature/literature_matrix.csv` 或 `literature/references.bib` 前，必须通过 arXiv API 验证：
  - 按 ID 抓取元数据；
  - 对标题做归一化（小写、去多余空白、统一标点）后与矩阵标题精确匹配；
  - 记录 `verified_at`（UTC）与 `review_status=verified`。
- 验证脚本必须 fail closed：任一 ID 不匹配、网络失败或返回为空时，退出非零，且不写入矩阵/BibTeX。
- 原始响应缓存到 `literature/cache/arxiv.json`，便于复算；缓存不得包含个人数据。
- `references.bib` 只由脚本生成，不手写；生成前必须重跑验证。
- 未验证条目只能留在草稿清单中，`review_status=unverified`，不得进入能力地图或结论。
- 论文声称与本地复现必须分开标注：`paper-claim`、`re-measured`、`personal`、`synthetic`。

**后果**：

- Q1 的硬门是“矩阵中无未验号条目”。
- 任何新增论文必须走同一脚本；不得用二手引用或记忆补号。

---

## ADR-010：文档权威与冲突处理

**状态**：已接受

**背景**：项目文档数量增加后，同一问题可能在 Charter、Blueprint、Roadmap、Architecture 中各有一套说法。若不规定优先级，实施时会挑对自己有利的版本。

**决定**：

- 权威顺序按问题类型划分，不按文件新旧：

  | 问题 | 权威文档 |
  |---|---|
  | 目的、公理、范围、非目标 | `PROJECT_CHARTER.md` |
  | 阶段顺序、退出条件、停止规则 | `ROADMAP.md` |
  | 代码契约、事件格式、状态机 | `ARCHITECTURE.md` |
  | 量化口径、聚合限制 | `QUANTIFICATION_PRINCIPLES.md`、`QUANTIFICATION_ADMISSION.md` |
  | 评测口径、样本量、分析计划 | `EVALUATION_PLAN.md` |
  | 术语定义 | `GLOSSARY.md` |
  | 数据分级与隐私 | `DATA_GOVERNANCE.md` |
  | 已记录的架构选择 | `DECISIONS.md`（仅对其明确覆盖的决策点） |

- `Q_ONE_BLUEPRINT.md` 是总体设计说明，不覆盖上述权威；`README.md` 是入口，不是规范来源。
- 发现冲突时：
  1. 停止实现，记录冲突；
  2. 按上表确定权威；
  3. 修改非权威文档，使其与权威一致；
  4. 若冲突涉及新的架构选择，新增 ADR；
  5. 在全仓库交叉引用检查通过前，不得标记阶段完成。
- `DECISIONS.md` 的 ADR 只在其主题范围内优先；若 ADR 与其他权威文档冲突，必须同步修改文档，不能保留两套说法。

**后果**：

- README、ARCHITECTURE、ROADMAP 的措辞必须一致；不允许“文档写一套、代码做一套”。
- 阶段完成判定必须附交叉引用检查结果。

---

## 待定事项

| 事项 | 为什么待定 | 解除条件 |
|---|---|---|
| Q-One 12 域的精确清单与 10 域映射 | 现有文档未给出 12 域名称，不能凭记忆补全 | 用户确认清单；映射表落盘并通过 Q3 评审 |
| `project_value` 是否在 Q3 启用 | v0.1 不需要，且容易滑向跨域总分 | Q3 有评测口径、算例与新增 ADR |
| 外部锚点的实现方式 | v0.1 范围外；需要独立存储与运维假设 | 明确存储位置、频率、恢复流程后立项 |
| Laya/Jev 适配器 | 未实测，商业/自述能力不能作为核心依赖 | 有可复现的本地评测与失败边界 |
| Q6 专用模型是否训练 | 无数据、无算力、无授权、无预注册 | `ROADMAP.md` Q6 全部前置满足 |
