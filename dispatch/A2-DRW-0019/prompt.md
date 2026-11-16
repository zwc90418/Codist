# A①-2：DRW-0019（M6）rev5 修 3 条 P1 + 2 条 P2，重钉 PRD rev33 / ARCH rev19

你是本仓施工 worker。督导已写解冻授权（账本 `operator.override`，`scope={DRW-0019, revision:5}`）。
本轮只做这一张图。**注册不归你**（督导跑 `drawing check --stage full`）。不 Git，
不调 `ask_user_question`（无人值守；卡住写 `blocked.md`）。

> 本仓没有 `drawing.closed` 事件，M6 的冻结来自 `milestone.closed`，由上面的 override 解。
> 这张图已经是 `codist/drawing@7`，**不需要迁移 schema**；只需重钉 pin、修 findings、
> 补证据、干跑、评审。

## 事实

- `drawings/DRW-0019.md`：`@7` rev4，M6；`prd` 钉 rev31（`f90f4a5e…`）、`architecture.arch` 钉 rev17
  （`aa524085…`）。rev5 必须重钉 **PRD rev33（`133accf1…`）** 与 **ARCH rev19（`9377c816…`）**。
- 补审记录 `reviews/DRW-0019.rev4.review.json`（`fail`）的 5 条 findings：
  - **F1 P1** `:1792` skill 交付缺少现行提交与权限合同验收：T03 的 C-11/X-07/X-13 只查片数/长度/契约
    引用/单片加载，没查角色与提交顺序；实际 `skills/codist-prd/SKILL.md:23` 从检查直接进注册，
    没要求提交草稿、报告、findings、收据与督导签署；评审片也没说 P2 必须由督导接收落账
    （PRD `:1769`/`:1780` 的 REQ-142/143）。修法：T03 增加教学内容对照与反例验收（提交材料、
    签署权限、P2 移交、未裁决 argue、waive 权限、type/worker_type 匹配），并修正该 skill 的教学内容。
  - **F2 P1** `:247` 以旧 type 闭集排除 code：正文以「REQ-127 的 type 闭集里没有 code」为由把
    AC-28/c3 限于复用声明；PRD `:1604` 已规定统一入口支持 `code`；`tests/test_review_channel.py:460`
    只比较直接调用 `reuse()` 的摘要。修法：更新消费前置与验收，增加**经统一入口**的代码评审
    复用接缝证据；若统一入口尚不支持，明确由 DRW-0016 repair。
  - **F3 P1** `:1362` 评审预算只有声明没有执行/拒绝证据：REQ-19 要求单次评审 ≤6 次或 15 分钟、
    worker 重试 ≤3 次/累计 90 分钟；图纸只在配置 `default` 列出数值，没有预算耗尽判据；
    PRD rev32 的 REQ-146 区分单轮预算与重试预算。修法：补可注入时间/次数的边界证据，断言达到
    任一上限后不再尝试；属于 worker 侧的部分**指明可核对的消费任务与交接条件**（M7 的
    DRW-0020/0021），不要在本图实现 M7。
  - **F4 P2** `:1239` CLI 拒绝测试未进必跑证据：D-02 声明交付 `Negatives`，但 T02 必跑命令只选
    `Channel`/`Reuse`/`Backoff` 与两个正向 CLI；`tests/test_review_channel.py:506` 起的
    W-03/W-04/W-05 CLI 拒绝测试不在 `done_when.evidence`。修法：加步骤并纳入 evidence，断言退出码与首行错误码。
  - **F5 P2** `:1162` tick 证据直接消费可变夹具：C-08 对仓库内 `retry-due` 根跑 tick，没有复制/初始化；
    `src/codist/review.py:1203` 会追加请求事件，重复执行仍 exit 0。修法：每次证据用独立夹具副本，
    断言预期请求确实新增，另设第二次调用验证幂等。

## 要做的事

1. 按上面 5 条逐条真修（改图纸正文/验收、`skills/codist-prd/SKILL.md`、以及为了让验收可跑而需要的
   测试与夹具；不许改判据之外的任务内容）。
2. `revision: 5`；`prd` 重钉 rev33（hash `133accf1…`）、`architecture.arch` 重钉 rev19
   （hash `9377c816…`）；`confirmation` 按 `@7` 的闭集更新（`by:"supervisor"`、
   `capability_ref` 写 `operator@2026-11-15T23:40+08:00` 授权、`at` 带时区、`drawing_hash` 重算）。
   其余任务/步骤/traces/AC 与 rev4 逐字保留（除非 findings 明确要求改）。
3. 自检：`py -m codist.drawing check --stage list drawings/DRW-0019.md` pass；再在 `%TEMP%` 复制仓库
   跑 `--stage full` 验证注册门能过（真仓库只跑 list）。
4. 干跑：`dispatch/DRW-0019/dry-run.md` 追加 `## rev5 干跑`：逐任务逐步骤 `cmd`/`exit`/摘要，
   缺口编号唯一、逐条处置、出现 `rev5` 与 `drawing_hash` 前 8 位。
5. 评审：`dispatch/A2-DRW-0019/review-task-r1.md` → codex（`gpt-6-astra`/high/read-only/不跑套件）
   `-o dispatch/A2-DRW-0019/codex-r1.md`；修到 0/0/0；新轮次用新文件。
6. 写 `reviews/DRW-0019.rev5.review.json`（`codist/review@2`、`type:"drawing"`、`mode:"delta"`、
   `stage` 由 `codist.review check` 算出、`artifact.sha256` = **rev5 的 `drawings/DRW-0019.md` 文件字节**、
   `pins` = 块里的 prd/arch pin、`coverage` = 全部 traces 的 REQ/AC + 全部 task id、
   `conclusion` pass 或 pass-with-notes），并用 `py -m codist.review check --type drawing --root .` 验证。

## 硬规矩

1. 只写 `drawings/DRW-0019.md`、`skills/codist-prd/SKILL.md`、为了验收必须新增/修改的 `tests/` 与
   `tests/fixtures/`、`dispatch/DRW-0019/dry-run.md`、`dispatch/A2-DRW-0019/`、
   `reviews/DRW-0019.rev5.review.json`。不碰其它图纸、`prd/`、`arch/`、`ledger/`、`reviews/P2-DEBT.json`；不 Git。
2. 不注册、不写账本；真仓库不跑 `--stage full`。
3. 不许把 red 改 green、不许删断言/删 case；F3 的 worker 侧实现归 M7，不要在本图写实现。
4. 报告只能在评审落盘后写；`gates.log` 只许工具追加。
5. 若某条 findings 必须改 ARCH/PRD 才能修 → 写 `blocked.md` 停下。
