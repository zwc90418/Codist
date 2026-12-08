STATUS: blocked

# DRW-0064/T01 · propose(repair)

派工 D-66b48e1e9af243e5be14454079b8cb1b，运行 7f9b7da163f242ee917179a89dc6e154。

T01 的注册写集与 REQ-210 / AC-236 的交付范围不一致。建议督导走修图流程补齐范围，再派工。

1. **C-04 时间比较所有权缺口。** `src/codist/supervisor_wake.py:138,189,198` 从 `dispatch.started` 账本事件取 `at`，交给 `supervisor_budget.py:328,334`，最终由 `worker_budget.py:12,17` 解析并与注入时钟比较。用合成事件验证了 60 秒边界，10:00:59 返回 False，10:01:00 返回 True。这条链比较的是账本 ISO 时间与时钟。T01 的 50 条 `declarations.writes` 未列 `worker_budget.py`。建议把该模块纳入 T01，保留现有预算行为，并把该生产调用链加入 C-04 正例。
2. **生效后生命周期补记的写链缺口。** `dispatch/M9/ledger_task_event.py:47` 要求 `--at`，第 74、92 行把它透传给 `Ledger.append`。`dispatch/M10/HANDOFF-SUPERVISOR-r2.md:70,78,79` 使用该入口办理受理和激活。在 REQ-210 生效后，该脚本无法以现有参数写入。它在 T01 禁写的 `dispatch/**`，且续作 T02 依赖 T01 已受理。建议为 T01 精确授权该脚本的迁移，或由督导确认替代入口与退役时间。迁移应保留生效前兼容性。
3. **关联接缝。** 派工调查已列 `review_debt.py:1613`，该写者透传 `at`，文件未进 T01 写集。修图时请核定是否由 `review.py` 统一通过同锁写入，或补授权迁移债务事务入口。保留其账本与债表的恢复绑定。

`codist.next --json` 确认目标为 DRW-0064/T01，`codist.rules check` 和 `codist.doctor --skills` 通过。只读探针输出位于 `run/workers/7f9b7da163f242ee917179a89dc6e154/scope-audit.out`，退出码 0，SHA-256 `0aca768eafc60dae315cb9d17a6914a3c1f36d28955bbc6e2184959cb6b6f39c`。

写集问题在施工前核实。C-01–C-08 均未运行，未发起宿主评审。未改产品代码、账本、注册表、注册确认或当前任务，也未执行 Git 写操作。按派工的阻塞分支提交本记录和 `terminal.json`。

## rev2 续派阻塞记录

派工 `D-89916c3131be4d83b1b846bd9298bd4b`，运行 `4d559a57f1844a149b1c62eb43b77269`。

**propose(repair)**。DRW-0064 rev2 同时要求迁移 `dispatch/M9/ledger_task_event.py` 并禁止修改该文件。T01 写集在 `drawings/DRW-0064.md:424` 声明该路径，`modified` 在第 632 行再声明一次。第 76 行的 `dispatch/**` 和第 346 行 T01 的 `must_not` 仍覆盖该路径。派工书第 50 行的例外没有进入注册图纸的范围校验。

- `python -X utf8 -m codist.next --json` 退出 0，确认当前路由为 `dispatch`、`code`、`build`、`DRW-0064/T01`。`python -X utf8 -m codist.rules check` 退出 0。
- 只读解析 DRW-0064 rev2 后，`ownership.is_forbidden` 确认 helper 命中 `dispatch/**`。`ownership.declaration_issues` 对该路径返回 `E_SCOPE_DECL_INVALID`，`ownership.judge_file` 对该路径返回 `E_SCOPE_DRIFT`，详见 `src/codist/ownership.py:877` 与 `src/codist/ownership.py:1067`。
- C-08 要求验证 helper 的生效前兼容、生效后显式 `at` 零追加、锁内盖章和 dry-run 零写入。请督导通过正式修图流程，使该路径的写入声明与禁写规则一致，并在续派前用同一范围校验器验证。保留 AC-236 与 C-01–C-08。

本轮停在施工前。C-01–C-08 未运行，未生成门禁成绩或发起宿主评审。未修改产品代码、账本、注册表、注册确认或当前任务，未执行 Git 写操作。使用本次运行的 `terminal.json` 提交 `propose_pending`。

## rev3 续派阻断记录

派工 `D-c575d53a4c594ddda81d6407d7922e0a`，运行 `68d09bc1d52a400b892995393803be04`。

**propose(continue)**。请督导修复本轮启动器注入的仓外临时目录写权限，通过 `python -X utf8 -m codist.doctor --preflight worker` 后，按 DRW-0064 rev3 重派 T01。

`codist.next --json` 确认目标 DRW-0064/T01，`codist.rules check` 退出 0。新 helper 路径为 `scripts/ledger_task_event.py`。本轮停在 C-01 前的离线测试环境检查。Python 3.12.9 在 `TEMP/TMP/TMPDIR` 指向的现有目录独占创建文件时收到 `PermissionError`（errno 13）。解释器回退到仓内后，创建测试账本目录和清理均收到 `WinError 5`。`codist.doctor._temp_check` 在 5 秒诊断时限内未返回。相关检查见 `src/codist/doctor.py:73`、`src/codist/doctor.py:344`、`src/codist/channel_adapter.py:31`，现有 C-08 测试使用 `tests/test_m10_rituals.py:26` 的 `TemporaryDirectory`。

探针输出为 `run/workers/68d09bc1d52a400b892995393803be04/preflight-temp.out`，SHA-256 `d2a438ecbdda615b72de00ccd7971637a676cb2c37450bada5ca23aa364eadc8`。两次回退探针留下的 `tmpud9tgjbq` 和 `tmpk9vv8lja` 因同一权限错误未能清理。

C-01–C-08 均未运行，未生成门禁成绩、交付收据或宿主评审请求。无产品代码、账本、注册表、注册确认或当前任务写入，无 Git 写操作。

## rev3 本轮恢复判据冲突

派工 `D-8613617c4c8e4aecb98e1b9fe66c3381`，运行 `0e2d20cd78714c0398b052f5f81c33d9`。

**propose(repair)**。请督导裁定 DRW-0064 rev3 的 C-06 兼容口径，授权将直接依赖旧时间行为的断言迁移为同一夹具上的两个观测点。较早观测点验证未来事实整段不可见，较晚观测点验证原有裸短标识绑定、终态因果、信封和裁决。保留 AC-236、C-01–C-08 的命令和退出码，以及其余恢复回归。

- D-03 要求 `commit_time <= observed_at`。C-06 包含的 `tests/test_supervisor_recovery_projection.py:69–72` 用 `12:00:00Z` 观测，要求同一调用返回 `12:00:03Z`。`tests/test_supervisor_resume.py:741` 对公开兼容入口还有一个要求返回观测时刻后一小时的断言。
- AC-236/c2–c4 要求连续可见前缀。C-06 包含的 `tests/test_supervisor_resume.py:742` 则用未来第一条、等于观测时刻的第二条构成逆序输入，并断言只返回第二条。新口径在该观测点的可见前缀为空。
- 两个旧用例在现有实现上通过。隔离探针仅在进程内限制 `commit_time`，复现第 70 行断言失败，并用同构带 seq 夹具实测旧可见性返回 `[2]`、新前缀返回 `[]`。探针退出 0，输出 `run/workers/0e2d20cd78714c0398b052f5f81c33d9/recovery-contract-conflict.out`，SHA-256 `c6392d769bf594e10c8f8e5c996cf16acebef831969d30b963881b6f63085edb`。

`codist.next --json` 与 `codist.rules check` 均退出 0。仓外 TEMP 写入探针通过。本轮证据使用派工指定解释器执行，命令为 `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_writer_stamps_monotonic_time`。

| 门禁 | 退出码 | 原始输出 | SHA-256 |
|---|---:|---|---|
| C-01 red | 1 | `run/C-01-unittest.out` | `fcf8da1c0ef3dc6821e5c416dc1496455ca58d0805aa84c671a4d17e86fbf232` |
| C-02 写者草稿探针 | 0 | `run/C-02-unittest.out` | `2f983e0f4b81c919fc684d72f65cd78141de0fccbb7ecaec8227af33ed0e5db1` |

C-01 失败于过期授权仍可追加的断言。C-02 只验证了未交付的写者草稿。为避免在共享工作区留下部分生效的写链，本轮撤回了自己的产品和测试草稿。C-03–C-08 未执行完整门禁，未生成完整门禁清单、交付收据、`report.md` 或自审请求。未写账本、注册表、注册确认、当前任务或 Git。终态按本轮派工发布为 `propose_pending`。


## rev3 第四次续派阻断记录

派工 `D-7ee83c56c2ea43f082dadc65418490c8`，运行 `04aa8d1ccdf841daa9db80f9a9ba99af`。

**propose(fix-only)**。请督导把 r4 的双观测点裁定明确扩至 C-06 中仍要求跨过未来事件才可成功裁决的用例，以及仍要求 `commit_time` 越过观测点的同类断言。沿用 rev3 写集和 C-06 原命令，保留所有用例、绑定、因果、信封、授权与 CAS 检查。较早时点应证明后缀不可见、暂缓裁决且零追加。较晚时点应在同一夹具核对请求绑定、原有裁决结果和后续派工。重开闭图用例应在较晚时点继续核验 reopen 的因果序号与原有信封和裁决载荷。

本次卡在 r4 已点名的两条断言之外。以下三个原用例在派工前实现上均通过。只在探针进程中代入连续前缀与 `commit_time <= observed_at`，三项均失败。

- `tests/test_supervisor_resume.py:1134` 的 `test_prior_same_name_round_does_not_delay_terminal_approval` 在旧轮次写入 `base + 4s` 后，把当前轮次的终态写到更靠后的 seq，时间为 `base`。原断言要求在 `base` 批准并以 `base` 盖章。连续前缀在旧事件处截止，当前轮次终态不可见，裁决返回退出码 2 和 `/proposal_id: no resident terminal for the active task`。
- `tests/test_supervisor_resume.py:1179` 的 `test_settled_pre_request_proposal_does_not_delay_terminal_approval` 用未来的已结提案隔开当前派工事实。冷启动原断言要求在该时点进入 `propose_pending`。连续前缀下，后续派工和终态不可见，探针返回 `E_SUPERVISOR_WAKE_INVALID`。
- `tests/test_supervisor_recovery_boundaries.py:144` 的 `test_reactivation_keeps_reopen_required_by_terminal_ruling` 要求以 `at + 3s` 作为 `commit_time(history, at, TARGET)` 的结果。D-03 与 r4 第 2 项要求返回值不晚于 `at`。

证据目录为 `run/workers/04aa8d1ccdf841daa9db80f9a9ba99af/`。基线 `recovery-compatibility-baseline.out` 退出 0，SHA-256 `cec913ff93f665e7871407b53eb91a13d74993d70440b3bb077bde8f6c9de674`。隔离探针 `recovery-contract-isolation.out` 退出 1，SHA-256 `55fe5e18fa6a89a84eff75bb7305556441b116a3bbc7db039fede0b60d310032`。草稿路径上的同组诊断 `recovery-compatibility-probe.out` 退出 1，SHA-256 `3eea37547536e2997d78c4b36786a5b08b80fe00dd9c8f58d3ebe33a2ae86df2`。这些是定向诊断，C-06 注册命令尚未执行。

| 门禁 | 注册命令 | 退出码 | 原始输出（相对本轮运行目录） | SHA-256 | 观察 |
|---|---|---:|---|---|---|
| C-01 | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_writer_stamps_monotonic_time` | 1 | `C-01-unittest.out` | `6482fd4a8d1d8cc6a35f6e1ec09add66dda1df0d314c2edbf1f6aeb454e4c77f` | 实施前命中过期授权仍可写入的断言 |
| C-02 | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_writer_stamps_monotonic_time` | 0 | `C-02-unittest.out` | `194d636cc06ae142f2f635380d32491e4a766a9266658f59d7d6546e39491e74` | 验证写者草稿的锁内读钟、拒绝零追加与 CAS |
| C-03 | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_historical_inversions_use_prefix_max` | 0 | `C-03-unittest.out` | `f1d0764faa5441dbe1067e434001fa82a05cec779fdb6dd205bf4d091d2ffec7` | 验证时间视图草稿的连续前缀与历史字节不变 |

C-04–C-08 未运行。C-02 与 C-03 只证明当时的草稿。为保持 T01 原子交付，已撤回本轮未完成的产品和测试草稿，保留派工前的工作树改动。完整门禁清单缺五条实测结果，故没有发布 `gate-results.json` 或宿主评审请求。收口制品为本阻断记录及本轮 `terminal.json`。本轮无账本、注册表、注册确认、当前任务或 Git 写入。


## rev3 第五次续派阻断记录

派工 D-129a4814afa14ece937fb79ce959e832，运行 d0f2261c99c14787b4b225def0afbf2a。

**propose(fix-only)**。请督导裁定无时区历史记录的统一读取契约，并明确 C-06 的无截止点读取和普通裁决如何迁移。沿用 AC-236、C-01–C-08 的命令与预期退出码，保留 C-06 全部 90 个测试方法。

- design-m10c-foundation.md:58 要求全链只读视图在截止点为 None 时也校验时区。test_supervisor_recovery_projection.py:442 明确要求 aware_events_up_to([invalid_event], None) 返回原样的无时区记录。
- test_supervisor_resume.py:904、919、924、934 要求普通裁决在中段和链尾各存在一条无时区账本记录时成功提交，并在重放时认出同一提交。草稿经统一时间视图读取时，两种情况下首个裁决均因该记录退出 2。原有终态恢复同时要求对无时区记录返回 E_FIELD_OUT_OF_RANGE，见 test_supervisor_resume.py:763。
- 这两处差异与未来后缀和提交时间上界无关，调整观测时点无法解决。建议统一拒绝无时区输入，在原测试内补齐无时区拒绝且零追加、合法时区仍可裁决并幂等重放的两条路径，保留合法夹具中的信封、绑定及授权断言。

C-06 原命令收集了 90 个测试方法的完整输出，共 51 个失败和 3 个错误（含子用例）。诊断文件保留全部失败名、断言和栈。表内输出路径相对于 run/workers/d0f2261c99c14787b4b225def0afbf2a/。

| 门禁 | 退出码 | 本轮原始输出 | SHA-256 | 观察 |
|---|---:|---|---|---|
| C-01 | 1 | C-01-unittest.out | af4ed40f8e7000eb6ecfd2cddf5b735b6a50ffcfe875a038089cdb4e91166406 | 目标断言红测 |
| C-02 | 0 | C-02-unittest.out | 314723ba5f76a8a4a6b530617e9e38108efbe443a988381d401b8335bf403241 | 写者阶段绿测 |
| C-03 | 0 | C-03-unittest.out | dfe541cd65b858f6adb871fb0e8c1bbf293c665f9421dd6aff485d69583307cb | 历史视图阶段绿测 |
| C-06 | 1 | recovery-migration-diagnostic.out | a86537bf7bd22382dc96429a2041ee1e8ad385135cb21333c86e3926fc640adc | 注册原命令，全组迁移诊断 |

C-02 与 C-03 是消费者迁移前的阶段证据。C-04、C-05、C-07、C-08 未执行。产品和测试草稿已保留，C-06 的原有断言保留待迁移。账本正本及三个注册表的 SHA-256 与派工快照一致。没 Git 写入，未改注册确认或当前任务，未发起宿主自审，未写完成报告。


## 第六次派发 9193de0eefef457c8c347c0a104ed488

**propose(fix-only)**。请督导恢复宿主评审通道后续派。第 1 轮回执与 dispatch、run、round 和请求 SHA-256 均匹配，回执为 `failed`（`input_incomplete`、`E_FIELD_MISSING`）。通道返回 `terminal_state_unverifiable`，未生成结构化评审报告，提交门缺少 P0/P1 结论。

请求 SHA-256 为 `22240d606d45f34c5613a0b4663c8c4f13a13b34c9305f72e24ab4b8e299adfc`，见 `review-request-1.json` 与 `review-result-1.json`。

本轮保留原施工草稿并完成 r6 的物理后缀否决、锁内门时与盖章、公开错误兼容、双观测点回归、债务写链与生命周期脚本。C-06 保留全部 90 个方法。C-01 沿用同任务既存的真实实施前红测，原件为 `run/C-01-d0f2261c-unittest.out`。C-02 至 C-08 用本轮最终代码复跑。

| 门禁 | 意图 | 命令 | 退出码 | 输出 | SHA-256 |
|---|---|---|---:|---|---|
| C-01 | red | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_writer_stamps_monotonic_time` | 1 | `run/C-01-d0f2261c-unittest.out` | `af4ed40f8e7000eb6ecfd2cddf5b735b6a50ffcfe875a038089cdb4e91166406` |
| C-02 | green | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_writer_stamps_monotonic_time` | 0 | `run/workers/9193de0eefef457c8c347c0a104ed488/C-02-unittest.out` | `314723ba5f76a8a4a6b530617e9e38108efbe443a988381d401b8335bf403241` |
| C-03 | green | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_historical_inversions_use_prefix_max` | 0 | `run/workers/9193de0eefef457c8c347c0a104ed488/C-03-unittest.out` | `dfe541cd65b858f6adb871fb0e8c1bbf293c665f9421dd6aff485d69583307cb` |
| C-04 | green | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_single_time_comparison_owner` | 0 | `run/workers/9193de0eefef457c8c347c0a104ed488/C-04-unittest.out` | `97f65b8727b83e0962f4b8d6b0c57eb67bc52506f258b4b0b73067144e31093b` |
| C-05 | green | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_all_recovery_paths_share_visible_prefix` | 0 | `run/workers/9193de0eefef457c8c347c0a104ed488/C-05-unittest.out` | `ecb0bb49e4bb1f45b8ed7c2f6232193545ebcd27c73ac67cb8d2c5210c5630ba` |
| C-06 | green | `{python} -m unittest tests.test_supervisor_recovery_projection tests.test_supervisor_recovery_boundaries tests.test_supervisor_resume` | 0 | `run/workers/9193de0eefef457c8c347c0a104ed488/C-06-unittest.out` | `dcb2c032cd3abfbd83005dcefa225f6df21f68f06d2e5a1ba89ab6f9a6aa3043` |
| C-07 | green | `{python} -m unittest tests.test_ledger_time_view` | 0 | `run/workers/9193de0eefef457c8c347c0a104ed488/C-07-unittest.out` | `1c0c8a9e9e379e5bfee0cce1bf0991c54050763eb8bc4fbf032d3f1146670425` |
| C-08 | green | `{python} -m unittest tests.test_m10_rituals tests.test_ledger_time_view` | 0 | `run/workers/9193de0eefef457c8c347c0a104ed488/C-08-unittest.out` | `ce81ce72912cbe1732d2d6efe4be843aa15a087620327ac512010fab6fbccaeb` |

补充证据与限制

- `arch-check-final.out` 退出 0，有模块仍标 planned 和通道预算未校准两项告警。
- `full-replay-compat.out` 在真实账本 seq 1947 的只读快照上证实活动图、当前任务、已受理集合与收口摘要的规范字节与 HEAD 一致。
- `review-debt-regression.out` 11 项通过。补充账本检查发现两项存量失败，`baseline-compat.out` 在未改 HEAD 快照复现。另一次扩展评审命令 `authority-compat.out` 有 1 项 L4 收口投影错误，原因尚未核实。
- 宿主写集审计捕获本派发变更 23 个文件，均在授权写集。证据见 `write-set-audit.out`。

实现与证据保留。账本、注册表、注册确认和当前任务未由本 worker 写入。没 Git。评审回执未完成，未发布 `receipt.md` 或 `report.md`。


## rev3 r7 有界重试阻断

派工 D-0b08cca07bb64351b96a9c60ad8acf0a，运行 c190fadafbdc4b2b9eefc988743c3068。

**propose(fix-only)**。请督导调查续派基线绑定，核对 r6 实施前的真实快照和保留的制品字节，再由获授权的独立通道评审。按 r7 到此停止重试，保留当前产品和测试草稿。

宿主第 1 轮回执已核对派工、运行、轮次和请求 SHA-256。`dispatch/DRW-0064/T01/review-result-1.json` 返回 `failed`、`input_incomplete`、`E_FIELD_OUT_OF_RANGE`，消息为 `no real workspace changes since round baseline`。`src/codist/supervisor_bundle.py:141` 按文件摘要和大小核对差异，第 144 行在无差异时拒绝制包。本次 r7 要求沿用派发前已存在的草稿，仅复跑门禁。宿主未产出 `codist/review@2` 报告，P0/P1 结论缺失。

- 请求 SHA-256 `15cd1e2b96952f46f8e1c3d84ee6de325f89b686b0387baf4fe811a482918819`。
- 回执 SHA-256 `66a35d99d65dfdc9f757fc7abae9831e301921c3c62c5f45b2de4fd5f62b0e27`。
- 门禁清单 `run/workers/c190fadafbdc4b2b9eefc988743c3068/gate-results.json`。原始输出路径相对于该运行目录。

| 门禁 | 命令 | 退出码 | 原始输出 | SHA-256 |
|---|---|---:|---|---|
| C-01 | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_writer_stamps_monotonic_time` | 1 | `C-01-unittest.out` | `af4ed40f8e7000eb6ecfd2cddf5b735b6a50ffcfe875a038089cdb4e91166406` |
| C-02 | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_writer_stamps_monotonic_time` | 0 | `C-02-unittest.out` | `0defc31e45e067ba9edfecca5bf687f7cd9dd6ab7e1181845759c1509ef5cee0` |
| C-03 | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_historical_inversions_use_prefix_max` | 0 | `C-03-unittest.out` | `7ed4961b42fd336ff479a6767e1cdbf0867e5fc340039019fd0807db0cf5a3e4` |
| C-04 | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_single_time_comparison_owner` | 0 | `C-04-unittest.out` | `09b29984a9aa26be4762907944aa221b73c57a9c0ae61c34544948a99b750eb3` |
| C-05 | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_all_recovery_paths_share_visible_prefix` | 0 | `C-05-unittest.out` | `20dda27369d91ce44d558e52f2e68eeac10708acd8cf1673e7280335e4413585` |
| C-06 | `{python} -m unittest tests.test_supervisor_recovery_projection tests.test_supervisor_recovery_boundaries tests.test_supervisor_resume` | 0 | `C-06-unittest.out` | `e7827bf06ede1d5a7993aedaeda972c9bfa402008c53e413f39b69d73def8a7d` |
| C-07 | `{python} -m unittest tests.test_ledger_time_view` | 0 | `C-07-unittest.out` | `44ce091841325ecbf96fa56264587f2b1166a7ab0b97a2bae083d28950e8da81` |
| C-08 | `{python} -m unittest tests.test_m10_rituals tests.test_ledger_time_view` | 0 | `C-08-unittest.out` | `bae974ed5d9d372c504f67faf9e2df12c5278ff12927bcc529d5faf9a7cd90f5` |

C-01 沿用 r7 批准的实施前红测，源文件 `dispatch/DRW-0064/T01/run/C-01-d0f2261c-unittest.out`，目标断言为 `PayloadSchemaError not raised`。C-02 至 C-08 均在本次运行复跑通过，C-06 共 90 项。C-06 原始输出有 `TemporaryDirectory` 清理告警。

本轮未写产品代码、账本、注册表、注册确认、当前任务或 Git，也未发布完成回执和报告。


## 第二次独立调查后的结构补救 · propose(repair)

派工 `D-4bf49b8f6791464a98b7e20f3dd19923`，运行 `6bf3dec657394612a55055a2d0d5311d`。

C-06 的风险关闭子用例与当前裁决冲突。旧用例将 `note.closed` 写在屏障处，仍用屏障前的同一截止点要求 `task.completed` 追加。裁决要求屏障后的事实只能否决，风险关闭要在可见后才可放行。方案 A 第 4 条把本轮写集限制在调查 §7 列出的文件，未包含该 C-06 测试文件。 [旧断言](../../../tests/test_supervisor_resume.py#L1823) · [裁决写集](adjudication-post-investigation.md#下一轮唯一有界结构补救方案-a) · [屏障判据](../../M10/investigation-t01-repair-recurrence.md#82-必须新增)

提请督导将 `tests/test_supervisor_resume.py` 纳入本轮结构补救写集，按 r5/r6 保留早晚两个观测点。屏障前断言拒绝且账本和 HEAD 字节不变，屏障处保留成功追加一次的断言。隔离探针已验证两个结果。 [探针输出](../../../run/workers/6bf3dec657394612a55055a2d0d5311d/closed-risk-cutoff.out)

### 实测

实施前的结构反例在 r21 源码上暴露四条断言失败。激活、完成、受理产生错误暂停，评审请求重入重复运行门禁。当前草稿的六类重入、源点登记和锁内时间视图定向测试通过。完整生产写入口与四时序的交叉矩阵仍未覆盖。 [结构红测](../../../run/workers/6bf3dec657394612a55055a2d0d5311d/structural-red.out) · [定向复验](../../../run/workers/6bf3dec657394612a55055a2d0d5311d/structural-current.out)

C-01 沿用同任务真实实施前证据，退出 1。C-02 至 C-08 按注册命令在当前草稿上复跑。C-06 保留全部 90 个方法，其中一个子用例失败。架构检查退出 0。D-3 四组逐项匹配 38 项，33 项为基线共同失败，5 项为已裁定的旧测试迁移。 [门禁记录](../../../run/workers/6bf3dec657394612a55055a2d0d5311d/gate-results.json) · [架构检查](../../../run/workers/6bf3dec657394612a55055a2d0d5311d/arch-check.out) · [D-3 对照](../../../run/workers/6bf3dec657394612a55055a2d0d5311d/d3-compat-check.json)

| 门禁 | 实际退出码 | 原始输出 | SHA-256 |
|---|---:|---|---|
| C-01 | 1 | [输出](../../../run/workers/6bf3dec657394612a55055a2d0d5311d/C-01-unittest.out) | `af4ed40f8e7000eb6ecfd2cddf5b735b6a50ffcfe875a038089cdb4e91166406` |
| C-02 | 0 | [输出](../../../run/workers/6bf3dec657394612a55055a2d0d5311d/C-02-unittest.out) | `fe160044f7d57c1d50b48689cb470e2803c50141407882ab386b2ce5842b0fc7` |
| C-03 | 0 | [输出](../../../run/workers/6bf3dec657394612a55055a2d0d5311d/C-03-unittest.out) | `c47bef39d4a3621b15b0fbed611bd20df2834eacbe2cd0d248a29bc98c9b33e4` |
| C-04 | 0 | [输出](../../../run/workers/6bf3dec657394612a55055a2d0d5311d/C-04-unittest.out) | `87d7ebe6e56e277b7d424dc4d99d023ee23b5fd7a9913a85902328c72c44504c` |
| C-05 | 0 | [输出](../../../run/workers/6bf3dec657394612a55055a2d0d5311d/C-05-unittest.out) | `45e95d549f12bf77926af48e1e0a22d296c39d9f3faf92f02940c6ae77eec0c3` |
| C-06 | 1 | [输出](../../../run/workers/6bf3dec657394612a55055a2d0d5311d/C-06-unittest.out) | `17bc6092c024c7c6df09abd6331ea7fe402d8b90603d0d2154232c4d8a8bcb9f` |
| C-07 | 0 | [输出](../../../run/workers/6bf3dec657394612a55055a2d0d5311d/C-07-unittest.out) | `a1168096e88852f6b59af433235678149acdc7a2b857f170dea04126b102c455` |
| C-08 | 0 | [输出](../../../run/workers/6bf3dec657394612a55055a2d0d5311d/C-08-unittest.out) | `8c3ede81269cda34acf5000d8647c145d86b934c8940c54cc6b5011588703ce7` |

### 保留的草稿

账本写者提供锁内时间视图。常驻和恢复投影通过按 seq 分类物理后缀，派工检查按可见前缀判断重开。新增登记表锁定 59 处写入口引用和 100 处时间解析引用。 [时间视图](../../../src/codist/ledger_store.py#L164) · [后缀判定](../../../src/codist/ledger_time_view.py#L113) · [常驻复核](../../../src/codist/supervisor_wake.py#L351) · [登记测试](../../../tests/test_ledger_time_view.py#L3603)

| 生产文件 | r21 → 当前行数 |
|---|---:|
| [ledger_time_view.py](../../../src/codist/ledger_time_view.py) | 168 → 190 |
| [ledger_store.py](../../../src/codist/ledger_store.py) | 411 → 417 |
| [supervisor_wake.py](../../../src/codist/supervisor_wake.py) | 400 → 400 |
| [supervisor_reconcile.py](../../../src/codist/supervisor_reconcile.py) | 400 → 400 |
| [supervisor_recovery_projection.py](../../../src/codist/supervisor_recovery_projection.py) | 283 → 289 |
| [dispatch.py](../../../src/codist/dispatch.py) | 791 → 787 |
| [closure.py](../../../src/codist/closure.py) | 1498 → 1498 |
| [grant.py](../../../src/codist/grant.py) | 249 → 249 |
| [submit.py](../../../src/codist/submit.py) | 720 → 720 |
| [registration_transaction.py](../../../src/codist/registration_transaction.py) | 218 → 217 |
| [supervisor.py](../../../src/codist/supervisor.py) | 400 → 400 |

派工前登记的 965 个保护对象指纹一致。草稿和原始证据保留。没写 Git，未改账本、注册表、注册确认、当前任务或正式评审报告。督导裁定文件范围并复验后再执行官方评审。此前的 `report.md` 归属 r21，本轮提交阻塞记录。 [保护对象比对](../../../run/workers/6bf3dec657394612a55055a2d0d5311d/protected-before-comparison.json)


## 方案 A r2 补齐阻断

派工 `D-d780170f9bd3418fbcf6c1bd4a23c6fd`，运行 `a126774422464d37a4b83613c2dea2d9`。

**propose(fix-only)**。R-1 已完成。R-2 的写类临时派工收尾在生效后仍用两个时点，直接挡在“门时等于落账 `at`”。R-3 的本轮生产写集限于调查 §7，未含实际控制该时点的 `src/codist/supervisor_adhoc.py`。建议督导在已注册写集内明确授权该模块的定点修复，让最终可见前缀和 `dispatch.ended` 在同一持锁写事务使用有效时间。另请明确生效前 `requested` 与 `started` 的各自门时，以保留 r12 已锁定的旧账本口径。

- **R-1 已通过。** 在 `tests/test_supervisor_resume.py:1851` 的同一夹具上，`t2+1s` 观测点同时隐藏风险与关闭事件，拒绝完成且账本及 HEAD 字节不变。到 `ahead_iso` 后两条事实均可见，仅追加一条完成事件。原子用例的旧断言复现失败，迁移后 C-06 的 90 项全部通过。其余两个子用例保持原字节。 [迁移前输出](../../../run/workers/a126774422464d37a4b83613c2dea2d9/R1-red.out) · [C-06](../../../run/workers/a126774422464d37a4b83613c2dea2d9/C-06-unittest.out)
- **R-2 写类收尾失败。** 离线探针经 `AdhocDispatcher.dispatch`、真实租约和临时账本进入 `_finalize_write_dispatch`，只替换假 worker、时钟并记录真实可见前缀调用。`src/codist/supervisor_adhoc.py:329` 在锁外生成完成时刻，`:210` 使用它裁切前缀，`:220` 转交读取锁内时钟的写链。实测收尾前缀截止为 `10:02 UTC`，实际 `dispatch.ended.at` 为 `10:04 UTC`。探针退出 1。 [探针](../../../run/workers/a126774422464d37a4b83613c2dea2d9/R2-adhoc-write-end.py) · [原始输出](../../../run/workers/a126774422464d37a4b83613c2dea2d9/R2-adhoc-write-end.out)
- **R-2 生效前口径冲突。** 只读临时派工在探测前、探测后分别取时。UTC `10:02` 历史屏障场景下，`requested.at=10:00`，启动门时与 `started.at=10:01`。探针按 R-2 对启动事务比较门时与追加事件，命中失败。严格计算锁外钟源调用时，回拨格还观察到授权和完成观测两次锁外调用，三个事件实际均盖章 `10:02`。既有 `test_legacy_adhoc_start_excludes_probe_and_rejects_probe_rollback` 以区分 `requested`、`started` 的时间为精确断言，单独复跑退出 0。同截止点重复提交拒绝且零追加、无暂停包和重复执行。并发无关事实推进账本头时，三条追加事件均取推进后的时间。其他入口的四时序矩阵尚未补齐。 [四格探针](../../../run/workers/a126774422464d37a4b83613c2dea2d9/R2-adhoc-matrix.py) · [原始输出](../../../run/workers/a126774422464d37a4b83613c2dea2d9/R2-adhoc-matrix.out) · [既有回归](../../../run/workers/a126774422464d37a4b83613c2dea2d9/R2-legacy-contract.out)

C-01 沿用同任务、实施前的真实红测输出，退出 1。C-02–C-08 本轮复跑均退出 0，C-07 为 93 项，C-08 为 107 项。现有的五项结构测试通过，含两张精确登记表。D-3 四组逐项匹配 28 / 2 / 5 / 3 项，合计 38 项。`arch check` 退出 0，带 planned 已落盘及预算未校准告警。`ledger_store.py` 417 行，调查 §7 涉及的生产模块最长函数 132 行。启动快照中 965 个保护路径、现有活动账本与登记对象的复核无变化。 [门禁结果](../../../run/workers/a126774422464d37a4b83613c2dea2d9/gate-results.json) · [结构测试](../../../run/workers/a126774422464d37a4b83613c2dea2d9/structural-current.out) · [D-3 差集](../../../run/workers/a126774422464d37a4b83613c2dea2d9/d3-compat-check.json) · [架构检查](../../../run/workers/a126774422464d37a4b83613c2dea2d9/arch-check.out) · [保护对象复核](../../../run/workers/a126774422464d37a4b83613c2dea2d9/protected-known-comparison.json)

本轮保留已有方案 A 生产草稿，只改 R-1 授权的测试子用例并落证据。按阻塞分支提交 `propose_pending`。没 Git、没发起评审。账本、注册表、注册确认和当前任务均无写入。

## 方案 A r3 续派阻塞

**propose(repair)**。本轮 `D-0105da0f2a6049128a9071d7219dbc78` / `6018d7f25d3a4edda9059280861ee617`。
R-4 八族矩阵的常驻静默回收行实测失败。R-1 限定的生产写集不包含 `src/codist/supervisor_wake.py`，按 R-5 第 5 项收口为 `propose_pending`。建议督导裁定该入口的锁内写门、物理后缀去重和允许修补的路径，再决定是否续派。

- **生效后，锁外准备期间另一写者推进链头。** 通过真实 `start_dispatch`、`WakeService.tick` 和停止检查触发静默回收。门判定为 UTC 10:05:01。假 worker 退出前，独立 Ledger 写者把链头推进到 10:05:03。同截止点再次 tick，落下的 `dispatch.ended.at` 为 10:05:03，写者钟在锁内读一次。回收门和最终盖章分离。落点是 `src/codist/supervisor_wake.py:223`、`:233–235` 与 `src/codist/ledger_store.py:148`。
- **生效前历史屏障，隐藏同键终态。** 同一常驻实例在静默回收等待假 worker 退出期间，另一写者先写未来屏障，再写同轮 `dispatch.ended`。终态在截止点不可见；再次 tick 时，账本和 HEAD 字节一致，但 `_poll` 仍尝试重复追加，前驱校验拒绝后 `tick` 发出 `E_SUPERVISOR_WAKE_INVALID` 唤醒包。期望延后、无唤醒包。该探针保持同一常驻实例，走 R-4 的静默回收入口。
- 两条探针在临时项目运行，实际退出 1。替身只控制时钟、假 worker 和其退出时机；回收检查、账本、CAS 与唤醒路径使用产品代码。红测输出 SHA-256 为 `3b3c89b4440916b912ddbd420730bb1f087361fca9f662ac052ec7f28ad0277b`。 [探针](../../../run/workers/6018d7f25d3a4edda9059280861ee617/R3-resident-reclaim.py) · [原始输出](../../../run/workers/6018d7f25d3a4edda9059280861ee617/R3-resident-reclaim-red.out)

23 × 4 矩阵停在上述阻塞格。adhoc 与 B-1/B-2 的本轮候选修复和官方 HostReview 未执行。未变更产品或测试草稿，未写 Git、活动账本、注册表、注册确认、当前任务或正式评审报告。

C-01 沿用同任务真实实施前红测，C-02–C-08 在当前工作树逐条复跑。C-06 运行 90 项，C-07 为 93 项，C-08 为 107 项。逐字命令和实际退出码见 [门禁记录](../../../run/workers/6018d7f25d3a4edda9059280861ee617/gate-results.json)。

| 门禁 | 退出码 | 输出 | SHA-256 |
|---|---:|---|---|
| C-01 | 1 | [原始输出](../../../run/workers/6018d7f25d3a4edda9059280861ee617/C-01-unittest.out) | `af4ed40f8e7000eb6ecfd2cddf5b735b6a50ffcfe875a038089cdb4e91166406` |
| C-02 | 0 | [原始输出](../../../run/workers/6018d7f25d3a4edda9059280861ee617/C-02-unittest.out) | `532933ebbc800c52c9c045c9d1887e4fbfc3f3690db41babe6b93f14f7905e57` |
| C-03 | 0 | [原始输出](../../../run/workers/6018d7f25d3a4edda9059280861ee617/C-03-unittest.out) | `7ed4961b42fd336ff479a6767e1cdbf0867e5fc340039019fd0807db0cf5a3e4` |
| C-04 | 0 | [原始输出](../../../run/workers/6018d7f25d3a4edda9059280861ee617/C-04-unittest.out) | `7c58b6e0bb79e86f832e711fbcc5000b37e443623f6e94e99bd71439cd4216aa` |
| C-05 | 0 | [原始输出](../../../run/workers/6018d7f25d3a4edda9059280861ee617/C-05-unittest.out) | `3322c65407bfed31300a39fae479d24b108e2b5f9fe5d1484d5126f65148ffa2` |
| C-06 | 0 | [原始输出](../../../run/workers/6018d7f25d3a4edda9059280861ee617/C-06-unittest.out) | `47fc5722a7d653a6fb70b1bf2994bb99187a4ae65a45212eaa979e7e08c46a77` |
| C-07 | 0 | [原始输出](../../../run/workers/6018d7f25d3a4edda9059280861ee617/C-07-unittest.out) | `5f27d57827e48b8543b2f482d5ad391dde383ace6dfdeb3ce6d885f8a966a5b3` |
| C-08 | 0 | [原始输出](../../../run/workers/6018d7f25d3a4edda9059280861ee617/C-08-unittest.out) | `64c44d74633dc88f48b7177bc382367525eed03f09aba2bbfce7777db9ae41ae` |

- 写入口登记、事件时间源点登记和已有六类重入测试退出 0。D-3 四组失败集合与前轮原始输出逐项一致，计数为 28 / 2 / 5 / 3。架构检查退出 0，提示 planned 模块已落盘和预算未校准。965 个保护对象指纹复核无变化。 [结构测试](../../../run/workers/6018d7f25d3a4edda9059280861ee617/structural-current.out) · [D-3 对照](../../../run/workers/6018d7f25d3a4edda9059280861ee617/d3-compat-check.json) · [架构检查](../../../run/workers/6018d7f25d3a4edda9059280861ee617/arch-check.out) · [保护对象](../../../run/workers/6018d7f25d3a4edda9059280861ee617/protected-comparison.json)
- 指定文件行数均在上限内。按 R-5 的固定 150 行口径直接扫描时，`drawing.py:1419` 的现有 CLI `main` 为 252 行，前 T01 基线同为 252 行。本轮无代码改动。请督导在同一次裁定中明确这里是否沿用既有行数基线。 [行数与基线](../../../run/workers/6018d7f25d3a4edda9059280861ee617/r3-line-baseline.out)


## 最终累计 baseline 证据收尾轮阻断记录（D-71ce4f468d734b7bae28bdb3094c7a80）

派工 `D-71ce4f468d734b7bae28bdb3094c7a80`，运行 `09664d28bf6b4cf6bad8fe8060361a66`。

**propose(continue)**（`terminal_state="propose_pending"`，见 `run/workers/09664d28bf6b4cf6bad8fe8060361a66/terminal.json` 与 `run/workers/09664d28bf6b4cf6bad8fe8060361a66/blocked.md`）。

- 零修改生产与测试字节（24 路径与 `host-cumulative-publish-final-r1.json` 零差异；`code-bundle.json` SHA-256 `585b658587c27d8938b67bb558d20b43819a61042edca2fbb885738fd93b06c6`、`task.diff` SHA-256 `157acbf84f190cca1f2bb638b32861c3851e09f4400808eb5916e9025a4617ac` 未变）。
- C-01 沿用实施前红测原件退出 `1`（`af4ed40f8e7000eb6ecfd2cddf5b735b6a50ffcfe875a038089cdb4e91166406`），C-02 至 C-08 在当前工作区全部实跑退出 `0`（C-06 96/96、C-07 93/93、C-08 107/107，0 skip / 0 expectedFailure），`gate-results.json` 经 `worker_receipt.gate_receipts` 校验 8/8 通过。
- 运行目录 `review-request-1.json`（SHA-256 `24bc5a237c744928f169ca9e86a6abf24e5b11045bc303c73b9ffac2c2c6f178`）已由宿主转发为 canonical 请求；canonical 回执 `dispatch/DRW-0064/T01/review-result-1.json`（SHA-256 `4e002616949359e359a418fc6e0c148953d6b15bc503bba440b2c5d41dcf7c7d`）绑定匹配，但返回 `status="failed"`、`ok=false`、`exit_code=2`、`code="E_REVIEW_RECORD_STALE"`、`reason="review_rejected"`、`message="live gate facts differ from the cumulative bundle"`、`report=null`、`report_sha256=null`。
- 只读核验 `arch_check` 在当前工作区退出 `0`；拒绝点在 `src/codist/supervisor_bundle.py:284`（只读物化快照 `_collect_default_facts` 结果与累计 bundle 的 `code_facts` 不一致）。建议督导核查只读物化快照内 `_collect_default_facts` 哪一门禁返回非零后再裁决。
- 未写 `report.md`、`receipt.json`、Git、账本、注册表、图纸机器块、正式评审报告或任何源码/测试文件。
