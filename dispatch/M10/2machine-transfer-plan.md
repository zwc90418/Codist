# 2machine-transfer 一次性修复与双机交接方案

> 状态：已依据 Agy Carbon 独立调查与本地只读审计定稿，待督导执行。
> 分支：`2machine-transfer`；PR base：`main`。
> 本方案取代 DRW-0066/T11–T14 的**实施路线**，不缩减 REQ-210/REQ-211 或 AC-236/AC-237。

## 1. 结论

1. **停止 DRW-0066 路线**：不注册、不激活、不追加 `early_handover@1`，不派 T11–T14。
2. **回到 DRW-0064 rev3**：用一轮有界修复收掉 T01 的 4 条 P1 与 2 条 P2，再按原依赖推进 T02 的最小 REQ-211/AC-237 实现。
3. **一个修复计划、两个串行任务、一个全量 PR**：T01 accepted 后不单独开 PR；T02 accepted 后一次性推送 `2machine-transfer`。这是操作员本次对“accepted 即 PR”的明确覆盖，仅适用于本包。
4. **保留真实门禁**：不 monkey-patch 评审器，不压行骗棘轮，不删断言，不把 P2 冒充已修。修复后仍有非阻断问题，记录 owner/到期/证据后继续推 PR；P0/P1 仍按 Drive Review 规则处理。
5. **双机一致**：推送前写交接记录；推送后验证本地分支、远端分支与全新 clone 的 tree/HEAD 一致。

## 2. 调查结论与纠偏

- Carbon 报告：`dispatch/M10/investigation-drw0066-overengineering.md`。
- 本地审计：脏工作区 416 项，DRW-0066 直接产物约 3.15%，图纸正本约 0.185%；主要面积是历史派工材料与运行日志。
- 真实缺陷存在：T01 最终报告 `D-923b7e747efe4a8f9fcc3b029af0717d` 实为 **4 P1（F-01/F-02/F-03/F-06）+ 2 P2（F-04/F-05）**，不是 Carbon 摘要误写的 6 P1。
- 过度工程也存在：DRW-0066 为跨图迁移预写约 1,100 行未审代码，引入 `NameError`、裸墙钟、物理全表读与评审 monkey-patch；23 条 host-binding override 已落账但不再消费。
- 早期真缺陷与后期仪式膨胀必须分开记录；本方案只修仍真实存在的行为，不重做已合入 `main` 的 DRW-0065/PR #3–#5 成果。

## 3. 一次性修复范围

### 3.1 T01：REQ-210 / AC-236 收口（一轮）

| Finding | 最小修复边界 | 必须新增/保留的证据 |
|---|---|---|
| F-01 P1 | `supervisor_wake.py`：可见 ENDED 不得绕过 active/预算槽清理 | 同一 cutoff 重入、屏障后终态转可见、active 与预算槽释放 |
| F-02 P1 | `drawing.py`：关图复用 `gate_view()` 的可见前缀，禁止物理全链 accepted 放行 | 隐藏 accepted 反例、屏障可见后合法关图 |
| F-03 P1 | `ledger_store.py` + `drawing.py`：豁免到期复核取真实提交时点，奠基前不得吃调用方历史 `at` | 过期授权零追加、合法授权成功、同锁时点一致 |
| F-06 P1 | `dispatch.py` + `activation.py`：激活校验移到 request 写入前，并消费可见前缀 | 隐藏 activation 零 request/start/runner；合法激活恰好一次 |
| F-04 P2 | `tests/test_ledger_time_view.py`：AST 门覆盖 `gate_view()` 解包绑定，不再追逐任意语法变体 | 已登记门禁源码正反例、零生产实例变体不扩围 |
| F-05 P2 | `tests/test_ledger_time_view.py`：用 `origin/main` 改造前紧凑 golden 替代整库自证 | 四投影规范化 SHA/字节对照、56 次历史倒序 smoke |

T01 只改 DRW-0064 rev3 已声明写集；实际写集超出声明时在 report 中实名说明，不把声明当允许列表。

### 3.2 T02：REQ-211 / AC-237 最小实现（一轮）

- `supervisor_lineage.py`：纯领域谱系计数与阈值判定；6 次正式失败或第 3 次修复先到即 `BLOCK_LINEAGE_NONCONVERGENT`。
- `review_docs.py`：≤100 行的薄服务，只做正式评审事实验签/幂等落账；统一经 `gate_view()`，禁止裸 `datetime.now()` 与物理全表读。
- `flow_model.py` / `ledger_shapes.py` / `drawing_codes.py`：仅增加 @3 闭集与兼容回放。
- `supervisor_converge.py` / `supervisor_wake.py` / `supervisor.py` / `supervisor_brief.py` / `worker_prompt.py` / `review.py` / `supervisor_bundle.py`：只接唯一阻塞、唯一收件箱、A/B/C、第二次起复盘与正式事实桥接。
- **不做**：跨图迁移、替换派工协议、双层 override、提前退役 DRW-0064、额外 review CLI 写入口、全账本拷贝、Carbon 五段宿主。

### 3.3 明确不做/延期

| 项目 | 处置 |
|---|---|
| DRW-0066 候选、T11–T14、A→C 迁移、early-handover | 归档，不进入分支 |
| `doc_review.py` 多分片 rubric 与 `E_MILESTONE_NOT_READY` 映射 | 记录为工具债；本包代码评审不依赖该文档路径 |
| B14/B18/B25/B67 存量红测与评审债 | 记录 owner/due，不冒充本包清零 |
| Drive review 正文读取、watcher 目标绑定、PR 自动化 | 交接中给第二机器手工可用方法；后续工具单 |
| `.tmp/`、Carbon 原始日志、运行态 `run/` | 脱敏摘要入库；原件留 ignored 归档 |

## 4. 分支与提交策略

1. `git fetch origin`，确认 `origin/main=edf9dd088ea935b9ec1a4dcf5e2c479d08e4a1d0`。
2. 在当前工作区创建 `2machine-transfer`，保留未提交 WIP；先备份并移出 DRW-0066 专属 A/B 组文件，按 HEAD 恢复仅含 DRW-0066 钩子的 9 个跟踪文件。
3. 精确暂存：T01 C2 7 文件、完整官方账本、调查/方案/授权/状态/TODO/defect-log、正式评审与失败回执、需要入库的交接材料；排除 `run/`、`.tmp/`、原始 Carbon 日志、`download.txt` 与被 ignore 的配置/状态。
4. 合并 `origin/main`，使分支包含已合入的 PR #3–#5；冲突文件按“main 已有成果优先、T01 C2 增量保留、账本取官方追加超集”的原则处理，并逐项复验。
5. T01/T02 各一个施工提交；验收后写交接记录，再做一个交接提交。最终 PR diff 只相对 `main` 计算，确保没有 DRW-0066 预写代码与运行日志混入。

## 5. 执行顺序与停止条件

1. 官方处置旧 T01 终态：`terminal_resume(continue)`，理由绑定本方案；归档旧 wake，不手改账本。
2. 清理/归档 DRW-0066 专属改动，建立 `2machine-transfer`，合并 `origin/main`。
3. 跑 `codist.doctor --preflight supervisor`、`codist.next --json`、`arch check`、`ledger verify --full`。
4. 派 T01 一轮；P0/P1 未清不 accept。若仍失败，记录精确 finding 与证据，按操作员“记录后继续推 PR”处理，不盲开第二轮。
5. T01 accepted 后立即派 T02；T02 同样只一轮。若 T02 仍有问题，记录并继续本包 PR。
6. 写交接记录，跑全量门禁与便携性/凭据扫描，精确提交。
7. push `2machine-transfer`，开 PR；PR 正文附 base/head、授权、defect-log、TODO、调查与交接链接。
8. 全新 clone 验证：HEAD/tree 与远端一致、无未提交文件、`codist.doctor --preflight supervisor` 与关键测试可复跑。

## 6. TODO 对照表

| 现有 TODO/缺口 | 本包覆盖 | 不做/顺延理由 |
|---|---|---|
| B71 / T01 F-01–F-06 | 是 | 一轮收口，失败则留证推 PR |
| REQ-211 / AC-237 | 是 | T02 最小实现，不预交付迁移机制 |
| DRW-0066 过度工程清理 | 是 | 归档并不注册，保留调查证据 |
| B14/B18/B25/B67 | 否 | 存量债，owner/due 不变 |
| doc_review 多分片/错误码 | 否 | 独立工具单，避免再扩本包 |
| Drive review 工具缺口 | 否 | 交接提供人工方法与后续排期 |
| `.tmp/`/原始日志治理 | 部分 | 本包脱敏归档，不删历史证据 |

## 7. 验收与双机一致判据

- T01：C-01–C-08、23×4 矩阵、正式 @2 P0/P1=0；F-04/F-05 有可复跑证据。
- T02：C-20–C-28、正式 @2 P0/P1=0；6 败/3 修先到、唯一收件箱、A/B/C、无关谱系隔离、旧记录回放全绿。
- 全量：`unittest discover`、`arch check`、`ledger verify --full`、`portability`、`rules check`、`plan --check`；既有红测逐条与 base 对照，新增红=0。
- Git：本地 `2machine-transfer` HEAD = `origin/2machine-transfer` = fresh clone HEAD；tree SHA 相同；fresh clone `git status --porcelain` 为空。
- 交接：第二机器只拉分支，不复制本机 `run/`、租约、`ledger/HEAD.json`、Drive 配置或凭据；需要时按交接文档重新生成。
