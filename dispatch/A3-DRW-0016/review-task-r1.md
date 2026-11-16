# 独立只读评审：DRW-0016 rev5（M6，修 5 条补审 finding）

你是独立评审者，**只读**。不要跑测试套件、不要跑 `codist.*` 命令、不要改任何文件、不要写账本。
仓库根：`F:\codist`（用 `-C F:\codist` 启动）。

## 被评对象

- 图纸：`drawings/DRW-0016.md`（`codist/drawing@7`，**rev5**，M6，12 个任务）
- 补审输入：`reviews/DRW-0016.rev4.review.json`（`fail`，P1×3 + P2×2）
- 干跑：`dispatch/DRW-0016/dry-run.md` 的 `## rev5 干跑` 段
- 新增/修改的验收：`tests/test_drw0016_rev5_contracts.py`、
  `tests/review/main/probe.py`、`tests/review_model/axes/probe.py`、
  `tests/review_checks/bind_inputs/probe.py`、`tests/review_rubric/prd_baseline/probe.py`、
  `tests/review_rubric/arch_macro/probe.py`、`tests/review/gates/probe.py`
- 新增夹具：`tests/fixtures/review/report-overlimit/reviews/DRW-9901.rev1.review.json`
- 上游：`prd/PRD-0001.md`（rev33，重点 REQ-127 / AC-152）、`prd/REGISTRY.json`、
  `arch/ARCH-0001.rev19.md`、账本 `arch.registered` 事件
- 真实实现：`src/codist/review.py`、`review_schema.py`、`review_model.py`、
  `review_checks.py`、`review_rubric.py`、`tests/test_worker_contract.py`、
  `tests/test_m6_review.py`

## 必须逐条给结论的事实

1. **版本与 pin**：`revision: 5`；顶层 `prd` 与 12 条 `traces.prd` 都是 PRD rev33
   `133accf1…`；`architecture.arch` 是 ARCH rev19 `9377c816…`。与 `prd/REGISTRY.json`、
   `docs/plan.milestones.json`、账本 `arch.registered` 事件一致。其余任务/步骤/traces/AC
   与 rev4 逐字保留（除 5 条 finding 明确要求改的）。
2. **confirmation**：`by="supervisor"`、`capability_ref` 写明
   `operator@2026-11-15T23:40+08:00` 的授权、`at` 带时区、`drawing_hash` 与重算值
   `30f834ac…` 一致；键是 `@7` 闭集（by/at/drawing_hash/capability_ref）。
3. **F1（P1）**：T07 的 type 闭集扩到五类（含 `code`），C-02 对齐
   `tests.test_worker_contract.ReviewEntry.test_c1..c5`；code 正向入口与同报告契约证据
   在图纸/测试里成立，不是只改文字。
4. **F2（P1）**：T09 明写被评对象是**含 `confirmation` 的完整文件**，签署先于评审；
   `ConfirmationBinding` 成对证明「只改 confirmation 也 stale」「改正文 stale」「先签后评
   有效」；没有改注册门哈希口径。
5. **F3（P1）**：T07–T12 的 C-01 保留修前 red `expect_exit=1`，同任务另有同命令
   `expect_exit=0` 的绿灯配对；六个探针去掉无条件 `self.fail`，改为行为断言；
   `closure_model` 的 `pair_id` 语义能吃掉「修前 1、修后 0」。
6. **F4（P2）**：W-16/W-17/W-18 与 W-19…W-29 的负例命令对齐真实 CLI/测试入口；
   W-16 的 custom 码是 `E_FIELD_OUT_OF_RANGE`；W-17 用 `check --type drawing --root`
   读 `report-overlimit` 夹具；不再使用不存在的 positional/`--claim-mode`/`--report`。
   断言确实进入目标业务判定，而不是停在 argparse。
7. **F5（P2）**：T08/T10/T11/T12 的 machine `expected` 按实际执行入口拆分，每条只声明
   该命令能证明的事实；不再出现「只绑 C-02 却声称 ReviewReport/其他测试全绿」。
8. **干跑**：`## rev5 干跑` 逐任务逐步骤有 cmd/exit/摘要；缺口编号唯一、逐条处置；
   出现 `rev5` 与 `drawing_hash` 前 8 位 `30f834ac`；red 修前证据与修后绿灯配对的关系
   说清楚；没有把 red 改写成 green、没有删断言/case。
9. **可验证性**：每条 AC 的机器证据能落到真实命令/测试目标；新增测试不是恒绿；
   没有新增未登记拒绝码；没有碰 `prd/ arch/ ledger/ src/` 与其它图纸。
10. **范围/冻结面**：scope / milestone / 任务 id / AC·REQ 集合与 rev4 一致；除 F1–F5
    明确要求外，任务正文、步骤、traces 逐字保留；没有把红步骤改成绿。

## 评分口径

- 只登记 findings，不改文件；P0/P1/P2/P3 分级。
- 结论必须是 `VERDICT: pass` 或 `VERDICT: changes-requested`，并给
  `P0=n P1=n P2=n P3=n`。
- 每条 finding 给 `path:line`、问题、证据、修法；不要给“建议优化”式的 P3。
- 不跑 `unittest`、不跑 `codist.*` 命令（只读文件与 `git diff` 可以）。

## 输出格式

```
VERDICT: pass|changes-requested
P0=n P1=n P2=n P3=n
## Findings
（没有就写 none）
## 核对表
1. 版本/pin：…
2. confirmation：…
3. F1：…
4. F2：…
5. F3：…
6. F4：…
7. F5：…
8. 冻结面：…
9. 干跑：…
10. 可验证性：…
```
