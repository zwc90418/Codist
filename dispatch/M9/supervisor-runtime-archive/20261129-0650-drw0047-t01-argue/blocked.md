STATUS: blocked

# DRW-0047/T01 施工阻断报告（Round 1 基线评审 F-01 与既有断言直接冲突，按合同停机申请 `propose(repair)`）

- **Dispatch ID**: `D-3f2b6e7feee54935b9455426469d076a`
- **Run ID**: `8cc9335b9ce640808241ddee7c2528a9`
- **Terminal State**: `propose_pending`（已落盘 `run/workers/8cc9335b9ce640808241ddee7c2528a9/terminal.json`）
- **Round 1 Baseline 评审报告**: `reviews/D-3f2b6e7feee54935b9455426469d076a.json`（SHA-256 `b3f8c2624a6354774cfe530c23ee8c2b43ca9be3050b4b7e15a1f323b1e6abf2`，结论 `fail`，2 P1 / 3 P2 / 1 P3）
- **Proposal**: `propose(repair)` — 修订 `drawings/DRW-0047.md` 中 `T01/X-03` 口径以解除与既有预置测试断言 `tests/test_review_bridge.py:2867-2919` 的不可并存冲突；其余全部 5 条非冲突发现（F-02…F-06）均已完成最小修复并通过全门禁与只读回归验证，修图后下一轮基线评审即可直接收口。

## 一、阻塞原因（卡在哪个对象的哪条规则）

- **阻塞对象**：`reviews/D-3f2b6e7feee54935b9455426469d076a.json` 的 **F-01（P1，`BIZ_AC_MISMATCH`）**、`drawings/DRW-0047.md:394`（`T01/X-03`）、`drawings/DRW-0047.md:417`（`must_not`）与预置既有测试 `tests/test_review_bridge.py:2867-2919`（`F-02_inproc_hard_timeout_and_close`）。
- **冲突事实（连续两轮独立基线评审均命中同一二难）**：
  1. **图纸 `DRW-0047/T01` `X-03`（`drawings/DRW-0047.md:394`）字面要求**：
     > 「硬超时/关闭先向 inprocess runner 传取消信号并确认退出（join 或等确认），之后才返回终态；超时后无残留 runner 线程。」
     本轮基线评审 **F-01（P1）** 据此判定：「有限时 join 后，即使 `th.is_alive()` 仍为真，调用方也发布 `timed_out`。图纸 DRW-0047 第 394 行明确要求先确认退出。」
  2. **既有断言与不可删改规则（`drawings/DRW-0047.md:417` + `tests/test_review_bridge.py:2867-2919`）**：
     - `must_not` 禁止删除或弱化既有断言，且不允许 worker 修改图纸。
     - DRW-0047 之前的既有测试 `F-02_inproc_hard_timeout_and_close` 传入无取消接口的双参数 Python 闭包 `stuck_to_runner(argv, cwd)` / `stuck_close_runner(argv, cwd)`，线程内部阻塞在 `release_to.wait(timeout=10.0)` / `release_cl.wait(timeout=10.0)`，且 `release_*.set()` 仅写在 `finally:` 块中、位于断言**之后**：
       - `tests/test_review_bridge.py:2892-2895` 断言 `t_to.join(timeout=3.0)` 内必须返回（`"in-process runner hard timeout must not wait for hung runner"`），且回执必须为 `(False, "timed_out", "timeout")`；
       - `tests/test_review_bridge.py:2916-2917` 断言 `t_cl.join(timeout=3.0)` 内 `close()` 必须返回（`"close() must not hang waiting on a blocked in-process runner"`）。
  3. **上一轮基线评审已验证相反方向同样不可行**：
     - `reviews/D-59e04c48c1c346d08bdc23706004bc15.json` F-01（P1）在协作式 runner 使用无期限 `th.join()`、旧双参 runner 使用 `th.join(0.5)` 时同样拒收，并明确指出：「无取消接口时只调用 `th.join(0.5)`，不检查 `is_alive` 就清除控制器并返回；有接口时调用无期限 `th.join()`。扩大等待时间不能同时满足这两项合同。」
  4. **CPython 线程语义下无解**：
     - 本地闭包捕获 `threading.Event` 无法跨进程运行；CPython 无法在不破坏解释器/GIL 状态的前提下强杀阻塞在 C 级 `Event.wait(10.0)` 的线程。因此 `t <= 3.0s` 时 `th.is_alive()` 必然为 `True`：
       - 若等待线程退出（10s），既有断言 `2893`/`2917` 必挂；
       - 若不返回 `timed_out`，既有断言 `2895` 必挂；
       - 若在有界 join 后返回 `timed_out`（当前实现，并带 `runner_exited` 显式字段与取消围栏），则被评审按 `DRW-0047:394` 字面口径判 P1 F-01 拒收。
- **依任务指引第 4 条停机**：「若发现与既有断言冲突，停下写清卡点」，不继续空耗 Round 2 delta 评审，不创建 `report.md`。

## 二、本轮已完成的 5 条非冲突发现修复（F-02…F-06 全部修完并验绿）

在保留全部既有断言零删减/零弱化的前提下，已对本轮基线评审 `reviews/D-3f2b6e7feee54935b9455426469d076a.json` 中 5 条无冲突发现完成最小修复：

1. **F-02（P1，`BIZ_WIRING_STRICT_PARSE_MISSING`）**：
   - `src/codist/review_channel.py`：`HostReview.__init__` 缓存宿主配置的允许评审组集合 `self._allowed_groups`（`(channel, provider, model)`）；`_probe_config_sha` 校验 `rubric.run_channel.probe.actual_group` 的 `(kind, provider, model)` 必须命中宿主配置允许组，阻断未配置模型借正确 `config_sha256` 骗过 `completed`。
   - `tests/test_review_bridge.py`：`_valid_stub_report` 改为读取 `agents.json` 中实际配置的组字段；在 `test_missing_rubric_not_completed` 新增 `unconfigured_model_in_rubric` 回归用例。
2. **F-03（P2，`BIZ_AC_MISMATCH`）**：
   - `tests/test_review_bridge.py`：`test_missing_rubric_not_completed` 新增阳性对照（绑定真实 `code-bundle.json` 与配置组的完整报告拿到 `completed`），`missing_top_rubric` / `empty_rubric_no_probe` / `wrong_artifact_sha256` / `wrong_round_in_lenses` / `unconfigured_model_in_rubric` 全部基于同一份可完成的绑定报告单字段变异，彻底隔离每项拒绝原因。
3. **F-04（P2，R21，`ARCH_DUPLICATE_TRUTH`）**：
   - `src/codist/review_channel.py`：`_snapshot_code_dir` 抽取共享流式限额读取 `_drain`；即使 `subprocess.run` 被透传包装（`subprocess.run is not _ORIG_SUBPROC_RUN`），也经 `os.pipe()` + `_drain` 边收边计数并在越限时立刻断管停止生产者（同时保持既有 `fake_git` 返回 `CompletedProcess(..., bytes)` 兼容）。
   - `tests/test_review_bridge.py`：`test_archive_limit_aborts_producer` 新增透传包装 `subprocess.run` 越限即中止回归用例。
4. **F-05（P2，`BIZ_AC_MISMATCH`）**：
   - `src/codist/review_channel.py`：`_run_review` 中 `_cancel_inproc` 用 `cancel_lock` 保证最多触发一次，并将方法式 `runner.cancel()` 放入守护线程异步执行，避免阻塞型 `cancel()` 卡死超时或 `close()` 路径、无法到达有界 join 与发回执。
   - `tests/test_review_bridge.py`：`test_timeout_cancels_runner` 新增 Part 4，覆盖协作式方法型 `.cancel()` 正常退出（`runner_exited=True`）及卡死型 `.cancel()` 不阻断终态且跨超时/`close()` 只调用一次。
5. **F-06（P3，`BREAK_API_CHANGED`）**：
   - `src/codist/review_channel.py`：`_run_review` 返回类型注解修正为 8 元组 `tuple[int | None, str, str, bool, bool, str, str, bool]`，与实现和调用方解包一致。

## 三、门禁、先红后绿与规模核对（修复 F-02…F-06 后全绿）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---:|---|---|
| C-01 | red | `{python} -m unittest tests.test_review_bridge` | 1 | run/C-01.out | bf7c00e0c976abbec270c24c22d56275616f0a86c2129e6dc45f347d786d8e27 |
| C-02 | green | `{python} -m unittest tests.test_review_bridge` | 0 | run/workers/8cc9335b9ce640808241ddee7c2528a9/02-C-02.out | 237c795a70c0b28df94b155e5d9bcbb13e404dc9d69e725d59ea34663c39f3f3 |
| C-03 | green | `{python} -m unittest tests.test_review_bridge` | 0 | run/workers/8cc9335b9ce640808241ddee7c2528a9/03-C-03.out | cdd55bebc506df3ecff6ccf9884d3656bf1a0940b0d24ee9cdc4393ef265d74a |
| C-04 | green | `{python} -m unittest tests.test_review_bridge` | 0 | run/workers/8cc9335b9ce640808241ddee7c2528a9/04-C-04.out | 89e3a6062a7def7ab27e182cff61a7442ca1dfa8cb06b2c81ec2ddc785d8484a |
| C-05 | green | `{python} -m codist.arch check arch/ARCH-0001.md --root . --json` | 0 | run/workers/8cc9335b9ce640808241ddee7c2528a9/05-C-05.out | 4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2 |

- **先红后绿**：沿用既有红证 `dispatch/DRW-0047/T01/run/C-01.out`（与 `run/workers/8cc9335b9ce640808241ddee7c2528a9/01-C-01.out` 逐字节与 mtime 一致，早于实现文件改动）。
- **只读回归跑道**：`tests.test_review_channel` 与 `tests.test_m6_review` 零改动 107/107 全绿（`run/workers/8cc9335b9ce640808241ddee7c2528a9/06-regressions.out`，SHA-256 `a78a0a218fc98e3fb431a0036bde104408279f54fe29e3d5aae955aee17ac1a`）。
- **规模与架构门**：`src/codist/review_channel.py` **1402 / 1415 行**（较 DRW-0047 前 1411 行净减 9 行）；`codist.arch check` `findings: []`；`worker_receipt.gate_receipts` 5/5 校验通过。
- **差异与制品束**：`dispatch/DRW-0047/T01/task.diff`（SHA-256 `355bb3195b7d97af70f3d4f218f1b46f16313582374e809681bcbb68da01b45c`，107629 B）已基于 DRW-0047 前精确基线重新生成，完整包含 `src/codist/review_channel.py` 与 `tests/test_review_bridge.py` 两个文件的补丁；`dispatch/DRW-0047/T01/code-bundle.json`（SHA-256 `1d279a2aac97f84ead48b8ace1a6ccc64fdd3f21d801d97c7ea2cee42dd97c01`）已通过 `code_bundle.verify_bundle`。
- **写集与纪律**：仅修改 `src/codist/review_channel.py`、`tests/test_review_bridge.py` 及本任务/本轮运行目录产物；未触碰任何禁写路径；未执行 Git 写操作；未创建 `report.md`；未启用宿主 Goal / 自循环。

## 四、建议下一步（可执行）

- **`propose(repair)`（amend `DRW-0047` rev1 → rev2）**：
  - 将 `T01/X-03`（`drawings/DRW-0047.md:394`）明确为可执行口径：
    1. 对支持并响应取消信号的协作式 in-process runner（`cancel` 参数或 `.cancel()` 方法），硬超时/关闭须发送取消信号并确认线程已退出（`runner_exited=True`，无残留线程）后返回终态；
    2. 对既有 2 参数无取消接口或不响应取消信号的挂死 in-process Python 线程（CPython 不可强杀），须在有界宽限 join 后按时返回 `timed_out`/`aborted`（满足既有 `tests/test_review_bridge.py:2867-2919`）、显式标记 `runner_exited=False` 并启用取消围栏阻断后续通道调用与报告发布。
  - 完成 amend 与激活后，直接发起新一轮基线评审即可（F-02…F-06 均已修完验绿，代码无需再改）。
