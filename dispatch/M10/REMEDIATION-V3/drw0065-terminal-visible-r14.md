STATUS: done

# DRW-0065 第十四轮终端可见文本比对

agy 宿主已按终端可见文本比对正文。离线回归通过。第二次完整 agy neon 官方干跑的保留流有一段少了可见字符，修复后的解析器仍拒绝整流。该次终态答卷有 0 项 gaps。

## 根因与修复边界

- 旧宿主把 helper 正文与材料字节逐行直接比较，终端滤掉控制字符也会触发 `missing or truncated tool output`。现在仅在 agy helper 正文比对中，对期望和实际应用同一字节过滤，移除 C0 中除 TAB、LF、CR 外的字符及 DEL。沿用既有 CRLF 换行处理，逐行完整相等才接受。缺行、可见字符增删和回执正文之外的额外行均拒绝。Codex 实读比对沿用原口径。 [宿主解析](../../../.tmp/register_drw0065.py#L344)
- 回执 JSON 在过滤之前解析，区间、总长度与 SHA-256 仍核验原材料字节。所有段通过正文比对后才汇总覆盖，完整覆盖条件保持原样。干跑提示词已同步上述规则。 [回执核验](../../../.tmp/register_drw0065.py#L377) · [提示词生成器](../../../.tmp/build_drw0065_dry_run_prompt.py#L24)

## 保留流诊断

- 原始 `codist-drw0065-failed-eew0y7m2.stream.jsonl` 保存在仓外 OS TEMP，长度 5,003,964 字节，SHA-256 为 `ea566339489c45365fbeacfc71932815ff6bfd0f5da55b205a96d94ea1ace8d2`。指定的 `codist-drw0065-pre-r14-qsuh4hk0` 快照读取首份 `AGENTS.md` 时返回 `PermissionError`。诊断改用修改前从工作区保全的 67 份原始材料，其路径、长度、SHA-256 与旧提示词的材料清单完全匹配。旧清单摘要为 `708a0c443176d29831708d269999eea3f20d3b2c896de2bce1e7c30a496c0054`。
- 535 次成功 helper 调用产生 540 段原始回执。67 份材料的原始范围与分段 SHA-256 均通过，区间连续覆盖全部 4,121,612 字节。逐段复核正文时，539 段通过，66 份材料的全部段通过。
- 唯一拒绝段为 `dispatch/M10/operator-authorizations.md` 的半开区间 `[16384, 24576)`。该段回执和原始区间的 SHA-256 同为 `5bd956d6145bf50fa8bd3a0cfda3e094062d891b1b1c5d9e2cbb84147044724d`。原材料第 204 行的实际局部字节是 `\x1bffort high`。移除 ESC 后应为 `ffort high`，agy 输出实际为 `fort high`。首个 `f` 是可见字符，过滤规则保留它。正文核验后的该文件连续覆盖停在 `16384/45132`，整流返回 `E_DRY_RUN_BINDING`。
- 保留流的终态通过结果解析，答卷逐一列出全部 67 份材料，`gaps=[]`。这个值只用于旧运行诊断。本次未生成正式干跑记录或候选绑定。

## 离线验证

| 检查 | 实测 |
|---|---|
| 修前关键回归 | 退出 1，终端过滤控制字符的正例在真实 agy 解析接缝触发正文拒绝。 |
| `python -B -X utf8 .tmp/test_drw0065_registration_review.py -v` | 退出 0。51 项中 50 通过，1 项因 Windows symlink 权限不足跳过（WinError 1314）。新增用例验证 ESC/BEL/VT/FF/DEL 过滤、原始回执哈希错误、使用规范化正文哈希以及可见字符或行变化。 |
| `python -B -X utf8 .tmp/test_drw0065_bootstrap_snapshot.py -v` | 退出 0，40 项全通过。 |
| AST、候选与作者链 | 36 份 Python 材料通过 AST。候选解析无 finding，正文标注与机器块哈希一致，113 条 `forbidden` 唯一。八份 `AUTHOR_LOGS` 和八个作者夹具原样，真实会话互异，日志均按原顺序命中 `forbidden`。 |
| 证据与清单 | 上游证据与干跑提示词构建器均退出 0。逐项复核 67 份材料、69 项上游文件事实、13 段源码摘录和提示词清单。账本头为 seq 2023，活动图为 DRW-0064 rev3。 |

## 候选与证据摘要

| 对象 | 字节 | SHA-256 或机器摘要 |
|---|---:|---|
| DRW-0065 rev1 候选全文 | 64,452 | `7020b15fcb5678a35b7dc6b14ee4afee7ac5e5616fd668c55f940239ebd48b99` |
| 候选 `drawing_hash` | — | `b362aeff924ce96e6e76a56afa10a289ccb16b4435c55b82dd875fb75b757e42` |
| 67 份材料清单 | 4,125,586（材料合计） | `149c819cd2445e54c80237a68d4b57102dc66213c147597b93975db7de810784` |
| 上游证据 | 44,817 | `3ce24285ec9691760d613e0d14d76d6eabda2f68a2bb0aecbce2c0c678f6073c` |
| 干跑提示词 | 10,872 | `a4ea21a09e1d4ea1f4ac526af8a4f863ca2b21b08fb8de7247787dce0da5ae8b` |
| 批准 bootstrap | 15,490 | `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c` |

[修复状态](status.md#L97) · [上游证据](../../DRW-0065/upstream-evidence.json) · [干跑提示词](../../DRW-0065/dry-run-prompt.md)

## 未执行项

候选保持未签字。未执行官方干跑、真实首钉评审、签字、注册、impact r2、正式宿主扫描、bootstrap、激活、验收、督导派工和 Git 写操作。账本、注册表、正式评审及历史报告未改。只读 list 检查仍有 `E_DRY_RUN_OPEN` 和 `E_PLACEHOLDER_MISSING`。
