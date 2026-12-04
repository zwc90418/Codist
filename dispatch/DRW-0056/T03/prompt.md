# DRW-0056/T03 施工合同（入口接线、共享消费门、失败落点、退役只探针）

本班职责：按图纸 `drawings/DRW-0056.md` 的 **T03 段**逐条落地（`steps[].run` 里的 `C-xx` 就是验收命令），
把 T02 的文档评审执行面接进 `review run --type <非 code>`，并退役旧「只探针」放行路径。

前置已就绪：**T02 已受理**（`astra-r51` pass，F1–F10 全 10/10），`doc_receipt_binding` 已在 **ARCH rev71** 转正。
HEAD 见 `git log -1`；工作树应干净。

## 0. 环境

```powershell
cd F:\codist
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='F:\codist\src'
```

## 1. 范围（写集**只有三个文件**，多一个都算越权）

| 文件 | 现状 | 预算 |
|---|---|---|
| `src/codist/review.py` | 2090 | **净增 ≤0**（全程） |
| `src/codist/review_checks.py` | 1805 | ≤1817，且相对 1805 **净增 ≤0** |
| `tests/test_doc_review_run.py` | 8482 | 无硬顶 |

不碰 `doc_*`、`dispatch.py`、`submit.py`、`tests/test_m10_cross_dispatch.py`。

## 2. 要做的事（图纸 T03 原文，逐条）

1. **入口分流**：`review run --type <非 code>` 改走 T02 的文档执行面，沿用原安全发布边界（失败不发布、不覆盖正式注册报告）。
2. **失败落点**：启动失败、超时、非零退出、答卷不合格，**逐次**写独立可回读的 fail 尝试报告；耗尽则命令非零；
   回退成功时**保留前次失败**，`reviewer` 指实际成功的那一组。
3. **共享消费门**：注册门按受信时点与候选对象**重放核对**，不信报告自报的独立性与覆盖——
   宿主证明「新起外部会话 + 实际生效的只读策略 + 与绑定制品作者/worker 的身份比较」；
   仅探针、无答卷、作者不明、同 worker、只读自报、生产 `fake` **一律不得声明独立**。
4. **离线测试**：只在原生适配器 runner 接缝替代外部进程；核对 CLI 结果、落盘收据与**真实注册门**。
   真实只读验收须经既有授权，用带时区的 `--at` 固定时点；发现阻断即失败，**不以“一定注册成功”为验收判据**。
5. **退役**：同一交付里退役旧「只探针」生产路径——`review run --type <非 code>` 不再产出只探针的可放行报告；
   探针只留诊断。**不留可回退到旧放行逻辑的开关**。无历史回填（生效点前的占位与报告不改写）。

## 3. 硬规矩

1. 不改 AC 文本、不放宽任何既有断言、不删测试；新增用例只许更严。
2. 不动账本/图纸/ARCH/`reviews/`/`arch/REGISTRY.json`；不跑 `arch register`；不 commit。
3. 不伪造：真实外部通道本轮**不调用**，测试一律用 runner 替身；报告里如实写明“未跑真实通道验收”。
4. 既有安全断言必须继续通过：唯一 `SealedBytes` 构造点、唯一 `.raw` 读点、3b/3c、pins 顺序、
   `attempt_count`、F1–F10 的既有用例。
5. 每项最多试 2 次；不成就 `blocked-r1.md`（哪条、试过什么、判据问题还是实现问题）。

## 4. 验收（落 `run/t03/`）

| # | 命令 | 判据 | 证据 |
|---|---|---|---|
| C-1 | `-m unittest tests.test_doc_review_run` | `Ran N … OK`（N ≥ 69 + 本轮新增） | `run/t03/01-doc.out` |
| C-2 | `-m unittest tests.test_m6_review` | 66 OK | `run/t03/02-m6.out` |
| C-3 | `-m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` | 93 OK | `run/t03/03-regression.out` |
| C-4 | `-m codist.arch check arch/ARCH-0001.md --root .` | exit 0 | `run/t03/04-arch.out` |
| C-5 | `-m codist.drawing check drawings/DRW-0056.md --stage full` | pass | `run/t03/05-drawing.out` |
| C-6 | `git diff --check -- src/codist tests` | exit 0 | `run/t03/06-diff-check.out` |
| C-7 | 两文件行数 | 满足 §1 | `run/t03/07-budgets.out` |

另：图纸 T03 的 `steps[].run` 里每个 `C-xx` 命令都要**逐条实跑并落 evidence**（`run/t03/C-xx.out`），
`report.md` 里给出“C-xx → exit code → 覆盖的 AC 片段”对照表。

## 5. 报告（`dispatch/DRW-0056/T03/report.md`，首行 `STATUS: done`）

1. 结论：C-1…C-7 与 T03 各 `C-xx` 的结果。
2. 入口分流改在哪（函数:行）、失败落点写到哪个目录、`reviewer` 怎么指实际成功组。
3. 共享消费门“不信自报”的具体判据（作者/worker 身份、只读策略、会话证明）。
4. 退役清单：删了哪些旧只探针分支（函数:行），为什么没有回退开关。
5. 行数表 + 未做清单（例如“真实外部通道未调用”）。
