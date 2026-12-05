<!-- preflight: task=M9-REVIEW-PATH drawing=- stage=build write=src/codist/review.py,src/codist/review_channel.py,tests/test_review_run_path.py -->

# M9 修缺口 D-CH7：让 `type=code` 评审在只有 `agents.json` 的仓库里能跑

你是本仓施工 worker。目标只有一个：`py -X utf8 -m codist.review run --type code --task DRW-0025/T01`
在本仓（**没有** `reviewers.json`）能跑通并落 `reviews/` 记录；有 `reviewers.json` 的仓库行为**逐字节不变**。

## 现状与根因（已核实，别再重复调研）

- `src/codist/review.py:830`：`for phase in (("reuse","probe") if args.type == "code" else ("probe","reuse"))`。
- `src/codist/review_channel.py:1177 reuse()`：**非可选**地 `_read_json(Path(root)/CONFIG_NAME)`（`CONFIG_NAME="reviewers.json"`），
  文件不存在就 `_refuse(E_FIELD_MISSING, …)`，于是 `review run --type code` 直接死在 `/channel/reuse`。
- 但 PRD（AC-193）明确：`agents.json` 是评审/worker 配置的唯一权威，`reviewers.json` / `worker/*.json` /
  `review-reuse.json` 只做**只读兼容**、M9 收口退役。所以「缺旧文件就该退回 agents 配置」是**实现要求**，不是放松门禁。

## 要做的改动（只许这三个文件）

1. `src/codist/review_channel.py`：新增一个只读小函数（名字自定，建议 `legacy_config_present(root)`），
   语义：`Path(root)/CONFIG_NAME` 或 `Path(CODIST_HOME)/CONFIG_NAME`（未设 `CODIST_HOME` 时 `Path.home()/".codist"/CONFIG_NAME`）
   任一处存在即为真。**不得**改动 `reuse()` 本身的任何校验语义。
2. `src/codist/review.py`：
   - `type=code` 时按该函数选阶段：旧文件存在 → 仍是 `("reuse","probe")`（与今天完全一致）；
     不存在 → 只跑 `("probe",)`。
   - 第 843 行的 `channel["probe"]`/`channel["reuse"]` 比较必须加保护：只有 `"reuse" in channel` 时才比。
   - 其余一切（报告结构、`--report`、`code_bundle` 绑定、`round_context`、`max_self_review_rounds`）一行不动。
3. `tests/test_review_run_path.py`（**新建**）：至少三例，全部离线（用 `tests/review_fakes` 的假适配器，不联网）：
   - **a**：只有 `agents.json` 的仓库 → `review run --type code --task DRW-0001/T01` 退 0，产出记录里
     `input.artifact` 的 `sha256`/`bytes_len` 等于 `dispatch/DRW-0001/T01/code-bundle.json` 的实际字节，
     `input.materials` 含 `task.diff` 的 sha256；
   - **b**：有 `reviewers.json` 的仓库 → 仍走 reuse+probe（断言 reuse 阶段被调用过，行为与 HEAD 一致）；
   - **c**：`agents.json` 里 `review` 组与探针不一致时仍被拒（确保没有把「组与探针必须一致」这条一起绕掉）。

## 验收（落盘 `dispatch/M9/REVIEW-PATH/run/`）

```
py -X utf8 -m unittest tests.test_review_run_path
py -X utf8 -m unittest tests.test_review_channel tests.test_review tests.test_review_report tests.test_review_lenses
py -X utf8 -m unittest tests.test_review_record tests.test_review_record_gate tests.test_review_policy tests.test_review_gate_roots
```

三条都 `exit=0`；**不要**跑全量套件（督导跑）。**不要**创建 `reviewers.json`（那是第二份真相）。
**不要**改 `docs/`、`prd/`、`arch/`、`drawings/`、`reviews/`、`ledger/`，不写 Git、不写账本。
落 `report.md`（`STATUS: done`）：改了哪些行、三例各自的断言点、以及「为什么这不是放松门禁」的一段论证。
