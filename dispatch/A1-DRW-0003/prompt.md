# A①-6：重开 DRW-0003（M2）→ rev17 修 4 P1 + 4 P2，并迁到 `codist/drawing@7`

你是本仓施工 worker。督导已经为这张图写好解冻授权（`operator.override`，账本 **seq259**，
`scope={drawing_id:"DRW-0003", revision:17}`）。本轮只做这一张图：修 findings、迁 `@7`、
重钉上游、干跑、自评审、写评审记录。**注册不归你**（督导在真账本上跑 `drawing check --stage full`）。
不 Git，不调 `ask_user_question`（无人值守；卡住写 `blocked.md` 停下）。

## 事实

- `drawings/DRW-0003.md` 现在是 **rev16**、`codist/drawing@6`、钉 PRD **rev17**、ARCH **rev3**。
  M2 已收口（`milestone.closed` seq160），本轮是收口后修复，操作员 2026-11-16 裁决 A① 授权逐条修。
- 补审记录 `reviews/DRW-0003.rev16.review.json`（`codist/review@2`，结论 **fail**，P1×4 / P2×4）：
  - **F-01（P1）** `:426` W-07 引用**不存在**的 `tests.test_closure_event`，预期成功会假红。
    先在树里找到真正覆盖该行为的测试模块（`ls tests`、`grep -r "closure" tests`），把命令改成能真跑过的那个。
  - **F-02（P1）** `:890` T03 用**码表**测试证明「收口拒绝会输出码并给 fix」，实际没覆盖该行为，会假绿。
    改成真跑出一个拒绝、并断言 stderr 首行含指定 `E_*` 码与 `fix` 文案的步骤（可在既有测试里补一条真断言用例，
    不许删/改弱既有断言）。
  - **F-03（P1）** `:1372` T07「全量回归」判据只跑一个测试模块，证明不了 1000+ 用例全绿。
    改成 `{python} -m unittest discover -s tests -t .` 并断言退出 0。
  - **F-04（P1）** `:1326` T07 缺「本仓账本前后比较」：合法多追加一条事件仍能通过链校验。
    补一条步骤：记录账本事件条数/链尾哈希前后相同（或比较 `ledger verify --full` 前后），断言未被改动。
  - **F-05（P2）** `:3` 页首仍声称另收 REQ-73/AC-92，与正文修订说明及机器 `scope` 不一致。改成与 `scope` 一致。
  - **F-06（P2）** `:563` T01「禁止事件类型字面量」表述过宽，与自身事件契约矛盾。收窄到实际约束。
  - **F-07（P2）** `:398` W-05 用**参数错误**负例验证**业务缺口**拒绝，场景与退出码对不上。换成真实业务缺口输入。
  - **F-08（P2）** `architecture.modules` 里 `closure`、`drawing`、`checklist`、`prd_revision` 的 `layer`
    与 ARCH rev19 不一致，以 ARCH 模块表为准改正。

- **`@7` 是首次注册新 revision 的硬门槛**（`MIN_REGISTERABLE_SCHEMA = 7`）。督导探针（临时副本，只改
  `schema` 为 `@7`、`revision` 为 17）列出 **112 条**：

  | 数量 | 码 | 要做的事 |
  |---:|---|---|
  | 69 | `E_STEP_INTENT` | 23 个步骤，每步补 `do` / `intent`(red\|green) / `expect` |
  | 18 | `E_DELIVERABLE_INDEX` | 每个交付物补 `produces` 或 `infrastructure{owner,reason}` |
  | 13 | `E_WIRING_NO_NEGATIVE_CODE` | 每条 wiring 的 `negative` 补 `error_code` |
  | 7 | `E_CREATED_COVERAGE` | 引用的 `tests/*.py` 要由本图交付物 `name`（含 `/` 的路径）或模块 `path_prefix` 覆盖：如实登记成交付物，不改命令 |
  | 1 | `E_WIRING_UNREACHABLE` | 有入口没有出边：补一条真实 wiring（带 negative + error_code），或说明它为何不是入口 |
  | 1 | `W_WIRING_NEGATIVE_REUSED` | 两条不同 `to` 复用同一条 `negative.cmd`：换输入，或写 shared-by-design 说明 |
  | 1 | `E_PRD_HASH_MISMATCH` | 重钉 PRD **rev33**（`133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5`） |
  | 1 | `E_ARCH_STALE` | 重钉 ARCH **rev19**（`9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d`） |
  | 1 | `E_PLACEHOLDER_MISSING` | 评审记录落地后消失 |

  `@7` 步骤的标准形状（`do`/`intent`/`expect` 在前，`action`/`run` 保留）：

  ```json
  {"n": 1,
   "do": "先写红：review 入口的 type 闭集与只读约束还没有实现",
   "intent": "red",
   "expect": "修前 red：AssertionError: test_c1 期待 custom 被拒，review#main 尚未实现，AC-152/c1；同命令的修后绿灯见 C-04",
   "action": "先写红：review 入口的 type 闭集与只读约束还没有实现",
   "run": {"id": "C-01", "cmd": "{python} -m unittest tests.review.main.probe", "expect_exit": 1}}
  ```

  `intent: red` 的 `expect` 必须点名断言（`AssertionError`/`assert`/`self.assert`/`test_*` 方法名）。

## 要做的事

1. **读全**：`drawings/DRW-0003.md`、`reviews/DRW-0003.rev16.review.json`、`arch/ARCH-0001.md` 的模块表、
   `prd/PRD-0001.md` 里本图 `scope` 的 REQ/AC、`docs/MILESTONES.draft.md` 的 M2 段。
2. **修 8 条 findings**（逐条真修；补测试可以，删/改弱断言不行）。
3. **迁 `@7`**：清零 112 条；`schema` → `codist/drawing@7`、`revision` → 17；重钉 pin；`confirmation` 按：

   ```json
   "confirmation": {"by": "supervisor", "at": "<本稿写盘时刻 +08:00>",
     "capability_ref": "operator@2026-11-17T19:30+08:00:A1-continue-DRW-0003#milestone-override",
     "drawing_hash": "<重算值>"}
   ```

   重算：`py -c "from codist.drawing import read_document; from codist.drawing_schema import drawing_hash; b,_=read_document('drawings/DRW-0003.md'); print(drawing_hash(b))"`。
4. **真干跑**：`dispatch/DRW-0003/dry-run.md` 追加 `## rev17 干跑`：逐任务逐步骤记 `cmd`/`exit`/输出摘要，
   23 步全跑；旧命令失效就换当前等价命令并记录映射；结尾出现 `rev17` 与 `drawing_hash` 前 8 位，
   `confirmation.at` 晚于该文件 mtime。
5. **自评审**：`dispatch/A1-DRW-0003/review-task-r1.md` → `codex exec --skip-git-repo-check -m gpt-6-astra
   -c model_reasoning_effort=high -s read-only -C F:\codist -o dispatch/A1-DRW-0003/codex-r1.md -`（stdin 传提示）；
   修到 **0 finding**（允许 `pass-with-notes`，notes 非阻断）。评审者不跑测试套件。
6. **写评审记录** `reviews/DRW-0003.rev17.review.json`（`codist/review@2`、`type:"drawing"`、`mode:"delta"`、
   `stage` 由 `py -m codist.review check` 算出、`artifact.sha256`/`bytes_len` = md 文件字节、
   `pins` = prd rev33 + arch rev19、`coverage` = 全部 traces + 全部 task id、`exits` 记真实调用、
   `conclusion` pass/pass-with-notes），然后 `py -m codist.review check --type drawing --root .` 过。
7. **自检**：`py -m codist.drawing check --stage list drawings/DRW-0003.md` pass；整仓（含 `.git`）
   拷到 `%TEMP%` 副本跑 `--stage full` 验证注册门（**真仓库不许跑 full**）；全量套件退出 0。

## 硬规矩

1. 只可写 `drawings/DRW-0003.md`、`dispatch/DRW-0003/dry-run.md`（只追加）、`dispatch/A1-DRW-0003/**`、
   `reviews/DRW-0003.rev17.review.json`；不碰其它图纸、`prd/`、`arch/`、`ledger/`、债务 JSON、别人的未跟踪文件。
2. 不注册、不写账本、不 Git（任何 git 写命令禁止）；`--stage full` 只在 `%TEMP%` 副本。
3. 不许把 red 改 green、不许删断言/删 case/删交付物。
4. 报告只在评审落盘后写；`gates.log` 只许工具追加。
5. 若必须改 ARCH/PRD 才能修 → 写 `blocked.md` 停下。

## 证据（`dispatch/A1-DRW-0003/run/`）

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
py -m codist.drawing check --stage list drawings/DRW-0003.md   > run\01-check-list.out 2>&1
py -m codist.review check --type drawing --root .              > run\02-review-check.out 2>&1
py -m unittest discover -s tests -t .                          > run\03-unittest-all.out 2>&1
rem 副本 --stage full 落 run\04-full-copy.out；干跑逐命令落 run\dryrun\*.out
```

## 回执

`report.md`（`STATUS: done`）+ `receipt.md`：8 条 findings 逐条处置、112 条清零过程、
重钉 pin、`drawing_hash` 与 md sha256/bytelen、干跑步数与缺口、评审轮数与最终计数、全量测试计数、
明确「没注册 / 没 Git / 没碰账本」。
