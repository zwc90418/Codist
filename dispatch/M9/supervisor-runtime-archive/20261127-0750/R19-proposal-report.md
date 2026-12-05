STATUS: propose_pending
PROPOSE: repair

# DRW-0028/T01 R19 阻塞与修图/口径申请（Dispatch `D-020a8456bf8543d0b43c53b7b17b61ba` / Run `844aad34b1904fac9eeedb95bb8fdb37`）

## 结论

本轮在动源码前核对调用链与契约时发现 **2 处无法在 DRW-0028 rev5 T01 写集与硬规矩内自裁解决的阻塞缺口**（均集中在 §1「派工选组：秒级真探针，去掉冷却」；§2「评审作答样例」无阻塞，且 R17/R18 既有改动零触碰、原样保留）。按规矩提交 `propose(repair)`，已落盘 `run/workers/844aad34b1904fac9eeedb95bb8fdb37/terminal.json`（`terminal_state=propose_pending`），未改动任何源码、测试、图纸、账本、注册表或受审束。

---

## 阻塞一（硬冲突）：去冷却直接破坏已注册 `PRD-0001 rev40` 的 `AC-200/c4` 及 3 条既有测试

- **卡在哪个对象的哪条规则**：
  - `task_guidance.md` §1 要求在 `src/codist/worker.py` **删掉冷却过滤**（「选组永远从优先级最高的开始，不再读冷却记录」）。
  - `src/codist/worker.py:200-206, 238-242` 的 `_cooled_priorities` 是账本 `dispatch.ended.payload.excerpt.cooled_priority` 的**唯一消费者**；生产者是禁改文件 `src/codist/supervisor_wake.py:239`（静默 stall 回收后写入 `cooled_priority`）。
  - 既有测试 `tests/test_supervisor_wake.py` 有 **3 条用例**直接依赖该冷却过滤：
    1. `Stall.test_channel_switch`（L632–680，**即 `PRD-0001 rev40` 已注册验收用例 `AC-200/c4`**，见 `drawings/DRW-0025.md:437, 1453-1456`）；
    2. `Stall.test_soft_budget_pause_still_reclaims_and_cools_silent_channel`（L635–680）；
    3. `Stall.test_consecutive_stalls_persist_across_pause_and_restart`（L682–725）。
  - 上述 3 条用例均配置两个健康 `fake` 组（`priority=1, model="first"` 与 `priority=2, model="second"`），在 `first` stall 后除账本 `cooled_priority=1` 外无任何状态变化，随后调用 `worker.prepare` 并硬断言 `self.wake.active.run.group["model"] == "second"`（L673、L715）。
  - 若按 §1 删除 `_cooled_priorities`，`first`（优先级 1）必过探针并被再次选中，3 条既有测试必然失败（`AssertionError: 'first' != 'second'`）。
  - 同时：`prd/**` 与 `src/codist/supervisor_wake.py` 均在 `forbidden`；`tests/test_supervisor_wake.py` 不在 DRW-0028 rev5 T01 声明写集内；且 §4 明禁「删既有用例」。

## 阻塞二（写集与 400 行上限缺口）：真探针实现缺乏合层且有余量的目标模块

- **卡在哪个对象的哪条规则**：`ARCH-0001` 400 行文件上限（`file_lines: 400`）与 `R16` 变更理由边界。
- 当前 T01 声明写集内 `worker-runtime` 侧两文件余量极紧：
  - `src/codist/worker.py`：**386/400 行**（删除 `_cooled_priorities` 后仅余 22 行，且下游 T04 仍需在该文件 ≤400 行内纳入 `dispatch/briefs/**`）；
  - `src/codist/worker_prompt.py`：**384/400 行**（仅余 16 行，职责是提示词拼装与权威快照，不承担通道探针）。
- 仓库内已有专职探针模块 `src/codist/channel_probe.py`（`agent-channels` / `io` 层，当前 **145/400 行**，余量 255 行），但**不在** DRW-0028 rev5 T01 声明写集内。
- 真探针需要完整承接：最小只读探测请求、JSON 收据结构校验、终态（401/403、模型不存在、可执行文件缺失、通道明确拒绝）vs 瞬态（超时、5xx、空回、传输异常）分类、同组最多 3 次与 3s/10s 退避、180s 整轮墙钟上限、以及每组探测留证，约需 80–120 行，硬塞进 `worker.py`（余 22 行）会触碰 400 行上限或挤压 T04 余量。

## 需同轮一并拍板的 2 处接口细节（避免二次往返）

1. **离线夹具 / 非同步通道的探针口径**：
   - `tests/test_worker_entry.py:130-140` 用 `channel="fake"` 并 patch `channel_adapter.execute` 断言 `status.phase == EXECUTION` 及精确调用次数；`tests/test_worker_entry.py:360-417` 与 `tests/test_supervisor_wake.py:476-515` 测 `channel="dsh"` / `channel="local"`（`dsh` `execute` 只能异步建会话并返回 `TERMINAL_STATE_UNVERIFIABLE`，无同步 JSON 收据）。
   - 建议明确：真探针只对支持同步只读收据的实时 CLI 通道（`agy`、`codex`、`custom-cli`）发最小只读请求（覆盖短 `timeout_s`，不沿用 7200s 施工超时），`dsh`/`local` 保留既有可用性探测，`fake` 通过可注入的探针传输/钩子驱动离线用例（不误触发 `test_worker_entry` 的 `channel_adapter.execute` 执行期 mock）。
2. **探针留证落盘时机（避免撞 `supervisor_wake.start_dispatch:330`）**：
   - `supervisor_wake.py:330` 在 `worker.prepare()` 返回后调用 `run.run_dir.mkdir(parents=True, exist_ok=False)`，且 `test_worker_entry.py` 多处断言派发前失败时 `not run_dir.exists()`。
   - 建议确认：`worker.prepare()` 将探测记录（组顺序、每组尝试次数、失败分类、耗时）挂在 `PreparedRun`，由 `execute_prepared()` 在 `run_dir` 创建后写入 `run_dir/channel-probe.json`；若全部候选探针失败，则在抛 `WorkerError` 前写入 `run_dir/channel-probe.json`（此时不会进入 `start_dispatch`）。

---

## 可执行的下一步建议（请督导 / 操作员裁决）

- **方案 A（推荐：走完整去冷却 + 扩写集）**：
  1. 裁决 `AC-200/c4`（`tests/test_supervisor_wake.py` 3 条冷却切组用例）的处置口径：是由操作员授权改 PRD/改测（例如将 `Stall` 切组改为由首组探针失败驱动，而非读 `cooled_priority`），还是拆独立任务处理去冷却；
  2. 将 `src/codist/channel_probe.py`（以及若改测则含 `tests/test_supervisor_wake.py`）纳入声明写集；
  3. 重新派工后一并落地 §1（真探针）+ §2（`review_lenses.py` 合格作答样例，已在 400 行内确认可零放宽校验落地）。
- **方案 B（先解评审阻塞，真探针拆独立任务/图纸）**：
  1. 本轮先在 DRW-0028/T01 仅落地 §2（`src/codist/review_lenses.py` 合格作答样例 + `tests/test_review_lenses.py` 回归）完成 T01 收口；
  2. §1（派工真探针 + 去冷却 + `AC-200/c4` 同步修订）另起独立修复任务/图纸，统一处理 `channel_probe.py`、`worker.py`、`supervisor_wake.py` 与 `tests/test_supervisor_wake.py`。

## 本轮现场核对

- 工作树源码零改动（R17 路径词法折叠与 R18 中文斜杠修复原样保留）。
- 已验证既有 `tests.test_supervisor_wake.Stall`、`tests.test_worker_entry`、`tests.test_review_lenses` 37 例当前全部通过；`codist.arch check` `findings=[]`。
- 已落盘：`run/workers/844aad34b1904fac9eeedb95bb8fdb37/terminal.json`（`propose_pending`）。
