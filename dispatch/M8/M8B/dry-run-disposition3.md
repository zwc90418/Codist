# DRW-0024 第三次干跑处置：注册不掩盖（督导，2026-11-23T23:00+08:00）

> 三次干跑（`dispatch/DRW-0024/dry-run.r1-old.md`、`dry-run.r2.md`、`dry-run.md`）共 20 条 P1。
> 前两轮 12 条已改图；第三轮 8 条 P1 + 5 条 P2 属**施工期才能定死的接线细节**，按 M8a 的既有口径处理：
> **不掩盖、不转嫁给 worker 自裁**——逐条写进对应任务 prompt 的"必须项/禁止项"，由 worker 撞上时 `propose`，
> 我裁决。owner=supervisor，due=M8b 收口前。已写进图纸散文 §5 与各任务 prompt。

| # | 干跑意见 | 落点 |
|---|---|---|
| P1-1 | AC-23 夹具布局/解析契约未定 | 我在派 T04 前交付并提交 `reviews/RV-0007` + `reviews/RV-0007.bundle.json`，并出具"夹具就绪收据"（含 `undeclared` 非空、break finding 覆盖、报告↔bundle 的 sha256 绑定）；`--blast` 的位置参数与 sidecar 定位规则写进 T04 prompt 的"必须项" |
| P1-2 | 越界规则两处归属（T02 与 T04） | prompt 定死：`changed − declared` 只在 `code_bundle` 算一次；"break finding 覆盖"只在 `review_lenses` 判一次；`--blast` 与普通验收都调这两处，不允许 `--blast` 单独绿 |
| P1-3 | AC-185 c1/c2 义务错位 | prompt 定死：X-01 只验确定性重建与两种定位同一制品；"改受审代码或任务证据 → stale"只在 C-03/X-02；W-01 断言改成"重算绑定不匹配，磁盘旧清单与旧报告字节不变" |
| P1-4 | T02 端到端证据缺能在本棒交付的报告路径 | prompt 定死：T02 交付"预筛 → 一次假评审作答 → 组装 → `check` 接收"的最小链路（运行记录不等于放行报告；不得用测试手拼报告冒充生产者输出）；T04 负责把它升级为正式 @2 JSON 单文件 |
| P1-5 | `review_lenses` 依赖 service（层违规） | prompt 定死：`review_lenses` 只收 `code_facts` 纯数据（由 CLI/service 注入），**不 import** `code_bundle`；`depends_on` 只表排程 |
| P1-6 | T03 新旧分流没落到真实注册门 | prompt 定死：五条判据只在一处（`review_rubric` 的 arch 入口），`review_record_gate → review_checks.gates` 复用它；历史例外按"路径 + 原字节哈希"识别，不信报告自声明；同一生产门验"历史不变 / 新报告缺栏拒 / 无证据 P1 拒" |
| P1-7 | 17/12 码表只锁名字不够 | prompt 定死：逐码写"@2 下的触发条件 + 阻塞结果 + 可执行修法"；无直接等价的旧形态（如 JSONL 事件顺序）明确写"@2 不适用，兼容边界=历史字节回放"；保留 PRD rev34 原字节回放 |
| P1-8 | T05 骨架可单测 ≠ 派发前真用 | prompt 定死：唯一生产调用点是 `worker.run` 组装 prompt 前的骨架生成；列出每类目标（prd/arch/drawing/code delta）对应的校验器；用真实派发路由的 `stage` + 机器判 `mode` 验最小填值；覆盖 code delta 骨架时等 T02 的轴规则，否则明确"首轮只覆盖非 delta" |
| P2-1 | W-04/W-06 收据对错负例 | prompt 定死：stale 与"漏报越界"两份收据分开做（C-07 不是 AC-23 原命令的替代） |
| P2-2 | T05 `produces` 缺失/测试类冒充生产符号 | prompt 定死：`teaching_cards` 必须导出真实符号并被 `worker.run`/`doctor` 消费 |
| P2-3 | AC-18 仍缺 break 不适用未解释、delta 范围成对验收 | 写进 T02 prompt 的必须项 |
| P2-4 | 存量文件行数预算 | 已写进各任务 order_reason（等量替换，新增行先腾出） |
| P2-5 | 影响面快照缺 DRW-0024 | 我注册后立刻 `widen_impact` 并核验（§PRE-TODO 已列） |

**结论**：图纸 rev1 可注册；这 13 条不是"已知会错"，是"施工时必须按指定落点做，撞上就 propose"。
