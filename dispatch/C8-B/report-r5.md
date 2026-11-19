STATUS: done

# C8-B r5 验收报告

ARCH rev21 复评的 P1-1、P2-3 均已修复。指定套件 314 项通过，架构检查退出 0。

| 复评项 | 修复与判据 |
|---|---|
| P1-1 | 注册和体检复用 `drawing_audit.load_checker`。该服务已拥有 `CheckModule` 与体检检查器清单，适合集中管理两条入口的绑定。六个内置检查器均由 `match` 分支中的显式 `import` 按需加载，静态门禁可见全部依赖。按需加载保留单项缺席诊断，模块内部的导入故障继续向上抛出。`drawing_inputs` 只装载证据。 |
| P2-3 | `drawing_inputs.load_milestone_after` 返回直接 `after` 边。`plan_model.milestone_ancestors` 纯函数先排除未知前置和环，再计算传递闭包。`drawing_selfproof` 逐对检查直接目标和最终入口，允许同里程碑或已知前置。目标与本图并行、划分不可读和前置关系无效分别有对应文案，仍使用 `E_ENTRY_REF_NO_DEPENDENCY`。 |

`tests/test_entry_relabel.py` 用真实的临时划分表验证并行计划中的传递前置可通过，且实际并行、缺失文件、坏 JSON、未知前置与环各按预期拒绝。`docs/DRAWING-CODES.md` 记录了当前判据。

## 验证收据

- 指定的 12 个 `unittest` 模块共 314 项通过。补跑 `tests.test_entry_relabel`、`tests.test_entrypoint_reference`、`tests.test_check_registry`、`tests.test_milestone_frozen`、`tests.test_drawing_codes_have_fix`，共 144 项通过。
- `& $py -B -m codist.arch check arch/ARCH-0001.md` 退出 `0`，0 error。6 条 warning 与修复前一致，其中 5 条为棘轮增长审批，1 条为预算未校准。
- `git grep -n 'import_module\|__import__' src/codist/drawing_inputs.py` 无输出，退出 `1`。该文件的本地依赖为 `canonical`、`drawing_parse`、`drawing_registry`、`drawing_schema`，service 依赖为 0。
- 行数按架构检查口径统计。`drawing_inputs` 334 行，`drawing_audit` 280 行，均小于 400。`drawing.py` 1473 行，低于 2059 行基线。`drawing_selfproof` 2004／2005 行，`drawing_checks` 2362／2362 行，`plan_model` 547／581 行。
- `git diff --check` 退出 `0`。
