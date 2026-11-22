# `DRW-0022`（rev2，M7B）独立只读评审报告

- **评审执行者**：独立只读研究子代理（conversation `cd5c0a0f-b4ee-4fc3-a400-450f4cbdc34e`，read-only sandbox，独立上下文）
- **Verdict**：`pass-with-notes`（`P0=0 / P1=0 / P2=0 / P3=1`；可作为 `codist/review@2` 注册及 B-07 评审债核销依据）
- **被评对象**：`drawings/DRW-0022.md`（`schema: codist/drawing@7`、`drawing_id: DRW-0022`、`revision: 2`、`milestone: M7B`）
- **实算 `drawing_hash`**：`3a16d9e558009687b6b8c2fe8913085160e59500268ba425cfe77ee17f517ed9`（与 `confirmation.drawing_hash` 逐字节一致；`parse_document` 0 错）

---

## 一、Findings 清单

| 级别 | 路径 | 证据与说明 |
|---|---|---|
| **P3** | `drawings/DRW-0022.md:1-81` | 顶部散文说明（标题、§2 上游 pin 表、§5 未签字说明）仍沿用 T0 草稿期措辞（`rev1 草稿`、`revision: 1`、`PRD-0001 rev35`、`ARCH-0001 rev26`、`省略 confirmation`）。该状态在 rev1 注册提交 `62c84c8` 时即已存在，rev2 仅修订机器块未改散文；因机器块为唯一权威、校验与哈希仅认机器块，不构成阻塞。 |

（无 P0 / P1 / P2 发现。）

---

## 二、逐项核验汇总

### 1. rev1 → rev2 差异完整性
同时比对注册制品快照 `drawings/DRW-0022.rev1.json`（`drawing_hash=6b70a5e8...`）与 Git 基线 `HEAD:drawings/DRW-0022.md`（`62c84c8`），确认机器块**仅存在以下 4 处实质变更**：
1. `revision`：`1` → `2`（`DRW-0022.md:88`）；
2. `architecture.arch`：`ARCH-0001 rev27`（`ffb76a23...`）→ `ARCH-0001 rev28`（`4f597d58e97ad4e45d4a35c52aaaabed916a17d4ee9046ec8de9e0ff32a5aaf2`，`DRW-0022.md:99-100`）；
3. `T06` 步骤 19（`C-19`：`do` / `expect` / `run.cmd`）与 `expected[5]`（`X-06`：`assert`）：由同根自指命令 `{python} -m codist.closure check --milestone M7B` 改为 `{python} -m unittest tests.test_gate_decoupling.DebtDue.test_c3`（`DRW-0022.md:3607-3614, 3729`）；
4. `confirmation`：`at`（`2026-11-22T10:18:00+08:00` → `2026-11-22T22:15:00+08:00`）与 `drawing_hash`（`6b70a5e8...` → `3a16d9e5...`，`DRW-0022.md:4091-4093`）。

结构全等核验为 `True`（零改动）：`scope`、`prd`、`milestone`、`title`、`entry`、`tasks` T01–T05、`T06.deliverables`、`T06.declarations`、`T06.must_not`、`T06.done_when`、`T06.traces`、`T06.touches`、`T06.depends_on`、T06 其余 steps/expected、`architecture.layers`、`architecture.modules`、`architecture.forbidden_edges`、`architecture.ceilings`、`architecture.entrypoints`、`architecture.wiring`、`handover`、`forbidden`。

### 2. REQ-153..157 / AC-179..183 / T01..T06 / 讨论锚点 `#01..#05` 覆盖
- **讨论锚点 → PRD**：`reqdiscuss/codist/2026-11-21-m7b-impact-alignment.md` 含 `#01..#05` 共 5 个 `##` 锚点；`coverage.json` 全部判定为 `verdict: prd` 并 1:1 映射 `REQ-153..157`；`prd/PRD-0001.md`（rev36，实算 `prd_hash=8569d3809638e5e13707e2a415d75ad3d8ae387ca0cbba792fa90a4c662b84bf` 与图纸 `prd` pin 一致）`REQ-153..157.source_refs` 精确回指 `#01..#05`，且 1:1 绑定 `AC-179..183`（均为 `cases` 形态，共 5+5+6+4+4=24 个 case）。
- **PRD → 图纸与任务**：`scope.req_refs = REQ-153..157`、`scope.ac_refs = AC-179..183`；T01（REQ-156/157、AC-182/183）、T02（REQ-154、AC-180）、T03（REQ-153、AC-179）、T04（REQ-155/153、AC-179）、T05（REQ-155、AC-181）完整分片，T06（`integration`，依赖 T01–T05）全量回归 `REQ-153..157` / `AC-179..183`。

### 3. `C-19` 非自指有效性（`tests/test_gate_decoupling.py`）
- `tests/test_gate_decoupling.py:229, 403-500` 确有 `DebtDue.test_c3`。
- 实测逻辑全部在隔离的 `tempfile.TemporaryDirectory()`（`build_closure_root(tmp)`）中调用 `_run_closure(root, "check", "--milestone", "M1", "--now", "2026-11-22T12:00:00+08:00", "--json")`，覆盖：未来里程碑与未过期 `RUN-DEBT` 放行；`layers-allowlist` / `clock-allowlist` / `ratchet` 三表双锚锚在本里程碑或硬日期逾期逐表拒收口；`RUN-DEBT` malformed/expired 拒收口；`REVIEW-DEBT` 坏形状与畸形 `ratchet` 行拦截。全程不触碰真实仓库根或 `M7B` 收口。
- 核对 `src/codist/drawing_task.py:59-92`：`machine_cmd_verdict("{python} -m unittest tests.test_gate_decoupling.DebtDue.test_c3")` 返回 `None`（合法机检断言）；核对 `src/codist/closure.py:458-482`：非 `codist.closure` 子进程，`_is_self_closure_run` 为 `False`，消除 `self_skipped`。

### 4. `ARCH-0001 rev28` pin 一致性
- `arch/ARCH-0001.rev28.md` 解析 0 错，`revision=28`，实算 `content_digest = 4f597d58e97ad4e45d4a35c52aaaabed916a17d4ee9046ec8de9e0ff32a5aaf2`，与 `DRW-0022.md` rev2 `architecture.arch` 及 `arch/REGISTRY.json` 最新项（seq 307）完全一致；其 `prd` pin 亦为 `PRD-0001 rev36`（`8569d380...`）。
- M7B 六模块 `debt_due`、`slice_digest`、`impact_points`、`impact_cone_inputs`、`impact_cone`、`alignment` 在 `ARCH-0001.rev28.md` 中已全部为 `status: "existing"`，全表剩余非 `existing` 模块数为 `0`。

### 5. 干跑记录与历史评审链完整性
- `dispatch/DRW-0022/dry-run.md`：rev1 全文（L1–L42，含缺口 #1–#7 及处置表）逐字保留，文末追加 `## rev2 修订干跑记录（2026-11-22，M7B-CLOSE-D）`（L44–L54），`drawing_hash`（`3a16d9e5...`）准确，缺口 #8（`C-19` 同根自指 `self_skipped`）已完整处置。
- 既有 rev1 评审链：`dispatch/M7B/T0/review/codex-r1.md`（P0=0/P1=7/P2=5/P3=0）与 `dispatch/M7B/T0-FIX/fix-report.md`（7/7 P1、5/5 P2 全部闭环）留痕完整；`reviews/REVIEW-DEBT.json` 中 rev1 B-07 占位项（`status: placeholder`，`target_milestone: M7B`）可由本次 rev2 独立评审记录按规范核销。
