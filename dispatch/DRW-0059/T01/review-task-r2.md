# 代码复审：DRW-0059 / T01「宿主确定性生成受审清单」（Round 2）

你是独立只读代码评审者（`gpt-6.2-astra`，read-only 沙盒，**不要运行测试套件或写盘**，只读代码、图纸、PRD、上轮评审 `dispatch/DRW-0059/T01/astra-r1.md` 与测试并输出复审结论）。

## 评审对象（本任务唯一写集）

1. `src/codist/supervisor_bundle.py`（383 行 ≤ 400，service 层）
2. `src/codist/supervisor_wake.py`（400 → 400 行，净增 0，第 10 行 import，第 384 行 `wrap_execute` 前移至 `write_inflight_meta` 与 `store.locked()` 落账之前，第 393 行提交 `wrapped`）
3. `tests/test_supervisor_bundle.py`（离线测试，类 `BundleProducer`，三方法覆盖 AC-229 c1/c2/c3 及全部 r1 修正点）

## 上轮（astra-r1.md）14 项发现的逐条整改清单（请逐项核验代码事实）

- **F01（P1，删除绕过）**：`extract_real_changes` 遇到任何非排除文件相对基线被删除（`a_item is None`）即直接 `E_FIELD_OUT_OF_RANGE` 硬拒；移除了 `deleted` 通道与 `code_facts.deleted`。测试补了纯删除与修改夹带未声明删除两例。
- **F02（P1，`dispatch/<task>/` 宽排除）**：`_is_excluded` 仅精确排除宿主协议产物（`code-bundle.json`、`task.diff`、`.bridge-state.json`、`review-request-*.json`、`review-result-*.json`、对应宿主 `.tmp` 及 `review-runs/**`）；任务目录内普通源码/脚本（如 `dispatch/<task>/helper.py`）参与真实比对并进入 `changed` 与 `code_facts["undeclared"]`。测试已覆盖。
- **F03（P1，提取与回读间材料漂移 TOCTOU）**：`extract_real_changes` 返回本次提取的材料 `(sha256, bytes_len)` 绑定；`publish_bundle` 在目录租约内发布并调用 `code_bundle.verify_bundle` 后，逐项比对 `verified.diff_hash`、`verified.files` 全部条目与本次提取绑定，任一漂移报 `E_REVIEW_RECORD_STALE`。测试已覆盖。
- **F04（P1，生产者—消费者绑定核对）**：`_wrapped_run_review` 保留 `published = producer.produce(...)`，并在 `orig_run_review` 返回 0 后调用 `_verify_consumer_report` 核对磁盘报告与 `code_bundle.verify_bundle(..., expected=published.binding, report_input=doc["input"])` 完全一致，不一致即转 `E_REVIEW_RECORD_STALE` 拒绝确认。测试已覆盖。
- **F05（P1，目录租约固定发布边界）**：新增 `_pin_task_dir` + `_write_pinned_file`（复用 `review_channel._bind_directory` / `_lease_directory` / `_dir_changed` / `_is_reparse_link`），对 `root/dispatch/<DRW>/<T>` 逐级持目录句柄/租约，在租约内创建临时文件、`fsync`、相对句柄 `os.replace` 并完成 `code_bundle.verify_bundle` 回读，前后核查目录身份不变。测试已覆盖。
- **F06（P1，请求摘要固定时间/事实与 `arch_register` 日期注入）**：`BundleProducer` 按 `request_sha256` 绑定首次准入的 `(at_iso, facts)`，跨时重建复用该绑定保证逐字节一致；`_collect_default_facts` 改调 `arch_register.load_text(..., path=None)` + `arch_register.check_block(..., today=at_dt.date())`，不再隐式读取本地当天墙钟日期。测试已覆盖（推进 +2 天重建逐字节相同）。
- **F07（P1，不消费 worker 自报 `gate-results.json`）**：移除 `gate-results.json` 读取分支；`_collect_default_facts` 仅在宿主受控 `process_tree.run_registered_gate` 执行已注册绿门禁。测试已覆盖（伪造 `gate-results.json` exit=0 而真实门禁 exit=1 时，宿主仍记 `tests.exit=1`）。
- **F08（P1，注册图纸严格验真）**：`resolve_declared_paths` 移除对未验真 `drawing_inputs.read_repo_drawing` 的回退，强制要求已验账本事件、活动图 pin 与 `ledger_view._registered_contract` 验真通过及任务存在，否则一律 `E_FIELD_OUT_OF_RANGE`。测试已覆盖空事件、缺任务、篡改机器块三类负例。
- **F09（P2，移除夹具豁免与重复/缺绑定硬拒）**：彻底移除 `_should_preserve_legacy_fixture`；`wrap_execute` 按 `(root, task, dispatch_id, run_id)` 拒绝重复注册，记录受管派工集合（有界 512）；受管派工缺少活动生产者绑定时 `_wrapped_run_review` 直接 `E_FIELD_OUT_OF_RANGE` 硬拒而不回退原评审。测试已覆盖。
- **F10（P2，预检前移至派工落账前）**：`supervisor_wake.py:384` 将 `wrapped = supervisor_bundle.wrap_execute(...)` 前移至 `write_inflight_meta` 与 `store.locked()` 落账之前；预检失败时零 `dispatch.requested` / `dispatch.started` / `inflight` 残留。测试已覆盖。
- **F11（P2，绝对路径 `arch_file`）**：`_collect_default_facts` 直接读取 `root / "arch" / "ARCH-0001.md"` 字节并传入 `root`，不依赖进程 `cwd`。测试已覆盖异目录 `chdir` 用例。
- **F12（P2，Git 与 FS 统一工作树表示 + 语义模式位检测）**：Git 模式改用 `git ls-files -s -z`（拒 `120000`/`160000`）+ `--others --exclude-standard -z` 读取实际工作树字节与语义模式位，消除 `autocrlf` 误报，并对纯模式位变更显式 `E_FIELD_OUT_OF_RANGE` 硬拒。测试已覆盖 `core.autocrlf=true` + `--chmod=+x`。
- **F13（P2，前置累计字节/数量预算与有界 Git 读取）**：增加 `MAX_TOTAL_BYTES`（64 MiB）、`MAX_DIFF_BYTES`（16 MiB）、`MAX_GIT_STDOUT_BYTES`（16 MiB）；扫描读取前、追加 diff 前及 `_git` 分块读取均前置扣减并拒绝超限。测试已覆盖。
- **F14（P2，生产路径 `start_dispatch → HostReview` 端到端覆盖）**：`test_bundle_is_built_from_real_changes` 通过真实 `supervisor_wake.start_dispatch → worker.execute_prepared → HostReview` 覆盖非法身份拒建包、默认宿主门禁执行、合法首轮落盘与重复投递拒绝。

## 特别说明（供复审知情，不影响严格评审）

移除 F09 的旧夹具豁免后，`tests/test_supervisor_wake.py`（不在 T01 写集内，未修改）的既有 `DirectDispatch` 夹具因三处历史不兼容（stub `ARCH-0001`、`DRW-0001` 声明 `src/thing.py` 而夹具改 `example.py`、`test_real_gate_failure_overrides_worker_exit_zero` 预置 `gate-fail`）出现失败；本轮不越界修改 `tests/test_supervisor_wake.py`，待复审确认本写集内实现无缺陷后将按规程写 `blocked.md` 向督导申请扩写集或裁决。请**严格按正常标准**审查本写集内三个文件，不放宽任何 P0/P1/P2 标准。

## 输出格式要求

1. 明确的 `verdict: pass` 或 `verdict: fail`（只要存在任何 P0/P1/P2 即为 `fail`）。
2. 逐级计数：`P0=N P1=N P2=N P3=N`。
3. 逐条列出仍存在的 finding（含 `id`、`severity`、`file:line`、问题与可执行修法），并简要确认 F01–F14 的关闭情况。
