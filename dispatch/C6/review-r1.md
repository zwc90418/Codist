## 总结

**P0：0；P1：2；P2：0。不能作为 AC-104.4 的机器门提交。** 49 条基线没有夹带，普通直接导入的增量判据也成立；阻塞点是：ARCH 和基线都不变，同一项未登记的跨层依赖，直接导入时 `arch check` 退 2，经包重导出时却退 0。

1. **P1：包导入会丢失目标模块。** `import codist.x.y` 和 `from .pkg import x` 只取第一段；若这一段是包目录而非同名 `.py`，该边直接消失。只读内存复核中，两种写法均使实际 `arch check` 入口退 0、无阻塞。见 `src/codist/arch_layers.py:169`、`src/codist/arch_layers.py:172`、`src/codist/arch_layers.py:197`。
2. **P1：递归扫描的文件没有逐个确认归层。** 完整性门只枚举顶层 `.py`，还排除了 `__init__.py`；扫描器却用不带目录的文件名作为模块 ID，未映射的端点不参与判定。实测经 `__init__.py` 重导出时，扫描器看到了 `__init__ → ledger_store`，整门仍退 0；两个目录中的 `same.py` 也被合并为一条边，不能分别归层。见 `src/codist/arch_model.py:61`、`src/codist/arch_layers.py:198`、`src/codist/arch_layers.py:214`。

## 逐项复核

| 项 | 结论 | 实测 | 残留 |
|---|---|---|---|
| 增量判据 | 直接导入通过复核 | rev20、ARCH 字节不变：新增 `arch_layers → ledger_store` 退 2，报 `E_ARCH_LAYER_IMPORT` 并定位内存源码第 10 行；`due=20/21` 均退 0；`due=19` 退 2，报 `E_ARCH_LAYER_IMPORT_OVERDUE`；移除导入后退 0，该边仅报 `W_ARCH_LAYER_IMPORT_STALE`。与 `dispatch/C6/run/03-negatives.out:1` 一致。 | 只对成功识别、成功归层的边成立。 |
| 层规则 | 已声明模块的规则正确 | `layer` 缺失、为对象、为未知字符串均报 `E_ARCH_LAYER_UNKNOWN`；`domain.depends_on=[]` 时，同层放行、到 `io` 被拒。见 `src/codist/arch_layers.py:140`、`src/codist/arch_layers.py:214`。 | **缺 `layer` 会拒，整个端点未映射却会跳过。** |
| 输入失败 | 所列坏输入均阻塞 | 源目录不存在得到 `E_ARCH_LAYER_IMPORT_INPUT`；注入源码读取拒绝、语法错、基线坏 JSON、条目缺字段，CLI 均退 2。见 `src/codist/arch_layers.py:187`、`src/codist/arch_layers.py:233`、`src/codist/arch_layers.py:241`、`src/codist/arch_layers.py:262`。 | 基线文件不存在按空清单处理，不授权任何例外；与坏 JSON 不同。见 `src/codist/arch_layers.py:231`。 |
| 既有断言 | 未见削弱 | `git diff HEAD -- tests` 为空，`tests/test_arch_register.py` 未改；新增测试为 `tests/test_arch_layer_imports.py:47`。47 项通过是既有收据 `dispatch/C6/run/04-target-tests.out:3`，本轮未重跑套件。 | 递归测试只断言扫描结果，没有验证包身份和归层。见 `tests/test_arch_layer_imports.py:67`。 |
| ARCH 还原 | 确认逐字节相同 | 直接比较 `arch/ARCH-0001.md` 与 `arch/ARCH-0001.rev20.md` 为真；`git diff -- arch/` 为空。真仓 `arch check` 退 0，无陈旧基线告警，与 `dispatch/C6/run/02-arch-check.out:7` 一致。 | `arch/layers-allowlist.json` 是**未跟踪的新文件**，不在普通 `git diff` 中。正文措辞留待 rev21，不计缺陷。见 `dispatch/C6/supervisor-note.md:18`。 |

## 基线 49 条

**未发现夹带。** 真仓重算得到 49 个唯一 `(from,to)`，与 `arch/layers-allowlist.json:1` 完全相等；重新生成的 49 行盘点，包括所有源码位置、目标层、允许层，也与 `dispatch/C6/run/01-inventory.out:2` 逐条相等。再以 HEAD 版本的源码重算，边集差异为零。全部条目均为 `owner=supervisor`、`due=M3`、统一理由；当前实现将 `M3` 映射为 rev20，**若不收敛或变更基线，rev21 会阻塞这 49 条**。见 `src/codist/arch_layers.py:162`。

抽查 5 条均命中实际导入：`src/codist/arch_impact.py:31` → `arch_snapshot`；`src/codist/checklist.py:608` → `drawing_registry`；`src/codist/closure.py:326` → `__main__`；`src/codist/review_store.py:847` → `milestones`；`src/codist/sources_model.py:19` → `claims_check`。

## 结论

AC-104.4 目前只能判为**顶层直接导入已接线**，不能判为“allowlist 外新增越层一律拒”。修复不需要改 rev20 正文或扩充基线：让每个被扫描的源码文件都能唯一归层，不能归层或导入目标有歧义就明确阻塞；再用 `arch check` 级回归覆盖子包、重导出和同名模块。验收标准是上述反例不再退 0，同时现有 49 条基线仍逐条相等。