# 只读复审：DRW-0049 / T02（第一轮三条偏差是否真关）

只读，不跑测试，不改文件。第一轮见 `astra-r1.md`；本轮实现见 `report-r4.md`。

## 三条要逐条判

1. **启动会拒的配置签出额度**（反例 1）：现在 `ratchet_inputs.effective_line_limit(root)` 是启动与追加的唯一入口——读配置、只认已注册锚给的基线并核验 sha、无锚按空集、算 `non_exempt_max`、交 `arch_review.resolve_line_limit`。请确认：**实测 400、配置 399 时，追加是否真的签不出额度**，以及"先合法调高配置、再写分配、再调回"这条路径是否仍然合理（回放取 min）。
2. **未登记工作副本冒充豁免**（反例 2）：无注册锚时基线必须为空；有锚时要核 `arch.registered` 钉住的正文快照 + marker + 基线快照 + `arch/ratchet.json` 的 sha。请确认没有旁路（例如只改 `arch/ratchet.json` 不改快照、或快照与 marker 不一致时被放行）。
3. **占位门改写结论**（反例 3）：首遍用运行时行限复核，占位门只追加自己的阻断。请确认：有效额度 + 独立阻断并存时，**不出现**假的 `E_ARCH_RATCHET_GROWTH`，而真实超额仍然出现。

## 另外两条顺带看

- `ledger_store.py` 从 532 行降到 396 行：确认删掉的是被抽到 `ratchet_inputs` 的重复实现，**没有**删掉审批、越权留痕、锁内顺序等必要逻辑。
- `ratchet_inputs.py` 从 34 行涨到 295 行：确认它没有变成"第二个权威"（配置解析仍走 `agents_config`、行限语义仍走 `arch_review.resolve_line_limit`）。

## 输出

```
## 结论
（accepted / accepted-with-notes / rejected）

## 三条偏差
- 1/2/3：已关 / 未关 + file:line

## 顺带两条
- ledger_store 缩减：安全 / 有问题
- ratchet_inputs：单一入口 / 第二权威

## 反例（若有）
## 必须继续修的清单（标：AC-210 文本依据 / 超出文本）
```

以 `AC-210 c1–c7` 文本为准。已披露四条局限不要重复报（无可信量测快照、未收口跨段借用、11 条历史事件缺 `limit`、拆分债留收口面）。
