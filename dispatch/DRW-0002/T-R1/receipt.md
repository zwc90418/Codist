# DRW-0002 / T-R1 收据：复核修正（F1–F6）

合同：`drawings/DRW-0002.md` rev14（`drawing_hash 953991a6…`，账本 seq 60，钉 PRD-0001 rev11）。
基线：开工时 `git rev-parse HEAD` = **`48fce1a`**（督导提交的整体审查 prompt 之后）。
环境：`{python}` = `E:\python\python.exe`（3.12.9）；`PYTHONPATH=F:\codist\src`；`PYTHONIOENCODING=utf-8`。
本轮只修实现与测试：不改合同、不改图纸、不改 PRD；只本地提交，未 push。

“修前”一列来自 `48fce1a` 的临时 worktree（`PYTHONPATH=<worktree>/src`）实跑，不是推断。

| F# | 命令 / 复现 | 修前 | 修后 | 测试文件名 |
|---|---|---|---|---|
| F1 | `_check_ledger_revision(block, [validated])` + `check_revision(block, [], findings, ledger_confirms=True)`；registry 为空、账本同 `(id, rev, hash)` | `confirmed=True` 但 `E_REVISION_NOT_MONOTONIC`（registry 空即要求 rev1） | `0` finding | `tests/test_review_fixes.py::F1RegistryIndexTest` |
| F2 | `judge(diff("src/codist/ledger.py"), DRW-0001, T01, blocks=[0001, 0002])` | `0` finding；同时 `owner_of(...)=Owner(rule=1, drawing=DRW-0002, name=T09)` | `E_SCOPE_DRIFT`：`该路径已移交，现属主是 DRW-0002/T09` | `tests/test_review_fixes.py::F2GlobalOwnerTest` |
| F3 | `declaration_issues(DRW-0002, T02 + writes:["docs/"], owners)` | `0` issue（`docs/` 吃掉 `docs/PROGRESS.md`） | `E_SCOPE_DECL_INVALID`，点名 `docs/PROGRESS.md` 与属主 `DRW-0002/T01` | `tests/test_review_fixes.py::F3WritesPrefixTest` |
| F4 | `decision.check(block, findings)`，`decisions: [1] / ["not a record"] / [None]` | `0` finding（非对象被静默跳过） | `E_DECISION_INCOMPLETE`，路径指到 `/decisions/0` | `tests/test_review_fixes.py::F4NonRecordTest` |
| F5 | `decision.check(rev2_block, findings, root)`，root 内有 `DRW-0010.rev1.json` 且同 id 的 `decision` 段不同 | `0` finding（`check_supersession` 没有调用者） | `E_DECISION_REOPENED`（`/decision`）；产物缺失/已登记版本不误报 | `tests/test_review_fixes.py::F5PreviousArtifactTest` |
| F6 | `cd %TEMP%; {python} -m codist.drawing check F:\codist\drawings\DRW-0002.md --root F:\codist` | 退 2；11 条 `E_OWNER_UNKNOWN`（读 cwd 的 `"."`，不是 `--root`） | `pass` / 0 | `tests/test_review_fixes.py::F6RootTest` |

## 修法（一句话）

- **F1**：`check_revision` 在 `ledger_confirms=True` 时直接放行 registry 的单调性判定；同版本 hash 不同仍报 `E_REVISION_REWRITTEN`。
- **F2**：`judge_file` 先按全局属主（`registered_blocks` + `OWNERS`）解析路径；旧图任务命中已移交模块报 `E_SCOPE_DRIFT` 并点名现属主。`created` 声明也按全局属主判（`_check_created_global`）。
- **F3**：`_check_writes_target` 按 `owners` 表做目录前缀覆盖检查，别人的具体文件被目录条目盖住即 `E_SCOPE_DECL_INVALID`。
- **F4**：`decisions` 数组逐项要求对象，非对象报 `E_DECISION_INCOMPLETE` 并指到下标。
- **F5**：`decision.check` 增加 `root`，读同图上一版产物并调用 `check_supersession`；当前版本已登记或产物缺失时跳过（不回判已注册历史）。
- **F6**：`run_attached_checks → validate_machine → 六项检查器` 统一收 `root`；`ownership` 内部 `"."` 全部换成传入 root。

## 验收（全在最终 HEAD 上真跑）

```
{python} -m unittest discover -s tests -t .        → Ran 560 tests / OK（0 failures，0 skip）
{python} -m codist.drawing check drawings/DRW-0002.md          → pass / 0
{python} -m codist.drawing check drawings/DRW-0001.md          → pass / 0
{python} -m codist.drawing check --stage list drawings/DRW-0002.md → pass / 0
{python} -m codist.plan --check                     → 0（docs/PROGRESS.md 与派生一致）
cd %TEMP%; {python} -m codist.drawing check F:\codist\drawings\DRW-0002.md --root F:\codist → pass / 0
```

账本侧证：`drawing check DRW-0002` 复跑前后事件数 **60 → 60**（rev14 的 `drawing.validated` 仍 1 条）。

## 自审（scope_drift）

```
# 基线 = 开工 HEAD；task T02（本轮改动横跨 T01/T02/T03，按授权表逐条对应）
git worktree add F:\codist-tr1-base 48fce1a
git diff 48fce1a HEAD > F:\codist-tr1-base\tr1.diff
cd F:\codist-tr1-base
{python} -m codist.scope_drift check --diff tr1.diff --drawing drawings/DRW-0002.md --task T02 --root .
```

| finding | 对应授权 |
|---|---|
| `E_SCOPE_DRIFT src/codist/drawing_schema.py:346` | **F1**（该文件只许改 `check_revision`） |
| `E_SCOPE_DRIFT src/codist/decision.py:22` | **F4/F5**（`decision.py`）+ F6 的 `root` 参数 |
| `E_SCOPE_DRIFT src/codist/drawing.py:80` | **F6**（只把 `root` 传进检查器链） |
| `E_SCOPE_DRIFT src/codist/declarations.py:104` | **F6 正文点名**的 `declarations.check`；授权表漏列该文件（见风险 1） |
| `E_SCOPE_DRIFT tests/test_check_registry.py:72` | **tests/ 新增/修改**（许可）；属主变更 rev15 处理 |
| `E_SCOPE_DRIFT tests/test_drawing_contract.py:40` | **tests/ 新增/修改**（许可） |

`ownership.py` / `scope_drift.py` 没有 finding（T02 自己的模块）。其余路径 0 条：授权表之外没有改动。
`T-R1` 后只有本收据追加（`dispatch/**` 新文件，按 `created` 语义放行）。

收据定稿后又对 `48fce1a..7710a78` 复跑一次：同样 6 条，全部在上表里；退出 2 是“有 finding”
的预期值，不是命令失败。

## 提交

`6989eb1` F1 → `5dc1737` F2/F3 → `135e2be` F4/F5 → `4c8d94c` F6 → 本收据提交。

## 风险 / 未决

1. **授权表漏列 `src/codist/declarations.py`**：F6 正文明确要求 `declarations.check` 接 `root`，
   授权表却没这一行。改动只有签名（多一个未使用的 `root`），保留并请 rev15 补列；若要“表外一律
   收回”，则 F6 的“六个检查器统一签名”不成立，需督导改口径。
2. **F5 对已登记版本不回判**：rev13→rev14 的 `DEC-03` 文字确实变过；若对已注册版本也判，
   `drawing check DRW-0002` 会因历史记录变红。实现按 DEC-03 的“已注册即历史事实”口径跳过，
   只判新版本；这一点写进 `decision.check` 的 docstring 与测试。
3. **F2 保留旧图 `import_only` 单行迁移通道**：`import-only.diff` 是 T10 C-09 的既有命令，且
   旧图对已移交模块的普通改动已一律红；该通道不覆盖实现行改动。
4. **`ownership.py` 871 行**（779 → 871，> 图纸 `ceilings.file_lines: 400`）：沿用 T02 复核
   §3.3 的 ratchet 例外（owner=supervisor，rev15 拆 `ownership.py` + `owners_table.py`）；本轮
   只按 F2/F3/F6 追加，未新建模块。
