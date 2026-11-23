> 对象：`drawings/DRW-0024.md` rev1，`drawing_hash = 12f63043…`

# 干跑结论：有缺口

## P1（必须改）

1. **AC-23 缺派工前的夹具交接。** [`drawings/DRW-0024.md:1097` `T04.prerequisite`；`dispatch/M8/M8B/PRE-TODO.md:60`] `reviews/RV-0007` 和配套 bundle 均不存在；T04 唯一机器前置是 PRD 已注册，而 worker 又不能写 `reviews/**`。→ 督导派 T04 前交付可只读预检的夹具，钉住报告入口、bundle 定位、diff、任务声明及哈希，并确认正例确有非空 `undeclared` 且 break finding 覆盖它。夹具未就绪不派工；PRD 命令不改。
2. **AC-23 的关键负例没有可执行绑定。** [`drawings/DRW-0024.md:1200` `T04.expected[X-03]`；`drawings/DRW-0024.md:365` `W-06.negative`] `C-04` 只跑固定正例；W-06 另测的是 stale。即使实现完全跳过越界判定，两条命令仍可能绿。→ 保留 `C-04`，另绑一条必跑证据：在临时根保持输入绑定和其余字段有效，只移除或错绑 break finding，调用真实 `check --blast` 并断言非零及 `E_REVIEW_BLAST_UNREPORTED`；与 AC-18/c5 共用覆盖判定。
3. **T01 没有接上真实验收入口。** [`drawings/DRW-0024.md:549` `T01.declarations.modified`；`src/codist/submit.py:137`、`src/codist/submit.py:674`] 图只声明修改 `review.py`，但 `submit.accept_code` 不经它，现有 `_report` 只核制品文件本身。保持 bundle 不变、只改受审代码或任务证据时，这条路径不会重验成员。→ 将 `submit.py` 或它实际调用的共享验收接缝纳入 T01，明确生产侧谁生成清单，并让 `run` 与 `accept_code` 共用一处束内字节重验。
4. **T02 的三透镜没有闭合到 T04 的报告发布与放行。** [`drawings/DRW-0024.md:699` `T02.expected[X-01]`、`drawings/DRW-0024.md:1263` `T04.D-02.consumes`；`src/codist/review.py:896`、`src/codist/review.py:1009`] T02 已要求真实 `run/check` 接收结构化作答，但现有 `run` 发布的是不可放行的 `.report.md` 探针记录，T04 才负责单文件 JSON；图中 T04 对透镜的消费还只挂在测试交付物上。→ 明确哪一棒切换正式报告生产路径，以及 `run`、`check`、`accept_code` 如何复用同一套语义判定。AC-18/c1 要让真实链路拒绝“引用合法 rule、但仅凭低概率假设要求加抽象层”的报告，而不只规定 arch 栏“不得这样答”。
5. **T03 的生产接线不在任何任务的修改声明里。** [`drawings/DRW-0024.md:1050` `T03.declarations.modified`；`src/codist/review_rubric.py:1208`、`src/codist/review_checks.py:1169`、`src/codist/arch_register.py:288`] T03 要接既有 macro/micro，却不修改任何现存文件；ARCH 注册走 `review_record_gate → review_checks.gates`，不能以测试直调新类证明注册门会拒绝缺证据的 P1。→ 声明并接通新 ARCH 报告的生产校验点。历史回放清单除钉原字节哈希外，还要钉**旧校验器的判定**，不能拿报告自填的 `conclusion` 代替；新报告省略透镜必须有拒收反例。

## P2（建议改）

1. [`drawings/DRW-0024.md:421` `T01.order_reason`、`drawings/DRW-0024.md:855` `T03.order_reason`] T01 说 T03 消费 `code_facts`，T03 和散文则明确不消费。→ 删掉前者的错误依赖；如确需串行，标成排程依赖。T02 对 bundle 的实际生产消费也应写在生产交付物上，而不只写在测试上。
2. [`drawings/DRW-0024.md:1357` `T05.order_reason`、`drawings/DRW-0024.md:1448` `not_consumed`；`src/codist/review_model.py:527`、`src/codist/worker_config.py:90`] 派发前骨架不应等评审报告出现才取 `mode/stage`；`not_consumed` 也与计划中的 `scaffold/doctor` 接线不一致。→ `mode` 直接取适用的机器判定，派发 `stage` 取既有派发路由，声明真实消费者；同时让 AC-192/c2 对“同一门禁修两次仍未解或触及越权即停手并 `propose`”缺失的卡片跑出红，而非只查有无安全阀段落。
3. [`drawings/DRW-0024.md:59`、`drawings/DRW-0024.md:195`；`src/codist/arch_review.py:275`、`arch/ratchet.json:204`] 本图和现行棘轮是 **400 行**，900 是 DRW-0023 的图纸值。`review.py` 实测 2044 行、基线 2052，条目无增长审批；`review_model.py` 和 `review_schema.py` 已贴基线。→ 给 T01/T02/T04 各自写清净行数预算或同任务迁移范围，别把已有基线当增长许可。五个模块的 `domain/service` 归属与 ARCH rev29 一致，粒度风险主要集中在 T04 的发布、绑定、视图和 blast 接线。

## 我确认没问题的点（简短）

- **AC 命令逐字对表：10 条 AC、20 个验收项。** 下列 `C-*` 按列出顺序对应 AC/case；每项都有唯一的 green `expected[].run` 绑定，未发现漏绑或错绑。5 条 red 步骤复用原命令、预期退出 `1`，不冒充验收。
  - AC-185/c1、c2 → T01 `C-02/C-03`（`drawings/DRW-0024.md:444`）；AC-18/c1–c5、AC-19 → T02 `C-02` 至 `C-07`（`drawings/DRW-0024.md:618`）。
  - AC-184/c1–c5 → T03 `C-02` 至 `C-06`（`drawings/DRW-0024.md:878`）；AC-20/21/23/24/25 → T04 `C-02` 至 `C-06`（`drawings/DRW-0024.md:1119`）；AC-192/c1、c2 → T05 `C-02/C-03`（`drawings/DRW-0024.md:1380`）。
- 两份机器块一致，重算哈希与签名字段一致；`produces`、`authority_of` 与 `wiring[].to` 字面闭合，任务依赖无环。17 个 block 码、12 个 code finding 码与草稿 §5 逐字一致。
- 四种假绿测试、缺证据 P1 拒收、45 份历史回放义务均已写入判据；盘上另核到新增 2 份，共 47 份 `@2`。**未核**实际执行结果和历史旧判是否保持：本轮只读，未执行验收命令或测试套件。