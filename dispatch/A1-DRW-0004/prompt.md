# A①-7：重开 DRW-0004（M2）→ rev6 修 4 P1 + 1 P2，并补到 `codist/drawing@7`

你是本仓施工 worker。督导已经为这张图写好解冻授权（`operator.override`，账本 **seq265**，
`scope={drawing_id:"DRW-0004", revision:6}`）。本轮只做这一张图：修 findings、迁 `@7`、
重钉上游、干跑、自评审、写评审记录。**注册不归你**（督导在真账本上跑 `drawing check --stage full`）。
不 Git，不调 `ask_user_question`（无人值守；卡住写 `blocked.md` 停下）。

## 事实

- `drawings/DRW-0004.md` 现在是 **rev5**、`codist/drawing@5`、钉 PRD **rev17**，**没有 `architecture.arch`
  这段上游 pin**（`@5` 时代还没有 ARCH 钉）。M2 已收口（`milestone.closed` seq160），本轮是收口后修复，
  操作员 2026-11-16 裁决 A① 授权逐条修。
- 补审记录 `reviews/DRW-0004.rev5.review.json`（`codist/review@2`，结论 **fail**，P1×4 / P2×1）：
  - **F-01（P1）** `architecture.wiring`：多条接线的 `negative` 命令**预期退出码错误或互斥**，
    参数解析拒绝被误当成接线证据。逐条核对每个 `negative` 的真实退出码与「它证明哪条边」，
    让命令、`expect_exit`、`error_code` 三者一致。
  - **F-02（P1）** `tasks[0].steps[1]`：AC-92 指定的测试没验证「移交、属主变化、收口后拒派工」三条行为，
    关键行为失效仍可能通过。补真断言（可以加测试方法，不许删/改弱既有断言）。
  - **F-03（P1）** `tasks[2].expected[0]`：AC-94 只检查「缺输入时首行正则」，没验 `expect_code`、退出码、
    半账本场景，存在假绿。补齐这三个维度的断言。
  - **F-04（P1）** `tasks[3].traces`：T05 引用 AC-55，但任务与收据产出物缺对应 REQ-39 的回指。按真实交付补。
  - **F-05（P2）** `architecture.modules` 里 `plan_model`、`drawing`、`milestones` 的 `layer` 与 ARCH rev19
    不同（历史漂移）。以 ARCH rev19 的模块表为准改正。
- **`@7` 是首次注册新 revision 的硬门槛**。督导探针（只把 `schema` 改 `@7`、`revision` 改 6）当前只报
  **1 条 `E_FIELD_MISSING`（缺 `/architecture/arch`）**——这是**结构门先短路**，补上 arch 后会继续冒出下一批
  （预计与 DRW-0003 同量级：`do`/`intent`/`expect`、`produces`/`infrastructure`、wiring `negative.error_code`、
  `E_CREATED_COVERAGE`、`E_WIRING_UNREACHABLE`、干跑、pin）。**做法是迭代**：

  ```bat
  py -m codist.drawing check --stage list --json drawings/DRW-0004.md > run\probe-N.json 2>&1
  rem 修完再跑，直到 0 finding
  ```

- 必须补的上游 pin：

  | 字段 | 值 |
  |---|---|
  | `prd.rev` / `prd.hash` | 33 / `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5` |
  | `architecture.arch` | `{"arch_id":"ARCH-0001","revision":19,"hash":"9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d"}` |

- `@7` 步骤的标准形状（`do`/`intent`/`expect` 在前，`action`/`run` 保留）：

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

1. **读全**：`drawings/DRW-0004.md`、`reviews/DRW-0004.rev5.review.json`、`arch/ARCH-0001.md` 的模块表与层表、
   `prd/PRD-0001.md` 里本图 `scope` 的 REQ-39/73/74/75 与 AC-55/92/93/94、`docs/MILESTONES.draft.md` 的 M2 段。
2. **修 5 条 findings**（逐条真修；补测试可以，删/改弱断言不行）。
3. **迁 `@7` 并迭代清零**：`schema` → `codist/drawing@7`、`revision` → 6、补 `architecture.arch`、重钉 PRD；
   然后按探针逐批修（步骤三件套、交付物索引、wiring `negative.error_code`、`created` 覆盖、不可达入口、
   `W_WIRING_NEGATIVE_REUSED`），直到 `check --stage list` 0 finding。`confirmation` 按：

   ```json
   "confirmation": {"by": "supervisor", "at": "<本稿写盘时刻 +08:00>",
     "capability_ref": "operator@2026-11-18T00:02+08:00:A1-continue-DRW-0004#milestone-override",
     "drawing_hash": "<重算值>"}
   ```

   重算：`py -c "from codist.drawing import read_document; from codist.drawing_schema import drawing_hash; b,_=read_document('drawings/DRW-0004.md'); print(drawing_hash(b))"`。
4. **真干跑**：`dispatch/DRW-0004/dry-run.md` 追加 `## rev6 干跑`：逐任务逐步骤记 `cmd`/`exit`/输出摘要，
   全跑；旧命令失效就换当前等价命令并记录映射；结尾出现 `rev6` 与 `drawing_hash` 前 8 位，
   `confirmation.at` 晚于该文件 mtime。
5. **自评审**：`dispatch/A1-DRW-0004/review-task-r1.md` → `codex exec --skip-git-repo-check -m gpt-6-astra
   -c model_reasoning_effort=high -s read-only -C F:\codist -o dispatch/A1-DRW-0004/codex-r1.md -`（stdin 传提示）；
   修到 **0 finding**（允许 `pass-with-notes`，notes 非阻断）。评审者不跑测试套件。
6. **写评审记录** `reviews/DRW-0004.rev6.review.json`（`codist/review@2`、`type:"drawing"`、`mode:"delta"`、
   `stage` 由 `py -m codist.review check` 算出、`artifact.sha256`/`bytes_len` = md 文件字节、
   `pins` = prd rev33 + arch rev19、`coverage` = 全部 traces + 全部 task id、`exits` 记真实调用、
   `conclusion` pass/pass-with-notes），然后 `py -m codist.review check --type drawing --root .` 过。
7. **自检**：`check --stage list` pass；整仓（含 `.git`）拷到 `%TEMP%` 副本跑 `--stage full` 验证注册门
   （**真仓库不许跑 full**）；全量套件退出 0。

## 硬规矩

1. 只可写 `drawings/DRW-0004.md`、`dispatch/DRW-0004/dry-run.md`（只追加）、`dispatch/A1-DRW-0004/**`、
   `reviews/DRW-0004.rev6.review.json`；不碰其它图纸、`prd/`、`arch/`、`ledger/`、债务 JSON、别人的未跟踪文件。
2. 不注册、不写账本、不 Git（任何 git 写命令禁止）；`--stage full` 只在 `%TEMP%` 副本。
3. 不许把 red 改 green、不许删断言/删 case/删交付物。
4. 报告只在评审落盘后写；`gates.log` 只许工具追加。
5. 若必须改 ARCH/PRD 才能修 → 写 `blocked.md` 停下。

## 证据（`dispatch/A1-DRW-0004/run/`）

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
py -m codist.drawing check --stage list drawings/DRW-0004.md   > run\01-check-list.out 2>&1
py -m codist.review check --type drawing --root .              > run\02-review-check.out 2>&1
py -m unittest discover -s tests -t .                          > run\03-unittest-all.out 2>&1
rem 副本 --stage full 落 run\04-full-copy.out；干跑逐命令落 run\dryrun\*.out
```

## 回执

`report.md`（`STATUS: done`）+ `receipt.md`：5 条 findings 逐条处置、`@7` 各批 finding 的清零过程与计数、
重钉 pin、`drawing_hash` 与 md sha256/bytelen、干跑步数与缺口、评审轮数与最终计数、全量测试计数、
明确「没注册 / 没 Git / 没碰账本」。
