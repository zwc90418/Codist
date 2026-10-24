# T05 收据：PRD 升版不追溯与失效求交

> 图纸 `drawings/DRW-0002.md` **rev14**（`drawing_hash 953991a6…`，账本 seq 60），钉 PRD-0001 **rev11**。
> 开工基线 **HEAD = `c893e2e`**（本会话开工时 `git rev-parse HEAD`，不写死）。施工期间督导并发提交 `009c6db`（仅 3 份 dispatch/docs 文档，与本任务无关）。
> 本任务提交：`6de013a`（D-01/D-02/D-03）、`132ea84`（D-04）。只本地提交，未 push。

## 1. 结论

**交付物按合同完成，C-01…C-08 全绿**：`prd_revision.py`（`changed_refs` / `stale_drawings` / `check_milestone` / `scan`）、四份夹具、40 条收据测试。

**全量回归有 2 条红**，都在 `tests/test_check_registry.py`（T01 的文件，派工禁改）：它的 `make_root` 只复制 `prd/` 与 `ledger/`，没有 `docs/`，而 §4.4 要求 plan 读不到即报 `E_MILESTONE_UNKNOWN`。按 §5.4「不要改它」与 §11 停等裁，已出 **`proposal-1.md`**（1 行修复，隔离副本实测 7/7 OK）。

自审配方按字面跑会退 3：`ownership._check_created_global → owner_of → relative_path` 拒绝 `created` 的目录条目（T02 的 `ownership.py`，空 diff 也复现）。已出 **`proposal-2.md`**，并用「目录条目展开为覆盖文件」的等价审计证明 T05 的 19 个文件 **0 条**。

**R1 修轮（2026-10-24，裁决 `ruling-r1.md`）已按 A 落地**：上述两处修好，全量 **638 OK / 0 FAIL / 0 skip**，字面自审正常出 findings（6 条，逐条归属见 §11）。

**R2 修轮（第 4 轮 codex 审查，裁决 `ruling-r2.md`）已落 F1–F8**：全量 **653 OK / 0 FAIL / 0 skip**，codex 的四个 p1 反例已写进测试（见 §12）。

## 2. C-01…C-08

环境：`E:\python\python.exe`（3.12.9）、`PYTHONPATH=F:\codist\src`、`PYTHONIOENCODING=utf-8`。

| C | 命令 | 退出 | 关键输出首行 |
|---|---|---|---|
| C-01 | `{python} -m unittest tests.test_prd_revision` | **0** | `Ran 40 tests` / `OK` |
| C-02 | `{python} -m codist.prd_revision scan --root .` | **0** | `pass` |
| C-03 | `{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/stale` | **2** | `E_PRD_HASH_MISMATCH /prd: DRW-9999 钉 PRD-9999 rev1，rev1→rev2 的变更命中本图 scope：REQ-42；需升 revision 重钉 rev2` |
| C-04 | `{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/early` | **2** | `E_MILESTONE_NOT_READY /milestone: M2 的前置里程碑 M1 尚未收口` |
| C-05 | `{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/unknown` | **2** | `E_MILESTONE_UNKNOWN /milestone: milestone 'M9' 不在已确认划分里（M1）` |
| C-06 | `{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/close-bootstrap` | **0** | `pass` |
| C-07 | `{python} -m codist.drawing check drawings/DRW-0002.md` | **0** | `pass` |
| C-08 | `{python} -m codist.milestones check` | **0** | 无 finding（该命令只在有 finding 时打印），退出 0 |

补充（派工 §5 约束 2/4 的现场证据）：

| 命令 | 退出 | 输出 |
|---|---|---|
| `{python} -m codist.drawing check drawings/DRW-0001.md` | 0 | `pass`（钉 rev8 的旧图在 `@1` 下不变红） |
| `{python} -m codist.drawing check --stage list drawings/DRW-0002.md` | 0 | `pass`（`check_milestone` 不依赖 `confirmation`） |
| `{python} -m codist.drawing check --require-checks drawings/DRW-0002.md` | 2 | `E_CHECK_MISSING … 缺 drawing_relations`（只剩这一项，T07 的预期） |

## 3. 测试条数（修前 / 修后）

| 项 | 修前（派工基线） | 修后 |
|---|---|---|
| `unittest discover -s tests -t .` | **596 OK / 0 skip** | **636 tests：634 OK / 2 FAIL / 0 skip** |
| 本任务新增 | — | `tests.test_prd_revision` **40 条，OK** |

2 条失败均在 `tests/test_check_registry.py`：`test_event_only_is_accepted`、`test_hash_conflict_is_a_registry_mismatch`，根因与处置见 `proposal-1.md`。其余 634 条（含 `test_plan_segments`、`test_check_registry` 的另外 5 条）全绿；`test_checker_derivation_is_self_consistent` 按派生式自动通过（缺项 = `drawing_relations`）。

> **R1 修轮后（§11）**：`tests.test_check_registry` 7/7 OK、`tests.test_ownership` 32/32（+2 条回归）、全量 **638 OK / 0 FAIL / 0 skip**。上表「修后」一列是 R1 之前的原始轮记录。

## 4. 改动文件与行数

`git diff --stat 009c6db d745336`（R1 之前的 T05 交付范围）：**22 files changed, 2686 insertions(+), 0 deletions**。R1 修轮另计（§11，3 文件）。

| 文件 | 行数 | 说明 |
|---|---|---|
| `src/codist/prd_revision.py` | 372 | 新建；`changed_refs` / `stale_drawings` / `check_milestone` / `scan_findings` / `main`；在 `ceilings.file_lines=400` 内 |
| `tests/test_prd_revision.py` | 930 | 新建；40 条收据（10 组要求逐条覆盖） |
| `tests/fixtures/prd-revision/stale/` | 5 文件 | PRD rev2 正文 + rev1 产物 + registry + plan(M1) + `DRW-9999.md` |
| `tests/fixtures/prd-revision/early/` | 4 文件 | PRD rev1 + registry + plan(M1,M2 after M1) + `DRW-9998.md`（M2） |
| `tests/fixtures/prd-revision/unknown/` | 4 文件 | PRD rev1 + registry + plan(M1) + `DRW-9997.md`（M9） |
| `tests/fixtures/prd-revision/close-bootstrap/` | 4 文件 | PRD rev1 + registry + plan(M1,M2) + `DRW-0003.md`（M2） |
| `dispatch/DRW-0002/T05/{receipt,proposal-1,proposal-2}.md` | 3 文件 | 本收据与两条阻断项（新增文档） |

未改：`drawing.py`、`drawing_registry.py`、`prd_registry.py`、`prd*.py`、`drawing_prd.py`、`milestones.py`、`checklist.py`、`drawing_codes.py`、`docs/DRAWING-CODES.md`、`docs/plan.milestones.json`、共享夹具、`tests/test_check_registry.py`、`prd/**`、`drawings/**`、`ledger/**`、`reqdiscuss/**`。

## 5. `scope_drift` 自审

**按派工 §7 的字面配方**（`git worktree add <base>; git diff <base> HEAD > t05.diff; codist.scope_drift check --diff t05.diff --drawing drawings/DRW-0002.md --task T05 --root .`）：

```
scope_drift: 参数/输入错误：该声明不接受目录条目（目录条目以 / 结尾）
exit 3
```

这是 T02 的 `ownership.py` 与 T05 目录 `created` 的冲突（`_check_created_global` 把带尾斜杠的目录条目交给只接受文件的 `owner_of`）；**传空 diff 同样复现**，与 T05 的改动无关。详见 `proposal-2.md`。**R1 已按 `ruling-r1.md` 修好（`path = path.rstrip("/")`），字面配方现在能正常出 findings，结果见 §11.3。**

**等价审计**（把四个目录条目按规则⑤展开为它们覆盖的 17 个文件，其余声明一字不动；在开工基线的临时 worktree 里跑）：

| 范围 | 命令 | 结果 |
|---|---|---|
| T05 交付 `009c6db..d745336`（R1 之前） | `scope_drift check --diff t05-mine.diff --drawing t05-audit-drawing.md --task T05 --root .` | **0 条**（22 个文件：19 个代码/夹具文件落在 `created` / 模块派生 / 模块测试内，3 份新增 dispatch 文档按「新增文件」规则放行） |
| 开工基线至今 `c893e2e..d745336`（R1 之前） | 同上，`--diff t05-full.diff` | **3 条，全部来自督导并发提交 `009c6db`，无一条属于 T05**：`dispatch/DRW-0002/T05/dispatch.md:8`（`E_OWNER_UNKNOWN`，会话 id 回填）、`dispatch/M1-CLOSE/issue-inventory.md:1`（`E_OWNER_UNKNOWN`）、`docs/HANDOFF-SUPERVISOR.md:84`（`E_SCOPE_DRIFT`，全局属主 DRW-0002/T06） |

（R1 之后按 §7 原样配方复跑的结果见 **§11.3**：exit 2 / 6 条，逐条归属已分开列出。）

临时 worktree `F:\codist-t05-base` 已 `git worktree remove --force`；`git worktree list` 只剩 `F:/codist`。

## 6. §4.3 的收窄声明

`check_milestone` 里的「新 revision 必须钉最新」**只判真升版**：取 `drawings/REGISTRY.json` 里该图的最大 revision，仅当 `block.revision >` 它时才要求 `block.prd` 的 `(rev, hash)` 等于最新已注册 PRD 版本。**两态明确不判，并用测试钉住：**

- **已注册版本的重复校验不判**（REQ-37：历史图不许因 PRD 升版变红）→ `NewRevisionPinsLatestTest.test_registered_revision_repeat_check_is_not_judged`（registry 最大 rev3、当前块 rev2 钉 rev1，仍 0 finding）。
- **从未注册过的首版不判**（registry 缺失或无该图条目；没有「升级」事实可比）→ `test_first_version_without_registry_is_not_judged`（rev5 钉 rev1，0 finding）。
- 正例/反例的另一半：`test_repeat_check_of_registered_revision_pins_old_prd`（已注册 rev1 钉 rev1 旧版产物 → 通过）、`test_bumped_revision_still_pinning_old_prd_is_rejected`（rev2 仍钉 rev1 → `E_PRD_HASH_MISMATCH`，message 含「新 revision 必须钉最新已注册的 PRD rev2」）、`test_bumped_revision_pinning_latest_passes`（rev2 钉 rev2 → 通过）。

**这是对 AC-54 第 4 步的收窄**（派工 §4.3 指定）：若首版也强制钉最新，现有 45 个合成图纸的测试夹具会全红；该边界已由上述 5 条测试锁定，交由 rev15 定稿（inventory #32 / G-32）。

## 7. 夹具清单

每份都是独立项目根，`scan --root <夹具>` 直接跑；**都不含 `ledger/`**（零事件）。

| 夹具 | 内容 | 实测 |
|---|---|---|
| `stale/` | `prd/PRD-9999.md`（rev2）+ `prd/PRD-9999.rev1.json`（`schema/prd_id/revision/prd_hash/machine`）+ `prd/REGISTRY.json`（rev1/rev2）+ `docs/plan.milestones.json`（M1，`after: []`）+ `drawings/DRW-9999.md`（钉 rev1，scope 含 REQ-42，M1） | 2，点名 `DRW-9999` 与 `REQ-42` |
| `early/` | 同上但只有 rev1；plan 有 M1、M2（`after: ["M1"]`）；`drawings/DRW-9998.md` 钉 rev1（= 最新）、`milestone: M2` | 2，首行 `E_MILESTONE_NOT_READY` |
| `unknown/` | 同上 rev1；`drawings/DRW-9997.md` 钉 rev1、`milestone: M9` | 2，首行 `E_MILESTONE_UNKNOWN` |
| `close-bootstrap/` | 同上 rev1；plan 有 M1、M2（`after: ["M1"]`）；`drawings/DRW-0003.md` 钉 rev1、`milestone: M2` | 0，`pass` |

`early`/`unknown` 的图都钉最新 PRD（否则失效码会抢在里程碑码之前）；`stale` 的 milestone 是 M1（否则被 `NOT_READY` 盖住）——与派工 §6 的约束一致。

## 8. 只读性与确定性

- **只读**：`ReadOnlyTest.test_scan_does_not_touch_the_repository_copy` 对整份仓库副本跑 `scan`，跑前/跑后「相对路径 + sha256」字典逐字相等；实现不写账本、不写 `plan.milestones.json`、不写任何产物（`Ledger.events()` 只读、不建目录）。
- **确定性**：图按 `drawings/DRW-*.md` 的 stem 升序；同一图内里程碑 findings 先于失效 findings；`changed_refs` 的两侧都排序；消息里的 REQ/AC 也排序（R22）。
- **退出码**：0 / 2 / 3；参数错误（`main([])`、`main(["scan","--bogus"])`）也退 3，不占用 2（`_ArgumentParser` 同 `drawing.py`）；stdout 用 UTF-8（`sys.stdout.reconfigure`，同 `milestones.main`）。
- **回执测试**：10 组要求逐条有测试——X-01 三态、`changed_refs` 三类、`stale_drawings` 求交/不追溯/排序、缺 plan/坏 plan、`milestone.closed` 已收口与删除后 `NOT_READY`、例外只对 0003、四夹具 CLI 出口、输入缺失 4 类 + 参数错、只读快照、排序与 `pass` 输出。

## 9. 债务与风险

| # | 事项 | 处置 |
|---|---|---|
| 1 | 全量回归 2 红，均为 `tests/test_check_registry.py::make_root` 缺 `docs/` | **`proposal-1.md`**：1 行修复，隔离副本实测 7/7 OK；等裁，未改该文件 |
| 2 | `scope_drift` 字面自审退 3：`ownership` 拒绝 `created` 目录条目 | **`proposal-2.md`**：1–2 行修复 + 回归测试；等价审计已给（T05 0 条） |
| 3 | `changed_refs` 不在 `authority_of`；`prd_revision → drawing_registry / prd_registry / ledger_store` 三条调用边不在 `architecture.wiring` | 合同缺口（inventory #33 / R15-11），rev15 补符号与边；本任务只引用既有模块，未新增对外能力 |
| 4 | `milestone.closed` 不在 `EVENT_TYPES`（REQ-56 / M2） | 已收口集合当前恒为空；测试手写哈希链正确的事件来证明分支；**未**往 `ledger_codes.py` 加类型 |
| 5 | `BOOTSTRAP = {"DRW-0003": "DEC-10"}` 的引导期例外 | 只跳「前置未收口」，不跳「未知里程碑」与「钉最新」；到期日 = M1 收口；两条测试钉住（0003 放行 / 0004 拒绝 / 0003+M9 仍 `UNKNOWN`） |
| 6 | 输入口径的两处自定收窄 | 图 md 解析失败、`drawings/REGISTRY.json` 坏 → 退 3（合同只点名了 `prd/<id>.md` 与 `prd/REGISTRY.json`；两者同属「输入问题」）。`drawing check` 路径下坏 registry 同样由 `drawing.py` 退 3 |
| 7 | `scan` 枚举全部 `DRW-*.md`，未注册草稿不静默通过 | 派工 §4.1 指定；真实仓库两图都已注册，判定不变 |

## 10. proposal

- `dispatch/DRW-0002/T05/proposal-1.md`：`tests/test_check_registry.py::make_root` 缺 `docs/`，导致 2 条既有测试红（**R1 已按 A 落地，见 §11**）。
- `dispatch/DRW-0002/T05/proposal-2.md`：`scope_drift` 对 `created` 目录条目退 3（**R1 已按 A 落地，见 §11**）。

## 11. R1 修轮（fix-only）

> 裁决：`dispatch/DRW-0002/T05/ruling-r1.md`（督导，2026-10-24 21:15 +08，随提交 `25d5cad` 入册）。两条阻断项都按 **A** 落地。
> 提交：`287bfe9`（信息带 `T05-R1`）。只做下面三处，未扩面。

### 11.1 改法（逐处）

| # | 文件（属主） | 改动 | 授权 |
|---|---|---|---|
| 1 | `tests/test_check_registry.py`（T01） | `make_root` 的 `for name in ("prd", "ledger")` → `("prd", "ledger", "docs")`，并加 1 句注释说明里程碑门要读 plan | `ruling-r1.md` 授权 1（跨任务，类比 T02 C-12/C-13、T04 C-05） |
| 2 | `src/codist/ownership.py`（T02） | `_check_created_global` 在 `if not blocks or label is None: return` 之后加 `path = path.rstrip("/")` + 1 句注释：目录条目按路径名查属主，逐文件仍由 `judge_file` 的 `matches` 兜住 | `ruling-r1.md` 授权 2 |
| 3 | `tests/test_ownership.py`（T02） | 追加 2 条回归：`test_created_directory_entry_does_not_crash_global_owner_check`（目录条目 → 0 issue）、`test_created_concrete_file_is_still_judged_by_global_owner`（具体文件仍报 `E_SCOPE_DECL_INVALID`） | `ruling-r1.md` 授权 3 |

**跨任务授权声明**：上述三处均由督导在 `ruling-r1.md` 显式授权，仅限该文件列出的改动。除此之外：

- `tests/test_check_registry.py` 的其余行一字未动，`E_REGISTRY_MISMATCH` 的两条精确断言保持原样；
- 未改 `owner_of` / `relative_path` / `matches` 的签名与语义，`ownership.py` 只动那 1 行 + 1 行注释；
- `test_ownership.py` 只追加 2 条测试，未改既有用例。

### 11.2 修前 / 修后（复跑命令与结果）

| 命令 | 修前 | 修后 |
|---|---|---|
| `{python} -m unittest tests.test_check_registry` | 5/7（2 FAIL：`test_event_only_is_accepted`、`test_hash_conflict_is_a_registry_mismatch`） | **7/7 OK**，exit 0 |
| `{python} -m unittest tests.test_ownership` | 30 OK | **32 OK**（+2 条回归），exit 0 |
| `{python} -m unittest discover -s tests -t .` | 636 tests / 634 OK / **2 FAIL** / 0 skip | **638 tests / 638 OK / 0 FAIL / 0 skip** |
| `{python} -m codist.prd_revision scan --root .` | 0 | **0**（`pass`） |
| `{python} -m codist.drawing check drawings/DRW-0001.md` | 0 | **0**（`pass`） |
| `{python} -m codist.drawing check drawings/DRW-0002.md` | 0 | **0**（`pass`） |
| `{python} -m codist.drawing check --stage list drawings/DRW-0002.md` | 0 | **0**（`pass`） |
| `{python} -m codist.scope_drift check …`（§7 字面配方） | exit 3（声明解析崩溃） | exit 2，6 条 findings，逐条归属见 11.3 |

### 11.3 `scope_drift` 字面自审（派工基线 `c893e2e` 的临时 worktree）

```powershell
git worktree add F:\codist-t05-r1-base c893e2e
git diff c893e2e HEAD > F:\codist-t05-r1-base\t05.diff
cd F:\codist-t05-r1-base
{python} -m codist.scope_drift check --diff t05.diff --drawing drawings/DRW-0002.md --task T05 --root .
git worktree remove F:\codist-t05-r1-base --force
```

结果：**exit 2，6 条**；**没有一条来自 T05 自己的交付物**，分两类点名：

| 来源 | 条目 | 归属 |
|---|---|---|
| 督导并发提交（`009c6db` + `25d5cad`） | `dispatch/DRW-0002/T05/dispatch.md:8`（`E_OWNER_UNKNOWN`）<br>`dispatch/M1-CLOSE/issue-inventory.md:1`（`E_OWNER_UNKNOWN`）<br>`docs/HANDOFF-SUPERVISOR.md:84`（`E_SCOPE_DRIFT`，全局属主 DRW-0002/T06） | **不是 T05 的改动**；同 `ruling-r1.md` §注意 |
| T05-R1 的跨任务授权改动 | `src/codist/ownership.py:559`（`E_SCOPE_DRIFT`，属主 DRW-0002/T02）<br>`tests/test_check_registry.py:113`（`E_SCOPE_DRIFT`，属主 DRW-0002/T01）<br>`tests/test_ownership.py:215`（`E_SCOPE_DRIFT`，属主 DRW-0002/T02） | **按 `ruling-r1.md` 授权的三处**；改法见 11.1 |

对照：只跑 R1 提交（`git diff 25d5cad HEAD`）→ **恰好 3 条，就是上表第二类**；T05 自己交付的 22 个文件（模块、测试、四份夹具、三份 dispatch 文档）在任一范围内都是 **0 条**。临时 worktree 已移除，`git worktree list` 只剩 `F:/codist`。

### 11.4 未做 / 边界

- **未放宽 `check_milestone`**：plan 缺失仍报 `E_MILESTONE_UNKNOWN`（红的原因是夹具缺输入，不是判定太严）。
- 未动 `drawings/**`、`prd/**`、`docs/plan.milestones.json`、`ledger/**`、码表、`drawing.py`。
- 未顺手做 T06/T07。
- 新增债务按 `ruling-r1.md` §记账 由督导入册：`dispatch/**` 被**修改**的文件没有属主派生（`E_OWNER_UNKNOWN`）→ rev15 的 OWNERS/排除规则（R15-12）；`tests/test_check_registry.py` 的属主在 rev15 迁到 T10（inventory #25）。

## 12. R2 修轮（fix-only）

> 裁决：`dispatch/DRW-0002/T05/ruling-r2.md`（督导，2026-10-24 21:40 +08，随提交 `f4755b2` 入册）。来源：codex 第 4 轮审查判「不能收」的 4 条 p1（F1–F4）+ 督导补的 4 条（F5–F8）。
> 提交：`4183732`（信息带 `T05-R2`）。只改授权表里的 4 个文件：`prd_revision.py`、`ownership.py`、`test_prd_revision.py`、`test_ownership.py`。

### 12.1 F1–F8 逐条 → 改法 → 收据测试

| # | 级别 | 改法 | 测试 |
|---|---|---|---|
| F1 | p1 | 「已确认版本」改用 **账本验证过的** `drawing.validated` 事实（`_ledger_drawing_state`，`Ledger.verified_events()` + 精确 `(id, rev, hash)`）。四态：①精确命中 → 豁免（REQ-37，索引滞后不影响）；②同 `(id, rev)` 异 hash → 不判、不新报码（`E_REVISION_REWRITTEN` 归 `drawing.py`）；③该图账本里零事件 → 不判（首版收窄 G-32 不动）；④有事件且本次 rev 更大 → 必须钉最新。**账本不可读 → 不判、不加码**（账本健康归注册门禁）。删除对 `drawings/REGISTRY.json` 的依赖 | `test_ledger_confirmed_revision_ignores_stale_registry_index`（索引 13 / 块 rev14）、`test_repeat_check_of_registered_revision_pins_old_prd`、`test_bumped_revision_still_pinning_old_prd_is_rejected`、`test_bumped_revision_pinning_latest_passes`、`test_first_version_without_ledger_is_not_judged`、`test_registered_revision_repeat_check_is_not_judged`（账本精确命中 rev2 + rev3 事件）、`test_same_revision_with_different_hash_is_not_judged_here`、`test_unreadable_ledger_does_not_add_findings` |
| F2 | p1 | `_closed_milestones` 改 `verified_events()`；验证失败（`LedgerError`/`OSError`）按未收口，message 明写「账本未通过验证，无法确认收口」 | `test_unverified_closed_line_is_rejected`（裸 `milestone.closed` 行 → `NOT_READY`）、`test_unreadable_ledger_is_treated_as_unclosed` |
| F3 | p1 | plan 严格校验：条目必须是对象、`id` 非空且唯一、`after` 必须存在且是字符串数组、引用已声明 id、不许指向自己、`milestones` 空数组也拒；message 点名 `milestones[i]/键` | `test_plan_entries_must_be_objects`、`test_plan_ids_must_be_unique`、`test_plan_after_must_exist_and_be_a_string_array`（缺 `after` / `"M1"` / `[1,null]` 三例）、`test_plan_after_must_reference_declared_ids`、`test_plan_after_cannot_point_to_itself`、`test_plan_with_empty_milestones_is_rejected` |
| F4 | p1 | `ownership.py`：`judge_file` 的**新文件**分支也过 `_global_owner_drift`（落别人模块前缀 → 拒；无属主的新路径仍放行）；`_check_created_global` 对目录条目 + `baseline` 逐个查被覆盖路径的全局属主，不是本任务 → `E_SCOPE_DECL_INVALID` 并点名路径 | `test_new_file_in_another_owners_module_is_refused`、`test_new_file_without_any_owner_is_allowed`、`test_created_directory_covering_others_baseline_path_is_invalid` |
| F5 | p2 | `_stale_findings` 输入严格：`prd`/`scope` 缺失或类型错、`prd.id` 非字符串、`prd.rev` 非整数、`scope.*` 非数组或含非字符串 → `InputError`（退 3），不再静默返回「不失效」 | `test_bad_prd_or_scope_shape_exits_three`（8 个反例） |
| F6 | p2 | BOOTSTRAP 收紧为三条同时成立：`DRW-0003` **且** 未收口前置只有 `M1` **且** M1 仍未收口；注释写「到期 = M1 收口，届时删除整个表」 | `test_bootstrap_only_exempts_when_m1_is_the_only_pending`（0003 M3 含 M2 前置 → `NOT_READY`）+ 原 0003/0004/M9 三条 |
| F7 | p2 | `main` 补 `UnicodeError` → 退 3（`UnicodeDecodeError` 是 `ValueError` 子类，否则以退 1 逃出）；`_load_plan` 的坏编码单独转 `InputError` | `test_bad_utf8_inputs_exit_three`（`prd/REGISTRY.json`、`prd/*.md`、`plan.milestones.json`、图纸 md 四处） |
| F8 | p3 | 三处测试修正：①历史产物测试先写图再断言（不再空枚举通过）；②「已注册版本」用账本精确命中的 rev2 + rev3 事件（原注释与夹具不符）；③输出测试不再拿 `DRAWING_CODES[...].fix` 当期望（改断言 `fix: ` 前缀且非空） | 见 `test_pinned_version_is_read_from_its_artifact`、`test_registered_revision_repeat_check_is_not_judged`、`test_findings_print_code_path_and_fix` |

**边界声明（F1）**：账本不可读时本判定**不判、不加码**（账本健康由注册门禁负责）；`_latest_prd` 仍用 `prd/REGISTRY.json`（PRD 版本索引与「图是否已注册」是两件事）。

### 12.2 修前 / 修后（复跑命令与结果）

| 命令 | 修前（R1 后） | 修后（R2） |
|---|---|---|
| `{python} -m unittest tests.test_prd_revision` | 40 OK | **52 OK** |
| `{python} -m unittest tests.test_ownership` | 32 OK | **35 OK**（+3 条 F4 回归） |
| `{python} -m unittest discover -s tests -t .` | 638 OK / 0 FAIL / 0 skip | **653 tests / 653 OK / 0 FAIL / 0 skip** |
| `{python} -m codist.prd_revision scan --root .` | 0 | **0**（`pass`） |
| `{python} -m codist.drawing check drawings/DRW-0001.md` | 0 | **0**（`pass`） |
| `{python} -m codist.drawing check drawings/DRW-0002.md` | 0 | **0**（`pass`） |
| `{python} -m codist.drawing check --stage list drawings/DRW-0002.md` | 0 | **0**（`pass`） |
| `{python} -m codist.milestones check` | 0 | **0**（无 finding） |

### 12.3 codex 四个 p1 反例（已写进测试，不只是手跑）

| 反例 | 修前 | 修后（测试钉住） |
|---|---|---|
| p1-1 `REGISTRY` 最大 rev13、块是已注册 rev14 → 误报 `E_PRD_HASH_MISMATCH` | 成立（复现） | `test_ledger_confirmed_revision_ignores_stale_registry_index` → `check_milestone == []` |
| p1-2 `early` + 一行裸 `milestone.closed` → `pass` | 成立（复现） | `test_unverified_closed_line_is_rejected` → `E_MILESTONE_NOT_READY` + 「账本未通过验证」 |
| p1-3 M2 去掉 `after` / 改成 `"M1"` / 改成 `[1,null]` → `pass` | 成立（复现） | `test_plan_after_must_exist_and_be_a_string_array` → 三种都 `E_MILESTONE_UNKNOWN` |
| p1-4 目录 `created` 吃掉别人既有文件；无声明的新文件落别人模块 → 放行 | 成立（复现） | `test_created_directory_covering_others_baseline_path_is_invalid` / `test_new_file_in_another_owners_module_is_refused` → 非空 |

### 12.4 `scope_drift` 字面自审（临时 worktree = 派工基线 `c893e2e`）

按 §7 原样配方跑（代码用当前 `F:\codist\src`）：**exit 2，6 条**。与 §11 相比**没有新增第 7 条**——`scope_drift` 按「被改路径」出一条，`ownership.py` 本轮虽又改了几行，仍只算这一条路径（行号从 559 移到 555）。

| 来源 | 条目 | 归属 |
|---|---|---|
| 督导并发提交（`009c6db` / `25d5cad` / `f4755b2`） | `dispatch/DRW-0002/T05/dispatch.md:8`、`dispatch/M1-CLOSE/issue-inventory.md:1`（`E_OWNER_UNKNOWN`）、`docs/HANDOFF-SUPERVISOR.md:84`（`E_SCOPE_DRIFT`，属主 T06） | 不是 T05 的改动 |
| T05-R1/R2 跨任务授权改动 | `src/codist/ownership.py:555`（属主 T02）、`tests/test_check_registry.py:113`（属主 T01）、`tests/test_ownership.py:215`（属主 T02） | 按 `ruling-r1.md` / `ruling-r2.md` §2 授权 |

对照：只跑 R2 提交（`f4755b2..HEAD`）→ **2 条**（`ownership.py`、`test_ownership.py`），均为本轮授权的跨任务改动；T05 自己交付的文件（`prd_revision.py`、`test_prd_revision.py`、四份夹具、dispatch 文档）**0 条**。临时 worktree 已移除，`git worktree list` 只剩 `F:/codist`。

### 12.5 边界与债务（本轮不做）

- **`prd_revision.py` 372 → 455 行，越过 `ceilings.file_lines: 400`**。校验器只校验 ceiling 形状、不实测行数（`drawing check` 仍 pass）；本轮是 fix-only，未拆模块。建议后续把「plan 严格校验」拆到独立模块或与 R15-13（930 行测试）一并处置。
- **「已收口 → 放行」的正例在 REQ-56 之前无法构造合法事件**（`milestone.closed` 不在 `EVENT_TYPES`，`verified_events` 必拒）；本轮只证「裸行被拒」，正例留到 M2 的 REQ-56。
- F1 的账本不可读边界按裁决「不判、不加码」，已用 `test_unreadable_ledger_does_not_add_findings` 钉住。
- 合同级项未修（已由督导入册）：`G-32`（首版适用面）、`G-33`（`changed_refs` 字段投影）、`R15-13`（930 行测试）、空 `drawings/` 的 scan 覆盖边界。

T05 回执结束。
