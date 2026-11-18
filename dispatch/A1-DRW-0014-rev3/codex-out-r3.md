**STATUS: done**。已更新 [report.md](F:/codist/dispatch/A1-DRW-0014-rev3/report.md:1) 与 [receipt.md](F:/codist/dispatch/A1-DRW-0014-rev3/receipt.md:1)，删除 `blocked.md`。

- T03/C-04、T08/C-05 已改为 green 真测试：临时根已注册 rev2 时 `plan --check` 退出 0，换未注册 rev3 后退出 2，派生文本恰好只差 M4 和 DRW-0014 两行。
- 干跑退出 0：50 步通过，只有 T08/C-11 保持 `review-not-landed`、`ok: false`。图纸检查退出 2，唯一拒绝码为 `E_PLACEHOLDER_MISSING`。
- 35 条 wiring 负例全部通过；14 项探针、38 项定向回归及 `build_rev3.py --help` 均退出 0。
- 真实根注册前退出 2，差异逐字节匹配两行基线。注册后复跑与 C-11 评审落盘后复跑仍未验。

签字前校验已通过，未执行 `--confirm-at`。未注册、未发起评审、未跑全量、未执行 Git 写操作。