"""Apply the PRE-M4 documentation edits to docs/TODO.md (one-shot, idempotent-checked)."""
from __future__ import annotations

import io
import sys

PATH = "docs/TODO.md"
text = io.open(PATH, encoding="utf-8", newline="").read()


def replace_once(old: str, new: str) -> None:
    global text
    assert text.count(old) == 1, ("replace target count", text.count(old), old[:60])
    text = text.replace(old, new, 1)


def close_item(marker: str, note: str) -> None:
    global text
    lines = text.split("\n")
    hits = [i for i, line in enumerate(lines) if line.startswith("- [ ] ") and marker in line]
    assert len(hits) == 1, ("close marker", marker, hits)
    index = hits[0]
    lines[index] = lines[index].replace("- [ ]", "- [x]", 1) + note
    text = "\n".join(lines)


def annotate_item(marker: str, note: str) -> None:
    global text
    lines = text.split("\n")
    hits = [i for i, line in enumerate(lines) if line.startswith("- [ ] ") and marker in line]
    assert len(hits) == 1, ("annotate marker", marker, hits)
    lines[hits[0]] = lines[hits[0]] + note
    text = "\n".join(lines)


# --- M3 status paragraph and pre-M4 line -----------------------------------
replace_once(
    "全量 **1797 tests OK**",
    "全量 **1808 tests OK**（静态计数 `def test_`；督导 2026-11-05 核实末次全量实跑同值；"
    "B6 报告时的 1797 是旧数）",
)
replace_once(
    "详见 `dispatch/M3/B6/report.md`。\n\n| 仍开着的 M3 欠账",
    "详见 `dispatch/M3/B6/report.md`。\n\n"
    "> **pre-M4 清账轮（2026-11-05）**：逐条 triage 全部 **56** 条 `- [ ]`"
    "（`dispatch/PRE-M4/todo-triage.md`），勾掉 **25** 条有只读证据的旧账"
    "（含 REQ-36/37/40/74、`drawing amend`、码表 5 码 + `BLOCK_AMEND_BUDGET`、"
    "`E_ENTRY_RELABELED` 家族、claims 条款级），留 **29** 条仍开、**2** 条不做。"
    "本轮施工 **0 条账本事件**；督导在其后补 `milestones.confirmed` rev17（1 条），"
    "并按需重收口 M3（≤1 条）。证据/决定见 `dispatch/PRE-M4/{report,todo-triage,design-notes}.md`。"
    "\n\n| 仍开着的 M3 欠账",
)

# --- M3 debt table ----------------------------------------------------------
replace_once(
    "| `milestones.confirmed` rev17：最新仍是 seq85/rev16，M3 未补 | supervisor | M4 |",
    "| `milestones.confirmed` rev17：最新仍是 seq85/rev16；**pre-M4 由督导在本轮之后补记**"
    "（本轮施工不写账本）。补记后应出现 `milestones.confirmed` rev7 / `prd_rev=17`"
    "（plan 已钉 PRD rev17，`plan --check` 0），预计 +1 事件 | supervisor | pre-M4（督导本轮之后） |",
)
replace_once(
    "| `tests/fixtures/{close-cycle,amend-cycle,scope-change}` 是一次性夹具：重跑收口证据前必须 "
    "`git checkout --` 并删 `*.rev2.json` | supervisor | M4（修夹具隔离） |",
    "| `tests/fixtures/{close-cycle,amend-cycle,scope-change}` 是一次性夹具：根因**不是测试没隔离**"
    "——测试已复制临时根（`tests/test_change_dependency_e2e.py` 的 `self.copy`）；真正写静态夹具的是"
    "图纸步骤命令（`docs/closure/M3.json` 里 5 条 `--root tests/fixtures/...` 的 "
    "`drawing close/reopen/amend`）。修法 (a) 图纸步骤改“先复制再跑”（DRW-0004/DRW-0012 升版，"
    "+4 事件，推荐）或 (b) 扩 `closure.py::_needs_isolation`（需判证据语义），见 "
    "`dispatch/PRE-M4/design-notes.md` §1；复位：`git checkout -- tests/fixtures/close-cycle "
    "tests/fixtures/amend-cycle tests/fixtures/scope-change` + 删 `*.rev2.json` | supervisor | M4 首轮 |",
)
replace_once(
    "| B3 四档语义债务（`dispatch/DRW-0011/T05/codex-review.md`）",
    "| M1/M2 的 `event_digest_matches:false`（seq159/160 之后又追加 M3 事件 161–165）：只对"
    "**最新**一轮收口有效；历史里程碑漂移是 append-only 的预期行为，**不重收口**"
    "（重收口 +N 事件且下一轮仍会漂） | supervisor | 不做（不重收口） |\n"
    "| B3 四档语义债务（`dispatch/DRW-0011/T05/codex-review.md`）",
)

# --- closed items -----------------------------------------------------------
close_item(
    "**REQ-37 要先于一切图纸活**",
    "（已关闭：`prd_revision` 已按“历史 revision 走 registry/账本、只有新 revision 钉最新”实现；"
    "`tests/test_prd_revision.py::NewRevisionPinsLatestTest` 八个用例锁住；"
    "`py -m codist.prd_revision scan --help` exit 0。）",
)
close_item(
    "**rev2 带来的七条新码**",
    "（已关闭：七码均在闭集——`E_TERM_UNDEFINED` 在 `src/codist/codes.py`，其余六码在 "
    "`src/codist/drawing_codes.py`；`tests/test_codes_have_fix.py` / "
    "`tests/test_drawing_codes_have_fix.py` 逐码校 fix。）",
)
close_item(
    "**rev2 带来的六块实现**",
    "（已关闭：`prd_checks.check_glossary` + `GlossaryTest`、`checklist` 的 `intent`/`prerequisite` "
    "词表、`drawing_relations`、`E_DRY_RUN_*` 门、`drawing_schema.TASK_KINDS` 含 `baseline`、"
    "`docs/plan.milestones.json` 的 `from_state/to_state/after`；对应测试 "
    "`test_prd_checks` / `test_contract_checklist` / `test_drawing_relations` / `test_plan`。）",
)
close_item(
    "**DRW-0001 重出**",
    "（已关闭：REQ-37 落地后 `DRW-0001` 已重出到 rev28（`@6`，ARCH pin，seq153/154；"
    "`drawings/DRW-0001.md` revision 28）。）",
)
close_item(
    "**里程碑划分待确认**",
    "（已关闭：`docs/plan.milestones.json` 的 M1–M6 为全序、90 条 REQ 均有归属；"
    "`py -m codist.milestones check` exit 0，`py -m codist.plan --check` exit 0；"
    "17 条 `milestones.confirmed`，最新 seq85/rev6。）",
)
close_item(
    "**任务跳过与复活（REQ-40）**",
    "（已关闭：`src/codist/ledger_core.py` 已收 `task.skipped`/`task.resumed`（能力表 + payload "
    "形状），`drawing_checks` 的 fold 与依赖改指落地；`tests/test_skip_resume.py` 5 个测试类 31 用例。）",
)
close_item(
    "**图纸码表 46 → 51",
    "（已关闭：五码在 `drawing_codes.py` 的 8.18 组、`BLOCK_AMEND_BUDGET` 在 "
    "`flow_model.BLOCKED_CODES`；REQ-25 已改为“规模由代码常量决定、PRD 不写字面量”，"
    "不再有 46/51 字面量要改。）",
)
close_item(
    "**`codist.drawing amend`**",
    "（已关闭：`py -m codist.drawing amend --help` exit 0；`tests/test_drawing_amend.py` "
    "4 个测试类 20 用例覆盖 REQ-35/38/39；`E_SCOPE_FROZEN`/`E_AMEND_OUT_OF_SCOPE`/"
    "`E_REVISION_DROPS_ACCEPTED` 在闭集。）",
)
close_item(
    "**PRD 版本回溯（REQ-37）**",
    "（已关闭：`tests/test_prd_revision.py::NewRevisionPinsLatestTest` 已锁“已注册 revision 重检不报、"
    "升 revision 仍钉旧 PRD 报 `E_PRD_HASH_MISMATCH`、钉最新通过”；"
    "`py -m codist.prd_revision scan --help` exit 0。）",
)
close_item(
    "**跨图依赖（REQ-36）**",
    "（已关闭：`drawings` 支持 `DRW-xxxx/Txx` 依赖，`E_DEPEND_UNKNOWN_DRAWING`/"
    "`E_DEPEND_SKIPPED` 在 8.18 闭集；`tests/test_multi_drawing.py` 的 `CrossDependencyTest`/"
    "`CrossCycleTest`/`DependencyOrderTest` 锁住跨图正/反例与拓扑序。）",
)
close_item(
    "**进度报告是\"已实现但没被图纸认领\"的债**",
    "（已关闭：`drawings/DRW-0001.md` rev28 的 architecture 模块含 `plan`/`plan_model`，并 "
    "handover 到 `DRW-0004`；`DRW-0004` 的 `codist.plan --stdout`/`--check` 入口与步骤认领。）",
)
close_item(
    "**PRD rev2 要写清\"切段对消费者透明\"**",
    "（已关闭：REQ-47/AC-63 已认领“段边界对调用方不可见、读取面按 seq 拼接全部段”，"
    "AC-63 的 verify 为 `tests.test_ledger_read`。）",
)
close_item(
    "**历史读取面没有需求**",
    "（已关闭：REQ-47 / AC-63（`prd/PRD-0001.md`），verify "
    "`{python} -m unittest tests.test_ledger_read`。）",
)
close_item(
    "**`system.recovered` 的发起者未定义**",
    "（已关闭：REQ-48 / AC-64：validator 发起、幂等键 `(type,last_hash)`、worker 写入被拒。）",
)
close_item(
    "**环境谓词缺失**",
    "（已关闭：REQ-49 选 `pip install -e .` + `package_installed(<name>)`，"
    "`src/codist/checklist.py` 已实现，`test_prerequisite_package_installed_two_states` 锁住；"
    "不搞启动器。）",
)
close_item(
    "**空段轮转语义**",
    "（已关闭：REQ-50 / AC-66：空 current 上 `rotate --force` 幂等空操作，exit 0、不产生新段。）",
)
annotate_item(
    "**校验器缺两条码**",
    "（仍开：前半已落地——`E_RED_EXPECT_ZERO` / `E_RED_NO_EXPECT` 在 `drawing_codes.py` 8.7 组并有 fix，"
    "`tests/test_drawing_checks.py` 变异锁住；**后半未落地**——`drawing_task.py` 只核 `run` 存在/列入 "
    "evidence，不判“断言内容”。owner：supervisor；到期：M4（需口径 + 检查器）。）",
)
close_item(
    "**import 行迁移算不算越界**",
    "（已关闭：REQ-51 / AC-67：`declarations.import_only`，纯 import 行迁移不算越界。）",
)
close_item(
    "**`import_only` 的判定器**",
    "（已关闭：`src/codist/scope_drift.py` 的 `import_only` 判定已实现，"
    "`tests/test_scope_drift.py` 覆盖正/反例与 CLI；`DRW-0001` T05 已在 rev28 注册。）",
)
close_item(
    "**claims 的条款级细判**",
    "（已关闭：A2 已把正式 `reqdiscuss/codist/claims.json` 换成 `codist/source-claims@2`，"
    "1129 条中 738 条 `basis=clause`；`py -m codist.claims check --strict` exit 0；"
    "`tests/test_claims_strict.py` 47 条；记录 `dispatch/M3/A2/report.md`。）",
)
close_item(
    "**REQ-74 的三条实现缺口**",
    "（已关闭（A3）：`DRW-0004` rev5（override seq150 / validated seq151）落地三条重开边界检查器，"
    "`E_REOPEN_TASK_KIND`/`E_REOPEN_ACCEPTED_CHANGED`/`E_REOPEN_OWNER_RECLAIM` 进 §8.16.1；"
    "`tests/test_drawing_reopen.py` 3 个测试类、`tests/test_drawing_close_cli.py` 2 个测试类；"
    "记录 `dispatch/M3/A3/report.md`。）",
)
close_item(
    "**`--help` 不是接线执行证据**",
    "（已关闭（A3）：`DRW-0004` rev5 的 EP-01 已改成 "
    "`{python} -m codist.drawing check --stage list drawings/DRW-0004.md`，进入 `check_file` "
    "业务路径；不再是 `--help`。）",
)
close_item(
    "**设计 §9.3 的错误码映射与实现对齐**",
    "（已关闭：`docs/M2-EXECUTABILITY-DESIGN.md` §9.3 已在第 10 轮按实现改写为"
    "“码 → 落点”表，含 `E_ENTRY_CROSS_AUTHORITY`/`E_RESOLUTION_*`/`E_ENTRY_REF_RESOLUTION`。）",
)
close_item(
    "**`E_ENTRY_RELABELED` 只覆盖",
    "（已关闭（A6a）：判据已从“逐字同签名”扩到“同 CLI 家族”（同 `{python} -m <module>` 根，"
    "子命令/旗标可不同）；`tests/test_entry_relabel.py::EntryFamilyRelabelTest` 等 5 个族测试类；"
    "`docs/DRAWING-CODES.md` §8.16 的 fix 已写“同 CLI 家族”。）",
)
close_item(
    "**`E_ENTRY_RELABELED` 的判据边界",
    "（已关闭（A6a）：同 #52；`dispatch/M3/A6a/report.md` 与 `dispatch/M3/A6a-fix/report.md`。）",
)
close_item(
    "**`DRW-0004` 的 `--help` 弱证据与 REQ-74 三条实现缺口**",
    "（已关闭（A3）：见上两条——rev5 已注册、三条检查器与 EP-01 真命令均落地；"
    "注：派工文写的 `reviews/DRW-0004.rev5.md` 不存在，实际记录在 `dispatch/M3/A3/report.md`。）",
)

# --- not-doing / open annotations ------------------------------------------
annotate_item(
    "**启动器与解释器解析**",
    "（不做：REQ-49 已定“不搞启动器，用 `pip install -e .` + `package_installed`”；"
    "`CODIST_PYTHON` 一并不做。）",
)
annotate_item(
    "**事件闭集计数**",
    "（不做：REQ-52 规定闭集规模以代码常量为唯一事实、PRD 不重复声明数字；REQ-25 同口径。"
    "当前 `ledger_core.EVENT_TYPES` 为 36 类，不再维护 31/30/32 字面量。）",
)
annotate_item(
    "**`arch_register` 无内容快照/索引（A4 G-1）**",
    "（pre-M4 决定：留 M4+，见 `dispatch/PRE-M4/design-notes.md` §3；到期 M4 设计轮。）",
)
annotate_item(
    "**`arch check` 未接线 drivers/layers/ADR/棘轮（A4 G-2）**",
    "（pre-M4 决定：督导定“不接”；到期点改为 M4 首图注册前评估一次，仍不做则转 M5；见 "
    "`dispatch/PRE-M4/design-notes.md` §2。）",
)

# --- per-item owner/due for the remaining open items -----------------------
open_table = """
## pre-M4 triage 的 owner 与到期（2026-11-05）

> 本表只覆盖 pre-M4 后仍为 `- [ ]` 的条目（`不做` 的 #23/#33 也列出，便于追溯）；逐条证据与闭合
> 理由见 `dispatch/PRE-M4/todo-triage.md`。默认 owner=supervisor，督导可改派。
> 已关闭的 25 条不在本表（正文已勾选并附证据）。

| 条目 | owner | 到期 |
|---|---|---|
| M1 图纸的缺口（轮转归档等） | supervisor | 需督导判定（M4 定范围；轮转归档随 M5） |
| 五片 skill | supervisor | M6 |
| 规则块模板 | supervisor | M6 |
| 争议流程「回发证据要求自查」 | supervisor | M6 |
| FLOW 心跳口径 | supervisor | M6 |
| L1 条款级锚点 | supervisor | M5 |
| L2 双盲抽取 | supervisor | M6 |
| 任务断言不写死产物版本 | supervisor | M4 |
| DRAWING 样例补齐 | supervisor | M4 |
| registry 与账本缺事件 | supervisor | M4 |
| 跨进程锁测试 | supervisor | M4 |
| 剩余事件 payload 形状校验 | supervisor | M4 |
| 分段轮转与归档 | supervisor | M5 |
| PRD 产物体积 | supervisor | 数据量 |
| snapshot 生成 | supervisor | 数据量（归档轮转时） |
| `prd confirm` 辅助命令 | supervisor | M4 |
| `register` 的 `--json` 输出 | supervisor | M4 |
| 写图 skill 完整化 | supervisor | M6 |
| 写图 skill 接入 DSH | supervisor | M6 |
| 图纸负例的“作弊开关”惯例 | supervisor | M4 |
| AC-68 / AC-69 只能证明退出 0 | supervisor | M4 |
| 校验器缺两条码（`machine` run 的断言面） | supervisor | M4（需口径 + 检查器） |
| 旧图的整仓 `discover` 证据 | supervisor | M5 |
| L1.5 的四条欠账 | supervisor | M4 |
| 引用链的 cap 与失败方向 | supervisor | 下一张链式引用图注册前 |
| 引用依赖边语义 | supervisor | 下一个引用既有入口的图注册前 |
| DRW-0002 T11 的 `declarations.created[0].reason` | supervisor | DRW-0002 下次 revision |
| `arch_register` 无内容快照（G-1） | supervisor | M4 设计轮 |
| `arch check` 未接线 G-2 | supervisor | M4 首图注册前评估；仍不做转 M5 |
| 启动器与解释器解析（**不做**，REQ-49） | supervisor | 不做 |
| 事件闭集计数（**不做**，REQ-52） | supervisor | 不做 |
"""

if not text.endswith("\n"):
    text += "\n"
text += open_table

io.open(PATH, "w", encoding="utf-8", newline="").write(text)
print("TODO edits applied")
