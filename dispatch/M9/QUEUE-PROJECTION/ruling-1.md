# 裁定 R1：采用第三种语义（不放开 next_model，不改既有断言）

worker 的 `propose(repair)` 与 `propose(fix-only)` 我都看了，两个都不采纳，理由分别如下，采纳的是**它们的交集**。

## 为什么不采纳 propose(repair)

放开 `next_model.py` 并把 `milestone_closed → "done"` 提到 `drawing is None` 之前，会**改掉阶段判定的先后秩序**：
「没有图」应当是「先出图」，而不是「按里程碑是否收口来猜」。为了迁就三条既有断言去改阶段语义，
是本末倒置——那三条断言锁定的是正确的行为（全部图已闭 → 该收口），不该动。

## 为什么不采纳 propose(fix-only)

它的判据 2 收窄成「仅在存在其他未闭图时才排除已闭图」，等于把「已闭图不许当当前图」这条降成条件式，
下一张图再闭的时候同样的坑会重来一遍。而且它没解决 `test_worker_entry` L477 那条真冲突。

## 采纳的语义（第三种）：按「最后一次事件序号」在所有未闭图之间选，闭图只做兜底

`next._latest_drawing_for(events, milestone)` 改成：

1. 先扫一遍事件，维护三样东西：
   - `validated[id]` = 该 id 最后一条 `drawing.validated` 的 payload（`drawing_id`/`revision`/`milestone`/`drawing_hash` 都在这里）；
   - `last_seq[id]` = 该 id 的 `drawing.validated` **与** `drawing.activated` 中最晚那条的 `seq`
     （`drawing.activated` 的 payload 是 `{"drawing": {"id": ..., "rev": ...}}`，**没有** milestone，别拿它做 milestone 过滤）；
   - `closed` = 所有 `drawing.closed` 的 `drawing_id`。
2. 候选集 = `validated` 里 `milestone` 命中的、且 id **不在** `closed` 里的图；取 `last_seq` 最大者，返回它的 `validated` payload。
3. 候选集为空时，退回「`milestone` 命中的最后一条 `drawing.validated`」——这一条兜底就是 `test_ledger_query` 的 close 工作区（单图 validated→activated→closed），它必须仍然派生出 `close`。
4. `milestone is None` 时不做 milestone 过滤（保持现有调用点的两种用法）。
5. **不要**新增 `facts["active_drawing"]` 键——那是我上一版判据写错了，撤回。判据只看 `facts["drawing"]`、`select_stage`、`_pending_task`。

### 这套语义同时满足三条既有断言，且不需要改一个字

| 场景 | 未闭图 | `last_seq` 最大者 | 结果 |
|---|---|---|---|
| `test_worker_entry` L469-478：`validated(0001) → activated(0001) → validated(0002)` | 0001、0002 | 0002（validated 更晚） | `facts["drawing"]["id"] == "DRW-0002"` ✅ 原断言不动 |
| `test_ledger_query` close 工作区：单图 `validated → activated → 终态 → closed` | 无 | — | 兜底取最后 validated → `close` ✅ 三条断言不动 |
| 真实账本 head 474 | 0027(act 474) / 0028(val 449) / 0029(val 451) / 0030(val 453) | 0027 | `stage=dispatch`、`pending_task=T01` ✅ |

`DRW-0025`/`DRW-0026` 已闭，必须不再出现在候选集里——这是本单要修的原始缺陷，不能因为兜底逻辑而复活。

## 写集与行数（这次给准数）

- 可改：`src/codist/next.py`、`tests/test_next_stage.py`。
- **实测 `next.py` = 635 行，棘轮上限 641 行**（你读到 641 是 `arch/ratchet.json` 的上限值，不是文件行数；`(Get-Content).Count` = 635）。净增 ≤ **6 行**。
- **不许**动 `next_model.py`、`test_worker_entry.py`、`test_ledger_query.py`、`supervisor*.py`、`drawings/**`、`ledger/**`、`run/**`。
- 如果压不进 6 行，先压缩本函数内注释，再压缩 `next.py` 里**其它函数的注释**（只删注释/空行，不删任何校验语句），并在 `report.md` 里写出「压缩了哪几处」。

## 验收（逐条可执行）

1. `C-01`：`{python} -m unittest tests.test_next_stage` 退出 0，含新增两例：
   - 闭图不得被选：`validated(A) → activated(A) → closed(A) → validated(B) → activated(B)` ⇒ 选 B；
   - 兜底仍成立：`validated(A) → activated(A) → closed(A)` 且无其它图 ⇒ `facts["drawing"]["id"] == "A"` 且 `select_stage == "close"`。
2. `C-02`：`{python} -m unittest tests.test_next tests.test_next_stage tests.test_next_preflight tests.test_next_model_preflight tests.test_next_model_preflight_readonly tests.test_worker_entry tests.test_ledger_query` 退出 0（**既有断言一个字节都不改**）。
3. `C-03`：真实账本探针 = `stage=dispatch` / `drawing.id=DRW-0027` / `pending_task=T01`。
4. `C-04`：`{python} dispatch/M9/gates.py --milestone M8 --no-suite` 13 条全 `exit=0`。
5. `C-05`：`{python} -m unittest discover -s tests -t .` 全绿（基线 3731，只允许因新增用例上升）。
6. `C-06`：`(Get-Content src/codist/next.py).Count` ≤ 641，且打印实测值。

## 其它不变的约束

- 先写红探针（`C-01` 必须先红再绿），report 里贴红/绿两次输出。
- 自评审用 `dispatch/M9/QUEUE-PROJECTION/review-task.md` → `review-r1.md`，P0/P1/P2 清零才写 `report.md`。
- 不写 Git，不动账本，不删 `run/supervisor/*`。
