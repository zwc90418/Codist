# DRW-0016 / T11 回执：ARCH 双线 + 里程碑四反模式 + 图纸四问

任务：T11（AC-159 / REQ-134、AC-160 / REQ-135、AC-161 / REQ-136）。
依赖：T08（三轴 / `codist/review@2`）+ T09（输入绑定 / coverage / stale）。
证据目录：`dispatch/DRW-0016/T11/run/`；`gates.log` 每行带 `out=` 与 64 位 sha256，
由 `run/_gate.py` 按**落盘字节**重算。命令在 `F:\codist` 下执行，`PYTHONPATH=src`、
`PYTHONIOENCODING=utf-8`。

## 1. 逐条命令 → 退出码 → AC case

自评审共 4 轮（`T10-T11/codex-r1…r4.md`），**最终证据是 `*r4`**（r4 = 0 P0 / 0 P1 /
0 P2）。`01…04` 是 r1 前捕获、`*r2`/`*r3` 是中间轮捕获；旧 `.out` 与日志行保留不改写，
`gates.log` 有 `ANNOTATION`。

| # | 命令 | 退出 | 证据 | 对应 case |
|---|---|---|---|---|
| 01r4 | `py -m unittest tests.review_rubric.arch_macro.probe` | **1（期望）** | `run/01r4-arch-macro-probe.out` | AC-159/c1 的**红色收据**：失败在 `probe.py` 的 `self.fail(RECEIPT)`，文案逐字 `AssertionError: test_c1 期待 coverage 缺 macro 被拒，review_rubric#arch_macro 尚未实现，AC-159/c1`（先真实调用两次：缺 macro 被拒、双线齐放行，再无条件 fail） |
| 02r4 | `py -m unittest tests.test_m6_review.ArchReview -v` | 0 | `run/02r4-arch-review.out` | AC-159/c1 `test_c1`（缺 macro/micro 被拒；两线各自独立入口）、c2 `test_c2`（双线结论冲突给单一结论被拒；operator 裁决记录可放行；裁决者必须 operator）、c3 `test_c3`（四类候选未逐条判级被拒；逐条 P0–P3+证据放行；集外声称降 P2）、c4 `test_c4`（fundamental 降 P2 被拒；必须 fail+P0+`fundamental:true`+operator 决策；缺布尔也拒）、c5 `test_c5`（双线齐全 + 候选逐条判级通过；删任一条都拒） |
| 03r4 | `py -m unittest tests.test_m6_review.MilestoneReview -v` | 0 | `run/03r4-milestone-review.out` | AC-160/c1 `test_c1`（to_state 不可证被拒；只读 `closure_model.l0_closure`，源码无 `subprocess`；计划读不到保留结构化 `problems[]`）、c2 `test_c2`（缺/不完整 `drawing_advice` 拒）、c3 `test_c3`（插入缺 after / 缺下游重确认 / 下游有图缺 impact 记录都拒）、c4 `test_c4`（命中反模式无码拒；未命中却出现该码也拒）、c5 `test_c5`（可证 + advice 齐全放行；缺 `requirement_milestone` 不默认通过） |
| 04r4 | `py -m unittest tests.test_m6_review.DrawingReview -v` | 0 | `run/04r4-drawing-review.out` | AC-161/c1 `test_c1`（AC 未被 `ac_verdicts` 覆盖拒；AC 集合从图纸 scope 读）、c2 `test_c2`（weak/unverifiable 无替代验证拒；manual 三件套算替代验证；verdict 闭集）、c3 `test_c3`（N4 下要求 AST/运行证据拒；有沙箱不触发）、c4 `test_c4`（模块/分层/组件归属与 ARCH 不一致拒）、c5 `test_c5`（完整放行；`@6` 只记 P2 债；产品 schema `drawing-json@1` fail-closed；判 finding 必须绑定 finding；任务顺序不被序列化重排） |

## 2. ARCH 双线 coverage

| 项 | 落法 | 证据 |
|---|---|---|
| 闭集 | `review_rubric.ARCH_LINES == ("macro","micro")`；`review_schema.COVERAGE_LINES` 同一份 | `test_c5` 逐条删除验证 |
| 位置 | 报告 `coverage.lines.<macro|micro>`（`review_schema` 只做容器级形状：`conclusion` 字符串、非空 `evidence` 数组、可选 `focus`；未登记线拒） | `test_c2` 断言题面段仍是合法 `@2` |
| 独立入口 | `review_rubric.arch_macro` / `arch_micro` 各自只判自己那条线 | `test_c1`：只有 macro 时 `arch_macro` ok、`arch_micro` 拒、`arch_review` 拒（不合并成单一结论） |
| 该线关注点 | macro=`technology/build_buy/structure`，micro=`components/layers/lifecycle/dependencies`；缺一条即拒 | 同上（路径 `/coverage/lines/<line>/focus`） |
| 双线结论 | 一致时报告 `conclusion` 必须一致；不一致时必须有 `rubric.lines_disagreement{macro,micro,decided_by=operator,resolution}` | `test_c2` |
| fundamental | `rubric.fundamental: true` 时必须 `conclusion=fail` + 一条 `severity=P0` 且 `fundamental:true` 的 finding + `rubric.operator_decision`；P2/P3、缺布尔、`false` 一律拒；`E_RUBRIC_ARCH_FUNDAMENTAL` 也在唯一码表里 | `test_c4`（三条反例 + 合法出口） |

## 3. 遗漏候选集：机器先算，评审逐条判级

`review_checks.arch_omission_candidates(prd_block, arch_block, drawings)`（service 入口
`arch_candidates(root)` 从计划 pin + 已注册 PRD/ARCH 图纸最新快照读事实；读不到返回
`E_RUBRIC_FACTS_UNREADABLE`，不凭空编）。

| 类 | 判定 | 夹具里的实例（`test_c3`/`test_c5`） |
|---|---|---|
| `req_without_component` | PRD 的 REQ 不在任何 `components[].req_refs` | `REQ-141` |
| `component_without_layer` | 组件没有任何模块落层（`modules[].component`） | `beta` |
| `tech_without_decision` | `technology[]` 既无 `decision` 也无 `na:true` | `storage` |
| `entrypoint_without_producer` | 图纸 `entrypoints[].invoke` 的 `{python} -m codist.<mod>` 没有被任何任务的 `declarations.created`/`deliverables` 生产 | `EP-01@DRW-0007`（`codist.zzz`） |

判级要求：`rubric.omissions[]` 每条 `{kind, subject, severity∈P0–P3, evidence}`；
缺一条 → `E_RUBRIC_ARCH_CANDIDATE_UNJUDGED`；集外“遗漏” → `E_RUBRIC_OMISSION_UNGROUNDED`
（P2 债，不判红）。候选集只提供**下限**，评审不得凭模型编造遗漏判红。

## 4. 图纸四问：替代验证清单与 N4 边界

| 题 | 固定码 | 判据 | 替代验证 |
|---|---|---|---|
| `drawing-four#1` | `E_RUBRIC_DRAWING_ARCH` | 模块在 ARCH 模块表、分层在 ARCH 层集合，且**层/组件归属**与 ARCH 一致；ARCH 没声明模块也拒（无从对齐） | 改图纸对齐 ARCH，或先改 ARCH 再升版图纸 |
| `drawing-four#2` | `E_RUBRIC_DRAWING_SOLVES` | 答案必须写 `wiring`（entrypoint invoke/e2e 或真实测试目标） | 接线层用 EP 的 invoke 与 e2e 同签名验证 |
| `drawing-four#3` | `E_RUBRIC_DRAWING_AC`（子码 `…_AC_UNCOVERED` / `…_AC_ALTERNATIVE` / `…_AC_VERDICT`） | `ac_verdicts` 覆盖 scope 全部 AC；`verdict∈strong\|weak\|unverifiable`；weak/unverifiable 必须 `alternative` | 可执行命令 / 可复核文件 / manual 三件套（why/judge/due） |
| `drawing-four#4` | `E_RUBRIC_DRAWING_TASKS` | 答案必须写 `tasks`（任务 id 顺序）与预算判据 | 任务顺序按 `after` 边判，超预算记 P3 |

`ac_verdicts` 的 AC 集合由 `review_checks.drawing_ac_refs(drawing_block)` 从图纸
`scope.ac_refs` 读（不是报告自己声明）——`test_c1` 断言缺失的正是 scope 里的 `AC-161`。
四问判 `finding` 但报告里没有同码 finding → `E_RUBRIC_ANSWER_UNBOUND`（判级与 finding
只能有一处，与 PRD baseline 同规则）。

无实现沙箱（N4，`sandbox=False`）时**只判声明完整性与可解析性**：finding 里出现
`requires=ast|runtime`、或措辞命中 `ast/运行证据/运行结果` 即拒
（`E_RUBRIC_DRAWING_N4_EVIDENCE`）；`test_c3` 同时验证“有沙箱时同一份报告不触发”。

版本边界：`drawing_schema_version` 只认**原图契约** `codist/drawing@N`；注册产物
`codist/drawing-json@1` 不含原图版本 → 版本不可确定 → `E_RUBRIC_FACTS_UNREADABLE`
（fail-closed，不得享受存量豁免）。明确的 `@6` 图：所有 block finding 降为 P2 债并加
`E_RUBRIC_DRAWING_LEGACY`，`ok=True`，不回溯判红（`test_c5`）。

## 5. 已知边界

- `to_state` 可证性只做 **L0 覆盖评估**（`closure_model.l0_closure`：里程碑 REQ 被
  图纸 `scope.req_refs` 覆盖、AC 被任务 `traces.ac_refs` 认领）。L1 执行面（逐 case
  退出码）仍归收口（T01/T12），不在这里跑；判定路径不 import `subprocess`、不跑
  `codist.closure check`（`test_c1` 断言源码无 `subprocess`、实现里调用 `l0_closure`）。
  读取失败时 `milestone_to_state_from_root` 返回 `problems[]`（含 code/path/fix），
  `gaps/blocking` 只是投影；纯函数 `milestone_to_state` 各路径都带 `problems`。
- 本任务不改 `src/codist/review.py`：`check_arch_review` / `check_drawing_review` /
  `milestone_to_state` 是 service 入口，CLI 接线归后续任务；图里 W-22…W-25 的 CLI
  负例仍只证明 `review check` 的既有拒绝路径。
- `fundamental` 的 operator 决策是**声明 + 可核字段**（`decided_by=operator` +
  `operator_decision`）；真正的裁决通道在 REQ-139（M7 实现）。
- 影响面/候选集依赖“账本 `drawing.validated` 是图纸已注册版本的最新事实”这一既有
  口径：账本与注册投影不一致时一律 `E_RUBRIC_FACTS_UNREADABLE`，恢复方式见该码的
  `fix`（`py -m codist.drawing registry rebuild --check` / `py -m codist.plan --check`）。
