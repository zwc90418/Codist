STATUS: done

# DRW-0016 / T06 报告：影响面通道④在 milestone_confirm 可达

## 结论

T06 的三条证据全部 exit 0。实现未改动；本轮补完了
`tests/fixtures/audit/grant-channel/`：

- 补齐 `prd/PRD-0001.md` + `prd/PRD-0001.rev1.json` + `prd/REGISTRY.json`；
- 补齐 `arch/ARCH-0001.md`（+ rev1 快照）+ `arch/impacts/PRD-0001.rev1__ARCH-0001.rev1.json`；
- 补齐夹具自带 `ledger/`（`prd.registered` seq1 + `arch.registered` seq2，哈希链自洽）；
- 原样保留 `arch/grants/GRANT-001.json`（`scope.milestones=["M6"]`、`expires_at=2026-12-31`）。

`py -m codist.impact status --root tests/fixtures/audit/grant-channel` 从
`E_IMPACT_MISSING` 退 2，变成 **exit 0**，通道表第 4 行明确打印
「通道④ operator 授权的独立任务：可用」。`hold=True` 仍是 `major` 的预期阻塞，
授权只放行命中项，不把影响面改成 `none`。

## 证据表

| 证据 | 命令 | 退出码 | 输出 |
|---|---|---|---|
| C-01 AC-134/N1 | `py -m unittest tests.test_audit_impact_channel -v` | 0（8 tests） | `run/01-impact-channel.out` |
| C-02 AC-134/N1 | `py -m codist.impact status --root tests/fixtures/audit/grant-channel` | 0（通道④ 可用） | `run/02-grant-status.out` |
| C-03 AC-134 | `py -m unittest tests.test_audit_fixes.WaiverGrant -v` | 0（3 tests） | `run/03-waiver-grant.out` |
| 全量套件 | `py -m unittest discover -s tests -t .` | 0 | `../T04-T06/run/90-unittest-all.out`（`Ran 2777 tests` / `OK`） |
| 合批门 91–97 | plan / claims / registry / drawing16 / prd / review-debt / doctor | 全部 0 | `../T04-T06/run/91..97-*.out` |

完整 `status` 通道表前后对照、夹具文件清单、账本 HEAD/事件 hash 见 `receipt.md` §2–§3。

## 自评审

| 轮次 | 文件 | P0 | P1 | P2 | P3 |
|---|---|---|---|---|---|
| r1 | `../T04-T06/codex-r1.md` | 0 | 0 | 0 | 1（T05 文档表述；与本任务无关） |
| r2 | `../T04-T06/codex-r2.md` | 0 | 0 | 0 | 0 |

r1 评审对 `grant-channel` 的只读核验结论：HEAD 与事件链一致、PRD hash 三方一致、
ARCH `content_digest` 与事件一致、impact 记录 pair/major/M6/diff_sha256 自洽、
夹具自带 ledger 且没有绝对路径/盘符/`..`/链接、授权未过期。`gates.log` 的 sha256
经评审复核一致（评审未重跑测试）。

## 已知边界

1. **任务书要求第三条账本事件 `arch.impact.recorded`**：`codist.ledger_core.EVENT_TYPES`
   里没有这个类型；影响面记录是 `arch/impacts/*.json` 文件，不是账本事件。夹具写两条合法
   事件 + 记录文件，没有伪造事件类型。r1 评审判定可接受。
2. `impact status` 的授权过期判定使用墙钟。夹具授权到期是 `2026-12-31T23:59:59+08:00`，
   本轮（2026-11-14）未过期；**该日期之后**若不注入 `--now`，C-02 会因授权过期而退 2。
   夹具保留现有授权是任务书要求，未把到期日改远。
3. 探针/夹具生成器在 `dispatch/DRW-0016/T06/make_fixture.py`；重跑会重建夹具，但保留
   `GRANT-001.json` 原字节。生成器只写夹具根，不指向真实账本。

## 没碰的目录 / 没 Git

没碰 `src/`、`prd/`、`arch/`、`drawings/`、真实 `ledger/`、`reviews/`、`skills/` 与既有测试；
没 Git（没有 add / commit / reset / checkout / clean）。
