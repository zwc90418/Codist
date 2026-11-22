P0=0 P1=3 P2=0 P3=0

- **P1-2** `src/codist/drawing_checks.py:174`：`check_deliverable_trace` 仍对整图执行，事后只过滤 `<3` 任务的 finding；`@2 + @7` 用例虽通过，`@3` 至 `@6` 历史任务仍会被这道门拒绝。最小修法：混合 `@7` 图在任务检查前按 `task_versions[position] >= 7` 筛选，保留原任务索引和图级检查；补 `@6 + @7` 反例。
- **P1-3** `src/codist/plan_inputs.py:122`：传入 `events` 会跳过账本验证。只读实测：默认返回 `rev25`；仅传入 `rev24` 的旧 payload，不带事件序号或链哈希，便返回 `rev24`。最小修法：公开的 `load_arch` 不接受外部事件；收口复用已验证事件的逻辑留在内部入口。
- **P1-4** `src/codist/debt_due.py:90`：冻结集为空时，实测新增 `due=0`、`due=-1` 均返回 `E_FIELD_OUT_OF_RANGE`，只有正整数返回合同指定的 `E_DEBT_DUE_BINDS_REV`。最小修法：整数先判冻结身份，未命中统一返回指定码；同步 `tests/test_gate_decoupling.py:241` 和 `tests/test_arch_v4_gates.py:229` 的期望，布尔值仍按类型错误处理。