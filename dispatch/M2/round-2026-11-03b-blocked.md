# 第 5 轮 blocked：DRW-0005 rev3 注册后 codex P1（EP-05）

> 状态：**R2 的注册动作已完成，但评审未闭合**。rev3 已写入账本（`operator.override` seq 111、`drawing.validated` seq 112），不能原地改写；修这条需要 **DRW-0005 rev4 + 一条新的 `operator.override`**，本轮授权只覆盖 rev3 + 一条 override，因此停在这里等 operator。

## 1. 缺什么授权

1. 允许把 `drawings/DRW-0005.md` 升 **rev4**（在 rev3 已注册、M2 已冻结的前提下）。
2. 允许为 rev4 再写 **一条** `operator.override`（`scope` 精确 `{"drawing_id":"DRW-0005","revision":4}`；理由：修 rev3 注册后 codex round5d 的 P1）。
3. 授权边界建议写明：只此一条 override、只改 DRW-0005、不改其它图/里程碑；rev4 的 `drawing.validated` 是注册事实。

> 没有这两项授权，任何对 `drawings/DRW-0005.md` 的改写都会触发 `E_REVISION_REWRITTEN`（同 rev 不同 hash）或 `E_MILESTONE_NOT_READY`（M2 冻结），并且会违反“只写一条 override”的边界。

## 2. 卡在哪条规则

codex round5d（`F:\codist-review-evidence\round5d-codex.md`）P1：

- `drawings/DRW-0005.md` 的 **EP-05** `invoke = {python} -m codist.prd check prd/PRD-0001.md` 与 `drawings/DRW-0002.md` 已登记入口完全相同；把 `created_by` 记成 T03 只是把既有入口换属主，属于 `11-creator-relabeled` 的变体，不是新能力入口。
- EP-05 实际承载的是 `prd_checks.check_consistency`（PRD 确认摘要检查），**不是 REQ-62 的交付物追溯**；REQ-62 的判定在 `drawing_selfproof.check_deliverable_trace`（属 T02），本图没有为它建真实入口面。
- 因此 `reviews/DRW-0005.rev3.md` §3 #5 的“入口真实性已关闭”已撤回；rev3 的 `@3` 0 findings 只证明“按当前声明自洽”，不证明 EP-05 的创建者语义成立。

另有两条 P2（不阻塞 rev3 注册，但 rev4 应一起修）：

- W-04/W-05/W-06 的 `negative` 用 `--stage bogus` 退 3，失败在参数解析阶段，目标检查器调用次数为 0；不能证明“断开该 wiring 后负例失效”。rev4 应换成针对目标规则的反例（合法参数 + 会让目标规则报错/拒绝的输入）。
- `src/codist/drawing_selfproof.py`（REQ-62/REQ-69 的主要实现）仍未进 DRW-0005 的交付物清单；rev4 应补一条交付物（可归 T02，`req_refs` 至少 `REQ-62`/`REQ-69`），并考虑是否补 `architecture.modules` 与接线。

## 3. 改哪几个文件

| 文件 | 改什么 |
|---|---|
| `drawings/DRW-0005.md` | rev4：重做入口/接线。二选一：① 为 REQ-62 的交付物追溯建**真实独立入口面**（`drawing_selfproof.check_deliverable_trace`，created_by=T02），并给 `prd_checks` 一个不冒充新入口的真实归属；② 如实把 EP-05 登记为既有入口的引用（created_by 写原创建者，`resolution_by` 写本图属主），并证明它承载的能力。W-04/05/06 换真实负例；补 `drawing_selfproof.py` 交付物。 |
| `dispatch/DRW-0005/dry-run.md` | 追加 rev4 段：缺口编号 + 逐条处置（P1、W 负例、drawing_selfproof 交付物）。 |
| `drawings/DRW-0005.rev4.json`、`drawings/REGISTRY.json`、`ledger/current.jsonl` | 注册 rev4 自动产生（`operator.override` → `drawing.validated`）。 |
| `reviews/DRW-0005.rev4.md` | 注册前评审记录：机器结果 + 逐条意见 + 结论 + 授权来源；必须明确回应 round5d P1。 |
| `docs/PROGRESS.md` | `py -m codist.plan --write` 派生后提交。 |
| `docs/TODO.md` | 关闭本条 block；更新 rev4 结果。 |

## 4. 验收判据

1. `py -m codist.drawing check drawings/DRW-0005.md --stage full --require-checks --json` → `[]`、exit 0。
2. 再跑一次 → `[]`、账本事件数不变（幂等）。
3. `py -m codist.ledger verify --full`、`py -m codist.plan --check`、`py -m codist.claims check`、`py -m codist.sources check --prd prd/PRD-0001.md` 全部 exit 0。
4. 9 张图 `--stage list` 全 pass；`py -m unittest discover -s tests -t .` 全绿。
5. codex 只读复审（`round5e-*`）无未处置 P0/P1；EP-05/新入口的 `created_by` 语义必须被明确接受，而不是靠“新 id + 同命令”绕过。
6. 账本只新增 rev4 的一条 override + 一条 `drawing.validated`；不改 seq108 的 M2 收口事件、不改其它图。

## 5. 当前可复核事实

- `operator.override` seq 111：`role=supervisor`、`id=operator`、`scope={"drawing_id":"DRW-0005","revision":3}`、`capability_ref=operator@2026-11-03T13:31+08:00:authorize-DRW-0005-rev3#milestone-override`。
- `drawing.validated` seq 112：`drawing_id=DRW-0005`、`revision=3`、`drawing_hash=df168b594d42988f21dfab4b03e122ca8092cf4408db9b67074d151a2278e352`。
- rev3 full check：`[]`、exit 0；幂等复检事件数保持 112。
- 全量测试：1123 tests OK（注册前后各一次）。
- 以上是“rev3 按当前声明自洽”的事实，**不是 P1 已闭合**。
