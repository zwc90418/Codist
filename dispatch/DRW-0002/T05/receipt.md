# T05 收据：PRD 升版不追溯与失效求交

> 图纸 `drawings/DRW-0002.md` **rev14**（`drawing_hash 953991a6…`，账本 seq 60），钉 PRD-0001 **rev11**。
> 开工基线 **HEAD = `c893e2e`**（本会话开工时 `git rev-parse HEAD`，不写死）。施工期间督导并发提交 `009c6db`（仅 3 份 dispatch/docs 文档，与本任务无关）。
> 本任务提交：`6de013a`（D-01/D-02/D-03）、`132ea84`（D-04）。只本地提交，未 push。

## 1. 结论

**交付物按合同完成，C-01…C-08 全绿**：`prd_revision.py`（`changed_refs` / `stale_drawings` / `check_milestone` / `scan`）、四份夹具、40 条收据测试。

**全量回归有 2 条红**，都在 `tests/test_check_registry.py`（T01 的文件，派工禁改）：它的 `make_root` 只复制 `prd/` 与 `ledger/`，没有 `docs/`，而 §4.4 要求 plan 读不到即报 `E_MILESTONE_UNKNOWN`。按 §5.4「不要改它」与 §11 停等裁，已出 **`proposal-1.md`**（1 行修复，隔离副本实测 7/7 OK）。

自审配方按字面跑会退 3：`ownership._check_created_global → owner_of → relative_path` 拒绝 `created` 的目录条目（T02 的 `ownership.py`，空 diff 也复现）。已出 **`proposal-2.md`**，并用「目录条目展开为覆盖文件」的等价审计证明 T05 的 19 个文件 **0 条**。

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

## 4. 改动文件与行数

`git diff --stat 009c6db HEAD`：**22 files changed, 2686 insertions(+), 0 deletions**。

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

这是 T02 的 `ownership.py` 与 T05 目录 `created` 的冲突（`_check_created_global` 把带尾斜杠的目录条目交给只接受文件的 `owner_of`）；**传空 diff 同样复现**，与 T05 的改动无关。详见 `proposal-2.md`。

**等价审计**（把四个目录条目按规则⑤展开为它们覆盖的 17 个文件，其余声明一字不动；在开工基线的临时 worktree 里跑）：

| 范围 | 命令 | 结果 |
|---|---|---|
| 本任务提交 `009c6db..HEAD` | `scope_drift check --diff t05-mine.diff --drawing t05-audit-drawing.md --task T05 --root .` | **0 条**（22 个文件：19 个代码/夹具文件落在 `created` / 模块派生 / 模块测试内，3 份新增 dispatch 文档按「新增文件」规则放行） |
| 开工基线至今 `c893e2e..HEAD` | 同上，`--diff t05-full.diff` | **3 条，全部来自督导并发提交 `009c6db`，无一条属于 T05**：`dispatch/DRW-0002/T05/dispatch.md:8`（`E_OWNER_UNKNOWN`，会话 id 回填）、`dispatch/M1-CLOSE/issue-inventory.md:1`（`E_OWNER_UNKNOWN`）、`docs/HANDOFF-SUPERVISOR.md:84`（`E_SCOPE_DRIFT`，全局属主 DRW-0002/T06） |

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

- `dispatch/DRW-0002/T05/proposal-1.md`：`tests/test_check_registry.py::make_root` 缺 `docs/`，导致 2 条既有测试红（等裁）。
- `dispatch/DRW-0002/T05/proposal-2.md`：`scope_drift` 对 `created` 目录条目退 3（等裁；等价审计已交）。

T05 回执结束。
