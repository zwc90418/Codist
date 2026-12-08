# DRW-0064/T01 rev3 最终累计 baseline 证据收尾轮 r2

本班职责：不改任何生产或测试字节，只复跑注册门禁、请求一次官方 HostReview，并在正式报告通过后写 done 报告正常退出。本轮不是验收；不得改图纸、账本、注册表、正式评审报告或 canonical bundle 与 diff。

## 已核事实

- 宿主已相对 pre-r6 持久基线 `D-214306301b024832bbbf64de2ecb6d7d` 重建 T01 累计包：53 条 declared、24 条 changed，bundle SHA-256 `585b658587c27d8938b67bb558d20b43819a61042edca2fbb885738fd93b06c6`，diff SHA-256 `157acbf84f190cca1f2bb638b32861c3851e09f4400808eb5916e9025a4617ac`，`undeclared=[]`。完整逐文件哈希见文末只读引用。
- 上一轮 HostReview 失败已定位为 Windows 只读快照使 `tests/test_worker_contract.py` 复制出的临时夹具保留只读属性；该测试夹具已由独立 worker 最小修复并经督导隔离复验。T01 累计包 24 路径与生产/测试交付字节未变。
- 旧派工 `D-71ce4f468d734b7bae28bdb3094c7a80` 已官方结束于 `propose_pending`；本裁决详见 `adjudication-final-review-r2.md`。

## 门禁与复审

1. 复跑 C-01 至 C-08 原命令，保存原始输出到当前运行目录；C-01 必须退出 1，C-02 至 C-08 必须退出 0，0 skip、0 expectedFailure。任一失败即停止，不得改代码或断言求绿。
2. 在当前运行目录写 `review-request-1.json`，绑定本 prompt 的 task、dispatch_id、run_id、round=1、type=code。canonical 请求由宿主转发；不得直接写 dispatch 下的规范请求。
3. 有界等待 canonical `review-result-1.json`（至少 1020 秒，每 10 秒检查一次），核验 bound_dispatch_id、bound_run_id、round、request_sha256、status=completed 与 report_sha256。回执出现前不得写 canonical dispatch 下的任何文件，不得自行退出。
4. 正式报告只有 pass 或 pass-with-notes 且无未解决 P0 或 P1 时，写 canonical `report.md`，首行 `STATUS: done`，列 C-01 至 C-08 证据、累计报告路径与 SHA、范围披露；随后正常以退出码 0 结束，让宿主生成真实 worker receipt 与 done 信封。不要手写 receipt.json。
5. 若正式报告 fail、含未解决 P0 或 P1、回执不匹配或超时：只在当前运行目录写 `blocked.md` 与 `terminal.json`，不得追加 canonical `blocked.md`。terminal.json 只允许 dispatch_id、run_id、terminal_state 三键，terminal_state=propose_pending；不得改评审结论或盲派。
6. 不写 Git、账本、注册表、图纸机器块、正式评审报告、源码与测试或 canonical bundle 与 diff。只写当前运行目录证据、复审信号、report.md、blocked.md、terminal.json。

## 止损

若最终报告出现 P1，按文末只读引用的调查 §9.3 处理；本 worker 不自行裁决，不继续修补。操作员终点仍为 T01 accepted 并完成 GitHub 同步后停止。

## 只读引用

- dispatch/DRW-0064/T01/run/host-cumulative-publish-final-r1.json
- dispatch/DRW-0064/T01/adjudication-final-review-r2.md
- dispatch/M10/investigation-t01-repair-recurrence.md
