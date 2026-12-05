# T04 已知风险

## P2-1：REQ-169 的 L4 生成入口未交付

- **Owner**：supervisor；**到期**：2026-12-31。
- **依赖缺口**：`src/codist/ledger_view.py` 的生成入口与 `ledger view` CLI 目前只支持 tier 1/2，无法给 REQ-173 / AC-199 c5 提供权威 L4 清单。
- **影响**：覆全仍进入 `stage=close` 并生成可复算的唤醒包；包带 `missing_projection: REQ-169`、无 `l4` 字段。不能凭该包声称 L4 已生成、无欠账或可以收口。未覆全仍仅待命。证据：`run/14-p2-1-l4-gap.out`。
- **解除条件**：REQ-169 交付正式 L4 生成入口后，在收口路径调用该入口，并用离线用例核对唤醒包中的 L4 与正式投影一致，再关闭此项。

## R2-L4：收口唤醒不能替代正式 L4

- **id**：`R2-L4`。
- **criterion**：`AC-199/c5` 原文「覆盖当前里程碑全部 REQ 时进入 stage=close、生成 L4 并唤醒收口」；`REQ-173` 原文「队列耗尽且覆全里程碑REQ才进stage=close交REQ-169产L4唤收口」。
- **现状**：收口唤醒包写 `missing_projection: REQ-169`；离线测试 `QueueExhausted.test_milestone_coverage_gates_stage_close` 断言包内没有 `l4`。该测试通过只证明缺口如实标出，不代表 c5 通过。
- **解除条件**：REQ-169 的正式 L4 生成入口落地并接入收口路径；用同一账本快照比对唤醒包中的 L4 与该入口的输出，一致后方可解除。
- **owner**：`supervisor`；**due**：`2026-12-31`。
- **归属**：M9 收口评审必须正面回答，或由 operator 显式接受该缺口。
