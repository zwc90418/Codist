# 独立只读评审：DRW-0019 rev5（M6，修 5 条补审 finding）

你是独立评审者，**只读**。不要跑测试套件（会挂死）、不要改任何文件、不要写账本。
仓库根：`<repo>`（用 `-C <repo>` 启动）。

## 被评对象

- 图纸：`drawings/DRW-0019.md`（`codist/drawing@7`，**rev5**，M6）
- 补审输入：`reviews/DRW-0019.rev4.review.json`（`fail`，P1×3 + P2×2）
- 干跑：`dispatch/DRW-0019/dry-run.md` 的 `## rev5 干跑` 段
- 修改的验收：`tests/test_review_channel.py`、`tests/review_channel/probe.py`、
  `tests/test_skills_inventory.py`、`tests/fixtures/skills/teaching-missing/SKILL.md`
- 修改的教学：`skills/codist-prd/SKILL.md`
- 上游：`prd/PRD-0001.md`（rev33，重点 REQ-19 / REQ-127 / REQ-142 / REQ-143 / REQ-146）、
  `arch/ARCH-0001.rev19.md`、`prd/REGISTRY.json`、`ledger/` 的注册事件

## 必查事实（逐条给结论）

1. **版本与 pin**：`revision: 5`；顶层 `prd` 与三条 `traces.prd` 都是 PRD rev33
   `133accf1…`；`architecture.arch` 是 ARCH rev19 `9377c816…`。与 `prd/REGISTRY.json`、
   账本 `arch.registered` 事件一致。
2. **confirmation**：`by="supervisor"`、`capability_ref` 写明
   `operator@2026-11-15T23:40+08:00` 的授权、`at` 带时区、`drawing_hash` 与重算值一致；
   键是 `@7` 闭集（by/at/drawing_hash/capability_ref）。
3. **F1**：T03 新增 C-13 `SkillTeaching`，覆盖提交材料、签署权限、P2 移交、未裁决
   argue、waive 权限、type/worker_type 匹配；`skills/codist-prd/SKILL.md` 真的教了
   这些（不是只在测试里断言）；反例夹具能证明判据非恒真；提交四件在注册之前。
4. **F2**：不再以「REQ-127 的 type 闭集里没有 code」排除 code；T02 C-09 与
   `Reuse.test_c3_code_review_via_unified_entry` 经统一入口 `review.main` 的
   `run --type code` 复用同一配置/探针；缺 code 声明时退 2；消费前置写清 T07 不满足
   就由 DRW-0016 repair。
5. **F3**：单轮预算与重试预算分开；`Budget` 绿半边断言配置闭集、重试耗尽后不再
   attempt、单轮次数 ≤5；wall 上限的运行时拒绝是 C-12 红合同，图纸与干跑都**没有**
   声称它已通过；worker 侧「3 次 / 90 分钟」明确顺延 M7 的 DRW-0020/0021 并写交接
   条件，没有在本图实现。
6. **F4**：T02 C-10 把 `tests.test_review_channel.Negatives` 纳入
   `done_when.evidence`，并断言 W-03/W-04/W-05 的 exit 2 与首行错误码。
7. **F5**：C-11 的 `TickEvidence` 从独立夹具副本出发，断言第一次 tick 新增请求、
   第二次不新增；C-08 不再以 exit 0 冒充“到点重试”；干跑在 `%TEMP%` 副本执行，
   真仓库夹具不被写。
8. **冻结面**：scope / milestone / 任务 id / AC·REQ 集合与 rev4 一致；除 5 条
   finding 明确要求的地方外，任务正文/步骤/traces 逐字保留；没有把 red 改绿、
   没有删断言或 case；没有新增未登记码；没碰 `prd/ arch/ ledger/ src/` 与其它图纸。
9. **干跑**：33 条步骤逐条有 cmd/exit/摘要；缺口编号唯一、逐条处置；`rev5` 与
   `drawing_hash` 前 8 位 `202157f3` 出现；C-07 的 `E_PROGRESS_STALE` 处置是否诚实
   （不手改 docs/、不声称已通过）。
10. **可验证性**：每条 AC 的机器证据能落到真实命令/测试目标；新增测试不是恒真；
    红合同（C-12）的失败原因与断言一致（当前 `probe` 试完 5 组）。

## 评分口径

- 只登记 findings，不改文件；P0/P1/P2/P3 分级。
- 结论必须是 `VERDICT: pass` 或 `VERDICT: changes-requested`，并给
  `P0=n P1=n P2=n P3=n`。
- 每条 finding 给 `path:line`、问题、证据、修法；不要给“建议优化”式的 P3。
- 不跑 `unittest`、不跑 `codist.*` 命令（只读文件与 git diff 可以）。

## 输出格式

```
VERDICT: pass|changes-requested
P0=… P1=… P2=… P3=…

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
