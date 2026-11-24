已完成 `M9-PRD40`：按 [astra-r1.md](file:///F:/codist/dispatch/M9/REVIEW-PRD39/astra-r1.md)（P0=5 / P1=16 / P2=1）与 [VERDICT.md](file:///F:/codist/dispatch/M9/REVIEW-PRD39/VERDICT.md) 将 [PRD-0001.md](file:///F:/codist/prd/PRD-0001.md) 升版至 **rev40**，并产出 [report.md](file:///F:/codist/dispatch/M9/PRD40/report.md)、[receipt.md](file:///F:/codist/dispatch/M9/PRD40/receipt.md) 与 [gates.log](file:///F:/codist/dispatch/M9/PRD40/gates.log)。

### 核心结果

- **范围与零改动核对**：仅改动 [PRD-0001.md](file:///F:/codist/prd/PRD-0001.md)（`revision: 39 → 40`、版本记录区首行追加 rev40 说明、原地修订 `REQ-172…REQ-181` 与 `AC-198…AC-207`）；对比已注册快照 [PRD-0001.rev39.json](file:///F:/codist/prd/PRD-0001.rev39.json)，前 171 条 REQ、前 197 条 AC 及 `schema`/`prd_id`/`title`/`goal`/`out_of_scope`/`undecided`/`constraints`/`glossary`/`confirmation` 全部逐项相等。
- **P0-1 选型（选 `(b)`）**：核查 [ledger_shapes.py](file:///F:/codist/src/codist/ledger_shapes.py#L230-L242) 与 [ledger_view.py](file:///F:/codist/src/codist/ledger_view.py#L170-L198)，`dispatch.ended` 无"不计失败/退避"字段且 `DISPATCH_OUTCOMES` 闭集仅含 `returned/timeout/error`、`attempts` 计数所有 `dispatch.ended`。因此 `REQ-172` 采用 **(b)**：无信封且进程已死时补 `dispatch.ended{outcome:"supervisor_interrupted"}`（沿用既有字段），并与 `REQ-08` 并存——fold 新增分支仅结清在途、不计 `attempts` 与连续失败退避（`REQ-08` 正文未改，`AC-198 c3` 验收该分支与历史回放）。
- **其余 P0 & 16 条 P1**：全部落入 `REQ-172…REQ-181` 与 `AC-198…AC-207`（其中 `REQ-176` 经核对 [worker_config.py](file:///F:/codist/src/codist/worker_config.py#L32-L43) / [next_model.py](file:///F:/codist/src/codist/next_model.py#L19)，已明确 `requirements/arch/management/code` 归 `worker_type` 轴、独立于 `REQ-141` 的 `stage` 轴，并在 `AC-202 c1` 验收同一 `worker_type` 跨两 `stage` 解析）。
- **P2 备忘**（未改动 `reqdiscuss/`）：`#13` 的理由需督导另行在 `reqdiscuss/codist/coverage.json` 改成逐项承接（claims 迁移/模块抽离/基线重冻由 OPS-LOG §36 与 ARCH rev33 承接）。

### 验收实测

| 检查项 | 退出码 | 实测结果 | 证据 |
|---|---:|---|---|
| `codist.prd check prd/PRD-0001.md` | **2** | **M9 新条款 0 block**；原始退 2 仅因两道督导专有门禁：`E_CONFIRMATION_STALE × 1`（未 `prd confirm`）与 `E_PRD_BASELINE_PIN × 1`（[prd-contract-baseline.json](file:///F:/codist/docs/prd-contract-baseline.json) 仍钉 rev39，连带 109 条历史存量债未降级）。只读内存模拟签发并重钉至 rev40 后为 **`0` block / `158` warn**。 | [09-prd-check.out](file:///F:/codist/dispatch/M9/PRD40/run/09-prd-check.out) |
| rev / reqs / acs / max stmt | **0** | `rev 40 reqs 181 acs 207`；`max stmt 300`（10 条长度均 ≤300）。 | [10-prd-counts.out](file:///F:/codist/dispatch/M9/PRD40/run/10-prd-counts.out) |
| `AC-198…AC-207` `cN` ↔ `cases.id` | **0** | 10 条 AC（共 44 条 case）全部 `exact_match=True`（`ALL_BIJECTIVE: True`）。 | [11-ac-case-bijection.out](file:///F:/codist/dispatch/M9/PRD40/run/11-ac-case-bijection.out) |
| `codist.sources check --prd` | **0** | `codist：全部章节都有判定`。 | [12-sources-check.out](file:///F:/codist/dispatch/M9/PRD40/run/12-sources-check.out) |

### 禁区与后续

- 未碰 `src/ tests/ arch/ drawings/ reviews/ reqdiscuss/ docs/ ledger/`，未跑全量测试套件，未执行任何 Git 写操作或 `prd confirm`/`register`。
- 下一步交督导：`codist.prd confirm --resign` → 重钉 `docs/prd-contract-baseline.json` 至 rev40 → 复跑 `prd check`（预期 `exit 0`）→ 发起 astra r2 独立复审 → 更新 `coverage.json` `#13`。
