VERDICT: fail  
P0: 0 条  
P1: 2 条  
P2: 2 条  

本次仅静态检查源码、测试断言及已有探针输出；未修改文件、未运行测试、未使用 Git。

## P0

无。

## P1

- [src/codist/review_rubric.py:814](F:/codist/src/codist/review_rubric.py:814) — **畸形 diff 仍可被解释为无变更。** `added/removed` 在值为 `None` 时直接跳过，`changed` 在第 833 行同样处理。因而 `{"requirements":{"removed":null,"changed":null}}` 不产生 `E_RUBRIC_DELTA_DIFF_SHAPE`，会按空变更继续判断，跳过删除处置检查。— 区分“字段缺失”和“显式 null”；字段存在就必须校验数组类型，补三种字段的 null 反例。

- [src/codist/review_checks.py:468](F:/codist/src/codist/review_checks.py:468) — **事实缺失仍能缩小影响面。** `_latest_drawings` 调用的 `load_registry` 在注册表不存在时返回 `[]`，即使账本已有 `drawing.validated`，也没有交叉核对；随后 `drawing_for_req` 为空，删除处置可以不再点名实际下游图纸。此外，第 683–690 行把畸形 `requirement_milestone`、缺失或畸形 ARCH pin 当成无影响。— 从账本补全注册事实；无法恢复时返回 `E_RUBRIC_FACTS_UNREADABLE`。校验计划必需字段，不能以非空 JSON 对象代替事实完整性检查。

## P2

- [src/codist/review_checks.py:742](F:/codist/src/codist/review_checks.py:742) — **合并读取错误丢失 payload。** `_rubric_result(...)` 将 payload 重置为 `{}`，随后仅补回 `impact`、`diff_added`；原有 `level`、`required_exits`、`allowed_exits`、解析后的变更等字段全部丢失。错误码确实排在最前，但不满足本轮明确要求的 `impact/level` 保留。— 合并 findings 时保留原 payload，补读取失败分支的字段断言。

- [src/codist/review_checks.py:979](F:/codist/src/codist/review_checks.py:979) — **里程碑读取错误没有保留统一错误码。** `_latest_drawings` 返回的 problems 被压成只有 `gap/detail` 的对象，丢失 `code/path/fix`；计划 pin、PRD 读取失败的分支也没有 `problems`。虽然 `provable=False` 能阻断，但不符合所述统一错误合同。— 在结果中保留结构化 problems，所有事实读取失败统一带 `E_RUBRIC_FACTS_UNREADABLE` 和具体路径。

## 逐项核对

**r1 九条修复：**

| 条目 | 结论 |
|---|---|
| 1．图纸版本 | 已修。只识别 `codist/drawing@N`；产物 schema 返回 0 并阻断；`drawing=None` 不触发版本错误。 |
| 2．有序列表 | 已修。`delta.exits`、`questions.*` 及其任务、依赖、重确认数组不再递归排序；两项往返断言已存在。 |
| 3．读取失败 | 部分修复。坏 JSON、快照读取失败已有拒绝路径；注册事实缺失、计划结构和里程碑错误传播仍有上述缺口。 |
| 4．ARCH 归属 | 已修。按模块 id 比较 layer/component；`service` 错层、`beta` 错组件反例均已加入。 |
| 5．畸形 diff | 部分修复。未知分段、对象形式的 removed 会拒；显式 null 仍漏判。 |
| 6．图纸 finding 绑定 | 已修。四问 `verdict=finding` 均要求报告存在同码 finding。 |
| 7．fundamental 标记 | 已修。固定码 finding 缺标记或标记为 false 均拒；缺标记反例已存在。 |
| 8．rubric 容器 | 已修。对象、数组及布尔字段按所列类型检查；顶层四种非法容器反例已存在。 |
| 9．唯一码表 | 已修。静态计数为 **39**，每项都有非空 fix；扫描 `src/`、`tests/` 的 Python 文件未发现未登记的 `E_RUBRIC_*` 码。 |

**六项原始要求及额外接缝：**

1. **固定题面：通过。** 六问、四反模式、四问都有固定 id、码和证据要求，均逐项检查；ARCH 合成入口同时检查 macro/micro，未发现只检查其中一条线。

2. **档位与影响面：未通过。** 五档来自账本，报告档位只作比较，出口来自档位下限和影响面；但上述 P1 仍能缩小影响面。diff 缺失时不会再叠加 `DIFF_SHAPE`；读取错误优先排列正确，payload 保留不完整。

3. **fundamental：合同检查通过。** 要求 `fail`、P0、finding 的 `fundamental:true` 和非空 `operator_decision`，禁止降债。这里核验的是决策声明，未执行 operator 身份授权验证。

4. **图纸：所列检查通过。** N4 路径不执行 AST/运行验证；逐项检查传入 scope 的全部 AC，weak/unverifiable 要求非空替代验证声明；可识别的 `@6` 降为 P2 债。`coverage.lines.*.focus/evidence` 仍按集合排序，未误排题面中的有序数组。

5. **两条探针：通过。** 源码均先真实调用，再无条件 `self.fail(RECEIPT)`；与图纸 expect 文案逐字匹配，已有 r2 输出也定位到该 `self.fail`。

6. **既有测试与语义：有限确认。** 四个既有测试类仍存在；当前 `bind_inputs` 保留字节、pin、材料、scope 和 stale 检查，`validate_report` 保留旧版拒绝、字段闭集和上限。**缺少可对照的修改前源码，不能证明既有测试“原样未改”**；本次也未运行测试，因此不宣称回归通过。