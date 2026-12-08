STATUS: done

# DRW-0065 第十八轮合法化审计修复

独立审计的 1 项 P0、4 项 P1、2 项 P2 已逐项处理。四套离线测试共 115 项，114 通过、1 项因 Windows symlink 权限跳过。候选未签字，真实一次性 override 和 PRD baseline 仍待督导执行。

## 审计逐项结果

| 审计项 | 实现与离线验证 |
|---|---|
| P0 逐项证据及六问 | `.tmp/run_prd_rev54_baseline_legalization.py` 对 214 REQ 和 240 AC 逐项校验。每项须有非空理由及至少一个含完整对应编号的原 PRD 行区间。拒绝空白证据、全卷统一理由及全卷同一直接证据。六问 REQ 对照注册快照，锚点对照实读 coverage 和 claims。离线正例引用原 PRD 的 ID 行和实际锚点，负例覆盖 `REQ-999`、虚构锚点、空白、错 ID、缺原 PRD 证据和统一占位。DRW 首钉继续用原有通用规则。 |
| P1-1 工具边界 | 回放原始 Codex `response_item`。唯一允许的调用是固定参数形状的 `exec` 包装，每次只运行一个批准的只读 helper。拒绝其他工具、额外 exec、改写输出的包装、缺失或多余响应。参数失败的调用按 ID 留痕，成功重试仍须形成完全覆盖。用“完整合法回执 + 越界 exec”反证。 |
| P1-2 原始证据 | 从真实历史 Codex 会话核对字段形状。合法化尝试保留 `prompt.md`、`cli.log`、`executor.log`、`session.jsonl`、`read-receipts.log`、`answer.json`、`report.json`。绑定升为 `codist/prd-rev54-legalization-binding@2`，记录各文件长度与 SHA-256。注册密封原件，核对完整 CLI 与 JSONL 会话 ID，以及原始用户 prompt。答卷与 assistant 的 `final_answer` 按 CRLF 和结尾换行规范化后逐字节比较，回放重建回执和报告。替换文件并重算绑定仍触发内容不一致。退出临时目录前复制完整日志，模拟 Windows 清理失败时保留成功结果。 |
| P1-3 批准实现 | override 写入器、PRD 实读 helper、baseline 宿主及离线测试加入 `MATERIAL_PATHS`。绑定包含四者及共用字节切片实现的路径、长度与 SHA-256。注册比对已密封材料与首钉批准摘要，并直接编译核对过的源码字节。夹具验证错误批准摘要被拒绝，受测的 live 模块无法替代已核对实现。沿官方签字事务锁内重验一次性 override。 |
| P2-1 恢复收据 | `.tmp/register_drw0065.py` 在封装内单次读取、解析和散列原 receipt，直接返回前序摘要。Windows 负例在读取后尝试替换已密封文件，验证替换被拒且只读取一次；释封后的篡改收据被恢复校验拒绝。 |
| P2-2 Git 交接 | 下节列出候选、状态、报告与忽略路径的精确入库范围，原始日志入库决策归督导。 |

F-02 验证从 r18 机器块去掉新增作者日志条目即可复现 r17 的机器哈希，两版派生的 T01 `task_boundaries` 和 `criteria_map` 完全一致。阶段门的问题仍只在干跑 `gaps` 报告。一次性授权继续限于 PRD-0001 rev54 的补做 baseline 和 DRW-0065 rev1 的一次消费，正式放行要求零 P0/P1/P2。

## 验证与摘要

| 离线命令 | 退出 | 结果 |
|---|---:|---|
| `python -B -X utf8 .tmp/test_drw0065_registration_review.py -v` | 0 | 54 通过，1 项因 Windows symlink 权限跳过。注册封装逐一验证 10 份日志。 |
| `python -B -X utf8 .tmp/test_drw0065_bootstrap_snapshot.py -v` | 0 | 40 通过 |
| `python -B -X utf8 .tmp/test_drw0065_review_session.py -v` | 0 | 2 通过 |
| `python -B -X utf8 .tmp/test_prd_rev54_legalization.py -v` | 0 | 18 通过 |

- 204 份 `.tmp` Python 文件 AST 通过。候选解析通过，共 66,210 字节，SHA-256 为 `12a786aa7f28837f688e7c0bed25b06cb70f2ff0ce6c5cc0b75366760c362062`，正文和机器块均为 `drawing_hash=51efdf559831049b7f2f85b43a941407b69081096fcb8e96d14900900d7192f0`。图级 forbidden 为 115 条，全部唯一。
- DRW 材料 72 路径唯一。按宿主 `json_bytes` 序列化的路径数组 SHA-256 为 `0254195292622a402254c9b8b3d957756721c3ff41ac4b37665b359047ae0ed1`。唯一缺件为 `reviews/PRD-0001.rev54.legalization-baseline.json`。合法化 PRD 实读清单为 58 路径。
- 批准 bootstrap 为 15,490 字节，SHA-256 为 `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c`。只读核验账本至 seq 2023，当前尚无本次 override 或 DRW-0065 注册事件。

| 新纳入 DRW 批准清单的脚本 | 字节 | SHA-256 |
|---|---:|---|
| `.tmp/append_prd_rev54_legalization_override.py` | 6,452 | `9fd2f7d571be5c4835df5291abded6cf3d693ed8d1784ffdddab4ebd1b940d11` |
| `.tmp/read_prd_rev54_material.py` | 4,720 | `21fc437abe1475d2055f742537fcbd9036d7293d8df87ebd226fb3adcc06bef0` |
| `.tmp/run_prd_rev54_baseline_legalization.py` | 27,548 | `0b26546eeea12e357fe49d8e53e47866288fd7af0a6b42bb4052128607b855ca` |
| `.tmp/test_prd_rev54_legalization.py` | 29,089 | `b15b7aac3698ab1e9dbeb6063a470aff6631230f5eb4bfdf7c1356f871fe7206` |

## Git 入库交接

本轮普通入库路径在当前工作区尚未跟踪。

- `drawings/DRW-0065.md`
- `dispatch/M10/REMEDIATION-V3/status.md`
- `dispatch/M10/REMEDIATION-V3/drw0065-legalization-audit-r18.md`

以下 23 个被忽略的 Python 文件需要精确 force-add，覆盖 20 个已批准路径、首钉补充提示词入口、原始会话适配器及其离线套件。本轮修改了其中的注册入口及注册测试、合法化宿主及其测试、干跑提示词生成器和上游证据生成器。

```text
.tmp/append_prd_rev54_legalization_override.py
.tmp/build_drw0065_dry_run_prompt.py
.tmp/build_drw0065_review_prompt.py
.tmp/build_drw0065_review_prompt_supplement.py
.tmp/build_drw0065_upstream_evidence.py
.tmp/check_drw0065_host_scan.py
.tmp/drw0065_host_identity.py
.tmp/drw0065_protected_snapshot.py
.tmp/drw0065_test_scratch.py
.tmp/read_drw0065_material.py
.tmp/read_prd_rev54_material.py
.tmp/register_drw0065.py
.tmp/remediation_v3_bootstrap.py
.tmp/remediation_v3_impact_record.py
.tmp/run_drw0065_bootstrap_with_snapshot.py
.tmp/run_drw0065_dry_run.py
.tmp/run_drw0065_review.py
.tmp/run_drw0065_review_session.py
.tmp/run_prd_rev54_baseline_legalization.py
.tmp/test_drw0065_bootstrap_snapshot.py
.tmp/test_drw0065_registration_review.py
.tmp/test_drw0065_review_session.py
.tmp/test_prd_rev54_legalization.py
```

原始作者日志同在 `dispatch/M10/REMEDIATION-V3/`，以下顺序与评审绑定和注册封装一致。已核实十个真实 CLI 首部均为互异的 workspace-write 会话，十条路径全部命中图级 forbidden。这些被忽略的日志含机器路径，可能含运行诊断或模型输出中的环境信息。是否逐条 force-add 或按宿主原件策略交付，由督导在 PR 前裁定。注册需要实际路径的原件字节。

| 原始作者日志 | Codex 会话 |
|---|---|
| `drw0065-route-a-repair-r1.log` | `01a24c6d-d7a8-7ef2-9c5c-ee1e6cd39aa5` |
| `drw0065-review-r1-repair.log` | `01a24c96-9f83-7a11-86b1-3e86c1d541d5` |
| `drw0065-dry-run-r9-repair.log` | `01a24cb4-7e93-7381-abca-9da823e760d9` |
| `drw0065-r9-followup.log` | `01a24cc3-a154-7f10-940a-f0b011da60da` |
| `drw0065-dry-run-r10-repair.log` | `01a24cdf-0b45-7d73-92bf-ad42d7533258` |
| `drw0065-author-chain-r11.log` | `01a24ced-9084-71c3-8692-3349d4fc1ae4` |
| `drw0065-author-chain-r12.log` | `01a24cf3-df99-7162-9243-77c57e391dd2` |
| `drw0065-dry-run-r13.log` | `01a24d2b-6dc7-7b01-a5be-348e0c244104` |
| `drw0065-legalization-r17.log` | `01a24df1-a95c-7093-a685-140cc3f951ac` |
| `drw0065-legalization-audit-r18.log` | `01a24e0a-7d29-7193-bb0c-aa5ea73484ca` |

## 待督导执行

`codist.next` 指向 DRW-0064/T01 的常规派工，本班按第十八轮注册前专项授权执行。未运行实际 override 写入、真实 baseline、官方干跑、真实首钉、注册、impact r2、bootstrap、督导派工或 Git 写操作。上游证据与干跑提示词的旧产物仍待本候选的真实合法化报告通过后重建。后续使用新输入重新取得官方干跑、首钉及注册证据。
