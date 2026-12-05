**结论：T03 暂不收口。** 首轮 6 项中，3 项已关闭，2 项归督导遗留，1 项测试缺陷未关闭；另发现 1 项公共服务入口的缓存缺陷。以下为只读静态评审，未修改文件，未运行测试套件。

**代码与测试 Finding**
- **P2｜R1-P2-3 未关闭：四层都比较了字节，但比较的不是同一时刻。** `tests/test_ledger_query.py:1823` 和 `tests/test_ledger_query.py:1853` 分别启动四个读取真实墙钟的子进程；`tests/test_ledger_query.py:1858` 的 `sub_now` 是最后一个子进程退出后才采样的。例如，两次 L4 调用若跨过上海时间 **2027-01-01 00:00**，夹具中到期日为 `2026-12-31` 的架构债会新增 `deadline_passed`，即使删缓存完全正确，字节也会不同。现有 `NOW` 与 `+08:00` 断言应保留；子进程也应通过测试启动器注入同一个 `NOW`，与同一时刻的进程内结果比较。
- **P2｜新增：公共 L4 入口接受跨请求、跨根目录复用的 P2 缓存。** `src/codist/ledger_close.py:365` 的 `project_l4` 接受调用方持有的列表；`src/codist/ledger_close.py:160` 命中后直接取首项，不核对 `root`。先在没有 P2 表的工作区 A 使用空列表，再把同一列表传给存在未豁免 P2 的 close 工作区 B，B 就会沿用 A 的“表不存在”，返回 `p2_blocks_closure=false`。这不影响自行创建列表的 `rebuild_all` 或 CLI，但会让公开服务入口静默漏报阻塞债。共享快照应限于一次重建的私有调用链，不由公共入口接收。

**首轮逐项核对**

| 首轮项 | 判定 | 静态证据 |
|---|---|---|
| R1-P1 无 HEAD 完整截尾 | 督导遗留，不计代码缺陷 | `src/codist/ledger_query.py:73` 仅在 HEAD 存在时有尾锚可比。无可信尾锚时，合法短链与删去完整尾事件后的同一前缀不可区分。`tests/test_ledger_query.py:2006` 已补上有后继段、因而可检出的归档尾行截断；不能据此宣称任意截尾均可检出。 |
| R1-P2-1 L2/L4 重读 | 原项已关闭 | `src/codist/ledger_view.py:387` 每次 `rebuild_all` 新建缓存；`tests/test_ledger_query.py:1803` 对正序、逆序均断言只读一次，并核对同一债项在两层的结果。新增问题限于公共入口暴露缓存。 |
| R1-P2-2 可变层列表 | 已关闭 | `src/codist/ledger_view.py:383` 先取元组快照，再校验并遍历同一快照；`tests/test_ledger_query.py:1788` 在加载期间把 `3` 改成 `5`，断言仍只返回 L3。 |
| R1-P2-3 子进程字节一致 | 未关闭，P2 | 已补齐全部四层的原始字节比较；仍未固定子进程时钟，见首条 finding。 |
| R1-P2-4 帮助断言 | 本轮覆盖已补，原文件归督导 | `tests/test_ledger_query.py:1819` 已检查 `{1,2,3,4}`。`tests/test_ledger_view.py:279` 仍只匹配帮助说明中的 `{1,2,3}`，不能单独保护四层 metavar；该文件不在本轮派工写集。 |
| R1-P3-1 验链前禁读 | 已关闭 | `tests/test_ledger_query.py:1937` 合并债务表和归档正文路径；`tests/test_ledger_query.py:1970` 在两种 `open` 守卫内直接调用 `rebuild_all`，并核对 `E_SEGMENT_TAMPERED`。 |

**其余核查：** 四个生产模块实测行数依次为 `ledger_view` 399、`ledger_close` 399、`ledger_query` 392、`ledger` 143，均未超过 400；未见新增反向导入。正常重建路径先校验层号、再验链、最后投影；仅选 L1/L3 不读 P2，单选 L4 时先判 close 再读债表。评审时 `dispatch/DRW-0026/T03/report.md` 尚不存在，因此两项督导遗留均不能标为“已落盘交接”。

P0=0, P1=0, P2=2, P3=0