# C10-B1 只读评审（r2，窄范围）

上一轮 r1 的唯一 block 理由是“工作区 `git status` 不是只有 B1 文件”，并明确“B1 允许的代码改动
范围本身没有发现越界”。当前工作区还包含**另一个独立制品** `arch/ARCH-0001.md`（ARCH rev22，
正在单独评审）以及其它任务的 dispatch 目录——它们不属于 B1。

请**只**评审 B1 的代码改动，不要因工作区混合状态再 block：

- `src/codist/drawing_relations.py`
- `src/codist/sources_model.py`
- `src/codist/drawing_arch_pin.py`
- `src/codist/drawing_inputs.py`、`src/codist/drawing_readers.py`、`src/codist/arch_snapshot.py`
  中属于 B1 的新增 reader
- `src/codist/sources_inputs.py`（新增）
- `tests/test_drawing_relations.py`、`tests/test_sources.py`、`tests/test_drawing_arch_pin.py`

## 要复核的点（r1 未提出的）

1. 六个读点是否都不在 service 层直接 `read_text`/`read_bytes`；新 reader 是否只搬 I/O。
2. 行为等价：`_is_repo_drawing`/`_check_dry_run` 顺序、coverage 缺失 vs `null` vs 坏 JSON、
   anchors 纯函数、`read_review_bytes` 透传 `OSError` 且不重编码。
3. 测试新增 6 项是否覆盖上述失败面；有无断言被弱化。
4. `arch check` 的 6 条预期错误（3 unmapped + 3 import input）之外无新增。

**不要**把 `arch/ARCH-0001.md`、`docs/TODO.md`、`docs/HANDOFF-C10.md` 或其它 `dispatch/` 目录
算作 B1 的改动范围。

只输出 P0/P1/P2 或 `REVIEW: pass`；最后一行必须是 `REVIEW: pass` 或 `REVIEW: block`。
