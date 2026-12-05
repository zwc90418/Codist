# T03 只读评审任务（r4）

你是本仓的独立评审者。**只读**：不修改任何文件、不写账本、不跑测试套件。
可以读文件、跑 `rg`/`Select-String` 之类的检索命令，也可以用内存探针核对命令树。

这是**第四轮**：r3（`codex-r3.md`）的 2 条 P1 与 1 条 P2 已修，r2 的红色探针裁决（A）
与 r3 的“未知条件两分支并集”都按 P3 保留。请先核对修复，再判是否还有 P0/P1/P2。

## r3 → 本轮修复对照

| r3 条目 | 修复 | 位置 | 新测试 |
|---|---|---|---|
| P1-A `check_skills` 漏传命令树（多级路径误报） | 正式入口把命令树传进 `skill_commands(entry.text, surface)` | `src/codist/doctor.py:892`（`check_skills`） | `SkillDrift.test_c16_check_skills_uses_the_command_tree`（在**夹具根**里加 `{python} -m codist.drawing registry rebuild --check`、`-m codist prd check prd/PRD-0001.md --root .`、`-m codist plan --check`，断言 `check_skills()` 的 findings 为空） |
| P1-B 统一入口只重建转发名，没挂目标模块树 | `_tool_surface` 把 `codist.__main__` 下每个 `<sub>` 换成 `codist.<sub>` 的整棵树（同一个节点对象，只读共享） | `src/codist/doctor.py:827` | `SkillDrift.test_c15_unified_entry_subcommands_come_from_forward`（`-m codist drawing registry rebuild --check`、`-m codist prd check --root`、`-m codist plan --check`、`-m codist init` 全过；`-m codist prd frobnicate` / `-m codist claims` / `-m codist frobnicate` 全判漂移） |
| P2-A 开关在子命令前时路径解析停住 | `skill_commands` 改成按 token 走：前置开关的下一个 token **不是当前层子命令就当它的参数值跳过**，然后继续解析子命令 | `src/codist/doctor.py:491` | `SkillDrift.test_c17_flags_before_the_subcommand_do_not_hide_it`（`sources --root . check` 与 `sources --json check` 都解析出 `path=("check",)`） |

同一轮顺带收紧的三处（都属于“命令树漏建 → 误报真命令”，不新造行为）：

- **模块级 helper 内联**：`args = _arguments(argv)` 这类带参数的 helper、以及 `"--" + option`
  形式的开关名现在都能重建；`codist.dsh_bridge` 之前整棵树缺席。
- **`return` 不再截断整段 walk**：分支里的 `return` 只结束当前子块，后面的 `add_argument`
  不会被漏掉。
- **覆盖性断言**：`SkillDrift.test_c18_command_tree_covers_the_capability_inventory` 要求
  `checklist.enumerate_inventory()` 里的每个子命令/开关都出现在命令树里（树是判据的严格
  超集）；`test_c19` 钉住 `dsh_bridge` 这棵树。

修复后证据全部重跑：`run/gates.log` 的 27 行（15 条 §七 + 12 条步骤）都是本轮文件；
历次日志留在 `run/gates.pre-r{1,2,3,4}-fix.log`（不改写、不删除）。
全量 `Ran 2712 tests / OK`，三组新测试 `Ran 74 tests / OK`（`run/01-tests.out`、`run/15-unittest-all.out`）。

## 请重点复核

1. **P1-A / P1-B / P2-A 三条是否真的关闭**：用你自己的内存探针（不是只看测试）各试一次，
   特别是“统一入口与模块入口判出同一结果”这条：`-m codist X …` 与 `-m codist.X …`
   对同一组参数必须同判。
2. **树是不是严格超集**：`SkillDrift.test_c18` 之外，抽两个模块（如 `drawing`、`impact`）
   核对树的子命令/开关是否与真实 argparse 一致（可用 `--help` 的文本对照，不必执行命令）。
3. **判不了的条件**：`_SurfaceBuilder` 对无法常量折叠的 `if` 取两分支并集——方向仍是
   “放过真命令、可能放过假命令”，确认这个边界被如实披露（收据 §10 或 report 的已知边界）。
4. 其余同 r1–r3：规则四态与注入、`plan --check` 逐字节/不取墙钟/不写 PROGRESS、五片 skill
   与路由、人工 AC 骨架、能力表只追加、`gates.log` 哈希与三个负例首行码。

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
