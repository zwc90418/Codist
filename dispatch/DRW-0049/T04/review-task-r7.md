# 独立评审（第七轮 / final）：T04 rev17 是否可受理

你是独立评审者，只读。**不要跑测试套件**（会挂死），不改文件，不写账本。

## 受审对象

- 图纸 `drawings/DRW-0049.md`（**rev17**），`W-11`、`D-10`、`## rev16/rev17 变更说明`。
- 上一轮你的结论：`dispatch/DRW-0049/T04/astra-r6.md`（P0/P1 无；两条 P2）。
- 本轮代码回执：`dispatch/DRW-0049/T04/report-r6.md`（rev16 的代码改动；rev17 只翻图纸绑定，无代码改动）。

## 只判这两条 P2 是否真关上（其余已在上轮核实，不要重开）

1. **硬限处的余额**：`src/codist/arch.py` 现在对"`lines > 限`"**或**"存在有效分配"的文件都输出 `remaining` 与 `default_remaining`。请自己用临时账本构造 `400 → 405` 的分配，读 400/401/405 三个点，确认分别是 **5 / 4 / 0**，且 `default_remaining` 恒为 200；再确认"400 行且无分配"的文件**不**输出这两个字段（不要变成对每个文件都算）。
2. **负例绑定的码**：`docs/DRAWING-CODES.md` 与 `src/codist/codes.py` 的 `OTHER_CODES` 是否都登记了 `E_CONFIG`（组 9.10、owner T04、可执行 fix）；`tests/test_m10_provisional.py` 的 `test_headroom_rejects_malformed_arch_section` 是否断言 `findings[0].code == "E_CONFIG"`（`E_TYPE_MISMATCH` 只在 message 里）；`W-11.negative.error_code` 是否已是 `E_CONFIG`。

## 顺带确认（不要展开成新章节）

- 上一轮已核实的越权反例（连续换层、旧注册重放）、只读性、`E_CAPABILITY` 语义、层白名单、行数额度（`arch` 182/400、`codes` 276/400、`ledger_core` 1104/1170、`ledger_shapes` 580/580、`ledger_store` 413/545、`ratchet_inputs` 335/400）**没有回退**。
- AC-210 的七个 case 名与 PRD rev51 一致，未被改动。

## 输出

P0–P3 分组（没有就写"无"），每条给对象 + 规则 + 修法。最后一句必须是：**受理** 或 **暂不受理（列出阻塞项）**。
