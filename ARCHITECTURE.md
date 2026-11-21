# ARCHITECTURE

## 1. 目标与非目标

**目标**：用最小、可审计的代码，把「决策 → 基线 → 建议 → 人工决定 → 结局」固化成一条不可静默改写的记录链，并据此产出校准报告。

**非目标**：自动执行决定、跨域打分、预测人生结果、替代专业建议、在线服务。v0 是**单机、纯本地、无网络**的 Python 切片。

## 2. 组件

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│   CLI       │────▶│  models.py   │────▶│  gate.py    │
│  (cli.py)   │     │ 校验/状态机   │     │ 前置条件     │
└──────┬──────┘     └──────────────┘     └──────┬──────┘
       │                                        │
       │            ┌──────────────┐            │
       └───────────▶│  ledger.py   │◀───────────┘
                    │ 哈希链/追加    │
                    └──────┬───────┘
                           │ replay
                    ┌──────▼───────┐
                    │  report.py   │
                    │ 校准/区间     │
                    └──────────────┘
```

| 模块 | 职责 | 明确不做 |
|---|---|---|
| `cli.py` | 参数解析、命令编排、退出码 | 不实现业务规则 |
| `models.py` | 决策对象、输入校验、状态转移合法性 | 不读写文件 |
| `ledger.py` | 追加、哈希链、重放、校验 | 不解释业务语义 |
| `gate.py` | 建议前置条件与降级原因 | 不生成建议内容 |
| `report.py` | 描述统计、Brier、Wilson 区间 | 不做因果推断 |
| `schemas/decision.schema.json` | 外部输入契约 | 不替代运行时校验 |

依赖方向单向：`cli → models/gate/report → ledger`。`ledger` 不导入任何业务模块。

## 3. 数据流

1. `lifeos init`：创建数据目录（默认 `./data/`，可用 `LIFEOS_DATA_DIR` 覆盖），不预建账本；首次 append 时创建。
2. `lifeos create --file X.json`：JSON Schema + `models.validate` 双重校验；分配 `D-YYYYMMDD-<6hex>`；追加 `decision_created`。
3. `lifeos baseline --decision ID --option OPT`：仅允许从 `created` 进入；写入后状态为 `baseline_recorded`；重复写入或从其他状态写入一律拒绝。基线只能记录一次。
4. `lifeos recommend ...`：`gate.check` 读取投影状态；无基线 → 硬失败；通过后追加 `recommendation_made`。首次调用把状态从 `baseline_recorded` 转为 `recommended`；重复调用追加新建议、状态保持 `recommended`，历史全部保留，报告与 `decide` 使用**最后一次**建议。
5. `lifeos decide --decision ID --option OPT --by NAME [--reason TEXT]`：若已存在建议，默认以最后一条为参照并计算 `overrode_recommendation`，禁止同时传 `--no-recommendation`；若没有建议，必须显式传 `--no-recommendation`（用于「人自己决定」路径）。高风险/不可逆必须有非空理由；写入 `human_decision`。
6. `lifeos resolve --decision ID --success yes|no|partial|unknown [--notes TEXT]`：要求已 decide 且未 resolve；写入 `outcome_recorded`。
7. `lifeos abandon --decision ID --reason TEXT`：仅在 `created` / `baseline_recorded` / `recommended` 时允许，`reason` 必须非空。
8. `lifeos verify`：全量重算哈希链；失败退出 3。
9. `lifeos report`：先 verify，再重放，输出计数、比率、Brier 与样本量警告。
10. `lifeos show --decision ID`：先 verify，再输出该决策的完整事件时间线。

## 4. 账本格式

每行一个 JSON 对象，UTF-8，无 BOM：

```json
{
  "seq": 1,
  "ts": "2026-10-22T14:03:11Z",
  "type": "decision_created",
  "payload": {"id": "D-20261022-a1b2c3", "...": "..."},
  "prev_hash": "0000000000000000000000000000000000000000000000000000000000000000",
  "hash": "<sha256 hex>"
}
```

规则：

- `hash = SHA-256(canonical_json({seq, ts, type, payload, prev_hash}))`，不含 `hash` 字段本身。
- canonical JSON：`sort_keys=True`、`separators=(",", ":")`、`ensure_ascii=False`，UTF-8 编码。
- 首条 `prev_hash = "0" * 64`；此后指向上一条的 `hash`。
- `seq` 从 1 连续递增；`ts` 为 UTC ISO 8601（秒级，`Z` 后缀），仅作展示，排序以 `seq` 为准。
- 事件类型闭集：`decision_created`、`baseline_recorded`、`recommendation_made`、`human_decision`、`outcome_recorded`、`decision_abandoned`。未知类型 → 校验失败。
- 不提供 update/delete API。所有「修改」都是追加新事件，由投影取最新状态。

### 事件载荷

| type | payload 必需字段 |
|---|---|
| `decision_created` | `decision`（完整对象） |
| `baseline_recorded` | `decision_id`, `option_id`, `note?` |
| `recommendation_made` | `decision_id`, `option_id`, `confidence`, `success_probability?`, `rationale`, `source` |
| `human_decision` | `decision_id`, `option_id`, `by`, `reason?`, `overrode_recommendation` |
| `outcome_recorded` | `decision_id`, `success`(`yes/no/partial/unknown`), `notes?` |
| `decision_abandoned` | `decision_id`, `reason` |

`confidence` 与 `success_probability` 均为 `[0,1]`；后者可为 `null`（历史记录或不适用），但报告会把它排除出校准样本并显示排除数。

## 5. 状态机

```
created ──baseline──▶ baseline_recorded ──recommend──▶ recommended
   │                          │                          │
   │                          └────────decide────────────┤
   └────────────────decide───────────────────────────────┤
                                                          ▼
                                                       decided
                                                          │
                                                       resolve
                                                          ▼
                                                       resolved

created / baseline_recorded / recommended ──abandon──▶ abandoned
```

- `resolved` 与 `abandoned` 为终态；任何后续事件拒绝。
- `baseline` 只能从 `created` 进入且只能一次；`recommend` 首次调用使 `baseline_recorded → recommended`，重复调用保持 `recommended` 并追加建议；`decide` 可从 `created` / `baseline_recorded` / `recommended` 进入，但选项必须合法。
- 若已存在建议，`decide` 默认采用最后一条建议并自动计算 override，且禁止同时传 `--no-recommendation`；若无建议且未传 `--no-recommendation`，拒绝（防止「假装参考过建议」）。

## 6. 不变量

1. 账本是唯一事实源；`Decision` 对象是事件的投影，不单独持久化。
2. 追加前必须在同一把排他锁内完成「读末条 hash → 构造事件 → 单次 `O_APPEND` 写入 → `fsync`」。
3. 任何读取路径（show/report/decide 等）先 `verify`，失败即退出 3，不降级、不修复。
4. 门控失败不写入账本。
5. 核心模块不发起网络请求，不导入文献抓取脚本。
6. 建议可以重复，决定与结局各只能一次。
7. 任何自动执行路径都不存在；`auto_eligible` 在 v0 恒为 false。

## 7. 信任边界与已知限制

| 边界 | 威胁 | 现有防护 | 残余风险 |
|---|---|---|---|
| 人类输入 | 误填、前后矛盾 | Schema + 运行时校验 + 事件顺序约束 | 无法阻止自欺；只能保证记录一致 |
| 本地文件 | 手改、删除、截断 | 哈希链检测行内改动与中间删除 | **无法检测尾部截断**：删掉最后 N 行后剩余链仍自洽 |
| 并发进程 | 交错写、丢更新 | `fcntl.flock` 排他锁 + 单次写 | 非 POSIX 文件系统上锁语义不保证 |
| 未来模型适配器 | 提示注入、越权写 | 适配器只返回结构化建议，不能直接写账本 | v0 未实现，风险未实测 |
| 备份/同步盘 | 旧版本覆盖 | 无 | 用户责任；见 `DATA_GOVERNANCE.md` |

尾部截断的缓解需要外部锚点（例如定期把 `(seq, hash)` 发布到独立位置）。v0 不实现，报告中必须声明该限制。

## 8. 失败模式与退出码

| 情况 | 行为 | 退出码 |
|---|---|---|
| 参数/输入 JSON 非法 | 打印字段级错误，不写账本 | 2 |
| 门控拒绝（无基线、低置信度等） | 打印机器可读原因，不写账本 | 2 |
| 状态非法（重复 decide/resolve、终态后写入） | 拒绝并说明当前状态 | 2 |
| 账本哈希链断裂、seq 跳号、未知事件类型 | 拒绝继续，提示备份后人工处理 | 3 |
| 文件不存在（show 未知 ID） | 普通错误 | 2 |
| 未捕获异常 | 栈信息 + 非零 | 1 |

写入采用「先构造完整行再单次 write」；崩溃可能留下半行，此时 `verify` 会失败而不是静默跳过。

## 9. 并发与性能

- 单机、单用户假设；`flock` 只防多进程交错，不防多机。
- 重放为 O(n)，v0 目标规模 \(10^3\)–\(10^4\) 条事件；不做索引。
- 每次追加 `fsync`，以耐久性换吞吐；这是有意的取舍。

## 10. 扩展点（未实现）

- `Recommender` 协议：`recommend(decision) -> Recommendation`，适配器不得触碰账本。
- 只读数据导入器：把可穿戴/日历数据落到 `data/imports/`，不自动生成决策。
- 外部锚点：定期导出 `(seq, hash)` 到独立存储，缓解尾部截断。
- 加密：账本载荷静态加密（密钥不入库）。在实现前，敏感决策不应写入本系统。
