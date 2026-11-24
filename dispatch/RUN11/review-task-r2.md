# RUN11 自评审复核任务书（r2）

你是独立只读评审者（read-only），承接 `F:\codist\dispatch\RUN11\codex-r1.md`（r1 结论 `fail`：`P0=0 / P1=3 / P2=3 / P3=3`）。工作目录为 `E:\codist_run11`。

## 背景说明

施工 agent 在 `r1` 之前已执行 `full` 将 `DRW-0001 rev1` 写入 `ledger/current.jsonl` seq 5 与 `drawings/REGISTRY.json`。受两条硬规矩共同约束：
1. 已注册 `rev1` 不可原地改写（否则 `E_REVISION_REWRITTEN`），且禁止手改 `ledger/` 与 `drawings/REGISTRY.json`；
2. 本轮代签授权明文限定仅 `E:\codist_run11` 的 `DRW-0001 rev1 confirmation`，禁止代签 `rev2` 或其它制品。

因此施工 agent **没有**原地改写 `DRW-0001.md` rev1，也**没有**越权代签 `rev2`；而是将 `F:\codist\dispatch\RUN11\worker-report.md` 改为 `STATUS: blocked`，修正了报告与回执中的两处失实表述（撤回“每条边真实返回所填拒绝码”，修正 `DEC-01` 误引），并在 `worker-report.md`、`receipt.md` 与 `E:\codist_run11\docs\progress.md` 中完整如实披露 r1 的 3 条 open P1、3 条 P2、3 条 P3 及阻塞原因。

## r2 请核查的四件事

1. **已注册 `rev1` 与账本完整性未被破坏**：`drawings/DRW-0001.md`、`drawings/DRW-0001.rev1.json`、`drawings/REGISTRY.json`、`ledger/current.jsonl`、`ledger/HEAD.json`、`run/gates.log`、`run/first-round.json` 均保持原样，无原地篡改、无越权 `rev2` 签署。
2. **报告与收据的诚实性修正**：核对更新后的 `F:\codist\dispatch\RUN11\worker-report.md`、`F:\codist\dispatch\RUN11\receipt.md`、`E:\codist_run11\docs\progress.md` 是否彻底消除了 r1 指出的过度声称（“每条边真实返回所填拒绝码”）与 `DEC-01` 错引，且没有将 `codex-r1` 伪报为 pass。
3. **卡点定性是否准确**：确认 `STATUS: blocked` 与“受 rev1 不可变与 rev1-only 代签授权约束，3 条图纸 P1 须等操作员授权升 rev2 修复”的定性是否准确合理、不越权。
4. **明确区分两层结论**：
   - 图纸 `DRW-0001 rev1` 本体是否仍有 3 条 open P1（仍不得进入派工/开工）；
   - 本轮 `RUN11` 派工回执（含证据链、诚实停机、教学缺陷记录、代签合规）是否已无新的 P0/P1 报告缺陷。

## 输出格式

1. 总结与结论（分别给出「图纸本体状态」与「回执/证据链复核结论」+ P0/P1/P2/P3 计数）
2. 四项复核逐条证据
3. Findings 列表（新增或未关闭项逐条列明）
