# A①-5：重开 DRW-0002（M2）→ rev26 修 3 P1 + 3 P2，并迁到 `codist/drawing@7`

你是本仓施工 worker。督导已经为这张图写好解冻授权（`operator.override`，账本 **seq258**，
`scope={drawing_id:"DRW-0002", revision:26}`）。本轮只做这一张图：修 findings、迁 `@7`、
重钉上游、干跑、自评审、写评审记录。**注册不归你**（督导在真账本上跑 `drawing check --stage full`）。
不 Git，不调 `ask_user_question`（无人值守；卡住写 `blocked.md` 停下）。

## 事实

- `drawings/DRW-0002.md` 现在是 **rev25**、`codist/drawing@6`、钉 PRD **rev17**
  （`fbf195483a3acf31a07f2e26c83204926a7fa480eea503932d7ba02649b1c447`）、
  ARCH **rev3**（`42e3bd4fedbabed54f88930ecc1fb9856e445ee4866349c7a27f9e3fa9d3eeab`）。
  M2 已收口（`milestone.closed` seq160），本轮是收口后修复，操作员 2026-11-16 裁决 A① 授权逐条修。
- 补审记录 `reviews/DRW-0002.rev25.review.json`（`codist/review@2`，结论 **fail**，P1×3 / P2×3）：
  - **F-01（P1）** `tasks[11].expected[0]`（T12）与 T07/C-05：里程碑负例只验「退出 2」，
    **不验首行拒绝码**——同样是退出 2 的不同错误原因可以假绿。把负例收紧到「退出 2 **且** stderr 首行
    是指定 `E_*` 码」，命令要能真跑出那个码。
  - **F-02（P1）** `tasks[9].steps[15]`（T10）：干净安装测试可被 `skip` 掉仍返回 0，步骤没拒绝 skip。
    改成「跳过即失败」的收据形态（例如断言 summary 里 `skipped=0`、或用 `-v` 输出里断言目标用例真跑过），
    并把这一步的 `expect` 写成机器可判的事实。
  - **F-03（P1）** `tasks[9].traces`（T10）：交付物 D-03 交付 AC-65 收据，但任务 traces 缺 REQ-49／AC-65
    （D-03 只引 REQ-05）。按真实交付补 traces，或把 D-03 挪到真正覆盖 AC-65 的任务——**以实际交付为准**。
  - **F-04（P2）** `:274` 正文仍要求「真仓库 `plan --write`」，而机器步骤已换成临时根单测；
    任务概览也没同步新增任务。正文与机器块对齐。
  - **F-05（P2）** `:4583`（T12）已改成读当前根的 M6 夹具方案，但还留着「禁止读取本仓账本/PRD」的旧约束，
    自相矛盾。删掉/改写旧约束，与现行步骤一致。
  - **F-06（P2）** `architecture.modules` 里 `ownership`、`scope_drift`、`prd_revision`、`sources`
    的 `layer` 与 ARCH rev19 不一致。以 ARCH rev19 的模块表为准逐条改正。

- **`@7` 是首次注册新 revision 的硬门槛**（`MIN_REGISTERABLE_SCHEMA = 7`）。督导已在临时副本
  （`%TEMP%\codist-drw01-probe`，含 `.git`，可整个删掉重拷）里探过一次（只把 `schema` 改 `@7`、
  `revision` 改 26，其余不动），`check --stage list` 列出 **376 条**，这就是迁 `@7` 的完整工作量：

  | 数量 | 码 | 要做的事 |
  |---:|---|---|
  | 258 | `E_STEP_INTENT` | 86 个步骤，每步都要 `do`（这一步做什么，一句话）、`intent`（`red`/`green`）、`expect`（做完能观察到什么） |
  | 47 | `E_DELIVERABLE_INDEX` | 每个交付物补 `produces`（真实产物路径/符号）或 `infrastructure{owner,reason}`；`owner` 取 ARCH 里该路径所属模块 |
  | 41 | `E_CREATED_COVERAGE` | 步骤引用的 `tests/xxx.py` 在树里存在，但没有被本图的交付物 `name`（含 `/` 的路径）或模块 `path_prefix` 覆盖。**不要改命令**：把这些文件如实登记成交付物（它们确实是 M2 的产物） |
  | 22 | `E_WIRING_NO_NEGATIVE_CODE` | 每条 wiring 的 `negative` 补 `error_code`：这条负例证明哪个拒绝码 |
  | 3 | `E_WIRING_UNREACHABLE` | 入口 `EP-09`/`EP-10`/`EP-11` 没有任何出边：给每个入口补至少一条真实 wiring（`from` 入口 → `to` 模块/入口，带 `negative` 与 `error_code`），或如实说明它为何不是入口（那就不是 `entrypoints` 条目） |
  | 1 | `W_WIRING_NEGATIVE_REUSED` | wiring [13, 14] 复用同一条 `negative.cmd`：换一条能区分两者的输入，或在 `negative_case` 里写「同一条命令」/shared-by-design |
  | 1 | `E_DRY_RUN_OPEN` | 见「要做的事」第 4 步 |
  | 1 | `E_PRD_HASH_MISMATCH` | 重钉 PRD **rev33**（`133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5`） |
  | 1 | `E_ARCH_STALE` | 重钉 ARCH **rev19**（`9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d`） |
  | 1 | `E_PLACEHOLDER_MISSING` | 评审记录（第 5 步）落地后自然消失 |

  `@7` 步骤的标准形状（照 DRW-0016 的样子写，`do`/`intent`/`expect` 在前，`action`/`run` 保留）：

  ```json
  {"n": 1,
   "do": "先写红：review 入口的 type 闭集与只读约束还没有实现",
   "intent": "red",
   "expect": "修前 red：AssertionError: test_c1 期待 custom 被拒，review#main 尚未实现，AC-152/c1；同命令的修后绿灯见 C-04",
   "action": "先写红：review 入口的 type 闭集与只读约束还没有实现",
   "run": {"id": "C-01", "cmd": "{python} -m unittest tests.review.main.probe", "expect_exit": 1}}
  ```

  绿灯步骤的 `expect` 要点名测试类/方法与被覆盖的 `AC-xxx`（或 `AC-xxx/cN`，以 PRD 现有编号为准）。

## 要做的事

1. **读全**：`drawings/DRW-0002.md`（4759 行，逐块读完）、`reviews/DRW-0002.rev25.review.json`、
   `arch/ARCH-0001.md` 的模块表与层表（rev19）、`prd/PRD-0001.md` 里本图 `scope` 的 REQ 与 AC
   （重点 REQ-49/AC-65、REQ-05、M6 夹具、`plan --write`、`ownership`/`scope_drift` 契约）、
   `docs/MILESTONES.draft.md` 的 M2 段。
2. **修 6 条 findings**（逐条真修；不许删断言/删 case/删交付物）。
3. **迁 `@7`**：按上表把 376 条清零；`schema` 改 `codist/drawing@7`、`revision` 改 26、
   `prd.rev/hash` 与 `architecture.arch.revision/hash` 重钉；任务、步骤、traces、AC、scope
   逐字保留（除 findings 与真跑暴露的旧命令外）。`confirmation` 按：

   ```json
   "confirmation": {"by": "supervisor", "at": "<本稿写盘时刻 +08:00>",
     "capability_ref": "operator@2026-11-17T19:25+08:00:A1-continue-DRW-0002#milestone-override",
     "drawing_hash": "<重算值>"}
   ```

   重算：`py -c "from codist.drawing import read_document; from codist.drawing_schema import drawing_hash; b,_=read_document('drawings/DRW-0002.md'); print(drawing_hash(b))"`。
4. **真干跑**：`dispatch/DRW-0002/dry-run.md` 追加 `## rev26 干跑` 一节：逐任务、逐步骤记
   `cmd`/`exit`/输出摘要；**每一步都要真跑**（86 步里若某条旧命令已失效/测试模块已合并，
   先定位当前等价命令，改图纸并在此记录映射；不许留「待定/未决」）；结尾必须出现 `rev26` 与
   `drawing_hash` 前 8 位，`confirmation.at` 必须晚于该文件 mtime。
5. **自评审**：写 `dispatch/A1-DRW-0002/review-task-r1.md`（只读口径：6 条 findings 是否真修、
   `@7` 迁移是否只动该动的、证据能否复跑、有没有顺手改别的）→ 用
   `codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort=high -s read-only -C F:\codist -o dispatch/A1-DRW-0002/codex-r1.md -`（提示从 stdin）；
   有 P0/P1/P2 就修完再复审，**收敛到 0 finding**（允许 `pass-with-notes`，notes 必须是非阻断说明）。
   **评审者不跑测试套件**。
6. **写评审记录** `reviews/DRW-0002.rev26.review.json`：`codist/review@2`、`type:"drawing"`、
   `mode:"delta"`、`stage` 由 `py -m codist.review check` 算出后填、`artifact.sha256` = rev26
   `drawings/DRW-0002.md` **文件字节** sha256、`bytes_len` 同理、`pins` = 块里的 prd/arch pin、
   `coverage` = 全部 traces 的 REQ/AC + 全部 task id、`exits` 记真实 codex 调用、`conclusion` pass/pass-with-notes。
   然后跑 `py -m codist.review check --type drawing --root .` 必须过。
7. **自检**：`py -m codist.drawing check --stage list drawings/DRW-0002.md` 必须 pass；
   再把整仓（含 `.git`）拷到 `%TEMP%` 副本里跑一次 `--stage full`，验证注册门能过（**真仓库不许跑 full**）；
   最后跑全量套件 `py -m unittest discover -s tests -t .`（约 8–10 分钟，退出 0）。

## 硬规矩

1. **只在范围内工作**：可写 `drawings/DRW-0002.md`、`dispatch/DRW-0002/dry-run.md`（只追加）、
   `dispatch/A1-DRW-0002/**`、`reviews/DRW-0002.rev26.review.json`。
   不碰其它图纸、`prd/`、`arch/`、`ledger/`、`reviews/REVIEW-DEBT.json`、`reviews/P2-DEBT.json`；
   `dispatch/DRW-0019/T03/run/*` 是别人的未跟踪文件，别删别改。
2. **不注册、不写账本、不 Git**：`--stage full` 只在 `%TEMP%` 副本里跑；任何 `git` 写命令一律禁止。
3. **不许把 red 改 green、不许删断言/删 case/删交付物**；findings 的修法要能由命令推出。
4. **报告只能在评审落盘后写**；`gates.log` 只许工具追加。
5. 若发现必须改 ARCH/PRD 才能修 → 写 `blocked.md` 停下（那是架构/需求变更，督导裁）。

## 证据（落 `dispatch/A1-DRW-0002/run/`）

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
py -m codist.drawing check --stage list drawings/DRW-0002.md   > run\01-check-list.out 2>&1
py -m codist.review check --type drawing --root .              > run\02-review-check.out 2>&1
py -m unittest discover -s tests -t .                          > run\03-unittest-all.out 2>&1
rem 副本里的 --stage full 落 run\04-full-copy.out（含退出码）
rem 干跑逐命令输出落 run\dryrun\*.out
```

## 回执

`report.md`（`STATUS: done`）+ `receipt.md`：6 条 findings 的逐条处置（改了哪行、命令怎么证）、
`@7` 迁移的 376 条清零过程与分类计数、三个入口出边怎么补、重钉后的 pin 值、rev26 的 `drawing_hash`
与 md sha256/bytelen、干跑步骤数与缺口处置、评审轮数与最终 findings 计数、全量测试计数、
明确「没注册 / 没 Git / 没碰账本」。
