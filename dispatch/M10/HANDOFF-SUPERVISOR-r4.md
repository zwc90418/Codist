# 督导交接 r4 → 下一棒（2026-12-02）

> 本班职责：M10B 收口。本班在操作员「重启 + 换机」前停机，换机搬迁清单见 `dispatch/M10/MACHINE-TRANSFER-MANIFEST.md`，暂停现场见 `dispatch/M10/PAUSE-2026-12-02.md`。
> 决策流水在 `dispatch/M10/status.md`（本班 9 段：09:52 / 09:58 / 10:27 / 11:58 / 12:20 / 12:45 / 14:05 / 15:30 / 14:40 暂停）。四禁区、授权口径沿用 `dispatch/M10/operator-authorizations.md`。

## 1. 一句话现状

M10A 已收口（`milestone.closed` seq 1610），M10B 在施工：**4 张图在册，1 个任务已受理，3 条施工线被杀成未受理 WIP，7 笔到期债全部 `blocked`**。`ledger verify --full` exit 0，`last_seq=1648`、`last_hash=62ad8e36…`。

| 图 | rev | 任务 | 状态 |
|---|---|---|---|
| DRW-0056 文档类评审执行面 | 1 | T01 共享只读传输 / T02 delta 继承 / T03 入口与退役 | T01 已受理（1634/1635）；T02 未受理（调查已裁定维持 rev1，修复轮被杀） |
| DRW-0058 门禁一致性 | 1 | T01 静态配对 / T02 A3/A4/A6 / T03 跨派工前置 | T01 已受理（1637/1638）；T02 未受理（第 1 轮被杀） |
| DRW-0059 督导消费面 | 2 | T01 三态检测 / T04 宿主准入凭证 | T01 未受理（调查后已 rev2 收窄）；T04 未受理（第 1 轮被杀） |
| DRW-0060 M10A 修账（REQ-197/AC-223） | 1 | T01 授权闭集 / T02 消费与可信时刻 / T03 评审债单笔 / T04 五表取证 | 全部未开工；T01 已激活（1632/1633），**派工书未写** |

## 2. 未受理 WIP（在 `.git` 里有 `WIP（未受理）` 快照，工作树也在）

`src/codist/gate_pairing.py`（新，0058/T02）、`src/codist/supervisor_bundle_state.py`（新，0059/T04）、`closure.py` / `closure_model.py` / `drawing_checks.py` / `plan_inputs.py` / `review_checks.py` / `review_model.py` / `doc_review.py`（混合，未逐文件归属）、`tests/test_closure_replay_basis.py`、`tests/test_m10_gate_consistency.py`。

**默认处置：重派前按线路丢弃**。没有一条过 astra 自评审，没有 `report.md`，没有一条 C-id 被我复跑过。若要续用某个文件，先在派工书里写"从当前工作树继续、先复述已改内容"，否则 worker 会以为干净起点。

另有两处**不许提交**的陈旧产物：`drawings/DRW-0056.rev1.json`（钉 ARCH rev67）与 `drawings/archive/DRW-0056.rev1.md`，2026-12-01T20:50 生成、账本无对应 amend 事件。处置未定：先定来源，若不是校验器写的则属 worker 越权跑 `drawing amend`，要记违规。

## 3. 本班新增的坑（编号接 r3 交接书的 23 条，下同）

1. **P24 图纸注册前必须先预登记 ARCH 模块**（`planned`）。DRW-0056/T01 就是这么卡死一整轮的：`E_ARCH_MODULE_UNMAPPED` + `E_ARCH_LAYER_IMPORT_INPUT`，只能补 ARCH rev68 再让 worker 续跑。
2. **P25 文件已落盘就必须把模块转 `existing`**，否则 `E_ARCH_PLANNED_MATERIALIZED` 会让 `arch register` 与收口全部非法（只放行 `arch check` 告警）。判定口径就一条：工作树有文件 = existing。
3. **P26 里程碑一收口，它的 `ratchet.allocated` 全部失效**（`arch_headroom._active_scope` 只看活着的里程碑），表现为收口后 `arch check` 立刻爆 7 条红。M10A 收口后就是这么出了一次 ARCH rev67 rebaseline（`grant.recorded` seq 1611 + `arch.registered` 1612）。
4. **P27 `drawing amend --apply` 的调用链是四件事，缺一就报错**：`--task-id` + `--capability-ref`；`grant.recorded` 的 `reason` 必须以 `repair_amend:` 开头且对象 revision ∈ (base, cand)；artifact JSON 必须**逐字节等于** `drawing_registry.artifact_bytes(block)`（紧凑 JSON，不是缩进）；图纸 active 且 base task active 非终态。顺序固定：先激活 rev1 → 激活 base task → 再 `--apply --task-id`。
5. **P28 `drawing check` 的 dry-run 三件套**：`dispatch/<DRW>/dry-run.md` 必须存在、缺口要编号、要有一张含"处置"列的表格，且其中的 `at` 必须**早于** `confirmation.at`。写未来时间会被当成"没跑过"。
6. **P29 新图注册要先补 `codist.impact record --modules … --milestones M10B`**，否则 `E_ALIGNMENT_REQUIRED`。
7. **P30 worker 连续 3–4 轮 fail 后不要让它跑第 N 轮**。本班 3 条线里 2 条是靠独立调查（`codex exec -m gpt-6.2-astra -s read-only`，只读、不跑测试）出裁定再修复才收敛的；调查 prompt 与结论在 `dispatch/M10/investigation-*.md`，可直接复用格式。
8. **P31 空输出不是通过**。r14/r5 那种"退出码 0、没有任何报告"是通道断，必须先看 `run/m11/*.console.log` 末尾再决定重派。
9. **P32 `blocked` 回执与 `report.md` 都只能由 worker 写，评审落盘后才能写报告**；我先看到报告再看到评审记录，一律按无效处理。
10. **P33 长任务必须 `run_in_background` 然后结束回合**，不许 `job_output(wait=true)`（AGENTS 的 08:20 事故同款）。
11. **P34 `closure_debt --now` 是日期不是时间戳**（`2026-12-02`，不是 `...T14:50+08:00`）。
12. **P35 四笔急债不能 `evidence.waived`**（`prd` 表 `E_PRD_BASELINE_OVERDUE` 不可豁免），普通裁决也明确不算清偿；`closure_debt.py:148 _authorization` 现在无条件抛错，消费接线的修复是 DRW-0060 **T02** 的写集，不是 T01。
13. **P36 worker 产出 `drawings/*.rev*.json` 即越权**（图纸 json 只有校验器能写）。见到就查该次派工合同。

## 4. 待办优先级（按可验证性排，不按好看排）

1. 清 WIP（或重派三条线），回到 `arch check` 只剩预期的红。
2. DRW-0056/T02（文档 delta 继承）—— 它同时是 **PRD rev53 的前置**（PRD 评审要有 `doc_review` 执行面）。
3. DRW-0058/T02（A3/A4/A6）→ T03。
4. DRW-0059/T04（宿主准入凭证）→ 再回头收 T01。
5. DRW-0060/T01 → T02 → T03 —— 清 7 笔债的机制面；**T04 不在清债路径上**（"其余五表"当前 0 笔）。
6. 三张 `@2` 图纸级评审（DRW-0048 r1 / DRW-0049 r20 / DRW-0057 r1）→ 4 条 grant（操作员逐笔签）→ 清偿收据 + `docs/closure/debt-dispositions/M10A.json` → `closure_debt --milestone M10A` 归零（当前 7 笔 blocked：3 review + 4 prd）。
7. M10B 收口余项：`E_ARCH_CLOCK_READ`（`arch/clock-allowlist.json#0`，due `M10B@2027-03-31`）、`docs/teaching/M10B.json` + 真实 RUN 记录、plan 重钉。

## 5. 纪律（沿用，不要重新解释）

- 不采信 worker 自证：每条 C-id 自己复跑、行数自己数、写集自己比。
- 派工前先 bind（不从提交者 JSON 里接命令）；施工轮里督导不写代码，只写账本/文档/图纸/ARCH 与派工书。
- 四禁区不自行决定：PRD 超出讨论范围的联署、删改 ADR/层/层边/技术选型、收窄验收或豁免 P2、第二次 `argue` 导致 `BLOCK_VERDICT_CONFLICT`。
- 中文文档 UTF-8、机器字段 ASCII；PowerShell 没有 heredoc，写中文用 `py -X utf8 run/m11/*.py` 脚本，不要 `Get-Content | Set-Content`。
- 不启用宿主 Goal（与 `codist.supervisor` 抢方向盘）。
