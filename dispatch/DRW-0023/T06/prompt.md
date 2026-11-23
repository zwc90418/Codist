# T06：deferred_resume + `dispatch.skipped` 的 resume_after（REQ-165 / AC-191）

你是施工 worker。按 `drawings/DRW-0023.md`（**rev4**）的 **T06** 施工，交付 `AC-191` 全部 case 通过。

## 硬规矩

1. **只申请不自裁**：图纸说不清就 `propose(...)` + 理由并停下，别自己改判据。
2. **不许改**：`prd/**`、`arch/ARCH-0001*.md`、`drawings/DRW-*.md`、`ledger/**`、`reviews/**`、
   `docs/prd-contract-baseline.json`、`review_debt.py`、`arch_ratchet.py`、`closure_model.py`、`portability.py`。
3. **不许写 Git**（`git add/commit/checkout` 都不行），由督导统一管。
4. **越界即报**：要改图纸没列的既有文件，先 `propose(repair)` 点名。
5. **先红后绿**：C-01 必须真失败，之后逐条 case 变绿。

## 要读

- `drawings/DRW-0023.md` 机器块里的 `"T06"`（含 `src/codist/flow_model.py` 的 `modified` 补登）。
- `prd/PRD-0001.md` 的 `REQ-165` 与 `AC-191`：
  c1 `resume_after` 指向的任务被 accepted 后 L1/L2 立即高亮待恢复原任务；c2 验收前不提示、恢复或过期后 L2 不再保留。
- 既有 `src/codist/flow_model.py`（事件形状表）、`src/codist/dispatch.py`（skip 路径）、
  T05 刚交付的 `src/codist/ledger_view.py`（L1/L2 投影，恢复提示要由它输出）。

## 交付

1. `src/codist/deferred_resume.py`（domain 层）：纯函数
   `resume_hint(skipped_record, events, closed_milestones) -> hint | None`：
   - `resume_after` 是**依赖任务 id**；未验收时只显示「暂缓事实」，**不得提前发恢复提示**；
   - 依赖一经 `accepted`，立即返回「待恢复原任务」提示，并带上来源（依赖任务 id 与 accepted 的 seq）；
   - 恢复或过期后返回 `None`（L2 里滚出）；**未填 `resume_after` 的既有跳过记录保持原行为**；
   - **不写任何状态真值**：提示是从验收事实派生的视图，不是自动恢复、不是验收。
2. `src/codist/flow_model.py`：`dispatch.skipped` 的事件形状补**可选** `resume_after`，
   校验为「本图内已存在的任务 id」，缺省不影响既有记录（只读兼容）。
3. `tests/test_deferred_resume.py` 的 `DeferredResume` 覆盖 c1/c2；配合 `ledger_view` 的投影断言提示的出现与滚出。

## 证据

```
py -m unittest tests.test_deferred_resume.DeferredResume
py -m codist.arch check arch/ARCH-0001.md     # 只应多一条 W_ARCH_PLANNED_MATERIALIZED（共 7 条）
```

## 自评审

`py scripts/review.py --prompt-file <review 任务书> --out dispatch/DRW-0023/T06/review-rN.json --model gpt-6.2-astra --effort high --timeout 900 --retries 2`
P0/P1/P2 修完再复审，`pass` 后才写回执。

## 回执 `dispatch/DRW-0023/T06/report.md`

结论、改了哪些文件（逐个列）、每条 case 的命令+退出码+关键输出、自评审轮次与最终结论、§5 已知风险（本任务重点是 SKIP_EVENT：事件形状要只读兼容）。

## 督导裁定（图已升 **rev5**，hash 442b6df0…）

你的三条都成立，按你的方案改：

1. **沿用既有 	ask.skipped（kind=deferred）**，不新造 dispatch.skipped。esume_after 进它的形状表，**可选**、只读兼容旧记录。
2. **补登范围已写进 rev5 的 T06 modified**：low_model.py / ledger_shapes.py / ledger_core.py / ledger_view.py 四个文件。
   ledger_view.py 你负责让它**从 accepted 事实派生**恢复提示（T05 只留了渲染接口）。
3. **W-07 的同图任务校验入口** = low_model 的 payload 校验函数（在 skip 路径调用），校验「esume_after 必须是本图已存在的任务 id」，
   非法返回 E_FIELD_OUT_OF_RANGE；不要另建校验器。

越出这四个文件即越权。修完把自评审跑到 pass 再写回执。

## 督导裁定（图升 **rev6**，hash 544ea41d…）

1. **src/codist/ledger_store.py 已补登进 T06 的 modified**（rev6）。你可以在它的 skip 写入路径上做**写入前校验**：
   esume_after 必须是本图已存在的任务 id，非法返回 E_FIELD_OUT_OF_RANGE；只读兼容旧记录。
2. 校验逻辑仍放 low_model（形状/语义一处）；ledger_store 只负责在写入前调用它并拿同图任务清单。
3. 越出 rev6 的五个文件即越权。修完把自评审跑到 pass 再写回执。

## 督导裁定（图升 **rev7**）

1. **	ests/test_ledger_view.py 已补登进 T06 的 modified**。T05 那条「显示调用方注入的提示」的旁路**要删掉**——
   它让 L2 可以显示没有验收事实的提示，与 REQ-165「提示由验收事实派生」冲突。你把夹具换成真实的暂缓 + 验收事件。
2. 三个 P1 照实修；ledger_view 的 L2 只从账本事实派生，不给注入旁路。
3. 越出 rev7 的六个文件即越权。修完把自评审跑到 pass 再写回执。

## 督导裁定（图升 **rev8**）

1. **src/codist/plan_model.py 已补登**。old_skips 的口径按你复现出的风险定死：
   **只有带图纸归属的暂缓记录才参与 E_DEPEND_SKIPPED 判定**；旧记录没有归属的，进 mbiguous_history[]，
   **不得**归到调用方图纸，也**不得**用来清另一张图的独立暂缓（宁可显式缺口，不许猜）。
2. 这条与 T05 的 ounds: null 同一原则：不知道就说不出来，不许编。
3. 把 3 条 P1 修完、自评审跑到 pass 再写回执；越出 rev8 的七个文件即越权。
