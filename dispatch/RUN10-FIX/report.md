STATUS: done

- 变更：`src/codist/teaching.py`、`tests/test_worker_contract.py`、教学夹具、`docs/WORKER.md` 与 `docs/DISPATCH-TEMPLATE.md`；未改正式材料或闭合入口。
- 教学门接受自洽的 `codist/run-baseline@2` 记录及至少两份独立路径、字节哈希可复算的证据；拒绝旧形状、无效路径、哈希漂移、计数不符和不合规记录。基线与上轮对比规则不变。
- `unittest tests.test_worker_contract.Teaching -v`：8 项通过；`unittest tests.test_worker_contract -v`：178 项通过。两条均使用 Python 3.12.9，证据与 SHA-256 见 `receipt.md`。
- 预期红灯：正式树 `teaching.closure_gaps` 实测返回 `teaching:M7` 的 `E_FIELD_MISSING /rerun/record`；现有 `closure check --milestone M7` 会据此拒绝，不用改正式材料消红。
- 未证明：未跑真实 RUN10、未跑正式树完整收口或全量测试、未发起评审。夹具只能证明门禁行为，不能证明正式实验发生。
