# DRW-0056/T03 施工合同（v3 · 禁止写集口径，无允许写集）

本班职责：按图纸 `drawings/DRW-0056.md` 的 **T03 段**逐条落地（`steps[].run` 里的 `C-xx` 就是验收命令），
把 T02 的文档评审执行面接进 `review run --type <非 code>`，并退役旧「只探针」放行路径。

前置：**T02 已受理**（`astra-r51` pass，F1–F10 全 10/10）；`doc_receipt_binding` 已在 ARCH rev71 转正；
**图纸 rev7 已注册并激活 T03**（`drawing.validated` 1699、`drawing.activated` 1702、`task.activated` 1703）。
开工先跑 `{python} -m codist.next` 与 `git log -1` 自查。

## 0. 环境

```powershell
cd F:\codist
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='F:\codist\src'
```

## 1. 写权口径（REQ-161 / AC-187：**只给禁止写集，不给允许写集**）

**允许**：除下面禁止写集之外的任何路径——新建模块、拆业务代码、补测试夹具、修关联引用、改受影响的既有用例，
都不受路径白名单限制。**不需要**先问、也不需要它们在图纸 `declarations` 里出现过。

**禁止写集（硬，违反即拒收并定位留痕）**

| 类别 | 路径 |
|---|---|
| 账本 | `ledger/**`（含 `HEAD.json`、任何 `.tmp`） |
| 注册表 | `**/REGISTRY.json`（`drawings/`、`arch/` 下全部） |
| 已注册制品 | `drawings/**`、`arch/ARCH-*.md`、`arch/ARCH-*.rev*.md` 的确认块与快照；`prd/PRD-*.md` |
| 正式评审产物 | `reviews/**`（含 `.review.json`、`.placeholder.json`、`*.raw`） |
| 属主表/配置 | `OWNERS.json`、`.codist/agents.json`（要改就说，由督导改） |

**declared 的用法**：图纸里 T03 的 `declarations.writes`（及其它任务块）**只用于影响面评审**，
不作为写权限制。你实际改了哪些路径，报告里如实列全即可；改到 declared 之外的路径不算越权，
但必须写清理由，评审会按影响面看。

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

## 3. 遗留用例的迁移口径（rev6/rev7 把它们的路径声明进图纸，就是为了这事）

下面 8 个用例断言的正是**已退役的旧行为**（只探针 / `channel:"fake"` / `kind:"fixture"` / 无机器块桩制品
→ `exit 0` + 落正式 `RV-*.json`）。它们与 `AC-233/c2`、`AC-235/c1,c3` 逻辑互斥，**必须随本交付迁移**：

| # | 位置 | 迁移方向 |
|---|---|---|
| 1 | `test_m6_review.py:145` `test_c2` | 无机器块桩 + 只 mock `import_module` → 改断言**非零失败**、不落正式报告（或改用真实文档 runner 替身走新执行面） |
| 2 | `test_m6_review.py:199` `test_c3` | 同上；保留其“防覆盖/失败不发布”语义，但用新执行面的失败路径表达 |
| 3 | `test_review_channel.py:299` `test_c4_actual_group_recorded` | 探针/选组面继续断言 `rubric.run_channel.probe.actual_group`，但**命令结果改判失败**、不再要求正式报告 |
| 4 | `test_review_channel.py:336` `test_c4_probe_before_request` | 同上 |
| 5 | `test_review_channel.py:547` `test_prd_run_ignores_missing_and_drifted_reuse` | `channel:"fake"` / `kind:"fixture"` 两种输入都改判 **fail 且不写正式报告**；`reuse` 诊断面继续用 `review_channel.reuse` 单测覆盖 |
| 6 | `test_review_channel.py:646` `test_c3_code_review_via_unified_entry` | `code` 段保留原断言；`drawing` 段改判失败（并据此调整 `len(adapter.calls)` 断言） |
| 7 | `test_review_model.py:232` `test_c5_...` | 不再直接调已退役的非 code `_run_report` 分支；改核 `review_checks.document_receipt_inputs` / `review_model.candidate_axes` 的 rev=1 定位 |
| 8 | `test_m8_review_formal_guard.py:62` | `TRANSPORT` 只回 `{"ok":true}`（只探针）→ 改判失败；同文件测**配置形状**的用例保留原判据 |

原则：**迁移不是放宽**。允许改断言方向（旧行为已退役），但不许删用例、不许降低覆盖、
不许把“应该失败”写成“跳过/expectedFailure”。每条迁移在 `report.md` 写：用例 → 旧断言 → 新断言 → 对应 AC 片段。

## 4. 硬规矩

1. 不改 AC 文本、不放宽**其它**既有断言、不删测试；新增用例只许更严。
2. 不动账本/图纸/ARCH/`reviews/`/注册表（见 §1 禁止写集）；不跑 `arch register`；不 commit；不写 Git。
3. 不伪造：真实外部通道本轮**不调用**，测试一律用 runner 替身；报告里如实写明“未跑真实通道验收”。
4. 既有安全断言必须继续通过：唯一 `SealedBytes` 构造点、唯一 `.raw` 读点、3b/3c、pins 顺序、
   `attempt_count`、F1–F10 的既有用例。
5. 行数额度（棘轮，操作员已豁免本轮）：`src/codist/review.py` **净增 ≤ +15**（2090 → ≤2105，不许压行凑数）；
   `src/codist/review_checks.py` ≤ **1817**（当前 1805）。超了就回来 propose，不要自行改写其它模块腾额度。
6. 每项最多试 2 次；不成就 `blocked-r2.md`（哪条、试过什么、判据问题还是实现问题）。

## 5. 验收（落 `run/t03/`）

| # | 命令 | 判据 | 证据 |
|---|---|---|---|
| C-1 | `-m unittest tests.test_doc_review_run` | `Ran N … OK`（N ≥ 69 + 本轮新增） | `run/t03/01-doc.out` |
| C-2 | `-m unittest tests.test_m6_review` | 全绿（迁移后用例数如实报，不许减少） | `run/t03/02-m6.out` |
| C-3 | `-m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` | 全绿（同上） | `run/t03/03-regression.out` |
| C-4 | `-m unittest tests.test_m8_review_formal_guard` | 全绿 | `run/t03/04-m8guard.out` |
| C-5 | `-m codist.arch check arch/ARCH-0001.md --root .` | exit 0 | `run/t03/05-arch.out` |
| C-6 | `-m codist.drawing check drawings/DRW-0056.md --stage full` | pass | `run/t03/06-drawing.out` |
| C-7 | `git diff --check -- src/codist tests` | exit 0 | `run/t03/07-diff-check.out` |
| C-8 | 行数（`review.py`、`review_checks.py`） | 满足 §4.5 | `run/t03/08-budgets.out` |

另：图纸 T03 `steps[].run` 里每个 `C-xx` 命令都要**逐条实跑并落 evidence**（`run/t03/C-xx.out`），
`report.md` 给出“C-xx → exit code → 覆盖的 AC 片段”对照表。

## 6. 报告（`dispatch/DRW-0056/T03/report.md`，首行 `STATUS: done`）

1. 结论：C-1…C-8 与 T03 各 `C-xx` 的结果（含各套件实跑用例数）。
2. 入口分流改在哪（函数:行）、失败落点写到哪个目录、`reviewer` 怎么指实际成功组。
3. 共享消费门“不信自报”的具体判据（作者/worker 身份、只读策略、会话证明）。
4. 退役清单：删了哪些旧只探针分支（函数:行），为什么没有回退开关。
5. §3 八条迁移逐条对照表（旧断言 → 新断言 → AC 片段）。
6. **改动路径全表**（`git status --porcelain` + `git diff --stat` 原文），并标注哪些在图纸 declared 之外、为什么。
7. 行数表（`review.py` 净增实际值、`review_checks.py` 相对 1805 的净增）+ 未做清单。
