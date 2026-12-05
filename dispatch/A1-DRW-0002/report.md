# STATUS: done

## 结论

`DRW-0002` rev26（`codist/drawing@7`）已完成：6 条 findings 修复、376 条 `@7` 规则清零、
86 步干跑、codex 六轮评审收敛到 pass，并由督导在真账本注册（**seq264**）。
本 worker **没有注册**、没有写账本、没有 Git。

## 最终事实

| 项 | 值 |
|---|---|
| 图纸 | `drawings/DRW-0002.md` rev26 / `codist/drawing@7` |
| drawing_hash | `89c02af6a951a370c2d8b2e083148669d12188ead46cd1f5146956cbedfec4fa` |
| md sha256 | `0a1e6ff02deb755a5d44b48b42ff7b8211989615153679e47495455c9b1e28bf` |
| bytes_len | 264450 |
| confirmation.at | `2026-11-17T23:02:25+08:00`（评审时的签署值） |
| 注册 | `drawing.validated` seq264（督导完成） |
| PRD pin | rev33 `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5` |
| ARCH pin | rev19 `9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d` |
| 评审 | `reviews/DRW-0002.rev26.review.json`，conclusion=pass，r1–r6，最终 r6 P0–P3=0 |
| 干跑 | `dispatch/DRW-0002/dry-run.md` 的 `## rev26 干跑`，86/86 步表 |
| 全量 | 注册后稳定树 3030 tests **OK**（督导复跑） |

## 6 条 findings 处置

| ID | 处置 |
|---|---|
| F-01 P1 | 10 条 CLI 负例步骤改由 `tests/test_negative_cli.py` 起子进程，断言 `returncode==2` 与独立 stdout/stderr 首行码；不再用 shell 管道。T07 X-05/T12 X-01 同步。 |
| F-02 P1 | T10 C-16 改为 `test_install_clean_env_has_no_skips`：两个目标用例各自 `... ok`，无 `skipped`/`FAILED`/`ERROR`。 |
| F-03 P1 | T10 traces 补 `REQ-49`/`AC-65`；D-03 的 `req_refs` 补 `REQ-49`。 |
| F-04 P2 | T10 C-01 改 `tests.test_plan`；C-18/C-19 进表；任务概览改十二个任务；T01/T04/T06/T08 表行同步。 |
| F-05 P2 | T12 must_not 改「不得让夹具自带 PRD/账本副本：读当前根已有输入」；D-01/X-01 承认 M6 已收口走冻结分支、码仍 `E_MILESTONE_NOT_READY`。 |
| F-06 P2 | ownership/scope_drift/prd_revision 层改 `service`、sources 改 `cli`；layers 补 `service`。 |

## `@7` 迁移 376 → 0

| 数量 | 码 | 处置 |
|---:|---|---|
| 258 | `E_STEP_INTENT` | 86 步全补 `do`/`intent`/`expect` |
| 47 | `E_DELIVERABLE_INDEX` | 47 个既有交付物补 `infrastructure{owner,reason}` |
| 41 | `E_CREATED_COVERAGE` | 19 个新交付物登记 18 个既有测试/夹具 |
| 22 | `E_WIRING_NO_NEGATIVE_CODE` | 22 条 wiring 补 `error_code` 与负例 |
| 3 | `E_WIRING_UNREACHABLE` | 见下节 |
| 1 | `W_WIRING_NEGATIVE_REUSED` | W-14/15、W-20/21 写「同一条命令」shared-by-design |
| 1 | `E_DRY_RUN_OPEN` | dry-run 追加 `## rev26 干跑` + 86 步表 |
| 1 | `E_PRD_HASH_MISMATCH` | 重钉 PRD rev33，traces/prerequisite 同步 |
| 1 | `E_ARCH_STALE` | 重钉 ARCH rev19 |
| 1 | `E_PLACEHOLDER_MISSING` | 写 `reviews/DRW-0002.rev26.review.json` |

## EP-09 / EP-10 / EP-11

- EP-10 与 EP-09 逐字重复（同一 `codist.plan --check` 引用），按 `@7`「入口=本图创建」
  口径删除。
- EP-09/EP-11 保留为消费引用入口，各补一条真实出边：
  - W-23 `entrypoint:EP-09 → ledger_core#LedgerError`：`plan --check` 账本错误路径；
    负例删 `ledger/current.jsonl` 后跑真入口，退 2、stderr 首行 `E_SEGMENT_TAMPERED`。
  - W-24 `entrypoint:EP-11 → ledger_core#verify_chain`：`milestones` 的
    `verified_events → verify_chain`；负例篡改事件 hash 后跑真入口，退 2、首行
    `E_SEGMENT_TAMPERED`。
- T09 的 `authority_of` 对这两个符号只作引用；写权仍按 `handover` 归 DRW-0003/T01。

## 干跑与评审

- 86/86 步逐条 `cmd`/`exit`/摘要：`dispatch/DRW-0002/dry-run.md`；逐命令输出
  `dispatch/A1-DRW-0002/run/dryrun/*.out`。副本先跑一次 `drawing check --stage full`
  → `pass`；副本全量 3030 tests OK；督导在注册后稳定树复跑 3030 OK。
- codex `gpt-6-astra`/high/只读 r1–r6：r1 P1×4 P2×1 → r2 P1×2 P2×1 P3×1 →
  r3 P1×1 P2×1 P3×1 → r4 P2×1 P3×1 → r5 P3×1 → **r6 pass（P0–P3=0）**。
- `reviews/DRW-0002.rev26.review.json`：`codist/review@2`、`type=drawing`、`mode=delta`、
  `stage=已出图未开工`、`conclusion=pass`、`findings=[]`；materials 绑最终干跑文件
  `6dcffca1…`；`review check --type drawing --root .` → `records=ok`。

## 随事实更新的 tests/（逐条）

1. `tests/test_declaration_at2.py`：@7 降版清 `do`、引用入口 wiring、孤立 `authority_of`；
   当前 schema 断言改 `@7`。
2. `tests/test_negative_cli.py`（新增）：CLI 负例收据；多数 stdout 首行、portability 任意行、
   W-23/W-24 stderr 首行。
3. `tests/test_decision_record.py`：DRW-0001 rev30 有外部 `E_OWNER_DUPLICATE`，本测试只对
   `E_DECISION*` 负责。
4. `tests/test_contract_e2e.py`：historical 从 3 张改 2 张；DRW-0001 允许 `W_` 首行；
   EP-04 外部 `E_PORT_PATH` 精确限定三个已知评审记录与 `{E_PORT_PATH}`。
5. `tests/test_cli_exit.py`：干净副本补 `tests/`、`src/`；DRW-0001 只允许唯一
   `E_OWNER_DUPLICATE`。
6. `tests/test_drawing_arch_pin.py`：DRW-0002 当前 schema 期望 `@7`；注册图允许 `W_`。
7. `tests/test_plan_segments.py`：新测试文件登记进 `current.jsonl` 直接访问白名单。

## 外部当前状态（非本图引入）

- DRW-0001 rev30 与 DRW-0014 rev1 都声明 `ledger`，无移交 → `drawing check DRW-0001`
  退 2 `E_OWNER_DUPLICATE`；测试按当前态只放行该码，owner=supervisor，到期
  DRW-0001 rev31。
- `reviews/DRW-0001.rev29/rev30` 与 `reviews/DRW-0003.rev17` 仍有盘符 → EP-04
  `portability` 退 2；e2e 只允许这三个文件的 `{E_PORT_PATH}`，owner=supervisor，
  到期 DRW-0003 rev18。
- 真仓库 `docs/PROGRESS.md` 因外部账本事件 stale；全量在副本刷新后跑，注册后由督导
  在稳定树复跑 3030 OK。

## 合规

- **本 worker 没有注册**：没有在真仓库跑 `--stage full`，没有写 `drawings/DRW-0002.rev26.json`；
  注册由督导完成（seq264）。
- **没有写账本**：本轮 0 条 append。
- **没有 Git**：0 条 git 命令。
- 没有在真仓库跑 `plan --write`；没有改 PRD、ARCH、其它图纸、`REVIEW-DEBT.json`、
  `P2-DEBT.json`。
- 本轮收尾只写本 `report.md` 与 `receipt.md`，没有再改 `drawings/DRW-0002.md`、
  `tests/`、`reviews/DRW-0002.rev26.review.json`。
