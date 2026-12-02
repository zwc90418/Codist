# 图纸候选起草合同：DRW-0055（评审通道支持非 code 类型）

本班职责：**只起草一张图纸候选** `drawings/DRW-0055.candidate.md`，让它通过 `codist.drawing check`。**不写实现代码、不改任何 src/ 与 tests/ 文件、不注册、不写账本**。图纸注册由督导执行。

## 0. 先读

1. `dispatch/M10/backlog-P-spec.md`——需求规格（两处根因、C-01..C-05 验收、集成证明、边界）。
2. `drawings/DRW-0054.md`——**格式模板**（`codist-drawing` @7 机器块、tasks/steps/deliverables/expected 的写法、ratchet 与写集声明）。
3. `src/codist/review_channel.py` 的 `probe`/`legacy_config_present`/`_agents_probe_data` 与 `src/codist/agents_config.py` 的 `_layer`/`_groups`（**只读**）。
4. `docs/M10-BACKLOG.md` 的 P 条。

## 1. 图纸内容要求

- `milestone`: `M10B`；`entry`: `T01`；**单个任务**。
- `prd` 钉：`PRD-0001` rev **51**、hash `7f839cd52383df2d494fbef45d2a08d3a981fe85ae3e88cd2d7dd4ae0d3feca7`（rev52 尚未注册，不能钉）。
- `scope.req_refs`: `REQ-167`、`REQ-145`；`scope.ac_refs`: `AC-193`、`AC-170`。**先读这两条 REQ 与 AC 原文**（`prd/PRD-0001.md` 机器块），确保任务判据与之对应，不要自造需求。
- T01「评审通道对非 code 类型复用 agents.json」的 `kind`: `fix`。steps 用 `C-01..C-05` 覆盖 backlog-P-spec 的五个离线验收（顺序、`run.cmd` 用真实 unittest 目标）。
- deliverables：`src/codist/agents_config.py`、`src/codist/review_channel.py`、`tests/test_review_channel.py`（必要时新建 `tests/test_agents_config.py`）。**行数预算写实测现值 + 余量**：先量 `src/codist/agents_config.py` 与 `src/codist/review_channel.py` 的现行行数，再读 `arch/ratchet.json` 与 ARCH 的 ratchet 表确认两者有没有单独上限；没有单独上限就按 `arch.line_limit` 说明为何本图不算新增越线（它们是既有基线文件，只做等价修复）。
- `writes`/`touches` 精确到文件；禁写写清：`prd/**`、`drawings/**`、`ledger/**`、`reviews/**`、`dispatch/**`、`supervisor_*.py`、`channel_adapter.py`、`worker.py`、`process_tree.py`、`review.py`。
- 明确「不许手工创建 `reviewers.json`」「`reuse` 只对 code 生效」两条边界（写进 step 的 expect 或 constraints）。

## 2. 必须自证

- `py -X utf8 -m codist.drawing check drawings/DRW-0055.candidate.md --root .` → **exit 0**（`--stage` 用默认；若默认是 full 而候选未施工，说明你用的是哪个 stage 并给出退出码原文）。
- `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → 只允许原有三条 ratchet 红，**不得新增**。
- 不得改 `drawings/DRW-0054.md`、不得动 `drawings/REGISTRY.json`。

## 3. 回执

`dispatch/M10/drw0055-draft-report.md`：结论先行 → 图纸覆盖了 spec 哪几条、哪几条它明确不做及理由 → `drawing check` 与 `arch check` 的实际命令与退出码 → 行数预算来源（实测值 + 上限依据）→ 未动项确认。
