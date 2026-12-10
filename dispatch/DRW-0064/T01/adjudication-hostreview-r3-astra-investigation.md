# DRW-0064/T01 第三轮修复后正式复核裁决：转 codex astra 再调查

## 结论

零改动官方 HostReview 派工 `D-8aace9bf4b3446e7b2d712757c0791d1` / run `306c41169b8e432bbe0917db50e55c89` 已在 seq 2144 以 `propose_pending` 结束。正式报告已完成并通过 `codist.review check`，结论为 **fail（P0=0、P1=2、P2=3、P3=1）**。

上一轮五项技术 finding（F-01/F-02/F-03/F-04/F-06）均已关闭且未复发，但出现四条新的同类入口/可见性 finding。按操作员第三轮授权后的止损要求，**停止盲补，不自行开第四轮修复**；批准再次转入 `codex / gpt-6.2-astra / xhigh / 只读` 独立调查。本裁决不是受理，不授权生产修改、T02、P2 豁免、证据豁免或 REQ/AC 变更。

## 已核验事实

- 唤醒包 SHA-256 `7b1f0be828e91e3bcc8cda5e84442f00a507fec59b158ed334b7e3499a5db789` 与通知一致，已归档为 `run/supervisor/wake_packet.handled-20261209T161610Z.json`。
- 终态信封：`run/inbox/306c41169b8e432bbe0917db50e55c89.done.json`，账本 seq 2144 绑定其 SHA-256 `bb3c639d4dfbdcdf620c4ac86dd250ac02e713cc462bc953e80ab0d387873ec3`。
- 终态提案：`terminal:52a90cb6802fd5ae34ffaafa9a542e7abcf2b6932675128c4fe3966d826dde88`。
- 督导裁决：`terminal_resume(continue)`，seq **2145**，`allowed=true`；请求文件 `resume-request-hostreview-r3-astra-investigation.json`。
- 正式报告：`reviews/D-8aace9bf4b3446e7b2d712757c0791d1.json`，20,743 B，SHA-256 `18b38317d08cfe8e2157540f4e24602e01cb6d6160442a193518b9c3cc8e44df`；回执 `status=completed / ok=true / exit_code=0`；`codist.review check` 退出 0。
- 报告输入绑定 30 路径累计包 SHA-256 `16d25989625675b05ffdba8d23f13684d36a632c41f9bbd8c0d3ea856b3fb599` 与 U=0 diff SHA-256 `96a7aa40aef7ba9752ff9ebc40fd7f8b1b7c35c6ff2cfbe5bab195f867c2a890`。
- 复核段宿主后检报告 `POSTCHECK_ERRORS=0, POSTCHECK_OVERALL_OK=True`：31 项文件记录逐字节匹配，1,109 个受保护对象零意外差异。
- `doctor --preflight supervisor` 在归档唤醒包后通过。

## 待调查 finding

| ID | 级别 | 定位 | 问题 |
|---|---|---|---|
| F-01 | P1 | `src/codist/dispatch.py:533` | 派工影响面门在已取得锁内可见前缀后，又把物理全链交给 `impact_gate`；隐藏注册可改变请求时点的放行结果。 |
| F-02 | P1 | `src/codist/supervisor_wake.py:238` | 常驻静默/超时回收追加 `dispatch.ended` 后，在该终态于当前截止点仍不可见时即清空 active、结算预算并可能停止循环。 |
| F-03 | P2 | `src/codist/review.py:1311` | `review tick` 锁外按 `review-clock.json` 判退避，锁内追加 `review.requested` 时又由账本另取有效时间，未在锁内重比较 `next_due`。 |
| F-04 | P2 | `src/codist/grant.py:186` | 授权撤销丢弃物理历史，仅按可见 revoked 集合去重；生效前屏障下同截止点重试可重复落账。 |
| F-05 | P2 | `drawings/DRW-0064.md:105` | C-01 实施前退出 1 的可复核原件仍缺；当前绿输出与鉴别器测试不能替代历史红证。 |
| F-06 | P3 | `src/codist/scope_drift.py:286` | 工作区审计职责迁移落在操作员授权的未声明实际写集；图纸声明写集仍未包含该路径。 |

## 是否超出上一轮 astra 调查边界

**督导判断：共同根因判断仍成立，但本轮已超出上一轮调查给出的具体文件级方案与收敛证明边界。**

依据：

1. 上一轮调查正确指出“持锁入口后续判据取得另一份事件集合”，并建议新增入口登记契约；但其推荐文件清单没有覆盖 `dispatch.py` 与 `grant.py`，第三轮实施的七项定向测试也没有交付它建议的“实际写点—入口登记—真实入口测试”三集合核对门。
2. 本轮新 P1 说明仅修已点名的 closure/adhoc/submit 等入口不足以封闭全仓写入口；`dispatch` 与 `grant` 是同一机制在未枚举入口上的再现。
3. 因此不宜把问题归为调查结论错误，也不应再按新 finding 逐点补丁；需要重新做**全入口清点、统一契约落点与可机器证明的覆盖闭环**。

**怀疑方向（待 astra 验证，不当成既定结论）：** T01 的时间/可见性不变量仍主要靠各入口手工拼接和手列测试矩阵维持，缺少一个共同写入口或共同判据层来强制“授权决定、业务事实、幂等判断、事件盖章”消费同一连续可见前缀；physical suffix 的分类与 hidden same-key 处理也未形成统一契约。这会导致修复一条入口后，另一条未登记入口继续暴露同类偏差。

## 调查任务与边界

调查必须回答：

1. 逐条判定六条 finding 的真伪、严重度与最小触发序列；误报须给出可复核反证。
2. 对照上一轮调查与第三轮实际改动，解释为何 `dispatch.py`、`supervisor_wake.py`、`review.py`、`grant.py` 仍漏出，以及建议的入口覆盖门为何未形成闭环。
3. 静态清点所有可写账本或推进状态的公开 API、CLI、tick、恢复与回调入口，列出实际写点、观察截止点、锁内有效时刻、业务幂等键、隐藏同键处理与现有测试绑定。
4. 给出文件级方案 A/B，重点判断能否用既有模块和当前行数预算实现统一契约；不得靠分号压缩、删注释、放宽校验器或新增未登记模块求绿。
5. 给出能证明收敛的测试矩阵与机器门：必须覆盖未登记裸写、未覆盖包装器、物理全链误传、锁外选时后仅盖章、隐藏同键重入、显式空参数和历史证据诚信。
6. F-05 只确认当前证据状态与合规处置边界，不重复大规模文件搜索；任何证据豁免或验收义务变更均须操作员单独授权。
7. F-06 评估该 P3 是真实契约问题还是已授权实际写集的披露问题；如需图纸 amend 或影响后续受理，明确最小合法路径。

调查只读：不改源码、测试、账本、注册表、图纸、正式报告、配置或 Git；不跑测试套件，不起嵌套 worker/reviewer，不推进 T02。

## 派发方式与留痕

官方 `supervisor adhoc run --readonly` 的 worker 组无法合法选择操作员指定的 codex astra；为不改动真实施工通道梯子，本次继续按督导篇 §3 的降级派工口径，以受管后台任务直接运行 `codex exec --model gpt-6.2-astra -c model_reasoning_effort="xhigh" -s read-only`。

- 提示词：`dispatch/M10/investigation-t01-hostreview-r3-prompt.md`。
- 调查产出：`dispatch/M10/investigation-t01-hostreview-r3.md`。
- 原始日志：`run/t01-astra-investigation-r3-20261209/`。
- 开始、结束、退出码、提示词与产出 SHA-256 在完成后补入 `dispatch/M10/status.md` 和问题记录。

## 后续

调查结果回来后，由督导结合当前代码、契约、证据链与修复成本裁决；不得把调查建议当命令直接照办。T01 仍未受理；F-05/C-01 仍 open；PR #6 未更新、不合并；T02 未授权。
