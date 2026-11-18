# A2-R1：独立复评 DRW-0009 rev3（`@4`→`@7` 迁移，adversarial，逐条举证）

你是**独立评审**，走 codex 通道，**只读**。仓库根 `<repo>`。不跑测试套件、不写文件、不 Git 写。

## 背景

- `DRW-0009` 原为 `codist/drawing@4` **rev2**（M2，pin PRD **rev16**，无评审记录）。账本 **seq279** 的
  `operator.override{drawing_id:"DRW-0009", revision:3}` 授权出 **rev3** 并迁 `@7`，pin 改为 PRD **rev33**。
- 合同：`dispatch/A2-DRW-0009/prompt.md` 与 `prompt-r2.md`（后者的两处放行：可以追加
  `dispatch/DRW-0009/dry-run.md`、可以在**临时根**做真实注册）。
- 交付：`dispatch/A2-DRW-0009/{receipt.md,report.md,run/}`、`tests/test_scaffold_gate.py`、
  `dispatch/DRW-0009/dry-run.md` 的 rev3 段。
- 本轮的硬约束是**不改验收语义**：`scope`（REQ-67 / AC-86）、任务数、每个任务的 `must_not` 与
  `done_when.fail` 必须与 rev2 完全一致；只补 `@7` 判据与证据。

## 被评对象

| 对象 | 位置 |
|---|---|
| 图纸（rev3，已签字） | `drawings/DRW-0009.md`，`sha256=f1ff953f2879a7be0e66d4b77eedc80da88f8285806d2fea7ce610d6a81e0ea1`，9468 字节，`drawing_hash=4324391cdfbf59b8df9674e7f8871ad2b926884f3e8e2a0e784bba7a57f62bf6`，`confirmation.at=2026-11-18T18:08:18+08:00` |
| rev2 原文 | `git show HEAD:drawings/DRW-0009.md`（已提交版本） |
| AC 原文 | `prd/PRD-0001.md` 的 AC-86、REQ-67 |
| 干跑记录 | `dispatch/DRW-0009/dry-run.md`（rev1/rev2 段不得改动） |
| 证据 | `dispatch/A2-DRW-0009/run/{dryrun,negatives}/summary.json` 与同名 `.out`、`run/01-check-list.out`、`run/02-target-tests.out` |
| 测试 | `tests/test_scaffold_gate.py`（含本轮新增的临时根注册用例） |

## 必须逐条判

1. **语义不变**：把 rev2 与 rev3 的机器块逐字段比——`scope`、`tasks[].task_id`、`tasks[].must_not`、
   `tasks[].done_when.fail`、`tasks[].kind`、`depends_on` 是否完全一致；`deliverables` 只许多、不许少或改名
   （新增的要能说清为什么）。任何**删减或收紧**都要指出。
2. **pin 正确**：顶层 `prd` 与每个 `tasks[].traces.prd` 是否都是 PRD rev33 且 hash 为
   `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5`；`traces.req_refs` / `ac_refs` 是否仍为
   REQ-67 / AC-86。（本仓其它 `@7` 图没有顶层 `arch` pin，所以没有它不算缺陷——但要说明你核过。）
3. **`@7` 判据真成立**：每步的 `do` / `intent` / `expect` 是否落到可观察结果（不许只有「退出 0」）；
   `intent=green` 的 `expect_exit` 是否 0；两条 `wiring` 的 `negative.error_code` 是否都在
   `codist.code_registry.KNOWN_REJECT_CODES` 里，且负例**真的走到**那条边（读命令与输出，判断它是不是在参数解析阶段
   就返回）；`entrypoint:EP-01` 是否被某步覆盖。
4. **AC-86 的四个小句各有真证据**：① 产出骨架且不写注册产物；② 少一条依赖被拒并列出缺口；③ 补齐后注册成功；
   ④ 同输入连跑两次逐字节相同。去读 `tests/test_scaffold_gate.py` 的断言，判断它是在验合同还是在验自己的夹具
   （临时根注册那半要特别核：注册入口是不是生产入口、断言的是不是 `drawing.validated` 的真实载荷）。
5. **干跑记录诚实**：`dispatch/DRW-0009/dry-run.md` 的 rev1/rev2 段是否字节未变（自己比 `git show HEAD:` 版本的前缀）；
   rev3 段写的结果是否与 `run/` 里的证据一致；有没有把没跑的写成跑了。
6. **签字身份**：排除 `confirmation` 后按 `codist.drawing_schema.drawing_hash` 重算是否等于
   `confirmation.drawing_hash` 与上面的 `drawing_hash`；md 字节 sha256 是否一致；`confirmation.at` 是否晚于证据落盘。
7. **没有偷偷放宽**：有没有为了过 `--stage list` 而删步骤/删接线/删断言/把 `expect` 写成空话；
   `run/01-check-list.out` 是否只有 `E_PLACEHOLDER_MISSING`（评审记录未落盘，允许保留）。

## 输出格式

```
CONCLUSION: pass | pass-with-notes | fail
FINDINGS: <n>

<一段话结论>

| severity | id | path:line | 证据：你核了什么、怎么核的 | 为什么 | 怎么修 |
|---|---|---|---|---|---|
...

NOTES:
- <语义不变性：逐字段比对结果>
- <@7 判据与负例真实性>
- <AC-86 四句的裁定，含「是合同还是自证」>
- <干跑记录与签字身份>
```

P0 = 声称的证据不支持结论；P1 = 判据不成立或覆盖缺失；P2 = 事实/文案不符；P3 = 可读性。
**没有文件/行号/证据名的结论按未评审处理，视为 P1。** 你的回复正文即评审结论。


## 第二轮：这是重签后的复评 r2

上一轮（`review-r1.md`）结论 `fail`、2 条；这一轮只判 **A2-R1-01 / A2-R1-02 是否真修好**，以及修的时候有没有把
已判「修好」的项改坏。上一轮的签字件已归档在 `dispatch/A2-DRW-0009/superseded-r1/DRW-0009.rev3-signed.md`。

| r1 条目 | 要核什么 |
|---|---|
| A2-R1-01（P1） | `src/codist/scaffold_model.py` 是否真的按 AC 的 `verify.cmd` 派生交付物（读实现：模块级 `tests.<name>` → `tests/<name>.py`；类/方法段忽略；`discover`、非 `python -m unittest` 四段命令、非法字符 → `deliverable_gaps`）；`dispatch/A2-DRW-0009/run/dryrun/C-02.out` 里 23/24 个任务有交付物、唯一缺口是 `AC-55`，路径全为 `tests/*.py`；`tests/test_scaffold_gate.py` 的注册正例是否**用生成出来的交付物**而不是夹具的，且断言读的是原始 stdout。 |
| A2-R1-02（P2） | 文首、C-01 的 `expect`、X-01 的 `assert` 是否都改成「临时根恰好新增一条与候选匹配的 `drawing.validated`；缺依赖报 `E_ENTRY_UNREACHABLE` 且不落事件/产物；仓库里的 DRW-0009 未执行 full 注册」；有没有还残留「不验证实际注册」这类与实跑相反的表述。 |

还要独立复核（防回归）：

1. **语义不变**：与 `superseded-r1/DRW-0009.rev3-signed.md`（或 `git show HEAD:drawings/DRW-0009.md`）比对
   `scope`、任务数、`task_id`、`kind`、`depends_on`、`must_not`、`done_when.fail` 是否仍完全一致；
   `deliverables` 只许多、不许少或改名。
2. **生成器改动的安全性**：`propose` 的既有键语义有没有被改；新增键是否只在有内容时出现；
   有没有把「推导不出」静默吞掉（必须进 `deliverable_gaps`）。
3. **AC-86 四句**是否仍各自成立，尤其 ③ 的临时根注册是不是用**生成出来的**交付物完成的。
4. **签字身份**：排除 `confirmation` 重算 `drawing_hash`；md sha256；`confirmation.at` 晚于证据落盘。
5. `run/01-check-list.out` 是否只有 `E_PLACEHOLDER_MISSING`；干跑记录 rev1/rev2 前缀（867 字节）是否仍未变。

输出格式同上（`CONCLUSION:` / `FINDINGS:` / 表 / `NOTES:`），并对 A2-R1-01、A2-R1-02 各给一行裁定。
只读、不跑测试、不写文件、不 Git 写。


## 第三轮：这是第三次签字后的复评 r3

- r1（`review-r1.md`）`fail` 2 条 → 返工；
- r2（`review-r2.md`）`fail` 1 条：`_deliverable_path` 用 `shlex.split`，会把 `tests\test_x` 里的反斜杠吃掉，
  产出 `tests/teststest_x.py` 而不报缺口；要求按执行器（`closure._argv` 的 `cmd.split()`）同语义校验；
- r3（本轮）：实现已改为 `command.split()`，引号/反斜杠一律进 `deliverable_gaps`；`tests/test_scaffold_gate.py`
  的带引号预期改成缺口，并新增反斜杠反例；证据全部重跑；随后**重新签字**（`confirmation.at=2026-11-18T18:08:18+08:00`），
  并新写了 `dispatch/A2-DRW-0009/confirm.md` 绑定干跑/负例/facts 三份摘要。

只判：**A2-R1-01 的第二轮修法是否成立**，以及有没有回归。

必须核：

1. `_deliverable_path` 的切分是否与 `src/codist/closure.py:238` 的 `_argv` 同语义（都用 `cmd.split()`、都不做转义/去引号）；
   含引号、含反斜杠、`discover`、非 `python -m unittest` 四段命令、`kind != command` 是否**全部**进缺口而不产路径；
   `tests/test_scaffold_gate.py` 里是否真有这两个反例，且断言的是「无 `deliverables` + 该 AC 在 `deliverable_gaps`」。
2. `run/dryrun/C-02.out`：24 个任务、23 个有交付物、路径全部匹配 `tests/<name>.py`、唯一缺口 `AC-55`；
   `run/02-target-tests.out` 与 `run/dryrun/C-01.out` 的测试数与通过数；W-01/W-02 的观测码。
3. **签字顺序**：`confirm.md` 绑定的三份摘要是否等于当前 `run/` 下三个文件；`confirmation.at` 是否晚于
   `run/` 全部证据的落盘时间；md sha256 是否等于上面给的值；`drawing_hash` 是否仍为
   `4324391cdfbf59b8df9674e7f8871ad2b926884f3e8e2a0e784bba7a57f62bf6`。
4. **没有回归**：语义（scope / 任务数 / `must_not` / `done_when.fail`）与 `git show HEAD:drawings/DRW-0009.md`
   相比是否仍不变；`propose` 的既有键语义是否未变；AC-86 四句是否仍成立；`--stage list` 是否只剩
   `E_PLACEHOLDER_MISSING`；干跑记录 rev1/rev2 的 867 字节前缀是否仍未变。

输出格式同上（`CONCLUSION:` / `FINDINGS:` / 表 / `NOTES:`）。只读、不跑测试、不写文件、不 Git 写。
