# T03 只读评审任务（r9）

你是本仓的独立评审者。**只读**：不修改任何文件、不写账本、不跑测试套件。
可以读文件、跑检索命令，也可以用内存探针对照真实 argparse 与 `check_skills()`。

这是**第九轮**。r8（`codex-r8.md`，P0 0 / P1 3 / P2 2）指出的五条**全部出在
“doctor 自己重写 argparse 语义”这一层**（引号内联值、引号里的标点、`--` 跨子解析器、
负数参数、`--check=true`/缺值）。本轮不再修边角，而是把这一层整个换掉：

## 根因与修法（r8 → r9）

| 项 | 修法 |
|---|---|
| 判据来源 | **删掉** doctor 里的静态命令树（`_CommandNode` / `_SurfaceBuilder` / `_tool_surface` / `_resolve_flag` / `_command_problem(…, surface)`），换成：把目标 CLI 的 `main(argv)` 跑到 `parse_args` 那一刻，**截获它构造出来的真实 parser**，再用 `parser.parse_known_args(rest)` 判 skill 里的 argv |
| 位置 | `src/codist/doctor.py`：`_ParserCapture`、`_capture_parser`、`_command_problem`（现只吃一个 `CommandRef`）；`CommandRef` 只剩 `line / module / args`（模块后的原始 token） |
| 词法 | 只做两件词法事：行内反引号截断、引号感知分词（引号内原样保留、引号外 `#`/`&&`/`|`/`;`/`>` 截断） |
| 结果 | 未知开关、缺值、`--flag=value`、`--`、唯一前缀缩写、`-h/--help`、负数参数、引号里的标点、`BooleanOptionalAction`、两级子命令——全部由 argparse 自己判，doctor 不再有第二套语义 |

`main(argv)` 在 `parse_args` 之前的语句会真的执行（本仓各 CLI 都只做常量与本地准备），
但解析一发生就抛 `SystemExit` 中止、stdout/stderr 被收走，业务逻辑一行都不会跑；
`codist.__main__` 的转发先截获子模块的 parser，再用去掉转发名后的 argv 校验。

## 现在的判据

- `run/probe_surface.py`：**46 条**探针（r1–r8 的每一条原始复现 + 更早的形状），0 条不符合预期；
- `tests.test_skills_inventory`：46 条测试（含 r8 的 5 条新反例），全绿；
- 全量 `Ran 2729 tests / OK`；三组新测试 `Ran 91 tests / OK`（`run/01-tests.out`、`run/15-unittest-all.out`）。

## 请你做的判断

1. 复现 r8 的 5 条，确认已关；再用你自己的内存探针尝试构造新的误拒/漏判。
   现在判据就是 argparse 本身，理论上只剩“截获错 parser / 词法截断”两类可能，请专门打这两类：
   - 截获：某个 CLI 的 `main` 在 `parse_args` 之前就退出/抛异常，导致截获不到 parser；
   - 词法：命令里出现医生没覆盖的引号/转义/连接符写法。
2. 若 P0/P1/P2 均为 0，请直接给 `pass`；若仍有可复现分歧，按下面格式给 `file:line` 与复现命令。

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
