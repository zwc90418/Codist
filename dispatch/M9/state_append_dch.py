"""在 SUPERVISOR-STATE 的缺陷表尾部追加 D-CH23…D-CH31（幂等）。"""

from pathlib import Path

PATH = Path(r"F:\codist\dispatch\M9\SUPERVISOR-STATE.md")
text = PATH.read_text(encoding="utf-8")
if "| D-CH23 |" in text:
    raise SystemExit("already present")

ROWS = """| D-CH23 | **所有 ARCH 版本的 impact 记录共用一份 `impact35-defenses.json`**：rev36–rev40 的 `three_defenses` 讲的都是 rev35 的「`supervisor`/`supervisor_config` planned→existing」，与各自版本不符 | `arch/impacts/PRD-0001.rev40__ARCH-0001.rev3[6-9].json` 与 `rev40.json` 的 `three_defenses.scope_drift` 逐字相同 | 自 rev41 起单版单写（`impact41/42/43-defenses.json`）；历史五条**不追改**（改它等于改历史），登记为复核债：收口批的 astra 批次要能说清「这五条记录讲的是 rev35 的事」 |
| D-CH24 | **`write_record` 撞名生成 `.r2.json`/`.r3.json`**：同一 `(PRD rev40, ARCH revN)` 出现三份记录，我手动把 r3 内容写回规范名并删掉 r2/r3 | `arch/impacts/PRD-0001.rev40__ARCH-0001.rev41.*.json` 的产生与合并 | 工具化：`arch_add_module.py` 改成「干算 → 加宽 → 一次 `write_record`」；`arch_promote.py` 同口径。中间态删除必须留痕（OPS-LOG §51.4） |
| D-CH25 | **派工书让草稿写进 `drawings/`，把门禁打红**：未注册图纸一出现，`09-closure`/`12-review-debt` 立刻报 `E_REVIEW_DEBT_COVERAGE: 已注册图纸 DRW-0026 不在债务清单里` | `dispatch/M9/DRAW-M9B/README.md` §7 原文；`drawings/DRW-0026.md` 于 02:11 出现后门禁变红 | README 改为「草稿落 `dispatch/M9/DRAW-M9B/`，注册时才移入 `drawings/`」；20 分钟内修掉，后续四张图未再复发 |
| D-CH26 | **我把已存在的 `dispatch/M9/arch_bump.py` 整份覆盖了**（转正工具，rev36–rev40 在用），因为 `write` 前没查目标路径是否存在 | `git status` 里该文件显示 `M` 而我以为是 `??` | 从 HEAD 恢复并核对 `--help`；新脚本改名 `arch_add_module.py`；规则：写 `dispatch/M9/*.py` 前先 `Test-Path`，出现 `M` 即停手核对 |
| D-CH27 | **`REQ-171` 的「干跑 `at` 不晚于注册时刻」根本没实现**：`drawing_relations._check_dry_run` 只校验 64 位 hash 与带时区格式；`dry_run.py` 的 `E_DRY_RUN_LATE` 只在落账后再调 `dry_run.run()` 时生效 | `DRW-0027` 出图核对（`dispatch/M9/DRAW-M9B/report-DRW-0027.md` 三栏表第 2 栏） | 归 `DRW-0027/T03`（build）；这也是 M9 余量里第一条**由出图核对发现、而非测试红发现**的实现缺口 |
| D-CH28 | **分工写在派工书里不算，写进图纸 `traces` 才算**：我把 `REQ-11` 的 `AC-17`/`AC-45` 指到 `DRW-0030/T02`，但图纸 `traces.ac_refs` 只写了 `AC-206`，`closure check` 报两条「没有任务认领」 | `closure check --milestone M9` 的两条 `E_MILESTONE_NOT_READY` | `DRW-0030` rev2 amend（只加两条 `ac_refs` + 人工记录路径）；此后出图 checklist 加一条「每个 AC 必须在某任务的 `traces.ac_refs` 里」 |
| D-CH29 | **占位评审必须走模板**：`reviews/<ID>.rev<N>.placeholder.json` 的 `prompt` 要逐字节等于 `review_placeholder.make_placeholder` 的结果，手写被 `E_PLACEHOLDER_SHAPE` 拒 | `drawing check --stage full` 对 `DRW-0026` 的首次注册 | 统一用 `dispatch/M9/placeholder_make.py` / `drawing_register.py`；ARCH 侧三份手写占位也一并重生成 |
| D-CH30 | **注册不写债务表**：`--stage full` 成功只写 `drawings/REGISTRY.json` 与快照，`REVIEW-DEBT` 那条要另跑脚本，否则 `E_REVIEW_DEBT_COVERAGE` 红 | `DRW-0026` 注册后 09-closure/12-review-debt 双红 | `debt_add_drawing.py` 固化这一步；每加一条债同步 `EXPECTED_DEBT_TOTAL` 与 `OUTSTANDING`（本轮 40→48） |
| D-CH31 | **干跑「处置」列出现 `open` 字样即为未闭环**：`dry_run._dispositions` 按 `open/TODO/待定/未处置` 判，我在 `DRW-0027` 的处置里写了错误码 `E_DRY_RUN_OPEN`，被判成「缺口 1 没有有效处置」 | `drawing check --stage full` 的 `E_DRY_RUN_OPEN / 干跑缺口 1 没有有效处置` | 写处置时不引错误码原文；`dry-run.md` 模板注释里写明这条 |
"""

marker = "\n\n## 九、裁定：宿主 Goal 与 codist 长程编排权"
if marker not in text:
    raise SystemExit("anchor not found")
text = text.replace(marker, "\n" + ROWS + marker, 1)
PATH.write_text(text, encoding="utf-8", newline="\n")
print("appended defect rows D-CH23..D-CH31; length", len(text))
