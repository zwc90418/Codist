# A①-12（最后一张）：重开 DRW-0015（M5）→ rev3 修 2 P1 + 1 P2，并补到 `codist/drawing@7`

你是本仓施工 worker。督导已写好解冻授权（`operator.override`，账本 **seq275**，
`scope={drawing_id:"DRW-0015", revision:3}`）。本轮只做这一张图：修 findings、迁 `@7`、重钉上游、
干跑、自评审、写评审记录。**注册不归你**（督导在真账本上跑 `drawing check --stage full`）。
不 Git（`git show`/`git diff` 只读可以），不调 `ask_user_question`（无人值守；卡住写 `blocked.md`）。

## 事实

- `drawings/DRW-0015.md` 现在是 **rev2**、`codist/drawing@6`、钉 PRD **rev22**、ARCH **rev8**，
  M5（已收口），8 个任务（T01–T08）、38 个步骤、15 条 wiring、7 个入口。
- 补审记录 `reviews/DRW-0015.rev2.review.json`（`codist/review@2`，结论 **fail**，3 条）：

  | # | 级别 | 位置 | 问题 |
  |---|---|---|---|
  | F1 | P1 | `tasks[0]`（L756） | T01 遗漏「路由不一致就拒收」的要求（只在别处提了一句） |
  | F2 | P1 | L1877 | 把「影响记录必须声明无映射」缩成了候选命令的打印文案（没有真判据） |
  | F3 | P2 | `tests/test_impact_prd_no_mapping.py:81` | T07/C-03 的测试没有使用图纸创建的两版 PRD 夹具 |

- **F3 需要改一个测试文件**，这是本轮**唯一的例外写权**：`tests/test_impact_prd_no_mapping.py`
  （只许**加强**：真的用上那两版 PRD 夹具、断言落在行为上；不许弱化/删除任何既有断言，
  不许改期望值迁就实现）。改完跑 `py -m unittest discover -s tests -p "test_impact_prd_no_mapping.py" -t .`。
  其它 `tests/**`、`src/**` 一律不许动。

- **`@7` 是首次注册新 revision 的硬门槛**。督导探针（`schema`→`@7`、顶层 `revision`→3）报 **176 条**：
  `E_STEP_INTENT` 114（38 步 ×3）、`E_DELIVERABLE_INDEX` 39、`E_WIRING_NO_NEGATIVE_CODE` 15、
  `W_WIRING_NEGATIVE_REUSED` 5、`E_PRD_HASH_MISMATCH`、`E_ARCH_STALE`、`E_PLACEHOLDER_MISSING`。
  探针原文在 `dispatch/A1-DRW-0015/probe-rev3.json`。分批次（每批 ≤~40 条）清零：

  ```
  py -m codist.drawing check --stage list --json drawings/DRW-0015.md > dispatch\A1-DRW-0015\run\probe-N.json 2>&1
  ```

- 必须补的上游 pin：

  | 字段 | 值 |
  |---|---|
  | `prd.rev` / `prd.hash` | 33 / `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5` |
  | `architecture.arch` | `{"arch_id":"ARCH-0001","revision":19,"hash":"9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d"}` |

- ARCH rev19 机器块的层依赖是**权威**（正文允许 service→io 那句是已登记的 ARCH rev20 待办）：

  ```
  domain → []
  service → [domain]
  io → [domain]
  cli → [service, domain, io]
  adapter → [io, domain]
  agent → [cli, service]
  ```

  `layers`/`modules` 按 ARCH rev19 模块表对齐，**不许改 ARCH**；某条边无法合法表达就写 `blocked.md`。

- `@7` 步骤标准形状（`action`/`run` 保留，补三件套）：

  ```json
  {"n": 1,
   "do": "先写红：路由不一致还没有拒收判据",
   "intent": "red",
   "expect": "修前 red：AssertionError: test_route_mismatch 期待不一致被拒，路由判定尚未实现，AC-…；同命令的修后绿灯见 C-02",
   "action": "先写红：路由不一致还没有拒收判据",
   "run": {"id": "C-01", "cmd": "{python} -m unittest tests.test_impact_prd_no_mapping", "expect_exit": 1}}
  ```

  `intent: red` 的 `expect` 必须点名断言（`AssertionError`/`assert`/`self.assert`/`test_*`）。

- wiring 的 `negative` 标准形状（15 条每条都要 `error_code`）：

  ```json
  "negative": {"cmd": "{python} -m codist.impact check --bogus", "expect_exit": 2,
               "error_code": "E_USAGE"}
  ```

  `error_code` 取 `src/codist/code_registry.py` 的 `KNOWN_REJECT_CODES` 里**已登记**的码；
  真实码没登记就写进 `negative_case` 并在报告里列出，**不要伪造**。`--bogus` 只许用于
  `entrypoint:EP-*` 入口边；内部边必须用**行为负例**。5 组 `W_WIRING_NEGATIVE_REUSED`
  要么换能区分的输入，要么在 `negative_case` 写 `shared-by-design` 并给理由。

## 要做的事

1. **读全**：`drawings/DRW-0015.md`、`reviews/DRW-0015.rev2.review.json`、`arch/ARCH-0001.md` 的层表/模块表、
   `prd/PRD-0001.md` 里本图 `scope` 的 REQ/AC（REQ-103、REQ-32 与路由/影响面那几条）、
   `src/codist/{impact,scope_drift,drawing,verification}.py`、`tests/test_impact_prd_no_mapping.py`。
2. **修 3 条 findings**（F1 补真判据；F2 把「无映射必须声明」做成可判的收据/断言；F3 按上面例外写权改那一个测试）。
3. **迁 `@7` 并分批清零**：`schema` → `codist/drawing@7`、`revision` → 3、补 `architecture.arch`、重钉 PRD。
   `confirmation` 按：

   ```json
   "confirmation": {"by": "supervisor", "at": "<本稿写盘时刻 +08:00>",
     "capability_ref": "operator@2026-11-18T07:55+08:00:A1-continue-DRW-0015#milestone-override",
     "drawing_hash": "<重算值>"}
   ```

   重算：`py -c "from codist.drawing import read_document; from codist.drawing_schema import drawing_hash; b,_=read_document('drawings/DRW-0015.md'); print(drawing_hash(b))"`。
4. **真干跑**：`dispatch/DRW-0015/dry-run.md` 追加 `## rev3 干跑`：逐任务逐步骤记 `cmd`/`exit`/输出摘要，
   **38 步全跑**；旧命令失效就换当前等价命令并记录映射；缺口按 `G-1..G-n` 编号逐条处置
   （处置行不许出现「未决/待办/TODO/open」），文件里必须出现 `rev3` 或 `drawing_hash` 前 8 位。
5. **自评审**：写 `dispatch/A1-DRW-0015/review-task-r1.md` → `codex exec --skip-git-repo-check
   -m gpt-6-astra -c model_reasoning_effort=high -s read-only -C F:\codist
   -o dispatch/A1-DRW-0015/codex-r1.md -`；修到 **0 finding**（允许 `pass-with-notes`）；每轮留档。
   评审者不跑测试套件。**评审提示里要点名 F1/F2/F3 的修法**，别只写"请评审"。
6. **写评审记录** `reviews/DRW-0015.rev3.review.json`（`codist/review@2`、`type:"drawing"`、`mode:"delta"`、
   `stage` 由 `py -m codist.review check` 算出、`artifact.sha256`/`bytes_len` = md 字节、
   `pins` = prd rev33 + arch rev19、`coverage` = 全部 traces + 全部 task id、`exits` 记真实调用、
   `conclusion` pass 或 pass-with-notes），然后 `py -m codist.review check --type drawing --root .` 过。
   **记录一旦落盘，图纸与干跑记录不许再改一个字节。**
7. **自检**：`check --stage list` 0 finding；整仓拷到 `%TEMP%` 副本跑 `--stage full`（**真仓库不许跑**）；
   目标模块 + `tests.test_impact_prd_no_mapping` 退出 0（全量套件由督导在注册后跑）。

## 硬规矩

1. 只可写 `drawings/DRW-0015.md`、`dispatch/DRW-0015/dry-run.md`、`dispatch/A1-DRW-0015/**`、
   `reviews/DRW-0015.rev3.review.json`、以及**唯一例外** `tests/test_impact_prd_no_mapping.py`；
   不碰其它图纸、`prd/`、`arch/`、`ledger/`、债务 JSON、`docs/PROGRESS.md`、别的 `tests/**`、`src/**`、
   别人的未跟踪文件。
2. 不注册、不写账本、不 Git 写；`--stage full` 只在 `%TEMP%` 副本。
3. 不许把 red 改 green、不许删断言/删 case/删交付物/删 wiring 边。
4. 报告只在评审落盘后写；`gates.log` 只许工具追加。
5. 若必须改 ARCH/PRD/其它 src 才能修 → 写 `blocked.md` 停下。

## 证据（`dispatch/A1-DRW-0015/run/`）

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
py -m codist.drawing check --stage list drawings/DRW-0015.md   > run\01-check-list.out 2>&1
py -m codist.review check --type drawing --root .              > run\02-review-check.out 2>&1
py -m unittest discover -s tests -p "test_impact_prd_no_mapping.py" -t . > run\05-impact-test.out 2>&1
rem 副本 --stage full 落 run\04-full-copy.out；干跑逐命令落 run\dryrun\*.out
```

## 回执

`report.md`（`STATUS: done`）+ `receipt.md`：3 条 findings 逐条处置（F3 改了什么断言）、
`@7` 各批 finding 的清零过程与计数、重钉 pin、`drawing_hash` 与 md sha256/bytelen、
干跑步数与缺口处置数、评审轮数与最终计数、没登记的拒绝码清单、明确「没注册 / 没 Git / 没碰账本」。
