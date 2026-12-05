# PRE-M6 清账轮：范围裁定（2026-11-07，督导）

> 目的：M6 开工前把"现在就能清"的账清掉。判据只有两条：
> ① 不依赖 PRD 升版/评审记录/新图纸就能做完；② 做完能给出可复跑的机器证据。
> 依赖 PRD 升版、评审裁决或大工程的，一律列进"本轮不清"，并写清卡在哪里。

## 1 本轮清（4 项代码 + 3 项只靠复核/记录）

| # | 账 | 现象 | 到期依据 | 清法 | 验收 |
|---|---|---|---|---|---|
| W1 | **影响面 hold 自锁** | 影响记录判 `minor` 且 `affected.milestones` 非空时，`milestones confirm` 被自己挡住——改了 PRD/ARCH 之后**反而无法重确认里程碑**，M6 第一次 PRD 升版必然撞上 | M5 期间发现，顺延 M6；本轮先清 | `milestone_confirm` 点不再因 `affected.milestones` 挡（确认本身是升版后的合法动作）；受影响里程碑改由 `milestone_close` 挡；`impact status` 的通道可用性与 `check_hold` 同源 | 见 `prompt.md` W1 三条正反例 |
| W2 | **豁免到期 = 输入不可用** | `docs/PORTABILITY-EXEMPTIONS.json` 里到期条目让 `portability check` 退 **3**「输入不可用」，报的是"表坏了"而不是"这些路径不再被豁免" | M5 期间发现，到期日已续到 2027-06-30 止血 | 过期降级为 finding（新码 `E_PORT_EXEMPTION_EXPIRED`）：该路径不再被豁免、真实命中照常报；表结构坏（JSON/schema/理由/日期格式）仍退 3 | 见 W2 四条 |
| W3 | **能力基线第二入口** | M5 在 `checklist.py` 里维护 `M5_DERIVED_CAPABILITIES` 8 项，冻结快照 `docs/capability-baseline.json` 事实上变相增长且无记录 | M5 督导裁定：M5 接受，M6 迁回 | 8 项落进基线文件、`frozen_at` 升 `2026-11-07`、删掉代码里的派生清单；棘轮照旧拒未列出的新能力 | 见 W3 四条 |
| W4 | **`claims --reset` 的"操作员确认"是任意非空串** | AC-130 要求"带 `--reset` 重建需操作员确认"，实现只校验非空，写 `--reset x` 也能重建 | M5 复核发现（P2） | 确认值必须符合仓库既有 `operator@<时间或决定号>:<理由>` 形式，否则退 2 且 claims.json 字节不变 | 见 W4 三条 |
| B1 | **跨进程锁测试"缺"** | TODO 记"当前测试只覆盖单进程与 mock" | — | **已存在**：`tests/test_ledger_busy_real.py` 用真实第二进程 `Popen` 持锁，断言 CLI 退 4；TODO 该条过时，按证据勾掉 | `py -3 -m unittest tests.test_ledger_busy_real` 退 0 |
| B2 | **FLOW 心跳自相矛盾** | §4.1 心跳 5 s、§5 tick 2 s 每 tick 写心跳 | M6 | 口径定死：**tick 2 s 是节拍、心跳按"距上次 ≥5 s 才写"节流，二者都不是唤醒机制**；实现随 supervisor 落地（M6），本轮只把口径写进 TODO/设计记录 | 文档一致，无代码 |
| B3 | **`test_cli_install` 文档串与实现不符** | 文档串说"缺 setuptools 只能 skip"，代码是 `self.fail` | — | M5.3 已改 | — |

## 2 本轮不清（写清卡在哪，M6 或更后）

| 账 | 卡在哪 |
|---|---|
| 六处 AC 收紧（AC-08/48/69/70/81/111） | 要改 AC 正文 → PRD 升版 → 首图评审记录 → 重钉 DRW-0002/0001/0005/0014。**W1 清完这条路才通**，但不属于本轮 |
| 17 条评审债 + 评审机器化 + 75 条 REQ 拆分 | M6 本体；要 `review.jsonl`、17 个码、p0–p3 与 `accepted` 裁决 |
| L1 条款级锚点（约 500 条）、28 类事件 payload 形状、分段轮转归档、snapshot | 大工程，需要图纸与实施轮 |
| 引用链 cap / 引用边取 handover 语义 | 到期条件是"下一张引用既有入口的图注册前"；现在没有样本，无法证明 |
| skill 五片、规则块模板、写图 skill 完整化、DSH 接入 | M6 交付内容（接入汇报） |
| `prd confirm` 辅助、`register --json` | M4.5 已定归 M6（作者体验，不阻塞主链） |
| DRW-0002 T11 的 `declarations.created[0].reason` 文案 | 要改已注册图 → 下一次该图 revision |
| `DRAWING.draft.md` 样例补齐 | 要等图纸格式下一次变动 |
| 旧图整仓 `discover` 证据 | 存量图不改；新图已按目标测试模块写 |
| `arch check` 接 drivers/ADR/棘轮 | pre-M4 已决定"不接"（`arch@3` 无这三类对象） |
| M1–M3 的 `event_digest_matches:false` | append-only 预期，不重收口 |
