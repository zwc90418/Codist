**结论：R29 触发写集阻塞，已按指令停手并落盘 [blocked-r29.md](file:///F:/codist/dispatch/DRW-0056/T02/blocked-r29.md)**（`STATUS: blocked` / `PROPOSE: repair`）。未修改任何源码、测试、图纸、账本、ARCH 或 `reviews/` 文件，未 commit，未自发评审。

### 阻塞原因（卡在哪个对象的哪条规则）

- **冲突规则**：R29 写集禁止修改 [review_store.py](file:///F:/codist/src/codist/review_store.py)（该文件亦不在 [DRW-0056.md](file:///F:/codist/drawings/DRW-0056.md#L432-L438) T02 `declarations.writes` 内），同时要求「一次操作一次读取」且「不要复制一套注册规则」（`AGENTS.md` R3/R4）。
- **代码事实**：核对 [review_store.py](file:///F:/codist/src/codist/review_store.py) 全部接口后，**没有任何函数支持接收已读 `raw: bytes` 或返回读取到的 `raw: bytes`**：
  - `registered_content_hash`（[review_store.py](file:///F:/codist/src/codist/review_store.py#L559-L608)）无条件在 `_verify_content`（[L733-L814](file:///F:/codist/src/codist/review_store.py#L733-L814)）、`_registered_{prd,arch,drawing}_hash`（[L366-L501](file:///F:/codist/src/codist/review_store.py#L366-L501)）与 `_milestone_content_hash`（[L611-L677](file:///F:/codist/src/codist/review_store.py#L611-L677)）内部读盘并丢弃字节；
  - `read_registered`（[review_store.py](file:///F:/codist/src/codist/review_store.py#L1002-L1045)）在 L1030 读盘后丢弃 `data`，只返回 `{label, sha256, bytes_len, path}` 且不校内容哈希；
  - `registered_upstream_pins` / `plan_binding` / `binding` 同样直接读盘并丢弃字节。
- **二难**：调用现有 `review_store` 接口必然对同一制品至少读盘两次（破坏单读不变量、`test_pin_snapshot_read_once` 与 R28 P1-3 TOCTOU 修复）；绕开它则必须在 [review_checks.py](file:///F:/codist/src/codist/review_checks.py) 中复制四类制品的整套注册校验规则。

### 精确最小接口与预算影响（详述见 [blocked-r29.md](file:///F:/codist/dispatch/DRW-0056/T02/blocked-r29.md)）

1. **`verify_registered_bytes(root, kind, artifact_id, revision, raw, *, path=None) -> str`**：复用 `review_store` 唯一注册规则（账本 + 注册表 + 四类内容校验），直接校验调用方已读 `raw`，不再读制品文件。
2. **`read_registered_bytes(root, kind, artifact_id, revision, *, verify_content=False) -> dict[str, Any]`**：单次读盘返回 `{label, path, sha256, bytes_len, raw[, content_hash]}`；`verify_content=True` 时对同一缓冲区调用 `verify_registered_bytes`；既有 `read_registered` / `registered_content_hash` 100% 向后兼容。
3. **行数影响**：合并 [review_store.py](file:///F:/codist/src/codist/review_store.py#L366-L501) 与 [L733-L814](file:///F:/codist/src/codist/review_store.py#L733-L814) 现有 218 行重复校验后，预计 `review_store.py` **净减约 80–100 行**（`1293 → ~1190–1215`，低于 `arch/ratchet.json` 基线 `1293`，零 ratchet 增长）。

### 可执行的下一步

- 结算写集将 `src/codist/review_store.py`（净增 ≤ 0）纳入 T02 写集（按需一并决定是否放开已在 T02 写集内的 [review_model.py](file:///F:/codist/src/codist/review_model.py#L246-L280) 透传 `raw`，使已注册版本重评路径亦严格单读），即可在下一轮一次性完成 R29 全部重构与验收（旧策略两类收据已核实可由 `93d35d70` 真实旧实现固定，非阻塞）。
