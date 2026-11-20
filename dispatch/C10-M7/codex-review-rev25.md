**阻塞登记。** 以账本 `seq 292` 对应的 rev24 快照为基准。七个模块的 `path:line` 均命中真实函数定义，施工收据能对应到实现。只读实跑 `arch check` 得到 **0 error、1 条 `W_ARCH_BUDGET_UNCALIBRATED`**。

- **P0**　无。
- **P1｜层变更超出签字范围。** `teaching.layer` 从 `domain` 改为 `service`，而 `confirmation.reason` 明确写着“不改变组件、层”。即使新归层符合实现，也须把这项变更纳入设计差异并重新确认。其余组件、层定义、gaps、PRD 和 drivers 与 rev24 一致。[rev24 第 1851 行](F:/codist/arch/ARCH-0001.rev24.md:1851) · [草案第 1851 行](F:/codist/dispatch/C10-M7/ARCH-0001.rev25.draft.md:1851) · [签字第 2807 行](F:/codist/dispatch/C10-M7/ARCH-0001.rev25.draft.md:2807)
- **P2｜七条现状证据各登记两次。** `current_state` 从 13 条增至 27 条，后七条与前七条逐项相同。生成脚本读取可变工作稿后直接追加，本次工作稿已是 rev25。应以冻结的 rev24 为输入，使重复生成仍只新增七条。[第一组第 2296 行](F:/codist/dispatch/C10-M7/ARCH-0001.rev25.draft.md:2296) · [第二组第 2366 行](F:/codist/dispatch/C10-M7/ARCH-0001.rev25.draft.md:2366) · [生成脚本第 135 行](F:/codist/dispatch/C10-M7/build_rev25.py:135)
- **P2｜一项基线未随实测收紧。** `drawing_relations.py` 实测 400 行，候选基线仍记 403 行，保留了 3 行旧额度。生成脚本跳过 `≤400` 行的文件，随后又复制父条目。修正会改变基线摘要，须同步更新元数据和绑定该摘要的授权。[基线第 105 行](F:/codist/dispatch/C10-M7/ARCH-0001.rev25.baseline.json:105) · [生成脚本第 123 行](F:/codist/dispatch/C10-M7/build_rev25.py:123)

容量方面，仅 `dispatch.py`、`ledger_store.py`、`submit.py` 的**有效上限**上调至 800 行，实际分别为 791、499、690 行。`by=supervisor` 符合代签规则，`capability_ref` 可与 `grant.recorded#293` 的 M7 授权核对，该事件绑定了 rev25 的父子摘要和额度差异。该授权能证明容量审批，不能覆盖上述层变更。[授权事件第 293 行](F:/codist/ledger/current.jsonl:293) · [代签规则第 239 行](F:/codist/src/codist/arch_schema.py:239)

REVIEW: block