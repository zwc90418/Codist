STATUS: done

# DRW-0065 第十七轮合法化工具与任务边界修复

本班实现了 F-01 的合法化宿主及注册复核，修复了 F-02 的 T01 边界和判据派生，并纳入第九份作者日志。候选未签字。真实合法化授权事件和 baseline 报告仍待督导生成。

## 授权与处置

操作员选择 A，并在 `dispatch/M10/operator-authorizations.md` 留下原话“流程合规上面的事情都豁免，但影响修复方案的事情不能退让”。授权为 `operator@2026-12-06T19:36-05:00:v3-process-compliance-legalization#PRD-0001.rev54`。一次性 scope 固定为 `prd_review_legalization@1`、`PRD-0001` rev54、`DRW-0065` rev1、`one-time-post-registration-baseline-review`。P0/P1/P2 均须零发现。

`codist.next` 指向 DRW-0064/T01 常规派工，本班施工依据是第十七轮注册前专项派工。PRD rev54 对应注册 seq 2021。机器 JSON 与账本 hash/digest 以及 Markdown 内嵌机器块相符。历史正式 delta 绑定的原 Markdown 为 388,955 字节，SHA-256 `530342945d95181c0f62c05664893225aa820e86fdd3c0f6e86841b99c5c4519`，本班按该字节身份核对。

| 项目 | 本班交付 |
|---|---|
| F-01 一次性授权 | `.tmp/append_prd_rev54_legalization_override.py` 在账本锁内核对授权原话、真实注册和 Markdown 原字节。经官方 `Ledger.append` 带物理 `expected_head` 追加，精确重复返回原 seq/hash。 |
| F-01 全量 baseline | `.tmp/read_prd_rev54_material.py` 固定 58 份材料，单段及每批上限 8192 原始字节，使用 `PRD54_READ_RECEIPT`。合法化宿主通过 Codex session JSONL 回放原始 stdout，对每份材料逐段覆盖 100%，并核验 214 REQ、240 AC 的逐项证据与六问。 |
| F-01 报告与绑定 | `.tmp/run_prd_rev54_baseline_legalization.py` 使用 `gpt-6.2-astra/high`、只读会话及 1800 秒 Windows Job。保留真实答卷和已装配报告。通过 `review_schema.validate_report` 与 `review_rubric.prd_baseline` 后发布至 `reviews/PRD-0001.rev54.legalization-baseline.json`，答卷及收据保存在本目录的对应运行子目录。 |
| F-01 注册消费 | `.tmp/register_drw0065.py` 将真实报告纳入第 68 份批准材料，从密封的 CLI 身份、答卷和原始回执重建报告，复核报告及绑定 SHA，并在官方签字锁内再次核验未消费的 override。登记收据绑定 override seq/hash 与合法化报告、收据摘要。首钉继续使用 900 秒预算。 |
| F-02 任务边界 | 候选正文和 `.tmp/build_drw0065_dry_run_prompt.py` 明确基线 PR、首钉密封、宿主扫描、bootstrap 重试、督导派发及关图的阶段归属。干跑模板从机器块调用官方派生字段，注册绑定拒绝写入这些阶段门的答卷。机器任务及验收判据保留原字节语义。 |
| 顺延事项 | 正式干跑、首钉、注册、impact r2、保护扫描和 bootstrap 依次由督导执行。超时配置化仍归后续 M10C 建设图。DRW-0064/T01 仍按冻结裁决处理。 |

## 九份作者日志

以下日志的 CLI 首部均为互异的 `workspace-write` 会话，全部命中图级 forbidden，并由注册封装测试逐个核对。

| 原始日志 | Codex 会话 |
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

## 离线验证与摘要

| 命令 | 退出 | 结果 |
|---|---:|---|
| `{python} -B .tmp/test_drw0065_registration_review.py -v` | 0 | 55 项，54 通过，1 项因 Windows symlink 权限跳过 |
| `{python} -B .tmp/test_drw0065_bootstrap_snapshot.py -v` | 0 | 40 项全部通过 |
| `{python} -B .tmp/test_drw0065_review_session.py -v` | 0 | 2 项全部通过 |
| `{python} -B .tmp/test_prd_rev54_legalization.py -v` | 0 | 13 项全部通过，含授权、锁内幂等、注册消费、合法化报告、原始 session 回执、失败答卷保留和 F-02 |

- 30 份相关 Python 源文件 AST 通过。候选 65,526 字节，SHA-256 `c1e0818dc2a7c6db0bf73fb2f4919078cfa284dd807d6a75ac39dcf46bd9ed2b`。候选解析通过，正文与机器 `drawing_hash=e632a63d24ac221cc6ff6d0acb4bdacc6e02955441be30baa4f82a908584ee45` 一致。114 条 forbidden 唯一。
- PRD baseline 当前 58 路径合计 2,648,553 字节，提示词材料清单摘要 `b6bb9c7d9e7f7b4a6ad2fccce5adcd8e2b67513b648d973b6724cdea26b7dc24`。覆盖记录引用的讨论文件均包含。DRW 清单为 68 个互异路径，路径数组 SHA-256 `19a7ea14072db53d085876c74dff8be1533c3b4dd4cc8561ff2603b1fd6254d4`，唯一缺件是真实合法化报告。
- 批准 bootstrap 为 15,490 字节，SHA-256 `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c`。历史正式 delta SHA-256 `f3f9c6601da8e23f4ca0b9801c31537f7944e29d65c02685e721b6f4221814eb`。只读账本头为 seq 2023，未见本次 override 或 DRW-0065 注册。
- 新增测试的首次运行留有空的临时目录 `.tmp/drw0065-test-b1acaf585e1542c4b70a728de04619c9/codist-prd54-review-cn0rmuu8`。夹具已改用可访问的临时工作目录，复跑通过。清理旧目录时 .NET 删除遇到 Windows 拒绝访问，PowerShell `Remove-Item` 被执行策略拦截。督导需在正式保护扫描前用宿主权限处理该目录。

## 待督导执行

本班仅运行离线测试与候选核验。未执行 override 写入、真实 PRD baseline、官方干跑、真实首钉、注册、impact r2、bootstrap、督导派工或 Git 写操作。待真实报告通过后，再重建上游证据和干跑提示词。
