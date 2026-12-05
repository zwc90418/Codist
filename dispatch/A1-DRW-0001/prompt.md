# A①-4：重开 DRW-0001（M1）→ rev29 修 4 P1 + 2 P2，并迁到 `codist/drawing@7`

你是本仓施工 worker。督导已经为这张图写好解冻授权（`operator.override`，账本 **seq257**，
`scope={drawing_id:"DRW-0001", revision:29}`）。本轮只做这一张图：修 findings、迁 `@7`、
重钉上游、干跑、自评审、写评审记录。**注册不归你**（督导在真账本上跑 `drawing check --stage full`）。
不 Git，不调 `ask_user_question`（无人值守；卡住写 `blocked.md` 停下）。

## 事实

- `drawings/DRW-0001.md` 现在是 **rev28**、`codist/drawing@6`、钉 PRD **rev17**
  （`fbf195483a3acf31a07f2e26c83204926a7fa480eea503932d7ba02649b1c447`）、
  ARCH **rev3**（`42e3bd4fedbabed54f88930ecc1fb9856e445ee4866349c7a27f9e3fa9d3eeab`）。
  M1 已收口（`milestone.closed` seq159），本轮是收口后修复，操作员 2026-11-16 裁决 A① 授权逐条修。
- 补审记录 `reviews/DRW-0001.rev28.review.json`（`codist/review@2`，结论 **fail**，P1×4 / P2×2）：
  - **F-01（P1）** `tasks[0].traces.req_refs`：T01 的交付物 D-17 声明 REQ-48，但 T01 的 `traces` 里没有 REQ-48。
    要么把 REQ-48 补进 T01 traces 并确认 T01 真有步骤证明它，要么把 D-17 挪到真正实现它的任务。**以实际交付为准**。
  - **F-02（P1）** `:1955` X-04 断言「只有 new file mode 的空新文件被判新增并放行」，但它绑的 C-07
    （`py -m unittest tests.test_scope_drift tests.test_scope_drift_rev22`）**以拒绝为通过条件**：
    断言与证据不是同一件事。先跑、先读这两个测试模块，按 PRD D-01/D-04 的口径定谁对：
    行为该放行的，补一条**真断言**的放行用例（可以新增测试方法，**不许删/改弱**既有断言）；
    行为确实该拒绝的，就改 X-04 的断言与正文，逐条写清依据。两条都要在 report 里给出命令与输出。
  - **F-03（P1）** `:2593` C-17：`scope_drift` 那条收据允许两条已知历史越界（白名单），
    不能证明 X-10 要求的「逐条零越界」。改成能证明零越界的命令（干净夹具/指定提交清单上零命中），
    断言的粒度必须与命令一致：命令证不了的就别写在断言里。
  - **F-04（P1）** `:2599` C-19：断言接受 validator 角色写的 `capability.denied`，而 REQ-03 要求
    **发起角色**的 actor 留痕。收紧到「必须是发起角色（T03 的能力主体）」并补一条 validator 冒充必须被拒的负例。
  - **F-05（P2）** `architecture.modules` 里 `plan_model` / `scope_drift` / `milestones` 的 `layer`
    与 **ARCH rev19** 不同，影响层依赖一致性。以 ARCH rev19 的模块表为准逐条改正（含 `may_depend_on`/`must_not_depend_on` 相关层名）。
  - **F-06（P2）** `:138` 正文说 `plan --check` 与写者共用同一把锁、持锁退 4；ARCH rev19 已改成
    **读侧不加锁**。先用代码与本机真跑确认 `plan --check` 现在的实际行为，再让图纸正文、X-09/D-05、
    相关步骤的 `expect_exit` 与 ARCH 对齐。若**代码与 ARCH 相反**：不许改 ARCH，按代码写图纸并把这条矛盾
    写进 `report.md` 请督导裁；若代码也与 ARCH 一致而只是图纸旧了，直接改图纸。

- **`@7` 是首次注册新 revision 的硬门槛**（`MIN_REGISTERABLE_SCHEMA = 7`）。督导已在临时副本
  （`%TEMP%\codist-drw01-probe`，含 `.git`，可整个删掉重拷）里探过一次（只把 `schema` 改 `@7`、
  `revision` 改 29，其余不动），`check --stage list` 列出 **355 条**，这就是迁 `@7` 的完整工作量：

  | 数量 | 码 | 要做的事 |
  |---:|---|---|
  | 234 | `E_STEP_INTENT` | 78 个步骤，每步都要 `do`（这一步做什么，一句话）、`intent`（`red`/`green`）、`expect`（做完能观察到什么） |
  | 47 | `E_DELIVERABLE_INDEX` | 每个交付物补 `produces`（真实产物路径/符号）或 `infrastructure{owner,reason}`；`owner` 取 ARCH 里该路径所属模块 |
  | 31 | `E_CREATED_COVERAGE` | 步骤引用的 `tests/xxx.py` 在树里存在，但没有被本图的交付物 `name`（含 `/` 的路径）或模块 `path_prefix` 覆盖。**不要改命令**：把这些文件如实登记成交付物（它们确实是 M1 的产物） |
  | 25 | `E_WIRING_NO_NEGATIVE_CODE` | 每条 wiring 的 `negative` 补 `error_code`：这条负例证明哪个拒绝码 |
  | 6 | `E_STEP_RED_NOT_TEST` | `intent: red` 的步骤，`expect` 必须点名断言（`AssertionError` / `assert` / `self.assert` / `test_*` 方法名之一），只写退出码不算证明 |
  | 6 | `W_WIRING_NEGATIVE_REUSED` | 两条不同 `to` 的 wiring 复用了同一条 `negative.cmd`：换一条能区分两者的输入，或在 `negative_case` 里写「同一条命令」/shared-by-design 说明为什么这一条能同时证明两条边 |
  | 2 | `E_TRIGGER_UNKNOWN` | `tasks[1].touches[1]`、`tasks[6].touches[1]` 是 `"recovery"`：`touches` 只收闭集词，模块名不是触发器；删掉或换成闭集里的词 |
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

  绿灯步骤的 `expect` 要点名测试类/方法与被覆盖的 `AC-xxx/cN`（本图走 `AC-xxx` 也行，以 PRD 现有编号为准）。

## 要做的事

1. **读全**：`drawings/DRW-0001.md`（3055 行，逐块读完）、`reviews/DRW-0001.rev28.review.json`、
   `arch/ARCH-0001.md` 的模块表与层表（rev19）、`prd/PRD-0001.md` 里本图 `scope` 的 10 条 REQ 与 11 条 AC
   （重点 REQ-03/48/50/51/54/55、D-01/D-04、AC-05/63/64/66/67/70/71）、`docs/MILESTONES.draft.md` 的 M1 段。
2. **修 6 条 findings**（逐条真修；不许改测试/删断言，除非 F-02 明确要求补正例）。
3. **迁 `@7`**：按上表把 355 条清零；`schema` 改 `codist/drawing@7`、`revision` 改 29、
   `prd.rev/hash` 与 `architecture.arch.revision/hash` 重钉；任务、步骤、traces、AC、scope
   逐字保留（除 findings 与真跑暴露的旧命令外）。`confirmation` 按：

   ```json
   "confirmation": {"by": "supervisor", "at": "<本稿写盘时刻 +08:00>",
     "capability_ref": "operator@2026-11-17T19:20+08:00:A1-continue-DRW-0001#milestone-override",
     "drawing_hash": "<重算值>"}
   ```

   重算：`py -c "from codist.drawing import read_document; from codist.drawing_schema import drawing_hash; b,_=read_document('drawings/DRW-0001.md'); print(drawing_hash(b))"`。
4. **真干跑**：`dispatch/DRW-0001/dry-run.md` 追加 `## rev29 干跑` 一节：逐任务、逐步骤记
   `cmd`/`exit`/输出摘要；**每一步都要真跑**（78 步里若某条旧命令已失效/测试模块已合并，
   先定位当前等价命令，改图纸并在此记录映射；不许留「待定/未决」）；结尾必须出现 `rev29` 与
   `drawing_hash` 前 8 位，`confirmation.at` 必须晚于该文件 mtime。
5. **自评审**：写 `dispatch/A1-DRW-0001/review-task-r1.md`（只读口径：6 条 findings 是否真修、
   `@7` 迁移是否只动该动的、证据能否复跑、有没有顺手改别的）→ 用
   `codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort=high -s read-only -C F:\codist -o dispatch/A1-DRW-0001/codex-r1.md -`（提示从 stdin）；
   有 P0/P1/P2 就修完再复审，**收敛到 0 finding**
   （允许 `pass-with-notes`，notes 必须是非阻断说明）。**评审者不跑测试套件**。
6. **写评审记录** `reviews/DRW-0001.rev29.review.json`：`codist/review@2`、`type:"drawing"`、
   `mode:"delta"`、`stage` 由 `py -m codist.review check` 算出后填、`artifact.sha256` = rev29
   `drawings/DRW-0001.md` **文件字节** sha256、`bytes_len` 同理、`pins` = 块里的 prd/arch pin、
   `coverage` = 全部 traces 的 REQ/AC + 7 个 task id、`exits` 记真实 codex 调用、`conclusion` pass/pass-with-notes。
   然后跑 `py -m codist.review check --type drawing --root .` 必须过。
7. **自检**：`py -m codist.drawing check --stage list drawings/DRW-0001.md` 必须 pass；
   再把整仓（含 `.git`）拷到 `%TEMP%` 副本里跑一次 `--stage full`，验证注册门能过（**真仓库不许跑 full**）；
   最后跑全量套件 `py -m unittest discover -s tests -t .`（约 8–10 分钟，退出 0）。

## 硬规矩

1. **只在范围内工作**：可写 `drawings/DRW-0001.md`、`dispatch/DRW-0001/dry-run.md`（只追加）、
   `dispatch/A1-DRW-0001/**`、`reviews/DRW-0001.rev29.review.json`。
   不碰其它图纸、`prd/`、`arch/`、`ledger/`、`reviews/REVIEW-DEBT.json`、`reviews/P2-DEBT.json`；
   `dispatch/DRW-0019/T03/run/*` 是别人的未跟踪文件，别删别改。
2. **不注册、不写账本、不 Git**：`--stage full` 只在 `%TEMP%` 副本里跑；任何 `git` 写命令（checkout/restore/stash/clean/reset/commit）一律禁止。
3. **不许把 red 改 green、不许删断言/删 case/删交付物**；findings 的修法要能由命令推出。
4. **报告只能在评审落盘后写**；`gates.log` 只许工具追加。
5. 若发现必须改 ARCH/PRD 才能修 → 写 `blocked.md` 停下（那是架构/需求变更，督导裁）。

## 证据（落 `dispatch/A1-DRW-0001/run/`）

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
py -m codist.drawing check --stage list drawings/DRW-0001.md   > run\01-check-list.out 2>&1
py -m codist.review check --type drawing --root .              > run\02-review-check.out 2>&1
py -m unittest discover -s tests -t .                          > run\03-unittest-all.out 2>&1
rem 副本里的 --stage full 落 run\04-full-copy.out（含退出码）
rem 干跑逐命令输出落 run\dryrun\*.out
```

## 回执

`report.md`（`STATUS: done`）+ `receipt.md`：6 条 findings 的逐条处置（改了哪行、命令怎么证）、
`@7` 迁移的 355 条清零过程与分类计数、重钉后的 pin 值、rev29 的 `drawing_hash` 与 md sha256/bytelen、
干跑步骤数与缺口处置、评审轮数与最终 findings 计数、全量测试计数、明确「没注册 / 没 Git / 没碰账本」。
