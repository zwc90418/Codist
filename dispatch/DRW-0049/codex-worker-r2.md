DRW-0049 第二轮候选已修，`T01 → T02 → T03` 切分不变。生成器退出 `0`；文本和 JSON 两次 `list` 检查均退出 `2`，**唯一阻断是 `E_PLACEHOLDER_MISSING`**。未写占位、未发起独立评审、未登记。

三任务均追溯 `REQ-184` / `AC-210`，T03 的七条原验收命令不变。图纸已钉 ARCH rev54，并写明 `ratchet.allocated` 的账本校验和棘轮消费契约；本轮不改生产代码。

额度目标按工作树实测写入：`ledger_core.py` 979→994、`ledger_shapes.py` 540→552、`agents_config.py` 400→405，保留指定增量，未填授权号或流水号。

三条命令原样输出、最终哈希和督导待办见 `dispatch/DRW-0049/report-r2.md:1`；本地自评见 `dispatch/DRW-0049/self-review.md:1`。