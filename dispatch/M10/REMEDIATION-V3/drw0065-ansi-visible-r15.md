STATUS: done

# DRW-0065 第十五轮 ANSI 可见文本修复

授权文件的单处损坏字节已恢复。修复后的解析器通过旧保留流的 67 份材料和 540 段回执，覆盖 4,121,612 个原始字节，终态答案有 0 项 gaps。此次验证只诊断旧运行。

## 修复边界

- `operator-authorizations.md` 第 204 行原有且仅有一处 `\x1bffort high`。旧终端输出将 `ESC f` 整体过滤，实际可见文字为 `fort high`。本轮在零基偏移 21008 将 `0x1B` 替换为 `0x65`，恢复 `effort high`。文件仍为 45,132 字节，逐字节对照确认只有该偏移发生变化，落盘复读确认 ESC 数量为 0。 [授权文件](../operator-authorizations.md#L204)
- 回执 JSON、区间、总长和 SHA-256 在正文比对前按原始材料验证，覆盖也按原始字节区间汇总。agy 正文沿用 CRLF 换行处理，对期望和实际的每一行先用同一函数移除完整的 ESC 起始序列，再移除剩余 C0 和 DEL。序列覆盖 CSI、由 BEL 或 ST 终止的 OSC、由 ST 终止的 DCS/SOS/PM/APC、包含中间字节的 ESC 序列和 `ESC f` 等两字节序列。TAB、LF、CR 保留原有比较语义。可见文字增删、缺行和额外行继续拒绝。Codex 正文沿用原规则。 [ANSI 规则](../../../.tmp/register_drw0065.py#L66) · [回执核验](../../../.tmp/register_drw0065.py#L390)

## 保留流诊断

- `codist-drw0065-failed-eew0y7m2.stream.jsonl` 为 5,003,964 字节，SHA-256 为 `ea566339489c45365fbeacfc71932815ff6bfd0f5da55b205a96d94ea1ace8d2`。指定快照 `codist-drw0065-pre-r14-qsuh4hk0` 在读取 `AGENTS.md` 时返回 `PermissionError`（errno 13）。
- 使用匹配原始回执哈希的工作区区间，并按已知单字节修复的逆操作还原授权文件。工作区已变化的其余区间从保留流的工具输出恢复，每段均以回执中的原始长度和 SHA-256 验证。按路径合并后的 67 份材料清单摘要与修改前独立记录的摘要 `708a0c443176d29831708d269999eea3f20d3b2c896de2bce1e7c30a496c0054` 完全相符。 [第十四轮基线](drw0065-terminal-visible-r14.md)
- 第十四轮解析器仍拒绝旧流中 `dispatch/M10/operator-authorizations.md` 的 `[16384, 24576)`。第十五轮解析器通过该段和其余全部段。535 次成功 helper 调用形成 540 段，67 份材料均连续覆盖至原始总长。终态答案校验通过，列出全部 67 份材料，`gaps=[]`。本次诊断未发布候选绑定或正式干跑记录。

## 离线检查

| 检查 | 结果 |
|---|---|
| 修前 ANSI 回归 | 退出 1。新增用例在真实 agy 回执解析入口触发正文不匹配，包含 `ESC f`、CSI 和 OSC 正例。 |
| `python -B -X utf8 .tmp/test_drw0065_registration_review.py -v` | 退出 0。52 项中 51 通过，1 项因 Windows symlink 权限不足（WinError 1314）跳过。回归覆盖两侧 ANSI 过滤、错误原始哈希、误用规范化哈希、可见文字与换行变更。 |
| `python -B -X utf8 .tmp/test_drw0065_bootstrap_snapshot.py -v` | 退出 0，40 项全通过。 |
| AST、候选、禁写集、作者链 | 36 份 Python 材料通过 AST。未签字候选解析无 finding，正文标注与机器块的 `drawing_hash` 一致。113 条 `forbidden` 全部唯一，八份 `AUTHOR_LOGS` 与八个作者夹具逐一核对相同，八个真实作者会话互异。 |
| 上游证据与提示词 | 两个构建器均退出 0。重新核对 67 份材料及提示词清单、69 项上游文件事实和 13 段源码摘录。账本头 seq 为 2023，活动图为 DRW-0064 rev3。只读 list 检查仍有 `E_DRY_RUN_OPEN` 和 `E_PLACEHOLDER_MISSING`。 |
| 批准 bootstrap | 逐字节哈希核对通过，与批准 SHA-256 一致。 |

## 候选与本轮证据摘要

| 对象 | 字节 | SHA-256 或机器摘要 |
|---|---:|---|
| 授权文件 | 45,132 | `b662b7724dbc603a91b20cc6d22bef7e190f5308f5842fe77f92b61e9c4d79cf` |
| DRW-0065 rev1 候选全文 | 64,452 | `7020b15fcb5678a35b7dc6b14ee4afee7ac5e5616fd668c55f940239ebd48b99` |
| 候选 `drawing_hash` | — | `b362aeff924ce96e6e76a56afa10a289ccb16b4435c55b82dd875fb75b757e42` |
| 当前 67 份材料清单 | 4,128,834（材料合计） | `602ea68255dbfc00f5176216b4104573d397a4790e6bdd2ff112624668168a47` |
| 上游证据 | 44,817 | `cb0712086c3eaf55c5f065c1e9fdd39bb5e906d0ed8e16716f67ef73714dd4c6` |
| 干跑提示词 | 11,148 | `9e778d39fc052c877d48a617698f2ef3f4b9af6bd78752d44c9ded5ec4a5024f` |
| 批准 bootstrap | 15,490 | `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c` |

[修复状态](status.md#L103) · [上游证据](../../DRW-0065/upstream-evidence.json) · [干跑提示词](../../DRW-0065/dry-run-prompt.md)

## 未执行项

本班未执行官方干跑、真实首钉评审、注册、签字、impact r2、正式宿主扫描、bootstrap、激活、验收、督导派工或 Git 写操作。账本、注册表、评审报告和历史报告均未编辑。候选处于未签字状态，仍待官方干跑及当次候选绑定。
