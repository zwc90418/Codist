# T03 只读评审任务（r13）

你是本仓的独立评审者。**只读**：不修改任何文件、不写账本、不跑测试套件。
可以读文件、跑检索命令，也可以用内存探针对照真实 argparse 与 `check_skills()`。

这是**第十三轮**。r12（`codex-r12.md`，P0 0 / P1 1 / P2 0 / P3 0）只剩一条：
反引号围栏的 info string 含反引号时不是开围栏（CommonMark），上一版把
`` ```{python} … ``` `` 当成围栏头跳过，整条命令漏检。

## r12 → 本轮修复

| r12 条目 | 修复 | 位置 | 新测试 |
|---|---|---|---|
| P1 `` ```{python} -m codist.sources check]``` `` 被当成开围栏 | `_fence_marker` 对反引号围栏加 CommonMark 约束：info string 含反引号就不是围栏（这类行交给行内 span 解析）；`~~~` 围栏不受此限 | `src/codist/doctor.py`（`_fence_marker`） | `SkillDrift.test_c47_backtick_fence_info_cannot_contain_backticks` |

`run/probe_surface.py` 已扩到 **68 条**（r1–r12 的每一条原始复现），0 条不符合预期；
真实清单 31 条命令仍全部通过（`doctor --skills` 退出 0）。

证据已按新代码全部重跑：`run/gates.log` 的 27 行都是本轮文件；历次日志留在
`run/gates.pre-r{1..13}-fix.log`（不改写、不删除）。
全量 `Ran 2740 tests / OK`，三组新测试 `Ran 102 tests / OK`。

## 请你做的判断

1. 复现 r12 的那一条，确认已关。
2. 契约（plain 单行命令 + fail-closed + 真实 argparse）你已在 r11 接受；本轮只需判
   “实现是否符合契约、还有没有可复现分歧”。
3. 若 P0/P1/P2 均为 0，请直接给 `pass`。

## 输出格式

```
结论：pass | pass-with-notes | fail
P0: <n> / P1: <n> / P2: <n> / P3: <n>

## P0（阻断，必须修）
- <file:line> <问题> <为什么是 P0> <怎么改>

## P1
## P2
## P3（记录，不阻断）
```

没有问题的档写“无”。
