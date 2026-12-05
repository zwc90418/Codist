# C10-ARCH22 只读评审（ARCH rev22）

仓库根 `F:\codist`。评审 `arch/ARCH-0001.md` 的 rev22 修订（不写 Git、不改文件、不跑全量）。
`arch check arch/ARCH-0001.md` 当前退 0（4 条 `W_ARCH_RATCHET_APPROVED` + 1 条
`W_ARCH_BUDGET_UNCALIBRATED` 是既有噪声）。

## 本版声称的改动（只应有这些）

1. 机器块：`revision` 21→22；`confirmation` 换新；新增 3 个 `io` 模块
   `checklist_inputs`（gates）、`review_inputs`（review）、`sources_inputs`（spec-sources），
   均 `status=existing`。**其余字段（components/layers/planned/ADR/current_state）不得变**。
2. §2 组件汇总表：现状/计划模块计数按机器块重算（106 existing / 8 planned）。
3. §2.1 编号表：67 行 → **106 行**，与机器块 `existing` 一一对应（组件/层一致），保留旧表
   “现状/债”注释。
4. §4「仍欠的直接读盘」段改为“已清零”，删除「到期：M4 收口前」。
5. 新增 `rev22 变更说明` 段；不新增 REQ、不删模块/ADR/组件、层图不变。

## 要挑的问题（逐条给结论 + 证据）

1. **机器块最小 diff**：用 `git diff arch/ARCH-0001.md` 看机器块 JSON；除 `revision`、
   `confirmation`、3 个新模块外，是否真的没有别的改动（尤其 `layers`、`components`、
   `current_state`、`drivers`、`adrs`、`prd` pin）？
2. **模块登记**：3 个新模块的 `component`/`layer`/`status` 是否正确？
   `checklist_inputs` 是否应归 `gates`（而不是 ledger/plan）？`sources_inputs` 归
   `spec-sources`？`review_inputs` 归 `review`？给出与 `src/` 实际 import 的方向证据。
3. **§2.1 一致性**：106 行是否恰好等于机器块 `existing` 集合（无缺、无多、无重复）？
   每行的 component/layer 是否与机器块逐项一致？编号是否 1..106 连续？旧 67 行的
   “现状/债”注释是否保留？
4. **§2 组件表**：16 个组件的现状/计划计数是否与机器块重算一致？合计 106/8 是否正确？
   新加 3 个模块后 gates/review/spec-sources 的计数是否对？
5. **范围/契约**：本版改 `layers/modules`，`_review_scope` 会加 `REQ-94`；本版是否确实
   没有新增/删除 REQ、没有改组件集合、没有改层图语义？§2.1 的 106 行是否与
   `arch check` 的 `modules` 校验一致？
6. **正文一致性**：§4 的“已清零”是否与代码现状一致（五个模块已无 `read_text`/`read_bytes`）？
   还有没有别处写着“67 行/仍欠直接读盘/M4 收口前”的自相矛盾？给 grep 证据。
7. **changelog**：rev22 段是否如实（不把 ④/⑤ 的改动算进本版；不声称改了层图）？
8. **风险**：本版之后 `arch register` 需要评审记录覆盖 `REQ-94`；是否有别的门（impact）会
   因新增模块而失败？

## 结论

只输出 P0/P1/P2 或 `REVIEW: pass`；最后一行必须是 `REVIEW: pass` 或 `REVIEW: block`。
