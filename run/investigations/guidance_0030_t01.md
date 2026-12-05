# DRW-0030 T01：把督导租约挪到仓外，并对角色与旧 epoch 一律拒

## 0. 起点（先读完再动手）

- 本任务新建 `src/codist/supervisor_lease.py`（io 层，≤400 行）并在 `src/codist/supervisor.py`
  （先腾再增，守住 ≤400 行）接入租约守卫；测试新建在 `tests/test_supervisor_handover.py`。
- 要证的性质：租约只在**仓外的运行时目录**里，Worker、Reviewer、以及持旧 epoch 的会话调用换图、交接、裁决命令
  一律被拒并留痕；同一会话混绑第二个项目当场拒收；工作树内**零** `lease.json`。
- 依赖已就绪（前面的图已把跨图依赖判定修好），本任务会自动起来。

## 1. 本轮要做的事

1. **先建红证**：新建 `tests/test_supervisor_handover.py`，用隔离的临时运行时目录与离线项目工作区，
   驱动真实入口，断言 Worker 与 Reviewer 的角色、以及持旧 epoch 的会话调用换图、交接、裁决命令全部被拒并落一条拒绝事实
   （用例名按图纸 C-01 与 C-03 的点名）。此时先不改实现，实跑一次把失败输出落盘成红证，然后才动 `src/`。
2. 新建 `supervisor_lease.py`（io 层，不依赖 service 与 cli）：租约文件放仓外运行时目录，
   写入用「同目录临时文件 + fsync + 原子替换」，拒绝符号链接与 reparse point，**绝不写进工作树**；
   `lease_key` 明文不许进仓库文件、账本、日志与提示词。
3. 在 `supervisor.py` 接入守卫：角色不符、epoch 过期一律拒；拒绝必须经帐本库追加落一条拒绝事实，不许手改账本。
   新开关要逐个显式 `add_argument`（不许循环折叠），并同步更新 `docs/capability-baseline.json` 的能力清单。
4. 补齐单会话限单项目：扫描并锁检活跃项目租约，同一会话绑第二个项目直接拒收，原项目的租约文件逐字节不变。
5. 跑 `codist.arch check` 与相邻模块回归，退出码如实记录；跑一轮 baseline 评审，P0 与 P1 清零即发 `READY_TO_ACCEPT`。

**关于 `codist.next --preflight` 报的三条 `upstream_pin`**：那是本图钉住的上游版本比现行注册版旧（图纸钉的是 PRD rev40 与 ARCH rev42，
现行已注册的是 PRD rev43 与 ARCH rev47），属**已知的旁路提示**，不是本任务要修的东西——图纸不在你的写集里，别去动它，
也别为它改任何 pin；在报告里如实写一句「preflight 报三条上游 pin 缺口，属图纸侧待对齐，本任务不处理」即可。

## 2. 红证据行怎么写（前几张图都栽过，照这五条抄）

1. 严格六列，不许加列：`| C-01 | red | <命令原文> | 1 | run/01-C-01.out | <64 位 sha256> |`。
2. 证据格只写 `run/<文件名>.out`，文件放在**本任务目录下的 `run/`**；不许写仓库根的 `run/workers/...`，不许裸文件名。
3. 同一行只许出现一个整数格（退出码）与一个 64 位哈希格。
4. **先捕获红证再改实现**；红证文件事后不要覆盖（覆盖会让修改时间晚于实现改动，验收判红证失效）。
5. 报告里若还有第二张汇总表，那张表的 C-01 行也必须写成 `run/01-C-01.out`。

## 3. 本轮不许做

- 租约文件不许写进工作树；测试一律用临时目录做运行时根，别在真实仓库里造租约。
- 不许手改账本文件；拒绝事实必须经帐本库追加。
- 不许改 `supervisor_wake.py`、图纸、账本、评审记录、派发事实；不许改既有用例断言（只许新增本任务的测试文件）。
- `supervisor_lease.py` 不许导入 service 或 cli 层，也不许超过 400 行；`supervisor.py` 先腾再增、守住 ≤400 行。
- 不许执行任何 Git 写操作——提交由督导做。

## 4. 必报

- 红证与绿证的命令、退出码、证据文件名；相邻模块回归的退出码；`codist.arch check` 的 `findings`。
- `supervisor_lease.py` 与 `supervisor.py` 的实测行数；证明工作树内零 `lease.json` 的方式。
- 本轮评审记录路径、`mode`、P0 与 P1 与开放 P2 的计数、结论；开放 P2 逐条清单。

## 只读引用

- drawings/DRW-0030.md
- src/codist/supervisor.py
- src/codist/ledger_store.py
- reviews/P2-DEBT.json
