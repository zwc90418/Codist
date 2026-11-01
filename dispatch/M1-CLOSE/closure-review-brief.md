# M1 收口复查：证据清单与问法（三通道共用）

> 读者：三个只读评审（claude / codex / DSH）。**只读**：不改任何文件、不 commit/push、不联网装东西。
> 仓库：`F:\codist`，HEAD 以 `git rev-parse HEAD` 为准（本文写作时 7ac7b4e）。
> 你的任务不是复述下面的数字，而是**独立核验**：M1 现在是否处于"可以收口"的状态。

## 1. M1 的定义（权威）

- `docs/plan.milestones.json`：M1 = 32 条 REQ（`requirement_milestone` 里 `M1`）。
- `prd/PRD-0001.md` **rev12**（`prd_hash = 1eb25598…`），61 REQ / 80 AC；M1 的验收面 = 这些 REQ/AC 在 M1 范围内的部分。
- `drawings/DRW-0002.md` **rev15**（`3e0cc28c…`，账本 seq 61）是现行施工合同（10 个任务 T01–T10）；`drawings/DRW-0001.md` **rev24**（`feabbf4e…`，seq 62）是旧合同。
- 账本 `ledger/current.jsonl` 是唯一真值（当前 **63** 事件）。
- `docs/closure/M1.json` 当前 `status: incomplete`（诚实状态，不是收口声明）。

## 2. 声称已完成的证据（请逐项核验）

| # | 声称 | 可核验处 |
|---|---|---|
| 1 | T01–T10 全部收口 | `dispatch/DRW-0002/T0*/review.md`（T01–T10，逐轮评审与 C 表） |
| 2 | 全量 845 tests OK / 0 skip | `{python} -m unittest discover -s tests -t .` |
| 3 | 九道门禁全 0 | `prd check`（0 退出、16 条 warning 全 `E_AC_UNREACHABLE`）、`sources check --prd`、`milestones check`、`plan --check`、两图 `drawing check`、`--require-checks`、`ledger verify --full`、`doctor`、`portability check --all` |
| 4 | M1 的 32 条 REQ 都有任务认领 | `docs/plan.milestones.json` 的 M1 集合 ⊆ 两图 `tasks[].traces.req_refs` 并集 |
| 5 | manual AC 10/12 已签、2 条显式 deferred | `dispatch/M1/manual.jsonl`、`docs/closure/M1.json` 的 `ac_deferred[]` |
| 6 | PRD rev12 已注册、术语表进机器块 | `prd/REGISTRY.json`、`ledger` seq 63、`prd/PRD-0001.md` 的 `glossary[]` |
| 7 | AC-57（术语表）已代签 | `dispatch/M1/manual.jsonl` 的 AC-57 记录、`tests/test_prd_checks.py` |
| 8 | T08/T09/T10 的问题在各自任务内修完 | 三个 `review.md` 的"轮次"表与 P1 处置 |

## 3. 已知缺口（请判断它们是否阻断 M1 收口）

- **G-49**：`check_glossary` 在真实 PRD 上曾惰性；rev12 已把术语表写进机器块，检查现在会跑。
- **G-50**：`len(CODES)` 写死、码表文档要手工同步（29→31）。
- **G-51**：`VERDICTS` 原本缺 `retired`，T08 才补（`E_SRC_RETIRED_INCOMPLETE`）。
- **G-52**：`dispatch/**` 收据没有属主声明，改过的收据会被 `scope_drift` 报 `E_OWNER_UNKNOWN`。
- **旧机凭据**：泄漏值 `5ac6…` 属另一台机器，本机已轮换（`27f62973…`），旧机未轮换或未书面确认退役。
- **REQ-56/M1 收口事件**：`milestone.closed` 不在 31 类事件闭集里；DEC-10 指定 DRW-0003（M2 首图）做引导期收口器。
- `prd/PRD-0001.md` 的 16 条 `E_AC_UNREACHABLE`（warning，指向尚未实现的模块/测试）。

## 4. 你要回答的

1. **M1 是否可以收口？** `可以` / `不可以`。
2. 若不可以：列出阻断项（p1），每条给 `文件:行号` 或命令 + 事实 + 复现。
3. 若可以：列出"收口时必须写进记录"的例外/债务（不阻断，但不能瞒）。
4. 单独判断：**在 `milestone.closed` 事件不可用的现在**，"M1 收口"的最小诚实形态是什么（文档级？等 DRW-0003？）。

## 5. 硬约束

- 只读。不要改文件、不要 `git commit/push`、不要安装依赖。
- 跑测试可以，但别把临时文件留在仓库里（`__pycache__` 除外）。
- 不要用"计划检查"冒充检查；每条结论都要有命令或文件行号。
