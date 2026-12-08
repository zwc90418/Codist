# DRW-0065 r9 修复后续：既有归档段发生轮转

你是 code worker，模型固定 `gpt-6.2-sol`，reasoning effort `high`。本班职责：修复督导独立复核发现的一个 F3 边界并补测试；不派工、不验收、不签字、不注册、不激活、不写 Git。

## 已读与问题

完整阅读 `.tmp/run_drw0065_bootstrap_with_snapshot.py` 的 `check_protection` 和 `.tmp/test_drw0065_bootstrap_snapshot.py`。

当前 `check_protection` 在检测到轮转时使用 `segments[-2]` 作为新归档段。若扫描前已存在归档段，`segments[-2]` 是旧的最后一个归档段，不是本次 override 触发轮转新增的段；合法重试会被误拒。

## 要求

1. 从本次保护路径集合新增项中识别唯一的本次新归档段，并结合官方 `_segments()` 的物理顺序构造 `matches_append_bytes` 的路径列表；不得假设它是全局最后一个归档段。
2. 保持既有约束：最多一个本次新归档段及必要 archive 目录；current/HEAD 之外既有指纹严格相等；原始前缀 + 精确 override 规范单行后缀；官方 HEAD 元数据与物理尾一致。
3. 增加“扫描前已有归档段，override 追加又触发一次轮转”的正例，以及“已有归档段 + 两个新增归档段”的负例。使用真实临时账本原始字节。
4. 如发现相邻边界确实破坏上述证明，一并最小修复并补测试；不得扩大 scope。
5. 更新受影响的上游证据与 dry-run prompt（若候选正文/机器块无需变化则不要改图纸；若必须改正文，保持未签字并明确说明）。
6. 运行两份离线测试全量 `-v`、AST、候选解析、forbidden 无重复、批准 bootstrap 哈希不变。

## 硬禁止

- 不改 `src/**`、`scripts/**`、`tests/**`、`ledger/**`、`prd/**`、`arch/**`、`reviews/**`、`drawings/REGISTRY.json`、`drawings/DRW-0064.md`。
- 不改 `.tmp/remediation_v3_bootstrap.py` 字节。
- 不运行官方干跑、首钉评审、注册、激活、派工、宿主全量扫描或 Git 写操作。

## 报告

写入 `dispatch/M10/REMEDIATION-V3/drw0065-r9-followup.md`，说明根因、改动、测试和最终哈希。不得声称官方干跑或首钉评审已通过。
