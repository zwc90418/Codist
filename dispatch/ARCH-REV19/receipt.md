# 回执：ARCH-0001 rev19 补审 + HIST-P2-01 门消费

STATUS: done

## 交付物

| 文件 | sha256 | 说明 |
|---|---|---|
| `reviews/ARCH-0001.rev19.review.json` | `c6a84821e55f9efbd4fbfe7ff4c5fbe57a84c870e0600641b55d0ce6ac34d480` | `codist/review@2`，pass，0 findings，27 项 materials |
| `src/codist/review_debt.py` | `f470de6574b6391229eba12275375ffd9f9fe3f04210edee3cb0025185e7fdb8` | 补审独立类别 + 门消费 |
| `tests/test_review_debt_retro.py` | `8906b8c5f30b0eb256819b127cc1cdd0f5fbdda4ad196fa0475fb2e4d14db6c2` | 28 条补审判定测试 |
| `tests/test_review_debt.py` | `6a7dac9a319aab188627c94d826705e41a379a2e649319e6601d2f5dd62d181c` | 真实仓库 25 条/未清 0 |
| `reviews/REVIEW-DEBT.json` | `61ecaccf94f30836d08f84a3ac41d1d122a9fe2a8a66c537c7dd8c541f6b1345` | 只改 DRW-0017 reason 与 ARCH rev19 status/reason |
| `reviews/P2-DEBT.json` | `abe2d37be0823b68e203456c8067cf8b21cd82dfafa20f124de9e55f43ff78f9` | ARCH-REV19-P2-01 closed；HIST-P2-01 仍 open |
| `dispatch/ARCH-REV19/report.md` | — | 本轮报告（含“裁决后的修订”） |
| `dispatch/ARCH-REV19/receipt.md` | — | 本回执 |

## 绑定事实

- 被评快照：`arch/ARCH-0001.rev19.md`，**90022 字节**，
  sha256 `d1bcb6e4f2e769c083352cb3a9ab00f349748326d96f4f682df2d72f443b4a2f`。
- 上一版快照：`arch/ARCH-0001.rev18.md`，89193 字节，
  sha256 `246fc920e423f828b35f960ff5befc8cb8256fabe146032849de6165d217f1c6`。
- pin：`PRD-0001 rev33` / `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5`
  （= 账本 `arch.registered` seq245 的 `payload.prd`）。
- `arch_hash`：`9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d`。
- 机器轴：`arch / delta / 已完工`；coverage 的 REQ/AC/task 面为空，anchors 15 个。

## 命令与退出码

| 命令 | exit | 证据 |
|---|---:|---|
| `py -m codist.review check --type arch --root .` | 0 | `run/01-review-check.out` |
| `py -m codist.review_debt check --root .` | 0 | `run/02-debt-check.out`（25 条，未清 0 条） |
| `py -m unittest tests.test_review_debt_retro -v` | 0 | `run/03-retro-tests.out`（28 tests OK） |
| `py -m unittest discover -s tests -t .` | 1 | `run/04-unittest-all.out`（2991 tests，1 条已知基线红） |
| `py -m codist.ledger verify --full` | 0 | `run/05-ledger.out`（空输出） |
| `py -m codist.arch check arch/ARCH-0001.md` | 0 | `run/06-arch-check.out`（空输出） |
| `py -m unittest tests.test_review_debt tests.test_review_debt_retro -v` | 0 | `run/07-targeted-tests.out`（39 tests OK） |

全量唯一失败：`tests.test_t12fix2_write_isolation.MilestoneCheckOnCopyTest.test_m6_check_adds_no_prd_resigned_to_copy_ledger`。
该测试文件自身注明被全局 P2 债（HIST-P2-01）挡住、按验收口径保持红；本轮未改该断言，
`HIST-P2-01` 由督导核销。

## 补审裁决后的结果

- 12 条历史图纸记录全部消费：结论 9 fail / 1 pass-with-notes / 2 pass（三值都算已评审）。
- `outstanding` 12 → 0；`REVIEW-DEBT` 25 条一条未删。
- drawing 绑工作稿 `.md`，机器块 `drawing_hash` 与注册事件一致；pin 指向已注册上游且 hash 一致。
- `ARCH-REV19-P2-01` 已修并 `closed`：所有 SHAPE/COVERAGE/UNKNOWN/UNCONSUMED 传到 closure；
  顶层 `/schema`、artifact 缺失/null/非对象、rev 字符串、空/非空 items COVERAGE 都有 gates 断言。
- `HIST-P2-01` 仍 `open`，worker 未动。

## 评审轮次与覆盖披露

- r1：`codex-r1.md`，P0/P1/P2/P3 = 0/0/1/0（工具 pin 丢弃，非 ARCH）。
- r2：`codex-r2.md`（多轮同名覆盖，历史输出不可恢复；当前为最后一轮，快照内容哈希缺口已修）。
- r3：`codex-r3.md`，0/0/0（本轮限定范围）。
- r4：`codex-r4.md`，0/0/2/0（记录材料/exit 与边界负例缺口，已修）。
- r5：`codex-r5.md`，**0/0/0/0**（最终收口）。

## 范围与 Git

- 未写 `arch/`、`prd/`、`drawings/`、`ledger/`、`docs/`、`skills/`。
- 未执行 Git（无 add/commit/checkout/reset/clean）。
- `gates.log` 未写；所有命令输出落 `run/`，`run/04` 已统一 UTF-8 并把主机绝对路径换成 `<abs>`。
