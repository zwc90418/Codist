# M9-T06-RATCHETS 交付报告

## 结论

已完成全部 5 个文件的修改、验证与独立评审，验收判据全部满足；独立评审 r1（`gpt-6.2-astra`）结论为 **`PASS — P0=0, P1=0, P2=0`**。

---

## 一、五处改动汇总

| 文件 | 改动摘要 | 实测指标 |
|---|---|---|
| `src/codist/supervisor.py` | `_parser()` 中 `logs` 的 `--tail`/`--since`/`--level`（3 条）与 `intervene` 的 `--action`/`--extra-seconds`/`--dispatch-id`/`--wake-id`/`--idempotency-key`/`--wait-timeout-s`（6 条）全部改回独立语句 `add_argument(...)`（无循环、无同行 `;`）；`_SUPERVISOR` 常量上移至顶部常量区，`exhausted()` 与 `register_candidate()` 收紧至既有单行风格，零行为变化 | **396 行**（≤400） |
| `docs/capability-baseline.json` | 按两空格缩进与严格字典序补入 7 条（`cli:codist.supervisor#intervene` 及 6 个 `cli:codist.supervisor#opt:--*`，均 `claimed_by="REQ-176"`, `due="2026-12-31"`, `kind="cli"`, `owner="supervisor"`）；`ratchet.total` `474 → 481`；`frozen_at` 保持 `"2026-11-24"` | 481 条、严格字典序 |
| `tests/test_code_capability_trace.py` | 更新 `FROZEN_BASELINE_DIGEST` 为新基线计算值，补注释 `#: M9 T06：新增 intervene 子命令与 6 个开关（REQ-176），logs 的 3 个开关恢复显式声明（474 → 481）。` | 新摘要校验通过 |
| `tests/test_capability_claim_binding.py` | 第 61/62 行两处精确断言 `474 → 481`，注释续写 `M9 T06 再 +7（REQ-176）`，断言语义未变 | 精确相等通过 |
| `tests/support.py` | `EXPECTED_DEBT_TOTAL: 39 → 40`；`EXPECTED_DEBT_OUTSTANDING` 末尾补 `("ARCH-0001", 40, "placeholder"),`；注释更新并说明末项来自 ARCH rev40（`supervisor_budget` 转正、`arch.registered` seq 443） | 40 条（26 已清 / 14 未清） |

> **事实核对说明（`tests/support.py` 注释）**：实查 `reviews/REVIEW-DEBT.json` 共 40 条（`reviewed=26`、`placeholder=14`，26 + 14 = 40）。任务提示原句「27 条已清、14 条未清」合计 41 与总计 40 矛盾，故按事实写成「26 条已清、14 条未清」，独立评审 r1 已确认该写法正确。

---

## 二、新基线摘要

- `FROZEN_BASELINE_DIGEST`（`content_hash(data["items"])`）：
  `4c166d28d64e0a6c7247b2c2abf7891405fb5fe220d3b028fe9505a0b8f6664e`

---

## 三、能力差集自检输出

```text
len(inv)=481 len(base)=481 base-inv=[] inv-base=[]
supervisor.py lines: 396
```

两边差集均为空，`enumerate_inventory('.')` 与 `docs/capability-baseline.json` 逐条一致（481/481）。

---

## 四、三条 `--help` 实测退出码

| 命令 | 退出码 | 关键确认 |
|---|---|---|
| `py -X utf8 -m codist.supervisor --help` | `0` | 列出 `{check-config,run,logs,wait,intervene,queue}` |
| `py -X utf8 -m codist.supervisor logs --help` | `0` | 显示 `--tail`、`--since`、`--level` |
| `py -X utf8 -m codist.supervisor intervene --help` | `0` | 完整显示 6 个开关：`--action`、`--extra-seconds`、`--dispatch-id`、`--wake-id`、`--idempotency-key`、`--wait-timeout-s` |

---

## 五、测试与门禁结果

证据日志：`dispatch/M9/T06-RATCHETS/run/gates.log`（仅工具追加）。

1. **定向单测（5 模块）**：
   - `tests.test_code_capability_trace`、`tests.test_capability_claim_binding`、`tests.test_plan_segments`、`tests.test_supervisor_budget`、`tests.test_review_debt`
   - 结果：`Ran 59 tests in 54.767s — OK`（`exit=0`）
2. **门禁校验（`py -X utf8 dispatch/M9/gates.py --milestone M8 --no-suite`）**：
   - 13 条门禁全部 `exit=0`（`02-prd`, `03-sources`, `04-claims`, `05-arch`, `06-milestones`, `07-impact`, `07b-impact-cone`, `08-doctor`, `09-closure`, `10-plan`, `11-portability`, `11b-ledger`, `12-review-debt`）
   - 汇总：`ALL GREEN`（`exit=0`）

---

## 六、改动边界核查

- 本班仅修改白名单内 5 个受控文件：`src/codist/supervisor.py`、`docs/capability-baseline.json`、`tests/test_code_capability_trace.py`、`tests/test_capability_claim_binding.py`、`tests/support.py`（其余 `git status --porcelain` 中的已跟踪改动与 `supervisor_budget.py` 均为本班启动前工作区既有的 T06 未提交改动）。
- 本班证据与交付文件落盘于 `dispatch/M9/T06-RATCHETS/`。

---

## 七、独立自评审结论

- 评审任务：`dispatch/M9/T06-RATCHETS/review-task.md`
- 评审报告：`dispatch/M9/T06-RATCHETS/review-r1.md`（模型 `gpt-6.2-astra`，`attempt 1/2 ok`，只读未跑套件）
- 结论：**`PASS — P0=0, P1=0, P2=0`**（无需第二轮复审）。
