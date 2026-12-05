# T03 只读评审任务（r6）

你是本仓的独立评审者。**只读**：不修改任何文件、不写账本、不跑测试套件。
可以读文件、跑检索命令，也可以用内存探针对照真实 argparse 与 `check_skills()`。

这是**第六轮**：r5（`codex-r5.md`）的 2 条 P1 已修，两条 P3 按记录保留。

## r5 → 本轮修复对照

| r5 条目 | 修复 | 位置 | 新测试 |
|---|---|---|---|
| P1-1 父层 `--help` 被误拒（`prd --help`、`drawing registry --help`、`sources --help`） | 子命令完整性检查改为“路径合法且带 `--help` 时允许停在有子命令的层”；路径本身非法（未知子命令）仍先被判漂移，非法开关仍逐条核对 | `src/codist/doctor.py:926`（`_command_problem`） | `SkillDrift.test_c22_parent_level_help_is_supported`（4 条父层 help 通过；`prd frobnicate --help`、`prd --frobnicate --help` 仍判漂移） |
| P1-2 arity 盲目跳过 token，吞掉缺值后的非法开关（`sources --root --frobnicate check`） | 按 argparse 的参数边界消费：遇到 `-` 开头的 token 就停（它不会被当成值），后面的非法开关照常核对 | `src/codist/doctor.py:491`（`skill_commands`） | `SkillDrift.test_c23_missing_value_before_an_unknown_flag_is_still_checked`（`sources --root --frobnicate check`、`plan --root --frobnicate` 判漂移；`plan --root . --check` 通过） |

证据已按新代码全部重跑：`run/gates.log` 的 27 行都是本轮文件；历次日志留在
`run/gates.pre-r{1,2,3,4,5,6}-fix.log`（不改写、不删除）。
全量 `Ran 2716 tests / OK`，三组新测试 `Ran 78 tests / OK`（见 `run/01-tests.out`、`run/15-unittest-all.out`）。

## 请你做的判断

1. 复现 r5 的两条 P1，确认已关（真命令不许误拒、假命令/非法开关不许放行）。
2. 抽检命令树与真实 argparse 是否还有可复现的分歧（你有内存探针手段，之前五轮都用它抓到了
   真问题；这一轮请把“还能不能构造出新的误拒/漏判”作为判据）。
3. 若 P0/P1/P2 均为 0，请直接给 `pass`（或 `pass-with-notes` 并说明哪些是记录项）；
   若仍有可复现分歧，按下面格式给 `file:line` 与复现命令。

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
