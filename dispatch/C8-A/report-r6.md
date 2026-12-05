STATUS: done

`E_ARCH_CLOCK_STRUCTURE` 已登记到 `drawing_codes.OTHER_CODES` 的 `8.5 架构` 分组，owner 为 `C8-A`。`arch_clock` 发出的 `E_ARCH_CLOCK_READ` 已在同一分组，`code_registry` 将该表并入 `KNOWN_REJECT_CODES`，`terminal_rows()` 将其纳入文档对照。`docs/DRAWING-CODES.md` 已同步新码及修复指引。

修改前单跑 `test_arch_source_codes_are_registered`，断言的差集只有 `E_ARCH_CLOCK_STRUCTURE`。修改后在仓库根使用 Python 3.12.9 和 `PYTHONPATH=.;src` 运行指定的九个模块，退出码为 0。

```powershell
& $py -m unittest tests.test_arch_progression tests.test_arch_clock_shape tests.test_arch_v4_gates tests.test_arch_review tests.test_arch_register tests.test_review_record_gate tests.test_drawing_codes_have_fix tests.test_m5c_rules tests.test_capability_claim_binding -q
```

```text
----------------------------------------------------------------------
Ran 151 tests in 16.630s

OK (skipped=1)
```
