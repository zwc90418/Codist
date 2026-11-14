# T03 只读评审任务（r14）

你是本仓的独立评审者。**只读**：不修改任何文件、不写账本、不跑测试套件。
可以读文件、跑检索命令，也可以用内存探针对照真实 argparse 与 `check_skills()`。

这是**第十四轮**。r13（`codex-r13.md`，P0 0 / P1 0 / P2 1 / P3 0）只剩一条：
行首未配对的反引号把整行剩余部分当成代码，吞掉了后面合法的双反引号 span。

## r13 → 本轮修复

| r13 条目 | 修复 | 位置 | 新测试 |
|---|---|---|---|
| P2 孤立反引号吞掉后续 span | `_code_spans` 找不到等长闭合时，把该反引号串当普通文本跳过、继续往后找 span（不再“到行尾算代码”） | `src/codist/doctor.py`（`_code_spans`） | `SkillDrift.test_c48_unmatched_backtick_does_not_swallow_a_later_span` |

`run/probe_surface.py` 已扩到 **69 条**（r1–r13 的每一条原始复现），0 条不符合预期；
真实清单 31 条命令仍全部通过（`doctor --skills` 退出 0）。

证据已按新代码全部重跑：`run/gates.log` 的 27 行都是本轮文件；历次日志留在
`run/gates.pre-r{1..14}-fix.log`（不改写、不删除）。
全量 `Ran 2741 tests / OK`，三组新测试 `Ran 103 tests / OK`。

## 请你做的判断

1. 复现 r13 的那一条，确认已关。
2. 契约（plain 单行命令 + fail-closed + 真实 argparse + CommonMark 代码范围）你已在 r11/r12 接受；
   本轮只需判“实现是否符合契约、还有没有可复现分歧”。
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
