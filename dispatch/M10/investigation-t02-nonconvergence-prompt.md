# 独立调查：DRW-0059/T02 多轮修复为何仍不收敛

你是**只读调查员**，不是施工者或评审者。不要修改任何文件，不要跑完整测试套件，不要写 Git，不要发起派工或评审。请把完整调查报告作为最终回答输出；宿主会原样保存。

## 已核事实

- 任务：DRW-0059 rev2 / T02，AC-230/c1..c3，目标六维终态恢复：无裁决续停、拒绝不派、获准只续一次。
- 代码轮次：astra r1 FAIL 4 P1+1 P2；astra r2 FAIL 5 P1（旧反例已修、新增 4 个边界 P1 + 证据缺口）；正式 @2 `D-c0afa...` FAIL（F-03 P1、F-04 P2、F-05 P3）；正式 @2 `D-349f462a398b4233a251f54da86706c1` pass-with-notes、findings 为空。
- 督导复跑：C-04/C-05/C-06 全绿；resume+authority 33/33；八套 131 项为既有 26F+2E，28 个失败标签与 HEAD 基线 delta=0；图纸、ARCH、diff check 全绿。
- r4 是“只收尾证据、不改代码”：worker 生成五文件累计 diff 与候选 bundle，但 L1 禁写 `dispatch/**`，无法发布 canonical `task.diff`/`code-bundle.json`/report/review request；因此未发起本轮 @2，终态 propose_pending。督导已落 `proposal.decided seq=1735 decision=denied`，停止盲修。
- 五文件当前冻结哈希与行数：
  - `src/codist/supervisor_resume.py` 300 行 `a5486c43c312c637674f20a3caca6b4f683759a7ef69cad3e3a532bf4cf5bbee`
  - `src/codist/supervisor_wake.py` 400 行 `031a40f17dd1273bcefda8b73cc6ce16a3e56e73468fe94353f4531f9e615ef2`
  - `src/codist/supervisor_authority.py` 400 行 `cdb41c32945db08538a9ab274cc8349ff8a295656fd37e3605454ddc5ded03d4`
  - `src/codist/supervisor.py` 400 行 `ca2403aae51132016a66e12c708a1b266968354d97cc3853b72dcbcadaa7bbb7`
  - `tests/test_supervisor_resume.py` 516 行 `4a7b5cee05b9e6f3aa2f26ac660c530378ce4a108ae48dc8b7a65caa41553364`

## 必读材料

- `drawings/DRW-0059.md` T02 段与 AC-230
- `dispatch/DRW-0059/T02/prompt.md`
- `dispatch/DRW-0059/T02/task_guidance.md`
- `dispatch/DRW-0059/T02/astra-r1.md`、`astra-r2.md`
- `reviews/D-c0afa71d8be444589c129bb23cfa06f2.json`
- `reviews/D-349f462a398b4233a251f54da86706c1.json`
- `run/workers/2432ebb4289f4c9680a869d011a1086f/report.md`
- `run/workers/2432ebb4289f4c9680a869d011a1086f/code-bundle.candidate.json`
- `run/workers/2432ebb4289f4c9680a869d011a1086f/task.diff`
- `dispatch/DRW-0059/T02/code-bundle.json`
- `src/codist/supervisor_bundle.py`、`src/codist/code_bundle.py`、`src/codist/worker_prompt.py`、`src/codist/supervisor_preview.py`
- `dispatch/M10/defect-log.md` B27/B28/B29/B30

## 请回答五问（结论 + file:line 证据 + 可执行建议）

1. **代码收敛性**：当前五文件实现是否已满足 AC-230/c1..c3？还有没有可复现的 P0/P1？若无法静态确认，明确列出最小必要反例，不得用“看起来可以”代替判断。
2. **多轮根因**：把剩余问题归类为 A 代码质量、B 契约/设计歧义、C 评审口径漂移、D 工具链/证据路由。给出主因、诱因与权重；解释为什么每轮冒新问题、影响面如何从恢复折叠转移到裁决/唤醒/证据发布。
3. **r4 阻塞根因**：L1 `dispatch/**` 禁写与 task_guidance 要求发布 canonical 制品是否结构性冲突？`supervisor_bundle` 的 baseline/publish 路径为什么只生成本轮增量？谁应拥有累计评审输入的发布权？
4. **最小合法恢复方案**：比较 A 督导/宿主核验 worker 候选后发布 canonical bundle；B 调整任务证据路径的 denylist 例外；C 评审桥接受 run 目录候选；D 改图/新任务。给出推荐、所需授权、验收句和不得放宽的边界。不要代改代码。
5. **止损与推广**：B28/B29/B30 是否需各自独立调查或可合并为一个工具链调查？T02 受理与 T03 派发前必须满足哪些 go/no-go 条件？若建议再派一轮，明确它为什么不是盲修。

## 输出结构

结论先行（300 字内）→ 五问逐条 → 推荐方案与验收句 → 风险与不做事项。全文只读调查正文，不要写“已写入某文件”。
