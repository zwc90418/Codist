# M2 第 7 轮报告（fix-round-2026-11-03d）

> **结论先行**
>
> - **DRW-0005 rev5 已注册**：`schema = codist/drawing@4`，`operator.override` seq **115**、`drawing.validated` seq **116**，`drawing_hash = d05a0f83c12e9b119883797911b36ecb1942cfa427afff5eeec174e27bd38e43`；账本 114 → **116**，seq108（M2 收口）与 seq111–114（历史）一字未动。
> - **round6 的 P1 已真正关闭**：EP-04 不再写 `created_by=T02`/`invoke`，改成 `ref{DRW-0002,21,EP-01}` + `resolution_by=["T02","T04"]`，创建者从原图读取（T01）；EP-02/EP-03 同类问题一并改成引用形式。**DRW-0005 不再声称创建 `codist.drawing` CLI**。
> - **`@4` 落地**：入口 `ref{drawing_id,revision,entrypoint}` + `resolution_by`；9 条 `E_ENTRY_REF_*` 进 8.16 闭集；`@1–@3` 只读兼容、首次注册必须 `@4`；引用按其原图产物字节对账本 `json_hash`、handover 只认已注册 md、间接目标逐跳核 REGISTRY。
> - **codex 轮次**：round6（P1+P2，本轮来源）→ round7（2 P1 + 2 P2）→ round7b（2 处 P1 残留）→ **round7c：P1 无 / P2 无 / 1 条 P3 措辞（已改），结论“能收口”**；并明确回答 EP-04 已如实表达引用、无换属主。
> - **机器验收全绿**：full check `[]` 连跑两次（事件数 116）；**1166 tests OK**；9 张图 `--stage list` 全 `[]`；`ledger verify --full` / `plan --check` / `claims check` / `sources check --prd` / `portability check --all` 全 exit 0。
> - 提交：`3f0ee9d`（@4）、`e5ee1e3`（rev5 注册）、`bf78c90`（R3 文档）、本报告文件另提交。

## 1. 结果总表

| 项 | 状态 | 关键事实 |
|---|---|---|
| round6 **P1**（EP-04 `created_by` 声称创建既有 CLI） | **关闭** | EP-04/EP-02/EP-03 改引用形式；创建者从原图读取；EP-01 无对应入口保留创建并写清理由 |
| round6 **P2**（HANDOFF/TODO/设计 §8/评审 §5 未同步） | **关闭** | 四份文件写 rev5/116；rev3/rev4 标历史不删；三条欠账逐条落点 |
| `codist/drawing@4` | **实现 + 检查 + 收据** | `ref` 形式、9 码、闭集/fix/文档、42 条引用测试、6 份真 CLI 夹具 |
| DRW-0005 rev5 | **已注册** | `@4` rev5；override 115 / validated 116；`d05a0f83…`；幂等 |
| codex round7/7b/7c | **无未处置 P0/P1** | 7→2→0（P1）；round7c 明确“能收口” |
| 全量测试 | **1166 tests OK** | 0 skip；注册后复跑 |
| 边界 | 未越权 | 只此一条 override、只改 DRW-0005（`@4` 属工具代码）；未动 seq108/其它图/里程碑；未重启/新建 DSH |

## 2. round6 P1 怎么关的（rev4 → rev5）

| 入口 | rev4 | rev5 |
|---|---|---|
| EP-02 `codist.sources check` | `created_by=T03` + invoke | `ref{DRW-0002,21,EP-05}`（原 created_by T08）+ `resolution_by=["T03"]` |
| EP-03 `codist.doctor` | `created_by=T04` + invoke | `ref{DRW-0002,21,EP-03}`（原 created_by T06）+ `resolution_by=["T04"]` |
| EP-04 `codist.drawing check` | `created_by=T02` / `resolution_by="T04"` + invoke | `ref{DRW-0002,21,EP-01}`（原 created_by T01）+ `resolution_by=["T02","T04"]`，不写 `created_by/invoke` |
| EP-01 `codist.closure --help` | `created_by=T01` | 不变：已注册图里没有同一入口可引，T01 已按 DRW-0010 handover 承接 `closure` 模块 |

引用数据来自**已登记产物** `drawings/DRW-0002.rev21.json` + `drawings/DRW-0002.md` 的 `handover[]`；`ref.revision=21` 钉住原版本，以后 DRW-0002 升版不改写本图已注册内容。

## 3. `@4` 与真反例

- **形式**：`{id, kind, ref{drawing_id, revision, entrypoint}, resolution_by:[task_id...], auth, limits, e2e}`；引用形式禁止 `created_by/invoke`；`e2e` 必须与被引用入口 `invoke` 同签名。
- **九条码**（8.16，owner=DRW-0005）：`E_ENTRY_REF_SELF / UNKNOWN_DRAWING / UNKNOWN_REVISION / UNKNOWN_ENTRY / CREATOR_UNKNOWN / NO_DEPENDENCY / CYCLE / CONFLICT / RESOLUTION`，每条带可执行 fix，`docs/DRAWING-CODES.md` 逐行同步。
- **安全边界**（round7/7b 逼出来的）：引用按**产物原始字节**对账本 `json_hash` 与 `drawing_hash`；md 回退必须 hash 对事件；handover 只取“被引用图自己且已注册”的 md；间接目标逐跳核 REGISTRY；链式引用解析到最终创建入口（环、缺 view、超 16 跳都拒，失败方向安全）。
- **真反例**：`tests/fixtures/references/` 6 份静态 `@4` 夹具（`--root .` 跑真仓库）：`00` exit 0 `[]`；`01`–`05` 各 exit 2 且**恰好一条**目标码（未知图/未登记 rev/未知入口/无依赖/自引用）。

## 4. codex 轮次与逐条处置

| 轮次 | 结论 | 处置 |
|---|---|---|
| **round6** | P1：EP-04 `created_by` 仍是换属主；P2：交接/欠账未同步 | P1 → rev5 引用形式；P2 → 本轮 R3 同步四份文档；证据 `codist-review-evidence/round6-codex.md` |
| **round7** | P1-A 链式引用可绕过；P1-B 加载内容未验真；P2 单缺陷双码；P2 评审记录提前写完成；P3 模块数笔误 | 链式 resolver + 逐跳核；产物字节/handover 验真；`_resolution_issue` 单点报码；评审 §1.1/§3 改副本与待执行；16 个模块 |
| **round7b** | P1-A 残留：间接目标未逐跳核 REGISTRY；P1-B 残留：md 身份未绑定被引用图 | resolver 每跳核 `(drawing_id,revision,drawing_hash)`；`_trusted_handover` 要求 md 的 `drawing_id == expected`；补真实 loader 反例 |
| **round7c** | **P1 无 / P2 无 / 1 条 P3**（§6 链长措辞） | 措辞改正；结论**能否收口：能**，并明确“EP-04 已如实表达引用、无换属主” |

> 证据文件（仓库外）：`round7-codex.md`、`round7b-codex.md`、`round7c-codex.md`。`.err` 只有运行日志，不作为评审结论。

## 5. 提交清单

| 提交 | 内容 |
|---|---|
| `3f0ee9d` | `M2 @4`：`@4` schema + 引用校验 + 9 码 + 42 条测试 + 6 份引用夹具 + 码表文档 |
| `e5ee1e3` | `M2 R2 rev5`：DRW-0005 rev5、`DRW-0005.rev5.json`、REGISTRY、账本 2 行、dry-run rev5 段、`reviews/DRW-0005.rev5.md`、PROGRESS |
| `bf78c90` | `M2 R3 rev5`：TODO / 设计 §8 / 评审 §5 / HANDOFF §1 写 rev5/116 |
| 本报告文件 | 单独提交；以 `git log` 为准 |

## 6. 可复核收据（当次命令 + 关键输出）

| 命令 | 结果 |
|---|---|
| `py -m codist.drawing check drawings/DRW-0005.md --stage full --require-checks --json` | `[]`，exit 0；复跑 `[]`，账本事件数保持 **116** |
| `py -m unittest discover -s tests -t .` | `Ran 1166 tests` / `OK` |
| 16 个相关模块（drawing_schema/selfproof/checks/contract/declaration_model/entrypoint_reference/…/strict_gate） | `Ran 289 tests` / `OK`（引用测试 42 条） |
| 6 份引用夹具 `--root . --stage list --json` | `00` exit 0 `[]`；`01`–`05` exit 2，各恰好一条目标码 |
| 9 张图 `--stage list --json` | DRW-0001/0002/0003/0004/0005/0007/0008/0009/0010 全 `[]`、exit 0 |
| `py -m codist.ledger verify --full` / `plan --check` / `claims check` / `sources check --prd prd/PRD-0001.md` | 全 exit 0（plan：`与派生结果一致`；sources：`全部章节都有判定`） |
| `py -m codist.portability check --all` / `doctor --json` / `milestones check` | `清理 0 处，冻结 69 处` / credentials `set`、无 missing / exit 0 |
| 账本末两行 | seq115 `operator.override`（actor `{"role":"supervisor","id":"operator"}`，payload 只有 `reason/capability_ref/scope`，scope rev5）；seq116 `drawing.validated`（hash `d05a0f83…`） |
| 提交树复验 | `3f0ee9d` 树（stash 掉 rev5 改动后）`Ran 1166 tests OK`；`ledger/HEAD.json` 是 gitignored 缓存，回退工作树后需删缓存重建（非提交内容） |

## 7. 仍开着什么

| 项 | owner / 到期 |
|---|---|
| **DRW-0002 handover 的 `capability_ref` 语义错**（把 `prd_checks` 移交 T03 时写 REQ-62） | DRW-0002 下次升版；下一个里程碑开工前 |
| 引用链 cap（32 view / 16 跳，超限按 unknown/CYCLE 拒）与“依赖边取最新已注册 md”的语义边界 | supervisor；下一张链式引用/引用既有入口的图注册前 |
| 既有欠账（不动）：L1.5 四条、claims 条款级细判、旧图整仓 `discover` 证据、M1/M2 摘要历史漂移 | 原 owner/到期不变 |

**未做**：没有第二条 override、没有 rev6、没有改其它图/里程碑/PRD、没有 push、没有重启/新建 DSH 服务、没有伪造 codex 结论。**没有需要 operator 决定而停下的事**，因此本轮未写 blocked 文件。
