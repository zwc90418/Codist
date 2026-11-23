# T07：worker 标准入口（REQ-160 / AC-186、REQ-161 / AC-187）

你是施工 worker。按 `drawings/DRW-0023.md`（**rev10**，`drawing_hash=915156fa…`）的 **T07** 施工，
交付 `AC-186` 与 `AC-187` 全部 case 通过。
这是 M8a 的收口任务：前面六个模块由你**编排进一次真实派发**。

**第 2 轮**：第 1 轮你按规矩停在边界外（`propose(repair)`，见 `propose-r1.md`），自评审 R1 报 6 条 P1 + 3 条 P2。
裁定已落 `ruling-4.md`：图纸升 rev10 授权 `src/codist/ledger_view.py`，九条 finding 按该文件的口径逐条修，pass 后交回执。

## 派工前置（督导已落账，可直接开工）

- `DRW-0023` **rev10** 已激活（`drawing.activated`）；T01–T06 已受理（`task.accepted`，已按 rev10 重绑），
  `current_task = DRW-0023/T07`。
- 自查命令：`py -m codist.next --json` 应给出「派工 DRW-0023/T07」；`py -m codist.ledger view --tier 1` 的
  `current_task.id` 应为 `T07`、`state` 为 `current`。

## 硬规矩

1. **只申请不自裁**：图纸说不清就 `propose(...)` + 理由并停下。
2. **不许改**：`prd/**`、`arch/ARCH-0001*.md`、`drawings/DRW-*.md`、`ledger/**`、`reviews/**`、
   `docs/prd-contract-baseline.json`、`review_debt.py`、`arch_ratchet.py`、`closure_model.py`、`portability.py`。
3. **不许写 Git**，督导统一管。
4. **越界即报**：要改图纸没列的既有文件，先 `propose(repair)` 点名。
5. **先红后绿**：C-01 真失败，之后逐条 case 变绿。

## 要读

- `drawings/DRW-0023.md` 机器块里的 `"T07"`（含 `src/codist/codes.py` 的 `modified`）。
- `prd/PRD-0001.md` 的 `REQ-160`、`REQ-161`、`AC-186`、`AC-187`。
- 已交付的六个模块：`agents_config`（T01）、`config`（T01）、`channel_adapter`（T02）、
  `worker_status`（T03）、`worker_notifier`（T04）、`ledger_view` + `ledger` 子命令（T05）、`deferred_resume`（T06）。

## 交付

1. `src/codist/worker.py`（cli 层）：`python -m codist.worker run|status|watch`
   - **依 `codist.next` 三轴**（`worker_type` / `artifact_kind` / `stage`）与任务（含 `kind:align`）组装**四类最小权威依据**：
     `requirements`（未判/变更锚点、PRD 摘要、覆盖缺口）、`arch`（注册 PRD 摘要、现行 ARCH、目录事实）、
     `management`（里程碑取注册 PRD/ARCH 摘要；图纸取本里程碑 PRD 切片、模块表与骨架）、
     `code`（**仅账本 L1/L2 与 current_task 单任务切片**，必含关联 REQ/AC 与所属 ARCH 模块约束，**不含整图或其他任务正文**）；
   - **T05/T07 的 c3 分工**：`AC-190/c3` 的「派发侧」由你端到端证明——组装 prompt 时真的调用
     `ledger_view.build_tier` 内联 L1（≤1KB、含自审上限与当前轮次），无活跃事项时 L2 完全缺席；
   - **只守禁止写集**：派发前对 `ledger/**`、`**/REGISTRY.json`、每份已注册制品的确认块取快照；
     收尾逐项核查**新增/删除/内容变化**三类，发现越权即定位对象、留痕、拒绝通过；**对制品只比对确认块，不误拦草稿**；
     **不设任何允许写集**——新增或修改业务代码、拆模块、补测试夹具都不受路径白名单限制；
   - `status` / `watch` 直接委派 T03 的 `worker_status`；终态经 T04 的 `worker_notifier` 交付。
2. `src/codist/codes.py`：登记 `BLOCK_ROUTE_MISMATCH`（stage 由工具给、worker 自报不符即拒）等 worker 侧新码，每条带可执行 fix，**不删既有码**。
3. `tests/test_worker_entry.py` 的 `WorkerEntry` 覆盖 AC-186 c1–c3 与 AC-187 c1–c2，用 fake 通道与临时账本。

## 证据

```
py -m unittest tests.test_worker_entry.WorkerEntry
py -m codist.worker run --help
py -m codist.arch check arch/ARCH-0001.md     # 只应多一条 W_ARCH_PLANNED_MATERIALIZED（共 8 条）
```

## 自评审

`py scripts/review.py --prompt-file <review 任务书> --out dispatch/DRW-0023/T07/review-rN.json --model gpt-6.2-astra --effort high --timeout 900 --retries 2`
P0/P1/P2 修完再复审，`pass` 后才写回执。

## 回执 `dispatch/DRW-0023/T07/report.md`

结论、改了哪些文件（逐个列）、每条 case 的命令+退出码+关键输出（含 **L1 内联字节数**与**禁止写集三类核查的证据**）、
自评审轮次与最终结论、§5 已知风险（本任务重点是 FALSE_CONSUMER：`consumes` 声称的调用链必须真的存在；DENYLIST_DIFF：三类变化都要覆盖）。

## 督导裁定（图升 **rev9**，hash 29a1f7da…；rev10 追加见文末第四份裁定）

1. **授权改 src/codist/next.py 与 src/codist/next_model.py**（已补登进 T07 的 modified）。
   `codist.next` 必须结构化给出**三轴**：`worker_type` / `artifact_kind` / `stage`，外加目标任务标识；
   stage **一律由工具给**（ADR-017），worker 只校验不自报。形状照 `codist/next@1` 的既有 JSON 输出扩字段，不许重写语义。
2. **拒绝码口径已统一**（rev9 已改 W-08 的 `negative_case`）：wiring 负例验的是**非法 stage 输入** →
   `E_FIELD_OUT_OF_RANGE` 且不写 `dispatch.started`；**路由不符**的业务码 `BLOCK_ROUTE_MISMATCH` 由你在
   `codes.py` 登记（带可执行 fix），由 AC-186 的断言验证。两个码不混用：一个管输入形状，一个管路由合同。
3. 越出 rev9 的九个文件即越权。修完把自评审跑到 pass 再写回执。

## 第三份裁定（先读 dispatch/DRW-0023/T07/ruling-3.md）

1. **不改 `scripts/dispatch_session.py`**。桥接只确认入队是既有事实。
2. 真实通道拿不到终态时：终态记 **`channel_deferred`** + reason `terminal_state_unverifiable`、信封照常落 inbox、
   **不做禁止写集收尾核查、不声称通过、不写 `dispatch.ended` 成功分支**。
3. **AC-187 用 fake 通道验收**（有确定终态，能真核查三类变化）；真实通道只验「不谎报成功」。
4. 授权改 `src/codist/channel_adapter.py` 与 `tests/test_channel_adapter.py`，**仅**用于把
   `terminal_state_unverifiable` 作为一等终态暴露，不新增桥接能力。越出即越权。

## 第四份裁定（先读 dispatch/DRW-0023/T07/ruling-4.md）

1. **图纸升 rev10**（`drawing_hash=915156fa…`），T07 的授权修改集**唯一新增** `src/codist/ledger_view.py`：
   只为「`ledger_store.empty_skeleton` 判定的合法空骨架 = 零事件」这一条改 `build_tier`（并补它自己的测试）。
   **损坏账本照旧拒绝**；**不许改 `ledger_store.py`**；其余九个文件授权不变。
2. 这条修复对应你 `propose-r1.md` 的第 1 条 P1：`next` 已按 `empty_skeleton` 把空骨架当零事件，
   `build_tier` 没跟上——是投影层的口径缺口，不是调用方问题。
3. **自评审 R1 的 9 条 finding 全部要求在回执里逐条处置**（修了给命令+退出码，驳了给依据），
   口径见 `ruling-4.md` §2；其中 P1#2（L1 不许用 `stage=` 覆盖、要用独立投影逐字节比对）、
   P1#3（按 plan 的 pin 读 PRD/ARCH，pin 过期即拒）、P1#4（`next` 的目标取 revision-scoped `current_task`）
   不修到 pass 不算完。
4. 收尾仍是：自评审 pass（P0/P1/P2=0）→ 写 `report.md` → **不写 Git**。
