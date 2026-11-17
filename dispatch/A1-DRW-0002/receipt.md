# DRW-0002 rev26 施工收据

STATUS: done

## 交付物

| 项 | 值 |
|---|---|
| 图纸 | `drawings/DRW-0002.md` rev26 / `codist/drawing@7` |
| drawing_hash | `89c02af6a951a370c2d8b2e083148669d12188ead46cd1f5146956cbedfec4fa` |
| md sha256 | `0a1e6ff02deb755a5d44b48b42ff7b8211989615153679e47495455c9b1e28bf` |
| bytes_len | 264450 |
| confirmation.at | `2026-11-17T23:02:25+08:00` |
| 注册 | 督导在真账本注册：`drawing.validated` seq264 |
| PRD pin | rev33 / `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5` |
| ARCH pin | rev19 / `9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d` |
| 评审记录 | `reviews/DRW-0002.rev26.review.json`，conclusion=pass，r1–r6，最终 r6 P0–P3=0 |
| 干跑 | `dispatch/DRW-0002/dry-run.md` 的 `## rev26 干跑`，86/86 步表 |
| 逐命令输出 | `dispatch/A1-DRW-0002/run/dryrun/*.out`（86 份） |

## 门禁

| 命令 | 结果 | 证据 |
|---|---|---|
| `py -m codist.review check --type drawing --root .` | exit 0，`records=ok` | `run/02-review-check.out` |
| `py -m codist.drawing check --stage list drawings/DRW-0002.md` | exit 0，`pass` | `run/01-check-list.out` |
| 副本 `drawing check --stage full` | exit 0，`pass` | `run/04-full-copy.out` |
| 注册后稳定树全量 | 3030 tests **OK**（督导复跑） | 督导通报；副本等价证据 `run/03-unittest-all.out` |

## 计数

| 项 | 数 |
|---|---:|
| tasks / steps | 12 / 86 |
| deliverables | 66（47 既有 + 19 新增） |
| wiring | 24（22 既有 + W-23/W-24） |
| `@7` 迁移清零 | 376 → 0 |
| codex 轮次 | 6（r1 4P1+1P2；r2 2P1+1P2+1P3；r3 1P1+1P2+1P3；r4 1P2+1P3；r5 1P3；r6 pass） |
| 干跑 | 86/86，逐条输出 |
| 全量 | 3030 tests OK |

## 写入范围

- `drawings/DRW-0002.md`
- `dispatch/DRW-0002/dry-run.md`
- `dispatch/A1-DRW-0002/**`
- `reviews/DRW-0002.rev26.review.json`
- `tests/` 的 7 处当前态断言/夹具（report.md 逐条列）

## 明确没有做（本 worker）

- 没有注册：真仓库未跑 `--stage full`，未写 `drawings/DRW-0002.rev26.json`；
  注册由督导完成（seq264）。
- 没有写账本：本轮 0 条 append。
- 没有 Git：0 条 git 命令。
- 没有在真仓库跑 `plan --write`。
- 没有改 PRD、ARCH、其它图纸、账本、`REVIEW-DEBT.json`、`P2-DEBT.json`。
- 收尾轮只写 `report.md` + `receipt.md`，没有再改图纸、测试或评审记录。
