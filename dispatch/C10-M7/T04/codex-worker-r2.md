T04 r2 两条 P1 已修复。

- 提交判定核对同一派发的实际配置。即使摘要一致，`started` 中记录的组、提示词哈希或类型 md 哈希不符也会拒绝。类型 md 哈希缺省时取 `requested` 记录，`group_id` 缺省时仍核对其余字段。`src/codist/worker_receipt.py:219`
- `not_applicable` 仅允许用于需求讨论阶段。新增用例同时修改收据和 `requested` 的阶段，验证 `prd`、`build`、`reviewing` 均被拒绝。`tests/test_worker_contract.py:1291`

`Receipt` 11 项、AC-173/c1–c5 逐条、指定回归 211 项均退出 0。日志索引见 `dispatch/C10-M7/T04/receipt.md:90`。

STATUS: done