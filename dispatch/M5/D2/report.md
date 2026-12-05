# M5 D2 施工报告（DRW-0015 rev2）

## 0 结论

按 `drawings/DRW-0015.md` rev2（`drawing_hash=3a2117ba…`，seq188）完成 T01…T08。
7 条 AC 的入口命令全部实跑并命中 `expect_exit=0`；全量离线
`Ran 2260 tests … OK`（无 skip）；12 条整轮门禁全 0；`drawing check --stage list
drawings/DRW-0015.md` 从施工前的 2 变为 **0**（严格门，未加 `--no-strict`）。
真实 `reqdiscuss/codist/claims.json` 零字节改动。

codex 第 1 轮：P0=0 / P1=5 / P2=3；第 2 轮：P0=0 / P1=3 / P2=3；
第 3 轮：P0=0 / P1=2 / P2=3；第 4 轮：P0=0 / P1=1 / P2=2。
所有 P1 与可处置 P2 已逐条修复；第 4 轮后定点复核
（`codex-r4-verify.md`）为 **P0=0 / P1=0 / P2=0**。

## 1 AC → 任务 → step → 实际退出码 → 证据

| AC | 任务 | step | 命令（逐字） | 实际退出码 | 证据 |
|---|---|---|---|---|---|
| AC-49 | T01 | C-01 | `{python} -m codist.next` | **0** | `logs/tasks-final.log` T01；`tests/test_next.py`、`tests/test_next_stage.py` |
| AC-126 | T02 | C-01 | `{python} -m codist next --preflight --json` | **0** | `logs/tasks-final.log` T02；`tests/test_next_model_preflight*.py` |
| AC-127 | T03 | C-01 | `{python} -m codist init demo` | **0** | `logs/tasks-final.log` T03（空临时目录）；`tests/test_bootstrap.py`、`tests/test_init_idempotent.py` |
| AC-128 | T04 | C-01 | `{python} -m codist --help` | **0** | `logs/tasks-final.log` T04；`tests/test_cli_entry/help/install/errors.py` |
| AC-129 | T05 | C-01 | `{python} -m codist prd confirm prd/PRD-0001.md` | **0** | `logs/tasks-final.log` T05；`tests/test_prd_confirm*.py` |
| AC-130 | T06 | C-01 | `{python} -m codist.claims init --write` | **0** | `logs/tasks-final.log` T06；`tests/test_claims_init_*.py`；`git diff` claims 为空 |
| AC-131 | T07 | C-01 | `{python} -m codist.impact prd-candidates prd/PRD-0001.md` | **0** | `logs/tasks-final.log` T07；`tests/test_impact_prd_*.py`、`tests/test_impact_affected_lower_bound.py` |

每个任务其余 `steps[].run`（C-02…）也全部实跑，逐条退出码见
`dispatch/DRW-0015/T0x/receipt.md` 与 `logs/tasks-final.log`；全为 0。

## 2 八个任务状态

| 任务 | kind | 状态 | 收据 |
|---|---|---|---|
| T01 | build | 完成 | `dispatch/DRW-0015/T01/receipt.md` |
| T02 | build | 完成 | `dispatch/DRW-0015/T02/receipt.md` |
| T03 | build | 完成 | `dispatch/DRW-0015/T03/receipt.md` |
| T04 | build | 完成 | `dispatch/DRW-0015/T04/receipt.md` |
| T05 | build | 完成 | `dispatch/DRW-0015/T05/receipt.md` |
| T06 | build | 完成 | `dispatch/DRW-0015/T06/receipt.md` |
| T07 | build | 完成 | `dispatch/DRW-0015/T07/receipt.md` |
| T08 | integration | 完成 | `dispatch/DRW-0015/T08/receipt.md` |

## 3 全量测试与门禁

- 全量：`py -3 -m unittest discover -s tests -t .` → **0**，
  `Ran 2260 tests in 312.365s` / `OK`，无 skip（`logs/full-suite.log`）。
- `drawing check --stage list drawings/DRW-0015.md` → **0**，`pass`。
- `prd check` / `arch check` / `milestones check` / `plan --check` /
  `sources check --prd` / `claims check --prd` / `prd_revision scan` /
  `impact check` / `portability check --all` / `ledger verify --full` /
  `review_debt check` 全部 **0**（`logs/gates.log`）。
- `tests/test_m5_progress.py` 在临时副本 `plan --write` 后 `--check` 一致，生成字节
  与真实 `docs/PROGRESS.md` 相同。

## 4 工作树与 claims 字节证明

`git diff --stat`（只含允许路径）：

```text
 pyproject.toml                 |   3 +
 src/codist/checklist.py        | 190 +++++++++++++++++-
 src/codist/claims.py           |  93 ++++++++--
 src/codist/claims_store.py     |  69 +++++++-
 src/codist/impact.py           | 423 +++++++++++++++++++++++++++++++++++++++--
 src/codist/prd.py              |  52 ++++-
 src/codist/prd_registration.py |  98 +++++++++-
 src/codist/prd_schema.py       |  10 +
 8 files changed, 895 insertions(+), 43 deletions(-)
```

未跟踪新增：`src/codist/{__main__,bootstrap,impact_prd,next,next_model}.py`、
`tests/test_*.py`、`tests/fixtures/impact/lower-bound-bad/`、`dispatch/**`。
`git diff --exit-code -- prd arch drawings docs reviews reqdiscuss ledger` 退出 **0**。

`reqdiscuss/codist/claims.json` 运行 `claims init --write` 前后 sha256 均为
`875a35f4569fa0e6b762758e4111e0c92cbe62457e6e6a873f71cba22214b457`；
`git diff --exit-code -- reqdiscuss/codist/claims.json` 退出 **0**。

## 5 T04 安装测试的离线等价口径

`tests/test_cli_install.py` 不联网：在 `%TEMP%` 复制最小 `src/codist` +
`pyproject.toml`，建 `venv --system-site-packages`，以
`PIP_NO_INDEX=1` + `pip install -e . --no-build-isolation --no-index` 安装；
随后清空 `PYTHONPATH`、离开仓库根，比较 console script 与
`python -m codist` 的完整 `--help`、`next`、未知子命令、`prd confirm` 的参数错误。
缺 setuptools 时测试 `fail`（不再 skip），因此“未证明”不会冒充通过。

## 6 codex 评审与处置

### 第 1 轮

- 命令：`Get-Content dispatch/M5/D2/codex-task.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M5/D2/codex-r1.md -`
- 结果：P0=0 / P1=5 / P2=3；结论“暂不可进入督导复核”。

| 级别 | 问题 | 处置 |
|---|---|---|
| P1 | 收据/报告缺失 | 已补 T01…T08 收据与本报告 |
| P1 | 派生基线自动放行未认领能力 | 改为显式 `M5_DERIVED_CAPABILITIES` 固定清单；每项校验真实 AC/REQ、注册图纸 task、模块；`next#check` 反例仍被拒 |
| P1 | 图纸漂移使下限检查放行 | `_drawing_scopes` 对 registry 有记录但正文缺失/不可解析/hash 不符记 `E_IMPACT_PRD_DRAWING`；`impact check` 与 `prd-candidates` 均退 2；补漂移夹具测试 |
| P1 | next 混用未验证正文、预检漏报 | `_read_drawing` 核对 revision/drawing_hash；漂移输出“修复图纸漂移”而非派工 T99；未注册 PRD/ARCH/图纸也按正文 id/rev 查评审/占位 |
| P1 | claims 非原子写 | `claims_store.save` 改为同目录临时文件 + `os.replace`，失败清理并保持原字节；补原子性失败测试 |
| P2 | `prd#confirm` / `impact#prd_candidates` / `impact#check` 符号不存在 | 已实现并让 CLI 调用；测试断言 callable |
| P2 | `codist prd confirm` 缺参数退 3 | 模块入口对 `confirm` 的用法错误改退 2；统一入口透传；补双向测试 |
| P2 | 安装测试 skip、只比较首行 | 缺构建后端改为 fail；比较完整 help + `next` + 未知子命令 + `prd confirm` 的退出码/输出 |

### 第 2 轮

- 命令同第 1 轮，输出 `dispatch/M5/D2/codex-r2.md`。
- 结果：P0=0 / P1=3 / P2=3。

| 级别 | 问题 | 处置 |
|---|---|---|
| P1 | next 推荐未满足 `depends_on` 的任务（T01 受理后会推荐依赖 T04 的 T02） | `next` 与 `next_model` 都按 `depends_on` 选可派工任务；无就绪任务时输出“先完成 X 的依赖 …”，不推荐不可执行任务；补真实图纸 T01→T04 回归测试 |
| P1 | PRD 历史产物未核验内容哈希，可把下限归零 | `_prd_artifact` 核对产物身份/版本、`prd_hash`、`prd_digest` 与 registry；上一版只从注册记录选；漂移记 `E_IMPACT_PRD_ARTIFACT` 并退 2；补历史产物漂移测试 |
| P1 | 组件映射使用未验证 ARCH 正文 | `_arch_components` 从最新 `arch.registered` 取 arch_id/revision/hash，读 rev 快照或当前正文并核 `arch_hash`；候选模块缺 component 记 `E_IMPACT_PRD_COMPONENT`；补 ARCH 正文漂移测试 |
| P2 | `prd` 用法错误并非全退 2 | 未知子命令/缺子命令/缺必需参数/未知参数退 2；已有子命令的非法选项值（`--stage bogus`）保留 3；补双向测试 |
| P2 | T08 全量收据链接旧日志 | `logs/full-suite.log` 已替换为最终 `Ran 2260 tests in 312.365s / OK` 的原始输出；收据与报告同步 |
| P2 | `load_baseline()` 混合冻结快照与派生集合 | 保留为已披露的集成修复：固定 8 项显式清单 + 真实 AC/注册图纸 task/模块校验；不随枚举自动增长。`next#check` 反例仍被拒。是否迁回 `docs/capability-baseline.json` 由督导在 §7 裁决 |

### 第 3 轮

- 命令同第 1 轮，输出 `dispatch/M5/D2/codex-r3.md`。
- 结果：P0=0 / P1=2 / P2=3。

| 级别 | 问题 | 处置 |
|---|---|---|
| P1 | 上一里程碑收口后无法推进到下一里程碑（回放至 seq186 报 done） | 从已确认 `docs/plan.milestones.json` 顺序与 `milestone.closed` 事件求当前未完成里程碑，再查该里程碑的 drawing；无图返回 `drawing`。补 seq186 回放测试 |
| P1 | 预检遗漏里程碑→PRD pin | `milestones` fact 保留 `prd_id/prd_rev`，`pins.milestones` 与当前 PRD 事件比较；不匹配输出具名 `upstream_pin`。补测试 |
| P2 | 能力增量清单未核任务 traces | 每个派生条目额外核对指定 task 的 `traces.ac_refs/req_refs` 含 `claimed_by`；不匹配不加条目 |
| P2 | `drawing` 等既有转发入口的用法错误仍退 3 | 不改既有模块语义：T04 的五个核心入口（init/next/prd/claims/impact）已统一；`drawing/arch/...` 保留原模块退出码，统一入口原样透传。该条作为已知范围差异保留 |
| P2 | 报告统计过期 | `git diff --stat` 更新为 895/43；PRD warning 更新为 10；全量日志更新为 2260/OK |

### 第 4 轮

- 命令同第 1 轮，输出 `dispatch/M5/D2/codex-r4.md`。
- 结果：P0=0 / P1=1 / P2=2。

| 级别 | 问题 | 处置 |
|---|---|---|
| P1 | 里程碑阶段推荐 `confirm docs/plan.milestones.json`，而消费者要 `codist-milestones` Markdown | 动作改为“写 `docs/MILESTONES.draft.md` 并用 `codist.milestones confirm docs/MILESTONES.draft.md` 确认”；测试用真实 `milestones.parse_document` 解析该草稿，确认目标可被消费者解析 |
| P2 | 未注册候选图纸已有干跑记录时仍报缺失 | `dry_run` 改用 `drawing` 或 `drawing_candidate` 的 id；缺口 object 也用同一身份；补候选图纸干跑反例 |
| P2 | `next#check` 探针可被通用词 `check` 认领 | 子命令认领改为完整命令短语匹配（`codist <sub>` / `codist.<module> <sub>`），新增 `tests/test_capability_claim_binding.py`；探针现在被 `E_DELIVERABLE_NO_REQ` 拒绝 |
| P2 | `drawing` 等既有转发入口用法错误仍退 3 | 保持原模块语义（见 §7 第 4 条） |

### 第 4 轮定点复核（codex-r4-verify.md）

- 命令：同上，输出 `dispatch/M5/D2/codex-r4-verify.md`（仅复核第 4 轮 P1 与两条 P2，
  不是新一轮完整评审；四轮上限内）。
- 结果：**P0=0 / P1=0 / P2=0，可进入督导复核。**
- 核对事实：milestones 动作推荐 `docs/MILESTONES.draft.md`，`milestones.parse_document`
  解析成功（6 个里程碑、`findings=[]`）；seq186 回放时候选图纸 `DRW-0015 rev2` 的
  干跑记录被正确识别/定位；`cli:codist.next#check` 探针未被认领，返回
  `E_DELIVERABLE_NO_REQ`。

## 7 待督导裁决项

1. **`src/codist/checklist.py` 不在图纸的 7 个既有模块清单里。**
   新增的统一入口/子命令会被 `enumerate_inventory()` 枚举；`docs/capability-baseline.json`
   是 M4 冻结快照，而施工硬边界不允许改 `docs/**`。因此在 `checklist.py` 维护
   `M5_DERIVED_CAPABILITIES` 显式清单（8 项），只把“真实 PRD AC + 已注册图纸 task +
   图内模块”三者都成立的能力追加为派生基线条目，不落盘、不改冻结摘要；未列出的新能力
   （如凭空加 `next#check`）仍被棘轮拒绝。请督导确认这个跨图集成修复是否可接受，
   或改由 M6 把该清单迁到 `docs/capability-baseline.json` 并升 `frozen_at`。

2. **`prd` 的 10 条 `E_AC_UNREACHABLE` warning** 仍是 M6 范围（supervisor/review 等模块
   尚未实现），本轮 `prd check` 退出 0；未通过 `--strict` 或 `--fail-on` 掩盖。

3. **`review_debt check` 显示 17 条未清**（既有评审债清单；本轮未改 `docs/**`，
   也未新增评审债记录），不在 M5 范围。

4. **统一入口的“未知子命令/缺参数退 2”只覆盖 T04 的五个核心入口**
   （init/next/prd/claims/impact）。既有 `drawing`/`arch`/`milestones` 等模块的
   用法错误仍保留各自退出码 3；统一入口按 AC-128 原样透传，不单方面改写成 2。
   本轮未改这些既有模块（不在图纸的 7 个既有模块清单里）。
