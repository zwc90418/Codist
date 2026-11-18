# C4-r10 定向验收

STATUS: done

- 真仓 `arch check arch/ARCH-0001.md` 退出 `0`，**0 阻塞 / 20 告警**；`--placeholder` 退出 `2`，唯一阻塞 `E_PLACEHOLDER_MISSING`。两种命令各跑两次，输出字节一致。见 `run/03-arch-check-after.out:36`。
- 候选 `arch_hash`：`52c2ad29ab4b266c33c8744d15c0d5a08657b8c298b4e6c5b741df3871584b57`；`105746` 字节；SHA-256：`c876cae7802f7c3a534740deac390718c5f0b5d3c27b621e50d71e43a5a08a65`。允许清单 SHA-256：`112af6e5c4bb95c03419d8e8125062d85eab2a6fcb5e69d8675e82af2e1e3fd3`。两文件前后字节未变。
- 静态 import 闭包仍为 **71 个模块**；**11 次命中与 11 条登记逐 `(path, line)` 计数相等**。只在临时文件把同一候选升为 rev21，再对真仓运行 `arch check`：退出 `2`，11 条时钟例外全部到期；另外有 46 条非时钟的棘轮逾期。见 `run/05-clock-scan.out:20`。
- `run/02-gate-probes.out`、`run/03-arch-check-after.out`、`run/04-target-tests.out`、`run/05-clock-scan.out` 均已重跑。32 个定向模块、320 项 `OK`，退出 `0`。49 个坏输入在临时根配对检查，同码同告警，无事件或快照。未在真仓注册、签字或重建，未跑全量套件或调用 Codex 评审。

## 调用形态探针

均走真实 `arch check`。阻塞项各只报一条 `E_ARCH_CLOCK_READ`，路径为 `src/codist/__init__.py` 的调用行。见 `run/05-clock-scan.out:40`。

| 场景 | 退出码 | 调用行 |
|---|---:|---:|
| 函数定义后才导入全局 `stamp` | 2 | 2 |
| 外层函数先定义闭包、后导入 `stamp` | 2 | 3 |
| `d = date; d.today()` | 2 | 2 |
| `from time import time as t; t()` | 0 | 无命中 |

**裸 `t()` 不被本判据拦截：这是明确的合同边界，不是 P1。** 门禁只检查 `.today()`、`.now()`、`.time()` 和裸 `time()` 的调用形态，不推断其他裸名的目标。`ctx['today']` 不是调用，也退出 `0`。会误中的非时钟调用仍须逐次登记限期例外，测试验证了 `datetime(2000, 1, 1).time()` 可凭例外放行。

## 旧用例处置

- 删除 `test_each_call_on_ambiguous_clock_binding_blocks_until_definite_rebind`：旧规则禁止对歧义绑定发起任何调用，甚至 `.fromisoformat()`，且以确定性重绑解除阻塞；新规则没有这种状态。该夹具的 `.today()` 调用行仍在 `test_calls_match_by_shape_regardless_of_bindings` 拒绝，`date()` 与 `.fromisoformat()` 的非匹配形态在 `test_unrelated_call_shapes_do_not_block` 验证放行。
- 替换 `test_ambiguity_between_non_clock_bindings_does_not_block`：不再比较绑定目标是否为时钟；原双分支 `date()` 放行断言完整迁入 `test_unrelated_call_shapes_do_not_block`。
- 改名并保留调用行断言：`test_calls_use_bindings_reachable_at_their_source_position` → `test_calls_match_by_shape_regardless_of_bindings`（原四个夹具保留）；`test_method_uses_enclosing_bindings_not_class_branches` → `test_method_call_matches_despite_class_and_module_rebinds`。
- 替换 `test_local_and_class_aliases_do_not_leak_to_siblings_or_methods`：作用域隔离不再参与判定；新用例仍覆盖普通函数、异步函数、类体和方法，断言四个 `.today()` 调用行。原裸 `wall()` 不再当作命中，另有 `t()` 边界测试明确断言放行。
- 静态闭包、缺文件、同一行两次调用、未消费的 1/2 和 0/2 条例外、清单外新行、到期和注入值的行为均保留验证。

`G-LAYER-EDGE-3` 仍是同一条 import，删去别名解析后其实际位置从 `src/codist/arch_clock.py:42` 移到 `src/codist/arch_clock.py:18`；本轮保留候选的旧行号，实际位置记录在 `run/02-gate-probes.out:61`，既有 `supervisor/M3` 收敛安排不变。
