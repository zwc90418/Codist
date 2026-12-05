# 评审任务：DRW-0017 / M5B R2 施工轮（第 2 轮，验收修复）

你是独立评审（codex，`gpt-6-astra`，reasoning high）。只读仓库、只写两个评审产物；
**不要改任何代码、测试、图纸、账本、文档**。

基线：上一轮结论 `reviews/DRW-0017.rev1.review.r1.json`（fail，6 p0 / 1 p1 / 2 p2）。
本轮 worker 已按 `dispatch/M5B/R2/T01/decision2.md` 修复，收据在
`dispatch/M5B/R2/T01/receipt.md`（§“第 1 轮评审处置”）。

## 1 必须做的两件事

### A 逐条验收 RV-03…RV-11

对每一条：**修复是否真的成立**？用你自己的复现命令验证，不要只看收据。给
`fixed` / `not_fixed` / `partially_fixed` 三态；`not_fixed` 与 `partially_fixed` 一律按原
severity 重开（RV-08 仍 p1，RV-10/RV-11 仍 p2）。

重点复查（worker 声称已改）：

- RV-03：未注册 ARCH + 读不到钉住版本 PRD → 必须 block（`E_ARCH_REQ_UNREADABLE`）。
- RV-04：必须按 `ARCH.prd.rev` 从 `prd/REGISTRY.json` 取 `prd_hash` 并重算比对；正文改版
  含 `REQ-999` 必须 `E_ARCH_PRD_MISMATCH`；一致时 0 block。
- RV-05：`do` 占位词、green 的 `expect="maybe"`、red 的 `expect` 不点名真实边、
  red 的 `expect_exit=0` 必须各自被拒；完整 green/red 通过。
- RV-06：`error_code=FAKE_CODE`、`infrastructure.owner=no_such_module`、`kind=test` 指向
  `created` 但磁盘无文件 → 必须拒。
- RV-07：`do="use requests for HTTP"` 与 `run.cmd` 的 `pip install requests` 至少一处
  必须 `E_TECH_SUBSET`；判定边界写进 docstring 与测试。
- RV-08：真实 ARCH rev15 下，含 `python -m unittest`、`json`、`pathlib`、`subprocess`、
  `codist.*`、`{python}` 的 @7 图必须 0 个 `E_TECH_SUBSET`。
- RV-09：`tests.test_m5b_checks.test_no_creator_rejected`（类方法）必须被判不存在；
  `tests.test_m5b_checks.CreatedCoverage.test_no_creator_rejected` 通过。
- RV-10：`modules=[m1,m2]`、只有 m1 有路径 → 必须点名 m2 不可达。
- RV-11：c4 断言整张 @7 夹具 0 finding；c6 真构造 red + 真实边；DeliverableIndex c3
  分别覆盖 owner/reason；TechSubset c3/c4 真构造“两种实现”和“改 ARCH 留决定记录”。

### B 查有没有“修一条、坏一片”

本轮 worker 还改了这些**上一轮没授权的测试文件**：

```
tests/design_chain_support.py
tests/test_arch_e2e.py
tests/test_arch_register.py
tests/test_artifact_review.py
```

逐个看 diff：只允许“跟随新行为改夹具/期望”（例如 arch 现在会 block 读不到 PRD、
review 文件名支持 `.r<n>`），**不允许**删用例、放宽断言、把 block 期望改成 warning、
或跳过某条路径。任何放宽都按 p0/p1 重开并写进 finding。

## 2 还要确认

- `git status` 里只应有被授权文件（5 src + 1 新测试 + 授权扩围 + 上述 4 个测试）；有没有
  偷偷改 PRD/ARCH/图纸/账本/reqdiscuss？
- `docs/DRAWING-CODES.md` 与 `terminal_rows()` 是否仍逐字一致；`docs/capability-baseline.json`
  的条数/认领/摘要是否自洽（新增码有没有漏登记）。
- `py -m unittest` 是否 2458 OK（自己跑或核对日志都行）；`drawing check --stage full`
  与 `arch check` 是否仍 0 block。
- `@6` 过渡注册口仍是督导裁决，不因本轮变化；但确认没有把它伪装成“已强制 @7”。

## 3 输出

1. `reviews/DRW-0017.rev1.review.r2.json`：形状同 r1，另加
   `"previous": "reviews/DRW-0017.rev1.review.r1.json"` 与
   `"dispositions": [{"id":"RV-03","state":"fixed|not_fixed|partially_fixed","evidence":"..."}]`。
2. `reviews/DRW-0017.rev1.review.r2.md`：结论先行；先列仍未修完的，再列已修的。

## 4 口径

- 只有 p0/p1 存在 → `conclusion=fail`；p2 必须有 owner 与到期。
- 不确定写“判不了 + 缺什么证据”，不要猜。
- 不要 commit、不要碰 `ledger/`、不要改代码。
