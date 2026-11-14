# T03 只读评审任务（r7）

你是本仓的独立评审者。**只读**：不修改任何文件、不写账本、不跑测试套件。
可以读文件、跑检索命令，也可以用内存探针对照真实 argparse 与 `check_skills()`。

这是**第七轮**：r6（`codex-r6.md`）的 2 条 P1 与 2 条 P2 已修，两条 P3 按记录保留。

## r6 → 本轮修复对照

| r6 条目 | 修复 | 位置 | 新测试 |
|---|---|---|---|
| P1-1 短开关被丢弃（`plan -Z` 漏判、`prd -h` 误拒） | 短开关不再跳过：`-h` 等同 `--help`（任何层都算 help），其余短开关进核对；`_command_problem` 的 help 例外同时认 `--help` / `-h` | `src/codist/doctor.py:491`（`skill_commands`）、`:926`（`_command_problem`） | `SkillDrift.test_c24_short_flags_are_checked_and_h_is_help` |
| P1-2 开关层级被并成整条路径（`prd --strict check` 漏判） | `CommandRef` 增加 `positions`（每个开关出现时走了几层）；`skill_commands` 记录该层级；`_command_problem` 按**出现时的层级**取该层允许的开关（`add_parser` 子解析器不继承父开关，positional `command` 才继承） | `src/codist/doctor.py:436`（`CommandRef`）、`:491`、`:926`；`_CommandNode.inherits` 在 `:554` | `SkillDrift.test_c25_flag_level_must_match_its_parser`（`prd --strict check` 判漂移；`prd check … --strict` 通过） |
| P2-1 按空白切分破坏引号参数（`--root "a b" check`） | 命令短语改用 `shlex.split`（引号不配对时退回空白切分），词法错误不会静默吞掉整条命令 | `src/codist/doctor.py:491`（`_split_command_tokens`） | `SkillDrift.test_c26_quoted_argument_is_one_token` |
| P2-2 精确匹配误拒唯一前缀缩写（`plan --che`、`sources --roo`） | `_resolve_flag`：先精确匹配，再按 argparse 的 `allow_abbrev` 取**唯一**前缀；歧义/未知仍拒；arity 用解析出的完整开关名取 | `src/codist/doctor.py:491`（`_resolve_flag`） | `SkillDrift.test_c27_unique_prefix_abbreviation_follows_argparse`（`--che` / `--roo` 通过；`--p` 歧义仍判漂移） |

另外把前六轮的复现命令收敛成一个可复跑脚本：`run/probe_surface.py`
（30 条探针，0 条不符合预期；含 r4/r5/r6 的全部原始复现与更早几轮的形状）。

证据已按新代码全部重跑：`run/gates.log` 的 27 行都是本轮文件；历次日志留在
`run/gates.pre-r{1,2,3,4,5,6,7}-fix.log`（不改写、不删除）。
全量 `Ran 2720 tests / OK`，三组新测试 `Ran 82 tests / OK`。

## 请你做的判断

1. 复现 r6 的 4 条，确认已关。
2. 再用你的内存探针尝试构造新的误拒/漏判（前六轮都靠这个方法抓到了真问题；若还能构造出来，
   请给 `file:line` 与复现命令）。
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
