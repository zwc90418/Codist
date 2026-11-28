STATUS: ready-for-review

# DRW-0043/T02 施工报告（Dispatch `D-0ab6efd0d27d43439388702548df2334` / Run `4dc3a26897c549bb880b303ed5b56be8`）

## 1. 结论摘要

- **本轮收尾状态**：已完成两轮独立代码评审，最终报告 `reviews/D-0ab6efd0d27d43439388702548df2334-r2.json` 结论为 **`pass-with-notes`**（三透镜 `arch`/`biz`/`break` 全部 `accepted`，`codist.review check` 返回 `records=ok`，`review_schema.check_release_basis` 返回空列表；**0 P0、0 P1**；Round 1 的 `F-01` 已修复并核销，仅余 1 条依赖写集外 `src/codist/next.py` 的开放 P2 `F-02` 已达「同一份发现最多两轮」上限，以及 1 条非阻断 P3 `F-03`，不自行豁免或越权改写集外文件，交由督导登记或另行授权跟进）。本会话不宣布验收。
- **三项原始 P2 修复交付**（`REQ-175`、`AC-201`）：
  1. **`D-71858d1e` F-02（图纸正文与归档受限读取边界）**：在 `src/codist/supervisor_preview.py` 新增 `MAX_DRAWING_BYTES = 4 * 1024 * 1024`、`_open_drawing_fd` 与 `_read_drawing_file`，工作稿读取、归档读取与提交后复核三条路径统一经 `_read_regular_file` 走受限普通文件读取：Windows 经 `worker_prompt._win_open(..., supervisor_loop._FL_DIR, ...)` 以 `CreateFileW(..., FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OPEN_REPARSE_POINT)` 单次打开句柄并核验重解析点/目录属性，POSIX 以 `os.open(..., O_RDONLY | O_NOFOLLOW | O_NONBLOCK)` 单次打开；随后在打开的描述符上 `os.fstat(fd)` 确认 `S_ISREG` 并只读 `MAX_DRAWING_BYTES + 1` 字节，超限/非普通文件/链接一律在哈希与解析前拒绝。
  2. **`D-71858d1e` F-01（指导已替换但复核失败返回可区分收据）**：新增 `GuidanceCommitVerifyError(PreviewError)`（携带 `committed=True`、`verified=False` 与 `receipt: GuidanceReceipt`），并在 `GuidanceReceipt` 增加带默认值的 `committed`、`verified`、`verify_error` 字段。`write_task_guidance` 在 `_rotate_file` 成功后若 `_verify_after_commit` 失败（读权限故障、缺失、链接、非普通文件、超限或图纸漂移），抛出 `GuidanceCommitVerifyError` 并附带含已提交 `guidance_path`/`guidance_sha256` 及复核观测值的 `GuidanceReceipt`，不盲目回滚覆盖并发修改；提交前失败仍抛普通 `PreviewError`（`committed=False`、`receipt=None`），调用方无需从错误文案猜测状态。
  3. **`D-7cd482aa` F-01（非常规派工收口检查按 `at` 截断）**：`CustomDispatchValidator.custom_dispatch` 锁内复核调用 `dispatch._drawing_closed_reason` 时，不再传入完整 `store`，改为传入与 `_select_pin` 同源的 `locked_at` 只读视图（`actor.role in allowed_roles(type)` 且 `moment(at) <= at`），未来时间戳的 `drawing.closed` 不再阻塞当前时刻派工，未来时间戳的 `drawing.reopened` 亦不向当前时刻泄漏。
- **测试与回归**：
  - `tests/test_supervisor_preview.py` 新增 3 组专项测试（`test_oversized_drawing_body_rejected_before_hash`、`test_guidance_post_commit_verify_failure_returns_distinguishable_receipt`、`test_custom_dispatch_future_drawing_closed_does_not_block`），共 50 项全绿；5 条 `AC-201/c1–c5` 既有断言用例零改动全绿；4 处既有测试中因移除 `Path.read_bytes()`/`lstat()` 而需跟进的底层故障注入钩子改挂到新的受限打开边界，既有断言一条未删未弱。
  - 只读回归跑道 `tests/test_dry_run_timestamp_gate.py` 与 `tests/test_worker_contract.py` 零改动，联合 `tests/test_supervisor_preview.py` 共 238 项（1 skipped）全绿。
- **行数核对**：`src/codist/supervisor_preview.py` 实测 **`399`** 行（`<= 400`），`codist.arch check` 退出 `0` 且 `findings = []`。

---

## 2. 注册门与架构检查证据

### 2.1 注册红证表（严格六列，原样保留于首次实现修改前）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-06 | red | {python} -m unittest tests.test_supervisor_preview | 1 | run/01-C-06.out | ef25500aefafe680334081fc6e416b58dc77164af37be9d88c2e510e57ecfbda |

> 说明：`dispatch/DRW-0043/T02/run/01-C-06.out`（`3,502` 字节，mtime `1795881727507525400` 严格早于 `src/codist/supervisor_preview.py` 修改 mtime `1795882430305451700`）原样保留，并同步存于 `run/workers/4dc3a26897c549bb880b303ed5b56be8/01-C-06.out`，失败信息点名 `test_oversized_drawing_body_rejected_before_hash`、`test_guidance_post_commit_verify_failure_returns_distinguishable_receipt`、`test_custom_dispatch_future_drawing_closed_does_not_block`。

### 2.2 全部注册门与架构检查汇总（`run/workers/4dc3a26897c549bb880b303ed5b56be8/gate-results.json`）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-06 | red | {python} -m unittest tests.test_supervisor_preview | 1 | run/01-C-06.out | ef25500aefafe680334081fc6e416b58dc77164af37be9d88c2e510e57ecfbda |
| C-07 | green | {python} -m unittest tests.test_supervisor_preview | 0 | run/02-C-07.out | 0dfb0d3a292806d785f0121f97854f23564510cdfb96e724d92ab62f04673d06 |
| C-08 | green | {python} -m unittest tests.test_supervisor_preview tests.test_dry_run_timestamp_gate tests.test_worker_contract | 0 | run/03-C-08.out | d83e8b0cf2cd7d13818e1ee23a43dfba2e5f8bb2f068763f314fd02970ae56b2 |
| C-09 | green | {python} -m unittest tests.test_supervisor_preview | 0 | run/04-C-09.out | f98d14a50896c1f18f79e386c4158ff73b4d795db8da5f9838d0b986e9b36794 |
| ARCH | check | {python} -m codist.arch check arch/ARCH-0001.md --root . --json | 0 | run/05-arch-check.out | f68bc17bb858523754c63d8b15fd54d433ffb27fbbcdf90dfb0b1946dee7381a |

---

## 3. 受审束与独立代码评审轨迹

- **最终受审束（Round 2，评审后零改动，字节绑定校验通过）**：
  - `dispatch/DRW-0043/T02/task.diff`：`60,955` 字节，SHA-256 `5bfc15041ebcf40cb7ba50c7ad464237c43d2dc7e7cc698c741f792c7783b871`
  - `dispatch/DRW-0043/T02/code-bundle.json`：`2,711` 字节，SHA-256 `72274cc5f73af3f5d1eda38617bb97cad125820f7e5f334e8a0643eeed3fe3a9`（`changed == declared`，`undeclared = []`）
  - `run/workers/4dc3a26897c549bb880b303ed5b56be8/gate-results.json`：`574` 字节，SHA-256 `23b195d7a80be967c4b4528d4d6d0e4237d81a336d5a77d1c1899928e89c7c5e`
- **独立评审记录（`codex/custom/gpt-6.2-astra`，`effort=high`，`codist.review check` 均为 `records=ok`）**：
  - Round 1（`baseline`，`at="2026-11-29T00:07:46+08:00"`）：`reviews/D-0ab6efd0d27d43439388702548df2334.json`（`12,516` 字节，SHA-256 `7c1c8700062cf20cf4a6bfea15e27241d4fc8f850ec0de0b3a6d3332661b53a6`）— `pass-with-notes`（0 P0、0 P1、2 P2：`F-01`、`F-02`）。
  - Round 2（`delta`，`at="2026-11-29T00:17:48+08:00"`）：`reviews/D-0ab6efd0d27d43439388702548df2334-r2.json`（`15,172` 字节，SHA-256 `8d50c61ef6c7ddff02fbd28f91e0c82e6ab16e89f8d83537b0c2571e4b2eaf24`）— **`pass-with-notes`**（**0 P0、0 P1**，`F-01` 已核销，余 1 条写集外依赖的 P2 `F-02` 与 1 条 P3 `F-03`；三透镜 `arch`/`biz`/`break` 全部 `accepted`，`release_basis = []`），日志 `run/08-review-run-2.stdout.txt`（SHA-256 `95cfbfbc27fbcac892f9af14a5610157c87fdaafeb02181c0ff4694b437774e0`）/ `run/09-review-check-2.out`（SHA-256 `25252b47577aea2e6f55189611db44102eda55dd1581a399c7d6fb49e70c6e57`）。

---

## 4. 遗留发现与卡点说明（不自行豁免，交由督导登记或另行授权）

| ID | 级别 | 位置 | 摘要 | 说明 |
|---|---|---|---|---|
| `F-02` | P2 (open) | `tests/test_supervisor_preview.py:4954`（根因在写集外 `src/codist/next.py:97`） | `validated_prepare` 自身已在哈希、解析和 `worker.prepare` 之前拒绝超限图纸，但完整 `WakeService.tick` 在 `src/codist/supervisor_wake.py:141` 先调用 `next.collect_facts` → `src/codist/next.py:97` 无上限 `path.read_text()` 并解析正文，然后才进入 `validated_prepare` | 已走满「同一份发现最多两轮」；评审复核明确指出 **`src/codist/next.py` 不在 T02 写集**（且 `supervisor_wake.py` 为保护路径），须由督导另行授权给 `next._read_drawing` 加受限读取上限后再在真实 `tick` 用例中断言超限正文不进入解析器 |
| `F-03` | P3 (open) | `src/codist/supervisor_preview.py:122` | Windows 上 `supervisor_loop._win_open_info` 对重解析点与目录类型不符返回同一句含 `reparse` 的消息，导致普通目录也会使用 `link_detail`（拒绝行为与错误码正确，仅对象类型文案不细分） | 非阻断 P3；后续可在不触碰保护路径的前提下由督导安排区分 `FILE_ATTRIBUTE_REPARSE_POINT` 与 `FILE_ATTRIBUTE_DIRECTORY` |

---

## 5. 纪律核对

- 仅修改声明写集内文件（`src/codist/supervisor_preview.py`、`tests/test_supervisor_preview.py`）及本任务运行产物；`reviews/D-0ab6efd0d27d43439388702548df2334*.json` 仅由 `codist.review run` 产出。
- 零触碰禁写集与写集外文件（`.codist/agents.json`、`.git/**`、`arch/**`、`dispatch/**/dry-run.md`、`drawings/**`、`ledger/**`、`prd/**`、`reqdiscuss/**`、`run/supervisor/**`、`src/codist/ledger_store.py`、`src/codist/supervisor_wake.py`、`src/codist/next.py`、T01 三个模块及只读回归跑道文件 `tests/test_dry_run_timestamp_gate.py`、`tests/test_worker_contract.py` 均零改动）。
- 报告在最终评审落盘后单次写出；评审后未改动任何源码或测试文件；未执行任何 Git 写操作；未修改账本、图纸、注册表或队列；未启用宿主 Goal / 自循环；未宣布验收。
