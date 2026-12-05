# A4 只读复评（第 3 轮）：REQ-78/79/80/81 首图评审门的“占位感知过渡豁免”

> 只读；不得改文件、不得跑写命令、不得写账本。仓库根 `F:\codist`。
> 本轮复核对象是**督导裁决**在 `src/codist/prd_revision.py` 上的过渡豁免，以及它是否
> 有边界、有测试、有收据；同时确认 DRW-0014 本身仍无 P0/P1。

## 1 裁决要求（逐条对照）

在 `review_gate` 的 `if not path.is_file():` 处，仅当**同时**满足下列条件时放行
（不报 `E_DECISION_MISSING`）：

1. 该 PRD revision 的 `prd.registered` seq **早于** `arch_impact.adoption_seq(events)`
   （rev19 seq 169 < 171）；
2. `reviews/<PRD>.rev<n>.placeholder.json` 存在，`schema=codist/placeholder@1`，
   `artifact.kind=prd`、`id/rev` 匹配，`artifact.hash` 等于该 rev 在 `prd.registered`
   事件里的 `prd_hash`。

否则保持现状（缺记录即 `E_DECISION_MISSING`）；账本读不到 → **不放行**（fail-closed）。
边界：rev20 及以后（adoption 之后注册）仍必须有正式评审记录，占位不够。

## 2 必核（每条给结论 + 文件:行号）

1. **实现是否逐条符合 §1**：`src/codist/prd_revision.py` 的 `_m4_placeholder_waiver`
   与 `review_gate` 的调用点；有没有“只看 seq 不看占位”“只看占位不看 seq”“占位 hash
   不比事件 hash”“账本读不到放行”的漏洞。`git diff -- src/codist/prd_revision.py`
   是这次变更的完整 diff。
2. **测试是否覆盖四格**：`tests/test_prd_review_waiver.py`
   （pre-adoption + 占位放行 / 缺占位拒 / 占位 hash 不符拒 / post-adoption + 占位仍拒）。
   四个用例是否真的走到 `review_gate`（不是只测 helper），断言的是码不是异常。
3. **边界是否可核**：`rev20` 的拒绝用例里，PRD 事件确实在 adoption 之后吗？
   占位是否真的绑定该版 `prd_hash`？有没有把“adoption 之前”写成“永远”？
4. **收据**：`dispatch/M4/A4/logs/08-waiver-test.txt`（4 例 OK）、
   `logs/09-rehearse-waiver.txt`（当前工作树副本）、
   `logs/10-rehearse-from-172.txt`（**172 基线重建副本**：list 0 / full 0 / 副本账本
   172→173 / seq 173 / ledger verify 0 / 12 张旧图 0）。这些收据是否与
   `report.md`、`blocked.md` 的描述一致？
5. **不越界**：这条豁免是否会影响 `prd` 注册门（`prd._review_gate` 是另一处）、
   里程碑占位门、图纸占位门？是否只影响“首图评审门”这一处？
6. **DRW-0014 仍无 P0/P1**：注册后的 `drawings/DRW-0014.md` 与
   `dispatch/M4/A4/DRW-0014.candidate.md` 是否逐字节相同（SHA256 `08bf7224…`）；
   `drawing check --stage list drawings/DRW-0014.md` 是否 0；17 AC / 12 REQ 是否原样。
7. **诚实性**：真实账本当前是 **173**（督导已注册），裁决书写的是“真实账本仍 172”。
   `logs/10` 用 `git HEAD` 的 172 基线在副本里重建了“172 → 173”的路径；这是演练，不是
   真实账本回退。请判这种处理是否可接受，以及报告有没有把它写成“真实账本仍是 172”。

## 3 输出

先一行 `P0=<n> P1=<n> P2=<n>`，再逐条给证据（文件:行号/命令/退出码）与修法。
最后一句：`waiver-ok`（有边界、有测试、有收据）或 `needs-fix`。
