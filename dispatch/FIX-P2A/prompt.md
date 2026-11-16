# P2 清账 A：AC-152 五条验收真落地（含 code 类型）+ 已收口图不再被判 stale

你是本仓施工 worker。本轮只做下面两件事，**不碰** `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`，
不改任何已注册产物，不 Git，不调 `ask_user_question`（无人值守，问不到人；卡住就写 `blocked.md`）。

## 事实（都可复核）

1. `prd/PRD-0001.md` 的 AC-152 逐字要求：
   「c1 type=custom 报不支持并非零退出；c2 五个合法 type 都能进入检查；c3 评审过程写入制品被拒；
   c4 skill 里的子命令都真实存在；c5 code 类型走同一报告契约（@2）。」
   五条的 `verify.cmd` 都是 `{python} -m unittest tests.test_worker_contract.ReviewEntry.test_c1`…`test_c5`。
2. **`tests/test_worker_contract.py` 不存在**：现在跑这五条命令都是 `ModuleNotFoundError`（非零退出）。
   真实的 `class ReviewEntry` 在 `tests/test_m6_review.py:63`，不是 AC-152 指的那个模块。
3. `src/codist/review_schema.py:43` `TYPES = ("prd", "arch", "milestones", "drawing")`（四类）；
   `ARTIFACT_KINDS` 也只有 `prd/arch/drawing/milestones`；`check_type("code")` 现在拒绝。
   `custom` 是「只留字段位、运行时明确拒绝」，这条不许放宽。
4. `py -m codist.prd_revision scan --root .` 现在 exit 2，报 6 条 `E_PRD_HASH_MISMATCH`：
   DRW-0001（rev17）、DRW-0002（rev17）、DRW-0011（rev17）、DRW-0015（rev22）、
   DRW-0016（rev31）、DRW-0019（rev31）。这 6 张图**都已收口**（账本里有对应 `drawing.closed`），
   REQ-37 明确历史 pin 原样有效，A5 D4 又不许重开旧图 —— 缺的是「已收口图不追溯」的机器出口。
5. `drawings/DRW-0002.md` 的 EP-02 `e2e` 写的是 `{python} -m codist.prd_revision scan --root .`
   `expect_exit: 0`；修好第 4 条后它自然回到 0。

## 要做的事

### A. 把 `code` 变成第五个合法评审类型

- `review_schema.TYPES` 加入 `code`（顺序：prd/arch/milestones/drawing/code），`TYPE_CHOICES` 同步
  （仍保留 `custom` 占位），`ARTIFACT_KINDS` 加入 `code`。
- `code` 类型必须走**同一份** `codist/review@2` 报告契约：`check_type("code")` 放行，
  `review check` / `review run` 用 `--type code` 时按 @2 校验；缺轴、缺 coverage、缺 pins 一样拒。
- 搜索全仓所有「四个 type / type 闭集」的文案与断言（`src/`、`tests/`、`docs/`、`skills/`），
  按五类更新；不许为了让旧断言过而把 TYPES 又改回去。
- 若某处 API 按类型分派（如 artifact 绑定、pins 取值）对 `code` 没有定义，给出**最小且写清语义**的
  实现（`code` 的 artifact 是代码评审对象，不引入新注册表），并在报告里说明取舍。

### B. 新建 `tests/test_worker_contract.py::ReviewEntry`，逐条实现 AC-152 的 c1–c5

- 类名必须是 `ReviewEntry`，方法必须是 `test_c1`…`test_c5`（AC 的 `verify.cmd` 直接点名）。
- 必须是**真测试**：调用真实 API / 真实 CLI 入口（`review_schema.check_type`、
  `review_schema.check_write_target`、`codist.review` 的 main、`skills` 清单读取等），
  不许写空断言、不许 `assertTrue(True)`、不许只测 mock。
- c1：`custom` 被明确拒绝且非零退出（有「不支持」文案）。
- c2：五个合法 type 都能进入检查（至少 `check_type` 放行 + `review check` 对最小合法 @2 记录放行）。
- c3：评审过程向 `artifact` 写入被拒（`check_write_target` 返回拒绝码）。
- c4：`skills/codist-flow/SKILL.md` 里列出的 `codist.review` 子命令在真实 CLI 里都存在。
- c5：完整 `@2` 记录 + `type:"code"` 通过；缺 `mode`/`stage`/`coverage` 的 code 记录被拒。
- 旧测试若与新测试重复不怕，但**不许删**旧测试；`tests/test_m6_review.py` 的 `ReviewEntry` 保持原样。

### C. 已收口图不追溯（REQ-37 的机器出口）

- 判据：某图纸 `(id, rev, drawing_hash)` 有对应的 `drawing.closed` 事件，并且它的 `prd` pin
  就是该图注册时的历史 pin → 这条 pin 是**历史事实**，不是「未处置影响面」。
- `prd_revision scan`：这类图不再报 `E_PRD_HASH_MISMATCH`；`--json` 里有独立的
  `historical`（或等价字段）把它们列出来，`gaps`/`stale_drawings` 里不再出现；进程 exit 0。
- **没**收口的图（或收口 hash 对不上）仍然照旧报错、exit 2。
- 三个夹具 `tests/fixtures/prd-revision/{stale,early,unknown}` 的期望退出码不许改；
  `close-bootstrap` 仍是 0。补一条夹具级测试证明「收口图不追溯、未收口图照报」，
  放在 `tests/test_prd_revision.py` 或新文件 `tests/test_prd_revision_closed.py`。

## 硬规矩（违反任何一条本轮作废）

1. **只在范围内工作**：只写 `src/codist/review_schema.py`、`src/codist/review*.py`（需要时）、
   `src/codist/prd_revision.py`、`tests/test_worker_contract.py`、`tests/test_prd_revision*.py`、
   以及需要同步的 `docs/`、`skills/` 文案。不碰 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`；不 Git。
2. **不伪造证据**：不编造命令输出，不手改账本/REGISTRY/图纸机器块，不把没跑的测试写成已跑。
3. **不许把 red 改成 green**：不许删步骤/删 AC case/放宽断言；发现旧断言按四类写死，就说明理由并改成
   五类，不许反过来限制实现。
4. **报告只能在评审产物落盘后写**：`codex-r*.md` 存在且被引用前，状态只能写 `blocked.md`。
   `report.md` 首行 `STATUS: done`，评审轮次与 P0/P1/P2 计数与落盘文件逐条对得上。
5. **`gates.log` 只许工具/命令追加**：人工补记带 `ANNOTATION`、不写精确时刻；旧行不得改写。
6. **不自己关债**：`reviews/P2-DEBT.json` 由督导改，你只交证据。

## 要读的文件

- `AGENTS.md`、`skills/codist-flow/SKILL.md`、`docs/DISPATCH-TEMPLATE.md`。
- `src/codist/review_schema.py`、`src/codist/review.py`、`src/codist/review_store.py`、
  `src/codist/review_checks.py`、`src/codist/prd_revision.py`、`tests/test_m6_review.py`、
  `tests/test_prd_revision.py`。

## 证据（命令 + 退出码 + 原始输出，全部落到 `run/`）

```bat
set PYTHONPATH=src
py -m unittest tests.test_worker_contract.ReviewEntry -v      > run/01-ac152.out 2>&1
py -m unittest tests.test_prd_revision_closed -v              > run/02-stale-exit.out 2>&1
py -m codist.prd_revision scan --root .                       > run/03-scan-real.out 2>&1
py -m unittest discover -s tests -t .                         > run/04-unittest-all.out 2>&1
py -m codist.prd check                                        > run/05-prd-check.out 2>&1
py -m codist.ledger verify --full                             > run/06-ledger.out 2>&1
```

- `run/03-scan-real.out` 必须 exit 0，且 6 张收口图出现在 historical 段、不再出现在 gaps 里。
- `run/04-unittest-all.out`：全量套件 0 failures / 0 errors（除已知的
  `tests.test_t12fix2_write_isolation.MilestoneCheckOnCopyTest.test_m6_check_adds_no_prd_resigned_to_copy_ledger`
  仍可能因**未关的其它 P2 债**红；那一条不许你改，也不许你为了让总数好看而跳过）。
- 每条调用按硬规矩 5 追加到 `run/gates.log`。

## 自评审（必须；评审未落盘不得写 done）

题面写 `dispatch/FIX-P2A/review-task-r1.md`，只读、不跑测试套件：

```bat
Get-Content dispatch/FIX-P2A/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/FIX-P2A/codex-r1.md -
```

P0/P1/P2 修完再复审（`codex-r2.md`），直到 0/0/0；P3 记录。评审只读，不许跑全量套件。

## 回执

`report.md`（`STATUS: done`）+ `receipt.md`：改了哪些文件与行、每条改动对应实现 `file:line`、
AC-152 c1–c5 的实测结果、scan 的 6 张图处置、测试计数（全量 tests/失败数）、评审计数、
明确没碰的目录与「没 Git」。
