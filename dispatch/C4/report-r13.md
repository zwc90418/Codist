# C4-r13 收据

STATUS: done

只更新测试夹具、时钟测试、证据脚本及其输出。未改 `src/`、架构候选、12 条允许清单或 r12 扫描判据。

## 工作树验证

Python 3.12.9，仓库根设置 `PYTHONPATH=src;.`；未复制工作树或隔离应用补丁。

| 命令（省略 `-B -X utf8`） | 退出 | 结果 |
| --- | ---: | --- |
| `python -m unittest tests.test_arch_clock_shape tests.test_arch_v4_gates tests.test_arch_register` | 0 | 32 项通过，见 `run/04-target-tests.out:9` |
| `python -m unittest -b <32 个模块>` | 0 | 320 项通过；28 个 `test_arch_*` 模块加原有 4 个相邻模块，仅将时钟模块更名，完整命令见 `run/04-target-tests.out:1` |
| `python dispatch/C4/run/probe_r12.py` | 0 | 扫描 100 个 Python 文件，12 次命中与 12 条登记逐 `(path, line)` 计数完全一致，见 `run/05-clock-scan.out:1`；49 个临时根负例对照无事件或快照，见 `run/02-gate-probes.out:79` |
| `python -m codist.arch check arch/ARCH-0001.md` | 0 | 0 阻塞、20 告警，双跑输出字节一致，见 `run/03-arch-check-after.out:36` |
| 同一检查加 `--placeholder` | 2 | 唯一阻塞 `E_PLACEHOLDER_MISSING`，仍有 20 告警，双跑输出字节一致，见 `run/03-arch-check-after.out:74` |

五类负例均退 2：未导入模块的新调用、单命中双登记、零命中一登记、到期修订已过、源码根缺失或无 Python 文件。证据另含同址两次命中一条登记及调用形态的正反对照；测试还验证了总数同为 12 但位置错开的情况会同时指出漏登记的行和多余登记的下标。旧时钟探针的 23 个检查也单独通过。

- `arch_hash`：`52c2ad29ab4b266c33c8744d15c0d5a08657b8c298b4e6c5b741df3871584b57`
- 文件 105746 字节；SHA-256：`c876cae7802f7c3a534740deac390718c5f0b5d3c27b621e50d71e43a5a08a65`

## 旧闭包用例与夹具

- `initializer_case`：不再用导入链补全初始化文件；根与多级 `__init__.py` 仍须命中，由 `test_root_and_nested_initializers_are_scanned_without_imports` 验证。
- `drawing_task_case`、`DRAWING_TASK`：不再借生产图纸模块证明传递可达性；改用无人导入的嵌套模块验证同址一对一、二对一、二对二及未消费的登记下标。真实 `drawing_task.py` 两处位置仍在扫描证据中。
- `ALLOWLIST`：旧夹具名不再导入，改用仅表示文件路径的 `CLOCK_ALLOWLIST`；没有改清单或放宽匹配。
- `ORDERED_ALIAS_CASES`、`CALL_SHAPE_CASES`、`BARE_ALIAS_SOURCE`：不再把别名绑定、重绑顺序或接收者解析当判据。迁移为看调用形态的对照；旧探针仍验证重绑前后 `date.today()` 均命中，改名的裸调用不命中。
- `missing-imported-file`、`relative_import_audit` 及相对导入目标缺失阻塞用例：导入不再决定范围，目标不存在本身允许；实际存在的坏源码仍按文件及行号阻塞，源码根缺失或为空仍阻塞。

未在真仓注册、签字或重建；未跑全量套件或发起 Codex 评审。占位记录仍是正式注册前置，不是本轮阻塞。
