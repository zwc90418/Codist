# T03 只读评审任务（r10）

你是本仓的独立评审者。**只读**：不修改任何文件、不写账本、不跑测试套件。
可以读文件、跑检索命令，也可以用内存探针对照真实 argparse 与 `check_skills()`。

这是**第十轮**：r9（`codex-r9.md`，P0 0 / P1 3 / P2 2）的五条**都出在词法**，已逐条修。

## r9 → 本轮修复对照

| r9 条目 | 修复 | 位置 | 新测试 |
|---|---|---|---|
| P1-1 转义引号被当闭引号（`--root "a\" # b"`） | 词法加反斜杠转义：双引号里 `\"` 是字面引号，引号外的 `\x` 也是字面 x | `src/codist/doctor.py:491`（`_split_command_tokens`） | `SkillDrift.test_c37_escaped_quote_inside_double_quotes` |
| P1-2 无条件按反引号截断 | 只在**非围栏**的行内代码里按反引号截断；围栏里的反引号是实参 | `src/codist/doctor.py:540`（`skill_commands`） | `SkillDrift.test_c38_backtick_inside_quotes_is_literal` |
| P1-3 围栏里的参数被裁掉尾部标点（`check]` → `check`） | 围栏内 `literal=True`：token 原样保留；只有行内代码才裁正文标点 | `src/codist/doctor.py:491`、`:540` | `SkillDrift.test_c39_fenced_tokens_keep_their_punctuation` |
| P2-1 `-m codist --help` 在 `parse_args` 前就返回 | 统一入口的 `-h/--help` 按合法 help 接受 | `src/codist/doctor.py:618`（`_command_problem`） | `SkillDrift.test_c40_unified_entry_help_is_supported` |
| P2-2 连接符/重定向只有独立 token 才生效（`--check; echo done`） | 引号外 `;` `&` `|` `<` `>` 一律是命令边界（按字符判，不靠空格分词） | `src/codist/doctor.py:491` | `SkillDrift.test_c41_control_characters_end_the_command` |

`run/probe_surface.py` 已扩到 **52 条**（r1–r9 的每一条原始复现），0 条不符合预期。

证据已按新代码全部重跑：`run/gates.log` 的 27 行都是本轮文件；历次日志留在
`run/gates.pre-r{1,2,3,4,5,6,7,8,9,10}-fix.log`（不改写、不删除）。
全量 `Ran 2734 tests / OK`，三组新测试 `Ran 96 tests / OK`（`run/01-tests.out`、`run/15-unittest-all.out`）。

## 请你做的判断

1. 复现 r9 的 5 条，确认已关。
2. 判据现在就是 argparse 本身，词法只剩“围栏/引号/转义/控制符”四件事；请专门打这四类，
   以及“截获不到 parser”的那一类（某 CLI 在 `parse_args` 之前退出/抛异常）。
3. 若 P0/P1/P2 均为 0，请直接给 `pass`；若仍有可复现分歧，按下面格式给 `file:line` 与复现命令。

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
