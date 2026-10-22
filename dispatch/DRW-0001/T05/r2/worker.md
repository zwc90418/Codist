T05 r2 实现完成。规则③只沿 authority 符号的出边认领；W-18/W-19 入边不认领 `drawing`/`milestones`，`import_only` 优先于模块认领。

| 步骤 | 实跑结果 |
|---|---|
| C-01 | 退出 1，确因 `codist.scope_drift` 不存在 |
| C-02 | import-only 退出 0 |
| C-03 | 退出 0；最终专项 30 条通过 |
| C-04 | undeclared 退出 2 |
| C-05 | 退出 0；最终全量 364 条通过，基线 334 条保留 |

交付与改动清单仅含五个文件：

- D-01/D-02：[scope_drift.py](../../../../src/codist/scope_drift.py)：CLI、纯函数解析/判定、确定排序、两个拒绝码及 fix。
- D-03：`tests/fixtures/scope-drift/` 下的 `import-only.diff`、`impl-line.diff`、`undeclared.diff`。
- D-04：[test_scope_drift.py](../../../../tests/test_scope_drift.py)：30 条离线测试。

合同十条断言全部通过：单行 import 放行、实现行拒绝并定位、未声明文件拒绝、T01 测试归属、新增文件与 PRD 禁区、跨行 import 拒绝、forbidden 声明拒绝、删除拒绝、T02 不认领 `test_ledger.py`、两码闭集且 fix 非空。另覆盖出入边方向、精确符号、单跳认领及 `import_only` 优先级。

X-01：断言全绿；同一 `impl-line.diff` 两次均退出 2，stdout 共 235 字节，逐字相同。  
X-02：import-only / impl-line 成对退出 0 / 2，拒绝首行为：

```text
E_SCOPE_DRIFT src/codist/drawing.py:80 已声明 import_only 却改了实现行；必须能证明每处变更都是完整单行 import
```

X-03：全量 364 条通过，0 失败。

收尾入口退出码：import-only **0**、impl-line **2**、undeclared **2**、nope.diff **3**。无测试锁或临时文件遗留。未运行 Git、未 commit，未改图纸、PRD、账本或其他模块。

限制：二进制 diff 缺少逐行证据，作为不支持的输入退出 3。

T05 r2 回执结束。