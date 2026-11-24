# REPAIR-01：施工链工具五处硬伤（M8 修补单）

**签发**：督导（capability `operator@2026-11-23T01:45+08:00:M8 夜间授权全链代签`）
**签发时间**：2026-11-24T00:20+08:00
**级别**：与图纸同级。**写集以本单为准**，prompt 只是执行细则；本单未列的文件一律不许改。
**背景**：M8b 施工（DRW-0024 T01–T02）五天里暴露的工具缺陷。四次 worker `propose` 中有三次的根因
不是施工能力不足，而是工具本身把合规动作判红或把不合规动作判绿。

## 为什么现在修，而不是挂到 M9

M8b 剩下的 T03–T05 每一次派工都要经过 `drawing check` / `impact` / `amend` 三条路径。不修就是：
督导每一轮都要写一份"场外裁定"绕过工具，再把裁定攒成债务挂到升版——**这正是 M8 要消灭的工作方式**。
修完这五处，M8b 才能按图纸正常收口，而不是靠十七份 ruling 收口。

## 五处缺陷与裁定

| # | 缺陷（现象） | 现状 | 本单裁定 |
|---|---|---|---|
| F01 | 干跑门禁假绿 | 结论写"有缺口"+ 8 条 P1，门禁算出 0 缺口放行；新鲜度只认 `revN` 字样 | 缺口解析 fail-closed；新鲜度必须绑 `drawing_hash`；结论与解析矛盾即红 |
| F02 | `amend` 四重锁死 | 漏传时钟导致 grant 通道 100% 报 `E_IMPACT_GRANT_SHAPE`；`--stage list` 漏包 `run_with_reason` 假红；受理事实被静默丢弃 | 补 `now` 透传、补 list 分支包装、**升版前显式报告会被置为待受理的任务**（不静默丢） |
| F03 | 已钉当前头的图被判"必须重钉" | 新图首次注册后被打进 `affected.drawings`，升版时既要求 `--reason repair` 又要求 `--reason align`，双向死锁 | 判定改为：**已钉当前 (prd,arch) 头的图不成立"受影响"**，hold 与 align 要求同时失效 |
| F04 | `deliverables[].consumes` 不查层方向 | 只查 `architecture.wiring`，domain 模块声明消费 service 模块零报错 | consumes 两端都能解析出 layer 时，与 wiring 同一套 `may_depend_on`/`must_not_depend_on`/`forbidden_edges` 判 |
| F05 | 派工前置失守 | 派工靠手握 prompt，`task.activated`、三轴路由、回归命令存在性、写集覆盖面**全部无人拦截** | 新增 `codist.worker preflight`：以上四项 + 受影响测试扫描，默认 fail-closed |

## 明确不采纳的一条

评审建议里的「`amend` 自动重放已受理任务事实」**不做**。理由：受理是督导对"这一版块"的断言，
工具自动复制等于伪造"同一验收对新块成立"。改为：`amend` **必须先报告**哪些已受理任务会变回待受理
（`--ack-drop-accepted` 才继续），由督导用 `dispatch/M8/tools/rebase_tasks.py` 逐条重写（脚本自己比对
任务块字节，块变了就拒绝复制）。这是「一个事实一个权威」的直接推论。

## 任务表

| 任务 | 缺陷 | 授权写集 | 验收（全绿才算完） |
|---|---|---|---|
| F01 | 干跑门禁 | `src/codist/drawing_relations.py`、`tests/test_drawing_relations.py`、`tests/change_support.py` | 新用例 6 条 + 既有 `test_drawing_relations` 全绿 + `test_m5b_checks`/`test_artifact_closure`/`test_alignment_flow`/`test_gate_liveness` 全绿 |
| F02 | amend 锁死 | `src/codist/drawing.py`、`tests/test_drawing_amend*.py`、`arch/ratchet.json`（只许改 `src/codist/drawing.py` 的 approval 行） | list 分支不再假红；带 grant 的 amend 不再报 `E_IMPACT_GRANT_SHAPE`；丢受理必须显式报告 |
| F03 | 重钉死锁 | `src/codist/impact_points.py`、`src/codist/alignment.py`、`tests/test_impact_points*.py`、`tests/test_alignment_flow.py` | 已钉头的图 `amend --reason repair` 不再被 hold；未钉头的图**照旧**被 hold（成对用例） |
| F04 | 消费边层方向 | `src/codist/drawing_arch.py`、`tests/test_drawing_arch*.py` | domain→service 的 consumes 报错、合法方向不报错（成对） |
| F05 | 派工前置 | `src/codist/next.py`、`src/codist/codes.py`、`tests/test_next_preflight.py`（新建）、`dispatch/M8/tools/run_worker.py` | 四项拦截各自有红→绿用例；`run_worker.py` 在拦截生效时**不启动**子进程 |

## 共同硬规矩（每份 prompt 都重申）

1. **先红后绿**：回执必须给出一条"修之前是红的"的证据（命令 + 输出摘要）。新增能力没有红证据不算完成（M1）。
2. **只改授权集**：越界先 `propose(repair)` 并停手，不要顺手改。
3. **不写 Git、不写账本、不跑 `--stage full`**。
4. **不许放宽断言**：既有用例的红，只能是"它固化了缺陷"这一类，回执里逐条说明改了什么、为什么不是放宽。
5. `arch check` 必须 0 error；`drawing.py` 增长必须走 `arch/ratchet.json` 的 `approval`（本单已授权到 1500 行）。

## 顺序

F01（先把假绿堵死）→ F03（解 hold 死锁）→ F02（解时钟与受理）→ 督导做 DRW-0024 rev2 → F04（此时 rev2 已把假消费边挪走）→ F05。

## 当前落点（2026-11-24T04:10 修订，以此为准）

上面第 1 条"行数额度"的阻塞**已于 2026-11-24 03:2x 解除**：`ARCH rev30` 已注册（`arch.registered` seq 394，
`arch_hash=c9ed2391…`，四轮独立评审 pass 后落账）。本单五个任务的额度现状：

| 任务 | 需要改的文件 | 新上限 | 可用 | 可否现在执行 |
|---|---|---|---|---|
| F01 | `drawing_relations.py` | 400（硬限，未登记） | 3 行 | **否**——需净减/搬迁（把缺口解析搬进 `drawing_audit.py`） |
| F02 | `drawing.py` | 1533 | +60 | 可 |
| F03 | `impact_points.py` | 400（硬限） | 0 | **否**——需把豁免判定放 `alignment.py`，`point_hold` 只留 2 行调用 |
| F04 | `drawing_arch.py` | 400（硬限） | +129 | 可（但会红 rev1，见下） |
| F05 | `worker.py` | 400（硬限） | 0 | **否**——preflight 放 `next.py`（余量 144），`worker.py` 一个字都不改 |

第 2 条"rev30 与在建图纸互锁"也已解除，且**不需要重钉**：`drawing_arch_pin._registered_before_latest_arch`
对注册早于 rev30 的图豁免，`DRW-0024` rev1 不受影响（详见 rev30 变更说明）。

第 3 条仍成立：F04 一上就会把 `DRW-0024` rev1 的假消费边判红，所以它必须排在
**DRW-0024 rev3（repair）之后**；F01/F02/F03/F05 可在 M8b 关图后与 rev3 并行/串行执行。

**执行时点（2026-11-24T09:10 修订，最终）**：T05 交付并受理 →
**F05 → F02 → F03 → F01 → F04** → **ARCH rev31**（整份基线按实测重冻 + 剩余 3 模块转正、删掉全部
`approval`/`due`）→ **DRW-0024 rev2（一次升版做完三件事：重钉到 rev31、声明回登、消费边与契约补登）**
→ 12 道门禁 → `drawing.closed` → M8 收口。

改这一版顺序的三个实测依据（不是口味）：

1. **不再拆 rev2/rev3**：`alignment.pending` 实测**不含** `DRW-0024`（`PRD37×ARCH30` 的 impact@2 是 `level=none`），
   所以 `--reason align` 反而被 `E_ALIGNMENT_REQUIRED` 拒（"须引入实质 align 变更"），而
   `accepted_freeze` 的冻结字段只有 `traces` / `expected` / `done_when.evidence`，
   **`declarations` 不冻结**——重钉 + 声明回登可以一次 `--reason repair` 做完。
2. **rev31 排在图纸升版之前**：rev31 会再改 ARCH 头，先重钉到 rev30 就得再钉一次。
3. **rev31 必须排在所有代码增长之后**：整份基线按实测重冻意味着"当下行数 = 新上限"，
   早冻等于把五件修补的加行空间冻死。


## 回执格式

`dispatch/M8/REPAIR-01/<任务>/report.md`：结论 → 红证据 → 改了哪些文件（含行数增减）→ 绿证据（命令+退出码）→
新增/修改用例逐条 → 自评审轮次与结论 → 未做/不确定项 → 末行 `STATUS: done` 或 `STATUS: propose`。
