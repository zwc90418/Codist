# M7B 收口后评审 — 第 2 轮（裁决复核 + FIX1 验收）

你是**只读**评审者，仓库 `F:\codist`。第 1 轮你（同族评审者）给出 `P0=0 / P1=2 / P2=1`（`dispatch/M7B/T6C-REVIEW/astra-r1.md`）。督导对两条 P1 出了裁决（同目录 `adjudication.md`），并按 P2 派工修了注释（提交 **`4b61c13`**）。

本轮**只做两件事**，不要重新深审 `a8957ae`（第 1 轮已覆盖）：

## 任务 A：裁决验收（两条 P1）

逐条读 `adjudication.md`，然后判定 **接受** 或 **反驳**：

1. **P1-1（X-06）** 督导理由：X-06 带 `kind:"machine"` + `run:"C-19"`（`drawings/DRW-0022.md:3726`–`3729`），是绑定到 C-19 的机器验收项；C-19 换命令后 assert 不改会造成「验收项声明」与「实际调用命令」不一致。真实 M7B 收口门是**外部终验第 9 道**（`docs/M7B-IMPACT-ALIGNMENT-DESIGN.md:258`，实测 `dispatch/M7B/T6C/gates/09-closure.json`），从不进图纸证据；`_is_self_closure_run`（`src/codist/closure.py:458`）正是让同根自指复跑无效的机制。
2. **P1-2（dispatch 归档路径）** 督导理由：`src/codist/portability.py:29` 的 `EXCLUDED_PREFIXES = ("dispatch/", "reqdiscuss/")` 使扫描集（`git ls-files` 减这两个前缀）**不含** `dispatch/**`；在本提交上 `python -m codist.portability check --all` 实测 exit 0（清理 0 / 冻结 74）。

**规则**：若你**反驳**，必须引用仓内规则原文并给 `file:line`，且说明采纳你的修法后**不会**产生什么新问题（例如 assert 与 run 不一致、证据文件与真实输出不符）。给不出引用与代价分析的，一律按**接受裁决**处理。不接受「仍然建议」这种折中表述。

## 任务 B：FIX1 验收（提交 `4b61c13`）

`git show 4b61c13` 只改了两处注释（`src/codist/closure.py:39`–`40`、`tests/test_closure_idempotent.py:154`–`160`，`+4 −3`）。判定：

1. 新注释的**每个数字**是否都为真且口径清楚：历史测量 3454 tests / 970–1132s、M7B 终验 3455 tests / 1202.5s、`1800s ≈ 1.50×`（`1800/1202.525 = 1.4969`，写「≈1.50×」是否可接受）。
2. 是否**没有**夹带语义改动：常量仍是 `EVIDENCE_TIMEOUT=120` / `SUITE_TIMEOUT=1800`，断言表达式未变，`closure.py` 仍为 1438 行（上限 1440）。
3. 新注释或新测试注释里有没有**新的**不成立断言。

## 硬规矩

- 只读；不要改文件、不要 Git 写操作。
- **不要跑全量套件**（`unittest discover`，20 分钟）。允许：`python -m unittest tests.test_closure_idempotent`、`python -m codist.arch check arch/ARCH-0001.md`、`python -m codist.impact_cone check`、`python -m codist.portability check --all`。
- 环境：`$env:PYTHONPATH='src'`，解释器 `C:\Users\cui\AppData\Local\Programs\Python\Python312\python.exe`（或 `py`）。
- **反过度工程**：不要提「更健壮的抽象」「加配置/开关」「补更多防御测试」这类建议，除非给出**本仓内的反例**。
- 严重度：P0=会导致错误收口或账本失真；P1=违反已定契约/规则且必须本轮修；P2=证据失真应修可排；P3=观感。

## 输出格式

```
VERDICT: PASS | CHANGES-REQUESTED
P0: <n>  P1: <n>  P2: <n>  P3: <n>

## 裁决验收
- P1-1: 接受 | 反驳（+ 引用 file:line 与代价分析）
- P1-2: 接受 | 反驳（+ 引用 file:line 与代价分析）

## FIX1 验收
- 数字口径：通过 | 不通过（指出哪个数字失真）
- 语义夹带：无 | 有（指出行号）

## 新 finding（若有）
- [P?] file:line — 问题 — 违反哪条规则 — 最小修法
```
