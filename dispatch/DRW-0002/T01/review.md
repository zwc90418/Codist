# T01 复核：声明闭集、schema 升位与注册口

> 复核对象：`dispatch/DRW-0002/T01`（合同 rev14，`drawing_hash 953991a6…`，账本 seq 60）。
> 复核方式：不看 worker 自述先行，自己复跑全部门禁、自己跑一次隔离干跑、自己跑一次越权审计。
> **结论：通过。** 附 3 条合同级待办（rev15 一次收）、1 条越权记录、4 条对后续任务的绑定约束。

## 1. 结论

- 11 条 C 复跑全 0；全量 **470 测试 OK**；工作树干净；15 个本地提交、未 push；未触碰 `prd/**`、`reqdiscuss/**`、`drawings/**`、`ledger/**`。
- 语义面与我预期一致：结构错短路仍在（AC-34 未被破坏）、`@1` 不判闭集、`@2` 判闭集、注册门禁**以账本为准**、重复校验幂等（事件数不变）、失败不落产物。
- T01 报的 6 条"未决/风险"里，**2 条是合同级缺口**（不是 worker 能自解的），已定性并给出 rev15 收口方案；其余 4 条是施工口径，逐条给了处置。
- 我方额外发现 3 条 worker 没报的：越权改共享夹具（p2）、收据里缺 `scope_drift` 自审（p2）、一处死表达式（p3）。

## 2. 独立复跑

| # | 命令 | 退出 | 结果 |
|---|---|---|---|
| 1 | `python -m codist.plan --check` | 0 | `docs/PROGRESS.md` 与派生一致 |
| 2 | `python -m codist.prd check prd/PRD-0001.md` | 0 | 0 error / **23 warning**（`E_AC_UNREACHABLE`；较 rev11 基线 24 少 1 —— 是 T01 交付的 `tests/test_check_registry.py` 让 AC-79 的目标可解析） |
| 3 | `python -m codist.sources check` | 0 | 234 锚点全判定 |
| 4 | `python -m codist.milestones check` | 0 | 钉 PRD rev11 |
| 5 | `python -m codist.drawing check drawings/DRW-0002.md` | 0 | `pass`（rev14 已注册 → 放行） |
| 6 | `python -m codist.drawing check drawings/DRW-0001.md` | 0 | `pass`（`@1` 只读兼容） |
| 7 | `python -m codist.ledger verify --full` | 0 | 60 事件，链自检通过 |
| 8 | `python -m unittest discover -s tests -t .` | 0 | **Ran 470 tests, OK**（11.9s） |
| 9 | 隔离干跑：副本里把本图升 rev15 + `@2`，**不预置 validated 事件**，跑 full | 2 | **5×`E_CHECK_MISSING`**（checklist / decision / drawing_relations / prd_revision / ownership），产物未落盘 |
| 10 | 越权审计：`python -m codist.scope_drift check --diff <d58ca82..HEAD> --drawing drawings/DRW-0002.md --task T01`（在 d58ca82 的临时 worktree 里跑，避开"提交后 created 失效"的假阳性） | 2 | **1 条真发现**：`E_SCOPE_DRIFT tests/drawing_support.py:73` |
| 11 | 符号审计：`drawing.CHECK_MODULES` vs 图纸 `architecture.wiring` 的 20 个声明符号 | — | 6 项里 **5 项在册**，`ownership#check_registration` **不在册** |

第 9 条是本轮最重要的干跑：它证明「门禁按字面会自锁」，见 3.1。

## 3. T01 六条未决 / 风险的处置

| # | T01 说的问题 | 我的判定 | 处置 | 落点 |
|---|---|---|---|---|
| 1 | 六项检查器的接口（`ownership.check_registration(block, findings)`）合同没写，T02 合同不允许新增符号就得对齐 | **合同缺口（p1）**。`architecture.wiring` 只声明 `ownership#owner_of`，`check_registration` 在整个 `drawings/**` 出现 0 次。T02 无义务交付它 → 六项永远缺一项 → T10 C-11 正例不可能成立 | **不返工**：`(block, findings)` 这个签名是 D-03「按 `CHECK_MODULES` 延迟导入并调用」的唯一可落地形状，符号名属实现细节。**T02 任务书钉死**该函数；T02 的收据必须带一条「缺项里不再出现 `ownership`」的证据；rev15 把符号与 wiring 边补进合同 | T02 任务书 + rev15 |
| 2 | D-04 预登记的 wildcard 码名（`E_PORT_*`、`E_TERM_*`、`E_SCOPE_*` 等），T06/T08/T09 必须沿用 | 施工口径，**不是缺口** | 码表 `docs/DRAWING-CODES.md` 是唯一权威；T04/T05/T06/T07/T08/T09 任务书统一加一句「码名与 fix 以码表为准，不得新造；确需新码先申请」 | 各任务书 |
| 3 | 旧码 `E_SCHEMA_UNKNOWN` 保留在闭集与文档里，但校验器已改发 `E_SCHEMA_UNSUPPORTED` | **真问题（p2，死码）**：一条永远不会发出的码，违反 R9「旧路径须有退役计划」 | 保留作存量登记，但码表里标注**已弃用（不再发出）+ 退役动作**；Delete 与 `@1` 存量图纸的迁移一起做，不单独提前 | rev15 + 码表 |
| 4 | `--require-checks` 现在对任何图都失败（五项检查器未交付） | 预期行为，符合 D-03 | 任何门禁 / 脚本 / CI **不得**无谓使用该旗标；唯一的正例在 T10 C-11，负例在 T01 `test_check_registry` | T10 |
| 5 | `test_drawing_contract` 用 `sys.modules` 空实现占位五项检查器 | 接受，但**必须限期拆除**，否则正例是假绿 | T10 的 C-11 必须**移除占位**、用真实六项跑通；把「占位不得进 T10 正例」写进 T10 任务书 | T10 |
| 6 | 码表归属列：48 个存量码记 `DRW-0001（存量）` | 接受 | 口径写进码表表头，避免下次被当成错 | 码表（已写） |

## 4. 我方额外发现

| # | 发现 | 级别 | 处置 |
|---|---|---|---|
| 4.1 | `tests/drawing_support.py` 被改（+8 行：`minimal_drawing` / `signed_drawing` 加 keyword-only `schema=`，默认仍 `@1`，向后兼容），但不在 T01 任何声明或 authority 符号出边里 | **p2 越权** | 接受改动本身（必要且无损），**记为一次越权**；根因是「共享测试夹具没有属主」→ rev15 登记；此后所有任务改共享夹具，必须在任务书里显式授权 |
| 4.2 | T01 的 C 表里没有 `scope_drift check`（自己审自己的 diff），越权只能靠督导事后发现 | p2 流程 | 此后**每个任务的收据必须含一条 `scope_drift check`**（对 `base..HEAD` 的 diff，在 base 的临时 worktree 里跑），不写不算交付 |
| 4.3 | `drawing.py:204` `return prd_findings + validate_machine(...)`，`prd_findings` 在 201 行已保证为空 → 死表达式 | p3 | 不返工；T10 清理时顺手删 |
| 4.4 | `E_REGISTRY_MISMATCH` 的两条路径（hash 冲突 / 有 registry 无事件）都有独立断言；`--require-checks` 缺一项退 2 也有 | 通过 | 无 |

## 5. 对 T02 的绑定约束（派工前生效）

1. `src/codist/ownership.py` 必须暴露 `check_registration(block, findings)`（形状：读本图 `declarations`，按六条有序规则派生属主，把 `E_OWNER_*` 追加进 `findings`）；`drawing.py` 的注册口已按此签名调用，T02 不得改名、不得改签名。
2. 码名与 fix 以 `docs/DRAWING-CODES.md` 为准，不新造码。
3. 收据必须含：`scope_drift check` 结论、`--require-checks` 下缺项里不再出现 `ownership` 的证据、`OWNERS.json` 落盘字节、`scope_drift` 行数（539 → ≤400）。
4. 不得改共享夹具（`tests/support.py`、`tests/drawing_support.py`）——需要时先在轮内提申请。

## 6. rev15 待办（T09 之后一次性入册）

| 项 | 内容 |
|---|---|
| R15-1 | 补 `ownership#check_registration` 符号 + `drawing#main → ownership#check_registration` 的 wiring 边；T02 的 D-01 与 C 表同步补该函数 |
| R15-2 | 把「六项检查器」在合同里点名一次（现在是散在 `CHECK_MODULES` 注释里），六项 = 声明闭集 / 八问 / 裁决记录 / 关系层 / 里程碑门 / 属主派生 |
| R15-3 | `E_SCHEMA_UNKNOWN` 标弃用 + 退役动作；删 `drawing.py:204` 死表达式 |
| R15-4 | 共享测试夹具的属主（`tests/support.py`、`tests/drawing_support.py`）登记到具体任务，结束「谁都能改、谁都不负责」 |
| R15-5 | 记一条 DEC：门禁在引导期（T02–T09）不可注册新版本，这是**设计结果**而非缺陷，期间的合同缺陷一律攒到 T09 后一次入册 |

> R15-5 是必须写进合同的：现在这个自锁只在督导脑子里，落在文档里才算「不留白」。

## 7. 复现第 9 条（干跑）的最小步骤

```
# 在临时目录复制 prd/ drawings/ ledger/ docs/，把本图机器块升 rev15 并改 @2、重签，
# 不预置 drawing.validated 事件，然后：
python -m codist.drawing check <副本>/drawings/DRW-0002.md --root <副本>
# 期望：退 2，5 条 E_CHECK_MISSING（缺 checklist/decision/drawing_relations/prd_revision/ownership），
# 且 <副本>/drawings/DRW-0002.rev15.json 不存在
```

真仓库字节前后不变（`sha256` 六份文件比对），脚本在 `F:\codist-dryrun\check_t01.py`（不入库）。
