VERDICT: fail  
P0: 0 条  
P1: 1 条  
P2: 0 条  

本次仅静态核对源码、测试断言与已有输出；未修改文件、未跑测试、未执行 Git。

## P0 / P1 / P2

- **P1** — [src/codist/review_checks.py:524](F:/codist/src/codist/review_checks.py:524) — **注册投影交叉核对只检查图纸 id，旧 revision 仍能掩盖最新事实缺失。** 例如账本已有 `DRW-0007` rev2，其新增引用 `REQ-140`；注册表仅保留不引用该需求的 rev1。当前代码读取 rev1，随后因图纸 id 已存在而不报错，导致 `drawing_for_req` 漏掉实际下游；删除处置不再要求点名该图纸。r2 的事实缺失问题尚未完全修复。— 应按账本确定每张图纸的最新 revision，核对注册投影及对应快照；缺失或不一致返回 `E_RUBRIC_FACTS_UNREADABLE`。补“同 id 的旧版仍在、最新版投影缺失”的反例。

P0、P2 无新增问题。

## 逐项核对

**r2 四条修复：**

| 条目 | 结论 |
|---|---|
| 1．显式 null | 已修。`added/removed/changed` 均按键存在性校验数组；`changed` 逐条校验 REQ id。`PrdDelta.test_c1` 的 null 反例已存在。 |
| 2．事实缺失 | 部分修复。坏注册表、整张图纸缺投影、账本读取失败，以及缺计划字段均会拒绝；但遗漏最新 revision 的情况仍漏判，见 P1。坏注册表与删除 `plan.arch` 的反例已存在。 |
| 3．合并丢 payload | 已修。三个入口均使用 `_merge_problems`，保留原 payload，并前置读取错误；`level/required_exits/impact` 断言已存在。 |
| 4．里程碑结构化错误 | 已修。读取失败经 `_unprovable` 保留 `code/path/message/fix`，`gaps/blocking` 为投影；纯函数各返回路径均带 `problems: []`。坏计划断言已存在。 |

**六项要求：**

1. **固定题面：通过。** 六问、四反模式、四问均有固定 id、固定码和证据要求，并逐项遍历；ARCH 合成入口同时检查 macro/micro，未发现只判一侧。
2. **五档与出口：部分通过。** 档位来自账本，报告档位只用于核对；出口由档位下限与事实影响面计算。畸形 diff、显式 null、所列计划字段缺失均阻断，但注册投影落后仍可缩小影响面。
3. **fundamental：合同检查通过。** 强制 `fail`、P0、finding 上的 `fundamental:true` 和非空 `operator_decision`，不能降债。这里验证的是决策声明，不是 operator 身份授权。
4. **图纸：所列边界通过。** N4 不执行或要求 AST/运行验证；逐项覆盖图纸 `scope.ac_refs`；`weak/unverifiable` 要求非空替代验证声明；`@6` 只记债；`codist/drawing-json@1` 被 fail-closed 拒绝。
5. **两条探针：通过。** 均先真实调用，再无条件 `self.fail(RECEIPT)`；文案与图纸 expect 一致。已有 r3 输出也显示失败落在 `self.fail`。
6. **既有接口语义：静态检查通过；测试原样性无法证明。** `@1` 仍只读兼容、不能放行；未登记顶层字段仍拒；coverage 四面仍必填；`bind_inputs` 保留字节、pin、材料、scope 与 stale 检查。四个既有测试类仍在，但未找到修改前副本，不能断言“未改过”。

**额外复查：**

- `{"requirements":{"added":[]}}` 与 `{"requirements":{}}` 均可通过 `parse_diff`。
- `_merge_problems` 按 `severity == "block"` 计算 `ok/code`；单独的 P2 `E_RUBRIC_OMISSION_UNGROUNDED` 不会判红。
- 全新仓库无账本时，`verified_events()` 返回空列表，交叉核对不会误报。
- 当前 `RULES` 为 **40 码**，各项均有非空 `fix`，`FUNDAMENTAL_CODE` 在表内。
- `review_rubric` 与新增 `review_checks` 判定路径未发现 `datetime.now` / `time.time` 调用。