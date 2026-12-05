# 评审任务：C8-C（8 处判定读墙钟改为入口显式注入）

读 `dispatch/C8-C/prompt.md` 与 `dispatch/C8-C/report.md`，看 `git diff`。只读；可跑单个测试模块；不跑全量。

改动：8 处「判定函数在没收到日期时自己 `date.today()`」改为必填参数，由入口用 `clock.utc_now()` 取一次传下去；`arch/clock-allowlist.json` 删空（8 条限期债已还）。`clock.py` 是唯一读钟点（字节封印）。

## 请攻击

1. **有没有把债搬家**：新增的 `clock` 依赖是否只出现在入口层（cli/adapter/io），有没有 domain 模块（`checklist`/`drawing_task`/`prd`…）仍在导入 `clock`；`arch check` 新增的 7 条 `E_ARCH_LAYER_IMPORT_INPUT` 是否都是「clock 未归层」这一条临时原因，而不是真的越层。
2. **语义是否等价**：原来「同一轮判定里每处各取一次 `date.today()`」与现在「入口取一次传下去」相比，哪些行为会变（跨午夜、`--now` 显式时间、本地时区 vs UTC 日期边界）？这些差异是否被接受并写在代码/docstring 里，还是悄悄变了？
3. **`--now` 路径**：`arch_impact.now_iso(at)` 与各命令的 `--now` 是否仍走同一条链；显式 `--now` 的时区/日期解析是否与默认路径一致（默认本地日期 vs UTC 日期）。
4. **测试是否被削弱**：56 个测试文件被改动。逐类核对：是「补参数」还是「改断言/放宽期望」？特别看 `tests/test_prd_register*.py`、`test_drawing_audit.py`、`test_m5b_checks.py`、`test_arch_clock_shape.py`、`test_run_debt.py`——原来断言「过期/到期」的用例是否仍然断言同样的边界。
5. **契约层**：这些函数的公开签名变化，`docs/`（如 `docs/DISPATCH-TEMPLATE.md`、`docs/M2-EXECUTABILITY-DESIGN.md`）里若写死了签名是否需同步；有外部消费者（其它主项目）依赖这些函数吗。
6. **回归**：`arch check` 除 9 条 error（1 条 PRD pin + 8 条 clock 相关临时红）外没有新增；行数棘轮无增长；`clock-allowlist.json` 为空数组时 `arch_clock` 的行为（空清单不应被当成「未登记」误报）。

## 输出

`## P0|P1|P2|P3-N` + 证据 + 最小改法；最后一行 `REVIEW: pass` 或 `REVIEW: blocked`。
