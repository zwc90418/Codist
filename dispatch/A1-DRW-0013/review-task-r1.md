# DRW-0013 rev2 自评审（r1，只读）

你是独立评审者，只读。**不要跑测试套件**（`py -m unittest discover -s tests -t .` 会跑很久并写临时副本），
也不要修改任何文件。只读下面列出的文件与命令输出，按五问给结论。

> 执行约束（避免工具循环）：**不要用 node / heredoc / `ConvertFrom-Json` 去解析图纸机器块**；
> 直接用 `Get-Content` / `rg` 读文本即可。机器块字段的位置在本文里都给了 JSON 指针或关键词。
> 只读、不写文件；10 分钟内给结论，不要探索与五问无关的仓库内容。

## 被评对象

- `drawings/DRW-0013.md`：`codist/drawing@7`、`revision=2`、
  `drawing_hash=1b1ff5a6f3b8eee48308b32de17a91a67b432e7f01643c9e3194a1587e3c5a46`（前 8 位 `1b1ff5a6`）、
  文件 sha256=`41fa238d7819288ddd6a7c97eea00150deeb4c26e077c6b491f98f38b6b7a60a`、`92963` 字节。
- 上一版是 rev1（`@6`，`reviews/DRW-0013.rev1.review.json` 判 fail：P1×3 / P2×1，findings F1–F4）。
- 解冻授权：`operator.override` 账本 seq271，
  `operator@2026-11-18T05:35+08:00:A1-continue-DRW-0013#milestone-override`，
  `scope={drawing_id:"DRW-0013", revision:2}`。注册不归本 worker。
- 上游 pin：PRD `PRD-0001` rev33 `133accf1…c29a5`；ARCH `ARCH-0001` rev19 `9377c816…cef2d`。
- 规模：7 任务（T01–T07）、**29 步**、6 入口（EP-01…EP-06）、**20** 条 wiring（原 19 + 新增 W-20）、
  35 个交付物（原 34 + 既有测试 `tests/test_prd_revision.py` 的覆盖项）。
- 机器块结构提示（不用自己解析）：顶层是 `architecture{arch, layers, modules, entrypoints, wiring}`、
  `tasks[]{task_id, declarations, deliverables, steps, expected, traces, ...}`、`prd`、`scope`、
  `schema`、`revision`、`confirmation`。`drawing check --stage list` 已能解析它（当前只剩
  `E_PLACEHOLDER_MISSING`，因为评审记录在评审之后才落盘），所以**不需要**再验证 JSON 可解析。
- rev1 原文快照：`dispatch/A1-DRW-0013/DRW-0013.rev1.md`（可用 `git diff --no-index` 对照）。

## 评审五问（逐条给结论 + 证据）

1. **4 条 findings 是否真修**（不是改措辞绕门）：
   - **F1（T04 越权）**：`tasks[3]` 的 D-08 要改 `src/codist/prd_revision.py`，rev2 在 T04 的
     `declarations.authority_of` 加了 `prd_revision#review_gate`（方向：在 declarations 里正当移交，
     不是把交付物挪到别的模块）。核对：这个符号是否真是 `prd_revision.py` 里由 T04 交付的符号；
     `handover[]` 仍把 `prd_revision` 收归 T02，同图内以各自声明符号为界，是否与正文 §1 的写权口径一致；
     新增的 W-20（`entrypoint:EP-01` → `prd_revision#review_gate`）是否真的消费了该声明，
     且 EP-01 的 `resolution_by:["T04"]` 是否覆盖了链上的外部属主。
   - **F2（缺口 vs 坏输入）**：rev2 把“能力无生产者”改判为**记录与产物集不一致**（输入坏，退 2），
     把“可报告差距”（近重复、原子性候选无结论、差异未按闭集处置、new_req/merge 待兑现）留给
     `review.pending[]` 且退 0；W-13/W-14 改成直接调用 `review_gate_capabilities` /
     `review_record_capabilities` 的测试负例，断言 `E_DELIVERABLE_NO_REQ`；T03/C-01 的
     `tests.test_evaluate` 已覆盖“重复 REQ 进 pending 而 machine 全绿”。核对：这个分类是否与
     `evaluate.py` 的实际分支、REQ-68/80 的原文、`checklist.review_record_capabilities` 一致；
     有没有把“能力缺口”藏掉、有没有删断言/删 case。
   - **F3（独立 PRD 评审）**：T07 D-04 改指 `dispatch/A1-DRW-0013/prd-review.md`，
     绑定被评审的 `PRD-0001` rev17/hash `fbf19548…c1c447`，并写明本轮 pin 是 rev33；
     收据转录独立评审者（`read_prd=false` / `read_first_extraction=false`）对原子性、架构承载、
     中间能力、独立抽取四段的逐条结论，且核对本图 8 REQ/8 AC 在 rev17 与 rev33 上逐字相同。
     核对：收据是否真的覆盖四段；是否把 rev17 的结论冒充 rev33 的 152 REQ；X-07 是否点名该路径。
   - **F4（W-06/W-07 负例不到位）**：W-06 改绑 `tests.test_evaluate.DeterminismTest.
     test_report_is_sorted_json_without_timestamps_or_absolute_paths`（断言 machine.total/passed/
     pass_rate），W-07 改绑 `...test_same_input_twice_is_byte_identical`（断言 report_json 字节）。
     核对：抽掉 `machine_pass_rate` / `report_json` 后这两条负例是否真的会红；证据在
     `dispatch/A1-DRW-0013/run/negatives/W-06.removal-red.out`。
2. **`@7` 迁移是否只动该动的**：29 步的 `do`/`intent`/`expect`、35 个交付物的
   `produces`/`infrastructure`、`tests/test_prd_revision.py` 的既有测试覆盖、20 条 wiring 的
   `error_code`、六层按 ARCH rev19、PRD33/ARCH19 重钉、T04 的符号声明、T07 的收据改指。
   有没有删交付物/断言/AC/步骤/wiring 边、改判定口径或无关文件？
3. **证据能否复跑**：`dispatch/DRW-0013/dry-run.md` 的 `## rev2 干跑`（29 步逐条 cmd/exit/输出摘要 +
   20 条 wiring 负例实测 + G-1…G-8 逐条处置）；`dispatch/A1-DRW-0013/run/dryrun/summary.json`、
   `run/negatives/summary.json`、`run/negatives/W-06.removal-red.out`、`run/prd-scope-equality.out`。
   命令与退出码是否与图纸里的 C-xx / W-xx 对得上？`drawing_hash` 前 8 位 `1b1ff5a6` 是否在记录里？
4. **F1 的方向是否成立且唯一**：如果把 D-08 挪到别的模块（`checklist` / `evaluate`），会不会违反
   ARCH rev19 的层依赖或让 `check_milestone` 无法调用 `review_gate`？为什么“加 declarations”
   是比“改交付物”更小的合法修复？
5. **有没有顺手改别的**：本 worker 只写过 `drawings/DRW-0013.md`、`dispatch/DRW-0013/dry-run.md`、
   `dispatch/A1-DRW-0013/**`、`reviews/DRW-0013.rev2.review.json`（后者在评审后落盘）。
   `src/`、`prd/`、`arch/`、`ledger/`、`tests/`、其它图纸、债务 JSON、`docs/PROGRESS.md`
   一律未改。请只读核对（`run/` 下有 `git status --short` 之外的对照：`run/git-status.out`）。

## 已知事实（不要当 finding，除非你证明它写错了）

1. **代码与测试不在本轮写权内**：F2 的分类以 `src/codist/evaluate.py` 的现有分支为准
   （`_record_findings` 的 findings → `InputError`；`_pending` 只收 new_req/merge/差异未处置等）。
   如果认为“能力无生产者应进 pending”，请指出需要改哪一行并把它写成 finding 的改法；**不要**
   要求本轮改 `src/` 或 `tests/`（硬规矩）。
2. **F3 的 rev17 绑定是刻意的**：`reviews/PRD-0001.rev17.review.json` 是唯一一份真正的独立 PRD 评审；
   rev17→rev33 的 requirements/acceptance 从 90/109 增长到 152/178，本图 scope 的 8 REQ/8 AC
   逐字相同（`run/prd-scope-equality.out`）。收据不声称 rev18+ 新增 REQ 已评审。
3. **29 步全绿是 M3 已收口的事实**：实现与八个测试文件都已落盘，rev2 不伪造红灯；红/绿过程见
   rev1 的施工收据（`dispatch/M3/B1c*/`）与 `dispatch/DRW-0013/dry-run.md` 前半段。
4. **W-06/W-07 是 unittest 型负例**：`expect_exit: 0` 是“测试通过”的正常状态；负例语义是
   “抽掉目标调用后测试变红”，不是“这条命令自己退出 2”。直证见 `W-06.removal-red.out`。
5. **三条复用命令已写明 shared-by-design**：W-02/W-04/W-09 的 `negative_case` 有“同一条命令”说明；
   其余同命令组已随 F2/F4 的改判换掉。
6. 全量套件由督导在注册门后跑；本 worker 的自检输出在 `dispatch/A1-DRW-0013/run/`
   （`probe-8.json` 是落评审记录前的最后 probe，只剩 `E_PLACEHOLDER_MISSING`）。

## 输出格式

```
结论: pass | pass-with-notes | fail
P0: ...（没有写「无」）
P1: ...
P2: ...
P3/notes: ...
```

每条 finding 写：**位置（文件:行 或 JSON 指针）、问题、为什么是问题、具体改法**。
不要泛泛而谈；只报你能用手上的文件/命令证明的事。评审者不跑套件、不改文件。
