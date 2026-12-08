# DRW-0064/T01 rev3 r4 终态评审缺口与最终证据收尾裁决

## 结论

`D-af936a14e16f4b44af7f3c7de308584a` / run `630bbaecf2a94c51b1029f4660f23473` 已完成 r4 修补并官方结束于 seq 2069，`terminal_state=ready_to_accept`，但同派工 `@2` 报告与 `run/workers/<run_id>/receipt.json` 均不存在。当前**不得受理**，也不得手改信封、收据、报告或账本。

本裁决批准一次**只读证据收尾派工**：退役上述已结束 attempt，按当前 Git HEAD 重建 T01 累计 bundle 并暂存，由新 worker 在活动派工内请求一次官方 HostReview；门禁与正式报告通过后，由官方督导完成 `completed → reviewing → accepted`。本裁决不是受理。

## 证据

- 唤醒包 `run/supervisor/wake_packet.json` 的 SHA-256 为 `00d387d7a297a472e6380b51116b355451ae5c6d5f37b219b4606775ca59deb3`，与通知一致；trigger=`E_SUPERVISOR_WAKE_INVALID`，原因=`no @2 report binds this dispatch and task`。
- `run/inbox/630bbaecf2a94c51b1029f4660f23473.done.json` 的 `report_path`、`receipt_path` 均为 `null`，notes 为上述缺报告原因；该信封 SHA-256 `1daa070f463902ccac3314ea2724bb9c5f429180f0bc588f486aebf814c26030` 已绑定 `dispatch.ended seq=2069`。
- r4 guidance 最后一段要求 worker 不请求宿主评审、由督导在 worker 结束后跑 HostReview；但 `HostReview` / `BundleProducer` 的活跃派工检查拒绝已结束派工，且 `worker_receipt.terminal_evidence` 要求已绑定信封必须带非空 report/receipt 路径。因此“结束后补报告”不能合法修复本次终态。
- 当前任务仍为 `DRW-0064 rev3/T01 active`，ledger head=2069，无在途派工；Git HEAD=`7b47672d2716c5dbdc1c7efa8d16d7e01ab04624`。
- T01 的权威累计基线是 pre-r6 持久基线 `D-214306301b024832bbbf64de2ecb6d7d` / run `9193de0eefef457c8c347c0a104ed488`，不是当前 Git HEAD；相对 HEAD 会把 19 条前置阶段 WIP 误算为 T01 变更。按旧正式 bundle 的 24 条 changed 封闭集重建，当前 r4 六条改动均在该集合内。

## 裁决与边界

1. 归档已核验唤醒包和旧 bundle/diff、旧桥请求/回执；不删除历史证据。
2. 用官方 `_format_file_diff`、`code_bundle.build_bundle/verify_bundle` 与 `HostBundleState.record_published_bundle`，相对 pre-r6 持久基线重建 53 条 declared、24 条 changed 的 T01 累计包；`undeclared=[]`，实时架构与绿门禁必须通过。相对 HEAD 的 43 路径包已保留为失败证据，不用于最终评审。
3. 通过官方 `task.activated` 退役 `D-af936a14…`，再在最新 ledger head 调用 `stage_cumulative_bundle`；之后不得修改工作区，直至派工消费。
4. 新派工只允许：复跑 C-01–C-08、保存原始输出、在运行目录写 `review-request-1.json`、等待并核验官方 `review-result-1.json`、写 `report.md`。不得改任何生产/测试字节，不写 Git、账本、注册表、图纸机器块、正式报告或 canonical bundle/diff。
5. 正式报告只有 `pass` 或 `pass-with-notes` 且无未解决 P0/P1 时才可写 `STATUS: done` 并正常退出；否则写 `STATUS: blocked` 与 `terminal.json(propose_pending)`，停止盲派。
6. 若最终报告出现 P1，按 `investigation-t01-repair-recurrence.md` §9.3 止损：已覆盖 T1/B/C 入口转方案 B 交操作员；未覆盖入口只允许补登记一次；F/K/L 族按 D-2 处置。不得再开逐条补丁轮。
7. 操作员终点不变：T01 正式 accepted 并完成强制 GitHub 同步后停止，不派 T02、不继续 M10B。

## 授权引用

沿用 `operator@2026-12-07T10:58:12-05:00:m10-review-notification-continue-and-resume#DRW-0064/T01` 的无人值守续推授权；不扩大图纸范围，不豁免 accept、评审、合并或四禁区门禁。
