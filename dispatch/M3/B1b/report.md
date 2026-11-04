# B1b 报告：DRW-0012「M3 变更与依赖」候选

- 轮次：B1b（只做 DRW-0012 候选；不改 `drawings/**`，不写账本、不写 Git）。
- 时间：2026-11-05（Asia/Shanghai）。
- 产物：本报告 + `DRW-0012.candidate.md` + `codex-task.md` + `codex.md`（最终 round4）+ `codex.round1/2/3/4.md` + `dispatch/DRW-0012/dry-run.md`。

## 1. 结论（先行）

**候选完成，图纸级可注册：`check --stage list` exit 0 / `pass`，`audit` exit 0 / `findings: []`，codex 最终 `P0=0 / P1=0 / P2=0`。**

- 候选：`dispatch/M3/B1b/DRW-0012.candidate.md`（`codist/drawing@6`，`DRW-0012` rev1，M3，PRD rev17，ARCH-0001 rev3 pin）。
- 最终 `drawing_hash = db3f36fd819e438da8aca9ddc9ccc49e74a37a0b685703de2bb86dab424d3f4b`（不含 `confirmation`，督导签名不会改变它）。
- `--stage full` 当前唯一 finding 是 `E_CONFIRMATION_MISSING`：按派工约定，签名留给督导；不是图的内容缺陷。
- 本图是**候选图纸**，不是实现。B4 才落 `amend`、跨图依赖、`task.resumed`、`scope_change`；因此 `src/` 中对应功能尚未实现是预期状态，不作为图纸 P0。

## 2. 候选内容

| 项 | 值 |
|---|---|
| 图纸 | `dispatch/M3/B1b/DRW-0012.candidate.md` |
| schema / revision / milestone | `codist/drawing@6` / 1 / M3 |
| PRD pin | `PRD-0001` rev17 `fbf19548…c447` |
| ARCH pin | `ARCH-0001` rev3 `42e3bd4f…eeab` |
| scope.req_refs | REQ-34 / REQ-35 / REQ-36 / REQ-38 / REQ-40 |
| scope.ac_refs | AC-44 / AC-50 / AC-51 / AC-52 / AC-53 / AC-56 |
| 任务 | T01 冻结与升版不丢；T02 scope 增删与 `removed_refs`；T03 跨图依赖；T04 amend repair；T05 skip/resume；T06 集成自检（最后） |
| 入口 | EP-01 `amend --reason repair`；EP-02 `check --stage list`；EP-03/04 纯消费 ref 到 DRW-0004 rev5 的 close/reopen；EP-05 `amend --reason scope` |
| 接线 | 21 条 wiring，正/负例齐全；负例使用专用畸形夹具（bad-scope/bad-accepted/bad-missing-refs/bad-dependency/bad-unknown-drawing/bad-superseded/bad-out-of-scope/bad-missing/bad-no-record/bad-unknown/bad-skipped/bad-fold） |
| 模块 | `drawing`(cli) / `drawing_codes`(domain) / `drawing_graph`(domain) / `ledger_core`(domain) / `drawing_registry`(io) / `drawing_schema`(domain) / `plan_model`(domain)，均在 ARCH rev3 |
| 共享模块归属 | `drawing`、`drawing_codes`、`drawing_schema`、`plan_model`、`ledger_core` 由本图 `handover[]` 显式收归；`drawing_registry`、`drawing_graph` 当前无其他已注册图声明 |
| confirmation | 未写，留给督导 |

### 2.1 边界与顺延

| 项 | 处置 |
|---|---|
| REQ-39 / AC-55 预算 | **不做**：属 M2 预算图；owner supervisor，到期 M3 收口前，验收 AC-55；本图只覆盖 REQ-35 的 scope 增删与 `removed_refs`，不假装实现预算门 |
| REQ-37 / AC-54 PRD 升版不追溯 | **不做**：属 M1 已注册图与升版影响面 |
| REQ-72 / AC-91 评审机器化 | **不做**：M4；本图只消费 codex 只读评审收据 |
| TODO 任务跳过与复活 | T05（`task.resumed` + 授权字段） |
| TODO `codist.drawing amend` | T04（repair）+ T02（scope） |
| TODO 跨图依赖 | T03（schema / 图 / 派工消费面） |
| TODO 码表 46→51 五个新码 | T01 一次登记 + `docs/DRAWING-CODES.md` |
| L1.5 四条欠账 | 顺延：不属本图 |

## 3. 检查与干跑

| 命令 | 结果 |
|---|---|
| `py -m codist.drawing check --stage list dispatch/M3/B1b/DRW-0012.candidate.md --root <仓库根>` | **exit 0 / pass** |
| 同命令 `--json` | **exit 0 / `[]`** |
| `py -m codist.drawing audit dispatch/M3/B1b/DRW-0012.candidate.md --root <仓库根> --json` | **exit 0 / `findings: []`** |
| `py -m codist.drawing check --stage full … --json` | exit 2，唯一 finding `E_CONFIRMATION_MISSING`（签名留给督导） |
| `dispatch/DRW-0012/dry-run.md` | rev1 + `db3f36fd` 前缀；缺口 1–8 全部有处置；`_gaps/_dispositions` 解析通过 |

`check --stage list` 不执行 e2e、不要求实现落盘；因此 pass 只证明图纸结构/语义/自证/接线/入口/范围成立，不证明 B4 的实现已存在。

## 4. codex 只读评审

模型：`gpt-6-astra`，`model_reasoning_effort=high`，`-s read-only`。任务书：`dispatch/M3/B1b/codex-task.md`；最终全文：`dispatch/M3/B1b/codex.md`。

| 轮 | 结论 | 内容与处置 |
|---|---|---|
| round1 | `P0=2 / P1=8 / P2=0` | P0-1 称 `resolution_by` 与直接 `wiring.to` 不符；这是**误读**：`@5` 判的是整条可达链的 `ordered_owners`（`entry_authority.py:223`），`check --stage list` 已按 `check_ordered` 过。P0-2 的负例空转属实：已把 W-02…W-09、W-18…W-21 改为专用畸形夹具。P1（预算、skip 授权、`removed_refs` 位置、`--of`/原子性、夹具/测试/收据、manual steps、close/reopen authority、TODO 对照）逐条处置。 |
| round2 | `P0=4 / P1=4 / P2=0` | 四个 P0 都是“实现未落”（amend、`scope_change` payload、跨图依赖、`task.resumed`）；B1b 是候选图纸，B4 才实现，不能把这四条当作图纸缺陷。P1（五个新码、提交顺序、夹具/测试/收据、预算承接）已补：T01 一次登记五码 + 文档，T02 补 ledger payload 契约，T04 补提交协议与故障注入，T05 补授权字段与事件闭集。 |
| round3 | `P0=0 / P1=2 / P2=0` | P1 属实：W-15 与 W-20 同命令不同退出码；W-09 用 `bad-out-of-scope` 不能证明码表接通。已把 W-15 改用 `bad-fold` 专用夹具（退 2），W-09 的 authority/to 改为 `drawing_codes#drawing_finding`，码表内容由 T01 的 `tests.test_drawing_codes_have_fix` 收据锁住。 |
| round4 | **`P0=0 / P1=0 / P2=0`** | 两条 P1 关闭，明确写“未发现未处置 P0/P1”。 |

最终 `codex.md` 是 round4；round1–3 原文保留在 `codex.round1.md`、`codex.round2.md`、`codex.round3.md`、`codex.round4.md`。

## 5. 边界与工作区

`git status --short`（本会话结束前）：

```
?? dispatch/DRW-0012/
?? dispatch/M3/B1b/
```

- 只写了 `dispatch/M3/B1b/**` 与 `dispatch/DRW-0012/dry-run.md`。
- `drawings/`、`prd/`、`reqdiscuss/`、`arch/`、`ledger/` **无任何改动**；`git status --short -- drawings prd reqdiscuss arch ledger` 为空。
- 没有写 Git、没有写账本、没有改 `OWNERS.json`。
- 候选、codex-task、dry-run 均为 UTF-8 无 BOM。

## 6. 给督导的注册步骤

1. 复核图纸级门：
   `py -m codist.drawing check --stage list dispatch/M3/B1b/DRW-0012.candidate.md --root <仓库根>` → 期望 exit 0 / pass。
2. 应用候选：把 `dispatch/M3/B1b/DRW-0012.candidate.md` 整份复制为 `drawings/DRW-0012.md`（含围栏，机器块一字不改）。
3. 在机器块加 `confirmation`：`by` 用 `operator`，或 `supervisor` + 非空 `capability_ref`；`at` 用实际签名时间；`drawing_hash` 用
   `db3f36fd819e438da8aca9ddc9ccc49e74a37a0b685703de2bb86dab424d3f4b`
   （`drawing_hash` 不含 `confirmation`，加签名不会让它变化）。
4. 复跑 `py -m codist.drawing check --stage full drawings/DRW-0012.md --root <仓库根>` → 期望 exit 0；随后按现有注册链落 `drawing.validated`。
5. 复跑 `py -m codist.drawing audit DRW-0012 --root <仓库根> --json` → 期望 `findings: []`。
6. 干跑文件已按首次注册门写好：`dispatch/DRW-0012/dry-run.md`（`rev1` + `db3f36fd`，缺口 1–8 有处置）。注册后 `_dry_run` 的已注册分支不会再改写它。
7. 注册后进入 B4：按 T01→T06 施工；T02/T03/T04/T05 的测试与夹具、T06 收据是交付物，当前尚未落盘，注册时不执行 e2e。

## 7. 遗留与提示

- **无未处置图纸级 P0/P1**。codex round2/3 的实现缺失项是 B4 的施工内容，不是本图的注册阻断。
- 共享模块由本图 `handover[]` 收归；若督导认为旧图（DRW-0004/0008/0003/0002）的写权需要先显式移交，请把该判断留给注册前的操作员复核；本候选没有改旧图。
- REQ-39/AC-55 预算门仍未实现：本图明确不做，owner supervisor，到期 M3 收口前；不要让 B4 把它当作已覆盖。
