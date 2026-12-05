<!-- preflight: task=DRW-0026/T02-r2 drawing=DRW-0026 stage=build write=src/codist/ledger_close.py,src/codist/ledger_query.py,src/codist/ledger_view.py,src/codist/ledger.py,tests/test_ledger_query.py,docs/capability-baseline.json -->

# DRW-0026 T02 repair：L4 落到新模块 `ledger_close`（ARCH rev44）

你上一轮按合同停手是对的：`ledger_query` 从 392 涨到 542 行、`ledger_view` 只剩 7 行余量、`ledger.py` 是 `cli` 层
不能承接投影计算。督导已按你的 `PROPOSE: repair` 处置：

- **ARCH rev44**（`arch.registered seq=454`）新增 `ledger_close`（`component=ledger`、`layer=service`、`status=planned`）；
- `drawings` 侧的 rev2 草稿已按新边界改好：**`dispatch/M9/DRAW-M9B/DRW-0026.draft.md`（revision 2）**，
  它把 T02 的 L4 交付改到 `src/codist/ledger_close.py`（T02 的 `steps[]` 命令一字未改）。
- 注意：rev2 的**注册**会等本轮的 c2 测试方法落盘后再做（门禁 `E_CREATED_COVERAGE` 要求被引用的测试方法已存在）。
  所以这一轮按 **rev2 草稿** 施工，判定标准仍是 `drawings/DRW-0026.md`（rev1）里 T02 的那三条命令——它们与 rev2 逐字相同。

先把 T02 的规格读出来（以 rev2 草稿为准）：

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 dispatch/M9/task_spec.py dispatch/M9/DRAW-M9B/DRW-0026.draft.md T02
```

## 写集（只许改这些）

| 文件 | 动作 |
|---|---|
| `src/codist/ledger_close.py` | **新建**（service 层，ARCH rev44 `planned`，≤400 行；实测你的原型 L4 约 228 行，余量充足） |
| `src/codist/ledger_query.py` | 只减不增：把 L4 相关代码全部移出，回到 L3（≤400 行，当前 392） |
| `src/codist/ledger_view.py` | 只加 `--tier 4` 的转发入口（≤400 行，当前 384）；L4 的聚合与渲染在 `ledger_close`，不在这一层 |
| `src/codist/ledger.py` | `view --tier 4` 的 CLI 路由（≤400 行，当前 140）；显式 `add_argument` |
| `tests/test_ledger_query.py` | 追加/调整 T02 与 T03 的用例（c2 与越界负例） |
| `docs/capability-baseline.json` | 登记新开关（`claimed_by: "REQ-169"`）并同步 `ratchet.total` |
| `dispatch/DRW-0026/T02/run/` | 证据（工具追加） |

## 硬规矩（同上一轮，另外加两条）

1. `ledger_close.py` **只做 L4**：`stage=close` 推导、七类受管债务 + 未恢复 `deferred` 聚合、确定性渲染。
   **不许**加载或整扫归档正文；**不许**写第二套状态；**不许**反向依赖 `cli` 层。
2. `ledger_query.py` 必须真的回到 L3 语义（移出，不是留在里面加个 if）。
3. 其余不变：先红后绿、`--tier 4` 只在 close 可调、M8 派发不注入 L4、禁自豁免 P2、确定性排序与可注入时钟、
   `add_argument` 逐个显式（D-CH21）、不改既有断言语义。

## 验收

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m unittest tests.test_ledger_query 2>&1 | Tee-Object -Append dispatch/DRW-0026/T02/run/gates.log
py -X utf8 -m unittest tests.test_ledger_view 2>&1 | Tee-Object -Append dispatch/DRW-0026/T02/run/gates.log
py -X utf8 dispatch/M9/gates.py --milestone M8 --no-suite 2>&1 | Tee-Object -Append dispatch/DRW-0026/T02/run/gates.log
```

判据：两个测试模块全绿；13 门禁全 `exit=0`；`ledger_close.py`/`ledger_query.py`/`ledger_view.py`/`ledger.py`
四个文件行数都 ≤400（贴实测）；能力库存 = `ratchet.total`。

## 自评审

写 `dispatch/DRW-0026/T02/review-task-r2.md`（findings 必须引用图纸 `expect`/`must_not` 或 PRD `AC-195` 的 case），然后：

```powershell
py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0026/T02/review-task-r2.md --out dispatch/DRW-0026/T02/review-r2.md --model gpt-6.2-astra --timeout 1800
```

P0/P1 修完再复审，最多 3 轮。

## 交付

`dispatch/DRW-0026/T02/report-r2.md`：首行 `STATUS: done|blocked`，含逐条 `steps[]` 结果、四个文件行数实测、
门禁结果、`git status --porcelain`、自评审计数、遗留项。
