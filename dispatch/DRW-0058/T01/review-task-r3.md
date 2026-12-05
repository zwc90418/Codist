# 只读独立复审任务（R3）：DRW-0058 / T01「门禁一致性 A1+A2：受理钉 basis + 收口两栏」

你是只读复审者（`gpt-6.2-astra`，read-only）。**严禁修改任何文件、严禁运行测试套件（会挂死）**；请逐条复核 R2 报告（`dispatch/DRW-0058/T01/astra-r2.md`）列出的全部 1 条 P1 + 4 条 P2 是否已彻底闭环，并确认无新引入缺陷。

## 评审范围（仅审查本任务写集 7 个文件）

请忽略并行任务的工作树改动：

1. `src/codist/closure_policy.py`（实测 396 行，≤400）
2. `src/codist/ledger_shapes.py`（实测 605 行，≤605，+0）
3. `src/codist/ledger_core.py`（实测 1106 行，≤1106，+4）
4. `src/codist/submit.py`（实测 719 行，≤720 / ≤726，+7）
5. `src/codist/closure_model.py`（实测 918 行，≤933 / ≤936，-12）
6. `src/codist/closure.py`（实测 1507 行，≤1513，+7）
7. `tests/test_m10_gate_consistency.py`（C-01 / C-02 离线测试）

## R2 发现逐条修复清单（请逐条核验源码与测试）

1. **R2 P1（`closure_policy.py`：激活版缺验证事件时默认 `accept_code` 必须 fail-closed）**：
   - 新增 `_has_drawing_lifecycle(events, drawing_id)` 区分「从未在账本登记/激活过该图纸（仅老夹具无图事件）」与「账本已有该图纸的 `drawing.validated` / `drawing.activated` 生命周期但当前激活版缺验证事件」。
   - 当 `validated is None` 且 `_has_drawing_lifecycle` 为真时，即便默认调用未传 `basis`/`policy_id`/`red_refs`，`resolve_acceptance_basis` 仍报 `E_LEDGER_SCHEMA`；测试覆盖 rev1 已验证、rev2 激活未验证时默认 `accept_code(root, reviewed)` 与显式钉基两种调用均被拒。
2. **R2 P2-1（`closure_policy.py`：消除 `if "basis" in submission` 提前返回，彻底拒绝矛盾组合输入）**：
   - `resolve_acceptance_basis` 不再提前返回：依次校验顶层 `policy_id`（必须 `CURRENT_POLICY_ID`）、顶层 `red_refs`（必须匹配已验证任务红探针）、以及显式 `basis`（必须与权威 `expected` 一致）。测试覆盖合法 `basis` 与 `policy_id="legacy@1"` 或 `red_refs=["C-99"]` 同传均报 `E_LEDGER_SCHEMA`。
3. **R2 P2-2（`closure_policy.py`：消除小写类名启发式与 `--help` 误判）**：
   - `_unittest_parse` 非 discover 分支改为严格白名单 `_UNITTEST_NOARG`，拒绝 `--help`/`-h`/`-k` 及一切未登记开关。
   - `_discover_covers_target` 删除首字母大写猜类名逻辑，改为 `1 <= len(tail) <= 3 and fnmatch.fnmatchcase(f"{tail[0]}.py", opts["p"])`（在 Python unittest 目标 `<mod>[.<Class>[.<method>]]` 形状下 `tail[0]` 唯一确定为模块文件；深层嵌套在无盘 IO 时按 fail-closed 拒）。测试覆盖小写类名 `tests.test_alpha.case.test_bug` 配 `-p test_bug.py` 与 `unittest --help tests.test_alpha` 均保留缺口。
4. **R2 P2-3（`closure.py` + `closure_policy.py`：严格模式 `E_AC_UNREACHABLE` 同步纳入策略两栏）**：
   - `closure._collect_fixed` 把 `unreachable_gaps = closure_model.unreachable_ac_gaps(unreachable)` 同时纳入主 `l1_gaps` 与 `evaluate_two_columns(..., extra_l1_findings=unreachable_gaps)`；两栏 `findings`/`gaps`/`ok` 与主报告保持一致。测试新增严格模式 `strict=True` 不可达 AC 用例，断言主结果与两栏均含 `E_AC_UNREACHABLE` 且 `ok=False`。
5. **R2 P2-4（`ledger_core.py`：纯结构化错误码分类，零文案匹配，满足 R6）**：
   - 删除 `shape_problems[0].startswith("basis ")` 字符串判断，改为结构化复判：`event_type == "task.accepted" and isinstance(payload, dict) and "basis" in payload and type(payload["basis"]) is not dict and not ledger_shapes.partition_violations(event_type, {k: v for k, v in payload.items() if k != "basis"}, object_kind=object_kind, for_write=for_write)[0]`。

## 输出格式要求

请在答复开头给出清晰摘要块：
- `verdict: pass` 或 `verdict: fail`
- `counts: P0=<n>, P1=<n>, P2=<n>, P3=<n>`

请逐条确认 R2 全部 5 项的闭环状态，并报告是否仍有 P0/P1/P2/P3。
