# 第 13 轮报告（`fix-round-2026-11-05a`）：M1 在 `@5` 下彻底收口

> **结论先行**
>
> - **`DRW-0001` 的 101 条 `audit` 清零**：rev26（`@5`、`450ebb73…`，override 144 / validated 145）把 70/10/9/6/6 五类全部按判据处置；rev27（`1e3a792d…`，override 146 / validated 147）只补 4 条“最小根上也要逐字执行”的 AC 步骤。`audit` rev25 **101 → rev27 0**。
> - **M1 重收口成立**：`milestone.closed` **seq 148**（`c0b1c0c4…`）；`closure check --milestone M1` 复跑 **`ok:true`、`gaps:[]`、`event_digest_matches:true`**（L0 32 REQ / 41 AC；L1 166 任务证据 / 41 AC 证据）。旧 seq 75（`ea5c7ec5…`）原样保留。
> - **M2 没被弄坏**：`DRW-0004/T05/C-05` 的 `plan --stdout` 派生输出随账本变化，M2 摘要由 `26f17654…` 变 `92467fcc…` → 按 append-only 追加 seq **149**，复跑 `ok:true`、`gaps:[]`、`event_digest_matches:true`。**M2 的 8 张图与 PRD 一字未动**，9 张图 `audit` 全 0。
> - **账本 143 → 149**：2 override（144/146）+ 2 validated（145/147）+ 2 `milestone.closed`（148 M1 / 149 M2），正好用满授权（≤6 条、override ≤2 条）。
> - **codex 只读复审**：`P0=0 / P1=0 / P2=6`（逐条见 §6，原文 `dispatch/M1/round13-codex.md`）；六项 P2 中“报告/评审回填不同步”已在本轮关闭，其余五项带 owner + 到期；**没有未处置 P0/P1**。
> - **全量测试 1270 tests OK**；`ledger verify --full` / `plan --check` / `claims check` / `sources check --prd` / `portability check --all` 全 exit 0；`DRW-0002` 未动且 `audit` 仍 0。
> - **本轮没有 blocked 文件**：没有卡在“只有 operator 能定”的事上；剩余欠账带 owner + 到期写进 `docs/TODO.md` 与 §9。

## 1. `DRW-0001` 的 rev / override

| 版本 | schema | override | validated | `drawing_hash` | audit 前后 | 关键处置 |
|---|---|---|---|---|---|---|
| rev25（历史） | `@2` | — | — | `6bb524ac…` | 101 | 不改；正文快照见 `drawings/archive/DRW-0001.rev25.md` |
| **rev26** | `@5` | **144** | **145** | `450ebb7343fcd6631bc26bcf51e4490cc3c4a910c357692d84ebe8016cd9b8f9` | 101 → **0** | 46 个交付物里 **42 个补真实 `req_refs`、4 个登记 `infrastructure`**；10 条 command AC 补逐字步骤；9 条入口用本图内有序 `resolution_by`（EP-01/02/03 `["T02"]`、EP-04/08/09 `["T01"]`）；6 条 e2e 与 `invoke` 归一；6 条 wiring 由真跑步骤走到；`@5` + 钉 PRD rev17 |
| **rev27** | `@5` | **146** | **147** | `1e3a792d9e1a6430e1c32eaf73fc463f138bd7c58278bac19f71731c11119fe4` | 0 → **0** | 只补 T01/C-26（AC-67）、T01/C-27（AC-70）、T04/C-25（AC-63）、T04/C-26（AC-70）四条逐字步骤并进 `done_when.evidence`；其余不动 |

两版都 `check --stage list` 与 `--stage full --require-checks` = `[]`、exit 0；full 复跑幂等（账本事件数不变）。评审：`reviews/DRW-0001.rev26.md`、`reviews/DRW-0001.rev27.md`；干跑：`dispatch/DRW-0001/dry-run.md` 的 rev26 段（缺口 7–12）与 rev27 段（缺口 13）。

## 2. 101 条的处置（基线 `dispatch/M1/audit/DRW-0001.before.json`）

| 码 | 条数 | 处置 | 复核 |
|---|---|---|---|
| `E_DELIVERABLE_NO_REQ` | 70 | 46 个交付物里 **42 个补真实 `req_refs`、4 个登记 `infrastructure{owner,reason}`**（T01/D-12、D-13、D-18 与 T03/D-04）；T03 新增 D-05 承接 REQ-03/20/54/55 的复跑收据；24 条 trace 缺口里 **23 条随同任务的真实回指补齐，1 条（REQ-06）通过移出误挂需求消除** | 交付物 46 → 47，`traces` 认领的每条 REQ 都有同任务交付物回指 |
| `E_AC_NOT_EXECUTED` | 10 | T01 加 C-24（`rotate --force`）/C-25（`verify --full`）/C-26（`test_scope_drift`）/C-27（`test_cli_exit`）；T02 加 C-24/C-25（`recover`）；T04 加 C-24/C-25（`test_ledger_read`）/C-26（`test_cli_exit`）；T03 加 C-24…C-29（rotate / verify / recover / DSH e2e / `propose` / `test_ledger_read`） | 全部进 `done_when.evidence`，closure L1 真跑；最小根上也不靠 `discover` 兜底 |
| `E_ENTRY_CROSS_AUTHORITY` | 9 | **6 个入口**的链穿过外部属主符号，用 `@5` 有序 `resolution_by` 声明：EP-01/02/03 `["T02"]`、EP-04/08/09 `["T01"]`（本图真实 task_id，顺序与链上首次触达一致） | `check_ordered` 逐入口 0；判据未改 |
| `E_E2E_MISMATCH` | 6 | EP-01/02/03/09 的 e2e 改成与被声明 `invoke` 同签名；EP-05/EP-06 的 `invoke` 改成与 e2e 逐字一致的实跑形态；EP-09 的 `invoke` 取只读的 `check`（`confirm` 的写路径由 T06 测试收据证明） | 6 条 e2e 与 invoke 归一；T03 的 `E_INTEGRATION_NOT_LAST` 通过 |
| `E_WIRING_UNWALKED` | 6 | 由真跑步骤走到：W-01←T01/C-24、W-03←T01/C-25、W-06←T02/C-25、W-11←T05/C-02、W-12←T07/C-02、W-22←T03/C-13 | wiring 25 条未增删；只补了被走到的步骤 |

## 3. 红线自查：没有靠“删 / 放宽”过关

1. **AC 一条没删**：`scope.ac_refs` 11 条、7 个任务的 `ac_refs` 逐任务与 rev25 相同（T03 8 条不变）；PRD 未动，所有 `verify.cmd` 逐字未改。
2. **交付物只增不减**：46 → 47（只新增 T03/D-05）；没有删除任何交付物。
3. **判定代码未改**：`E_DELIVERABLE_NO_REQ` / `E_AC_NOT_EXECUTED` / `E_ENTRY_CROSS_AUTHORITY` / `E_E2E_MISMATCH` / `E_WIRING_UNWALKED` 的实现与 `_covers` 一字未动；`resolution_by` 仍是“本图真实 task_id、顺序=链上首次触达”，没有扩成“随便谁都能填”。
4. **M1 的 scope 没缩**：REQ-06（`docs/plan.milestones.json` 属 M3）从本图 `scope` 移出，是本图范围的纠偏；M1 的 32 条 REQ 一条未减（`closure check` 的 `counts.reqs = 32`），记录见 `dispatch/DRW-0001/rev26/scope-change.md`。
5. **M2 与 PRD 未动**：`DRW-0002` rev24 文件与账本 seq 141/142 一字未改；8 张 M2 图与 PRD 都没有新 revision。
6. **一处证据形态变化如实披露**：EP-06 的入口 e2e 从 `unittest tests.test_dsh_bridge`（成功路径、expect 0）改成真实 CLI 的不可达端口负例（`E_DSH_UNREACHABLE`、expect 2）。原因是 `E_E2E_MISMATCH` 要求 e2e 与被声明 `invoke` 同签名，而离线跑不出「真 DSH 建会话成功」（不许重启/新建 DSH）；成功路径仍由 C-09 的 `test_dsh_bridge` 与 W-12/W-13 的负例证明。这没有改任何旧夹具的期望，但确实换了证据形态。

## 4. 工具补了一条“可核验的历史正文快照”

`DRW-0001` 升版后，主 `drawings/DRW-0001.md` 不再等于 rev25；`DRW-0002/0003` 的 `@5` 引用（`ref{DRW-0001,25,...}`）因此拿不到原图 `schema`，会报 `E_ENTRY_REF_RESOLUTION`（实测 rev26 注册后两图各 2/1 条）。处置不是放宽判据，而是给同一份已注册内容补一个**可核验副本**：

- 新增 `drawings/archive/<id>.rev<rev>.md`，只有 revision 恰好等于引用目标时才被读取；
- 必须通过 `_block_authentic`（`drawing_hash` 等于该 `(id, rev)` 的账本事件），否则照样“不猜”；
- 旧行为（主 md 的 `handover` 仍按原口径读取）原样保留，`DRW-0005` 的 3 条引用不受影响。

收据：`tests/test_entrypoint_reference.py` 两条新用例（“快照补回契约”“快照被改过则不认”）；9 张图 `audit` 全 0（`DRW-0002` 24、`DRW-0003` 15 均 0）。

## 5. M1 / M2 收口与账本

| 事件 | seq | `evidence_digest` | 说明 |
|---|---|---|---|
| M1 旧收口（历史） | 75 | `ea5c7ec5…` | 原样保留，未删未改 |
| **M1 本轮收口** | **148** | **`c0b1c0c4cb525e013cebb024504f7a942c6f4e7367d5ec52e15db7f0982b5965`** | `closure check` 先 `false` → `confirm` 追加 → 复跑 `true`；`counts` 32 REQ / 41 AC / 166 任务证据 |
| M2 旧收口（历史） | 143 | `26f17654…` | 原样保留 |
| **M2 本轮收口** | **149** | **`92467fcc1e1c22b606be98a4811114f437480298f3d43cc8e029cb0c93b4feca`** | 唯一变化是 `DRW-0004/T05/C-05` 的 `plan --stdout` 派生输出随账本变化（append-only 语义：证据变了才追加） |

账本 **143 → 149**；前 143 行与 `232f769` 逐字节相同。本轮只新增：`144`/`146` `operator.override`、`145`/`147` `drawing.validated`、`148`/`149` `milestone.closed`。

## 6. codex 只读复审（`dispatch/M1/round13-codex.md`）

| 项 | 结论 |
|---|---|
| 总结论 | **`P0=0 / P1=0 / P2=6`**；明确写“本轮未发现未处置 P0/P1”，并声明“未修改文件、未提交、未写账本” |
| ① 101 条是否真清零 | 用同一套判据重算 rev25/rev27 = **101 / 0**，五类数量吻合；未发现摘掉 AC 或删除交付物来隐藏 finding；但指出表述要准：46 个交付物是 **42 补回指 + 4 infrastructure**，24 条 trace 缺口是 **23 补齐 + 1 条 REQ-06 移出**（本报告 §2 已按此修正） |
| ② 有没有靠删/放宽 | **没有**：`scope.ac_refs` 11 条与 7 个任务 `ac_refs` 全不变；交付物 `18/3/5/7/3/6/4 → 18/3/5/7/3/6/5`，原字段未改；原有全部 `step.run` 命令与退出码不变；`drawing_selfproof/entry_authority/drawing_checks/drawing_codes` 与 HEAD 逐字节相同；测试只多两条历史快照用例。唯一形态变化是 EP-06 的入口 e2e（已在本报告 §3.6 披露） |
| ③ 入口创建者语义 | 成立：9 个入口 `created_by` 全保持原值，`resolution_by` 声明的是静态可达符号的外部属主；EP-09 改成 `check` 后 `confirm` 仍有 `authority_of`、交付物、W-19/W-22 负例与 `test_cli_exit` 收据。codex 明确“check e2e 不证明 confirm 写路径”，该部分依赖既有测试收据 |
| ④ M1 收口与账本一致 | 成立：从图纸与 PRD 重建输入、用投影保存的执行结果重算得 `c0b1c0c4…`，与投影和 seq 148 payload 完全相同；账本全量校验通过；前 143 行与 HEAD 逐字节相同（含旧 seq 75）；独立计数 **32 REQ / 41 AC / 166 任务证据**。注：41 条 AC 含 2 条 deferred（AC-02、AC-61），codex 明确“不能算已验证” |
| ⑤ 历史快照是否放宽 | 没有：快照必须满足 revision/ drawing_id/ 注册 `drawing_hash`，JSON 另核 `json_hash`；两条新用例锁住“补回契约”与“篡改不认”；codex 另做内存负例（快照缺失/篡改/错 revision）两图分别复现 2/1 条 `E_ENTRY_REF_RESOLUTION` |
| ⑥ 仍开 P2 | 六项：claims 条款级、CLI 家族边界、两张图仍钉 rev25、T03 历史收据整理、部分 `expected` 未绑 `run`、报告/评审回填不同步（**本项已在本轮关闭**：rev26 评审 §6 已回填、本表已填、§2 表述已修正）。前五项均在 `docs/TODO.md` 带 owner + 到期 |

## 7. 验收判据对照

| 判据 | 结果 |
|---|---|
| ① `DRW-0001` 新 rev：`audit 0`、`--stage full --require-checks` `[]` 且幂等；`DRW-0002` 不动且 `audit` 0 | 成立（rev27 `0` / `[]` / 幂等；`DRW-0002` 24 `audit 0`，`DRW-0003` 15 也 0） |
| ② `closure check M1`：`ok:true`、`gaps:[]`、`event_digest_matches:true`；M2 仍 `true` | 成立（M1 seq148 `c0b1c0c4…`；M2 seq149 `92467fcc…`） |
| ③ `ledger verify --full` / `plan --check` / `claims check` / `sources check --prd` / `portability check --all` | 全 exit 0 |
| ④ 全量测试 | **1270 tests OK**（起点 1268，新增 2 条历史快照用例） |
| ⑤ 账本新增 ≤6 条；override ≤2；`milestone.closed` ≤2 | **143 → 149**（2 override、2 validated、2 closure） |
| ⑥ codex `round13-*` 无未处置 P0/P1 | 成立（**P0=0 / P1=0 / P2=6**，P2 六项中“报告/评审回填不同步”已在本轮关闭，其余五项带 owner + 到期） |

## 8. 提交清单

| 提交 | 内容 |
|---|---|
| `5a7a2e5` | **主提交**：`DRW-0001` rev26/rev27（机器块、`rev26/27.json`、REGISTRY、`archive/DRW-0001.rev25.md`）、账本 144–149、`docs/closure/M1.json` 与 `M2.json`、干跑 rev26/27 段、两份评审记录、范围纠偏记录、T03 收据补记、`src/codist/drawing.py` 历史快照 + 2 条用例、`dispatch/M1/audit/*.json`、`PROGRESS`、`docs/TODO.md`、设计 §8 第 12 条、评审 §5 第 11 条、`HANDOFF` §0/§1/§1.8 |
| 本轮报告提交 | 本报告 + `round13-prompt.md` + `round13-codex.md`（提交号以 `git log` 为准） |

（未 push、未重启 DSH。）

## 9. 仍未关闭 / 欠账

| 项 | owner | 到期 |
|---|---|---|
| claims 条款级（REQ-76，约 500 条）未逐条判定；M1 收口只到章节级 | supervisor | M3 开工前 |
| `E_ENTRY_RELABELED` 只覆盖“逐字同签名”，不覆盖“同 CLI 不同子命令”的家族边界（契约范围问题） | operator | 下一张要登记同 CLI 不同子命令入口的 `@5` 图注册前 |
| `DRW-0002` / `DRW-0003` 仍引用 `DRW-0001` rev25；rev26/27 之后靠历史快照证明原图 `@2` 契约 | supervisor | 两张图下次升版时把 `ref.revision` 升到最新 |
| `DRW-0001` 的 `expected[]` 仍有只写 prose 的收据；`E_AC_NOT_EXECUTED` 已逐字，但 `expected` 未逐条绑 `run` | supervisor | 下次 `@5` 图升版时随字段认领一起收紧 |
| `DRW-0001` T03 收据只覆盖 rev24/rev26/rev27 的复跑；`T03/D-05` 是 rev26 新增交付物 | supervisor | `DRW-0001` 下次升版 |
