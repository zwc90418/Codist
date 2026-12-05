drawing_hash: 954297193e1285e21221b72c57a37d12a164694dd1dea3ff2f552f6a43446ac1
at: 2026-11-28T23:29:13+08:00
# 干跑记录：DRW-0043 rev1（两个 fix-only 任务，4 个实现文件 + 11 条回归/新增测试文件）

## 为什么出这张图

M9 收口还剩 22 条 P2（28 条里 6 条已随 `DRW-0042` 核销）。本图装其中 11 条：
`D-24d8b225` F-05/F-06、`D-ceeceaf8` F-32-01/02/03、`D-c8f3d106` F-01、`D-5c37a92c` F-01/F-02
（评审/债务/透镜侧，T01），`D-71858d1e` F-01/F-02、`D-7cd482aa` F-01（预览/非常规派工侧，T02）。

## 干跑发现与处置

| # | 干跑问题 | 处置 |
|---|---|---|
| 1 | `E_MODULE_UNREACHABLE`：`review` 模块没有任何 wiring 端点 | 补 `W-04`（EP-01 → `review#CommandArgue`），负例写明与 `W-01` 共用同一条命令的理由 |
| 2 | `E_ORPHAN_AUTHORITY`：`review_debt#add_rows` 没有任何 wiring 的 `to` 引用 | 从 `authority_of` 摘掉 `add_rows`（它只被 `argue`/核销内部调用），保留 `review_debt#argue` 与 `review_lenses#ReviewLenses` |
| 3 | `E_AC_NOT_EXECUTED`：认领 AC-200 后，它的 c1–c4 各有一条固定验收命令 | 新增 `C-04` 步骤原样跑 `tests.test_supervisor_wake`（模块目标包含四条子用例），并把该文件登记为只读回归跑道 `D-11` |
| 4 | `E_AC_CASE_UNPROVEN`（预判）：AC-195/c1–c3 与 AC-200/c1–c4 必须在 expect 里点名 | `C-04` 的 expect 点名 AC-200/c1–c4，`C-05` 的 expect 点名 AC-195/c1–c3；T02 的 `C-08`/`C-09` 点名 AC-201/c1–c5 |
| 5 | 行数：`review.py` 1991 行、`review_debt.py` 1875 行是既有规模；`review_lenses.py` 398、`supervisor_preview.py` 392 贴近 400 | `ceilings.file_lines` 取既有规模 2200；两个贴近 400 的模块写进缺口清单与 `must_not`：先腾再增 |
| 6 | `E_PLACEHOLDER_MISSING`：rev1 缺占位 | 由注册脚本落 `reviews/DRW-0043.rev1.placeholder.json` |
| 7 | 两个任务的写集不相交但共用 preview 回归跑道 | T02 `depends_on: [T01]`，顺序派工，避免同轮改两处 |

## 我确认没问题的点

- 两个 `fix-only` 任务；没有新增 build 任务，没有改 scope 或 milestone，没有动 ADR/层/边/technology。
- `supervisor_wake.py`（保护路径）与 `ledger_store.py` 在禁改清单里；回归跑道文件一行不改。
- 判据只收紧：同 ID 终态取高只影响合并顺序，错误码传播只是把原始码透出，P0/P1 门禁、禁写集与三轴校验一条不放宽。
- 六个原始发现的文本在 `reviews/D-24d8b225…-r2.json`、`D-ceeceaf8….json`、`D-c8f3d106….json`、`D-5c37a92c….json`、`D-71858d1e….json`、`D-7cd482aa….json`，写进 guidance 的只读引用。
