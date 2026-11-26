STATUS: done

# DRW-0028 T01 修轮 3 施工报告：`supervisor preview --drawing` 离线预派生 + `task_guidance` 增量拼接与首派零等待直发（REQ-175 / AC-201 c1, c2）

## 1. 结论摘要与 `propose(repair)`

- **任务标识**：`DRW-0028/T01`（`task_kind: build`，`attempt: 3`，修轮 3），Dispatch ID `D-ef844a73ed034e0fa6d8586c754203ff`，Run ID `f8bb6a3ad8b64991bd94009f981274aa`。
- **督导 R3 裁定（N01–N03）落地情况**：
  - **N01（P1）跨行列表动作继承**：在 `validate_task_guidance` 维护行间动作上下文（`ctx` / `lead_ctx` / `pending_prot`），扩展 `_EN_WR_V`/`_ZH_WR_W` 覆盖 `create`/`创建`/`新建` 与 `_clause_action`（区分 `W`/`P`/`R`/`FROM`），使纯路径列表项与续行在无行内动作词时继承前导动作，并在空行、Markdown 标题（`#`）、否定（`_EN_NEG`/`_ZH_NEG`）或新动作到来时重置/更新；保持 B03 先读后改测试逐字通过、真实 `dispatch/DRW-0028/T01/task_guidance.md` 原样通过。
  - **N02（P2）回滚失败不得静默（已彻底闭合）**：新增 `_unlink_pinned` 与 `_rollback_guidance`，移除提交后回滚分支的全部 `suppress(Exception)`；旧指导恢复写失败时尝试删除新文件，若恢复失败（无论删新文件成败）或无旧指导且删新文件失败，一律显式抛出 `system_error` / `E_INTERNAL`（点名「旧指导未能恢复」与残留路径）；恢复成功时维持 `business_reject` / `E_FIELD_OUT_OF_RANGE` 且旧字节逐字节不变。
  - **N03（P2, R6）逐任务装配读取故障**：在 `preview_drawing` 逐任务调用 `worker_prompt._code_context`（及 `ledger_view._debt_waivers`、`_is_link`）外捕获 `OSError` 并映射为 `system_error` / `E_INTERNAL`（CLI 退 `3`），同时在 `WorkerError` 分支新增 `_probe_arch_io` 探测被 `arch_snapshot.body_for` 吞掉的持续性 ARCH 读取 `OSError`。
- **行数预算**：`src/codist/supervisor_preview.py` **398/400 行**（零 `cli` 导入）；`src/codist/supervisor.py` **398/400 行**（未改动）；`src/codist/supervisor_wake.py` 零改动。
- **官方 `@2` 评审结论与 `propose(repair)`**：
  - 官方 `@2` 报告 `reviews/D-ef844a73ed034e0fa6d8586c754203ff.json`（22,481 字节，SHA-256 `faecff0dd6fcd069f19f82e5aec8475f0e674bcc8616c7d36fc5a0a610fe7e47`）经 `codist.review check reviews/D-ef844a73ed034e0fa6d8586c754203ff.json --root . --blast` 与 `submit._artifact` / `submit._report` / `code_bundle.verify_bundle` 核验退出 `0`（`records=ok`，受审快照保持逐字节一致，零 `E_REVIEW_RECORD_STALE`）。
  - 评审结论：`fail`（`P0: 0 | P1: 1 | P2: 4 | P3: 3`）。其中 **N02 已完全关闭**，A01（R4）与 U01/U02（R1 授权的冻结常量同步）维持非阻断 P3；因单次 `dispatch_id` 在无新账本轮次推进下仅允许运行 1 轮官方 `codist.review run`（且报告发布采用 `rename_no_clobber`），本轮保持受审快照未改，并就以下 5 项阻断发现发起 **`propose(repair)`**：
    1. **`B06 (P1)`**（`src/codist/supervisor_preview.py:116`，声明写集内）：W-02 跨行契约/门禁改写（如动作引导行 + 换行注册门禁/契约字段列表项）需将继承动作接入契约改写检查。
    2. **`N01 (P2)`**（`src/codist/supervisor_preview.py:120`，声明写集内）：句号结束的非列表写操作句后紧接中性冒号行（如 `Update tests.\nBackground materials:\n- drawings/DRW-0001.md`）时，第 121 行不应将已结束句的旧 `ctx` 提升为 `lead_ctx`。
    3. **`N03 (P2)`**（`src/codist/supervisor_preview.py:352`，涉及写集外 `src/codist/arch_snapshot.py:275` 吞掉 `OSError`）：若 ARCH 发生仅命中 1 次的瞬时 `OSError` 而二次探测重读成功仍误退 `2`；建议下一修轮在 `supervisor_preview.py` 内直读/预检 ARCH 快照字节并把读故障直接归类为 `system_error`/`E_INTERNAL`（退 `3`），避免依赖二次探测（或由督导决定是否扩展 `arch_snapshot.py` 写集）。
    4. **`B07 (P2)`**（`src/codist/supervisor_preview.py:387`，声明写集内）：`preview_drawing` / `_safe_read_guidance` 读取 `task_guidance.md` 时未持 `ledger/.lock`，在 `write_task_guidance` 替换发布后、提交后复核回滚前存在并发读到未确认指导的窗口。
    5. **`B08 (P2)`**（`src/codist/supervisor_preview.py:207`，声明写集内）：`_pin_dir(..., create=True)` 调 `os.mkdir`/`cur.mkdir()` 时仅抑制 `FileExistsError`，父目录不可写时泄漏裸 `PermissionError` 而未映射为 `PreviewError(E_INTERNAL, system_error)`。
    - 同步说明：下一修轮将一并把 N02 双向用例中两处合成退出码断言改为通过真实 CLI/映射入口实测。

## 2. R3 Finding（N01–N03）× 双向回归测试对照表

| 编号 | 裁定要求 | 测试方法名（`tests/test_supervisor_preview.py`） | 正向（放行/一致）用例覆盖 | 反向（拒收/故障分类）用例覆盖 | 退出码 |
|---|---|---|---|---|---|
| N01 (P1) | 跨行 Markdown 列表继承动作上下文，拒收跨行写/创建/删受保护路径并放行只读/否定/中性/B03/真实指导 | `Preview.test_n01_multiline_list_action_inheritance_bidirectional` | 读动词标题+列表、否定标题+列表（含夹空行）、普通标题下只读清单、写句+空行+新标题下清单、B03「先读后改测试」逐字用例、真实 `dispatch/DRW-0028/T01/task_guidance.md` 原样通过 | 写动词标题/冒号行+列表项、`Remove these files:`、`Remove entries from:`、`把下列文件写回：`、`Create these files:`、`创建以下文件：`、同列表项多受保护路径、标题/冒号与列表间夹空行续写、中文后置写动词（含混合路径列表与 `从以下文件...删除`）、写引导下首项读次项受保护路径，一律拒报 `E_FIELD_OUT_OF_RANGE` 且零落盘、图纸字节/哈希不变 | `0` |
| N02 (P2) | 提交后图纸复核失败时回滚异常不得静默；恢复失败抛 `E_INTERNAL` 点名残留；恢复成功保持 `business_reject` 与旧字节不变 | `Preview.test_n02_rollback_failure_not_silenced_bidirectional` | 恢复写成功即使 `_unlink_pinned` 注入故障仍走 `business_reject` / `E_FIELD_OUT_OF_RANGE` 且旧 `task_guidance.md` 逐字节相等；B04 既有两用例（16386B 替换前拒绝、16384B 正常回滚/更新）持续通过 | 恢复写失败+删新文件失败 → `system_error` / `E_INTERNAL` 且异常文案含「旧指导未能恢复」与残留路径、磁盘残留新字节可观测；恢复写失败+删新文件成功 → 同样抛 `system_error` / `E_INTERNAL` 且新文件已清；无旧指导+删新文件失败 → `system_error` / `E_INTERNAL` | `0` |
| N03 (P2, R6) | 逐任务 Authority 装配期间 PRD/ARCH 读取 `OSError` 映射为 `system_error` / `E_INTERNAL`（CLI 退 `3`） | `Preview.test_n03_per_task_authority_read_oserror_mapped_to_exit3` | 合法快照调用 `supervisor.main(preview)` 退出 `0` 并返回完整 `T01`/`T02`；未知图纸 `DRW-9999` 维持退出 `2` 与 `E_FIELD_OUT_OF_RANGE` | 第二任务 `T02` 装配期对 `_registered_prd`、`_registered_arch` 及底层 `Path.read_text`（`ARCH-0001.md`）分别注入 `EIO` 与 `EACCES`，真实 CLI 均退出 `3`、stdout 为空、stderr 含 `E_INTERNAL` 且无未捕获异常逸出 | `0` |

## 3. 逐条注册门禁与回归证据

| 编号 | 意图 | 退出码 | run 目录文件（`run/workers/f8bb6a3ad8b64991bd94009f981274aa/`） | `dispatch/DRW-0028/T01/` 副本 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | `1` | `01-C-01.out` | `run/01-C-01.out` | `a2d5c5d2e05271ca03ac8721ebb5f0da73e1b56c65a7c6d62dceaa534ee85a11` |
| C-02 | green | `0` | `02-C-02.out` | `run/02-C-02.out` | `f106f1a8c8583b5499ed6f95019c2ad4b81ac4980f994c5fdfd1c1c74fe6d501` |
| C-03 | green | `0` | `03-C-03.out` | `run/03-C-03.out` | `e305f9cc3d44a5108a07f3b4f7d7e2495b623825846022d50f29b9b636a78acd` |
| C-04 | green | `0` | `04-C-04.out` | `run/04-C-04.out` | `4f57473a6f9b26d0d9192757be7469b80d54f9ce694c143dd7fbd2a493bc8c26` |
| C-05 | green | `0` | `05-C-05.out` | `run/05-C-05.out` | `7f7c88bb3f56779e270c65b35616448f528575e1bfd3eaa6ccfff9d189af8759` |
| arch-check | green | `0` | `06-arch-check.out` | `run/06-arch-check.out` | `9a69247833e15a4d5bc0cc7cd0d2e1640e32db197af58e876426f30a710850a5` |
| capability-consumers | green | `0` | `07-capability-consumers.out` | `run/07-capability-consumers.out` | `2bcbbfe0f4db04afcde56b004cdc08164f2ff3897e721ae4a171ef0bec63362f` |
| preview-full | green | `0` | `08-preview-full.out` | `run/08-preview-full.out` | `058ce5e2429d5b464f5626f1888ee888cf79201e05e37ffe6b19aa4d9a676fe3` |
| regression | green | `0` | `09-regression.out` | `run/09-regression.out` | `0653967a6043039f060eac159f8ff49731ba543c95026e2170ae75d38850832b` |

- 必跑命令实测汇总：
  1. T01 全部注册门禁 `C-01`..`C-05`：退出码 **`1` / `0` / `0` / `0` / `0`**（`run/workers/f8bb6a3ad8b64991bd94009f981274aa/gate-results.json` 经 `worker_receipt.gate_receipts` 核验 5/5 匹配；红证据 `dispatch/DRW-0028/T01/run/01-C-01.out` 原字节与 mtime 保持不变且严格早于实现文件）。
  2. `py -3 -m unittest tests.test_supervisor_preview` 全量：退出码 **`0`**（18 tests OK，`08-preview-full.out`）。
  3. 消费者测试 `py -3 -m unittest tests.test_capability_claim_binding tests.test_code_capability_trace`：退出码 **`0`**（22 tests OK，`07-capability-consumers.out`）。
  4. 9 模块跨消费者回归：退出码 **`0`**（144 tests OK，`09-regression.out`）。
  5. `py -3 -m codist.arch check arch/ARCH-0001.md --root . --json`：退出码 **`0`**（`findings: []`，`06-arch-check.out`）。

## 4. 评审收据与守界自查

- 受审差异与清单：
  - `dispatch/DRW-0028/T01/task.diff`（154,053 字节，SHA-256 `0639d8956c6574d69a9b3823167d389a46bcf3a7ff65137a66c8f8d3d0207590`，含 4 个声明文件 + 2 个 R1 授权同步的冻结基线测试文件）。
  - `dispatch/DRW-0028/T01/code-bundle.json`（6,277 字节，SHA-256 `1d835cb81397f27b5ba0429a49db994129df9113cdc37288153e2ebefc76c8d3`）。
- 官方 `@2` 报告：`reviews/D-ef844a73ed034e0fa6d8586c754203ff.json`（22,481 字节，SHA-256 `faecff0dd6fcd069f19f82e5aec8475f0e674bcc8616c7d36fc5a0a610fe7e47`），`codist.review check reviews/D-ef844a73ed034e0fa6d8586c754203ff.json --root . --blast` 退出 **`0`**（`records=ok`），`submit._artifact`、`submit._report` 与 `code_bundle.verify_bundle` 绑定核验全过。
- 守界自查：本修轮仅修改 `src/codist/supervisor_preview.py`（398/400 行）与 `tests/test_supervisor_preview.py`；严格未触碰 `src/codist/supervisor_wake.py`、`src/codist/supervisor.py`、`docs/capability-baseline.json` 及全部禁写集（`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reqdiscuss/**`、`docs/plan.milestones.json`、`docs/MILESTONES.draft.md`、`docs/prd-contract-baseline.json`、`dispatch/**/dry-run.md`、`reviews/**/*.placeholder.json`）；未放宽任何既有测试断言；未执行任何 Git 写操作；官方 `@2` 报告对应的受审快照保持逐字节一致。
