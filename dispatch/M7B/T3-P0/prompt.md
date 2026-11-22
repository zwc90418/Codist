# M7B T3-P0：先修强门绕过与输入完整性

只改 T3 写集；不碰 T1/T2/T0/PRD/ARCH/drawings/ledger/reviews/OWNERS/ratchet/Git，不调用 codex。上一轮 T3 的 5 个新测试已过，但 astra 判 **P0=1（四点位可绕过 @2）+ P1-1（输入清单不完整）**；本轮先修这两条，P1-2..P2 留 `draft-report` 未决项。

## 必读

- `dispatch/M7B/T3/review/codex-r1.md` 的 P0 与 P1-1
- 当前 `impact_cone.py`、`impact_cone_inputs.py`、`impact_points.py`、`arch_impact.py`、`tests/test_impact_cone.py`

## 修 P0

1. 四点位（`milestone_confirm`/`drawing_register`/`dispatch_request`/`milestone_close`）在进入通道与 grant 判定**之前**，若当前新对存在修改/删除 REQ/AC，必须要求 `schema=codist/impact@2`；否则 `E_IMPACT_HOLD`。不得用 `major`、grant 或 `degraded_unknown` 放行“缺 @2”。
2. `codist.impact record --write` 不得再给适用新对写 `@1`；历史 `@1` 只读。`prd/arch register` 仍不因下游影响面阻塞。
3. 补真实旧 CLI 回归：缺 @2 的四点位全部 `E_IMPACT_HOLD`；有 @2 且 `complete` 时局部放行；有效 grant 只放行 scope，不替代 @2。

## 修 P1-1

4. `impact_cone.compute` 的 input 清单必须显式包含“上一对 + 当前对 + 记录时刻全部最新已注册图纸”，不能只列当前对，也不能让单版本同时当基线/当前。
5. 记录时绑定账本位置/上一对；缺基线、删图后重算哈希、少列图纸必须拒绝。补“删基线/删一张图后哈希不同且拒”的测试。
6. 用真实 T0 记录/真实账本截面或隔离临时根；不得把未注册 T0 账本伪造成已注册。

## 验收

```text
py -3.12 -m unittest tests.test_impact_cone -v
py -3.12 -m unittest tests.test_arch_impact_diff tests.test_impact_prd_readonly tests.test_impact_matrix tests.test_layers -v
py -3.12 -m unittest discover -s tests -t .
```

三模块行数 ≤300/200/350，`arch_impact` 净增 ≤0；真实仓 `check --pair` 若仍因 T0 未注册 `E_IMPACT_CONE_MISMATCH`，如实记录。
写 `dispatch/M7B/T3-P0/fix-report.md`，更新 `T3/draft-report.md`；回复 `T3P0_DONE` 或 `BLOCKED`。
