STATUS: done

# DRW-0015 rev3 施工回执

## 结论

DRW-0015 已从 rev2 / `codist/drawing@6` 迁到 **rev3 / `codist/drawing@7`**，rev2 补审的
3 条 finding 全部处置；上游重钉 PRD rev33 / ARCH rev19；38/38 步干跑；自评审两轮后
**pass-with-notes**（P0=0 / P1=0 / P2=1 note / P3=0）。`drawing check --stage list` 与
`review check --type drawing` 都是 pass；`--stage full` 只在 `%TEMP%` 副本跑并通过。
**没有注册、没有 Git 写、没有碰账本。**

## 3 条 finding 的处置

| # | 级别 | 处置 | 证据 |
|---|---|---|---|
| F1 | P1 | T01 补「阶段与 skill 触发描述不一致 → `ROUTE_MISMATCH` 并非零退出」的判据与归属：`expected.X-03`（`kind: manual`，不误绑 C-03）、`D-01` 形状（`next` 产出路由并与 `skills/<skill>/SKILL.md` 核对）、`D-02` 形状（`tests/test_next.py` 承接拒收断言）、`must_not` 与 `done_when.fail` 各一条；C-03 只声明证明四类事实的一致分支 | `drawings/DRW-0015.md` T01；`reviews/DRW-0015.rev3.review.json` |
| F2 | P1→P2 note | 候选侧做成机器收据：`no_drawing_mapping=true` + 「无图纸可映射」由 C-03 的两版 PRD 夹具断言；记录侧「缺声明退 2」需改 `impact_prd`/`impact`（本轮写权外），降为 `X-05` 的 **manual** 检查点（不绑 C-05），`D-07` 承接下一施工轮，`must_not`/`done_when.fail` 保留失败条件 | T07 `X-02`/`X-05`/`D-02`/`D-05`/`D-07`；codex-r2 note |
| F3 | P2 | `tests/test_impact_prd_no_mapping.py` 改为真用两版 PRD 夹具：临时根写 rev1 注册产物（真 `prd_hash`/`prd_digest`）+ `REGISTRY.json`，head 用**绝对路径**传 CLI；断言 exact diff（REQ-01 `statement` / AC-01 `criterion` 字段级 changed）、`no_drawing_mapping`、空 `drawings/modules/components`；新增 `test_base_comes_from_the_registered_index` 证明 base 来自夹具注册索引。既有 3 条断言全部保留并加强 | `run/05-impact-test.out`：Ran 4 tests / OK |

## @7 迁移与分批清零

| 批次 | 探针 | 条数 | 主要码 |
|---|---|---|---|
| 0 | `dispatch/A1-DRW-0015/probe-rev3.json` | 176 | `E_STEP_INTENT` 114、`E_DELIVERABLE_INDEX` 39、`E_WIRING_NO_NEGATIVE_CODE` 15、`W_WIRING_NEGATIVE_REUSED` 5、`E_PRD_HASH_MISMATCH`、`E_ARCH_STALE`、`E_PLACEHOLDER_MISSING` |
| 1 | `run/probe-1.json` | 13 | 8×`E_PRD_HASH_MISMATCH`（traces.prd 仍旧 rev22）、`E_DRY_RUN_OPEN`、`E_PLACEHOLDER_MISSING`、`E_ARTIFACT_UNPRODUCED`、`E_ARTIFACT_UNUSED`、`W_ORDER_DECLARED_ONLY` |
| 2 | `run/probe-3.json` | 2 | `E_DRY_RUN_OPEN`、`E_PLACEHOLDER_MISSING` |
| 3 | `run/probe-4.json` | 1 | `E_PLACEHOLDER_MISSING`（评审记录落盘前） |
| 4 | `run/01-check-list.out` | 0 | pass（评审记录落盘后） |

说明：第一次重跑构建脚本时把 `X-03`/`X-05` 叠了两遍（probe-2 的 `E_ID_DUPLICATE`），
已改为每次从 `dispatch/A1-DRW-0015/DRW-0015.rev2.md`（rev2 原始字节，69046 字节 /
`e3e81f18…`）重建，脚本可重复执行。

## 重钉与签名

- `prd`: `{"id":"PRD-0001","rev":33,"hash":"133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"}`；
  8 个任务的 `traces.prd` 全部同步。
- `architecture.arch`: `{"arch_id":"ARCH-0001","revision":19,"hash":"9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d"}`；
  layers/modules 按 rev19 机器块对齐，未改 ARCH。
- `confirmation`: `by=supervisor`、`capability_ref=operator@2026-11-18T07:55+08:00:A1-continue-DRW-0015#milestone-override`、
  `drawing_hash` 为重算值。

## 图纸与干跑

- `drawing_hash`：`58b5ecee0c45a4cc8109e52520fa7b304b3f1da815afdf90982ae20404cf2e34`
- md sha256：`c96d8b730ea24f58b6493a091415e6811725fa70df387cac46b7189a21cf70ec`
- md 字节：**93700**
- 任务 8 / 步骤 **38** / 交付物 45 / wiring 15 / 入口 7。
- 干跑：`dispatch/DRW-0015/dry-run.md` 的 `## rev3 干跑`，**38/38 全跑、全部 exit 0**；
  逐条证据在 `dispatch/A1-DRW-0015/run/dryrun/`。6 个依赖 rev3 注册事实的步骤在
  `%TEMP%` 注册副本里跑（先 `--stage full` 注册、再 `plan --write` 再生 PROGRESS）。
- 缺口：G-1..G-5，逐条处置见 dry-run 文末；处置行不含「未决/待办/TODO/open」。

## 评审

| 轮 | 报告 | 结论 | 计数 |
|---|---|---|---|
| r1 | `dispatch/A1-DRW-0015/codex-r1.md` | fail | P1=1（F2）、P2=1（F1） |
| r2 | `dispatch/A1-DRW-0015/codex-r2.md` | pass-with-notes | P0=0 / P1=0 / P2=1 note / P3=0 |

评审记录：`reviews/DRW-0015.rev3.review.json`（`codist/review@2`、`type=drawing`、
`mode=delta`、`stage=已完工`、`conclusion=pass-with-notes`、`artifact.sha256/bytes_len`
绑定 md、`pins`=rev33/rev19、`coverage`=8 锚点 + 7 REQ + 7 AC + 8 task）。

## 自检

- `py -m codist.drawing check --stage list drawings/DRW-0015.md` → **pass**（`run/01-check-list.out`）
- `py -m codist.review check --type drawing --root .` → **records=ok**（`run/02-review-check.out`）
- `%TEMP%` 副本 `--stage full` → **pass**（`run/04-full-copy.out`）
- 23 个目标模块在注册副本 → **Ran 117 tests / OK**（`run/03-targeted-tests.out`）
- `tests.test_impact_prd_no_mapping` → **Ran 4 tests / OK**（`run/05-impact-test.out`）
- 全量套件由督导在注册后跑；本 worker 轮不跑（会卡在 `scope_drift` 的 CLI 子命令，
  且未注册仓库里 `plan --check` 必然红）。

## 边界声明

- **没注册**：worker 没有注册；督导已在 **seq276** 注册 rev3（`drawing.validated`），
  本报告末尾「注册后基线」基于该注册事实。`--stage full` 在 worker 轮内只在 `%TEMP%` 副本跑。
- **没 Git 写**：没有 commit / reset / checkout / clean；只用 `git show`/`git status` 只读。
- **没碰账本**：`ledger/current.jsonl` 的 seq275 `operator.override` 是督导在本轮派工前写的，
  worker 没有追加任何账本事件。

## 注册后基线（seq276）

注册后全量 3039 条里 3 条红，均属「最后一张历史图也钉到 rev33」的基线，不是回归。
按「注册事实变了、判据跟着换更强的表述」修，只改了 `tests/test_contract_e2e.py` 与
`tests/test_audit_fixes.py`；没有删断言、没有 skip、没有改期望值迁就实现。

| 套件 | 处置 | Ran | 退出码 | 证据 |
|---|---|---|---|---|
| `test_contract_e2e.py` | EP-02 的 historical 段整段消失：`assertIn("historical: 1 张已收口图不追溯")` + `DRW-0015` 循环改为 `assertNotIn("historical:", ep02.stdout)`，注释写明 A① 后所有已收口图都钉最新 PRD | **14** | **0** | `run/06-contract-e2e.out`（OK） |
| `test_audit_fixes.py` | `UpstreamPin::test_c3_historical_drawing_pin` 改用账本 `DRW-0015` rev2 `drawing.validated` 的 `payload.prd`（rev22 + hash）：断言 `arch_impact.prd_hash_of(events,22,"PRD-0001")` 等于该 hash、`prd/PRD-0001.rev22.json` 存在且 `prd_hash` / machine 重算值都与它相等 | **43** | **0** | `run/07-audit-fixes.out`（OK） |
| `test_t12fix2_write_isolation.py` | 未改该文件；前两条转绿后 AC-138/c3 级联恢复 | **26** | **0** | `run/08-t12fix2.out`（OK） |

三个套件合计 **83 tests / OK**；未跑全量套件（由督导跑）。
