# M7B T6C：收口并清债（一次做完，最后一次提交）

仓库 `F:\codist`，`HEAD = 032eabc`（工作树干净，除 `drawings/DRW-0016.md` 的他人未提交改动）。

**当前状态**：T0–T5 已提交；`ARCH rev28` 已注册（六模块 `existing`）；全量 **3454 tests 全绿**；12 道终验门禁里 11 道 exit 0，只剩第 9 道 `codist.closure check --milestone M7B` 有 **6 条证据结构缺口**。本轮目标：把这 6 条清掉 → `closure confirm --milestone M7B` → 清掉两笔遗留债 → **单次提交**。

## 任务（按顺序做，做完一起提交）

### A. 三条收口债

- **`M7B-CLOSE-B`（4 条缺口：AC-181/c5、DRW-0022/T05/C-01、T05/C-02、T06/C-07）**
  `src/codist/closure.py` 的 `EVIDENCE_TIMEOUT = 30`（第 36 行附近）小于 `tests.test_gate_liveness.GateLiveness` 实测 ~68s，证据命令被超时杀掉、记「无退出码」。
  修法：按实测把证据超时上限调到足够（建议 120s），并在注释里写清**测量依据**（哪条命令、实测多少秒）；若 `_evidence_timeout` 的选择逻辑有单测，补一条断言「GateLiveness 类命令拿到 ≥ 实测耗时 1.5 倍的上限」，防止以后又被调回 30s。

- **`M7B-CLOSE-C`（1 条缺口：T06/C-10）**
  `SUITE_TIMEOUT = 600` 小于全量实测 ~970–1130s。
  修法：调到 1800s，同样写清依据（`unittest discover` 全量实测秒数）。

- **`M7B-CLOSE-D`（1 条缺口：T06/C-19）**
  `drawings/DRW-0022.md` 把「本里程碑的 `codist.closure check --milestone M7B`」写成 `done_when.evidence` 里的机器证据，closure 按设计拒绝自指复跑。
  修法：出一版 **DRW-0022 rev2**，只动这一处——把 C-19 的命令换成**不指向自身**的证据（例如同一根上的 `--help` 面、或对已收口里程碑 M6 的 check、或等价的非递归门禁），并同步该任务的 `expect` 文案；其它任务、`forbidden`、`tracks` 一律不动。
  流程：改 `drawings/DRW-0022.md`（revision → 2）→ `python -m codist.drawing check drawings/DRW-0022.md --stage full` → 按 `amend --help` 选正确的 `--reason`（`repair`/`scope`/`align`；只改证据命令时优先试 `repair`，被拒再按错误码换）→ 注册（`codist.drawing register` 或 amend 自带注册，按工具口径）。
  **若 rev2 因为 ARCH pin 从 rev27 升到 rev28 触发对齐流**：按设计走 `--reason align` 并补最小 `kind: align` 任务与 `declarations.retires[]`；确实无法在写集内完成时**停下来**，在回执写清「卡在哪个对象哪条规则」，不要伪造。

### B. 遗留评审债（B-07）

`reviews/REVIEW-DEBT.json` 里 `DRW-0022` 的独立评审债仍未销。rev2 注册后，用 codist 自己的评审流程补一次真实独立评审（`codist.review request` → 写 `review@2` 记录 → `codist.review check`），让 `python -m codist.review_debt check` 显示 **0 条未清**，并在 `REVIEW-DEBT.json` 里按工具要求更新状态（只改该条，不重排其它条目）。

### C. 收口

1. `python -m codist.closure check --milestone M7B --json` → **必须 gaps=0、exit 0**。
2. `python -m codist.closure confirm --milestone M7B` → 写 `milestone.closed`，并生成/覆盖正式的 `docs/closure/M7B.json`（不是草稿态）。
3. `python -m codist.plan --write`。
4. `docs/TODO.md` 的 M7B 段：T6 勾成 `[x]`，删掉三条债的未完成描述（改成「已收口 + 提交哈希」）。
5. 12 道终验门禁逐条实跑（全量套件允许最后跑一次），全部 exit 0。

## 权限与硬约束

- 允许执行会写账本/架构的命令：`codist.arch register`、`codist.drawing register/amend`、`codist.closure confirm`、`codist.review *`、`codist.plan --write`。**但必须走工具**：不许手写/编辑 `ledger/current.jsonl`、`ledger/HEAD.json`、`arch/REGISTRY.json`。
- 不许改 `prd/**`；除两个超时常量外不许放宽任何门禁；不许为过门把测试改成恒真；不许把缺口标成 deferred 绕过。
- 已有事实不许回退：`ARCH rev28`、`impact@2` 记录、`docs/teaching/M7B.json`（复用 RUN10B + `M7B-NO-COLDSTART`）保持不变。
- 写集：`drawings/DRW-0022.md`、`drawings/DRW-0022.rev2.json`（新）、`reviews/DRW-0022.*`（新/改）、`reviews/REVIEW-DEBT.json`、`src/codist/closure.py`、`tests/**`（仅补/改与本轮相关的断言）、`docs/closure/M7B.json`、`docs/TODO.md`（M7B 段）、`docs/PROGRESS.md`（plan --write 生成）、`dispatch/M7B/T6C/**`。禁区：`prd/**`、`arch/**`、`ledger/**`（只能由工具写）、`docs/TODO.md` 的非 M7B 段、`drawings/DRW-0016.md`、`dispatch/M7B/OPS-LOG.md`（督导维护）。
- **不要中途提交**：全部做完、12 门禁全 0 之后，一次 `git commit`（逐文件 `git add`，禁 `git add -A`）。提交信息：`M7B 收口：DRW-0022 rev2 证据修正、证据超时按实测上调、closure confirm 与 B-07 评审债清零`。
- 时间预算：优先用定向测试，全量套件最多跑两次；单条命令超过 20 分钟先查是不是又把全量套件当成了单元证据。

## 回执 `dispatch/M7B/T6C/report.md`

`STATUS: pass|blocked`；三条债逐条「改法 + 实测依据 + 证据命令退出码」；DRW-0022 rev2 的 amend/register 路径与评审结论；`closure check` 最终 gaps 计数；`closure confirm` 的 ledger seq；12 门禁退出码表；提交哈希；未决项。结论先行、中文、表格两屏内。

## 完成后

督导会派一个**独立评审 worker** 只审本轮改动（收口与清债）；若评审有 findings，会再派你修到 pass。所以本轮不要自己发起 astra 评审，把时间花在把事做对上。
