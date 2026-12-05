"""给 SUPERVISOR-STATE 追加 §10.2：M9b 施工进度与下一步（可重复执行，幂等）。"""

from pathlib import Path

PATH = Path(r"F:\codist\dispatch\M9\SUPERVISOR-STATE.md")
text = PATH.read_text(encoding="utf-8")
if "### 10.2 M9b 施工进度" in text:
    raise SystemExit("already present")

SECTION = """
### 10.2 M9b 施工进度与下一步（2026-11-26 05:05 快照）

五张图 rev1 全部注册（`DRW-0030` 已 rev2、`DRW-0026` 的 rev2 草稿就绪待注册）。ARCH 已到 **rev44**。
任务级进度：

| 图 | 任务 | 状态 | 证据 / 备注 |
|---|---|---|---|
| `DRW-0025` | T01–T06 | completed | 账本 seq 444；ARCH rev40 收口 |
| `DRW-0026` | T01 | **accepted 待落账** | `ledger_query.py` 392 行、30 例全绿、ARCH rev43 转正；2 条 P2 记债 |
| `DRW-0026` | T02 | 施工中（第 3 轮评审） | 撞 400 行墙 → ARCH rev44 增 `ledger_close` → 本单在 `ledger_close.py`（392 行）重做 L4；review-r2 仍有 5 条 P1（阶段门禁与漏债），在修 |
| `DRW-0026` | T03 | 未开工 | 依赖 T02 |
| `DRW-0027` | T01/T02 | 未开工（`align`，零改码） | 只需逐字复跑 8 条既有 AC 命令并留收据 |
| `DRW-0027` | T03 | **done 待验收** | 干跑时序门（`at ≤ 注册时刻`）已补：`drawing_relations.py` 398/400、新测试 197/200、R3 `P0=0/P1=0`；督导已复跑 56 tests OK |
| `DRW-0028` | T01–T04 | 未开工 | 派工书 `dispatch/DRW-0028/T01/prompt.md` 已就绪（`supervisor.py` 396/400，先腾再增 ≤4 行） |
| `DRW-0029` | T01–T05 | 未开工 | 三个 planned 域模块（judge/authority/converge）待落盘 |
| `DRW-0030` | T01–T04 | 未开工 | rev2 已把 `AC-17`/`AC-45` 写进 T02 的 `traces` |

**下一步（严格顺序，别跳）**：

1. `DRW-0026/T02` 收口 → ARCH **rev45** 把 `ledger_close` 由 planned 转 existing（否则 `09-closure` 报 `E_ARCH_MODULE_UNMAPPED`）。
2. 注册 `DRW-0026` **rev2**（要等 T02 的 `test_close_projection_no_self_waiver` 与 `test_tier4_rejected_outside_close_stage` 落盘，
   否则 `E_CREATED_COVERAGE` 会拦——见 OPS-LOG §54.3）→ 补占位债 → `EXPECTED_DEBT_TOTAL` +1。
3. `DRW-0026/T03`（四层删缓存逐字节重建）→ 整图 `DRW-0026` 可 closed。
4. `DRW-0027/T01`+`T02`（align，便宜）→ 整图 closed。
5. `DRW-0028/T01`（preview）→ 注意 `supervisor.py` 396/400：T01/T02/T03/T04 都要动它，**必须串行**，
   每轮结束都要核行数（这是本里程碑最容易连环超限的地方）。
6. `DRW-0029`（5 任务，四禁区判据最重）→ 落盘后 ARCH rev46+ 转正三个模块。
7. `DRW-0030`（4 任务，租约/交接/adhoc）。
8. 收口批：评审债 50 条清零、`docs/teaching/M9.json`、`ownership.py` 棘轮例外（**必须排在最后两步之前**）、
   T01–T04 的 `task.accepted` 链、`dispatch/M9/CLOSURE.md` 定稿。

**已知会被打红的三处**（不是缺陷，是顺序）：

- 新模块落盘但 ARCH 仍 `planned` → `09-closure` 的 `E_ARCH_MODULE_UNMAPPED`；转正即消。
- 图纸 amend 而后续任务的测试方法未落盘 → `E_CREATED_COVERAGE`；所以注册要在施工之后。
- 施工轮中 `docs/PROGRESS.md` 会随账本变化过期 → 每轮收口后跑 `codist.plan --write`。
"""

marker = "\n\n## 九、裁定：宿主 Goal 与 codist 长程编排权"
if marker not in text:
    raise SystemExit("anchor missing")
text = text.replace(marker, "\n" + SECTION + marker, 1)
PATH.write_text(text, encoding="utf-8", newline="\n")
print("appended §10.2; length", len(text))
