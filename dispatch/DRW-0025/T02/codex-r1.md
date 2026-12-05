**verdict：`fail`。P0：0；P1：3；P2：5；P3：0。** 本次只读检查，未修改文件，未运行测试套件。不能收口的主要原因是：停机信号可能让督导自锁，正常的并发 `logs` 查询可能在 Windows 上导致督导退出，锁文件的路径检查也未封住链接替换。

**评审发现**
| 级别 | 位置 | 问题事实与修复建议 |
|---|---|---|
| [P1] | `src/codist/supervisor_loop.py:305` | 信号处理器调用 `Event.set()`。在本项目使用的 CPython 3.12 中，`Event.wait()` 和 `set()` 使用同一把非重入锁；若信号恰在主线程持锁时到达，处理器会等自己释放锁。把等待拆成 50 ms 解决了长等待，却不能解除这种死锁。处理器应只记录停止标记，由普通循环在短等待边界读取。 |
| [P1] | `src/codist/supervisor_loop.py:212` | `logs` 在 `src/codist/supervisor_loop.py:222` 持有普通读句柄。Windows 上该句柄未共享删除权限，此时轮转的 `os.replace` 可报 `PermissionError`，异常会直接退出持锁的督导。读侧也把检查和打开分开，存在轮转期间文件名暂时消失的窗口。应让读取与替换可以并发，处理轮转窗口，并验证查询期间督导仍存活。 |
| [P1] | `src/codist/supervisor_loop.py:140` | `is_symlink()` 检查与 `os.open()` 分离；后续截断的是打开的对象，而不一定是检查过的对象。祖先目录也未拒绝 Windows junction；`logs` 只检查末级文件。应绑定已验证的项目内目录和文件句柄，拒绝 symlink/reparse point，再通过已验证句柄操作。 |
| [P2] | `tests/test_supervisor_loop.py:158` | `proc4` 复用 `proc3` 已留下锁、心跳、日志的目录，`_wait_ready()` 仅凭三个文件存在即可返回。因此强杀可能发生在 `proc4` 获锁之前，随后 `proc5` 成功不能证明“杀死持锁者后可重入”。应等待属于 `proc4.pid` 的本轮就绪证据；首轮快照也应等首个 tick 的日志写完。 |
| [P2] | `src/codist/supervisor_loop.py:211` | 单条序列化记录大于 `max_bytes` 时，空文件直接写入超限；非空文件轮转后仍把超限记录完整写进新文件。应在改变任一文件前处理超限单条，并验证当前文件和 `.1` 均不超过上限。 |
| [P2] | `src/codist/supervisor.py:56` | 超过解释器十进制转换位数限制的纯数字串能通过 `isascii()`、`isdigit()`，随后 `int(raw)` 抛未捕获的 `ValueError`。`--tail` 与 `--max-ticks` 都会产生 traceback，而不是退 2 报 `E_FIELD_OUT_OF_RANGE`。应在公共解析函数中转换该异常，并验证日志不变。 |
| [P2] | `src/codist/supervisor_loop.py:147` | 获取 OS 锁时，**所有** `OSError` 都映射为 `E_SUPERVISOR_ALREADY_RUNNING`。这会把文件系统或锁服务故障误报为另一个实例存活。应只将明确的锁竞争错误映射为该码，其余按系统故障处理，不新增错误码。 |
| [P2] | `src/codist/supervisor_loop.py:278` | 按字段和方法合计，`SupervisorLoop` 有 16 个不同的实例字段、9 个直接声明的方法，共 25 个成员，超过图纸上限 24。可在修复停机时去掉冗余的 `_stop_event`，并把成员计数口径写入规模收据。 |

**已核实的证据**
- 图纸 rev1 机器块哈希复算为 `bfc7db209fc36478d7e8e136bdd4e8b0029a6bc5687476da0d23b45e02897c3e`。本次只判 `AC-198/c1`、`c5`，未把 T03 的四个 case 算作缺陷。
- 锁确实使用 Windows 非阻塞 `msvcrt.locking` 或 POSIX 非阻塞 `flock`，不靠 PID 判活，获得锁后才写元数据。时钟、睡眠和停止回调均可注入；心跳使用同目录临时文件、`fsync`、`os.replace`。C-03 同时检查 `Ledger.append` 零调用和 `ledger/` 文件字节不变；2 秒 tick 使用假睡眠。日志使用规范键序，指定 `--tail` 时从尾部分块读取，够数即停。
- 七个授权文件逐一核对：服务、CLI、新测试分别为 **394 / 171 / 387 行**；两个生产文件最长函数分别为 **38 / 31 行**，服务无反向导入。顶层和三个已实现子命令均禁用长选项缩写，保留 `doctor` 截获 `parse_args` 的路径。预算测试只改 `tests/test_supervisor_budget.py:255`；另两份基线测试只动常量与注释。AST 枚举与基线精确相等，均为 **470**；旧 463 项内容和顺序不变，新增 7 项均由 `REQ-172` 认领，冻结摘要复算一致，无新增错误码。
- `dispatch/DRW-0025/T02/run/gates.log:1` 的 **16 条记录与 16 个 `.out` 一一对应，SHA-256 全部匹配**。C-01 是真实 CLI 因 `run` 未实现触发的 `AssertionError`，不是导入失败；最终 `02c/03c/04c` 各 1 例通过，`05d` 为 **31/31**，`06` 记录退出 0，仍有 `W_ARCH_PLANNED_MATERIALIZED`、`W_ARCH_BUDGET_UNCALIBRATED` 两项告警。
- **`05e` 的唯一失败确实与 T02 无关，但 R1 门禁仍未通过。** `src/codist/review.py:830` 在无旧配置时只执行 `probe`；`tests/test_agents_config.py:172` 仍期待两次调用，与 `dispatch/M9/REVIEW-PATH/report.md:59` 的说明吻合。`05e` 为 **37 例、1 失败、退出 1**；`05d` 不能替代 `dispatch/DRW-0025/T02/ruling-1.md:31` 要求的五模块全绿收据。应由督导处理外部冲突或明确裁定，不应由 T02 越权改测试。另，账本两条差异是督导的 T01 完成、T02 激活事件，不是 T02 空转写账，也不是 REVIEW-PATH 报告所列的代码改动。

```json
{
  "verdict": "fail",
  "findings": [
    {
      "severity": "P1",
      "path": "src/codist/supervisor_loop.py:305",
      "evidence": "信号处理器调用 Event.set()，可能重入被同一主线程持有的 Event 非重入条件锁，导致停机永久阻塞。50 ms 分片不能消除此窗口。",
      "fix": "信号处理器只记录停止标记，由普通循环在短等待边界检查。"
    },
    {
      "severity": "P1",
      "path": "src/codist/supervisor_loop.py:212",
      "evidence": "Windows 普通日志读句柄与 os.replace 轮转冲突，未处理的 PermissionError 会使督导退出；读取侧也存在轮转期间检查与打开之间的竞态。",
      "fix": "使日志读取与轮转共享语义兼容，处理文件切换窗口，补充并发查询时督导仍存活的验证。"
    },
    {
      "severity": "P1",
      "path": "src/codist/supervisor_loop.py:140",
      "evidence": "路径检查与打开不是同一操作，后续截断对象未绑定到已检查对象；祖先目录的 Windows junction 及日志读取的祖先链接也未被拒绝。",
      "fix": "绑定可信目录与文件句柄，拒绝 symlink 和 reparse point，仅操作身份已验证的对象。"
    },
    {
      "severity": "P2",
      "path": "tests/test_supervisor_loop.py:158",
      "evidence": "强杀前的就绪检查可被上一实例遗留的三个文件满足，无法证明被杀进程已经取得锁。",
      "fix": "等待与 proc4.pid 绑定的本轮就绪证据后再强杀；首轮稳定快照也应等待首个 tick 写完。"
    },
    {
      "severity": "P2",
      "path": "src/codist/supervisor_loop.py:211",
      "evidence": "单条记录大于 max_bytes 时，直接写入或轮转后写入均会使当前日志超限。",
      "fix": "在轮转或写入之前处理超限单条，并检查两个日志文件的大小上界。"
    },
    {
      "severity": "P2",
      "path": "src/codist/supervisor.py:56",
      "evidence": "超长 ASCII 数字通过字面检查后，int(raw) 可抛未捕获的 ValueError，破坏 --tail 和 --max-ticks 的退 2 错误契约。",
      "fix": "在公共解析处将转换失败映射为 E_FIELD_OUT_OF_RANGE，验证退出码与日志不变。"
    },
    {
      "severity": "P2",
      "path": "src/codist/supervisor_loop.py:147",
      "evidence": "全部锁系统调用 OSError 都被报告为已有实例，包括非竞争性的系统故障。",
      "fix": "仅映射平台明确的锁竞争错误；其他错误走既有系统故障路径。"
    },
    {
      "severity": "P2",
      "path": "src/codist/supervisor_loop.py:278",
      "evidence": "按字段与方法合计，SupervisorLoop 有 16 个实例字段和 9 个直接声明方法，共 25 个成员，超过 24。",
      "fix": "去除冗余停机状态或减少成员，并以明确的字段加方法口径复核。"
    }
  ],
  "summary": "P0=0，P1=3，P2=5，P3=0。16 份输出哈希全部匹配，最终 C-02/C-03/C-04、05d 和架构检查记录为绿，但不能覆盖上述并发、边界和取证缺口。05e 的唯一失败来自既有 REVIEW-PATH 改动，不归责 T02；R1 要求的五模块退出 0 仍未满足。仅只读核查，未修改文件，未运行测试套件。"
}
```