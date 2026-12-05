# DRW-0025 / T03 独立只读复审（r5）

你是独立只读评审者（read-only）。**严禁修改任何文件、严禁运行测试套件（会挂死/抢锁）**，只通过只读查看源码、图纸、PRD 与已落盘收据完成复审。

## r4 唯一合同项 `R4-1` 与 `R4-2`（advisory）的处置核验

请对照 `dispatch/DRW-0025/T03/codex-r4.json` 复核以下修复：

1. **`R4-1`（P1，分开处理同批物理去重与跨启动历史归属，防 inode 复用误拒）**：
   - `src/codist/supervisor_reconcile.py`：
     - `_prior_envelope_claims` 对历史已验证 `dispatch.ended` 仅登记：
       1. 精确相对路径归属 `("path", ep.replace("\\", "/"))`；
       2. 跨路径文件身份加内容摘要归属 `("fid_sha", (fid[0], fid[1], sha))`（不再登记裸 `("fid", fid)`）。
     - `SupervisorReconcile.plan` 分离 `prior_claimed`（跨启动历史）与 `batch_claimed`（同批在途）：
       - `batch_claimed` 保留裸 `("fid", snap.file_id)` 与 `("path", norm_path)` 去重（同批内两个活文件不可能合法共用同一 inode）；
       - `prior_claimed` 仅检查 `("path", norm_path)` 与 `("fid_sha", (fid[0], fid[1], sha256_hex(raw_bytes)))`；
       - 从而旧信封清理后新信封复用同一 inode（不同路径、不同内容摘要）**不再误拒**，而旧信封经异路径硬链接再次认领（同 `fid` + 同 `sha256`）或同路径再次认领仍被整批 `E_TYPE_MISMATCH` 拒收。
   - `tests/test_supervisor_loop.py`（`test_corrupt_envelope_rejected`）新增两条确定性验证：
     1. 跨启动硬链接重领：`D-0001` 首轮用 `run/inbox/shared-run.done.json` 结清后，创建 `os.link` 硬链接到 `run/inbox_relink/shared-run.done.json` 并令 `D-0002` 指向它，断言第二轮以 `E_TYPE_MISMATCH` 整批拒收且 `current.jsonl` 与 `HEAD.json` 字节不变；
     2. 历史 inode 复用（纯域）：从 `D-0001` 已落账的 `dispatch.ended` 取出其 `envelope_file_id`，构造不同路径/不同 `run_id`/不同内容的新信封 `fresh-after-unlink.done.json` 携带相同 `file_id`，断言 `SupervisorReconcile().plan(...)` 放行并产出 `[("D-0002", "record_ended")]`。
2. **`R4-2`（P3 advisory，维持 T05 交接）**：`worker.py` / `dispatch.py` 不在 T03 授权写集内，由下游 T05 接入 `write_inflight_meta`。

## 审查对象与最新收据

- 五文件终态行数：`src/codist/supervisor_reconcile.py` 388 行（≤400）、`src/codist/supervisor_loop.py` 399 行（≤400）、`src/codist/ledger_core.py` 976 行（≤978 基线）、`src/codist/ledger_shapes.py` 439 行（≤443 基线）、`tests/test_supervisor_loop.py` 1321 行。
- 收据：`dispatch/DRW-0025/T03/run/gates.log`（共 46 条：`01` 为真红，`02e..10e` 为本轮修复后完整重跑收据，全部 `exit=0`，其中 `09e` 15/15 OK、`10e` `arch check` 0 errors）。

## 硬判据与输出格式（按督导裁定 R2 严格区分 contract / advisory）

每条 finding 必须引用 `DRW-0025/T03` 的 `expect`/`must_not` 或 PRD `AC-198` 具体子条款；引用不上或超出 T03 授权写集（`supervisor_reconcile.py`、`supervisor_loop.py`、`test_supervisor_loop.py`、`ledger_core.py`、`ledger_shapes.py`）的只能标 `advisory`（不进 `verdict` 的 P0/P1/P2）。

直接输出一个合法的 UTF-8 JSON 对象（不要用 Markdown 代码围栏包裹）：

```json
{
  "verdict": "pass" | "fail",
  "findings": [
    {
      "id": "R5-1",
      "severity": "P0" | "P1" | "P2" | "P3",
      "scope": "contract" | "advisory",
      "contract_ref": "DRW-0025/T03 ... 或 AC-198/cX",
      "locus": "path:line",
      "message": "具体问题与可核证据",
      "fix": "最小修复方案"
    }
  ],
  "summary": "简明结论（确认 R4-1 处置、文件行数、收据哈希核对与 P0/P1/P2/P3 计数）"
}
```
