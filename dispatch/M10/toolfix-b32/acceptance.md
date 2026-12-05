# B32 验收记录

## 结论

**验收通过（pass-with-notes）**。独立评审 `dispatch/M10/toolfix-b32/astra-r6.md`（SHA-256 `b7c8a967cab49a8a0da9b0d23f3ca8a65ad69b932459ad8a4b2220f8c13a8e7b`）确认：

- F-04、F-05 与风险 6.1/6.2/6.3 关闭。
- F-06 在设计 §10 的明确定义的有界故障模型内关闭。
- P0=0 / P1=0 / P2=1 / P3=0。

督导独立复跑 `run/76-r5-supervisor-bundle.out` 至 `80-r5-supervisor-diff-check.out` 全部退出 0：bundle 25/25、state 7/7、ARCH 退出 0、T02 `verify_bundle` 退出 0、精确 diff check 退出 0。

## 实现与证据

- `supervisor_bundle.py` 保持 400 行，`supervisor_bundle_state.py` 保持 398 行。
- T02 五文件、累计 bundle（`0e664055…`）与 diff（`10eeebe0…`）前后逐字节不变。
- 红→绿证据：`run/69-r5-red.out` 的 11 个目标子例失败；`run/70-r5-unittest-bundle.out` 25 项通过；`run/71-r5-unittest-bundle-state.out` 7 项通过。
- 正式 `cs-* → wrap_execute → ca-*`、Windows 锁、冷重放评审累计 1 次、round 2/3、请求首绑、未知结果禁重跑与只读快照门禁均保留。

## 有界故障模型

累计派工的有效证据载体为 `{内存标记 M, 签名授权 ca-*, 签名基线 bl-*}`。三者至少存活其一时，缺失或不一致必须 fail-closed。三者同时灭失且无内存标记时，现有冻结 schema 与 `baseline_doc=None`/未注册普通派工不可区分；该边界由设计 §10 显式接受，不宣称绝对安全。

## P2 收口债

`B32-P2-MAC-CLASSIFICATION`：共享验签入口对非 ASCII 伪 MAC 直接调用 `hmac.compare_digest`，可能抛 `TypeError` 而非约定的 `E_REVIEW_RECORD_STALE /host-state`。拒绝仍在扫描前、累计制品仍受保护，不阻塞 B32 验收。

- owner：supervisor
- due：M10C 开工前
- 修法：在共享验签入口先校验 MAC 为 64 位 ASCII 小写十六进制，并入既有认证失败分支；补零副作用回归。
- 跟踪：`docs/TODO.md`、`dispatch/M10/defect-log.md` B32。

## 提交边界

本验收只覆盖 B32 四个代码/测试文件及 B32 证据文档；不得混入 T02 五文件、账本、运行状态或 T02 累计 bundle/diff。
