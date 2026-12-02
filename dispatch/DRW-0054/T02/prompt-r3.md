# T02 r3 施工合同（DRW-0054 / T02 / revision 1）

r2 独立评审（`astra-r2.md`）结论 **reject**：启动早败日志、反证独立性 **pass**；剩 **1 条 P1 + 1 条 P2**，**两条都出在 r2 自己的修法里**。先读评审全文再动手。

## 1. P1｜把轮次前缀收紧到内部固定值

r2 为区分 probe/dispatch 引入了"内部轮次环境标记"（`channel_adapter.py:55` 的 `round_temp_env`），但返回对象是可被 Python 调用方改写的：把它的 `prefix` 改成指向仓内的绝对路径，第 292 行只校验 TEMP 路径、第 302 行却把**未验证的前缀**交给 `TemporaryDirectory`——spool 就不在仓外了。

要修（评审建议）：**创建前只接受内部固定的命名前缀，不把调用方可改的路径文本传给目录创建**；执行期对"被改写的轮次对象"直接返回 `E_FIELD_OUT_OF_RANGE`，且 `mkdtemp`、runner 均**零调用**。

更省行、也更安全的做法（优先考虑）：**去掉这个可变标记**，改成适配器内部两个常量前缀（probe / dispatch）在调用点直接选择，不对外暴露可改对象。评审已经确认"正常两种前缀仍保留"是必须的，所以删标记时要把 probe/dispatch 两条路径的命名与父目录层级原样保住（`tests/test_m10_preflight.py:507`、`:540` 依赖它）。

断言：正常 probe/dispatch 前缀仍成立；篡改轮次对象后执行期拒绝且零创建；删掉执行期校验必须变红。

## 2. P2｜内存与文件候选的限界必须等价

r2 的 `:418` 内存分支**先判整份非空、再切片**，文件分支 `:465` **先限读、再判非空**，于是边界不一致：

- `max_bytes=0`、输出 `b" X"`、stdout `b"Y"`：内存分支交付 `("output_file", b" ")`，文件分支回退 stdout；
- `max_bytes=-1`：内存分支交付有来源的空字节，文件分支读 0 字节、无候选；
- `max_bytes=-2`：内存切片去掉末字节，文件分支 `read(-1)` 读完整文件。

要修（评审建议）：在 `:414` 的读入口与两条 custom-cli 候选分支统一——**负上限在读文件前统一拒绝**；非负上限**先判断是否拿到超限哨兵字节，再决定能否按空白回退**，超限不选 stdout。

断言：同一组内存/文件用例覆盖 `0`、`32`、负数、以及"前 `max_bytes + 1` 字节全空白、后有正文"四种情形，来源与字节一致；删负值守卫 `-2` 用例变红，删超限优先判断空白前缀用例变红。

## 3. 图纸级不匹配（我复核时发现，回执未报）

图纸 C-06 的命令写 `test_dispatch_scan_denies_unreadable_non_runtime`，文件里只有 `def ..._nonruntime` + 第 1239 行的**赋值别名**。`unittest` 认别名（所以你"按图纸拼写单跑 OK"是真的），但 `drawing check` 按 **AST 找 `def`**，报 `E_CREATED_COVERAGE`，图就关不了。

要修：**把 `def` 改成图纸里的名字，让另一个名字做别名**（或直接删掉别名只留 `def ..._non_runtime`，同步更新仍引用旧名的调用点）。修完 `py -X utf8 -m codist.drawing check drawings/DRW-0054.md --root .` 必须 **exit 0**。

## 4. 预算（硬约束，先量后写）

| 文件 | 现 | 上限 |
|---|---:|---:|
| `src/codist/channel_adapter.py` | 475 | **475**（零余量） |
| `src/codist/worker.py` | 464 | 489 |
| `tests/test_m10_dispatch_wiring.py` | 1261 | **1264**（只剩 3 行） |
| `tests/test_channel_adapter.py` | 757 | 无新上限 |

适配器**只准减不准增**：P1 若按"删标记、用内部常量"做，行数应当下降；P2 的守卫应与已有分支合并，不新增独立块。接缝测试只剩 3 行，新断言优先用**既有用例里的 `subTest`/复用夹具**；确实不够就在该文件内压缩等价冗长代码腾行（测试文件压缩不改判据）。若最终仍装不下，**停手**并在回执写 `propose(...)` + 精确差几行 + 你验证过的压缩点，不许越线。

**禁写**：`supervisor_*.py`、`plan_model.py`、`ledger_*.py`、`submit.py`、`doctor.py`、`review_channel.py`、`process_tree.py`、`tests/test_m10_preflight.py`、ARCH、图纸、账本、`dispatch/**`（除 `report-r3.md`）。

## 5. 必跑证据

- 8 条 C-01..C-08 原命令（图纸第 480–600 行）
- `tests.test_m10_dispatch_wiring`、`tests.test_m10_preflight`、`tests.test_channel_adapter`、`tests.test_worker_contract`
- `py -X utf8 -m codist.drawing check drawings/DRW-0054.md --root .` → **exit 0**
- 三处修复各自的反向判据（删哪行变红，实跑）
- 行数表（含 `channel_adapter` 是否真的只减不增）

## 6. 回执

`dispatch/DRW-0054/T02/report-r3.md`。结论先行 → P1/P2/图纸不匹配逐条「改哪行 / 断言 / 反证」→ 行数表 → 套件与 `drawing check` 输出 → 未动项确认。独立评审由督导发起。
