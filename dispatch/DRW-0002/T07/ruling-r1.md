# T07 第 1 轮复核裁决（R1 修轮）

> 督导裁决，2026-10-25 00:05 +08。依据：worker 收据 `dispatch/DRW-0002/T07/receipt.md`（C-01…C-06 = 0/0/2/2/2/0，723 tests）。
> **我的复跑**：723 tests OK / 0 skip；C 表逐条命中（首行分别是 `E_STEP_USES_LATER_ENTRYPOINT` / `E_BASELINE_MUST_NOT` / `E_MILESTONE_NOT_READY`）；`--require-checks drawings/DRW-0002.md` = `pass/0`（**六项检查器齐，注册锁打开**）；`drawings/DRW-0001.md` = `pass`；`scope_drift`（基线 `a59eec3`）= **0 条**。
> 结论：**实现合格，两处口径要修**（都是"为了夹具方便"动了门禁的适用面），修完收口。

## 1. 要改的两处

### F1（必修）干跑门禁的适用面：只判**仓库里的真图**，删掉两份夹具支撑记录

现状：夹具图（`DRW-9990`）与 T02 的 `owner-conflict` 夹具（`DRW-9002`）都被当成"要注册的图"，于是为它们各写了一份 `dispatch/<id>/dry-run.md`。这**是假记录**：仓库里没有这两张图，账本里也没有它们，这两份文件只会让后来的人以为存在过干跑。

改法（一条判据，别扩散）：

- 干跑门禁**只在**满足下列条件时判：`<root>/drawings/<drawing_id>.md` **存在**，且从该文件解析出的 `drawing_hash` 与当前块的 `drawing_hash` **相同**。
- 不满足时（夹具图、临时 root、`--stage list` 的隔离块）**整段跳过**干跑判定，只判关系与 baseline。
- 删掉 `dispatch/DRW-9990/` 与 `dispatch/DRW-9002/` 两个目录；删后 C-03/C-04/C-05 必须仍退 2、首行仍是目标码，`drawings/DRW-0001.md`/`DRW-0002.md` 必须仍 `pass/0`，全量必须仍全绿（含 T02 的 `owner-conflict` 相关测试）。
- 反例进测试：造一个临时 root，`drawings/` 里没有该 id → 不报 `E_DRY_RUN_MISSING`；把 `drawings/<id>.md` 放进去但 hash 不同 → 不报；hash 相同且无 dry-run → 报。

### F2（口径入册，不改代码）共享 `path_prefix` 的触达归并

你在 §3.3 写的 false-negative 我接受（同一 `path_prefix` 的多个模块 id 视为同一触达单元），**但它是口径，不是实现自由度**：rev15 会把这条写进 T07 D-01。你这轮只需在收据里把它写成"合同待补口径"，并补一条测试证明：`demo.domain` 被 wiring、`demo.cli` 共享同一 `path_prefix` → 不报 `E_MODULE_UNREACHABLE`；两个模块 `path_prefix` **不同**且都没 wiring → 两个都报。

### F3（收据）

- §5 的"派工书 §7 写 691"改成一句事实即可（T06 收口实测 702，本任务 +21）。
- §7 第 1 条（夹具支撑 dry-run 不在 `created`）在 F1 之后**作废**，删掉或改写为"已删除，见 §R1"。
- 追加 `## §R1`：逐条写 F1/F2 的改法、删掉的两个目录、复跑结果（C 表、`--require-checks`、两图、全量条数、`scope_drift`）。

## 2. 授权文件

`src/codist/drawing_relations.py`、`tests/test_drawing_relations.py`、`dispatch/DRW-0002/T07/receipt.md`；**删除** `dispatch/DRW-9990/dry-run.md`、`dispatch/DRW-9002/dry-run.md`。
**禁止**：`drawings/**`、`prd/**`、`ledger/**`、`reqdiscuss/**`、`drawing.py`、`drawing_schema.py`、`drawing_checks.py`、`drawing_codes.py`、共享夹具 `tests/drawing_support.py`、别的任务文件。

## 3. 复跑

全量、C-01…C-06、`--require-checks`、两图 `drawing check`、`plan --check`、`ledger verify --full`、`portability --all`；`scope_drift` 自审（基线 `a59eec3`）逐条点名。

§R1 结尾写 `R1 完成`；收据最后一行仍 `T07 回执结束。`
