P0=0 / P1=1 / P2=1

1. **@6 契约：通过。**  
   `src/codist/declarations.py:29` 将 `LATEST_SCHEMA` 设为 6，`src/codist/drawing_schema.py:403` 仅 @6 要求 `architecture.arch`；@5 出现该字段仍由 `E_FIELD_UNKNOWN` 拒绝。`arch_id`、正整数 `revision`、64 位小写 hash 均有形状校验（`src/codist/drawing_schema.py:417`）。

2. **三方 hash：存在 P1。**  
   正常路径确实核对 pin、事件和当前正文（`src/codist/drawing_arch_pin.py:147`、`src/codist/drawing_arch_pin.py:193`）。但 `_distinct_hashes()` 会忽略缺失或非字符串 `arch_hash`（`src/codist/drawing_arch_pin.py:71`）。若同一 `(arch_id, revision)` 有一个合法事件和一个缺少 `arch_hash` 的事件，仍可能得到单一 hash 并放行。

   → 建议：任一匹配事件缺少合法 64 位小写 `arch_hash` 时直接报 `E_ARCH_PIN_HASH`，并补回归测试。

3. **stale 语义：通过。**  
   旧 pin 先核旧 revision 的事件 hash；stale 后正文核的是当前最新事件和当前正文（`src/codist/drawing_arch_pin.py:167`、`181`），没有用今天正文否定历史 pin。`E_ARCH_STALE` 是 block。

4. **集合判：通过。**  
   模块只检查 `id ∈ ARCH.modules`，层检查六层闭集；没有要求 component/layer 逐模块相等。实现也没有退化成只查模块 id（`src/codist/drawing_arch_pin.py:225`）。

5. **@5 兼容：通过。**  
   实测 9 张老图的 `check_file(..., stage="list")` 和 `audit_drawing()` 均为 0 findings；@5 未跑 pin，`as_if_schema` 为 `codist/drawing@5`。@6 使用 `audit_version()` 进入 @6（`src/codist/drawing_audit.py:58`）。

6. **check_registration：通过。**  
   `registered=registered_ids(root)` 已传入 `handover_map`（`src/codist/ownership.py:992`），新增测试覆盖“登记目标正文是未注册草稿”的场景。

7. **OWNERS：有 P2 误用面。**  
   默认路径确实按 path 合并且不减少条目（`src/codist/ownership.py:1027`）；回归测试也检查了单图 check 前后条目数。`merge=False` 仍是公开参数，可被误用来覆盖全局表。

   → 建议：将重建路径收为私有 API，或要求显式 rebuild 入口/能力校验。

8. **测试：部分通过，无法宣布全量 OK。**  
   新增 schema、pin、stale、audit、OWNERS 测试均有实质断言；纯结构相关测试 8/8 通过。全量 unittest 在当前只读环境中因无可用临时目录和 `ledger/.lock` 权限失败（654 errors、5 failures），属于环境限制，不能据此判定代码全量通过。

9. **边界：通过。**  
   未发现对 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/ARCH-0001.md`、账本或 Git 的改动；改动集中在实现、测试、文档及 `dispatch/M3/A5/`。

阻断项：`src/codist/drawing_arch_pin.py:71` 的缺失 `arch_hash` fail-open 是 1 个未处置 P1。未发现 P0。