# T05 派工提示（r2，规则③方向澄清）

你在 r1 提出了规则③的歧义并停下；**r2 明确口径后继续实现**。仓库根，直接在主路径改；基线 334 条通过。

## 0. 对 r1 提议的裁定

**规则③只沿 authority 符号的“出边”判**：`wiring.from == authority 符号`。入边（`wiring.to == authority 符号`）不算另一端模块。

理由：图纸正文 T05《越界判定》规则②的原话已经写明——否则 T01 会因 W-18（`drawing#main → ledger_store#events`）与 W-19（`milestones#main → ledger_store#events`）顺带认领 `drawing.py`/`milestones.py`，`import_only` 当场作废。rev21 的意图就是不让入边反向认领调用方。因此：

- W-18/W-19 是入边，**不得**让 T01 认领 `src/codist/drawing.py`、`src/codist/milestones.py`；
- 这两个文件对 T01 只按 `import_only` 判：`impl-line.diff` 必须退出 2；
- 出边例：`ledger_store#events → ledger_codes#spec`（W-23）是出边，`ledger_codes` 模块可由 T01 认领（T01 本来也持有 `ledger_codes#spec`）。

请把这条写进 `scope_drift` 的判定与测试：**入边不认领、出边才认领**；并加一条回归：`impl-line.diff`（改 `drawing.py` 实现行）在 T01 上必须 2，不能因为 W-18/W-19 变成 0。

## 1. 其余合同不变

完全按 r1 的合同执行：`dispatch/DRW-0001/T05/r1/prompt.md` 的 D-01..D-04、五条规则、十条测试、步骤 C-01..C-05、确定性/禁止。只把规则③按上面的出边口径实现。

补充要求：

- `judge` 解析图纸时，从 `architecture.wiring` 取 `from`/`to`；只对 `authority_of` 里的符号取 `from == 符号` 的边，`to` 的 `模块#符号` 前缀（`entrypoint:` 不算）取模块。
- `authority_of` 里的 `模块#符号` 也能直接给出模块；两者并集。
- `import_only` 的逐行判定优先于规则③：同一文件既在 import_only、又被（错误地）认领，仍按 import_only 判；入边场景不应发生。
- 测试夹具 `impl-line.diff` 必须固定覆盖这个方向；`tests/test_scope_drift.py` 里加一条“W-18/W-19 入边不认领 drawing/milestones”。

## 2. 起点

- 当前没有 T05 代码（r1 只读）；`src/codist/scope_drift.py` 不存在。
- 基线 `python -m unittest discover -s tests -t .` 334 OK；`drawings/DRW-0001.md` rev21 / `drawing_hash 9b893d82…`。
- 不跑 git、不 commit、不改图纸/PRD/账本/其他模块。

## 3. 步骤与收尾

按 r1 的 C-01..C-05 真跑并记录；收尾命令同 r1，额外跑：

- `python -m codist.scope_drift check --diff tests/fixtures/scope-drift/impl-line.diff --drawing drawings/DRW-0001.md --task T01` → 2，首行 `E_SCOPE_DRIFT` + 行号；
- 同一 diff 跑两次，stdout 逐字相同。

回执写到执行器 `-o` 文件，最后一行 `T05 r2 回执结束。`
