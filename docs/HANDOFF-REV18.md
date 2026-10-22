# 交给下一个会话：按 DRW-0001 rev18 派 T01

> 写作时间：2026-10-22 23:40（Asia/Shanghai）
> 上一会话的上下文已经很长，所以在这里做一次交接。**你只需要读这一份 + 三份机器文件**，不需要翻历史。
> 本文件描述的是**当前已注册的事实**，不是计划。凡与本文冲突的文件（旧派工包、旧修订）都以本文列出的哈希为准。

---

## 1. 一句话

图纸 **DRW-0001 rev18** 已经定稿并注册，两路独立评审（codex + 独立子代理）都判过"能派 T01"。
你的任务：**按 rev18 给 T01 派工**，产出 `dispatch/DRW-0001/T01/r3/`（`prompt.md` + `README.md`），在隔离副本上真跑一个 worker，然后逐条复核、写 `worker.md`。

**不要再改图纸。** rev18 是唯一图纸。除非 worker 报出"合同自相矛盾/跑不起来"级别的缺口，否则本轮只派工、不修订。

---

## 2. 现在的状态（都是可核的）

| 对象 | 值 |
|---|---|
| PRD | `prd/PRD-0001.md` **rev6**，hash `4e3a6f6e9c64eab0a3d27ed87960de18c795ef328627d44f80e00053dffe9c85`，账本 seq 25 |
| 里程碑 | `docs/MILESTONES.draft.md` → `docs/plan.milestones.json`，6 个里程碑 53 条需求（M1 = 28 条），账本 seq 26 |
| 图纸 | `drawings/DRW-0001.md` **rev18**，hash `61b0b084dc25dd0788065cc2eb46409f6ae882f4f4759ac5ef2b5c92f42ea74f`，账本 seq 31 |
| 图纸 JSON | `drawings/DRW-0001.rev18.json`；`drawings/REGISTRY.json` 里 rev1–rev18 全在 |
| 当前任务 | `T01`（`docs/PROGRESS.md` 派生） |
| 测试 | **245 条通过** |
| `prd check` | 退出 0，17 条 `E_AC_UNREACHABLE`（全是"实现还没写"的 AC，含 AC-63/AC-67 自己的收据） |
| 其它门禁 | `sources check` / `milestones check` / `plan --check` 全绿；工作树干净，无未提交改动 |

图纸结构：5 个任务 —— `T01` 建跨段读取面与切段（入口）→ `T02` 冷启动恢复、`T04` 派生视图迁移、`T05` 越界判定并行 → `T03` 收口。
**只派 T01。** T02/T05/T03 都有各自的待修项（见 §6），不要顺手带上。

---

## 3. 环境（照抄，别猜）

```
解释器      E:\python\python.exe          （3.12，只装标准库依赖）
仓库        F:\codist
每次开新 shell 先设：
  $env:PYTHONPATH="F:\codist\src"
  $env:PYTHONIOENCODING='utf-8'
命令入口一律 {python} -m codist.<模块>（REQ-05）
```

常用命令：

```
-m codist.drawing check drawings/DRW-0001.md     # 改了图纸才需要；正常应 pass
-m codist.prd check prd/PRD-0001.md              # 退出 0 + 17 条 warning
-m codist.prd register prd/PRD-0001.md
-m codist.sources check --prd prd/PRD-0001.md
-m codist.milestones check docs/MILESTONES.draft.md
-m codist.plan --check / --write                 # PROGRESS.md 是派生物
-m unittest discover -s tests -t .               # 245
```

---

## 4. T01 的合同（rev18 原样，派工时抄进 prompt）

- **scope**：`REQ-01`、`REQ-04`、`REQ-47`、`REQ-50`；`AC-01`、`AC-06`、`AC-63`、`AC-66`。
- **前置**：`prd_registered(PRD-0001,6)`。
- **模块**（`architecture.modules` 里归它交付的）：`ledger_core`（domain，纯函数）、`ledger_store`（io）、`ledger`（cli，只做 argparse 与退出码，**不重导出**）、`ledger_codes`（domain，码表）。
- **入口**：`EP-01 rotate --force`、`EP-02 verify --full`；接线 `W-01…W-05`。
- **步骤共 12 条**：`C-00` 落基线 → `C-01` 红测 → `C-02` 实现 → `C-03` 转绿 → `C-04` 水线 → `C-05` 全量校验 → `C-06` 篡改夹具 → `C-07` 分层与读取面 → `C-08` 全量回归 → `C-09`/`C-10` 用法错误 → `C-11` 对基线。
- **交付物 D-01…D-13**：读取面、rotate、HEAD、水线、verify、ledger.py、三个夹具目录、test_layers、test_ledger_read、拒绝码表、两份测试、`tests/baseline-ids.txt`、`tests/test_baseline_gate.py`。
- **`declarations.import_only`（7 个文件，只许改 import 行、且必须是完整单行）**：
  `src/codist/drawing.py`、`src/codist/milestones.py`、`src/codist/prd.py`、`src/codist/prd_consistency.py`、`tests/test_drawing_contract.py`、`tests/test_prd_checks.py`、`tests/test_prd_register.py`
  第 8 个 `tests/test_ledger.py` 还要迁 HEAD 断言，靠"测试文件随模块属主"（REQ-51 rev6）算已声明。
- **`must_not`（5 条，别让 worker 越线）**：不改归档段；不用时间/绝对路径定段号；写后超 100% 不截断不回滚；不改 `plan_model.py`（归 T04）；`ledger.py` 不重导出、不被任何模块 import，且 `ledger_core` 不依赖 `ledger_store`/`ledger`。

合同里最容易误读的三处，已写进图纸，派工时再强调一次：

1. `HEAD.segment` 是**链尾所在段**、相对 `ledger/`（`current.jsonl` 或 `archive/segment-000001.jsonl`），`rotate` 会改它——不是 `current`、也不是目录名。
2. `rotate --force`：空 current → 0（幂等、不动 HEAD）；**`ledger/` 不存在或 `current.jsonl` 缺失 → 2**（`E_LEDGER_MISSING`，不造空段）。空 current 与缺 current 是两件事。
3. `recover`（T02 的活，但别让 T01 顺手改）：先验链，再判 HEAD 首尾，`first_seq`/`last_seq` 任一侧与链对不上就 **2**，只有同 seq hash 不一致才写 `system.recovered`。

---

## 5. 派工怎么做（沿用本项目已有的形态）

一次派工 = 一个目录 `dispatch/DRW-0001/T01/r3/`：

| 文件 | 内容 |
|---|---|
| `prompt.md` | 给 worker 的完整提示：任务号与图纸版本、权威文件、纪律（不得改 `drawings/`/`prd/`、不自己裁量停不停、遇缺口只 `propose`）、按 `steps` 顺序真跑并记真实退出码、最后回执格式 |
| `README.md` | 干跑记录：时间、执行器命令、隔离副本路径、图纸版本与 hash、结论、**独立复核表**（不信回执，逐条重跑） |
| `worker.md` | worker 自己的回执（它写） |

worker 的执行方式（上一轮验证过能用）：

```
隔离副本：把 F:\codist 复制到 F:\codist-dryrun3\T01（不带 .git）
执行器：  codex exec --sandbox workspace-write --skip-git-repo-check -C <副本> -o <回执> "<prompt>"
```

**复核必须自己跑**，不要拿 worker 的回执当证据：

```
在副本里：$env:PYTHONPATH="<副本>\src"; E:\python\python.exe -m unittest discover -s tests -t .
         E:\python\python.exe -m codist.ledger rotate --force --root tests/fixtures/replay
         E:\python\python.exe -m codist.ledger verify --full --root tests/fixtures/replay
         以及每条 steps.run.cmd 的退出码
```

派工完成后，把 T01 的结论回写进账本的方式目前还没有工具（`codist.dispatch` 不存在），所以本轮收口靠 `README.md` + 评审，别自己发明事件类型。

---

## 6. 已知缺口（**别在本轮修**，写进派工后的下一个 tick）

| 对象 | 待修 |
|---|---|
| T02 | `D-02`/`D-03` 动的是 T01 的符号（`allowed_roles`、`verify`），属主边界要重划一次；`D-03` 没有 `expected`。T02 派工前必修 |
| T05 | 规则②（wiring 一侧）没有测试；正例是静态夹具，`depends_on: T01` 只是流程依赖不是实现前提 |
| T03 | `D-01` 说在临时副本上跑，`C-01`/`C-04` 却直指仓库里的 `tests/fixtures/…` |
| X-05 | "删一条 / 改名不登记必须退出 1"目前靠 `D-13` 的负例自测 + 评审兜底，没有独立步骤执行 |
| 全图 | `dispatch/DRW-0001/T01/`（含 `r2/`、`review/`、`cli.log`）是 **rev4–rev10 时代的废稿**，别复用、别引用；新包放 `r3/` |

---

## 7. 上一会话踩过的坑（照做能省一天）

1. **签名时间戳必须在内容定稿之后**。`drawing_hash` 不覆盖 `confirmation`，所以 rev11–rev13 改稿只换了哈希、`at` 一直没动，校验器照样 pass —— 签名是假的。rev14 起每改一稿重新盖章。
2. **数量下限不算收据**。"N ≥ 241"挡不住"删 4 条加 4 条"，所以才有 `baseline-ids.txt` + `test_baseline_gate.py`。任何"用计数证明没丢东西"的断言都要怀疑。
3. **校验器只查它认识的形状**：`{python} tests/x.py` 违反 REQ-05 却没人报；`confirmation.at` 是字符串就行。**pass ≠ 合规**，评审要对着 PRD 读。
4. **写测试先想"这个测试会不会骗我"**。上一轮我修了 `unittest` 多目标漏检，顺手写的测试因为报错消息里拼了整条命令而假绿，被 codex 用反例戳破。现在 `tests/test_prd_consistency.py` 里的断言都点名到"被检查的那一个"，可用变异脚本自证。

---

## 8. 评审三通道（要用就用）

```
codex:    codex exec --sandbox read-only --skip-git-repo-check -C F:\codist -o <out.md> $prompt
子代理:   直接用 subagent 工具，给一段自包含的评审说明（这条通道这轮表现最好）
claude:   Get-Content -Raw <prompt> | claude -p --allowedTools "Read,Grep,Glob" --output-format text
          ⚠ 这一路本轮两次都是 30 分钟零输出，最后被杀。不要把它当必经通道。
```

评审提示要写清：**能派/不能派**二选一 + 表格（位置 / 现象 / 依据 / 建议 / 阻断与否），并明确"只报真正的问题，不要凑数"。

---

## 9. 规矩（本项目 AGENTS.md 的摘要，派工前读一遍）

- 一个事实一个权威：`current_task` 只有 supervisor 能写，图纸 json 只有校验器能写，状态只从事件流水派生。
- worker 只申请、不自裁；遇到缺口只 `propose(repair | fix-only | continue)` + 证据。
- 本仓库只放工具与它的账本、图纸、评审记录；**局部提交，不 push**。
- 结论先行；表格优先；操作员在手机上看。

---

## 10. 第一个动作

1. 核一遍 §2 的四条哈希（`git log --oneline -1`、`drawings/REGISTRY.json`、`ledger/current.jsonl` 末条）。
2. 在隔离副本上生成 `dispatch/DRW-0001/T01/r3/prompt.md`（内容 = §4 + §5 的纪律与回执格式）。
3. 跑 worker → 自己复核 → 写 `README.md` + `worker.md`。
4. 有阻断就停下来报，没有就把 T01 的结论交回操作员。
