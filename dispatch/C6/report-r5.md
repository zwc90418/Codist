# C6-r5 收据

STATUS: done

按 r5 判定表处理包成员：初始化器只编译、不执行；预置属性走包边；opaque 初始化器不推断成员缺失。无同名子模块时检查包边，有同名子模块时拒绝不确定输入。干净初始化器的纯子模块自绑定仍走子模块边。机器与人工评审的边界已写入测试模块说明。

## 临时根实测

下表每个场景的独立记录见 `run/03-negatives.out` 的 `r5/` 段。原 25 行逐字节保留；复跑确认历史场景的退出码、诊断码和已记录路径不变。

| 场景 | 退出码 | code / path |
|---|---:|---|
| `setattr-alias-with-child`、`decorator-write`、`importlib-write`、`setattr-direct` | 均 2 | `E_ARCH_LAYER_IMPORT_INPUT` / `pkg.store`（动态写入） |
| `attribute-delete`、`subscript-delete`、`global-only`、`nonlocal-only`、`self-binding-opaque` | 均 2 | `E_ARCH_LAYER_IMPORT_INPUT` / `pkg.store`（动态写入） |
| `setattr-alias-no-child`、`predefined-no-child`、`predefined-with-child`、`predefined-opaque`、`getattr-no-child` | 均 2 | `E_ARCH_LAYER_IMPORT` / `arch_schema → pkg` |
| `compile-error` | 2 | `E_ARCH_LAYER_IMPORT_INPUT` / `pkg.store`（初始化器不可编译） |
| `self-binding-mixed`、`self-binding-mixed-aliases` | 均 2 | `E_ARCH_LAYER_IMPORT_INPUT` / `pkg.store`（同名歧义） |
| `self-binding`、`self-binding-qualified`、`all-only`、`annotation-only-clean`、`real-initializer-shape` | 均 0 | 无诊断；扫描边为 `arch_schema → pkg.store` |

## 真仓与回归

- `src/codist/arch_layers.py`：399 行，上限 400，无需棘轮审批。
- 49 条越层边与允许清单的 `from/to` 按序逐条相等，全部为 `supervisor/M3`；含源码位置的盘点文件也逐字节不变。`arch/ARCH-0001.md` 与 `arch/ARCH-0001.rev20.md` 逐字节相同，允许清单与棘轮文件未改。
- 真仓 `arch check` 退出 0，阻塞 0，`W_ARCH_LAYER_IMPORT_STALE` 0，其余原有告警 6 条。
- 指定 7 个测试模块加 `tests.test_drawing_codes_have_fix`，共 71 项通过，退出 0。通过 Python 3.12.9 运行 `dispatch/C6/verify-r2.py` 生成四份证据（仓库根运行，`PYTHONPATH` 含 `.` 和 `src`）。
- 未注册、签字、重建、运行全量套件或发起 Codex 复审。
