# DRW-0057 / T01 施工合同：仪式命令化与有界重试

本班职责：**只做 `drawings/DRW-0057.md` 的 T01**（REQ-193 / AC-219，5 条 case）。做完写 `dispatch/DRW-0057/T01/report.md`。不碰 T02–T04，不改图纸，不写账本，不注册。

> **前置已由督导补齐（2026-12-01T09:20）**：上一轮你因两项前置未满足而停在 `dispatch/DRW-0057/T01/report.md`，两项现在都已解决，**不要重复申请、也不要再用它们作为停工理由**：
> 1. 图级激活：`drawing.activated` DRW-0057 rev1 已写（账本 seq 1521）；
> 2. 四个新模块的 provisional 已写（seq 1522–1525：`drawing_rituals`/`test_isolation`/`supervisor_close_packet`/`closure_debt`，均挂既有层）；`rebind` 已在 ARCH 声明，**不申请**。
> `codist.next` 当前已指向「派工 DRW-0057/T01」，无阻塞项。

## 0. 先读

1. `drawings/DRW-0057.md` 的 T01 段（`steps` C-01..C-05、`deliverables` D-01..D-03、`declarations.writes`、`modified.reason`）。
2. `prd/PRD-0001.md` 机器块里的 `REQ-193` 与 `AC-219` 原文。
3. `dispatch/M10/status.md` 最后三节（本轮为什么做这张图：M10A 收口缺口）。
4. `docs/WORKER.md` 的施工口径；`AGENTS.md` 的硬规矩。

## 1. 写集（越界即废）

允许写：
- 新建 `src/codist/rebind.py`、`src/codist/drawing_rituals.py`、`tests/test_m10_rituals.py`
- 修改 `src/codist/drawing.py`、`src/codist/ledger_store.py`、`src/codist/ledger.py`、`src/codist/next_model.py`、`src/codist/supervisor.py`、`src/codist/channel_adapter.py`、`tests/test_supervisor_budget.py`

禁止写：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`dispatch/**`（除你自己的 `report.md`）、`drawings/REGISTRY.json`、`docs/**`（本任务不改文档）。

**行数**：五个新模块（本任务三个）每个 ≤ 400 行；被改的既有文件**净变化 ≤ 0**（用 `len(path.read_text().splitlines())` 实测，报告里逐文件给前/后行数）。若净零不可施工，**停下报告**并给出所需行数与文件，不得自行超线。

## 2. 要交付的行为

- `drawing amend --apply`：先验授权/候选/活动图与任务/版本/安全路径，**锁内重验**；只经权威入口替换正本，并补 `task.activated` 与 `drawing.activated` 各一次（`--at` 用真实当前时间）；重复触发或部分成功后**可恢复且不重发激活**；拒绝时不写任何文件。
- 账本 `--at` 容差：允许数秒级容差内的未来时间，超出明确生效的容差才拒绝，**不追加**；历史回放不重判。
- `rebind --dry-run` 输出三类（纯 pin 哈希 / 进度再生 / 已有合法证据的 dry-run 开关 = 机械重算；重评审/重确认/重注册 = 仅列豁免待办；未知 = 交操作员）；`--apply` 只做机械重算类，不得绕过门禁，不落事件、不改存量。
- `drawing check` 只读（不注册、不写账本），`codist.next` 同步给显式注册提示。
- `supervisor wait` 缺 `timeout` 明拒或采用有界默认（二选一，写进报告并测到）。
- agy 启动 EOF：错误类必须是 `channel_startup_transient`，**重试 2–3 次、间隔 20–30 秒**，不按派工间隔退避、不切通道；`E_LEDGER_BUSY` **独立**有界重试，只重试尚无副作用的阶段；非目标错误零重试。
- `run` 在既有锁内启动钩子归档遗留唤醒包：保留原字节、不误吞新包。

## 3. 必须自证（把命令与退出码原样贴进报告）

1. 五条单测各自通过：
   `py -X utf8 -m unittest tests.test_m10_rituals.Rituals.test_amend_apply` / `…test_future_event_rejected` / `…test_rebind_three_classes` / `…test_check_no_side_effect` / `…test_bounded_channel_startup_transient_retries`
2. 相关既有套件全绿（至少 `tests.test_ledger_store`、`tests.test_ledger_core`、`tests.test_supervisor_budget`、`tests.test_next_model`、`tests.test_drawing_rituals`（若无则说明）、`tests.test_review_channel` 里与 `channel_adapter` 相关的部分）。
3. `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` → 仍 `pass`（`--stage list`，**不要跑 full**，full 会注册）。
4. `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → **exit 0**（不得新增红）。

## 4. 自评审

按 `AGENTS.md`：**worker 自己发起评审**，在写 `report.md` 之前跑一轮：

```
py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0057/T01/review-task.md --out dispatch/DRW-0057/T01/astra.md --model gpt-6.2-astra --effort high --timeout 1800
```

题目用「本任务 diff + 5 条 case + 行数证据」，评审结论 P0/P1/P2 修完再复审一次；`astra.md` 与复审结论都留在 `dispatch/DRW-0057/T01/`。

## 5. 回执

`dispatch/DRW-0057/T01/report.md`：结论先行 → 五条 case 各自的实现落点与证据命令/退出码 → 每个被改文件的前后行数（净变化）→ 自评审结论（P0/P1/P2 数）→ 明确列出未动的文件与未做的事 → 若中途停下，写清卡在哪条规则的哪个对象。
