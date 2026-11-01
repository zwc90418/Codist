# DRW-0002 / T10 收口收据

| 项 | 值 |
|---|---|
| 合同 | `drawings/DRW-0002.md` rev15（`3e0cc28c…`，seq 61） |
| 任务 | T10 收口（integration，依赖 T01…T09） |
| 自审基线 | `af7725ae970d1e3f9e57072dbcb179b31bb947e5`（开工时 `git rev-parse HEAD`） |
| 解释器 | `py -3.12` = 3.12.9；`PYTHONPATH=F:\codist\src`；`PYTHONIOENCODING=utf-8` |
| 结论 | **C-01…C-17 全 0**；全量 **845 tests OK / 0 skip**；干净环境段**真跑通过**（未 skip）；三个负例各退 2；`scope_drift` **0 条** |

## 1. C 表（合同原文命令，一条未改）

| C | 命令 | 退出码 | 关键输出 | 为什么这是证据 |
|---|---|---|---|---|
| C-01 | `{python} -m codist.plan --write` | 0 | `已写入 docs\PROGRESS.md` | 收口第一条：进度表按账本重派生；本次字节未变（`git status` 里没有 `docs/PROGRESS.md`），说明它与 63 条事件自洽。 |
| C-02 | `{python} -m codist.plan --check` | 0 | `docs\PROGRESS.md 与派生结果一致` | 提交的字节等于派生字节，不是“文件本来就在”；T10 被接受前必须绿的这一条是真绿。 |
| C-03 | `{python} -m codist.drawing check drawings/DRW-0002.md` | 0 | `pass` | 入口 EP-01：本图 rev15 机器块按 full 重算仍通过，与已登记产物一致。 |
| C-04 | `{python} -m codist.prd_revision scan --root .` | 0 | `pass` | 入口 EP-02：没有失效图、没有未就绪里程碑。 |
| C-05 | `{python} -m unittest tests.test_doctor` | 0 | `Ran 22 tests … OK` | 入口 EP-03：doctor 的三态与缺项判定离线可复跑。 |
| C-06 | `{python} -m codist.portability check --all` | 0 | `清理 0 处，冻结 69 处` | 入口 EP-04：仓库内无未登记机器路径；冻结项都在豁免表里，未扩豁免。 |
| C-07 | `{python} -m codist.sources check --prd prd/PRD-0001.md` | 0 | `codist：全部章节都有判定` | 入口 EP-05：需求记录每个锚点都有判定，没有 pending 留白。 |
| C-08 | `{python} -m codist.ledger verify --schema` | 0 | `封套 11 字段 / 31 类 / 63 事件` | 入口 EP-06：封套字段与 31 类闭集全量核过；账本仍 63 条，T10 没写事件。 |
| C-09 | `{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01` | 0 | （空输出） | 入口 EP-07 正例：只改 import 行的 diff 被放行；夹具本身未改。 |
| C-10 | `{python} -m codist.prd check prd/PRD-0001.md` | 0 | 16 条 `E_AC_UNREACHABLE`，`severity` 全 `warn` | 入口 EP-08：warning 不拒、error 才退 2；这里是 warning，没有被吞掉。 |
| C-11 | `{python} -m codist.drawing check --require-checks drawings/DRW-0002.md` | 0 | `pass` | 六个后置检查器全挂上（DEC-14）；少一项会 `E_CHECK_MISSING` 退 2，不可能靠旗标蒙过。 |
| C-12 | `{python} -m unittest tests.test_contract_e2e` | 0 | `Ran 14 tests … OK` | 八入口在副本各跑两次（退出码/首行/账本条数/逐字重跑）+ **3 个负例**（EP-07 越界 `E_SCOPE_DRIFT`、失效图 `E_STEP_USES_LATER_ENTRYPOINT`、未就绪里程碑 `E_MILESTONE_NOT_READY`，都退 2）+ 真仓库只读面。 |
| C-13 | `{python} -m unittest tests.test_declaration_model tests.test_declaration_at2 tests.test_ownership tests.test_decision_record tests.test_contract_checklist` | 0 | `Ran 106 tests … OK` | 三组单元收据之一：声明闭集（含 `@2`）、属主、决策记录、八问。 |
| C-14 | `{python} -m unittest tests.test_prd_revision tests.test_drawing_relations tests.test_doctor tests.test_portability` | 0 | `Ran 134 tests … OK` | 三组之二：版本绑定、关系层、环境判定。 |
| C-15 | `{python} -m unittest tests.test_ledger_schema tests.test_ledger_head tests.test_prd_checks tests.test_sources tests.test_anchor_baseline` | 0 | `Ran 172 tests … OK` | 三组之三：账本封套/缓存、PRD 侧检查、锚点基线。 |
| C-16 | `{python} -m unittest tests.test_install_clean_env` | 0 | `Ran 2 tests … OK`（无 skip） | AC-65 真实复跑两段：真仓库 `plan --check` + 仓库外副本 venv 可编辑安装后 write→check（见 §2）。 |
| C-17 | `{python} -m unittest discover -s tests -t .` | 0 | `Ran 845 tests … OK` | 全量回归；845 = 829（T09 交接）+ 16（本任务 14 + 2），0 skip。 |

## 2. 干净环境段（C-16 / D-03 / AC-65）

第二段的实际链路（全部在仓库外的 `tempfile.TemporaryDirectory` 里）：

1. `copytree` 真仓库 → 副本，排除 `.git`、`__pycache__`、`*.pyc`，并**刻意不带 `docs/PROGRESS.md`**（它是生成物，要由副本里的 `--write` 现生成，也不回流真仓库）。
2. `py -3.12 -m venv --system-site-packages <venv>`（DEC-06 指定的口径；离线可用，构建后端 `setuptools 70.2.0` 来自宿主解释器，不联网、不装第三方包）。
3. 先确认 venv 里 `import setuptools` 可用；不可用时按任务书 §4.2 走 `skipTest` 并标“未证明”。**本机可用，未走该分支。**
4. `pip install -e . --no-build-isolation`（`PIP_NO_INDEX=1`）→ 0。
5. 清空 `PYTHONPATH`，在**仓库外目录**执行 `import codist; print(codist.__file__)` → `<副本>\src\codist\__init__.py`，即导入来自安装副本，不是 cwd、也不是 `PYTHONPATH`。
6. 副本里 `plan --write` → 0，生成 `docs/PROGRESS.md`；随后 `plan --check` → 0（`与派生结果一致`）。
7. 副本 `--write` 的字节与真仓库提交的 `docs/PROGRESS.md` 一致：同一份输入派生出同一份进度表。

**结论：通过（真跑，非跳过；“未证明”不适用于本轮）。**

## 3. 改动文件与行数

| 文件 | 状态 | 行数 | 说明 |
|---|---|---|---|
| `tests/test_contract_e2e.py` | 新增 | 382 | D-01：八入口副本 e2e + 真仓库只读 e2e + 三个负例 |
| `tests/test_install_clean_env.py` | 新增 | 115 | D-03：AC-65 两段复跑（venv 安装 + write/check） |
| `dispatch/DRW-0002/receipt.md` | 新增 | 89 | 本收据（D-02） |
| `docs/PROGRESS.md` | 重生成 | 0 改 | `plan --write` 字节未变，git 无差异；**不是**进度完成声明 |

未写 `src/**`、`prd/**`、`drawings/**`、`reqdiscuss/**`、`ledger/**`，未改别的任务的测试与夹具。

## 4. `scope_drift` 自审

```powershell
$base = git rev-parse HEAD        # 开工时 = af7725ae970d1e3f9e57072dbcb179b31bb947e5
git worktree add F:\codist-t10-base $base
git diff $base HEAD --output=F:\codist-t10-base\t10.diff
cd F:\codist-t10-base
{python} -m codist.scope_drift check --diff t10.diff --drawing drawings/DRW-0002.md --task T10 --root .
```

**结果：退出 0，0 条（stdout 空）。** diff 只含 T10 `declarations.created` 的 3 个文件。

复跑注意：用 `git diff --output=` 落盘；PowerShell 的 `>` 重定向会写 UTF-16，`--diff` 按 UTF-8 读会退 3（`参数/输入错误`），这只是落盘编码问题，不是判定问题。

## 5. 返工记录（两处，都不藏）

1. **C-17 首跑 1 fail（既有检查抓住）**：`tests/test_plan_segments.py` 的“`current.jsonl` 直接引用必须显式登记”抓到我在测试里直接读账本段文件。改法是**改我的测试**去走产品自己的读取面（`codist.ledger_store.Ledger.events()`），不动那条检查、不改它的允许清单；复跑全绿。没有放宽任何校验，也没有跳过。
2. **R1 评审 P1（C-12 缺合同要求的负例）**：codex 判“八个入口全正例，抓不到失效图/未就绪里程碑，与 X-01/X-02 不符”。补法是在副本里现造两个负例、跑真子进程（不 mock、不 skip）：以副本里真 `drawings/DRW-0002.md` 的机器块为底，`prd` 钉到副本里**最新已注册**版本（现 rev12，运行时不写死哈希）、`revision` 取 registry 最大值 +1（现 16）、改坏一处后按 `drawing_hash` 重签，另存到副本的 `negatives/` 再跑同一个 `codist.drawing check`：
   - 未就绪里程碑：取 plan 里第一个“前置还没收口”的里程碑（现在 M2，M1 收口后自动顺延 M3）→ 退 2，首行 `E_MILESTONE_NOT_READY`；
   - 失效图：T01 的第一步改成命中 T02 创建的 EP-07 → 退 2，首行 `E_STEP_USES_LATER_ENTRYPOINT`。
   两处都**不回写**副本自己的 `drawings/DRW-0002.md`（其它入口的首轮结果是从它算的），也不碰真仓库；改动只落在临时副本的 `negatives/` 下，随副本一起销毁。

## 6. 剩余风险与留给 supervisor 的事

1. **C-16 依赖宿主构建后端**：沿 DEC-06 的 `--system-site-packages`，`setuptools` 来自宿主解释器（本机 70.2.0）。宿主机没有它时，测试按 §4.2 跳过并在收据里只能写“未证明”；本轮未触发。
2. **真仓库基线本来不干净**：开工前 `docs/HANDOFF-SUPERVISOR.md` 已有未提交改动（T09 交接追加）。它不属于 T10，未纳入任何提交，也没被我覆盖。
3. `dispatch/DRW-0002/T10/dispatch.md` 的“派工时 HEAD”仍是“待填”——不在 T10 写权限里，留给 supervisor 补。
4. 本收据不声称 `task_accepted`，也不写账本事件（账本仍 63 条）；T10 的验收与事件登记归 supervisor。
5. C-09 的夹具与判定口径一致，未改夹具；若后续有人改 `import-only.diff`，这条收据需要重跑。
6. 两个负例是**从副本现状派生**的（最新 PRD、下一 revision、第一个未收口前置的里程碑）：PRD 升版或里程碑收口后会自动顺延，不需改测试；只有 plan 里所有里程碑都收口（项目收尾）时才会显式失败——那时应改写该负例，不外推、不跳过。

T10 回执结束。
