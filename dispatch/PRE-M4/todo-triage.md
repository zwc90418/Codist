# `docs/TODO.md` 逐条 triage（PRE-M4，2026-11-05）

> 范围：2026-11-05 开工时 `docs/TODO.md` 的全部 **56 条 `- [ ]`**（静态计数：`(?m)^- \[ \]`）。
> 判据：只有“仓库里有可复核证据 + 本工作树能只读复核 + 本表写了路径/命令/结果”三条同时成立才算
> `已关闭`；其余保持 `- [ ]`。本轮**不跑全量测试、不跑 closure、不写账本**。
> 结论分布：**已关闭 25 / 仍开 29 / 不做 2 / M4+ 0**（M4+ 已并入“仍开”的到期列）。
> `仍开` 条目的 owner 与到期也回写在 `docs/TODO.md` 新增的「pre-M4 triage 的 owner 与到期」表里。

| # | 条目（`docs/TODO.md` 原文标题） | 结论 | owner / 到期 | 证据（路径 / 命令 / 结果） |
|---|---|---|---|---|
| 1 | REQ-37 要先于一切图纸活 | 已关闭 | — | `tests/test_prd_revision.py::NewRevisionPinsLatestTest`（8 用例：已注册 revision 重检不报、升 revision 仍钉旧 PRD 报 `E_PRD_HASH_MISMATCH`、钉最新通过）；`py -m codist.prd_revision scan --help` exit 0 |
| 2 | rev2 带来的七条新码 | 已关闭 | — | `E_TERM_UNDEFINED` 在 `src/codist/codes.py`，其余六码在 `src/codist/drawing_codes.py`；`tests/test_codes_have_fix.py` / `tests/test_drawing_codes_have_fix.py` 逐码校 fix |
| 3 | rev2 带来的六块实现 | 已关闭 | — | `prd_checks.check_glossary` + `tests/test_prd_checks.py::GlossaryTest`；`checklist.py` 的 `intent`/`prerequisite` + `tests/test_contract_checklist.py`；`drawing_relations.py` + `tests/test_drawing_relations.py`；`E_DRY_RUN_*`；`drawing_schema.TASK_KINDS` 含 `baseline`；`docs/plan.milestones.json` 的 `from_state/to_state/after` + `tests/test_plan.py` |
| 4 | DRW-0001 重出 | 已关闭 | — | `drawings/DRW-0001.md` revision **28**（`@6`，ARCH pin）；`drawings/REGISTRY.json` rev28；账本 seq153 override / seq154 validated |
| 5 | 里程碑划分待确认 | 已关闭 | — | `docs/plan.milestones.json` 含 M1–M6 全序、90 条 REQ 均有归属；`py -m codist.milestones check` exit 0；`py -m codist.plan --check` exit 0；`tests/test_milestones.py`；2026-11-05 督导补记 `milestones.confirmed` **seq166**（18 条，最新 rev7 / prd_rev17） |
| 6 | M1 图纸的缺口 | 仍开 | supervisor / 需督导判定（M4 定范围；轮转归档随 M5） | 轮转与归档仍未实现（见本表 #25）；其余“未实现/未写断言”需督导在 M4 首轮划范围 |
| 7 | 任务跳过与复活（REQ-40） | 已关闭 | — | `src/codist/ledger_core.py` 已收 `task.skipped`/`task.resumed`（能力表 + payload 形状）；`tests/test_skip_resume.py` 5 个测试类 31 用例；`E_DEPEND_SKIPPED` 在 8.18 闭集 |
| 8 | 图纸码表 46 → 51、blocked 码 7 → 8 | 已关闭 | — | 五码在 `src/codist/drawing_codes.py` 的 8.18 组；`BLOCK_AMEND_BUDGET` 在 `src/codist/flow_model.py::BLOCKED_CODES`；REQ-25 已改为“规模由代码常量决定、PRD 不写字面量”，不再有 46/51 字面量要改 |
| 9 | `codist.drawing amend` | 已关闭 | — | `py -m codist.drawing amend --help` exit 0；`tests/test_drawing_amend.py` 4 个测试类 20 用例（REQ-35/38/39）；`E_SCOPE_FROZEN`/`E_AMEND_OUT_OF_SCOPE`/`E_REVISION_DROPS_ACCEPTED` 在闭集 |
| 10 | PRD 版本回溯（REQ-37） | 已关闭 | — | 同 #1：`tests/test_prd_revision.py::NewRevisionPinsLatestTest`；`py -m codist.prd_revision scan --help` exit 0 |
| 11 | 跨图依赖（REQ-36） | 已关闭 | — | `tests/test_multi_drawing.py` 的 `CrossDependencyTest` / `CrossCycleTest` / `DependencyOrderTest`；`E_DEPEND_UNKNOWN_DRAWING` / `E_DEPEND_SKIPPED` 在 8.18 闭集 |
| 12 | 五片 skill 一个都还没写 | 仍开 | supervisor / M6 | `skills/` 仍只有 `codist-drawing` 草稿 |
| 13 | 规则块模板还没有落成文件 | 仍开 | supervisor / M6 | REQ-29 的模板文件仍未落盘 |
| 14 | 争议流程补一步「回发证据要求自查」 | 仍开 | supervisor / M6 | 属 FLOW 治理文本，未改 |
| 15 | FLOW 的心跳自相矛盾 | 仍开 | supervisor / M6 | 属 FLOW 文本口径，未改 |
| 16 | 进度报告是“已实现但没被图纸认领”的债 | 已关闭 | — | `drawings/DRW-0001.md` rev28 的 architecture 模块含 `plan`/`plan_model`，并 handover 到 `DRW-0004`；`DRW-0004` 的 `codist.plan --stdout`/`--check` 入口与步骤认领 |
| 17 | L1 条款级锚点（约 500 条） | 仍开 | supervisor / M5 | 章节级之后才做；无新证据 |
| 18 | L2 双盲抽取 | 仍开 | supervisor / M6 | 未开工 |
| 19 | 任务断言不要写死产物版本 | 仍开 | supervisor / M4 | 规则保留，下一张图沿用 |
| 20 | DRAWING 样例补齐 | 仍开 | supervisor / M4 | `reqdiscuss/codist/DRAWING.draft.md` 样例未更新 |
| 21 | 图纸 registry 与账本缺事件 | 仍开 | supervisor / M4 | `commit` 补事件路径仍在 |
| 22 | 跨进程锁测试 | 仍开 | supervisor / M4 | 目前只有单进程/mock 测试 |
| 23 | 启动器与解释器解析 | **不做** | supervisor / 不做 | REQ-49 已定“不搞启动器，用 `pip install -e .` + `package_installed(<name>)`”；`src/codist/checklist.py` 已实现该谓词，`CODIST_PYTHON` 一并不做 |
| 24 | 剩余 28 类事件的 payload 形状校验 | 仍开 | supervisor / M4 | 事件闭集已增长到 36 类，`validate_payload` 仍只覆盖部分；覆盖面需 M4 定 |
| 25 | 分段轮转与归档 | 仍开 | supervisor / M5 | M1 仍只有单段；8 MiB / 20000 条与归档不可变未实现 |
| 26 | PRD 产物体积 | 仍开 | supervisor / 数据量 | 需 PRD 普遍 >100 AC 再评估 sidecar |
| 27 | snapshot 生成 | 仍开 | supervisor / 数据量（归档轮转时） | `snapshot_seq` 仍恒 0 |
| 28 | `prd confirm` 辅助命令 | 仍开 | supervisor / M4 | 未实现 |
| 29 | `register` 的 `--json` 输出 | 仍开 | supervisor / M4 | 人类可读版未做 |
| 30 | 写图 skill 完整化 | 仍开 | supervisor / M6 | 仍是草稿 |
| 31 | 写图 skill 接入 DSH | 仍开 | supervisor / M6 | 未注册进 DSH |
| 32 | PRD rev2 要写清“切段对消费者透明” | 已关闭 | — | REQ-47 / AC-63 已认领“段边界对调用方不可见、读取面按 seq 拼接全部段”；AC-63 的 verify 为 `{python} -m unittest tests.test_ledger_read` |
| 33 | 事件闭集计数 | **不做** | supervisor / 不做 | REQ-52 规定“闭集规模以代码常量为唯一事实，PRD 不重复声明数字”，REQ-25 同口径；当前 `ledger_core.EVENT_TYPES` 为 36 类，不再维护 31/30/32 字面量 |
| 34 | 图纸负例的“作弊开关”惯例 | 仍开 | supervisor / M4 | 后续图纸沿用真实 `--root` 输入；无机器证据表明已全量遵守 |
| 35 | 历史读取面没有需求 | 已关闭 | — | REQ-47 / AC-63（`prd/PRD-0001.md`），verify `tests.test_ledger_read` |
| 36 | `system.recovered` 的发起者未定义 | 已关闭 | — | REQ-48 / AC-64：validator 发起、幂等键 `(type,last_hash)`、worker 写入被拒 |
| 37 | 环境谓词缺失 | 已关闭 | — | REQ-49 选 `pip install -e .` + `package_installed(<name>)`；`src/codist/checklist.py` 已实现，`tests/test_contract_checklist.py::test_prerequisite_package_installed_two_states` |
| 38 | 空段轮转语义 | 已关闭 | — | REQ-50 / AC-66：空 current 上 `rotate --force` 幂等空操作，exit 0、不产生新段 |
| 39 | 校验器缺两条码 | **仍开** | supervisor / M4（需口径 + 检查器） | 前半已落地：`E_RED_EXPECT_ZERO` / `E_RED_NO_EXPECT` 在 `drawing_codes.py` 8.7 组并有 fix，`tests/test_drawing_checks.py` 变异锁住；**后半未落地**：`expected[].kind=machine` 的 run 只核存在/列入 evidence（`src/codist/drawing_task.py:277`），不判“是否断言内容”；codex PRE-M4 复核判 P1，故不勾选 |
| 40 | import 行迁移算不算越界 | 已关闭 | — | REQ-51 / AC-67：`declarations.import_only`，纯 import 行迁移不算越界 |
| 41 | `import_only` 的判定器 | 已关闭 | — | `src/codist/scope_drift.py` 已实现 `import_only` 判定；`tests/test_scope_drift.py` 覆盖正/反例与 CLI；DRW-0001 T05 已在 rev28 注册 |
| 42 | AC-68 / AC-69 只能证明退出 0 | 仍开 | supervisor / M4 | 缺“按码收紧”的 `prd check` 口径开关；属口径不是实现 |
| 43 | 旧图的整仓 `discover` 证据 | 仍开 | supervisor / M5 | DRW-0001/0002 的旧步骤仍跑整仓套件；M1/M2 已收口，不阻塞 M4 |
| 44 | claims 的条款级细判 | 已关闭 | — | A2 已把正式 `reqdiscuss/codist/claims.json` 换成 `codist/source-claims@2`，1129 条中 **738 条 `basis=clause`**（391 条按节上下文）；`py -m codist.claims check --strict` → `[]` / exit 0；`tests/test_claims_strict.py` 47 条；记录 `dispatch/M3/A2/report.md` |
| 45 | L1.5 的四条欠账 | 仍开 | supervisor / M4 | `docs/M2-EXECUTABILITY-DESIGN.md` §3.8.5 四条仍在；下一张 `@3+` 图评估收紧 |
| 46 | 引用链的 cap 与失败方向 | 仍开 | supervisor / 下一张链式引用图注册前 | 32 view / 16 跳；当前无真实链式引用图 |
| 47 | 引用依赖边取“被引用图当前已注册 md 的 handover” | 仍开 | supervisor / 下一个引用既有入口的图注册前 | 语义边界仍在 |
| 48 | REQ-74 的三条实现缺口 | 已关闭 | — | A3：`DRW-0004` rev5（override seq150 / validated seq151）；`E_REOPEN_TASK_KIND` / `E_REOPEN_ACCEPTED_CHANGED` / `E_REOPEN_OWNER_RECLAIM` 进 `docs/DRAWING-CODES.md` §8.16.1；`tests/test_drawing_reopen.py` 3 个测试类；记录 `dispatch/M3/A3/report.md` |
| 49 | `--help` 不是接线执行证据 | 已关闭 | — | `DRW-0004` rev5 的 EP-01 已改成 `{python} -m codist.drawing check --stage list drawings/DRW-0004.md`，进入 `check_file` 业务路径 |
| 50 | DRW-0002 T11 的 `declarations.created[0].reason` | 仍开 | supervisor / DRW-0002 下次 revision | 语义未改，等下一次碰 T11 |
| 51 | 设计 §9.3 的错误码映射与实现对齐 | 已关闭 | — | `docs/M2-EXECUTABILITY-DESIGN.md` §9.3 已在第 10 轮按实现改写为“码 → 落点”表（含 `E_ENTRY_CROSS_AUTHORITY` / `E_RESOLUTION_*` / `E_ENTRY_REF_RESOLUTION`） |
| 52 | `E_ENTRY_RELABELED` 只覆盖“逐字同签名” | 已关闭 | — | A6a：判据扩到“同 CLI 家族”（同 `{python} -m <module>` 根，子命令/旗标可不同）；`tests/test_entry_relabel.py` 的 `EntryFamilyRelabelTest` 等；`docs/DRAWING-CODES.md` §8.16 的 fix 已写“同 CLI 家族” |
| 53 | `E_ENTRY_RELABELED` 的判据边界（重复条目） | 已关闭 | — | 同 #52；`dispatch/M3/A6a/report.md` 与 `dispatch/M3/A6a-fix/report.md` |
| 54 | `DRW-0004` 的 `--help` 弱证据与 REQ-74 三条缺口（重复条目） | 已关闭 | — | 同 #48/#49。注：派工文里写的 `reviews/DRW-0004.rev5.md` **不存在**；实际记录是 `dispatch/M3/A3/report.md`（rev5 候选、三轮 codex、`fullsuite.log`） |
| 55 | `arch_register` 无内容快照/索引（A4 G-1） | 仍开 | supervisor / M4 设计轮 | pre-M4 决定留 M4+：加 `arch.content`/sidecar 是 `arch@3` 契约变更；见 `dispatch/PRE-M4/design-notes.md` §3 |
| 56 | `arch check` 未接线 drivers/layers/ADR/棘轮（A4 G-2） | 仍开 | supervisor / M4 首图注册前评估一次；仍不做转 M5 | pre-M4 决定“不接”：属 ARCH 语义层，需新契约与 REQ 授权；见 `dispatch/PRE-M4/design-notes.md` §2 |

## 复核命令与结果（本轮只读）

| 命令 | 结果 |
|---|---|
| `py -c` 统计 `docs/TODO.md` 的 `^- \[ \]` / `^- \[x\]` | 开工时 **56 / 44** |
| `py -c` 统计 `tests/**/*.py` 的 `^\s*def test_` | **1808** |
| `py -m codist.plan --check` | exit 0（“与派生结果一致”） |
| `py -m codist.claims check --strict` | exit 0（`[]`） |
| `py -m codist.milestones check` | exit 0 |
| `py -m codist.drawing amend --help` | exit 0 |
| `py -m codist.prd_revision scan --help` | exit 0 |
| `py -c` 读 `ledger/current.jsonl` | 165 条；seq165 = `milestone.closed M3`（督导随后补记 seq166 = `milestones.confirmed` rev7/prd_rev17，账本 166） |

## 明确没做 / 留给督导

- **没有跑** `unittest discover`（全量）、`codist.closure check/confirm`、任何写 `tests/fixtures/**` 的命令；
  测试数用静态计数并注明方式。
- **没有**注册图纸、写账本、改 `src/**` / `tests/**` / `drawings/**` / `prd/**` / `reqdiscuss/**` / `docs/closure/**`。
- `milestones.confirmed` rev17 与 M3 重收口（如需）由督导在本轮之后补，见 `design-notes.md` §4。
