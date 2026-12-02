# 独立评审（T03 第二轮 / final）：rev18 后的 T03 是否可受理

你是独立评审者，只读。**不要跑测试套件**（会挂死），不改文件，不写账本。

## 受审对象

- 图纸 `drawings/DRW-0049.md`（**rev18**）：`W-01/02/03/05/07/13`、`EP-02`、T03 的 `authority_of`、`## rev18 变更说明`。
- 上一轮你的结论：`dispatch/DRW-0049/T03/astra-r1.md`（P1：c2 缺生效配置反例；P2：四条 W 负例绑错码、W-07 调用边失真）。
- 本轮回执：`dispatch/DRW-0049/T03/report.md`。
- 用例与被测实现：`tests/test_m10_ratchet.py`、`src/codist/{arch,arch_ratchet,arch_headroom,arch_review,ledger_store,ratchet_inputs}.py`。
- 需求原文：`prd/PRD-0001.md` 的 `AC-210`（逐字；`criterion` 是语义判据）。

## 只判三件事

1. **c2 现在能不能锁住「生效配置」这条权威。** 读 `tests/test_m10_ratchet.py` 的 c2：配置 421、文件 450、提交 `limit=422, to=661`，断言 `E_LEDGER_SCHEMA` 且账本与 HEAD 字节不变。请自己判断：如果删掉 `src/codist/ledger_store.py` 里对生效配置的核对，这条用例会不会红？给出机制说明（不是"我读了，看着对"）。
2. **rev18 的接线是否与真实生产路径一致。** `W-01/02/03/05` 分别绑 `E_CONFIG` / `E_TYPE_MISMATCH` / `E_CONFIG` / `E_CONFIG`；`W-07` 指向 `arch_headroom#headroom`（真实回放 `pick_allocation`）；`W-13` 指向 `arch_ratchet#allocation_valid`，要求 c1/c4 直接钉它的契约（`tests/test_m10_ratchet.py:117/167/178`）。核对每条的 `from`/`to`/`error_code`/`negative_case` 是否与代码实际行为相符，特别是"拒绝发生在哪个边界、结构化码是什么"。
3. **c1–c7 有没有被这轮改动稀释**：方法名仍是七个、断言强度没降、正反两侧都在、没有把判定 mock 掉、没读实仓 `ledger/`/`arch/`。

## 已披露、不要重复报

- `tests/test_arch_register.py::test_unreadable_ledger_blocks_unregistered_arch` 的 `E_SAMPLE` 夹具失败是既有缺陷（backlog K1）；
- `allocation_valid` 在生产回放里不是入口（回放走 `pick_allocation`），rev18 让 T03 用单元级断言钉它，避免它变成死代码——这是**有意为之**，你可以质疑这个安排是否合理，但不要当成"接线造假"重复报；
- 分配事件无"可信预测量收据"、11 条历史分配无 `limit`、逐笔拆分债推迟到收口——都已披露。

## 输出

P0–P3（没有写"无"），每条：对象 + 规则 + 修法。最后一句必须 **受理** 或 **暂不受理（列阻塞项）**。
