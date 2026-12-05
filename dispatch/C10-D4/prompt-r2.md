# C10-D4 r2：把 closure.py 压回棘轮基线（≤1208 行）

## 0. 背景（先读再改）

你上一轮的改动方向是对的，但全量套件在
`tests.test_m5_gates.GatesTest.test_arch_check` 失败：

```
E_ARCH_RATCHET_GROWTH /ratchet/src/codist/closure.py:
  src/codist/closure.py 从 1208 增到 1222，无足额增长审批
```

`arch/ratchet.json` 里 `src/codist/closure.py` 的基线行数是 **1208**。**不许改基线、不许加
approval、不许动 `arch/` 下任何文件**。把 `src/codist/closure.py` 压回 **≤1208 行**
（用 `len(text.splitlines())` 计数），同时保持语义不变。

## 1. 精确改法（按此执行，不要自行加回文档行）

当前文件 1222 行，多了 14 行。删/改下面这些：

1. 删掉 `_verdict_day` 整个函数（当前约 L1002–L1010）及紧随的一个空行（L1011）。
   不要保留任何包装函数。
2. `check`：
   - 删掉新增的 docstring 行 `"""检查收口条件。..."""`（当前 L1013）；
   - 把 `today = _verdict_day(now)` 改成 `today = arch_impact.verdict_day(now, None)`（仍在
     `_review_debt_gate` 之前，保持“先校验时钟、后判门”的现有测试语义）。
3. `confirm`：
   - 删掉新增的空行与 docstring 行（当前 L1108–L1109 的 `now` 说明）；
   - 把 `today = _verdict_day(now)` 改成 `today = arch_impact.verdict_day(now, None)`。
4. 把 `--now` 的 help 改回原单行：
   `help="判定时钟（带时区 ISO-8601），缺省取系统时钟，日期口径为本地日历日",`
   （不要加“无时区直接拒绝”的第二行；原 help 已写“带时区”。）
5. import 保持 `from datetime import date`（`datetime` 已不需要；不要重新引入）。
6. **`tests/test_closure_clock.py` 不改**：它断言的 `ValueError` 与消息里的“时区”在
   `arch_impact.verdict_day` 的报错里仍然成立。

目标：改完 `src/codist/closure.py` **恰好 1208 行**（或更少）；只允许这一个文件变化。

## 2. 验证（每条落 `dispatch/C10-D4/run/NN-*.out`）

1. `10-linecount.out`：
   `{python} -c "from pathlib import Path; print(len(Path('src/codist/closure.py').read_text(encoding='utf-8').splitlines()))"`
   → 必须 ≤ 1208。
2. `11-arch-check.out`：`{python} -m codist.arch check arch/ARCH-0001.md`
   → 退出 0；不得出现 `E_ARCH_RATCHET_GROWTH`（5 条 `W_ARCH_RATCHET_APPROVED` + 1 条
   `W_ARCH_BUDGET_UNCALIBRATED` 是既有噪声）。
3. `12-m5-gates.out`：`{python} -m unittest tests.test_m5_gates -v` → OK。
4. `13-closure-tests.out`：
   `{python} -m unittest tests.test_closure_clock tests.test_closure_idempotent tests.test_closure_isolation tests.test_milestone_close -v`
   → OK（66 项左右）。
5. `14-cli-naive.out`：
   `{python} -m codist.closure check --milestone M7 --now "2026-11-18T20:00:00"` → 退 3。
6. `15-diff.out`：`git status --short`（应只有 `M src/codist/closure.py`）与 `git diff --stat`。

## 3. 交付

- 更新 `dispatch/C10-D4/report.md`：加一节“r2：压回棘轮基线”，写清 1208 → 1208（或更少）、
  `arch check` 0、`test_m5_gates` 通过、闭包测试通过；末尾 `STATUS: done`（评审由督导外层发）。
- 自评审仍会因执行策略/沙箱失败：写 `blocked.md` 或在 report 里注明，不要重试超过 2 次。
- 不写 Git；不跑整仓 `discover`；不嵌套 `codex exec`；不碰 `arch/ratchet.json` 与其它文件。
