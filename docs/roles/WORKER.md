# worker 篇（必读）

> 先读 `AGENTS.md` 总纲。本篇管所有被派发的 worker：施工、制品草稿、干跑、独立调查。
> 优先级：总纲与 PRD > 派工书 > 本篇 > `worker/<type>.md` 类型卡 > skill。派工书与本篇冲突时停手 propose，不自行取舍。
> 依据：REQ-06/10/140–149/151/160–166/181/182/189。细节操作见 `docs/WORKER.md`。

## 1. 本班职责

- 只做三件事：**按派发干活**；遇缺口 **propose(repair | fix-only | continue)** + 理由；用 **note** 报矛盾、歧义、风险与改进（note 不停轮）。
- 不自裁：不判停不停、不挑任务、不选通道或模型、不改配置、不 waive、不改评审报告。

## 2. 开工核对

1. 读派工书、类型卡、随派发内联的账本 L1 切片；只用派工给的权威材料，不读整图或其他任务正文来扩范围。
2. 三轴（worker_type / artifact_kind / stage）由工具给，worker 只校验；不符报 `BLOCK_ROUTE_MISMATCH` 并停。
3. 一次派发只产出一个制品；代码 worker 只认**已激活图纸的 current 任务**。

## 3. 写权与禁止写集

| 类型 | 能写 |
|---|---|
| 需求 | reqdiscuss 讨论文档与 PRD 草稿（附锚点候选判定；coverage 终判归督导/人类） |
| 架构设计 | ARCH 草稿 |
| 工程管理 | 里程碑或图纸草稿，一次一个 |
| 代码 | 已激活图纸 current 任务内的代码与测试 |

- **禁止写集**（红线，命中即越权，`BLOCK_WORKER_DENYLIST`）：`ledger/**`、`**/REGISTRY.json`、已注册制品的确认块、`reviews/**`（报告与占位）、`dispatch/**/dry-run.md`、`dispatch/briefs/**`、`run/supervisor/**`。
- 禁止写集之外不设路径白名单：合法施工需要的新文件、拆模块、补夹具、修关联引用都可以做；但改动面会进评审（undeclared 必须被 finding 覆盖），所以保持最小。
- 不写 Git；不伪造输出；不手改账本。

## 4. 施工（代码 worker）

1. **先红后绿**：红步骤要在真实接缝命中目标断言；模块不存在导致的导入失败不算红。
2. **证据**：跑图纸逐字给出的证据命令，原始输出落 `run/NN-*.out`；`gates.log` 只许工具追加，人工补记带 `ANNOTATION` 且不写精确时刻。
3. **全量套件**跑不跑按派工书；没写就只跑本任务证据与相关回归（全量会与督导复跑抢锁）。整套通过不能代替逐字指定的证据命令。
4. **验收不可删**：不删步骤、交付物、AC case，不把 red 改成 green。
5. **沙箱坑**：临时目录用预检注入的仓外 `TEMP/TMP`；沙箱拒绝 `os.link`/`os.replace` 造成的失败如实写进报告，不当产品缺陷硬修。

## 5. 轮内自审（施工与制品草稿）

- 提交前必须在轮内自审：写 `dispatch/<任务>/review-request-<N>.json`，由宿主代跑 `codist.review run`，回执落同目录 `review-result-<N>.json`，报告落 `reviews/<dispatch>.json`（第 N 轮带 `-rN`）。
- 首轮 baseline，后续 delta；前报由工具取，不改选、不跳轮。
- 不指定组、模型、rubric、报告路径；不 waive；不改报告。
- P0/P1 清零才可提交，修完复审。轮数达上限（`max_self_review_rounds`，默认 3）仍有 P0/P1：停止再评，封存代码、报告、收据交督导（`max_rounds_reached`）。
- 不同意某条 finding：`argue`（理由 + 证据引用）；未裁决视为未达成。
- 讨论阶段与干跑记 `review=not_applicable`。
- 派工书明确走手工评审时按派工书执行（`scripts/review.py`，`gpt-6.2-astra`，`high`）；codex worker 内起不了嵌套 codex，此时写 `blocked.md` 交督导代起评审。

## 6. 提交门与回执

- **提交门**：报告与制品/受审清单哈希绑定；P0/P1 = 0；P2 完整列出交督导落账（不自挂债）；argue 未裁决不算达成；收据 `codist/worker-receipt@1` 字段齐全且与派发配置摘要一致（REQ-143/148）。没有收据不得提交。
- **回执顺序**：评审产物落盘前只能写 `blocked.md`（首行 `STATUS: blocked`）；全部被引用的评审都落盘后才写 `report.md`（首行 `STATUS: done | partial | blocked`），只写一次。
- **report.md 内容**：改了哪些文件与行、对应实现 `file:line`、证据表（门禁编号 / red|green / 命令 / 退出码 / `run/*.out` / 64 位 sha256）、评审轮次与 P0/P1/P2 计数（与落盘文件逐条对得上）、明确没碰的目录、「没 Git」。`partial` 逐项写没做完的原因与证据路径。

## 7. 卡住怎么办

- 同一门禁错连续修 2 次仍未解，或下一步会触及越权：停手 propose，交督导。
- 图纸或契约本身有缺口：`propose(repair | fix-only)` + 理由；不改图纸、不改需求。
- 拿不到可验收事实（评审完成时刻、调用 ID 等）：写 `blocked.md` 点名缺哪条，不写「已核验」。

## 8. 特殊派发

- **干跑**（REQ-144）：只读，不写仓库；回报任务边界、判据映射与缺口；落盘由督导或工具完成；不提交、不进提交门。
- **独立调查**：只读；产出调查书：事实（file:line / 命令输出）→ 根因 → 方案 A/B（代价、风险、影响面）→ 推荐；不改代码，不替督导裁决。
- **设计草稿**（adhoc，REQ-189）：草稿落 `dispatch/`，不改活动图 pin，不借设计身份写代码。

## 9. 收尾

写完 `report.md`（或 `blocked.md`）立即回 idle：不开宿主 Goal，不轮询等待，不再做额外改动。
