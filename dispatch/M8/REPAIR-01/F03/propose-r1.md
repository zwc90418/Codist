**F03：`STATUS: propose`，不关闭。** 四项钉子全等时，已解除本图的局部 hold 和 align 要求；旧钉、缺钉和不合规记录仍拦。四条必测通过，真实 `impact@2` 派工也验证了钉头放行、旧钉拒绝。`impact_points.py` 从 400 行降到 396 行，架构检查零错误。

指定组合回归 41 条中仍有 1 条失败，二轮只读评审仍有 1 项 P1。申请两处窄授权：
- `tests/test_impact_cone.py:799`：迁移旧断言。钉头候选不再报 `E_IMPACT_HOLD`，但仍因独立的 `E_ALIGNMENT_REQUIRED /scope` 被拒。
- `src/codist/arch_impact.py:1339`：将已验证的注册图纸传给 `impact@1` 派工门；当前真实入口未传钉子，仍会误拦。

红绿证据、评审和授权申请已写入 `dispatch/M8/REPAIR-01/F03/report.md:1`。未修改上述两处。