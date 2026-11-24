> 对象：`drawings/DRW-0024.md` rev1，`drawing_hash = 5063bb63…`
# 干跑结论：有缺口

10 条 AC 的 **20 个验收命令逐字匹配，均绑定了正确的 `expected[]`**。阻塞点不在命令字面，而在 AC-23 夹具、T01/T02/T04 的验收顺序，以及同一判据能否在生产入口生效。

## P1（必须改）

1. [`drawings/DRW-0024.md:1117` T04 `prerequisite` / C-04；`src/codist/review.py:181`] **AC-23 的正例还不能交给 worker。** 两个 `RV-0007` 路径均不存在；现有 `check` 必须传 `--type`，不接受位置参数或 `--blast`。图里把造夹具写进了 `order_reason` 和完工失败条件，但后者不能拦派工；也没定位置参数指向文件还是目录、sidecar 如何定位并绑定报告、diff、图纸任务和受审材料。→ 签前定夹具布局和解析契约；由督导在派 T04 前出具可复核的夹具就绪收据，证明 `undeclared` 非空且 break finding 确实覆盖。保留原 AC 命令及退出 `0`，worker 只改实现，负例只写临时根。
2. [`drawings/DRW-0024.md:728` T02 X-05；`drawings/DRW-0024.md:1261` T04 D-01；`src/codist/submit.py:674`] **同一条越界规则有两个施工归属，却没指定一个生产判据。** T02 要在 run/check 判 baseline 和 delta，T04 又负责 `--blast`；T04 只在测试交付物里声明消费 `ReviewLenses`，现有 `accept_code` 也不会自动调用它。→ 指定一处计算 `changed − declared`、一处判 break finding 是否覆盖，明确 run、两种 check 入口及验收如何复用；用同一组无关 finding、仅在别栏、未引用的反例穿过这些入口。不能让 `--blast` 单独绿、普通验收仍收同一坏报告。
3. [`drawings/DRW-0024.md:478` T01 X-01/X-02；`drawings/DRW-0024.md:291` W-01] **AC-185/c2 的义务被提前绑到 c1。** X-01 要 C-02 证明 run 与 `accept_code` 共用束内重验，但步骤直到 C-03 才实现它。W-01 又写「清单哈希随之变化」，同时要求不改旧清单。→ X-01 只验确定性重建和两种定位同一制品；把代码字节、证据字节两项变更都留在 C-03/X-02。明确是重算绑定不匹配，磁盘上的旧清单与旧报告字节不变。
4. [`drawings/DRW-0024.md:600` T02 `order_reason` / X-01；`drawings/DRW-0024.md:1117` T04 `depends_on`；`src/codist/review.py:799`、`src/codist/review.py:896`] **T02 的端到端证据缺少能在本棒交付的报告路径。** 当前 run 做 `reuse/probe` 后写带 @2 围栏的运行记录，代码明确说它不是放行报告。T02 却要求真实 run 调一次假评审、产出三栏且被 check 接收，同时把正式 JSON 写出留到依赖 T02 的 T04。→ 明确哪一棒交付真实的「预筛 → 一次评审作答 → 组装 → check」最小链路，并让对应 AC 在该链路就绪时验收。不能把 probe 算成评审调用，也不能用测试手拼的报告代替生产者输出。
5. [`drawings/DRW-0024.md:746` T02 D-01 `consumes`；`arch/ARCH-0001.md:2016`、`arch/ARCH-0001.md:2034`] **T02 把 domain 到 service 的依赖写成了合同。** `review_lenses` 需要的是 `code_facts` 值，不应消费 `code_bundle#CodeBundle` 服务符号。→ 让 CLI/service 读清单并注入纯数据；重写 D-01 的消费声明，保留 T02 对 T01 的排程依赖，生产 domain 不反向 import service。
6. [`drawings/DRW-0024.md:959` T03 X-01/D-03；`drawings/DRW-0024.md:1069`；`src/codist/review_checks.py:1169`、`src/codist/review_checks.py:1465`] **T03 写对了历史兼容目标，但还没把新旧分流落到真实注册门。** 图里的测试入口点名 `review_rubric.arch_review`；当前它由 `check_arch_review` 包装，注册则走 `review_record_gate → review_checks.gates`，并不因测试直调 rubric 通过就获得同样判定。→ 指定注册门和 rubric 共用的五条判据入口，以受控的路径和原字节哈希识别历史例外，不信报告自声明或缺栏；同一生产门验证「历史不变、新报告缺栏拒绝、无证据 P1 拒绝」。产出 P1 的反例应给设计事实，不能只读回夹具预填的 P1。
7. [`drawings/DRW-0024.md:1240` T04 X-04 / D-01 `invariants`；`reqdiscuss/codist/REVIEW.draft.md:170`；`prd/PRD-0001.md:320`] **17/12 名字对，但仅锁名字和 `fix` 非空不足以保留 block 语义。** 原码表有 JSONL 事件顺序、未闭合 pass 等触发条件，新合同又禁止恢复 `review.jsonl`。现判据可以靠登记常量、只真测未知 finding 一个分支而绿。→ 签前逐项定旧码在 @2 的触发、阻塞结果和可执行修法；无直接等价的旧形态明确兼容边界。保留 code 专用闭集和 PRD rev34 原字节回放。
8. [`drawings/DRW-0024.md:1451` T05 X-01 / `declarations.modified`；`src/codist/scaffold.py:12`；`src/codist/worker.py:118`] **骨架可单测通过，不等于派发前实际使用。** 现有 scaffold 只做 `propose`，worker 的 drawing context 另内联一份 `skeleton`。T05 没说明替换这份骨架，还是由督导显式执行新入口；也没列各目标骨架对应的校验器。→ 指定唯一生产调用点、目标类型和对应校验器，用真实派发路由的 `stage`、机器判的 `mode` 验最小填值。若覆盖 code delta 骨架，T05 还要等 T02 的轴规则，或明确本棒只覆盖首轮。

## P2（建议改）

1. [`drawings/DRW-0024.md:342` W-04；`drawings/DRW-0024.md:372` W-06；`drawings/DRW-0024.md:1192` T04 C-07] **收据对错了负例。** W-04、W-06 的两个测试方法没有独立步骤或 `done_when` 证据；C-07 自称证明 W-06，实际验的是 `BLAST_UNREPORTED`，不是 `REVIEW_RECORD_STALE`。→ 分开列 stale 与漏报收据，显式接入对应命令和业务拒绝码。C-07 是补充命令，不是 AC-23 原命令的替代。
2. [`drawings/DRW-0024.md:350` W-05；`drawings/DRW-0024.md:1471` T05 D-01；`drawings/DRW-0024.md:1512` `authority_of`] `teaching_cards#TeachingCards` 有权威声明和 wiring，但 D-01 无 `produces`；而 EP-05 的正例只覆盖 scaffold。→ 补齐导出及真实消费者，分别证明 scaffold 生成、doctor 消费，别用同名测试类充当生产符号。
3. [`drawings/DRW-0024.md:704` T02 X-01/X-04；`prd/PRD-0001.md:259`、`prd/PRD-0001.md:2278`] 恒真断言识别已经写入，不是漏项；仍应补 `break` 不适用却未解释的拒例，以及 delta 的旧未结 finding、最新 `code_facts` 和 P0 例外的成对验收。只把未改行新增 P1 拒掉，不能证明 delta 范围正确。
4. [`drawings/DRW-0024.md:196` `ceilings`；`drawings/DRW-0023.md:210`；`arch/ratchet.json:204`] **本版是 400 行，不是 M8a 的 900 行。** 五个新模块的 domain/service 登记与 ARCH rev29 一致；风险在存量接线预算：`review.py` 2044/2052 行，`review_model.py`、`review_rubric.py`、`review_schema.py` 均在基线上。→ 保留新文件限额，给共享文件逐棒列净行数预算；优先把 T04 的报告切换、blast 和码表拆成可独立验收的子步，而非把逻辑塞进旧 CLI。
5. [`dispatch/M8/M8B/PRE-TODO.md:77`；`arch/impacts/PRD-0001.rev37__ARCH-0001.rev29.json:16`] PRE-TODO 点名的影响面更新仍待办：快照的 `affected.drawings` 有 DRW-0023，无 DRW-0024。→ 由督导在注册前完成并核验，不转给施工 worker。

## 我确认没问题的点（简短）

- 两份机器块解析后一致，重算摘要与声明一致。下表各区间均按顺序配对；**无 AC 漏绑、无命令改字**。另有 5 个同字面、预期退出 `1` 的 red 步，以及 1 个补充负例 T04/C-07。
  
  | PRD 验收 | 任务／green 步／断言 |
  |---|---|
  | AC-18 c1–c5 | T02／C-02–06／X-01–05 |
  | AC-19 | T02／C-07／X-06 |
  | AC-20 | T04／C-02／X-01 |
  | AC-21 | T04／C-03／X-02 |
  | AC-23 | T04／C-04／X-03 |
  | AC-24 | T04／C-05／X-04 |
  | AC-25 | T04／C-06／X-05 |
  | AC-184 c1–c5 | T03／C-02–06／X-01–05 |
  | AC-185 c1–c2 | T01／C-02–03／X-01–02 |
  | AC-192 c1–c2 | T05／C-02–03／X-01–02 |
- 显式任务依赖无环，五个 `prerequisite` 都用合法的 `prd_registered` 谓词。17 个 block 名和 12 个 finding 名与讨论稿 §5 逐项一致；磁盘上确有 45+2 份 @2 报告，其中原 45 份有 8 份 ARCH 报告缺该透镜。
- 图上已明确恒真断言反例、缺证据 P1 拒收、历史原字节回放、派生视图不得放行，以及 worker 卡和 skills 分用行数限制。**未核**实际回放判定和运行结果：本次未跑测试、未写文件、未改 Git、未注册。