STATUS: done

## r3 处置

| 项 | 本轮结果 |
|---|---|
| P1-1 | 四个时间戳调用点统一使用 `clock.py`。三个永久条目按路径、顶层函数名和函数体源码 SHA-256 核准。奇偶分支反例与 `prd.confirm` 恢复直读均触发 `E_ARCH_CLOCK_READ`。 |
| P2-1 | `tz=timezone.utc` 虽然等价，仍改变封存的函数体源码，须重新核准。回归测试验证该改动和行内注释均触发 `E_ARCH_CLOCK_READ`。 |
| P3-1 | `W_ARCH_RATCHET_APPROVED` 的 fix 与文档均为「复核审批依据与行数上限」。`E_ARCH_RATCHET_OVERDUE` 通过 `terminal_rows()` 展示历史收据说明。图纸引用该退役码仍返回 `E_WIRING_NEGATIVE_CODE_UNKNOWN`。 |
| 后续 | 督导在 ARCH rev21 为 `clock` 补 `component=ledger`、`layer=io`、`status=existing`。8 条限期读钟例外由 C8-C 处理。 |

## 替换前后 grep 对照

用 `rg -n 'date\.today\(|datetime\.now\(|time\.time\(|clock\.(now_ms|now_epoch|utc_now)\('` 核对调用点。

| 位置 | 改前 | 改后 |
|---|---|---|
| `ledger_store.py:26` `utc_now_ms` | `datetime.now(timezone.utc)` | `clock.now_ms()` |
| `ledger_store.py:32` `uuid7` | `time.time()` | `clock.now_ms()` |
| `prd.py:641` `confirm` | `datetime.now(timezone.utc)` | `clock.utc_now()` |
| `dsh_bridge.py:81` `sign_cookie` | `time.time()` | `clock.now_epoch()` |

迁入的直读位于 `clock.py:11`、`:15`、`:19`。`prd.py:210`、`:777` 的 `date.today()` 属原有 8 条限期条目，位置与条目原样保留。`ledger_store.py`、`prd.py`、`dsh_bridge.py`、`arch_clock.py` 改前改后分别为 493、859、386、121 行。`clock.py` 为 19 行。

## ARCH 门禁差异

`$py -m codist.arch check arch/ARCH-0001.md` 两次均退出 2。改前 1 error、6 warnings，改后 5 errors、6 warnings。已有的 `E_ARCH_PRD_NOT_LATEST` 仍是 PRD pin rev33 与已登记 rev34 不一致。5 条 `W_ARCH_RATCHET_APPROVED` 和 1 条 `W_ARCH_BUDGET_UNCALIBRATED` 的位置与文案均相同。新增 4 条临时 finding：

- `E_ARCH_MODULE_UNMAPPED` `/modules`，`src/codist/clock.py` 尚未映射为 `existing`。
- `E_ARCH_LAYER_IMPORT_INPUT` `dsh_bridge → clock`，`src/codist/dsh_bridge.py:20`。
- `E_ARCH_LAYER_IMPORT_INPUT` `ledger_store → clock`，`src/codist/ledger_store.py:15`。
- `E_ARCH_LAYER_IMPORT_INPUT` `prd → clock`，`src/codist/prd.py:45`。

仅在内存中给解析后的 ARCH 加上上述模块映射，再运行 `arch_model.check_completeness` 和 `arch_layers.check_imports`，两项均返回 `[]`。独立调用 `arch_clock.check` 扫描工作区，改前改后 rev20 均为 0 条，rev21 和 rev100 各为 8 条 `E_ARCH_CLOCK_READ`，原因均为限期条目 rev20 到期。

## 测试命令与结果

仓库根运行，`$py` 为本机 Python 3.12 解释器，`PYTHONPATH=.;src`。

```powershell
& $py -m unittest tests.test_arch_clock_shape tests.test_drawing_codes_have_fix tests.test_m5c_rules.StepEvidenceContract.test_wiring_negative_retired_ratchet_code_rejected tests.test_arch_v4_gates tests.test_arch_register -q
& $py -m unittest tests.test_ledger tests.test_prd_confirm tests.test_dsh_bridge -q
```

- 第一组共 65 项，64 通过、1 跳过。Windows 无创建目录符号链接的权限（WinError 1314），模拟链接与实际目录 junction 用例通过。
- 第二组 44 项全通过。定向用例覆盖三个时钟函数的单 `return` 约束、返回类型、递增输入、账本毫秒格式及 UUIDv7 毫秒字段。三个永久例外单独在 rev20、rev21、rev100 均通过。
- 本轮已跟踪改动的 `git --no-optional-locks diff --check` 通过。
