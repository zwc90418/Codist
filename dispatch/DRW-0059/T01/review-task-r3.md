# DRW-0059 / T01 自评审请求（第 3 轮，针对 astra-r2.md 的 R2-01..R2-14 复审）

**只读评审约束**：只读核查代码、图纸、PRD 与上轮发现；**禁止运行测试套件**、禁止改文件、禁止提交。

## 审查对象（严格写集）

1. `src/codist/supervisor_bundle.py`（新，`service` 层，实测 **399 行** ≤ 400）
2. `src/codist/supervisor_wake.py`（实测 **400 行**，仅 L10/L384/L393 三处薄挂接，净增 **0**）
3. `tests/test_supervisor_bundle.py`（新，类 `BundleProducer`，三方法 C-01..C-03）

参考契约（只读，未改动）：
- `drawings/DRW-0059.md`（T01，D-01..D-03，C-01..C-03，`must_not`，`done_when`）
- `prd/PRD-0001.md`（`REQ-203`、`AC-229`）
- `src/codist/code_bundle.py`、`src/codist/review_channel.py`、`src/codist/worker.py`
- 上两轮评审：`dispatch/DRW-0059/T01/astra-r1.md`、`dispatch/DRW-0059/T01/astra-r2.md`

## R2-01..R2-14 逐项闭环清单

| 编号 | 生产修法（`src/codist/supervisor_bundle.py`） | 离线测试覆盖（`tests/test_supervisor_bundle.py`） |
|---|---|---|
| **R2-01 (P1)** | `MAX_SCAN_FILES=200000`、`MAX_GIT_STDOUT_BYTES=32MiB`；`FileEntry` 保存 `(sha256, size, fs_mode, git_mode, blob_oid, raw)`；`_inspect_file` 边流式计算 `sha256` 边验 `sha1("blob <size>\0"+data) == index_oid`，干净跟踪文件 `raw=None`（0 原始字节内存）；`extract_real_changes` 传 `baseline_files` 跳过未改文件缓冲，仅对真实改动文件按 `_baseline_bytes` 懒取 `git cat-file blob` 并复核 `size+sha256`。 | C-01：用 `git fast-import` 造 **12,818** 跟踪文件真实 Git 仓并把 `MAX_TOTAL_BYTES` 压到 512B，断言基线捕获全部 12,818 文件且 `raw=0` 字节，改 1 文件后精确产出 1 文件 diff。 |
| **R2-02 (P1)** | 删除 `git ls-files --others --exclude-standard`；`_scan_worktree` 始终直接 `os.walk` 真实工作树并仅按宿主 `_is_excluded` 过滤，Git 模式只用 `git ls-files -s -z` 叠加 `(git_mode, blob_oid)`。 | C-01：Git 仓 `.gitignore` 忽略 `src/ignored_source.py` 和 `*.secret.py`，与已声明文件同时新增，断言两者均进入 `changed` 与 `code_facts["undeclared"]`。 |
| **R2-03 (P1)** | `_scan_worktree` 为 `os.walk` 传入 `onerror=_on_err`，非排除目录枚举失败立即抛 `E_FIELD_OUT_OF_RANGE`。 | C-01：分别在 `capture_baseline` 和 `producer.handle_request` 发布扫描期注入 `PermissionError`，断言均拒、无清单、0 次评审调用。 |
| **R2-04 (P1)** | `_install_host_review_hook` 同时包裹 `HostReview._process_request` / `_validate_request` / `_run_review`；`_validate_request` 准入通过时把首次读取的不可变 `raw` 摘要写入线程局部 `_TLS_ADMITTED.reqs`（`_process_request` 的 `finally` 清理）；`_wrapped_run` 仅弹出已准入对象，绝不再按路径重读 `review-request-<rd>.json`，缺失即 `E_FIELD_MISSING`。 | C-01：通过真实 `HostReview.process_request` 分别在准入后替换请求文件为请求 B、移除请求文件，断言回执与持久化准入记录均严格绑定原 `req_sha_A`（非 B/非空）；另测无准入直调 `_run_review` 返回 `E_FIELD_MISSING`。 |
| **R2-05 (P1)** | `BundleProducer.produce` 先调用 `extract_real_changes` 计算材料快照键 `_snap_key(diff, bindings)`，再执行宿主门禁；门禁返回后立即重扫并比对 `_snap_key`，变化即抛 `E_REVIEW_RECORD_STALE`；命中持久化准入记录时亦核对 `rec["snap_key"] == snap`，材料变化即拒。 | C-03：门禁返回 0 后立刻改写 `example.py`，断言 `E_REVIEW_RECORD_STALE`、无清单且无准入记录；已准入后改写源码再重放同 `req_sha`，断言拒绝 `E_REVIEW_RECORD_STALE`。 |
| **R2-06 (P1)** | `publish_bundle` 在调用 `_write_pinned_file(..., BUNDLE_FILENAME, ...)` **之前**校验 `built.diff_hash` 与 `{path: (sha256, bytes_len)}` 完全等于 `expected_materials`，清单替换成为最终提交点；随后经 `_read_pinned_file`（句柄回读）+ `code_bundle.verify_bundle` + 祖先链复核。 | C-03：无旧清单与有旧清单两种现场下在 `build_bundle` 内注入源码漂移，断言抛 `E_REVIEW_RECORD_STALE`、无旧清单时磁盘不存在清单（`verify_bundle` 报 `E_FIELD_MISSING`）、有旧清单时原清单字节未被替换（`verify_bundle` 报 `E_REVIEW_RECORD_STALE`）。 |
| **R2-07 (P1)** | `_pin_dir` 在 POSIX 逐级相对 `dir_fd` `os.open`/`os.mkdir` 并比对 `fstat(cfd)` 与 `stat(seg, dir_fd=dfd)`；Windows 校验 `lease.identity != ident` 不静默覆盖，记录全祖先 `chain`；写前/提交前/提交后/句柄回读前后均调用 `_verify_chain` 校验全部祖先与叶目录。 | C-03：模拟绑定期 `_lease_directory` 返回错位身份、祖先目录 `dispatch` 身份变化及 reparse link，断言均抛 `E_FIELD_OUT_OF_RANGE`。 |
| **R2-08 (P1)** | 首次准入建包成功后，在钉住的 `run/supervisor/bundle-admissions/adm-<hash>.json` 原子写入不可变准入记录（绑定 `task/dispatch_id/run_id/request_sha256/snap_key/at/code_facts`，no-clobber 冲突即 `E_REVIEW_RECORD_STALE`）。换新 `BundleProducer` 实例、推进时钟仍恢复原绑定。 | C-02 & C-01：全新 `BundleProducer` 实例 + 时钟推进 +2 天 + 反转 `declared` 顺序，断言重建清单逐字节相同、`sha256` 相同；重复投递仍被拒且评审调用次数保持 1。 |
| **R2-09 (P2)** | `_git` 使用 `stderr=subprocess.DEVNULL` + `threading.Timer` 覆盖子进程全生命周期，超时立即 `kill()` 并回收，抛 `E_INTERNAL`。 | C-02：用静默 `sleep(30)` 假进程 + `_GIT_TIMEOUT_S=0.15`，断言超时内终止并抛 `E_INTERNAL`。 |
| **R2-10 (P2)** | `_format_file_diff` 接收剩余 `budget`，纯新增超限与总行数超 `MAX_DIFF_LINES` 立即拒绝，流式遍历 `difflib.unified_diff` 逐块累加 `used > budget` 即刻中止。 | C-02：包装 `difflib.unified_diff` 计数，4000 行改动文件在 `budget=120` 下拉取 `<25` 行即中止并抛 `E_FIELD_OUT_OF_RANGE`；另测 `MAX_DIFF_LINES` 上限。 |
| **R2-11 (P2)** | `FileEntry` 分开保存 `fs_mode` 与 `git_mode`，`_mode_changed` 分别比对二者；`extract_real_changes` 在内容 diff 前检查 `_mode_changed`，拒绝任意语义模式变更（含模式+内容同改）。 | C-02：分开测试①仅索引 `--chmod=+x`②仅工作树执行位变化（POSIX 真实 `chmod` / Windows `_POSIX_EXEC+fstat`）③索引模式+内容同改，三例均报 `E_FIELD_OUT_OF_RANGE`。 |
| **R2-12 (P2)** | 移除 512 项淘汰缓存；改为持久化钉住 `run/supervisor/bundle-admissions/managed.jsonl` + 校验账本 `dispatch.requested`（损坏 fail-closed 返回受管）。 | C-01：注册 520 次代码派工跨过 512 边界，断言第 1 个派工 `D-b-0` 重复 `wrap_execute` 被拒且迟到 `_run_review` 被拒（`E_FIELD_OUT_OF_RANGE`，0 次评审调用）。 |
| **R2-13 (P2)** | `_verify_consumer_report` 在调用 `code_bundle.verify_bundle` 前严格校验 `input.artifact`（Mapping 及 `kind/id/path/sha256` 字符串、`bytes_len` 非 bool int）与 `input.materials`（str->str Mapping），异常一律 `E_REVIEW_RECORD_STALE`。 | C-03：覆盖缺 `artifact`、非映射 `artifact`、缺 `materials` 及篡改 sha 四例，断言均抛 `E_REVIEW_RECORD_STALE`（无 `KeyError`/`AttributeError`）。 |
| **R2-14 (P2)** | `_collect_default_facts` 走真实 `arch_clock.check_seal` + `arch_register` + `process_tree.run_registered_gate`。 | C-01：`start_dispatch -> worker.execute_prepared -> HostReview` 注入真实可验真 `ARCH-0001.md` + `src/codist/clock.py` + `prd/REGISTRY.json`（0 个 `arch_clock`/`arch_register` mock），断言 `arch_check.exit==0`、`tests.exit==0`，随后换新实例 + 时钟推进 +2 天重建，断言清单字节、sha256 与评审次数=1 全一致。 |

## 本轮自证结果（刚跑完）

- `py -X utf8 -m unittest tests.test_supervisor_bundle.BundleProducer.test_bundle_is_built_from_real_changes` → **exit 0** (19.5s)
- `py -X utf8 -m unittest tests.test_supervisor_bundle.BundleProducer.test_same_request_replays_identical_bytes` → **exit 0** (1.4s)
- `py -X utf8 -m unittest tests.test_supervisor_bundle.BundleProducer.test_changed_material_invalidates_old_bundle` → **exit 0** (0.5s)
- `py -X utf8 -m unittest tests.test_code_bundle` → **exit 0** (5/5)
- `py -X utf8 -m unittest tests.test_review_bridge` → **exit 0** (28/28)
- `$env:PYTHONPATH='src'; py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` → **exit 0**
- 行数：`src/codist/supervisor_wake.py` = **400**（净增 0），`src/codist/supervisor_bundle.py` = **399**（≤ 400）
- `git diff --check -- src/codist/supervisor_bundle.py src/codist/supervisor_wake.py tests/test_supervisor_bundle.py` → **exit 0**
- 注：`tests.test_supervisor_wake`（不在 T01 写集内）因旧 `DirectDispatch` 夹具仍使用 pre-REQ-203 最小桩 ARCH 与自造清单而失败 27/30（`WakePacket`/`PushDelivery`/`DshIsolation`/`Stall` 全绿），待本写集评审通过后将按硬规矩写 `blocked.md` 向督导 `propose` 申请扩写集或裁定，本轮未改动写集外文件。

## 请按固定格式输出

首行 `verdict: pass` 或 `verdict: fail`，次行 `P0=<n> P1=<n> P2=<n> P3=<n>`，随后逐条给出（如有）`ID｜级别｜文件:行号｜问题与最小修法`，最后附 R2-01..R2-14 逐项闭环表。
