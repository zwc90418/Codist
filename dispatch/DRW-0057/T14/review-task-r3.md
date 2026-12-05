# DRW-0057 / T14 独立代码复审委托（R3，只读、不跑测试套件）

你是独立评审员（`gpt-6.2-astra`）。**严格只读，不修改任何文件，不运行测试套件或任何写盘命令**。

R2（`dispatch/DRW-0057/T14/astra-r2.md`）已关闭 P1-2、P1-3、P2，仅剩余 1 条 P1：

## 剩余 P1 的定向修复（请核对源码）

- **问题**：R2 指出 `src/codist/drawing.py` `close_drawing` 锁内在 `disk_raw is None`（磁盘 `drawings/<drawing_id>.md` 被删、重命名或不可读）时回退到 `drawing_hash(block)`，可能允许旧内存 H1 绕过复核并写入 `drawing.closed`。
- **修复位置**：`src/codist/drawing.py:1219-1226`、`tests/test_m10_adjudication.py` C-27（2c 场景）。
- **修复内容**：
  1. `live_hash = "" if (disk_raw is None or disk_block is None or disk_errs or disk_block.get("drawing_id") != drawing_id or disk_block.get("revision") != revision) else drawing_hash(disk_block)` —— 不再在 `disk_raw is None` 时回退到传入内存块 `drawing_hash(block)`。
  2. 先把该 `live_hash` 传入 `gate_adjudication.verify_drawing_close(...)`：凡存在 `@2` 门禁裁决（或指定 `adjudication_seq`）而磁盘正本缺失/不可读/身份不符/改字节，`live_hash` 为 `""` 或新哈希，`decide` 均拒绝并抛出 `LedgerError`（含 `E_FIELD_MISSING`）。
  3. 紧随其后检查 `if (disk_raw is not None or (root_p / "drawings").is_dir()) and live_hash != drawing_hash(block): raise LedgerError(...)`，确保任何真实工作区（存在 `drawings/` 目录）中磁盘正本被删除、重命名或不可读时，即使无 `@2` 裁决也不得回退旧内存哈希写入 `drawing.closed`。
  4. C-27 新增 2c 负例：先删除磁盘 `drawings/DRW-9003.md`，再传入旧内存 H1 块调用 `drawing.close_drawing(stale_h1_block, ...)`，断言抛 `LedgerError` 含 `E_FIELD_MISSING` 且零 `drawing.closed` 写入。

## 复审要求

请只读核对上述修复是否彻底关闭 R2 剩余 P1 且无新回归，给出明确 `verdict: pass` 或 `verdict: fail`，以及 `P0` / `P1` / `P2` 列表。
