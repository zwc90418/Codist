# C7-r3：跟注册事实同步一条断言语（DRW-0008 已迁 @7）

`DRW-0008` rev5 已于 2026-11-19 注册为 `codist/drawing@7`（账本 `drawing.validated` seq284）。
`tests/test_drawing_arch_pin.py` 的 `IntegrationTest.test_registered_drawings_stay_clean` 里有一张
`expected_schema` 字典，仍把 `DRW-0008` 落到默认的 `codist/drawing@5`，于是子测试失败：

```
FAIL (drawing='DRW-0008'): 'codist/drawing@7' != 'codist/drawing@5'
```

## 授权与范围

只改 `tests/test_drawing_arch_pin.py` 一个文件（外加本次 `dispatch/C7/**`）。其它文件一律不动。

## 改动

在 `expected_schema` 里加一条，并按既有注释的风格说明它是**跟注册事实走**：

```python
# A②-1（2026-11-19）把 DRW-0008 rev5 从 @5 迁到 @7 并重钉 ARCH rev20；断言跟注册事实走。
"DRW-0008": "codist/drawing@7",
```

不要改 `for drawing_id in (...)` 的名单，不要改断言方式，不要放宽其它图纸的期望。

## 验证（真跑，贴退出码）

- `python -m unittest tests.test_drawing_arch_pin`（应全 OK，含 `IntegrationTest`）
- `python -m unittest tests.test_review_record_gate tests.test_review_gate_roots tests.test_prd_register_review_gate`
- `git diff --stat -- tests/test_drawing_arch_pin.py` 只应有 1 个文件、2 行新增（注释 + 条目）

## 收据

`dispatch/C7/report-r3.md`：`STATUS`、改动行、三条命令的退出码与 `Ran N tests` 行。
