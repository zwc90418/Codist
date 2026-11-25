# DRW-0025 / T03 独立只读代码评审（r1）

你是独立只读评审者（read-only）。**严禁修改任何文件、严禁运行测试套件（会挂死/抢锁）**，只通过只读查看源码、图纸、PRD 与已落盘收据完成审查。

## 审查对象（共 5 个授权写集文件）

1. 新建：`src/codist/supervisor_reconcile.py`（domain 层，目标 ≤400 行，实测 363 行）
2. 修改：`src/codist/supervisor_loop.py`（service 层，目标 ≤400 行，实测 397 行）
3. 修改：`src/codist/ledger_core.py`（棘轮上限 978 行，实测 976 行）
4. 修改：`src/codist/ledger_shapes.py`（棘轮上限 443 行，实测 439 行）
5. 修改：`tests/test_supervisor_loop.py`（追加 `Reconcile` 测试类，实测 991 行）

## 契约依据与证据收据

- 图纸：`drawings/DRW-0025.md`（rev1）T03（`steps[1..8]`、`done_when`、`expected`、`must_not`、`deliverables`、`W-04`、`EP-04`）
- PRD：`prd/PRD-0001.md`（rev40）`REQ-172` 与 `AC-198`（`c1`–`c6`）
- 派工合同：`dispatch/DRW-0025/T03/prompt.md`（含预授权额外写集 `ledger_core.py` / `ledger_shapes.py`）
- 落盘证据：`dispatch/DRW-0025/T03/run/gates.log` 与 `dispatch/DRW-0025/T03/run/01..10-*.out`

## 硬判据：严格按契约范围分级（督导裁定 R2，必须遵守）

- **每条 finding 必须明确给出 `contract_ref`（引用 `DRW-0025` T03 的 `expect`/`must_not`/`done_when`/`W-04` 或 PRD `REQ-172`/`AC-198` 具体子条款）**。
- **凡无法对应到上述契约条款的加固建议/极端并发假设/范围外重构，一律只能标 `"scope": "advisory"` 且 `severity` 最高为 `P3`，绝对不得进入 `verdict` 的 P0/P1/P2 阻断项**。
- 只有直接违反 T03 契约条款、`AC-198` 子案、分层/时钟/行数/成员预算、或硬规矩的缺陷才能标 `"scope": "contract"` 并计入 `verdict`。

## 重点核查清单

1. **三分支与 fail-closed**：
   - 有完整 `.done.json` 信封 → 无损补记 `dispatch.ended`（不改 `DISPATCH_OUTCOMES`，且二次重启幂等）；
   - 无信封且子进程已死 → 补记 `dispatch.reconciled{dispatch_id, reason:"supervisor_interrupted"}`，不写 `dispatch.ended`，fold 关闭在途且 `attempts` 与退避档位不变，封存未提交工作树差异补丁快照且不 reset/clean；
   - 无信封且子进程存活 → 不结算、不重派、不落账；
   - 信封损坏/截断/类型错/多键/缺键/run_id 不符 → fail-closed 报 `E_TYPE_MISMATCH`，不伪造 `dispatch.ended`，不污染账本（含多孤儿原子性）。
2. **`dispatch.reconciled` 闭集与能力/前置**：
   - `ledger_core.py`：`EVENT_TYPES` / `DISPATCH_EVENT_TYPES` / `_CAPABILITIES`（`supervisor`）与 `validate_dispatch_predecessors`（需 `dispatch.started`、禁在 `ended`/`reconciled` 后再写）；
   - `ledger_shapes.py`：必填 `dispatch_id`、`reason`（仅允许 `"supervisor_interrupted"`），`DISPATCH_OUTCOMES` 未被修改；
   - `AC-198/c6`：混合账本 `ledger verify --full` 与删 `HEAD.json` 后 L1/L2 重建结果与中断前一致。
3. **架构与硬边界**：
   - `supervisor_reconcile.py`（domain 层）无 `service`/`io`/`cli` 导入、无文件/子进程 IO、无系统墙钟读取；
   - `supervisor_loop.py` 仅在持单实例排他锁后调用对账，空转/无账本零写入；
   - 行数与成员预算：`supervisor_reconcile.py` ≤400、`supervisor_loop.py` ≤400、`ledger_core.py` ≤978、`ledger_shapes.py` ≤443、各类成员 ≤24；
   - 收据一致性：`01-c01-red.out` 为真红 `AssertionError`（非 `ImportError`），`02..10` 全部 `exit=0` 且 `gates.log` SHA-256 与文件一致。

## 输出格式（严格要求）

请直接输出一个合法的 UTF-8 JSON 对象（不要用 Markdown 代码围栏包裹，或仅输出该 JSON 对象），字段与 `dispatch/DRW-0025/T01/codex-r8.json` 一致，且每条 finding 必须包含 `scope` 与 `contract_ref`：

```json
{
  "verdict": "pass" | "fail",
  "findings": [
    {
      "id": "R1-1",
      "severity": "P0" | "P1" | "P2" | "P3",
      "scope": "contract" | "advisory",
      "contract_ref": "DRW-0025/T03 ... 或 AC-198/cX",
      "locus": "path:line",
      "message": "具体问题与可核证据",
      "fix": "最小修复方案"
    }
  ],
  "summary": "简明结论（含文件行数、收据哈希核对、各条款覆盖情况与 P0/P1/P2/P3 计数）"
}
```
