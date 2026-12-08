# 2machine-transfer 双机交接记录

> 交接时间：2026-12-07（America/New_York）
> 分支：`2machine-transfer`
> PR base：`main`
> 基线：`origin/main = edf9dd088ea935b9ec1a4dcf5e2c479d08e4a1d0`
> 当前授权：`operator@2026-12-07T23:18:39-05:00:2machine-transfer-stop-at-rev3#M10C`

## 1. 一句话状态

本 PR **只把工作区回归到 DRW-0064 rev3 的可交接状态**：保留 T01 已有 WIP、完整官方账本、调查与历史证据，合并最新 `main`，移出 DRW-0066 专属路线；**不派 T01/T02、不 accept、不关图、不声称缺陷已修复**。

## 2. 本轮做了什么

1. 完成 Agy Carbon 独立只读调查：`dispatch/M10/investigation-drw0066-overengineering.md`。
2. 确认 T01 最终报告 `D-923b7e747efe4a8f9fcc3b029af0717d` 为 **4 P1 + 2 P2**，不是 6 P1；真实缺陷仍在。
3. 归档 DRW-0066 候选、A→C 迁移脚本、`review_docs.py`/`supervisor_lineage.py` 预写草稿与 early-handover 钩子；未注册、未激活、未追加 override。
4. 建立 `2machine-transfer`，继承 T01 C2 WIP 与正式证据，合并 `origin/main=edf9dd08`。
5. 官方 `terminal_resume(continue)` 已落账 seq 2101，旧 wake 已归档；**该授权未消费，未产生新 dispatch**。
6. 原始 Carbon/评审日志移到 ignored 运行归档；入库材料保留报告、摘要、哈希与正式回执。

## 3. 明确没做什么

- 未派 T01、未派 T02、未写 `task.accepted`、未写 `drawing.closed`。
- 未修 F-01/F-02/F-03/F-06，未关闭 F-04/F-05。
- 未注册 DRW-0066，未追加 `early_handover@1`，未执行 T11–T14。
- 未截断或手改账本；seq 2078–2100 的 23 条 DRW-0066 host-binding override 作为历史保留，**不得消费**。
- 未把 `run/`、租约、`ledger/HEAD.json`、Drive 配置、原始日志或凭据纳入 PR。

## 4. 当前施工链状态

- 活动图：DRW-0064 rev3。
- 当前任务：DRW-0064/T01，仍未验收。
- `codist.next` 仍会建议派工 T01，但操作员已明确：**本包停止，不继续任务**。
- 第二台机器在操作员重新授权施工前，不得因 `next` 建议而自动派工。
- T02 依赖 T01 accepted；本包没有推进 T02。

## 5. Drive Review 技能用法（第二机器必读）

技能目录：`drive-review`。报告位于 Google Drive `codistreviewplan`，只读。

### 5.1 查询

```powershell
$py = "python"
$r  = "$env:DSH_HOME\skills\drive-review\scripts\review.py"
& $py -X utf8 $r status
& $py -X utf8 $r list --limit 20
& $py -X utf8 $r find --milestone M10C
& $py -X utf8 $r find --sha <full-commit-sha>
```

- `status` 退 2：OAuth 测试模式到期，记录并让操作员执行 `gws auth login`；不得把“没找到报告”当通过。
- 换机器时设置 `DRIVE_REVIEW_CONFIG`，或把配置放到技能目录/工作区 watcher 配置路径；配置与凭据不入 Git。
- 文件名 SHA 只用于定位；合并前必须与 PR 最新 commit 的**完整 SHA**严格一致。

### 5.2 判定规则

- **A = 立即修**：通常 P0/P1；只有督导明确决定暂停时才暂停受影响对象，修完推 PR 后立即重启本地推进。
- **B = 记录/排期**：P2/P3 或非阻断项，写 owner、到期/触发条件，继续当前任务。
- **C = 记录并继续**：误报、既有债或已授权边界，逐条写证据与理由；C 不等于自动合并。
- 没有报告或报告 SHA 过期：记录后继续本地 accepted/PR，但对应 PR **不合并**。
- 收到通知不得停摆；只有督导基于证据明确暂停才暂停，修复/裁决/PR 后必须立即续推。

### 5.3 合并前清单

- [ ] 每个 P0/P1 有修复证据或明确裁决证据
- [ ] 报告完整 SHA = PR 最新 commit
- [ ] CI 全绿，无未提交改动或无关 WIP
- [ ] Codist 使用 merge commit，不用 squash/rebase 代替
- [ ] 合并后把 PR 链接、报告链接、判定写回状态记录

任一不过：不合并该 PR，记录阻断项，继续本地计划；不得把“等云端”扩大成整个督导停摆。

## 6. 双机操作建议

1. **只拉分支，不复制本机运行态**：

   ```powershell
   git fetch origin
   git switch -c 2machine-transfer origin/2machine-transfer
   git rev-parse HEAD
   git status --porcelain
   ```

2. **确认三方一致**：本地 `2machine-transfer`、`origin/2machine-transfer`、全新 clone 的 HEAD 与 tree SHA 必须相同；fresh clone 工作树必须干净。

3. **Python 环境**：Python ≥ 3.12；设置 `PYTHONPATH=src;.`、`PYTHONDONTWRITEBYTECODE=1`。先跑：

   ```powershell
   python -X utf8 -B -m codist.doctor --preflight supervisor
   python -X utf8 -B -m codist.next --json
   python -X utf8 -B -m codist.ledger verify --full
   ```

4. **不要复制**：`run/`、`.tmp/`、租约/lease key、`ledger/HEAD.json`、`ledger/snapshot.json`、Drive 配置、watcher state/log、本机归档。需要时由工具重新生成。

5. **同一时间只允许一台机器持有督导权**。切换机器前用官方 `supervisor handover`，不要两台同时跑 `codist.supervisor` 写同一账本。

6. **先读账本再行动**：接班者先复述本交接 §3/§4/§5，确认“不继续任务”与 Drive Review 续推规则后，等待操作员重新授权施工。

## 7. 教训与后续禁止事项

- 真缺陷与过度工程必须分开：时间/可见性/幂等是真缺陷；跨图迁移、预写注册批、证据仪式与无限 AST 追问是过度工程。
- 调查结论必须进入决策；不能在已经定位“循环哈希/责任错位”后继续叠加 wrapper。
- 不得用 monkey-patch 改评审器常量/提示词构造器；正式注册会重算原生动账。
- 不得为行数棘轮压成单行复合语句或删注释；压行曾直接制造 `supervisor_wake` 早退漏槽缺陷。
- 不得把 reviewer 的假想竞态自动升级成产品需求；先砍机制，再补真实不变量。
- 不得手改/截断账本、注册表、图纸机器块、正式报告或 worker 收据。

## 8. 未决与债务

| 项目 | 状态 | owner / 触发条件 |
|---|---|---|
| T01 F-01/F-02/F-03/F-06 | 4 P1 仍 open | supervisor / 操作员重新授权施工 |
| T01 F-04/F-05 | 2 P2 仍 open | supervisor / 重新授权施工 |
| REQ-211 / AC-237 | 未实现 | supervisor / T01 accepted 后另行授权 |
| B14/B18/B25/B67 | 存量红测/评审债 | supervisor / 原到期日 |
| `doc_review` 多分片与 `E_MILESTONE_NOT_READY` | 工具债 | supervisor / 独立工具单 |
| Drive Review 正文读取、watcher 目标绑定、PR 自动化 | 工具债 | supervisor / 后续工具单 |
| 23 条 DRW-0066 host-binding override | 历史保留，不消费 | 任何角色不得据此放行 DRW-0066 |
| B74 全量 unittest 红测 | 4689 项：248 failures / 41 errors / 3 skipped | supervisor / 操作员重新授权施工时先做 base 对照与分批修复 |

## 9. 验证结果

- `codist.doctor --preflight supervisor`：通过（wake 已归档、图纸 pin 正常、无未来事件、棘轮余量通过）。
- `codist.arch check`：通过，保留既有 `W_ARCH_BUDGET_UNCALIBRATED` 警告。
- `codist.ledger verify --full`：通过，2101 条事件，seq 连续。
- `codist.rules check` / `codist.plan --check` / `codist.claims check --strict`：通过。
- 全量 `portability check --all`：被既有非 UTF-8 文件 `run/investigations/ch-full-suite.out` 阻断；改为扫描 PR 变更路径后，报告历史文档绝对路径与若干 `token=args.token` 误报。已逐条检查 flagged 源码行，未发现真实明文凭据；该工具债记录后继续推 PR，不冒充便携性全绿。
- 全量 `unittest discover -s tests -t .`：**未通过**。4689 项，248 failures、41 errors、3 skipped，耗时 2763.918 秒，exit 1。命令与完整原始输出在本机 ignored `run/2machine-transfer-unittest.out`；入库摘要见 `dispatch/M10/2machine-transfer-unittest-summary.md`。本包未执行 base 全量对照，**不能把全部失败断言为既有债**；按操作员指令记录 B74 后继续交接 PR，不修复、不冒充全绿。

## 10. 交接复述清单

接班者需明确复述：

- [ ] 本 PR 只回归 DRW-0064 rev3，不继续 T01/T02。
- [ ] DRW-0066 不注册、不激活、不消费历史 override。
- [ ] Drive Review 通知不是停机指令；A/B/C 按证据判定，合并不 bypass。
- [ ] 本地、远端、fresh clone 的 HEAD/tree 必须一致。
- [ ] 不复制运行态、租约、Drive 配置或凭据。
- [ ] 未修复缺陷与存量债如实保留，不冒充已清零。
