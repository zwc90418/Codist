# R05-A 自评审复审题目（r2）

请只读复审 `F:\codist` 中 R05-A（T02 + T03）针对 r1 评审结论（`dispatch/M8/REPAIR-03/R05A/codex-r1.md`）所做的修复（不要运行全量测试套件）。

本轮修复内容（仍严格落在 `order.json` 授权写集内）：
1. **r1 P1（仓内目录链接盲区）**：`src/codist/worker.py:177-178` 在 `cannot_walk` 中新增 `path.relative_to(root).parts[0].lower() in ("ledger", "reviews", "dispatch")` 判定，任何落在这三个受保护子树下的目录 symlink / Windows junction（即便指向仓内目录）在派发前与收尾校验都记入 `errors` 并触发 `BLOCK_WORKER_DENYLIST`；同时保留无关仓内别名（如 `scratch-alias`）的既有放行行为。已在 `tests/test_worker_entry.py` 补 `test_protected_tree_internal_directory_link_is_blocked`（覆盖运行期新增与派发前预存两阶段，含 `dispatch/DRW-0001` 与 `reviews/linked`）。
2. **r1 P2（`worker.py` 跨平台大小写）**：`src/codist/worker.py:186-188` 统一用 `.lower()` 判定顶层目录名与文件名（`ledger`/`reviews`/`dispatch`/`registry.json`/`.placeholder.json`/`dry-run.md`），兼容大小写不敏感的 POSIX 卷；总行数仍 400/400（+0）。
3. **r1 P2（`slice_digest.py` 超长数字 `ValueError`）**：`src/codist/slice_digest.py:235` 改用字符串去前导零 `m.group(1).lstrip('0') or '0'` 替代 `int()`，已补 5000 位数字回归测试；总行数仍 362/400（+12）。
4. **r1 P2（`drawing_schema.py` Unicode 数字一致）**：`src/codist/drawing_schema.py:76` 改为 `r"ADR-[0-9]{2,3}"`，与 `slice_digest.py` 一致，已补 `ADR-０１` 反例；总行数仍 1011/1011（+0）。
5. **r1 P3（夹具说明过时）**：`tests/change_support.py:119` 注释已同步。

请复核：
1. r1 的唯一 P1 及上述 3 项写集内 P2、1 项 P3 是否彻底闭环，有无引入新回归（特别是 `worker.py` 的 `cannot_walk` 在 `path == root` 或无关别名目录时的边界）？
2. 行数预算与写集/禁写集是否仍然严格合规？
3. 给出 r2 最终 P0 / P1 / P2 / P3 计数（3 项授权写集外的同步项如仍未授权修改，请明确标注为外部阻塞/待授权同步）。
