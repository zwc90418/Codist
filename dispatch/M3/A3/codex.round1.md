P0=0 / P1=4 / P2=2。

**存在 4 个未处置 P1，建议暂不验收 rev5。** 候选 hash 确认为 `bb03c402…`；候选及 EP-01 命令均只读实跑得到 `pass / exit 0`，但重开边界仍有以下漏洞。

- **[P1] [drawing_checks.py:586](<仓库根>/src/codist/drawing_checks.py:586)** 已受理断言可以通过替换其引用的命令改义。冻结 `traces/expected/done_when`，没有冻结对应的 `steps[].run`。
  
  **复现：**以已注册 rev4 为基线，在内存事件中追加 close、reopen、`task.accepted(T05)`；候选升 rev5，仅将 T05 的 C-01 从 `tests.test_drawing_lifecycle_e2e` 换成 `tests.test_expect_code`，三个冻结字段保持原样。通过 mock 提供候选及事件，调用完整 `check_file(stage="list")`，实际返回 **`[]`**。T03 保留原 AC 命令为另一步、替换断言绑定的 C-01，同样通过。
  
  → 冻结已受理断言引用的完整执行合同，包括命令、退出码、错误码等，不能只比较 run ID。

- **[P1] [drawing_checks.py:508](<仓库根>/src/codist/drawing_checks.py:508)** `capability_ref.startswith("operator")` 把候选自述当成显式批准。
  
  **复现：**收口快照记录 `drawing → DRW-0008/T05`；候选新增指回 `DRW-0004/T03` 的 handover，填入 **`operator-NOT-APPROVED`**。没有增加任何批准事实，完整 `check_file(stage="list")` 仍返回 **`[]`**。
  
  → 校验可核验的 operator 批准记录，并绑定模块、来源、目标和本次移交；字符串前缀不能授予回收权限。

- **[P1] [drawing_checks.py:514](<仓库根>/src/codist/drawing_checks.py:514)** 把“保留模块声明”误判为“抢回写权”。现有 ownership 规则优先采用 handover；模块仍在本图声明中，不代表写权已经收回。
  
  **复现：**收口前声明模块并移交给另一已注册图；重开候选原样保留模块和向外 handover，只修其他任务。`check_reopen` 实际报 **`E_REOPEN_OWNER_RECLAIM`**。这会阻断未改变写权的合法修复。快照分支还没有核对承接图是否已注册。
  
  → 比较移交前后的**生效属主**，保留原向外移交应允许；只有写权实际转回本图才要求回收批准。

- **[P1] [drawing_checks.py:475](<仓库根>/src/codist/drawing_checks.py:475)** 旧 close 缺少快照时，fallback 会丢失移交事实并放行。
  
  **复现：**A rev1 已注册，记录模块移交给已注册 B；旧 close 没有 `handover` 快照。将 A 的 Markdown 替换为 rev2 候选，删除旧 handover，保留模块声明和 rev1 JSON。`registered_blocks()` 因 Markdown revision/hash 不匹配而跳过 A，fallback 看不到旧移交。纯内存文件模拟实际得到 **`check_reopen → []`**。
  
  → 从可核验的历史注册快照恢复移交；恢复失败应拒绝。不能用可被候选覆盖的当前 Markdown 作为唯一历史来源。

- **[P2] [drawing_checks.py:343](<仓库根>/src/codist/drawing_checks.py:343)** 事件排序实现混合两种口径：先按列表位置覆盖同类型事件，再用 `seq` 比较 close/reopen。
  
  传入 `[close(seq=4), reopen(seq=3), close(seq=2)]`，实际得到 `reopened=True`，应为冻结。现有乱序测试每种类型只有一条，没测到。真实 `verified_events()` 保证顺序，因此当前 CLI 正常账本路径不受此例影响。
  
  → 按最大 `seq` 选择事件，或明确拒绝乱序输入；补多次 close/reopen 的乱序测试。

- **[P2] [DRW-0004.rev5.candidate.md:851](<仓库根>/dispatch/M3/A3/DRW-0004.rev5.candidate.md:851)** EP-06/EP-07 使用固定、持久化 fixture 根，并非每次新建的临时根。
  
  从当前初始账本连续执行 C-12/C-13，第四轮 reopen 将因累计三次重开而失败。两个命令之间没有复制、隔离或初始化步骤。
  
  → 每次集成验证使用独立临时副本，并断言事件增量；保留模板 fixture 不变。我没有执行这些写命令。

九个重点的核对结论：

1. **重开冻结：**有序事件下正确恢复写权，再 close 会冻结；乱序缺陷见上。全仓搜索未发现另一处仍使用“出现过 close 就冻结”的图级检查器。

2. **repair/fix-only：**REQ-74、AC-93 明确提供依据，扩枚举不属于无依据放宽；authority 检查已覆盖两个新值。但类别限制只作用于收口版本中不存在的 ID。旧任务改 `kind` 不受该门限制；已受理任务删除或改 ID 会被拒，未受理旧任务删除没有该保护。复用旧 ID 改证据命令的实际漏洞见第一项。

3. **已受理不可改：**识别方式接近 `plan_model.task_ids`，并增加 drawing 过滤；不完全等同于 `task_state`，后者不采用 `object.id` 回退，也按最新状态折叠。缺失或被改写的收口 JSON 有哈希校验并 fail-closed。直接修改 `done_when.evidence` 会拒；保持引用 ID、替换被引用命令仍可绕过。

4. **写权回收：**新 close 的快照来自通过注册 hash 校验的块，并非任意未注册草稿，但它没有表达完整的生效移交状态。显式批准、合法移交保留、旧事件 fallback 三方面均有阻断问题。存在快照时删旧 handover 仍会被检查；缺快照时可按上述路径漏检。

5. **close/reopen CLI：**确实调用 `Ledger.append`；actor 在事件封套，reason/scope/capability_ref、重开的 approved_by 均有写入。状态检查和 append 位于同一锁内，每次新增 reopen 前检查三次预算；幂等返回不新增事件，未发现由此绕过预算。幂等匹配未比较 reason，会忽略新的理由。角色由进程声明、批准引用未核验的信任弱点在旧函数中已存在，本轮增加了直接 CLI 暴露面；不能声称已经证明“获授权”。

6. **入口证据：**EP-01 确实进入 `check_file`。EP-06/07 的 invoke/e2e 同签名，显式 `--root` 指向 fixture，不指向真实账本。使用 fixture 本身不算注水，但固定目录不能称为临时隔离运行。候选静态检查没有触发题列四个错误码；这不证明命令可重复执行。

7. **候选图：**实际差异未删除 scope、REQ-74/AC-93 traces、原交付物或步骤；新增两条入口、两条 wiring 和对应证据。`confirmation` 删除适用于候选自检；首次 full 注册前必须补当前 hash 的签名，否则会报 `E_CONFIRMATION_MISSING`。

8. **测试：**新增测试有事件类型、payload、次数和拒绝码断言，并非只比 exit 0。旧测试调整主要是有效 hash、新批准字段及成对 close/reopen，未见通过放宽旧预期掩盖失败。但遗漏了上述绕过、fallback、正常保留 handover 和多事件乱序。只读运行了无需写盘的冻结测试：**5 tests / OK**；未运行会写临时文件或账本的全量测试，不能认证全量全绿。

9. **边界：**当前 Git 状态未显示 `drawings/**`、`prd/**`、`reqdiscuss/**`、真实 `ledger/` 的改动，暂存区为空；不能据此证明此前无人写 Git。工作区另有 `dispatch/M3/A2/report.md` 改动，无法归因本轮。`docs/DRAWING-CODES.md` 仅新增本轮码及配套说明，但说明把 `operator` 前缀规则写成了认可口径，应随漏洞修复。干跑文件除追加外，首行还新增了 BOM。

本次评审未修改文件、账本或 Git。