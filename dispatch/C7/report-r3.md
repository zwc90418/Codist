# C7-r3 验证收据

**STATUS** 通过

`tests/test_drawing_arch_pin.py:323` 新增注册事实注释，第 324 行将 `DRW-0008` 的预期 schema 设为 `codist/drawing@7`。账本 `drawing.validated` seq 284 对应图纸 rev5，快照钉住 ARCH rev20。

## 验证结果

| 命令 | 退出码 | 输出 |
| --- | --- | --- |
| `python -m unittest tests.test_drawing_arch_pin` | `0` | `Ran 20 tests in 2.876s`，`OK`，含 `IntegrationTest` |
| `python -m unittest tests.test_review_record_gate tests.test_review_gate_roots tests.test_prd_register_review_gate` | `0` | `Ran 46 tests in 3.236s`，`OK` |
| `git diff --stat -- tests/test_drawing_arch_pin.py` | `0` | `1 file changed, 2 insertions(+)` |
