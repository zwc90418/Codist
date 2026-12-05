# C2 收据：DRW-0020 / DRW-0021 rev2

STATUS: done

| 项 | DRW-0020 | DRW-0021 |
|---|---|---|
| rev2 `revision` | 2 | 2 |
| `drawing_hash` | `b0fbcd5f0cdf004b33d9ade6aa5a711ea6144b8add95e288040b87271a3daf82` | `d253d48a141104210125149e847d5387ed54c9ce445becc4968cbe40b2417a4a` |
| 文档字节 sha256 | `c28fccac9f649a9dd0f61c375f7883bd881eed99bd282162b8a19588ff7f067e` | `3261620b034028e5f1542ab4aa5ed2d55c1beb98382a595aec6f483b9fe53fb0` |
| 文档字节数 | 110816 | 96345 |
| 评审记录 | `reviews/DRW-0020.rev2.review.json` | `reviews/DRW-0021.rev2.review.json` |
| 评审结论 | pass（0 findings） | pass（0 findings） |
| 评审三轴 | delta / 已出图未开工 / rev2 | delta / 已出图未开工 / rev2 |
| 干跑记录 | `dispatch/DRW-0020/dry-run.md` 的 `## rev2 干跑` | `dispatch/DRW-0021/dry-run.md` 的 `## rev2 干跑` |
| 干跑缺口 | rev1 12 条 + rev2 新增 13；13 条全部有处置行 | rev1 12 条 + rev2 新增 13；13 条全部有处置行 |
| 干跑步骤 | 22 步（5 red / 17 green，均退 1） | 23 步（6 red + 13 被测类 green 退 1；4 条 CLI/夹具 green 退 0） |
| 自评审 | `dispatch/DRW-0020/codex-r2.md`：0/0/0 pass | `dispatch/DRW-0021/codex-r2.md`：0/0/0 pass |

## 顺序（C②）

- rev2 评审记录 `at`：`2026-11-17T01:18:22+08:00`
- rev2 干跑 `at`：`2026-11-17T01:18:48+08:00`
- 评审早于干跑；干跑早于督导注册。账本末条 `seq=249`（`operator.override`），
  最后一次 `milestones.confirmed` 是 `seq=248`；两图 rev2 均无 `drawing.validated`。
- 干跑在 `%TEMP%\codist-dryrun-20261117-011832` 隔离副本内执行，cwd 始终在副本；
  真实 `ledger/current.jsonl` 前后 sha256 均为
  `304c5e25f74cdbe39b2ca852551fdb0be0cf7eee7e7806901c31a0c59338a142`。

## 评审与复审轮次

- DRW-0020：codex `gpt-6-astra`/`high`/read-only，r1 直接 `0/0/0` pass。
- DRW-0021：r1 给 1 条 P2（开头引用块把未落盘干跑写成事实）→ 修 → 复审 `0/0/0` pass。
- 自评审：0020 r2b `0/0/0`；0021 r2 首轮 `P1=1 P2=2` → 逐条修 → r2b `0/0/0`。
- 评审记录形状：`py -m codist.review check --type drawing --root .` 退 0。

## 测试计数

- `run/04-unittest-all.out`：`Ran 2991 tests`，`FAILED (failures=15)`。
- 1 条是派工前基线已有的 `t12fix2`；14 条是 rev2 未注册造成的派生状态（progress 6、impact 2、
  latest-registered 1、next-action 1、review-debt 3、handover 1）。没有一条是评审记录形状/绑定失败。
- 详见 `report.md` §7；handover 那条是 rev1 既有的 handover 口径，需督导另行裁决。

## 边界声明

- **没注册**：未跑 `drawing check --stage full`；`drawings/REGISTRY.json` 未改；无 rev2 `drawing.validated`。
- **没 Git**：没有 `add / commit / reset / checkout / clean`。
- **没碰账本**：没有写 `ledger/`；真实账本 sha256 前后相同。
- **没碰**：`prd/`、`arch/`、其它图纸、`reviews/P2-DEBT.json`；没有伪造命令输出；`run/gates.log` 未写。

## 证据

- `run/01-check-0020.out`：DRW-0020 `--stage list`，exit 0 / `pass`
- `run/02-check-0021.out`：DRW-0021 `--stage list`，exit 0（仅 rev1 继承的 `W_*`）
- `run/03-review-check.out`：review check，exit 0 / `records=ok`
- `run/04-unittest-all.out`：2991 tests / 15 failures（见上）
- `run/05-dryrun-results.json`：45 条步骤的 cmd/exit/输出原文
- `run/06-rev2-hashes.json`：两图 rev2 的 `drawing_hash` 与字节 sha256
- `run/07-codex-0020-r1.md`、`run/08-codex-0021-r1.md`、`run/09-codex-0020-r2.md`、`run/10-codex-0021-r2.md`：
  codex 原始输出（首轮/复审）
