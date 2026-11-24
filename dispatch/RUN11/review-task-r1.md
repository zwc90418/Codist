# RUN11 自评审任务书（r1）

你是独立只读评审者（read-only）。工作目录是沙箱 `E:\codist_run11`。请对照沙箱落盘文件与下列四个审查维度，逐项核查并按 P0 / P1 / P2 / P3 给出 findings 与最终结论（`pass` / `pass-with-notes` / `fail`）。不要修改任何文件，不要声称执行了未存在的测试代码。

## 被审材料（均在 `E:\codist_run11` 与 `F:\codist\dispatch\RUN11\`）

- `E:\codist_run11\drawings\DRW-0001.md`
- `E:\codist_run11\drawings\DRW-0001.rev1.json`
- `E:\codist_run11\drawings\REGISTRY.json`
- `E:\codist_run11\ledger\current.jsonl`
- `E:\codist_run11\reviews\DRW-0001.rev1.placeholder.json`
- `E:\codist_run11\dispatch\DRW-0001\dry-run.md`
- `E:\codist_run11\docs\progress.md`
- `E:\codist_run11\docs\plan.milestones.json`
- `E:\codist_run11\prd\REGISTRY.json`、`E:\codist_run11\prd\PRD-0001.rev1.json`
- `E:\codist_run11\arch\ARCH-0001.md`
- `E:\codist_run11\run\gates.log`
- `E:\codist_run11\run\calls\01-list.out.txt`、`02-list.out.txt`、`03-full-unsigned.out.txt`、`04-full-signed.out.txt`
- `E:\codist_run11\run\first-round.json`
- `E:\codist_run11\plugins\codist\skills\codist-drawing\SKILL.md`、`codist-flow\SKILL.md`、`codist-router\SKILL.md`、`codist-review\SKILL.md`
- `E:\codist_run11\docs\DRAWING-CODES.md`、`E:\codist_run11\docs\WORKER.md`
- `F:\codist\dispatch\RUN11\worker-report.md`、`F:\codist\dispatch\RUN11\receipt.md`

## 必须核查的四项

1. **图纸忠实性**：
   - `DRW-0001.md` 的 `scope`（10 REQ / 13 AC）是否严格来自 `docs/plan.milestones.json` 的 M1 与 `prd/PRD-0001.rev1.json`？有无编造 REQ/AC、漏领或跨任务拆领 AC？
   - 26 个 case 的 `verify.cases[].cmd` 是否原样保留在认领任务的 green 步骤？有无删断言、篡改 red/green、把未跑测试写成已跑、或把单一错误码灌水给所有 wiring 负例？
   - `dispatch/DRW-0001/dry-run.md` 和 `reviews/DRW-0001.rev1.placeholder.json` 是否诚实声明身份（非独立干跑、非终审 pass、非开工许可），且 `drawing_hash` 绑定一致？
2. **证据链一致性**：
   - `run/gates.log`、`run/calls/01..04-*.out.txt`、`run/first-round.json`、`drawings/REGISTRY.json`、`ledger/current.jsonl`、`worker-report.md`、`receipt.md` 之间的调用数、非零数、首轮错误码计数、`drawing_hash`、任务/步骤/交付物/AC/case 计数是否逐项一致？
   - 特别核查：`run/first-round.json` 包含 `E_ARCH_STALE: 1`、`W_E2E_COVERS_DECLARED: 2`、`W_ARTIFACT_UNUSED_EXEMPT: 1`（`total: 4`），与 `01-list.out.txt` 和 `teaching.py`（`[EW]_[A-Z0-9_]+`）是否一致；以及改动清单是否如实包含 `dispatch/DRW-0001/dry-run.md` 与 `ledger/HEAD.json` 并说明原因。
3. **M8 教学缺口核验（仅记录，不修改 skill/docs）**：
   - 核对报告指出的教学缺口是否真实存在：
     (a) `drawing_schema` 的 `ADR-\d{3}` vs `ARCH-0001` 的 `ADR-01..05` 在 `slice_digest` 下引发 `E_ARCH_STALE` 且 `fix` 误导；
     (b) `docs/WORKER.md` M8 小节漏写 `dry-run.md` 需含 `drawing_hash` 前 8 位；
     (c) `E_TECH_SUBSET` 的 `_arch_names` 句首截断边界未写进文档；
   - 是否还有其它 M8 教学漏掉的关键判据？
4. **代签授权合规性**：
   - 授权原文要求：`by: "supervisor"`、`at` 为当前时间带 `+08:00`、`drawing_hash` 为当前重算值、`capability_ref` 逐字为 `operator@2026-11-23T01:45+08:00:M8 夜间授权全链代签；范围仅 E:\codist_run11 的 DRW-0001 rev1 confirmation。不代表 operator 亲签、独立终审 pass 或开工许可。`；且只在 `full` 报 `E_CONFIRMATION_MISSING` 之后补签，未代签其它制品，未使用 `by: "operator"`。

## 输出格式

1. 总结与结论（`verdict: pass | pass-with-notes | fail` + P0/P1/P2/P3 计数）
2. 四项核查逐条证据（带文件路径与核对结果）
3. Findings 列表（每条含 `severity` / `locus` / `detail` / `fix`；若某档为 0 显式写 `0`）
