# run3 冷启动实验报告（2026-11-08）

## 一句话

工具跑通了：**五个阶段全部 exit 0，四份制品全部注册成功**（PRD rev1 / ARCH rev1 / 11 个里程碑 / DRW-0001）。
但独立评审仍然给 **PRD fail（18 项未解决）**、**图纸 fail**——和上一轮同构：链能跑，产物还不够好。

## 环境

| 项 | 值 |
|---|---|
| 沙箱 | `E:\codist_test`（冷启动：只有 AGENTS.md + 30 份讨论 + tool + 插件 + run） |
| 工具 | `tool/src` 冻结于提交 `5394d75`，86 文件，`tree_sha256=65c9a363…f73eed` |
| 插件 | `plugins/codist` v0.3.0（`tree_sha256=13f2f955…946e06`），源在 `skills/codist-flow/` |
| 输入 | 30 份 Markdown，**不带任何判定表** |
| Agent | `codex exec -m gpt-6.1-sol -c model_reasoning_effort=high -s workspace-write` |
| 跑批 | `run/run-all.ps1`，五段串行，任一段非零即停 |

## 结果

| 阶段 | 产物 | 门禁调用 / 非零 |
|---|---|---|
| 01 PRD | PRD-0001 **rev1**：101 REQ / 121 AC / **242 cases**，已注册（评审用占位） | 13 / 2 |
| 02 ARCH | ARCH-0001 **rev1**（72 KB），已注册 | 2 / 0 |
| 03 里程碑 | **11 个里程碑**，101 REQ 唯一归属，`plan --check` 绿 | 6 / 1 |
| 04 图纸 | DRW-0001 **rev1**：7 任务 / 14 AC / **28 cases**，list+full 均过 | 4 / 1 |
| 05 评审 | PRD 评审记录 **fail（18 项未解决）**；图纸意见 **fail** | 4 / 0 |
| 合计 | 四份制品登记进账本 | **33 行 gates.log / 非零 4** |

## 与上两轮对比

| | run1 | run2 | **run3b** |
|---|---|---|---|
| 门禁调用 / 非零 | 53 / 26（49%） | 40 / 6（15%） | **33 / 4（12%）** |
| 走到哪 | 5 段全跑完 | 4 段注册 | **5 段全跑完 + 4 份制品** |
| 独立评审 | 图纸 fail（68 项） | PRD fail + 图纸 fail（11 组） | **PRD fail（18 项）+ 图纸 fail** |

> 注意：run3b 的调用数偏低有一部分是**策略差异**——这个 agent 大量写 PowerShell 生成器
> （`build-prd.ps1` / `build-milestones.ps1` / `build-arch.ps1`）一次成型，而不是反复撞门。
> 所以「非零率」不能单独当质量指标，要配合评审结论一起看。

## 这轮真正的发现（比数字重要）

**1. 判定表是产物，不是输入。**
第一次跑（`run3a`，已归档在 `E:\codist_test_archive\run3a-2026-11-08`）在阶段 1 就被挡死：
我图省事把仓库里**已经判好的** `coverage.json` / `claims.json` 塞进了沙箱，其中条款引用了没随包发出的
`codist/2026-11-07-coldstart-gaps`，于是 `prd register` 报
`E_SRC_COVERAGE_OPEN（E_CLAIM_TARGET_UNKNOWN×14、E_CLAIM_UNKNOWN×14、E_REQ_NO_CLAIM×6）`。
那个 agent 的处理是对的：它没有伪造 operator 授权去 reset，而是停下来写 `docs/blocked.md`。
第二次我把判定表全部撤掉、只发 30 份讨论，它自己判了 **311 个锚点 + 1233 条条款**，一次通过。

**2. 独立评审的意见集中在「跨任务接口与运行环境」**，不是需求覆盖：
图纸意见原话——「list 门禁通过，证明了该门实现的结构/声明检查；它没有证明跨任务接口已收敛、
运行环境能从空项目建立，或负例确实走到所声称的调用边」。这正是我们刚写进 TODO 的
「图纸静态三件套 + 开工前终审」要接的地方。

**3. 占位机制在真实冷启动里被正确使用**：四份制品都用 `reviews/<ID>.rev1.placeholder.json` 注册，
没有一份伪造评审通过——说明 REQ-108 的「占位=债务」语义能被 agent 理解并遵守。

## 证据

| 文件 | 内容 |
|---|---|
| [00-freeze.txt](00-freeze.txt) | 工具与插件的 tree hash、文档数、判定表状态 |
| [01-prd.out.md](01-prd.out.md) … [05-review.out.md](05-review.out.md) | 五段自报结论 |
| [gates.log](gates.log) | 每一行 `时间 | 参数 | 退出码` |
| [drawing-opinion.md](drawing-opinion.md) | 图纸独立意见（fail，逐任务切分意见） |

沙箱内的原始证据（不在本仓库）：`E:\codist_test\reviews\PRD-0001.rev1.review.json`（590 KB）、
`E:\codist_test\reqdiscuss\codist\claims.json`（1.6 MB，agent 自己判的）。

## 下一步

1. 评审的 18 项按 p0/p1 归并，决定哪些进 M2 的检查器（机器能判的），哪些留人工；
2. `run3a` 的失败样本保留为负例：**沙箱不得随包发判定表**，这条要写进跑批脚本的检查（`run-all.ps1` 起手校验 `coverage.json`/`claims.json` 不存在）。
