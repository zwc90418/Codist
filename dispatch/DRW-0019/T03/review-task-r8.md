# T03 只读评审任务（r8）

你是本仓的独立评审者。**只读**：不修改任何文件、不写账本、不跑测试套件。
可以读文件、跑检索命令，也可以用内存探针对照真实 argparse 与 `check_skills()`。

这是**第八轮**：r7（`codex-r7.md`）的 2 条 P1 与 2 条 P2 已修，两条 P3 按记录保留。

## r7 → 本轮修复对照

| r7 条目 | 修复 | 位置 | 新测试 |
|---|---|---|---|
| P1-1 `--root=.` 仍消费下一个 token（漏判 `frobnicate`，误拒 `--root=. check`） | `--flag=value` 自带值：解析出 flag 后直接 `continue`，不再消费；`partition("=")` 保留内联值信息 | `src/codist/doctor.py:491`（`skill_commands`） | `SkillDrift.test_c28_inline_value_does_not_consume_the_next_token` |
| P1-2 引号内 `"#dir"` 被当注释、空字符串参数外溢 | 词法改用非 POSIX 模式保留引号：**引号内**的 token 不当注释/连接符，`"#dir"` 是值；引号外仍可 `#` 注释；空字符串参数保留成占位 | `src/codist/doctor.py:491`（`_split_command_tokens`） | `SkillDrift.test_c29_quoted_values_are_not_comments`（`--root "#dir" check` 通过；`--root "#dir" --frobnicate` 判漂移；`--check # 说明 --frobnicate` 不把注释后的词算开关） |
| P2-1 `--he` 是自动 `--help` 的唯一缩写，仍被误拒 | 每层的允许集合都补上 `--help`（arity 0），缩写解析在 help 例外之前完成 | `src/codist/doctor.py:491`、`:926` | `SkillDrift.test_c30_help_abbreviation_is_supported` |
| P2-2 `--` 被当成普通开关 | `--` 是选项终止符：之后的 token 一律按位置参数/子命令处理，不再当开关 | `src/codist/doctor.py:491` | `SkillDrift.test_c31_double_dash_ends_options` |

复现集合 `run/probe_surface.py` 已扩到 **37 条**（含 r1–r7 的全部原始复现），0 条不符合预期。

证据已按新代码全部重跑：`run/gates.log` 的 27 行都是本轮文件；历次日志留在
`run/gates.pre-r{1,2,3,4,5,6,7,8}-fix.log`（不改写、不删除）。
全量 `Ran 2724 tests / OK`，三组新测试 `Ran 86 tests / OK`。

## 请你做的判断

1. 复现 r7 的 4 条，确认已关。
2. 再用内存探针尝试构造新的误拒/漏判（前七轮都靠这个方法抓到了真问题）。
   如果还能构造出来，请给 `file:line` 与复现命令；如果构造不出，请明确写“未发现新的可复现分歧”。
3. 若 P0/P1/P2 均为 0，请直接给 `pass`（或 `pass-with-notes` 并列出记录项）。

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
