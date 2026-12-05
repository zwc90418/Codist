# DRW-0047/T05 宿主复验与派工阻断（督导留痕，2026-11-29）

> 本文件由督导（agent）写，不是 worker 的 `report.md`。T05 已于 **2026-11-29 seq 1286 受理**（见 §五）；
> 这里保留完整的取证与阻断记录，供复核"受理是不是拿证据换来的"。

## 一、代码现状：三处夹具改动已在工作树

| 位置 | 内容 | 状态 |
|---|---|---|
| `tests/test_supervisor_wake.py:92-98` | `enable_host_review` 装的 runner 在跑 `review.main` 期间把 `channel_adapter.execute` 指向夹具适配器 | 在树 |
| `tests/test_supervisor_wake.py:137` | `publish_fake_review` 对缺 `read_only` 的请求按 `False` | 在树 |
| `tests/test_supervisor_wake.py:198-199` | 缺 `request_id` 时按 `log_dir.name` 派生 | 在树 |

与 `task.diff`（1800 B，2026-11-29 16:31）逐字一致；`src/` 零改动。

## 二、宿主复验（2026-11-29 19:1x，三绿）

| 门禁 | 结果 | 证据 |
|---|---|---|
| C-01 `-m unittest tests.test_supervisor_budget` | **15 tests OK，exit 0**（20.9 s），TEMP 用**系统临时目录**（仓外） | `run/host-verify/C-01-default-temp.out` |
| C-02 `-m unittest tests.test_supervisor_wake` | **30 tests OK，exit 0**（25.1 s） | `run/host-verify/C-02.out` |
| C-03 `codist.arch check arch/ARCH-0001.md --root . --json` | **exit 0**，`findings: []`（1 条 `W_ARCH_BUDGET_UNCALIBRATED` 警告） | `run/host-verify/C-03.out` |

## 三、前两轮 C-01 红的真因，以及一个必须撤回的"规避法"

**沙箱那半句是对的**：codex `workspace-write` 只放开 `--cd` 目录，用例往系统临时目录写 `agents.json` 会被拒，
于是 C-01 里两条配置用例假红。这是 `docs/M10-BACKLOG.md` D7。

**但 2026-11-29 傍晚写进 guidance §七 的规避法（`TEMP/TMP → run\tmp`）是错的，已撤回**。实测：

- `TEMP=run\tmp` 时 `tests.test_supervisor_budget` **挂死**：跑到 14 条 `... ok` 后卡在
  `SupervisorCli.test_unknown_subcommand_rejected`，faulthandler 栈（`run/host-verify/C-01-hang-stack.txt`）为
  `supervisor_wake.wait ← supervisor.main ← tests/test_supervisor_budget.py:289`；
- 原因：临时工程落在**仓内**，`agents_config.project_root` 往上找就找到真实仓，
  而 `supervisor.main(["wait"])` **不带 `--timeout-s` 时是无限等待**（`_parse_positive_int(None)` 返回 `None`）；
- 换回系统临时目录（仓外）后同一命令 20.9 s 全绿。

顺带记一个潜在坑：`tests/test_supervisor_budget.py:285-292` 仍按 M9 之前的契约把 `wait` 当"未实现"断言，
它只在 `project_root` 解析失败时才通过；一旦解析到真实仓就变成永久挂起而不是断言失败。两条都在
`docs/M10-BACKLOG.md` D12。

**结论**：T05 的代码是好的（三绿），此前"只是沙箱"的判断对、但规避方法写错了；沙箱内仍无法产出 C-01。

## 四、为什么没有再派一次

1. **没有重派通道**：`codist.worker run` 只认 `codist.next` 的 route。M9 一收口，`next` 变成
   `stage=drawing`（M10 出图），没有任何入口按「图纸 + 任务」重派 T05。实测起督导 300 s（pid 37812）：
   127 个 tick 全是 `supervisor.tick`，零决策、零唤醒包。
2. **沙箱内仍然过不了 C-01**：仓外临时目录不可写，仓内临时目录会挂死（见上）。要 worker 自己产出 C-01，
   得先给它的沙箱一个可写的仓外临时目录，或让 C-01 由宿主执行并落证据——两者都是工具改动，不属本任务。
3. **`task.blocked` 写不进这类原因**：`flow_model.BLOCKED_CODES` 的 8 条码全是业务阻塞，没有"无路可派"这一类。

因此本轮**没有**伪造 `dispatch.requested` / `review.received` / `task.accepted`。

## 五、受理（2026-11-29 19:18，seq 1286）

操作员当日授权手工收尾，按"宿主取 C-01 + 独立评审 + 受理"执行：

| 步骤 | 结果 |
|---|---|
| `task.completed` | **seq 1284**（理由写明宿主三绿与 dispatch 2 的沙箱失败原因） |
| `review.requested` | **seq 1285**（`codist.review request --type code --artifact dispatch/DRW-0047/T05/code-bundle.json`） |
| `code-bundle.json` 重建 | 1996 B，`tests.exit=0`、三条 gate 指向 `run/host-verify/` 的证据；`verify_bundle` 通过（原 bundle 记录 `tests.exit=1`，评审 preflight 因此拒绝，这是重建的唯一原因） |
| 独立评审 | `reviews/D-manual-20261129-host.json`（codex `gpt-6.2-astra`、只读；`review check` → `records: ok`；三透镜 arch/biz/break 全 `accepted`、findings 0） |
| `task.accepted` | **seq 1286**，`review_id=code-bundle`，理由绑报告 sha256 与宿主证据 |

评审把"宿主复验"如实写进了它的证据面（"C-01 和 C-02 的通过结论取自宿主复验，不将 worker 的 C-01 红灯改记为通过"）。

## 六、残留（进 M10）

- **D11 无重派通道**：`worker run` 只认 `codist.next` 的 route，已收口里程碑里的任务没有显式派工入口；这次靠人工收尾绕过去，不等于通道修好；
- **D12 沙箱临时目录**：worker 端仍产不出 C-01（仓外不可写、仓内挂死）；另 `supervisor wait` 无 `--timeout-s` 即无限等待，`test_unknown_subcommand_rejected` 的过期断言会把这种情况变成永久挂起；
- **DRW-0047/T01 不是遗留**：`task.skipped(kind=superseded, superseded_by=DRW-0047/T03)` **seq 1210**（操作员 `f01-spec-narrow` 授权）。此前按 `DRW-0047/T01` 字面搜对象 id 漏掉了它；
- **DRW-0047 已关图**：`drawing.closed` **seq 1287**（rev6，收口任务 T05，capability_ref `operator@2026-11-29:full-m9-close#DRW-0047`）；**DRW-0044 关不了**（收口任务 T01 是 skipped，`drawing.close` 只认 accepted），属规则缺口，记 `docs/M10-BACKLOG.md` E。
