# F03：已钉当前头的图被判"必须重钉"（升版死锁的一半）

<!-- preflight: task=REPAIR-01/F03 order=dispatch/M8/REPAIR-01/F03/order.json stage=build write=src/codist/alignment.py,src/codist/impact_points.py,tests/test_alignment_flow.py,tests/test_arch_impact_gate.py,src/codist/arch_impact.py,tests/test_impact_cone.py -->
你是施工 worker。按 `dispatch/M8/REPAIR-01/SPEC.md` 的 **F03** 施工。**先读 SPEC。**

## 行数硬约束（先看这条）

`src/codist/impact_points.py` 现在 **恰好 400 行**，且**不在棘轮基线里**（未登记）——
**第 401 行直接 `E_ARCH_RATCHET_NEW`**，而改 `arch/ratchet.json` 是禁止的（没有同时升 ARCH 就是
`E_ARCH_RATCHET /ratchet/baseline`）。所以：

- 判定函数**放 `alignment.py`**（333/400，有余量）；`impact_points.py` 里把原来那段内联比较
  **换成一次调用**，最终 **≤ 400 行**（回执贴实测）；
- 若换完仍长，就把 `point_hold` 里只服务 hold 判定的局部常量/注释搬进 `alignment.py`，**不许新建
  `src/codist/*.py`**（新模块未进 ARCH → `arch check` 报 `E_ARCH_MODULE_UNMAPPED`，ARCH 升版在五件修补之后）。

## 缺陷（已由督导复现）

一条**新建**的施工图在注册时就钉了当前 `(PRD rev37, ARCH rev29)`；注册后 `impact_prd` 的 floor 把它写进
`arch/impacts/PRD-0001.rev37__ARCH-0001.rev29.json` 的 `affected.drawings`（因为它引用了变更模块）。
等它要升 rev2（`is_existing=True`）时：

- `impact_points.point_hold`（L191–L192）：`drawing_id in affected.drawings` →「图纸 X 受影响，必须升版重钉」
  ——**这条 hold 没有可满足的解除条件**：它已经钉在头上了，再升版也还是同一个头。
- `alignment.check_drawing_policy`：`pend["modules"]` 非空 → 要求 `--reason align`；
  而 `alignment.has_new_align_work`（L53–L54）禁止 align 夹带普通任务增删改 → `--reason repair` 与
  `--reason align` 互相锁死，两条路都红。

结果：`drawing amend` 对"本来就是照最新架构新画的图"永久不可用。M8b 的 DRW-0024 就是这样被锁死的。

## 本单裁定（唯一判据，不要另立第二套）

**已钉当前头 = 不受影响。** 定义：候选块（无候选时用 `pinned_drawings[drawing_id]`）声明的钉子

```
block["prd"]              -> id / rev
block["architecture"]["arch"] -> arch_id / revision
```

与 impact 记录的 `record["pair"]`（`prd_id / prd_rev / arch_id / arch_rev`）**四项全等**时，
该图对这次影响而言"已经重钉完毕"，`affected.drawings` / `affected.modules` 对它的 hold 与 align 要求**都不成立**。

- 判定函数只写一份，放 `alignment.py`（纯函数，如 `pinned_at_head(block, pair)`），
  `impact_points` 与 `alignment` 都调它，**不许各写一份比较逻辑**。
- 四项任一不等（例如 arch 钉的是 rev28）→ **照旧** hold + align，一个字都不许放宽。
- `cone_block_findings`（影响面记录本身不合规）与 `v2_blocked` 判定**在 pinned 判定之前**，不受本单影响：
  记录坏了就是坏了，钉在头上也不放行。

## 授权写集（越界先 propose）

- `src/codist/alignment.py`（判定函数 `pinned_at_head` 放这里，+行数有 67 行余量）
- `src/codist/impact_points.py`（**净 ≤ 0**：内联比较换成调用）
- `tests/test_alignment_flow.py`
- `tests/test_arch_impact_gate.py`

**不许**碰 `src/codist/impact_prd.py`（那是覆盖下限，不是 hold 的来源）、`arch/**`、`drawings/**`、
`dispatch/**`、`ledger/**`；**不许**新建 `src/codist/*.py`。

## 必须的用例（成对，红→绿）

1. `test_amend_repair_allowed_when_drawing_pinned_at_head`
   —— 图钉 (PRD 37, ARCH 29)，记录 `pair` 是 (37,29)，`affected.drawings` 含该图、`affected.modules` 含它的模块；
   `alignment_gate(point="drawing_register", reason="repair", block=...)` 返回**不含** `E_IMPACT_HOLD` 与
   `CODE_ALIGN_REQUIRED` 的结论（或 `None`=沿用旧路径，按实现如实断言）。
2. `test_amend_repair_still_held_when_drawing_pins_old_head`
   —— 同夹具，但图钉 (PRD 36, ARCH 28)；断言**仍然**报 `E_IMPACT_HOLD`（且 align 要求仍在）。
   这条是防"把 hold 整体拆掉"的护栏，**必须先红**（改之前它可能是绿的，那就用它证明你没放宽）。
3. `test_dispatch_request_allowed_only_for_pinned_head`
   —— `point="dispatch_request"` 同一对图：钉头 → 放行；钉旧头 → 拦。
4. `test_pinned_judgement_ignores_missing_arch_pin`
   —— 块缺 `architecture.arch` 或字段不全 → 视为**未钉头**（fail-closed），仍拦。

## 红证据

改之前，用现有 `tests/test_alignment_flow.py` 的夹具构造上面第 1 条的场景（或用你新加的用例），
跑一次记录它报 `E_IMPACT_HOLD` 的原文；回执里贴出来。若既有夹具里根本没有"钉头 + 在 affected 里"的组合，
**先补夹具再修**，红证据就是"新夹具在旧代码上红"。

## 绿证据

```
py -X utf8 -m unittest tests.test_alignment_flow
py -X utf8 -m unittest tests.test_arch_impact_gate tests.test_impact_cone tests.test_impact_matrix
py -X utf8 -m unittest tests.test_drawing_amend tests.test_drawing_arch_pin
py -X utf8 -m codist.arch check arch/ARCH-0001.md
```

## 自评审与回执

自评审同上（`--out dispatch/M8/REPAIR-01/F03/review-rN.json`），P0/P1/P2 清零再写回执。

回执 `dispatch/M8/REPAIR-01/F03/report.md`：结论 → 红证据（原文 finding）→ 判定函数放在哪、被谁调用（grep 证据）→
4 条用例逐条（含第 2 条为什么证明没放宽）→ 绿证据 → 既有用例有无迁移（有则逐条说明）→
自评审轮次与结论 → 未做/不确定项。末行 `STATUS: done` 或 `STATUS: propose`。

## 督导裁定一（两处窄授权，其余不变）

R2 的那条 P1 与已知阻塞都成立，**授权两处**（只这两处，别顺手改别的）：

1. **`src/codist/arch_impact.py`**（窄改）：无候选块（candidate-less）的 `@1` 派工门必须使用调用方已经核验过的
   **注册图纸钉子**，不许因为"没有候选块"就退化成"既没有候选也没有钉子"而误 hold。
   **不许**改 `@2` 的锥快照语义、不许放宽 stale/不可核验钉子的拦截（那些照旧 hold）。
   同时按 reviewer 的要求在 **`tests/test_alignment_flow.py`** 补一条**公开派工路径**回归：
   受影响的当前钉目标放行；过期/不可核验的受影响目标仍被 hold。
2. **`tests/test_impact_cone.py:799`**（迁移旧断言）：钉头候选的 amend 仍应退出 2，但理由必须是
   **独立的 `E_ALIGNMENT_REQUIRED /scope`**，并且**断言 `E_IMPACT_HOLD` 不再出现**。
   不许删这条用例、不许改成只看退出码；同文件里其余的 dispatch / milestone 断言照旧。

判据不变：四条必测 + 定向回归全绿（`tests.test_alignment_flow`、`tests.test_arch_impact_gate`、
`tests.test_impact_cone`、`tests.test_impact_matrix`、`tests.test_drawing_amend`、`tests.test_drawing_arch_pin`）、
`impact_points.py` **≤ 400**（现在 396）、`arch check` 无阻塞、不写 Git/账本。
自评审跑到 `pass`（P0/P1/P2 全零）再写 `STATUS: done`；**最后一条聊天消息就是回执本体**。
