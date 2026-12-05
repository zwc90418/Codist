# C10-D5 只读评审（r1）

仓库根 `F:\codist`。评审 `docs/TODO.md:240` 的债修复：引用依赖边改为按 `ref.revision` 取
handover，并恢复 `drawings/archive/DRW-0002.rev21.md`。**只读**：不改文件、不跑全量、不写 Git。

## 改动范围

- `src/codist/drawing_inputs.py`：
  - `_read_referenced_drawing` 的 `content["handover"]` 从 `markdown`（当前主 md）改为
    `contract if contract_ok else None`（被引用 revision 的主 md 或归档；核不过 fail-closed `[]`）；
  - `_read_referenced_drawing` / `_trusted_handover` docstring 同步。
- `drawings/archive/DRW-0002.rev21.md`（新增，212290 字节，从 git `10b7f00:drawings/DRW-0002.md`
  逐字节恢复）。
- `tests/test_entrypoint_reference.py`：新增 `_advance_registered_markdown` 与两条回归
  （钉 revision 的 handover 生效；无快照时 `[]`）。

用 `git diff` 与 `git status --short` 核对；收据在 `dispatch/C10-D5/run/`。

## 要挑的问题

1. **语义**：`contract_ok` 为 False（主 md 升版且无归档 / 归档 hash 不符）时 handover 是否
   fail-closed 为 `[]`？`artifact_ok` 为 True 但 `contract_ok` 为 False 时是否仍泄漏旧
   handover？有没有路径拿当前主 md 当依赖边证据？
2. **身份核验**：`_trusted_handover` 是否仍要求 `drawing_id == expected_drawing_id` 且
   `(id, rev)` 的 `drawing.validated` hash 匹配？外来块/未注册块是否仍被拒？
3. **归档真实性**：`drawings/archive/DRW-0002.rev21.md` 的 `revision`、`drawing_hash` 是否等于
   账本 seq99；文件是否含机器绝对路径/主机名（portability 面）；是否只是复制而没有篡改。
4. **回归测试强度**：两条新测试在旧实现上是否真的会失败？`_advance_registered_markdown`
   构造的 rev22 事件/产物是否自洽（json_hash/drawing_hash）？有没有断言被弱化，
   例如只断言“不等于新值”而没断言“等于旧 revision 的 handover”？
5. **既有契约**：`test_artifact_wins_and_markdown_supplies_handover`、
   `test_historical_snapshot_restores_contract_after_main_md_advances`、
   `test_unregistered_markdown_handover_is_empty` 是否仍原样通过？
   `load_registered_entrypoints` 的“取最新 revision”口径是否未被改动？
6. **外部行为**：`DRW-0001/0002/0005/0012` 的 `--stage full` 是否都退 0（尤其 DRW-0005 的三条
   `ref{DRW-0002,21}` 无 `ref.reason`）？`drawings/REGISTRY.json` 是否未被改写？

## 结论

只输出 P0/P1/P2 或 `REVIEW: pass`；最后一行必须是 `REVIEW: pass` 或 `REVIEW: block`。
