角色：独立只读调查 worker。使用 agy / `gemini-4-carbon-high` / high。不得修改仓库、不得写 Git、不得运行全量测试套件；可读文件、账本与运行只读探针。产出只写 `dispatch/M10/investigation-m10c-foundation-surface.md`。

背景：操作员 2026-12-05T11:59-05:00 选择提前 M10C 收敛地基，范围仅限 `reqdiscuss/codist/2026-12-05-m10c-convergence.md` §05/§06。PRD rev53 已注册（REQ-210/AC-236、REQ-211/AC-237），ARCH rev74 已注册（seq 1891，新增 planned `ledger_time_view` 与 `supervisor_lineage`），plan rev40 已确认（seq 1892）。DRW-0063/T01 因正式累计 @2 新 P1 硬止损挂起，不得再派同模块补丁；新地基图将正式 superseded 它。

必读：
- `prd/PRD-0001.md` 的 REQ-02/87/179/190、REQ-210/211、AC-205/219/236/237
- `arch/ARCH-0001.md` 的 ledger/supervisor 组件、两个 planned 模块、M10C target_state
- `reqdiscuss/codist/2026-12-05-m10c-convergence.md`
- `dispatch/M10/DRW-0063.rev1.md` 与 `dispatch/M10/adjudication-t05-architecture-stop.md`
- 当前 `src/codist/ledger_store.py`、`ledger_core.py`、`ledger_view.py`、`supervisor_recovery_projection.py`、`supervisor_resume.py`、`supervisor_wake.py`、`supervisor_loop.py`、`gate_adjudication.py`、`doctor.py`、`worker.py`、`next.py`（或实际 next 模块）、`handover.py`、`authority.py`/`supervisor_authority.py` 等真实消费者

请回答以下问题，所有结论给 `file:line` 或账本 seq：

1. **REQ-210 实现面**：生产写者目前在哪里读时钟、在哪里比较 at、在哪里 append？哪些公开 API 接受显式 at？提出 `ledger_time_view` 的最小纯函数 API（可见前缀、有效时间、前缀最大 at），说明怎样保证锁内只读一次时钟、时间门与 append 同点、拒绝显式 at 且零追加、REQ-87 CAS 不削弱。
2. **九类消费者**：逐一找出 supervisor、doctor、worker、next、judge、handover、authority、resume、recovery projection 当前读取/过滤账本事件的入口与 at/clock 比较点。哪些应改调唯一模块，哪些只是消费已投影事件？给出“模块外禁比 at 与时钟”的 AST 检查可行口径与不可避免的边界（例如测试、doctor 告警）。
3. **历史与恢复不变性**：列出冷启动、常驻、裁决三条路径如何共用可见前缀；全账本关键折叠（活动图、当前任务、已受理集合、收口摘要）怎样做改动前后逐字节对比。指出 DRW-0063 F-01 的语义绑定因果/提交时点因果混用是否会被新时间视图根治，还是仍需额外结构修复。
4. **REQ-211 实现面**：当前正式评审失败、修复轮、superseded_by、repair、显式承接、accepted 分别由哪些事件/字段表达？现有 REQ-179/AC-205 的 @1/@2 计数与熔断在哪里实现？提出 `supervisor_lineage` 的最小纯域 API，说明谱系连接、无关谱系隔离、仅本谱系 accepted 清零、第 6 次失败/第 3 修复先到触发、`BLOCK_LINEAGE_NONCONVERGENT` + `BLOCK_CODE_TABLE@3`、一条 inbox A/B/C、C 双条件与第二次起复盘题面的落点。
5. **任务拆分与写集**：建议拆成几个任务（优先 2 个，最多 3 个），每个任务给精确允许写路径、冻结路径、依赖、验收 case 映射。指出哪些现有文件已到 400 行棘轮上限、需要新模块还是 headroom；不得建议放宽门禁或改历史事件。
6. **风险与决策**：给方案 A/B（A 推荐），列代价、风险、影响面、需要督导代决还是操作员授权；若发现 PRD/ARCH 本身不可实现，明确指出阻断条款，不得自行缩范围。

报告结构（写满，不要只交摘要）：
- 结论（≤10 行）
- 已核事实（file:line / seq）
- REQ-210 实现面与 API 建议
- 九类消费者迁移表
- 历史/恢复不变性验证设计
- REQ-211 实现面与 API 建议
- 任务拆分/写集/行数预算
- 方案 A/B 与推荐
- 风险、待决与验收映射

只读，不修改文件；报告文件本身是唯一允许写入的路径。
