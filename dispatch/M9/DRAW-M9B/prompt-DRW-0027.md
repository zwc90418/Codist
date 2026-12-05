# DRW-0027 草稿：agy 通道极性隔离 + 注册干跑隔离（REQ-170 / REQ-171，AC-196 / AC-197）

> 共用规则见 `dispatch/M9/DRAW-M9B/README.md`，**先读它**。本文件只给这张图的专属范围。

## 这张图的特殊形态：很可能是 `align` 图，不是 `build` 图

我先把 8 条 AC 命令全跑了一遍，**全部存在且已绿**（`Ran 8 tests OK`）：

```
tests/test_channel_adapter.py:267  test_recorded_native_channel_argv_workspace_root_and_terminal_state
tests/test_channel_adapter.py:450  test_agy_false_green_denial_stream_json_and_prompt_guard
tests/test_channel_adapter.py:227  test_unsafe_placeholder_and_budget_free_backoff
tests/test_worker_entry.py:291     test_denylist_blocks_placeholder_and_dry_run_but_allows_review_report
tests/test_drawing_relations.py:370 test_dry_run_header_requires_full_hash_and_tz_at
tests/test_adr_id_format.py:48     test_same_rev_arch_with_two_digit_adr_and_three_digit_pin_no_stale
tests/test_impact_cone.py:1404     test_r05c_amend_repair_with_json_only_and_impact_v2_e2e
tests/test_drawing_archive.py:109  test_full_check_and_amend_archive_exact_source_bytes_without_overwrite
```

原因是这两条需求在 **M8C（ARCH rev32 / PRD rev38）就已经落地**，只是 `docs/plan.milestones.json` 把归属记成 M9，
于是 `closure check --milestone M9` 把它们算成「没有图纸覆盖」。

**所以你的活是「对齐 + 补齐残余缺口」，不是重写。** 具体分三步：

1. **逐条核对代码与 REQ 原文**（这是本图最值钱的部分）：读 `src/codist/channel_adapter.py`、`dry_run.py`、
   `worker_entry.py`（禁写集）、`drawing_archive.py`、`review_placeholder.py`，把 REQ-170 / REQ-171 的每一条
   子句对照实现，列成「已满足 / 有偏差 / 缺失」三栏写进 `report.md`。**已知需要重点看的两处**：
   - REQ-170 的「提示词经**单个** `--print=<prompt>` 传入且不超 30000 字符」「命令行超 65534 字节启动前拒绝」
     ——现在是否真按字节数判、是否真的没走 stdin/多参数；
   - REQ-171 的「ADR 两位三位等价」与「`impact@2` 回退 `.revN.json` 从 traces 恢复 refs 并集且异常或空集 fail-closed」。
2. **只有发现偏差才画 build 任务**：每个偏差一条任务，第 1 步是可执行的红探针（能证明当前是错的）。
   没有偏差的条目，写成 `kind: "align"` 任务，`steps` 里只放证据命令（复用上面 8 条 AC 命令，逐字不改）。
3. **不许为了"看起来有活"而重排既有实现**。这张图的正确产出可能是 2–3 个 `align` 任务 + 0–1 个 `build` 任务。

## 范围

- 需求：`REQ-170`、`REQ-171`（逐字读 PRD 机器块）
- 验收：`AC-196`（c1–c3）、`AC-197`（c1–c5）
- 模块：`channel_adapter`、`dry_run`、`worker_entry`（若不存在则用 `dispatch`/`worker` 里的对应既有模块）、
  `drawing_archive`、`review_placeholder`、`adr`/`arch` 相关既有模块。**不得新造模块 id**。

## `must_not` 必须包含

1. 只读极性的 argv 里不得出现 `accept-edits` / `dangerously-skip-permissions`；`--sandbox` 只许在只读侧。
2. 托管 worker 的写集不得覆盖 `dispatch/**/dry-run.md` 与 `reviews/**/*.placeholder.json`，但 `codist.review run` 写**报告**必须仍被允许。
3. 不得用「放宽既有断言」的方式让 AC 变绿；既有测试的语义一字不改。
4. 不得把「已落地」的实现重写一遍来凑任务数。

## 产物

`drawings/DRW-0027.md` + `dispatch/M9/DRAW-M9B/report-DRW-0027.md`。
`report.md` 里必须有那张「已满足 / 有偏差 / 缺失」三栏表——督导按它决定这张图要不要真的开工。
