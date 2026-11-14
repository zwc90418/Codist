# T03 只读评审任务（r16）

你是本仓的独立评审者。**只读**：不修改任何文件、不写账本、不跑测试套件。
可以读文件、跑检索命令，也可以用内存探针对照真实 argparse 与 `check_skills()`。

这是**第十六轮**。r15（`codex-r15.md`，P0 0 / P1 1 / P2 0 / P3 0）只剩一条：
代码 span 内的反斜杠被当转义，导致第一个 span 的闭合反引号被跳过。

## 本轮的处理：把 Markdown 解析整层去掉

r11–r15 的分歧全部出在“doctor 解析 Markdown 代码范围”。这一轮不再修边角，
改成一条更窄、可执行的契约：

> skill 里的命令要么**单独一行**（围栏代码块里），要么**包在行内反引号里**。
> `skill_commands` 只做“取到行内反引号或行尾为止”，token 一律按字面量处理，
> 不再解析 span / fence / 转义反引号。

对应改动：删除 `_code_spans` / `_fence_marker` / `_escaped` / `_inline_span_length` /
`_cut_inline_span`，`skill_commands` 只剩“反引号截断 + 交给 argparse”（`src/codist/doctor.py`）。
r15 的复现（` `prefix\` `{python} … check]` `）现在取到命令后的反引号为止，`check]` 原样进
argparse → 拒绝 ✓；` ```{python} … ``` `、`~~~` 围栏、孤反引号等写法都落回同一条规则。

## 证据

- `run/probe_surface.py`：**72 条**探针（r1–r15 的每一条原始复现），0 条不符合预期；
- `tests.test_skills_inventory`：49 条测试（c29 随契约改成“行尾注释不支持”），全绿；
- 全量 `Ran 2742 tests / OK`；三组新测试 `Ran 105 tests / OK`。
- 真实清单 31 条命令全部通过（`doctor --skills` 退出 0）。

## 请你做的判断

1. 复现 r15 的那一条，确认已关。
2. 新契约比之前更窄：`{python} … ` 写在散文里、未用反引号包起来的行，现在会判漂移
   （因为命令短语会吃进后面的正文）。请判这条契约是否成立、是否会误伤真实 skill
   （`skills/codist-*/SKILL.md` 的 31 条命令全部在围栏或反引号里）。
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
