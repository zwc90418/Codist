# DRW-0065/T01 · failed 唤醒裁决 r2

结论：批准一次有界续派，使用已修复的 agy stdin 传输完成 T01；不是 accept。

## 已核验事实

- wake packet：`trigger=failed`、`target=DRW-0065/T01`，证据为 `run/inbox/ebd8c37b3cac43739aeaab9e60a03da4.done.json`。
- dispatch `D-bf23da5d16e84cbb9f9941ea1fcdb99e` / run `ebd8c37b3cac43739aeaab9e60a03da4` 在 11 秒内失败，`terminal_state=failed`、`suggested_action=E_FIELD_OUT_OF_RANGE`，denylist 零改动。
- 根因是官方提示词 30,786 字符超过 agy 适配器 30,000 字符上限，且旧 `--print=<text>` 受 Windows 命令行长度限制。
- 操作员 2026-12-07T07:47:01-05:00 授权督导直接修复 worker 配置/适配器问题。修复已把 agy 提示词改为 stdin NDJSON，保留 65,534 字节残余 argv 守卫；真实 38,512 字符探针成功，修复相关 165 项测试通过。
- 旧 REQ-170/AC-196/DRW-0027 传输文本尚未同步，已按具体授权作为已授权契约偏差运行并列入 TODO；不声称旧 AC-196 已对齐。

## 裁决与边界

- `proposal_decision=continue`。
- 保留现有 T01 claims 实现与门禁证据，只续派完成正式自审/评审链；不重做 V3 合法化链。
- 本次续派不构成验收，不写 Git，不合并 PR #3；正式 `report.md`、自审/评审证据与督导独立复跑完成前不得 accept。
- 若续派再次失败，必须以新的确切证据停机，不盲目重复派发。
