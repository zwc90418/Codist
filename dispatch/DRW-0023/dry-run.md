# DRW-0023 干跑记录（rev1，未注册）

> 对象：`drawings/DRW-0023.md` **rev10** 候选稿，`drawing_hash = 915156fa…`（以机器块 `confirmation` 为准；rev1/rev2 的干跑记录见 git 历史）；
> 7 个任务 / 8 个模块 / 8 个入口 / 8 条 wiring，钉 PRD rev37 / ARCH rev29。
> 干跑方：独立只读评审通道 `codex-gpt-6.2-astra`（high），无出图上下文，全程只读，未跑套件。
> 干跑结论：**issues（暂不注册）**——10 条 P1、3 条 P2。本记录保留报告原文与逐条处置。

## 一、干跑报告原文（未改写）

```json
{
  "conclusion": "issues",
  "brief": "暂不注册。8 条 AC 的 23 个 case 都已绑定步骤与 expected，但没有可靠的 red 证据，且装配面存在可被人读出的漏洞；未越界到 M8b/M9，full 门禁结果见下。",
  "findings": "(共 13 条，见下节逐条摘录；原文在 dispatch/M8/M8A/dryrun-report.json)"
}
```

## 二、逐条处置（督导判定：全部成立，待改）

| # | 严重度 | 代号 | 问题 | 处置 |
|---|---|---|---|---|
| 1 | P1 | REVIEW-LIMIT | AC-193/c3 要「第 N+1 次 review run 在调通道前被拒」，T01 只做配置模块，没有改 review run 的裁决点 | 改图：把「自审上限裁决点」写进 T01 的 deliverables（`review.py` 的 run 前置判定），或明确它由既有 `review_checks` 承接并给证据 |
| 2 | P1 | WIRING-NEG | wiring 的 `negative.cmd` 用 `unittest…test_c1` 拼出来，跑的是「目标脚本不存在」的退出 1，不是业务拒绝 | 改图：negative 用真实存在且断言业务拒绝码的测试方法名 |
| 3 | P1 | ROUTE-CODE | W-08 把 stage 不符写成 `E_FIELD_OUT_OF_RANGE`，实际契约要 `BLOCK_ROUTE_MISMATCH` | 改图：换成真实码，或把该负例改成别的输入错误 |
| 4 | P1 | FALSE-CONSUMER | `consumes` 说的是「worker 消费全部模块」，但 wiring/测试夹具并不真的这样装配 | 改图：要么让 `worker` 的步骤真的 import 并调用这些模块，要么去掉这些 consumes |
| 5 | P1 | RESUME-EVENT | `deferred_resume` 只做「恢复提示」，但 `task.skipped` 的 `resume_after` 字段落账没有任何任务承接 | 改图：补一条「`dispatch.skipped` 事件增 `resume_after`」的交付物与步骤 |
| 6 | P1 | LEDGER-CLI | `ledger` CLI 只有 rotate/verify/recover，`view --tier` 子命令没有承接任务 | 改图：T05 的 deliverables 增 `src/codist/ledger.py` 的 `view` 子命令（net 增行数要报） |
| 7 | P1 | EARLY-ACCEPT | T03 的 `done_when` 依赖 `worker status/watch`，而 CLI 入口在 T07，前面任务「提前验收」 | 改图：调任务顺序或把 status/watch 的验收推到 T07 |
| 8 | P1 | CASE-ASSERT | 23 个 case 的 assert 只抄了 criterion 摘要，AC-193/c6（旧文件字节不变）、AC-194/c3（DSH 显式 selectModel）等没被真正断言 | 改图：逐案把可机检断言写全，不要摘要 |
| 9 | P1 | DENYLIST-DIFF | T07 只验「新增/修改」，没验「删除」与「内容变化」，也没定义只读草稿与受保护文件的边界 | 改图：写清快照 diff 的三类变化与不误拦草稿的判据 |
| 10 | P1 | SHOT-MISSING | 8 个模块的 `arch check` planned→existing 转正、`W_ARCH_PLANNED_MATERIALIZED` 的收口前置没有任务承接 | 改图：补一条收口任务（或写明由 rev30 承接并给触发条件） |
| 11 | P2 | RED-IMPORT | red 步要求测试文件不存在时跑出 AssertionError，实现上会变成 ImportError | 改图：red 步先写最小测试骨架再跑，判据改成「未实现的业务断言失败」 |
| 12 | P2 | TASK-ORDER | 散文任务表与机器块的任务顺序不一致（T05/T06/T07） | 改图：散文表按机器块重排 |
| 13 | P2 | MIN-CONTEXT | AC-186/c1 要「四类最小权威依据」，任务只写了路径，没写每类的应有内容与排除项 | 改图：把四类的**必含/必不含**写进 `expected` |

## 三、干跑之后的状态

- **不注册**：13 条里有 10 条 P1，按 `--stage full` 的口径属于「图还没画完」，注册会把返工推给施工队。
- 已写进 `dispatch/M8/M8A/NEXT.md` 的 6 组修法之外，本记录增加第 7 组「装配真实性」（第 1/4/5/6/7/10 条）。
- 下一步：按上表逐条改 `dispatch/M8/tools/build_drw0023_v3.py`（机器块由它生成），每改一组重跑
  `build_drw0023_v3.py` → `wrap_drw0023.py` → `drawing check --stage full`，直到只剩 W_ 类告警，
  再走一次干跑复核后注册。
