# M3 前置决策与债务册（2026-11-04）

> operator 2026-11-04 确认；本文件是 A1 的决策记录，执行细节见 `dispatch/M3/ROADMAP-2026-11-04.md`。

## 1 决策

| # | 决策 | 来源 |
|---|---|---|
| D1 | ARCH 走 **A**：`arch@2` 钉 PRD + `drawing@6` 加 `arch{id,rev,hash}`，新注册 fail-closed；老 9 图保持 `@5` | operator “选A” |
| D2 | review 机制留 **M4**；M3 的 REQ-78–81 用“人工清单 + codex 收据”，不建 `review.jsonl`；需要 review 时督导手动派 codex | operator “可以继续放在M4…手动派工review” |
| D3 | M2 的 ARCH 残债按 **“M2 已知缺口、M3 关闭”**；不重开 M2、不移动 REQ-82–88 | operator “按你的建议来” |
| D4 | `E_ENTRY_RELABELED` **扩到“同 CLI 不同子命令”** | operator “扩到同 CLI 不同子命令” |
| D5 | P2 的 `ref rev25` / T03 / `expected` **现在做**（A6b），三图升 `@6` 并重收口 M1/M2 | operator “现在做” |
| D6 | 账本一次批：A3 2 + A4 1 + A6b 8 + B1 3 + B6 1 = **15 条**；A1 的 `milestones.confirmed` 默认不写（记为已知缺口，A6b 重收口时可选择 +1） | operator “全部一次性批” |

## 2 派工与评审方式

- 每轮起一个 DSH 新会话（`codist.dsh_bridge new`），一个会话完成一轮。
- 该会话自己调 codex 做只读 review：模型 `gpt-6-astra`，`-c model_reasoning_effort="high"`；**不是** `gpt-6-astra-high`。
- review 出 findings 由同一会话继续改，直到本轮无 P0/P1（目标是无 findings）；完成后写报告并通知督导。
- 督导确认报告/证据后，再派下一轮。
- worker 不写 Git、不写账本、不改 `drawings/**`、`prd/**`、`reqdiscuss/**`；注册、账本、提交由督导做。

## 3 Pre-M3 债务册（与 ROADMAP 对齐）

| # | 项 | 轮次 | 验收 |
|---|---|---|---|
| 1 | claims 条款级（REQ-76，1129 条） | A2 | `claims check --strict` 0；`sources check` 0 |
| 2 | CLI 家族扩（E_ENTRY_RELABELED） | A6a | 正/反例测试；9 图 audit 不受误伤 |
| 3 | DRW-0002/0003 ref rev25 → rev28 | A6b | 两图 `@6` + audit 0 |
| 4 | DRW-0001 T03 收据 + expected 绑 run | A6b | rev28 audit 0 |
| 5 | check_registration 候选稿时序 | A5 | 回归测试 + 实际多图起草无假 E_OWNER_DUPLICATE |
| 6 | ARCH 未注册 + 42/67 模块 | A4/A5 | `arch.registered` 1 条；`arch check` 0 |
| 7 | REQ-74 三条 + `--help` | A3 | DRW-0004 rev5；audit 0 |
| 8 | AC-02/AC-61 | A1 记录 | AC-61 M3 收口补验；AC-02 M5 |
| 9 | L1.5 四条 / discover 误拒 | B4/B5 | 按需评估 |
| 10 | review 机器化 | M4 | M3 收口记录为已知缺口 |
| 11 | `milestones.confirmed` rev17 | A6b 可选 | 默认记为缺口 |
| 12 | 工作区未跟踪文件 | A1 | 提交后 `git status` 干净 |

## 4 预算与红线

- 账本 15 条（见 D6），每轮写前报实际 seq；不写重复事件。
- 不删 AC/交付物、不缩 scope、不放宽检查；M1/M2 冻结，任何已注册图升版都要 operator.override（A3/A6b 已在授权内）。
- 不重启/停 DSH；不读/打印凭据；不 force push。
