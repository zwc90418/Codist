已完成 `DRW-0027` 草稿与逐条源码核对报告，结论如下：

### 核心结论

- **图纸形态**：**2 个 `align` 任务 + 1 个 `build` 任务**（`T01` → `T02` → `T03`，`entry: T01`），绝不重写已落地实现。
- **1 处真实代码缺口（→ `T03 build`）**：`REQ-171` / `AC-197/c2` 要求首次注册干跑的带时区 `at:` **不晚于注册时刻（晚于即 block）**，但 [drawing_relations.py](file:///F:/codist/src/codist/drawing_relations.py#L305-L320) 的 `_check_dry_run` 目前只校验了 64 位 `drawing_hash:` 与带时区格式，完全未比较 `at:` 与注册时刻（`confirmation.at` / `now`）；[dry_run.py](file:///F:/codist/src/codist/dry_run.py#L153-L159) 的 `E_DRY_RUN_LATE` 仅拦截落账后再调 `dry_run.run()`。同时定位到夹具 [change_support.py](file:///F:/codist/tests/change_support.py#L118-L135) 的 `write_dry_run` 硬写 `2026-11-24` 晚于 `base_block` 的 `2026-11-05`，已在 `T03` 注明同步对齐（不改任何既有断言）。
- **1 处轻度口径偏差（不建 build、不改 PRD/既有测试）**：`REQ-170` 的 30000 字符与 Win32 65534 字节守卫已在 [channel_adapter.py](file:///F:/codist/src/codist/channel_adapter.py#L218-L224) 落地（POSIX 按既有测试锁定放行），但 PRD `AC-196/c3` 命令绑到 `test_unsafe_placeholder_and_budget_free_backoff`（实际 65534 字节断言在 `c2` 用例内），且 `ExecResult.error` 仅返 `"E_FIELD_OUT_OF_RANGE"`。完整「已满足 / 有偏差 / 缺失」三栏表已写入报告。

### 产物与验收

- 图纸草稿：[DRW-0027.draft.md](file:///F:/codist/dispatch/M9/DRAW-M9B/DRW-0027.draft.md)（遵循 [README.md](file:///F:/codist/dispatch/M9/DRAW-M9B/README.md#L80-L87) §7 不写进 `drawings/`；纯 LF、无 BOM、`PRD-0001` rev40、`ARCH-0001` rev42）
- 交付报告：[report-DRW-0027.md](file:///F:/codist/dispatch/M9/DRAW-M9B/report-DRW-0027.md)（含逐条三栏核对表、`--stage list` 原始 JSON、待 ARCH 裁定=`none`）
- `--stage list` 结果：退出码 `2`，图纸自身错误 **0 条**，仅剩 1 条督导侧 `E_PLACEHOLDER_MISSING`（`block`）与 1 条 `W_ARTIFACT_UNUSED_EXEMPT`（`warn`，移入 `drawings/` 后按预期会再出现督导侧 `E_DRY_RUN_MISSING`）。

| 任务 | kind | REQ / AC | 职责 |
|---|---|---|---|
| T01 | `align` | `REQ-170` / `AC-196`（`c1`–`c3`） | 零改码对齐 `channel_adapter`，逐字复跑 3 条既有 AC 命令 |
| T02 | `align` | `REQ-171` / `AC-197`（`c1`/`c3`/`c4`/`c5`） | 零改码对齐 `worker`/`review_placeholder`/`slice_digest`/`impact_cone_inputs`/`drawing_archive`，逐字复跑 4 条既有 AC 命令 |
| T03 | `build` | `REQ-171` / `AC-197`（`c2` 缺口补齐） | 新建 `tests/test_dry_run_timestamp_gate.py` 先红后绿，补齐 `drawing_relations._check_dry_run` 的 `at ≤ 注册时刻` 阻断并复跑原 `AC-197/c2` 命令 |
