"""追加 OPS-LOG §53：五张 M9b 图纸全部注册、三个真实缺陷与一条注册口径的修正。"""

from pathlib import Path

PATH = Path(r"F:\codist\dispatch\M8\OPS-LOG.md")
text = PATH.read_text(encoding="utf-8")

SECTION = """
## 53. M9b 五张图纸全部注册（2026-11-26 02:50–03:50）

### 53.1 结果

| 图纸 | REQ | 任务 | AC case | 注册时状态 |
|---|---|---|---|---|
| `DRW-0026` | REQ-169 | 3（全 build） | AC-195 ×3 | 仅 1 条已豁免 warn |
| `DRW-0027` | REQ-170/171 | 3（2 align + 1 build） | AC-196 ×3、AC-197 ×5 | 仅 1 条已豁免 warn |
| `DRW-0028` | REQ-175/177 | 4（3 build + 1 integration） | AC-201 ×5、AC-203 ×4 | 仅 1 条已豁免 warn |
| `DRW-0029` | REQ-178/179/08/11 | 5 | AC-204 ×5、AC-205 ×5、AC-13、AC-16 | 仅 1 条已豁免 warn |
| `DRW-0030` | REQ-180/181 | 4 | AC-206 ×4、AC-207 ×4 | 仅 1 条已豁免 warn |

`REVIEW-DEBT` 47 条（新增 5 条图纸占位 + 2 条 ARCH 占位），`EXPECTED_DEBT_TOTAL` 一路 40→47。

### 53.2 出图阶段抓到的三个真实缺陷（不是文档问题）

1. **`DRW-0026`：`ledger_view.py` 400/400 的容量墙**。草稿首版把四项过滤 + 摘要 + L3/L4 投影全压在它身上，
   worker 读行数读出来的；处置是 ARCH rev42 增 `ledger_query` 并同轮重排。**先出图、后补 ARCH** 的顺序比先猜模块省一版修订。
2. **`DRW-0027`：`REQ-171` 的干跑时序闸根本没实现**。`drawing_relations._check_dry_run` 只校验 64 位 hash 与带时区 `at`，
   **没有比较 `at` 与注册时刻**；`dry_run.py` 的 `E_DRY_RUN_LATE` 只在落账后再调 `dry_run.run()` 时生效。
   PRD 的判据是「`at` 晚于注册时刻即 block」。这张图因此从「纯 align」变成「2 align + 1 build」，
   这是 M9 余量里第一条**由出图核对发现、而不是由测试红发现的**实现缺口（D-CH27）。
3. **`DRW-0029`：`REQ-11` 的 `AC-17`/`AC-45` 分工没落进 `traces`**。我在分工上把这两条人工判据指到 `DRW-0030` 的交接任务，
   但 `DRW-0030` 的 `T02` 没有把它们写进 `traces.ac_refs`，于是 `closure check --milestone M9` 报
   `E_MILESTONE_NOT_READY AC-17/AC-45: 没有被任何已注册图的任务 traces.ac_refs 认领`。
   处置：`DRW-0030` 需要一次 **rev2 amend**（只加这两条 `ac_refs`），在它的 T01 开工前完成——
   **需求不留白**这条硬规矩的意思就是：分工写在派工书里不算，写进图纸 `traces` 才算（D-CH28）。

### 53.3 注册流的四条口径（都踩过一遍）

1. **草稿不写 `drawings/`**：先落 `dispatch/M9/DRAW-M9B/DRW-00NN.draft.md`，注册时才移入；否则 `09-closure`/`12-review-debt`
   立刻把未注册图纸当成「已注册缺评审债」而变红（D-CH25）。
2. **占位必须走模板**：`reviews/<ID>.rev<N>.placeholder.json` 的 `prompt` 字段要逐字节等于
   `review_placeholder.make_placeholder` 的结果，手写会被 `E_PLACEHOLDER_SHAPE` 拒（D-CH29）。
3. **注册不写债务表**：`drawing check --stage full` 成功只写 `drawings/REGISTRY.json` 与 `arch` 快照，
   `REVIEW-DEBT` 那条要另跑 `debt_add_drawing.py` 补，否则 `E_REVIEW_DEBT_COVERAGE` 红。
4. **干跑「处置」列不许出现 `open`/`TODO`/`待定`/`未处置`**：`dry_run._dispositions` 按这些词判未闭环，
   我在 `DRW-0027` 的处置里写了 `E_DRY_RUN_OPEN` 这个错误码，被判成「缺口 1 没有有效处置」——**引用错误码也算「未处置」**（D-CH30）。
"""

marker = "## 53."
if marker in text:
    raise SystemExit("section 53 already present")
PATH.write_text(text.rstrip("\n") + "\n" + SECTION, encoding="utf-8", newline="\n")
print("appended; new length", len(PATH.read_text(encoding="utf-8")))
