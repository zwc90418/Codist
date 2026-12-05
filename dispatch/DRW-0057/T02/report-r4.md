# DRW-0057 / T02 r4 回执

三条返工已修；四个指定套件全绿（64 项），C-07 经真实收口命令执行器与收口 CLI 均退出 **0**，架构检查退出 **0**。独立回评未能启动，未登记验收。

## 三条对账

| 发现 | 怎么修 / 哪条用例证明 | 命令与退出码 |
|---|---|---|
| P1-2：align 误收违规 | `src/codist/closure_model.py:341` 的 `command_passed` 统一判定，align 的 command/cases 与 `case_results` 共用。`test_align_rejects_isolation_receipts` 走 `check_align_retires`：两种形态分别验证只匹配 42、同时匹配错误码，均报 `E_ALIGNMENT_REQUIRED`；同一无违规回执则通过。 | U1 → 0 |
| P1：C-07 嵌套污染 | `src/codist/test_isolation.py:93` 将显式经门执行的命令划为独立探针，其拒绝标记不传给外层；仍继承受保护根。普通子进程沿用父命令标记，吞拒绝／忽略退出即使 unittest 报 `OK` 也仍退 42。保留 `test_test_isolation_gate` 的断言，新增 `test_c07_runs_through_closure`。 | U1、C-07 → 0、0 |
| P2：选项不保真 | `src/codist/test_isolation.py:20` 保留支持的解释器选项及其值；不支持的选项明确退 42 并输出 `E_TEST_ISOLATION` 和选项内容。`test_unittest_options_preserved` 验证无选项退 0，`-W error`／`-Werror` 均因警告退 1（非隔离违规），不支持的 `-X` 明确拒绝。 | U1 → 0 |

## 命令与退出码

从仓根设置 `PYTHONPATH=src`、`PYTHONDONTWRITEBYTECODE=1`；`$Python = Join-Path $env:LOCALAPPDATA 'Programs/Python/Python312/python.exe'`（3.12.9）。

- U1：`& $Python -X utf8 -m unittest -v tests.test_m10_runtime` → **0**（7 项）。
- U2：`& $Python -X utf8 -m unittest tests.test_supervisor_queue tests.test_supervisor_wake tests.test_next_stage` → **0**（57 项）。
- U3：`& $Python -X utf8 -m unittest tests.test_milestone_close tests.test_closure_idempotent tests.test_closure_isolation tests.test_closure_clock tests.test_closure_replay_basis tests.test_m2_closure` → **0**（85 项）。
- C-07：`& $Python -X utf8 -` 从 stdin 读取下述核验逻辑 → **0**。实际输出：`C-07 actual_exit=0 isolation_violation=False`；`codist.closure check CLI exit=0`；`codist.closure check gaps=[]`。
- 架构：`py -X utf8 -m codist.arch check arch/ARCH-0001.md` → **0**。默认启动器找不到注册的解释器，本次为该进程设置临时 3.12.9 venv 的 `VIRTUAL_ENV`，调用的仍是真实 `py`。仅有 planned 落盘和预算未校准告警。
- `git diff --check -- src/codist/closure.py src/codist/closure_model.py src/codist/test_isolation.py tests/test_m10_runtime.py` → **0**。

C-07 核验：用 `drawing_parse.parse_document` 读取 `drawings/DRW-0057.md` 的 T02/C-07 `run`，原样传给 `closure._run_command(run, Path.cwd(), {})`，不直接跑裸 unittest。另以 `tests.test_milestone_close.build_root` 构造临时 M1 夹具，复制测试模块，将首任务首步及 `done_when.evidence` 指向同一 C-07；以 `& $Python -X utf8 -m codist.closure check --milestone M1 --root <临时夹具> --json` 复跑完整 CLI。未修改正本图纸或账本。

## 行数与写集

物理行数以 PowerShell UTF-8 行计数和 Python `bytes.splitlines()` 双算一致。

| 生产文件 | 轮前 | 轮后 | 净变化 |
|---|---:|---:|---:|
| `src/codist/closure.py` | 1469 | 1469 | 0 |
| `src/codist/closure_model.py` | 902 | 899 | −3 |
| `src/codist/test_isolation.py` | 143 | 143 | 0 |
| `src/codist/doctor.py`（未改） | 1380 | 1380 | 0 |
| `src/codist/supervisor_wake.py`（未改） | 400 | 400 | 0 |
| `src/codist/supervisor_close_packet.py`（未改） | 60 | 60 | 0 |

- 本轮只写上表前三个模块、`tests/test_m10_runtime.py` 与本回执。保留既有断言，无跳过、无预期失败；queue/wake 测试沿用轮前文件。
- **超出写集的改动：无。** 未写账本、图纸、架构或门禁日志。
- **独立回评：未完成。** `codex exec -m gpt-6.2-astra -c 'model_reasoning_effort="high"' -s read-only -C . -` → **1**（初始化 app-server 时被拒绝访问），未产出新 verdict。
