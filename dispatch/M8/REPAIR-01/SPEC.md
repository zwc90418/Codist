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
| F05 | 派工前置 | `src/codist/worker.py`、`tests/test_worker_contract.py`、`dispatch/M8/tools/run_worker.py` | 四项拦截各自有红→绿用例；`run_worker.py` 在拦截生效时**不启动**子进程 |

## 共同硬规矩（每份 prompt 都重申）

1. **先红后绿**：回执必须给出一条"修之前是红的"的证据（命令 + 输出摘要）。新增能力没有红证据不算完成（M1）。
2. **只改授权集**：越界先 `propose(repair)` 并停手，不要顺手改。
3. **不写 Git、不写账本、不跑 `--stage full`**。
4. **不许放宽断言**：既有用例的红，只能是"它固化了缺陷"这一类，回执里逐条说明改了什么、为什么不是放宽。
5. `arch check` 必须 0 error；`drawing.py` 增长必须走 `arch/ratchet.json` 的 `approval`（本单已授权到 1500 行）。

## 顺序

F01（先把假绿堵死）→ F03（解 hold 死锁）→ F02（解时钟与受理）→ 督导做 DRW-0024 rev2 → F04（此时 rev2 已把假消费边挪走）→ F05。

## 当前落点（2026-11-24T01:00 修订，以此为准）

上面的"顺序"是**逻辑顺序**，不是今晚的可执行顺序。实测发现两个硬约束，把五个任务里的五处都挡在门外：

1. **行数额度**：`drawing.py` 1473/1473、`drawing_relations.py` 397（400 上限）、`impact_points.py` 400、
   `worker.py` 400 —— F01/F02/F03/F05 的真实修复都要加行，一律 `E_ARCH_RATCHET_GROWTH` / `E_ARCH_RATCHET_NEW`。
   唯一合法的加行方式是 ARCH rev30 的 `approval`（R1 例外通道）；改 `arch/ratchet.json` 会直接判
   `E_ARCH_RATCHET /ratchet/baseline`（基线 sha 锚在注册修订上）。
2. **rev30 与在建图纸互锁**：rev30 注册要求"磁盘上存在的模块不得仍标 planned"（`E_ARCH_MODULE_UNMAPPED` 9 条），
   于是必须转正 9 个模块 → 模块切片变化 → 钉 rev29 的 `DRW-0024` 立刻失效 → 必须重钉 → 重钉走 `amend`
   → 而 `amend` 正是 F02/F03 要修的 → **环形依赖**。
3. F04 改的是 `drawing_arch.py`（271/400，有 129 行余量，额度不是问题），但它一上就会把 `DRW-0024` rev1 的
   假消费边判红，gate 全红到 rev2 为止。

**因此**：`F01/F02/F03/F05` 的执行时点 = **M8b 收口（DRW-0024 关图）→ ARCH rev30（转正 + 基线按实测重铺 + 收紧）
之后**；`F04` 的执行时点 = **rev2 之后、且放在 rev30 之后与其余四项一起跑**。本单不作废，
`order.json` 与 prompt 保持就绪，届时按顺序连续派工。

**今夜**：按 `DRW-0024` 把 T02/T03/T04/T05 送完并关图（余量表见 `dispatch/M8/tools/src_slack.py`：
`review.py` +14、`review_channel.py` +18、新模块 ≤400、`channel_adapter.py` 0）。
F04 放在 rev2 之后是故意的：先修图的账，再上更严的检查器，避免"检查器先红、图还没改"的中间态。

## 回执格式

`dispatch/M8/REPAIR-01/<任务>/report.md`：结论 → 红证据 → 改了哪些文件（含行数增减）→ 绿证据（命令+退出码）→
新增/修改用例逐条 → 自评审轮次与结论 → 未做/不确定项 → 末行 `STATUS: done` 或 `STATUS: propose`。
