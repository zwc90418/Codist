# 评审任务：DRW-0017 / M5B R2 施工轮（第 3 轮，验收第 2 轮修复）

独立评审（codex `gpt-6-astra`, reasoning high）。只读仓库，只写
`reviews/DRW-0017.rev1.review.r3.json` 与 `.md`。不要改代码/测试/图纸/账本/文档。

上一轮：`reviews/DRW-0017.rev1.review.r2.json`（fail，3 p0 / 2 p1 / 2 p2）。
本轮修复指令：`dispatch/M5B/R2/T01/decision3.md`；收据：`dispatch/M5B/R2/T01/receipt.md`。

## 1 逐条验收（给 fixed / not_fixed / partially_fixed + 复现证据）

- **RV-03**：账本不可读（坏 `current.jsonl`）且 ARCH 未注册 → `check_file` 必须 block，
  不得退回“无组件规则”的旧路径；已注册 rev15 仍 0 block。
- **RV-05**：真实 `check_file(stage='full')` 下，green `expect="maybe"`、red 的
  `expect_exit=0`、red 的 `expect` 只在命令注释里提到边 → 都必须 `E_STEP_INTENT`；
  完整 green/red 0 block。直接调 `check_steps` 与真实入口必须同一结论。
- **RV-06**（按督导裁决，不是无条件下放）：
  - created 覆盖一个**尚未存在**的测试文件 → **通过**（REQ-120 最后一句允许）；
  - 文件**已存在**但被引用的方法不存在 → 拒；
  - 既无 created 又无文件 → 拒；
  - `produces kind=test` 的 ref 必须落在“存在的 tests/ 文件”或“created 路径”。
  若实现与这四条一致，判 fixed；若把 created 当成无条件豁免（存在文件也不查方法），判 not_fixed。
- **RV-08**：`{python} -m codist.arch_register`、`--verbose`、`concurrent.futures`、
  `json/pathlib/subprocess/unittest` 必须 0 个 `E_TECH_SUBSET`；未登记的
  `pip install requests` / `import requests` / `-m uvicorn` 仍拒。
- **RV-12**：`tests/test_artifact_review.py` 只允许为 `.review.r<n>.md` 扩正则；
  “首行必须说明这是评审记录”的强度必须恢复（看 diff：不得是前 N 行）；不得删用例/放宽断言。
- **RV-11**：`StepIntent` c4 是否真的用 `drawing.check_file(stage='full')` 跑完整 @7 图并断言
  0 block（warning 可列）；若用 fake_checkers 仍判 not_fixed。其余 c6/c3/c4 是否已加强。
- **RV-13**：`W_ARCH_REQ_UNCOVERED` 是否已进 `DRAWING_CODES`/文档/`terminal_rows()`/
  `enumerate_inventory()` 并逐字一致；能力基线口径（warning 是否入基线）是否有测试固定。

## 2 还要查

- 本轮新改的测试/文档有没有借机放宽（尤其 `test_arch_register`、`test_arch_e2e`、
  `design_chain_support`、`test_capability_*`、`test_declaration_model`）。
- `git status` 是否只含被授权文件；`prd/`、`arch/`、`drawings/`、`ledger/`、`reqdiscuss/` 是否未动。
- `py -m unittest`（声称 2464 OK）、`drawing check --stage full`、`arch check` 是否仍绿。
- 新增的两条 ARCH 码（`E_ARCH_REQ_UNREADABLE`、`E_ARCH_PRD_MISMATCH`）是否已登记并对齐文档/基线。

## 3 输出

`reviews/DRW-0017.rev1.review.r3.json`：形状同 r2（含 `previous` 与 `dispositions`），
`artifact.hash` 仍为 `fb9ca244…`；`conclusion` 只有 p0/p1 存在时为 fail；p2 必须给 owner/到期。
`reviews/DRW-0017.rev1.review.r3.md`：结论先行，未修完的排前面。
