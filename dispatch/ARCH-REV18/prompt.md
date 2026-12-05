# ARCH rev18：跟随 PRD rev32 重钉 + 登记 worker 运行时 / 通道配置 / 提交门

你是本仓施工 worker。这一轮只做 **ARCH-0001 的 rev18 文本与机器块**，不写实现、不 Git、不注册。

## 事实（可复核）

- `arch/ARCH-0001.md` 当前机器块：`schema=codist/arch@3`、`revision=17`、`prd={rev:31, hash:f90f4a5e…}`；`py -m codist.arch check arch/ARCH-0001.md` 现在 **exit 2**，只有一条 `E_ARCH_PRD_NOT_LATEST /prd/rev`。
- 仓库里 PRD-0001 已注册 **rev32**：`prd_hash = ce1a577a3623609536b749c899088957d0ac68cfba977a96a9d339e2cde0076a`（`prd/REGISTRY.json` 末条、`ledger/current.jsonl` seq 242 的 `prd.registered` 都在）。机器块里可核。
- PRD rev32 新增 **REQ-140…152**（13 条），语句见 `prd/PRD-0001.md` 的 `codist-prd` 块；你这版必须把它们全部映射到组件，否则 `E_REQ_UNCOVERED` 类检查与评审都会拒。
- 现有组件 13 个：`ledger / spec-prd / spec-drawing / spec-sources / spec-arch / gates / ownership / plan / closure / review / dispatch / adapters / tooling`；现有 `dispatch` 只挂 REQ-08/11/32/35/36/37/38，`ownership` 挂 REQ-06/34/58/73/126，`closure` 挂 REQ-56/57/69/73/116。
- 讨论记录：`reqdiscuss/codist/2026-11-15-m7-worker.md` 的锚点 #01–#15（#03 类型映射、#04 三轴、#05 生命周期与提交、#06 提交门、#07 干跑、#08 通道、#09 预算、#10 类型 md、#11 收据、#12 权限边界、#13 教学门、#14 激活、#15 自评审）。

## 要做的改动

### 1. 机器块（`codist-arch`）——只增不删

- `revision` → **18**；`prd` → `{"id":"PRD-0001","rev":32,"hash":"ce1a577a3623609536b749c899088957d0ac68cfba977a96a9d339e2cde0076a"}`；`title` 改成 rev18 口径（跟随 PRD rev32 重钉，登记 worker 运行时/通道配置/提交门）。
- `components`：**保留 13 个不动**，新增 3 个（顺序放在 `dispatch` 之后、`adapters` 之前）：
  - `worker-runtime` → `REQ-140, REQ-147, REQ-148, REQ-149, REQ-151`（类型映射与类型 md 注入、收据构造/校验、权限边界、自评审边界）
  - `agent-channels` → `REQ-145`（按 worker 类型的通道配置、串行探针、全失败降级）
  - `submit-gate` → `REQ-142, REQ-143`（阶段序列、提交合同、提交门只关制品类、review type 匹配）
- 既有组件补挂新需求（**每条新 REQ 只归一个组件**，不许重复挂）：`dispatch` += `REQ-141, REQ-144, REQ-146`；`ownership` += `REQ-150`；`closure` += `REQ-152`。
- `modules`：只加规划模块（当前 `src/codist/` 里**不存在**，别声称为已实现）：
  - `worker_config`（io / worker-runtime）：四类 worker 的类型→{artifact_kind, 写权} 映射表、`worker/<type>.md` 加载、通道配置读取
  - `worker_receipt`（domain / worker-runtime）：`codist/worker-receipt@1` 形状与校验、同输入逐字节可复现
  - `worker_runtime`（service / worker-runtime）：三轴校验（stage 只校验不判断）、权限边界、propose/note
  - `channel_probe`（io / agent-channels）：按优先级串行探针、全失败落 `dispatch.deferred`
  - `submit`（service / submit-gate）：阶段序列、提交前置（`@2` 报告 + findings 闭环）、review type 匹配、代码 reviewing 补齐
  - `activation`（service / ownership）：`drawing.activated`、幂等键 `(drawing id, revision)`
  - `dry_run`（service / dispatch）：制品类干跑的只读 runner 与 `dispatch/<图>/dry-run.md`
  - `teaching`（domain / closure）：教学增量与冷启动复跑证据的判定
  加完核对：每个模块的 `component` 在 `components` 里、`layer` 在 `layers` 里（否则 `E_ARCH_COMPONENT_UNKNOWN` / `E_ARCH_LAYER_UNKNOWN`）。
- `adrs`：追加 **ADR-017**，五段齐全：gap =「派发身份与阶段由谁决定」；options =「worker 自报 / 配置声明 / 工具给」；decision =「三轴独立（worker_type / artifact_kind / stage），stage 一律由工具给，worker 只校验，不符即 `BLOCK_ROUTE_MISMATCH` 且不写 `dispatch.started`」；owner = `operator`；revisit =「若出现同一制品需要多阶段并行，先加显式阶段集合，而不是让 worker 自报」。
- `confirmation`：`by="supervisor"`、`at` 用真实本地时间（带 `+08:00`）、`capability_ref` 引用操作员本轮授权（原文要点：签各类文档包括 PRD、签图纸/里程碑/架构、按最优方式代决；夜间的这一轮授权），`reason` 写「跟随 PRD rev32 重钉 + 登记三个新组件与八个 M7 规划模块」。**不许**改 `technology` / `build_buy` / `layers` / `drivers` / `conflict_rule`。
- `current_state` 只加**有真实 file:line 证据**的条目；新组件与新模块是目标态，**不许**写成已实现。宁可一条不加，也不要编证据（`E_ARCH_EVIDENCE` 会核 path/line 存在）。

### 2. 正文（紧跟机器块之外的 markdown）

- 顶部变更记录栈：把现在那行 `# ARCH-0001 rev8 变更说明（…）` 改成 `# ARCH-0001`+`## rev18 变更说明（…）`（正文写本版范围：pin + 3 组件 + 8 规划模块 + ADR-017，并写清「rev9…rev17 只改 PRD pin，说明在机器块 `title`/`confirmation` 里」），旧的 rev8 那条降为 `## rev8 变更说明（只跟 PRD pin 到 rev22）`。**不许**删旧条目。
- §2 组件与模块映射：2.1 表补 3 个组件的职责一行；新增 **2.3 M7 计划模块（目标态，当前未实现）** 表：模块 / 组件 / 层 / 为什么现在登记（图纸 `architecture.modules[]` 只能引用已登记模块）。
- §7 扩展点与事件 schema：补 `dispatch.started` / `dispatch.deferred` / `dispatch.ended` 三事件的 payload 形状与「没有 started 的 ended 一律拒」；补 `drawing.activated`（payload `{drawing{id,rev}}`，幂等键 `(id,rev)`）；补 `codist/worker-receipt@1` 与 `dispatch/<图>/<任务>/receipt.md` 的落盘位置；写明「以 rev32 为界，更早的两事件记录只回放不追溯」。
- §9 债与棘轮：登记本版新增债（8 个规划模块未实现 + 提交门/激活/教学门未接线），每条给 owner 与「M7/M8 收口前」的到期口径。不许把它写成已还。
- §12.2 差距与迁移切片：加 M7 切片（S7-1 类型映射与收据、S7-2 三轴与 stage 来源、S7-3 提交门、S7-4 通道与 deferred、S7-5 激活与干跑、S7-6 教学门）；写清哪些切片归 M8/M9 顺延。
- §13 自评：加「rev18 没证」三条以上实话（例如：@2 报告在四处注册门的接线只有测试证据、探针与 deferred 未实现、激活只声明事件形状）。

**只增不删**：既有 13 个组件、模块集合、层、ADR、technology、build_buy、文末任何既有小节都不许删或改写语义；`modules` 里既有条目一个不许删。

## 验收命令（必须真跑）

```bat
set PYTHONPATH=src
py -m codist.arch check arch/ARCH-0001.md                       > run/01-arch-check.out 2>&1
py -m codist.prd check prd/PRD-0001.md                          > run/02-prd-check.out 2>&1
py -m codist.sources check --prd prd/PRD-0001.md                > run/03-sources.out 2>&1
py -m codist.claims check --prd prd/PRD-0001.md                 > run/04-claims.out 2>&1
py -m unittest discover -s tests -t .                           > run/05-unittest-all.out 2>&1
py -m codist.doctor --skills                                    > run/06-doctor.out 2>&1
```

`01` 必须 **exit 0**（`E_ARCH_PRD_NOT_LATEST` 消失）。

**并发提醒**：另一路 worker 正在改 `src/codist/` 的注册门（`review_record_gate` 抽取），你跑全量套件时可能撞上它的中间态——`05` 只作参考：失败的用例**按文件归属**分成「ARCH/PRD 中间态」「别人正在改的注册门」「真回归」三类写进报告；**不许**为绿改测试、也不许改 `src/`。若 `05` 因并发完全跑不动，记 `ANNOTATION` 说明即可，别追。真实仓库的 `arch register` 由督导跑，worker 不要跑。

## 评审（必须，评审未落盘不得写 done）

1. 先按 `docs/DISPATCH-TEMPLATE.md` 的评审要求自写题目 `dispatch/ARCH-REV18/review-task-r1.md`（列出本版 5 个判断点：组件归属是否唯一、规划模块是否被误称已实现、ADR-017 是否写清「stage 由工具给」、事件三件套与幂等键、债是否登记而非伪造）。
2. 跑：

```bat
Get-Content dispatch/ARCH-REV18/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/ARCH-REV18/codex-r1.md -
```

3. 按 findings 改文本（**改正文/机器块，不许改成"已知边界"绕过**），修完 `codex-r2.md` 复审，直到 P0/P1/P2 归零。
4. findings 归零后写 `reviews/ARCH-0001.rev18.review.json`（`codist/review@2`）：
   - `input.artifact` 用 `{kind:"arch", id:"ARCH-0001", rev:18, label, path:"arch/ARCH-0001.md", sha256:<该文件**当前字节**的 sha256>, bytes_len}`；`input.pins` 写 PRD rev32 与 hash。
   - `coverage.anchors` 写 `reqdiscuss/codist/2026-11-15-m7-worker.md#01…#15` 里与本版相关的，`req_refs` 写 REQ-140…152，`ac_refs` 写对应 AC。
   - `mode` / `stage` **不要猜**：用 `python -c` 调 `codist.review_model.axes(".", "arch", "arch/ARCH-0001.md")` 打印实际值再填。
   - `reviewer.independence_declared=true`；`conclusion` 只写 `pass` 或 `pass-with-notes`；`at` 用真实时间带 `+08:00`。
   - 落盘后用 `py -m codist.review_checks`（或等价入口）自检；再重算 `arch/ARCH-0001.md` 字节 sha256 与记录里的 `sha256` 一致（**报告必须写在文本定稿之后**，否则 stale）。

## 硬规矩

1. 只写 `arch/ARCH-0001.md`、`dispatch/ARCH-REV18/**`、`reviews/ARCH-0001.rev18.review.json`。不碰 `prd/`、`ledger/`、`drawings/`、`src/`、`tests/`，不 Git。
2. 不伪造证据：不手改账本/REGISTRY，不把没跑的检查写成已跑。`run/gates.log` 只许命令追加；人工补记带 `ANNOTATION` 且不写精确时刻。
3. 报告只在评审产物落盘后写（`report.md` 首行 `STATUS: done`）；评审没跑完只写 `blocked.md`（`STATUS: blocked`）。
4. 不许为了过门删组件/删模块/删 ADR/删小节，也不许把规划模块写进 `current_state` 冒充已实现。
5. 拿不到可验收事实（评审完成时间等）时按 `docs/DISPATCH-TEMPLATE.md` 写 `blocked.md`，不要硬写 done。

## 回执

`report.md` 写：机器块改动的键级 diff（组件/模块/ADR/confirmation）、`arch check` 前后退出码、与 PRD rev32 的 pin 值、8 个规划模块为何登记、`run/` 各输出退出码、全量套件 tests/失败数与逐条归因、评审计数（`codex-r*.md` 与 P0/P1/P2 计数）、`reviews/ARCH-0001.rev18.review.json` 的 `sha256` 与实际文件 sha256、明确没碰的目录与「没 Git」。
