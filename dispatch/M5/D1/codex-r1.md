P0: 0  
P1: 7  
P2: 2  
结论: CHANGES_REQUESTED

以下结论来自只读解析及规则核对；未执行施工命令、注册或 Git 操作，也未复跑门禁。

[P1-1] [候选:636](F:/codist/dispatch/M5/D1/DRW-0015.candidate.md:636) — **施工写集与禁区冲突** — `forbidden` 包含 `src/**`、`tests/**`，T01–T08 却在其中声明源码和测试交付。按 [ownership.py:782](F:/codist/src/codist/ownership.py:782)，声明即触发 `E_SCOPE_DECL_INVALID`；实际修改还会被 forbidden 优先拒绝。**修法：**把本轮“只出图”的操作限制留在派工单；机器块的 forbidden 必须表达未来施工轮的禁区，不能禁止合同要求的交付路径。

[P1-2] [候选:813](F:/codist/dispatch/M5/D1/DRW-0015.candidate.md:813) — **同一模块存在两个任务属主** — T01/T02 分别声明 `next_model#resolve`、`next_model#preflight_document`；T03/T04 分别声明 `__main__#command_init`、`__main__#main`。属主按模块归并，不按函数拆分，[ownership.py:1020](F:/codist/src/codist/ownership.py:1020) 明确报 `E_OWNER_DUPLICATE`。**修法：**将共享模块的实现、写权和相应 AC 归属重新集中到单一任务，并同步重排依赖及入口解析链；若八任务骨架不可调整，应先交督导解决拆分合同冲突，不能靠不同函数名绕过模块属主规则。

[P1-3] [候选:981](F:/codist/dispatch/M5/D1/DRW-0015.candidate.md:981)、[候选:1348](F:/codist/dispatch/M5/D1/DRW-0015.candidate.md:1348) — **`modified` 不满足现行声明规则** — T02–T07 的条目均只有 `path/reason`，没有 `lines/fields`；当前 OWNERS 也没有对应任务归属。即使移除 forbidden，仍违反 [ownership.py:830](F:/codist/src/codist/ownership.py:830) 的两项条件。**修法：**源码修改走合法的单一模块属主；`pyproject.toml` 等非模块文件使用符合规则的 `writes`，或明确 owners 并补齐合法的 `modified` 范围。不要把 `modified` 当成通用写权限声明。

[P1-4] [候选:1423](F:/codist/dispatch/M5/D1/DRW-0015.candidate.md:1423) — **PRD 确认摘要算法写错** — T05/X-01 要求 `confirmation` 摘要等于 `prd_hash(正文)`；现有契约要求 `prd_digest(requirements, acceptance)`，见 [canonical.py:46](F:/codist/src/codist/canonical.py:46)、[prd_checks.py:433](F:/codist/src/codist/prd_checks.py:433)。rev21 的 digest 为 `1fd5189e…`，prd_hash 为 `e3570cc6…`，确实不同。**修法：**显式绑定现有 `prd_digest`，只更新 confirmation；测试确认后能被现有 PRD 检查器接受，以及摘要不符时退出 2、文件不变。

[P1-5] [候选:1400](F:/codist/dispatch/M5/D1/DRW-0015.candidate.md:1400) — **幂等验收命令没有对应交付物** — T05/C-04 执行 `tests.test_prd_confirm_idempotent`，该模块当前不存在，T05 的 deliverables 和 created 也未安排创建它；只有 `test_prd_confirm.py`、`test_prd_confirm_mismatch.py`。**修法：**补交该测试模块，或把 C-04 指向明确交付的幂等测试方法；绑定重复执行的退出码、被确认内容及 confirmation 不变的内容断言。

[P1-6] [候选:1748](F:/codist/dispatch/M5/D1/DRW-0015.candidate.md:1748) — **AC-131 漏掉候选集下限拒收** — T07 安排了 diff、排序、无映射及只读测试，却没有实现或验证“影响记录的 affected 不得低于候选集”。该要求明确存在于 [PRD:2657](F:/codist/prd/PRD-0001.md:2657)。既有影响检查不能自动证明它消费了新 PRD 候选集。**修法：**明确新候选集接入影响记录检查的调用路径；补“映射命中模块/组件、affected 故意漏一项→拒收”和“相等/加宽→接受”的真实消费者测试。这属于 REQ-107，不涉及范围外的 hold 自锁。

[P1-7] [候选:1218](F:/codist/dispatch/M5/D1/DRW-0015.candidate.md:1218) — **统一入口的错误退出码未写死** — T04 只禁止“未知子命令退 0”，允许退 1 等其他值；W-06 的 `--bad-flag → 2` 不能证明未知子命令也退 2。**修法：**增加未知子命令、缺必需参数的明确步骤或测试，断言退出 2；逐项覆盖统一入口与模块入口的输出及退出码，并让安装测试在清除 PYTHONPATH、离开仓库根的目录执行。

[P2-1] [候选:1975](F:/codist/dispatch/M5/D1/DRW-0015.candidate.md:1975) — **T08 执行上下文不够具体** — 干跑已要求临时副本，但机器块没有区分 init 所需空目录和其他命令所需完整仓库副本；C-09 也只写泛称“全门禁”。**修法：**在测试交付合同中列明各步骤 cwd、夹具准备和门禁清单；将 `test_m5_progress.py` 补入 deliverables，与已有 created 声明对应。

[P2-2] [干跑:4](F:/codist/dispatch/DRW-0015/dry-run.md:4) — **收据引用尚不可复核** — 文档写副本 hash、`drawing.validated` seq“记在 report.md”，但该文件当前不存在。**修法：**改为明确的待生成记录；阻塞期间记录真实失败结果，不预填成功 seq。

逐项核对结果：

1. **7 条 AC 的静态命令绑定成立。**下表均来自对应任务的 `traces.ac_refs` 和真实 `steps[].run`，与 PRD rev21 命令一致：

| AC | task | step.run.id | cmd |
|---|---|---|---|
| AC-49 | T01 | C-01 | `{python} -m codist.next` |
| AC-126 | T02 | C-01 | `{python} -m codist next --preflight --json` |
| AC-127 | T03 | C-01 | `{python} -m codist init demo` |
| AC-128 | T04 | C-01 | `{python} -m codist --help` |
| AC-129 | T05 | C-01 | `{python} -m codist prd confirm prd/PRD-0001.md` |
| AC-130 | T06 | C-01 | `{python} -m codist.claims init --write` |
| AC-131 | T07 | C-01 | `{python} -m codist.impact prd-candidates prd/PRD-0001.md` |

AC-49 的 machine 断言绑定 T01/C-02、C-03；AC-128 绑定 T04/C-02、C-03，未用裸模块或 help 单独冒充内容断言。测试尚待施工交付，静态绑定不代表验收通过。T08 复用 AC-126，命令也确实在 C-02。

2. **DAG 无环，但当前不可施工。**顺序为 `T01 → T04 → T02/T03/T05/T06/T07 → T08`。12 个模块及层均与 ARCH rev7 对应，每个模块都有 wiring 端点；PRD/ARCH pin 与账本 seq180/183 一致。机器块 scope 没有扩入 M6 或范围外 AC。真正阻碍施工的是 P1-1～3，不能以 DAG 无环代替写权合法性。

3. **没有把未实现能力声明为已交付。**build/integration、created/modified 均表达未来合同，T08 和干跑明确尚未执行。五项 handover 的既有模块承接有依据，但“都在 M4 图里”的文字不准确：`claims_store` 见 DRW-0007，`drawing_registry` 见 DRW-0012；承接也须等本图注册才生效。未发现所审文件以伪造评审、stub 或修改 AC 掩盖阻塞。

4. **统一入口合同只完成了一部分。**转发等价、help 列出五个命令、安装测试和 `[project.scripts] codist = codist.__main__:main` 均有交付安排；错误退出码及干净安装环境需按 P1-7 补实。

5. **不是只有 happy path，但覆盖不完整。**T05/C-03 有摘要不符退出 2 且不写的断言；T06/C-02/C-03 有增量保留和无确认 reset 拒收；T07/C-02/C-03 有确定性排序及“无图纸可映射”。PRD 幂等测试交付缺失、摘要算法错误、affected 下限漏验，分别见 P1-4～6。

6. **T08 已列出七入口、全量离线、门禁和计划再生步骤，但目前不能宣称可运行通过。**C-03 init、C-05 confirm、C-06 claims 写入及 C-10 内的 `plan --write` 都会写盘；C-09 若运行注册型校验也可能写盘，应在临时副本执行，init 另用空目录。C-08 为全量 discover，C-09/C-10 委托未来测试实际运行门禁和再生检查；本轮没有这些执行收据。

7. **两个已知阻塞确属图外前置问题，且不能仅靠图内承诺解除。**  
   `E_DECISION_MISSING /prd` 由 [prd_revision.py:803](F:/codist/src/codist/prd_revision.py:803) 的首图评审门要求；rev21 正式评审文件确实缺失，占位不满足当前条件。督导须取得满足现行要求的真实评审证据；涉及注册前时间要求时，不得倒填时间。  
   `E_AC_UNREACHABLE` 由 [drawing.py:739](F:/codist/src/codist/drawing.py:739) 的严格门产生，`src/codist/next.py` 确实不存在。“注册后随 T01 交付”存在启动循环：注册已被该缺失阻断。当前范围内没有合法的图内解除路径；须由督导另行确定受授权的真实实现前置路径或门禁契约调整，再复验，不能写 stub、改 AC 或关闭 strict。