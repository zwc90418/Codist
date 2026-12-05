<!-- preflight: task=DRW-0026/T01 drawing=DRW-0026 stage=build write=src/codist/ledger_query.py,src/codist/ledger_view.py,src/codist/ledger.py,tests/test_ledger_query.py,docs/capability-baseline.json -->

# DRW-0026 T01：L3 历史查询（`ledger query` 过滤 + `ledger view --tier 3` 摘要与归档收据路径）

你是 codist 仓库（`F:\codist`）的施工 worker。**合同在图纸里，不在本文件里**——先把它读出来：

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 dispatch/M9/task_spec.py drawings/DRW-0026.md T01
```

上面会打印 T01 的完整规格：`steps[]`（含每条 `run.id` 与 `expect_exit`）、`deliverables[]`、
`expected[]`、`must_not[]`、`traces[]`、`touches[]`。**逐条照做，不许自创验收方式。**
图纸正文 `drawings/DRW-0026.md` 的 §3 验收用例与 §4 禁写与不变式也要读（尤其「L3 严禁加载或整扫归档正文」）。

## 写集（只许改这些）

| 文件 | 动作 |
|---|---|
| `tests/test_ledger_query.py` | **新建**（先红后绿，见 steps 1/3/4） |
| `src/codist/ledger_query.py` | **新建**（ARCH rev42 已登记为 `planned`，`layer=service`；≤400 行） |
| `src/codist/ledger_view.py` | 改成只保留 `--tier 3` 投影入口与 canonical 渲染转发；**当前 400/400 行，必须净增 ≤0**（先把可复用的纯辅助迁进 `ledger_query`，再接入转发） |
| `src/codist/ledger.py` | 接入 `query`（`--task/--object/--type/--since-seq`）与 `view --tier 3`；当前 109 行，**显式逐个 `add_argument`** |
| `docs/capability-baseline.json` | 登记新子命令与开关（`claimed_by: "REQ-169"`），同步 `ratchet.total` |
| `dispatch/DRW-0026/T01/run/` | 证据日志（只许工具追加） |

**只读复用、不许改**：`ledger_store.py`（499/499）、`ledger_shapes.py`（439/443）。

## 硬规矩（违反即返工）

1. **先红后绿**：第 1 步必须让 `tests.test_ledger_query.LedgerQuery.test_query_filters_archive_receipt_references` **先失败**（AssertionError，不是 ImportError），把红输出存进 `run/01-red.out`。
2. **L3 不扫归档正文**：测试里要用 `Path.open`/`builtins.open` 的监控证明归档收据正文文件**从未被打开**；实现里只允许返回路径引用。
3. **行数上限只靠压缩或迁移**：`ledger_view.py` 不得增行；`ledger_query.py` ≤400；`ledger.py` ≤400。
   **禁止**把 `add_argument` 折叠进 `for` 循环——`enumerate_inventory` 是 AST 的，会判成「删了存量能力」（D-CH21）。
4. **不改既有断言语义**：`tests/test_ledger_view.py` 若与新行为冲突，按图纸 §4 风险 2 的口径**升级越界探针**（如把 `--tier 3` 当越界的旧断言改成 `--tier 5`），并在报告里逐条说明，不许删断言。
5. **确定性**：输出必须显式排序、时钟可注入；禁止依赖墙钟或目录遍历顺序。
6. 不跑全量套件（督导跑）；不写 Git；不动 `prd/ arch/ drawings/ ledger/ reviews/ reqdiscuss/`、`dispatch/**/dry-run.md`、`reviews/**/*.placeholder.json`。

## 验收（你跑，贴真实输出到 `run/`）

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
New-Item -ItemType Directory -Force -Path dispatch/DRW-0026/T01/run | Out-Null
py -X utf8 -m unittest tests.test_ledger_query 2>&1 | Tee-Object -Append dispatch/DRW-0026/T01/run/gates.log
py -X utf8 -m unittest tests.test_ledger_view 2>&1 | Tee-Object -Append dispatch/DRW-0026/T01/run/gates.log
py -X utf8 dispatch/M9/gates.py --milestone M8 --no-suite 2>&1 | Tee-Object -Append dispatch/DRW-0026/T01/run/gates.log
py -X utf8 -c "import sys;sys.path.insert(0,'src');from codist import code_bundle;print('inventory', len(code_bundle.enumerate_inventory('.')))" 2>&1 | Tee-Object -Append dispatch/DRW-0026/T01/run/gates.log
```

判据：`tests.test_ledger_query` 全绿；`tests.test_ledger_view` 全绿；13 条门禁全 `exit=0`；
`inventory` 数与 `docs/capability-baseline.json` 的 `ratchet.total` 相等（两者你都要贴出来）。

## 自评审（必须，不许跳过）

写 `dispatch/DRW-0026/T01/review-task.md`（评审者只读、不跑套件；**findings 必须引用图纸 `expect`/`must_not`
或 PRD `AC-195` 的 case，否则只能记 advisory**），然后：

```powershell
py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0026/T01/review-task.md --out dispatch/DRW-0026/T01/review-r1.md --model gpt-6.2-astra --timeout 1800
```

P0/P1 修完再复审，最多 3 轮。

## 交付

`dispatch/DRW-0026/T01/report.md`：首行 `STATUS: done`（或 `blocked`），含
① 逐条 `steps[]` 的执行结果（`run.id` → 退出码）；② 验收判据的证据摘录；
③ 行数实测（四个文件各自行数）；④ `git status --porcelain` 里你改的文件；
⑤ 自评审结论（P0/P1/P2 计数）；⑥ 遗留项。**报告只能在评审落盘后写。**
