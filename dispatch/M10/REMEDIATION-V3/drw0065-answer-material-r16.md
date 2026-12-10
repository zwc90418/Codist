STATUS: done

# DRW-0065 第十六轮答卷材料清单诊断修复

第三次完整 agy neon 官方干跑退出 1，宿主报 `E_DRY_RUN_BINDING: answer materials differ from the current approved materials`。该次原始流已随临时目录清理，具体路径差异无法还原，也未形成放行记录。本班修复了失败流留存和路径明细，两套离线测试共 94 项通过、1 项跳过。

## 改动

- 模型成功返回后，宿主将原始流留在内存，覆盖答卷、实读回执、正式报告及锁内绑定校验。失败时在抛出前调用 `preserve_failed_stream`，以唯一文件名将原始字节保存到仓外 OS TEMP，向 stderr 报告路径与字节数。成功时不留存。 [干跑 runner](../../../.tmp/run_drw0065_dry_run.py#L127)
- `checked_path_answer` 逐路径比较出现次数，继续允许换序并拒绝缺失、额外或重复。错误按三类列出排序后的路径，每类最多展示五条，每条最多展示 160 个字符，超出时标记省略。 [答卷清单校验](../../../.tmp/register_drw0065.py#L201)
- 干跑提示词从批准清单生成完整的 `materials_read` 示例，并要求逐路径精确一致，每份恰一次。修复状态、上游证据和干跑提示词已同步。 [提示词构建器](../../../.tmp/build_drw0065_dry_run_prompt.py#L14) · [本轮状态](status.md#L111)

## 离线验证

| 检查 | 结果 |
|---|---|
| 修前三组回归，`test_drw0065_registration_review.py -v` 定向运行 | 退出 1。八条失败断言复现了三类缺路径明细，以及三类清单失败和任务覆盖校验失败都未保留原始流。 [原始输出](../../../run/drw0065-r16-red.out) |
| `python -B -X utf8 .tmp/test_drw0065_registration_review.py -v` | 退出 0。55 项中 54 通过，1 项因 Windows symlink 权限不足（WinError 1314）跳过。三类清单差异均含对应路径。失败保存单份字节一致的流，旧正式记录不变，未发布答案或绑定。成功发布夹具答案与绑定，仓外目录未留下失败流。 [原始输出](../../../run/drw0065-r16-registration-review.out) |
| `python -B -X utf8 .tmp/test_drw0065_bootstrap_snapshot.py -v` | 退出 0，40 项全通过。 [原始输出](../../../run/drw0065-r16-bootstrap-snapshot.out) |
| 上游证据与提示词构建器 | 两个构建器均退出 0。逐项核对 69 个文件的路径、长度与 SHA-256，以及 13 段源码摘录。提示词的 67 条清单记录、示例路径和完整清单摘要均匹配。 [构建输出](../../../run/drw0065-r16-rebuild.out) · [校验输出](../../../run/drw0065-r16-invariants.out) |
| AST、候选、禁写集、作者链与批准 bootstrap | 36 份 Python 材料通过 AST。候选解析无 finding，正文标注与重算机器块摘要一致，113 条 `forbidden` 全部唯一。八份作者日志与八个夹具保留原数量，八个真实写入会话互异且对应日志均命中禁写集。批准 bootstrap 字节哈希与批准值一致。 [校验输出](../../../run/drw0065-r16-invariants.out) |

上游证据记录账本头 seq 2023，活动图为 DRW-0064 rev3。候选仍未签字，只读 list 检查仍报 `E_DRY_RUN_OPEN` 和 `E_PLACEHOLDER_MISSING`。正式干跑记录与答卷的历史字节对照一致，候选绑定和真实首钉报告均未出现。

## 材料与产物摘要

| 对象 | 字节 | SHA-256 或机器摘要 |
|---|---:|---|
| DRW-0065 rev1 候选全文 | 64,452 | `7020b15fcb5678a35b7dc6b14ee4afee7ac5e5616fd668c55f940239ebd48b99` |
| 候选 `drawing_hash` | — | `b362aeff924ce96e6e76a56afa10a289ccb16b4435c55b82dd875fb75b757e42` |
| 67 份材料清单 | 4,136,761（材料合计） | `2c8b0de61f0031b0520e8c3d5e6b8029a2c915f228d06e2cdf222379005e9742` |
| 上游证据 | 44,817 | `c2dc294f8545fbe801e680826f4d80383302ee4e7dffd98ec10c35fae7a2a652` |
| 干跑提示词 | 13,506 | `9149147e901855d61176938fd3deba3cbc37a918299df5b0451e89815767ed53` |
| 批准 bootstrap | 15,490 | `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c` |

[上游证据](../../DRW-0065/upstream-evidence.json) · [干跑提示词](../../DRW-0065/dry-run-prompt.md)

离线输出 SHA-256（按红测、注册/评审、bootstrap/保护扫描、构建、复核顺序）

- `106158468dd572c70acb8fddd4681770a833a9f3d0d1e6aa53933763d59aeddb`
- `c575bf2d71d15bacc145117bc174308d3da4756c46cc9e85829d7ce0b1be6d68`
- `f7a710151b213034c5c1d6e01498926c1b36e46abe5f702a7676b988e2509dc6`
- `849b4f7cb32e79ec2780ba196cd17ea86970be32611cdcd55433f28539f67586`
- `dbdcb8e106fb7a9c022b52726a91800bb77379b2650ee5a8a6f6aa56d58eb952`

## 未执行项

本班未执行官方干跑、真实首钉评审、签字、注册、impact r2、正式宿主扫描、bootstrap、激活、验收、督导派工或 Git 写操作。候选、批准 bootstrap、`AUTHOR_LOGS`、作者夹具数量、账本、注册表、评审报告和历史报告均保持原样。本班未新增候选作者或放行记录。
