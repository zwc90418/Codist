**T2 r1：不通过。P0=0 P1=5 P2=3 P3=0。** 两条定向失败都与 T0 草稿有关，不计入 T2；但 T2 自身存在可复现的错误放行，不能验收。全程只读，未改文件、未写 Git、未跑全量套件。

**P1：错误放行**
- **唯一入口被短路。** `src/codist/review_checks.py:321` 在 `prev == latest` 时直接放行。用真实 PRD rev34 和读不到的图纸消费者调用，得到零 finding，而非空订阅失败。`src/codist/drawing_arch_pin.py:199` 也把最新 hash 不可核与 hash 相等都当作“不 stale”。最小修法：保留注册身份和 hash 核验，但不能用它们替代订阅及快照判定；缺最新 hash 不得判 clean，旧图生效点豁免独立保留。
- **残缺切片可判等价。** `src/codist/slice_digest.py:288` 只检查显式键，不检查展开后的关联 AC 或所属组件。内存中从真实 PRD rev34 移除订阅 REQ 链接的 AC，两侧相同残本得到 `slice_equal`；从 ARCH 移除订阅模块的所属组件亦然。最小修法：散列前分别验证两侧的订阅对象及其必需引用，缺一项即返回不等价；按 schema 区分可选字段，勿误拒历史版。
- **跨图导出只看第一跳。** `src/codist/slice_digest.py:259` 只收 `from == entrypoint:<id>` 的边。在真实 `DRW-0021.rev1` 的首跳目标后追加第二跳，导出判定仍为 `slice_equal`。最小修法：纳入该入口的完整可达解析链；补“只改第二跳应 stale、只改不可达边仍 clean”的对照。
- **报告可以省略跨图 pin。** `src/codist/review_checks.py:389`、`src/codist/review_checks.py:1752` 的必需 pin 集不含跨图依赖。实读 `DRW-0002.rev23` 有指向 `DRW-0001` 的入口 `ref`，返回的必需集却只有 PRD；省略 drawing pin 就不会进入导出比较。最小修法：在 T2 写集内从消费图的 `ref`、跨图 `depends_on` 补齐必需上游，对缺 pin 或不能核定目标版本的报告拒绝；按既有生效点验证历史记录。
- **里程碑比较丢失对象身份。** `src/codist/review_checks.py:280` 不核 pin 的 `id`；把真实 PLAN rev24 的摘要配上 `NO_SUCH_PLAN`，得到零 finding。`src/codist/slice_digest.py:178` 还会跳过 payload 残缺的较新确认事件，退回旧版。最小修法：先核规范 PLAN 身份，再按最新确认版严格比较 `(rev, plan_digest)`；该版残缺或冲突即拒，仍不读工作区计划。

**P2：订阅与证据**
- **ARCH 的 `tech` 订阅在真实投影中失真。** `src/codist/review_checks.py:251` 读取注册 drawing JSON，而该投影不保留图纸顶层 `tech`。用真实投影生成函数处理只在顶层声明 `json` 的图，订阅从 `['json']` 变成 `[]`，无关技术变动遂触发重评。另在 `src/codist/slice_digest.py:214`，`flock` 会误命中 `portalocker, not flock`。最小修法：读取与登记 hash 匹配的消费图正文取得顶层声明，并按已选技术名匹配，不做任意子串匹配；测试使用真实投影。
- **历史评审回归用报告自证 scope。** `tests/test_slice_digest_backfill.py:98` 把同一报告的 `coverage` 当作独立 `scope` 传给 `bind_inputs`。51 份文件确实被读取，改前、改后结果集合也确实相同，但这不能证明独立范围绑定正确。最小修法：从被评制品取得 scope，取不到明确记为拒绝；用同一独立输入分别对照改前和改后。
- **草稿错报失败原因，漏列 T2 红项。** `dispatch/M7B/T2/draft-report.md:7` 写“两条均为 `E_REVIEW_DEBT_COVERAGE`”；实际 `dispatch/M7B/T2-FINISH/run/02-targeted-suite.out:282` 是已注册 ARCH **25** 对工作稿 **26** 的断言失败，`:291` 才是 `DRW-0022` 不在债务清单。全量收据还明确有 T2 语义相关失败：`dispatch/M7B/T2-FINISH/run/03-unittest-discover.out:599`、`:608` 是 ARCH stale 旧预期，`:6164`、`:6183` 是未引用术语及 `out_of_scope` 的旧预期。最小修法：逐条更正归因；旧断言与新设计冲突的，列为 T2 验收未决并申请精确测试写集，不回退新语义，也不归给 T0/T1。

**已核实**
- 三处都有委托路径：`review_checks` 直接调用，`drawing_arch_pin` 经 `_same_content` 调用，`arch_evidence` 在已注册 ARCH 落后时调用。**有接线不等于唯一判据**，短路见 P1。`W_ARCH_PRD_BEHIND_CLEAN` 仅由 `src/codist/arch_evidence.py:189` 发出；`E_ARCH_PRD_NOT_LATEST` 的原始发码仍在 `src/codist/arch_schema.py:486`，未注册候选保留原规则，只有已注册且切片等价才降为 warning。
- PRD 正常路径纳入 schema、订阅 REQ、正文命中术语及关联 AC；`out_of_scope` 不污染全部 REQ。ARCH 正常路径含模块、组件、全局 layers、相关 ADR、target_state、technology/build_buy。图纸自身走整图 hash；里程碑 pin 比较未读工作区计划。生产订阅不取报告 `coverage`；未知字符串 kind 和空订阅在领域入口会拒绝，调用方短路与残缺引用是例外。
- 独立复算 **33 个 PRD 相邻对（1→34）和 22 个 ARCH 相邻对（3→25）**，逐项与 golden 一致，不是用手写区间代替计算。用 `HEAD` 的改前 `review_checks` 与当前实现只读回放 **51** 份记录：现有测试口径下，两版均为绑定 **0 过／51 拒**；单独核 pin **8 过／36 拒／7 份非 v2**，文件名集合也一致。能证明 golden 内容可复算；现有收据未单列其首次生成命令。
- `01` 收据确为 **5/5**，`05` 为 **67/67**；未见这五项使用 `--no-strict`、mock 判定或未来码替代。`02` 为 **189 项、2 败**；`03` 外层汇总为 **3404 项、93 败、19 错、3 跳过**；`04` 仅报 PRD rev35 未登记。行数独立对账通过：`slice_digest` **350**，`prd_revision` **−99**，`review_checks` **−4**，`drawing_arch_pin` **−2**，`arch_evidence` **+90**。

**写集外事实**
- `git diff --stat`：已跟踪 **33 文件，+1949/−530**，不含未跟踪项。T2 写集外的已跟踪变更包括：PRD/ARCH 工作稿；`docs/` 下的里程碑草稿、TODO、锚点基线；需求 `claims`/`coverage`；源码 `arch`、`arch_clock`、`arch_layers`、`arch_model`、`arch_register`、`arch_review`、`closure`、`codes`、`declarations`、`drawing_checks`、`drawing_codes`、`drawing_registry`、`drawing_schema`、`plan_inputs`；以及五个 ARCH／能力绑定测试文件。
- 写集外未跟踪项另有 T0 grants/impact、`DRW-0022` 草图、M7B 设计与需求记录、`debt_due`、`test_gate_decoupling`、T0/T1 派工目录及历史派工杂项。未见 `ledger/`、`reviews/`、`OWNERS.json` 或 ratchet 改动。**共享工作树能证明这些差异存在，不能仅凭 diff 归责给 T2。**