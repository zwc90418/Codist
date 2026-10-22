**结论：能收**（无 p0/p1；下列 p2 不阻断）。`impl-line` 稳定 2、`import-only` 稳定 0、`undeclared` 2、`nope` 3；W-18/W-19 入边未认领 `drawing`/`milestones`；全量 364、专项 30 均自跑通过。

**表 1：关键合同复核**

| 位置 | 现象 | 依据 | 建议 | 级别 |
|---|---|---|---|---|
| [scope_drift.py:310-327](src/codist/scope_drift.py#L310-L327) | 三夹具 0/2/2；`impl-line` 首行点名 `drawing.py:80`；`nope.diff` 3 无 Traceback | 实跑 `EXIT[import-only]=0`、`EXIT[impl-line]=2`、`EXIT[undeclared]=2`、`EXIT[nope]=3` | 保持 | 通过 |
| [scope_drift.py:147-156](src/codist/scope_drift.py#L147-L156)；[test_scope_drift.py:188-214](tests/test_scope_drift.py#L188-L214) | 多段/多 hunk/上下文/行号；截断、缺头部、路径不符均 `ValueError` → CLI 3 | 自跑 probe；`test_parse_multiple_files_hunks...`、`test_malformed_diff...` | 保持 | 通过 |
| [scope_drift.py:15-18](src/codist/scope_drift.py#L15-L18)、模块导入图 | `SCOPE_CODES` 恰 2 个且 fix 非空；无 `codist.ledger`；`judge`/`parse_diff` 无 IO | [test_scope_drift.py:115-119](tests/test_scope_drift.py#L115-L119)；`sys.modules` probe 仅 `codist.codes/drawing_codes/drawing_parse/scope_drift` | 保持 | 通过 |
| [scope_drift.py:185-193](src/codist/scope_drift.py#L185-L193) | 只取 authority 符号的 `from` 出边；W-18/W-19 入边不认领 `drawing.py`/`milestones.py`；W-23 出边认领 `ledger_codes` | probe：T01 清空 import_only 后 `drawing.py`/`milestones.py` 仍报；`ledger_codes.py` 放行；T06 放行 drawing/milestones | 保持 | 通过 |
| [scope_drift.py:240-263](src/codist/scope_drift.py#L240-L263) | forbidden 先判；新增放行但 `prd/**` 不放；删除一律报；重命名源/目标都查 | [test_scope_drift.py:75-83](tests/test_scope_drift.py#L75-L83)、[:93-100](tests/test_scope_drift.py#L93-L100)、[:102-109](tests/test_scope_drift.py#L102-L109)、[:231-243](tests/test_scope_drift.py#L231-L243) | 保持 | 通过 |
| [scope_drift.py:232-237](src/codist/scope_drift.py#L232-L237)、[:259](src/codist/scope_drift.py#L259) | 测试文件按最长模块前缀；T01 的 `test_ledger`/`test_ledger_split` 放行；T02 判 `test_ledger.py` 报 | [test_scope_drift.py:72-73](tests/test_scope_drift.py#L72-L73)、[:111-113](tests/test_scope_drift.py#L111-L113)、[:177-186](tests/test_scope_drift.py#L177-L186) | 保持 | 通过 |
| [scope_drift.py:224-229](src/codist/scope_drift.py#L224-L229)、[:251-256](src/codist/scope_drift.py#L251-L256) | import_only 逐行完整单行 import；跨行/括号续行报；优先于模块/测试认领 | [test_scope_drift.py:85-100](tests/test_scope_drift.py#L85-L100)、[:153-159](tests/test_scope_drift.py#L153-L159)；实跑 0/2 | 保持 | 通过 |
| [test_scope_drift.py](tests/test_scope_drift.py) | 无空断言、不只断退出码；十条 AC 全覆盖；夹具确实成对 0/2 | 30 tests OK；`impl-line` 两次 stdout 235 B 逐字相同；无绝对路径/主机名 | 保持 | 通过 |
| 全仓 | 364 tests OK（334 基线 + 30）；仅 T05 新增文件，无已跟踪改动 | `Ran 364 tests ... OK`；`git diff --stat` 空；`git status` 仅 `?? src/codist/scope_drift.py` 等四项 | 保持 | 通过 |

**表 2：不阻断的 p2**

| 位置 | 现象 | 依据 | 建议 | 级别 |
|---|---|---|---|---|
| [scope_drift.py:201-202](src/codist/scope_drift.py#L201-L202)、[:325](src/codist/scope_drift.py#L325)；[DRW-0001.md:88](drawings/DRW-0001.md#L88) | finding 只有 `path:line` 与规则文案，缺“该行内容摘要（≤60 字符）” | 实跑首行；`_finding` 只收 detail | detail 附 `change.text[:60]` | p2 |
| [scope_drift.py:140-144](src/codist/scope_drift.py#L140-L144) | 只有 `diff --git` 头、无 `---/+++`/hunk 的段被当零变更接受；归属模块时退出 0 | probe：header-only → `rc: 0`；[test_scope_drift.py:205-214](tests/test_scope_drift.py#L205-L214) 未覆盖 | 要求 `---/+++` 或显式 rename/mode 元数据；补测试 | p2 |
| [scope_drift.py:259](src/codist/scope_drift.py#L259)；[DRW-0001.md:85](drawings/DRW-0001.md#L85) | 测试属主用 `allowed`（authority + 一跳出边目标），规则③字面只认 `authority_of` | T06 可经 W-18/W-19 认领 `tests/test_ledger_store.py`（当前无此文件） | 收窄到 authority，或把“出边目标也算”写进图纸 | p2 |
| [scope_drift.py:251](src/codist/scope_drift.py#L251) vs [:259](src/codist/scope_drift.py#L259)；[DRW-0001.md:86](drawings/DRW-0001.md#L86) | import_only 先于测试属主判，比图纸“测试→import_only”顺序更严；r2 只要求优先于模块规则 | [test_scope_drift.py:153-159](tests/test_scope_drift.py#L153-L159) | 保持或补合同说明；无放行错误 | p2 |
| [scope_drift.py:215](src/codist/scope_drift.py#L215) | 绝对路径的 DECL_INVALID 文案只写“不能含 ..” | [test_scope_drift.py:161-171](tests/test_scope_drift.py#L161-L171) 用绝对路径覆盖 | 文案改为“须相对且不得含 ..” | p2 |

**自跑记录**
- `python -m unittest discover -s tests -t .` → `Ran 364 tests ... OK`，退出 0。
- `python -m unittest tests.test_scope_drift` → `Ran 30 tests ... OK`，退出 0。
- `check`：import-only **0**；impl-line **2**，首行 `E_SCOPE_DRIFT src/codist/drawing.py:80 已声明 import_only 却改了实现行；必须能证明每处变更都是完整单行 import`；undeclared **2**；`nope.diff` **3** 且 stderr 无 Traceback。
- 同一 `impl-line.diff` 两次：235 B，逐字相同；stdout 无 仓库根、无主机名。
- `git status --porcelain` 仅 `?? dispatch/DRW-0001/T05/`、`?? src/codist/scope_drift.py`、`?? tests/fixtures/scope-drift/`、`?? tests/test_scope_drift.py`；`git diff --stat` 空。

T01/T02/T04 的已知债务按提示未重复计入。

REVIEW-END
