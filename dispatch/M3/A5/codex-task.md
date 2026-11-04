# codex 只读复核（A5，round 2）

你是独立评审者。仓库 `<仓库根>`。只读，不修改文件、不写账本、不写 Git。

## 上一轮结论

`P0=0 / P1=1 / P2=1`（round1 全文见 `dispatch/M3/A5/codex.round1.md`）：

- P1：`drawing_arch_pin._distinct_hashes` 忽略缺失/非字符串 `arch_hash`；同一
  `(arch_id,revision)` 若一条事件合法、另一条缺 hash，会被洗成单一 hash 放行。
- P2：`write_owners(merge=False)` 留下“按单块重建全局表”的公开误用面。

## 本轮改动（请只核这两处及回归面）

1. P1 已修：改为 `_event_hashes(payloads)`——任一匹配事件缺合法 64 位小写
   `arch_hash` 即返回 `None`，调用方报 `E_ARCH_PIN_HASH`；新增回归
   `tests/test_drawing_arch_pin.py::PinGateTest::test_event_without_arch_hash_is_refused`
   构造“一条合法 + 一条缺 hash”的同版本事件。
2. P2 已修：`write_owners` 删掉 `merge` 参数与“单块重建”公开路径，恒为
   “读现有表 → 按 path 覆盖 → 只增不减”；`tests/test_ownership.py` 的 merge 测试
   与 `tests/test_check_registry.py` 的单图 check 前后条目数测试保留。

## 只核这些

- P1 的修复是否真的封住 fail-open：缺 hash、非字符串 hash、多条不同 hash 是否都拒；
  正常三方一致是否仍放行。
- P2 修复后是否还有任何调用方能压掉全局 `OWNERS.json`；`merge` 是否已无引用。
- 两处修复有没有回归 `@6` pin 门、`@5` 只读兼容、stale 语义、`check_registration`。
- 边界：不得有 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/ARCH-0001.md`、
  账本、Git 改动。

## 运行环境

**不要运行 `pytest` / `unittest`**：本会话是只读沙箱，无可用临时目录且
`ledger/.lock` 不可写，运行全量会得到 654 个环境假失败。施工会话已在可写环境
跑全量并记录到 `dispatch/M3/A5/report.md`；你只做静态核验与必要的只读读文件。

## 输出

- 先给 `P0=n / P1=n / P2=n`。
- 逐条 `[P0/P1/P2] 文件:行 问题 → 建议`。
- 无未处置 P0/P1 时明确写“未发现未处置 P0/P1”。不要复述背景，不要修改文件。
