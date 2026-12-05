P0

- **账本哈希链未验证可绕过影响面门。** `ledger_store.events()` 只验 `seq`，不验哈希链和 payload：`src/codist/ledger_store.py:147-149`；派工、里程碑确认、收口直接使用它：`src/codist/dispatch.py:410`、`src/codist/milestones.py:572`、`src/codist/closure.py:571`。篡改 `arch.registered.payload.schema` 为非 `@3` 后，`arch_impact.check_hold` 在 `src/codist/arch_impact.py:985-989` 直接认为未到生效点；`dispatch.once` 会先执行 worker（`src/codist/dispatch.py:460-461`），之后才在写账本时失败。可误放行派工。

P1

- **未发现。** `verify_revert` 的注册、最新 revision、正文 revision、双方 `prd_hash`、语义内容、`major` 矛盾检查顺序完整：`src/codist/arch_impact.py:635-701`。未知 schema 会污染等级：`src/codist/arch_impact.py:127-153, 797-812`。空 legacy 正文存在时会解析并拒绝，文件不存在仍跳过：`src/codist/arch_snapshot.py:140-165`。新增测试均调用了对应真实入口，分支覆盖与声明相符。

P2

- `drawing_arch_pin._drawing_modules` 仍把非法 `modules` 折成空集：`src/codist/drawing_arch_pin.py:147-153`。当前注册路径由 `drawing_schema` 的必填检查及结构短路挡住：`src/codist/drawing_schema.py:465-482`、`src/codist/drawing.py:688-691`，暂未形成 P1，但与派工侧 fail-closed 口径不一致。

测试执行未验证：环境中的 `py -3` 报 `No installed Python found`，本轮结论基于静态检查。

P0=1 P1=0 P2=1