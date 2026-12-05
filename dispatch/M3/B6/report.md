# B6 报告：M3 收口（2026-11-05）

## 0 结论

- **M3 已收口**：`milestone.closed` **seq164**（首次）与 **seq165**（修掉证据非确定性后重收口，append-only）。
- `closure check --milestone M3 --json`：**`ok:true`、`gaps:[]`、`event_digest_matches:true`**（digest
  `eb628d845e8f0087350e20cc856067e1568730083cd40ea9a697a6effbb06164`）。
- 全量 **1797 tests OK**；12 张图 `audit` 全 0；`arch check` 0；`prd_revision scan` 0；
  `claims check --strict` 0；`sources check` 0；`plan --check` 0；`ledger verify --full` 0。
- M1/M2 的上一次收口事件（seq159/160）仍是 `ok:true`/`gaps:[]`；`event_digest_matches` 因后续
  M3 事件为 `false`（内容摘要仍匹配，未重收口、未追加事件）。

## 1 M3 对象

| 图 | scope | 收口证据 |
|---|---|---|
| `DRW-0011` | REQ-06/07/09/10；AC-10/11/12/14/15 | `dispatch/DRW-0011/T05/receipt.md`；B3 report |
| `DRW-0012` | REQ-34/35/36/38/40；AC-44/50/51/52/53/56 | `dispatch/DRW-0012/T06/receipt.md`；B4 report |
| `DRW-0013` | REQ-63/66/68/78/79/80/81/89；AC-82/85/87/97/98/99/100/108 | `dispatch/DRW-0013/T07/receipt.md`；B1c-fix P0/P1/P2=0 |

17 条 M3 REQ 全部被三张图 `scope.req_refs` 覆盖（`closure check` L0 `counts.reqs` 与 plan 一致）。

## 2 收口事件与预算

| seq | 事件 | 说明 |
|---|---|---|
| 164 | `milestone.closed M3` | 首次收口，digest `3df2dc6a…` |
| 165 | `milestone.closed M3` | 重收口：`flow note post` 的 stdout 打印随机 `note_id`/`at`，导致证据摘要每跑一次都变；改为稳定输出后重收口，digest `eb628d84…` |

M3 预算内（seq150–165）实际 **16 条**：A3=2、A4=1、A6b=8、B1=3、B6=**2**（计划 1，重收口 +1）。
超出 1 条的原因就是上面的证据非确定性；不重收口则 `event_digest_matches:true` 不可达。

## 3 验证命令（本轮实跑）

| 命令 | 结果 |
|---|---|
| `py -m codist.closure check --milestone M3 --json` | 0；ok true / gaps [] / digest matches true（seq165） |
| `py -m unittest discover -s tests` | **1797 tests OK** |
| `drawing audit <每张图>` | 12 张全 0 |
| `py -m codist.arch check arch/ARCH-0001.md --root .` | 0 |
| `py -m codist.prd_revision scan --root .` | 0 / pass |
| `py -m codist.claims check --strict` | 0 |
| `py -m codist.sources check` | 0 |
| `py -m codist.plan --check` | 0 |
| `py -m codist.ledger verify --full` | 0 |

## 4 人工记录

`dispatch/M3/manual.jsonl` 覆盖 M3 全部 9 条 manual AC（AC-11/14/15/44/50/51/52/53/56），
每条有 owner/due/by/at/evidence/status=verified；`checklist.check_manual(root,"M3")` 0 findings。

## 5 已知缺口（不在 M3 关闭）

1. **review 机器化（REQ-72/14/15/17/57）**：M4；M3 用 `reviews/PRD-0001.rev17.review.json` 临时容器 +
   codex 收据，未建 `review.jsonl`。
2. **M1/M2 `event_digest_matches`**：seq159/160 之后又追加了 M3 事件，当前为 false；按“不追溯已收口
   版本”未重收口（重收口需再 +2 事件，超出本轮预算）。
3. **`milestones.confirmed` rev17**：仍是最初记录的已知缺口（最新 seq85/rev16），M3 内未补。
4. **夹具一次性**：`tests/fixtures/{close-cycle,amend-cycle,scope-change}` 会在证据复跑时被改写；
   重跑 `closure check/confirm` 前必须先 `git checkout --` 这三个目录并删除 `*.rev2.json`，
   否则第二次复跑会 `E_SCOPE_FROZEN`/`E_DRW_...`。本轮两次复跑都按此重置。
5. **B3/B4 新能力**：`dispatch`/`note`/`amend` 相关 12 个能力已以 `claimed_by=AC-15/AC-50…` 补进
   `docs/capability-baseline.json`（238 条），并同步 `FROZEN_BASELINE_DIGEST`；这是本轮的显式棘轮事件。
6. **B3 四档语义债务**：`crash→2`、`auth→4` 映射已落，但缺“默认推进条件”与“认证失败 vs 施工授权失败”
   的区分；owner supervisor，到期 M4（随 dispatch 第二轮），验收为默认推进/认证失败/施工授权失败三面
   各有正反例测试。已同步 `docs/TODO.md` 与 `docs/HANDOFF_TWO_MACHINES.md`。
7. **codex B6 复核**：首轮 `P0=0/P1=2/P2=2`；P1-1 由 B6.5 修复（`payload.target` 接缝），P1-2 由
   `dispatch/M3/B6/AC-61.md` 验收；第二轮 `P0=0/P1=0/P2=1`（仅 B3 债务文档待补，已补）。

## 6 本轮督导改动

- `src/codist/flow.py`：`flow note post` 的 stdout 去掉随机 `note_id` 与 `posted_at`，改为稳定一行
  （证据摘要可复现）；行为与文件格式不变。
- `dispatch/M3/manual.jsonl`、`docs/closure/M3.json`、`ledger/current.jsonl`（seq164/165）。
