# C3C：DRW-0014 rev3 返工 —— 逐条修 C3B 复评的 11 条（R01–R11）

你是施工 worker，走 codex 通道。仓库根 `<repo>`（当前工作目录），Python 用 `python`（不是 `py`），
模块入口 `python -m codist.<模块>`，`PYTHONPATH=src` 环境已具备；若没有，自己设。
stderr 的 codex/pwsh 噪音可以忽略，判断以退出码与证据文件为准。

## 背景

- `DRW-0014` rev2（`codist/drawing@7`，M4）已注册（账本 **seq274**，`drawing_hash=fa9746bd…`）。
- 它的评审记录当时只有一轮 codex、正文 48 字节、`conclusion=pass`。监督方另起独立复评（`dispatch/C3B/review-r1.md`）
  得到 **fail：1 P0 + 9 P1 + 1 P2**，结论是「注册哈希正确，但原评审的 pass 不成立」。
- 操作员已授权重开：账本 **seq277** 已写 `operator.override`（`scope={drawing_id:"DRW-0014", revision:3}`，
  `capability_ref=operator@2026-11-18T14:55+08:00:C3B-rework-DRW-0014#milestone-override`）。
- 你的任务：出 **rev3**，把 11 条逐条修到可核验，不许用 prose 代替判据。

必读（按顺序）：

| 文件 | 为什么读 |
|---|---|
| `dispatch/C3B/review-r1.md` | 11 条原文（含 path:line 与「怎么修」），这是本轮唯一的需求来源 |
| `reviews/DRW-0014.rev2.review.json` | 已据实改写为 fail + 11 条 findings，字段口径与你一致 |
| `drawings/DRW-0014.md` | 当前 rev2 全文（3574 行，机器块是 JSON，正文是 prose） |
| `dispatch/A1-DRW-0014/` | rev2 的全部证据与脚本：`run/build_rev2.py`、`run/run_steps.py`、`run/run_negatives.py`、`run/write_dryrun.py`、`run/write_review_record.py`、`receipt.md`、`run/dryrun/`、`run/negatives/` |
| `docs/DISPATCH-TEMPLATE.md` §「codex 通道」 | 通道事实（不能自评审、`python` vs `py`、不跑全量） |
| `src/codist/drawing_checks.py`、`drawing.py`、`ownership.py` | `@7` 形状、steps/wiring/negative/entrypoint/ownership 的机器判据 |

## 目标产物

1. `drawings/DRW-0014.md` —— 改写为 **rev3**（`codist/drawing@7`），机器块 `revision: 3`。
   - 先备份 rev2 原文到 `dispatch/A1-DRW-0014-rev3/DRW-0014.rev2.md`（不改动它）。
   - prose 里所有「rev2」自称改「rev3」；增一节「rev3 相对 rev2 改了什么」，逐条对应 R01–R11。
2. `dispatch/A1-DRW-0014-rev3/` —— 本轮证据根：
   - `run/build_rev3.py`（可由 `build_rev2.py` 复制后改）、`run/run_steps.py`、`run/run_negatives.py`、`run/write_dryrun.py`
   - `run/dryrun/summary.json` + `run/dryrun/<step-id>.out`（每条 step 的真实命令、退出码、关键输出）
   - `run/negatives/summary.json` + `run/negatives/<W-xx>.out`
   - 新增/改动的测试文件（见 R02/R03/R04/R10）；测试属代码，允许改
   - `receipt.md`：R01–R11 逐条表（位置 / 改法 / 证据文件 / 结论），并列出未验项与原因
   - `report.md`：`STATUS: done` 或 `STATUS: blocked` + 结论摘要
   - `blocked.md`（仅当有需要操作员裁决的项）

## 硬规矩

1. **不许跑全量测试套件**（`python -m unittest discover` 会挂死/超时）。只跑你改动的目标模块。
2. **不许注册**：不执行 `drawing check --stage full`；不写 `ledger/`；不 `plan --write`。
3. **不许动**：`prd/`、`arch/`、`reviews/`、其它 `drawings/`、`docs/PROGRESS.md`、`ledger/`、`reqdiscuss/`、
   `dispatch/DRW-0019/`（别人的未跟踪工作）。
4. **不许执行任何 Git 写命令**（`add/commit/checkout/reset/clean/stash`）；只读 `git show/diff/log` 可以。
5. **不许自己起 codex 评审**（嵌套 codex 会失败：`failed to initialize in-process app-server client: 拒绝访问`）。
   评审由监督方另起。
6. **判据必须真跑**：每条证据文件要有真实命令、真实退出码、关键输出行。
   - 声明的拒绝码必须**在输出里实际出现**；出现不了就改实现或改判据，不许把码抄进汇总冒充（R08 就是这么翻的）。
   - 不许用夹具/单测**冒充**真实根命令的等价替换；夹具是补充证据。
   - 真实根当前本来就红的门（例如 `claims check --strict` 现为 exit 2，REQ-140…152 的既有漂移），
     判据改成「退出码 + 错误码集合精确等于落盘基线快照」，并在 receipt 注明这是既有漂移、不是本轮引入。
7. **不许削弱既有断言**：改测试只能为了落地更严的判据（先证明旧断言与 AC/REQ 冲突），并在 receipt 写清理由。
8. 生产代码只在「判据要求的行为确实缺失」时改；改了什么、对应哪条 REQ/AC、为什么不能只改测试，写进 receipt。
   若某条要求改 PRD/ARCH 语义（而不是实现），**只写 `blocked.md` 提方案**，不要自己改 `prd/`/`arch/`。

## 逐条修复要求

### R01（P0）C-16 没经过影响面门

`X-16` 声称走到影响面门，`C-16` 实际要 `duplicate(no-op)`；`dispatch.py:509` 在重复分支直接返回，门在 524 行；
夹具 `.gitignore` 排除了使请求重复的 `ledger/`。

要求：把**首次请求**与**重复请求**拆成两个 step（或一个 step 两段证据）：
- 临时根里显式布置初态（`.gitignore` 不得排除影响重复判定的文件；用 `git init` 也不需要——直接把初态文件写进去）；
- 首次请求：断言走到 `impact_gate`（证据是 `E_IMPACT_HOLD` 或门放行后的 `dispatch.requested`），
- 重复请求：断言 `dispatch.requested` **不再新增**（数量与首次相同），且返回 `duplicate`。
- `X-16` 的措辞随之改成「首次走门、重复短路」，不许再声称重复请求验门。

### R02（P1，旧 F1）缺「回滚注册被拒」判据

AC-115 原文：「回滚写成新 revision + rollback_of；回滚到相同内容时旧 pin 不报 stale；**回滚缺签字或影响面即拒**」。
现在 `tests/test_arch_rollback.py:55` 在没有任何影响面记录时仍断言注册成功。

要求：
- 在 `arch_register` 的回滚路径（block 带 `rollback_of`）补真实门：缺影响面记录（按 REQ-97「缺记录按 major 处理」）
  → 拒绝注册，返回稳定拒绝码（复用既有码，如 `E_IMPACT_HOLD`；不要发明新码，除非码表里确实没有），
  且**不追加** `arch.registered` 事件。
- 测试分两支：缺记录 → 断言拒绝码 + 事件数不变；补一条合法影响面记录 → 断言注册成功、新 revision 带 `rollback_of`。
- 若你判断「只挡下游」才是 AC-115 的本意：不要静默缩窄，写 `blocked.md` 给操作员裁决，rev3 里保留现有判据并标注未决。
- 同步检查 `tests/` 里其它走回滚注册的用例是否需要补影响面记录（只补不删）。

### R03（P1，旧 F2）四类制品矩阵缺 PRD/ARCH

`tests/test_impact_matrix.py` 只验里程碑确认与图纸注册两个 hold 点；PRD、ARCH 注册入口没有在相同矩阵下复跑。

要求：在同一矩阵夹具（三档 × 四通道 + 无通道对照）里，分别调用**真实** PRD 注册入口与 **真实** ARCH 注册入口，
断言每格的放行/拒绝结果与对应注册事件；不要在断言里读 `POINTS` 常量代替真实调用。
`T07/C-02` 的两个注册测试模块要么接入矩阵各格状态，要么从覆盖声明里删掉。

### R04（P1，旧 F3）负例没走真实入口

`W-25/W-26` 正例仍是 `impact status`；`W-26` 负例直接查 hold；`W-41` 负例实际调用 `closure confirm`
（`tests/test_milestone_hold.py:110`）；`W-38/W-40` 的 `--bogus` 在参数解析阶段就返回。
（`W-25/W-39` 的派工单测确实经过 `dispatch.once`，保留。）

要求：`flow dispatch` 与 `closure check` 各用**合法 CLI 参数 + 实际受阻夹具**跑一次，断言
`E_IMPACT_HOLD` 且没有新增业务事件；`--bogus` 型负例不要用来证明「入口接线」，改挂到真实入口行为上，
或从 wiring 覆盖里删掉并说明。删掉后 wiring 数量变化要如实写进 prose。

### R05（P1，旧 F4）PRD rev33 固定版本断言没绑哈希

`T08/X-15` 点名 PRD rev33，`C-15` 只跑 `prd check prd/PRD-0001.md`，不比 revision 与 seq244 的哈希。

要求：C-15 改为对 `prd/PRD-0001.rev33.json` 核验 `revision==33` 且其文件哈希等于账本 seq244 的
`prd_hash`/`snapshot.sha256`（以实际字段名为准，先读 `prd.py`/`ledger_core.py` 确认）。若 seq244 没有可直接比的字段，
用「规范化后重算 == 账本记录值」的方式，并在 receipt 写清算法。

### R06（P1）`ledger#main` 属主声明不实

`main` 实现在 `src/codist/ledger.py:39`，D-02 是 `ledger_core.py`；有效移交指向 **DRW-0002/T09**（M1 已收口）。

要求：T07 只保留它**实际交付**的 `ledger_core` 能力；`ledger#main` 记作**外部消费**（用 `@7` 允许的字段表达；
先读 `ownership.py` 与 `drawing_checks.py` 的 ownership 规则，确认「消费」怎么表达才不报错、也不冒认属主）。
不许为了消 `E_OWNER_DUPLICATE` 而登记一条没有真实授权的移交。若 schema 无处表达消费，就在 steps 里用真实调用
证据 + prose 说明「由 DRW-0002/T09 交付、本图消费」，并在 receipt 说明为什么不能登记。

### R07（P1）收据以夹具替换真实根命令

`T03/C-04`、`T08/C-05` 把真实根 `plan --check` 换成夹具；`T08/C-08` 把真实根 `claims check --strict` 换成单测；
`C-14` 把全量发现换成 17 个模块。收据明确记录真实根当时存在 plan 过期、claims 漂移。

要求：恢复原判据（真实根命令）并**保留**新测试作为补充；真实根当前的红要如实标：
`plan --check` 现在 exit 0（可断言绿）；`claims check --strict` 现在 exit 2（既有漂移）→ 断言
「退出码 2 且错误码集合精确等于落盘基线 `run/claims-baseline.json`」，并把基线文件纳入证据。
`C-14` 恢复为全量 `findings`（若命令太慢，用 `--severity` 分档跑并合并，不许只跑 17 个模块）。
任何「本轮跑不了」的项：标为未验，写进 receipt 与 `report.md`，不许用等价替换蒙过去。

### R08（P1）声明的码没实际返回

`W-09` 声明 `E_USAGE`，`dispatch/A1-DRW-0014/run/negatives/W-09.out:2` 只有 exit 2 + argparse 文案；
`run_negatives.py:44` 从图纸抄码、末尾只比退出码。

要求：负例跑法改为**核对实际结构化码**——命令输出里必须出现该码字符串（或该命令的稳定结构化输出里有该码）；
单测型负例则绑定测试内对该码的断言。`run_negatives.py` 必须失败退出（非 0）当码没在输出里出现，
并在 `summary.json` 记 `observed_code`。逐条复核 41 条负例：**凡是码在输出里出现不了的，改负例或改判据**，
不许保留「抄码 + 只比退出码」。若某条确实无法观测到稳定码，就把该负例降级为「退出码判据」并写清理由（不许沉默）。

### R09（P1）负例指向的符号不是调用路径

`W-31` 指向 `ledger_core#verify_events`，真实路径是 `ledger.py:68` → `ledger_store.verify` → `verify_chain`；
`W-34` 用 drawing 测试证明 closure；`W-35` 声称 BOM 输入能证明 `plan` 内部派生，但 `plan.py:110` 在派生前就返回，
真实派生函数是 `plan_model.derive`。

要求：每条改挂**实际调用符号**；每条内部边选一个「能走到该调用、且移除该调用后结果会变」的输入。
`W-07/W-35` 共用一条命令的情况必须拆开，或删掉第二条声明并说明。

### R10（P1）索引一致性只证「可重建」

`arch_snapshot.py:225` 从事件与快照生成投影，`dry_run` 在 228 行返回，没有读现存 `arch/REGISTRY.json` 作比较。

要求：二选一并在 receipt 说明：
- 保留只读演练，但把派生投影与现存 `arch/REGISTRY.json` 做**结构化比较**（逐条 id/revision/hash 相等）；
- 或把断言明确缩为「可重建」，同时从 prose 里删掉「现存索引一致」的主张。

### R11（P2）确认早于最终干跑

`confirmation.at=2026-11-18T06:57:00+08:00`，最终干跑记录 mtime 是 `07:18:04`；`build_rev2.py:516` 把确认时间写成常量。

要求（顺序即判据）：
1. 先把 rev3 机器块与 prose 定稿（除 `confirmation.at` 外不再动）；
2. 跑完 **最终** 干跑，落盘 `run/dryrun/summary.json` 与各 step 证据；
3. 再把 md 的 `confirmation.at` 改成**真实签字时刻**（必须晚于最终干跑文件的 mtime），
   `capability_ref` = `operator@2026-11-18T14:55+08:00:C3B-rework-DRW-0014#milestone-override`，
   `confirmation.drawing_hash` = rev3 规范化重算值；
4. 写 `dispatch/A1-DRW-0014-rev3/confirm.md`：绑定 `md sha256` + `run/dryrun/summary.json` 的 sha256 + 签字时刻 +
   `confirmation.at`，并声明「最终干跑落盘后才签字」；
5. 不再改 md 的任何字节（改了就重来一遍 2–4）。
`build_rev3.py` 不许再把确认时间写成常量：从 `confirm.md` 读，或由参数注入。

## 证据协议

- 每个 step 的证据：`run/dryrun/<step-id>.out`，首行 `[cmd] <命令>`，随后是真实输出，末行 `[exit N]`。
- `run/dryrun/summary.json`：`{step_id: {cmd, exit, expect_exit, ok}}`，`ok` 由脚本算，不许手填。
- 负例：`run/negatives/<W-xx>.out` + `summary.json`（含 `declared_code`、`observed_code`、`exit`、`ok`）。
- 所有证据文件生成后不要再手改；改了要重跑。
- `receipt.md` 用一张表覆盖 R01–R11：`| id | 图纸位置 | 改法 | 证据 | 结论 |`；结论只允许 `修好 / 未验 / 需裁决`。
- `report.md` 结尾给出：`drawing check --stage list` 的退出码、目标测试模块的退出码、`run/negatives/summary.json` 的
  失败条数（应为 0）、以及你改动过的全部文件清单。

## 自检（必须都跑，退出码写进 report.md）

```bash
python -m codist.drawing check --stage list drawings/DRW-0014.md   # 必须 0（不注册）
python -m unittest tests.test_arch_rollback tests.test_impact_matrix tests.test_milestone_hold   # 你改的模块
python -m unittest tests.test_drawing_schema tests.test_ownership   # 形状/属主回归（若你改了这两处判据）
python run_steps.py            # 干跑全部 step
python run_negatives.py        # 全部负例，必须 0 失败
```

（`run_steps.py`/`run_negatives.py` 用你放在 `dispatch/A1-DRW-0014-rev3/run/` 的版本，路径自适应。）

## 卡住时

- 单条修不动、且需要改 PRD/ARCH 语义或超出本图写权：在 `blocked.md` 写「卡在哪个对象哪条规则 + 两个可行方案」，
  其余条目照常完成，`report.md` 用 `STATUS: blocked`。
- 不许为了变绿而删判据、放宽断言、把 red 改成 green、或把未验写成已验。
