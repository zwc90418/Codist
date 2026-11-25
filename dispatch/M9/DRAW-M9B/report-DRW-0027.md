STATUS: done

# DRW-0027 草稿交付报告（M9b-2：agy 通道极性隔离 + 注册干跑隔离）

## 1. 结论先行（供督导决策）

- **形态判定**：**2 个 `align` 任务 + 1 个 `build` 任务（共 3 任务）**。
- **核心发现**：`REQ-170`（`AC-196` c1–c3）与 `REQ-171`（`AC-197` c1/c3/c4/c5）的主体实现确实已在 M8C 落地且 8 条既有 AC 命令全绿，**但逐条核对源码后发现 1 处真实代码缺口 + 1 处 PRD/测试绑定轻度偏差**：
  1. **真实代码缺口（建议开工执行 T03）**：`REQ-171` / `AC-197 c2` 明确要求「首次注册干跑须带完整 64 位 `drawing_hash` 与带时区 `at` **且不晚于注册时刻**（`at` 晚于注册时刻即 block）」。但 `src/codist/drawing_relations.py:305-320` 的 `_check_dry_run` 只校验了 `drawing_hash:` 完整 64 位与 `at:` 带时区格式，**完全没有比较干跑 `at` 与注册时刻**（`confirmation.at` / `now`）；写一个未来时间（如 `2099-01-01T00:00:00+08:00`）也能 0 finding 过门。`src/codist/dry_run.py:153-159` 的 `E_DRY_RUN_LATE` 只防「账本落账后再调 `dry_run.run()`」，防不住注册前写入晚于注册时刻的 `at:`。
  2. **轻度口径偏差（不建 build 任务、不改 PRD/既有测试，供督导知悉）**：`PRD AC-196/c3` 绑定的命令为 `test_unsafe_placeholder_and_budget_free_backoff`（实际测的是 `custom-cli` 占位符与零预算退避），真正的 30000 字符与 Win32 65534 字节守卫断言落在 `AC-196/c2` 用例内；且 65534 字节守卫按既有测试锁定为仅 Win32（`_AGY_WIN32`）触发（POSIX 放行 17000 个 4 字节 emoji），拒绝时返回 `E_FIELD_OUT_OF_RANGE`（通用修复提示在 `codes.py`，`ExecResult` 未携带 agy 长度专项文案）。
- **产物落点说明**：按 `dispatch/M9/DRAW-M9B/README.md` §7 硬规矩，草稿落于 `dispatch/M9/DRAW-M9B/DRW-0027.draft.md`（未写进 `drawings/DRW-0027.md`，避免未注册图触发 `09-closure` 与 `12-review-debt` 误红）；待督导确认并补齐干跑与占位后移入 `drawings/`。

## 2. 逐条代码核对表（已满足 / 有偏差 / 缺失）

### 2.1 `REQ-170` & `AC-196`（`src/codist/channel_adapter.py`，283/400 行）

| 需求子句（摘自 `PRD-0001` rev40） | 已满足 | 有偏差 | 缺失 |
|---|---|---|---|
| 1. 提示词经**单个** `--print=<prompt>` 传入（不裸写 `--print`、不拆多参数） | **已满足**：`channel_adapter.py:78-79` 以单一参数 `f"--print={text}"` 传给 `agy`，无裸 `--print`；`test_channel_adapter.py:310-314, 332-335` 双向锁死（注：`execute` L235 仍将 `text` 落盘到临时 `prompt.txt` 作为统一 `runner` 参数供 `codex`/`dsh` 及回放测试读取 `request_hash`，`agy` 命令行严格走单 `--print=`） | 无 | 无 |
| 2. 提示词不超 30000 字符 | **已满足**：`channel_adapter.py:22, 220` 以 `_AGY_MAX_PROMPT = 30000` 在启动前校验 `len(request.prompt) > 30000`，超限返回 `ExecResult(False, "rejected", "E_FIELD_OUT_OF_RANGE")`；`test_channel_adapter.py:540-543` 锁定 30000 通过、30001 拒（注：按既有测试口径量度的是追加 ~122 字符收据后缀前的 `request.prompt`） | 无 | 无 |
| 3. 只读用 `--mode plan --sandbox`，写用 `--mode accept-edits --dangerously-skip-permissions --add-dir <root>`，`--sandbox` 只许在只读侧 | **已满足**：`channel_adapter.py:75-76` 精确按 `request.read_only` 二分支构造，只读无 `accept-edits`/`--dangerously-skip-permissions`/`--add-dir`，写无 `--sandbox`；`test_channel_adapter.py:315-319, 327-331` 全锁 | 无 | 无 |
| 4. 退出 0 但工具权限被自动拒绝（`auto-denied` / `required the "command" permission`）判通道失败 | **已满足**：`channel_adapter.py:23, 115-139` 扫描 `stderr`（64B 重叠块）与 `stdout` 非 JSON 原始行，命中返回 `("failed", "")` → `ExecResult(False, "failed", "session_failed", exit_code=0, session_terminal="failed")`；`test_channel_adapter.py:466-515` 覆盖正反配对（JSON 工具输出引用常量不误杀） | 无 | 无 |
| 5. 终态两种 `result` 形状都认，`is_error`/`denied_actions`/`status` 异常判失败 | **已满足**：`channel_adapter.py:134-151` 同时识别 `{"type":"result",...}` 与 `{"event":"result","result":{...}}`，对 `is_error is True` / `denied_actions` 非空 / `error` 非空 / `status != "SUCCESS"` 判失败，对重复 result、缺/错 `request_hash` 或截断/超限记录判 `terminal_state_unverifiable`；`test_channel_adapter.py:284-285, 336-337, 480-537` 全覆盖 | 无 | 无 |
| 6. 命令行超 65534 字节启动前拒绝（`AC-196 c3`：并给修复提示，不截断提示词硬跑） | Windows 侧按字节数拦截已落地：`channel_adapter.py:22, 220-224` 在 `_AGY_WIN32` 下按 `subprocess.list2cmdline((_direct_executable("agy", root) or "agy", *agy_argv[1:])).encode("utf-16-le")` 字节数 `>= 65534` 启动前拒绝（不截断、不建 spool、不调 runner） | **有偏差（两处轻度口径偏差，不建 build）**：① 仅 `_AGY_WIN32` 检查 65534 字节，POSIX 放行（已被 `test_channel_adapter.py:555-557` 锁定，按 `must_not` #3 不可改既有测试）；② `PRD AC-196/c3` 命令绑到 `test_unsafe_placeholder_and_budget_free_backoff`（非 65534 字节用例，真守卫在 `c2` 用例内），且 `ExecResult.error` 仅返 `"E_FIELD_OUT_OF_RANGE"`（靠 `codes.py` 通用 fix 提示，无 agy 长度专项提示） | 无 |

### 2.2 `REQ-171` & `AC-197`（`worker` / `review_placeholder` / `drawing_relations` / `dry_run` / `slice_digest` / `drawing_schema` / `drawing_arch_pin` / `impact_cone_inputs` / `drawing_archive` / `drawing`）

| 需求子句（摘自 `PRD-0001` rev40） | 已满足 | 有偏差 | 缺失 |
|---|---|---|---|
| 1. 托管 worker 禁止写集覆盖 `dispatch/**/dry-run.md` 与 `reviews/**/*.placeholder.json`（命中即 `BLOCK_WORKER_DENYLIST`），且仍允许 `codist.review run` 写报告 | **已满足**：`src/codist/worker.py:42-62, 125-148, 328-332`（399/400 行，对应既有模块 `worker`，仓内无 `worker_entry.py`）递归覆盖两类路径并封堵保护目录内符号链接/junction，同时允许 `reviews/*.report.md` / `.review.json` 落盘；`test_worker_entry.py:291-338` 全覆盖 | 无 | 无 |
| 2. 首次注册干跑须带完整 64 位 `drawing_hash` 与带时区 `at` | **已满足**：`src/codist/drawing_relations.py:36-45, 305-320` 对未注册版本要求完整 64 位 `drawing_hash:` 与带时区 `at:`，缺失或截断报 `E_DRY_RUN_OPEN`；`test_drawing_relations.py:370-396` 已覆盖 | 无 | 无 |
| 3. **首次注册干跑 `at` 不晚于注册时刻（`AC-197 c2`：`at` 晚于注册时刻即 block）** | `src/codist/dry_run.py:153-159`（400/400 行）仅在账本已有 `drawing.validated` 后阻止事后调用 `dry_run.run()`（报 `E_DRY_RUN_LATE`） | **有偏差（测试夹具隐患）**：`tests/change_support.py:125`（`write_dry_run`）硬写 `at: 2026-11-24T20:00:00+08:00`，晚于同文件 L220/230 `base_block` / `_resign` 的 `confirmation.at: 2026-11-05T00:00:00.000Z` | **缺失（→ `T03 build`）**：`src/codist/drawing_relations.py:305-320` 的 `_check_dry_run` **完全未比较 `dry-run.md` 的 `at:` 与注册时刻（`confirmation.at` / `now`）**；未来时间戳 `at: 2099-01-01T00:00:00+08:00` 在首次注册门内直接放行（0 finding），且 `test_drawing_relations.py:370-396` 未覆盖时序倒置负例 |
| 4. `ADR` 两位三位等价、同版不报 `E_ARCH_STALE`，一至四位非法编号被 schema 拒 | **已满足**：`drawing_schema.py:76`（`ADR_ID_PATTERN = r"ADR-[0-9]{2,3}"`）拒 1/4 位及全角；`slice_digest.py:234-244, 251`（`_norm_adr`/`_resolve_adrs`）实现两位三位等价与歧义 fail-closed；`drawing_arch_pin.py:396-401` + `drawing_codes.py:73-76` 同版不误报且 `fix` 分列两因；`test_adr_id_format.py:32-86` 全覆盖 | 无 | 无 |
| 5. `impact@2` 回退 `.revN.json` 从 `traces` 恢复 `refs` 并集且异常或空集 fail-closed | **已满足**：`impact_cone_inputs.py:33-47, 69-77`（`_scope_from_traces` + `_load_one`）校验 `drawing_hash` 与 `json_hash`，从 `tasks[].traces.{req_refs,ac_refs}` 恢复排序并集，任何结构/类型异常、空白项或任一并集为空返回 `None`（fail-closed）；`test_impact_cone.py:1354-1505` 全覆盖 | 无 | 无 |
| 6. 首注册与 `amend` 逐字节归档且已存在不重写，`--stage list` 不产生归档文件 | **已满足**：`drawing_archive.py:12-57`（同目录临时文件 + `fsync` + `os.replace`，`os.path.lexists` 已存在返 `None`）与 `drawing.py:329-353, 408-410, 844-845`（`list` 提前返回，`full`/`amend` 仅真实落账后归档）；`test_drawing_archive.py:30-150` 全覆盖 | 无 | 无 |

## 3. 产物清单与任务绑定

- 图纸草稿：`dispatch/M9/DRAW-M9B/DRW-0027.draft.md`（纯 LF，无 BOM，58548 字节，`schema: codist/drawing@7`，未写 `confirmation`，未注册）
- 交付报告：`dispatch/M9/DRAW-M9B/report-DRW-0027.md`
- 钉值：
  - `prd`: `PRD-0001` rev40（`54fae0aff72f32e36cdd1bfa88491ec106980b3c5c6408368ec4cfddf70284cd`）
  - `architecture.arch`: `ARCH-0001` rev42（`5c93037d26c2614a4ec73a629a104c32bc14f8a2f1159209b9937cea7d16dbf6`，取自 `arch/REGISTRY.json` 最新条目）
- 任务总数：**3**（`T01` → `T02` → `T03`，`entry: T01`；2 个 `align` + 1 个 `build`）

| 任务 | kind | 模块（层） | REQ / AC 绑定 | 精确验收命令（8 条 PRD AC 命令逐字复用） |
|---|---|---|---|---|
| T01 | `align` | `channel_adapter`（`io`） | `REQ-170` / `AC-196`（`c1`/`c2`/`c3`） | `c1`: `{python} -m unittest tests.test_channel_adapter.ChannelAdapter.test_recorded_native_channel_argv_workspace_root_and_terminal_state`<br>`c2`: `{python} -m unittest tests.test_channel_adapter.ChannelAdapter.test_agy_false_green_denial_stream_json_and_prompt_guard`<br>`c3`: `{python} -m unittest tests.test_channel_adapter.ChannelAdapter.test_unsafe_placeholder_and_budget_free_backoff` |
| T02 | `align` | `worker`（`cli`）、`review_placeholder`（`service`）、`slice_digest`（`domain`）、`impact_cone_inputs`（`io`）、`drawing_archive`（`io`） | `REQ-171` / `AC-197`（`c1`/`c3`/`c4`/`c5`） | `c1`: `{python} -m unittest tests.test_worker_entry.WorkerEntry.test_denylist_blocks_placeholder_and_dry_run_but_allows_review_report`<br>`c3`: `{python} -m unittest tests.test_adr_id_format.AdrIdFormatTest.test_same_rev_arch_with_two_digit_adr_and_three_digit_pin_no_stale`<br>`c4`: `{python} -m unittest tests.test_impact_cone.ImpactCone.test_r05c_amend_repair_with_json_only_and_impact_v2_e2e`<br>`c5`: `{python} -m unittest tests.test_drawing_archive.DrawingArchiveRegistrationTest.test_full_check_and_amend_archive_exact_source_bytes_without_overwrite` |
| T03 | `build` | `drawing_relations`（`service`）、`dry_run`（`service`） | `REQ-171` / `AC-197`（补齐 `c2` 干跑 `at` 时序缺口并复跑原命令） | 红/绿探针：`{python} -m unittest tests.test_dry_run_timestamp_gate.DryRunTimestampGate.test_dry_run_at_after_registration_is_blocked`<br>`c2` 原命令：`{python} -m unittest tests.test_drawing_relations.DryRunGate.test_dry_run_header_requires_full_hash_and_tz_at` |

## 4. `--stage list` 验收结果

执行命令：

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m codist.drawing check --stage list dispatch/M9/DRAW-M9B/DRW-0027.draft.md --json
```

- **退出码**：`2`
- **finding 代码计数**：共 2 条（图纸自身结构/引用/AC/align/接线/覆盖/ARCH pin 错误 **0 条**）：
  - `E_PLACEHOLDER_MISSING`（`block`）：`1` —— 督导侧注册前占位或评审记录（`reviews/DRW-0027.rev1.placeholder.json`），本轮禁止触碰 `reviews/`。（注：因草稿依 `README.md` §7 存于 `dispatch/M9/DRAW-M9B/DRW-0027.draft.md` 而非 `drawings/DRW-0027.md`，`_is_repo_drawing` 为 `False`，移入 `drawings/` 后还会按预期出现督导侧 `E_DRY_RUN_MISSING`。）
  - `W_ARTIFACT_UNUSED_EXEMPT`（`warn`）：`1` —— T03 最终任务交付物 `D-01` 的合规 `not_consumed` 豁免提示。

原始 JSON 输出：

```json
[
  {
    "code": "E_PLACEHOLDER_MISSING",
    "severity": "block",
    "path": "/",
    "message": "DRW-0027 rev1 既没有占位（DRW-0027.rev1.placeholder.json）也没有评审记录（DRW-0027.rev1.review.json）：注册前必须落一条"
  },
  {
    "code": "W_ARTIFACT_UNUSED_EXEMPT",
    "severity": "warn",
    "path": "/tasks/2/deliverables/0/not_consumed",
    "message": "交付物 D-01 的产物无人消费已豁免：owner=drawing_relations，reason=T03 为本图最终收口任务，首次注册干跑时序阻断门直接由 codist.drawing 注册链与 EP-06/W-07/W-08 消费，本图内无更下游任务"
  }
]
```

## 5. `git status --porcelain` 中本轮改动的文件

本轮仅新建以下 2 个文件（未触碰 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`reqdiscuss/`、`docs/plan.milestones.json`、`src/`、`tests/`、`.git` 及其他图纸）：

```text
?? dispatch/M9/DRAW-M9B/DRW-0027.draft.md
?? dispatch/M9/DRAW-M9B/report-DRW-0027.md
```

## 6. 待 ARCH 裁定

none（本图使用的 8 个模块 `channel_adapter`、`worker`、`review_placeholder`、`slice_digest`、`impact_cone_inputs`、`drawing_archive`、`drawing_relations`、`dry_run` 均已在 `ARCH-0001` rev42 中登记为 `existing`，零新造模块 id；`worker_entry` 非模块名，已按规范映射到既有模块 `worker`）。
