<!-- preflight: task=M9-T06-RATCHETS drawing=- stage=build write=src/codist/supervisor.py,docs/capability-baseline.json,tests/test_code_capability_trace.py,tests/test_capability_claim_binding.py,tests/support.py -->

# T06 连带：把被打包成循环的 CLI 选项展开 + 能力基线登记（7 条）

## 事实（我实测的，不是猜）

T06 为了守 400 行，把 `supervisor.py` 的两组参数写成了循环：

- `src/codist/supervisor.py:71-73` 一带，`logs` 的 `--level/--since/--tail` 与 `intervene` 的六个开关都是
  `for flag in (...): parser.add_argument(flag)` 或并列 `;` 语句。

后果：`codist.checklist.enumerate_inventory`（AST 口径）**看不到循环里的开关**，实测：

```
len(inv)=472  len(base)=474
base-inv: ['cli:codist.supervisor#opt:--level', 'cli:codist.supervisor#opt:--since', 'cli:codist.supervisor#opt:--tail']
inv-base: ['cli:codist.supervisor#intervene']
```

也就是「删了三条既有能力 + 新增一条未认领能力」。这是**能力棘轮的假信号**，但修法不是改枚举器，而是把
参数声明写回显式形式（枚举器就是按这个口径冻结的）。

## 交付

### 1. `src/codist/supervisor.py`（≤400 行，当前 395）

- 把 `logs` 的 `--level` / `--since` / `--tail` 与 `intervene` 的
  `--action` / `--extra-seconds` / `--dispatch-id` / `--wake-id` / `--idempotency-key` / `--wait-timeout-s`
  全部改回**每条一个 `add_argument(...)` 语句**（不许 for 循环、不许把多个 `add_argument` 串在一行里，
  枚举器按语句看）。
- 行数不够就压注释/空行或把纯校验函数挪进 `supervisor_budget.py`（396 行，还有 4 行余量）；**不许超过 400**。

### 2. `docs/capability-baseline.json`

按既有多行缩进格式、严格字典序补 7 条，全部 `claimed_by: "REQ-176"`（`AC-202` 属于 REQ-176）：

```
cli:codist.supervisor#intervene
cli:codist.supervisor#opt:--action
cli:codist.supervisor#opt:--dispatch-id
cli:codist.supervisor#opt:--extra-seconds
cli:codist.supervisor#opt:--idempotency-key
cli:codist.supervisor#opt:--wait-timeout-s
cli:codist.supervisor#opt:--wake-id
```

`due: "2026-12-31"`、`kind: "cli"`、`owner: "supervisor"`（照邻居抄）。同时 `ratchet.total` 从 **474** 改成 **481**，
`frozen_at` 不动。

### 3. `tests/test_code_capability_trace.py`

`FROZEN_BASELINE_DIGEST` 换成新基线的新摘要（你自己算，别照抄任何文档），并补一行注释
`#: M9 T06：新增 intervene 子命令与 6 个开关（REQ-176），logs 的 3 个开关恢复显式声明（474 → 481）。`

### 4. `tests/test_capability_claim_binding.py`

`:61`、`:62` 两处 `474` 都改成 `481`，注释续写「M9 T06 再 +7（REQ-176）」。不许动断言语义。

### 5. `tests/support.py`

- `EXPECTED_DEBT_TOTAL: int = 39` → `40`；
- `EXPECTED_DEBT_OUTSTANDING` 末尾补 `("ARCH-0001", 40, "placeholder"),`；
- 上方注释里「26 条已清、13 条未清」→「27 条已清、14 条未清」，并补一句「末项来自 ARCH rev40（supervisor_budget 转正、arch.registered seq 443）」。

## 验收判据

1. `py -X utf8 -m unittest tests.test_code_capability_trace tests.test_capability_claim_binding tests.test_plan_segments tests.test_supervisor_budget tests.test_review_debt` 全绿。
2. 运行 `enumerate_inventory` 自检：`len(inv) == 481`，且 `base - inv == set()`、`inv - base == {'cli:codist.supervisor#intervene', 6 个 opt}` 中的 opt 全部已登记（即两边差集为空）。
3. `py -X utf8 -m codist.supervisor --help`、`py -X utf8 -m codist.supervisor logs --help`、`py -X utf8 -m codist.supervisor intervene --help` 三条都 exit 0，且 `intervene --help` 里能看到 6 个开关。
4. `py -X utf8 dispatch/M9/gates.py --milestone M8 --no-suite` 全 `exit=0`（13 条，含 `09-closure`）。
5. 改动仅这 5 个文件（`git status --porcelain` 自己核）；`src/codist/supervisor.py` 行数 `≤400`。

## 证据与自评审

```powershell
$env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
New-Item -ItemType Directory -Force -Path dispatch/M9/T06-RATCHETS/run | Out-Null
py -X utf8 -m unittest tests.test_code_capability_trace tests.test_capability_claim_binding tests.test_plan_segments tests.test_supervisor_budget tests.test_review_debt 2>&1 | Tee-Object -Append dispatch/M9/T06-RATCHETS/run/gates.log
py -X utf8 dispatch/M9/gates.py --milestone M8 --no-suite 2>&1 | Tee-Object -Append dispatch/M9/T06-RATCHETS/run/gates.log
```

自评审：自己写 `dispatch/M9/T06-RATCHETS/review-task.md`，跑
`py -X utf8 scripts/review.py --prompt-file dispatch/M9/T06-RATCHETS/review-task.md --out dispatch/M9/T06-RATCHETS/review-r1.md --model gpt-6.2-astra --timeout 1200`
（不写裸 `codex`；评审者只读、不跑套件；≤2 轮）。

## 交付

`dispatch/M9/T06-RATCHETS/report.md`：五处改动、新摘要、差集自检输出、三条 `--help` 的退出码、门禁结果、自评审结论。
**报告只能在评审落盘后写。**
