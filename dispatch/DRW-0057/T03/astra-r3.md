VERDICT: fail  
COUNTS: P0=0 P1=2 P2=2 P3=0

FINDINGS
- **P1 — 写集越界**：`src/codist/plan_inputs.py:16`、`src/codist/closure.py:23` 有工作树修改，`src/codist/evidence_waiver.py:1` 为未跟踪文件；`ledger/current.jsonl:1583`、`prd/PRD-0001.md`、`drawings/`、`arch/`、`reviews/` 也有改动。任务明确要求这些对象未触碰；`git status --short -- <paths>` 可复现，不能作为本轮独立评审的洁净写集放行。
- **P1 — C-10 机器码被改写**：`src/codist/closure_debt.py:391-394` 真实调用 `prd.main(["check", ... "--now", ...])`，但任何非零结果统一包装成 `E_FIELD_OUT_OF_RANGE`；真实 `E_PRD_BASELINE_OVERDUE` 只留在 `detail` 文本。`tests/test_m10_debt.py:232-233` 只对 `str(findings)` 做包含断言，未断言 `finding["code"]`。变异路径：保持基线债逾期，观察报告首条 finding 的 `code`，不会是 `E_PRD_BASELINE_OVERDUE`。
- **P2 — 46 条历史占位未逐笔覆盖**：`tests/test_m10_debt.py:266` 只断言数量为 46，`tests/test_m10_debt.py:279-292` 只修改冻结/活表中的第 1 条占位。变异路径：将 `src/codist/closure_debt.py:348-351` 的历史处理改为只检查一个占位键，现有测试仍可能通过；没有对其余 45 条逐键撤件、逐键点名的断言。
- **P2 — 受理链独立性缺少变异证据**：`tests/test_m10_debt.py:202-215` 的 `clear()` 默认总是伪造 `review.received`、`task.accepted` 与 `cause_seq`；全文件没有 `accepted=False` 调用。生产代码确实没有消费这些事件，但测试未验证删除该链后真实 PRD/run_debt 现场核验仍成立，故 r2 P1-1 的“证据已真核”不足。

VERIFICATION-AUDIT
- **行数与锚点**：按 LF 复核为 `closure_debt.py=430`、`test_m10_debt.py=649`、`M10A-debt-reconciliation.md=57`、`plan_inputs.py=230`；均与题设数字一致，`closure_debt.py` 也未超过 450、测试未超过 650。
- **arch headroom**：`ledger/current.jsonl:1559` 是 `from=398` 到 `to=430`；`seq 1583` 是 `2026-12-02T03:50:24+08:00` 的未来事件，当前日期为 **2026-12-01**，不应进入当前核验；因此本轮 430 行基线合理。
- **冻结原状**：只读 `git --no-replace-objects show 9564fd399e6f770b59c4161051bd6eb611811ca0` 得到 `PRD-0001 rev48`、pin `7c555eacf96c7bb36dcf2fcce81f4fd011a0bb5a2e02b7cec97b344de7453452`，冻结评审表 76 条、历史 placeholder 46 条。
- **AC-223/c1**：真实执行 `prd check --now`、逾期返回 2、修复后 `prd_check_exit == 0`、缺表返回 `E_FIELD_MISSING` 的路径存在；但精确 `E_PRD_BASELINE_OVERDUE` 机器码被改写，见 P1。
- **AC-223/c2**：8 类普通债独立枚举；PRD 债有真实 pin、注册事件、当前 PRD 正本和 `case_and_manual_policy` 现场核验；run_debt 绑定注册图纸命令并消费 `_run_command` 内存结果，拒绝空洞命令、超时、非零、跳过和隔离违规；收据哈希、REQ-187、非法日期路径存在。46 条历史占位仅数量及单条变异被测试，见 P2。
- **三种凭证**：`cleared` 的生产核验不是单靠收据；`waived` 调用 `evidence_waiver` 的注册、复跑和唯一事件校验，当前测试主要是拒绝伪造/坏 schema；`adjudicated` 在 `closure_debt.py:309-315` 经过 `finding.adjudicated@2`、读盘 artifact hash 和 `gate_adjudication.decide_debt`，并有入口级绑定反例。没有把伪造 `review.received`/`task.accepted` 当作生产判据，但测试缺少删除受理链的独立变异。
- **AC-223/c3**：`closure_debt.py:352-353` 对冻结 `due` 改动逐键拒绝；测试覆盖 `layers`、`clock`、`capability` 并断言“不得顺延或批量改期”。
- **AC-223/c4**：`AC-40/43/46/47` 独立分列；真实 PRD 修复后可得到 `disposition_status=cleared`，但 `_authorization()` 在当前无合法操作员事件契约时仍 fail-closed，因此四笔 `status=blocked`、总出口 2，符合题设。
- **r2 finding 核销**：自造材料不销账、PRD 真红→真绿、空洞命令、gate 绑定/复用、生产冻结锚、出口映射、非法日期和只读清理均有对应实现或反例；其中生产锚独立测试与 Git replace 反例存在。r2 P1-1 的测试独立性仍不充分，已列 P2。
- **只读性与时区**：未运行测试套件或收口命令。生产路径未写仓内账本/文件；run_debt 临时执行状态在 `finally` 清理；没有 `date.today()`，日期通过 `--now` 注入，账本事件按带偏移的 `check_at` 过滤。
