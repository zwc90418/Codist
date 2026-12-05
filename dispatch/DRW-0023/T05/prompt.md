# T05：ledger_view + `ledger view --tier 1|2`（REQ-164 / AC-190）

你是施工 worker。按 `drawings/DRW-0023.md`（**rev4**）的 **T05** 施工，交付 `AC-190` 全部 case 通过。

## 硬规矩

1. **只申请不自裁**：图纸说不清就 `propose(...)` + 理由并停下，别自己改判据。
2. **不许改**：`prd/**`、`arch/ARCH-0001*.md`、`drawings/DRW-*.md`、`ledger/**`、`reviews/**`、
   `docs/prd-contract-baseline.json`、`review_debt.py`、`arch_ratchet.py`、`closure_model.py`、`portability.py`。
3. **不许写 Git**（`git add/commit/checkout` 都不行），由督导统一管。
4. **越界即报**：要改图纸没列的既有文件，先 `propose(repair)` 点名。
5. **先红后绿**：C-01 必须真失败，之后逐条 case 变绿。

## 要读

- `drawings/DRW-0023.md` 机器块里的 `"T05"`（本任务含 `ledger.py` 的 `view` 子命令）。
- `prd/PRD-0001.md` 的 `REQ-164` 与 `AC-190`（c1 L1 紧凑 ≤1KB、L2 只含所列活跃事项、删缓存重算逐字节一致；
  c2 已结案项不污染 L2、不加载 L3/L4；c3 普通派发内联 L1 且含自审上限与当前轮次、L2 完全缺席=0 Token。
- 既有 `src/codist/ledger.py`（现在只有 rotate/verify/recover）、`ledger_core.py`、`ledger_store.py`、`plan_inputs.py`。

## 交付

1. `src/codist/ledger_view.py`（service 层）：只读投影，由**事件与受管债务表**确定性派生，删缓存重算逐字节一致。
   - **L1**（默认随派发内联，目标 ≤1KB）：里程碑、阶段、有效 pin、`active_drawing`、`current_task` 摘要、
     禁止写集、尝试轮次、**自审上限与当前自审轮次**、活跃阻塞码；
   - **L2**：**无活跃事项时在输入包完全缺席（0 Token）**；有则滚动聚合生效 override/grant/waiver、
     deferred 恢复提示、未结 `note(affects_current=true)` 与上轮失败摘要；结案、恢复或过期即滚出；
   - **不造第二真值**，不加载 L3/L4（那是 M9 的 `REQ-169`）。
2. `src/codist/ledger.py`：增 `view --tier {1,2}` 子命令，参数校验后委派 `ledger_view.build_tier`，**不新增任何写路径**。
3. `tests/test_ledger_view.py` 的 `LedgerView` 覆盖 c1/c2/c3；用临时账本夹具，不碰真账本。

## 证据

```
py -m unittest tests.test_ledger_view.LedgerView
py -m codist.ledger view --tier 1 --help          # 子命令真的存在
py -m codist.arch check arch/ARCH-0001.md         # 只应多一条 W_ARCH_PLANNED_MATERIALIZED（共 6 条）
```

## 自评审

`py scripts/review.py --prompt-file <review 任务书> --out dispatch/DRW-0023/T05/review-rN.json --model gpt-6.2-astra --effort high --timeout 900 --retries 2`
P0/P1/P2 修完再复审，`pass` 后才写回执。

## 回执 `dispatch/DRW-0023/T05/report.md`

结论、改了哪些文件（逐个列，含图纸没列的）、每条 case 的命令+退出码+关键输出（**L1 的字节数要报实测值**）、
自评审轮次与最终结论、§5 已知风险（本任务重点是 CLI_PROOF：`--help` 与真实 tier 两层证据都要给）。

## 督导裁定（针对你的 propose(repair)）

**同意你的判断，且不改图也不改判据**：AC-190/c3 按两段验收。
- **提供方（归你，T05）**：ledger_view.build_tier 产出的 L1 ≤1KB、含自审上限与当前轮次；无活跃事项时 L2 完全缺席。
  你用临时账本夹具证明这一段，**不要**去碰 src/codist/dispatch.py。
- **派发方（归 T07）**：worker.run 组装 prompt 时真的调用它并内联——那一段由 T07 端到端证明，我已把它写进 T07 的派工合同。
- 所以 T05 的 C-04 判据按「提供方」执行，不要求出现 worker.py。图纸 §5 的 NOTE 会在下一版补，你不必等。

其余照原合同：C-02 起逐条变绿、ledger view --tier 的 --help 与真实 tier 两层证据、L1 字节数实测。

## 督导裁定已落 dispatch/DRW-0023/T05/ruling.md（先读它，再继续）

要点三条：

1. **轮次按 	ask_id 从账本派生**，ctive_drawing 的 revision 只能用来选当前图，**不许当轮次键**。
2. **历史歧义显式暴露**：无法归属 task 的旧记录进 L2 的 mbiguous_history[]，不并入任何轮次/失败摘要。
3. **授权**：可改 src/codist/ledger_shapes.py（事件形状补可选 	ask_id）与 src/codist/dispatch.py
   （只读辅助；不加写路径、不改既有事件语义）。越出这两点即越权。

修完把自评审跑到 pass 再写回执；L1 字节实测（587/515/518）保留。

## 第二份裁定（先读 dispatch/DRW-0023/T05/ruling-2.md）

1. **自审上限** = gents_config.resolve 的 max_self_review_rounds（配置权威，不进账本）。
2. **当前自审轮次** = eview.requested 中 payload.task_id == 本任务 的条数；**不是** dispatch.ended 计数。
3. 没有 	ask_id 的旧 eview.requested 进 mbiguous_history[] 不计数；无法归属时
   self_review.rounds = null（**不许写 0**），并带 mbiguous: k。

按这三条实现并把自评审跑到 pass 再写回执。
