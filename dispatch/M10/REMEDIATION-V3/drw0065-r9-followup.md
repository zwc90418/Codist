# DRW-0065 r9 F3 后续修复

bootstrap 重试现在从新增保护路径中识别唯一新归档，按官方段序验证原始字节追加。既有归档缺少保护指纹时会拒绝重试。DRW-0065 rev1 全文哈希与机器块哈希一致保留，候选仍未签字。

## 根因与改动

- 旧守卫用 `segments[-2]` 推断哪一段由本次轮转创建。修前对照中，官方 `_segments()` 按首序号排序并将 current 放在末尾，原守卫通过了单次轮转正例并拒绝两次轮转负例，未复现派工中描述的误拒。新实现按授权要求以保护路径差集和官方物理段清单的交集判定本次唯一新增归档。[官方段序](../../../src/codist/ratchet_inputs.py#L51) · [包装器](../../../.tmp/run_drw0065_bootstrap_with_snapshot.py#L127)
- 旧守卫比较两份指纹表时，共同缺失的键不会触发拒绝。离线夹具改写了既有归档的原始字节并保留有效事件链，再从扫描前后的两份指纹表移除该归档键。改动前此例复现了误接受。现在要求官方清单内的物理段均在保护路径与指纹映射中，之后继续比较 current/HEAD 以外的既有指纹。[缺失指纹回归](../../../.tmp/test_drw0065_bootstrap_snapshot.py#L559)
- 轮转最多新增一个归档和必要的 `ledger/archive` 目录。新归档指纹须等于首扫原 current 指纹。`matches_append_bytes` 按官方段序校验扫描时的原始前缀与精确授权 override 的规范 UTF-8 单行后缀。官方 HEAD 的 segment/last_seq/last_hash 继续与物理链尾独立核对。[轮转正例](../../../.tmp/test_drw0065_bootstrap_snapshot.py#L465) · [两次轮转负例](../../../.tmp/test_drw0065_bootstrap_snapshot.py#L522)
- 已更新两份生成器并重建上游证据与干跑提示词。候选正文已经要求在轮转时按存储层段序验证新归档和新 current，机器块无需增加字段。[上游证据](../../DRW-0065/upstream-evidence.json) · [干跑提示词](../../DRW-0065/dry-run-prompt.md)

## 离线验证

| 命令或检查 | 结果 |
|---|---|
| `python -B -X utf8 .tmp/test_drw0065_bootstrap_snapshot.py -v` | 退出 0，40 项全通过。临时账本覆盖已有归档后再轮转一次、两次轮转时即使原始前缀与后缀拼接正确也拒绝，以及双表遗漏既有归档指纹时拒绝。 |
| `python -B -X utf8 .tmp/test_drw0065_registration_review.py -v` | 退出 0，39 项通过，1 项因 Windows 缺少符号链接权限跳过。 |
| AST、候选解析与禁写集 | 6 份 Python 文件通过 `ast.parse`，包括两份测试、两份生成器、包装器及批准脚本。候选通过 `drawing.parse_document_bytes`，108 条 `forbidden` 无重复。 |
| `python -B -X utf8 .tmp/build_drw0065_upstream_evidence.py`、`python -B -X utf8 .tmp/build_drw0065_dry_run_prompt.py` | 顺序运行，均退出 0。逐项复核 69 条文件事实、13 段源码摘录和提示词绑定的 67 份材料。账本头 seq 2023，活动图 DRW-0064 rev3。 |

## 最终哈希

| 文件或字段 | SHA-256 |
|---|---|
| `.tmp/run_drw0065_bootstrap_with_snapshot.py` | `46997dcf623f112cb985e81847bafcb1e61caff3abab304b61bb6b69f456fa25` |
| `.tmp/test_drw0065_bootstrap_snapshot.py` | `77ab1139e307d99073c1cc9153e6aec8c6ad61e880df738b92e666bfabf25f57` |
| `.tmp/build_drw0065_upstream_evidence.py` | `94093c750d6a9c0e57b7b8d9a9d41af4ecd63161463191f294d4e70c58cc1bda` |
| `.tmp/build_drw0065_dry_run_prompt.py` | `72949c5f9c87a218e19c6f6f01c7335e5e8de4e75b1e83b6b4d048139ce666f6` |
| `dispatch/DRW-0065/upstream-evidence.json` | `263399aa1534acfc5909fc0584537ff2f7cf8530085ef7986a599dd53693d364` |
| `dispatch/DRW-0065/dry-run-prompt.md` | `873057cad149f0eb495d227b4b5e017e768315177c0be58cb02daeb9a459fe89` |
| DRW-0065 候选全文（62,240 字节） | `df0ad981ede7990ecc552e88a9bfef32b96e52124d5d1263974d264f6b880128` |
| DRW-0065 `drawing_hash` | `f71ba818d046606f83d85ee49e2db26fe9606049c4b24316526de8080db9f5b5` |
| 批准 bootstrap（15,490 字节，与批准哈希一致） | `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c` |

正式干跑记录仍有 3 项缺口，候选继续受 `E_DRY_RUN_OPEN` 和 `E_PLACEHOLDER_MISSING` 阻断。本班未运行官方干跑、首钉评审、注册、激活、派工或宿主全量扫描，未写 Git。
