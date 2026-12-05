# DRW-0003 / T02 施工收据

> 合同：`drawings/DRW-0003.md` 机器块 `tasks[1]`（只读）。本收据对应 D-01…D-05。
> 结论：**T02 完成，C-01…C-05 全绿（退出码全 0）；M1 已写入唯一一条事件级收口
> （seq 75，digest `ea5c7ec5…`），`docs/closure/M1.json` 已转为事件投影。**
> `propose(continue)`；规模一条见“残留风险”，由督导/评审决定是否另开 fix-only。

## 交付文件

| 文件 | 动作 | 说明 |
|---|---|---|
| `src/codist/closure_model.py` | 新建 | 纯函数：`l0_closure` / `l1_closure` / `evidence_digest` / `evidence_entries`；不读文件、不跑子进程、不取墙钟 |
| `src/codist/closure.py` | 新建 | io + CLI：`check`（只判 0/2/3）与 `confirm`（全绿才在锁内 append）；证据在锁外复跑 |
| `docs/closure/M1.json` | 改写 | 事件投影：`status:"closed"`、`evidence_digest`、`ledger_seq:75`、186 条 `evidence[]`；保留旧字段 |
| `tests/test_milestone_close.py` | 新建 | D-04：六组变异 + `ac_deferred` + 两条退出码断言，13 条用例 |
| `tests/test_closure_idempotent.py` | 新建 | D-05：重复 confirm 幂等、check 不取账本锁、持锁时可判，4 条用例 |
| `dispatch/DRW-0003/T02/receipt.md` | 新建 | 本文件 |

## 证据（自行复跑）

| # | 命令 | 退出码 | 关键输出 |
|---|---|---|---|
| C-01 | `py -3.12 -m unittest tests.test_milestone_close` | **0** | `Ran 13 tests ... OK` |
| C-02 | `py -3.12 -m unittest tests.test_closure_idempotent` | **0** | `Ran 4 tests ... OK` |
| C-03 | `py -3.12 -m codist.closure confirm --milestone M1` | **0** | 缺口 0；账本 74→**75** 条，`milestone.closed` seq **75** |
| C-04 | `py -3.12 -m codist.closure check --milestone M1` | **0** | 缺口 0；`已收口 seq 75 ... digest ea5c7ec5…` |
| C-05 | `py -3.12 -m unittest tests.test_milestone_close` | **0** | `Ran 13 tests ... OK`（缺口面仍在测试内部） |
| 补 | `py -3.12 -m codist.closure check --milestone M1 --json` | **0** | `digest=ea5c7ec5…`；`event_digest_matches:true` |

运行顺序：C-01 → C-02 全绿后跑一次 C-03；C-03 只跑一次，没有第二条 M1 事件。

> C-03 首次写入分支的提示文案当时误显示为“已收口（未追加事件）”；已把文案改为
> “已写入 milestone.closed”。事件本身在运行后核实为 seq 75（账本 74→75），digest
> 与投影一致；C-04 与补跑的 `--json` 均确认 `event_digest_matches:true`。

## 账本与 M1 投影

- 账本事件数：**74 → 75**。新增事件 `type="milestone.closed"`、`seq=75`、
  `actor={"role":"validator","id":"codist.closure"}`、payload 恰好两键
  `{"milestone_id":"M1","evidence_digest":"ea5c7ec5c3a6324f38e1b083093ed2975ac73679a08f45e86c3e3ee9f9fc0df1"}`。
- `docs/closure/M1.json`：`status:"closed"`、`at:"2026-11-02T05:16:14.136Z"`、
  `by:"codist.closure"`、`evidence_digest` 同事件、`ledger_seq:75`、
  `not_an_event:false`、`note` 为“事件级收口：事件是权威，本文件是投影。”。
- 保留的旧字段：`basis`、`exceptions`（7 条，含 credential-rotation）、`review`、
  `manual`、旧 `evidence`（转为 `document_evidence`）。
- `ac_deferred` **原样保留两条**：AC-02→M5、AC-61→M3（owner/due_milestone/destination
  未变）；`deferred: []`（本轮没有 deferred REQ）。
- `evidence[]` 186 条：任务证据 145、AC command 28、manual 10、file 1、deferred 2。
- `prd_revision._closed_milestones('.')` 读回 `({'M1'}, '')`（T06 的公开消费者尚未施工）。

## L1 结果与红转绿控制

- L0：32 REQ / 41 AC 覆盖闭包，0 缺口（不判反向 scope ⊆ 里程碑 REQ）。
- L1：145 条任务证据 / 41 条 AC 证据；AC-02、AC-61 按 `ac_deferred` 记 deferred（不计已验证）；
  manual 10 条有效；file 1 条（`drawings/DRW-0001.rev1.json` 含 `drawing_hash`）。
- L1 最终失败清单：**无**。
- `red_control_flipped`（不算缺口，已在 `docs/closure/M1.json` 的 `evidence[]` 里记
  `red_control_flipped:true` + `expect`/`actual`/`pair_id`，pair 均为 C-03）：
  `DRW-0001/T01/C-01`、`T02/C-01`、`T04/C-01`、`T05/C-01`、`T06/C-01`、`T07/C-01`
  （expect=1，actual=0）。没有配对的非零期望仍严格相等（大量 `expect=2` 夹具负例全绿）。
- 开发中曾有一次自伤失败：`tests.test_milestone_close` 的 helper 直接引用
  `current.jsonl` 字面量，触发 `test_plan_segments` 的显式仓库 allowlist 检查（12 条
  full suite 证据退 1）。改为走 `Ledger.events()` 后复跑全量 885 tests OK；**没有改
  M1 的 drawings / PRD / manual.jsonl**。

## 证据执行口径（必须留痕）

1. **按命令串去重**（督导 2026-11-02 指示）：同一条命令在一轮判据里只执行一次，结果
   复用到所有引用它的证据 id；`evidence_digest` 仍按每个 id 的条目计算（186 条，一条不少）。
   `unittest discover -s tests -t .` 从 9 次降到 1 次。
2. **输出摘要归一化**：`output_sha256` 在“去除耗时、用例数、事件数、绝对根路径/临时路径”
   后取 sha256。理由：M1 收口事件本身会把账本事件数从 74 变 75，用例数也会随后续任务变化；
   不归一化则 digest 无法在收口后复算，`confirm` 幂等和 T07 的“已收口退 0”都无法成立。
   归一只影响 `output_sha256`；命令、expect/actual 退出码、证据 id 都原样进入 digest。
3. **隔离复跑**（7 条，证据里 `isolated:true` + `isolation_reason`）：
   - `AC-06`、`AC-66` 的 `codist.ledger rotate --force`（无 `--root`）：在真仓库会归档
     74 条 current 段，改写真账本布局；在仓库副本上跑，真仓库不跑。
   - `DRW-0001/T03/C-04`、`DRW-0001/T04/C-02`、`DRW-0002/T01/C-01`、`DRW-0002/T10/C-01`
     的 `codist.plan --write`：会改写 `docs/PROGRESS.md`；在副本上跑。
   - `DRW-0002/T08/C-02` 的 `codist.sources baseline --write`：在本仓**不是幂等**的（首跑
     会给 `docs/anchors.baseline.json` 补 16 个锚点）；在副本上跑，真仓库基线保持原样。
   隔离运行时 `cwd`/`PYTHONPATH` 指向副本，退出码与归一化输出照常进入证据与 digest。

## 禁止项核对

- 未改 `drawings/**`、`prd/**`、`docs/plan.milestones.json`、`dispatch/M1/manual.jsonl`、
  `docs/M2-INPUT-GAPS.md`；未新增错误码。
- 证据在账本锁外执行；只有 `confirm` 的 append 在锁内；`check` 全程不取账本锁（D-05 有断言）。
- 未提交 Git，未 reset/checkout/clean；所有新文件 UTF-8 无 BOM。

## 残留风险

1. T07 的重复 `confirm --milestone M1` 依赖 T03–T06 不改动 M1 证据命令的**输出文本**。
   digest 已冻结；若后续任务改变了某条证据的输出（退出码除外），按合同会退 2。
2. `src/codist/closure.py` 512 行，超过本图 `architecture.ceilings.file_lines: 400`；本任务
   无权改图纸加 ratchet 例外，留评审/督导判定（功能与证据不受影响）。
3. M1 的 `ac_deferred` 两条仍是“已记录、未验证”（AC-02→M5、AC-61→M3）。
4. `closure` 的拒绝码只用既有码（缺口/已收口摘要不一致 → `E_MILESTONE_NOT_READY`；
   里程碑不存在 → `E_MILESTONE_UNKNOWN`；输入缺失 → `E_BLOCK_MISSING` 等）；
   码面逐条判定归 T03。

## 提议

`propose(continue)`：T04 可在“M1 已收口”的新事实上开工；第 2 条规模风险如督导要求，
另开 `fix-only` 压缩 `closure.py` 或补图纸 ratchet 例外。
