# M9 收口班 · 暂停状态说明（2026-11-29T00:30）

> 操作员指令：**本轮（`DRW-0043/T02`）跑完后先停**——agy 额度不足；操作员已派独立调查 worker
> 查「codex 作为 worker 时如何自审查 reviewer」。本文件只记录停机点与续跑入口，不改任何判定。

## 1. 停机时的硬事实

| 项 | 值 |
|---|---|
| 账本 head | seq **1127** `drawing.closed DRW-0043` |
| Git head | 本轮提交（`DRW-0043/T02` 验收）之上无未提交的验收产物 |
| 在途派发 | 无（看门狗已退出，未再起） |
| 督导进程 | 无（不重启） |
| P2 余量 | **23 条 open**（本轮 +1：`D-0ab6efd0…:F-02`） |

## 2. 本轮已完成（`DRW-0043`）

1. `DRW-0043/T02` 两轮自审：r1 `pass-with-notes`（F-01/F-02）→ r2 `pass-with-notes`
   （三透镜 accepted、0 P0/P1、F-01 已核销、F-02 转债务、F-03 为 P3）。
2. 督导按 `report.md` + 评审记录（`codist.review check` → `records=ok`）验收：
   seq 1123 `dispatch.ended` → 1124 `task.completed` → 1125 `review.requested` → **1126 `task.accepted`**。
3. `codist.drawing close drawings/DRW-0043.md` → **seq 1127 `drawing.closed`**。
4. 唤醒包 `stage=close` 是已知假收口（`missing_projection: REQ-169`，head_seq 1126 最后一条是
   `task.accepted`、图纸当时未关）；已归档到
   `dispatch/M9/supervisor-runtime-archive/20261129-0025-drw0043-t02-fake-stageclose/`，
   未执行里程碑收口。

## 3. 已经登记好、但尚未派工的图

| 图 | 任务 | 承接的 P2 | 状态 |
|---|---|---|---|
| `DRW-0044` rev1 | `T01` | 8 条：`D-24d8b225` F-05/F-06、`D-ceeceaf8` F-32-01/02/03、`D-c8f3d106` F-01、`D-5c37a92c` F-01/F-02 | 已注册、已入队（pending），未激活 |
| `DRW-0045` | 待建 | 11 条：队列/租约/adhoc/`next_model`，加 `DRW-0042` 复审 P2（`D-7b71a743…:F-02`）与本轮 `D-0ab6efd0…:F-02` | 未建 |

> `DRW-0044` 标题写「9 条 P2」，实际承接 **8 条**（笔误只影响标题文字，不影响 scope/AC/任务块）。
> `DRW-0043/T01` 已 `task.skipped(superseded_by=DRW-0044/T01)`（seq 1118），不阻塞 0043 收口。

## 4. 通道结论（调查 worker 已复核，替代原「可能修法」）

- `network_access=true` 在本机确实生效（`CodexSandboxOffline`→`CodexSandboxOnline`），但**不足以跑通**：
  同一公开 HTTPS 探针在宿主 401、在在线沙箱仍报 TLS 凭据错误。
- 把嵌套 `CODEX_HOME` 放进工作区只解决目录写权限；**把认证文件放进 worker 可写目录等于向 worker 暴露凭据**，不可接受。
- `agents.json` 的 `argv` 只有 `custom-cli` 分支使用，原生 codex 走固定 argv（`channel_adapter.py:210`）。
- 结论：**worker 内起评审这条路整体不可救**（不是配置问题）。正解是「worker 发起请求、宿主执行评审」：
  由起 worker 的宿主进程（`channel_adapter.execute()` 生命周期内）代跑 `codist.review run`
  （宿主网络/宿主 `CODEX_HOME`/只读沙箱），结果落 `reviews/<dispatch>.json`，worker 轮内读结果继续。
- 落地边界：请求必须绑定 `dispatch_id`/`run_id`/自审轮次/制品 sha256；轮次 ≤ `max_self_review_rounds`；
  评审预算独立计；worker 等待期要有 `review_pending` 免 stall 判据与硬超时。
- 该修复会**恢复 codex 作为 worker**；`config_digest = 9565fcea…`（agy 优先）只是绕过，届时换回 codex 优先。

## 5. 评审统一（M10 待办，不在 M9 范围）

文档类评审（PRD/ARCH/图纸/里程碑）目前 `codist.review run` **不调模型**（`findings=[]`、结论硬编码、独立性 false），
真实评审靠 astra 出 markdown + 人抄记录，注册门还认占位（`require_record` 21 处引用）。
统一路线：L1 传输（请求→宿主执行→回执）+ L3 文档三透镜 + L4 占位退役，共 4–5 张图；
**M9 收口前不碰文档评审门**，否则收口依据失效。

## 6. 收口剩余清单

1. `DRW-0044/T01`（8 条）→ 关闭。
2. `DRW-0045`（11+2 条）→ 关闭。
3. `codist.closure check --milestone M9` 清零。
4. ARCH rev48：7 个 `planned` 模块转 `existing` + ratchet 重冻。
5. `docs/teaching/M9.json`；`docs/plan.milestones.json` 的 arch pin（现停 rev34）。
6. 里程碑收口；更新 `docs/HANDOFF_TWO_MACHINES.md`。

## 7. 续跑入口

1. 确认 `run/supervisor/` 无遗留 `wake_packet.json`（本轮已归档并删除）。
2. 需要继续派工时：`py -X utf8 scripts\supervisor_watch.py --timeout-s 7200` **挂受管后台任务**，起完立即结束回合。
3. 先做通道修复图（代码评审桥），再派 `DRW-0044`；`DRW-0045` 随后重建并注册。
