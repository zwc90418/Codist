# DRW-0057 / T02 r3 回执

结论：六条返工已处理；本轮要求的实际测试套件均通过，架构检查用 Python 3.12.9 直跑退出 0。独立自评审未跑成，待督导复审；未写受理事件。

## 六条对账

| 发现 | 怎么修 / 哪条用例证明 | 命令与退出码 |
|---|---|---|
| P1-1 | `src/codist/test_isolation.py:20` 识别 Python 调用真正的模块入口：扫描解释器选项及其值，不靠固定参数位置；由收口改走隔离 bootstrap。 `RuntimeDefects.test_test_isolation_gate` 实跑 `python -B -m unittest`、`-O -X utf8 -B`、`-Xutf8 -BO`，均拦截；临时夹具仍放行。 | U1 → 0 |
| P1-2 | `src/codist/closure.py:703` 只对隔离入口保留专用退出码 42 并标为 `E_TEST_ISOLATION`；L1 的 case、step.run 与 command 都拒绝这类回执。 `test_test_isolation_gate` 用真实回执验证 `expect_exit=1`、42，以及 42 加同名错误码三种声明均不能通过。 | U1、U5 → 0、0 |
| P2-1 | `src/codist/test_isolation.py:127` 父子进程共享临时违规标记，父进程收尾先确认受管子进程都已退出，再读标记；未退出也拒绝。 `test_test_isolation_gate` 覆盖子进程吞异常、父测试用 `check=False` 忽略退出且 unittest 自报 `OK`，隔离入口仍退出 42。 | U1 → 0 |
| P2-2 | `RuntimeDefects.test_close_packet_not_hardcoded` 精确比较 M9 和两张不同活动图的完整 `gaps`；保留 `QueueExhausted.test_milestone_coverage_gates_stage_close` 对 M17 的断言。内存替换缺口对象，活动图、M9、M17 三支都能检出写死值；未改生产包构造器。 | U1、U2、V1 → 0、0、0 |
| P2-3 | `RuntimeDefects.test_tls_diagnosed_not_fixed` 不再替换可用性探针；用仓外临时 DSH 夹具走真实探针，比较诊断前后的 SSL 默认上下文工厂、证书校验模式、主机名验证、验证 flags、默认证书路径和环境。断言凭据路径只做原有存在性检查，未被打开，凭据与证书夹具字节不变；两类 TLS 诊断及绕行断言仍在。 | U1 → 0 |
| P2-4 | `tests/test_supervisor_wake.py:527` 的离线评审组夹具已获 r3 授权；本轮未改该文件，保留冷启动与旧通道超时断言。未发现需要申请的新写集。 | U3 → 0 |

## 命令和退出码

从仓根设置 `PYTHONPATH=src`、`PYTHONDONTWRITEBYTECODE=1`，`$Python = Join-Path $env:LOCALAPPDATA 'Programs/Python/Python312/python.exe'`（3.12.9）。

- U1：`& $Python -X utf8 -m unittest -v tests.test_m10_runtime` → **0**（4 条）。
- U2：`& $Python -X utf8 -m unittest tests.test_supervisor_queue` → **0**（12 条）。
- U3：`& $Python -X utf8 -m unittest tests.test_supervisor_wake` → **0**（30 条）。
- U4：`& $Python -X utf8 -m unittest tests.test_next_stage` → **0**（15 条）。
- U5：`& $Python -X utf8 -m unittest tests.test_milestone_close tests.test_closure_idempotent tests.test_closure_isolation tests.test_closure_clock tests.test_closure_replay_basis tests.test_m2_closure` → **0**（85 条）。原名 `& $Python -X utf8 -m unittest tests.test_closure` → **1**（模块不存在）。
- V1：`& $Python -X utf8 -`（stdin 脚本在内存修改 close 包，只把目标缺口对象固定成另一个 ID，并断言对应测试失败，无文件改动）→ **0**。
- 架构：`py -X utf8 -m codist.arch check arch/ARCH-0001.md` → **112**（启动器找不到已安装解释器）；`& $Python -X utf8 -m codist.arch check arch/ARCH-0001.md` → **0**（施工期 planned 与预算未校准告警）。
- 附加：`& $Python -X utf8 -m unittest tests.test_doctor` → **0**（23 条）；`& $Python -X utf8 -m unittest tests.test_supervisor_budget` → **1**（15 条中两条配置写入用例报 `E_INTERNAL: /agents.json: cannot write configuration`；不在 r3 六条内，未改）。
- `git diff --check -- src/codist/closure.py src/codist/closure_model.py tests/test_supervisor_queue.py tests/test_supervisor_wake.py` → **0**。

## 行数与写集

按物理行计数；终值用 PowerShell UTF-8 行计数及 Python `splitlines()` 双算一致。

| 生产文件 | 轮前 | 轮后 | 净变化 |
|---|---:|---:|---:|
| `src/codist/closure.py` | 1469 | 1469 | 0 |
| `src/codist/closure_model.py` | 902 | 902 | 0 |
| `src/codist/test_isolation.py` | 144 | 143 | −1 |
| `src/codist/supervisor_wake.py`（未改） | 400 | 400 | 0 |
| `src/codist/doctor.py`（未改） | 1380 | 1380 | 0 |
| `src/codist/supervisor_close_packet.py`（未改） | 60 | 60 | 0 |

- 本轮写入：上表前三个模块、`tests/test_m10_runtime.py`、本回执。M17 与 wake 夹具沿用轮前工作树。未加跳过或预期失败，未放宽既有断言，未转移生产逻辑到测试。
- **超出写集的改动：无。** 未修改 T01/T03/T04 或受保护目录（本回执是明确例外）。
- **自评审：未跑。** `codex exec -m gpt-6.2-astra -c 'model_reasoning_effort="high"' -s read-only -C . -` 退出 **1**，初始化 app-server 时访问被拒；未生成评审结论。
