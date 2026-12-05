# A8 施工报告（给督导）

状态：**施工完成**。codex 3 轮：round1 `P0=2` → round2 `P0=1` → round3
`P0=0 / P1=0 / P2=1 ACCEPT`；两轮 P0 都已修完并复验。`DONE.md` 已写。

## 0 一句话

A8 交付了一件可复跑、可逐条核对的机器收据：**五阶段 25 条门禁本次全 exit 0**，
REQ 101 / AC 125 的覆盖数字由脚本从 PRD、13 张已注册图纸与计划文件现算，
收口摘要对到账本 **seq175**；本轮 **0 账本事件、0 提交、已注册产物 0 diff**。

## 1 开工实测 vs 派工

| 项 | 派工期望 | 本次实测 | 说明 |
|---|---|---|---|
| HEAD | `08de323` | **`12d18e1`** | 派工后多了一次“A8 任务书”提交，只加 `dispatch/M4/A8/prompt.md` 与 `dispatch/M4/dispatch.md` 一段；代码/产物未动 |
| 账本 | 175 | **175**（max seq 175） | 收口事件是 seq175 `milestone.closed` |
| 全量测试 | 2147 | **2147 tests OK**（162.6s） | 见 `logs/full-tests.txt` |
| 工作树 | 空 | **空** | 开工时 `git status --porcelain` 为 0 项 |

HEAD 与派工写的 `08de323` 不同是**预期内的任务书提交**，不是他人改动：
`git show --stat 12d18e1` 只列 `dispatch/M4/A8/prompt.md` 与 `dispatch/M4/dispatch.md`。

## 2 交付物

| # | 文件 | 说明 |
|---|---|---|
| 1 | `coverage_check.py` | 只读检查器：25 条门禁 + 覆盖计数 + 收口对账 + 只读自证；默认 exit 0 |
| 2 | `COVERAGE-RECEIPT.md` | 结论、五阶段表、覆盖数字、不覆盖清单、复跑、未验 |
| 3 | `coverage.json` + `logs/` | 结构化结果、`coverage.txt`、25 份门禁原始输出、跑前/跑后快照 |
| 4 | `codex-task.md` / `codex.md` / `codex-round<N>.md` | 自包含评审任务 + 轮次结论 |
| 5 | `report.md` / `DONE.md` | 本文件 + 收尾 |

## 3 逐条复跑

```powershell
cd F:\codist
$env:PYTHONPATH=(Resolve-Path .).Path + '\src'
py -3 dispatch/M4/A8/coverage_check.py          # 期望 exit 0，重写 coverage.json + logs/
py -3 dispatch/M4/A8/coverage_check.py --no-write   # 只打印，不落盘
```

| # | 验收 | 命令 | 期望 | 本次 |
|---|---|---|---|---|
| 1 | 检查器只读且 exit 0 | `py -3 dispatch/M4/A8/coverage_check.py` | 0 | **0** |
| 2 | `coverage.json` 可重复生成 | 连跑两次比较 | 仅 `generated_at` 不同 | **仅时间戳不同** |
| 3 | 五阶段门禁 | `coverage.json.gates` / `logs/gate-*.txt` | 25/25 exit 0 | **25/25** |
| 4 | 覆盖数字 | `coverage.json.coverage` | covered+uncovered=total | **101=85+16；125=101+24** |
| 5 | 未覆盖分组 | `coverage.json.coverage.req.uncovered_by_milestone` | 全在 M5/M6 | **M5 11 / M6 5；AC M5 16 / M6 8** |
| 6 | 收口对账 | `coverage.json.closure` | seq175 摘要一致 | **一致（含重算）** |
| 7 | 只读 | `coverage.json.read_only` + `git status` | 账本 175、无 diff | **175→175；A8 外无 diff** |
| 8 | codex | `codex.md` | P0=0/P1=0 | **见 §8** |

## 4 关键数字（脚本现算）

- PRD rev19：**101 REQ / 125 AC**。
- 13 张已注册图纸（registry 去重 id）：认领 **85 REQ / 101 AC**。
- 未覆盖：**16 REQ**（M5 11、M6 5）、**24 AC**（M5 16、M6 8）；M1–M4 覆盖率 100%。
- 账本：**175** 事件；`prd.registered 19 / arch.registered 2 / milestones.confirmed 21 /
  drawing.validated 95 / milestone.closed 12`。
- 收口：`docs/closure/M4.json` `ledger_seq=175`、`evidence_digest=837da70d…`、
  `content_digest=68644a96…`，59 条 evidence 重算一致。
- 评审：placeholder **4**、`REVIEW-DEBT.json` **16** 条（未清 16）——不是已评审。

## 5 只读证明（脚本自证 + 可手工复核）

- 受保护路径（`prd/ drawings/ arch/ reviews/ docs/plan.milestones.json docs/closure/ ledger/`）
  **180 个文件**，跑前跑后聚合 sha256 相同；写完日志后再取第三份快照
  （`read_only.after_write`）也相同；
- 账本事件 **175 → 175**，max seq 175；
- `git status --porcelain -- <受保护路径>` 跑前跑后均为空；
- `git status --porcelain -- . ':(exclude)dispatch/M4/A8'` 跑前跑后一致（均为空）；
- **未提交**：HEAD 仍是 `12d18e1`，`git diff` 为空。

## 6 覆盖口径（三种分开写）

- **能力覆盖**（本轮证明）：每阶段有入口命令、离线测试、账本事件/机器产物。
- **需求覆盖**（本轮只计数）：REQ 是否被某张**已注册图纸**认领；未认领的按计划里程碑列出，
  M5/M6 算“计划中”，不算缺口。
- **评审覆盖**（本轮明说不做）：只有 placeholder / 债务，**不是已评审**；M5 才做。

## 7 偏离 / 未验 / 风险

1. **HEAD** 比派工基线多一次任务书提交（见 §1），已解释。
2. **默认没重跑** `closure check --milestone M4`（约 4 分钟）：只做投影 ↔ 账本对账 + 摘要重算；
   `--with-closure` 可重跑。复核者若要求“本轮真跑过 closure”，需加该开关。
3. `drawing check --stage full` 会要求签名并写产物/账本，本轮**不跑**；用
   `--stage list` + `registry rebuild --check` 代替（后者 95 条 0 diff）。
4. 图纸自检有 3 条存量 `RUN-DEBT` advisory（DRW-0005 ×2、DRW-0007 ×1，target M5），
   exit 0，不改图。
5. `prd check` 有 11 条 `E_AC_UNREACHABLE` **warn**，全部指向 M5/M6 未实现模块；exit 0。
6. **一次性 `--with-closure` 验证（重要发现，不在默认判定里）**：
   `closure check --milestone M4` 本身 **exit 0 / gaps 0**（12 REQ / 17 AC / 42 条任务证据），
   但新算 `evidence_digest=b5e51ec8…`、`content_digest=d34f5447…`，与 seq175 的
   `837da70d…` / `68644a96…` **不一致**。最可能是 A7 在 M4 收口后新增 43 条测试
   （2104→2147）改变了 `unittest discover` 的证据输出；按“事件是历史事实、不改写”的规则，
   seq175 未动。**重收口需要写 seq176，超出 A8 只读边界**，留给督导/M5 决定。
   默认收据的“收口对账”仍成立：`docs/closure/M4.json` 与 seq175 事件一致（含摘要重算）。
   注意：`coverage_check.py --with-closure` 会把这种漂移判为 FAIL 并退 3（这是刻意的
   “closure 是否仍新鲜”检查）；**默认命令** `coverage_check.py` 仍退 0。
   证据：`logs/closure-optional-check.txt`。

## 8 codex 评审

- **round 1**（`codex-round1.md`）：`P0=2 / P1=0 / P2=0 REJECT`。
  - P0-1 输出参数可越界写账本/已注册产物 → 已修：`--json/--logs` 必须解析到
    `dispatch/M4/A8/` 内（挡 `..`、符号链接、硬链接），越界在**运行前** exit 3。
  - P0-2 `plan --check` 以 `O_RDWR` 打开 `ledger/.lock`，只读沙箱里失败 → 已修：
    保留原始 exit/输出，用同一 `derive/render` 的**无锁只读等价**检查回退并记
    `degraded`；本轮交付的运行在可写工作区，原生 exit 0、未触发回退。
- **round 2**（`codex-round2.md`）：`P0=1 / P1=0 / P2=0 REJECT`。
  - P0 日志子文件仍可通过符号链接/硬链接逃逸 → 已修：写入前**枚举全部输出文件**
    （`coverage.json`、`gate-*.txt`、`snapshot-*.json`、`coverage.txt` 等）逐个做真实路径
    与硬链接校验；统一写入改为“同目录临时文件 + `os.replace`”，只替换目录项、不沿链接写；
    另加“写完日志后再取第三份受保护路径快照”（`read_only.after_write`）作为落盘后证明。
- **round 3**（`codex-round3.md`）：`P0=0 / P1=0 / P2=1 ACCEPT`。
  - 结论：覆盖数字、25 条门禁、收口对账、只读边界全部复核通过；两轮 P0 修完并复验
    （输出越界实跑 exit 3；`plan --check` 原始 exit 1 + 无锁等价回退；日志子文件链接在
    门禁启动前拒绝）。
  - 残余 **P2（非阻塞）**：第三份受保护快照（`read_only.after_write`）在两个结果 JSON 与
    `coverage.txt` 写入之前取得；已有“全部输出文件路径/硬链接校验 + 原子替换”，
    codex 未发现实际越界。为保持“评审过的字节 = 交付的字节”，本轮不再改代码；
    后续若要 P2=0，可在全部输出写完后加一次受保护摘要复核并以 3 退出。

## 9 交付边界

- 未改 `prd/**`、`drawings/**`、`arch/**`、`docs/plan.milestones.json`、`reviews/**`、`docs/closure/**`；
- 未写真实账本（保持 175）、未提交 Git；
- 只新增/写 `dispatch/M4/A8/**`。
