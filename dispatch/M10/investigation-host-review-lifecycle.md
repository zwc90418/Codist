Role check: this is a read-only investigation, so I'm treating myself as a reviewer. First I'll run the role preflight (`codist.next`, which is read-only), then look at the code and the run logs.
Now let's look at how `_execute` uses the bridge as a context manager. That decides when `close()` fires.
The timeline already points to a race. Next I'll read the worker's terminal.json, report.md, and the tail of stream.log to see why the worker ended without waiting for the review result.
The request in the run directory was forwarded to the task directory within 423 ms, with identical bytes, so this looks like automated forwarding. Next I'll find the forwarder.
# HostReview "host review session closed" 调查

**结论：** 这不是瞬断，也不是模型、额度、宿主或 app-server 的问题。失败是确定性的：worker 会话比宿主评审先结束，worker.py 里的 `with bridge` 随之退出，`HostReview.close()` 把正在跑的评审子进程杀掉，回执就记成 aborted。五次 T05 记录完全对得上：三次成功的派工书都写了"有界等待"，两次失败的都没写。**GO 再派一次正式收尾**，前提是派工书写入不短于 900 秒的有界等待；不需要先修生命周期代码。

按你的要求，本轮全程只读，没有写任何文件（包括 /plan 要求的计划文件），也没做仓外动态复现，静态证据加时序已经够判定。

## 1. 精确抛出点与时序

**抛出点：** `review_channel.py:1359`。只有 `aborted=True` 时才写这条回执。`aborted` 的唯一来源是评审进行中 `self._stop` 被置位（1245/1267 行，1272 行补判），而 `_stop` 只由 `close()` 置位（1135–1140 行，经 `__exit__` 1143 行调用）。

**谁调用了 close：** `worker.py:162` 的 `with ThreadPoolExecutor(...) as pool, (bridge or suppress())`。worker 的通道进程（codex）一结束，adapter 的 future 完成，bridge 的 `__exit__` 就触发。

**D-5edc / run 5b9f 实测时序（UTC）：**

| 时刻 | 事件 | 证据 |
|---|---|---|
| 08:08:34.105 | worker 在运行目录写 review-request-1 | 运行目录文件 mtime；stream.log 第 91–92 行 |
| 08:08:34.528 | 同字节出现在 `dispatch/DRW-0059/T05/`（仓外转发，间隔 423 ms） | 两份哈希都是 bd5106… |
| 08:08:34.566 | HostReview 受理，round claim 生效 | 回执 `at`；`supervisor_bundle.py:370` |
| 08:10:15–08:10:24 | 宿主产出 task.diff 和 code-bundle.json，正式评审子进程开始 | 文件 mtime |
| 08:10:19 | worker 只查了一次回执，没查到绑定本次的，就写了 propose_pending 的 terminal | report.md 原文："截至收尾尚无…回执" |
| 08:10:36.96 | codex stdout 最后一次写入，worker 退出 | stdout.log mtime |
| 08:10:57.883 | 写出 aborted 回执，`exit_code=1`，`runner_exited=true` | review-result-1.json |
| 08:10:57.930 | worker 进入 FINALIZING 阶段 | status.json；`worker.py:392` |

- 回执比 FINALIZING 早 47 ms，说明它就是在 `with` 退出时由 `close()` 同步写出的。
- `exit_code=1` 与 `process_tree.py` 取消路径的 `TerminateJobObject(job, 1)` 一致。
- **排除项：**
  - 模型和额度：`channel-probes.jsonl` 最后一条在 12-04 22:39，全部 ok。
  - stdin：评审子进程本来就喂空 stdin。
  - sandbox/ACL：没有任何拒绝记录。
  - 宿主进程退出：GUI 没动过。
  - `thread_unload_delay_secs`：仓内没有检索到这个键。而且评审子进程是被 codist 自己的 job object 杀掉的，app-server 卸载线程没机会参与。
- 定性为 **orchestrator 取消**：worker 退出，然后 bridge 关闭。

## 2. 为什么重试有时成功

规律是：评审在 worker 退出前写完回执就成功，否则失败。成败完全由派工书措辞决定：

| 派工 | 派工书里有没有有界等待 | 请求后 worker 存活 | 评审需要 | 结果 |
|---|---|---|---|---|
| D-5612 | 有 | 约 633 s | 约 279 s | 成功 |
| D-1d29 | 有（15 分钟，每 10 秒查） | 约 343 s | 约 299 s | 成功 |
| D-d6c5 | 有 | 约 328 s（轮询到第 311 s 看到回执） | 约 304 s | 成功，报告 f5f0f87b… |
| D-d3e7 | 没有（"外部转发…无论…都 propose_pending"） | 约 84 s | — | aborted |
| D-5edc | 没有（同上） | 约 123 s | — | aborted |

与冷恢复、round claim、app-server 都没有关系。失败的 prompt 里，系统模板第 2 步明明写着 "wait for review-result"，但派工书第 41–42 行优先级更高，覆盖掉了等待语义，worker 照派工书执行了。

## 3. 定性与安全风险

- **主因：** orchestrator 使用方式问题，修复轮派工书漏写有界等待。
- **次因：** codist 设计缺口（P2/P3），不是缺陷级：
  - bridge 生命周期绑定在 worker 通道进程上，worker 退出时还有评审在跑也没有保护。
  - 回执文案 "host review session closed" 没说明是 worker 先退出了，容易误诊。
  - 被杀的评审进程的 stdout/stderr 写在 TemporaryDirectory 里，函数返回即删除，没有留下诊断证据（R8）。
- **没有 P0/P1：**
  - **误放行：** aborted 回执是 `ok=false`。两次失败的 `reviews/` 下都没有报告，`review-runs/` 也没有候选件，`done.json` 的 `report_path` 为 null。
  - **重复评审：** claim 在 `orig_run` 之前持久化（370 行），完成登记只在成功路径做（374 行）。同一派工再投第 1 轮会被判 duplicate。被取消的评审进程整棵被 job object 杀掉，`runner_exited=true`。
  - **回执错绑：** 回执按 dispatch/run/request_sha256 三重绑定，worker 也正确识别出"现有回执绑定上一派工"。
- **P3 注意事项：** 任务目录里的 `review-result-1.json`、`code-bundle.json`、`task.diff` 是谁最后写谁算数。现在这几份是 D-5edc 的 aborted 回执和 3 文件视图，不是 5 文件累计视图。D-d6c5 的正式凭据只在 `reviews/D-d6c5….json`（f5f0f87b）、`review-runs/D-d6c5…/1` 和宿主 claim 完成记录里。验收不能读任务目录里的这几份。

## 4. 不改生产代码的规避方案

有，只改派工书和编排，不碰 `review_channel.py` 和 `worker.py`：

1. **派工书必须写有界等待：** 写完请求后，等待绑定本次 dispatch_id、run_id、request_sha256 的回执（或 `.rejected.json`）出现，**上限不少于 1020 秒**（宿主硬超时 `MAX_WALL_S=900` 再加余量，确保宿主先出 timed_out），每 10 秒查一次。回执出现后才能写 report 或 terminal。修复轮即使结论固定是 propose_pending，也要**先等回执再写**。codex 通道 `timeout_s=7200`，等得起。
2. **转发时机：** worker 存活期间立即原样转发（现在 0.4 s 没问题）。worker 已经写了 terminal 才转发的，一律不转。
3. **不在评审途中取消：** 任务目录里有请求、还没有绑定回执时，不要 cancel 或 kill worker。督导结束回合，等 `done.json` 通知。
4. **受管重试边界：** 只有能证明"worker 先退出"时才允许改派工书重派，**最多 1 次**。证据是回执时刻不晚于 worker 的 stdout 结束时刻加 FINALIZING 时刻。出现以下任一情况就停，转生命周期修复：worker 存活期间出现 aborted、出现 timed_out、或修正后的派工书仍然 aborted。

**如果将来要改代码：** 不归 T05，T05 的 `must_not` 明确禁止改 review*/worker.py。应当在 REQ-182 宿主评审桥的归属里另开任务，最小方案按风险从低到高：

- **C：** 派工书或模板校验，含自审步骤时必须写有界等待且不少于 MAX_WALL_S。
- **B：** aborted 回执区分 `reason=worker_exited`，并截存评审子进程的 stderr 尾部。
- **A：** worker 退出时，如果还有评审在跑，`close()` 前最多再等剩余的硬超时。A 会改变生命周期语义，需要单独评审。

另外，"worker 在会话内有界轮询"与总纲 §8 "不把回合挂在等上"字面上有冲突（模板 REQ-182 要求 worker 等），建议督导记进 `docs/TODO.md`。

## 5. Go/No-go 与下一步

- **GO：** 现在可以再派一次正式收尾，前提有三个：
  - 派工书写入第 4 节第 1 条的有界等待（不少于 1020 s）；
  - 按当前五文件字节重新发布累计包，不沿用任务目录里的 code-bundle.json；
  - 验收绑定 `reviews/<新dispatch>.json` 和宿主 claim 完成记录。
- **NO-GO：** 不要沿用 D-d3e7、D-5edc 的派工书措辞重派，评审约 280–305 s，worker 收尾只要 84–123 s，必然再次 aborted。
- **不建议无限重试：** 按第 4 节第 4 条，最多 1 次；再失败就转生命周期修复（另开任务，方案 C 加 B）。
