**T04 r2 复审通过。** r1 的两条 P1 均已关闭。

- **实际配置**：提交门禁核对 `dispatch.started` 的提示词哈希和已记录的 `group_id`。类型 md 哈希优先取 `started`，缺键时回查 `requested`。用例只改 `started.group_id`，保留原摘要，断言以 `E_RECEIPT_CONFIG_MISMATCH` 拒绝并指出 `config.group_id`。可选 `group_id` 缺省时只核对其余字段。[实现](F:/codist/src/codist/worker_receipt.py:191) · [用例](F:/codist/tests/test_worker_contract.py:1322)
- **讨论豁免**：仅 `requirements`、`reqdiscuss`、`discussion` 三项同时匹配时允许 `not_applicable`。用例将收据与请求的 `stage` 同时改为 `prd`、`build`、`reviewing`，三种情形均断言以 `E_FIELD_OUT_OF_RANGE` 拒绝 `review`。[实现](F:/codist/src/codist/worker_receipt.py:78) · [用例](F:/codist/tests/test_worker_contract.py:1307)
- **原有语义**：顶层 11 个字段及嵌套对象仍按闭集校验。规范序列化不受键序影响，`at` 与结束事件时间逐字一致。`pending` 仅允许代码 worker 首提，且 `first_submission` 必须是布尔值 `True`。[序列化用例](F:/codist/tests/test_worker_contract.py:1281) · [时间用例](F:/codist/tests/test_worker_contract.py:1347) · [首提门禁](F:/codist/src/codist/worker_receipt.py:227)

本次为只读复核，未运行套件或写入文件。T04 收据记录 `Receipt` 11 项及指定回归 211 项通过。[验证记录](F:/codist/dispatch/C10-M7/T04/receipt.md:95)

REVIEW: pass