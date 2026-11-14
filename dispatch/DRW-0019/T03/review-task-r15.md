# T03 只读评审任务（r15）

你是本仓的独立评审者。**只读**：不修改任何文件、不写账本、不跑测试套件。
可以读文件、跑检索命令，也可以用内存探针对照真实 argparse 与 `check_skills()`。

这是**第十五轮**。r14（`codex-r14.md`，P0 0 / P1 1 / P2 0 / P3 0）只剩一条：
被反斜杠转义的反引号被当成行内代码分隔符。

## r14 → 本轮修复

| r14 条目 | 修复 | 位置 | 新测试 |
|---|---|---|---|
| P1 转义反引号被当代码起点 | `_code_spans` 加 CommonMark 转义规则：前面有**奇数个**反斜杠的反引号不是分隔符（开、闭两侧都判）；偶数个仍按字面反斜杠 + 分隔符 | `src/codist/doctor.py`（`_escaped` / `_code_spans`） | `SkillDrift.test_c49_escaped_backtick_is_not_a_code_delimiter`（含奇偶性回归） |

`run/probe_surface.py` 已扩到 **71 条**（r1–r14 的每一条原始复现），0 条不符合预期；
真实清单 31 条命令仍全部通过（`doctor --skills` 退出 0）。

证据已按新代码全部重跑：`run/gates.log` 的 27 行都是本轮文件；历次日志留在
`run/gates.pre-r{1..15}-fix.log`（不改写、不删除）。
全量 `Ran 2742 tests / OK`，三组新测试 `Ran 104 tests / OK`。

## 请你做的判断

1. 复现 r14 的那一条，确认已关。
2. 契约（plain 单行命令 + fail-closed + 真实 argparse + CommonMark 代码范围）你已在
   r11/r12 接受；本轮只需判“实现是否符合契约、还有没有可复现分歧”。
3. 若 P0/P1/P2 均为 0，请直接给 `pass`。若仍有分歧，请按格式给 `file:line` 与复现原文。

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
