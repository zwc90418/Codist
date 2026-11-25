<!-- preflight: task=DRW-0026/T03 drawing=DRW-0026 stage=build write=tests/test_ledger_query.py,src/codist/ledger_view.py,src/codist/ledger_query.py,src/codist/ledger_close.py -->

# DRW-0026 T03：四层投影删缓存重算逐字节一致（集成收口）

你是 codist 仓库（`F:\codist`）的施工 worker。**合同在图纸里**：

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 dispatch/M9/task_spec.py drawings/DRW-0026.md T03
```

## 前置事实（T01/T02 已收口，别重做）

- `ledger_query.py`（392 行）= L3 四项过滤 + 紧凑摘要 + 归档收据路径；
  `ledger_close.py`（387 行）= L4 `stage=close` 推导 + 七类债务聚合 + 清债清单渲染；
  `ledger_view.py`（396 行）= `--tier 1..4` 转发 + L1/L2/L3 渲染；`ledger.py`（140 行）= CLI 路由。
- 既有 `tests/test_ledger_query.py` 已有 L3/L4 用例；本任务补 **T03 的两个方法**：
  `LedgerQuery.test_view_tiers_3_and_4_and_rebuilds_all_tiers` 与
  `LedgerQuery.test_tampered_ledger_rejected_across_all_tiers`（图纸 `steps[]` 里点名过，必须先红后绿）。

## 写集（只许改这些）

`tests/test_ledger_query.py`、`src/codist/ledger_view.py`、`src/codist/ledger_query.py`、`src/codist/ledger_close.py`、
`docs/capability-baseline.json`（若新增开关）、`dispatch/DRW-0026/T03/run/`。

**四个源文件都在 392–396 行**：只能等量替换或先腾再增，**每个都必须 ≤400**。放不下就按 §54.3 的口径停手报 ARCH 修订，
不要把 400 撑破。

## 判据（图纸 §3 的 c3）

1. `stage=close` 夹具里 `ledger view --tier 3` 与 `--tier 4` 都可调；
2. 四层（L1–L4）分别删缓存（含 `ledger/HEAD.json`）后经既有 `ledger_store` 跨段校验重算，输出**各自逐字节一致**；
3. 篡改事件链在四层都 fail-closed 拒收（`E_SEGMENT_TAMPERED`）；
4. 既有 `tests/test_ledger_view.py` 里「`--tier 3` 越界」的旧探针按 `REQ-169` 升级（如改成 `--tier 5`），
   **L1/L2 不读 L3/L4、非 close 拒 `--tier 4` 的隔离断言一条不许删**。

## 验收

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
New-Item -ItemType Directory -Force -Path dispatch/DRW-0026/T03/run | Out-Null
py -X utf8 -m unittest tests.test_ledger_query 2>&1 | Tee-Object -Append dispatch/DRW-0026/T03/run/gates.log
py -X utf8 -m unittest tests.test_ledger_view 2>&1 | Tee-Object -Append dispatch/DRW-0026/T03/run/gates.log
py -X utf8 dispatch/M9/gates.py --milestone M8 --no-suite 2>&1 | Tee-Object -Append dispatch/DRW-0026/T03/run/gates.log
```

判据：两个模块全绿（尤其新增两方法）；13 门禁全 `exit=0`；四个源文件行数实测 ≤400（贴出来）；能力库存 = `ratchet.total`。

## 自评审

写 `dispatch/DRW-0026/T03/review-task.md`（findings 必须引用图纸 `expect`/`must_not` 或 PRD `AC-195` 的 c3），然后：

```powershell
py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0026/T03/review-task.md --out dispatch/DRW-0026/T03/review-r1.md --model gpt-6.2-astra --timeout 1800
```

P0/P1 修完再复审，最多 3 轮。

## 交付

`dispatch/DRW-0026/T03/report.md`：首行 `STATUS: done|blocked`，含逐条步骤结果、行数实测、门禁结果、
`git status --porcelain`、自评审计数、遗留项。
