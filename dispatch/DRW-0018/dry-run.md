# DRW-0018 注册干跑（rev3 / repair amend）

- 图纸：DRW-0018 rev3，drawing_hash 前 8 位 `48d897b7`
- 缺口 1（D-02/D-04/D-06 指向未声明的测试文件）→ 已处置：统一到 `tests/test_m5c_rules.py`，与 steps 的 C-01…C-15 一致。
- 缺口 2（REQ-124 的 tech 显式声明无处可写）→ 已处置：新增 `drawing_schema.py` 的 tech 字段交付（D-08）与 W-04 接线。
- 缺口 3（wiring e2e 指向不存在的模块）→ 已处置：W-01…W-03 改为 `tests.test_m5c_rules.<Class>`。
- 缺口 4（REQ-124/125 会让 M5B 的 TechSubset / CreatedCoverage 旧口径测试转红）
  → 已处置：T01/D-09、T02/D-10 声明迁移 `tests/test_m5b_checks.py`。
- 评审：注册前先落占位债。
