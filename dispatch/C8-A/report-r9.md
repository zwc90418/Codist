STATUS: done

将 `src/codist/drawing_codes.py` 从 812 行压到 808 行，以棘轮使用的 `splitlines()` 计数。`E_ARCH_CLOCK_STRUCTURE` 和 `E_ARCH_RATCHET_OVERDUE` 的投影包含在全表指纹中。按顺序比较 `terminal_rows()`、按排序比较 `KNOWN_REJECT_CODES`，改前改后的联合 SHA-256 均为 `96fee7b32e3238758eed8197532cf6176a26c889821de25a6ef76040d2d7b320`。`arch/ratchet.json` 的 SHA-256 复核一致。

## 架构检查

`& $py -m codist.arch check arch/ARCH-0001.md` 改前和改后均退出 2。唯一的 finding 变化是下面这一项从阻断变为审批内告警。

```text
- E_ARCH_RATCHET_GROWTH /ratchet/src/codist/drawing_codes.py: src/codist/drawing_codes.py 从 768 增到 812，无足额增长审批
+ W_ARCH_RATCHET_APPROVED /ratchet/src/codist/drawing_codes.py: src/codist/drawing_codes.py 从 768 增到 808，审批上限 808。复核审批依据与行数上限
```

原有四条 clock 临时红仍在。一条 `E_ARCH_MODULE_UNMAPPED` 指向 `clock.py`，三条 `E_ARCH_LAYER_IMPORT_INPUT` 分别来自 `dsh_bridge`、`ledger_store`、`prd`。实测基线还有 `E_ARCH_PRD_NOT_LATEST /prd/rev`，`PRD-0001` 已登记到 rev34，ARCH pin 仍为 rev33。该阻断及其他五条告警均在改前复现。

## 定向测试

`& $py -m unittest tests.test_drawing_codes_have_fix tests.test_arch_progression tests.test_m5c_rules tests.test_arch_cli_json -q` 退出 0，包含码表文档投影测试。

```text
Ran 64 tests in 5.087s

OK
```
