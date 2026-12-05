verdict: pass  
counts: P0=0, P1=0, P2=0, P3=0

**R17 唯一的 P3 已闭环。** `src/codist/closure_policy.py:349` 已区分三种情况：缺少 `policy_id` 键或传入字符串等非映射值，报 `E_LEDGER_SCHEMA`；键存在但值未知（包括显式 `None`），报 `E_FIELD_OUT_OF_RANGE`；整个 `basis` 为 `None` 时，仍按 `legacy@1` 处理，且 `basis_pinned=False`。

`tests/test_m10_gate_consistency.py:776` 的两条新增反例均直接调用 `evaluate_two_columns`，并在 `tests/test_m10_gate_consistency.py:787` 断言 `E_LEDGER_SCHEMA`。未知策略值的直调断言也仍在，实际位置为 `tests/test_m10_gate_consistency.py:930`。

七文件范围内未发现其他 P0–P3；行数与清单一致。本次仅做只读静态复核，未修改文件、未运行测试套件。