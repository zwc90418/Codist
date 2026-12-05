# DRW-0020 rev1 自评审题目（r1）

你是只读评审者。**不要修改任何文件，不要跑完整测试套件**（`python -m unittest discover` 会挂死在这个仓）。
允许的只读动作：读文件、`py -m codist.drawing check ... --json`、`py -m codist.drawing audit ...`、
`py -m codist.arch check ...`、`git status`（不写）。

## 被评对象

- `drawings/DRW-0020.md`（rev1，`codist/drawing@7`，milestone M7）——这是**施工合同**，不是实现。
- 出图记录：`dispatch/DRW-0020/dry-run.md`、`dispatch/DRW-0020/run/build_drawing.py`（同一份机器块的生成器）。
- 派工合同：`dispatch/DRW-0020/prompt.md`（范围由督导定死：7 条 REQ，6 个任务）。

## 必须核对的上游事实（请自己读，不要信本文的转述）

- `prd/PRD-0001.md` 的 `codist-prd` 块：REQ-140 / REQ-141 / REQ-146 / REQ-147 / REQ-148 / REQ-149 / REQ-151
  与 AC-165 / AC-166 / AC-171 / AC-172 / AC-173 / AC-174 / AC-176 的原文与 `verify.cases`。
- `arch/ARCH-0001.md`（rev18）：§2.3 的 `worker_config` / `worker_receipt` / `worker_runtime`、
  §7.1 的 dispatch 四事件与 worker-receipt@1 口径、§9.1 的 D-M7-3/5/10、ADR-017。
- `docs/DRAWING-CODES.md`（`@7` 的六条静态规则、`E_ARCH_MODULE_UNKNOWN`、`E_DELIVERABLE_INDEX`、
  `E_AC_CASE_UNPROVEN`、`negative.error_code` 闭集）。
- `reqdiscuss/codist/2026-11-15-m7-worker.md` 的 #03 / #04 / #09 / #10 / #11 / #12 / #15。

## 六个必答问题

1. **任务边界与 REQ/AC 覆盖**：6 个任务是否覆盖了 scope 里 7 条 REQ 与 7 条 AC 的全部 31 个 case？
   有没有把 DRW-0021 的 6 条 REQ（REQ-142/143/144/145/150/152）顺手带进来？有没有一个 case
   同时被两个任务“认领”而互相矛盾？T06 挂 AC-171 是复跑还是第二条认领，你怎么判？
2. **判据是否可执行**：每个任务的 `steps` 命令能不能真的红／真的绿？
   `intent=red` 的探针路径（`tests/<模块>/<符号>/probe.py`）是否真的能落到它 `expect` 点名的 wiring 节点？
   绿步的类级 unittest 目标是否真的覆盖它点名的每个 `AC-xx/cN`（而不是字符串相似）？
   有没有哪条命令在没有实现时会意外退 0（假绿）？
3. **`traces` 有无漏挂 / 多挂**：每个任务的 `traces.req_refs` / `ac_refs` 是否与它 `deliverables` 的
   `req_refs` 一致？`scope` 有没有多余或缺失？交付物回指（`E_DELIVERABLE_NO_REQ`）成立吗？
4. **模块与层是否合法**：`architecture.modules[]` 的三个模块是否都在 ARCH rev18 里、层是否对得上？
   `handover` 把三个模块指名给 T01/T02/T04 是否与 `declarations.authority_of` 的符号分片一致？
   `wiring` 的 14 条边是否每条都接在“入口 → 本图 authority 符号”上，且能被入口 BFS 触达？
5. **与 PRD rev32 / ARCH rev18 的口径冲突**：把 `BLOCK_ROUTE_MISMATCH`、`E_DISPATCH_NO_STAGE` 等
   阻塞码与 `E_FIELD_MISSING` 等拒绝码拆成两个字段（正文 §4.4）、以及“三层预算以 `dispatch.started`
   为锚点”“历史两事件只回放不追溯”“stage 只校验不判断”是否与 PRD/ARCH 原文一致？有没有悄悄放宽或收紧？
6. **跨图依赖是否写清**：`ledger_core` / `ledger_shapes` / `doctor` 三处改动归别的已注册图，
   本图不重新宣告属主——这个处理是否可执行、是否会让施工轮卡住？`tests/test_worker_contract.py`
   与 DRW-0021 共用同一文件的分法是否可接受？

## 已经知道、但不在本图写权内的三件事（请判断这个说法是否成立，不要替它开脱）

`py -m codist.drawing check drawings/DRW-0020.md --stage list` 在本工作树里退 **2**，剩 10 条 finding：

- 1 条 `E_IMPACT_HOLD`：`PRD-0001.rev32__ARCH-0001.rev18` 没有 `arch/impacts/*.json` 记录（缺记录按 major）。
- 1 条 `E_DECISION_INCOMPLETE` + 7 条 `E_DECISION_MISSING`：`reviews/PRD-0001.rev32.review.json` 是
  `codist/review@2` 形状（`input.artifact`、无 `atomicity` / `architecture` / `capabilities` /
  `blind_extraction`），而 `prd_revision` 的 PRD 评审门仍按 legacy 形状读它。
- 1 条 `E_PLACEHOLDER_MISSING`：`reviews/DRW-0020.rev1.placeholder.json` 或评审记录不存在。

派工硬规矩禁止本 worker 写 `arch/**` 与 `reviews/**`。请判断：
(a) 这三项是否真的与本图内容无关（换成任何一张钉 rev32/rev18 的图是否同样命中）；
(b) 除此之外本图自身还有没有任何 finding（用 `--json` 自己数，不要只信我的分类）。

## 输出格式

按 P0 / P1 / P2 / P3 分级列 findings，每条写：
`[P?] <位置（文件+路径/任务/字段）> — <问题> — <可执行的改法>`。
P0 = 图纸不可施工/口径错；P1 = 判据不能红绿或覆盖漏；P2 = 口径含糊/证据链不自洽；P3 = 文字与建议。
最后给一行 `VERDICT: pass` 或 `VERDICT: changes-requested`。不要写“看起来不错”这类总评。
