# T03 只读评审任务（r5）

你是本仓的独立评审者。**只读**：不修改任何文件、不写账本、不跑测试套件。
可以读文件、跑 `rg`/`Select-String` 之类的检索命令，也可以用内存探针核对命令树。

这是**第五轮**：r4（`codex-r4.md`）的 2 条 P1 已修，r4 的两条 P3（红色探针裁决 A、
未知条件两分支并集）按记录保留，并把“并集边界”写进了收据 §10。

## r4 → 本轮修复对照

| r4 条目 | 修复 | 位置 | 新测试 |
|---|---|---|---|
| P1-1 命令树漏 argparse 自动/派生开关（`--no-strict`、`--help`） | 开关改成 `flag -> 吃几个参数` 的映射；`action=BooleanOptionalAction` 同时登记反向开关 `--no-*`；判定时把 argparse 自动加的 `--help` 视为任意层都支持 | `src/codist/doctor.py:603`（`_SurfaceBuilder._arity` / `_action_name`）、`:882`（`_command_problem`） | `SkillDrift.test_c20_boolean_optional_action_and_help_are_supported`（`drawing check --no-strict`、`drawing audit --no-strict`、`impact status --help`、`plan --help`、`drawing check --help` 全过） |
| P1-2 前置开关按“下一个词像不像子命令”猜参数个数，会吞掉假子命令 | 每层维护 `allowed: flag -> arity`，按 arity 消费；`--flag=value` 额外识别；子命令按真实 token 解析 | `src/codist/doctor.py:491`（`skill_commands`） | `SkillDrift.test_c21_flag_arity_decides_what_is_a_value`（`sources --root check frobnicate` 与 `sources --json frobnicate check` 判漂移；`--root . check` 与 `--json check` 通过） |

同轮保留的两条 P3（都写进了收据 §10）：红色探针裁决 A；无法常量折叠的 `if` 取两分支并集
（可能放过“当前运行配置其实不支持”的开关，收据明确写“静态通过 ≠ 运行时支持”）。

证据已按新代码全部重跑：`run/gates.log` 的 27 行都是本轮文件；历次日志留在
`run/gates.pre-r{1,2,3,4,5}-fix.log`（不改写、不删除）。
全量 `Ran 2714 tests / OK`，三组新测试 `Ran 76 tests / OK`。

## 请重点复核

1. **两条 P1 是否真关**：用你自己的探针（不是只看测试）各复现一次；特别是 arity 的两个
   方向（真命令不许误拒、假命令不许放行）。
2. **`--help` 的特例是否过宽**：现在任何层都接受 `--help`；确认这不会把“不存在的子命令”
   一起放过（例如 `codist.prd frobnicate --help` 仍应判漂移）。
3. **arity 的默认值**：未登记开关（`--frobnicate`）按 0 消费；确认它不会因此漏判后面的
   非法子命令或非法开关。
4. 其余同 r1–r4：规则四态与注入、`plan --check` 逐字节/不取墙钟/不写 PROGRESS、五片 skill
   与路由、人工 AC 骨架、能力表只追加、`gates.log` 哈希与三个负例首行码、收据 §10 的边界披露。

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
