# 只读复审请求（第 11 轮 `fix-round-2026-11-04d`：关闭 codex round10 的 P1-1）

你是只读复审。仓库是当前工作目录（`-C` 已指到仓库根），**不要修改任何文件、不要写账本、不要联网取凭据**。
`{python}` 指本机 ≥3.12 的解释器；跑模块命令前设 `PYTHONPATH=<仓库根>/src`（仓库已装则不必）。只读沙箱里
做不了的事（例如需要临时目录的全量测试）请如实写"没跑"，不要把没跑说成通过。

## 本轮要回答的唯一问题

**codex round10 判的 P1-1 是否已经关闭，且没有引入同类新问题？**
P1-1 原文（`dispatch/M2/round-2026-11-04c-blocked.md` §1）：`DRW-0002` EP-09/EP-10/EP-11 与 `DRW-0003`
EP-03 是"没有 wiring、只为让既有步骤命令通过 `E_STEP_CMD_UNRESOLVED`"的入口，却把既有已注册 CLI 的
`created_by` 记成本图任务（换属主）。请逐条给出：已关闭 / 未关闭 / 不是同类，并说明依据。

## 本轮改了什么

1. **契约（`codist/drawing@5`，operator 2026-11-04T19:18 的 A 授权）**
   - `src/codist/drawing_schema.py`：`ref` 新增**可选** `reason`（`@5` 起；`@4` 出现仍 `E_FIELD_UNKNOWN`）。
   - `src/codist/drawing_selfproof.py::check_references`：`@5` 下允许引用**更早/同里程碑**的已注册入口，
     **不要求** handover 边，条件是非空 `ref.reason`；**没有 wiring** 的"纯消费"引用不再要求
     `resolution_by`；有 wiring 的引用仍按 `E_ENTRY_REF_CONFLICT`/`E_ENTRY_REF_RESOLUTION`/`E_RESOLUTION_ORDER` 判。
   - 其余保持：目标图/版本已注册、入口存在、创建者从原图读、整链逐跳核（hash/schema/声明序）、环/链长上限。
2. **新码 `E_ENTRY_RELABELED`（8.16 闭集）**
   - 判据：创建形式入口的 `invoke` 与**另一张已注册图**里的入口**逐字同签名**，而本图既没声明/接收该
     CLI 模块、这条入口也没有本图 wiring → 必须写成 `ref`。
   - 落点：`drawing_selfproof.check_entrypoint_relabels`，由 `drawing_checks.run_checks` 调用 →
     `codist.drawing check` 与 `codist.drawing audit` 都跑。
   - 对照表：`src/codist/drawing.py::load_registered_entrypoints`（每图取 registry 最大 revision，只收
     "已注册且可信"的机器块；读不到/核不过的图不进表）。`drawing.py` / `drawing_audit.py` 两个调用面已接。
   - 文档：`docs/DRAWING-CODES.md` §8.16（含 `ref.reason` 与"逐字同签名 ≠ 同 CLI 家族"的边界）。
   - 测试：`tests/test_entry_relabel.py`（15 条：同签名+`created_by` 拒、`ref` 通过、模块已声明/已移交/
     有 wiring 三种豁免、`@4` 不判、无对照表不猜、跨里程碑无依赖边引用正例、`@4` 拒 `reason`）。
3. **两张图升版**
   - `drawings/DRW-0002.md` rev23：EP-09/EP-10 → `ref{DRW-0001,25,EP-04}` + `ref.reason`；`T01/C-01` 与
     `T10/C-01` 的 `codist.plan --write` 改成 `unittest tests.test_plan`（没有 AC 依赖 `--write`）。
     override seq 135 / validated seq 137，`drawing_hash=7da7d75e…`。
   - `drawings/DRW-0003.md` rev15：EP-03 → `ref{DRW-0001,25,EP-02}` + `ref.reason`；其余不动。
     override seq 136 / validated seq 138，`drawing_hash=a54df381…`。
   - 评审记录：`reviews/DRW-0002.rev23.md`、`reviews/DRW-0003.rev15.md`。
4. **重收口**：`closure check --milestone M2` → `ok:true`、`gaps:[]`、`event_digest_matches:true`；
   `closure confirm` 返回 `appended:false`、`idempotent:true`（`DRW-0003` rev15 没改任何 M2 step 命令，
   证据摘要与 seq 134 逐字相同，append-only 不追加重复事件）。

## 已知、已单列的残留（请判定是否算 P1-1 未关）

`DRW-0002` **EP-11**（`{python} -m codist.milestones check`，`created_by:"T05"`，无 wiring）**没有改**。
理由（`dispatch/M2/round-2026-11-04d-blocked.md`）：它与已登记入口没有**逐字同签名**（`DRW-0001` rev25
EP-09 是 `milestones confirm docs/MILESTONES.draft.md`），84 个已登记 revision 里没有可引用的孪生入口；
照字面改成 `ref{DRW-0001,25,EP-09}` 会让最终 `invoke` 变成**写账本**的 `confirm`（`E_INTEGRATION_NOT_LAST`
要求集成自检原样跑它），并让 AC-30/AC-62 的 `check` 步骤立刻 `E_STEP_CMD_UNRESOLVED` + `E_AC_NOT_EXECUTED`；
唯一干净出路是给 `DRW-0004` 升一版补入口 = 第 3 条 override，本轮未授权。
请明确回答：这一条**算不算** P1-1 未关闭？如果算，本轮结论就是"3/4 关闭"。

## 请跑的只读检查（能跑就跑，跑不了写"没跑 + 原因"）

```text
{python} -m codist.drawing audit drawings/DRW-0002.md --json
{python} -m codist.drawing audit drawings/DRW-0003.md --json
{python} -m codist.drawing audit drawings/DRW-0001.md --json        # 红线：应仍是 101 条、不因本轮工具改动而变
{python} -m codist.drawing check drawings/DRW-0002.md --stage list
{python} -m codist.drawing check drawings/DRW-0003.md --stage list
{python} -m unittest tests.test_entry_relabel tests.test_entrypoint_reference tests.test_drawing_audit
{python} -m codist.closure check --milestone M2 --json               # 会重跑证据，可能很慢；跑不了就说明
```

## 重点盯的假绿/放宽嫌疑

1. **`E_ENTRY_RELABELED` 是否可被绕过**：把入口改成 `ref` 就行得通吗？`ref` 的创建者是否真的从原图读？
   `load_registered_entrypoints` 会不会把**未注册/被改写**的图当"既有入口"证据？
2. **`ref.reason` 是不是"万能通行证"**：`@5` 下只要写一句理由就能引用任何更早图、绕过 handover 边——
   这是 operator 授权的一部分，但请判它是否顺带把"环/链长/整链复核/版本核验"也放宽了（我认为没有，请复核）。
3. **纯消费引用不要求 `resolution_by`** 是否等于"丢掉了 REQ-58 的解析归属声明"？`@4` 的旧图（`DRW-0005` rev5）
   是否完全不受影响？
4. **`E_ENTRY_RELABELED` 的"逐字同签名"边界**：同一 CLI 不同子命令/旗标不判——这是有意的（见 §8.16），
   但它是否让 P1-1 的 EP-11 变成"检查器看不见的同类问题"？这正是上面的已知残留，请给出你的判断。
5. **`plan --write` 步骤改成 `unittest tests.test_plan`** 是否造成"范围缩小/证据变弱"？请核 AC-42/AC-65
   仍被真跑，且 `tests.test_plan` 真的覆盖 `--write`/`--check`。
6. **幂等**：`drawing check --stage full --require-checks` 复跑不应新增事件；`closure confirm` 复跑不应追加事件。

## 输出格式

1. **结论**：P1-1 已关闭 / 部分关闭（列出未关条目）/ 未关闭；P0、P1、P2 数量。
2. **逐条判定表**：EP-09 / EP-10 / EP-11 / EP-03 → 已关闭 / 未关闭 / 不是同类 + 依据（引用路径或命令输出）。
3. **新发现的问题**：每条给等级（P0/P1/P2/P3）、位置（文件:行）、最小复现、建议修法。
4. **没跑成的检查**与原因。
