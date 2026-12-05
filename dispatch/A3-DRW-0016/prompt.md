# A①-3：DRW-0016（M6）rev5 修 3 条 P1 + 2 条 P2，重钉 PRD rev33 / ARCH rev19

你是本仓施工 worker。督导会先写解冻授权（账本 `operator.override`，`scope={DRW-0016, revision:5}`）。
本轮只做这一张图。**注册不归你**（督导跑 `drawing check --stage full`）。不 Git，
不调 `ask_user_question`（无人值守；卡住写 `blocked.md`）。

> 这张图已经是 `codist/drawing@7`，不需要迁移 schema；只重钉 pin、修 findings、补证据、干跑、评审。
> M6 的冻结来自 `milestone.closed`，由 override 解。

## 事实

- `drawings/DRW-0016.md`：`@7` rev4，M6，12 个任务；`prd` 钉 rev31（`f90f4a5e…`）、
  `architecture.arch` 钉 rev17（`aa524085…`）。rev5 必须重钉 **PRD rev33（`133accf1…`）** 与
  **ARCH rev19（`9377c816…`）**。
- 补审记录 `reviews/DRW-0016.rev4.review.json`（`fail`）的 5 条 findings：
  - **F1 P1** `:2554` T07 排除 code：T07 规定 type「只认 prd|arch|milestones|drawing」，步骤只覆盖
    AC-152/c1…c4；`tests/test_m6_review.py` 曾断言 code 被拒（**该测试已在 FIX-P2A 改为五类放行**）。
    PRD rev33 的 REQ-127 / AC-152/c2/c5 要求五类入口且 code 共用 `@2`。修：T07 改五类、补 code
    正向入口与同报告契约证据、对齐 AC-152 的测试入口（`tests.test_worker_contract.ReviewEntry.test_c1..c5`）。
  - **F2 P1** `:2929` 全文件字节绑定使合法签署作废：T09 要求绑制品字节、「任一哈希变动即 stale」，
    没有排除 `confirmation`；注册门读完整文件算哈希（`review_checks.py:1486`）。
    **本仓的真实流程是「confirmation 在评审前就写进机器块」**（A①/C② 都这样），所以合同要写成：
    被评对象是含 `confirmation` 的完整文件，签署必须先于评审；并补成对证据——「只改 `confirmation`
    的提交也会 stale」「改正文当然 stale」「按本流程（先签后评）评审有效」。**不要为此改注册门的哈希口径**
    （那是跨制品的安全语义，属架构变更，遇到就写 `blocked.md`）。
  - **F3 P1** `:2509` 红灯证据没有转绿出口：T07–T12 的 C-01 固定 `expect_exit=1` 且没有同命令绿灯配对；
    探针靠无条件 `self.fail(RECEIPT)` 维持失败（`tests/review/main/probe.py:93`）。修：红绿证据合同写成
    「修前 red 证据 + 修后同命令 green 复跑」的成对结构，并给同行为探针可执行的绿灯出口
    （不能靠无条件 fail 撑）。
  - **F4 P2** `:734` 多条 wiring 负例停在参数解析：W-16 用不支持的位置参数；W-17 的 `check --report`
    缺 `--type` 且 `check` 不支持 `--report`；W-18 用不支持的 `--claim-mode`；真实参数面见
    `review.py:206`，用法错误统一 `E_FIELD_MISSING`/exit 2。修：逐条对齐负例命令与实际 CLI，
    断言进入目标业务判定；W-16 的 custom 拒绝码对齐 `E_FIELD_OUT_OF_RANGE`。
  - **F5 P2** `:2807` machine 断言绑错命令：T08/X-01 只绑 C-02 却声称 ReviewAxes、ReviewReport 全绿
    （后者由 C-03 跑）；T10/T11/T12 同类。修：按实际执行入口拆 expected，每条断言只声明该命令能证明的事实。

## 要做的事

1. 按 5 条逐条真修（只改图纸正文/验收；需要新测试或夹具时可在 `tests/` 新增，但不许改旧断言来迁就）。
2. `revision: 5`；`prd` 重钉 rev33（`133accf1…`）、`architecture.arch` 重钉 rev19（`9377c816…`）；
   `confirmation` 按 `@7` 闭集更新（`by:"supervisor"`、`capability_ref` 写
   `operator@2026-11-15T23:40+08:00` 授权、`at` 带时区、`drawing_hash` 重算）。
   其余任务/步骤/traces/AC 与 rev4 逐字保留（除非 findings 明确要求改）。
3. 自检：`py -m codist.drawing check --stage list drawings/DRW-0016.md` pass；再在 `%TEMP%` 复制仓库
   跑 `--stage full` 验证注册门能过（真仓库只跑 list）。
4. 干跑：`dispatch/DRW-0016/dry-run.md` 追加 `## rev5 干跑`：逐任务逐步骤 `cmd`/`exit`/摘要，
   缺口编号唯一、逐条处置、出现 `rev5` 与 `drawing_hash` 前 8 位。
5. 评审：`dispatch/A3-DRW-0016/review-task-r1.md` → codex（`gpt-6-astra`/high/read-only/不跑套件）
   `-o dispatch/A3-DRW-0016/codex-r1.md`；修到 0/0/0；新轮次新文件。
6. 写 `reviews/DRW-0016.rev5.review.json`（`@2`、`type:"drawing"`、`mode:"delta"`、`stage` 由
   `codist.review check` 算出、`artifact.sha256` = rev5 的 md 文件字节、`pins` = 块里的 prd/arch pin、
   `coverage` = 全部 traces 的 REQ/AC + 全部 task id、`conclusion` pass 或 pass-with-notes），
   并用 `py -m codist.review check --type drawing --root .` 验证。

## 硬规矩

1. 只写 `drawings/DRW-0016.md`、必要的 `tests/` 新增、`dispatch/DRW-0016/dry-run.md`、
   `dispatch/A3-DRW-0016/`、`reviews/DRW-0016.rev5.review.json`。不碰其它图纸、`prd/`、`arch/`、
   `ledger/`、`reviews/P2-DEBT.json`；不 Git。
2. 不注册、不写账本；真仓库不跑 `--stage full`。
3. 不许把 red 改 green、不许删断言/删 case。F2 若必须改注册门哈希口径 → `blocked.md` 停下。
4. 报告只能在评审落盘后写；`gates.log` 只许工具追加。
