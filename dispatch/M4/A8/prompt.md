# A8（M5 前最后一轮）施工派工：全链覆盖收据

> 你是**施工会话**（worker），不是督导。仓库根 `F:\codist`，分支 `main`。
> 开工先实测：`git rev-parse --short HEAD`（应为 `08de323`）、账本 **175**、全量 **2147**、
> `git status --porcelain` 为空。
> 本轮只做一件事：把“需求讨论 → PRD → ARCH → 里程碑 → 施工图纸”的**能力覆盖**做成一份
> 可复跑的机器收据（agent review 明确不在本轮范围，归 M5）。**0 账本事件、只读**。
> 评审：codex 只读（`gpt-6-astra` / `high`），到 `P0=0 / P1=0`。

## 0 硬边界

1. **只读**：不写真实账本（保持 175）、不提交 Git、不改任何已注册产物
   （`prd/**`、`drawings/**`、`arch/**`、`docs/plan.milestones.json`、`reviews/**`、`docs/closure/**`）。
   允许新增/写：`dispatch/M4/A8/**`。
2. 允许读：所有 `src/codist/**`、`tests/**`、`prd/**`、`drawings/**`、`arch/**`、`docs/**`、`reqdiscuss/**`、账本。
3. 收据只写**本次实测**；数字必须由脚本从文件/账本算出，不手抄。不得把“计划中”写成“已覆盖”。
4. 失败就停：`blocked.md` + `DONE.md` 记 `status: blocked`（例如某阶段门禁实际为红）。
5. `$env:PYTHONPATH=(Resolve-Path .).Path + '\src'`；`py -3`。

## 1 交付物

### 1.1 `dispatch/M4/A8/coverage_check.py`（可复跑的检查器）

只读脚本，建议 `py -3 dispatch/M4/A8/coverage_check.py [--json PATH]`：

1. **阶段门禁**（逐条跑，记录 exit 与首行/末行；全部应为 0）：
   | 阶段 | 命令 |
   |---|---|
   | 需求讨论 | `{python} -m codist.sources check`；`{python} -m codist.sources check --prd prd/PRD-0001.md`；`{python} -m codist.claims check --strict` |
   | PRD | `{python} -m codist.prd check prd/PRD-0001.md`；`{python} -m codist.prd_revision scan` |
   | ARCH | `{python} -m codist.arch check arch/ARCH-0001.md`；`{python} -m codist.impact status` |
   | 里程碑 | `{python} -m codist.milestones check`；`{python} -m codist.plan --check` |
   | 图纸 | 13 张 `{python} -m codist.drawing check --stage list <path>`；`{python} -m codist.drawing registry rebuild --check` |
   | 账本/收口 | `{python} -m codist.ledger verify --full`；`{python} -m codist.review_debt check` |
   > `closure check --milestone M4` 太慢（约 4 分钟），**默认不跑**；改为核对
   > `docs/closure/M4.json` 与账本 seq175 的 `evidence_digest`/`content_digest` 一致，
   > 并把“未重跑 closure”写进收据的“未验”节。可选 `--with-closure` 时再真跑一次。

2. **覆盖计数**（全部从文件/账本算）：
   - PRD rev19 的 REQ/AC 总数（`prd/PRD-0001.md` 机器块）；
   - 13 张已注册图纸的 `scope.req_refs`/`ac_refs` 并集（按各图当前注册 revision 的 md 机器块）；
   - 未覆盖 REQ/AC 列表，并按 `docs/plan.milestones.json` 的里程碑归属分组（M5/M6 属“计划中”，不算缺口）；
   - 账本事件按类型计数（至少：`prd.registered` / `arch.registered` / `milestones.confirmed` / `drawing.validated` / `milestone.closed`），最新 seq；
   - `reviews/*.placeholder.json` 与 `REVIEW-DEBT.json` 条数（评审 = 占位/债务，不是“已评审”）。

3. **判定**：所有阶段门禁 exit 0、覆盖计数自洽（covered+uncovered=total；uncovered 全落在 M5/M6 或已声明例外）、
   收口摘要与账本一致 → 脚本 exit 0；否则 exit 3 并逐条打印。输出 `dispatch/M4/A8/coverage.json`（结构化）。

### 1.2 `dispatch/M4/A8/COVERAGE-RECEIPT.md`

结论先行，中文，手机可读（≤2 屏正文 + 表）：

1. **一句话结论**：主链五阶段（需求讨论/PRD/ARCH/里程碑/图纸）能力齐备、机器门禁全 0；
   agent 评审与 6 条作者体验项不在本轮（分别 M5/M6）。
2. **五阶段表**：阶段 | 能力（一句话） | 入口命令 | 本次 exit | 覆盖证据（测试模块/账本事件）。
3. **覆盖数字**：REQ 101 中已由已注册图纸覆盖 N、计划中 M（按 M5/M6/M7… 分列）；AC 同理；
   并给出“为什么未覆盖不是缺口”（计划里属于后续里程碑）。
4. **不覆盖清单（明说）**：agent review（M5：`review.jsonl`、17 码、p0–p3、accepted）；
   6 条作者体验（M6：`prd confirm`、`register --json`、作弊开关惯例、任务断言不写死版本、
   DRAWING 样例、L1.5）；PRD rev19/ARCH rev4/DRW-0014 仍是占位。
5. **复跑方式**：`py -3 dispatch/M4/A8/coverage_check.py`；`--with-closure` 的说明。
6. **未验/风险**：默认没重跑 closure；`drawing check --stage full` 会写账本，本轮不跑（用 `--stage list` + registry 一致性代替）。

### 1.3 `dispatch/M4/A8/logs/`

`coverage.json`、`coverage.txt`（stdout）、各门禁原始输出（或汇总）。

## 2 覆盖口径（避免把“能力有”写成“需求全覆盖”）

- **能力覆盖**：每阶段有入口、有正反例测试、有账本事件/机器产物；这是本轮要证明的。
- **需求覆盖**：PRD 的 REQ 是否已被某张**已注册图纸**认领；未认领的按计划里程碑列出。
  不得把“M5/M6 还没画”写成缺口，也不得把“能力存在”写成“REQ 已覆盖”。
- **评审覆盖**：只有占位/债务，**不是已评审**；M5 才做。

## 3 codex 评审

`dispatch/M4/A8/codex-task.md` 自包含，重点判：

- 数字是否由脚本从 PRD/图纸/账本现算（抽查 REQ/AC 总数、covered、uncovered 分组）；
- 有没有把“计划中”冒充“已覆盖”、把占位写成“已评审”；
- 五阶段门禁是否真跑（exit 与输出），有没有跳过 `sources --prd`/`registry --check`/`ledger verify`；
- 收口摘要核对是否真的对账本 seq175，而不是抄 `docs/closure/M4.json`；
- 脚本是否只读（跑前后 `git status` 一致、账本 175）。

命令：

```text
Get-Content dispatch/M4/A8/codex-task.md -Raw -Encoding UTF8 |
  codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M4/A8/codex.md -
```

每轮存档 `codex-round<N>.md`；**codex 输出没出来前不得写 DONE.md**；到 `P0=0 / P1=0`。

## 4 交付物清单

| # | 交付物 | 验收 |
|---|---|---|
| 1 | `coverage_check.py` | 只读、exit 0、`coverage.json` 可重复生成（两次字节相同或仅时间戳） |
| 2 | `COVERAGE-RECEIPT.md` | 五阶段表 + 覆盖数字 + 不覆盖清单 + 复跑 |
| 3 | `dispatch/M4/A8/logs/*` | 门禁实跑输出 + coverage.json |
| 4 | `dispatch/M4/A8/codex-task.md` / `codex.md`（+轮次） | P0=0/P1=0 |
| 5 | `dispatch/M4/A8/report.md` / `DONE.md` | 督导可逐条复跑；未提交、账本 175、已注册产物无 diff |

## 5 明确不做

- 不做 M5 评审机器、不补评审记录、不改 PRD/ARCH/图纸/计划。
- 不实现 M6 的 6 条作者体验项。
- 不重收口 M4、不重跑完整 closure（默认）。
