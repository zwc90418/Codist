首轮 1 条 P1、2 条 P2 均已修复。**当前仍有 1 条 P1 阻止默认注册。**

- **P1**　只读执行 `arch check --placeholder` 返回 `E_PLACEHOLDER_MISSING`。rev25 缺少评审记录或占位。将本轮结论落为 `reviews/ARCH-0001.rev25.review.json` 后，重跑同一检查即可复核。普通 `arch check` 为 0 error，仅有 `W_ARCH_BUDGET_UNCALIBRATED`。
- `confirmation.reason` 已明确写出 `teaching.layer` 从 `domain` 改为 `service`。除 7 个已交付模块的状态和这一次换层外，组件、模块及层定义与 rev24 逐字一致。`current_state` 保留原 13 条，只追加 7 条，20 条均无重复。[签字理由](F:/codist/arch/ARCH-0001.md:2737)
- `drawing_relations.py` 实测 400 行，已移出基线。仅 `dispatch.py`（791/800）、`ledger_store.py`（499/800）、`submit.py`（690/800）的有效额度上调。草案与应用稿逐字节一致，seq294 绑定的 rev24 父摘要、rev25 目标摘要和全部 17 项额度变化均与实物相符。[授权事件](F:/codist/ledger/current.jsonl:294)
- **P2**　代签仍引用 `#m7-capacity`，seq294 使用 `#arch-rev25`。两者的授权关系可在评审记录中写明，便于追溯。本次基线授权已按摘要和差额独立核实。[代签引用](F:/codist/arch/ARCH-0001.md:2736)

REVIEW: block