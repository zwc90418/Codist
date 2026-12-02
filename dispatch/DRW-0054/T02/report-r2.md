# DRW-0054 / T02 / revision 1 · r2 施工回执

**结论：r1 的四项问题已修，待督导发起独立复评。** C-01～C-08 原命令全部退出 0；四套回归最终通过，五组内存反证均命中预期断言，施工文件未超行数。未声明验收。

## 四项修复与反证

1. **P1｜启动早败保留日志。** `src/codist/channel_adapter.py:298` 先建持久日志目录，`src/codist/channel_adapter.py:316` 在异常路径以 `xb` 补建缺失文件：不截断、不覆盖既有内容，补建错误不覆盖原失败码。`tests/test_channel_adapter.py:122` 用真实选组，随后删除已选的可执行文件；断言两个平台启动口零调用、`process_launch_failed`、实际新建的 spool 已删、两份普通非链接日志可读。**反证：**去掉第 316 行起的补建循环，stdout/stderr 两个子例分别在普通文件断言变红；零启动及回收断言仍通过。
2. **P1｜TEMP 归本次 spool。** `src/codist/channel_adapter.py:302` 先分配私有 spool，第 305 行才构造三个 TEMP 键；父环境不变。`src/codist/channel_adapter.py:49` 用内部轮次环境标记保留 probe/dispatch 的外部父路径和命名前缀，两者的子进程 spool 均独立于外层目录，普通显式环境仍按原父路径规则处理。`tests/test_m10_dispatch_wiring.py:1131` 经真实 `review_once` 验证请求不传 `env`；runner 在 TEMP 真写普通文件，成功与 OSError 后均验证文件消失、归属本轮且父环境不变。**反证：**第 305 行改回 `str(parent)`，共 8 个子例变红；其中无显式 env 的成功与异常子例均在“临时文件仍存在”处独立失败。
3. **P2｜消费者读取上限。** `src/codist/channel_adapter.py:418` 在内存候选保留 `max_bytes + 1` 界限，不改候选来源。`tests/test_channel_adapter.py:155` 交付 4 KiB 并写 stdout 诱饵，消费者传 32，断言只返回 `output_file` 的前 33 字节。**反证：**去掉切片，实得 4096 字节，长度断言变红。
4. **P2｜C-06 与 C-07 反证独立。** `tests/test_m10_dispatch_wiring.py:1220` 将 CLI、常驻拆成独立报告的子例，各自重置调用记录并检查拒绝码、路径、零探针/执行/子进程/启动、账本和预算；保留顶层 run/ 对照。`tests/test_m10_dispatch_wiring.py:1241` 包装真实 `mkdtemp`，除了原有无残留断言，还要求零创建。**反证：**删 `src/codist/worker.py:264` 起的前置扫描，CLI 因探针发生变红，常驻因返回 `dispatch` 而非 `wake` 单独变红；把 `src/codist/channel_adapter.py:291` 的父路径拒绝挪到实际创建后，再清理 spool 和空日志目录，C-07 的原无残留断言仍通过，新增 spy 观察到恰好 1 次真实创建并变红。

五组反证均用内存替换单个函数后运行目标测试；依次观察到 2 / 8 / 1 / 2 / 1 个预期断言失败、0 个测试错误，反证驱动退出 0，并核对源文件字节未变。未修改现有 1 MiB 交付断言、备用答案断言或运行中日志 drain 判据。

## 物理行数

| 文件 | r2 开工实测 | r2 交付 | 合同上限 |
|---|---:|---:|---:|
| `src/codist/channel_adapter.py` | 474 | **475** | 475 |
| `src/codist/worker.py` | 464 | **464** | 489 |
| `tests/test_m10_dispatch_wiring.py` | 1,240 | **1,261**（较 1,039 合同基线 +222） | 1,264 / +225 |
| `tests/test_channel_adapter.py` | 708 | 757 | 无新上限 |

行枚举和换行计数独立复算一致。适配器以单个临时目录上下文、共用未启动异常分支和现有紧凑卫语句腾出行数。

## 套件输出

Python 3.12.9；用图纸原 `-m unittest` 目标，解释器加 `-B -X utf8`，设置 `PYTHONPATH=src` 和本机 IANA 时区库。系统 `py` 无注册解释器，直接调用本机 Python 3.12.9。

| 图纸判据 | 结果 |
|---|---|
| C-01 仓外 spool / 日志 / 1 MiB | Ran 1 test · OK · exit 0 |
| C-02 逐项诊断 | Ran 1 test · OK · exit 0 |
| C-03 预检早停 | Ran 1 test · OK · exit 0 |
| C-04 外置 TEMP / 生效棘轮 | Ran 1 test · OK · exit 0 |
| C-05 非法环境早拒 | Ran 1 test · OK · exit 0 |
| C-06 入口枚举（原命令含 `non_runtime`） | Ran 1 test · OK · exit 0 |
| C-07 创建前拒绝仓内父路径 | Ran 1 test · OK · exit 0 |
| C-08 适配器交付 | Ran 13 tests · OK · exit 0 |

- `tests.test_m10_dispatch_wiring`：Ran 40 tests · OK · exit 0，含两个独立报告的 C-06 子例。
- `tests.test_m10_preflight`：Ran 28 tests · OK · exit 0。首轮旧目录命名/层级断言报红，保留命名兼容后复跑全绿；测试未改。
- `tests.test_channel_adapter`：独立复跑 2 次均 Ran 13 tests · OK · exit 0。并行回归曾复现 r1 已记载的 Windows 超时用例偶发 `process_launch_failed`；未改断言或进程树代码，根因未确认。
- `tests.test_worker_contract`：Ran 182 tests · OK (skipped=1) · exit 0。
- 已跟踪改动 `git diff --check` 退出 0；未跟踪的接缝测试无行末空白。

## 未动项

只改适配器、两份测试与本回执。未写 `worker.py`、`supervisor_*.py`、`plan_model.py`、`ledger_*.py`、`submit.py`、`doctor.py`、`review_channel.py`、`process_tree.py`、`tests/test_m10_preflight.py`、ARCH、图纸、账本及其余 `dispatch/` 文件；预检测试和 review_channel 的开工/收尾 SHA-256 一致。未暂存、未提交、未启动督导或宿主 Goal。按 r2 合同，独立评审由督导发起，本轮未尝试自评审。
