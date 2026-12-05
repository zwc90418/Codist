角色：独立只读评审者（DRW-0057 / T01 施工验收，第 1 轮）。对象：工作树里 T01 的实际改动。**不运行测试套件**（会挂死）、不改文件、不写账本。

任务来源：`drawings/DRW-0057.md` 的 T01（`REQ-193` / `AC-219`，五条 case），施工 worker 的回执在 `dispatch/DRW-0057/T01/report.md`。

改动文件（worker 声称全部在写集内）：
- 新建：`src/codist/rebind.py`（174 行）、`src/codist/drawing_rituals.py`（209 行）、`tests/test_m10_rituals.py`（215 行）
- 修改：`src/codist/drawing.py`、`src/codist/ledger_store.py`、`src/codist/ledger.py`、`src/codist/next_model.py`、`src/codist/supervisor.py`、`src/codist/channel_adapter.py`、`tests/test_supervisor_budget.py`
- 行数实测（现在）：drawing.py 1648、ledger_store.py 408、ledger.py 143、next_model.py 407、supervisor.py 400、channel_adapter.py 475；图纸声明的前值是 1650/413/143/407/400/475。

请只回答四问，每问给文件与行号：

1. **断言强度**：`tests/test_m10_rituals.py` 的五条用例是否真的验到 `AC-219/c1..c5` 的判据？重点看 c5——`channel_startup_transient` 的错误类、**重试 2–3 次**（一次放弃或超过 3 次必须判红）、`E_LEDGER_BUSY` 独立有界且不共用次数、非目标错误零重试；再看 c1——`amend --apply` 是否真的锁内重验、只补两条激活各一次、拒绝时零写。
2. **实现与测试是否同源**：实现里的关键判断（容差边界、三类 rebind、只读 check、wait 界限、唤醒包归档）是否被测试从**真实入口**驱动，还是测试自造了实现没有的旁路（例如 monkeypatch 掉关键函数、把断言写在辅助函数里而真实路径没调用）。
3. **行数与挪移**：被改文件是否真的净变化 ≤0；有没有把生产逻辑挪进测试文件、注释或新模块来凑行数；`rebind.py`/`drawing_rituals.py` 的职责是否与图纸 D-01/D-02 一致（不是把 `drawing.py` 的旧逻辑原样搬走再复制一份）。
4. **越权与遗留**：有没有改 `prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`（`git status` 里这些路径的改动是否都来自本轮 T01）；有没有留下调试打印、临时文件、被跳过的测试（`skip`/`expectedFailure`）。

输出格式（严格）：
- `VERDICT: pass|pass-with-notes|fail`
- `COUNTS: P0=<n> P1=<n> P2=<n> P3=<n>`
- `FINDINGS:` 每条 `- [P1] <位置> | <问题> | <依据>`；没有写 `-（无）`
- `COVERAGE: <写明是否逐条核过 AC-219 的 c1..c5>`

只读、不执行测试、不修改文件。
