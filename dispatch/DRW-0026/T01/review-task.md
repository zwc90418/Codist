# DRW-0026 T01 独立只读代码评审任务（Round 1）

你是只读代码评审者。**严禁修改任何文件，严禁运行测试套件（不要执行 unittest / pytest / gates.py）**；只阅读相关源码、图纸与证据文件并给出结构化评审结论。

## 评审范围与文件

任务：`DRW-0026 / T01`（L3 历史查询：`ledger query` 四项过滤 + `ledger view --tier 3` 摘要与归档收据路径），对应 `PRD-0001` rev40 的 `REQ-169` / `AC-195`（本任务证 `c1`；`c2` 归 T02，`c3` 归 T03）。

请重点审阅以下文件：
- 图纸合同：`drawings/DRW-0026.md`（§2–§5 的 T01 规格、`steps[]`、`expected[]`、`must_not[]`、`W-01`、`W-02`）
- 新增模块：`src/codist/ledger_query.py`（ARCH rev42 `planned` 模块，`layer=service`，上限 ≤400 行）
- 修改模块：`src/codist/ledger_view.py`（`layer=service`，原 400/400 行，净增须 ≤0，只保留 `--tier 3` 入口与渲染转发）
- 修改模块：`src/codist/ledger.py`（`layer=cli`，上限 ≤400 行，显式逐个 `add_argument`，禁循环折叠）
- 能力基线：`docs/capability-baseline.json`（登记 `query` 及 `--task/--object/--type/--since-seq`，`claimed_by: "REQ-169"`，`ratchet.total: 486`）
- 新增测试：`tests/test_ledger_query.py`（`c1`、`W-01`、`W-02`、`Path.open`/`builtins.open` 不扫归档正文监控）
- 对齐测试：`tests/test_ledger_view.py`（按图纸 §4 风险 2 升级原 `--tier 3` 越界探针为 `--tier 5` 与 `{1,2,3}`，不删断言）
- 证据日志：`dispatch/DRW-0026/T01/run/01-red.out`、`02-c02.out`、`03-c03.out`、`04-c04.out`、`05-c05.out`、`gates.log`

## 评审纪律与口径（必须严格遵守）

1. **三透镜必答**：请分别给出 `biz`（需求/AC/测试真断言核对）、`break`（边界/错误分类/回归/周边调用方核对）、`arch`（ARCH rev42 分层方向、无环依赖、≤400 行上限、显式 `add_argument`、只读零写盘、注入时钟确定性核对）三栏结论。
2. **契约绑定规则**：每一条 **P0 / P1 / P2** finding 都**必须显式引用** `drawings/DRW-0026.md` 中 T01 的具体 `expect` / `must_not` / `W-01` / `W-02` / `done_when.fail` 条款或 `PRD-0001` 的 `AC-195` 具体 case；引用不上的建议一律只能记为 `advisory`（不进 P0/P1/P2 计数，不阻塞通过）。
3. **已知施工期外部状态（不属 T01 缺陷）**：
   - `codist.arch check` 对 `src/codist/ledger_query.py` 输出预期告警 `W_ARCH_PLANNED_MATERIALIZED`（`exit=0`）；`09-closure --milestone M8` 因 `arch/ARCH-0001.md` 仍标 `planned` 而报 `E_ARCH_MODULE_UNMAPPED`，属督导收口转正职责（worker 禁写 `arch/**`）。
   - `tests/test_code_capability_trace.py` 与 `tests/test_capability_claim_binding.py` 不在 T01 写集内，其冻结摘要/计数同步将作为遗留项在 `report.md` 交回督导处理。
   - `AC-195/c2`（L4 `stage=close` 清债）与 `AC-195/c3`（四层删缓存集成）归 T02/T03，不在 T01 范围。

## 输出格式要求

请输出清晰 Markdown，包含：
1. `VERDICT: pass` 或 `pass-with-notes` 或 `fail`
2. `COUNTS: P0=<n> P1=<n> P2=<n> P3=<n> advisory=<n>`
3. 三透镜结论：`biz` / `break` / `arch`
4. `Findings` 列表（每条含编号、级别、文件与行号、引用的契约条款、具体问题描述与修复建议；无则写 `None`）
5. `Advisory` 列表（可选）
