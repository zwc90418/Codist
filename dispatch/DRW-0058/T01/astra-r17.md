verdict: fail  
counts: P0=0, P1=0, P2=0, P3=1

**R16 P2 已闭环。** 两个原反例都带有合法的 `policy_id`，现在会在生成历史栏之前被六键校验以 `E_LEDGER_SCHEMA` 拒绝，不会再把纯绿任务误报为已钉依据。合法的历史值 `None` 仍对应 `legacy@1`、`basis_pinned=False`。`tests/test_m10_gate_consistency.py:773` 的回归用例绕过提取器，直接断言双栏入口的错误码，以及红步入口的 `gap=True`。

**剩余 P3：缺少 `policy_id` 被误报为未知策略。** 直接传入 `task_bases={"DRW-0023/T13": {"red_refs": ["C-01"]}}` 时，`src/codist/closure_policy.py:350` 用 `.get()` 得到 `None`，下一行先调用 `resolve_policy(None)`，抛出 `E_FIELD_OUT_OF_RANGE`，未进入六键校验。输入仍被拒绝，不会误放行，但错误码不符合缺键应报 `E_LEDGER_SCHEMA` 的约定。建议区分“键缺失”和“键存在但值未知”，并为前者补一条直调断言。

七文件范围内未发现其他 P0–P3。结论基于只读静态复核；未修改文件、未运行测试套件。单独调用纯函数的动态核验因 `py` 未找到解释器而未执行。