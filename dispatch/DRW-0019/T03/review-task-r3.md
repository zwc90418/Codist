# T03 只读评审任务（r3）

你是本仓的独立评审者。**只读**：不修改任何文件、不写账本、不跑测试套件。
可以读文件、跑 `rg`/`Select-String` 之类的检索命令。

这是**第三轮**：r2（`codex-r2.md`）的 3 条 P1 已修，r2 的 P3-1（red 探针）按你给的
裁决（A：接受 T01 的 red 合同）保留。请先核对修复，再判是否还有 P0/P1/P2。

## r2 → 本轮修复对照

| r2 条目 | 修复 | 位置 | 新测试 |
|---|---|---|---|
| P1-1 多候选选择把“读取失败”当成“没有块” | `_marker_counts` 读不到返回 `None`；`select_rule_file` 在**多候选**阶段先查读失败，任一候选读不到就返回 `(None, 理由)`，注入随之阻塞；单候选仍由 `_decode_rules` 严格拒写 | `src/codist/doctor.py:136`、`:157` | `RuleBlock.test_c13_unreadable_candidate_blocks_the_selection`（`mock` 让 `CLAUDE.md` 读失败：选择返回 `None`、注入抛 `BLOCK_CONFIRM_REQUIRED`、两个文件字节都不变） |
| P1-2 循环里的条件开关串到其他子命令 | 命令面改成**在 AST 上执行建 parser 的语句**（`_SurfaceBuilder`）：循环按常量元组展开、`if name == "check"` 这类**可折叠条件按实际分支走**、判不了的条件两边都算（宁可放过真命令） | `src/codist/doctor.py:592`、`:818` | `SkillDrift.test_c13_conditional_flag_in_a_loop_is_per_subcommand`（`arch check --placeholder` 过；`arch register --placeholder` 与 `arch check --no-placeholder` 都判漂移） |
| P1-3 嵌套子命令被摊平（漏报 `registry frobnicate`、误报 `registry rebuild --check`） | 命令面变成**树**：`_CommandNode.children` 保留层级，开关只挂在自己那一层；`skill_commands` 按树贪心解析多级路径；`_command_problem` 沿路径累加各层开关 | `src/codist/doctor.py:544`、`:848`、`:491` | `SkillDrift.test_c14_nested_subcommand_path_is_kept`（`registry rebuild --check` 过；`registry frobnicate` 与 `registry --check` 都判漂移；解析出的 `path == ("registry","rebuild")`） |

顺带补的两处（同一类问题，评审没点名但一起修了）：

- **统一入口子命令**：`{python} -m codist prd …` 的子命令表来自 `__main__.FORWARD` 的
  常量字典展开（`SkillDrift.test_c15_unified_entry_subcommands_come_from_forward`）。
- **参数组**：`plan` 的 `--write/--check/--stdout` 挂在 mutually-exclusive group 上，
  以前会漏（现在按父解析器归属，`plan --check` 仍被支持）。

修复后证据全部重跑：`run/gates.log` 的 27 行（15 条 §七 + 12 条步骤）都是本轮文件；
r2 修复前的日志留在 `run/gates.pre-r2-fix.log`，r1 修复前的留在 `run/gates.pre-r1-fix.log`
（都不改写、不删除）。全量 `Ran 2708 tests / OK`（见 `run/15-unittest-all.out`）。

## 请重点复核

1. **命令树是否真的判住**（本轮改动的核心）：随便挑几条真命令与假命令各试一次，
   看 `doctor._tool_surface()` / `_command_problem()` 的结果是否符合实际 CLI；
   特别是 `arch`（循环 + 条件）、`drawing`（两级子命令 + 参数组）、`sources`/`milestones`
   （positional `choices`）、`plan`（参数组）、`__main__`（FORWARD）。
2. **判不了的条件会不会误报**：`_SurfaceBuilder` 对无法常量折叠的 `if` 走“两边都算”，
   确认这个方向是“放过真命令、不误报”，而不是反过来的放行假命令。
3. r2 P1-1 的修复是否覆盖**选择阶段**（不是只在读取选中的文件时才拦）。
4. 其余与 r1/r2 相同：规则四态与注入、`plan --check` 逐字节/不取墙钟/不写 PROGRESS、
   五片 skill 与路由、人工 AC 骨架、能力表只追加、`gates.log` 哈希与三个负例首行码。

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

没有问题的档写“无”。每条 finding 必须能落到 `file:line` 或一条可复跑的命令。
