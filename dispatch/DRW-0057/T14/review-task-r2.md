# DRW-0057 / T14 独立代码复审委托（R2，只读、不跑测试套件）

你是独立评审员（`gpt-6.2-astra`）。**严格只读，不修改任何文件，不运行测试套件或任何写盘命令**。

本轮为 R1（`dispatch/DRW-0057/T14/astra-r1.md`）发现的 **3 条 P1 + 1 条 P2** 修复后的定向复审 + 回归边界抽查。

## R1 发现与本轮修复清单（请逐条核对源码）

1. **R1 P1-1（`src/codist/drawing.py` `close_drawing` 锁内 TOCTOU 漏洞）**：
   - 修复位置：`src/codist/drawing.py:1219-1226`。
   - 修改内容：在 `with ledger.locked():` 锁内通过 `closure.read_repo_file(root_p, f"drawings/{drawing_id}.md")` 重读磁盘正本，调用 `parse_document_bytes` 解析并重算 `live_hash`；先用 `live_hash` 调用 `gate_adjudication.verify_drawing_close(...)` 复核同哈希与授权，再校验 `live_hash == drawing_hash(block)`（不一致即抛 `LedgerError("E_FIELD_MISSING: ...", code="E_HEAD_MISMATCH")`），最后再查 `_registered_block` 与 append。
   - 复现回归测试：`tests/test_m10_adjudication.py` C-27（`test_adjudication_bound_to_hash`）新增 2b 场景：先缓存 H1 旧内存块 `stale_h1_block`，再把磁盘 `drawings/DRW-9003.md` 改 1 字节为 H2，随后直接调 `drawing.close_drawing(stale_h1_block, ...)`，断言抛 `LedgerError` 含 `E_FIELD_MISSING` 且零 `drawing.closed` 写入。

2. **R1 P1-2（`tests/test_m10_adjudication.py` C-26/C-27 分裂 root + 债务只测私有 `_disposition`）**：
   - 修复位置：`tests/test_m10_adjudication.py:140-390`。
   - 修改内容：
     - C-26（`test_adjudication_unblocks_same_hash`）与 C-27（`test_adjudication_bound_to_hash`）均收敛到**单一隔离 root（`self.root`）、单一账本、单一图纸、同一条 `E_RUN_DEBT_EXPIRED` 的 `grant.recorded` + `finding.adjudicated@2` 事件链**；
     - 同一事件链依次贯穿四条真实 CLI 入口：`drawing register --stage full` → `drawing close` → `closure check`/`confirm` → `closure_debt.main(["--root", ..., "--milestone", "M10A", "--now", "2026-12-02"])`（不再用私有 `_disposition` 代证）。

3. **R1 P1-3（`src/codist/supervisor_brief.py` `render_brief` 未显式渲染 `rubric_calibrations`）**：
   - 修复位置：`src/codist/supervisor_brief.py:217-222`、`tests/test_m10_adjudication.py` C-29。
   - 修改内容：`render_brief` 的 `adj_items` 新增 `rubric.calibration` 条目（带 `adjudication_seq`、`code`、`artifact_ref`、`reason`，渲染为 `校准：<code> review_wrong <reason>`），并保持 `review_wrong` 不生成 `gate.todo`、不触发 `gate.escalation`、不解除门禁阻断；C-29 增加断言验证渲染输出包含 `校准：E_TEACHING_MISSING review_wrong` 且不含 `待办：E_TEACHING_MISSING`/`升级：E_TEACHING_MISSING`。

4. **R1 P2（`src/codist/gate_adjudication.py` 行数超过目标 360）**：
   - 修复位置：`src/codist/gate_adjudication.py`（现为 **354 行**，≤ 目标 360，≤ 硬上限 400），保持零 I/O、零账本写入、零墙钟、不调 CLI。

## 复审要求

请逐条核对上述 4 项修复是否彻底闭环，并检查修改是否引入新回归：
- 明确给出 `verdict: pass` 或 `verdict: fail`。
- 逐条回复 R1 的 P1-1 / P1-2 / P1-3 / P2 是否已关闭。
- 仍按 `P0` / `P1` / `P2` 列出任何剩余或新发现问题（无则写 `无`）。
