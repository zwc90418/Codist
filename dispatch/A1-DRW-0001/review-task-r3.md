# DRW-0001 rev29 自评审（r3，只读）

r3 是对 r2（`dispatch/A1-DRW-0001/codex-r2.md`）的复审。只读：不要跑测试套件，不要改文件。

## 先说清楚三个新事实

1. **rev29 已经被注册**：真账本 seq260 `drawing.validated`（`drawing_hash=82aad9cf…`，与当前稿一致），
   `drawings/REGISTRY.json` 也有 rev29 条目。注册不是本 worker 做的。**注册之后机器块就冻结了**：
   改块会触发 `E_REVISION_REWRITTEN`（同版本不同 hash），所以下面两处「块内文字错误」只能 rev30 修。
2. **评审记录已按 r2 的 P1 重写**（r2 之后才写，不是预填）：`reviews/DRW-0001.rev29.review.json`
   的 `materials` 全部按当前字节重算，`exits` 记 r1/r2 两条真实 codex 调用，`findings` 改为
   r2 的逐条处置 + 未闭环项的 deferred 登记，结论按你这一轮的判断填。
3. **`docs/PROGRESS.md` 已按注册后的账本重生成**：`py -m codist.plan --check` → exit 0。

## r2 的四条 finding 怎么处置

| r2 finding | 处置 | 怎么核 |
|---|---|---|
| P1「评审结果被提前写成通过」 | 认。记录改为**评审之后**生成：`materials` 重算、`exits` 记 r1/r2、`findings` 按 r2 与 r3 的真实结论填；不再预填 | `reviews/DRW-0001.rev29.review.json` 的 `exits`/`findings`/`at`；`py -m codist.review check --type drawing --root .` |
| P2「注册前提被真账本推翻」 | 认。rev29 已注册（seq260）；`dispatch/DRW-0001/dry-run.md` 追加了「注册后复跑」段：把原先挂在「未注册」下的重跑命令逐条真跑并记结果（T04 C-04、T03 C-05、T06 C-02、T03 C-12 复跑为 0），剩余失败重新归因（见下） | `dispatch/DRW-0001/dry-run.md` 末段、`run/dryrun.json` |
| P2「materials 里的干跑哈希不是当前版本」 | 认。记录里的 5 个 materials 哈希全部按当前字节重算 | 记录 `input.materials` vs 现场 `sha256` |
| P2「T03/C-20 与 X-12 的 61 条需求 / rev11 与 PRD rev33 的 152 REQ / 178 AC 不符」 | **不能在本 rev 修**：这两处在机器块里，rev29 已注册、块冻结（改则 `E_REVISION_REWRITTEN`）。已在记录里登记为 deferred P2（owner=supervisor，due=rev30），并在 `report.md` 写明「rev30 必须把 C-20 的 expect 与 X-12 的 assert 改成 152 REQ / 178 AC（或改成不写死数字）」 | `report.md` §「rev30 待办」 |

## r3 只判两件事

1. 上面四条处置是否成立（能被手上的文件/只读命令推翻吗？）。
2. **有没有新的、能在「不动冻结块、不动 DRW-0002/0003、不动 prd/arch」的前提下修掉的 P0/P1/P2**。
   如果某条必须改冻结块或改别的图，请标成「rev30 / 督导」而不是要求本轮修。

## 已知且已登记、请不要再当 finding（除非你证明写错）

- **clean-copy 门**：`tests.test_cli_exit.test_clean_copy_commands_succeed` 在最小根
  （只有 `prd/ drawings/ docs/ ledger/ arch/`）上跑 `drawing check`，`@7` 的 `E_CREATED_COVERAGE`
  找不到 `tests/**` 的实体 → 报。正解是给 T01 等任务补 `created` 声明覆盖 `tests/**`，但那要改块
  → rev30。已登记 deferred P2。
- **`E_ENTRY_REF_RESOLUTION`（DRW-0003/0004 引用 DRW-0001 rev28/EP-04）**：`@5` 引用要看被引版本的
  *契约 schema*，而 `drawings/DRW-0001.rev28.json` 的 `schema` 是产物封装 `codist/drawing-json@1`，
  `schema_version()` 得不到 `@6`；当前文件已是 rev29，回退也拿不到 rev28。这是「引用视图不保契约版本」
  的工具缺口（写 `drawings/archive/DRW-0001.rev28.md` 或让引用视图带契约 schema 才能闭合），
  不属本 worker 写权。登记给督导。
- **DRW-0003 的未注册草稿**：`drawings/DRW-0003.md` 是 rev17 `@7`，registry 是 rev16；
  `test_owner_handover` 的期望漂移、`E_PORT_PATH reviews/DRW-0003.rev17.review.json`、
  `E_IMPACT_PRD_DRAWING drawings/DRW-0003.md` 都来自它。不是本 worker 的改动。

## 输出格式

```
结论: pass | pass-with-notes | fail
P0: ...（没有写「无」）
P1: ...
P2: ...
P3/notes: ...
```
