# T03 只读评审任务（r12）

你是本仓的独立评审者。**只读**：不修改任何文件、不写账本、不跑测试套件。
可以读文件、跑检索命令，也可以用内存探针对照真实 argparse 与 `check_skills()`。

这是**第十二轮**。r11（`codex-r11.md`）接受了“plain 单行命令 + fail-closed”契约，
指出 3 条 P1 + 1 条 P2 都是**实现没跟上契约**，已逐条修。

## r11 → 本轮修复对照

| r11 条目 | 修复 | 位置 | 新测试 |
|---|---|---|---|
| P1-1 代码范围里 `#` 仍当注释 | 代码范围（围栏/行内 span）里的 `#` 是实参：只有散文行才把 token 开头的 `#` 当注释 | `src/codist/doctor.py:521`（`_split_command_tokens` 的 `flush`） | `SkillDrift.test_c43_hash_in_a_code_range_is_an_argument` |
| P1-2 行内 span 只认紧贴命令的反引号 | 先算整行的行内 span 范围（任意位置、允许内容两侧有空格），再看命令落在哪个 span；落在 span 里就按 span 截取并 literal | `src/codist/doctor.py:557`（`_code_spans`）、`:612`（`skill_commands`） | `SkillDrift.test_c44_inline_span_may_have_spaces_around_the_command` |
| P1-3 围栏状态不匹配类型和长度 | 记录开围栏的字符与长度；只有“同字符、长度不短于开头、行尾无内容”的行才关闭；围栏内的其他行仍抽取命令（literal） | `src/codist/doctor.py:598`（`_fence_marker`）、`:612` | `SkillDrift.test_c45_fence_type_and_length_are_tracked` |
| P2-1 单引号套用双引号转义 | 只有双引号里的反斜杠是转义；单引号里反斜杠是字面量 | `src/codist/doctor.py:535` | `SkillDrift.test_c46_single_quotes_keep_backslashes` |

`run/probe_surface.py` 已扩到 **66 条**（r1–r11 的每一条原始复现），0 条不符合预期；
真实清单 31 条命令仍全部通过（`doctor --skills` 退出 0）。

证据已按新代码全部重跑：`run/gates.log` 的 27 行都是本轮文件；历次日志留在
`run/gates.pre-r{1..12}-fix.log`（不改写、不删除）。
全量 `Ran 2739 tests / OK`，三组新测试 `Ran 101 tests / OK`（`run/01-tests.out`、`run/15-unittest-all.out`）。

## 请你做的判断

1. 复现 r11 的 4 条，确认已关。
2. 契约本身你已在上轮接受；本轮只需判“实现是否符合契约”。若还有可复现分歧，
   请给 `file:line` 与复现命令（Markdown 原文 + 期望判定）。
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
