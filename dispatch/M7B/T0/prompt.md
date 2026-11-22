# M7B T0：契约立项、ARCH 预登记与 DRW-0022 草稿

你是本仓 T0 worker。**只做草稿，不注册、不签收、不写账本/registry、不跑 Git。**
你的产物交给督导（本会话）做 astra 评审和官方 CLI 注册；你不得把任何检查写成“已注册/已通过”。

## 目标

按 `docs/M7B-IMPACT-ALIGNMENT-DESIGN.md`（Rev5）完成：
1. `PRD rev35`：新增 5 个 `##` 锚点 → `REQ-153..157` + `AC-179..183`；同步修订 `REQ-66`、`REQ-126`、`REQ-129`。
2. `ARCH rev26`：预登记 6 个 `planned` 模块，写 `ADR-018`，组件认领 `REQ-153..157`，保留 rev25 棘轮基线标记。
3. 计划草稿：`M7B`（`after: ["M7"]`），`M8` 改 `after: ["M7B"]`，`REQ-153..157 → M7B`，目标/派生数 12。
4. `DRW-0022` `@7`：T1–T6 六个施工任务；测试侧路径按设计 T0 第 4 条列全（10 个路径），默认严格门不许 `--no-strict`。
5. `arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json`：**只写 `codist/impact@1`**；T3 会升级为 `@2`，T0 不得写 `@2`。

## 先读（必须实际打开）

- `AGENTS.md`
- `docs/M7B-IMPACT-ALIGNMENT-DESIGN.md`（重点 §1、§2.3、§3 T0、§5、§6）
- `docs/TODO.md` 的 M7B 段（约 L1101 起）
- `prd/PRD-0001.md`、`prd/PRD-0001.rev34.json`、`prd/REGISTRY.json`
- `arch/ARCH-0001.md`、`arch/ARCH-0001.rev25.md`、`arch/REGISTRY.json`
- `docs/plan.milestones.json`、`docs/MILESTONES.draft.md`（若存在）
- `drawings/DRW-0021.md`（最近一张 `@7` 图的格式样板）
- `reqdiscuss/codist/` 最近文档、`coverage.json`、`claims.json`、`docs/anchors.baseline.json`
- `arch/impacts/` 最近一份 `@1` 记录（格式样板）
- 相关 CLI：`python -m codist.prd --help`、`arch --help`、`milestones --help`、`plan --help`、`drawing --help`、`sources --help`、`claims --help`、`impact --help`

## 事实基线（以实测为准）

- 账本 296 条，最后一条是 `milestone.closed M7`（seq296）。
- 最新 `prd.registered` 是 rev34（seq285）；最新 `arch.registered` 是 rev25（seq295）。
- 当前 `docs/plan.milestones.json` 的 `arch` pin 仍是 rev21；T0 草稿要把计划 pin 指向 rev26。
- 当前 PRD 最大 `REQ-152`、`AC-178`；`REQ-153`/`AC-179` 尚未使用。
- 当前 ARCH rev25 有 6 个 M7B `planned` 模块的落点可复用，但**仍须逐个核对**是否已登记；不要凭记忆。
- T0 不新增 `REQ-158`，不新增 `AC-184`；5 条需求/5 条 AC 的编号必须连续且各一条。

## 允许写（只写这些）

- `reqdiscuss/codist/2026-11-21-m7b-impact-alignment.md`（新建）
- `reqdiscuss/codist/coverage.json`
- `reqdiscuss/codist/claims.json`
- `docs/anchors.baseline.json`
- `prd/PRD-0001.md`
- `arch/ARCH-0001.md`
- `arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json`（**`@1`**）
- `docs/MILESTONES.draft.md`
- `drawings/DRW-0022.md`
- `dispatch/DRW-0022/dry-run.md`
- `dispatch/M7B/T0/draft-report.md`
- `dispatch/M7B/T0/run/*.out`

**禁区**：`src/codist/**`、`tests/**`、`ledger/**`、`prd/REGISTRY.json`、`arch/REGISTRY.json`、`drawings/REGISTRY.json`、`docs/plan.milestones.json`、`reviews/**`、`OWNERS.json`、`arch/ratchet.json`、`arch/ratchet-baselines/**`、Git。不要创建 `report.md`（评审落盘前不写）。

## PRD 要求

1. **新讨论文档**：`reqdiscuss/codist/2026-11-21-m7b-impact-alignment.md` 只能用 `##` 小节做锚点；写 5 个规范小节，分别覆盖：
   - **REQ-153 冲击锥钉死输入**：`impact@2` 记录 `cone.inputs[]`，只按清单重算；后续源码/无关图纸变化不改哈希；修改/删除 REQ/AC 的旧 ∪ 新认领；新增不进锥。
   - **REQ-154 上游切片等价**：PRD/ARCH/图纸的 `verify_upstream_pin` 唯一入口；订阅集来源写死（图纸 scope；ARCH 组件 `req_refs` 并集；PRD 全集；里程碑整份计划）；不可证即不判 stale。
   - **REQ-155 对齐流**：`impact_points` 四个点位 fail-closed；`kind: "align"`；`retires[]` 四种谓词；记录后新图/新版本的不同规则；局部隔离。
   - **REQ-156 双锚债务与收口**：ARCH 侧三张例外表的 `due` 用 `M<N>[A-Z]?@YYYY-MM-DD`；里程碑已收口或日期已过即逾期；`closure.py` 判三表；`RUN-DEBT` 的 malformed/expired 也要挡收口。
   - **REQ-157 旧图 `legacy_schema` 与在建模块**：`@7` 老图 `amend` 显式继承未改动任务；`arch check` 只对已登记 planned 且在 `target_state` 的落盘文件给 warning，注册/收口严格。
   内容必须与设计语义一致；不得把这些写成“可选建议”，要用“必须/不得”的规范句。
2. **AC-179..183** 每个 REQ 一条 `cases` 型 AC；`verify` 指向设计里已列出的真实测试路径或 CLI，不得指向尚未存在的“计划中”测试；如果 T0 时测试还没落地，AC 的 `verify` 用**设计 T0 已声明、后续任务会创建**的路径可以，但必须在 `criterion` 里写清“由 T1–T5 交付后生效”，不得伪造绿色。
3. **同步修订**：
   - `REQ-66`：`out_of_scope` 只影响自身条目，不得污染全量 REQ。
   - `REQ-126`：老图 `amend` 时未改动历史任务可带显式 `legacy_schema`，新图 rev1 禁用。
   - `REQ-129`：消费切片等价不判 stale；订阅集来源按 REQ-154。
4. 更新 `coverage.json`、`claims.json`、`docs/anchors.baseline.json`，保证 `sources check --prd` 与 `claims check --prd --strict` 能对草稿跑 0；不要删旧锚点。
5. `prd/PRD-0001.md` 的机器块必须是可注册的 rev35 草稿；散文/机器块同源，不要手改 `prd/PRD-0001.rev35.json`（注册时 CLI 生成）。

## ARCH 要求

1. `arch/ARCH-0001.md` 升 rev26 草稿：
   - 6 个 `planned` 模块：`debt_due`（`spec-arch`/`domain`）、`slice_digest`（`gates`/`domain`）、`impact_points`（`spec-arch`/`domain`）、`alignment`（`gates`/`domain`）、`impact_cone_inputs`（`spec-arch`/`io`）、`impact_cone`（`spec-arch`/`service`）。
   - 每个模块进 `architecture.modules[]` 与 `target_state[]`；组件 `req_refs` 认领 `REQ-153..157`。
   - 写 `ADR-018`，记录“需求变更冲击锥 + 无自锁对齐流”的决策与推翻条件。
   - 保留 rev25 的 ratchet 基线标记行（`arch_ratchet` 的 `marker == parent_marker`）；不要新增 baseline 文件、不要碰 `arch/ratchet.json`。
   - 不把计划模块写成 `existing`；不填尚未存在的 `file:line` 证据。
2. `arch check` 对草稿应 exit 0；如果 `planned` 落盘触发严格错误，按设计只允许 CLI `arch check` 的 `W_ARCH_PLANNED_MATERIALIZED`，但 T0 草稿阶段没有 `src` 文件，不应出现。
3. `arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json` 用 `codist/impact@1`；字段从最近一份 `@1` 记录复制后按 PRD/ARCH 实际变化填；`status` 用 `complete` 或 `degraded_unknown` 要与证据一致，不要伪造。T3 会升级。

## 计划草稿

- `docs/MILESTONES.draft.md` 写清：
  - `M7B` 插在 `M7` 之后；`M8` 改为 `after: ["M7B"]`；`M9` 不变。
  - `REQ-153..157 → M7B`。
  - `scale_hint.target = 12`、`derived_count = 12`；理由写 157 REQ / 183 AC / 12 个里程碑（以实际核对数为准）。
- 不直接改 `docs/plan.milestones.json`；督导注册时用官方 `plan` CLI 从 draft 写。

## DRW-0022 要求

- `@7`，`drawing_id=DRW-0022`，`revision=1`，`milestone=M7B`，钉 `PRD rev35` / `ARCH rev26`。
- 6 个任务 `T1..T6`，与设计 §3 对齐：
  - T1 `debt_due`、双锚三表、`legacy_schema`、`planned` CLI 放行。
  - T2 `slice_digest`、订阅集、历史回填、`arch_evidence`。
  - T3 `impact_points`/`impact_cone_inputs`/`impact_cone`、`arch_impact` 抽取、T0 `@1→@2` 升级。
  - T4 `alignment`、`kind: align`、新图/新版本规则、`retires[]`。
  - T5 全码 AST 扫描、三分类、8 场景族、六处 AC 实证。
  - T6 六模块转 existing、ARCH rev27、12 道终验、M7B 教学记录。
- 每个任务必须有真实的 `scope.req_refs` / `traces` / `deliverables` / `steps[].run`；不得用 `--no-strict`。
- 测试侧路径必须逐字列全：
  `tests/test_gate_decoupling.py`、`tests/test_slice_digest.py`、`tests/test_slice_digest_backfill.py`、`tests/test_impact_cone.py`、`tests/test_alignment_flow.py`、`tests/test_gate_liveness.py`、`tests/test_six_ac_tightening_e2e.py`、`tests/gate_remedies.py`、`tests/fixtures/slice-digest/history-golden.json`、`tests/fixtures/emitted-codes.json`。
- `dispatch/DRW-0022/dry-run.md` 写“未注册草稿的干跑”，只读；`review=not_applicable`；不得写 `reviews/`。
- 若 `drawing check` 因后续代码未实现而报 `E_AC_UNREACHABLE`，不要改 AC/测试路径来“变绿”，把真实失败写进 `draft-report.md`，由督导按设计判断是否属于 T0 的合法严格门豁免；不得自己加 `--no-strict`。

## T0 收尾检查（逐条跑，原始输出落 `run/`）

```text
python -m codist.sources check --prd prd/PRD-0001.md
python -m codist.claims check --prd prd/PRD-0001.md --strict
python -m codist.prd check prd/PRD-0001.md
python -m codist.arch check arch/ARCH-0001.md
python -m codist.milestones check
python -m codist.plan --check
python -m codist.drawing check drawings/DRW-0022.md
```

- 每条命令都要保留 exit code 与原始输出；`run/` 下按 `01-...out` 命名。
- 至少跑一次 `python -m unittest discover -s tests -t .`？**不跑**；T0 不改代码，避免拖死。只跑与文档/契约有关的命令。
- 失败不要伪造成功；写 `draft-report.md` 的 `STATUS: blocked` 或 `partial`，点名第一个失败码与文件。

## 回执

`dispatch/M7B/T0/draft-report.md` 只写：
- 改了哪些文件及 `file:line`/行数；
- 每条检查命令的 exit code 和 `run/` 路径；
- 仍未解决的问题、是否建议 T0 注册；
- **不得写 `STATUS: done` 冒充已评审/已注册**；用 `STATUS: draft` 或 `STATUS: blocked`。

完成后回复 `DRAFT_DONE` 或 `BLOCKED` 即可。不要调用 codex，不要提交 Git。
