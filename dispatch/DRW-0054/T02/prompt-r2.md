# T02 r2 施工合同（DRW-0054 / T02 / revision 1）

r1 独立评审（`astra-r1.md`）结论 **reject**：C-06、C-07、1 MiB 交付合同判 pass；四条要修。**先读评审全文**，它给了文件:行与反例，不要凭本文件转述施工。

## 1. P1｜启动早败也要留下两份日志

适配器先建日志目录，但 `process_tree` 先解析可执行文件、后打开日志：探针通过后若可执行文件不可用，返回 `process_launch_failed` 时两个日志路径都不存在——「失败也保留已有证据」被打破。现有异常子例先写齐日志再抛错，抓不到这条。

要修：**启动早败（任何早于子进程真正启动的失败）也必须留下两份可读的普通日志**，不覆盖已有内容、不改原失败码（`process_launch_failed` 保持）。新增用例：选组后让可执行文件不可用，断言零子进程、两份日志可读、spool 已删。删掉这条保障必须变红。

## 2. P1｜子进程临时文件必须归本轮所有

`channel_adapter` 把子进程的 `TEMP/TMP/TMPDIR` 指向**共享的仓外 parent**，而私有 spool 是另一条路径；真实 `review_channel.review_once` 不传 `env`，于是子进程在共享目录留下的临时文件不随本轮清理。

要修：先建私有 spool，再用**spool 路径**构造子进程 TEMP 环境；父环境仍不变。把 `tests/test_m10_dispatch_wiring.py` 里「等于 spool 父目录」的断言改成验**本轮所有权**：让不传 `env` 的 runner 在 TEMP 留一个普通临时文件，成功与异常返回后都断言它已消失、父环境未变。恢复指向共享 parent 必须变红。

## 3. P2｜内存分支忽略消费者的 `max_bytes`

`channel_adapter.py:417` 的内存分支直接返回全部字节，不看消费者给的 `max_bytes`；文件分支最多返回上限 + 1 字节。这是**读取边界退化**（旧行为不存在）。

要修：内存分支保留调用方更小的 `max_bytes` 边界，且不触发 stdout 回退。用例：4 KiB 输出配 `max_bytes=32`，断言交付不超过 33 字节；删掉该限界变红。

## 4. P2｜反证独立性

`tests/test_m10_dispatch_wiring.py` 把 CLI 与常驻两个入口串在一个用例里，前一断言失败会遮住后一入口；C-07 只在返回后查残留，证不了"没创建"。

要修：两个入口拆成**可分别报告的**子例（删掉扫描守卫时两处都要红）；C-07 夹具记录**实际 spool 创建调用**，把父路径拒绝挪到创建之后（即使随后清理）也必须红。

## 5. 预算（硬约束，先量后写）

| 文件 | 现 | 上限 |
|---|---:|---:|
| `src/codist/channel_adapter.py` | 473 | **475** |
| `src/codist/worker.py` | 464 | 489 |
| `tests/test_m10_dispatch_wiring.py` | 1240 | 1264（合同 ≤+225） |
| `tests/test_channel_adapter.py` | 700 | 无新上限 |

`channel_adapter` 只剩 **2 行**余量、接缝测试只剩 **24 行**。两条 P1 必须靠**重排 + 等价压缩**装下（先建 spool 再建 env 本来就是重排，净增应接近 0）；日志保障优先用已有变量与既有异常路径。若确实装不下，**停手**并在回执写 `propose(...)` + 精确差几行 + 你验证过的等价压缩点，不要越线、不要删既有断言。

**禁写**：`supervisor_*.py`、`plan_model.py`、`ledger_*.py`、`submit.py`、`doctor.py`、`review_channel.py`、`process_tree.py`、`tests/test_m10_preflight.py`、ARCH、图纸、账本、`dispatch/**`（除 `report.md`）。

## 6. 必跑证据

- 8 条 C-01..C-08 原命令（图纸第 480–600 行）
- `tests.test_m10_dispatch_wiring`（应 ≥40，含新子例）
- `tests.test_m10_preflight`（只读回归）
- `tests.test_channel_adapter`、`tests.test_worker_contract`
- `channel_adapter`/`worker`/接缝测试的物理行数
- 每个修复点的反向判据（删哪行变红，实跑）

## 7. 回执

`dispatch/DRW-0054/T02/report-r2.md`。结论先行 → 四条逐条「改哪行 / 断言 / 反证」→ 行数表 → 套件输出 → 未动项确认。评审由督导发起；你尝试自评审若仍报 `os error 5` 如实记录即可。
