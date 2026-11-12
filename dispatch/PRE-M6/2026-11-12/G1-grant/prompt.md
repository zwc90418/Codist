# 任务 G1：让「操作员授权」这条通道真的能用（REQ-98 通道④），并修正影响面记录

仓库 `F:\codist`，HEAD `a432d47`。这是 M6 的**前置阻塞项**：操作员已授权放行 M5C 收口与
DRW-0016 注册（授权文件已落 `arch/grants/GRANT-M5C-M6-2026-11-12.json`），但工具现在**用不了它**。

## 现场（督导已实测）

```
py -m codist.impact check
→ exit 2，3 条 E_IMPACT_PRD_FLOOR（affected 低于 PRD 候选集）
→ 1 条 E_IMPACT_GRANT_SHAPE /expires_at：存在独立任务授权但没有注入时钟：过期判定不可做，授权按不可用处理

py -m codist.closure confirm --milestone M5C
→ E_IMPACT_HOLD /milestone_close: PRD-0001.rev30__ARCH-0001.rev16 的影响面是 minor：里程碑 M5C 受影响，先重新确认再收口
```

两个独立缺陷：

### G1-A：通道④在真实命令里永远不可用（时钟没有注入点）

`arch_impact.active_grants(root, now)` 是 fail-closed 的：没有 `now` 就把所有授权当不可用。
但真实调用链里没有一处传时钟：
- `closure._impact_hold_findings` 调 `arch_impact.check_hold(root, "milestone_close", events=..., milestone=...)`，无 `now`；
- 图纸注册路径（`drawing_arch_pin.check_impact_gate` ← `drawing_checks.check_block`）同样无 `now`。

结果：`arch/grants/*.json` 这条通道写了等于没写。目前只有 `impact status --now` 能用它。

要做的：

1. `closure check` 与 `closure confirm` 增加可选 `--now`，**缺省取带时区的系统时钟**
   （`datetime.now().astimezone().isoformat()`），并把它传给 `check_hold(..., now=...)`。
2. `drawing check` 增加可选 `--now`，同样缺省系统时钟，沿
   `drawing_checks.check_block → check_impact_gate → arch_impact.check_hold` 传下去
   （`check_block` 现在没有 `now` 参数，需要加；所有调用点都要跟着改）。
3. 时钟只在**判定入口**注入，不要新增第二套时钟源；`--now` 传非法值要报 usage 错误（不是静默当系统时钟）。
4. 测试（新增，放 `tests/test_arch_unblock.py` 或 `tests/test_arch_impact_gate.py` 里同类）：
   - 存在未过期授权 + 受影响里程碑 → `closure check --milestone X --now <有效期内>` 的
     `E_IMPACT_HOLD` 消失；`--now <过期后>` 仍报 hold（fail-closed 不变）；
   - 授权形状坏（缺字段/`expires_at` 非 ISO）→ 仍报 hold，并报 `E_IMPACT_GRANT_SHAPE`；
   - 没有 `arch/grants/` 目录 → 行为与现在完全一致（不得因为加了 `now` 就放宽任何既有判据）；
   - 图纸路径：一份受影响的 @7 候选图（引用受影响模块）在有授权时 `--stage list` 不再报
     `E_IMPACT_HOLD`，授权过期后仍报。

### G1-B：影响面记录低于 PRD 候选集（`E_IMPACT_PRD_FLOOR`）

`arch/impacts/PRD-0001.rev30__ARCH-0001.rev16.json` 的 `affected` 只按 ARCH diff 写，PRD 候选集更大：

```
components 缺: ['ledger']
modules  缺: ['arch_impact','closure','closure_model','declarations','drawing','drawing_checks',
              'drawing_schema','drawing_selfproof','ledger_core','milestones','prd','prd_registration',
              'prd_schema','review_placeholder']
drawings 缺: ['DRW-0016','DRW-0018']
```

要做的：用 `py -m codist.impact record --write` 重写这条记录，`affected` 取「现有集合 ∪ PRD 候选集」，
并保证：

- `level` 仍是 `minor`（ARCH diff 没有删除/换层/组件增删，PRD 候选只加宽受影响面，不改等级判定口径——
  如果工具算出来变了，**停下**、写进报告，不要手改等级）；
- `revision` 升到 2，`at` 用本次重写的时间（带时区），`decided_by` 保持 `supervisor`，
  `capability_ref` 保持原值（它是这批需求代签的来源），`rationale` 里写清「按 PRD 候选集加宽，affected 只加宽不缩」；
- `evidence` 由工具重算，不要手写 hash；
- 重写后 `py -m codist.impact check` → exit 0，`py -m codist.impact status` 的等级与受影响集合应体现加宽。

## 边界

- **不要**跑 `closure confirm`（收口事件由督导写）；你可以跑 `closure check` 验证 hold 是否消失。
- **不要**动 `prd/`、`ledger/`、`drawings/`、`arch/ARCH-0001.md`、`skills/`、`reqdiscuss/`。
- 不要放宽任何既有判据；这次改的是「时钟注入」与「记录加宽」，不是「hold 变松」。
- 不要改 `arch/grants/GRANT-M5C-M6-2026-11-12.json` 的内容（它是操作员授权原文）。

## 证据与交付

```bat
py -m codist.impact check                      # 期望 0
py -m codist.impact status                     # 通道④ 应显示 1 条未过期授权（用 --now 亦可）
py -m codist.closure check --milestone M5C     # 期望缺口 0、且不再报 E_IMPACT_HOLD
py -m unittest tests.test_arch_impact_gate tests.test_arch_unblock tests.test_arch_impact
py -m unittest discover -s tests -t .          # 当前基线 2497 tests OK，结束时应仍 0 失败
```

- 收据 `dispatch/PRE-M6/2026-11-12/G1-grant/receipt.md`：结论先行、逐条命令 + 退出码、改动清单、
  自评审轮次与最终 P0/P1/P2 计数、未能证明的事项；
- 报告 `dispatch/PRE-M6/2026-11-12/G1-grant/report.md`：`STATUS: done` 开头，≤1 屏：
  通道④ 是否真能用、`impact check` 是否 0、全量条数与失败数。

## 自评审

codex 只读评审一轮（评审者**不许跑测试套件**）：

```bat
Get-Content <review-prompt> -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/PRE-M6/2026-11-12/G1-grant/codex-r1.md -
```

题目：① 加时钟后有没有把 fail-closed 改成 fail-open（过期/坏形状/无授权三种情况必须仍挡）；
② `--now` 有没有在 CLI 与 domain 之间形成第二套时间源；③ 记录加宽是否只加宽、level 是否被工具保持为 minor；
④ 新增测试是否真的能在回退后变红。P0/P1/P2 修完复审（`codex-r2.md`），P3 记下。不要 `git commit`。
