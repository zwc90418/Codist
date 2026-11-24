**总评：fail，不能验收。** 四码迁移正确，禁写集未动；未通过的是恢复步骤的完整性，以及工单要求 `6/6 OK` 与禁写测试之间的硬冲突。未发现 P0。以下结论来自只读核查，未修改文件，未运行 unittest 或测试套件。

| 题 | 结论 | 核验结果 |
|---|---|---|
| 1. 四码归类与夹具 | **pass** | 两条 `BLOCK_*` 均为 `STATE_GATES / HUMAN / human_decision_only=True`，另两条均为 `CORRUPT_ENV`。以 R03 完工态而非 `HEAD` 为基线：`363 + 33 = 396`，本轮恰删指定 4 条，剩余 392 条逐项相等、严格升序、无重复。相对 `HEAD` 显示净增 29 条不是误改。 |
| 2. 两条 `BLOCK_*` | **fail · P1** | 所列 CLI 参数均与 argparse 一致；没有用 `flow check` 或 `ledger verify` 冒充 remedy。两条人工标记符合 §0，但 note 和复验不能覆盖同码的实际分支，详见下文。 |
| 3. 两条 `CORRUPT_ENV` | **fail · P1** | 两条的归类、主要触发原因及 CLI 参数正确；但配置重写缺必需输入，投影复验固定在 L1，不能据此确认原故障解除。 |
| 4. 既有条目与禁写集 | **pass** | `tests/gate_remedies.py` 的 diff 只有两段纯新增，共 50 行，既有条目零改动。逐路径核对 `order.json` 的 `no_write`，没有已跟踪改动或新增未跟踪文件。 |
| 5. 分类与验收 | **分类 pass；验收 fail · P1** | 静态清点 `33 STATE_GATES + 29 CORRUPT_ENV + 392 EDIT_CANDIDATE = 454`，去重后仍为 454，故两两不交。AST 等式收据为 `454 True [] []`。12 道门禁均为 0，但 liveness 是 **5/6**，不是 6/6。见 `dispatch/M8/REPAIR-02/R03B/evidence.log:22`。 |

**P1 的具体依据**
- **`BLOCK_WORKER_CONTEXT`**：`milestones confirm/check` 是计划 pin 过期后的合理步骤，但不是所有同码故障的修法。例如通道 `project` 指错根也发此码，源码明确要求修配置；重确认计划不会改变通道根，计划检查通过也不能证明 worker 上下文恢复。应保留 §0 的人工分流，按错误明细选择修法，而非一律重确认。见 `tests/gate_remedies.py:219`、`src/codist/worker.py:324`。
- **`BLOCK_WORKER_DENYLIST`**：保护文件确被改动时，人工恢复是正确的 `state_changes`；但派发前快照失败或 `--run-dir` 落在保护区时，尚无本轮 `denylist.json` 可查。重派还会重新采集基线，不能代替与原收据比对；复用旧 run 目录也会因 `exist_ok=False` 失败。应区分派发前拒绝和派发后审计，后者先对原基线验恢复，再用全新、非保护目录重派。见 `src/codist/worker.py:252`、`src/codist/worker.py:309`、`src/codist/worker.py:327`。
- **`E_CONFIG_WRITE_CONFLICT`**：note 正确定位到 `os.replace` 成功后的目录身份复核。遗漏的是 `config write` 必须从 **stdin 读取完整 JSON 配置层**；只填 `{scope}` 和 `{root}`，交互时会等输入，空输入则不能重写。应明确恢复哪一层、从何处提供经核对的原始 JSON，再执行 `validate`。见 `tests/gate_remedies.py:746`、`src/codist/agents_config.py:371`、`src/codist/config.py:89`。
- **`E_LEDGER_VIEW`**：人工恢复已注册图纸字节，匹配真实性校验失败这一分支；`ledger recover` 只恢复 HEAD 或缺失的空 current，`registry rebuild` 不修坏图纸。尤其是 `ledger view` 的异常出口覆盖两层，当前却只复验 `--tier 1`；若原调用是 L2，L1 成功不能作为恢复收据。应按异常定位损坏对象，并重放原 tier，或两层都验。见 `tests/gate_remedies.py:752`、`src/codist/ledger.py:45`、`src/codist/ledger_view.py:63`、`src/codist/ledger_view.py:367`。

**处置：worker 应提 `propose(repair)`，不得自行改测试。** §0 要求在原 9 条之外新增 2 条人工门，而 `tests/test_gate_liveness.py:2186` 在检查任何 remedy 之前就断言数量必须等于 9；`dispatch/M8/REPAIR-02/R03B/order.json:20` 又明确禁写该文件。三项要求无法同时满足。建议申请仅放开该人工门测试：更新预期成员并为新增两条补离线可执行证据，不要只把 `9` 改成 `11`；在现有写集内补齐上述恢复说明后再复审。