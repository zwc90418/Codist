<!-- preflight: task=DRW-0026/T02 drawing=DRW-0026 stage=build write=src/codist/ledger_query.py,src/codist/ledger_view.py,src/codist/ledger.py,tests/test_ledger_query.py,docs/capability-baseline.json -->

# DRW-0026 T02：L4 收口清债台账（`ledger view --tier 4`，仅 `stage=close`）

你是 codist 仓库（`F:\codist`）的施工 worker。**合同在图纸里，不在本文件里**——先把它读出来：

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 dispatch/M9/task_spec.py drawings/DRW-0026.md T02
```

上面会打印 T02 的完整规格（`steps[]` 含每条 `run.id`/`expect_exit`、`deliverables[]`、`expected[]`、`must_not[]`、`traces[]`、`touches[]`）。
**逐条照做**；图纸正文 §3 与 §4 也要读。

## 上下文（T01 已收口，别重做）

- `src/codist/ledger_query.py`（392 行）已建立 L3 过滤与摘要、`ledger.py` 已接入 `query` 与 `view --tier 3`、
  `tests/test_ledger_query.py` 已有 30 条用例全绿；ARCH rev43 已把 `ledger_query` 转 `existing`。
- 你这一轮加的是 **L4**：`view --tier 4`，严格限定 `stage=close`，汇总七类受管债务 + 未恢复 `deferred`。
- `ledger_query.py` 现 392 行（上限 400）：**先腾再增**——把可复用的 L3 辅助抽成内部函数复用，或把 L4 渲染拆到
  `ledger_view`（384 行，也接近上限）。两处都放不下时，在 `report.md` 里写成「需要 ARCH 修订」并**停手**，不要超 400。

## 写集（只许改这些）

`src/codist/ledger_query.py`、`src/codist/ledger_view.py`、`src/codist/ledger.py`、
`tests/test_ledger_query.py`、`docs/capability-baseline.json`、`dispatch/DRW-0026/T02/run/`。
只读复用不许改：`ledger_store.py`（499/499）、`ledger_shapes.py`（439/443）、`review_debt`、`run_debt`、`teaching`。

## 硬规矩

1. **先红后绿**：第 1 步必须让 `tests.test_ledger_query.LedgerQuery.test_close_projection_no_self_waiver` 先失败。
2. **`--tier 4` 只在 `stage=close` 可调**：非 close 阶段必须立即拒绝（`E_FIELD_OUT_OF_RANGE`），且**不读** L4 专属债务表。
3. **M8 派发不注入 L4**：`codist.worker` 的注入面只加 L1/L2；测试要证明派发路径里 L4 从未被求值。
4. **禁自豁免**：只生成清单或记录督导延期建议，**不得**清掉未修复且无 `operator.override` 的 P2 阻塞。
5. **确定性**：七类债务按稳定键排序、时钟可注入；删缓存重算必须逐字节一致。
6. 能力基线：新增的 CLI 开关要**显式逐个 `add_argument`**（D-CH21），并同步 `docs/capability-baseline.json`（`claimed_by: "REQ-169"`）与 `ratchet.total`。

## 验收（你跑，贴真实输出）

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
New-Item -ItemType Directory -Force -Path dispatch/DRW-0026/T02/run | Out-Null
py -X utf8 -m unittest tests.test_ledger_query 2>&1 | Tee-Object -Append dispatch/DRW-0026/T02/run/gates.log
py -X utf8 -m unittest tests.test_ledger_view 2>&1 | Tee-Object -Append dispatch/DRW-0026/T02/run/gates.log
py -X utf8 dispatch/M9/gates.py --milestone M8 --no-suite 2>&1 | Tee-Object -Append dispatch/DRW-0026/T02/run/gates.log
```

判据：两个测试模块全绿；13 门禁全 `exit=0`；四个文件行数（你贴出来）不超过各自上限；
能力库存数与 `ratchet.total` 相等。

## 自评审（必须）

写 `dispatch/DRW-0026/T02/review-task.md`（评审者只读、不跑套件；findings 必须引用图纸 `expect`/`must_not` 或
PRD `AC-195` 的 case，否则只记 advisory），然后：

```powershell
py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0026/T02/review-task.md --out dispatch/DRW-0026/T02/review-r1.md --model gpt-6.2-astra --timeout 1800
```

P0/P1 修完再复审，最多 3 轮；P2 记入报告交给督导记债。

## 交付

`dispatch/DRW-0026/T02/report.md`：首行 `STATUS: done|blocked`，含逐条 `steps[]` 结果、验收证据、行数实测、
`git status --porcelain`、自评审 P0/P1/P2 计数、遗留项。**报告只能在评审落盘后写。**
