# A5b 施工报告：DRW-0014 收据补记 + 债务/待办对账

> 施工会话：A5b worker（DSH agent）。仓库 `F:\codist`，分支 `main`。
> 开工实测 HEAD `8b05603`（A5b 任务书提交；父 `16d479b` 是 M4 A3 的实现提交）。
> 日期 2026-11-06（Asia/Shanghai）。解释器 `py -3` = Python 3.12.9。

## 0 结论（先行）

| # | 交付物 | 结果 |
|---|---|---|
| 1 | `dispatch/DRW-0014/T01…T08/receipt.md` | **8 份新建**，覆盖 closure 的 **42/42** 条 task evidence；**复跑 exit 42/42 = 0**，与 closure 记录逐条一致；归一化输出 hash **41/42** 与 closure 逐字一致，唯一差异 T08/C-14 已复现并定位为“新增 69 条测试的进度点”（§5.1） |
| 2 | `dispatch/M4/A5/logs/*.log` | `T01…T08.log`（每任务原始记录）+ `summary.json` + `gates.log`（13 图 + full）+ `final-check.log` |
| 3 | `reviews/REVIEW-DEBT.json` | **16 条**（+ARCH-0001 rev4），`review_debt check` exit 0；既有 15 条内容未动 |
| 4 | `docs/TODO.md` | 只动 §1 三处 + pre-M4 表 227/228 两行（5 行 diff）；**G-2 仍为 `- [ ]`** |
| 5 | `dispatch/M4/A5/report.md` / `DONE.md` | 本文件 / 收尾凭证 |
| 6 | `dispatch/M4/A5/codex-task.md` / `codex.md` | 只读评审任务书 + 结论（轮次存档 `codex-round<N>.md`） |

- **基线未动**：账本仍 **174** 条事件；`ledger verify --full` exit 0。
- **受保护产物无 diff**：`drawings/**`、`prd/**`、`arch/**`、`docs/plan.milestones.json`、
  `reviews/*.placeholder.json` 全部无改动（`git diff --stat` 为空）。
- **全量测试**：`Ran 2104 tests … OK`（177.9 s，exit 0），与基线 2104 一致（`logs/full-suite-final.log`）。
- **13 张图 `--stage list`**：13/13 exit 0；本图 `--stage full` exit 0（`logs/gates.log`）。
- **`sources check --prd prd/PRD-0001.md`**：exit 0（派工单 §2.5 额外要求，不在 42 条 evidence 内；
  裸 `--prd` 会 argparse 退 2，必须带 PRD 路径）。

## 1 开工实测（与派工单对账）

| 项 | 派工单期望 | 实测 | 说明 |
|---|---|---|---|
| `git rev-parse --short HEAD` | `16d479b` | **`8b05603`** | `8b05603` 是 A5b 任务书提交（`dispatch/M4/A5/prompt.md` + `dispatch/M4/dispatch.md` 9 行），其父即 `16d479b`；任务书提交本身不动实现 |
| 账本事件数 | 174 | **174** | `ledger/current.jsonl` 174 行；seq173 = `drawing.validated` DRW-0014 rev1，seq174 = `milestone.closed` M4 |
| 全量测试 | 2104 | **2104** | `Ran 2104 tests … OK` |
| `git status --porcelain` | 空 | **空** | 开工时干净 |

> HEAD 与派工单写的 `16d479b` 差一个提交，是因为派工单落库本身产生了一次提交；不是实现漂移。
> 本轮未提交 Git（§7）。

## 2 §1 三处对账（`docs/TODO.md`，5 行 diff）

| 条目 | 原状 | 现状态 | 证据（已逐条实测存在） |
|---|---|---|---|
| 第 107 行「校验器缺两条码」 | `- [ ]`，后半“未落地” | **`- [x]`** | `src/codist/drawing_task.py::machine_cmd_verdict`（L69）、`src/codist/run_debt.py`、`tests/test_machine_run_assert.py`、`tests/test_run_debt.py`、`drawings/RUN-DEBT.json`、`docs/DRAWING-CODES.md` §8.20（L331，`E_MACHINE_RUN_NOT_ASSERTING` / `E_RUN_DEBT_*`）、提交 `16d479b` |
| 第 189 行「`arch_register` 无内容快照/索引（A4 G-1）」 | `- [ ]`，到期 M4 设计轮 | **`- [x]`**，写“已由 A2 关闭（2026-11-06）” | `src/codist/arch_snapshot.py`、`arch/ARCH-0001.rev3.md` / `rev4.md`、`arch rebuild` 离线重建、`tests/test_arch_snapshot.py`、账本 seq171（`snapshot.sha256 = 6ed8ee07…` = rev4 文件真实 sha256） |
| 第 190 行「`arch check` 未接线 drivers/layers/ADR/棘轮（A4 G-2）」 | `- [ ]`，到期“M4 首图注册前评估” | **仍 `- [ ]`**；到期改 **M5 / ARCH rev5 评估**；写明已接线（`arch_layers.check` 经 `arch_register.check`；`arch_schema.check_technology` / `check_build_buy`）与仍未接（drivers / ADR / 棘轮，`arch@3` 无对应对象） | `src/codist/arch_register.py` L54、`src/codist/arch_schema.py` L137/L190/L312-313 |
| pre-M4 表第 227 行（G-1） | 到期「M4 设计轮」 | 「已关闭（A2，2026-11-06）」 | 同上 |
| pre-M4 表第 228 行（G-2） | 到期「M4 首图注册前评估；仍不做转 M5」 | 「M5 / ARCH rev5 评估」 | 同上 |

- `git diff --stat docs/TODO.md` = **5 insertions / 5 deletions**，没有第 6 行变化。
- **未授权、故意不动的一处**：pre-M4 表第 221 行「校验器缺两条码（`machine` run 的断言面）」仍是旧到期。
  它和第 107 行是同一 item，但派工单 §1.1 只授权改第 107 行（§1.2/§1.3 才明确要求同步表行），
  按“worker 只申请、不自裁”留给督导裁（§5.4）。

## 3 收据补记：42 条 evidence 汇总

事实源 `docs/closure/M4.json` 的 `evidence[]`（`drawing=DRW-0014`，42 条）。复跑口径复用
`codist.closure` 的归一化函数（数字→`#`、路径→`<root>`、进度行→`<progress>`），所以能和
closure 记录的 `output_sha256` / `content_sha256` 逐字比。原始 stdout/stderr 的 sha256 另记，
作为“真的跑了”的独立凭证。

| 任务 | evidence | 复跑 exit=0 | exit 与 closure 一致 | 输出 hash 与 closure 一致 | 工作树变动 | 日志 |
|---|---|---|---|---|---|---|
| T01 ARCH 契约 | 5 | 5/5 | 5/5 | 5/5 | 0 | `logs/T01.log` |
| T02 技术选型/造买/层 | 4 | 4/4 | 4/4 | 4/4 | 0 | `logs/T02.log` |
| T03 里程碑 ARCH 门 | 4 | 4/4 | 4/4 | 4/4 | 0 | `logs/T03.log` |
| T04 影响面记录与 diff | 3 | 3/3 | 3/3 | 3/3 | 0 | `logs/T04.log` |
| T05 三档/四通道/四阻塞 | 4 | 4/4 | 4/4 | 4/4 | 0 | `logs/T05.log` |
| T06 占位与债务 | 5 | 5/5 | 5/5 | 5/5 | 0 | `logs/T06.log` |
| T07 契约版本化与矩阵 | 2 | 2/2 | 2/2 | 2/2 | 0 | `logs/T07.log` |
| T08 集成与整轮复跑 | 15 | 15/15 | 15/15 | **14/15** | 0 | `logs/T08.log` |
| **合计** | **42** | **42/42** | **42/42** | **41/42** | **0** | `logs/summary.json` |

- 每份收据 §1 的表都列了：`evidence id` / 命令原文 / `expect_exit` / `closure.actual_exit` /
  本次复跑 exit / 输出 sha256 / 与 closure 是否一致 / 判定的 AC。
- 每份收据都带 §2 `expected[]` 落点、§3 可直接粘贴的复跑命令、§4 差异/未验。
- 复跑时间：T01 起 `2026-11-06T20:09:04+08:00`，T08/C-15 末 `20:12:11`；
  **全程 `git status` 无变化**（`summary.json.mutated = false`）。
- `arch rebuild`（T01/C-04、T08/C-03）会写 `arch/REGISTRY.json`，但写出字节与已提交版本相同，
  `git status` 前后一致 → 受保护产物无 diff。

## 4 `reviews/REVIEW-DEBT.json`（15 → 16）

- 新增：`ARCH-0001` rev4，`status=placeholder`、`owner=supervisor`、`due=2026-12-31`、
  `target_milestone=M5`；`reason` 写明“rev4 只有占位，正式评审归 M5”。
- `artifact.hash = 14a5004f16b1823f39a6639d379a67d1697aa3755af0d1b0f3d02124044422a0`，
  取自 `arch/REGISTRY.json` 的 `arch_hash`，与账本 seq171 `payload.arch_hash` 及
  `reviews/ARCH-0001.rev4.placeholder.json` 的 `artifact.hash` 三处同值；
  `arch/ARCH-0001.rev4.md` 的 sha256（`6ed8ee07…`）写在 `reason` 里，不冒充 `arch_hash`。
- `updated_at = 2026-11-06T20:14:42+08:00`；`git diff` 只含新增条目块、`updated_at` 与 `note` 末句。
- `py -3 -m codist.review_debt check` → **exit 0**，“16 条，未清 16 条”。
- 既有 15 条的字段**一行未动**；`note` 末句按督导 `fix-round2.md` 要求改为“债务已补（2026-11-06）”，
  以免 note 与 items 自相矛盾。

## 5 验证与差异

### 5.1 唯一 hash 差异：T08/C-14 全量 discover

| 项 | closure 记录（M4 收口时） | 本次复跑（C-14，2026-11-06 20:09） |
|---|---|---|
| exit | 0 | **0** |
| 结果 | `Ran 2035 tests … OK`（`8b4ce6d` 提交信息；A6 日志 `dispatch/M4/A6/full-suite-post-register.txt:89` 同为 2035） | `Ran 2104 tests … OK`（165.8 s） |
| `output_sha256` | `8e79b0ff…` | `a6d7f5e0…`（**不同**） |

原因（**已复现并定位**，原始数据 `logs/c14-normalized-diff.txt`）：

1. **closure 的 hash 可复现**：`git clone` 到 M4 收口提交 `8b4ce6d`，在干净克隆里复跑，
   `Ran 2035 tests … OK`、exit 0，归一化 hash **逐字等于** closure 的 `8e79b0ff…` /
   content `a7c7311a…`。
2. **当前树是确定的**：同一命令连跑两次（2104 tests），归一化 hash **完全相同**
   （`a6d7f5e0…` / `573769d0…`，196.8 s / 199.0 s）。
3. **差异只有 3 行**：两边归一化输出只差 3 行，且都是“进度点串 + 固定消息”的行
   （`usage: {python} -m codist.drawing …`、`E_PROGRESS_MISSING …`、
   `reqdiscuss/ 下没有项目目录：nope`）。点串分别多 **26 / 23 / 20** 个点，合计 **+69**，
   正好等于 `16d479b` 新增的 69 条测试；消息尾巴逐字相同，**没有任何 finding 行差异**。

**判定**：差异由新增 69 条测试的进度点造成，不是结论变化；两次都是 exit 0 / `OK`，
判据用 exit，hash 差异只作“证据集已变”的指示。先前“新增反例打印导致”的说法**已撤回**
（那行 finding 在收口日志里本来就有，codex 第 1 轮指出的正确）。

> 复现的环境与前后状态单独记录在 `logs/c14-repro-env.txt`：`8b4ce6d` 干净克隆（跑前跑后
> `git status` 均空）、Python 3.12.9、`PYTHONPATH=<克隆>/src`、捕获写在克隆外。

> 注意批次：C-14 的复跑是 `20:09` 那一跑（165.8 s）；§5.2 的最终门禁在改完 TODO / REVIEW-DEBT 后
> 又跑了一次全量（`177.9 s`）。两处数字属于不同批次，不要混读。

### 5.2 第二轮门禁（改动 TODO / REVIEW-DEBT 之后）

| 命令 | exit | 摘要 | 日志 |
|---|---|---|---|
| `py -3 -m codist.review_debt check` | **0** | 16 条，未清 16 条 | `logs/final-check.log` |
| `py -3 -m codist.drawing check --stage full drawings/DRW-0014.md` | **0** | `pass` | `logs/final-check.log` |
| 13 张图 `--stage list` | **13/13 = 0** | 逐图 `pass` | `logs/gates.log` |
| `py -3 -m codist.sources check --prd prd/PRD-0001.md` | **0** | `codist：全部章节都有判定` | `logs/gates.log` |
| `py -3 -m unittest discover -s tests -t .` | **0** | `Ran 2104 tests … OK`（177.9 s；`note` 改动后又跑一次 193.2 s，见 `logs/full-suite-final3.log`） | `logs/full-suite-final.log` |
| `py -3 -m codist.ledger verify --full` | **0** | 链完整，174 条 | `logs/final-check.log` |
| `git status --porcelain` | — | 只有本轮允许的文件（§7） | `logs/final-check.log` |
| `git diff --stat drawings prd arch docs/plan.milestones.json` | — | 空 | `logs/final-check.log` |

### 5.3 复跑暴露的两条既有事实（不是本轮引入，未修）

1. `py -3 -m codist.prd check prd/PRD-0001.md` exit 0，但打印 **11 条 `E_AC_UNREACHABLE`**
   （`severity=warn`，指向 `tests.test_review_closure` 等尚不存在的模块）。这是 M1 起的既有告警集合，
   closure 只记退出码；T08/C-15 收据如实抄回输出首行。**建议**：下一轮单独清或降级，本轮不扩范围。
2. `plan --check` 一致（`docs\PROGRESS.md 与派生结果一致`）；`arch rebuild` 幂等无 diff。
   两条都证明 M4 收口后这些命令确实是只读的（与派工单 §0.4 的假设一致）。

### 5.4 需要督导裁决的一处

pre-M4 表第 221 行与第 107 行是同一 item；本轮只按授权改了正文第 107 行，表行仍写
「M4（需口径 + 检查器）」。**建议**：下一轮把 221 行也改“已关闭（A3）”，或明确它作为
pre-M4 历史快照保留。本轮不自裁。

## 6 codex 只读评审

- 任务书：`dispatch/M4/A5/codex-task.md`（自包含；第 2 轮起补了“外部并发写入”与 C-14 复现口径）。
- 输出：`dispatch/M4/A5/codex.md`（当前轮）+ 每轮存档 `codex-round<N>.md`。
- 轮次与处置：

| 轮 | 结论 | 主要问题 | 本轮处置 |
|---|---|---|---|
| 1 | `P0=0 P1=2 P2=2` REVISE | C-14 差异解释不成立；42 条日志缺逐条 `started_at`；批次混读；gates.log 中文损坏 | 复跑实验定位 C-14（§5.1）；日志补逐条时间；报告分批次；gates.log 以 UTF-8 重生成 |
| 2 | `P0=1 P1=1 P2=1` REVISE | 工作树多出外部文件 `dispatch/M4/session_send.py`；C-14 结论证据不足；T01 措辞不准 | 外部文件如实标注归属（§7，未删他人文件）；在 `8b4ce6d` 干净克隆复跑**逐字复现** closure hash 并给出逐行差异；T01 措辞改正 |
| 3 | `P0=0 P1=0 P2=1` **ACCEPT** | 仅 P2：`analyze_c14.py` 的差异行截断到 200 字符，看不出消息尾巴 | 已改为“点数 + 完整消息尾巴”（P2 修在 ACCEPT 之后，只动分析输出，不动结论） |
| 4 | `P0=1 P1=0 P2=0` REVISE | `REVIEW-DEBT.json` 的 `note` 末句改动超出任务书 §2.3.4 授权 | 该改动来自督导 `fix-round2.md` 第 5 行；已在任务书 §2.3.4 写明授权来源，保留 `note` 改动，重跑 |
| 5 | `P0=0 P1=0 P2=0` **ACCEPT** | 无 | — |
| 6 | `P0=0 P1=0 P2=1` **ACCEPT** | P2：`logs/c14-repro-env.txt` 的耗时写成 189.436 s，原始捕获是 198.241 s | 已按原始捕获改正（只改这一个数字；判定门槛 P0/P1 已为 0，未再起轮） |

## 7 边界与明确未做

- 未提交 Git、未写真实账本（仍 174）、未改已注册产物（`drawings/**`、`prd/**`、`arch/**`、
  `docs/plan.milestones.json`、`reviews/*.placeholder.json`）。
- 未改图纸、未重收口、未写 `milestone.closed`、未补正式评审（归 M5）。
- 未动 A3 的 `drawings/RUN-DEBT.json` 与 `src/codist/**`。
- 未顺带清 TODO 里其它 M4 到期条目。
- **外部并发写入（不是 A5b 产物）**：`dispatch/M4/session_send.py`（督导的会话发送工具，
  自述 “Supervisor-only”，mtime `2026-11-06 20:26:11`；**已由督导在 `fix-round2.md` 说明并移出工作树**）、
  `dispatch/M4/A5/fix-round1.md`（督导转达 codex 第 1 轮意见）与 `dispatch/M4/A5/fix-round2.md`
  （督导补充第 2 轮处置与 note 要求）。A5b 未创建、未修改、也不删除别人的文件
  （AGENTS.md：不得覆盖他人改动）。
- `git status --porcelain` 的 A5b 文件：
  `?? dispatch/DRW-0014/T01…T08/`（8 份 receipt.md）、`?? dispatch/M4/A5/`（脚本、日志、任务书、报告）、
  ` M reviews/REVIEW-DEBT.json`、` M docs/TODO.md`。
