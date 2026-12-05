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
| 图纸（rev3，已签字） | `drawings/DRW-0009.md`，`sha256=49a6afad5163dd851d56030c8166a0bcb61449a12217eb6569c338b61b32925f`，8842 字节，`drawing_hash=7066f358d702da8ee46af821e8379371526810c3fd075701016cf183ec3f5223`，`confirmation.at=2026-11-18T17:40:46+08:00` |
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
