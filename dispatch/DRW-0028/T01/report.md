STATUS: done

# DRW-0028 T01 修轮 4 施工报告：`supervisor preview --drawing` 离线预派生 + `task_guidance` 默认拒绝机制与首派零等待直发（REQ-175 / AC-201 c1, c2）

## 1. 结论摘要与 `propose(repair)`

- **任务标识**：`DRW-0028/T01`（`task_kind: build`，`attempt: 4`，修轮 4），Dispatch ID `D-7a1fe34a87cf45c9833a74de35311a4e`，Run ID `c8d695a3364d4762966cbe761b9f4d3f`。
- **督导 R4 裁定（B06 / B07 / B08 / N01 / N03）落地情况**：
  - **B06 (P1) & N01 (P2) 机制切换（已闭合）**：整体删除 W/P/R 三分类、`_cut_negated`/`_strip_negated`、被动语态、中文后置写动词、代词回指与 `remove ... from` / `从 ... 删除` 意图推断；改用默认拒绝敏感提及机制（按句切分 + 句内沿用标点切子句；受保护路径与已注册契约字段/门禁在同句出现未否定写动词直接一票否决报「同句写动词」，否则缺只读/否定标记即报「未标为只读的敏感提及」，仅紧邻只读/否定引导行可向列表项提供只读上下文，写上下文绝不继承）。
  - **真实指导退化守卫**：`dispatch/DRW-0028/T01/task_guidance.md`（**4,112 字节**，SHA-256 `c892483ce71a9c466ed43fce91963f8aefdd2bed0c8cf6345ddc429c5a6ccee3`）原样通过 `validate_task_guidance`（命令：`PYTHONPATH=F:\codist\src py -3 -c "from pathlib import Path; from codist import drawing_parse, supervisor_preview; b,_=drawing_parse.parse_document(Path('drawings/DRW-0028.md').read_text('utf-8')); print(len(supervisor_preview.validate_task_guidance(Path('dispatch/DRW-0028/T01/task_guidance.md').read_text('utf-8'), b, b['tasks'][0]).encode('utf-8')))"`，输出 `4112`）。
  - **N03 (P2) 一次性读取故障**：删除 `_probe_arch_io` 二次探测；新建 `_read_text_strict` / `_load_registered_prd` / `_load_registered_arch` / `_code_evidence` 在失败点直接分类，单次故障夹具（仅第 3 次读失败、第 4 次可成功）实测退出 `3`（`E_INTERNAL`）且调用计数严格等于 `3`（零二次探测）。
  - **B07 (P2) 读者可见性（已闭合）**：新增 `_ledger_lock`，使 `preview_drawing`、`_validate_active_bound` 与 `write_task_guidance` 串行在同一把 `_lock_pinned_file`（`ledger/.lock`）上；提交后图纸漂移回滚窗口内发起的预览无法读取未确认指导，回滚释放锁后严格返回旧字节与旧哈希。
  - **B08 (P2) 写路径 I/O 分类（已闭合）**：新增 `_classify_io_err` 与 `_mkdir_checked`，统一覆盖 `_pin_dir(create=True)` 双平台 `mkdir`、`_lock_pinned_file`、`_write_replace_pinned`、`check_source` 与 `_rollback_guidance`，零裸 `PermissionError` 逸出；同步删除 N02 测试中 2 处合成退出码同义断言。
- **行数预算**：`src/codist/supervisor_preview.py` **395/400 行**（较 R3 的 398 行净降 3 行，零 `cli` 导入）；`src/codist/supervisor.py` **398/400 行**（未改动）；`src/codist/supervisor_wake.py` 零改动。
- **官方 `@2` 评审结论与 `propose(repair)`**：
  - 官方 `@2` 报告 `reviews/D-7a1fe34a87cf45c9833a74de35311a4e.json`（21,701 字节，SHA-256 `67c5dc510767a7a2aea19ecf795fdf9f1ab45998d4bdb12c23bd54f0c1b0809f`）经 `codist.review check reviews/D-7a1fe34a87cf45c9833a74de35311a4e.json --root . --blast` 与 `code_bundle.verify_bundle` 核验退出 `0`（`records=ok`，受审快照保持逐字节一致，零 `E_REVIEW_RECORD_STALE`）。
  - 评审结论：`fail`（`P0: 0 | P1: 1 | P2: 4 | P3: 3`）。R3 的 B06、N01、B07、B08 均已关闭，A01（R4）与 U01/U02（R1 授权冻结常量同步）维持非阻断 P3；因单次 `dispatch_id` 的 `@2` 报告采用 `rename_no_clobber` 不可覆写，本轮保持受审快照未改，并就以下 5 项阻断发现发起 **`propose(repair)`**（全部落在现有写集 `src/codist/supervisor_preview.py` + `tests/test_supervisor_preview.py` 内，改动极小）：
    1. **`F01 (P1)`**（`src/codist/supervisor_preview.py:356`）：`preview_drawing` 与 `_validate_active_bound` 同抢非阻塞排他锁，并发时首派会因 `lock busy` 被 `WakeService.tick` 送入 `pause`；建议下一修轮改为读写分离（只读侧用共享锁或短退避重试，同时保持写方提交-回滚窗口排他隔离）。
    2. **`F02 (P2)`**（`src/codist/supervisor_preview.py:320`）：`preview_drawing` 先入 `_ledger_lock` 创建/初始化 `ledger/.lock` 再查注册状态，导致未知图纸 ID 在空 `ledger/` 下有创建 `.lock` 副作用；建议先只读检查注册存在性（或无 `.lock` 时只读不创建），保证 W-01 零副作用。
    3. **`F03 (P2)`**（`src/codist/supervisor_preview.py:16`）：`_STRICT_CONTRACT` 使用 `\b`（Unicode 单词边界），紧邻汉字的 ASCII 字段/门禁编号（如 `本轮C-04`）未命中；改为 `(?<![A-Za-z0-9_])...(?![A-Za-z0-9_])` 并补中英文紧邻双向用例。
    4. **`F04 (P2)`**（`src/codist/supervisor_preview.py:76`）：`_MD_STRIP` 删掉了词内撇号，导致 `Don't edit scope.` 变成 `Dont edit scope.` 被误拒；改为保留词内撇号（仅剥离词外引号/反引号/星号）并补 `Don't`/`Can't` 否定正例。
    5. **`N03 (P2)`**（`src/codist/supervisor_preview.py:246`）：权威 PRD/ARCH 快照读取复用了含 `EISDIR`/`ENOTDIR` 的 `_classify_io_err`，若快照路径被目录占用会退 `2` 而非 `3`；改为权威读取专用分类（仅 `FileNotFoundError` 归 `business_reject`，其余全部 `OSError` 含 `IsADirectoryError` 归 `system_error`/`E_INTERNAL` 退 `3`），不改变指导路径防链接语义。

## 2. R4 裁定 × 双向回归测试对照表

| 编号 | 裁定要求 | 测试方法名（`tests/test_supervisor_preview.py`） | 正向（放行/一致）用例覆盖 | 反向（拒收/故障分类）用例覆盖 | 退出码 |
|---|---|---|---|---|---|
| B06 / N01 (P1/P2) | 默认拒绝敏感提及（受保护路径 + 契约字段/门禁），删除旧意图推断；同句写动词一票否决，仅只读/否定引导行可继承 | `Preview.test_guidance_contract_override_rejected`、`Preview.test_f03_override_distinguishes_verb_object_allows_test_guidance`、`Preview.test_b02_prohibition_scopes_only_negated_action`、`Preview.test_b03_write_intent_bound_to_action_object`、`Preview.test_n01_multiline_list_action_inheritance_bidirectional` | 同句只读、只读/否定引导行+列表、`Update tests.\nBackground materials:\n- drawings/...`、中性清单项自带只读标记、契约字段只读/否定提醒、真实 `dispatch/DRW-0028/T01/task_guidance.md`（4,112B）原样通过 | 同句写动词（含同时含只读标记）、裸受保护路径、写句+中性无标记清单、只读列表内嵌写动词子列表、契约字段+写动词、跨行拆分门禁/字段列表（`Skip these gates:\n- C-04`、`Override these fields:\n- scope`等），一律报 `E_FIELD_OUT_OF_RANGE` / `business_reject` 并点名「同句写动词」或「未标为只读的敏感提及」 | `0` |
| N03 (P2, R6) | 失败点直接分类：`FileNotFoundError` 归 `business_reject`（退 2），其余 `OSError` 归 `system_error` / `E_INTERNAL`（退 3）；禁止二次探测 | `Preview.test_n03_per_task_authority_read_oserror_mapped_to_exit3` | 合法快照 CLI 退 `0`；未知图纸维持退 `2`；缺失 ARCH 文件（`FileNotFoundError`）退 `2` | 单次故障（仅第 3 次读失败、第 4 次成功）注入 PRD `read_bytes` 与 ARCH `read_text` 的 `EIO`/`EACCES`，真实 CLI 均退 `3`、`E_INTERNAL` 且 `seen["n"] == 3`（零二次探测） | `0` |
| B07 (P2) | 写方与预览读者串行于同一 `_lock_pinned_file`，提交后复核失败回滚窗口内不得读到被拒版本 | `Preview.test_b07_reader_serialized_on_lock_cannot_see_unconfirmed_guidance` | 写方回滚完成释放锁后，立即调用 `preview_drawing` 退 `0` 且返回旧指导字节与旧哈希、不含被拒指导 | 提交替换后触发图纸漂移、回滚完成前并发调用 `preview_drawing` 与 CLI `preview`，读者被锁阻断（`E_INTERNAL` / `lock busy` / CLI 退 `3`），绝不泄露未确认指导 | `0` |
| B08 (P2) | `write_task_guidance` 全路径 `OSError` 统一走 `_classify_io_err`，无裸 `PermissionError` 逸出 | `Preview.test_b08_write_path_oserror_unified_classification` | 首次写指导时 `dispatch/` 缺失且父目录可写，正常建目录落盘并返回 `hash_unchanged=True` | `_pin_dir(create=True)` `mkdir`、`fstat` 锁准备、替换 `_rotate_file`/`os.replace` 与 `_mkdir_checked` 注入 `PermissionError`/`EIO` 均归类为 `PreviewError(E_INTERNAL, system_error)` 且零脏文件；`FileNotFoundError` 归类 `business_reject` | `0` |

## 3. 逐条注册门禁与回归证据

| 编号 | 意图 | 退出码 | run 目录文件（`run/workers/c8d695a3364d4762966cbe761b9f4d3f/`） | `dispatch/DRW-0028/T01/` 副本 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | `1` | `01-C-01.out` | `run/01-C-01.out` | `a2d5c5d2e05271ca03ac8721ebb5f0da73e1b56c65a7c6d62dceaa534ee85a11` |
| C-02 | green | `0` | `02-C-02.out` | `run/02-C-02.out` | `d80eec76241817b05d48a48287edcdd750e4633f41f68aefbdc1099f4c2d626e` |
| C-03 | green | `0` | `03-C-03.out` | `run/03-C-03.out` | `3c161aa98d8630d095251027ff24ac74f9afec3fdc2dd38f489a5686382c8284` |
| C-04 | green | `0` | `04-C-04.out` | `run/04-C-04.out` | `6b9a69005701b10ee0403bb1810792db042e5b5dfdb3be46d686d601e17d4f1d` |
| C-05 | green | `0` | `05-C-05.out` | `run/05-C-05.out` | `ac71d1bad950acff859a25dd09dc608db3ad0aa46567567e64052e2e245b4dc9` |
| arch-check | green | `0` | `06-arch-check.out` | `run/06-arch-check.out` | `9a69247833e15a4d5bc0cc7cd0d2e1640e32db197af58e876426f30a710850a5` |
| capability-consumers | green | `0` | `07-capability-consumers.out` | `run/07-capability-consumers.out` | `cabde3fc64528328b41bfa6206e829a311c00bc5790921115941d239c223c43a` |
| preview-full | green | `0` | `08-preview-full.out` | `run/08-preview-full.out` | `c2464bded13ec84d3a8437e6064b76509144b91b638c8e2cc373a1a6fbddcaf7` |
| regression | green | `0` | `09-regression.out` | `run/09-regression.out` | `36d3d65148ce0a4dcbf8348c4b6f195e8be9011ae3de60d2f6ac14802d58a32d` |

- 必跑命令实测汇总：
  1. T01 全部注册门禁 `C-01`..`C-05`：退出码 **`1` / `0` / `0` / `0` / `0`**（`run/workers/c8d695a3364d4762966cbe761b9f4d3f/gate-results.json` 经 `worker_receipt.gate_receipts` 核验 5/5 匹配；红证据 `dispatch/DRW-0028/T01/run/01-C-01.out` 原字节与 mtime 保持不变且严格早于实现文件）。
  2. `py -3 -m unittest tests.test_supervisor_preview` 全量：退出码 **`0`**（20 tests OK，`08-preview-full.out`）。
  3. 消费者测试 `py -3 -m unittest tests.test_capability_claim_binding tests.test_code_capability_trace`：退出码 **`0`**（22 tests OK，`07-capability-consumers.out`）。
  4. 9 模块跨消费者回归：退出码 **`0`**（146 tests OK，`09-regression.out`）。
  5. `py -3 -m codist.arch check arch/ARCH-0001.md --root . --json`：退出码 **`0`**（`findings: []`，`06-arch-check.out`）。

## 4. 评审收据与守界自查

- 受审差异与清单：
  - `dispatch/DRW-0028/T01/task.diff`（163,390 字节，SHA-256 `f899dbd7f0a0ec24fa1f09757b00a0f2d59468dd516579ba29195f4dc29583ba`，含 4 个声明文件 + 2 个 R1 授权同步的冻结基线测试文件）。
  - `dispatch/DRW-0028/T01/code-bundle.json`（6,636 字节，SHA-256 `2d435d89d9ba95ad51e18d167fe197ae19c45fde8bbd3b7365d3d923987cdffc`）。
- 官方 `@2` 报告：`reviews/D-7a1fe34a87cf45c9833a74de35311a4e.json`（21,701 字节，SHA-256 `67c5dc510767a7a2aea19ecf795fdf9f1ab45998d4bdb12c23bd54f0c1b0809f`），`codist.review check reviews/D-7a1fe34a87cf45c9833a74de35311a4e.json --root . --blast` 退出 **`0`**（`records=ok`），`code_bundle.verify_bundle` 与报告绑定核验通过。
- 守界自查：本修轮仅修改 `src/codist/supervisor_preview.py`（395/400 行）与 `tests/test_supervisor_preview.py`；严格未触碰 `src/codist/supervisor_wake.py`、`src/codist/supervisor.py`、`docs/capability-baseline.json` 及全部禁写集（`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reqdiscuss/**`、`docs/plan.milestones.json`、`docs/MILESTONES.draft.md`、`docs/prd-contract-baseline.json`、`dispatch/**/dry-run.md`、`reviews/**/*.placeholder.json`）；未执行任何 Git 写操作；官方 `@2` 报告对应的受审快照保持逐字节一致。
