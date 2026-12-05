# 派工：出第三张图 DRW-0050（M10A：仪式命令化，REQ-193 ↔ AC-219）

你是本班施工 worker。模型 codex `gpt-6.2-sol`，effort high，工作区 `F:\codist`。

## 本班职责

产出 **DRW-0050 的候选正本与候选 JSON**，让 `codist.drawing check --stage list` 全绿，然后交回执。
**本任务只出图，不写生产代码**：不实现任何命令，不写测试，不改 `src/`、`tests/`。

## 边界（违反即整轮作废）

1. 只许新建/修改：`dispatch/DRW-0050/**`、`run/m11/**`（你写的生成脚本）、`drawings/DRW-0050.rev1.json`。
2. 禁止修改：`src/**`、`tests/**`、`ledger/**`、`arch/**`、`prd/**`、`drawings/` 下任何**已存在**的文件、`docs/**`、`.codist/**`、`reviews/**`、Git 写操作。
3. 禁止写账本：只准跑 `codist.drawing check --stage list`；**不许**跑 `--stage full`、`codist.closure`、登记脚本（登记是督导的活）。
4. 不把机器路径、盘符、凭据写进产物。
5. 不许自己造事件类型、不许改 AC/REQ 的 id 或 case 名。

## 范围（唯一）

`prd/PRD-0001.md`（或其 rev51 JSON）里的 **REQ-193** 与 **AC-219**，一字不多一字不少。
AC-219 的五个 case 命令（`{python}` 占位，逐字照抄）：

```
c1 {python} -m unittest tests.test_m10_rituals.Rituals.test_amend_apply
c2 {python} -m unittest tests.test_m10_rituals.Rituals.test_future_event_rejected
c3 {python} -m unittest tests.test_m10_rituals.Rituals.test_rebind_three_classes
c4 {python} -m unittest tests.test_m10_rituals.Rituals.test_check_no_side_effect
c5 {python} -m unittest tests.test_m10_rituals.Rituals.test_bounded_channel_startup_transient_retries
```

5 个名字必须**逐字**出现在某个 step 的 `expect` 里，一个不漏、不改名、不多造。测试模块 `tests/test_m10_rituals.py`、类 `Rituals`，5 个方法就是这 5 个名字（同一个类里），由本图的用例任务创建。

## 背景（先读，别猜）

1. `drawings/DRW-0049.md`（rev14）——**格式样板**：`>` 引言 → 散文小节 → 一个 ```codist-drawing 围栏 JSON（`codist/drawing@7`）→ 尾部散文。字段照它写，别自创。
2. `run/m11/build_drw0049.py`（若不在就找 `run/m10/build_drw0048.py`）——**生成器样板**：用 Python 字典渲染 md + json，改一点跑一次，别手写千行 JSON。
3. `src/codist/drawing.py` —— 校验器即规格。**所有硬门以它为准**，不要凭样板图猜。
4. `arch/ARCH-0001.md`（现 **rev56**）——查模块 id、层（`layer`）、层间边、`existing`/`planned` 状态。本图新增的模块必须落在**既有层**里（不许改层白名单、不许新增层）。
5. 现状事实（我实测过，别重复"发现"）：
   - `codist.drawing amend` **没有** `--apply`（`--help` 只有 `--reason/--of/--json/--ack-drop-accepted/--now/--root/--strict`）；
   - `rebind` 在 `src/` 与 `scripts/` 里**完全不存在**，要从零设计；
   - `scripts/dispatch_session.py wait` 已有 `--timeout` 默认 7200；
   - `E_LEDGER_BUSY` 已登记为可重试退出码 4；
   - `channel_adapter.py` 已改过 67 行（`agy` 通道），`channel_startup_transient` **尚不存在**。
6. 行数硬约束（R1 棘轮，实测值，不许超）：
   - **不许碰**：`ledger_core` 1070（额度 1070 已满）、`ledger_shapes` 580（额度 580 已满）、`supervisor.py` 400（已到 400 上限）。
   - 未进基线、上限 400 的文件：`arch` 169、`arch_headroom` 191、`ratchet_inputs` 327、`supervisor_queue` 367、`supervisor_wake` 398（只剩 2 行）、`clock` 19。
   - 已在棘轮基线、当前额度 +200 的文件：`channel_adapter` 450、`drawing` 1650、`worker` 457、`ledger_store` 410、`doctor` 1380。
   - 判据：每个被写模块**预计变化后的行数**要写进图里；能不长为最好（优先新模块）。新模块 ≤400 行、必须声明既有层与 component，并走 `planned → existing`。**不要在图里替督导审批额度**，只写事实与预计行数。

## 已经由督导定死的方向（可以细化，不许推翻）

1. **c1 `amend --apply`**：`amend` 注册候选后，`--apply` 负责把候选正本搬进 `drawings/<ID>.md` 并补 `task.activated` + `drawing.activated` 两条事件（`--at` 取当前时刻，**不许写未来**）。这两条事件的能力表只给 `supervisor` —— 所以 `--apply` 的实现必须**显式以 supervisor 身份写入并由 CLI 自证"这是督导在跑"**（例如要求 `--apply --as supervisor --capability-ref <ref>`，缺任一项明拒）。**不许**放宽能力表、不许给 worker 加写权。图里要写清这条判据。
2. **c2 未来 `--at` 容差**：账本接收"**数秒**内"的未来时刻（给出明确常数，例如 5 秒），超出即拒；边界两侧都要有断言（容差内接受、容差外拒绝、报告里写清用的是哪个常数与哪个时钟）。
3. **c3 `rebind`**：`--dry-run` 输出**三类**判定（机械重算类 / 需重跑类 / 判不了类），`--apply` **只**处理机械重算类；需重跑类只列豁免待办、**不落事件、不改存量**；判不了的交操作员。图里要钉死三类各自的定义与判据来源（不许"看情况"）。
4. **c4 `drawing check` 只读**：check 路径**不产生任何账本事件、不写 registry、不动 `drawings/` 正本**（现状若已在写，必须在图里改成"只读 + 明确 fix 文案"）；`wait` 缺 timeout 时明拒或采用有界默认（现状有默认 7200，图里要写"默认值算有界默认"并给出断言口径）。
5. **c5 `channel_startup_transient`**：`agy` 启动自检 EOF 归这一类，**2–3 次有界重试**（钉死次数与间隔），**不按派工间隔退避**；`E_LEDGER_BUSY` 独立有界重试；`supervisor run` 启动时归档遗留唤醒包（搬到 `run/supervisor/wake_packet.handled-<时间戳>.json`），归档后新督导不会把它当成"已唤醒"。

## 任务切分（照这个来；可微调名字，不许合并成一坨）

- **T01 容差**：`--at` 未来容差（含常数与边界断言口径）。
- **T02 `amend --apply`**：搬正本 + 两条激活 + supervisor 自证。
- **T03 `rebind`**：三类判定 + `--dry-run/--apply` 分界。
- **T04 只读与有界**：`drawing check` 只读、`wait` 有界默认、`E_LEDGER_BUSY` 有界重试。
- **T05 通道启动瞬断**：`channel_startup_transient` + 有界重试 + 唤醒包归档。
- **T06 用例**：新建 `tests/test_m10_rituals.py`（类 `Rituals`，5 个方法逐字照上面），依赖 T01–T05。

每个任务 `intent` 只能是 `red` 或 `green`。

## 硬门清单（不满足，交回来我也会退）

1. `authority_of` 每个非空、**跨任务唯一**、且都被某条 wiring 的 `to` 消费；`to` 只能是 `entrypoint:EP-xx` 或本图声明过的 authority。
2. **5/5 case 名**出现在某步 `expect` 里。
3. 被写/改的每个 `src/codist/<module>.py` ≤ 自己的额度（见上）；新模块 ≤400 行且写明层。
4. `created` / `modified`（带 `reason`）/ `writes` 与实际写权一致；`modified` 只列真的会改的路径。
5. `traces.ac_refs` 覆盖 `AC-219`；`scope.req_refs` 覆盖 `REQ-193`。
6. `wiring` 不许有隐含边；跨任务权威消费写 `resolution_by`（有序，按执行顺序）。
7. `prd` 钉 `rev 51` + `7f839cd52383df2d494fbef45d2a08d3a981fe85ae3e88cd2d7dd4ae0d3feca7`；`architecture` 钉 `ARCH-0001` **rev 56** + `ccdb6250351d35d692faeffae1de8762749ff3ce075d127e412966cf25eaaac2`。
8. schema `codist/drawing@7`，`revision` 为 `1`，`drawing_id` 为 `DRW-0050`。
9. **不改层白名单、不加层、不删 ADR**（禁区）；新模块只挂既有层。

## 证据命令（把输出贴进 report.md）

```
py -X utf8 -m codist.drawing check --stage list dispatch/DRW-0050/draft/DRAW-0050.md
py -X utf8 -m codist.drawing check --stage list --json dispatch/DRW-0050/draft/DRAW-0050.md   # findings 为 []
```

（`PYTHONPATH=src`；`py -X utf8`，**不要**用裸 `python`——本机 `py -0p` 无注册解释器，但 `py.exe` 可用。）

## 自评审

落盘候选后自己发起只读评审：

```
py -X utf8 scripts/review.py --prompt-file <你的评审提示> --out dispatch/DRW-0050/astra-r1.md --model gpt-6.2-astra --effort high --timeout 1800 --repo F:\codist
```

评审让它只读 `dispatch/DRW-0050/`、`drawings/DRW-0049.md`、`src/codist/drawing.py`、PRD 的 REQ-193/AC-219，判：范围是否只覆盖这两个 id、6 个任务切分是否成立、5 个 case 是否全覆盖、写集与行数额度是否够用、有没有偷偷放宽能力表或层白名单。P0/P1 修完再复审；**评审落盘前不许写 `report.md`**。

## 回执

`dispatch/DRW-0050/report.md`：①一句话结论 ②改了哪些文件 ③证据命令与退出码（原样贴）④自评审结论（轮次、P0/P1、怎么修）⑤交给督导的动作清单（要登记的 hash、要重钉的 pin）。

不要写"目标"句式，不要开宿主 Goal，写完回执即回 idle。
