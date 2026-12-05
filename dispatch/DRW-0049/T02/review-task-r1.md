# 只读评审：DRW-0049 / T02（`arch.line_limit` 配置面 + 追加等值门）

只读，不跑测试，不改文件。仓库 `F:\codist`。图纸 `drawings/DRW-0049.md` 现为 rev7；实现见 `dispatch/DRW-0049/T02/report-r3.md` 与源码。

## 本轮实现

1. `agents_config.parse` 放行 `arch` 段（可选深验回调透传异常）。
2. `arch_review.resolve_line_limit(section, *, non_exempt_max=0)`（domain，纯函数）统一"配置 → 生效行限"的判定；`arch_headroom.validate_arch_section` 改为薄委派。
3. `arch check` 读配置、打印 `arch.line_limit`（文本与 JSON）、非法配置启动拒并给 `fix`、`non_exempt_max` = 不在棘轮基线内的源文件最大实测行数。
4. `ledger_store._approve_ratchet` 追加 `ratchet.allocated` 时要求 `payload.limit == resolve_line_limit(section, non_exempt_max=0)`，不等即拒、不落事件。
5. `ledger_core` 的占位判据排除 `allocation.at >= grant.expires_at`（反例 D 的广义结论）。

## 重点判这五条

1. **c6**：运行时改配置后，`arch check` 是否真的按新生效行限复核逐文件增长；历史基线是否仍按固定 400 口径、未被重算。
2. **c7**：负数/非整数/布尔/浮点/显式低于非豁免下界，是否都被**启动**拒且给可执行 `fix`；已登记历史超限锚（有 owner）是否确实不抬高下界；**缺省 400 与显式 400 的差别**是否正确。
3. **追加门**：`non_exempt_max=0` 的口径是否真的不构成绕过——即"配置 399（低于启动下界）时，启动拒但等值追加通过"这件事，会不会让一条本不该存在的额度被记入账本、并在日后配置调高时生效。
4. **反例 B/D**：B 的红转绿是否只覆盖新写；D 的占位排除是否在追加与回放两端一致。
5. **分层**：io（`ledger_store`）→ domain（`arch_review`）是否真的无环；`arch_headroom` 的薄委派有没有留下两份判据。

## 输出

```
## 结论
（accepted / accepted-with-notes / rejected）

## c6 / c7 / 追加门 / B-D / 分层
（逐项：通过 / 不通过 + file:line）

## 反例（若有，给完整序列）
## 必须继续修的清单（标：AC-210 文本依据 / 超出文本）
```

以 `AC-210 c1–c7` 的**文本**为准。已知且已披露的四条局限（无可信量测快照、未收口跨段借用、11 条历史事件缺 `limit` 回落、用额记拆分债留收口面）不要重复报，除非能给可实际利用的反例。
