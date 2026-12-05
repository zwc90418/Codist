# A4 最终只读评审（第 4 轮）：过渡豁免 + 图纸收口

> 只读；不得改文件、不得跑写命令、不得写账本。仓库根 `F:\codist`。
> 实现归属：`src/codist/prd_revision.py` 的 `_m4_placeholder_waiver` 与
> `tests/test_prd_review_waiver.py` 由**督导**按裁决直接实现。**不要要求 A4 重写或改这段
> 判据**；本轮只把它纳入评审范围，判它是否合规、是否有边界、是否 fail-closed。

## 1 评审范围（把这次 diff 纳入）

1. `git diff -- src/codist/prd_revision.py`（53 行新增、0 删除）：
   `_m4_placeholder_waiver` 与 `review_gate` 的调用点。
2. `tests/test_prd_review_waiver.py`（4 例）。
3. `dispatch/M4/A4/DRW-0014.candidate.md`（= 已注册 `drawings/DRW-0014.md`，SHA256
   `08bf7224…`；`drawing_hash = 16f0e1f9…`）。
4. 收据：`dispatch/M4/A4/logs/08`（4 例 OK）、`09`（当前树副本：list 0 / full 0 /
   173→173）、`10`（**172 基线重建副本**：list 0 / full 0 / **172→173** / `seq=173` /
   `ledger verify --full` 0 / 12 张旧图 0）。

## 2 判据（逐条给结论 + 文件:行号/命令）

1. **只对 rev19（pre-adoption）生效**：`seq < arch_impact.adoption_seq` 是否严格；rev20
   及以后（post-adoption）是否仍必须有正式评审记录；占位是否必须绑该版注册事件的
   `prd_hash`；有没有“只要占位就放行”或“只看 seq 不看占位”。
2. **fail-closed**：账本读不到、无 adoption、占位缺失、占位 schema/kind/id/rev 不符、
   hash 不符，是否都回到 `E_DECISION_MISSING`，而不是放行。
3. **不越界**：是否只影响首图评审门；`prd` 注册门、里程碑占位门、图纸占位门是否仍是
   各自独立判定。
4. **图纸仍全**：17 条 AC（AC-91、110…125）与 12 条 REQ（REQ-72、91…101）是否原样；
   候选与已注册图是否逐字节相同；`--stage list` 是否 0。
5. **收据与口径**：`09`/`10` 的退出码与账本行数是否与 `report.md`、`DONE.md` 一致；
   真实账本 173、172 是重建基线这一点有没有被如实写清。
6. **P0/P1/P2**：只列真实缺陷，不把“督导实现、A4 未改”当缺陷。

## 3 输出

一行 `P0=<n> P1=<n> P2=<n>`；逐条证据；最后一句 `final-ok` 或 `needs-fix`。
