VERDICT: pass-with-notes  
P0: 0 条  
P1: 0 条  
P2: 0 条

## P0 / P1 / P2

无。本次仅静态审查源码、测试断言及已有输出；未修改文件、未跑测试、未使用 Git。

## 逐项核对

1. **r3 修复通过。** [_latest_drawings](/F:/codist/src/codist/review_checks.py:464) 分别计算账本、注册投影中每张图纸的最大 revision，再以 `projected != revision` 比较，已堵住“同 id 旧版掩盖新版缺失”。错误包含两边版本及“注册投影落后/不一致”；无任何投影、快照缺失或损坏也会拒绝。

2. **所列兼容场景通过。** 空账本返回零事件，不产生版本不一致错误；比较仅遍历账本已验证图纸，因此 `_arch_root` 这类只有注册表版本的夹具不会因此被拒。[新增反例](/F:/codist/tests/test_m6_review.py:2344) 已构造账本 rev2、投影 rev1，并断言错误码、`rev2`、`注册投影`。

3. **前轮修复静态复核未见回退。** 畸形 diff 与显式 null 仍拒绝；有序列表不再递归排序；读取缺口向上传播；`_merge_problems` 保留 payload；里程碑保留结构化 `problems[]`；图纸 finding 绑定、rubric 容器校验、fundamental 标记及码表登记均保留；产品 schema 仍 fail-closed；ARCH 按模块 id 比较 layer/component 归属。

4. **固定码与证据通过。** 六问、四反模式、四问均逐项核对固定 id、码与证据；ARCH 合成入口同时检查 macro/micro。

5. **档位与影响面通过。** 五档来自账本，报告声明仅作核对；出口依据档位下限和机器影响面计算。删除 REQ 的三处处置检查仍在，本轮版本不一致错误会阻断结果。

6. **fundamental 合同通过。** 要求 `fail`、P0、finding 的 `fundamental:true` 和非空 `operator_decision`；缺标记、false 或降债均拒绝。这里检查决策声明，不证明 operator 身份授权。

7. **N4／AC／@6 通过。** 不执行 AST 或运行验证；逐项检查图纸 scope 的 AC；weak/unverifiable 要求替代验证声明；明确的 @6 记债；`drawing-json@1` 不享受存量豁免。

8. **两条探针通过静态核对。** 均先真实调用，再无条件 `self.fail(RECEIPT)`；文案与图纸 expect 一致，已有输出也定位到该失败点。

9. **既有语义保留；历史原样性未证实。** `bind_inputs` 的字节、pin、材料、scope、stale 检查，以及 `validate_report` 的旧版拒绝、字段闭集、coverage 必填和上限检查仍在。四个既有测试类存在，但缺修改前副本，不能证明“原样未改”，也不宣称本轮测试通过。这是 notes 的原因。

10. **无墙钟与码表通过。** 所查判定路径未发现 `datetime.now`／`time.time` 调用；`RULES` 静态计数为 **40 个唯一码**，每项均有非空 `fix`，包含 `FUNDAMENTAL_CODE`。