# C3A 逐文件回执

- `src/codist/code_registry.py:13` → 并入 `FLOW_CODES`；说明 `E_USAGE` 已登记且 note 无专用拒绝码。
- `src/codist/flow_model.py:61` → 用两个现有常量组成 `FLOW_CODES`，不改流程行为。
- `src/codist/drawing_checks.py:1161` → 说明缺覆盖及复用条件，不再声称文件不存在。
- `src/codist/drawing_codes.py:484` → 同步 `E_CREATED_COVERAGE` 修法，保留 AST 方法要求。
- `tests/test_cli_exit.py:91` → 撤销双属主豁免，干净副本图纸检查要求零 finding 和退出 0。
- `tests/test_decision_record.py:259` → 移除 `E_DECISION*` 过滤，断言所有 codes 为空。
- `tests/test_m5b_checks.py:1070` → 对存在及不存在的未声明路径断言完整的新文案 finding。
- `tests/test_flow_note_codes.py:14` → 新增源码拒绝码到注册集合的覆盖检查。
- `docs/DRAWING-CODES.md:447` → 同步覆盖规则及既有路径复用条件。
- `docs/TODO.md:695` → 更新文案、码表处置状态和两条排序警告的后续责任。
- `dispatch/C3A/report.md:1` → 记录三项处置、定向结果、未结项原因及后续。
- `dispatch/C3A/run/` → 保存定向测试、只读门禁和独立评审启动尝试的输出。
