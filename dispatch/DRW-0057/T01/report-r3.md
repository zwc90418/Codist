# DRW-0057 / T01 返工回执（r3，2026-12-01）

**结论：六条 finding 均已返工，针对性证据全绿；不申请收口。** 图纸 list 与 ARCH check 均 exit 0。合同所列的完整回归仍有两条既有 Windows 配置写入失败、两个指定测试模块不存在，详见下文。

## 六条 Finding

| Finding | 怎么修 | 哪条用例证明 / 命令退出码 |
| --- | --- | --- |
| P1-1 | `src/codist/channel_adapter.py:322` 从两路有界日志匹配启动错误族。非空 stdout 可包含启动文字和明确空会话、零轮次的失败结果；已有会话活动、权限拒绝或输出文件不判为启动瞬断。 | `test_channel_startup_error_families_and_non_target_process_exit` 用真实错误行及紧随的 JSON 结果覆盖合并和分流日志，验总计三次尝试、两次 25 秒；另验非目标退出及已有活动各只尝试一次。保留原 EOF 与 PermissionError 断言。命令 A，exit 0。 |
| P1-2 | `src/codist/supervisor_loop.py:332` 的恢复 Ledger 启用同一 `retry_busy=True` 配置，只重试取锁，不重放事件。 | `test_startup_reconcile_retries_real_ledger_contention` 用真实孤儿及真实账本锁，在 0.05 / 0.10 / 0.20 秒三次延时期间核验零追加，最后一次释放后仅追加一条 `dispatch.reconciled`。命令 A，exit 0。 |
| P1-3 | `src/codist/drawing_rituals.py:200` 在恢复前取原包快照，恢复后在与发布者共享的预算锁内复核文件身份及字节；未变则移动，已换则只归档原快照，留新包在原路径。 | `test_startup_preserves_wake_published_before_archive_lock` 在恢复完成、归档取锁前用真实发布入口替换，断言旧包原字节归档、新包令真实 tick 暂停且可由 `supervisor_wake.wait` 读取。保留旧包未变时的归档用例。命令 A，exit 0。 |
| P2-1 | 授权测试跟踪真实 `Ledger.locked()` 的进入和退出；授权结果由持锁事实决定。 | `test_amend_apply` 明确断言两次授权时分别为未持锁、已持锁，保留拒绝零写入、部分写入恢复和幂等重放证据。命令 A，exit 0。 |
| P2-2 | 重绑后比对每个任务的 PRD pin，并用已验证账本投影复算完整进度正文。 | `test_rebind_three_classes` 断言任务 ID → pin 映射、图级 pin 和 `PROGRESS.md` 完整 UTF-8 字节；保留三分类及写集断言。命令 A，exit 0。 |
| P2-3 | 将写入口断言改到 `drawing register`，补齐争锁夹具所需的 ARCH 快照。 | `test_write_entries_exit_4_under_real_lock` 验注册退出 4、首行 `E_LEDGER_BUSY`；`test_drawing_check_reads_without_writing_under_real_lock` 验 check 持锁与解锁输出一致、账本文件集及字节不变。命令 B，exit 0。 |

## 命令与退出码

沿用外置 Python 3.12.14 虚拟环境供 `py` 选择；`PYTHONPATH=src`、`PYTHONDONTWRITEBYTECODE=1` 只对验证进程生效。

    A  py -X utf8 -m unittest tests.test_m10_rituals                                    → exit 0（10 条）
    B  py -X utf8 -m unittest tests.test_ledger_busy_real tests.test_ledger_core          → exit 0（22 条）
       py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list      → exit 0（pass）
       py -X utf8 -m codist.arch check arch/ARCH-0001.md                                 → exit 0（仅 W_ARCH_BUDGET_UNCALIBRATED）
       py -X utf8 -m unittest tests.test_m10_rituals tests.test_channel_adapter            → exit 0（33 条）
       py -X utf8 -m unittest tests.test_supervisor_loop.Reconcile                        → exit 0（6 条）
       py -X utf8 -m unittest tests.test_supervisor_budget                                → exit 1（15 条中 2 条失败）
       py -X utf8 -m unittest tests.test_ledger_store                                    → exit 1（ModuleNotFoundError）
       py -X utf8 -m unittest tests.test_next_model                                      → exit 1（ModuleNotFoundError）

现有对应回归（不冒充两个缺失模块）：

    py -X utf8 -m unittest tests.test_ledger tests.test_ledger_read tests.test_ledger_recover tests.test_ledger_busy tests.test_ledger_split tests.test_next_model_preflight tests.test_next_model_preflight_readonly tests.test_next tests.test_next_stage  → exit 0（106 条）

- `test_supervisor_budget.Config` 的两个 roundtrip 均报 `E_INTERNAL /agents.json: cannot write configuration`。用外置临时目录直接诊断相同写路径，Windows 在打开临时目录的用户目录祖先时拒绝访问（WinError 5），未到原子写入。需在可持有该目录链句柄的 Windows 宿主重跑原命令；未改变测试断言或用仓内 TEMP 绕行。
- 额外把 `tests.test_ledger_head` 加入上述现有对应回归：exit 1（109 条中 1 条错误）；该套件既有临时账本副本缺少 `arch/ARCH-0001.rev57.md`，在验证 seq 1522 时失败。此夹具不在写集，未改。

## 行数

本轮开工 → 完工；PowerShell `ReadAllLines` 与 Python `splitlines()` 独立复算末态一致。既有生产模块零增长；T01 新模块仍 ≤400 行。

| 文件 | 前 → 后（净变化） |
| --- | ---: |
| src/codist/channel_adapter.py | 475 → 475（0） |
| src/codist/supervisor_loop.py | 400 → 400（0） |
| src/codist/supervisor.py | 400 → 400（0） |
| src/codist/drawing.py | 1648 → 1648（0） |
| src/codist/ledger_store.py | 408 → 408（0） |
| src/codist/ledger.py | 143 → 143（0） |
| src/codist/next_model.py | 407 → 407（0） |
| src/codist/drawing_rituals.py（T01 新模块） | 209 → 228（+19） |
| src/codist/rebind.py（T01 新模块） | 174 → 174（0） |
| tests/test_m10_rituals.py | 215 → 340（+125） |
| tests/test_ledger_busy_real.py | 138 → 156（+18） |
| tests/test_supervisor_budget.py | 1657 → 1657（0） |
| dispatch/DRW-0057/T01/report-r3.md | 新建 |

## 未做

- 未动 T02–T04、PRD、ARCH、图纸、账本、评审记录或其他派工文件；未注册、激活或启动真实常驻督导。写入实验只在隔离测试夹具中运行。
- 未增添占位测试模块，未放宽断言、跳测或删测；未修写集外的配置/账本夹具，未提交 Git，未发起新独立评审或宣称复审通过。
