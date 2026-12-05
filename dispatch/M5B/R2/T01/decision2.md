# T01 第 1 轮评审结论：fail（6 p0 / 1 p1 / 2 p2）——按条修

评审产物：`reviews/DRW-0017.rev1.review.r1.json` 与 `.md`。先读它，再按下面每条的**验收证据**改。
不许用“把用例改宽”来关掉任何一条；也不许把 block 降成 warning。

## p0

**RV-03 PRD 正文不可读时不许静默通过（`arch_register.load`）**
- 现状：未注册 ARCH + `_prd_block=None` → 退回 `validate(block)`，组件 `req_refs` 完全不判。
- 要求：未注册版本拿不到**钉住那一版**的 PRD → 报 block（新码，例如
  `E_ARCH_REQ_UNREADABLE`，进 `drawing_codes` + `docs/DRAWING-CODES.md` + 能力基线）。
- 验收：临时 root 只有 registry、没有 `prd/PRD-0001.md` 时，`arch_register.check_file` 必须
  block 并点名“读不到钉住的 PRD rev”，不能返回 `[]`。

**RV-04 必须按 ARCH.prd 的 rev/hash 取需求集合（`_prd_block`）**
- 现状：只按 id 读当前 `prd/PRD-0001.md`；PRD 正文改版后可以伪造 REQ 集合。
- 要求：从 `prd/REGISTRY.json` 找到 `ARCH.prd.rev` 对应的 `prd_hash`，重算正文哈希比对；
  不一致 → block（`E_ARCH_PRD_MISMATCH` 或既有同义码），未知 REQ / 未承载 REQ 的判定只许用
  这一份已注册快照（`prd/PRD-0001.rev<rev>.json` 或等价只读来源）。
- 验收：把 PRD 正文临时改成包含 `REQ-999` 且不更新 pin，`check_file` 必须 block；
  正文与 registry 一致时 0 block。

**RV-05 步骤意图必须绑到可观察结果（`_check_step_intent`）**
- 现状：`do="nothing"`、`expect="entrypoint:EP-01"`、`run.cmd={python} -c "raise SystemExit(2)"`
  也通过；`expect="maybe"` 也通过。
- 要求：
  1. `do` 必须是非空、非占位词（拒绝 `nothing`/`todo`/`n/a`/`-` 等闭集占位）；
  2. green：`run.expect_exit == 0`，`expect` 必须能对应到本步真实产物（命令输出/断言对象/
     文件路径/退出码，至少一个可定位 token），不能是 `maybe`/`ok`/`works` 这类空话；
  3. red：`run.expect_exit != 0`（本步自身就是负例），且 `expect` 必须点名真实调用边
     （入口 id / `entrypoint:EP-xx` / 本图 wiring 的 from 或 to 节点），并且该边在
     entrypoints/wiring 里真实存在。
- 验收：上面两个反例必须 `E_STEP_INTENT` 并给 path；一个完整 green + 一个完整 red 通过。

**RV-06 交付物索引必须解析到真实符号/路径（`check_deliverable_index`）**
- 现状：`kind=error_code` 只判非空；`infrastructure.owner` 只判非空；`kind=test` 不核对路径。
- 要求：`produces`/`infrastructure` 的每个 ref 必须解析到本图 `modules[]`（含
  `module#symbol`）、`declarations.authority_of`、真实存在的 `src/`/`tests/` 路径、已声明入口，
  或本图 `drawing_codes` 里真实存在的码；`infrastructure.owner` 必须是本图任务或已声明模块。
  解析不到 → `E_DELIVERABLE_INDEX` 并点名 ref。
- 验收：`produces=[{kind:error_code,ref:FAKE_CODE}]`、`infrastructure={owner:no_such_module,...}`
  都必须拒；真实符号/路径通过。

**RV-07 未登记技术选型不能靠“没打反引号”逃掉（`_tech_mentions`/`check_tech_subset`）**
- 现状：只扫反引号片段；`do="use requests for HTTP"`、`run.cmd="{python} -m pip install requests"`
  都返回 0 finding。
- 要求：判定面至少包含 `steps[].do`、`steps[].expect`、`run.cmd`、`deliverables[].shape` 的
  标识符/包名 token；**必须有明确的“什么算技术选型”的边界**（例如：出现在 `pip install`、
  `import`、`-m` 后、包名形状的 token），并写进 docstring 与测试；标准库与本仓 `codist.*`
  不在判定面内。
- 验收：`do="use requests for HTTP"` 与 `run.cmd` 里的 `pip install requests` 至少一处必须
  `E_TECH_SUBSET`；`technology[].decision` 已登记后同输入通过。

**RV-08（p1）标准库/本仓命令不得误拒**
- 现状：`do="run \`{python} -m unittest ...\`"` 被当成未登记技术选型 block。
- 要求：`unittest`/`json`/`pathlib`/`subprocess` 等标准库、`codist.*`、`{python}` 模板、
  测试/命令专有词不判；误拒属于 block 级缺陷。
- 验收：真实 ARCH rev15 下，含 `python -m unittest tests...` 的 @7 图 0 个 `E_TECH_SUBSET`。

**RV-09 测试方法必须按类作用域判存在（`_ast_has_method`）**
- 现状：`class_name=None` 时 `ast.walk` 拿到类内方法，导致
  `tests.test_m5b_checks.test_no_creator_rejected`（真实是类方法）被判存在。
- 要求：`module.Class.method` 只在该类体内找；`module.func` 只在模块顶层找；
  找不到 → block。验收：该目标必须被拒；真实 `tests.test_m5b_checks.CreatedCoverage.
  test_no_creator_rejected` 通过。

## p2

**RV-10（REQ-122）可达性断言要覆盖所有声明模块/节点**
- 现状：只校验 `wiring.from/to` 里出现过的节点；`modules=[m1,m2]` 只有 m1 有路径也不报。
- 要求：每个入口各自 BFS；断言**每个声明模块**与**每个声明节点**都从某个入口可达（入口自身
  不算），不可达就点名；测试补“第二个模块不可达”的反例。

**RV-11（测试强度）**
- `StepIntent` c4 不能只断言“新码不出现”，要断言整张 @7 夹具 0 finding（排除既有码干扰）；
  c6 必须真的构造一个 red 步骤并点名真实边。
- `DeliverableIndex` c3 要覆盖 owner 与 reason 各自缺失。
- `TechSubset` c3 要真的构造“已选 + 未选同一能力”，c4 要真的改 ARCH 并留下决定记录。
- 35 条用例名不动；只加强断言与夹具。

## 交付

- 新码若新增：同步 `docs/DRAWING-CODES.md` 与 `docs/capability-baseline.json`（仍用授权扩围）。
- 重跑 §1 那四条命令；全量必须 0 失败。
- 在 receipt 追加“第 1 轮评审处置表”：RV 编号 → 改了什么 → 复跑证据。
- 修完停住等第 2 轮评审；不要 commit。
