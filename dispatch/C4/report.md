STATUS: blocked

`ARCH-0001` rev20 的 `@4` 草稿和共享机器门已实现。尚缺生产 `arch check --json` 的分栏输出；该序列化入口不在任务写入范围，见 `blocked.md`。未签字、未注册、未改账本/PRD/图纸/评审，未写 Git、未运行全量套件。

| 验证 | 结论 |
|---|---|
| 原始 rev19 / rev20 默认 `arch check` | exit 0 / 0；rev20 只有 14 条存量需求未覆盖警告和 D8 未校准警告 |
| rev20 加 `--placeholder` | exit 2；唯一阻塞码 `E_PLACEHOLDER_MISSING` |
| 定向 unittest | exit 0，176 tests；包括历史快照、临时根注册、下游 pin/minimal/里程碑兼容 |
| 生产入口探针 | 正例 exit 0，负例 exit 2；缺 priority / conflict_rule 两入口同码，零 `arch.registered`、零快照 |

- `arch_hash`：`e5e896b5a4905bc0c9f3f2720ec9bcee52ab1716b9c2a63e8daf6d49fe75b156`（`arch_schema.content_digest`）。
- `arch/ARCH-0001.md`：102219 字节，SHA-256 `ce7b96475e24c561b91874dc47248f5736430e9176dee752ec850047308e50f4`。
- 16 组件、107 模块（99 `existing`，8 `planned`）。rev19 实测为 97 个映射、8 个计划、8 个缺映射，不是任务描述的 9 个缺映射；名单本身正确。本轮再增 `arch_clock` / `arch_contract` 两个现状映射。
- 新门：驱动完整性、文件集双向映射、规模棘轮、时钟扫描、组件反例、证据 kind、目标/差距/迁移。新规模基线是候选源码实测的 46 个大于 400 行文件，过 rev20 未清退则拒；不是对 §9 历史债务的批准或核销。

## 判断依据

- 8 个漏映射按实际职责：`code_registry`（工具码表 domain）；`drawing_arch_pin`、`run_debt`（图纸读取 io）；`findings`（评审 CLI）；`ledger_shapes`（账本 domain）；`prd_contract_baseline`（PRD 读盘 io）；`review_record_gate`（推进门 service）；`rules`（规则工具 CLI）。旧模块的组件、层均未迁移。
- 原 `tests/arch_support.py` 实为不带快照的 `@2` 历史 pin 安装器，显式保留旧构造；现行可注册 `arch_block()` 实际在 `tests/design_chain_support.py`，该处升 `@4`。`@3` 读取以真实 rev19 快照回归。
- `@4` 正文与 `arch.registered` 快照封套分别版本化：账本入口只认旧封套标记，未改它；临时注册后快照中的 machine schema 确认为 `@4`。草稿 `check` 可未签，`register_file` 仍拒未签。
- V5 原文的三个行号已漂移，清单只保留对应现行调用：`checklist.py:1209/1228` 与 `portability.py:119`。文件数量与行号均从本轮工作树实测，不将 42 或 97 固化为门槛。
- `run/01-arch-check-before.out` 至 `run/07-pair-through-entry.out` 为实际输出；AC 分句、未做项目及后续责任见 `receipt.md`。
