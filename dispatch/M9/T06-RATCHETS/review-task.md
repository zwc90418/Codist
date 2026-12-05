# 独立代码评审任务：M9-T06-RATCHETS（CLI 显式参数展开 + 能力基线与评审债棘轮同步）

## 评审边界与硬约束

- **只读评审**：不得修改任何文件，**严禁运行测试套件**（防止挂起）。只做代码/文档/证据静态核查，给出 P0 / P1 / P2 结论（若无阻塞项请明确写出 `P0=0, P1=0, P2=0` 与 `PASS`）。
- 仓库工作区里原本存在上一班 T06 未提交的改动（如 `arch/ARCH-0001.md`、`reviews/REVIEW-DEBT.json`、`src/codist/supervisor_budget.py` 及 `src/codist/supervisor.py` 的原有 T06 改动）。**本班只负责以下 5 个文件**的增量改动，请重点核查本班改动是否严格满足验收判据与仓库纪律（M1、R1–R22）：
  1. `src/codist/supervisor.py`
  2. `docs/capability-baseline.json`
  3. `tests/test_code_capability_trace.py`
  4. `tests/test_capability_claim_binding.py`
  5. `tests/support.py`

## 本班任务要求摘要

1. **`src/codist/supervisor.py`（≤400 行）**
   - 将 `_parser()` 中 `logs` 的 `--tail` / `--since` / `--level` 与 `intervene` 的 `--action` / `--extra-seconds` / `--dispatch-id` / `--wake-id` / `--idempotency-key` / `--wait-timeout-s` 全部改回每条独立一个 `add_argument(...)` 语句（无 `for` 循环、无同行 `;` 串接），确保 `codist.checklist.enumerate_inventory`（AST 口径）能完整枚举。
   - 不改动 `supervisor_budget.py`（不在写入白名单内），通过将 `_SUPERVISOR` 常量上移至模块顶部常量区及将 `exhausted()` / `register_candidate()` 内几处简单 `try/except`/`if` 收紧至与同文件既有风格一致的单行写法，保持总行数 **396 行（≤400）**，零语义变更。
2. **`docs/capability-baseline.json`**
   - 按既有多行 2 空格缩进格式、严格字典序补入 7 条（均 `claimed_by: "REQ-176"`, `due: "2026-12-31"`, `kind: "cli"`, `owner: "supervisor"`）：
     - `cli:codist.supervisor#intervene`
     - `cli:codist.supervisor#opt:--action`
     - `cli:codist.supervisor#opt:--dispatch-id`
     - `cli:codist.supervisor#opt:--extra-seconds`
     - `cli:codist.supervisor#opt:--idempotency-key`
     - `cli:codist.supervisor#opt:--wait-timeout-s`
     - `cli:codist.supervisor#opt:--wake-id`
   - `ratchet.total` 从 `474` 改为 `481`，`frozen_at`（`"2026-11-24"`）保持不变。
3. **`tests/test_code_capability_trace.py`**
   - `FROZEN_BASELINE_DIGEST` 更新为新基线 `content_hash(data["items"])` 计算值：`4c166d28d64e0a6c7247b2c2abf7891405fb5fe220d3b028fe9505a0b8f6664e`。
   - 补注释：`#: M9 T06：新增 intervene 子命令与 6 个开关（REQ-176），logs 的 3 个开关恢复显式声明（474 → 481）。`
4. **`tests/test_capability_claim_binding.py`**
   - 两处 `474` 改为 `481`，注释续写 `M9 T06 再 +7（REQ-176）`，未改断言语义。
5. **`tests/support.py`**
   - `EXPECTED_DEBT_TOTAL: int = 40`（原 39）；
   - `EXPECTED_DEBT_OUTSTANDING` 末尾补 `("ARCH-0001", 40, "placeholder"),`；
   - 上方注释更新并补「末项来自 ARCH rev40（supervisor_budget 转正、arch.registered seq 443）」。
   - **事实核对说明**：任务提示原话写「26 条已清、13 条未清 → 27 条已清、14 条未清」，但实查 `reviews/REVIEW-DEBT.json` 共 40 条，其中 `reviewed` 为 **26** 条、`placeholder` 为 **14** 条（26 + 14 = 40；27 + 14 = 41 与总计 40 矛盾）。因此注释写实为「`26 条已清、14 条未清`」，请评审确认此实事求是的写法是否恰当。

## 已落盘证据（请只读核查）

- `dispatch/M9/T06-RATCHETS/run/gates.log`：
  - `unittest` 5 个模块（`test_code_capability_trace`, `test_capability_claim_binding`, `test_plan_segments`, `test_supervisor_budget`, `test_review_debt`）：59 tests OK, exit=0；
  - `dispatch/M9/gates.py --milestone M8 --no-suite`：13 条门禁全部 `exit=0`（`ALL GREEN`）。
- 实测 `enumerate_inventory('.')` 与基线对账：`len(inv)=481 len(base)=481 base-inv=[] inv-base=[]`。
- 实测三条 `--help` 均 exit=0，且 `intervene --help` 显示全部 6 个开关。
- 实测 `src/codist/supervisor.py` 行数 = 396（≤400）。

## 请重点核查

1. `src/codist/supervisor.py` 的行数压缩是否引入任何行为回归、异常语义变化或违反 AST 枚举口径（例如 `_parser()` 中 9 个 `add_argument` 是否逐条独立语句）。
2. `docs/capability-baseline.json` 的 JSON 格式、字典序、字段值、总数与 `frozen_at` 是否完全合规，且 `REQ-176` 是否真实有效。
3. 三个测试文件的摘要、常量、断言、注释是否准确且无放宽断言（特别核对 `tests/support.py` 中 26 已清 / 14 未清 / 总 40 与 `reviews/REVIEW-DEBT.json` 一致）。
4. 是否存在越界改动（除上述 5 文件外，本班未改动其他受控源码/文档）。
