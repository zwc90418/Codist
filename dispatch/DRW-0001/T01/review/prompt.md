# 任务：审查 codist 施工图纸 DRW-0001 rev3

仓库 `F:\codist` 是工具 codist 本身的仓库（Python 3.12，仅标准库）。它的链条是：需求讨论 → PRD → 里程碑 → 图纸 → 派工 → 评审。现在要审的是第一张施工图纸。

## 必读

- `drawings/DRW-0001.md` —— 被审对象。正文给人读，末尾 ` ```codist-drawing ` 机器块是权威。
- `prd/PRD-0001.md` —— 它钉住的需求契约（机器块在文件末尾；重点 REQ-04、REQ-37、REQ-42 与 AC-06、AC-07）。
- `reqdiscuss/codist/DRAWING.draft.md` —— 图纸字段契约与错误码表。
- `src/codist/drawing*.py` —— 校验器实现（46 个错误码）。
- `AGENTS.md` —— 项目硬规矩。
- `src/codist/ledger.py`、`src/codist/plan_model.py`、`src/codist/plan.py` —— 现状代码，用来判断任务是否真能执行。

## 已知背景（不必重复报告）

- 该图已通过 `python -m codist.drawing check`，46 个错误码全绿。
- rev1 干跑报过 3 处矛盾（red 步骤要求退出 0、`--full` 归属前后不一、缺 `-m codist.ledger` 能走到的入口模块），已修。
- rev2 干跑真实现了 T01：六步全部按 `expect_exit` 落地，246 条测试通过，报出 1 处缺口（切段后 `plan_model` 只读 `current.jsonl` 丢事件），已由新增 T04 修掉。
- 因此：不要再报这三处，也不要报 T04 那处。

## 我要什么

找出**仍然存在、且会让 worker 卡住或做错**的问题。逐项检查：

1. **合同自洽**：同一事实在多处是否一致（modules / authority_of / wiring / entrypoints / steps / done_when / forbidden / traces）。
2. **可执行性**：每条 `steps[].run.cmd` 真跑能不能得到 `expect_exit`；每个交付物有没有主；`done_when.evidence` 能不能证明 `expected`。
3. **判据可确证**：有没有"靠口头/靠异步"的判据混进来。
4. **越界与冲突**：T01 / T02 / T04 的改动范围与现有代码现状是否冲突（去读真代码判断，不要凭猜）。
5. **需求缺口**：图纸做了但 PRD 没认领的；或 PRD 要求了但图纸没有任务承接的。

## 输出（中文，结论先行）

一张表，列：`| # | 位置 | 现象 | 依据（文件:行） | 建议修法 | 分类 |`

- 分类只能是 `图纸要调` 或 `需求没想`。
- 只报能指到具体文件或行的，不要凑数；没问题就直说没问题。
- 最多 12 条，按严重度从高到低排。
