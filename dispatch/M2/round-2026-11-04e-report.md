# 第 12 轮报告（`fix-round-2026-11-04e`）：关掉 EP-11，彻底收口 M2

> **结论先行**
>
> - **codex 的四条 P1-1 全部关闭**（EP-09 / EP-10 / EP-03 / **EP-11**）。codex round12 只读复核：
>   **P0=0 / P1=0 / P2=0**，明确写“P1-1 的四条全部关闭”，无未处置 P0/P1。
> - **`DRW-0004` rev4** 补 `EP-05 = {python} -m codist.milestones check`
>   （`created_by:"T04"`、`kind:"cli"`、`e2e` 同串、**不新增 wiring**）→ `3c63285b…`，
>   **override 139 / validated 140**。注册门禁顺带逼出三件机械改动：`@4`→`@5`（首次注册只能 `@5`）、
>   钉最新 PRD rev17（4 条 `traces.prd` + 4 条 `prerequisite`）、集成任务 T05 追加**只读**步骤 C-11
>   跑 EP-05 的 e2e（`E_INTEGRATION_NOT_LAST`）。
> - **`DRW-0002` rev24** 把 EP-11 改成 `ref{DRW-0004,4,EP-05}` + 非空 `ref.reason`，删
>   `created_by`/`invoke` → `641481f1…`，**override 141 / validated 142**；`audit` rev23 **1 → 0**
>   （新码在 `DRW-0004` rev4 注册后立刻抓到 EP-11，这是可复现的真实收据）。
> - **AC 口径一条没放宽**：引用链最终 `invoke`、EP-11 的 `e2e`、`T05/C-08`、`T10/C-19`、
>   `AC-30`/`AC-62` 的 `verify.cmd` **逐字相同**（`{python} -m codist.milestones check`）；
>   `milestones check` **只读**（实测账本 142 → 142），集成自检不会写 `milestone.closed`。
> - **M2 第 3 次收口**：T05 的 C-11 使任务证据 **77 → 78**，证据摘要由 `20bd7597…` 变
>   **`26f17654…`** → 按 append-only 语义**必须**写新事件：`milestone.closed` **seq 143**。
>   复跑 `closure check` → `ok:true`、`gaps:[]`、`event_digest_matches:true`。
>   旧 seq 108（`568d71b3…`）/ seq 134（`20bd7597…`）原样保留为历史，未删未改。
> - **账本 138 → 143**：2 override + 2 validated + 1 `milestone.closed`（正好用满授权）。override 只有 2 条。
> - **全量 1268 tests OK**；`ledger verify --full` / `plan --check` / `claims check` /
>   `sources check --prd` / `portability check --all` 全 exit 0；9 张图 `--stage list` 全 `[]`；
>   `DRW-0001` 的 101 条一字未变（红线）。
> - **本轮没有 blocked 文件**：没有卡在“只有 operator 能定”的事上；唯一仍开的
>   `E_ENTRY_RELABELED` 边界是契约范围问题，已按 owner+到期记进 `docs/TODO.md`。

## 1. 两图的 rev / override

| 图 | rev | override | validated | `drawing_hash` | audit 前后 | 关键处置 |
|---|---|---|---|---|---|---|
| `DRW-0004`（`@4`→`@5`，M2） | rev3 → **rev4** | **139** | **140** | `3c63285bd555536f732e7e99a841fd5a8eb63df0545a51d0bac04558520638fd` | 0 → **0** | 新增 `EP-05`（`created_by:"T04"`、无 wiring）；`@5` + PRD rev17 重钉（门禁要求）；T05 加只读 C-11（EP-05 的 e2e，exit 0），进 `evidence`/`expected`（X-06）；scope/wiring/负例/交付物未动 |
| `DRW-0002`（`@5`，M1） | rev23 → **rev24** | **141** | **142** | `641481f16468ff29d93b084347884baff87244bd1e5cece0a1fc5b9cbe00bc43` | **1 → 0** | EP-11 → `ref{DRW-0004,4,EP-05}` + `ref.reason`，删 `created_by`/`invoke`；其余 10 条入口、scope、wiring、步骤、traces 一字未动 |
| `DRW-0001`（`@2`，红线） | rev25 未动 | — | — | — | 101 → **101** | 文件与 HEAD 逐字节相同 |

两图 `check --stage list` `[]`、`--stage full --require-checks` `[]` 且复跑幂等（事件数不变）。
评审记录：`reviews/DRW-0004.rev4.md`、`reviews/DRW-0002.rev24.md`；干跑段：
`dispatch/DRW-0004/dry-run.md`（缺口 8–11）、`dispatch/DRW-0002/dry-run.md`（缺口 50–53）；
T05 收据补记 `dispatch/DRW-0004/T05/receipt.md` §6。

**两处必须说清的“顺带改动”**（都是注册门禁逼出来的，不是自作主张）：

1. `rev4` 是未登记的 `(DRW-0004, 4)`，`declarations.register_check` 对首次注册只接受
   `codist/drawing@5` → rev3 的 `@4` 必须升 `@5`。升级前 `audit`（`as_if_schema=@5`）本来就是 0 条，
   没有为过门禁改任何判定口径。
2. `prd_revision._check_new_revision_pins_latest` 要求新 revision 钉最新已注册 PRD →
   rev16 重钉 rev17（`fbf19548…`）。只改 `{id,rev,hash}` 与 `prerequisite` 版本号，不动 req/ac 引用。

## 2. 重收口与账本

| 事件 | seq | `evidence_digest` | 处置 |
|---|---|---|---|
| M1 收口（历史） | 75 | `ea5c7ec5…` | 无关，未动 |
| M2 第 1 次收口（历史） | 108 | `568d71b3…` | 保留为历史 |
| M2 第 2 次收口（历史） | 134 | `20bd7597…` | 保留为历史 |
| **M2 第 3 次收口** | **143** | **`26f17654…`** | `DRW-0004` T05 新增 C-11 → 任务证据 77 → 78 → 摘要确实变了 → `confirm` **追加**（`appended:true`），复跑 `event_digest_matches:true` |

账本 **138 → 143**；前 138 行与 fdbb42e **逐字节相同**（append-only 未被破坏）。本轮只新增：
`139`/`141` 两条 `operator.override`、`140`/`142` 两条 `drawing.validated`、`143` 一条 `milestone.closed`。

## 3. codex（只读；`dispatch/M2/round12-codex.md`，机器路径已去机器化）

| 项 | 结论 |
|---|---|
| 总结论 | **P0=0 / P1=0 / P2=0**；“P1-1 的四条（EP-09／EP-10／EP-03／EP-11）全部关闭”，无未处置 P0/P1 |
| 逐条 | ① EP-09/EP-10 只剩 `ref{DRW-0001,25,EP-04}`，三个步骤都能解析；② EP-03 只剩 `ref{DRW-0001,25,EP-02}`，`DRW-0003` audit 0；③ EP-11 创建者从 `DRW-0004` rev4 EP-05 读，为 **T04**，`milestones` 模块与 T04 的 `authority_of` 成立，EP-11 无 `created_by`/`invoke` 残留 |
| 代签面 | 9 张图逐张 `audit`：8 张 0 条、`DRW-0001` 101 条（历史红线）；把 9 张当前图的创建式入口与 **85 份已注册产物**交叉比对，命中“逐字同签名且无本图模块/接线”的候选 **0** |
| 命令面 | 7 个字段（最终 invoke、源/引用 e2e、C-08、C-19、AC-30、AC-62）逐字比较差异 **0**，未换成 `confirm`，`_covers` 未改 |
| 限制（如实记） | 只读沙箱**没有可写临时目录**，`closure check` 实跑失败（`No usable temporary directory found`），故 codex **不能**替我方确认 `ok:true/gaps:[]/event_digest_matches:true`——那三个值来自我方本机实跑（§2、§6）；codex 已明说“既有记录不替代本次实跑”，没有把失败当结论 |
| 一处非阻断说明 | EP-10 的 `e2e.cmd` 不含可选段 `[--root PATH]`，与源 `invoke` 不是字面全等；按 `command_key(..., declared=True)` 剥可选段后同签名，`E_E2E_MISMATCH` 以签名比较，本图注册通过 |

**codex 调用串更正**：上一轮（含 round9–11）的调用串误写成 `-m gpt-6-astra-high`（把思考强度当成了模型名的一部分）。
本轮已改为 `-m gpt-6-astra -c model_reasoning_effort="high"`（实际生效输出头：`model: gpt-6-astra`、
`reasoning effort: high`）。

## 4. 提交清单

| 提交 | 内容 |
|---|---|
| `0ebd9a0` | **两图 + 账本 + 重收口 + 文档**：`DRW-0004` rev4（机器块、`rev4.json`、REGISTRY）、`DRW-0002` rev24（机器块、`rev24.json`、REGISTRY）、账本 139–143、`docs/closure/M2.json`、两段干跑记录、两份评审记录、T05 收据补记、`PROGRESS`、`docs/TODO.md`、设计 §8 第 11 条 + §12、评审 §5、`HANDOFF_TWO_MACHINES` §0/§1/§1.7 |
| 本轮报告提交 | 本报告 + `round12-prompt.md` + `round12-codex.md`（提交号以 `git log` 为准） |

（未 push、未重启 DSH。）

## 5. 仍未关闭 / 欠账

| 项 | owner | 到期 |
|---|---|---|
| `E_ENTRY_RELABELED` 只覆盖“逐字同签名”，不覆盖“同 CLI 不同子命令”：EP-11 的引用目标已解，剩下的是**要不要扩到 CLI 家族**（契约范围问题） | operator | 下一张要登记「同 CLI 不同子命令」入口的 `@5` 图注册前 |
| `DRW-0004` 的 REQ-74 三条实现缺口、`--help` 弱证据：原到期“M2 收口复核前”已随本轮收口过期，如实顺延 | DRW-0004 下一次升版 | M3 开工前 |
| M1 的 `event_digest_matches` 仍为 `false`（重收口 M1 需新 `milestone.closed`，不在本轮预算） | operator | M2 之后第一个维护轮 |
| `DRW-0002` T11 的 `declarations.created[0].reason` 历史文字；`check_registration` 的候选稿时序；`ARCH-0001` 只覆盖 rev2 的 42 模块 | DRW-0002 / supervisor | 见 `docs/TODO.md` |

## 6. 验收判据对照

| 判据 | 结果 |
|---|---|
| ① 两图 `audit` 0、`--stage full --require-checks` `[]` 且幂等 | 成立（`DRW-0004` 0/`[]`/幂等；`DRW-0002` 0/`[]`/幂等） |
| ② `closure check --milestone M2`：`ok:true`、`gaps:[]`、`event_digest_matches:true` | 成立（seq 143，`26f17654…`） |
| ③ `ledger verify --full` / `plan --check` / `claims check` / `sources check --prd` / `portability check --all` | 全 exit 0（清理 0、冻结 69） |
| ④ 全量测试 | **1268 tests OK**（与起点同数：本轮只改图纸与文档，未加测试） |
| ⑤ 账本只新增 4~5 条、override 只 2 条 | **138 → 143**（2 override + 2 validated + 1 收口） |
| ⑥ codex 明确回答 P1-1 四条全关、无未处置 P0/P1 | 成立（P0=0 / P1=0 / P2=0） |
