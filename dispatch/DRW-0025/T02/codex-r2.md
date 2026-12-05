**verdict：`fail`。T02 自身：P0=0，P1=5，P2=3，P3=0。** `05g` 的外部失败不计入这 8 条发现。以下是只读静态复核结果；未修改文件，未运行测试套件。

**r1 八项复核**

| r1 项 | 结论 | 核对结果 |
|---|---|---|
| P1-1 信号重入 | 已修复 | `request_stop` 只写属性；默认等待使用单调时钟和最长 50 ms 的短睡眠，不再进入 `Event` 锁。 |
| P1-2 Windows 日志轮转 | 原故障已修复 | 日志读写句柄共享删除，轮转使用句柄重命名，并有双读句柄收据。但查询跨轮转仍可能重复返回记录，见发现 6。 |
| P1-3 路径与打开分离 | **未彻底修复** | 新负例覆盖了 `run/supervisor` 是链接的情况，没有覆盖显式项目根在进入 `_pin_dir` 前已被解析的情况；锁身份也未绑定到整个运行期。 |
| P2-1 强杀前就绪 | 已修复 | `_wait_ready` 核对锁和心跳的 PID、心跳 tick，以及该 PID 的启动记录之后出现的 tick，不再凭旧文件判就绪。 |
| P2-2 单条日志超限 | 原故障已修复 | 单条记录先压缩，仍超限则在碰盘前拒绝。但已有文件大于新上限时，`.1` 仍可超限，见发现 7。 |
| P2-3 超长数字 | 已修复 | 两个 CLI 参数共享捕获 `int(raw)` 转换错误的路径；负例同时断言退 2、错误码和日志不变。 |
| P2-4 锁错误误分类 | 已修复原问题 | 不再把所有 `OSError` 报为已有实例；`ENOLCK` 走 `E_INTERNAL`，有定向断言。 |
| P2-5 成员数 | 已修复 | `SupervisorLoop` 为 6 个直接方法、14 个实例字段，共 20，未超过 24。 |

**T02 剩余与新发现**

1. **[P1] `src/codist/supervisor.py:122` — 显式项目根的链接被提前解析。** `run` 和 `logs` 都调用 `agents_config.project_root`；`src/codist/agents_config.py:83` 返回 `explicit.resolve()`。因此，当 `--root` 本身是链接时，`_pin_dir` 检查的是目标目录，不能拒绝操作员给出的链接；`run` 随后会在目标项目写锁、心跳和日志。应保留原始入口，在解析配置或写入前完成无跟随校验；两条 CLI 都应覆盖“根本身是链接且目标未变”的负例。([docs.python.org](https://docs.python.org/3.12/library/pathlib.html))
2. **[P1] `src/codist/supervisor_loop.py:216` — POSIX 单实例锁与后续写入可指向不同目录。** 打开锁文件后即退出 `_pin_dir`；心跳和日志之后按路径重新定位目录。如果运行中的 supervisor 目录被移走并重建，第一个进程仍锁着旧文件，第二个可锁住新文件，而两个进程都向新目录写。应将项目排他权绑定到不随运行目录重建而变化的对象，并让同一轮写入使用已验证的目录身份。仅延长旧锁文件 fd 的寿命不够。([man7.org](https://man7.org/linux/man-pages/man2/flock.2.html))
3. **[P1] `src/codist/supervisor_loop.py:227` — 常规文件校验不能防止误截断硬链接目标。** 锁文件通过类型校验后直接 `ftruncate`，没有检查已打开对象的链接数。若该锁名与其他项目文件是硬链接，被截断的是同一份内容；追加日志也有同类风险。应在可写句柄上拒绝多链接对象，确保运行目录写权限受控，并断言拒绝时原文件字节不变。([man7.org](https://man7.org/linux/man-pages/man2/link.2.html))
4. **[P1] `src/codist/supervisor_loop.py:140` — POSIX 特殊文件可能在校验前永久阻塞。** `os.open` 未使用 `O_NONBLOCK`，`S_ISREG` 却在打开后才检查。日志或待校验的心跳路径是 FIFO 时，没有对端即可让 `logs` 或持锁的 `run` 停在 `open`，到不了拒绝分支。应非阻塞打开、在同一 fd 上验型，并将 FIFO 无对端的写打开错误映射为输入拒绝。([man7.org](https://www.man7.org/linux/man-pages/man7/fifo.7.html?utm_source=openai))
5. **[P1] `src/codist/supervisor_loop.py:184` — Windows 普通心跳读取仍可能终止督导。** 心跳使用无重试的 `os.replace`；若读者持有不共享删除的目标句柄，替换可因共享冲突失败。异常清理后直接上抛，退出运行循环。`tests/test_supervisor_loop.py:96` 的就绪轮询本身就在读这个文件。应给内建读者使用兼容句柄，并让发布端对短暂共享冲突有界重试或延后发布；保留上一份完整心跳，验证读者在场时督导仍存活。([learn.microsoft.com](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew?WT_mc_id=SEC-MVP-5005282&utm_source=openai))
6. **[P2] `src/codist/supervisor_loop.py:313` — 一次 `logs` 查询可能把同一代日志读两遍。** 先读当前文件、关闭，再按名字打开 `.1`。若两步之间发生轮转，第二次打开的就是刚读完的文件；`--tail` 可返回重复事件并漏掉较早记录。现有持句柄用例验证写者不报错，没有验证查询结果。应按打开文件的身份取得一致的两代视图或有界重试，并断言跨轮转查询不重复。
7. **[P2] `src/codist/supervisor_loop.py:271` — 较小上限不能约束已有日志。** 若当前文件本就大于本次 `max_bytes`，下一条正常记录会把它原样轮转为超限的 `.1`。现有 16 字节用例在触盘前就拒绝了新记录，未经过此分支。应明确已有超限文件的迁移或拒绝策略，并用“旧文件超限、新记录本身合法”验证两份文件的后置条件。
8. **[P2] `src/codist/supervisor_loop.py:375` — 等待期间观察到的停止回调结果会丢失。** `_wait_next_tick` 发现 `stop_check()` 为真时仅结束等待；`run` 在开始下一轮前再次调用它。若回调只报告一次停止，第二次为假，循环就会再执行 tick。应把首次非空停止原因返回给主循环或锁存，并覆盖只返回一次 `True` 的回调。

**规模与收据**

三个文件复算为 **395 / 176 / 384 行**，两个生产文件最长函数分别为 **26 / 31 行**。能力基线为 **470 条**，内容摘要为 `0f9fe5a0a5ee3a9edd270080eb45026c08cc32e25ed8681cb0ba7174c66e9d7f`，与本轮冻结常量一致。授权写集为 7 个文件；共享工作树另有未提交改动，不能仅凭 `git status` 将其归责 T02。

`gates.log` 的 **22/22** 个输出 SHA-256 匹配。`01` 是真实 CLI 断言失败；`02d/03d/04d` 均退 0，`05f` 为 **31/31**，`06b` 退 0、仍有施工期架构告警。`05g` 为 **37 例、1 失败**：`tests/test_agents_config.py:172` 期望通道调用 2 次，实际 1 次，与 `REVIEW-PATH` 已记录的行为变化一致。**这是需督导裁定的五模块门禁阻塞，不是本次 `fail` 的理由；即使单独处置它，T02 自身仍未清零。**

```json
{
  "verdict": "fail",
  "findings": [
    {
      "severity": "P1",
      "path": "src/codist/supervisor.py:122",
      "evidence": "run 和 logs 都在无跟随目录校验之前解析显式项目根，导致根本身是链接时仍接受其目标。",
      "fix": "在解析配置和写入前校验原始根入口，覆盖两条 CLI 对根链接的拒绝及目标不变。"
    },
    {
      "severity": "P1",
      "path": "src/codist/supervisor_loop.py:216",
      "evidence": "POSIX 锁绑定旧文件，心跳和日志却重新定位目录；运行目录被重建后可有两个持不同锁的督导写同一新目录。",
      "fix": "将排他权绑定到稳定项目对象，并让运行期写入使用同一已验证目录身份。"
    },
    {
      "severity": "P1",
      "path": "src/codist/supervisor_loop.py:227",
      "evidence": "锁文件即使是其他文件的硬链接也会通过常规文件检查并被截断；日志追加亦未检查链接数。",
      "fix": "在可写句柄上拒绝多链接对象，约束目录写权限，并验证拒绝时原文件字节不变。"
    },
    {
      "severity": "P1",
      "path": "src/codist/supervisor_loop.py:140",
      "evidence": "POSIX 阻塞打开先于 fstat，FIFO 可使日志查询或持锁督导无法到达常规文件检查。",
      "fix": "非阻塞打开后在同一 fd 上验型，并处理无对端 FIFO 的写打开错误。"
    },
    {
      "severity": "P1",
      "path": "src/codist/supervisor_loop.py:184",
      "evidence": "Windows 心跳替换遇到不共享删除的读句柄时，共享冲突会从 run 循环逸出。",
      "fix": "统一内建心跳读取的共享模式，对瞬时替换冲突有界重试或延后发布，并验证督导持续运行。"
    },
    {
      "severity": "P2",
      "path": "src/codist/supervisor_loop.py:313",
      "evidence": "轮转发生在两次按名打开之间时，当前文件及备份读取可命中同一代日志，导致结果重复。",
      "fix": "按文件身份取得一致的两代视图或重试，增加跨轮转查询内容断言。"
    },
    {
      "severity": "P2",
      "path": "src/codist/supervisor_loop.py:271",
      "evidence": "已有当前文件大于新 max_bytes 时，追加合法记录会留下超限的备份。",
      "fix": "定义已有超限文件的迁移或拒绝策略，验证两份文件的大小后置条件。"
    },
    {
      "severity": "P2",
      "path": "src/codist/supervisor_loop.py:375",
      "evidence": "等待循环消费一次性 stop_check 真值后未传递停止原因，主循环再次调用可得到假并继续执行。",
      "fix": "返回或锁存首次停止原因，验证一次性停止回调不会产生额外 tick。"
    }
  ],
  "summary": "P0=0，P1=5，P2=3，P3=0。r1 的信号 Event 死锁、Windows 日志共享冲突、旧 PID 就绪误判、单条超限、长数字转换、锁错误全量误分类和成员数超限均已针对性修复；路径身份防护未闭合，另有运行与查询边界缺陷。22/22 个收据哈希匹配，05f 为 31/31。05g 的 37 例中唯一失败来自既有 REVIEW-PATH 的 test_agents_config.py:172，由督导裁定五模块门禁，不计入 T02 缺陷。只读复核，未修改文件，未运行测试套件。"
}
```