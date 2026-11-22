# M8 前检查（督导自签，操作员 2026-11-23 夜间授权）

判定时间：2026-11-23T01:5x+08:00。依据：操作员 2026-11-23 夜间授权（"按 M8 前检查 - PRD 注册 - Arch 影响面 - Milestone 调整 - 出图 - 图纸注册 - 逐任务派工"，并授权督导代签 PRD/ARCH/里程碑/图纸）。

## 结论

**可以开始 M8 的 PRD 升版与后续任务。** 前置只有一项真实阻塞：`reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md` 的两层覆盖判定（章节 11 + 条款 96）尚未写，导致 03/04 两道门红、rev37 注册会被同一个门拦下。该项与 rev37 注册同批交付（见 §4），不构成"不能开始"。

## 1. 现场事实（本轮实测，不引用旧证据）

| 项 | 值 | 证据 |
|---|---|---|
| HEAD | `a0af0e4`（父 `762791d`） | `git log --oneline -2`；`a0af0e4` 只改 HANDOVER 与需求文档（33+/10-），无代码改动 |
| M7B | closed，账本最后一条事件 seq=310 | `ledger/current.jsonl:310`、`ledger/HEAD.json` `last_seq=310` |
| 门禁 01 | 未跑（禁跑 20 分钟套件） | 引用 `dispatch/M7B/T6C/gates/01-full-suite.out` 存在，**不作为本件结论** |
| 门禁 02 prd | exit 0，120 warn | `python -m codist.prd check prd/PRD-0001.md` |
| 门禁 03 sources | **exit 2**，11 条 `E_SRC_NO_DISPOSITION` | `python -m codist.sources check` |
| 门禁 04 claims | **exit 2**，96 条 `E_CLAIM_UNDECIDED` | `python -m codist.claims check` |
| 门禁 05 arch | exit 0（2 warn：3 条棘轮已审批 + 1 条预算未校准） | `python -m codist.arch check arch/ARCH-0001.md` |
| 门禁 06 milestones | exit 0 | `python -m codist.milestones check` |
| 门禁 07 impact / impact_cone | exit 0 | `PRD-0001.rev36__ARCH-0001.rev28` minor |
| 门禁 08 doctor / --skills | exit 0 | 41 条 `{python} -m codist.*` 全被支持 |
| 门禁 10 plan | exit 0 | `docs/PROGRESS.md` 与派生一致 |
| 门禁 11 portability / ledger | exit 0 | 清理 0 处、冻结 74 处；链完整 |
| 门禁 12 review_debt | exit 0 | 26 条，未清 0 |
| 门禁 09 closure | 未跑（证据含全量套件，很慢） | 同上，不作为本件结论 |

## 2. 通道与模型（实测可用）

| 用途 | 通道 | 模型 | effort | 实测 |
|---|---|---|---|---|
| worker | codex | `gpt-6.2-sol` | high | 46s 完成、写权限与 shell 正常、落盘 `worker-marker.txt` |
| 评审 | codex | `gpt-6.2-astra` | high | 6s 完成、`scripts/review.py` 缺省模型就是它 |
| 降级 1 | DSH 会话作 worker + worker 自派 `agy` 作评审 | `gemini-4-carbon` | high | 仅在 codex 供应商/模型出现连接性问题时启用 |
| 降级 2 | codex 通道退避重试 | 同 | 同 | 全部 worker 不可用时 |

冒烟产物：`dispatch/M8/_smoke/`（review-out.md / worker-out.md / worker-marker.txt / *.done.json / *.log）。运行器：`dispatch/M8/tools/run_worker.py`（本地工具，不进 `src/`；超时杀进程树、stdout 落盘、结束原子写 `*.done.json` 供廉价轮询）。

## 3. 我按授权做的决定（记录在案，可撤销）

1. **L3/L4 归 M9**（操作员 2026-11-23 裁决）。连带把 `#08` 的四层投影拆两条 REQ：`REQ-164` = L1/L2（M8）+ `REQ-169` = L3/L4（M9）。新 REQ 实为 **12 条**（`REQ-158…169`），不是草案的 11 条；`#11` 编号表其余不动。
2. **锚点 `#08` 判 `prd` → `REQ-164`**，L3/L4 的条款判 `prd` → `REQ-169`。这样"L3/L4 进 M9"在账本里是可核的，不靠散文。
3. **判定口径**：能力类条款判 `prd` 并回指 REQ；来源/决策/置换说明类判 `out_of_scope` 并写理由（照 `2026-10-21-decisions#01` 写法）。`to_prd` 一律不用（PRD 已存在，`E_SRC_UNRESOLVED` 会拒）。
4. **PRD rev37 由 requirements worker 起草、督导核对并签署**（`prd confirm --resign --by agent --authorized-by operator@2026-11-23T01:45+08:00:M8-PRD37`），注册前必须有 `type=prd` 的 `@2` 评审报告（`prd.py:503` 的 `_review_gate`）。
5. **图纸拆两张**（M8a 通道/配置/worker 入口/进度通知，M8b 评审三段/`code-bundle`/自审上限/教学卡），与 HANDOVER §6.4 的建议一致；是否合并按出图时的任务耦合度再定。

## 4. 施工顺序与硬顺序约束

1. **两层覆盖账本**（coverage 11 + claims 96，target 按 `REQ-158…169` 与 6 条原地修订老号）＋ **PRD rev37 草稿**。
2. `prd confirm --resign`（签署）→ `type=prd` 评审（`scripts/review.py`，gpt-6.2-astra）→ `prd register`。
3. `impact check` / `impact@2` 重算 → **ARCH rev29**：`src/codist/worker.py`、薄适配器层（`adapter`/`channel`）、`status`/`notifier`、`ledger view`、`agents.json` 解析等新模块登记；`arch register`。
4. `docs/plan.milestones.json`：M8/M9 双向置换 + `requirement_milestone` 全量重映射（含 `REQ-158…169`）。
5. 出图（M8a/M8b）→ `drawing check --stage full` → `type=drawing` 评审 → 注册。
6. 按图纸逐任务派 worker：worker 自跑轮内自审（`codist.review`），交付 `pass` 的回执；督导按回执 + 证据文件验收，通过即派下一个。

**硬顺序**（不能倒）：账本与 rev37 必须同批（`claims` 的 target 必须是真实 REQ，而 rev37 注册门会用候选块校验两层账本）；ARCH 必须先于 milestone 与图纸（图纸绑 ARCH 模块）；图纸必须先于派工（`current_task` 只认已注册图纸）。

## 5. M8 前置任务与债（照单接手）

| 债 | 内容 | 归属 | 本夜处置 |
|---|---|---|---|
| `M8-RATCHET-BASELINE` | 把 ARCH 棘轮基线收紧到实测行数（`closure.py` 1438、`arch_register.py` 489、`doctor.py` 1041 均逼近审批上限） | supervisor | ARCH rev29 时一并处理 |
| `M8-CHANNEL-ADAPTER` | 把 `agy`/`codex`/DSH 三条通道收敛成薄适配器（端口 `start/poll/stop/collect`，产物 `channel.jsonl`，统一退出码） | supervisor | M8a 图纸任务 |
| `M8-NEXT-ALIGN` | `codist.next` 的 `kind:align` 阶段接入（M7B 只交付模型与 fail-closed 判定） | worker | M8a 图纸任务 |
| `M8-SUITE-RUNTIME` | 全量套件 1132.752s→1202.525s（+6%），再涨 10% 要定位慢测试而不是抬超时 | supervisor | 观察项，收口前测一次 |
| `M7B-DRW0022-PROSE` | `DRW-0022` 顶部散文沿用 T0 措辞（非机器权威） | supervisor | 顺手，不阻塞 |

另有三项本轮新增的**注册前置**：① 两层覆盖账本；② rev37 的 `@2` 评审报告（早于注册，REQ-81）；③ 6 条原地修订 REQ 会触发 `kind:align` 对齐任务（`REQ-06`/`REQ-142/143` 已收口里程碑）——这是正常成本，按 `alignment.pending` 走，不停工。

## 6. 夜间停机条件（操作员设定，三条，命中即停）

1. **取舍类决策**：无论选哪条路都有明确缺点（例如两套 schema 二选一、两个里程碑切法互有代价）。
2. **需求必须调整**：现版需求文档无法自洽、必须改判定或改 REQ 边界。
3. **架构需重新设计或重大调整**：不是"新增模块/新增一层"，而是已有分层、权威归属或依赖方向要推翻。

其余（工具报错、评审 P1、worker 失败、通道降级、注册被门拦下）由我按授权自行处置，处置结果写进 `dispatch/M8/OPS-LOG.md`。

## 7. 已接受的成本与风险

- rev37 会让 `impact@2` 重算 PRD×ARCH 影响面（预期 `minor`→可能 `major`），若判 `major` 需补 ARCH 调整，属计划内。
- 新 AC 指向 M8 才创建的测试模块，`prd check` 的 `E_AC_UNREACHABLE` warn 会从 3 条增加到约 14 条；**warn 不阻塞**，M8 任务落地测试后自然清零。这是 R14「计划检查不算检查」的对价：AC 先立合同，测试由图纸任务交付。
- 12 条新 REQ 的 statement 受 300 字硬上限约束，措辞会比需求散文更压缩；细节留在需求文档锚点，PRD 只承载可判语义。
- 夜间无人值守时，worker 失败会由 `run_worker.py` 写 `*.done.json`（含 exit/耗时/prompt sha256），督导据此重派，不靠 token 消耗判断存活。
