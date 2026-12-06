# 五问：life-os（full 级审计）

产物日期：2026-12-04（来源: 本轮任务指定文件名与日期）
题面唯一载体：`.agent-memory/prompts/five-questions.md`；机器层基线 `.agent-memory/five-questions/life-os.md` 标为 `auto`，其中 `Q1/Q4/Q5` 未做，本轮升为 `full`（来源: 两文件原文）。
本轮**只审不改**：不改源码/数据/配置、不 commit/push；仅新增本报告并按指令登记（来源: 本轮任务硬约束）。
底物探测结论：这是「文档规格先行、核心库部分实现」的项目——有 `models.py` / `ledger.py` 两个模块，但 `cli.py` / `gate.py` / `report.py` / `scripts/check.sh` 均不存在，`tests/` 为空（来源: `find life-os/src -maxdepth 3`、`find life-os/tests -maxdepth 3` 与本轮 missing-file 探测输出）。

## verifier

- `python3 scripts/resource-guard.py --check` → `EXIT=1`（预期，仅记录）；`--once --json` → `"level":"warn"`，原因含 `/ 已用 90.89% > 90.0%`（来源: 两条命令输出）。重活全部走 `nice -n 10`，单命令 `timeout` 不超过 `120s`（来源: 本轮命令记录）。
- `python3 scripts/five_questions.py prompt --project life-os` → `PROMPT_EXIT=0`，题面从唯一载体读取（来源: 命令输出）。
- `git -C life-os rev-parse HEAD` → `90da39313f68477d3c04426930783ac7adc57649`；`git -C life-os log -1 --format='%h %cd %s' --date=short` → `90da393 2026-11-21 life-os: initial open-source release (docs + src + data schema)`；探测时 `git -C life-os status --porcelain` 无输出（来源: 三条命令输出）。
- `find life-os -name '*.py' -not -path '*/.git/*' -print0 | xargs -0 wc -l` → `255 life-os/src/lifeos/ledger.py`、`501 life-os/src/lifeos/models.py`、`756 total`（来源: 命令输出）。
- `find life-os -maxdepth 1 -name '*.md' -print0 | xargs -0 wc -l | tail -1` → `1843 total`；`find life-os -maxdepth 1 -name '*.md' -type f | wc -l` → `12`；`git -C life-os ls-files | wc -l` → `20`，其中 `*.py` 为 `2`（来源: 四条命令输出）。
- 环境：`python3 -V` → `Python 3.12.3`；`python3 -c 'import jsonschema; print(jsonschema.__version__)'` → `4.26.0`；`python3 -m pytest --version` → `pytest 7.4.4`（来源: 三条命令输出）。
- `cd life-os && PYTHONDONTWRITEBYTECODE=1 timeout 60s nice -n 10 python3 -m pytest -q -p no:cacheprovider` → `PYTEST_RUN_EXIT=5`，`tests/` 无测试文件（来源: 命令输出与 `find life-os/tests -maxdepth 3`）。
- `PYTHONPATH=life-os/src python3 -c 'import lifeos.cli'` → `ModuleNotFoundError: No module named 'lifeos.cli'`，`IMPORT_EXIT=1`（来源: 命令输出）。
- 本轮临时复现脚本 `/tmp/lifeos_fq_20261204t0556_repro.py`（非项目文件）输出：`BASE_VALIDATE ok`、`LOW_CONFIDENCE_ACCEPTED recommended 0.0`、`INF_COST_BUILT inf`、`INF_COST_LATE_ERROR ledger_unserializable_payload`、`SCHEMA_OVERRIDE_ACCEPTS yes`、`TAMPER_DETECTED ledger_hash_mismatch line 2`、`TAIL_TRUNCATION {'ok': True, 'records': 1, ...}`（来源: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=life-os/src timeout 120s nice -n 10 python3 /tmp/lifeos_fq_20261204t0556_repro.py` 输出）。
- 本轮临时基准脚本 `/tmp/lifeos_fq_20261204t0556_bench.py`（非项目文件）输出：`VALIDATE_N=2000 WALL_S=0.248189 PER_CALL_US=124.09`、`EVENTS=600`、`REPLAY_REPS=20 WALL_S=0.297258 PER_EVENT_US=24.77 STATES=200`、`APPEND_N=200 WALL_S=0.722347 PER_EVENT_MS=3.612 VERIFY_OK=True VERIFY_RECORDS=200 LAST_SEQ=200`（来源: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=life-os/src timeout 120s nice -n 10 python3 /tmp/lifeos_fq_20261204t0556_bench.py` 输出）。
- AST 扫描：`FILES=2 DEFS=37 ZERO_NAME_USE=5`，零引用为 `build_decision`、`project`、`validate_transition`、`verify`、`append_event`；顶层重复符号 `DUP_TOP_LEVEL=3 EVENT_TYPES,TS_RE,format_ts`（来源: 本轮 `python3 - <<'PY'` AST 扫描输出）。
- 并发小测：`WORKERS=2 PER_WORKER=50 RECORDS=100 SEQ_CONTIGUOUS=True VERIFY_OK=True EXITCODES=[0, 0]`（来源: 本轮 `multiprocessing` + 临时账本命令输出）。
- 审计结束时 `git -C life-os status --porcelain` 仅显示 `?? notes/`，`git -C life-os diff --stat` 无输出；源码/数据/配置未改，本报告是本轮 mandated 新增未跟踪文件（来源: 两条命令输出与本轮任务约束）。

---

## 1. 把这段代码的性能提升 100 倍 <!-- 来源: .agent-memory/prompts/five-questions.md:29 -->

**裁决：不采纳（本轮只审不改，实测提升 0 倍；且目标与当前底物量纲不匹配）。** 证据：`git -C life-os diff --stat` 无输出，未做任何优化；`?? notes/` 仅为本轮报告（来源: 两条命令输出）。

- 基线输入校验：`VALIDATE_N=2000 WALL_S=0.248189 PER_CALL_US=124.09`，工作是一次 `jsonschema` 校验加重复 option id 扫描（来源: 临时基准脚本输出与 `src/lifeos/models.py:133-150`）。
- 基线状态重放：`EVENTS=600`、`REPLAY_REPS=20 WALL_S=0.297258 PER_EVENT_US=24.77 STATES=200`，每个事件 deepcopy 一次状态（来源: 临时基准脚本输出与 `src/lifeos/models.py:326-334`）。
- 基线账本追加：`APPEND_N=200 WALL_S=0.722347 PER_EVENT_MS=3.612 VERIFY_OK=True VERIFY_RECORDS=200 LAST_SEQ=200`，每次 `fsync` 是有意耐久性取舍（来源: 临时基准脚本输出、`src/lifeos/ledger.py:240` 与 `ARCHITECTURE.md:145-149`）。
- 100 倍目标折算后分别约为 `1.24us`、`0.248us`、`0.036ms`（由上一条基线逐项除以题面目标 `100` 得出；来源: 临时基准脚本输出与 `.agent-memory/prompts/five-questions.md:29`）；追加路径的 `fsync` 不可能靠纯 Python 微优化达到该量级，本轮未测量任何加速方案，不写成收益（来源: `src/lifeos/ledger.py:240` 与 `git -C life-os diff --stat` 无输出）。
- Profile 定位：`models.py:456(project)` 累计 `4.908s`、`copy.py:118(deepcopy)` 累计 `4.455s`、`models.py:326(_apply_event)` 累计 `2.467s`（五次 profile 重放的 `cProfile` 输出；来源: 临时基准脚本输出）。cProfile 本身有开销，只用于定位热点，不当作加速比（来源: 同一命令输出）。
- 未做/做不到：没有 CLI 或端到端命令可基准，只有库函数基线；`100` 倍为未达成目标而非结论（来源: `pyproject.toml:17-18` 与 `find life-os/src` 输出）。

## 2. 删掉一半代码，同时保留所有功能 <!-- 来源: .agent-memory/prompts/five-questions.md:33 -->

**裁决：不采纳（可证安全删除量为 0 行；删一半会失去公开 API 或破坏声明的功能面）。** 证据：`wc -l` 与测试输出见 verifier（来源: 命令输出）。

- 规模：源码 `756 total`，文档 `1843 total`，tracked 文件 `20`、其中源码 `2`（来源: `wc -l` / `git ls-files` 命令输出）。
- 功能保全判据缺失：`PYTEST_RUN_EXIT=5`，`tests/` 为空；题面要求「无测试则先补最小断言再动刀」，本轮只审不改，因此没有合法前置条件证明删后功能仍在（来源: pytest 命令输出与 `.agent-memory/prompts/five-questions.md:33-36`）。
- 零引用符号：`FILES=2 DEFS=37 ZERO_NAME_USE=5`，零引用者是 `build_decision`、`project`、`validate_transition`、`verify`、`append_event`（来源: AST 扫描输出）。它们正是库对外 API，`src/lifeos/models.py:153`、`src/lifeos/models.py:456`、`src/lifeos/models.py:495`、`src/lifeos/ledger.py:183`、`src/lifeos/ledger.py:196`（来源: AST 扫描输出与对应文件行号）。按题面「删功能凑数作废」，本轮可证安全删除量为 `0` 行（来源: 前述 AST 输出、pytest 输出与题面约束）。
- 重复符号：`DUP_TOP_LEVEL=3 EVENT_TYPES,TS_RE,format_ts`，分别位于 `src/lifeos/models.py:28` / `src/lifeos/ledger.py:13`、`src/lifeos/models.py:39` / `src/lifeos/ledger.py:24`、`src/lifeos/models.py:110` / `src/lifeos/ledger.py:60`（来源: AST 扫描输出）。重复常量可合并，但没有测试能证明合并后行为不变，且收益远小于「一半」，本轮不计为可删（来源: pytest 输出与 AST 扫描输出）。
- README 宣称「代码：`0` 行；测试：`0` 个」与实测 `756 total` 行直接冲突，不能拿文档里的零当删除基线（来源: `README.md:27` 与 `wc -l` 命令输出）。

## 3. 找出所有潜在的边界条件和逻辑漏洞 <!-- 来源: .agent-memory/prompts/five-questions.md:37 -->

**裁决：采纳（按六类枚举，发现 5 条可复现真漏洞；本轮只审不改，全部列待办）。** 「所有」不可证，故只报可复现项与已查判据（来源: 题面 `.agent-memory/prompts/five-questions.md:37-40` 与本轮复现输出）。

**真漏洞清单（逐条 `path:line` + 复现）**

- 可运行入口缺失 — `pyproject.toml:18` 声明 `lifeos = "lifeos.cli:main"`，但 `src/lifeos/` 只有 `ledger.py`、`models.py`（来源: 两文件原文与 `find life-os/src` 输出）。复现：`PYTHONPATH=life-os/src python3 -c 'import lifeos.cli'` → `ModuleNotFoundError: No module named 'lifeos.cli'`；`README.md:30-48` 的快速开始命令全部不可执行（来源: 命令输出与 `README.md:30-48`）。
- 低置信度建议未被门控拒绝 — `src/lifeos/models.py:363` 只校验 `confidence` 在 `[0,1]`，而 `GLOSSARY.md:48` 写默认阈值 `0.70`、`ROADMAP.md:133` 把「置信度 < 0.70」列为负向测试退出条件（来源: 三处原文）。复现：临时脚本对已记录基线的决策提交 `confidence=0.0`，得到 `LOW_CONFIDENCE_ACCEPTED recommended 0.0`（来源: `/tmp/lifeos_fq_20261204t0556_repro.py` 输出）。
- `validate_transition` 不核对事件主体 — `src/lifeos/models.py:495-501` 直接把传入 `decision` 交给 `_apply_event`，不比对 `payload.decision_id`（来源: 函数体原文）。复现：把 `decision_id=D-20261204-bbbbbb` 的 `human_decision` payload 传给 `D-20261204-aaaaaa` 的状态，输出 `ID_MISMATCH_TARGET D-20261204-aaaaaa PAYLOAD_ID D-20261204-bbbbbb AFTER_STATUS decided`（来源: 临时复现脚本输出）。`project` 路径按 payload id 选状态，不受此漏洞影响（来源: `src/lifeos/models.py:478-487`）。
- 非有限输入延迟失败 — `schemas/decision.schema.json:56-59` 只约束 `minimum: 0`，`src/lifeos/models.py:207-216` 用普通比较接受 `float('inf')`，直到 `src/lifeos/ledger.py:36-46` 的 `allow_nan=False` 才抛错（来源: 三处原文）。复现：`INF_COST_BUILT inf` 与 `INF_COST_LATE_ERROR ledger_unserializable_payload Out of range float values are not JSON compliant: inf`（来源: 临时复现脚本输出）。
- 隐藏 schema 覆盖点 — `src/lifeos/models.py:82-84` 允许 `LIFEOS_SCHEMA_PATH` 指向任意 JSON；全仓 grep 仅命中该代码行，文档无此开关（来源: 代码原文与 `grep -R -n 'LIFEOS_SCHEMA_PATH' life-os` 输出）。复现：把环境变量指向 `{}` 后 `validate_decision_input({"not_a_decision": 1})` 通过，输出 `SCHEMA_OVERRIDE_ACCEPTS yes`（来源: 临时复现脚本输出）。触发需控制进程环境；本轮按「绕过外部输入契约的配置注入」计入真漏洞（来源: `schemas/decision.schema.json:1-6` 对该文件的契约声明与复现输出）。

**六类枚举**

- 输入域：查了 schema 字段边界、置信度范围、非有限数、重复 option id；发现低置信度、非有限数两条真漏洞，重复 id 在 `src/lifeos/models.py:138-150` 有显式检查（来源: 临时复现输出与代码行号）。
- 并发：查了 `fcntl.flock` 排他锁与单次 `O_APPEND`，`WORKERS=2 PER_WORKER=50 RECORDS=100 SEQ_CONTIGUOUS=True VERIFY_OK=True EXITCODES=[0, 0]`；本类未发现新漏洞，非 POSIX 文件系统风险已在 `ARCHITECTURE.md:126` 声明（来源: 并发小测输出与该文档行）。
- 失败注入：查了行内篡改、中间删除、尾部截断；`TAMPER_DETECTED ledger_hash_mismatch line 2` 说明篡改可检出，`TAIL_TRUNCATION {'ok': True, 'records': 1, ...}` 说明尾部截断仍通过，但这是 `ARCHITECTURE.md:125,130` 与 `DECISIONS.md:229` 已声明的已知限制，不重复计为新漏洞（来源: 临时复现输出与三处文档原文）。
- 资源上限：查了重放复杂度与追加持久化，`ARCHITECTURE.md:145-149` 明确重放 O(n)、目标规模 `10^3`–`10^4` 事件、每次 `fsync`；profile 热点是 deepcopy 而非无界增长（来源: 该文档行与基准脚本 profile 输出）。`notes` 字段无 `maxLength`，未做压力测试，不计真漏洞（来源: `schemas/decision.schema.json:60-62`）。
- 时序：查了 `ts` 顺序与 `seq` 顺序，`ARCHITECTURE.md:72` 明确 `ts` 仅展示、排序以 `seq` 为准；`src/lifeos/ledger.py:108-115` 强制 `seq` 连续，本类未发现新漏洞（来源: 两处原文）。
- 权限/配置：查了账本文件权限与环境变量；`src/lifeos/ledger.py:214-220` 做 `0o600` 与 `fchmod`，而隐藏 `LIFEOS_SCHEMA_PATH` 可绕过输入契约，计为真漏洞（来源: 代码行号、grep 输出与复现输出）。

## 4. 假设你有无限时间，重新审视整个技术方案 <!-- 来源: .agent-memory/prompts/five-questions.md:41 -->

**裁决：采纳 1 个方向（先让声明与实现一致），不采纳整体重写。** 证据如下（来源: 题面 `.agent-memory/prompts/five-questions.md:41-48`）。

- 当前方案最贵的决定：先把 `CLI / gate / report / 校准 / 多阶段 roadmap` 写成完整规格和产品承诺，却只落了 `models.py` 与 `ledger.py`（来源: `ARCHITECTURE.md:28-37`、`README.md:30-50`、`ROADMAP.md:115-140` 与 `find life-os/src` 输出）。代价是可执行面与文档面脱节：缺失 `cli.py`、`gate.py`、`report.py`、`scripts/check.sh`，`tests/` 为空，而文档已达 `1843 total` 行 / `12` 个文件，源码仅 `756 total` 行 / `2` 个文件（来源: missing-file 探测、`wc -l` 与 `git ls-files` 输出）。
- 如果今天重做：先做最小闭环 `create → baseline → recommend → decide → resolve → verify → report`，每一步配负向测试；门控先实现「已记录基线」硬门与 `confidence < 0.70` 拒绝，其他软门保留为显式 TODO（来源: `ROADMAP.md:129-138` 的退出条件与 `GLOSSARY.md:48` 的阈值）。不先写大规格，不为尚未实现的模块留假入口（来源: `pyproject.toml:17-18` 与 import 失败输出）。
- 真该改 vs 只是更优雅：真该改 = 修复上述五条真漏洞，并让 `pyproject.toml:18` 的入口与 `README.md:30-48` 的命令要么实现、要么撤回；更优雅 = 为未来 LLM 适配器预留复杂协议，当前 `Q_ONE_BLUEPRINT.md:156-171` 已明确未实现，不纳入本轮（来源: 相应文件原文与复现输出）。
- 迁移成本与回滚点：需补齐 `4` 个缺失文件与测试，并对 `12` 个文档文件 / `1843 total` 行做口径对齐；现有 `756 total` 行源码保留，人力与墙钟未测量，不写估算（来源: missing-file 探测、`wc -l` 输出）。回滚点是干净 HEAD `90da39313f68477d3c04426930783ac7adc57649`，`git -C life-os diff --stat` 无输出且 status 仅 `?? notes/`（来源: `git rev-parse`、`git diff --stat`、`git status --porcelain` 输出）。
- 与前面结论交叉：方案层若补齐 CLI/gate/report，第 1 条现有库函数基线不再代表端到端性能，需重测；第 2 条「删一半」仍不成立，因为缺的不是冗余而是缺失实现与测试（来源: 基准脚本输出、pytest 输出与 missing-file 探测）。

## 5. 以顶级工程师的标准，把这个项目重新打磨一遍 <!-- 来源: .agent-memory/prompts/five-questions.md:45 -->

**裁决：采纳（列 4 项有判据差距；本轮只审不改，改动进待办）。** 每项给「现状 → 改法 → 验证方式」（来源: 题面 `.agent-memory/prompts/five-questions.md:45-48`）。

- 可运行入口：现状 `pyproject.toml:18` 指向 `lifeos.cli:main`，`PYTHONPATH=life-os/src python3 -c 'import lifeos.cli'` → `IMPORT_EXIT=1`；改法为实现 `cli.py` 或先撤回 entry point 与快速开始；验证为 import 成功且 `README.md:30-48` 每条命令可冒烟（来源: 命令输出与两文件原文）。
- 可测试性：现状 `PYTEST_RUN_EXIT=5`、`tests/` 为空，`ROADMAP.md:131-138` 的退出条件全未勾选；改法为先补五条真漏洞的负向测试与账本篡改测试；验证为 `pytest` 全绿且负例必须红（来源: pytest 输出、find 输出与该文档行）。
- 配置边界：现状 `src/lifeos/models.py:82-84` 的 `LIFEOS_SCHEMA_PATH` 无文档、无约束，`SCHEMA_OVERRIDE_ACCEPTS yes`；改法为移除或文档化并拒绝非预期路径；验证为指向 `{}` 时输入校验必须失败（来源: grep 输出、复现输出与代码行号）。
- 依赖与 CI：现状 `pyproject.toml:15` 要 `pytest>=8`，本机 `pytest 7.4.4`，且仓库无 `.github` workflow 文件（来源: 两文件原文、`python3 -m pytest --version` 与 `find life-os -maxdepth 4 -type f -path '*/.github/workflows/*'` 输出）；改法为锁版本并在 CI 跑同一套负向测试；验证为 CI 日志出现 `pytest` 全绿且版本一致（来源: 前述命令输出）。

---

## 收尾

- 五条裁决：性能 ×100 不采纳（实测提升 `0` 倍，来源: `git -C life-os diff --stat` 无输出与基准脚本输出）；删一半不采纳（可证安全删除 `0` 行，来源: AST 扫描与 pytest 输出）；边界漏洞采纳（六类枚举、`5` 条真漏洞，来源: 临时复现脚本输出）；方案重审采纳（先对齐声明与实现，来源: missing-file 探测与文档原文）；顶级打磨采纳（`4` 项有判据差距，来源: 各 `path:line` 与命令输出）。
- 真漏洞数：`5`（入口缺失、低置信度未拒绝、事件主体未核对、非有限输入延迟失败、隐藏 schema 覆盖；来源: `/tmp/lifeos_fq_20261204t0556_repro.py` 输出与 `pyproject.toml:18`）。
- 未做/做不到：`100` 倍目标未达成且本轮不优化（来源: 基准脚本输出与 `git -C life-os diff --stat` 无输出）；「所有边界」不可穷尽证明，仅完成六类枚举（来源: 题面 `.agent-memory/prompts/five-questions.md:37-40` 与 Q3 枚举）；尾部截断按文档限制存在且本轮不修（来源: `ARCHITECTURE.md:125`、`DECISIONS.md:229` 与复现输出）；不改源码/数据/配置、不提交、不 push（来源: `git -C life-os status --porcelain` 仅 `?? notes/`、`git -C life-os diff --stat` 无输出与本轮任务约束）。
- 一句话总结：先补齐或撤回 `lifeos.cli` 入口，因为当前安装入口直接 `ModuleNotFoundError`，README 的快速开始没有一条能跑（来源: `pyproject.toml:18` 与 import 失败输出）。

## 待办 / 未做

- 修五条真漏洞，顺序建议：入口契约 → 低置信度门控 → `validate_transition` 主体核对 → 非有限数早拒 → schema 覆盖点收口（来源: Q3 真漏洞清单与复现输出）。
- 补 `cli.py`、`gate.py`、`report.py`、`scripts/check.sh` 与测试，再按 `ROADMAP.md:129-138` 逐条勾选退出条件（来源: missing-file 探测与该文档行）。
- 补最小端到端基准后重测性能与删减空间；本轮库函数基线只在当前部分实现下有效（来源: 基准脚本输出与 `find life-os/src` 输出）。
- 本轮所有临时脚本都在 `/tmp`，不属于项目产物；项目源码/数据/配置未改（来源: `/tmp/lifeos_fq_20261204t0556_repro.py`、`/tmp/lifeos_fq_20261204t0556_bench.py` 路径与 `git -C life-os diff --stat` 无输出）。
