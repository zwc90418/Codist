# DRW-0054 / T02 / revision 1 施工回执

**结论：REQ-192 / AC-218 的代码与离线证明已交付，待独立复评。** C-01～C-08 和四个回归套件的最终命令均退出 0；施工文件未超限。只读评审客户端启动失败，没有独立评审结论，不声明已验收。

## 判据与反证

反证均通过内存变异实跑，未修改磁盘源码。C-01～C-08 依次观察到 1、8、1、1、6、1、1、1 个预期断言失败，变异驱动退出 0。

- **C-01｜仓外 spool 与日志。** `src/codist/channel_adapter.py:288` 选仓外 TEMP，`src/codist/channel_adapter.py:299` 创建私有 spool 和继承常规权限的持久日志目录；`src/codist/worker.py:147` 按偏移实时 drain，并在完成或异常路径补读。`tests/test_m10_dispatch_wiring.py:1055` 验证父环境不变、仓内通道目录只有两份日志，历史可枚举目录原样保留；成功、非零退出和 runner 抛异常均保留最终日志并清理 spool。W-05 穿过真实 `review_once`：原字节、恰好 1 MiB、超限且无备用、超限且有备用均有对照；超限不改进程成功态、不截断、不回退到刻意写入的合法 stdout。**反证：**将 `src/codist/channel_adapter.py:332` 的 `>` 改为 `>=`，恰好 1,048,576 字节子例变红。
- **C-02｜逐项诊断。** 只读复用 `src/codist/doctor.py:347` 与同组预检条目、`tests/test_m10_preflight.py:121`，断言逐项状态与可执行 fix。**反证：**跳过 `review-model` 注册，预检项目闭集断言变红。
- **C-03｜预检早停。** 保留 `src/codist/worker.py:256` 的拒绝分支，`tests/test_m10_preflight.py:161` 断言拒绝后无选组、探针、runner、子进程或账本追加。**反证：**去掉 `src/codist/worker.py:263` 的抛错，命中继续派工哨兵。
- **C-04｜子进程 TEMP 与生效棘轮。** 保留 `src/codist/channel_adapter.py:48` 和 `src/codist/worker.py:261`；`tests/test_m10_preflight.py:247` 验证默认 400 行拒绝、获准 500 行生效，真实子进程的三个 TEMP 键均仓外且父环境不变。**反证：**从 `src/codist/channel_adapter.py:52` 去掉 TEMP 覆盖，子进程路径断言变红。
- **C-05｜先拒非法 env。** `src/codist/channel_adapter.py:260` 保留 fake 快返和 I/O 前的结构校验；`tests/test_m10_preflight.py:600` 验证无效映射、键、值与 NUL。**反证：**跳过 `src/codist/channel_adapter.py:267` 的判据，非法值穿过 fake 快返，且执行上下文被调用。
- **C-06｜枚举门禁。** `src/codist/worker.py:264` 在预检成功后、配置和探针前调用原 `_protected`；`tests/test_m10_dispatch_wiring.py:1177` 对同一隔离仓注入 `os.scandir` 权限错误：CLI 与 `tick → validated_prepare → worker.prepare` 分别保留 `BLOCK_WORKER_DENYLIST` 和相对路径，探针、执行、子进程、启动、账本追加与预算扣次均为零；顶层 `run/` 同类错误仍能完成 prepare。**反证：**跳过 `src/codist/worker.py:265` 守卫，CLI 不再提前拒绝。
- **C-07｜创建侧拒仓内父路径。** `src/codist/channel_adapter.py:289` 在创建前拒绝，`src/codist/worker.py:393` 原样带出 `E_FIELD_OUT_OF_RANGE`。`tests/test_m10_dispatch_wiring.py:1222` 只在执行期注入仓内 TEMP；真实适配器被调用，没有瞬态目录或 runner 调用。**反证：**跳过父路径守卫，命中 runner 哨兵。
- **C-08｜输出与收据。** `src/codist/channel_adapter.py:316` 在 spool 清理前完成验证与结果交付；`src/codist/channel_adapter.py:325` 保留 Codex 终态和请求绑定。`tests/test_channel_adapter.py:153` 与 `tests/test_channel_adapter.py:357` 分别确认 custom-cli 通过真实消费者拿到字节、Codex 拿到已验证答案和从 runner 原收据计算的规范哈希，两路返回时 spool 已清理；无有效 Codex 收据时也不回读旧位置。**反证：**把 `src/codist/channel_adapter.py:339` 的已验证消息换成空字节，消费者不再返回 `verified_output`。

## 行数

| 文件 | 开工 | 交付 | 合同上限 |
|---|---:|---:|---:|
| `src/codist/worker.py` | 458 | 464 | 489 |
| `src/codist/channel_adapter.py` | 449 | 474 | 475 |
| `tests/test_m10_dispatch_wiring.py` | 1,039 | 1,240（+201） | +225 |
| `tests/test_channel_adapter.py` | 694 | 708 | 迁移旧路径断言 |

行数用 PowerShell 物理行与换行计数交叉核对。

## 命令输出

系统 `py` 无注册解释器；在验证进程内将 `py` 别名绑定到 Python 3.12.9，并设置 `PYTHONPATH=src` 与本机 IANA 时区库。下列目标逐条通过 `py -B -X utf8 -m unittest <目标>` 运行。

| 项 | 目标 | 最终摘要 |
|---|---|---|
| C-01 | `tests.test_m10_dispatch_wiring.DispatchWiring.test_dispatch_spool_is_external_and_logs_remain_readable` | Ran 1 test · OK · exit 0 |
| C-02 | `tests.test_m10_preflight.Preflight.test_preflight_reports_each_item` | Ran 1 test · OK · exit 0 |
| C-03 | `tests.test_m10_preflight.Preflight.test_preflight_blocks_channel` | Ran 1 test · OK · exit 0 |
| C-04 | `tests.test_m10_preflight.Preflight.test_dispatch_injects_external_temp_and_effective_line_limit` | Ran 1 test · OK · exit 0 |
| C-05 | `tests.test_m10_preflight.Preflight.test_invalid_env_rejected_before_fake_or_io` | Ran 1 test · OK · exit 0 |
| C-06 | `tests.test_m10_dispatch_wiring.DispatchWiring.test_dispatch_scan_denies_unreadable_nonruntime` | Ran 1 test · OK · exit 0 |
| C-07 | `tests.test_m10_dispatch_wiring.DispatchWiring.test_dispatch_rejects_unsafe_spool_parent` | Ran 1 test · OK · exit 0 |
| C-08 | `tests.test_channel_adapter` | Ran 11 tests · OK · exit 0 |

- 图纸 C-06 的 `test_dispatch_scan_denies_unreadable_non_runtime` 是同一方法的别名；按图纸拼写单跑也为 `Ran 1 test / OK / exit 0`。
- `tests.test_m10_dispatch_wiring`：`Ran 40 tests / OK / exit 0`（原 36 项、新 3 项及图纸别名）。
- `tests.test_m10_preflight`：`Ran 28 tests / OK / exit 0`（只读复跑）。
- `tests.test_worker_contract`：`Ran 182 tests / OK (skipped=1) / exit 0`。
- `tests.test_channel_adapter` 回归复跑：`Ran 11 tests / OK / exit 0`；`tests.test_review_channel.ReadonlyReviewOnce`：`Ran 7 tests / OK / exit 0`。
- 已跟踪施工文件的 `git diff --check` 退出 0。试跑期间 C-08 的 Windows 进程树超时断言曾偶发得到 `process_launch_failed`；未确认底层原因，最终门禁及回归两次原命令均绿，未改超时判据或进程树代码。

## 写集确认

只改四个施工文件及本回执。未动 T01 的 judge、tick 语义；未改 `supervisor_*.py`、`plan_model.py`、`ledger_*.py`、`submit.py`、`doctor.py`、`review_channel.py`、`tests/test_m10_preflight.py`、ARCH、图纸、账本、历史 channel 目录、既有 `run/` 文件或 `gates.log`。未暂存、未提交、未启用宿主 Goal。`tests.test_supervisor_wake` 的两条已知失败未复跑或修改。

## 未决事项

- **独立评审待补。** 已按合同尝试 `gpt-6.2-astra / high / read-only`，提示由 stdin 传入。PowerShell 脚本 shim 被执行策略拒绝，改用同一 CLI 的 CMD 启动器后退出 1：`failed to initialize in-process app-server client: 拒绝访问。 (os error 5)`。`astra-self.md` 为 0 字节，无评审结论；未切换可写沙箱。请在可启动评审客户端的环境从仓库根复跑 `codex.cmd exec -m gpt-6.2-astra -c 'model_reasoning_effort="high"' -s read-only -C . -o dispatch/DRW-0054/T02/astra-self.md -`。
- **ARCH 棘轮待督导登记。** `py -B -X utf8 -m codist.arch check arch/ARCH-0001.md` 退出 2：`supervisor_judge 506→706`、`worker 457→464`、`channel_adapter 450→474` 均报 `E_ARCH_RATCHET_GROWTH`。两个 T02 文件在图纸上限内；ARCH 基线审批不在本班写权内，留给督导随升版结算。
