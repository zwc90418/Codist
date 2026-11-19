# 评审任务：C8-B（7 条越层边搬代码）复审

读 `dispatch/C8-B/prompt.md`、`prompt-r2.md`、`report.md`、`report-r2.md`、`report-r3.md`，看 `git diff`。只读；可跑单个测试模块；不跑全量。

七条边：#1 `closure→__main__`（FORWARD → domain `entry_authority`）、#2 `review_channel→code_registry`、#3 `drawing_checks→code_registry`（都改成注入 `known_codes`）、#4 `review_store→milestones`（PLAN_SCHEMA → domain `plan_model`）、#5 `drawing_prd→prd`（read_document → io `prd_registry`）、#6 `drawing_audit→drawing`（装载器 → 新 io `drawing_inputs`）、#7 `plan_model→ledger_store`（读盘入口 → 新 io `plan_inputs`，`plan_model` 只留纯 fold）。

`drawing_inputs`/`plan_inputs`/`clock` 三个新模块的 ARCH 归层由督导在 rev21 做，当前 `arch check` 的 3 条 MODULE_UNMAPPED + 19 条「未归层」是预期的。

## 请攻击

1. **`known_codes` 注入是否可能被传入子集而削弱接线负例门**：列出全部调用点（生产 + 测试 + `drawing audit` 链），逐个说明传的是哪个集合；有没有哪个调用点传的集合比原来的 `KNOWN_REJECT_CODES` 更小，从而让「引用未知码」本应被拒却放行。`review_channel` 三个入口的注入同理。
2. **对象同一性**：`drawing.py`/`prd.py`/`milestones.py` 的重导出是否真是同一个函数对象（`is`），有没有出现包装函数改变默认参数/文档/异常类型。
3. **`plan_inputs.derive` 顺序等价**：读 PRD → 图纸 → 事件 → 编辑判断的顺序与读取次数（原来是否也只读一次）；`plan_model` 是否真的不再 import `ledger_store`、不再 `Path(`；`drawing_graph`/`plan_render` 用到的纯函数是否还是同一对象。
4. **`drawing.py` 从 2054 缩到 1468 行**：删/搬走的东西有没有连公开 API 一起丢（子命令、`CheckModule` 类型、`_unreachable_ac_findings` 的语义、`load_*` 的错误信息）；`python -m codist.drawing <sub> --help` 是否仍全。
5. **`drawing_audit` 386 行 / `drawing_prd` 267 行**：搬进去的判定与 `drawing_inputs` 的装载职责是否混层（service 里是否出现读盘、io 里是否出现 finding 判定）。
6. **回归面**：`arch check` 是否只有那 22 条临时红、`W_ARCH_LAYER_IMPORT_STALE` 为 0、允许清单只少了 7 行；行数无增长；测试有没有被放宽。

## 输出

`## P0|P1|P2|P3-N` + 证据 + 最小改法；最后一行 `REVIEW: pass` 或 `REVIEW: blocked`。
