# DRW-0012 rev2 自评审（r1，只读）

你是独立评审者，只读。**不要跑测试套件**（`py -m unittest discover -s tests -t .` 会跑很久并写临时副本），
也不要修改任何文件。只读下面列出的文件与命令输出，按四问给结论。

## 被评对象

- `drawings/DRW-0012.md`：`codist/drawing@7`、`revision=2`、
  `drawing_hash=60e572f9e9604117122180b313cea67c9398429f363b4ffde60312a8d9fc605f`、
  文件 sha256=`b97e99400120f37782e64575c5ce4f8253c203b1cf7be60b22f653692d654178`、`75770` 字节。
- 上一版是 rev1（`@6`，`reviews/DRW-0012.rev1.review.json` 判 fail：P1×3 / P2×2 / P3×1，
  findings F-01…F-06）。
- 解冻授权：`operator.override` 账本 seq269，
  `operator@2026-11-18T04:20+08:00:A1-continue-DRW-0012#milestone-override`，
  `scope={drawing_id:"DRW-0012", revision:2}`。注册不归本 worker。
- 上游 pin：PRD `PRD-0001` rev33 `133accf1…c29a5`；ARCH `ARCH-0001` rev19 `9377c816…cef2d`。
- 规模：6 任务（T01–T06）、19 步、5 入口（EP-01…EP-05）、**23** 条 wiring（原 21 + 新增 W-22/W-23）、
  29 个交付物（原 26 + 3 条既有测试/夹具的覆盖项）。
- rev1 原文快照：`dispatch/A1-DRW-0012/DRW-0012.rev1.md`（可用
  `git diff --no-index --word-diff` 或 `py dispatch/A1-DRW-0012/tools/dump_drawing.py`
  对照逐条差异）。

## 评审四问（逐条给结论 + 证据）

1. **6 条 findings 是否真修**（不是改措辞绕门）：
   - F-01：23 条 wiring 的 `negative` 是否逐条有 `error_code`；W-11～W-15 的退出码是否改成实测的 2
     （原写 3）；每条 `negative_case` 是否写清「断开哪条边 → 哪个拒绝码」。
   - F-02：T04 的 `--of` 断言是否改成「只接受上一版 1，0/2/9 都被 `E_REVISION_NOT_MONOTONIC` 拒」，
     C-03 是否真的绑到 `AmendRepairTest.test_wrong_of_is_refused`（而不是只跑 `CommitAtomicityTest`）。
   - F-03：T05 的 C-03 是否改指 `tests.test_skip_resume.SkipLedgerShapeTest`（字段断言所在地），
     不再指向通用封套测试。
   - F-04：T06 的 C-04/C-05 是否不再把持久夹具当可重复验收证据（见「已知事实」第 3 条的硬约束），
     复位前置与可重复等价证据是否落在 `expect`/`expected`/D-01 里。
   - F-05：T04 的提交合同是否按 ARCH **ADR-009**「产物 → 事件 → 索引」写，且「三处都不变」
     是否拆成提交前失败 / 替换阶段失败两段（对照 `CommitAtomicityTest` 的五条用例）。
   - F-06：W-16～W-20 的 `negative_case` 编号是否回指自身。
2. **`@7` 迁移是否只动该动的**：19 步的 `do`/`intent`/`expect`、29 个交付物的
   `produces`/`infrastructure`、3 个既有测试/夹具的覆盖、23 条 wiring `error_code`、
   `layers` 六层按 ARCH rev19、EP-03/EP-04 重指 DRW-0004 rev6 + `resolution_by`、PRD/ARCH 重钉。
   有没有删交付物/断言/AC/步骤/wiring 边、改判定口径或无关文件？
3. **证据能否复跑**：`dispatch/DRW-0012/dry-run.md` 的 `## rev2 干跑`（19 步逐条
   cmd/exit/输出摘要 + 23 条 wiring 负例实测 + G-1…G-8 逐条处置）；
   `dispatch/A1-DRW-0012/run/dryrun/summary.json`、`run/dryrun/*.out`、`run/negatives/*.out`、
   `run/negatives/*.code.txt`（unittest 型负例的「真码」直证）、
   `run/dryrun/second-acceptance.out`（不复位夹具时第二轮验收假红的实测）。
   命令与退出码是否与图纸里的 C-xx / W-xx 对得上？`drawing_hash` 前 8 位 `60e572f9` 是否在记录里？
4. **有没有顺手改别的**：本 worker 只写过 `drawings/DRW-0012.md`、`dispatch/DRW-0012/dry-run.md`、
   `dispatch/A1-DRW-0012/**`、`reviews/DRW-0012.rev2.review.json`（后者在评审后落盘）。
   `src/`、`prd/`、`arch/`、`ledger/`、`tests/`、其它图纸、债务 JSON、`docs/PROGRESS.md`
   一律未改。请只读核对（`run/` 下有 `git status --short` 之外的对照：`run/git-status.out`）。

## 已知事实（不要当 finding，除非你证明它写错了）

1. **两个真实码没有进 `code_registry.KNOWN_REJECT_CODES`**：`E_PAYLOAD_SCHEMA`
   （`ledger_core` 的 payload 形状码，外面包着 `E_SEGMENT_TAMPERED`）与 `E_INPUT`
   （`check` 读不到文件时的输入错）。@7 的 `negative.error_code` 只能写已登记码，所以
   W-10/W-20 绑已登记的 `E_SEGMENT_TAMPERED`（同一拒绝的外层码），未登记真码写在
   `negative_case` 里并单列在 `receipt.md`。把这两个码并入 `code_registry` 要改
   `src/codist/*`，**不在本轮写权内**。
2. **本 CLI 的用法错误不是「2 + E_USAGE」**：`{python} -m codist.drawing amend --bogus`
   实测退 **3** 且不打印任何 `E_*` 码（argparse 走 `_ArgumentParser.error` → ValueError → 3）。
   所以入口边不用 `--bogus`，改用行为负例；这是实测事实，不是偷懒。
3. **F-04 的硬约束**：EP-03/EP-04 是**引用入口**，`e2e.cmd` 必须与被引用入口的 invoke 同签名
   （否则 `E_E2E_MISMATCH`；用 `e2e.covers` 换成测试命令会留下 `W_E2E_COVERS_DECLARED` 这条 warning，
   就不是 0 finding）；而 `E_INTEGRATION_NOT_LAST` 又要求集成任务的 steps 里出现每条入口的
   `e2e.cmd` 逐字相同。两者叠加后，T06 必然含那两条裸 CLI 命令；它们对持久夹具是**单次**的
   （夹具已带 2 次 `drawing.reopened`，第 2 轮连续验收就退 2）。rev2 的处置是：把 C-04/C-05
   改判成单次入口 e2e + 复位前置，并把可重复证据指到 C-01 里复制夹具到临时根再真跑 CLI 的
   `EntryE2ETest`；两轮对照实测在 `run/dryrun/second-acceptance.out`。
4. **M3 已收口、实现已存在**：19 步都是当前可复跑的验收命令（`intent=green`），没有把历史
   红灯伪装成现在的红灯，也没有为了凑 `intent=red` 造一条假红；红/绿过程见 rev1 的施工收据
   （`dispatch/M3/B1b/`）与 `dispatch/DRW-0012/dry-run.md` 前半段，不在本图重演。
5. **两条负例复用同一条命令**（W-01/W-04、W-16/W-17）是有意为之：同一次拒绝同时证明
   「入口可达」与「差集门真的读了上一版 / 算了增删」，已在 `negative_case` 里用
   checker 认的「同一条命令」字样写明原因。
6. 全量套件由督导在注册门后跑；本 worker 的自检输出在 `dispatch/A1-DRW-0012/run/`
   （`01-check-list.out` 是落评审记录前的 list 结果，`probe-1.json` 是同刻的 JSON 形态）。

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
