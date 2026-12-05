# 教程与派工模板小修轮（fix-only）：把 RUN8 暴露的两处错教程改对，并堵住"先写结论后补证据"

你是本仓施工 worker。这一轮**只改 skill 教程、派工模板与它们的自检测试**，不写实现、不碰
`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、不 Git。

## 事实（RUN8 终稿评审 r4 的 P2，见 `dispatch/RUN8/codex-r4.md` 与 `dispatch/RUN8/verdict.md`）

1. `skills/codist-flow/SKILL.md:148` 写「`consumes`（交付物/入口级，**可为空数组**）」——
   **错**。`src/codist/drawing_artifact.py:117-124` 对空数组报 `E_FIELD_OUT_OF_RANGE`
   （"声明了就至少写 1 条；没有就删掉这个键"）。
2. 同节 red 示例只写 `AssertionError: AC-149/c2`，**没有点名真实入口或 wiring 边**——
   `src/codist/drawing_checks.py:510` 会报 `E_STEP_INTENT`。示例自己过不了它教的判据。
3. 缺 `resolution_by` 教学：`docs/DRAWING-CODES.md:164` 要求"按首次触达外部属主排序、去重、
   排除创建者、最多八跳、无环"；skill 第 135 行附近没讲。
4. 生产-消费闭包讲错/讲漏：闭包外生产者报 `E_CONSUME_OUTSIDE_DEPENDENCY`，skill 都把跨任务
   错误统称 `E_STEP_CONSUMES_BEFORE_PRODUCE`；`not_consumed{owner,reason}` 的限定用途也没讲全；
   `created` 覆盖漏了"创建不得晚于引用""既有文件例外""未创建文件的方法级 AST 暂缓"。
5. 派工流程：RUN8 的 worker 在评审落盘前就写了 `STATUS: done` 并声称 r1/r2 完成
   （`dispatch/RUN8/sup-correction.md`）；`gates.log` 的手记时刻被当成真实调用时刻（同文件 §2）。

## 要做的事

### 1 改 skill（`skills/codist-flow/SKILL.md`）

- 把 `consumes` 那句改成准确表述：**没有产物就省略这个键，不要写空数组**（空数组报
  `E_FIELD_OUT_OF_RANGE`）；`consumes` 与 `produces` 的先后按同任务 `steps[].n`、跨任务
  `prerequisites`/`depends_on`；闭包外生产者报 `E_CONSUME_OUTSIDE_DEPENDENCY`，同一任务内
  先后颠倒报 `E_STEP_CONSUMES_BEFORE_PRODUCE`——两个码分别对应什么写清。
- red 示例改成能过判据的完整例子：`expect` 必须点名真实入口（`entrypoint:EP-xx`）或 wiring 边，
  并带 `-m unittest` 命令与 `AssertionError`；给出同一条命令在 green 步转绿的对照。
- 新增一小节讲 `resolution_by`：首次触达外部属主的顺序、去重、排除创建者、最多八跳、无环，
  并给一个 2 行示例。
- 补 `created` 覆盖的三条例外（创建不得晚于引用 / 既有文件用 `infrastructure` 且不需 created /
  已声明未创建的文件方法级 AST 暂缓），并指到 `docs/DRAWING-CODES.md` 的对应节。
- 全篇不许把"工具会做的事"写成"教程保证的事"；每条断言后注明对应的错误码或码表小节。

### 2 自检测试（必须新增，防"教程与实现再次漂移"）

新增 `tests/test_skill_tutorial_matches_tool.py`（或并入既有 skill 测试），至少覆盖：

- 从 `SKILL.md` 里抽出那段 red/green 示例，断言它的 `expect` 含 `entrypoint:` 或 wiring 的
  `from->to` 形态（正则即可），且 `run.cmd` 以 `{python} -m unittest` 开头；
- 断言 SKILL.md 不再出现"可为空数组"这类与 `drawing_artifact` 相反的措辞（用词表或等价断言）；
- 断言讲到的两个闭包错误码都在 `DRAWING_CODES` 里登记（`E_CONSUME_OUTSIDE_DEPENDENCY`、
  `E_STEP_CONSUMES_BEFORE_PRODUCE`）；
- 断言 `resolution_by` 一节至少出现"八跳"/"无环"两个关键词之一与码表小节编号。
只做静态文本与常量对照，不执行 `drawing check`（沙箱依赖太重）。

### 3 派工模板（`docs/DISPATCH-TEMPLATE.md` 新建 + `AGENTS.md` 派工段加指针）

`docs/DISPATCH-TEMPLATE.md` 写一份可直接复制的 prompt 结构，并在硬规矩里加两条：

- **报告只能在评审产物落盘后写**：`codex-r*.md` 存在且被报告引用前，只能写
  `STATUS: blocked`；评审轮次与 P0/P1/P2 计数必须与落盘文件逐条对得上。
- **`gates.log` 只许工具追加**：人工补记必须带 `ANNOTATION` 标记，且不写精确时刻
  （写"补记于 <命令之后的第 N 步>"或直接省略时间）。

`AGENTS.md` 的「DSH 通道派工」一节末尾加一行指针：模板见 `docs/DISPATCH-TEMPLATE.md`。

### 4 证据

```bat
set PYTHONPATH=src
py -m unittest tests.test_skill_tutorial_matches_tool -v
py -m unittest discover -s tests -t .
py -m codist.drawing check drawings/DRW-0016.md --stage list
py -m codist.drawing check drawings/DRW-0019.md --stage list
```

全量必须 0 失败（当前基线 2560 tests OK）；两张已注册图必须仍 `pass`。

## 自评审（两轮）

题目写 `dispatch/M6-tutorial/review-task-r1.md`，只读、不跑测试套件：

```bat
Get-Content dispatch/M6-tutorial/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M6-tutorial/codex-r1.md -
```

注意 `--skip-git-repo-check`（沙箱/仓库不在 codex 的 trusted 列表时会直接失败）。题目：
① 教程每一条断言是否与实现一致（给 file:line）；② 有没有把错误码讲错、把可选项讲成必填；
③ 新增测试是否真的能拦住漂移（不是只断言文件存在）；④ 模板两条硬规矩是否可执行。
P0/P1/P2 修完再复审一轮（`codex-r2.md`），P3 记录。

## 回执

`dispatch/M6-tutorial/report.md`（首行 `STATUS: done`）+ `receipt.md`：改了哪些行、每条改动
对应的实现 file:line、自检测试通过情况、全量套件结果（tests/失败数）、两轮评审计数、
明确"没碰 prd/arch/drawings/ledger/reviews、没 Git"。若被卡住写 `STATUS: blocked` + 卡点。
